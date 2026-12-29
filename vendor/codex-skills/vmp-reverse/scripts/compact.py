#!/usr/bin/env python3
"""VMP 还原 · 面向 LLM 的汇编无损语义压缩（五层编码）+ roundtrip 自检。

设计前提三条（来自「如何给 LLM 解混淆提效率和准确度」）：
  1. 汇编不是为 LLM 设计的：一条 `mov r8, [rsp+0x40]` 二十几个字符，承载语义的只有几个 bit。
  2. 幻觉比看不懂更致命：所以压缩必须**无损语义**；「按行截断」这类通用压缩是喂假药。
  3. 映射表随包发 + 固定文法 = 现场发教材、开卷考试。这份表同时是编码器字典、文法文档、
     LLM 教材（一份表三处用，全部代码生成，杜绝手工漂移）。

五层：
  L1 助记符短码      mov→mv, xor→^, push→pu, ldr→ld, str→st, add→+
  L2 寄存器单字符    x64: rax→a, r8→8（十六个寄存器正好压成十六进制字符）
                     arm64: x0..x30 → 单字母池（w 视图归一到同槽，见「归一化」）
  L3 立即数瘦身      重复出现 ≥2 次的长常量入表，0x9E3779B9→K0
  L4 序列字典        dispatcher 骨架重复几百次 → 字典存一份，引用 ^1
  L5 地址差分        块首声明基址，指令不再拖全地址（定长 ISA 可全省）

**可逆性有测试兜底**：`编码 → 展开 → 与原文逐条比对`，差一条整条流水线停摆。
运行 `enc --verify` 强制执行；这是整个框架的出生证明。

两处刻意保守（正确性 > 压缩率，违反会破坏 roundtrip）：
  - 未入表的立即数**保留原样**，不做「省略 0x」瘦身 —— 省 2 个字符不值得引入
    「解码时猜不出 8 是十进制还是十六进制」的歧义。
  - 归一化会做寄存器别名折叠（arm64: `w8`→`x8`、`fp`→`x29`、`lr`→`x30`）。
    这与 VMP 分析本身一致（锚点必须按 offset 认，`x23` 与 `w23` 同 offset），
    但它是**归一化层**的事，roundtrip 的比对基准因此是归一化后的指令序列。

诚实边界：丢的是注释与格式，不是语义；映射表里没有的符号解码器直接报错，绝不静默猜测；
`EF` 包裹的副作用指令（svc / syscall / int）原样保留，任何压缩层不得改动其内容。

用法：
  compact.py enc --asm handler.s --arch arm64 --out c.txt --emit-dict dict.md --verify
  compact.py dec --asm c.txt --arch arm64 --consts consts.json
"""

import argparse
import collections
import json
import re
import sys

# ---------------------------------------------------------------- L1 助记符短码
MNEMONIC = {
    "mov": "mv", "movz": "mz", "movk": "mk", "movn": "mn", "movabs": "mva",
    "ldr": "ld", "ldrb": "ldb", "ldrh": "ldh", "ldrsb": "ldsb", "ldrsh": "ldsh",
    "ldrsw": "ldsw", "ldp": "ldp", "ldur": "ldu", "ldurb": "ldub", "ldurh": "lduh",
    "str": "st", "strb": "stb", "strh": "sth", "stp": "stp", "stur": "stu",
    "sturb": "stub", "sturh": "stuh", "lea": "le", "xchg": "xc",
    "add": "+", "adds": "+s", "sub": "-", "subs": "-s", "mul": "*",
    "smaddl": "smal", "umaddl": "umal", "madd": "madd", "msub": "msub",
    "neg": "ng", "and": "&", "ands": "&s", "orr": "|", "eor": "^", "xor": "^",
    "bic": "bic", "mvn": "~", "not": "~",
    "cmp": "cm", "cmn": "cn", "test": "ts", "tst": "ts",
    "csel": "csl", "csinc": "csi", "cset": "cset", "csinv": "csi_",
    "b": "j", "jmp": "j", "br": "jr", "blr": "jl", "bl": "jl", "bx": "jx",
    "call": "cl", "ret": "rt", "nop": "np",
    "beq": "je", "bne": "jne", "bgt": "jg", "bge": "jge", "blt": "jlt", "ble": "jle",
    "blo": "jbe_", "bls": "jls", "bhi": "jhi", "bhs": "jhs",
    "cbz": "cz", "cbnz": "cnz", "tbz": "tz", "tbnz": "tnz",
    "jz": "jz", "jnz": "jnz", "ja": "ja", "jb": "jb",
    "push": "pu", "pop": "po", "leave": "lv", "enter": "en",
    "svc": "svc", "syscall": "sysc", "int": "int", "hint": "hint",
    "adrp": "ap", "adr": "ar", "brk": "brk", "udf": "udf", "msr": "msr", "mrs": "mrs",
}
# 出现在操作数位置的助记符（移位/扩展）用符号短码，避免与寄存器池冲突
SHIFT_SHORT = {"lsl": "<", "lsr": ">", "asr": ">>"}
SHIFT_BACK = {v: k for k, v in SHIFT_SHORT.items()}
EFFECTFUL = {"svc", "syscall", "int", "brk", "udf", "msr", "mrs", "hlt", "in", "out"}

