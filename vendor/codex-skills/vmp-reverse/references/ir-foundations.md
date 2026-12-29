# P-code 与 varnode：VMP 还原的 IR 底座

> 来源：「用 P-code 做 VMP 还原：一份实战向的 IR 入门」（看雪 292911）+「基于 Trace 的 VMP 还原实践文档」（看雪 293002）
> 本机实测环境：pypcode 4.0.0 / keystone 0.9.2 / z3 5.1.0（差异处已标注）

## 1. 为什么 VMP 场景需要 IR

还原 VMP 时恶心你的三件事：

- handler 长得都差不多、语义却完全不同，一个个抠汇编抠到吐血
- 寄存器被反复复用：`x10` 上一条是「源值」、下一条是「临时」，纯看汇编得脑内记账
- 想知道「这个值从哪来、又流到哪去」，汇编里全是隐式的，追两步就断

P-code 解决的就是这三件：

1. **一条汇编变成若干条语义单一的微操作**（`COPY` / `LOAD` / `INT_ADD` …），没有隐式副作用
2. **每个值都有名字**（varnode），寄存器重命名、内存别名、条件码全被显式化
3. **def-use 是现成的** —— 每个 varnode 谁定的、谁用的，一目了然

第三条最值钱：它本身就是一张 DFG 骨架。所以对 VMP 来说 P-code 不是"锦上添花的可视化"，而是**把"读汇编"换成"查图"**。

实测（`x23` 上的 `ldr w9, [x23]`，pypcode 4.0.0）：

```
IMARK    in=[ram[0x2e87e8:4]]
COPY     unique[0xc700:8] = register[0x40b8:8]         ; x23 → 临时
LOAD     unique[0x48f00:4] = *(ram)unique[0xc700:8]    ; 用临时当地址去读
INT_ZEXT register[0x4048:8] = zext(unique[0x48f00:4])  ; 零扩展回 x9
```

**一条汇编，四条 P-code。** 同理 `add w9, w9, #1` 会炸出 7 条（多出来的全是 flags：carry / scarry / negative / zero）—— 这就是"隐式副作用被显式化"的意思：汇编里你看不出 `add` 顺手改了 NZCV，P-code 里它明明白白写在流上。

## 2. PcodeOp 与 varnode

每个 `PcodeOp` 三样东西：

```python
op.opcode   # 操作标签，op.opcode.name 拿名字
op.output   # 输出 Varnode（可能为 None，如 STORE / BRANCH）
op.inputs   # 输入 Varnode 列表
```

常见 opcode：

| 类别 | 例子 |
|---|---|
| 搬运 | `COPY` |
| 算术/逻辑 | `INT_ADD` `INT_MULT` `INT_LEFT` `INT_AND` `INT_XOR` |
| 比较 | `INT_EQUAL` `INT_SLESS` `INT_LESS` |
| 扩展/截断 | `INT_ZEXT` `INT_SEXT` `SUBPIECE` |
| 内存 | `LOAD` `STORE` |
| 控制流 | `BRANCH` `CBRANCH` `BRANCHIND` `CALL` `CALLIND` `RETURN` |
| 边界 | `IMARK` |

**任何输入输出都是 varnode**（没有"操作数"这种模糊概念），一个 `(space, offset, size)` 三元组：

```python
vn.space.name   # 'register' / 'unique' / 'ram' / 'const'
vn.offset       # 空间内的偏移，含义随 space 变
vn.size         # 字节长度
```

### space 决定 offset 是什么（核心表）

| space | offset 含义 | 实战意义 |
|---|---|---|
| `register` | 寄存器在 register space 的偏移 | **真实世界的输入**，值来自 CPU / trace |
| `unique` | 指令内部临时值，SLEIGH 顺序分配 | **中间价**，编译器生成的临时变量 |
| `ram` | 内存地址 | 内存里的东西 |
| `const` | **常量值本身** | 已知的确定值 |

`const` 的 offset 就是值本身 —— `const[0x30:8]` 的意思就是「这里有个 0x30」，它不指向任何存储。

表示法：`register[0x40b8:8]` / `unique[c700:8]` / `ram[0x794d9af5c8:8]` / `const[0x30:8]`。

### 按 offset 认寄存器（本机实测复现）

