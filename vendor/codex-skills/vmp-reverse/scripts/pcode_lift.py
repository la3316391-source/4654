#!/usr/bin/env python3
"""VMP 还原 · P-code 两代 IR 提升器（第一代静态骨架 / 第二代 trace 折叠影子）。

第一代 = 原始汇编 --SLEIGH--> P-code，语义完整、无值。
第二代 = 第一代 + trace 值 --> varnode 折叠 + 常量折叠，带具体值。

对齐方式：两代从同一批字节、同一套 SLEIGH 提升，unique varnode 分配是确定性的，
共享同一命名空间。PC 锚点一律用 RVA / 相对偏移，绝不用绝对地址（ASLR 会漂）。

用法：
  # 连续汇编块（handler 通常是连续的）
  pcode_lift.py --asm handler.s --arch arm64 --base 0x2e87e8 --mode both

  # 带地址的逐行汇编（不连续时逐行提升，保证 PC 相对指令目标正确）
  pcode_lift.py --asm trace.asm --arch x64 --addr-column

  # 带 trace 值（TSV：序号 TAB 绝对地址 TAB RVA TAB "asm" TAB {读} TAB {写}）
  pcode_lift.py --asm handler.s --arch arm64 --base 0x2e87e8 --trace run.tsv --mode both --json out.json

依赖：pypcode + keystone-engine（见 scripts/mkvenv.sh）。纯 stdlib 无此二者时会明确报错。
"""

import argparse
import json
import re
import sys

ARCH_IDS = {
    "arm64": "AARCH64:LE:64:v8A",
    "aarch64": "AARCH64:LE:64:v8A",
    "x64": "x86:LE:64:default",
    "x86-64": "x86:LE:64:default",
    "x86": "x86:LE:32:default",
    "arm": "ARM:LE:32:v8",
}

KS_ARCH = {
    "arm64": ("KS_ARCH_ARM64", "KS_MODE_LITTLE_ENDIAN", "arm64"),
    "aarch64": ("KS_ARCH_ARM64", "KS_MODE_LITTLE_ENDIAN", "arm64"),
    "x64": ("KS_ARCH_X86", "KS_MODE_64", "x86"),
    "x86-64": ("KS_ARCH_X86", "KS_MODE_64", "x86"),
    "x86": ("KS_ARCH_X86", "KS_MODE_32", "x86"),
    "arm": ("KS_ARCH_ARM", "KS_MODE_ARM", "arm"),
}

# ---------------------------------------------------------------- 加载依赖

try:
    import pypcode  # noqa
except ImportError:  # pragma: no cover
    sys.exit("缺少 pypcode。跑 scripts/mkvenv.sh 建好 venv，再用该 venv 的 python 执行本脚本。")

try:
    import keystone  # noqa
    _HAVE_KS = True
except ImportError:
    _HAVE_KS = False


# ---------------------------------------------------------------- 基础工具

_ADDR_PREFIX = re.compile(r"^\s*(?:0x)?([0-9a-fA-F]{4,16})\s*[:：]?\s+(.*\S)\s*$")


def _is_hex_addr(tok):
    return re.fullmatch(r"(?:0x)?[0-9a-fA-F]{4,16}", tok) is not None


def parse_asm_text(text, addr_column=False):
    """返回 [(addr_or_None, mnemonic_line), ...]，剔除注释/空行。

    addr_column=True 时强制要求行首是地址。
    """
    out = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        # 去掉行尾注释（保留 # 立即数：# 后面是 0x 数字时不当注释）
        line = re.sub(r"(?<![#\w])(//|;).*$", "", line).rstrip()
        if not line:
            continue
        m = _ADDR_PREFIX.match(line)
        if m and _is_hex_addr(line.split()[0].rstrip(":")):
            out.append((int(m.group(1), 16), m.group(2).strip()))
        else:
            if addr_column:
                raise SystemExit(f"行缺少地址前缀：{raw}")
            out.append((None, line.strip()))
    return out


