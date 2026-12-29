---
name: re-anti-debug
description: 反调试（anti-debug）识别与绕过学习包。覆盖 Linux 与 Windows 常见检测手段——ptrace、TracerPid、PEB 标志、NtQueryInformationProcess、时序检查、SIGTRAP/异常、TLS 回调、VEH、硬件断点、线程隐藏、自调试——以及逐项的绕过方法、决策树、工具与检查清单。遇到「带调试器就退出/崩溃/卡死/断点失效」的样本时使用。
---

# 反调试：识别与绕过（re-anti-debug）

> 这是一个自包含学习包：不依赖原仓库即可读。原始资料见本包 `原始资料/anti-debug/`。

## 1. 什么时候用

- 正常跑没事，挂上调试器（x64dbg / GDB / WinDbg）就退出、崩溃、死循环、或者断点不生效。
- 静态看到 `ptrace`、`IsDebuggerPresent`、`NtQueryInformationProcess`、`rdtsc`、`SIGTRAP`、`int 2d`、TLS 回调等调用。
- 脱壳、动态抓解密结果、附件调试之前，先过这道门。

## 2. 总体方法论（照这个顺序走）

1. **静态找线索**：导入表 / 字符串 / 交叉引用里搜 `ptrace`、`IsDebuggerPresent`、`CheckRemoteDebuggerPresent`、`NtQueryInformationProcess`、`NtSetInformationThread`、`rdtsc`、`GetTickCount`、`QueryPerformanceCounter`、`SIGTRAP`、`int 2d`/`int 3`、`TLS directory`。
2. **给每个检查分类**：API 调用型 / 标志位型 / 时序型 / 异常型 / 多进程型 / 硬件寄存器型。
3. **按优先级上绕过**（先通用后定点）：
   1) 通用工具：Windows 装 ScyllaHide（覆盖大部分 PEB/NtQuery 检查），Linux 用 LD_PRELOAD shim；
   2) 处理 TLS 回调（调试器里打开 "Break on TLS Callbacks"，在 `main` 之前就停）；
   3) 剩下自定义检查：Frida hook 或二进制 patch；
   4) 验证：在 `ExitProcess` / `exit` / `_exit` 下断点，若被意外命中说明还有漏掉的检查，从退出点往回追。
4. **确认完整的判据**：带断点能走完关键路径、不提前退出、异常行为与无调试器时一致。

## 3. Linux 侧：检查与绕过

| 检查 | 原理 | 绕过 |
|---|---|---|
| `ptrace(PTRACE_TRACEME,0,0,0)` | 进程自附着；已被调试则返回 -1 | `LD_PRELOAD` shim（`long ptrace(int r,...){return 0;}`）；NOP 掉调用或补丁返回值；GDB `catch syscall ptrace` 后把 `$rax` 改成 0；内核模块允许多个 tracer |
| `/proc/self/status` 的 `TracerPid` | 非 0 表示被跟踪 | LD_PRELOAD hook `fopen`/`fread` 过滤掉该行；mount namespace / FUSE 覆盖 `/proc/self`；GDB 在 fopen 下断改文件名 |
| 时序（`rdtsc` / `clock_gettime`） | 单步导致两次读数差变大 | 在第二次读数后下断点改结果；hook 时间函数；`faketime`；GDB patch rdtsc |
| 信号（`signal(SIGTRAP)` + `raise(SIGTRAP)`） | 调试器吞掉信号，handler 不执行 | GDB：`handle SIGTRAP nostop pass`；或 patch `raise`/`alarm` |
| `/proc/self/maps` 找 frida / LD_PRELOAD | 看已加载库 | hook `fopen("/proc/self/maps")` 返回过滤后的内容，或改名 agent 库 |
| 环境变量（`LD_PRELOAD`、`COLUMNS`、`LINES` 等） | GDB 终端会设置它们 | 启动前 unset，或 hook `getenv()` |
| `fork`+`ptrace` 自调试（子进程反附着父进程） | 外部调试器占着 ptrace 时子进程失败并杀父进程 | patch `fork()` 返回值 / 杀掉或 detach watchdog 子进程 |
| 多进程互检 | 父与子互相查对方调试状态 | GDB `follow-fork-mode`，或用两个调试器实例分别附着 |
| 多点时序累计漂移 | 分散在多函数里，单点补丁无效 | Frida `Interceptor.replace` 统一替换 `rdtsc`、`clock_gettime` 等所有时间源 |

