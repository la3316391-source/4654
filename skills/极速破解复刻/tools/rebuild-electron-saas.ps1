# Rebuild the cracked/replica delivery for DouShang 3.5.2 from preserved sources.
# ASCII-only on purpose (no BOM issues). Brand strings built from code points.
# Usage:  & 'C:\path\rebuild-electron-saas.ps1' [-Force]
#         add -Extract to force re-unpacking the NSIS installer into $Runtime first.
param([switch]$Force, [switch]$Extract)

$ErrorActionPreference = 'Continue'

$Jing  = [string]([char]0x9CB8) + [char]0x9C7C + [char]0x4E0A + [char]0x8D27   # temp brand (jing-yu-shang-huo)
$Brand = [string]([char]0x6296) + [char]0x5546 + [char]0x4E0A + [char]0x8D27   # real brand (dou-shang-shang-huo)
$Replica = [string]([char]0x590D) + [char]0x523B + [char]0x7248                # fu-ke-ban
$StartName = [string]([char]0x542F) + [char]0x52A8                             # qi-dong

# --- hard paths (edit here when the box layout changes) ---
$Work     = 'D:\work\dou-shang-shang-huo'
$Src      = 'D:\' + [char]0x590D + [char]0x523B + [char]0x7684 + [char]0x8F6F + [char]0x4EF6 + '\' + $Jing + '-' + [char]0x6E90 + [char]0x7801 + '+' + [char]0x5B89 + [char]0x88C5 + [char]0x5305 + '\' + [char]0x6E90 + [char]0x7801
$AsarSrc  = Join-Path $Work 'asar-src'
$Runtime  = Join-Path $Work 'app'
$Setup    = Join-Path $Work 'setup.exe'
$Desktop  = [Environment]::GetFolderPath('Desktop')
$Dst      = Join-Path $Desktop ($Brand + '-3.5.2-' + $Replica)
$Unpacked = Join-Path $Runtime 'resources\app.asar.unpacked'

foreach ($p in @($Src, $AsarSrc)) {
  if (-not (Test-Path -LiteralPath $p)) { Write-Host "MISSING: $p"; exit 2 }
}

# --- 0. self-heal: the runtime dir is the thing that goes missing most often ---
$rtExe = Join-Path $Runtime ($Brand + '.exe')
$needExtract = $Extract -or -not (Test-Path -LiteralPath $rtExe) -or -not (Test-Path -LiteralPath $Unpacked)
if ($needExtract) {
  if (-not (Test-Path -LiteralPath $Setup)) { Write-Host "MISSING installer for runtime: $Setup"; exit 2 }
  Write-Host "runtime incomplete -> re-unpacking installer (silent, ~60s) ..."
  if (Test-Path -LiteralPath $Runtime) { Remove-Item -LiteralPath $Runtime -Recurse -Force }
  Start-Process -FilePath $Setup -ArgumentList '/S', "/D=$Runtime" -Wait
  if (-not (Test-Path -LiteralPath $rtExe)) { Write-Host "EXTRACT FAILED: no exe in $Runtime"; exit 4 }
  Write-Host "runtime restored (exe bytes untouched, app.asar.unpacked present)"
}

if (Test-Path -LiteralPath $Dst) {
  if ($Force) { Remove-Item -LiteralPath $Dst -Recurse -Force }
  else { Write-Host "EXISTS (use -Force to overwrite): $Dst"; exit 3 }
}

# 1. electron runtime (exe bytes untouched)
robocopy $Runtime $Dst /E /NFL /NDL /NJH /NJS /NP | Out-Null
# 2. drop app.asar so Electron falls back to resources\app
$asar = Join-Path $Dst 'resources\app.asar'
$hadAsar = Test-Path -LiteralPath $asar
if ($hadAsar) { Remove-Item -LiteralPath $asar -Force }
if (-not (Test-Path -LiteralPath (Join-Path $Dst ($Brand + '.exe')))) { Write-Host "COPY FAILED: exe missing in $Dst"; exit 5 }
# 3. patched app source
$appDir = Join-Path $Dst 'resources\app'
New-Item -ItemType Directory -Path $appDir -Force | Out-Null
robocopy $Src $appDir /E /XD node_modules /NFL /NDL /NJH /NJS /NP | Out-Null
# 4. pure-JS node_modules extracted from the original app.asar
robocopy (Join-Path $AsarSrc 'node_modules') (Join-Path $appDir 'node_modules') /E /NFL /NDL /NJH /NJS /NP | Out-Null
# 5. native .node + workers from app.asar.unpacked
robocopy $Unpacked $appDir /E /NFL /NDL /NJH /NJS /NP | Out-Null
# 6. cleanup build leftovers
Get-ChildItem -LiteralPath $appDir -Recurse -File -Force -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -like '*.bak_*' -or $_.Extension -eq '.pyc' } | Remove-Item -Force -ErrorAction SilentlyContinue
Get-ChildItem -LiteralPath $appDir -Recurse -Directory -Force -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -eq '__pycache__' } | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# 7. brand restore (temp brand -> real brand) in text assets
$n = 0
Get-ChildItem -LiteralPath $appDir -Recurse -File -Force -ErrorAction SilentlyContinue |
  Where-Object { $_.Extension -in '.js','.json','.html','.cjs','.mjs' -and $_.FullName -notmatch '\\node_modules\\' } |
  ForEach-Object {
    $t = [IO.File]::ReadAllText($_.FullName)
    if ($t.Contains($Jing)) {
      [IO.File]::WriteAllText($_.FullName, $t.Replace($Jing, $Brand), (New-Object System.Text.UTF8Encoding($false)))
      $n++
    }
  }

# 8. launcher + shortcut
$exe = $Brand + '.exe'
Set-Content -LiteralPath (Join-Path $Dst ($StartName + '.bat')) -Encoding Default -Value ('@echo off' + "`r`n" + 'start "" "%~dp0' + $exe + '"')
try {
  $ws = New-Object -ComObject WScript.Shell
  $lnk = $ws.CreateShortcut((Join-Path $Desktop ($Brand + '-3.5.2-' + $Replica + '.lnk')))
  $lnk.TargetPath = Join-Path $Dst $exe
  $lnk.WorkingDirectory = $Dst
  $lnk.Save()
  $lnkState = 'ok'
} catch { $lnkState = 'ERR ' + $_.Exception.Message }

$f = Get-ChildItem -LiteralPath $Dst -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum
Write-Host ("DONE  dir=" + $Dst)
Write-Host ("files=" + $f.Count + " sizeMB=" + [math]::Round($f.Sum / 1MB, 1) + " rebranded=" + $n + " asar_removed=" + $hadAsar + " lnk=" + $lnkState)
