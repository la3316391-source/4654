---
name: re-symbolic-exec
description: 符号执行与约束求解学习包：angr（状态初始化、symbolic stdin/argv/file、hook 与 SimProcedure、find/avoid、路径爆炸控制、Unicorn 混合）、Z3（位向量约束、方程、序列号/异或密钥恢复）、Unicorn（模拟解密、shellcode、短密钥爆破）的工具选择、工作流与常见坑。
---

# 符号执行与约束求解：angr / Z3 / Unicorn（re-symbolic-exec）

> 自包含学习包。先判断问题形态再选工具，别一上来就写 angr 脚本。

## 1. 什么时候用 & 用哪个

| 场景 | 首选 | 原因 |
|---|---|---|
| 纯数学 / 方程组，和二进制无关 | Z3 | 直接做约束求解 |
| 有控制流的二进制、清晰的成功/失败分支 | angr | 自动探索路径、管理约束 |
| 要模拟一段特定函数/区域（解密、shellcode、短密钥爆破） | Unicorn | 纯模拟，没有符号开销 |
| 复杂二进制 + 自定义 VM | angr + Unicorn 组合 | angr 管控制流，Unicorn 跑 VM handler |
| 内核 / 固件 | Qiling | 带操作系统的全系统仿真 |

## 2. angr 基础

流水线：`Project → entry_state()/blank_state() → SimulationManager → explore(find=, avoid=) → solver.eval()`

```python
import angr, claripy

proj = angr.Project('./challenge', auto_load_libs=False)
state = proj.factory.entry_state()                      # 从入口
# state = proj.factory.blank_state(addr=0x401000)       # 从任意地址
# state = proj.factory.full_init_state(args=[...])      # 带 argv

simgr = proj.factory.simulation_manager(state)
simgr.explore(find=0x401234, avoid=[0x401300])

if simgr.found:
    found = simgr.found[0]
    print(found.solver.eval(symbolic_input, cast_to=bytes))
```

符号变量与约束：

```python
sym_input = claripy.BVS("input", 64)       # 64 位
sym_byte  = claripy.BVS("byte", 8)
sym_buf   = claripy.BVS("buffer", 8 * 32)  # 32 字节
state.solver.add(sym_input > 0)
state.solver.add(sym_byte >= 0x20, sym_byte <= 0x7e)   # 可打印 ASCII
val = state.solver.eval(sym_input)
vals = state.solver.eval_upto(sym_input, 10)
```

符号 stdin（限制长度 + 可打印）：

```python
flag_len = 32
sym_stdin = claripy.BVS("stdin", 8 * flag_len)
state = proj.factory.entry_state(stdin=sym_stdin)
for i in range(flag_len):
    b = sym_stdin.get_byte(i)
    state.solver.add(b >= 0x20, b <= 0x7e)
```

hook 与 SimProcedure：

```python
@proj.hook(0x401100, length=5)      # 按地址 hook：跳过 5 字节代码
def skip_check(state):
    state.regs.eax = 1               # 强制成功

class MyStrcmp(angr.SimProcedure):
    def run(self, s1, s2):
        ...                               # 自定义语义
proj.hook_symbol('strcmp', MyStrcmp())

# 常用库函数直接换成 angr 内置 SimProcedure
proj.hook_symbol('printf', angr.SIM_PROCEDURES['libc']['printf']())
proj.hook_symbol('scanf',  angr.SIM_PROCEDURES['libc']['scanf']())
proj.hook_symbol('puts',   angr.SIM_PROCEDURES['libc']['puts']())
```

内存读写：`state.memory.load(addr, size)`、`state.memory.store(addr, value)`；寄存器 `state.regs.eax`。

## 3. Z3

```python
import z3
x = z3.BitVec('x', 32)
s = z3.Solver()
s.add(x * (x + 1) % 2 != 0)
print(s.check())          # unsat → 该不透明谓词恒真
```

常见模式：
- 序列号校验：每个字符一个 BitVec，加范围/字符集约束，加校验方程。
- XOR 密钥恢复：`ct[i] ^ k == pt[i]` 形式约束。
- 模线性方程组：用 BitVec 自然就是 mod 2^n。
- 优化：`Optimize` 做最小/最大化；超时 `set_param("timeout", 5000)`。

## 4. Unicorn 仿真

