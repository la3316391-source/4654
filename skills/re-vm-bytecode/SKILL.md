---
name: re-vm-bytecode
description: 自定义 VM 与字节码逆向学习包：识别取指-译码-执行 dispatcher（switch / 函数指针表 / if-chain）、提取 opcode 表、映射语义、导出字节码、写反汇编器、解迷宫题，并覆盖 VMProtect/Themida/Tigress 与 JS 自定义 DSL VM 的分析思路。
---

# 自定义 VM 与字节码逆向（re-vm-bytecode）

> 自包含学习包。核心认识：VM 保护的字节码**不是**原生代码，先找解释器结构（dispatcher + 字节码 + 状态），再写自己的反汇编器。

## 1. 识别：这是不是一个 VM？

| 看到的模式 | 可能类型 | 入口 |
|---|---|---|
| `while(1){ switch(bytecode[pc]) }` | switch 分发器 | 每个 case 对应一个操作 |
| `jmp [table + opcode*8]` 或函数指针数组 | 表驱动分发器 | dump 跳转表、分析每个 handler |
| 对单字节做嵌套 if-else 链 | if 链分发器 | 与 switch 相同 |
| push/pop 为主、栈顶运算 | 栈式 VM | 找 push/pop/算术/跳转 opcode |
| `reg[X] = ...` 数组访问 | 寄存器式 VM | 把寄存器下标映射到语义 |
| 2D 网格 + 方向输入（WASD/UDLR） | 迷宫题 | 提取网格，BFS/DFS |
| `pushad/pushfd` → 大段复杂代码 → `popad/popfd` | 商业 VM 保护器 | VM entry、handler 表、trace |

组件：字节码数据区 + 程序计数器 pc/ip + 寄存器组/栈 + 内存区 + 分发循环（fetch→decode→execute）。

## 2. 五步分析流程

### Step 1：找 dispatcher

- 循环里的大 switch（很多 case）；
- 以某个字节为下标、从数据缓冲取值的函数指针表；
- 圈复杂度极高的单个函数；
- 对某个数据缓冲区按字节读取的交叉引用。

### Step 2：映射 opcode → 语义

对每个 case/handler 记录：

| 属性 | 怎么判断 |
|---|---|
| opcode 值 | case 编号或表下标 |
| 操作类型 | 对寄存器/栈/内存的修改 |
| 操作数个数 | opcode 之后读了多少字节 |
| 操作数类型 | 立即数 / 寄存器下标 / 内存地址 |
| 副作用 | 输出、内存写、标志位 |

### Step 3：提取字节码程序

```python
import struct
with open('challenge', 'rb') as f:
    f.seek(bytecode_offset)
    bytecode = f.read(bytecode_length)
# IDA: bytecode = idc.get_bytes(bytecode_addr, bytecode_len)
```

### Step 4：写自定义反汇编器

```python
OPCODES = {
    0x00: ("nop",  0),
    0x01: ("push", 1),   # push 立即数
    0x02: ("pop",  0),
    0x03: ("add",  0),
    0x04: ("sub",  0),
    0x05: ("xor",  0),
    0x06: ("cmp",  0),
    0x07: ("jmp",  2),
    0x08: ("je",   2),
    0x09: ("jne",  2),
    0x0a: ("mov",  2),   # mov reg, imm
    0x0b: ("load", 1),
    0x0c: ("store",1),
    0x0d: ("print",0),
    0x0e: ("read", 0),
    0xFF: ("halt", 0),
}

def disassemble(bytecode):
    pc = 0
    while pc < len(bytecode):
        op = bytecode[pc]
        if op not in OPCODES:
            print(f"  {pc:04x}: UNKNOWN {op:#04x}")
            pc += 1
            continue
        mnemonic, n = OPCODES[op]
        operands = bytecode[pc+1:pc+1+n]
        print(f"  {pc:04x}: {mnemonic:8s} " + " ".join(f"{b:#04x}" for b in operands))
        pc += 1 + n

disassemble(bytecode)
```

### Step 5：分析反汇编后的程序

- 找输入读取（read opcode）；
- 跟踪输入到比较的数据流；
- 找成功/失败条件；
- 还原变换（常见 XOR/ADD 变换后与常量比较）；
- 需要时把约束喂给 Z3 / angr。

## 3. 常见 VM 形态

栈式（JVM 风格）：`PUSH imm / POP / ADD / SUB / MUL / XOR / CMP / JMP / JZ / PRINT / READ / HALT`。

寄存器式：`MOV r,imm`、`MOV r1,r2`、`ADD r1,r2`、`SUB`、`XOR`、`CMP`、`JMP`、`JE`、`LOAD`、`STORE`、`SYSCALL`、`HALT`。

Brainfuck 风格：`>` `<` `+` `-` `.` `,` `[` `]` 的语义映射。