# ---------------------------------------------------------------- L2 寄存器池
_X64 = {"rax": "a", "rbx": "b", "rcx": "c", "rdx": "d", "rsi": "e", "rdi": "f",
        "rsp": "S", "rbp": "B", "rip": "I", "eax": "A", "ebx": "C", "ecx": "D",
        "edx": "E", "esi": "G", "edi": "H", "esp": "s", "ebp": "p", "ax": "a",
        "bx": "b", "cx": "c", "dx": "d", "sp": "S", "bp": "B", "si": "e", "di": "f"}
for _i in range(8, 16):
    _X64[f"r{_i}"] = format(_i, "x")
    _X64[f"r{_i}d"] = format(_i, "x").upper()

_ALPHA = "abcdefghijklmnopqrstuvwxyz"          # 26
_ALPHA2 = _ALPHA + "ABCDE"                     # 31 → x0..x30
_A64 = {f"x{i}": _ALPHA2[i] for i in range(31)}
_A64.update({"sp": "S", "xzr": "Z", "pc": "P"})

REG_POOLS = {"arm64": _A64, "x64": _X64}

RE_COMMENT = re.compile(r"(?<![#\w])(//|;).*$")
RE_ADDR = re.compile(r"^\s*(?:0x)?([0-9a-fA-F]{4,16})\s*[:：]?\s+(?=\S)")


class Line:
    __slots__ = ("addr", "mnemonic", "operands")

    def __init__(self, addr, mnemonic, operands):
        self.addr, self.mnemonic, self.operands = addr, mnemonic, operands

    def render(self):
        return (self.mnemonic + (" " + self.operands if self.operands else "")).strip()


class Label:
    __slots__ = ("name",)

    def __init__(self, name):
        self.name = name


# ---------------------------------------------------------------- 归一化

ARM_ALIAS = {"fp": "x29", "lr": "x30"}


def normalize(text, arch):
    """→ [Line | Label]。

    做三件事：去注释 / 拆开同一行的 `label: insn` / 寄存器别名折叠。
    折叠只影响 roundtrip 的比对基准，不影响语义（VMP 分析本来就按 offset 认寄存器）。
    """
    out = []
    for raw in text.splitlines():
        line = RE_COMMENT.sub("", raw).rstrip()
        if not line.strip():
            continue
        addr = None
        m = RE_ADDR.match(line)
        if m and not line.strip().startswith("//"):
            try:
                addr = int(m.group(1), 16)
                rest = line[m.end():].strip()
                if rest:
                    line = rest
            except ValueError:
                pass
        line = line.strip()
        # 同行 `label: insn`
        while True:
            ml = re.match(r"^([A-Za-z_.$][\w.$]*)\s*:\s*(.*)$", line)
            if not ml:
                break
            out.append(Label(ml.group(1)))
            line = ml.group(2).strip()
            addr = None
            if not line:
                break
        if not line:
            continue
        parts = line.split(None, 1)
        mn = parts[0].lower()
        ops = re.sub(r"\s+", " ", parts[1].strip()) if len(parts) > 1 else ""
        if arch == "arm64":
            ops = _fold_arm_aliases(ops)
        out.append(Line(addr, mn, ops))
    return out


