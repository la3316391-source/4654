# Handler 分类：判据表、术语对照、算法出处

`scripts/vmp_classify.py` 把「切好的 handler 段」逐个定性，输出**有类型的 VM 指令流**。
这一步以前是人的工作（读 trace、看汇编、猜这是 vPush 还是 vPop），现在是脚本的结论。

## 1. 术语对照（先统一叫法）

公开实现（VmpHelper / DisassembleVmp）与本文用同一套概念、不同叫法：

| 概念 | VmpHelper / DisassembleVmp | 本 skill | 含义 |
|---|---|---|---|
| 字节码指针 | `vmCode`（默认 `r11`） | IP / VIP | 指向 VM 指令流 |
| 操作数栈指针 | `vmStack`（默认 `rsi`） | VSP | VM 的求值栈 |
| 虚拟寄存器文件 | `vmRegFile` / `vmRegBase` | regf | 宿主寄存器值的影子存储 |
| handler 段 | `VmpNode` / `VmpHandlerSeg` | handler 块 | 一次 dispatch 到下一次 dispatch 之间 |
| 槽位 | `slot` = `(addr - vmRegBase)/8` | 同 | 某个宿主寄存器在 vmRegFile 里的位置 |

**两种 vmStack 寻址**（实测两种都存在，且可能同时出现在一个样本里）：

- `vmstack_off_reg`：`INT_ADD(rsp, off_reg)` 才是 vmStack 地址 —— `mov [rsp+rsi], val` 形态；
- `vmstack_direct_reg`：某个寄存器本身就是 vmStack 指针 —— `sub rbx, 8; mov [rbx], val` 形态。

## 2. 分类判据表（匹配顺序不能换）

| 类型 | 判据 | 备注 |
|---|---|---|
| `vPopReg` | vmRegFile STORE + vmStack LOAD | 从操作数栈弹出，写回宿主寄存器 |
| `vPushReg` | vmStack STORE + vmRegFile LOAD | 把宿主寄存器的值压入操作数栈 |
| `vPushImm` | vmStack STORE + vmCode LOAD，且**无** vmRegFile LOAD | 把字节码里的立即数压栈；`imm` 一栏就是那个常量 |
| `vReadMem` | **语义 stores == 1 且 语义 loads == 3** | 从宿主内存读，结果压栈 |
| `vWriteMem` | **语义 stores == 2 且 语义 loads == 2** | 弹栈写入宿主内存 |
| `vLogicalOp` | 无 vmStack 参与 + vmRegFile STORE + vmRegFile LOAD ≥ 2 | ADD/NAND 之类二元运算 |
| `vExit` | `live_loads >= 7` 且 `live_stores == 0` | 一连串 pop 恢复寄存器后 ret |

顺序为什么不能换：`vPopReg`/`vPushReg` 段里**也**含 vmRegFile 访问，先跑它们才能把
`vMemAccess` 的计数门卫留给真正的内存访问段。

### 两个关键「门卫」

**第一个：语义 STORE/LOAD 的定义。** 计数不是数 STORE/LOAD 指令条数，而是只数
**地址溯源到 vmStack / vmCode** 的那些：

- 语义 STORE：目标地址追溯 → `is_vmstack_addr` 或 `from_vmstack`
- 语义 LOAD：地址追溯 → `is_vmstack_addr` / `from_vmcode` / `from_vmstack`

**第二个：先排除 vmStack，再判 vmRegFile。** vmStack 与 vmRegFile 的运行时地址可能相邻，
一个 vmStack 的 STORE 会落进 vmRegFile 的窗口里 —— 不先排除就会把它误判成 vmRegFile 的
写，于是 `vPushImm` 变成 `vPushReg`、`vPushReg` 变成 `vPopReg`。实测把这条判据放宽
（「任何非 rsp 的寄存器都算 vmStack」）时，`vPopReg`/`vPushReg` 会飙到全部段的 77%，
而真正的 `vMemAccess` 一个都出不来。

同理，`is_vmstack_store/load` 的寄存器分支要求**已知的 vmStack 指针寄存器**才算命中，
不能靠「非 rsp 即 vmStack」蒙。

## 3. 自动锚点探测（冷启动）

三件事都要自己从 trace 里长出来，不靠猜常量：

- **vmRegBase**：初始化段（第一个 `CALL` 之后、第一个 `BRANCHIND`/`RETURN` 之前）里，
  收集所有 STORE 的槽地址，取**密度最高**的 20*8 窗口起点。实测这一段的 `live L/S`
  是 16/29 —— 把 16 个 GPR 存进 vmRegFile 的痕迹。
