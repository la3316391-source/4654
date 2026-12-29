# 相关工具：三个公开项目的定位、判据与缺口

> 本机实测（2026-09-28）：仓库元信息、README、目录结构、关键头文件与分类器源码都读过。
> 结论按「能直接用 / 能借鉴 / 我这边缺」三类落笔，不做客套比较。

## 1. VmpHelper — `fjqisba/VmpHelper`（412★，仍在维护）

**是什么**：IDA 插件（`Revampire.dll` + 内置 Ghidra 目录），`an ida plugin used to decompile vmp`，
**只支持 VMP 3.5 x86（32 位）**。用法是纯 GUI：在 VM 入口右键 `Mark as VmEntry`，
再在另一边 `Execute Vmp 3.5.0`，输出一张 handler 流程图。

**实现（读目录得来）**：

| 文件 | 作用 |
|---|---|
| `src/VmpCore/VmpBlockBuilder.cpp`（**43 KB**） | 核心 handler 模式匹配器（`tryMatch_*` 系列） |
| `src/VmpCore/VmpTraceFlowGraph.cpp`（11 KB） | 按 `BRANCHIND` / `RETURN` 切分执行流 |
| `src/VmpCore/VmpUnicorn.cpp` | Unicorn 模拟执行 |
| `src/Ghidra/*` | **整套 Ghidra decompiler 源码**编进插件（`coreaction.cc` 就有 240 KB） |

即：**Ghidra 反编译引擎 + Unicorn 模拟 + 自写 VMP 模式匹配**，与我们的路子同源
（我们用 pypcode，也是同一份 SLEIGH）。

**能用**：如果手上样本是 **32 位 VMP 3.5**，这是现成的、带 GUI 的选项 —— 不用自己写一行。

## 2. DisassembleVmp — `1034063174/DisassembleVmp`（x86-64 分析引擎）

**是什么**：`VMProtect 虚拟化分析引擎`，x86-64 专用，Windows。架构：

```
libsla/      Ghidra Decompiler C++ 源码（Sleigh 翻译引擎）
engine/      vmp_analyzer.cpp / vmp_classifier.cpp(34KB) / vmp_dead.cpp / llvm_opt.cpp / vmp_lua.cpp
plugin/      x64dbg 插件（IPC + 内存读写 + 寄存器快照）
specfiles/   Sleigh .sla 规格
```

**它的技术路线**（与本 skill 高度重合，且显式对标 VmpHelper 的 `tryMatch_*`）：

- **Unicorn 模拟执行**采集每条指令的寄存器/栈快照（`cb_code` 回调）；
- **Sleigh PCode** 语义（`sleigh.hh`），切分依据是 **`BRANCHIND`/`RETURN`**；
- **段内 def-use 链**：利用「Sleigh 的 `unique` 天然 SSA、每个只写一次」的性质建表 ——
  这正是本 skill「锚点在 varnode 层找」的同一招；
- **术语**：`vmCode_reg`（虚拟指令指针，如 `r11`）、`vmStack_reg`（虚拟栈指针，如 `rbx`）、
  `vmRegBase`（虚拟寄存器文件基址）；
- **LLVM IR 出口**：handler 序列提升 → O2 化简 → 输出等价 x86-64 汇编
  （它 README 的 demo：10 条原始指令 → 5 条等价输出，展示了常量传播、死代码消除、
  `add/sub` 抵消、`push/pop` 抵消、VMP 位运算 NAND/NOR 展开的化简）；
- **Lua 脚本引擎**：`rows[]` 表导出 `asm / bytes / mnemonic / is_junk / regs / stack / pcode /
  operands`（Capstone 结构化操作数），支持写自定义分析。

### 它的 handler 分类体系（7 类，**这是最值得抄的**）

```
vPushReg  vPopReg  vPushImm  vReadMem  vWriteMem  vLogicalOp  vExit
```

判据（读 `vmp_classifier.cpp` 注释确认）：

- `vPushReg` / `vPushImm`：溯源**目标** varnode 的 def 链；
- `vPopReg` / `vMemAccess`：溯源**源** varnode；
- `vReadMem` / `vWriteMem` 的**门卫**是关键：`必须先排除已识别为 vmStack 的 STORE，
  否则误判为 vmRegFile STORE`，并且用**精确的 `storeCount` / `loadCount` 门控**；
- `vExit`：`loadCount >= 7`；
- `updateVmReg()`：**每个 handler block 独立识别 vmCode 寄存器 offset**，全局值只在探测失败时回退。

最后一条从源码层面印证了本 skill 的实测结论：**锚点必须逐个标定** —— 不只是「每个 VM 函数」
不一样，连「同一个 VM 内不同 handler 段」都可能不一样。

## 3. vmp3-import-fix — `KuNgia09/vmp3-import-fix`（320★）