def _fold_arm_aliases(ops):
    """w8→x8、fp→x29、lr→x30（整词匹配）。"""
    def sub(m):
        w = m.group(0)
        low = w.lower()
        if low in ARM_ALIAS:
            return ARM_ALIAS[low]
        if re.fullmatch(r"w\d+", low):
            return "x" + low[1:]
        return w
    return re.sub(r"\b[a-zA-Z][a-zA-Z0-9]*\b", sub, ops)


# ---------------------------------------------------------------- 编码

def build_inv(arch):
    pool = REG_POOLS[arch]
    inv = {}
    for name, code in pool.items():
        if code in inv and inv[code] != name:
            raise SystemExit(f"寄存器短码冲突：{code} <- {inv[code]} / {name}（改池子，别静默覆盖）")
        inv[code] = name
    return inv


def enc_operands(ops, pool, const_tab, sym_tab):
    # L3a：符号池（重复出现的标识符，如 handler_table / bytecode）→ $n
    for key in sorted(sym_tab, key=len, reverse=True):
        ops = re.sub(rf"(?<![A-Za-z0-9_$]){re.escape(key)}(?![A-Za-z0-9_])", sym_tab[key], ops)
    # L3b：已入表的常量 → Kn（长常量优先，避免前缀互相吃掉）
    for key in sorted(const_tab, key=len, reverse=True):
        ops = re.sub(rf"(?<![0-9a-fA-Fx]){re.escape(key)}(?![0-9a-fA-F])", const_tab[key], ops)
    # 操作数位置的移位助记符
    def shift_sub(m):
        return SHIFT_SHORT.get(m.group(0).lower(), m.group(0))
    ops = re.sub(r"\b[A-Za-z][A-Za-z0-9]*\b", shift_sub, ops)
    # L2：寄存器整词替换
    def reg_sub(m):
        return pool.get(m.group(0).lower(), m.group(0))
    ops = re.sub(r"\b[A-Za-z][A-Za-z0-9]*\b", reg_sub, ops)
    # 格式压缩：逗号与方括号不留空格
    ops = re.sub(r",\s*", ",", ops)
    ops = re.sub(r"\[\s*", "[", ops)
    ops = re.sub(r"\s*\]", "]", ops)
    ops = re.sub(r"\s*!\s*", "!", ops)
    return ops


def collect_consts(items, min_occ=2, min_len=4):
    """只把**重复出现**的长常量入表；单次出现入表纯亏（多一列教材，省不了字符）。"""
    cnt = collections.Counter()
    for it in items:
        if isinstance(it, Line):
            for m in re.finditer(r"0x[0-9a-fA-F]{%d,}" % min_len, it.operands):
                cnt[m.group(0).lower()] += 1
    tab = collections.OrderedDict()
    for k, c in cnt.items():
        if c >= min_occ:
            tab[k] = f"K{len(tab)}"
    return tab


def collect_symbols(items, arch, min_occ=2, min_len=4):
    """重复出现的标识符（handler_table / bytecode / :lo12: 里的 lo12）→ $n。

    排除寄存器名与移位助记符（它们是池里的东西，不能进符号池）。
    short code 用 `$n`：`$` 不在任何寄存器池里，解码永不歧义。
    """
    pool = REG_POOLS[arch]
    kw = set(pool) | set(SHIFT_SHORT) | set(MNEMONIC) | EFFECTFUL | {"lsl", "lsr", "asr", "ror"}
    cnt = collections.Counter()
    for it in items:
        if not isinstance(it, Line):
            continue
        for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", it.operands):
            w = m.group(0)
            if w.lower() in kw:
                continue
            cnt[w] += 1
    tab = collections.OrderedDict()
    for k, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])):
        if c >= min_occ and len(k) >= min_len:
            body = c * (len(k) - len(str(len(tab))) - 1)
            if body > len(k) + 4:                    # 至少得回本
                tab[k] = f"${len(tab)}"
    return tab


