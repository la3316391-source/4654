# 启动目标程序并逐个窗口截图，产出 index.json
# 用法:
#   powershell -ExecutionPolicy Bypass -File capture_ui.ps1 -Exe "D:\path\app.exe" -OutDir "D:\work\shots" [-Wait 12]

param(
  [Parameter(Mandatory=$true)][string]$Exe,
  [Parameter(Mandatory=$true)][string]$OutDir,
  [int]$Wait = 12,
  [string]$Args = ""
)

$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.Drawing, System.Windows.Forms
Add-Type @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public class Cap {
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr p);
  [DllImport("user32.dll")] public static extern int GetWindowThreadProcessId(IntPtr h, out int pid);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  public struct RECT { public int Left, Top, Right, Bottom; }
}
"@

[void][Cap]::SetProcessDPIAware()

if (-not (Test-Path $OutDir)) { New-Item -ItemType Directory -Force -Path $OutDir | Out-Null }
$OutDir = (Resolve-Path $OutDir).Path

Write-Host "[1/4] 启动: $Exe"
if ($Args) {
  $proc = Start-Process -FilePath $Exe -ArgumentList $Args -PassThru
} else {
  $proc = Start-Process -FilePath $Exe -PassThru
}
$targetPid = $proc.Id
Write-Host "    pid = $targetPid, 等待 $Wait 秒..."

# 等主窗口出现（最多 Wait 秒）
$deadline = (Get-Date).AddSeconds($Wait)
do {
  Start-Sleep -Milliseconds 500
} while ((Get-Date) -lt $deadline)

Write-Host "[2/4] 枚举窗口"
$hits = New-Object System.Collections.ArrayList
$cb = [Cap+EnumProc]{
  param($h, $p)
  if (-not [Cap]::IsWindowVisible($h)) { return $true }
  $wpid = 0
  [void][Cap]::GetWindowThreadProcessId($h, [ref]$wpid)
  if ($wpid -ne $targetPid) { return $true }
  $sb = New-Object System.Text.StringBuilder 512
  [void][Cap]::GetWindowText($h, $sb, 512)
  $title = $sb.ToString()
  $cb2 = New-Object System.Text.StringBuilder 256
  [void][Cap]::GetClassName($h, $cb2, 256)
  $r = New-Object Cap+RECT
  [void][Cap]::GetWindowRect($h, [ref]$r)
  $w = $r.Right - $r.Left; $ht = $r.Bottom - $r.Top
  if ($w -ge 200 -and $ht -ge 120) {
    [void]$hits.Add([pscustomobject]@{
      hwnd = [int64]$h; title = $title; cls = $cb2.ToString()
      x = $r.Left; y = $r.Top; w = $w; h = $ht
    })
  }
  return $true
}
[void][Cap]::EnumWindows($cb, [IntPtr]::Zero)

if ($hits.Count -eq 0) {
  Write-Host "    ✗ 该进程没有可见主窗口（可能是启动器先跑更新程序）"
  Write-Host "    建议：先取消更新，或用用户提供的截图"
  exit 2
}

Write-Host "[3/4] 截图 $($hits.Count) 个窗口"
$index = New-Object System.Collections.ArrayList
$n = 0
foreach ($w in $hits) {
  $n++
  $file = Join-Path $OutDir ("{0:d2}.png" -f $n)
  [void][Cap]::ShowWindow([IntPtr]$w.hwnd, 9)
  [void][Cap]::SetForegroundWindow([IntPtr]$w.hwnd)
  Start-Sleep -Milliseconds 400

  $bmp = New-Object System.Drawing.Bitmap $w.w, $w.h
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $hdc = $g.GetHdc()
  # PW_RENDERFULLCONTENT=2 可抓到 GPU 合成窗口
  $ok = [Cap]::PrintWindow([IntPtr]$w.hwnd, $hdc, 2)
  $g.ReleaseHdc($hdc)
  $g.Dispose()

  if (-not $ok) {
    # 退化为屏幕抓取
    $bmp.Dispose()
    $bmp = New-Object System.Drawing.Bitmap $w.w, $w.h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($w.x, $w.y, 0, 0, (New-Object System.Drawing.Size($w.w, $w.h)))
    $g.Dispose()
  }

  $bmp.Save($file, [System.Drawing.Imaging.ImageFormat]::Png)
  $bmp.Dispose()

  [void]$index.Add([pscustomobject]@{
    file = [IO.Path]::GetFileName($file); title = $w.title; cls = $w.cls
    w = $w.w; h = $w.h; x = $w.x; y = $w.y; printwindow = [bool]$ok
  })
  Write-Host ("    {0}  {1}x{2}  {3}" -f [IO.Path]::GetFileName($file), $w.w, $w.h, $w.title)
}

Write-Host "[4/4] 写 index.json"
$indexPath = Join-Path $OutDir 'index.json'
($index | ConvertTo-Json -Depth 4) | Set-Content -Path $indexPath -Encoding UTF8

Write-Host ""
Write-Host "完成: $OutDir"
Write-Host "下一步: python scripts\build_ui.py --shots `"$OutDir`" --out `"$OutDir\..\replica`""
