# 环境：工具链、实测版本、各通道的实测数据

## 1. 本机实测状态（`python3 scripts/doctor.py` 一键复验）

| 组件 | 版本 / 状态 | 用途 | 缺失时的退化 |
|---|---|---|---|
| python3 | 3.14（Arch） | 跑脚本 | — |
| venv | `<skill>/.venv` | 隔离依赖（系统 pip 是 externally-managed，PEP 668） | `bash scripts/mkvenv.sh` |
| **pypcode** | 4.0.0 | 汇编字节 → P-code（第一代/第二代 IR） | `pcode_lift.py` / `varnode_anchor.py` / `z3_verify.py` 不可用 |
| **keystone** | 0.9.2 | 明文汇编 → 机器码（pypcode 吃机器码不吃文本） | 只能走 `--bytes`（自己给机器码）或 IDA 侧 `exec` 取字节 |
| **z3-solver** | 5.1.0 | claim ↔ 真值 等价判定 | `z3_verify.py` 不可用，只能人工核对 |
| capstone | 5.0.7（系统） | 备用反汇编 | 非必需 |
| unicorn / angr / lief | 未装 | 模拟执行 / 符号执行 / 格式解析 | 需要时另装（本 skill 不依赖） |
| pyelftools | 0.33（系统） | ELF 解析 | 非必需 |
| **IDA Pro 9.4 + idaq** | 可用（`/home/vvling/.local/bin/idaq`） | 静态底座：`analyze/funcs/disasm/xrefs/strings/names/semz/exec` | 静态摸底与 microcode 通道全部失效 |

```bash
bash scripts/mkvenv.sh          # 建 venv（pypcode + keystone + z3）
export VMPPY=$HOME/.dsh/skills/vmp-reverse/.venv/bin/python
python3 scripts/doctor.py       # 全绿再动手
```

## 2. IDA 侧（静态底座）

来自 ida-reversing skill，本 skill 直接复用它的入口 `idaq`（JSON-first）。

```bash
IDAQ=idaq
$IDAQ -b target.so analyze                 # 首次建 .i64
$IDAQ -b target.so info
$IDAQ -b target.so funcs --limit 200
$IDAQ -b target.so disasm 0x1234 --limit 80
$IDAQ -b target.so xrefs 0x1234 --direction to
$IDAQ -b target.so semz 0x1234 --level safe   # 批量扫描时的压缩反汇编
$IDAQ -b target.so exec '...IDAPython...'     # 逃生舱
```

**VMP 场景的两条纪律**：

1. **`decompile` 在混淆函数上不可信**（会给出看着合理其实错的伪代码）。用 `disasm` / `semz` / microcode。
2. **`semz` 一律用 `--level safe`**。`full`/`max`/`ultra` 的 DCE 建立在活跃变量分析上，VMP / OLLVM 平坦化下这个假设不成立，会真的删掉有效指令。

### microcode 通道（实测可用）

```bash
$IDAQ -b target.so exec "FUNC='sub_1234'
MAX_INSNS=20000
$(cat scripts/ida_microcode.py)"
```

产出结构：

```json
{"ok": true, "func": {"name":"main","start":"0x3580","end":"0x5681"},
 "maturity": 7, "nblocks": 363, "ninsns": 12, "truncated": true,
 "blocks": [{"serial":0,"start":"0x3580","end":"0x3580","ninsns":0,"nsucc":1,"insns":[]}]}
```

实测要点（IDA 9.4）：

- `gen_microcode` 要 `mba_ranges_t`，范围用 `rng.ranges.push_back(ida_range.range_t(start, end))` 塞进去（没有 `.range()` 方法，会 `AttributeError`）。
- `mba_t` **没有 `__len__`**，块数用 `mba.qty`；块用 `mba.get_mblock(i)`，块内指令用 `mb.head` → `ins.next`（`mblock_t` 没有 `.qty`）。
- 每条 `minsn_t` 有 `.ea`（原始指令地址）和 `.dstr()`（文本）—— 这是 IDA 侧唯一可靠的"带地址的 IR"，可与 P-code 互证。
- `maturity=7` 对应 pre-optimized 档。

## 3. P-code 通道（本机实测的关键数字）

```
Context("AARCH64:LE:64:v8A") 构造: ~0.05s      ← 别放进循环
translate(40 字节 / 11 条指令):   <0.001s
寄存器表: 634 项（dict[Varnode] -> name）
```

寄存器 offset（ARM64，实测与帖子一致 → SLEIGH 规范稳定）：

```
x8  0x4040 8      x23 0x40b8 8      w23 0x40b8 4
x24 0x40c0 8      x25 0x40c8 8      sp  0x0008 8
```

ram 空间标记常量（每次 Context 随机化，实测值）：`const[0x55f832482340:8]` → **必须归一成 0**。

一条 handler（16 条汇编）的 P-code 流：42 条 op（第一代）。
`add w9, w9, #1` → 7 条（1 COPY + INT_CARRY + INT_SCARRY + INT_ADD + INT_SLESS + INT_EQUAL + INT_ZEXT）。
`smaddl x8, w9, w12, x11` → 4 条（两个 INT_SEXT + INT_MULT + INT_ADD）。

## 4. 四篇来源与各自的实测口径

| 帖子 | 主题 | 关键数字（原文口径） |
|---|---|---|
| 用 P-code 做 VMP 还原（292911） | IR 入门 + 锚点追踪 | 1580 个 handler 的 VM；IP 步进分布（+1: 22208 / +3: 13170 / -10: 1085） |
| 基于 Trace 的 VMP 还原（293002） | trace 切块 + 四类 handler | 500 条 inst_count 限制；BL 折叠支持任意深度嵌套 |
| 如何给 LLM 解混淆提效率与准确度（292120） | 五层压缩 + Z3 判定 | hello world 压掉 47%；玩具 VM 1385→381 字符（含注释），压掉 72% |
| 代码虚拟化面对 AI 时代的冲击（292370） | 流水线工程化 | 最大桩 ~200 圈分发、两百多步虚拟指令、60+ handle 入口；VMP 3.10.x 的 CRC 也已解决 |

本 skill 的实测数字与原文口径的差异都标注在各 reference 里（例如压缩率统计口径、Context 构造成本、keystone 版本限制）。

## 5. trace 从哪来

| 场景 | 手段 | 备注 |
|---|---|---|
| Android so（ARM64） | unidbg 模拟执行 | 需自己写 hook 导出寄存器读写；产出正好是 trace TSV 的前六列 |
| 真机 | 真机跑 + 插桩 | 更真实，但要处理 anti-debug |
| Windows x86/x64 | x64dbg Trace / 条件记录 | 双沿信息要保留在 JSON 里（见 D1 坑） |

**trace 的最小可用列**：序号 / 绝对地址 / RVA / 汇编 / 读寄存器 / 写寄存器。RVA 必须有 —— 它是影子轨道的 PC 锚点（绝对地址会随 ASLR 漂）。

## 6. 后续工具（按需装，本 skill 不依赖）

| 工具 | 用途 |
|---|---|
| Ghidra | 开源，可直接吃 P-code 继续向上反编译；microcode/P-code 互证 |
| LLVM / clang | 把抬出的 IR 编成 so/obj 回编译（**中转站**，不是万能解） |
| Triton / anger | 符号执行（对抗样本上会撞 SMT-hard 谓词） |
| VTIL | 开源 VMP 去虚拟化 IR，设计参考价值高 |
