---
name: native-cef-green-launch-forensics
description: 原生 exe + 内嵌 Chromium(CEF) 绿色免安装包（非 Electron）的只读取证与启动取证：独立目录解压→exe 大小/SHA256 校验→ini 配置关键字扫描→Start-Process 采集 ExecutablePath/MainWindowTitle/截图→失败分支定位。触发词：绿色包、CEF、内嵌 Chrome、UnRAR 解压取证、卡密 ini 扫描、Delphi 原生主程序。
---

# 原生 CEF 绿色软件启动取证

## 0. 适用判断
- 主程序是几十 MB 的原生 exe（Delphi/C++，非 Electron，无 app.asar），旁边有 `Chrome\App\<版本>\chrome.dll`（数百 MB）与 `libcef`/`pb.dll`/`HPSocket4C.dll`/`libcurl.dll` → 属「原生 exe + 内嵌 Chromium」绿色包。
- 配置文件在程序目录的 `用户配置.ini`、`conf\`、`data\`，**不要**去 `resources\app.asar`、`license.json` 找授权。
- 已有解压成品且大小/哈希吻合时，**禁止重解包、禁止重算压缩包哈希**。

## 1. 步骤 1 · 解压（只在缺成品时）
```powershell
$dst='C:\Users\PC\Desktop\work_xwechat_test\xmf\unpacked\'
& 'C:\Program Files\WinRAR\UnRAR.exe' x -p- -o+ -y '<绝对路径\包.rar>' $dst
```
- UnRAR 中文输出是 GBK 乱码，别按中文名过滤；用 `Get-ChildItem -Recurse -File` 统计条目数与总字节。
- 大包（>200MB）解压易超时：改 `WinRAR.exe x` 或解到 `unpacked2`，先 `Test-Path` 判断是否部分解出。

## 2. 步骤 2 · 哈希与体积校验（必须落盘）
- **坑（已实测失败）**：鲸鱼执行器 bash 里没有 `Get-FileHash`，报「无法将 Get-FileHash 项识别为 cmdlet」。
- 正确做法用 .NET：
```powershell
$sha=[System.Security.Cryptography.SHA256]::Create()
$fs=[System.IO.File]::OpenRead($f); $h=$sha.ComputeHash($fs); $fs.Close()
$hex=($h|%{$_.ToString('x2')}) -join ''
```
- 输出格式 `SHA256`t<hex>`t<size>`t<相对路径>`，对主 exe 与全部 `*.dll` 都算，写 `roundN_result.txt`。
- 主 exe 大小必须直接比对期望值并打印 `MATCH=True/False`；条目计数 `EXE_COUNT`/`DLL_COUNT` 必须非零（证明解包完整）。
- 输出**一律** `Out-File`/`Add-Content` 落盘，不要只打印终端（会被截断丢证）。

## 3. 步骤 3 · 只读配置关键字扫描
```powershell
$pat='url|host|ip|http|https|license|key|auth|server|port|token|api|domain|卡密|验证|授权|登录|注册|到期'
Select-String -LiteralPath $f -Pattern $pat -Encoding Default
```
- 必扫：`用户配置.ini`、`conf\*.ini|*.cfg|*.json`，并顺带 `data\*` 文件清单、`log\`、`temp\`。
- 结论要写明「是否有远端服务器/在线校验」+ 依据行；若只有本地字段，写出字段名与当前值（例：`卡号=` 为空、`自动登录=假`、`记住用户=假` → 无本地卡密）。
- 主 exe 字符串自检：ASCII/UTF-16/GBK 三编码扫 `http://`、`https://`、`卡密`，全 0 才可判「无硬编码远端地址」。
- `Tool\*.exe`（如 ChromeSetup.exe）一律标注 **DO_NOT_RUN**；只启动目录根的主 exe。

## 4. 步骤 4 · 启动取证（下一轮才做）
```powershell
$t0=Get-Date
$p=Start-Process -FilePath '<unpacked\主程序.exe>' -WorkingDirectory '<unpacked>' -PassThru
Start-Sleep -Seconds 8
Get-Process -Id $p.Id | Select-Object Id,Path,MainWindowTitle,StartTime,Responding | Format-List
```
判据：Path 指向 **unpacked 副本**、MainWindowTitle 非空、StartTime 落在 t0 之后；随后 `shot` 截图，并用 `Add-Type`/Win32 `GetWindowRect` 截窗口图（见 windows-gui-replica-runtime 第 4 节）。
- 若 8s 内无窗口：等 20s 再判；仍无则查 `log\*.log`、子进程（Chrome 内嵌进程是否拉起）、是否被系统拦（路径含中文/Desktop 权限）。
- 失败两次换路：全路径加引号、改 `cmd /c start`、改从 `Chrome\App\chrome.exe` 侧启动对照，禁止写 v1…v9 脚本。

## 5. 纪律
- 只读原包；解压到独立目录；每轮把回执追加进 `progress.md`；证据三元组=产物哈希+进程(Path/标题/时间)+截图时间戳晚于启动。