def assemble(lines, arch, base):
    """把 [(addr, asm)] 汇编成 [(addr, asm, bytes)]。

    - 全部带地址 → 逐行单独汇编（不连续也正确，PC 相对指令目标精确）
    - 全部无地址 → 一次性汇编（假设连续）
    """
    if not _HAVE_KS:
        raise SystemExit("缺少 keystone。用它汇编明文汇编；已有字节时用 --bytes 参数绕过。")
    a = getattr(keystone, KS_ARCH[arch][0])
    mode = getattr(keystone, KS_ARCH[arch][1])
    ks = keystone.Ks(a, mode)
    out = []
    if all(x[0] is not None for x in lines):
        for addr, asm in lines:
            try:
                enc, _ = ks.asm(asm, addr=addr)
            except keystone.KsError as e:
                raise SystemExit(f"keystone 汇编失败 @{hex(addr)}: {asm} ({e}). "
                                 f"若是 ARMv8.1 LSE 原子指令，keystone 不认，改用 llvm-mc 取编码。")
            if not enc:
                raise SystemExit(f"keystone 无输出 @{hex(addr)}: {asm}")
            out.append((addr, asm, bytes(enc)))
        return out
    # 连续块（无地址列）
    if arch not in ("arm64", "aarch64", "arm"):
        # x86/x64 是变长指令：把整段一次性汇编再按固定长度切分必然错位
        # （旧实现每条都拿整段机器码去翻译，等于喂垃圾给 SLEIGH）。
        # 逐条汇编，用 keystone 返回的长度推进地址；相对跳转靠 addr= 编码。
        addr = base or 0
        for _, asm in lines:
            try:
                enc, _ = ks.asm(asm, addr=addr)
            except keystone.KsError as e:
                raise SystemExit(f"keystone 汇编失败 @{hex(addr)}: {asm} ({e})")
            if not enc:
                raise SystemExit(f"keystone 无输出 @{hex(addr)}: {asm}")
            out.append((addr, asm, bytes(enc)))
            addr += len(enc)
        return out

    text = "\n".join(x[1] for x in lines)
    enc, _ = ks.asm(text, addr=base or 0)
    if not enc:
        raise SystemExit("keystone 汇编整体失败（检查语法/架构是否匹配）")
    data = bytes(enc)
    # arm64/arm 定长 4 字节
    step = 4
    addr = base or 0
    for _, asm in lines:
        out.append((addr, asm, data[:step]))
        data = data[step:]
        addr += step
    return out


def assemble_bytes(hexstr, base):
    return [(base, "<bytes>", bytes.fromhex(hexstr.replace(" ", "").replace("0x", "")))]


# ---------------------------------------------------------------- varnode 模型

def vn_str(v, norm_space=False):
    if v is None:
        return "None"
    off = 0 if (norm_space and v.space.name == "const") else v.offset
    return f"{v.space.name}[{hex(off)}:{v.size}]"


def vn_key(v):
    """varnode 身份 = (space, offset, size)。跨指令唯一可信的身份。"""
    return (v.space.name, v.offset, v.size)


def vn_reg_name(v, regmap):
    """register space 的 varnode → 寄存器名（x23 / w23）。按 offset+size 查表。"""
    if v is None or v.space.name != "register":
        return None
    return regmap.get((v.offset, v.size))


# ---------------------------------------------------------------- translate

class Lifter:
    def __init__(self, arch):
        self.arch = arch
        self.ctx = pypcode.Context(ARCH_IDS[arch])  # 构造成本高，只做一次
        self.regmap = {}       # (offset,size) -> name
        self.regname = {}      # name -> (offset,size)
        for k, name in self.ctx.getAllRegisters().items():
            self.regmap[(k.offset, k.size)] = name
            self.regname[name] = (k.offset, k.size)
            # x86-64 registers are spelled in caps by SLEIGH (RAX/R11B) while
            # aarch64 ones are lower case (x23/w23); the trace side normalises
            # to lower case, so register a lower-case alias or x86 folding
            # silently does nothing at all.
            self.regname.setdefault(name.lower(), (k.offset, k.size))
        self.space_marker = None  # LOAD/STORE 第一个输入的随机化空间标记常量

    def _normalize_space_marker(self, ops):
        """LOAD/STORE 的 inputs[0] 是 pypcode 每次建 Context 随机化的 ram 空间标记，
        必须归一成 0，否则跨进程重跑所有第二代 IR 全对不上。"""
        for op in ops:
            if op.opcode.name in ("LOAD", "STORE") and op.inputs:
                v = op.inputs[0]
                if v.space.name == "const":
                    if self.space_marker is None:
                        self.space_marker = v.offset
                # 记录后统一改写（PcodeOp 是只读的，输出时按 marker 判定）
        return ops

    def lift_block(self, addr, asm, data_bytes):
        """一条（或一小块）指令 → 按 IMARK 切段的 p-code 列表。"""
        tr = self.ctx.translate(data_bytes, base_address=addr)
        self._normalize_space_marker(tr.ops)
        insns = []
        cur = None
        for op in tr.ops:
            if op.opcode.name == "IMARK":
                cur = {"ea": op.inputs[0].offset if op.inputs else addr, "asm": asm, "ops": []}
                insns.append(cur)
                continue
            if cur is None:
                cur = {"ea": addr, "asm": asm, "ops": []}
                insns.append(cur)
            cur["ops"].append(op)
        if not insns:
            insns.append({"ea": addr, "asm": asm, "ops": []})
        return insns


