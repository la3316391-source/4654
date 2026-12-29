# LOCAL-ENV.md — 本机工具绝对路径与 MCP 挂载状态

> 最后实测：2026-11-26 22:05（部署验收：27 条工具绝对路径 Test-Path + 五 MCP 逐一双向握手 tools/list 计数 + `verify-routing.ps1` 引用 lint EXIT=0 + `bootstrap-tools.ps1 -CheckOnly` 9/9 OK；标 MISS 的是确实不存在）
> 工具根已统一到 `E:\rvtools`，改路径只改这一份 + 全局 `AGENTS.md` + `cordis.patch.yml`。

## 0. 技能真源与注册点（单一真源 = 桌面这份）

| 角色 | 路径 | 类型 |
|---|---|---|
| **真源（唯一实体）** | `C:\Users\Administrator\Desktop\xiaotao-win-flow` | 实体目录，2548 文件 |
| Codex 注册点 | `C:\Users\Administrator\.codex\skills\xiaotao-win-flow` | Junction → 真源 |
| DSH user 根 | `C:\Users\Administrator\.dsh\skills\xiaotao-win-flow` | Junction → 真源 |
| DSH profile 根 | `C:\Users\Administrator\.dsh\profiles\desktop\skills\xiaotao-win-flow` | Junction → 真源 |

改动只在真源上做，三个 Junction 自动跟随。

## 1. GUI 工具（助手直接启动 + 窗口级自动化）

| 工具 | 绝对路径 | 版本 | 状态 |
|---|---|---|---|
| IDA Free | `E:\rvtools\IDAFree95\ida.exe` | 9.5 | OK |
| Ghidra | `E:\rvtools\ghidra\ghidra_12.2_PUBLIC\ghidraRun.bat` | 12.2 | OK |
| Ghidra headless | `E:\rvtools\ghidra\ghidra_12.2_PUBLIC\support\analyzeHeadless.bat` | 12.2 | OK |
| x64dbg (x64) | `E:\rvtools\x64dbg\release\x64\x64dbg.exe` | 2025-03-15 | OK |
| x64dbg (x32) | `E:\rvtools\x64dbg\release\x32\x32dbg.exe` | 2025-03-15 | OK |
| jadx-gui | `E:\rvtools\jadx\bin\jadx-gui.bat` | 1.5.6 | OK |
| Reqable GUI | `C:\Program Files\Reqable\Reqable.exe` | — | **MISS**（未装；抓包走 reqable MCP） |
| Procmon | `E:\rvtools\Sysinternals\Procmon64.exe` | 4.01 | OK |

### 1.1 GUI 自动化层（`gui_tools.py`，实测记录）

| MCP 工具 | 能力 | 本机实测 |
|---|---|---|
| `gui_launch` | 白名单直接拉起 GUI（ida / ida64 / ghidra / x64dbg / x32dbg / jadx-gui / procmon / reqable） | jadx-gui 拉 `jadx-1.5.6-all.jar` → javaw.exe pid=13384 |
| `gui_wait` | 按标题子串等窗口就绪 | FOUND hwnd=0x40A8C `*jadx-1.5.6-all - jadx-gui` |
| `gui_windows` | 枚举全部可见顶层窗口（hwnd/pid/exe/标题） | 命中 javaw.exe |
| `gui_control` | pywinauto 控件级：click / type / key / menu / list / text | pywinauto 0.6.9 已装 |
| `gui_screenshot` | 整桌面抓图（Pillow ImageGrab） | `C:\re_work\shot.png` |
| `gui_close` | WM_CLOSE 或 taskkill /F | 关掉 jadx pid=13384 |
| `etw_capture` | wpr 全自动 ETW（FileIO/Registry/Network/CPU） | 4 秒 → 269 MB `C:\re_work\etw_*.etl` |
| `ida_batch` | `ida -A -B -L` 无头批处理出 .i64 | 受阻，见 1.2 |
| `procmon_capture` | Procmon `/Quiet /BackingFile` 静默抓 | 受阻，见 1.2 |
| `x64dbg_launch` | 起 x64dbg 或 `-p PID` 附加，之后走 `mcp__x64dbg__*` | 待目标 |

### 1.2 两个 GUI 侧硬坑

1. **IDA Free 9.5 缺 `ida.key`**：`E:\rvtools\IDAFree95` 下没有 ida.key、注册表无 `HKCU\Software\Hex-Rays`，任何启动方式（含水印的 `-A -B` 批处理）都直接抛 `Fatal error before kernel init`。
   解法：由用户手工双击一次 `E:\rvtools\IDAFree95\ida.exe`，走完 EULA 接受/邮箱注册，安装目录写出 `ida.key` 后 `ida_batch` 与 `mcp__ida__*` 才可用。
   激活前的无头替代：`ghidra_headless`（Ghidra 12.2 已就绪）。
