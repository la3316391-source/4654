#!/usr/bin/env python3
"""VMP 还原 · claim ↔ 真值 的等价判定（LLM 提议，Z3 判定）。

这是整条流水线的命门。位置说清楚：
  确定性流水线负责「压缩与搬运」，LLM 只负责「提出假设」，形式化验证负责「最终判定」。
  三者信任等级完全不同 —— 流水线是机械的，可信；LLM 会幻觉，它的产出永远只是
  「待验证的假设」；Z3 是数学家，它说等价才是真的等价。

这是 CEGIS（反例引导归纳合成）搬到 LLM 时代：LLM 当提议器，SMT 求解器当验证器，
反例驱动迭代。也等价于超优化领域验证了十几年的路径（STOKE / Souper：找等价但更短的
序列，等价性由求解器背书）。

双通道：
  通道 B（真值）：把 block 逐条提升成 P-code，再做**符号执行**，得到精确的位向量公式；
  通道 C（claim）：LLM 写的可执行断言，必须写成表达式，**不允许是自然语言结论**；
  对照器：把两者编译到同一个 SMT 平面，问 Z3「存在让两者不同的输入吗？」

  UNSAT  → PROVEN   数学证明等价，放行
  SAT    → REFUTED  Z3 直接吐出反例输入，连反例一起打回给 LLM：「这个输入下你错了，修正」
  超时   → FUZZED   降级为具体值差分测试（随机 + 边界值），可信度低一档
  建不了模 → UNVERIFIED  如实拒收，不假装等价

**没有「我觉得等价」这个档位。** 验证不了就承认验证不了。

用法：
  z3_verify.py --asm handler.s --arch arm64 --base 0x2e87e8 \
      --claim 'x10 == ROR(XOR(x0, 0x9E3779B9), 13)' \
      --target x10 --timeout 5000

  # 内存在 claim 里用 LOAD8/16/32/64(地址表达式)
  z3_verify.py --asm blk.s --claim 'v3 == ROL(XOR(LOAD8[v0+0x18], 0x9E3779B9), 13)'

退出码：0 PROVEN / 2 REFUTED / 3 FUZZED / 4 UNVERIFIED / 5 输入错误
"""

import argparse
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import z3
except ImportError:
    sys.exit("缺少 z3。跑 scripts/mkvenv.sh 建 venv，再用该 venv 的 python 执行本脚本。")

from pcode_lift import Lifter, ARCH_IDS, parse_asm_text, assemble, vn_key  # noqa: E402

# ---------------------------------------------------------------- claim 解析

_TOKEN = re.compile(r"""
    \s*(?:
      (?P<hex>0x[0-9a-fA-F]+)
    | (?P<dec>\d+)
    | (?P<op>==|!=|<=|>=|<<|>>|[()\[\],+\-*&|^~<>])
    | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
    )
""", re.X)

FUNCS = {
    "XOR": lambda a, b: a ^ b,
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "ADD": lambda a, b: a + b,
    "SUB": lambda a, b: a - b,
    "MUL": lambda a, b: a * b,
    "SHL": lambda a, b: a << b,
    "SHR": lambda a, b: z3.LShR(a, b),
    "SAR": lambda a, b: a >> b,
    "ROL": lambda a, b: z3.RotateLeft(a, z3.simplify(b).as_long() if z3.is_bv_value(
        z3.simplify(b)) else 0),
    "ROR": lambda a, b: z3.RotateRight(a, z3.simplify(b).as_long() if z3.is_bv_value(
        z3.simplify(b)) else 0),
    "NOT": lambda a: ~a,
    "NEG": lambda a: -a,
    "ZEXT8": lambda a: z3.ZeroExt(56, z3.Extract(7, 0, a)),
    "ZEXT16": lambda a: z3.ZeroExt(48, z3.Extract(15, 0, a)),
    "ZEXT32": lambda a: z3.ZeroExt(32, z3.Extract(31, 0, a)),
    "SEXT8": lambda a: z3.SignExt(56, z3.Extract(7, 0, a)),
    "SEXT16": lambda a: z3.SignExt(48, z3.Extract(15, 0, a)),
    "SEXT32": lambda a: z3.SignExt(32, z3.Extract(31, 0, a)),
}