# ---------------------------------------------------------------- trace 解析

def parse_trace(path):
    """解析类 unix 风格 trace TSV：
    序号 \t 绝对地址 \t RVA \t "asm" \t {读寄存器} \t {写寄存器} [\t {内存}]

    返回 {rva_int: {"seq":.., "asm":.., "read":{REG:val}, "write":{REG:val}}}。
    宽松处理：列数不定、JSON 列可能为空对象、寄存器名大小写不限。
    """
    rows = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            cols = line.split("\t")
            if len(cols) < 4:
                cols = re.split(r"\s{2,}", line)
            if len(cols) < 4:
                continue
            try:
                rva = int(cols[2].strip(), 16)
            except ValueError:
                continue
            rec = {"seq": cols[0].strip(), "abs": cols[1].strip(),
                   "asm": cols[3].strip().strip('"'), "read": {}, "write": {}, "mem": {}}
            for i, key in ((4, "read"), (5, "write"), (6, "mem")):
                if i < len(cols) and cols[i].strip() not in ("", "{}"):
                    try:
                        d = json.loads(cols[i])
                        rec[key] = {k.upper(): v for k, v in d.items()}
                    except json.JSONDecodeError:
                        pass
            rows[rva] = rec
    return rows


# ---------------------------------------------------------------- 常量折叠

_ALL_CONST_OK = {
    "INT_ADD", "INT_SUB", "INT_MULT", "INT_AND", "INT_OR", "INT_XOR",
    "INT_LEFT", "INT_RIGHT", "INT_SRIGHT", "INT_DIV", "INT_SDIV",
    "INT_ZEXT", "INT_SEXT", "INT_EQUAL", "INT_NOTEQUAL",
    "INT_LESS", "INT_SLESS", "INT_LESSEQUAL", "INT_SLESSEQUAL",
    "INT_2COMP", "INT_NEGATE", "BOOL_NEGATE", "SUBPIECE", "COPY",
}

_MASK64 = (1 << 64) - 1


def _fit(val, size):
    if size >= 8:
        return val & _MASK64 if size == 8 else val & ((1 << (size * 8)) - 1)
    return val & ((1 << (size * 8)) - 1)


def _eval(opname, ins, out_size):
    """全 const 输入时求值。算不出返回 None（宁可不折，不可折错）。"""
    if opname not in _ALL_CONST_OK or not ins:
        return None
    a = ins[0].offset
    b = ins[1].offset if len(ins) > 1 else None
    try:
        if opname == "COPY":
            r = a
        elif opname == "INT_ADD":
            r = a + b
        elif opname == "INT_SUB":
            r = a - b
        elif opname == "INT_MULT":
            r = a * b
        elif opname == "INT_AND":
            r = a & b
        elif opname == "INT_OR":
            r = a | b
        elif opname == "INT_XOR":
            r = a ^ b
        elif opname == "INT_LEFT":
            r = a << (b & 0xFF)
        elif opname == "INT_RIGHT":
            r = a >> (b & 0xFF)
        elif opname == "INT_SRIGHT":
            sa = a if a < (1 << 63) else a - (1 << 64)
            r = sa >> (b & 0xFF)
        elif opname == "INT_ZEXT":
            r = a
        elif opname == "INT_SEXT":
            sw = ins[0].size * 8
            r = a if a < (1 << (sw - 1)) else a - (1 << sw)
        elif opname == "INT_2COMP":
            r = -a
        elif opname == "INT_NEGATE":
            r = ~a
        elif opname == "INT_EQUAL":
            return 1 if a == b else 0
        elif opname == "INT_NOTEQUAL":
            return 1 if a != b else 0
        elif opname == "INT_LESS":
            return 1 if a < b else 0
        elif opname == "INT_SLESS":
            sa = a if a < (1 << 63) else a - (1 << 64)
            sb = b if b < (1 << 63) else b - (1 << 64)
            return 1 if sa < sb else 0
        else:
            return None
        return _fit(r, out_size)
    except Exception:
        return None


# ---------------------------------------------------------------- 折叠核心