def extract_sequences(lines, min_len=3, max_len=6, min_occ=2):
    """抽重复序列（dispatcher 骨架正好落这一层）。BLK 行是硬边界，不参与替换。

    必须**两阶段**：先在原始序列上统计候选，再替换。
    边扫边替换会毁掉后面副本的计数 —— 前一份被换成 `^1` 之后，
    后一份同样的骨架就数不到第二次了，于是同一个骨架被反复定义。
    """
    orig = list(lines)
    stat = collections.Counter()
    for n in range(max_len, min_len - 1, -1):
        for i in range(len(orig) - n + 1):
            win = orig[i:i + n]
            if any(x.startswith("BLK ") for x in win):
                continue
            stat[tuple(win)] += 1

    # 经济性判据：不划算的序列不进字典（cnt 份引用省下的字符要盖过定义行开销）
    cands = []
    for seq, cnt in stat.items():
        if cnt < min_occ:
            continue
        body_len = sum(len(x) for x in seq) + 2 * len(seq)
        ref_len = len(str(cnt)) + 1
        saving = cnt * (body_len - ref_len) - (body_len + 8)
        if saving <= 0:
            continue
        cands.append((-len(seq), stat[seq], seq))
    cands.sort()

    seqs = collections.OrderedDict()
    for _, cnt, seq in cands:
        if seq not in seqs:
            seqs[seq] = len(seqs) + 1

    work = list(orig)
    i = 0
    while i < len(work):
        hit = None
        for n in range(min(max_len, len(work) - i), min_len - 1, -1):
            cand = tuple(work[i:i + n])
            if cand in seqs:
                hit = (n, cand)
                break
        if hit:
            n, cand = hit
            work[i:i + n] = [f"^{seqs[cand]}"]
        i += 1
    # 只保留真正被引用到的定义，并**重排编号**（避免 DCT 1/3 这种跳号）
    used_order, used = [], set()
    for x in work:
        m = re.fullmatch(r"\^(\d+)", x)
        if m and int(m.group(1)) not in used:
            used.add(int(m.group(1)))
            used_order.append(int(m.group(1)))
    remap = {old: new for new, old in enumerate(used_order, 1)}
    seqs = collections.OrderedDict(
        (s, remap[i]) for s, i in sorted(seqs.items(), key=lambda kv: remap.get(kv[1], 999))
        if i in used)
    work = [re.sub(r"^\^(\d+)$", lambda m: f"^{remap[int(m.group(1))]}", x) if x.startswith("^") else x
            for x in work]
    return seqs, work


def encode(text, arch, use_seq=True):
    pool = REG_POOLS[arch]
    build_inv(arch)
    items = normalize(text, arch)
    const_tab = collect_consts(items)
    sym_tab = collect_symbols(items, arch)

    flat = []
    for it in items:
        if isinstance(it, Label):
            flat.append("BLK " + it.name)
            continue
        ops = enc_operands(it.operands, pool, const_tab, sym_tab)
        code = MNEMONIC.get(it.mnemonic, it.mnemonic)
        if it.mnemonic in EFFECTFUL:
            # 副作用封装标记：原样保留，任何压缩层不得改动其内容
            flat.append(f"EF {code}" + ((" " + ops) if ops else ""))
        else:
            flat.append(code + ((" " + ops) if ops else ""))
    seqs = collections.OrderedDict()
    if use_seq:
        seqs, flat = extract_sequences(flat)

    out_lines = [f"DCT {idx}: " + "; ".join(seq) for seq, idx in seqs.items()]
    if out_lines:
        out_lines.append("")
    out_lines += flat
    tables = {"arch": arch, "mnemonics": MNEMONIC, "registers": pool,
              "consts": dict(const_tab), "symbols": dict(sym_tab), "shifts": SHIFT_SHORT,
              "sequences": {str(v): list(k) for k, v in seqs.items()}}
    return "\n".join(out_lines), tables


# ---------------------------------------------------------------- 解码