```python
from unicorn import *
from unicorn.x86_const import *

mu = Uc(UC_ARCH_X86, UC_MODE_64)
mu.mem_map(0x400000, 0x10000)
mu.mem_write(0x400000, code_bytes)
mu.emu_start(start_addr, end_addr)
out = mu.mem_read(addr, size)

# 内存访问 hook
def hook_mem(uc, access, address, size, value, user_data):
    if access == UC_MEM_WRITE: ...
    elif access == UC_MEM_READ: ...
mu.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, hook_mem)

# 指令级 trace hook
def hook_code(uc, address, size, user_data):
    ...
mu.hook_add(UC_HOOK_CODE, hook_code)
```

用途：模拟解包 shellcode、模拟字符串解密函数、爆破短密钥、分析混淆函数、固件例程仿真。注意系统调用要自己 hook（否则会崩）。

## 5. angr 探索策略与路径爆炸

| 手段 | 写法 |
|---|---|
| 约束输入空间 | 可打印字符、长度上限 |
| 排除失败路径 | `avoid=[addr1, addr2]` 或 `avoid=lambda s: b"Wrong" in s.posix.dumps(1)` |
| 替换复杂函数 | SimProcedure / hook |
| 开启 veritesting | `simgr.explore(..., technique=angr.exploration_techniques.Veritesting())` |
| 深度优先 | `simgr.use_technique(angr.exploration_techniques.DFS())` |
| 限制循环/延迟求解 | `LAZY_SOLVES` 选项、hook 循环 |
| 具体+符号混合 | `entry_state(add_options={angr.options.UNICORN})` |
| 只要一个解 | `num_find=1` + 外层超时 |

按输出找目标：`simgr.explore(find=lambda s: b"Correct" in s.posix.dumps(1), avoid=lambda s: b"Wrong" in s.posix.dumps(1))`

## 6. 工作流

1. 静态分析：找输入方式（stdin/argv/file）与成功/失败串的交叉引用。
2. 选工具：纯数学 Z3 / 有分支的二进制 angr / 单函数 Unicorn。
3. 建符号输入：stdin 用 `claripy.BVS` + `entry_state(stdin=)`；argv 用 `full_init_state(args=)`；文件用 SimFile；特定内存 `state.memory.store(addr, sym)`。
4. hook 掉麻烦的函数：printf/puts/scanf/随机数/time/反调试。
5. explore 并 eval 出答案，验证。

## 7. 常见坑

| 现象 | 原因 | 修复 |
|---|---|---|
| angr 卡死 | 循环导致路径爆炸 | 加 `avoid=` 排除回边、或 hook 循环 |
| Z3 返回 unknown | 非线性约束太复杂 | 化简、拆子问题、设超时 |
| Unicorn 在 syscall 崩 | 未处理 syscall | hook 中断/跳过或模拟 |
| angr 结果不对 | 状态初始化错 | 检查初始内存布局与真实一致 |
| 符号内存过大 | 数组下标被符号化 | 尽量把下标具体化 |
| SimProcedure 类型不对 | 调用约定/参数类型不匹配 | 检查 cdecl/fastcall |
| angr 加载不了 | 缺库 | `auto_load_libs=False` + hook 需要的符号 |

## 8. 安装

```bash
pip install angr            # Python 3.8+
pip install z3-solver
pip install unicorn
pip install capstone        # 反汇编（配合 Unicorn）
pip install keystone-engine # 汇编
```

## 9. 自检清单

- [ ] 已确认问题适合符号执行（不是纯数学就上 angr）
- [ ] 输入建模正确（长度、可打印、来源）
- [ ] 成功/失败条件已定位（地址或输出串）
- [ ] 麻烦函数已 hook
- [ ] 解已被验证（重新运行样本或用第二条路径复核）
- [ ] 跑了多久、爆炸在哪，已记录

## 10. 关联专题

- 反调试：`re-anti-debug`（用 hook 把检查跳过）
- VM：`re-vm-bytecode`（angr 把 VM 当约束系统）
- 字符串加密：`re-string-encrypt`（用 Unicorn 模拟解密函数）
- 脱壳：`re-unpacking`（模拟解密循环）

## 11. 原始资料出处

- `原始资料/symbolic/SKILL.md`、`ANGR_COOKBOOK.md`（yaklang/hack-skills · symbolic-execution-tools，含 15 个 angr 配方：hook strcmp 泄露期望值、从指定函数开始、veritesting、多阶段校验等）
