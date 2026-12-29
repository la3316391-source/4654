#!/usr/bin/env python3
"""VMP 还原 · varnode 层锚点追踪（读 IP / 读写虚拟寄存器 / 查 dispatch 表）。

核心认知（踩坑换来的）：
  「锚点寄存器不该在指令层找，该在 varnode 层找」。
  汇编层看 `ldr w9, [x23]` 是「引用了 x23」；
  P-code 层看 x23 只是一条 COPY 的源，真正读内存那条 LOAD 的地址是个 unique。
  所以按 `space == register and name == x23` 扫 inputs，只会收上来一堆 COPY，啥也说明不了。

另一个必须遵守的规矩：**按 offset 认寄存器，别按名字**。
  x23 与 w23 的 offset 完全相同（0x40b8），只有 size 不同（8 / 4）。
  按名字认会漏掉 w23；按 offset 认，两个视图自动归到同一个槽。
  同理：按寄存器**值**认锚点也行不通（同一个 handler 在不同 VM 调用里 ctx 分配位置不同），
  必须按 offset。

用法：
  # 自动发现基址寄存器（被用作 LOAD/STORE 地址根的那几个），并给出读写语义报告
  varnode_anchor.py --asm handler.s --arch arm64 --base 0x2e87e8 --auto

  # 手工给锚点命名（更准）
  varnode_anchor.py --asm handler.s --arch arm64 --base 0x2e87e8 \
      --seed x23=ip --seed x24=regf --seed x25=table

输出：候选基址寄存器表 + 每个锚点的读写点 + 一句语义草图。
"""

import argparse
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pcode_lift import Lifter, ARCH_IDS, parse_asm_text, assemble, assemble_bytes, vn_str  # noqa: E402

LOAD_STORE = ("LOAD", "STORE")
# 不参与色传播的 op（值语义上的「透明」操作）
PASSTHRU = ("COPY", "INT_ZEXT", "INT_SEXT", "SUBPIECE")


class Insn:
    """一条汇编 → 其 p-code 段（IMARK 到下一个 IMARK）。"""

    def __init__(self, ea, asm, ops):
        self.ea, self.asm, self.ops = ea, asm, ops


def build_insns(lifter, items):
    out = []
    for addr, asm, data in items:
        for blk in lifter.lift_block(addr, asm, data):
            out.append(Insn(blk["ea"], blk["asm"], blk["ops"]))
    return out


def find_def_in_insn(insn, vn):
    """在单条指令内回溯 varnode 的 def（unique 生命周期只在单条指令内）。"""
    key = (vn.space.name, vn.offset, vn.size)
    for op in insn.ops:
        if op.output is None:
            continue
        o = op.output
        if (o.space.name, o.offset, o.size) == key:
            return op
    return None


def address_roots(insn, vn, depth=0):
    """回溯地址表达式，收集其中的 register varnode（「地址根」）。"""
    if vn is None or depth > 8:
        return set()
    if vn.space.name == "register":
        return {(vn.offset, vn.size)}
    if vn.space.name == "const":
        return set()
    if vn.space.name == "unique":
        d = find_def_in_insn(insn, vn)
        if d is None:
            return set()
        roots = set()
        for i in d.inputs:
            roots |= address_roots(insn, i, depth + 1)
        return roots
    return set()


def collect_candidates(insns, lifter):
    """统计每个 register（按 offset+size）被当作 LOAD/STORE 地址根的次数。"""
    cnt = collections.Counter()
    detail = collections.defaultdict(list)
    for insn in insns:
        for op in insn.ops:
            if op.opcode.name not in LOAD_STORE or len(op.inputs) < 2:
                continue
            addr = op.inputs[1]           # inputs[0] 是随机化空间标记，不是地址！
            for off, size in address_roots(insn, addr):
                cnt[(off, size)] += 1
                detail[(off, size)].append((insn.ea, insn.asm, op.opcode.name))
    return cnt, detail


def mark_colors(insns, lifter, seeds):
    """前向标记（一趟，P-code 是 SSA 序，def 先于 use）。

    规则：
      普通 op : 输出继承所有输入的色（并集）；输入全无色 → 清色（寄存器被重新赋值）
      LOAD    : 地址有色 ≠ 读出来的值有色 —— 把地址的色换成「值」色（ip → ipval）落到输出
      STORE   : 不产值，但地址/值的色要在扫到时就记下来（分类必须在扫的过程中做，
                因为 unique 的 offset 会被复用，回头再统一看那一格早被覆盖了）

    返回：color[(space,offset,size)] = set(色)，以及事件表。
    """
    color = {}
    events = []

    def cget(v):
        return set(color.get((v.space.name, v.offset, v.size), ()))

    def cset(v, cols):
        key = (v.space.name, v.offset, v.size)
        if cols:
            color[key] = set(cols)
        else:
            color.pop(key, None)

    # 种子色
    for regname, cname in seeds.items():
        if regname not in lifter.regname:
            continue
        off, size = lifter.regname[regname]
        for (o, s) in lifter.regmap:
            if o == off:                    # 同 offset 的所有宽度视图（x23 / w23）一起种
                color[("register", o, s)] = {cname}

    for insn in insns:
        for op in insn.ops:
            name = op.opcode.name
            if name == "IMARK":
                continue
            ins = list(op.inputs)
            out = op.output

            if name == "LOAD" and len(ins) >= 2:
                acols = cget(ins[1])
                if acols:
                    vcols = {c + "val" for c in acols}
                    events.append({"ea": hex(insn.ea), "asm": insn.asm, "kind": "LOAD",
                                   "addr_colors": sorted(acols), "text": vn_str(ins[1])})
                else:
                    vcols = set()
                if out is not None:
                    # 读出来的值继承「值色」；同时保留输出的原色（若被覆盖则为空）
                    cset(out, vcols)

            elif name == "STORE" and len(ins) >= 3:
                acols, vcols = cget(ins[1]), cget(ins[2])
                events.append({"ea": hex(insn.ea), "asm": insn.asm, "kind": "STORE",
                               "addr_colors": sorted(acols), "val_colors": sorted(vcols),
                               "addr": vn_str(ins[1]), "val": vn_str(ins[2])})

            else:
                if out is None:
                    continue
                cols = set()
                for i in ins:
                    cols |= cget(i)
                cset(out, cols)
    return color, events


