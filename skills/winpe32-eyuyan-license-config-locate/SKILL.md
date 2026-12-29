---
name: winpe32-eyuyan-license-config-locate
description: "Windows PE32 易语言（E.App）程序的授权配置定位流程：先复用既有分析报告，再扫描 license.dat / 用户配置.ini / conf 配置 / data 数据文件，输出哈希、编码与可读字段，判断是否存在单点明文授权入口，避免重复已失败的脱壳/x64dbg/网络验证实验。适用于强壳（.svmp / QZdun / VMProtect 类）易语言直播/客服类软件的授权状态取证。"
---

# Windows PE32 易语言程序授权配置定位

## 0. 适用与前提
- 目标：PE32（x86）+ manifest `assemblyIdentity name="E.App"` 的易语言程序，常见带 `.svmp1..n` + `QZdun0..3` + `.SCY` 多层强壳。
- 只在**已解压的工作副本**上操作；原始 `.rar` 与原始解包目录**只读**，绝不修改、不写入。
- 本轮**不启动原版 exe**：启动会生成运行时状态（`Chrome_xxxxxxx.exe`、`tem.vbs`、随机日志、临时配置），污染授权字段取证。
- 严格区分轮次：定位轮（只读取证）不做 patch / 注入 / Frida / 调试。

## 1. 先复用既有情报（禁止从零枚举）
```powershell
$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8
[IO.File]::ReadAllText('F:\部署环境\reverse\analysis\progress.md',[Text.Encoding]::UTF8)
[IO.File]::ReadAllText('F:\部署环境\reverse\analysis\README_localization_status.md',[Text.Encoding]::UTF8)
[IO.File]::ReadAllText('F:\部署环境\reverse\analysis\packer_report.md',[Text.Encoding]::UTF8)
[IO.File]::ReadAllText('F:\部署环境\reverse\analysis\xiaomifeng_static_analysis.md',[Text.Encoding]::UTF8)
```
- **坑**：该环境下 `Get-Content -Raw` 会把 UTF-8 中文显示成乱码（系统 ANSI 代码页问题），读 Markdown 报告一律用 `[IO.File]::ReadAllText(path, UTF8)`。
- 提取：已完成实验、已失败路径、已知壳/反调试结论、授权字段线索、**明确禁止重复的路径**。
- 历史常见已占用/已失败方向（除非有新证据否则**不要重复**）：
  - 纯静态字符串搜 URL/协议（强壳下命中为 0）；
  - x64dbg/Scylla dump + IAT 修复（虚拟化段导致）；
  - 对验证 DLL 入口函数打 `mov eax,1; ret`（返回 1 无弹窗但不发包，返回 0 弹空框 → 非成功）；
  - 直接强跳「验证成功 / 登录成功对话框」分支（0xdeadc0de / single-step 退出）；
  - mock 响应回显、明文「登录成功」、「非法数据001..010」变体（协议已解出，缺「高级算法」语义）。

## 2. 候选授权/配置文件扫描
```powershell
Get-ChildItem -LiteralPath 'D:\work\<app>' -Recurse -File -Force |
  Where-Object { $_.Name -match 'license|licen|config|配置|key|卡密|序列|serial|ini|json|dat|cfg|xml' } |
  Select-Object FullName,Length,LastWriteTime
```
- 同时对**常见单点文件**逐个 `Test-Path` 记录确切存在/不存在：`license.dat`、`licence.dat`、`lic.dat`、`key.dat`、`卡密.dat`。
- 顺手确认主程序与全目录清单（模式 `Mode,Length,LastWriteTime,Name`，用 `Format-Table`）。
- 主程序指纹：
```powershell
Get-Item -LiteralPath 'D:\work\<app>\<main>.exe' | Select-Object FullName,Length,LastWriteTime
Get-FileHash -LiteralPath 'D:\work\<app>\<main>.exe' -Algorithm SHA256
```

## 3. 只读内容检查与编码识别
- 文本：`Get-Content -LiteralPath <path> -Raw -ErrorAction SilentlyContinue`。
- 中文 ini 常见 **GBK（936）**，若乱码用：
```powershell
[Text.Encoding]::GetEncoding(936).GetString([IO.File]::ReadAllBytes($path))
```
- 二进制：只记 大小 + SHA256 + 前 64 字节十六进制：
```powershell
$b=[IO.File]::ReadAllBytes($path); ($b[0..63] | %{ $_.ToString('X2') }) -join ' '
```
- 每个候选都补一个 `Get-FileHash -Algorithm SHA256`（含文本候选），作为「本轮未改动」的证据。
- 已知易语言/保护壳附属物的常见可疑数据类型：
  - `conf/help.db`：ASCII hex 文本 → hex 解码 → 单字节 XOR 0x10 → UTF-8 JSON（帮助链接，非授权）。
  - `Chrome/App/chrome++.ini`：便携 Chrome 配置（`DataDir=%app%\..\Data`），非授权。
  - `data/*.txt`、`data/fayren.json`：GBK 话术语料与 TTS 发音人表，非授权。
- 静态反查字段所在模块（在内存 dump 的 DLL 里搜 GBK 字节串，可定位写入者）：
```powershell
$s=[Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($dll))
# 搜索 'BC C7 D7 A1 D3 C3 BB A7'(记住用户) / 'BF A8 BA C5'(卡号) / 'D7 D4 B6 AF B5 C7 C2 BC'(自动登录)
```
若在主 exe 中为 0 命中、在验证 DLL dump 里命中 → 授权字段由该验证模块读写。

## 4. 判断是否存在「单点明文授权入口」
- 命中明显明文授权状态时，只做**可复制/可修改字段的判断**（值、类型、默认值、写入者），本轮**不改**。
- 常见易语言授权配置键：`记住用户`、`自动登录`、`卡号`（bool 值为 `真`/`假`）。
- 若无明文 license 文件：结论应为「配置只存卡号/记住登陆，校验在强壳验证 DLL 内，本地无单点开关」，并给出确切文件证据（路径/大小/哈希/内容/不存在项）。

## 5. 证据记录格式（写入 `analysis\roundNN_<topic>.md`）
1. 读取过的报告路径（完整路径）
2. 复用的结论（壳、协议、验证库、已知偏移）
3. 未重复的历史实验（逐条列出被绕开的方向）
4. 候选文件表（FullName / Length / LastWriteTime / 类型）
5. 哈希表（SHA256 + 备注）
6. 可读字段（原文或解码后原文）
7. 当前最可能的单点授权入口（或明确「无」）
8. 下一轮建议（只推进一个变量）
9. 所有命令与原始错误（含失败命令的完整 stderr）

## 6. 验收
- 报告中出现主程序大小 + SHA256，且与 `baseline.sha256` 一致（证明未改动）；
- 每个候选文件都有大小与哈希；
- 「不存在」的文件有 `Test-Path => False` 原始输出；
- 未执行任何启动/注入/调试操作（报告中显式声明）。