def adapt_width(a, b, fn):
    """按位宽对齐双目操作数。

    字面量常量跟随另一侧的宽度重建：`0xff` 天生是 64 位，跟 8 位的 `r11b`
    直接运算会被 z3 拒绝。两个**变量**位宽不同则是 claim 自己写错了 —— 明确
    报出来，别让 z3 抛栈回溯，那种报错完全看不出问题在 claim。
    """
    if a.size() == b.size():
        return a, b
    if z3.is_bv_value(a):
        return z3.BitVecVal(a.as_long(), b.size()), b
    if z3.is_bv_value(b):
        return a, z3.BitVecVal(b.as_long(), a.size())
    raise SystemExit(
        f"claim 里 {fn} 的两个操作数位宽不同（{a.size()} 位 vs {b.size()} 位）："
        f"用子寄存器名（r11b / eax）或 ZEXT*/SEXT* 显式对齐")


class ClaimParser:
    """递归下降。变量名统一映射到同一批 z3 常量（同名即同变量）。"""

    def __init__(self, width=64, regname=None):
        self.width = width
        self.regname = regname or {}     # name(lower) -> (offset, size)，来自 SLEIGH
        self.vars = {}

    def var(self, name):
        if name not in self.vars:
            # 寄存器名按真实宽度建位向量：claim 里写 `r11b` 就是 8 位、`rax` 是
            # 64 位。否则 `XOR(LOAD8[...], r11b)` 会拿 64 位的 r11 去异或一个 8
            # 位值，z3 抛 sort mismatch —— 栈回溯里根本看不出是 claim 的问题。
            ent = self.regname.get(name.lower())
            w = ent[1] * 8 if ent else self.width
            self.vars[name] = z3.BitVec(name, w)
        return self.vars[name]

    def tokenize(self, s):
        toks, i = [], 0
        while i < len(s):
            m = _TOKEN.match(s, i)
            if not m or m.end() == i:
                if s[i].isspace():
                    i += 1
                    continue
                raise SystemExit(f"claim 里有解析不了的字符：{s[i]!r} @{i}")
            i = m.end()
            for k in ("hex", "dec", "op", "id"):
                if m.group(k) is not None:
                    toks.append((k, m.group(k)))
                    break
        return toks

    def parse(self, s):
        toks = self.tokenize(s)
        self.pos = 0
        self.toks = toks
        e = self.expr()
        if self.pos != len(self.toks):
            raise SystemExit(f"claim 有剩余 token：{self.toks[self.pos:]}")
        return e

    def peek(self):
        return self.toks[self.pos] if self.pos < len(self.toks) else (None, None)

    def eat(self, kind=None, val=None):
        k, v = self.peek()
        if kind and k != kind:
            raise SystemExit(f"claim 语法错：期望 {kind}，实际 {k}:{v}")
        if val is not None and v != val:
            raise SystemExit(f"claim 语法错：期望 {val}，实际 {v}")
        self.pos += 1
        return v

    def expr(self):
        """只处理顶层 == / !=，其余交给 shift 层。"""
        left = self.shift()
        k, v = self.peek()
        if k == "op" and v in ("==", "!="):
            self.eat()
            right = self.shift()
            return ("eq" if v == "==" else "ne", left, right)
        return left

    def shift(self):
        a = self.add()
        k, v = self.peek()
        if k == "op" and v in ("<<", ">>"):
            self.eat()
            b = self.add()
            return (v, a, b)
        return a

    def add(self):
        a = self.mul()
        while True:
            k, v = self.peek()
            if k == "op" and v in ("+", "-", "&", "|", "^"):
                self.eat()
                b = self.mul()
                a = (v, a, b)
            else:
                return a

    def mul(self):
        a = self.unary()
        k, v = self.peek()
        if k == "op" and v == "*":
            self.eat()
            return ("*", a, self.unary())
        return a

    def unary(self):
        k, v = self.peek()
        if k == "op" and v in ("~", "-", "!"):
            self.eat()
            return ("neg" if v == "-" else "not", self.unary())
        return self.atom()

    def atom(self):
        k, v = self.peek()
        if k == "hex":
            self.eat()
            return ("num", int(v, 16))
        if k == "dec":
            self.eat()
            return ("num", int(v, 10))
        if k == "op" and v == "(":
            self.eat()
            e = self.expr()
            self.eat("op", ")")
            return e
        if k == "op" and v == "[":
            # LOAD8 写作 LOAD8[expr] 的方括号形式
            self.eat()
            e = self.expr()
            self.eat("op", "]")
            return e
        if k == "id":
            name = self.eat()
            nk, nv = self.peek()
            if nk == "op" and nv == "[":            # LOAD8[expr] 方括号形式
                self.eat()
                inner = self.expr()
                self.eat("op", "]")
                if not re.fullmatch(r"LOAD(8|16|32|64)", name):
                    raise SystemExit(f"方括号下标只用于 LOAD8/16/32/64，收到 {name}[...]")
                return (name, inner)
            if nk == "op" and nv == "(":
                self.eat()
                args = [self.expr()]
                while self.peek() == ("op", ","):
                    self.eat()
                    args.append(self.expr())
                self.eat("op", ")")
                if re.fullmatch(r"LOAD(8|16|32|64)", name):
                    return (name, args[0])
                return (name, *args)
            return ("var", name)
        raise SystemExit(f"claim 语法错 @ {self.toks[self.pos:self.pos + 3]}")


