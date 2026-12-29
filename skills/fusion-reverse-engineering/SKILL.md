---
name: fusion-reverse-engineering
description: 逆向工程总流程：PE/ELF/Mach-O、.NET、Java、Electron、APK/IPA、JS 和固件的 triage、脱壳、静态反编译、动态调试、反分析对抗、算法恢复与补丁验证。包含 Ghidra/IDA/x64dbg/Frida/rabin2/dnSpy/jadx 命令，并按目标类型路由到随包 reverse-skill 深度模块。
---

# 逆向工程工作流

## 0. 目标与产物

最少产物：目标哈希、文件类型与架构、入口/关键函数定位、已恢复的校验或算法（伪代码/反编译片段）、动态或静态验证、补丁/diff、可复跑命令、报告。复杂目标先把样本复制到 `work/<case>/orig/`，不要直接在原文件中调试/修改。

```powershell
$case = "work\re-" + (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Force $case, "$case\orig", "$case\tools", "$case\evidence" | Out-Null
Copy-Item "C:\samples\target" "$case\orig\" -Force
Get-FileHash -Algorithm SHA256 "$case\orig\target" | Tee-Object "$case\evidence\sha256.txt"
```

## 1. Triage（先 5 分钟判断路线）

```powershell
rabin2 -I target            # 架构、位数、入口、链接、安全属性
rabin2 -zz target > strings.txt
rabin2 -i target           # 导入表
rabin2 -s target           # 符号（若有）
```

或 Linux：

```bash
file target; checksec --file=target; readelf -h -l -S target; objdump -d target | head
```

识别：

- Windows PE（x86/x64/.NET/Go/Rust/Delphi）；
- Linux ELF（glibc/musl、静态、 stripped）；
- macOS Mach-O（x86_64/arm64、Objective-C/Swift）；
- Android APK（dex、native so、Flutter/Unity/RN）；
- iOS IPA（Mach-O、Swift/ObjC、越狱环境）；
- JavaScript/Electron/NW.js、Java JAR/class、Python 打包、固件/IoT。

先用 strings 和导入表快速捡漏，再决定加载哪个深度模块：

| 目标 | 深度模块 |
| --- | --- |
| 通用二进制/反调试/符号执行 | `reverse-engineering` |
| APK/Android | `apk-reverse`、`mobile-reverse` |
| iOS/Android 动态插桩 | `mobile-reverse` |
| .NET/C# | `dotnet-reverse`、`de4dot`、`dnSpyEx` |
| Go/Rust | `go-rust-reverse` |
| JS/前端加密/签名 | `js-reverse` |
| 浏览器扩展 | `browser-extension-reverse` |
| Electron/桌面 C/S | `thick-client`（配合本技能） |
| 固件/IoT | `firmware-pentest`、`hardware-security` |
| 协议/PCAP | `protocol-reverse`、`fusion-packet-capture` |
| 跨版本符号/补丁 | `binary-diff`、`patch-diff-exploit` |
| 漏洞利用/Pwn | `pwn-chain` |
| EDR/AMSI/ETW 绕过 | `edr-bypass-re` |
| 恶意样本 | `malware-analysis` |

## 2. 静态分析路线

### Native（Ghidra/IDA/Binary Ninja）

1. 导入后先运行自动分析；检查 imports、strings、函数数量、外部库签名。
2. 从用户输入、错误提示、网络/文件 API 交叉引用定位关键函数。
3. 识别常见模式：
   - `if (!check()) return error;` 成功路径；
   - 循环异或/RC4/S-box/AES 常量；
   - base64/hex 解码后接散列/签名校验；
   - 机器码拼接（卷序列号、MAC、`GetSystemFirmwareTable`、`GetComputerName`）；
   - 资源释放/内存解密（`VirtualAlloc` + 解密循环 + `CreateThread`/函数指针调用）。
4. 重命名关键变量和函数；为结构体建立类型；保存数据库（Ghidra 项目 / IDA .i64 / Binary Ninja 数据库）。
5. 无法静态理解的加密/校验：导出伪代码，配合动态 hook 验证参数和返回值。

命令行快速方法：

```bash
# Ghidra headless
analyzeHeadless.bat <project_dir> <project_name> -import target.exe -postScript <script.py>
# GNU binutils
objdump -d -M intel target.exe > disasm.txt
# radare2
r2 -A target.exe
> afl; s sym.main; pdf; axt @ str.license
```

### 托管语言与解释型

- .NET：`de4dot` 去混淆 → `dnSpyEx` 调试/修改 IL → 必要时重签名或强名称处理。
- Java/JAR：`jadx` 或 CFR 反编译；找 class 的校验方法；重建 jar 或直接 patch class。
- Electron/JS：解包 `app.asar`；看 `main.js`、preload、renderer bundle；定位 `ipcRenderer`、fetch/axios、crypto.subtle、wasm；用 DevTools/Playwright 动态验证。
- Python 打包：PyInstaller/zip 解包（`pyinstxtractor-ng`）、`uncompyle6`/`decompyle3`/`pycdc`；先确认版本。
- APK：`jadx-gui` 看 Java，`apktool d` 看资源和 smali；native 层看 `lib/<abi>/*.so`。
- 固件：`binwalk -Me`/`unblob`，找 squashfs/UBI/JFFS2、web 服务与启动脚本；需要 QEMU 仿真时再进入 `firmware-pentest`。