```
x23  0x40b8  8        w23  0x40b8  4
x24  0x40c0  8        x25  0x40c8  8
x8   0x4040  8
```

`x23` 与 `w23` **offset 完全相同，只有 size 不同**。这是所有「按 offset 认寄存器」写法的根据，也是「按名字认会漏」的原因。
全部寄存器表：`ctx.getAllRegisters()` 返回 `dict[Varnode] -> name`（pypcode 4.0.0 的行为；key 是 Varnode 对象，不是元组）。

## 3. 三个必踩的坑（实测确认）

### 3.1 IMARK：指令边界藏在流里

pypcode 译每条指令时会在流里**先插一个 `IMARK`**，它的输入就是被译指令的地址：

```
IMARK    in=[ram[0x2e87e8:4]]
```

`PcodeOp` 本身**不携带地址**，你拿到的是一整条打平的流。想知道「这条 op 属于哪条汇编」，唯一依据就是 IMARK：

- `IMARK` 不入业务逻辑，只用来切边界
- 它后面直到下一个 IMARK 之间的真实 P-code，都属于这条指令
- A64 定长 4 字节 → **每条指令恰好一个 IMARK**（`nop`/`hint` 是「一个 IMARK + 零条 op」）

### 3.2 LOAD / STORE 的第一个输入不是地址

```
LOAD  out=unique[0x48f00:4]  in=[const[0x55f832482340:8], unique[0xc700:8]]
                                      ^^^^^^^^^^^^^^^^^^^   ^^^^^^^^^^^^^^^
                                      空间标记（随机）        这才是地址
```

第一个输入是 pypcode 的「地址空间标记」常量，值是 ram 空间基址，而且**每个 `Context` 构造时随机化**（实测 0x55f832482340）。真正的地址是第二个输入：

```python
addr  = op.inputs[1]        # LOAD / STORE 都是
value = op.inputs[2]        # STORE 才有
```

不处理这个的话，跨进程重跑一遍所有第二代 IR 全对不上。**处理办法：归一成 0**（`pcode_lift.py` 已内建）。

### 3.3 unique 的 offset 会被复用

`unique` 的生命周期**只在单条指令内**，SLEIGH 会复用编号。实测（同一块 handler 内）：

```
; ldrb w10, [x8, #0x8]
INT_ADD  unique[0xbc00:8] = x8 + 0x8
; ldrb w13, [x8, #0x9]        ← 另一条指令
INT_ADD  unique[0xbc00:8] = x8 + 0x9    ← 同一个 offset，值完全无关
```

**跨指令不能按 unique 的 offset 认「同一个值」。** 写数据流分析时的隐蔽坑：想着"先把整个流扫一遍，回头再统一分类"，回头那一格早被后面的指令覆盖了。**要分类就在扫的过程中分类。**

## 4. 折叠：把 register 踢进 const

概念一句话：**折叠 = 把 varnode 从 `register` space 踢到 `const` space**。

```
折叠前：  register[0x40b8:8]          ; 这是「x23」，值未知
折叠后：  const[0x7853c7e1dc:8]       ; 这是「0x7853c7e1dc」，值已知
```

值从哪来？**从 trace（动态执行）来，不是 P-code 自己算出来的。**

两个概念别混：

- **替换**：源 varnode 换成 trace 里的常量值
- **常量折叠**：代数化简，能算的算出来，中间 unique 变死代码消掉

顺序是「**先折输入，再化简**」—— 因为 unique 的值 trace 不记，只能靠输入折成常量之后化简掉。

例：

```
原始汇编：  madd x10, x12, x11, x10
read 列：   {X12: 0x0, X11: 0xdec, X10: 0x794d9af5c8}

第一代（纯 SLEIGH）:  x10 = (x12 * x11) + x10
第二代（折三个源）:   x10 = (0x0 * 0xdec) + 0x794d9af5c8 → 0x794d9af5c8
```

### 折叠的边界就是 trace 给了啥

| trace 给了 | 能折什么 |
|---|---|
| 读列（源寄存器值） | 折源 |
| 写列（目标寄存器值） | 折目标 |
| 内存地址 → 值 | **没记** —— LOAD/STORE 折不了「这地址里是啥」，只能靠输出寄存器已知后**反向折** |

