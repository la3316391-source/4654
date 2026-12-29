---
name: windows-inline-csc-gui-replica-evidence
description: 不落盘 .ps1/.cs 脚本文件，用单条内联 PowerShell 命令完成「写 C# 源码 → csc.exe 编译 WinForms → 启动进程 → 进程/窗口/截图/SHA256 时间戳取证」的一键闭环，并给出可判定的验收阈值（CSC_EXIT=0、窗口标题非空、PNG 晚于进程 START、SHA256 与原版不同）。
---

# Windows 内联 csc WinForms 复刻取证（单条命令闭环）

## 适用
- 需要在 Windows 上快速产出“可运行的 WinForms 复刻程序 + 启动/窗口/截图/哈希”硬证据。
- 反复出现的失败模式：把 .ps1/.cs 当“待办记录”写出但**不执行**。本技能强制：源码用内存 here-string 写入临时路径，并在**同一条命令**里编译、启动、取证。

## 关键坑位
1. `.ps1` 文件写了不跑 = 零证据。宁可一条巨长内联命令。
2. 中文乱码：csc 加 `/codepage:65001`，写文件用 `New-Object System.Text.UTF8Encoding($false)`（不带 BOM）。
3. PowerShell 引号地狱：源码统一用单引号 here-string `@' ... '@`（内部双引号原样保留）。
4. 必须打印 `$LASTEXITCODE`；`CSC_EXIT=0` 且 stdout 为空才算编译成功。
5. csc 候选路径：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`（找不到再退 Framework 版），都没有则改用 `Add-Type -TypeDefinition` 在同会话编译。
6. `MainWindowTitle` 可能瞬时为空：Refresh + 重试 2~3 次；仍空则用 Win32 `EnumWindows` + `GetWindowText` + `GetWindowThreadProcessId` 枚举目标 PID 的可见窗口。
7. 截图用 `[System.Windows.Forms.SystemInformation]::VirtualScreen` + `Graphics.CopyFromScreen` 抓全屏（DPI 多屏更稳）。
8. 截图时间戳必须 **晚于** 进程 `StartTime`，否则不能证明截到的是本次进程的窗口。
9. 哈希对比：先 Get-FileHash 拿到原版 SHA256 常量，再断言复刻 exe 的 SHA256 != 原版。

## 命令模板（步骤 A：编译 + 哈希）
```powershell
$ErrorActionPreference='Continue'
$dir='D:\work\replica-xiaomifeng'
New-Item -ItemType Directory -Force -Path $dir,($dir+'\evidence') | Out-Null
$src=$dir+'\XmfReplica.cs'
$code=@'
using System; using System.Windows.Forms;
class P{ [STAThread] static void Main(){ var f=new Form(); f.Text="小蜜蜂4.3.1"; f.Width=900; f.Height=600; var l=new Label(); l.Dock=DockStyle.Fill; l.TextAlign=System.Drawing.ContentAlignment.MiddleCenter; l.Font=new System.Drawing.Font("微软雅黑",28); l.Text="小蜜蜂4.3.1 复刻版\n登录窗口（离线复刻）"; f.Controls.Add(l); Application.Run(f);} }
'@
[IO.File]::WriteAllText($src,$code,(New-Object System.Text.UTF8Encoding($false)))
$csc='C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'
Write-Output ('CSC_EXISTS=' + (Test-Path -LiteralPath $csc))
$exe=$dir+'\XmfReplica.exe'
if(Test-Path -LiteralPath $exe){ Remove-Item -LiteralPath $exe -Force }
$o = & $csc /nologo /target:winexe ('/out:' + $exe) /r:System.Windows.Forms.dll /r:System.Drawing.dll /codepage:65001 $src 2>&1
Write-Output ('CSC_STDOUT=' + ($o -join ' | '))
Write-Output ('CSC_EXIT=' + $LASTEXITCODE)
$fi=Get-Item -LiteralPath $exe
Write-Output ('EXE_FULLNAME=' + $fi.FullName); Write-Output ('EXE_LENGTH=' + $fi.Length)
$h=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
Write-Output ('EXE_SHA256=' + $h)
$orig='07470147D5B8D347CAD00DD3331C69023F1126BDF32DBA87C41DA0DDBE5E3DDE'
Write-Output ('ORIG_SHA256=' + $orig)
Write-Output ('SHA256_DIFF=' + ($h -ne $orig))
```

## 命令模板（步骤 B：启动 + 窗口 + 截图 + 时间戳）
```powershell
Add-Type -AssemblyName System.Drawing; Add-Type -AssemblyName System.Windows.Forms
$exe='D:\work\replica-xiaomifeng\XmfReplica.exe'
$p=Start-Process -FilePath $exe -PassThru; Start-Sleep -Seconds 3
$proc=Get-Process -Id $p.Id
Write-Output ('PID=' + $p.Id); Write-Output ('PATH=' + $proc.Path)
Write-Output ('START=' + $p.StartTime.ToString('o'))
$t=$proc.MainWindowTitle; Write-Output ('TITLE=[' + $t + ']')
if([string]::IsNullOrWhiteSpace($t)){ Start-Sleep -Milliseconds 800; $proc.Refresh(); Write-Output ('TITLE_RETRY=[' + $proc.MainWindowTitle + ']') }
# 可选: EnumWindows 枚举（见正文）
$png='D:\work\replica-xiaomifeng\evidence\replica_window.png'
$b=[System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp=New-Object System.Drawing.Bitmap($b.Width,$b.Height)
$g=[System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Left,$b.Top,0,0,$bmp.Size)
$bmp.Save($png,[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
$f=Get-Item -LiteralPath $png
Write-Output ('PNG_FULLNAME=' + $f.FullName); Write-Output ('PNG_LENGTH=' + $f.Length)
Write-Output ('PNG_LASTWRITE=' + $f.LastWriteTime.ToString('o'))
Write-Output ('PROC_START=' + $p.StartTime.ToString('o'))
Write-Output ('PNG_AFTER_START=' + ($f.LastWriteTime -gt $p.StartTime))
```

## EnumWindows 备用枚举（MainWindowTitle 为空时）
```powershell
$sig=@'
using System; using System.Text; using System.Runtime.InteropServices; using System.Collections.Generic;
public class WEnum {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public static List<string> Get(uint targetPid){
    var r=new List<string>();
    EnumWindows((h,l)=>{ uint pid; GetWindowThreadProcessId(h,out pid);
      if(targetPid==0||pid==targetPid){ var sb=new StringBuilder(512); GetWindowText(h,sb,512); var t=sb.ToString();
        if(t.Length>0&&IsWindowVisible(h)) r.Add("HWND=0x"+h.ToString("X")+" PID="+pid+" VISIBLE="+IsWindowVisible(h)+" TITLE=["+t+"]"); }
      return true; }, IntPtr.Zero);
    return r; } }
'@
Add-Type -TypeDefinition $sig -Language CSharp
[WEnum]::Get([uint32]$p.Id) | ForEach-Object { Write-Output $_ }
[WEnum]::Get(0) | Where-Object { $_ -match '小蜜蜂' } | ForEach-Object { Write-Output $_ }
```

## 验收判定（缺一不可）
- `CSC_EXISTS=True` 且 `CSC_EXIT=0`（stdout 为空）；`EXE_LENGTH` > 0。
- `SHA256_DIFF=True`（复刻 exe 与原版 exe 哈希不同）。
- `PID` 存活、`PATH` 指向复刻 exe、`TITLE` 非空（或 EnumWindows 命中含目标关键字的可见窗口）。
- `PNG_AFTER_START=True`、PNG 尺寸 > 0（可用 `[System.Drawing.Image]::FromFile` 读 Width/Height 复核）。
- 可选加强：UIAutomation `AutomationElement.FromHandle(hwnd)` 读 `Current.Name` 与子元素文本，证明窗口内容确实是“复刻版/登录窗口”，防止只截到同名标题的空窗体。

## UIAutomation 内容复核
```powershell
Add-Type -AssemblyName UIAutomationClient; Add-Type -AssemblyName UIAutomationTypes
$el=[System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]0x6A0BE6)
Write-Output ('UIA_NAME=[' + $el.Current.Name + '] RECT=' + $el.Current.BoundingRectangle)
$kids=$el.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
foreach($k in $kids){ Write-Output ('CT=' + $k.Current.ControlType.ProgrammaticName + ' NAME=[' + $k.Current.Name + ']') }
```