def classify(events, seeds_name_of=None):
    """把事件翻成人话：读 IP / 写 IP / 读虚拟寄存器 / 写虚拟寄存器 / dispatch。

    events 里的地址色本身就是种子名（ip / regf / table），不要再做一次反查。
    """
    out = []
    for e in events:
        ac = e.get("addr_colors", [])
        if e["kind"] == "LOAD":
            if "ip" in ac:
                out.append(("读 IP", e))
            elif "regf" in ac:
                out.append(("读虚拟寄存器 regs[idx]", e))
            elif "table" in ac:
                out.append(("dispatch 查表 → 下一个 handler", e))
            else:
                out.append(("普通 LOAD", e))
        else:
            if "ip" in ac:
                out.append(("写 IP（新 IP 在 STORE 的值输入）", e))
            elif "regf" in ac:
                out.append(("写虚拟寄存器", e))
            else:
                out.append(("普通 STORE", e))
    return out


def main():
    ap = argparse.ArgumentParser(description="varnode 层锚点追踪")
    ap.add_argument("--asm")
    ap.add_argument("--bytes")
    ap.add_argument("--arch", default="arm64", choices=sorted(ARCH_IDS))
    ap.add_argument("--base", default="0")
    ap.add_argument("--addr-column", action="store_true")
    ap.add_argument("--seed", action="append", default=[], metavar="REG=NAME",
                    help="锚点：寄存器=颜色名，如 x23=ip（可重复）")
    ap.add_argument("--auto", action="store_true", help="自动发现基址寄存器候选")
    ap.add_argument("--top", type=int, default=8, help="--auto 显示前 N 个候选")
    args = ap.parse_args()

    base = int(args.base, 16) if args.base.lower().startswith("0x") else int(args.base)
    lifter = Lifter(args.arch)

    if args.bytes:
        items = assemble_bytes(args.bytes, base)
    elif args.asm:
        with open(args.asm, "r", encoding="utf-8", errors="replace") as f:
            items = assemble(parse_asm_text(f.read(), addr_column=args.addr_column), args.arch, base)
    else:
        raise SystemExit("需要 --asm 或 --bytes")

    insns = build_insns(lifter, items)
    cnt, detail = collect_candidates(insns, lifter)

    print(f"# 指令数 {len(insns)}，基址候选（被当作 LOAD/STORE 地址根）")
    def name_of(off, size):
        return lifter.regmap.get((off, size), f"reg_{off:x}_{size}")

    for (off, size), c in cnt.most_common(args.top):
        reads = sum(1 for d in detail[(off, size)] if d[2] == "LOAD")
        writes = sum(1 for d in detail[(off, size)] if d[2] == "STORE")
        print(f"  {name_of(off, size):<6} offset={hex(off):<8} size={size}  "
              f"地址根次数={c:<4} 读(LOAD)={reads} 写(STORE)={writes}")
        # 按 offset 提示：写回同一个地址根的 store 通常就是 IP
    print("\n  # 判读提示：既被 LOAD 读、又被 STORE 写（回同一个基址）的那一个，通常是 IP 指针槽；")
    print("  #           只在 [base + idx*8] 形态里出现、且次数最密的是虚拟寄存器文件；")
    print("  #           只在 handler 尾部出现一次、被用于 LOAD 成 pc 的是 dispatch 表。")

    seeds = {}
    for s in args.seed:
        if "=" not in s:
            raise SystemExit(f"--seed 格式应为 REG=NAME：{s}")
        reg, nm = s.split("=", 1)
        seeds[reg.lower()] = nm

    if args.auto and not seeds:
        # 自动种子：拿地址根次数最高的三个，按读写形态粗判
        picks = [k for k, _ in cnt.most_common(3)]
        for i, (off, size) in enumerate(picks):
            clicks = sum(1 for d in detail[(off, size)] if d[2] == "LOAD")
            cstores = sum(1 for d in detail[(off, size)] if d[2] == "STORE")
            nm = "cand%d" % i
            if clicks and cstores:
                nm = "ip"          # 读写都有 → IP 槽
            elif i == len(picks) - 1:
                nm = "table"
            else:
                nm = "regf" if nm == "cand%d" % i and clicks else nm
            for n2, (o2, s2) in lifter.regname.items():
                if o2 == off:
                    seeds[n2] = nm
        print(f"\n# --auto 选出的锚点：{ {k: v for k, v in seeds.items() if v != 'cand0'} }")

    if not seeds:
        print("\n# 未指定锚点且未 --auto，只输出候选表。")
        return

    color, events = mark_colors(insns, lifter, seeds)
    rows = classify(events)
    print(f"\n# 锚点事件（{len(rows)} 条）")
    for kind, e in rows:
        if e["kind"] == "STORE":
            extra = f" val={e.get('val','')} val_colors={e.get('val_colors')}"
        else:
            extra = f" addr={e.get('text','')} addr_colors={e.get('addr_colors')}"
        print(f"  {e['ea']:<12} {kind:<26} {e['asm']}{extra}")


if __name__ == "__main__":
    main()