迷宫题：
- 输入是方向键（WASD / UDLR / 方向码 / 数字 / 十六进制 opcode）；
- 数据区是二维网格（0 通路、1 墙、2 起点、3 终点，或相反约定）；
- 提取网格 → BFS/DFS 求最短路径 → 转成题目要求的输入编码。

## 4. 真实保护器

- **VMProtect**：VM entry 常见 `pushad/pushfd` 序列；上下文结构含寄存器、标志、字节码指针；handler 表常被不透明谓词保护；需要逐个 handler 去花指令、标语义；多 VM 层、handler 变异（同一 opcode 每次构建不同代码）。
- **Themida / Code Virtualizer**：CISC 风格、handler 集合大。
- **Tigress**：学术型可配置 VM（单分发、拆分 handler、嵌套 VM、加密字节码、多态 handler）。
- **JS 自定义 DSL VM**（风控/验证码引擎占位）：
  - 识别：`IIFE + switch-case` opcode 分发、`var X = 数字` 变量映射表、无 WASM 魔术字、零字节占比异常；
  - 流程：文件分类 → 变量映射表提取 → opcode 提取与分类 → 常量表分析 → 导出函数追踪 → 必要时运行时注入（Selenium+CDP 原生事件 / Playwright）。

## 5. 工具

| 工具 | 用途 |
|---|---|
| IDA Pro / Ghidra | 找 dispatcher、反编译 handler；Ghidra 可写 Sleigh 处理器模块 |
| angr | 把整个 VM 当约束系统求输入 |
| Pin / DynamoRIO | 记录 handler 执行序列（trace） |
| REVEN | 全系统 trace 回放 |
| Unicorn | 仿真 VM/handler |
| Miasm / Triton | 把 handler 提升为 IR / 符号执行 |
| Python | 自写反汇编器/反编译器 |

## 6. 决策树

```
二进制里有自定义解释器？
├─ 找到 dispatcher（switch/表/if 链）？
│  ├─ 是
│  │  ├─ opcode < 20 → 简单 CTF VM → 映射 opcode → 写反汇编器 → 分析程序
│  │  └─ opcode 50+ → 商业保护器 → 专用 devirt 工具或 trace + handler 模式匹配
│  └─ 否
│     ├─ 全 mov 指令 → movfuscator → demovfuscator / trace
│     ├─ 加密字节码 → 找解密，解码后 dump
│     └─ handler 分散/拆分 → trace 执行路径找 handler
├─ 迷宫题？→ 提取网格 → 方向编码 → BFS/DFS
├─ 有输入校验？→ 小输入空间 Unicorn 爆破；已知格式 angr 约束；复杂校验写反汇编器
└─ 多层 VM（VM 套 VM）？→ 先外层，提取内层字节码，再分析内层
```

## 7. CTF 解题工作流

1. 跑起来：输入是什么、成功/失败输出是什么。
2. 打开 IDA/Ghidra：找主循环（while/for + switch 或间接 jmp）。
3. 找 VM 组件：字节码位置、pc/ip、寄存器/栈、I/O handler。
4. 映射全部 opcode → 写 ISA 规格。
5. 用 Python 写反汇编器。
6. 分析反汇编程序：输入读取 → 变换 → 与期望值比较 → 逆变换。
7. 求解：简单变换手算逆、复杂喂 Z3、迷宫走 BFS。

## 8. 常见坑

- 把 VM 字节码当原生代码分析（死路）。
- 没找到真正的 dispatcher 就急着分析 handler。
- 加密字节码未先解码；handler 变异（同一 opcode 不同代码）。
- 多层 VM 只解了外层；反调试在 dispatcher 里没处理。
- 迷宫题方向编码与网格记号约定搞反。

## 9. 自检清单

- [ ] dispatcher 定位到（地址 + 形态）
- [ ] opcode 表完整（值/语义/操作数）
- [ ] 字节码已导出
- [ ] 反汇编器可运行，输出可读
- [ ] 找到输入校验路径并完成求解/复现
- [ ] 若为商业保护器：devirt 工具或 trace 结果可复现

## 10. 关联专题

- 反调试：`re-anti-debug`（VM 内或外层可能有检测）
- 脱壳：`re-unpacking`（VM 壳不整脱，走 devirt/边界 hook）
- 符号执行：`re-symbolic-exec`（angr 解 VM 输入、Unicorn 跑 handler）
- 字符串加密：`re-string-encrypt`

## 11. 原始资料出处

- `原始资料/vm/vm-and-bytecode-reverse/SKILL.md`（yaklang/hack-skills）
- `原始资料/vm/dsl-vm-reverse/SKILL.md`（zhaoxuya520/reverse-skill · reverse-engineering 子模块）
- `原始资料/string/code-obfuscation-deobfuscation/SKILL.md` 第 5 节（VM 保护器章节）