- **vmCode**：统计「经常作为 LOAD 地址、且**运行值落在代码页里**」的寄存器。判据是
  「值 ∈ trace 出现过的地址页集合」—— 字节码指针必然指向执行过的代码页，栈指针和
  vmRegFile 指针都不会。这比「远离栈」之类的相对判据硬得多。
- **vmStack**：统计「经常作为 STORE 目标基址」的寄存器。x86 的复杂寻址在 SLEIGH 里
  铺成多层 `unique`，所以必须**递归展开地址表达式**收集寄存器，只看一层会漏。

`--vmcode` / `--vmstack` / `--vmreg-base` 可手工覆盖；脚本同时打印候选排名（含命中次数），
人工核对一眼就能看出探测对不对。

**逐段探测 vmCode**：`detect_seg_vmcode` 对**每个 handler 段**单独探测字节码寄存器，
全局值只在探测失败时回退。实测与公开实现都指向同一结论 —— 连同一个 VM 内部，不同段
承载字节码指针的寄存器都可能是不同的。

## 4. 死代码消除

VMP 的 handler 里绝大部分是垃圾指令，不消除的话每个段都长得差不多、分类判据全被稀释。
实现的是经典的两段式：

1. **段内反向活跃性**：初始活跃集是**全部 16 个 GPR**（handler 出口必须保证所有通用
   寄存器一致，不论后续是否用到），EFLAGS 不预设；`STORE`/`BRANCH`/`BRANCHIND`/
   `CALL`/`RETURN` 之类有副作用的 op，其输入全部记活。
2. **RuleVmpEarlyRemoval**：清理 flag 副作用造成的假活跃。场景是
   `u = XOR r11, rax` / `r11 = COPY u` / `ZF = EQUAL u, 0` —— 反向扫描后 `u` 因 ZF 而活跃，
   于是 XOR 存活并把 r11 拉进 live，可 r11 的 COPY 明明已经死了（下游被覆盖）。
   修法：若某个 dead 的 `COPY(register = unique)` 的 unique，其存活消费者**全是 flag op**，
   就把这些 flag op 与 unique 的生产 op 一并标死，并撤销它们拉活的输入。

两个实现细节值得记住：

- 活跃性的身份键**忽略 size**（`r11b`/`r11d`/`r11` 是同一个东西），与 Ghidra 的 varnode
  heritage 一致。注意这与 `pcode_lift` 的折叠身份（`(space, offset, size)`）**不同**，
  两处不能混用。
- trace 已经告诉我们 CBRANCH 走了哪条路，所以 `ignore_eflag` 模式下**不传播 flag 输入**，
  否则会凭空拉活一大堆 flag 链。

## 5. 参考实现与授权

判据链参考了下面两个公开项目，**代码全部是独立 Python 实现**（原实现为 GPL-3.0，
本 skill 为 MIT，只借鉴方法与判据，未复制代码）：

- `1034063174/DisassembleVmp`（GPL-3.0）：`engine/src/vmp/vmp_classifier.cpp`、
  `vmp_dead.cpp`、`vmp_analyzer.cpp`。它的注释显式对标 VmpHelper 的 `tryMatch_*`。
- `fjqisba/VmpHelper`：`src/VmpCore/VmpBlockBuilder.cpp` 的 `tryMatch_*` 全集比
  DisassembleVmp 的 7 类更细（还有 `vRdtsc`/`vCpuid`/`vCheckEsp`/`vJunkCode`/
  `vCopyStack`/`vJmpConst`/`Mul`/`Div` 等），限于 VMP 3.5 x86。

逐项对照与可借鉴清单见 `related-tools.md`。

## 6. 已知边界

- 分类粒度到「7 类 + 槽位/寄存器/立即数」。`vRdtsc`/`vCpuid`/`vCheckEsp`（反调试类）
  与 `Mul`/`Div` 尚未细分，会落到 `unknown`。
- x86-64 的判据已实测；aarch64 的常量偏移（`RSP_X86`、`GPR_OFFS`）需要按架构补全，
  脚本里留了 `GPR_OFFS_ARM` 但 vmStack/vmCode 探测的判据还是 x86 假设。
- 段切分用「间接跳转 + 同址重复」；循环回头切出的残段（`--min-insns` 以下）标为
  `(fragment)` 不计入统计，它们是同一套 handler 的重复执行痕迹，不是新类型。
