---
name: fusion-anti-cheat-bypass
description: 反作弊与防护对抗：用户态/内核/驱动/DMA 外挂的检测面、句柄与模块隐藏、手动映射、syscall/ETW/AMSI、调试器与虚拟机检测对抗、内核驱动映射、完整性校验、硬件断点、自检与稳定性验证。配合 fusion-game-cheat 用于外挂隐藏和反作弊研究。
---

# 反作弊与防护对抗工作流

目标：在指定游戏/保护版本和系统环境里，找出被检测点并给出最小、稳定、可回滚的隐藏/对抗方案。先做“检测基线”，再做改动；所有改动记录来源、版本、风险和恢复方式。

## 1. 检测面盘点

| 层 | 常见检查 | 观察方式 |
| --- | --- | --- |
| 进程 | 进程列表、父进程、命令行、窗口标题/类名、启动时间、签名 | Process Explorer、WMI、ETW、驱动回调 |
| 模块 | 模块枚举、数字签名、路径、PEB、加载顺序、VAD | Process Hacker、PE-sieve、EnumProcessModules |
| 句柄 | OpenProcess 句柄、权限、重复句柄、驱动句柄 | Handle、Process Hacker、内核回调 |
| 线程 | 线程数量/起始地址/栈、APC、远线程、硬件断点 | WinDbg、`!thread`、x64dbg |
| 内存 | 私有执行页、异常保护、代码页完整性、调试寄存器 | VMMap、PE-sieve、Moneta、x64dbg |
| 调试/VM | PEB BeingDebugged、NtQueryInformationProcess、时序、CPUID、设备名、驱动/服务、MAC/磁盘 | x64dbg 插件、VM 专用检查工具 |
| 用户态 Hook | ntdll/内核回调、ETW/AMSI、syscall stub 完整性、inline hook | PE-sieve、HollowsHunter、自写 checksum |
| 内核 | 驱动列表/签名/路径、回调、SSDT、PatchGuard、HVCI、DSE | WinDbg、System Informer、驱动工具 |
| 行为 | 输入模式、瞄准轨迹、统计异常、截图、服务端心跳 | 日志、回放、statistics |
| 网络 | 心跳、遥测、模块/系统指纹上报 | PCAP、TLS 解密、代理 |
| 硬件/DMA | PCIe 设备、IOMMU、FPGA、内存时序 | 设备管理器、驱动日志、硬件测试 |

先记录基线：系统版本、保护版本、游戏版本、进程名、模块列表、驱动列表、是否开启 HVCI/测试签名/安全启动。一次只改一个变量，保存改动前后的检测结果。

## 2. 用户态隐藏

- **句柄最小化**：只在需要时 `OpenProcess`，用完关闭；避免 `PROCESS_ALL_ACCESS`；枚举/重复句柄可能暴露，考虑按需打开/句柄剥离（内核回调或驱动）。
- **模块隐藏**：手动映射（无 `LoadLibrary` 模块记录）、PEB `InLoadOrderModuleList` 摘链、私有可执行内存、避免显眼导出表/字符串；同时处理 CFG/CET、内存属性（RX/RW 切换）与卸载。
- **线程/注入**：减少远线程特征；`QueueUserAPC`/线程劫持/早期注入；线程起始地址落在合法模块（必要时 call stack spoof）；避免可疑 `CreateRemoteThread` 调用链。
- **调试器检测**：ScyllaHide/TitanHide/HyperHide 及 x64dbg 插件；处理 `NtQueryInformationProcess`、`NtSetInformationThread`、PEB、`NtQuerySystemInformation`、硬件断点、时序差、窗口/类名/进程名；不要只改一个标志。
- **syscall**：stub 直接 syscall/间接 syscall、syscall 号解析、`Hell's Gate/Halo's Gate`、unhook ntdll；验证系统调用参数与返回、处理 WoW64/x86 和不同 Windows build。
- **ETW/AMSI**：如果保护依赖 ETW/AMSI 遥测，评估用户态 provider 关闭/补丁的影响和可恢复性；仅在测试环境验证，记录补丁字节和目标模块版本。
- **内存页**：私有可执行页容易被 VAD/PE-sieve 发现；考虑模块空洞、合法模块段、代码洞穴、RX 映射和线程栈伪装。必须检查 CFG 和内存扫描工具是否仍能识别。

## 3. 调试器/VM 检测对抗

```text
PEB.BeingDebugged / NtGlobalFlag
NtQueryInformationProcess(ProcessDebugPort/Flags/ObjectHandle)
NtQuerySystemInformation(SystemKernelDebuggerInformation)
NtSetInformationThread(ThreadHideFromDebugger)
CheckRemoteDebuggerPresent
Timing: QueryPerformanceCounter / rdtsc
Hardware breakpoints: DR0-DR7 / exception behavior
CPUID hypervisor bit, hypervisor vendor leaf
Registry/device/disk/BIOS strings, MAC prefix, GPU name
```

