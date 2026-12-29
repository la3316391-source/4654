---
name: launch-and-evidence
description: 在 Windows 上启动 Electron 复刻版并用 PowerShell 采集进程 Path/MainWindowTitle/StartTime，再用 shot 截图，输出 Get-FileHash sha256 与时间戳，形成「产物哈希 + 进程 + 截图」三元组证据。
---

# launch-and-evidence（Windows 启动取证三元组）

## 先停循环：已有窗口时只验收
- 开始前先查桌面交付目录、正在运行的进程和 `MainWindowTitle`。如果软件已经打开，直接采集证据并结束，不要重启、不要重解包、不要开启下一轮团队复核。
- 证据够用就停：`ExecutablePath + MainWindowTitle + StartTime`、产物哈希、启动后的截图/页面文本，四者有其一即可支撑对应结论；缺少“原版基准 hash”只记录为边界，不能否定已观测到的运行窗口。
- 同一个取证脚本最多修 2 次；失败后换绝对路径、换 `read` 证据文件或停止，不要生成 `v1.ps1` 到 `v9.ps1` 消耗轮次。

## 适用场景
需要证明某个复刻/部署产物「真的被启动并打开了窗口」时使用。判据只看三样硬东西：
产物 sha256、进程事实、截图文件。任何没有 stdout 原文的陈述视为未执行。

## 步骤

### 步骤 1 · 写标记文件（先验证工具链连通）
用 write 写 `reports\rN-marker.txt`，内容三行：任务标记 / 当前日期时间 / agent 角色名。
目的：确认 write 工具与磁盘路径真实可用、字节数>0。

### 步骤 2 · 清点部署目录 + 取 sha256
单条 PowerShell，不要多命令拼接：

```powershell
$d='C:\Users\PC\Desktop\抖财神-本地复刻版';
Get-ChildItem -LiteralPath $d -Force | Select-Object Name,Length,LastWriteTime | Format-Table -AutoSize | Out-String -Width 160;
Get-ChildItem -LiteralPath $d -Recurse -Include *.exe,*.asar -File -ErrorAction SilentlyContinue | ForEach-Object {
  $h=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash;
  "{0}`t{1}`t{2}" -f $h,$_.Length,$_.FullName
}
```

判据：输出里必须出现 64 位十六进制 sha256。

### 步骤 3 · 启动部署版 exe（禁止启动原版只读目录）
```powershell
$t0=Get-Date;
$p=Start-Process -FilePath '<部署版 exe 全路径>' -PassThru;
Start-Sleep -Seconds 8;
$t1=Get-Date;
Get-Process -Id $p.Id | Select-Object Id,ProcessName,Path,MainWindowTitle,StartTime | Format-List | Out-String -Width 200;
"before=$t0"; "after=$t1"
```
判据：Path 指向**部署目录**；MainWindowTitle 非空；StartTime 落在 t0..t1 之间。

如果进程已在运行且窗口标题正确：跳过启动，不要 `Stop-Process` 后再开；直接进入步骤 4。

### 步骤 4 · 截图（必须在启动之后）
调用 shot 工具，记录返回的截图文件路径与时间戳。
判据：shot 返回路径非空，且其修改时间晚于步骤 3 的 t0。

### 步骤 5 · 复核哈希（截图后立刻复算）
对部署版 exe 与 resources\app.asar 再次 Get-FileHash，确认与步骤 2 一致，
重点比较真正被修改的文件（通常是 `resources\app.asar`）；`doucaishen.exe` 只是 Electron 壳时可以与原版相同或仅因 fuse 补丁不同，不能只凭 exe 哈希下结论。

## 判定标准（三者缺一不可）
1. 产物哈希：64 位十六进制 sha256 原文可贴出，且异于原版。
2. 进程：Id + Path + MainWindowTitle + StartTime 四字段齐全。
3. 截图：文件路径 + 时间戳，且时间晚于进程启动时间。

## 常见坑
- 只 `Start-Process` 不采 `MainWindowTitle` → 无法证明窗口真的出现。
- 截图在启动前执行 → 时间戳倒挂，无效。
- 单次脚本过长被截断 → 拆成上述 4 条独立命令，逐条执行逐条贴 stdout。
- 写入只读目录（如原版 src 目录）→ 违反只读禁令，只允许启动部署副本。
- 在鲸鱼 Windows 执行器的 `bash` 工具里再次嵌套 `powershell -Command` → 外层 PowerShell 会提前展开 `$var`/`$_`，子命令变成 `=...` 并卡死。直接写原生命令，或用 `& 'C:\绝对路径\script.ps1'`；不要发空 `bash({})`。
- 模型/接口 `400/402/5xx` 连续 2 次 → 停止重试并报告，不得让自主任务继续开下一轮。
