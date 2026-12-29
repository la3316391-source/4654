# x64dbg + ScyllaHide 反反调试与内存分析

## 工具链

- x32dbg/x64dbg（含 headless.exe），ScyllaHide 插件（dp32/dp64 + HookLibraryx86/x64.dll + scylla_hide.ini）。
- ScyllaHide 关键配置：`PebBeingDebugged=1`、`PebHeapFlags=1`、`PebNtGlobalFlag=1`、`NtQueryInformationProcessHook=1`、`NtQuerySystemInformationHook=1`、`KiUserExceptionDispatcherHook=1`、`RemoveEPBreak=1`（移除 entry 断点，避免挡住脚本）。

## headless 脚本要点

- 启动：`headless.exe -workingDir <目录> -cf <脚本.gs> [-c <初始命令>]`。
- 脚本命令：`init "exe", "", "目录"`、`bp MessageBoxW`、`SetBreakpointCommand MessageBoxW, "scriptcmd call <label>"`、`run`、`log`、`StopDebug`、`ret`。
- `run` 是同步阻塞，遇到异常（int3/单步）会暂停；需多次 run 或开启异常忽略以穿透反调试。
- 日志里 `[STATE] paused/running/stopped`、`First chance exception on <addr>`、`INT3 breakpoint` 用于判断进程状态。
- 加壳程序「调试器下静默退出、不弹窗」说明反调试未完全绕过，检查 ScyllaHide 配置与 HookLibrary 是否就位。

## 内存 dump 与栈回溯

- 用 [scripts/mem_dump.py](../scripts/mem_dump.py) 枚举进程已提交区域并 dump 到文件，带基址映射。
- 读 32 位进程上下文用 `Wow64GetThreadContext`；CONTEXT 结构体注意：调试寄存器是 Dr0~Dr3,Dr6,Dr7（6 个），不是 8 个，否则 Eip/Esp 偏移错位 8 字节。
- EBP 链回溯在加壳代码处可能断裂（非标准帧），返回地址落在加密区时反汇编为乱码，说明该处是数据/未解密，不是真实代码。

## 定位授权检查的实操顺序

1. 先静态扫描字符串，确定「验证失败/成功」文案的位置。
2. 动态断 MessageBoxW，断下后沿栈找业务代码调用点。
3. 若业务代码加密，先在明文段找「已解密代码块」（连续可反汇编、含 call/ret 的比例高），再结合 xref 定位。
4. 找到「失败→弹窗退出」的跳转后，patch 为强制走成功分支。

## 提权注意

- 目标若 `requireAdministrator`，调试器与脚本都要提权（`Start-Process -Verb RunAs`）；非管理员读管理员进程内存会 OpenProcess 失败。
- 反复启动加壳程序会反复弹授权窗，尽量一次调试到位，避免打扰用户。