## 3. 动态分析路线

### Windows

- x64dbg/WinDbg：
  - 在入口、`CreateFileW`、`RegOpenKeyExW`、`CryptVerifySignature`、网络 API 下断；
  - 运行到 OEP 后 dump，用 Scylla 修复 IAT；
  - 检查 PEB、反调试标志、异常处理；用 ScyllaHide/插件或 patch 检测分支。
- API Monitor/Procmon：观察文件、注册表、进程、网络行为。
- Frida：hook 函数入参/返回值、内存搜索、Stalker 跟踪；对 .NET/Java 用专用桥。
- 常用命令见 `fusion-crack-license` 的 Frida 片段。

### Linux / macOS

- GDB + pwndbg/peda/GEF；`set follow-fork-mode`、`catch syscall`、`vmmap`、`heap`。
- `strace -f -s 200 -o trace.txt ./target`、`ltrace`、`perf`、`bpftrace`。
- macOS：`lldb`、`dtrace`（受 SIP 限制）、`codesign -dvvv`、`otool -L`。
- 动态库劫持：`LD_PRELOAD`（Linux）、`DYLD_INSERT_LIBRARIES`（macOS，受 hardened runtime 限制）。

### Android / iOS

- Android：`adb shell pm list packages`、`frida-ps -U`、`objection -g <pkg> explore`；Frida hook Java 方法/native 导出；`adb logcat`、`dumpsys`。
- iOS：越狱设备 + `frida-ps -U`、`objection`；砸壳后静态分析；注意 entitlements 和代码签名。
- 反 root/反调试/SSL pinning：先定位检测函数，再 hook 返回值或加载脚本；验证网络请求是否过代理。

## 4. 常见对抗与处理

| 现象 | 判断 | 处理 |
| --- | --- | --- |
| 函数很少/字符串乱码 | 加壳/压缩 | 用 DIE/Detect It Easy 识别；UPX `-d`；动态到 OEP dump；导入表修复 |
| 一调试就退出 | 反调试 | PEB/`IsDebuggerPresent`/时序/父进程检查；ScyllaHide、Frida 或 patch |
| 关键函数很大且不可读 | 控制流平坦化/虚拟化 | 动态 trace、识别 dispatcher、记录真实执行路径；不强行还原全部语义 |
| 网络/API 加密 | 前端/协议加密 | JS 断点、hook `JSON.stringify`/`fetch`、加密函数入参出参；必要时还原算法 |
| 只有 hash 相同、字节不等 | 代码混淆/重排 | 先行为验证，不追求逐字节复刻；必要时只 patch 判定结果 |
| 签名校验 | 文件完整性/证书 | 定位校验函数，对副本做最小 patch 或使用原始签名上下文 |

## 5. 恢复算法与写 PoC

1. 从已知输入/输出反推：加密/编码/校验/签名。
2. 记录常量：S-box、多项式、初始向量、RSA 模数/指数、椭圆曲线参数。
3. 如果算法复杂，用 Frida/调试器在关键函数前后 dump 参数；用 Python 重写并用样本对照。
4. 对纯校验逻辑，优先给出可复现的验证脚本（如 Python/Node），而不是只看伪代码。
5. 需要补丁时导出 RVA/文件偏移，备份原字节；给两种情况（内存补丁/文件补丁）。

## 6. 验证与交付

```text
1. 原始样本 SHA256、版本、架构、运行环境
2. 观察行为：文件/注册表/网络/UI
3. 静态定位：函数地址、伪代码、xrefs
4. 动态验证：断点/ hook 记录、寄存器/返回值
5. 复现 PoC：脚本、输入样本、预期输出
6. 补丁/重建产物：diff、偏移、回滚方法
7. 未解决项与下一步
```

测试至少包括：原始样本基线、修改后正常路径、边界输入、异常/离线/重启场景。每条结论附命令和证据路径；不要用“逆向完成了”替代验证。

## 7. 快速工具清单

- 反汇编/反编译：Ghidra、IDA、Binary Ninja、radare2、Cutter、objdump、readelf、llvm-objdump。
- 调试：x64dbg、WinDbg、GDB+pwndbg、LLDB、ScyllaHide、Scylla。
- 动态插桩：Frida、objection、DynamoRIO、Intel PIN、API Monitor、Procmon。
- 检测/解包：Detect It Easy、PE-bear、upx、capa、FLOSS、YARA、binwalk/unblob。
- 语言专项：dnSpyEx、de4dot、ILSpy、jadx、apktool、CFR、PyInstxtractor、GoReSym、DIE。
- 结构/补丁：LIEF、pefile、lief、patchelf、objcopy、bsdiff/xdelta。

需要更深的工作流时，按 `fusion-router` 路由到随包 `reverse-engineering` 或对应语言模块；需要协议/PCAP 与无线分析时转 `fusion-packet-capture` / `fusion-wifi-handshake`。