- 逐项验证：用一个小脚本/工具先检测“是否被识别”，再改；改完复测并检查是否引入崩溃/不稳定。
- 虚拟机检测对抗：VMware/VirtualBox/KVM/Hyper-V 的设备、服务、驱动、注册表、CPUID、时序、MAC、磁盘序列号；使用 VM 时启用嵌套虚拟化和硬件直通前先建立“检测基线”。
- 反-反调试：ScyllaHide、TitanHide、HyperHide、自定义驱动处理调试寄存器与查询；注意这些工具本身也是检测特征。

## 4. 内核、驱动与 DMA

### 内核驱动

- 能力：句柄权限、对象回调、进程/线程/模块枚举、内存读写、物理内存映射、隐藏驱动、保护通信端口。
- 常见组件：[mrexodia/TitanHide](https://github.com/mrexodia/TitanHide)、[HoShiMin/Kernel-Bridge](https://github.com/HoShiMin/Kernel-Bridge)、[hfiref0x/KDU](https://github.com/hfiref0x/KDU)、[DarthTon/Blackbone](https://github.com/DarthTon/Blackbone)、[TheCruZ/kdmapper](https://github.com/TheCruZ/kdmapper)、[btbd/modmap](https://github.com/btbd/modmap)、[SysWhispers2](https://github.com/jthuraisamy/SysWhispers2)/[SysWhispers3](https://github.com/klezvirus/SysWhispers3)。
- 映射与加载：利用合法/易受攻击驱动（KDU）或脆弱驱动加载；处理 DSE、HVCI、PatchGuard、驱动签名、CI 策略；先确认目标系统 build 和补丁，避免把“在旧 build 成功”当作通用。
- 驱动通信：设备名/符号链接、IOCTL 校验、调用者验证、指针检查；测试非法输入，防止暴露可被保护利用的接口。
- PatchGuard/HVCI：绕过/禁用会带来不稳定和蓝屏；优先寻找用户态可完成的最小方案或 DMA 方案，记录系统恢复方法。

### DMA

- 硬件：PCILeech/FPGA（[ufrisk/pcileech](https://github.com/ufrisk/pcileech)、[pcileech-fpga](https://github.com/ufrisk/pcileech-fpga)）、[MemProcFS](https://github.com/ufrisk/MemProcFS)；第二台机器读取物理内存并在独立屏幕绘制。
- 问题：IOMMU/VT-d、内存加密、PCIe 访问权限、固件签名、游戏反 DMA 检测；需要实际硬件验证，模拟结果不能当通过。
- 软件接口：物理内存枚举、进程/模块/虚拟地址翻译、句柄最小化；记录固件版本、硬件型号、驱动版本和失败日志。
- DMA 参考：[DC2-DMA](https://github.com/KEV0143/Direct-memory-access-CS2-DMA)、[csgo-dma-overlay](https://github.com/slack2450/csgo-dma-overlay)、[DMA-CFW-Guide](https://github.com/Silverr12/DMA-CFW-Guide)。这些是研究参考；硬件/固件许可与地区规则自行核对。

## 5. 完整性、Hook 与回调检测

- 代码页完整性：比较磁盘文件与内存映像、函数头字节、导入/导出表；保护可能检查 ntdll/kernel32/游戏模块。改动前保存原始字节；恢复时按模块版本还原。
- inline hook：检测前后 5/12 字节、跳板是否落在非模块页；可使用 trampoline 位于合法模块或硬件断点，注意 CPU 缓存与指令对齐。
- 回调枚举：进程/线程/对象回调、minifilter、ETW provider；驱动应清理回调，卸载时 `FltUnregisterFilter`/注销通知。
- 句柄/内存扫描自测：PE-sieve、HollowsHunter、Moneta、Process Hacker、VMMap、API Monitor、x64dbg；把结果记录为“检测矩阵”，不要只看保护是否弹窗。

## 6. 稳定性与验证

1. 版本矩阵：Windows 10/11 build、HVCI/安全启动开/关、虚拟机/物理机、不同 CPU/GPU。
2. 操作矩阵：启动→注入→游戏对局→切换地图→退出；运行 30 分钟以上观察掉帧/崩溃/句柄泄漏。
3. 崩溃处理：自动保存 dump（`MiniDumpWriteDump`/WER），记录模块列表和偏移；驱动/内核改动先在 VM/快照验证。
4. 回滚：驱动卸载、回调注销、Hook 恢复、服务删除、测试签名关闭、系统快照恢复。
5. 交付：检测面表格（检测项/原状态/改动/复测）、注入器/驱动接口、测试日志、已知失败模式和限制。

需要具体游戏内存/ESP/aimbot 实现时加载 `fusion-game-cheat`；需要通用 EDR/AMSI/内核绕过细节时加载 `edr-bypass-re` 和 `fusion-defense` 作为蓝队对照；需要调试/驱动分析加载 `fusion-reverse-engineering`。
