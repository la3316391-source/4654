---
name: win-re-arsenal
description: >-
  Windows 逆向工程总入口（REA 分析层 + xiaotao-win-flow 流程层 融合版）。
  覆盖：样本分类、加壳识别与脱壳（DIE 本地工具）、安装器解包、IDA/x64dbg/Frida 动静态分析、
  授权/卡密门禁定位与绕过到加固、Nuitka/Go/Rust/.NET/Python字节码/Java/Electron/Tauri/Delphi/AutoIt 各栈专项，
  以及 Python(PyInstaller)/Qt 应用的门禁定位与重打包。
  触发：逆向、脱壳、抓包、破解、卡密、注册机、去校验、函数定位、偏移、hook、内存 dump、复刻界面。
metadata:
  short-description: "Windows 逆向总入口：REA 分析 + xiaotao 流程 + DIE 工具链"
---

# win-re-arsenal · Windows 逆向总入口

两套能力合并成一条流水线，**先判型、再选路、再动手**，不要一上来就磨工具。

## 组成

| 层 | 来源 | 作用 | 位置/入口 |
|---|---|---|---|
| 分析层 | REA（reverse-engineering-agent，MCP） | 反汇编/反编译/符号/调用图/字符串/结构体/ELF-MachO-PE 静态分析，可对 Electron/JS/APK 包分析 | MCP 命名空间 `rea`（`open_binary` → `analyze_function` / `decompile_all` / `list_strings` / `get_call_graph`） |
| 流程层 | xiaotao-win-flow | 分诊 → 查壳 → 脱壳 → 解包 → 动静态 → 定位门禁 → 绕过/加固 的完整 SOP、脚本、模板 | `../xiaotao-win-flow/SKILL.md` 与本目录 `references/` |
| 工具层 | Detect It Easy (DIE) | 本地查壳/编译器/加密识别，CLI 可直接跑 | `..\xiaotao-win-flow\tools\die\diec.exe` |

## 硬规则（继承 xiaotao，勿绕）

1. **判型优先**：先跑只读分类（PE/ELF/APK/Electron/PyInstaller/Nuitka/Go/Rust/.NET/Delphi），再决定路线。
2. **缺工具就停**：说明最合适的工具 + 下载源，由用户安装；`bootstrap-tools.ps1` 只做体检，不装东西。
3. **GUI 由用户操作**：IDA / x64dbg / jadx-gui / 目标程序本体，由用户打开并交互；我负责给绝对路径与判读结果。
4. **每目标建锚点**：在目标目录生成 `AGENTS.md`（骨架先建），断线可续。
5. **不碰授权服务器**：只在本地分析、patch、重打包；不发起对作者服务器的请求。

## 快速路径

```text
1 取绝对路径 → 建 AGENTS.md 锚点
2 DIE 查壳：  & "..\xiaotao-win-flow\tools\die\diec.exe" -j "<target>"
3 判型分流：
   · PyInstaller（尾有 MEI/pyi-）→ 解包 → 取 PYZ → pycdc 反编译 → 定位门禁
   · Qt/PySide6 → 找 *.ui/*.qml 或代码建 UI；门禁在 Python 侧
   · Electron → 解 asar（npx asar extract）→ 改 main/renderer → 重打包
   · .NET → dnSpy/de4dot；Go/Rust → 符号恢复 + 反编译
4 静态深挖：REA open_binary → list_strings 搜「卡密/license/verify/登录」→ analyze_function
5 动态验证：x64dbg/Frida hook 目标函数，改返回值；或内存 dump 解密后段
6 定位门禁 → 改 `return True` 或跳过 show_login → 重打包 → 启动验证
7 出结论：保护类型、关键偏移、patch 点、复现步骤
```

## 已验证的判型样例（本机实测）

```text
洗图大师 5.1.1：
  载荷 %LOCALAPPDATA%\xhsgui_5_1_1
  主程序 自媒体采集工具5.1.1.exe 114.69MB  → PyInstaller(PYZ) + Qt6/PySide6
  93 个 .pyd、0 个 .pyc/.ui/.qml；明文 卡密/XHS-/license 全 0 命中（代码在 PYZ）
  尾部 MEI 魔数 + pyi- 标记 → 需 pyi-archive_viewer / pyinstxtractor-new → pycdc(3.13)
  pyinstxtractor-ng 报 Missing cookie → 换工具或运行时内存 dump
```

## 与「界面复刻」的衔接

拿到真界面后走 `..\xiaotao-win-flow\templates\` 的截图对照流程；
本机另有 `replica-xitu` 技能（capture_ui.ps1 / build_ui.py / pixel_diff.py）做像素级复刻与差异率验收。