**是什么**：`Fix VMProtect3 IAT`，Windows 动态 IAT 修复器（x86/x64，测于 VMP 3.3）。
**在 OEP 处附着到进程**，重建导入表并可选 dump：

```
vmp3-import-fix.exe -p <PID> [-d] [-i ".vmp0"]
   -s  先在各段搜 call IAT 地址（默认忽略 .vmp0/.vmp1/.vmp2）
   -i  IAT 存到哪个段（不给就用 VirtualAlloc）
   -d  dump 文件并重建导入表
```

依赖 **Scylla**（`Scylla.cpp`）+ **Zydis**（反汇编）+ **Unicorn**（`unicorn_emulator.cpp`）
+ 自写 `ApiReader`（30 KB，API 名解析）与 `PeParser`（30 KB）。

**这是本 skill 缺的一环**：skill 的铁律 #8 明说「handle 地址 ≠ 导入函数，真 API 只能靠
动态绑桩或 IAT 对照」，但**没给工具**。这个项目就是那个环节的 Windows 实现。

## 对照表

| 维度 | VmpHelper | DisassembleVmp | 本 skill |
|---|---|---|---|
| 执行记录 | Unicorn 模拟 | **Unicorn 模拟** | **真机 ptrace** / unidbg |
| 语义引擎 | Ghidra 全量 decompiler | libsla（Ghidra Decompiler C++） | pypcode（同一份 SLEIGH） |
| 切分依据 | `BRANCHIND`/`RETURN` | `BRANCHIND`/`RETURN` | 间接跳转（同） |
| 锚点 | 段内 def-use + 逐段 `updateVmReg` | 段内 def-use（unique 即 SSA） | varnode 前向污点 + 逐个函数标定 |
| handler 分类 | `tryMatch_*`（VMP 3.5 操作码级） | **7 类操作码级 + 计数门卫** | **4 类定性**（普通/控制流/复合/CALL） |
| 垃圾指令 | 模式匹配排除 | **显式 `dead` 标记 + 死代码消除** | 靠 trace 折叠看出来，**无自动标记** |
| 化简/出口 | 流程图 | **LLVM O2 → 等价汇编** | 结构化 IR + 五层无损压缩（不做代数化简） |
| 等价判定 | 无 | 无 | **Z3 PROVEN / REFUTED(+反例) / FUZZED / UNVERIFIED** |
| IAT / 导入还原 | 无 | 无 | **无**（缺口，见 §3） |
| 平台 | Windows + IDA | Windows + x64dbg + ImGui | **Linux 原生 CLI**，架构无关（arm64/x86-64） |
| 脚本面 | 无 | Lua（分析结果导出） | CLI + JSON，可进 CI |
| 回归 | 无 | 无 | **37 条 selftest 断言** |

## 结论：能借鉴的、要补的、我们独有的

**要借鉴（按价值排序）**

1. **handler 分类粒度**：从「4 类定性」升级到「VMP 操作码级 + 计数门卫」。
   `vReadMem`/`vWriteMem` 靠 `storeCount`/`loadCount` 门控、`vExit` 靠 `loadCount >= 7` ——
   这类**判据细节**比自己重新摸索省几天。
2. **垃圾指令的显式标记**：`dead` 标记 + `live_loads/live_stores` 计数，可以做成
   `pcode_lift` 的一个输出列（我们在 trace 折叠里已经能看出垃圾，只差把它固化成结论）。
3. **Unicorn 模拟作为 trace 的第二通道**：不需要真机、可单步到任意点、可反复重放。
   代价是遇到 VMP runtime 的反调试/系统调用会失真 —— 所以**真机 trace 仍是一线手段**，
   模拟适合分析「已 dump 出来的 handler 区」。
4. **IAT 修复**：补上铁律 #8 缺的那件工具。

**我们独有（别跟着改掉）**

- **等价判定的「不许我觉得对」**：三个项目都没有求解器裁决环节；DisassembleVmp 用 LLVM O2
  化简后给人看，本 skill 铁律 #7 恰好警告过「O3 不是成绩单」——**化简产物 ≠ 还原产物**。
- **跨架构**：它们是 x86/x64 单线，本 skill 的 arm64 通道有完整实测。
- **LLM 上下文压缩**（五层无损编码 + roundtrip 自证）：三个项目都没有「喂模型」这一层。
- **Linux 原生 / 可 CI**：不需要 Windows、IDA、x64dbg。
- **自造样本工厂**：从 VMProtect 源码编加壳器、造已知答案的样本（见 `harness.md`）。

## 引用

- https://github.com/fjqisba/VmpHelper
- https://github.com/1034063174/DisassembleVmp
- https://github.com/KuNgia09/vmp3-import-fix
- 术语与判据的对照对象：`src/VmpCore/VmpBlockBuilder.cpp`（VmpHelper）、
  `engine/src/vmp/vmp_classifier.cpp` 与 `docs/lua-api.md`（DisassembleVmp）
