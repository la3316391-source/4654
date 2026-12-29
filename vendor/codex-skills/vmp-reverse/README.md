# vmp-reverse

一个把「看不懂的 VMP 跳转」变成「可读、且被求解器验证过的语义」的工作流。
它是 [DeepSeek Harness](https://github.com/) 的一个 skill，同时也能当纯命令行工具链单独用。

适用于 **VMProtect / 自研 VM / 线程化解释器** 保护的 x86-64 与 ARM64 二进制：
定位 dispatcher、按执行流切 handler、把 handler 提升成 IR、还原字节码语义、
最后用 Z3 判定「你还原的对不对」——没有「我觉得等价」这一档。

## 安装

```bash
git clone https://github.com/wul7chaos/vmp-reverse-skill.git ~/.dsh/skills/vmp-reverse
bash ~/.dsh/skills/vmp-reverse/scripts/mkvenv.sh   # 建 .venv（pypcode / keystone / z3 / capstone）
python3 ~/.dsh/skills/vmp-reverse/scripts/doctor.py # 环境自检
bash ~/.dsh/skills/vmp-reverse/scripts/selftest.sh  # 37 条回归断言
```

不需要 DSH 也能用：所有脚本都是独立的 CLI，`--help` 就够。

## 它解决什么

VMP 类保护的逆向，传统路子是 WOOT 2009 的六步法则（逆向解释器 → 找入口 → 写字节码
反汇编器 → 反汇编字节码 → 编译器式优化 → 重生成代码）。这路子没错，但它是和厂家的
时间竞赛：啃完这一版，下版 handler 全变。

这里换一条更省命的路：**dispatch 模式是固定的**（从表里取下一个 handler 地址然后间接
跳转），所以只要有一条执行流记录，就能不看 handler 内部任何指令模式把执行流切成一块块
handler。切完之后问题从「读懂虚拟机」降级成**填空游戏**——工具问「这是哪个 handler」，
你答「STORE_REG」，工具说「好的继续」。填空的产物是 IR，IR 的产物是交给求解器的断言。

## 三个关键设计

**锚点在 varnode 层找，不在指令层找。** 汇编层 `ldr w9, [x23]` 只是「引用了 x23」；
P-code 层真正读内存那条 `LOAD` 的地址是个 `unique` 中间量。按 `space==register and
name==x23` 扫输入只会收上来一堆 `COPY`。寄存器一律**按 offset 认**，不按名字更不按值。

**两代 IR（影子轨道）。** 第一代是静态 SLEIGH 骨架，回答「这段指令长什么样」；第二代
把执行流里的真实值折进 varnode（本质是把 varnode 从 `register` 空间踢进 `const` 空间），
回答「它实际算出了什么」——handler 的下一个入口是**自己算出来的**，不用人肉跟。
折叠方向有硬规矩：**读列折源、写列折目标**，两者混用会让 `add w9,w9,#1` 静默算成 0x2。

**没有「我觉得等价」。** LLM 的产出必须是可执行断言（`al == XOR(LOAD8[r9-1], r11b)`），
由 Z3 在 block 级符号执行的真值通道上判定：`PROVEN` / `REFUTED`（带反例，可回灌做
CEGIS）/ `FUZZED`（超时降级差分）/ `UNVERIFIED`（建不了模就如实拒收）。退出码
`0/2/3/4` 可直接进 CI。

## 脚本

| 脚本 | 作用 |
|---|---|
| `pcode_lift.py` | 两代 IR：汇编/机器码 → P-code，trace 折叠影子 |
| `varnode_anchor.py` | 锚点追踪：识别读 IP / 写 IP / 读虚拟寄存器 / 写虚拟寄存器 / dispatch 查表 |
| `trace_slice.py` | 执行流切 handler + 热点统计 + 自调用折叠 + handler 落盘 |
| `trace_x86.py` | **Linux x86-64 取执行流**（ptrace 单步，无依赖外部 tracer） |
| `compact.py` | 五层无损语义压缩（喂 LLM 用），带 roundtrip 自证 |
| `z3_verify.py` | claim ↔ 真值 等价判定，四档结论 |
| `ida_microcode.py` | IDA Hex-Rays microcode 通道（与 P-code 互证） |
| `doctor.py` / `selftest.sh` | 环境自检 / 37 条回归断言 |

## 实测覆盖

在本机（Arch + clang 22 + glibc 2.44）实测过的内容，都写进了 `evidence/capability-matrix.json`，
每条能力都标了 `observed`（实跑复现）/ `inferred`（推得未跑）/ `unverified`：

- 用 VMProtect 3.5.1 源码编出 Linux 加壳器，自造探针样本加壳后**可运行**、行为与未加壳**逐字节一致**；
- 真实 VMP x86-64 样本：279 万行执行流 → 2304 个执行块 / 510 个 handler 入口，热点入口即 dispatcher；
- 影子穿透：`movzx eax, byte ptr [r9]` 的 `r9` 折成 `const[0x9958de]`，`LOAD` 地址完全具体化；
- Z3 判定：真实解码块上 `al == XOR(LOAD8[r9-1], r11b)` → **PROVEN**（一票垃圾指令被形式化证明对结果无贡献）；
- ARM64 侧：帖子样本的 handler 逐条对照复现（smaddl / ldrsh / dispatch 查表算下一个入口）。

## 坑表

`references/pitfalls.md` 是跨来源合并的坑总表；几条最贵的：

- 混淆代码上**不要信 Hex-Rays 伪代码**，信指令、信 microcode、信 P-code；
- **没有真 flags 就别造假 cmp/jcc**（实测一条 x86 执行流里 `stc/cmc/clc` 各数万条、`cmp` 近 20 万条）；
- **x64 上不要用 `--fold-bl`**：handler 内没有自调用，而 `jl` 在 x86 上是条件跳转，误当链接跳转会折掉 99.8% 的行且不报错；
- **每个 VM 函数的锚点寄存器都不一样**（一套用 `r9/r11`，另一套用 `rbx/r8/rsi`），锚点必须逐个函数标定；
- **加壳产物先自检**：日志缺 `startup code` 步骤或入口点没被改写 → 你分析的是死件。

## 出处

方法学来自看雪论坛四篇实践帖（P-code 做 VMP 还原 / 基于 Trace 的 VMP 还原 / 给 LLM 解混淆提效率 /
代码虚拟化面对 AI 时代的冲击），逐篇出处见 `references/papers.md`。脚本、回归与实测数据是本仓库的。

## 用途

仅用于**自己拥有或已获授权**的软件的安全研究、恶意样本分析、CTF 与教学。