两个已知的洞，动手前先有心理准备：

1. **flags / NZCV 不记**。`cmp` 的写列空，`csel` 的读列不含 NZCV。凡靠条件码穿透的控制流（`cbz` / `tbz` / `csel`），到这里会断。
2. **内存地址 → 值不记**。追控制流够用，追内存 key 不够。

## 5. 影子轨道：两代 IR，同源同 varnode

- **第一代** = 原始汇编 → SLEIGH → P-code。语义完整的"真身"，静态骨架，不产值。
- **第二代** = 第一代 + trace 值 → varnode 折叠 → P-code。带具体值的"影子"，做向导、做穿透。

关键认知：值来自 trace（动态执行），**不是第一代自己算出来的**。第一代不执行不产值，只回答"这段指令长啥样"；trace 回答"这次跑起来值是啥"。

**对齐（影子身份）**：两代从同一批字节、同一套 SLEIGH 提升，unique varnode 对同一条指令的分配是确定性的，所以共享同一套 varnode 命名空间。影子身份靠这个，不靠"两代汇编都合法"。**PC 锚点用 RVA（trace 第三列），不能用绝对地址**（ASLR 漂移）。

**实现要点**：自己解析并构造原有 P-code 结构字典（整个 handler 作为一个列表，列表内是字典），把实际值记录进字典内，后续算法基于这个字典进行 —— 这样既不影响原有骨架，又带上了具体值。

### varnode 红利

SLEIGH 白送寄存器重命名 + 值编号。汇编里 `x10` 复用、内存别名、条件码这些最脏的隐式数据流，提升时全部显式化，每个值一个 varnode，跨指令 def-use 现成。这条 def-use = DFG 骨架，直接接「DFG + 反向污点」那一套。

**所以 P-code 不是"任意的"** —— 换个没有 varnode / 显式 def-use 的 IR，这层得自己重写。

## 6. 在 varnode 层追锚点（不是指令层）

这是本主题里最值钱的一次认知修正：

> 在汇编层看，「读 IP 的是这条 `ldr`，它引用了 x23」；
> 在 P-code 层看，「x23 是一条 `COPY` 的源，真正读内存那条 `LOAD` 的地址是个 unique」。
> 想顺着寄存器找人，必须在 varnode 这一层追，不能在指令这一层认。

**前向标记**（一趟就行，P-code 是 SSA 序，def 先于 use）：

```
种子：  register[0x40b8]  →  记上「ip」这个色

普通 op  ：输出继承所有输入的色（并集）；输入全无色就清色（寄存器被重新赋值了）
LOAD     ：地址有色 ≠ 读出来的值有色 —— 把地址的色换成「值」色（ip → ipval）落到输出
STORE    ：不产值，但地址/值的色要在扫到时就记下来
```

跑完之后手上就有（实测复现，见 `scripts/varnode_anchor.py`）：

| 判定 | 含义 |
|---|---|
| `LOAD` 地址带 `ip` 色 | 读 IP |
| `STORE` 地址带 `ip` 色 | 写 IP，`inputs[2]` 就是新 IP |
| `LOAD` 地址带 `regf` 色 | 读虚拟寄存器 `regs[idx]` |
| `STORE` 地址带 `regf` 色 | 写虚拟寄存器 |
| `LOAD` 地址带 `table` 色 | 尾巴那次 dispatch |

再补一句**按 offset 别按名字**：`x23` 和 `w23` 的 offset 都是 `0x40b8`，只有 size 不同。按名字认，`w23` 就被漏了；按 offset 认，两个视图自动归到同一个槽。

### 从数据里看出来的三件事（实测分布）

全量 trace 跑一遍，普通 handler 的 IP 变化量分布：

```
step=+1    22208 条      ; 顺序落下一个 slot
step=+3    13170 条
step=+4     4650 条      ; 一条 VM 指令占 4 个 slot
step=+5     1834 条
step=-10    1085 条      ; 负数 = 条件跳转
step=-23     772 条
```

反直觉的点：