def claim_to_z3(node, parser, mem):
    """claim AST → z3 表达式。LOAD 走 byte-array 内存模型（小端）。"""
    if node[0] == "num":
        sz = parser.width // 8
        return z3.BitVecVal(node[1] & ((1 << parser.width) - 1), parser.width)
    if node[0] == "var":
        return parser.var(node[1])
    if node[0] == "eq" or node[0] == "ne":
        a, b = claim_to_z3(node[1], parser, mem), claim_to_z3(node[2], parser, mem)
        return (a == b) if node[0] == "eq" else (a != b)
    if node[0] in ("<<", ">>"):
        a, b = claim_to_z3(node[1], parser, mem), claim_to_z3(node[2], parser, mem)
        return (a << b) if node[0] == "<<" else z3.LShR(a, b)
    if node[0] == "+":
        return claim_to_z3(node[1], parser, mem) + claim_to_z3(node[2], parser, mem)
    if node[0] == "-":
        return claim_to_z3(node[1], parser, mem) - claim_to_z3(node[2], parser, mem)
    if node[0] == "*":
        return claim_to_z3(node[1], parser, mem) * claim_to_z3(node[2], parser, mem)
    if node[0] == "&":
        return claim_to_z3(node[1], parser, mem) & claim_to_z3(node[2], parser, mem)
    if node[0] == "|":
        return claim_to_z3(node[1], parser, mem) | claim_to_z3(node[2], parser, mem)
    if node[0] == "^":
        return claim_to_z3(node[1], parser, mem) ^ claim_to_z3(node[2], parser, mem)
    if node[0] == "neg":
        return -claim_to_z3(node[1], parser, mem)
    if node[0] == "not":
        return ~claim_to_z3(node[1], parser, mem)
    if re.fullmatch(r"LOAD(8|16|32|64)", node[0]):
        nbytes = int(node[0][4:]) // 8
        addr = claim_to_z3(node[1], parser, mem)
        return mem_read(mem, addr, nbytes)
    fn = node[0].upper()
    if fn in FUNCS:
        a = claim_to_z3(node[1], parser, mem)
        b = claim_to_z3(node[2], parser, mem) if len(node) > 2 else None
        if b is None:
            return FUNCS[fn](a)
        a, b = adapt_width(a, b, fn)
        return FUNCS[fn](a, b)
    raise SystemExit(f"claim 用了不认识的函数：{node[0]}（可用：{sorted(FUNCS)} / LOAD8...）")


# ---------------------------------------------------------------- 内存模型

def mem_read(mem, addr, nbytes, endian="little"):
    """小端：低地址存低位字节。返回 nbytes*8 位 BV。"""
    parts = [z3.Select(mem, addr + i) for i in range(nbytes)]
    if endian == "little":
        parts = list(reversed(parts))
    out = parts[0]
    for p in parts[1:]:
        out = z3.Concat(out, p)
    return out


def mem_write(mem, addr, nbytes, val, endian="little"):
    out = mem
    for i in range(nbytes):
        byte = z3.Extract(8 * i + 7, 8 * i, val)
        out = z3.Store(out, addr + i, byte)
    return out


# ---------------------------------------------------------------- 符号执行

_ARITH = {
    "INT_ADD": lambda a, b: a + b,
    "INT_SUB": lambda a, b: a - b,
    "INT_MULT": lambda a, b: a * b,
    "INT_AND": lambda a, b: a & b,
    "INT_OR": lambda a, b: a | b,
    "INT_XOR": lambda a, b: a ^ b,
    "INT_LEFT": lambda a, b: a << b,
    "INT_RIGHT": lambda a, b: z3.LShR(a, b),
    "INT_SRIGHT": lambda a, b: a >> b,
    "INT_DIV": lambda a, b: z3.UDiv(a, b),
    "INT_SDIV": lambda a, b: a / b,
    "INT_REM": lambda a, b: z3.URem(a, b),
    "INT_SREM": lambda a, b: z3.SRem(a, b),
}