2. **Procmon 4.01 在非交互会话不落 backing file**：`/AcceptEula /Quiet /Minimal /BackingFile x.pml` 起得来进程（窗口 `Process Monitor`）但不生成 pml，`/Terminate` 也不刷新。
   解法：抓进程/文件/注册表事件改用 `etw_capture`（wpr，4 秒 269 MB etl，全自动零交互）；要看 Procmon 视图就 `gui_launch procmon` 起 GUI 后 `gui_control` 点录制。

### 1.3 界面视觉层（`ui_vision.py`，助手长期「看得见」界面）

| MCP 工具 | 作用 | 实测 |
|---|---|---|
| `ui_tree(title, max_depth, max_nodes)` | UIA 控件树读成文字：类型/名称/id/值/禁用状态，首层失败自动 descendants 兜底 | 记事本 → `[Edit] '文本编辑器' id=15` / `[StatusBar] '状态栏' id=1025` / `[MenuBar]` |
| `ui_frame(title, out)` | 抓窗口单帧 PNG（PrintWindow，遮挡也抓、不抢前台） | `C:\re_work\ui\np_before.png` 1020x562 |
| `ui_watch_start(title, fps, keep)` | 后台线程持续抓帧，变化才存，保留最近 N 张 | fps=2 跑到 3 帧 |
| `ui_watch_poll(since)` | 读界面变化事件流（title 变 / frame 变 + diff 值） | `[title] '' -> '无标题 - 记事本'`、`[title] -> '*无标题 - 记事本'`、`[frame] diff=6.51` |
| `ui_frames(limit)` | 列最近变化帧路径 | 3 张 |
| `ui_watch_stop()` | 停守护线程 | ok |
| `vision_status()` | 视觉层挂载自检 | `ui_vision mounted` |

帧目录 `C:\re_work\ui`。典型用法：`ui_watch_start` 挂着 → 操作程序 → `ui_watch_poll` 看有没有弹窗/标题变/diff 突变 → 需要真画面时 `ui_frame` 拿路径再 `read_image` 看一眼 → `ui_tree` 确认按钮与输入框。省 token 顺序：poll 事件（十几 token）＜ ui_tree（几十~几百）＜ 读图（1~2k）。

### 1.4 纯文字感知层（`text_sense.py`，全程不截图）

| MCP 工具 | 作用 | 实测 |
|---|---|---|
| `win_event_start(pid)` | SetWinEventHook 实时事件：窗口 CREATE/DESTROY/SHOW/HIDE、NAMECHANGE、VALUECHANGE、FOCUS、MENUPOPUPSTART、DIALOGSTART，过滤掉无句柄噪声 | `hook=ok`，捕获「乡里别 网络验证」`DxUiLoginWnd` CREATE→SHOW→FOREGROUND |
| `win_event_poll(since, kinds)` | 读事件流，可按类型过滤 | 一次拿到 67 条结构化事件 |
| `win_event_stop()` | 停钩子（PostThreadMessage WM_QUIT，需真实 OS TID） | ok |
| `text_snapshot(title/pid/hwnd)` | 递归 EnumChildWindows 抓每个控件：类名 + 文本 + 可见 + 可用 | `[Edit] ''` `[msctls_statusbar32] ''` |
| `text_diff(...)` | 与上次快照比对，只输出变化行 = 文字录屏 | `TITLE '无标题 - 记事本' -> '*无标题 - 记事本'`、`~ [Edit] TEXT '' -> 'TEXT-ONLY-PROOF'` |
| `dialogs()` | 所有 `#32770` 模态框 + 全部文本 + 按钮可用性 | `[Static] 'license check failed: code 0x21'` `[Button] '确定'` |
| `proc_text_state(pid)` | 一个进程的纯文字全身照：所有窗口 + 所有控件文本 | — |
| `clipboard_get()` | 读剪贴板文本 | `CLIP-PROOF-12345` |
| `dbgview_start/poll/stop` | 抓 OutputDebugString（DBWIN 共享内存） | `pid=16648 xiaotao-probe: gate at 0x401000` |

**64 位句柄坑（已修）**：`CreateFileMappingW / MapViewOfFile / GetClipboardData / GlobalLock / OpenProcess` 不设 `restype` 会被截断成 int，表现为「GlobalLock 失败」「dbg 抓到 0 行」。现在这几个原型在模块顶部统一声明。

分工：日常状态感知走本层（零图片）；只有在必须判断**布局/画图/图形验证码/渲染结果**时才用 `ui_frame` + 读图。

## 2. 命令行工具（全在 `E:\rvtools`，已进用户 PATH）