- **`step=+1` 连一半都不到。** 原以为「一条 VM 指令 = IP+1」，实际大量指令占 3~6 个 slot。**IP 是 slot 下标这件事，是从数据里看出来的，不是猜出来的。**
- **负数就是跳转。** 抽到一条 `CMP/BEQ`，`pre=17, post=6, step=-11`，而它的 `CSEL` 选出来的 offset 是 `-12`，`-12+1 = -11` —— 语义立刻对上，比读汇编快得多。
- **同一个 handler 在不同 VM 调用里，锚点寄存器的值不一样**（实测 `0x7853c6aefc` 与 `0x7853c7e1dc`，ctx 分配位置不同）。**所以按寄存器值认锚点行不通，必须按 offset。**

### 一条 handler 走读的产物（骨架四句话）

```
VM 的 IP 在 [x23]（x23 = ctx+0xC）
VM 的寄存器文件在 [x24 + idx*8]（x24 = ctx+0x6070，32 个 8 字节槽）
handler 表在 [x25 + opcode*8]（x25 固定）
每条 VM 指令 0x30 字节，操作数在记录内偏移 +0x8 / +0x9 / +0xA
```

这四句话就是整个 VM 的骨架，剩下 1580 个 handler 全是在这个骨架上换算法。

## 7. 取 P-code 的正确姿势（pypcode 版）

pypcode 吃的是**机器码**，不是汇编文本。明文汇编要先用 keystone 编一遍：

```python
import keystone, pypcode
ARCH = "AARCH64:LE:64:v8A"          # SLEIGH 规范名
ks = keystone.Ks(keystone.KS_ARCH_ARM64, keystone.KS_MODE_LITTLE_ENDIAN)
enc, _ = ks.asm("ldr w9, [x23]")
ctx = pypcode.Context(ARCH)          # 构造成本高，只做一次
ops = ctx.translate(bytes(enc), base_address=0x2e87e8)
```

两个参数值得说：

- **`base_address`** 决定 Sleigh 译码时的指令地址，进而决定**所有 PC 相对指令**（`bl` / `adr` / 字面量 `ldr`）算出来的目标常量。trace 里给的是模块偏移（RVA），喂进去才能还原出真实的调用目标；不给就是 0，目标全错。**它只对第一条指令一定对** —— 把不连续的指令拼成一块喂进去，后面的就都歪了（`pcode_lift.py` 因此对带地址的输入逐行单独提升）。
- **`ctx` 是重家伙**（实测构造 ~50ms，`translate` <1ms），几万条指令的循环里反复构造会死得很难看。

> 实测补充：keystone 0.9.2 的 AArch64 停在 v8.0，ARMv8.1 的 LSE 原子指令（`casal` / `ldaddal` 之类）一条都不认 —— **一条编不出来就会带崩整块**。要么退回 `llvm-mc -show-encoding` 取编码，要么逐条编译、编不动的走兜底。pypcode 那边是认这些指令的，拿到字节就能正常译。

## 8. IDA 侧的等价通道（microcode）

不想装 pypcode、或要在 IDA 生态里闭环时，Hex-Rays 的 microcode 是同一层级的东西（`m_*` IR），而且**每条 `minsn_t` 都带 `ea`**：

```bash
idaq -b target.bin exec "FUNC='sub_1234'
$(cat scripts/ida_microcode.py)"
```

实测（IDA 9.4，ELF x86-64）：`gen_microcode(mba_ranges_t)` 可直接拿到 `mba_t`，`mba.qty` 是块数，逐块 `mb.head` → `ins.next` 遍历，`ins.dstr()` 给文本，`ins.ea` 给地址。

```python
import ida_hexrays, ida_funcs, ida_range
rng = ida_hexrays.mba_ranges_t()
rng.ranges.push_back(ida_range.range_t(f.start_ea, f.end_ea))
mba = ida_hexrays.gen_microcode(rng, None, None, ida_hexrays.DECOMP_NO_WAIT)
mb  = mba.get_mblock(1); ins = mb.head
while ins: print(hex(ins.ea), ins.dstr()); ins = ins.next
```

**用途**：与 P-code 互证（同一段指令两个 IR 说法一致 → 可信度提升）；VMP handler 上 `decompile` 常常直接失败，但 microcode 通常还能生成。

**注意**：microcode 是 IDA 自己的前端，混淆严重时同样可能退化。退化时退回 `disasm` + pypcode 提升这条路。