class SymExec:
    """P-code 流的符号执行（block 级，故意不跨块 —— 控制爆炸半径）。"""

    def __init__(self, lifter, width=64, endian="little"):
        self.lifter = lifter
        self.width = width
        self.endian = endian
        self.mem = z3.Array("MEM", z3.BitVecSort(64), z3.BitVecSort(8))
        self.vals = {}         # (space, offset, size) -> z3 expr
        self.unsupported = []
        self.stops = []        # 控制流指令（block 边界）
        self.loads = {}        # 地址表达式 sexpr -> expr（同一个槽重复读必须同值）

    # --- 寄存器宽度视图：x23(8) 与 w23(4) 同 offset，写一个要更新另一个
    def _reg_siblings(self, v):
        out = []
        for (off, size), name in self.lifter.regmap.items():
            if off == v.offset and size != v.size:
                out.append((off, size))
        return out

    def write_reg(self, v, expr):
        self.vals[("register", v.offset, v.size)] = expr
        for (off, size) in self._reg_siblings(v):
            key = ("register", off, size)
            if size > v.size:
                # 窄写宽读：高位未知 → 只保留低位已知性，高位用 fresh
                hi = z3.BitVec(f"unk_{off:x}_{size}", (size - v.size) * 8)
                self.vals[key] = z3.Concat(hi, expr)
            else:
                self.vals[key] = z3.Extract(size * 8 - 1, 0, expr)

    def read(self, v):
        if v is None:
            return None
        if v.space.name == "const":
            return z3.BitVecVal(v.offset & ((1 << (v.size * 8)) - 1), v.size * 8)
        if v.space.name == "ram":
            return z3.BitVecVal(v.offset, v.size * 8)
        key = (v.space.name, v.offset, v.size)
        if key in self.vals:
            return self.vals[key]
        if v.space.name == "register":
            name = self.lifter.regmap.get((v.offset, v.size), f"reg_{v.offset:x}_{v.size}")
            return z3.BitVec(name.lower(), v.size * 8)   # 统一小写，和 claim 变量对齐
        # unique 未定义 → 未建模
        self.unsupported.append(f"未定义的 unique {vn_key(v)}")
        return z3.BitVec(f"u_{v.offset:x}_{v.size}", v.size * 8)

    def run(self, insns):
        for blk in insns:
            for op in blk["ops"]:
                self.step(op)
        return self

    def step(self, op):
        name = op.opcode.name
        ins = list(op.inputs)
        out = op.output

        if name in ("BRANCHIND", "BRANCH", "CBRANCH", "CALL", "CALLIND", "RETURN"):
            self.stops.append(name)
            return
        if name == "LOAD":
            addr = self.read(ins[1])
            key = addr.sexpr() if hasattr(addr, "sexpr") else str(addr)
            if key not in self.loads:
                self.loads[key] = mem_read(self.mem, addr, out.size, self.endian)
            if out.space.name == "register":
                self.write_reg(out, self.loads[key])
            else:
                self.vals[vn_key(out)] = self.loads[key]
            return
        if name == "STORE":
            addr, val = self.read(ins[1]), self.read(ins[2])
            self.mem = mem_write(self.mem, addr, val.size // 8, val, self.endian)
            self.loads = {}                      # 写后读缓存失效
            return
        if name in ("COPY",):
            e = self.read(ins[0])
            self._set(out, e)
            return
        if name == "INT_ZEXT":
            e = z3.ZeroExt(out.size * 8 - ins[0].size * 8, self.read(ins[0]))
            self._set(out, e)
            return
        if name == "INT_SEXT":
            e = z3.SignExt(out.size * 8 - ins[0].size * 8, self.read(ins[0]))
            self._set(out, e)
            return
        if name == "SUBPIECE":
            e = z3.Extract(out.size * 8 - 1, 0, self.read(ins[0]))
            self._set(out, e)
            return
        if name in _ARITH:
            e = _ARITH[name](self.read(ins[0]), self.read(ins[1]))
            self._set(out, e)
            return
        if name in ("INT_EQUAL", "INT_NOTEQUAL", "INT_LESS", "INT_SLESS",
                    "INT_LESSEQUAL", "INT_SLESSEQUAL", "INT_CARRY", "INT_SCARRY"):
            a, b = self.read(ins[0]), self.read(ins[1])
            if name == "INT_EQUAL":
                e = z3.If(a == b, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            elif name == "INT_NOTEQUAL":
                e = z3.If(a != b, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            elif name == "INT_LESS":
                e = z3.If(z3.ULT(a, b), z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            elif name == "INT_SLESS":
                e = z3.If(a < b, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            elif name == "INT_LESSEQUAL":
                e = z3.If(z3.ULE(a, b), z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            elif name == "INT_SLESSEQUAL":
                e = z3.If(a <= b, z3.BitVecVal(1, 1), z3.BitVecVal(0, 1))
            else:
                e = z3.BitVec(f"flag_{name}", 1)      # carry 不建模，标未知
                self.unsupported.append(f"{name} 未建模（flags 不进 trace）")
            self._set(out, e)
            return
        if name == "BOOL_NEGATE":
            self._set(out, ~self.read(ins[0]))
            return
        if name in ("INT_2COMP",):
            self._set(out, -self.read(ins[0]))
            return
        if name in ("INT_NEGATE",):
            self._set(out, ~self.read(ins[0]))
            return
        if name in ("CALLOTHER", "MULTIEQUAL"):
            self.unsupported.append(f"{name} 不支持（多分支合流，需切块）")
            self._set(out, z3.BitVec(f"unmodelled_{out.offset:x}", out.size * 8))
            return
        if name in ("IMARK", "NOP", "BRANCH", "CBRANCH"):
            return
        self.unsupported.append(f"未处理 opcode {name}")

    def _set(self, out, expr):
        if out is None:
            return
        if out.space.name == "register":
            self.write_reg(out, expr)
        else:
            self.vals[vn_key(out)] = expr


# ---------------------------------------------------------------- 差分测试（FUZZED 档）

def concrete_eval(expr, sub):
    """把变量代入具体值后化简求值。含内存/UF 时返回 None（不假装）。"""
    try:
        e = z3.substitute(expr, sub)
        e = z3.simplify(e)
        if z3.is_bv_value(e):
            return e.as_long()
        return None
    except z3.Z3Exception:
        return None


def differential(truth, claim, parser, timeout_note, trials=400, seed=1234):
    """随机 + 边界值差分。任一处不等 → REFUTED（带反例）。"""
    rnd = random.Random(seed)
    names = sorted(set(parser.vars) | {str(v) for v in z3.z3util.get_vars(truth)})
    vars_ = {n: parser.var(n) for n in names}
    edges = [0, 1, 2, 0x7F, 0x80, 0xFF, 0xFFFF, 0x7FFFFFFF, 0x80000000,
             0xFFFFFFFF, 0x9E3779B9, 0xFFFFFFFFFFFFFFFF - 1, 0xFFFFFFFFFFFFFFFF]
    bad = 0
    for t in range(trials + len(edges)):
        sub = []
        for n, v in vars_.items():
            val = edges[t % len(edges)] if t < len(edges) else rnd.getrandbits(64)
            sub.append((v, z3.BitVecVal(val, v.size())))
        a, b = concrete_eval(truth, sub), concrete_eval(claim, sub)
        if a is None or b is None:
            bad += 1
            continue
        if a != b:
            return {"status": "REFUTED", "counterexample": {
                n: hex(s.as_long()) for (n, _), s in zip(vars_.items(), [x[1] for x in sub])},
                "truth": hex(a), "claim": hex(b)}
    if bad == trials + len(edges):
        return {"status": "UNVERIFIED", "reason": "两边都无法具体化（含内存/未建模项）"}
    return {"status": "FUZZED", "trials": trials + len(edges),
            "note": "差分测试未发现反例，但这不是证明 —— 可信度低一档，必须如实标注"}


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser(description="claim ↔ 真值 等价判定（LLM 提议，Z3 判定）")
    ap.add_argument("--asm", help="要验证的汇编 block")
    ap.add_argument("--bytes", help="或直接给机器码 hex")
    ap.add_argument("--arch", default="arm64", choices=sorted(ARCH_IDS))
    ap.add_argument("--base", default="0")
    ap.add_argument("--addr-column", action="store_true")
    ap.add_argument("--claim", required=True, help="LLM 的可执行断言，如 'x10 == ROL(XOR(x0,0x9E3779B9),13)'")
    ap.add_argument("--target", help="被验证的输出寄存器（缺省取 claim 左侧）")
    ap.add_argument("--timeout", type=int, default=10000, help="Z3 超时毫秒")
    ap.add_argument("--width", type=int, default=64)
    args = ap.parse_args()

    base = int(args.base, 16) if args.base.lower().startswith("0x") else int(args.base)
    lifter = Lifter(args.arch)
    if args.bytes:
        from pcode_lift import assemble_bytes
        items = assemble_bytes(args.bytes, base)
    elif args.asm:
        with open(args.asm, "r", encoding="utf-8", errors="replace") as f:
            items = assemble(parse_asm_text(f.read(), addr_column=args.addr_column),
                             args.arch, base)
    else:
        raise SystemExit("需要 --asm 或 --bytes")

    insns = []
    for addr, asm, data in items:
        insns.extend(lifter.lift_block(addr, asm, data))

    se = SymExec(lifter, width=args.width).run(insns)

    # 目标：claim 左侧的寄存器（或显式 --target）
    left = args.claim.split("==")[0].strip()
    target = args.target or left
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", target):
        raise SystemExit(f"无法确定 target：{target}")
    off_size = lifter.regname.get(target.lower())
    if off_size is None:
        raise SystemExit(f"{target} 不是本架构的寄存器名（用 --target 指定，或改用变量名 claim）")
    truth = se.vals.get(("register", off_size[0], off_size[1]))
    report = {"arch": args.arch, "claim": args.claim, "target": target,
              "unsupported": sorted(set(se.unsupported)), "stops": se.stops}

    if truth is None:
        report["status"] = "UNVERIFIED"
        report["reason"] = f"{target} 在符号执行里没有被写过（block 里没产出该值）"
        print(f"UNVERIFIED：{report['reason']}")
        print(f"  未建模项：{report['unsupported'][:5]}")
        sys.exit(4)

    parser = ClaimParser(width=args.width, regname=lifter.regname)
    node = parser.parse(args.claim)
    if node[0] not in ("eq", "ne"):
        raise SystemExit("claim 顶层必须是 == 比较")
    rhs = claim_to_z3(node[2], parser, se.mem)

    # 宽度适配：claim 写 LOAD8[...] 是 8 位，真值是 64 位寄存器 → 窄的一方零扩展
    if truth.size() != rhs.size():
        w = max(truth.size(), rhs.size())
        if truth.size() < w:
            truth = z3.ZeroExt(w - truth.size(), truth)
        if rhs.size() < w:
            rhs = z3.ZeroExt(w - rhs.size(), rhs)
        report["width_adapt"] = f"窄侧零扩展到 {w} 位"

    # 通道 B 与通道 C 编译到同一 SMT 平面
    solver = z3.Solver()
    solver.set("timeout", args.timeout)
    solver.add(z3.simplify(truth) != z3.simplify(rhs))
    res = solver.check()
    report["truth_expr"] = str(z3.simplify(truth))[:2000]
    report["claim_expr"] = str(z3.simplify(rhs))[:2000]

    if res == z3.unsat:
        report["status"] = "PROVEN"
        print("PROVEN —— Z3 证明二者等价（不存在使它们不同的输入）")
    elif res == z3.sat:
        model = solver.model()
        ce = {}
        for d in model.decls():
            try:
                ce[str(d)] = hex(model[d].as_long())
            except AttributeError:
                ce[str(d)] = str(model[d])
        report["status"] = "REFUTED"
        report["counterexample"] = ce
        print("REFUTED —— 存在反例，把这个输入打回给 LLM 让它修正：")
        for k, v in ce.items():
            print(f"  {k} = {v}")
    else:
        report["status"] = "UNKNOWN(->FUZZED)"
        diff = differential(z3.simplify(truth), z3.simplify(rhs), parser, args.timeout)
        report["differential"] = diff
        print(f"{diff['status']} —— Z3 超时，降级差分测试：{diff.get('note', diff.get('reason',''))}")
        if diff["status"] == "REFUTED":
            print(f"  反例：{diff.get('counterexample')}")

    if report["unsupported"]:
        print("\n未建模项（可信度受此限制，必须如实报告）：")
        for u in report["unsupported"][:8]:
            print("  - " + u)

    code = {"PROVEN": 0, "REFUTED": 2, "FUZZED": 3, "UNVERIFIED": 4}.get(
        report["status"].split("(")[0], 4)
    sys.exit(code)


if __name__ == "__main__":
    main()
