---
name: doucaishen-7z-to-clone
description: 从 7z 包到 Electron 可运行副本的解包与静态定位流程（py7zr 解压 → asar 头解析 → 按 JSON 树切出明文 → grep 授权校验点 → 备份/改动/启动留证）。适用于 doucaishen 这类 Electron 桌面应用。
---

# doucaishen 7z → Electron → asar 克隆流程

## 0. 环境事实（实测，2026-12-20）
- 无 `C:\Program Files\7-Zip\7z.exe`（False）；`C:\Program Files\WinRAR\WinRAR.exe` 存在（True）。
- `py7zr 1.1.4` 可用（python -c "import py7zr;print(py7zr.__version__)"）。**解包以 py7zr 为主，不要假设 7z.exe 存在**。
- 盘符 F: 可用空间约 191.9 GB，解压产物放 `F:\doucaishen-work\`。

## 1. 解压 7z（py7zr，单文件脚本，不写流水线）
```powershell
python -c "import py7zr;py7zr.SevenZipFile(r'D:\微信\...\测试\doucaishen.7z').extractall(r'F:\doucaishen-work')"
```
验证：`Test-Path F:\doucaishen-work\doucaishen\doucaishen.exe`。
本项目实测产物（2026-12-20 11:25:35 创建）：
- `doucaishen.exe` 226,628,608 B
- `resources\app.asar` 51,457,288 B
- `resources\app.asar.unpacked\`（True）、`face-effects\`、`text-effects\`、`runtime\ffmpeg.exe`

## 2. asar 头解析（已核实，勿再重复推理）
标准 pickle 布局，前 4 个 uint32：
```
(4, 720556, 720552, 720548)
hex: 04 00 00 00 | ac fe 0a 00 | a8 fe 0a 00 | a4 fe 0a 00
```
自洽性：`8+720556 == 16+720548 == 720564`，故 JSON 树数据区偏移 `base = 16 + d = 720564`。
可用一行取证：
```powershell
$b=[IO.File]::ReadAllBytes('F:\doucaishen-work\doucaishen\resources\app.asar')[0..15]; ($b|%{$_.ToString('x2')}) -join ' '; 0..3|%{[BitConverter]::ToUInt32($b,$_*4)}
```

## 3. 按 JSON 树切明文
- JSON 头长度 = `jsonLen`（720552），UTF-8 解码为 `header.json`。
- 递归访问 `files`，对 `{offset,size}` 的节点 `seek(base + offset)` 读 `size` 字节落盘。
- 优先切：`main.js`（主进程）、`preload.js`、前端 `bundle/js`。

## 4. 静态定位授权校验点
grep 关键词：`license`、`trial`、`expire`、`hwid`、`heartbeat`、`signature`、`machineCode`、`activation`。
先记录命中行号与上下文，再判断改哪一处。

## 5. 改动与验证
- 改前先备份：`Copy-Item x.asar x.asar.orig`。
- 改后语法检查：`node --check <file>.js`。
- 真实启动并留证：命令行 + 进程/窗口/截图，不能只交脚本。

## 6. 回执纪律
一次一个 tool call；单条命令 ≤ 120 字符；日期只能取 `Get-Date` 返回值，不得推测。