Linux 速查：

```bash
# LD_PRELOAD 反 ptrace
echo 'long ptrace(int r, ...) { return 0; }' > /tmp/ap.c
gcc -shared -fPIC -o /tmp/ap.so /tmp/ap.c
LD_PRELOAD=/tmp/ap.so ./target

# GDB 遇到 ptrace 直接放行
(gdb) catch syscall ptrace
(gdb) commands
> set $rax = 0
> continue
> end
```

## 4. Windows 侧：检查与绕过

| 检查 | 细节 | 绕过 |
|---|---|---|
| `IsDebuggerPresent` / `CheckRemoteDebuggerPresent` | 读 PEB.BeingDebugged | hook 返回值 0；或直接改 PEB（ScyllaHide 自动） |
| PEB 标志位（x64） | `BeingDebugged` = PEB+0x02；`NtGlobalFlag` = PEB+0xBC（正常 0，调试时常见 0x70）；`ProcessHeap.Flags` = Heap+0x40；`ForceFlags` = Heap+0x44 | 全部清零；ScyllaHide / TitanHide |
| `NtQueryInformationProcess` | `ProcessDebugPort`(0x07) 非 0；`ProcessDebugObjectHandle`(0x1E) 有效句柄；`ProcessDebugFlags`(0x1F) 为 0 表示被调试（是反的） | hook `ntdll!NtQueryInformationProcess`，按 InfoClass 返回“干净”值 |
| 硬件断点检测 | `GetThreadContext` 读 `DR0–DR3` 非 0 即判调试 | hook `GetThreadContext` 清零 DR；或改用软件断点 |
| 软件断点检测 | 扫描代码里的 `0xCC`(INT3) | 用硬件断点，或定期恢复被改字节 |
| `INT 2D` / `INT 3` / `UD2` 异常把戏 | 有调试器和无调试器时执行路径不同 | 在 VEH 里统一处理，或 patch 掉指令 |
| TLS 回调 | 在 `main`/`WinMain` 之前运行反调试代码 | x64dbg 打开 "Break on TLS Callbacks"；WinDbg `sxe ld` |
| `NtSetInformationThread(ThreadHideFromDebugger, 0x11)` | 调用后线程对调试器隐形，断点和单步静默失效 | hook `NtSetInformationThread`，当 `ThreadInfoClass==0x11` 时直接 NOP |
| VEH 反调试 | 检查异常记录里的调试相关行为 | 理解并保证异常链行为一致，必要时自己接管 VEH |
| 多层/多点时序 | 多函数累计漂移 | Frida 统一替换 `GetTickCount` / `QueryPerformanceCounter` / `rdtsc` |
| Nanomite（用 INT3 替换条件跳转，由父进程处理） | 需追踪所有 INT3 handler | 重建原跳转表再 patch |
| 反虚拟机 / 反沙箱 | CPUID hypervisor 位、MAC/硬件指纹、时序、文件与注册表残留、CPU 核数/内存/磁盘 | 对应修改/隐藏；先确认是否真的触发了这条 |

Frida 绕过模板（直接可用）：

```javascript
// Windows：IsDebuggerPresent 返回 0
Interceptor.replace(
  Module.getExportByName('kernel32.dll', 'IsDebuggerPresent'),
  new NativeCallback(() => 0, 'int', [])
);

// Linux：ptrace 返回 0
Interceptor.replace(
  Module.getExportByName(null, 'ptrace'),
  new NativeCallback(() => 0, 'long', ['int', 'int', 'pointer', 'pointer'])
);

// 时序：hook clock_gettime 后在 onLeave 里改 timespec，抹平时延
Interceptor.attach(Module.getExportByName(null, 'clock_gettime'), {
  onLeave(retval) { /* 修改 timespec */ }
});
```