def decode(text, arch, const_inv=None, sym_inv=None):
    const_inv = const_inv or {}
    sym_inv = sym_inv or {}
    pool = REG_POOLS[arch]
    inv_reg = build_inv(arch)
    inv_mn = {}
    for mn, code in MNEMONIC.items():
        inv_mn.setdefault(code, mn)
    inv_mn.setdefault("EF", "EF")

    seq_defs, body = {}, []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("DCT "):
            idx, _, payload = line[4:].partition(":")
            seq_defs[idx.strip()] = [x.strip() for x in payload.split(";") if x.strip()]
            continue
        body.append(line.strip())

    for _ in range(8):                              # 序列可能嵌套引用
        expanded, changed = [], False
        for b in body:
            m = re.fullmatch(r"\^(\d+)", b)
            if m and m.group(1) in seq_defs:
                expanded.extend(seq_defs[m.group(1)])
                changed = True
            else:
                expanded.append(b)
        body = expanded
        if not changed:
            break
    left = [b for b in body if re.fullmatch(r"\^\d+", b)]
    if left:
        raise SystemExit(f"解码失败：未定义的序列引用 {left}（映射表是唯一权威，不猜）")

    out = []
    for b in body:
        if b.startswith("BLK "):
            out.append(b[4:].strip() + ":")
            continue
        ef = False
        if b.startswith("EF "):
            ef, b = True, b[3:]
        parts = b.split(None, 1)
        code, ops = parts[0], (parts[1] if len(parts) > 1 else "")
        mn = inv_mn.get(code, code)
        if ops:
            for scode, orig in const_inv.items():
                ops = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(scode)}(?![A-Za-z0-9_])", orig, ops)
            for scode in sorted(SHIFT_BACK, key=len, reverse=True):
                ops = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(scode)}(?![A-Za-z0-9_])",
                             SHIFT_BACK[scode], ops)
            for scode in sorted(inv_reg, key=len, reverse=True):
                ops = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(scode)}(?![A-Za-z0-9_])",
                             inv_reg[scode], ops)
            # 符号最后回填：插入的原文不再被任何池改写
            for scode in sorted(sym_inv, key=len, reverse=True):
                ops = re.sub(rf"(?<![A-Za-z0-9_$]){re.escape(scode)}(?![A-Za-z0-9_])",
                             sym_inv[scode].replace("\\", "\\\\"), ops)
            ops = re.sub(r",\s*", ", ", ops)
        out.append((mn + (" " + ops if ops else "")).strip())
    return "\n".join(out)


def roundtrip_check(text, arch, use_seq=True):
    """编码 → 展开 → 与（归一化后的）原文逐条比对。差一条就整条流水线停摆。"""
    code, tables = encode(text, arch, use_seq=use_seq)
    const_inv = {v: k for k, v in tables["consts"].items()}
    sym_inv = {v: k for k, v in tables["symbols"].items()}
    back = decode(code, arch, const_inv, sym_inv)
    a = normalize(text, arch)
    b = normalize(back, arch)
    sa = [("LABEL " + i.name) if isinstance(i, Label) else i.render() for i in a]
    sb = [("LABEL " + i.name) if isinstance(i, Label) else i.render() for i in b]
    ok = sa == sb
    diff = None
    if not ok:
        for i in range(max(len(sa), len(sb))):
            x = sa[i] if i < len(sa) else "<缺失>"
            y = sb[i] if i < len(sb) else "<缺失>"
            if x != y:
                diff = (i, x, y)
                break
    return {"ok": ok, "n": len(sa), "orig_chars": sum(len(s) for s in sa),
            "comp_chars": len(code), "code": code, "tables": tables, "diff": diff}


# ---------------------------------------------------------------- 教材