class ConstVN:
    """一个可折叠的 const varnode（避免依赖 pypcode 构造，只用属性访问垫片）。"""

    __slots__ = ("offset", "size", "space")

    def __init__(self, val, size, space):
        self.offset = val
        self.size = size
        self.space = space


class _ConstSpace:
    name = "const"

    def __repr__(self):
        return "const"


_CONST_SPACE = _ConstSpace()


def _mk_const(val, size):
    return ConstVN(val, size, _CONST_SPACE)


def _const_like(v, val):
    return _mk_const(_fit(val, v.size), v.size)


def _build_env(rec, lifter):
    """把 trace 的 read / write 列拆成两套独立环境。

    **读列折源、写列折目标 —— 绝不能混。**
    帖子的规则：read 列是执行前的值，write 列是执行后的值。
    把两者合并成一个 dict，write 会覆盖 read，源就被污染成"执行后的值"，
    于是 `add w9, w9, #1`（W9: 0x0 → 0x1）会被算成 0x1+0x1=0x2。
    """
    by_name, by_off = {}, {}
    for k, v in (rec or {}).items():
        try:
            ival = int(v, 16) if isinstance(v, str) else int(v)
        except (TypeError, ValueError):
            continue
        nm = k.lower()
        by_name[nm] = ival
        if nm in lifter.regname:
            off, size = lifter.regname[nm]
            by_off.setdefault(off, []).append((size, ival))
    return by_name, by_off


def _lookup_reg(v, by_name, by_off, lifter):
    """按 offset 认寄存器（不按名字）：名字命中优先，否则同 offset 的其它宽度换算。

    宽度换算两条方向都安全：
      窄值填宽位 → 低位相同、高位零扩展（ARM64 写 wN 会清零高 32 位）
      宽值填窄位 → 取低位截断
    """
    if by_name:
        nm = lifter.regmap.get((v.offset, v.size))
        if nm and nm.lower() in by_name:
            return by_name[nm.lower()]
    for size, val in by_off.get(v.offset, []):
        if size == v.size:
            return val
        mask = (1 << (v.size * 8)) - 1
        return val & mask
    return None


def fold_instruction(ops, rec, lifter):
    """第二代：把 trace 的值折进 varnode。

    两步：1) 替换（读列 → 源 varnode 换成常量）2) 常量折叠（能算的算出来）。
    顺序不能反：unique 的值 trace 不记，只能靠输入折成常量后化简消掉。
    最后再用写列对目标寄存器做一次反折（LOAD 这类"地址→值"trace 没记的，
    只能靠输出寄存器已知之后反向折）。

    返回 (folded_ops, notes)。folded_ops 里每个元素是 (opname, out, ins)。
    """
    read_by_name, read_by_off = _build_env((rec or {}).get("read", {}), lifter)
    write_by_name, write_by_off = _build_env((rec or {}).get("write", {}), lifter)

    notes = []
    folded = []
    const_out = {}       # varnode key -> 常量（本指令内传播）

    for op in ops:
        name = op.opcode.name
        ins = list(op.inputs)
        out = op.output

        # 1) 替换：输入寄存器 varnode → trace 读列常量
        new_ins = []
        for v in ins:
            key = vn_key(v)
            if v.space.name in ("unique", "register") and key in const_out:
                # 指令内传播优先于 trace 读列：本指令较早的 p-code 已经写过它，
                # 那么这个新值才是本 op 的输入，而不是 trace 记的执行前值。
                # cwde 是教科书案例：EAX = sext(AX) 然后 RAX = zext(EAX)，
                # 第二个 op 若折执行前 EAX，会得到一个 CPU 从未产生的值。
                new_ins.append(const_out[key])
                continue
            folded_val = (_lookup_reg(v, read_by_name, read_by_off, lifter)
                          if v.space.name == "register" else None)
            if folded_val is not None:
                new_ins.append(_mk_const(folded_val, v.size))
                rn = lifter.regmap.get((v.offset, v.size), f"reg{v.offset:x}")
                notes.append(f"折源 {rn}={hex(folded_val)}")
            else:
                new_ins.append(v)

        # 2) 常量折叠（仅当全部输入为 const）
        new_out = out
        computed = None
        if out is not None and new_ins and all(i.space.name == "const" for i in new_ins):
            computed = _eval(name, new_ins, out.size)
            if computed is not None:
                new_out = _mk_const(computed, out.size)
                const_out[vn_key(out)] = new_out
                notes.append(f"折中间 {vn_str(out)} -> const[{hex(computed)}]")
        elif out is not None:
            const_out.pop(vn_key(out), None)   # 输出不可知 → 该槽位常量失效

        # 3) 写列反折：目标寄存器已知 → 直接折输出（并交叉校验第 2 步）
        if out is not None and out.space.name == "register":
            wval = _lookup_reg(out, write_by_name, write_by_off, lifter)
            if wval is not None:
                rn = lifter.regmap.get((out.offset, out.size), f"reg{out.offset:x}")
                if computed is not None and computed != (wval & ((1 << (out.size * 8)) - 1)):
                    notes.append(f"!! 折叠值 {hex(computed)} 与 trace 写列 {rn}={hex(wval)} 不符（查架构语义/位宽）")
                new_out = _mk_const(wval, out.size)
                const_out[vn_key(out)] = new_out
                notes.append(f"折目标 {rn}={hex(wval)}")

        folded.append((name, new_out, new_ins))

    # 去重保序
    seen, uniq = set(), []
    for n in notes:
        if n not in seen:
            seen.add(n)
            uniq.append(n)
    return folded, uniq


