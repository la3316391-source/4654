---
name: windows-exe-deploy-verify
description: Windows 桌面 exe 本地复刻版的部署与验收标准流程：备份旧目录 → 复制 dist → 结束旧进程 → 启动并取进程/窗口证据 → 截屏 → UI Automation 枚举与切换页签 → 写 README → SHA256 → 窗口置前。Use when deploying/verifying a Windows WinForms/PyInstaller/Electron exe replica on the local machine, or when the task says 启动 洗图大师.exe / 部署到桌面 / 验收截图取证。
---

# Windows exe 部署与验收（部署-启动-取证 一条线）

适用：已存在可运行源 dist，仅需搬运+启动+取证，禁止重新解包/重写 UI。

## 触发条件
- 任务要求把 `C:\...\复刻xxx\dist` 部署到桌面目录并启动 `xxx.exe --main`。
- 需要进程 Path / MainWindowTitle / Responding / 截图 / 页签名称作为验收证据。

## 错误做法与报错（真实踩坑）
1. 在工作区 `F:\大鲸鱼专区\...\resources` 下用相对路径启动 exe → 资源文件（ui2.tsv、data、缓存）找不到，窗口空白或直接退出。**正确**：`Set-Location` 到 dist 目录后再 `Start-Process .\洗图大师.exe -ArgumentList '--main'`。
2. 在 bash 工具里再嵌套 `powershell -Command "...$var..."` → 父层展开 `$var/$_`，子命令变成 `=...` 卡死。**正确**：本机 bash 已是 PowerShell，直接写原生命令，或 `& 'C:\abs\script.ps1'`。
3. 复制前不结束旧进程 → `Copy-Item -Force` 报“文件正被另一进程使用”。**正确**：先 `Get-Process XiTuMaster -ErrorAction SilentlyContinue | Stop-Process -Force`。
4. 用 `Copy-Item src\* dst` 覆盖时漏隐藏/空目录 → 用 `Copy-Item -Recurse -Force` 并复制**目录本身**。
5. 只截全屏不记录窗口标题 → 无法证明截的是目标程序。**正确**：先取 MainWindowHandle 再 `PrintWindow`/截屏，并把进程信息一并落盘。

## 正确做法（标准 6 步）

### 0) 只读确认
```powershell
Get-ChildItem 'C:\Users\PC\WL\复刻洗图\dist' -Force | Select Name,Length
Get-ChildItem 'C:\Users\PC\Desktop\洗图大师-本地复刻版' -Force | Select Name,Length
```

### 1) 备份旧目录（时间戳，不删旧文件）
```powershell
$ts = Get-Date -Format yyyyMMdd_HHmmss
$dst = 'C:\Users\PC\Desktop\洗图大师-本地复刻版'
$bak = Join-Path $dst "_backup_old_ui_$ts"
New-Item -ItemType Directory -Path $bak -Force | Out-Null
Get-ChildItem $dst -Force | Where-Object { $_.Name -ne (Split-Path $bak -Leaf) } |
  Copy-Item -Destination $bak -Recurse -Force
```

### 2) 结束旧进程 + 复制 dist
```powershell
Get-Process XiTuMaster -ErrorAction SilentlyContinue | Stop-Process -Force
Copy-Item 'C:\Users\PC\WL\复刻洗图\dist' (Join-Path $dst 'dist') -Recurse -Force
```

### 3) 启动并取进程证据
```powershell
Set-Location (Join-Path $dst 'dist')
Start-Process .\洗图大师.exe -ArgumentList '--main'
Start-Sleep -Seconds 4
Get-Process 洗图大师 | Select Id,Path,MainWindowTitle,Responding
```
判定：`Path` 指向桌面 dist、`MainWindowTitle='洗图大师'`、`Responding=True`。未出窗口 → 检查工作目录与依赖，重试一次。

### 4) 截图（窗口级优先）
```powershell
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
# 取 (Get-Process 洗图大师).MainWindowHandle 的 GetWindowRect 后 CopyFromScreen 到 Bitmap.Save
```
保存到 `evidence\真实主界面-工作台.png`。

### 5) UI Automation 枚举页签 + 切换
```powershell
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$cond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ProcessIdProperty, $procId)
$win  = $root.FindFirst([System.Windows.Automation.TreeScope]::Children, $cond)
$tabCond = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::TabItem)
$win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $tabCond) | % { $_.Current.Name }
# 切换：取 SelectionItemPattern.Select() 或 InvokePattern.Invoke()
```
若 UIA 读不到（自绘控件/非标准窗体），改用图像 + 鼠标点击坐标取证，并**如实记录读取失败**，不得编造页签名称。

### 6) 收尾
```powershell
Get-FileHash (Join-Path $dst 'dist\洗图大师.exe') -Algorithm SHA256
$wshell = New-Object -ComObject WScript.Shell
$wshell.AppActivate((Get-Process 洗图大师).Id) | Out-Null   # 保持前台
```
README 必须写明：模板来源（ui2.tsv 控件名/坐标/标题）、已知边界（原版主界面未渲染过、字体/像素风格与加密 VL 可能不一致、店铺抓取/OCR 仅本地可用范围）、启动方式。

## 可执行验证
- `Test-Path "$dst\dist\洗图大师.exe"` 为 True，且 SHA256 与源 dist 一致。
- `Get-Process 洗图大师 | Select Path,MainWindowTitle,Responding` 三项均符合预期。
- `evidence\真实主界面-工作台.png` 存在且 Length > 10KB。
- UIA 输出页签数量 == 预期（本任务为 8），并至少切换 2 个页签各留一张截图。