| 工具 | 绝对路径 | 版本 |
|---|---|---|
| jadx CLI | `E:\rvtools\jadx\bin\jadx.bat` | 1.5.6 |
| apktool | `E:\rvtools\apktool\apktool.bat` | jar 15.4 MB |
| radare2 | `E:\rvtools\radare2\bin\radare2.exe` | — |
| rabin2 | `E:\rvtools\radare2\bin\rabin2.exe` | — |
| yara64 | `E:\rvtools\yara\yara64.exe` | — |
| nmap | `E:\rvtools\nmap\nmap.exe` | — |
| adb | `E:\rvtools\platform-tools\adb.exe` | — |
| bkcrack | `E:\rvtools\bkcrack\bkcrack.exe` | — |
| 7-Zip | `C:\Program Files\7-Zip\7z.exe` | 26.04（安装位绑定） |
| upx | `C:\Users\Administrator\.local\bin\upx.exe` | 4.2.4（pip 落点） |
| capa | `C:\Users\Administrator\.local\bin\capa.exe` | 10.0.0（pip 落点） |
| diec | `C:\Users\Administrator\Desktop\xiaotao-win-flow\tools\die\diec.exe` | 3.21（技能内置，不在 PATH） |

## 3. 运行时与 Python 模块

| 项 | 路径 | 版本 |
|---|---|---|
| Python | `C:\Python312\python.exe` | 3.12.10 |
| Java | `C:\Java\jdk-21.0.12.1+1-jre\bin\java.exe` | 21 JRE（JAVA_HOME） |
| JDK 25 完整 | `E:\rvtools\jdk-25\jdk-25.0.5+8\bin\javac.exe` | 25.0.5+8（Ghidra 缺 JDK 时切这个） |
| Node | `C:\Users\Administrator\.workbuddy\binaries\node\versions\22.22.2-6\node.exe` | 22.22.2 |
| uv | `C:\Python312\Scripts\uv.exe` | 0.13.8 |
| PowerShell | `powershell.exe` | 5.1.19041.3031（`.ps1` 必须纯 ASCII 无 BOM） |

Python 模块实测：

| 模块 | 版本 | 用途 |
|---|---|---|
| frida | 16.7.19 | 动态 hook / 注入 |
| angr / angr-data | 10.0.7 / 0.2.0 | 符号执行（`angr_info` / `angr_explore` 走它） |
| capstone | 5.0.9 | 裸机器码反汇编 |
| pefile | 2024.8.26 | PE 头解析 / IAT 重建 |
| unicorn | 2.1.2 | 壳 / VM core 模拟 |
| requests | 2.34.2 | HTTP 辅助 |
| pywinauto | 0.6.9 | `gui_control` 控件级操作 |
| Pillow | 13.0.0 | `gui_screenshot` / `ui_frame` 抓图 |
| psutil | 6.1.1 | 进程枚举 |
| **mcp** | **1.28.1（锁版本，`mcp<2`）** | MCP SDK，FastMCP API；升到 2.x 会让 reqable-mcp / x64dbg-automate-mcp / ida-pro-mcp 全部失效 |
| ida-pro-mcp | 1.4.0 | IDA 侧 MCP，插件已装 |
| reqable-mcp | 0.3.2 | 抓包 MCP |
| **ddgs** | 9.16.1 | 技能联网检索依赖（2026-11-26 实测已装，无需再装） |

## 4. MCP 五通道（`C:\Users\Administrator\.dsh\cordis.patch.yml`）

| serverName | 工具数 | 启动命令 | 依赖 |
|---|---|---|---|
| `xiaotao-tools` | 48 | `C:/Python312/python.exe E:/rvtools/mcp/xiaotao-tools/server.py` | mcp 1.28.1 |
| `ida` | 48（header=1.28.1 共用） | `C:/Python312/Scripts/ida-pro-mcp.exe --transport stdio --ida-rpc http://127.0.0.1:13337` | IDA 打开目标并跑插件；插件 `%APPDATA%\Hex-Rays\IDA Pro\plugins\mcp-plugin.py` 是指向 site-packages 的符号链接（资源管理器里显示 0 字节属正常，实际可读 76777 字符） |
| `x64dbg` | 48 | `C:/Python312/Scripts/x64dbg-automate-mcp.exe`（`X64DBG_PATH=E:/rvtools/x64dbg/release/x64/x64dbg.exe`） | x64dbg 已附加 |
| `reqable` | 17 | `C:/Python312/Scripts/reqable-mcp.exe mcp`（`REQABLE_DATA_DIR=E:/rvtools/reqable-mcp-data`） | ingest 18765 已在监听；Reqable 桌面端未装 → 无流量源 |
| `clash` | 23 | `C:/Python312/python.exe C:/Users/Administrator/Tools/clash-mcp/server.py` | Clash Verge 运行中 |