def render(opname, out, ins, marker=None):
    o = vn_str(out)
    i = ", ".join(vn_str(x) for x in ins)
    if opname in ("LOAD", "STORE") and ins:
        # 归一空间标记：把第一个输入写成 (ram)
        i = "(ram)" + (", " + ", ".join(vn_str(x) for x in ins[1:]) if len(ins) > 1 else "")
    return f"{opname:<12} {o} = [{i}]"


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser(description="VMP 还原 · P-code 两代 IR 提升器")
    ap.add_argument("--asm", help="汇编文本文件")
    ap.add_argument("--bytes", help="十六进制机器码（跳过 keystone）")
    ap.add_argument("--arch", default="arm64", choices=sorted(ARCH_IDS))
    ap.add_argument("--base", default="0", help="基地址（RVA 起点），如 0x2e87e8")
    ap.add_argument("--addr-column", action="store_true", help="汇编行首带地址（逐行单独提升）")
    ap.add_argument("--trace", help="trace TSV（第二代折叠用）")
    ap.add_argument("--mode", default="both", choices=["gen1", "gen2", "both"])
    ap.add_argument("--json", help="输出 JSON 路径")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 条指令（0=全部）")
    args = ap.parse_args()

    base = int(args.base, 16) if args.base.lower().startswith("0x") else int(args.base)
    lifter = Lifter(args.arch)

    if args.bytes:
        items = assemble_bytes(args.bytes, base)
    elif args.asm:
        with open(args.asm, "r", encoding="utf-8", errors="replace") as f:
            lines = parse_asm_text(f.read(), addr_column=args.addr_column)
        if args.limit:
            lines = lines[: args.limit]
        items = assemble(lines, args.arch, base)
    else:
        raise SystemExit("需要 --asm 或 --bytes")

    trace = parse_trace(args.trace) if args.trace else {}

    report = {"arch": args.arch, "sleigh": ARCH_IDS[args.arch], "base": hex(base),
              "space_marker_normalized": True, "instructions": []}
    for addr, asm, data in items:
        blocks = lifter.lift_block(addr, asm, data)
        for blk in blocks:
            rec = trace.get(blk["ea"]) if trace else None
            entry = {"ea": hex(blk["ea"]), "asm": blk["asm"],
                     "gen1": [render(o.opcode.name, o.output, list(o.inputs)) for o in blk["ops"]]}
            # 指令地址不在 trace 里时，按 asm 文本兜底匹配（RVA 不一致的场景）
            if trace and rec is None:
                for k, v in trace.items():
                    if v.get("asm") == blk["asm"]:
                        rec = v
                        break
            if args.mode in ("gen2", "both"):
                folded, notes = fold_instruction(blk["ops"], rec, lifter)
                entry["gen2"] = [render(n, o, i) for (n, o, i) in folded]
                entry["fold_notes"] = notes
                if rec:
                    entry["trace"] = {"seq": rec["seq"], "read": rec["read"], "write": rec["write"]}
            report["instructions"].append(entry)

    # 人读输出
    for e in report["instructions"]:
        print(f"\n=== {e['ea']}  {e['asm']}")
        if args.mode in ("gen1", "both"):
            print("  -- 第一代（SLEIGH 骨架）--")
            for line in e["gen1"]:
                print("    " + line)
        if args.mode in ("gen2", "both") and e.get("gen2"):
            print("  -- 第二代（trace 折叠影子）--")
            for line in e["gen2"]:
                print("    " + line)
            for n in e.get("fold_notes", []):
                print("    # " + n)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
        print(f"\nJSON -> {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