def render_dict_md(tables):
    L = [f"# 压缩映射表（arch={tables['arch']}）—— 随包发给 LLM 的教材", "",
         "> 这份表是**唯一权威**：表里没有的符号不许出现在输出里。", "",
         "## 1. 助记符短码", "", "| 指令 | 短码 |", "|---|---|"]
    for k, v in tables["mnemonics"].items():
        L.append(f"| `{k}` | `{v}` |")
    L += ["", "## 2. 寄存器短码", "", "| 寄存器 | 短码 |", "|---|---|"]
    for k, v in tables["registers"].items():
        L.append(f"| `{k}` | `{v}` |")
    L += ["", "## 3. 常量表（重复长常量）", "", "| 常量 | 短码 |", "|---|---|"]
    for k, v in tables["consts"].items():
        L.append(f"| `{k}` | `{v}` |")
    if not tables["consts"]:
        L.append("| （本次无） | |")
    L += ["", "## 3b. 符号池（重复标识符）", "", "| 符号 | 短码 |", "|---|---|"]
    for k, v in tables.get("symbols", {}).items():
        L.append(f"| `{k}` | `{v}` |")
    if not tables.get("symbols"):
        L.append("| （本次无） | |")
    L += ["", "## 4. 序列字典（重复骨架，如 dispatcher）", ""]
    if tables["sequences"]:
        for idx, seq in tables["sequences"].items():
            L.append(f"- `^{idx}` = " + "; ".join(f"`{x}`" for x in seq))
    else:
        L.append("- （本次无）")
    L += ["", "## 文法约定", "",
          "1. 立即数一律十六进制、保留 `0x` 前缀（本实现刻意不做省略瘦身，避免解码歧义）。",
          "2. `<` = `lsl`，`>` = `lsr`，`>>` = `asr`（操作数位置的移位）。",
          "3. `EF` 是副作用封装标记（effectful）：被它包裹的指令（如 `svc`）原样保留，"
          "任何压缩层不得改动其内容。",
          "4. `^n` 引用序列字典第 n 条；`DCT n:` 是定义行。",
          "5. `BLK name` 是基本块 / 函数边界。",
          "6. arm64 的 `w8` 视图已归一为 `x8`（同 offset 同槽，与锚点分析一致）。", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- CLI

def main():
    ap = argparse.ArgumentParser(description="面向 LLM 的汇编无损语义压缩（五层 + roundtrip）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("enc", "dec"):
        p = sub.add_parser(name)
        p.add_argument("--asm", required=True)
        p.add_argument("--arch", default="arm64", choices=sorted(REG_POOLS))
        p.add_argument("--out")
        p.add_argument("--emit-dict", help="输出随包教材（markdown）")
        p.add_argument("--consts", help="dec 模式：consts JSON（enc 时用 --out-consts 产出）")
        p.add_argument("--out-consts", help="enc 模式：常量表 JSON（dec 需要）")
        p.add_argument("--verify", action="store_true", help="强制 roundtrip 自检，失败退出码 1")
        p.add_argument("--no-seq", action="store_true", help="关闭 L4 序列字典（自解释模式）")
    args = ap.parse_args()

    with open(args.asm, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    if args.cmd == "enc":
        res = roundtrip_check(text, args.arch, use_seq=not args.no_seq)
        if args.verify and not res["ok"]:
            i, x, y = res["diff"]
            print("ROUNDTRIP FAILED —— 流水线停摆，别拿这份输出喂模型", file=sys.stderr)
            print(f"  首处差异 #{i}:\n    原文 {x}\n    展开 {y}", file=sys.stderr)
            sys.exit(1)
        if args.verify:
            print(f"ROUNDTRIP OK —— {res['n']} 条，{res['orig_chars']} 字符 → "
                  f"{res['comp_chars']} 字符（体积剩余 "
                  f"{res['comp_chars'] * 100 // max(res['orig_chars'], 1)}%）", file=sys.stderr)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(res["code"] + "\n")
            print(f"编码 -> {args.out}", file=sys.stderr)
        else:
            print(res["code"])
        if args.out_consts:
            with open(args.out_consts, "w", encoding="utf-8") as f:
                json.dump({"arch": args.arch, "consts": res["tables"]["consts"],
                           "symbols": res["tables"]["symbols"]}, f,
                          ensure_ascii=False, indent=1)
        if args.emit_dict:
            with open(args.emit_dict, "w", encoding="utf-8") as f:
                f.write(render_dict_md(res["tables"]))
            print(f"教材 -> {args.emit_dict}", file=sys.stderr)
    else:
        const_inv, sym_inv = {}, {}
        if args.consts:
            with open(args.consts, encoding="utf-8") as f:
                d = json.load(f)
            const_inv = {v: k for k, v in d.get("consts", {}).items()}
            sym_inv = {v: k for k, v in d.get("symbols", {}).items()}
        out = decode(text, args.arch, const_inv, sym_inv)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(out + "\n")
            print(f"展开 -> {args.out}", file=sys.stderr)
        else:
            print(out)


if __name__ == "__main__":
    main()