`xiaotao-tools` 的 19 个工具：

```
die_scan            DetItEasy 查壳 + 熵
capa_analyze        能力识别
file_hash           md5/sha256/size
upx_unpack          UPX 脱壳
sevenzip_extract    安装器解包
sevenzip_list       包结构
jadx_decompile      jar/apk/dex 反编译
apktool_decode      APK 解包
rabin2_info         PE/ELF 汇总
r2_command          r2 任意命令（aaa 预跑）
strings_dump        ascii/unicode 串
yara_scan           规则扫描
ghidra_headless     Ghidra 无头导入
tool_paths          全部工具绝对路径
nmap_scan           端口/服务
adb_devices         设备列表
bkcrack_run         ZipCrypto 攻击
angr_info           二进制载入信息
angr_explore        符号执行探路
```

改完配置必须重启 DSH：

```powershell
Get-Process -Name 'DeepSeek Harness' | Stop-Process -Force
Start-Sleep 3
Start-Process 'D:\工具人\DeepSeek Harness.exe' -WorkingDirectory 'D:\工具人'
```

## 5. 常用调用

```powershell
# 分诊（推荐走 MCP：mcp__xiaotao-tools__die_scan）
powershell -File "C:\Users\Administrator\Desktop\xiaotao-win-flow\scripts\scan.ps1" -Target "<exe绝对路径>"

# 环境体检（只报缺，不装）
powershell -File "C:\Users\Administrator\Desktop\xiaotao-win-flow\scripts\bootstrap-tools.ps1"

# 引用一致性 lint
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\Administrator\Desktop\xiaotao-win-flow\scripts\verify-routing.ps1"

# MCP server 自检（不起 DSH 也能验）
C:\Python312\python.exe -c "import sys,asyncio;sys.path.insert(0,r'E:\rvtools\mcp\xiaotao-tools');import server;print(len(asyncio.run(server.mcp.list_tools())))"
```

## 6. 装 ddgs（走清华源，不必等代理）

```powershell
C:\Python312\python.exe -m pip install -U ddgs -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 7. 本机坑

1. **PowerShell 是 5.1**：`if` 不能当表达式；`Get-Content` 默认按 ANSI 解码，读 UTF-8 无 BOM 的 `.md`/`.ps1` 会乱码；所有 `.ps1` 纯 ASCII 无 BOM 保存。
2. **mcp 锁 1.28.1**：`mcp 2.x` 把 `mcp.server.fastmcp` 改成桩（改用 `mcp.server.mcpserver`），reqable-mcp / x64dbg-automate-mcp / ida-pro-mcp 全部基于 1.x，装包时不要顺手升级 mcp。
3. **`fastmcp` 独立包**会把 websockets 拉到 17.x，直接打断 frida-tools（要求 `websockets<14`）；angr 的符号执行能力已内建在本技能 MCP 里，不需要 `angr-mcp`。
4. **diec 不在 PATH**：只能按相对路径 `tools\die\diec.exe` 调，`scan.ps1` 与 MCP 的 `die_scan` 都已定位好。
5. **非 ASCII 路径是工具链雷区**：脚本、日志、注入源码、编译输出放 ASCII 目录（`C:\re_work\`），CJK 用 `\uXXXX` 转义后再拷回。
6. **IDA MCP 依赖 IDA 内 RPC 13337**：IDA 没开目标时 `mcp__ida__*` 会报连不上，属正常。

## 8. 已整体清除的套件（不要再找）

| 套件 | 清掉了什么 | 备份 |
|---|---|---|
| REA `rea-agents@6.9.0` | `E:\rea` 整目录（源码/claude-code/npm-cache/安装包/启动器/JADX bridge）、MCP server `rea`、PATH 两条失效项，共 3.49 GB | 无 |
| reverse-skill | `E:\reverse` 全目录、`~\.dsh\reverse`（15 个 rev-* + reverse.db）、`~\.dsh\.agent-presets\reverse`、`~\.agents\skills\reverse-arsenal` + `reverse-engineer-anything`、`~\.codex\skills` 下 63 个技能包 | `~\.dsh\profiles\desktop\_backup-pre-market\` 四个 zip |

## 9. 代理

Clash Verge 混合端口 `127.0.0.1:7897`，控制器 `127.0.0.1:9097`（secret `set-your-secret`），内核 mihomo v1.19.13，`mode: global`。
2026-11-26 22:05 实测：**正在运行**，`clash-verge`(4244) / `verge-mihomo`(15664) / `clash-verge-service`(3904)，9097 与 7897 均在监听 → `mcp__clash__*` 可直接用；GitHub 大文件下载可走 `127.0.0.1:7897`。pip 装包仍走清华源直连。