x64dbg + ScyllaHide 要点：Plugins → ScyllaHide → Options，勾上 PEB BeingDebugged / NtGlobalFlag / HeapFlags / NtQueryInformationProcess 全部 info class / NtSetInformationThread(HideFromDebugger) / GetTickCount / QueryPerformanceCounter，然后重启调试会话。

## 5. 决策树（按症状定位）

```
带调试器就出问题？
├─ 在 main 之前就崩 → TLS 回调 → 开 TLS 回调断点
├─ 启动即崩
│   ├─ Linux：看 ptrace(TRACEME) → LD_PRELOAD 或 NOP
│   └─ Windows：看 IsDebuggerPresent / PEB → ScyllaHide 或手改
├─ 执行一阵后崩
│   ├─ 崩点固定 → API 型：NtQueryInformationProcess / TracerPid / GetThreadContext
│   ├─ 崩点不定 → 时序型：hook rdtsc / QueryPerformanceCounter
│   └─ 一命中断点就崩 → 异常型：INT 2D/INT 3/VEH，或 SIGTRAP 放行
├─ 调试器静默失去控制 → ThreadHideFromDebugger → hook NtSetInformationThread
├─ 子进程杀父进程 → 自调试 fork+ptrace → patch fork 或同时处理两个进程
└─ 基础绕过都上了还不行 → 多层/自定义检查 → Frida 全量 hook / Qiling 全系统仿真 / 在 exit 下断回溯
```

## 6. 工具清单

| 工具 | 平台 | 作用 |
|---|---|---|
| ScyllaHide | Windows（x64dbg/IDA/OllyDbg 插件） | 自动 patch PEB、hook NtQuery*、隐藏线程、修时序 |
| TitanHide | Windows 内核驱动 | 内核级隐藏，覆盖用户态查不到的检测 |
| x64dbg | Windows | 调试 + 脚本 + 插件宿主 |
| Frida | 全平台 | 运行时 hook 任意函数、伪造时间源 |
| GDB | Linux | `catch syscall`、条件断点、寄存器修正 |
| LD_PRELOAD shim | Linux | 加载时替换 ptrace/getenv/fopen |
| Qiling | 全平台 | 全系统仿真，绕开硬件级检查 |
| PE-sieve / PE-bear 等 | Windows | 观察进程状态、dump |

## 7. 常见坑

- 先把「崩溃」和「反调试」分开：在 `ExitProcess`/`exit`/`_exit` 下断，确认是不是被检测逻辑主动退出。
- 反调试常常和反虚拟机、完整性自检（自哈希/CRC）绑在一起，改一个字节可能触发另一个；Safengine/VMProtect 这类壳不要直接改壳区字节。
- 检查可能散落在多个函数（累积时序漂移），单点补丁会失败。
- 内核级检测（驱动、CR0、句柄表）用户态工具骗不过，需要 TitanHide / 驱动 / 仿真。
- 过完反调试再谈脱壳或动态 dump，否则结果不可信。

## 8. 自检清单

- [ ] 已列出发现的每个检查点及类型
- [ ] 每个检查点都有对应的处理（hook / patch / 工具）
- [ ] 调试状态下能走到真正的业务逻辑（断点命中预期地址）
- [ ] `ExitProcess`/`exit` 不再被意外命中
- [ ] 异常流与无调试器时一致
- [ ] 记录了绕过方式，便于复现

## 9. 关联专题

- 脱壳：`re-unpacking`（L2/L3 壳常带反调试；先过这层）
- VM：`re-vm-bytecode`（反调试可能在 VM dispatcher 里）
- 符号执行：`re-symbolic-exec`（可以把反调试检查直接 hook 跳过）
- 字符串加密：`re-string-encrypt`（动态抓解密结果前先保证能断下来）

## 10. 原始资料出处

- `原始资料/anti-debug/SKILL.md`、`ANTI_DEBUG_MATRIX.md`（yaklang/hack-skills · anti-debugging-techniques）
- `原始资料/anti-debug/anti-reversing-techniques/`（wshobson/agents · anti-reversing-techniques）
- `原始资料/anti-debug/anti-analysis.md`（zhaoxuya520/reverse-skill · reverse-engineering，含 anti-VM、anti-DBI、自校验、反汇编花招等扩展）
