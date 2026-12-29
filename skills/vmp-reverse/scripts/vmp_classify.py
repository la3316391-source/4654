#!/usr/bin/env python3
"""VMP handler 分类器：把切好的 handler 段逐个定性，并给出槽位/寄存器/立即数。

    序号 / 段 / 入口  |  类型      |  slot  reg      imm
    17   seg  0x5e57a2 | vPopReg   |   3    rbx
    18   seg  0x5e57ce | vPushImm  |   —    —        0x1234
    ...

设计目标：把「读 trace + 看汇编」这一步从人的工作变成脚本的结论 —— 分类器的输出是
**有类型的 VM 指令流**，后面接字节码反汇编器或直接喂给 LLM。

## 算法出处（独立实现，非代码移植）

三条判据链参考了公开实现，全部重写为 Python（原实现为 GPL-3.0，此处只用其方法）：

- 段切分、段内 def-use、两种 vmStack 寻址、逐段 vmCode 探测、
  「语义 STORE/LOAD」计数门卫
    ← DisassembleVmp `engine/src/vmp/vmp_classifier.cpp`
      （该文件显式对标 VmpHelper `src/VmpCore/VmpBlockBuilder.cpp` 的 `tryMatch_*` 链）
- 死代码消除（反向活跃 + RuleVmpEarlyRemoval）
    ← DisassembleVmp `engine/src/vmp/vmp_dead.cpp` / VmpHelper `ActionVmpHandlerDeadCode`
- vmRegBase 投票、vmCode / vmStack 自动探测
    ← DisassembleVmp `engine/src/vmp/vmp_analyzer.cpp`（`detect_vmreg` / `detect_vmcode_vmstack`）

判据细节与术语对照见 `references/handler-classes.md`。

## 判据表（匹配顺序不能换）

| 类型 | 判据 |
|---|---|
| vPopReg | vmRegFile STORE + vmStack LOAD |
| vPushReg | vmStack STORE + vmRegFile LOAD |
| vPushImm | vmStack STORE + vmCode LOAD，且**无** vmRegFile LOAD |
| vReadMem | 语义 stores == 1 且 语义 loads == 3 |
| vWriteMem | 语义 stores == 2 且 语义 loads == 2 |
| vLogicalOp | 无 vmStack 参与 + vmRegFile STORE + vmRegFile LOAD >= 2 |
| vExit | live_loads >= 7 且 live_stores == 0 |

「语义 STORE」= STORE 的目标地址溯源到 vmStack；「语义 LOAD」= LOAD 的地址溯源到
vmStack / vmCode。必须先排除 vmStack，否则会把它误判成 vmRegFile。
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pcode_lift import Lifter, ARCH_IDS, assemble, vn_str  # noqa: E402
from trace_slice import parse_trace, is_indirect_jump  # noqa: E402

# x86-64 GPR 的 SLEIGH offset（与 Ghidra 一致）：死代码消除的初始活跃集
GPR_OFFS = [0x00, 0x08, 0x10, 0x18, 0x20, 0x28, 0x30, 0x38,
            0x80, 0x88, 0x90, 0x98, 0xA0, 0xA8, 0xB0, 0xB8]
GPR_OFFS_ARM = [0x4040 + 8 * i for i in range(31)]          # x0-x30 (aarch64)
RSP_X86 = 0x20
VMREG_SLOTS = 32            # vmRegFile 默认槽数（判据里的窗口宽度 = 32*8）
MAX_TRACE_DEPTH = 12        # 溯源深度上限，与参考实现一致


def gpr_offs(arch):
    return GPR_OFFS_ARM if arch.startswith(("arm", "aarch")) else GPR_OFFS


# ------------------------------------------------------------------ 段与指令

class Op:
    """P-code op 的可写包装。

    pypcode 的 PcodeOp 是只读绑定（实测 `op.dead = True` 抛 AttributeError），
    而死代码消除必须就地打标记，所以统一包一层。
    """
    __slots__ = ("name", "output", "inputs", "dead")

    def __init__(self, src):
        self.name = src.opcode.name
        self.output = src.output
        self.inputs = list(src.inputs)
        self.dead = False


class Insn:
    __slots__ = ("addr", "asm", "ops", "regs", "mem")

    def __init__(self, addr, asm, ops, regs, mem):
        self.addr, self.asm, self.ops = addr, asm, ops
        self.regs, self.mem = regs, mem            # regs: offset -> value

    def find_def(self, space, offset):
        """本指令内写这个 varnode 的 op（unique 是单指令生命期，必须按指令查）。"""
        for op in self.ops:
            out = op.output
            if out is not None and out.space.name == space and out.offset == offset:
                return op
        return None


def _regs_by_off(row, lifter, arch):
    """trace 的读列（寄存器名 → 值）打成 offset → 值。"""
    out = {}
    for name, val in (row.get("read") or {}).items():
        try:
            ival = int(val, 16) if isinstance(val, str) else int(val)
        except (TypeError, ValueError):
            continue
        ent = lifter.regname.get(name.lower())
        if ent:
            out[ent[0]] = ival
    return out


def build_segments(rows, lifter, arch, base=0, limit_segs=0):
    """按间接跳转切段；每段是连续执行的指令序列（x86 的 jmp 链被并进同一段）。

    同一地址的指令只提升一次（VMP handler 会被反复执行，缓存是必需的）。
    """
    segs, cur, cache = [], [], {}
    seen = set()
    for row in rows:
        asm, addr = row["asm"], row["abs"]
        # 段边界：间接跳转（handler 出口），或**同一地址在本段内再次出现**
        # —— 那才是循环回头。不能简单地用「地址变小」判断：x86 的 mutation 会
        # 把 handler 的基本块乱序摆放，直接跳转经常是往前跳的。
        if cur and (is_indirect_jump(asm, arch) or addr in seen):
            segs.append(cur)
            cur = []
            seen = set()
            if limit_segs and len(segs) >= limit_segs:
                break
        seen.add(addr)
        key = (addr, asm)
        insn = cache.get(key)
        if insn is None:
            raw = row.get("bytes") or ""
            data = bytes.fromhex(raw) if raw else None
            if data is None:
                # trace 没带机器码时退回汇编再编码。x86 上有合法指令编码器会拒
                # 绝（实测 `bt r9, 0xfa`：imm8 允许超过操作数宽度），这种指令
                # 跳过该指令的 P-code，而不是让整条流水线停摆。
                try:
                    enc = assemble([(addr, asm)], arch, base)
                    data = enc[0][2] if enc else None
                except (SystemExit, Exception):        # noqa: BLE001
                    data = None
            ops = []
            if data:
                for blk in lifter.lift_block(addr, asm, data):
                    ops.extend(Op(o) for o in blk["ops"])
            insn = Insn(addr, asm, ops, _regs_by_off(row, lifter, arch),
                        row.get("mem") or {})
            cache[key] = insn
        cur.append(insn)
    if cur:
        segs.append(cur)
    return segs


# -------------------------------------------------------------- 死代码消除

def has_side_effect(opname):
    return opname in ("STORE", "BRANCH", "CBRANCH", "BRANCHIND", "CALL",
                      "CALLIND", "CALLOTHER", "RETURN")


def _key(v):
    """活跃性身份：忽略 size（r11b/r11d/r11 是同一个东西）。"""
    return (v.space.name, v.offset)


def _is_flag(v):
    return v.space.name == "register" and v.size == 1


def _rule_early_removal(insn, live):
    """清理 flag 副作用造成的假活跃（对应 RuleVmpEarlyRemoval）。

    场景：`u = XOR r11, rax` / `r11 = COPY u` / `ZF = EQUAL u, 0`。
    反向扫描后 u 因 ZF 而活跃，于是 XOR 存活并把 r11 拉进 live —— 错的：
    r11 的 COPY 已死，说明这条链唯一的真实输出已死，ZF 只是 flag 副作用。
    修法：若某个 dead 的 `COPY(register = unique)` 的 unique，其存活消费者**全是
    flag op**，则把这些 flag op 与该 unique 的生产 op 一并标死，并撤销它们拉活的
    输入。
    """
    changed = True
    while changed:
        changed = False
        for dead_op in insn.ops:
            if not (getattr(dead_op, "dead", False) and dead_op.name == "COPY"):
                continue
            out, ins = dead_op.output, list(dead_op.inputs)
            if out is None or out.space.name != "register":
                continue
            if not ins or ins[0].space.name != "unique":
                continue
            uid = ins[0].offset

            found_alive = all_flag = False
            for op2 in insn.ops:
                if getattr(op2, "dead", False):
                    continue
                for v in op2.inputs:
                    if v.space.name == "unique" and v.offset == uid:
                        found_alive = True
                        if op2.output is None or not _is_flag(op2.output):
                            all_flag = False
                        break
                if found_alive and not all_flag:
                    break
            if not all_flag:
                for op2 in insn.ops:
                    if getattr(op2, "dead", False):
                        continue
                    for v in op2.inputs:
                        if v.space.name == "unique" and v.offset == uid:
                            if op2.output is None or not _is_flag(op2.output):
                                found_alive = False
                            break
            if not (found_alive and all_flag):
                continue

            for op2 in insn.ops:
                if getattr(op2, "dead", False):
                    continue
                if any(v.space.name == "unique" and v.offset == uid for v in op2.inputs):
                    op2.dead = True
                    changed = True
                    if op2.output is not None:
                        live.discard(_key(op2.output))
            for op2 in insn.ops:
                if getattr(op2, "dead", False) or op2.output is None:
                    continue
                if op2.output.space.name != "unique" or op2.output.offset != uid:
                    continue
                op2.dead = True
                changed = True
                live.discard(_key(op2.output))
                for v in op2.inputs:
                    if v.space.name == "const":
                        continue
                    still = any(
                        (not getattr(op3, "dead", False)) and op3 is not op2
                        and any(_key(v3) == _key(v) for v3 in op3.inputs)
                        for op3 in insn.ops)
                    if not still:
                        live.discard(_key(v))


def eliminate_dead(seg, arch, ignore_eflag=True):
    """段内反向活跃性 + early removal；就地打 dead 标记，返回 (live_loads, live_stores)。

    初始活跃集是**所有 GPR**：handler 出口必须保证所有通用寄存器一致，
    不论后续是否用到（参考实现的同一约定）。EFLAGS 不预设。
    """
    for insn in seg:
        for op in insn.ops:
            op.dead = False
    live = set(("register", off) for off in gpr_offs(arch))

    for insn in reversed(seg):
        for op in reversed(insn.ops):
            name = op.name
            if name == "CBRANCH" and ignore_eflag and op.inputs:
                # trace 已经告诉我们走了哪条路，CBRANCH 退化成无条件跳转：
                # 不传播 flag 输入，否则会凭空拉活一大堆 flag 链。
                v = op.inputs[0]
                if v.space.name != "const":
                    live.add(_key(v))
                continue
            if has_side_effect(name):
                for v in op.inputs:
                    if v.space.name != "const":
                        live.add(_key(v))
                continue
            if op.output is None:
                continue
            if op.output.space.name in ("ram", "const"):
                for v in op.inputs:
                    if v.space.name != "const":
                        live.add(_key(v))
                continue
            k = _key(op.output)
            if k in live:
                live.discard(k)
                for v in op.inputs:
                    if v.space.name != "const":
                        live.add(_key(v))
            else:
                op.dead = True
        _rule_early_removal(insn, live)

    lv_l = sum(1 for i in seg for op in i.ops
               if not getattr(op, "dead", False) and op.name == "LOAD")
    lv_s = sum(1 for i in seg for op in i.ops
               if not getattr(op, "dead", False) and op.name == "STORE")
    return lv_l, lv_s


# ------------------------------------------------------------------- 锚点检测

def detect_vmreg(segs, arch):
    """vmRegBase 投票：初始化段里 STORE 的槽地址密度最高的窗口起点。

    只在第一个 CALL 之后、第一个 BRANCHIND/RETURN 之前扫（那段是 VM 初始化）。
    """
    slot_map = {}
    init_started = past_init = False
    for seg in segs:
        if past_init:
            break
        for insn in seg:
            if not init_started:
                if any(op.name == "CALL" for op in insn.ops):
                    init_started = True
                continue
            if any(op.name in ("BRANCHIND", "RETURN") for op in insn.ops):
                past_init = True
            uniq_to_reg = {}
            for op in insn.ops:
                out, ins = op.output, list(op.inputs)
                if op.name != "COPY" or out is None or not ins:
                    continue
                if out.space.name != "unique":
                    continue
                if ins[0].space.name == "register":
                    uniq_to_reg[out.offset] = ins[0].offset
                elif ins[0].space.name == "const":
                    uniq_to_reg[out.offset] = None
            for op in insn.ops:
                if op.name != "STORE" or len(op.inputs) < 3:
                    continue
                val = op.inputs[2]
                if val.space.name == "register":
                    reg = val.offset
                elif val.space.name == "unique" and val.offset in uniq_to_reg:
                    reg = uniq_to_reg[val.offset]
                else:
                    continue
                if reg is None:
                    continue
                dst = op.inputs[1]
                if dst.space.name == "register":
                    base = insn.regs.get(dst.offset)
                    if base is not None:
                        slot_map[base - 8] = reg
                elif dst.space.name == "unique":
                    rsp = insn.regs.get(RSP_X86 if not arch.startswith("arm") else 0x20)
                    if rsp is not None:
                        slot_map[rsp - 8] = reg
    if not slot_map:
        return 0, {}
    addrs = sorted(slot_map)
    best_i = best_cnt = 0
    for i in range(len(addrs)):
        cnt = sum(1 for j in range(i, len(addrs))
                  if addrs[j] < addrs[i] + 20 * 8)
        if cnt > best_cnt:
            best_cnt, best_i = cnt, i
    return addrs[best_i], slot_map


def _is_mapped(addr, mapped_ranges):
    return any(lo <= addr < hi for lo, hi in mapped_ranges)


def _base_regs(vn, insn, depth=0):
    """递归收集一个地址表达式里出现过的寄存器。

    x86 的复杂寻址在 SLEIGH 里会铺成多层 unique（`[rsi]` → `INT_ADD(unique,
    const)` → …），只看一层会漏掉真正当基址用的寄存器。
    """
    out = set()
    if depth > 4:
        return out
    if vn.space.name == "register":
        out.add(vn.offset)
        return out
    if vn.space.name == "unique":
        op = insn.find_def("unique", vn.offset)
        if op is not None:
            for v in op.inputs:
                out |= _base_regs(v, insn, depth + 1)
    return out


def detect_vmcode_vmstack(segs, arch, vmreg_base, span=10):
    """vmCode / vmStack 用**统计投票**定，而不是「第一个命中就返回」。

    候选从 trace 自己的数据里长出来（这比任何常量猜测都可靠）：

      vmCode ：经常作为 LOAD 地址、且**运行时值落在代码页里**的寄存器。
               判据是「值 ∈ trace 出现过的地址页集合」—— 字节码指针必然指向
               执行过的代码页，而栈指针、vmRegFile 指针都不会。
      vmStack：经常作为 STORE 目标的寄存器（`mov [reg], val` 形态）。
               两种寻址模式都覆盖：直接寄存器、以及 `[rsp + off_reg]`。

    返回 (vmcode_off, vmstack_off, ranking)，ranking 供人工核对。
    """
    code_pages = set()
    for seg in segs:
        for insn in seg:
            code_pages.add(insn.addr & ~0xFFF)
    code_pages = sorted(code_pages)

    def in_code(v):
        return any(p <= v < p + 0x1000 for p in code_pages)

    load_reg = collections.Counter()
    store_reg = collections.Counter()
    off_reg = collections.Counter()

    for seg in segs[1:span + 1]:
        for insn in seg:
            rsp = insn.regs.get(RSP_X86)
            for op in insn.ops:
                if op.name == "LOAD" and len(op.inputs) >= 2:
                    la = op.inputs[1]
                    if la.space.name != "register" or la.offset == RSP_X86:
                        continue
                    ra = insn.regs.get(la.offset)
                    if ra is not None and in_code(ra):
                        load_reg[la.offset] += 1
                if op.name == "STORE" and len(op.inputs) >= 2:
                    for off in _base_regs(op.inputs[1], insn):
                        if off == RSP_X86:
                            off_reg[off] += 1
                        else:
                            store_reg[off] += 1
    vmcode = load_reg.most_common(1)[0][0] if load_reg else None
    vdr = store_reg.most_common(1)[0][0] if store_reg else None
    vso = off_reg.most_common(1)[0][0] if off_reg else None
    ranking = {
        "vmcode_candidates": [[k, c] for k, c in load_reg.most_common(6)],
        "vmstack_direct_candidates": [[k, c] for k, c in store_reg.most_common(6)],
        "vmstack_off_candidates": [[k, c] for k, c in off_reg.most_common(6)],
    }
    return vmcode, vdr, vso, ranking


def detect_seg_vmcode(seg, vmreg_base, global_vmcode, mapped):
    """逐段探测 vmCode 寄存器 offset（全局值只在探测失败时回退）。

    实测与公开实现都指向同一结论：连同一个 VM 内部，不同 handler 段承载字节码指针
    的寄存器都可能是不同的。
    """
    for insn in seg:
        for op in insn.ops:
            if getattr(op, "dead", False) or op.name != "LOAD" or len(op.inputs) < 2:
                continue
            la = op.inputs[1]
            if la.space.name != "register" or la.offset == RSP_X86:
                continue
            ra = insn.regs.get(la.offset)
            rsp = insn.regs.get(RSP_X86)
            if ra is None or rsp is None:
                continue
            sd = ra - rsp
            in_win = vmreg_base and vmreg_base <= ra < vmreg_base + VMREG_SLOTS * 8
            if _is_mapped(ra, mapped) and (sd < -0x1000 or sd > 0x1000) and not in_win:
                return la.offset
    return global_vmcode


# ------------------------------------------------------------------- 溯源

class Src:
    __slots__ = ("is_vmstack_addr", "is_vmstack_off", "from_vmstack", "from_vmcode")

    def __init__(self):
        self.is_vmstack_addr = self.is_vmstack_off = False
        self.from_vmstack = self.from_vmcode = False


def _eval_vn(vn, insn, depth=0):
    """求一个 varnode 的运行时值（const / register 快照 / 本指令内 unique）。"""
    if depth > MAX_TRACE_DEPTH:
        return None
    if vn.space.name == "const":
        return vn.offset
    if vn.space.name == "register":
        return insn.regs.get(vn.offset)
    if vn.space.name == "unique":
        op = insn.find_def("unique", vn.offset)
        if op is None:
            return None
        a = [_eval_vn(v, insn, depth + 1) for v in op.inputs]
        n = op.name
        try:
            if n == "COPY" and a:
                return a[0]
            if n == "INT_ADD" and len(a) == 2 and None not in a:
                return (a[0] + a[1]) & 0xFFFFFFFFFFFFFFFF
            if n == "INT_SUB" and len(a) == 2 and None not in a:
                return (a[0] - a[1]) & 0xFFFFFFFFFFFFFFFF
            if n in ("INT_ZEXT", "INT_SEXT") and a:
                return a[0]
        except (TypeError, IndexError):
            return None
    return None


def trace_varnode(vn, insn, vmcode_off, vso, vdr, depth=0):
    """溯源一个 varnode 的来源：vmStack 地址 / vmStack 偏移寄存器 / 来自 vmCode。"""
    r = Src()
    if depth > MAX_TRACE_DEPTH:
        return r
    sp = vn.space.name
    if sp == "register":
        if vdr and vn.offset == vdr:
            r.is_vmstack_addr = True
            return r
        if vso and vn.offset == vso:
            r.is_vmstack_off = True
            return r
        if vmcode_off and vn.offset == vmcode_off:
            r.from_vmcode = True
            return r
        op = insn.find_def("register", vn.offset)
        if op is not None:
            return _trace_op(op, insn, vmcode_off, vso, vdr, depth + 1)
        return r
    if sp == "unique":
        op = insn.find_def("unique", vn.offset)
        if op is not None:
            return _trace_op(op, insn, vmcode_off, vso, vdr, depth + 1)
    return r


def _trace_op(op, insn, vmcode_off, vso, vdr, depth):
    r = Src()
    name = op.name
    ins = list(op.inputs)
    if name == "LOAD":
        if len(ins) >= 2:
            a = trace_varnode(ins[1], insn, vmcode_off, vso, vdr, depth)
            if a.is_vmstack_addr or a.from_vmstack:
                r.from_vmstack = True
            elif a.from_vmcode:
                r.from_vmcode = True
        return r
    if name == "COPY":
        if ins:
            return trace_varnode(ins[0], insn, vmcode_off, vso, vdr, depth)
        return r
    if name == "INT_ADD" and len(ins) == 2:
        args = [trace_varnode(ins[0], insn, vmcode_off, vso, vdr, depth),
                trace_varnode(ins[1], insn, vmcode_off, vso, vdr, depth)]
        offs = [ins[0].space.name == "register" and ins[0].offset == RSP_X86,
                ins[1].space.name == "register" and ins[1].offset == RSP_X86]
        vso_hit = [vso and ins[0].space.name == "register" and ins[0].offset == vso,
                   vso and ins[1].space.name == "register" and ins[1].offset == vso]
        if (offs[0] and vso_hit[1]) or (offs[1] and vso_hit[0]):
            r.is_vmstack_addr = True
            return r
        if any(a.is_vmstack_addr for a in args):
            r.is_vmstack_addr = True
            return r
        if (offs[0] and args[1].is_vmstack_off) or (offs[1] and args[0].is_vmstack_off):
            r.is_vmstack_addr = True
            return r
        if any(a.is_vmstack_off for a in args):
            r.is_vmstack_off = True
        if any(a.from_vmcode for a in args):
            r.from_vmcode = True
        return r
    if name == "INT_SUB":
        if ins:
            a = trace_varnode(ins[0], insn, vmcode_off, vso, vdr, depth)
            r.is_vmstack_addr = a.is_vmstack_addr
            r.is_vmstack_off = a.is_vmstack_off
        return r
    for v in ins:
        a = trace_varnode(v, insn, vmcode_off, vso, vdr, depth)
        r.is_vmstack_addr |= a.is_vmstack_addr
        r.is_vmstack_off |= a.is_vmstack_off
        r.from_vmstack |= a.from_vmstack
        r.from_vmcode |= a.from_vmcode
    return r


# ------------------------------------------------------------------- 分类判据

def _live(seg):
    return [(i, op) for i in seg for op in i.ops if not getattr(op, "dead", False)]


def is_vmstack_store(insn, op, vdr=None):
    """STORE 目标是 VM 操作数栈（不是 vmRegFile）。

    `vdr` = 已确认的 vmStack 直接指针寄存器。只有确认过才算 —— 否则「任何非 rsp
    的寄存器」都会命中，把 vmRegFile 的 STORE 一并吃进来（实测：判据放宽时
    vPopReg/vPushReg 会飙到全部段的 77%，而真正的 vMemAccess 一个都出不来）。
    """
    if len(op.inputs) < 2:
        return False
    dst = op.inputs[1]
    if dst.space.name == "unique":
        d = insn.find_def("unique", dst.offset)
        if d is not None and d.name == "INT_ADD" and len(d.inputs) == 2:
            has_rsp = any(v.space.name == "register" and v.offset == RSP_X86 for v in d.inputs)
            has_other = any(v.space.name in ("register", "unique")
                            and not (v.space.name == "register" and v.offset == RSP_X86)
                            for v in d.inputs)
            if has_rsp and has_other:
                return True
    if dst.space.name == "register" and dst.offset != RSP_X86:
        return vdr is not None and dst.offset == vdr
    return False


def is_vmstack_load(insn, op, vmcode_off, vdr=None):
    if len(op.inputs) < 2:
        return False
    la = op.inputs[1]
    if la.space.name == "unique":
        d = insn.find_def("unique", la.offset)
        if d is not None and d.name == "INT_ADD" and len(d.inputs) == 2:
            has_rsp = any(v.space.name == "register" and v.offset == RSP_X86 for v in d.inputs)
            has_other = any(v.space.name in ("register", "unique")
                            and not (v.space.name == "register" and v.offset == RSP_X86)
                            for v in d.inputs)
            if has_rsp and has_other:
                return True
    if la.space.name == "register":
        if la.offset == RSP_X86 or la.offset == vmcode_off:
            return False
        return vdr is not None and la.offset == vdr
    return False


def _vmreg_hit(insn, vn, vmreg_base):
    if not vmreg_base:
        return None
    addr = _eval_vn(vn, insn)
    if addr is None or not (vmreg_base <= addr < vmreg_base + VMREG_SLOTS * 8):
        return None
    rel = addr - vmreg_base
    return rel // 8 if rel % 8 == 0 else None


def classify(seg, ctx):
    """按固定顺序匹配；顺序换了就会误判（vPopReg/vPushReg 必须排在 vMemAccess 前）。"""
    res = {"type": "unknown", "slot": None, "reg": None, "imm": None,
           "slots_read": [], "slots_written": []}
    vmreg_base = ctx["vmreg_base"]
    vmco = ctx["seg_vmcode"]
    vso, vdr = ctx["vmstack_off"], ctx["vmstack_direct"]
    items = _live(seg)

    # vmRegFile 的读写槽位：对**所有**段都有效，分类失败时这就是唯一能说清的语义
    # （「这段读了 slot 3、写了 slot 18」本身已经是有用的信息）。
    sr, sw = set(), set()
    for insn, op in items:
        if op.name == "STORE" and len(op.inputs) >= 3:
            s = _vmreg_hit(insn, op.inputs[1], vmreg_base)
            if s is not None:
                sw.add(s)
        elif op.name == "LOAD" and len(op.inputs) >= 2:
            s = _vmreg_hit(insn, op.inputs[1], vmreg_base)
            if s is not None:
                sr.add(s)
    res["slots_read"] = sorted(sr)
    res["slots_written"] = sorted(sw)

    # vPopReg：vmRegFile STORE + vmStack LOAD
    vreg_store = vstack_load = False
    for insn, op in items:
        if op.name == "STORE" and len(op.inputs) >= 3:
            slot = _vmreg_hit(insn, op.inputs[1], vmreg_base)
            if slot is not None:
                vreg_store, res["slot"] = True, slot
        if op.name == "LOAD" and not vstack_load \
                and is_vmstack_load(insn, op, vmco, vdr):
            vstack_load = True
    if vreg_store and vstack_load:
        res["type"] = "vPopReg"
        return res

    # vPushReg：vmStack STORE + vmRegFile LOAD
    vstack_store = vreg_load = False
    for insn, op in items:
        if op.name == "STORE" and not vstack_store and is_vmstack_store(insn, op, vdr):
            vstack_store = True
        if op.name == "LOAD" and len(op.inputs) >= 2:
            slot = _vmreg_hit(insn, op.inputs[1], vmreg_base)
            if slot is not None:
                vreg_load, res["slot"] = True, slot
    if vstack_store and vreg_load:
        res["type"] = "vPushReg"
        return res

    # vPushImm：vmStack STORE + vmCode LOAD，且无 vmRegFile LOAD
    vstack_store = vmcode_load = vreg_load = False
    store_val = None
    for insn, op in items:
        if op.name == "STORE" and len(op.inputs) >= 3:
            vmstack = is_vmstack_store(insn, op, vdr)
            if vmstack and not vstack_store:
                vstack_store = True
                store_val = _eval_vn(op.inputs[2], insn)
            if not vmstack and _vmreg_hit(insn, op.inputs[1], vmreg_base) is not None:
                vreg_load = True
        if op.name == "LOAD" and len(op.inputs) >= 2:
            if op.inputs[1].space.name == "register" and op.inputs[1].offset == vmco:
                vmcode_load = True
            if _vmreg_hit(insn, op.inputs[1], vmreg_base) is not None:
                vreg_load = True
    if vstack_store and vmcode_load and not vreg_load:
        res["type"], res["imm"] = "vPushImm", store_val
        return res

    # vMemAccess：语义 STORE/LOAD 计数门卫
    sem_s = sem_l = 0
    the_store = None
    for insn, op in items:
        if op.name == "STORE" and len(op.inputs) >= 3:
            d = trace_varnode(op.inputs[1], insn, vmco, vso, vdr)
            if d.is_vmstack_addr or d.from_vmstack:
                sem_s += 1
                if the_store is None:
                    the_store = (insn, op)
        if op.name == "LOAD" and len(op.inputs) >= 2:
            a = trace_varnode(op.inputs[1], insn, vmco, vso, vdr)
            if a.is_vmstack_addr or a.from_vmcode or a.from_vmstack:
                sem_l += 1
    if (sem_s == 1 and sem_l == 3) or (sem_s == 2 and sem_l == 2):
        res["type"] = "vReadMem" if sem_s == 1 else "vWriteMem"
        return res

    # vLogicalOp：无 vmStack 参与 + vmRegFile STORE + vmRegFile LOAD >= 2
    vstack_any = vreg_store = False
    vreg_loads = 0
    for insn, op in items:
        if op.name == "STORE" and len(op.inputs) >= 3:
            if is_vmstack_store(insn, op, vdr):
                vstack_any = True
                break
            if _vmreg_hit(insn, op.inputs[1], vmreg_base) is not None:
                vreg_store = True
        if op.name == "LOAD" and len(op.inputs) >= 2:
            if _vmreg_hit(insn, op.inputs[1], vmreg_base) is not None:
                vreg_loads += 1
    if not vstack_any and vreg_store and vreg_loads >= 2:
        res["type"] = "vLogicalOp"
        return res

    # vExit：一堆 pop + ret，没有 STORE
    if ctx["live_loads"] >= 7 and ctx["live_stores"] == 0:
        res["type"] = "vExit"
        return res
    return res


# ------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(
        description="VMP handler 分类器（段 → 类型/slot/寄存器/立即数）")
    ap.add_argument("--trace", required=True)
    ap.add_argument("--arch", default="x64", choices=sorted(ARCH_IDS))
    ap.add_argument("--base", default="0", help="RVA 基准（与 trace 第三列一致）")
    ap.add_argument("--max-segs", type=int, default=0, help="只处理前 N 段（0=全部）")
    ap.add_argument("--vmreg-base", default=None, help="手工指定 vmRegFile 基址")
    ap.add_argument("--vmcode", default=None, help="手工指定 vmCode 寄存器名，如 r11")
    ap.add_argument("--vmstack", default=None, help="手工指定 vmStack 寄存器名，如 rsi")
    ap.add_argument("--json", help="输出 JSON 路径")
    ap.add_argument("--top", type=int, default=8, help="类型分布展示前 N 类")
    ap.add_argument("--min-insns", type=int, default=4,
                    help="少于 N 条指令的段视为碎片（循环回头切出来的残段），不参与分类统计")
    ap.add_argument("--profile", action="store_true",
                    help="额外输出 unknown 段的形状直方图 —— 判据缺口从这里长出来")
    args = ap.parse_args()

    lifter = Lifter(args.arch)
    rows = parse_trace(args.trace)
    if not rows:
        raise SystemExit("trace 解析为空")

    segs = build_segments(rows, lifter, args.arch, limit_segs=args.max_segs)
    print(f"# trace {len(rows)} 行 → 切出 {len(segs)} 段")

    live_counts = {}
    for i, seg in enumerate(segs):
        live_counts[i] = eliminate_dead(seg, args.arch)

    if args.vmreg_base:
        vmreg_base, slot_map = int(args.vmreg_base, 0), {}
    else:
        vmreg_base, slot_map = detect_vmreg(segs, args.arch)
    ranking = {}
    vc = vdr = vso = None
    if not (args.vmcode and args.vmstack):
        vc, vdr, vso, ranking = detect_vmcode_vmstack(segs, args.arch, vmreg_base)
    vmcode_off = (lifter.regname.get((args.vmcode or "").lower()) or (None,))[0] or vc
    vdr_off = (lifter.regname.get((args.vmstack or "").lower()) or (None,))[0] or vdr
    vstack_off = vso

    mapped = sorted(set((i.addr & ~0xFFF, (i.addr & ~0xFFF) + 0x1000)
                        for seg in segs for i in seg))
    name_by_off = {}
    for (off, size), nm in lifter.regmap.items():
        name_by_off.setdefault(off, nm)

    def rname(off):
        return name_by_off.get(off, hex(off) if off else "未探测到")

    print(f"# vmRegBase = {hex(vmreg_base) if vmreg_base else '未探测到'}"
          f"   vmCode = {rname(vmcode_off)}"
          f"   vmStack(direct) = {rname(vdr_off)}   vmStack(off) = {rname(vstack_off)}")
    if ranking:
        for k, v in ranking.items():
            if v:
                print(f"#   {k}: " + ", ".join(f"{rname(a)}x{c}" for a, c in v))

    out = []
    hist = collections.Counter()
    for idx, seg in enumerate(segs):
        lv_l, lv_s = live_counts[idx]
        if idx == 0:
            # 第 0 段固定是 VM 初始化 + 第一次 dispatch（参考实现同样跳过）
            out.append({"seg": 0, "entry": seg[0].addr if seg else 0,
                        "type": "(init+dispatch)", "slot": None, "reg": None,
                        "imm": None, "insns": len(seg),
                        "live_loads": lv_l, "live_stores": lv_s})
            hist["(init+dispatch)"] += 1
            continue
        if len(seg) < args.min_insns:
            out.append({"seg": idx, "entry": seg[0].addr if seg else 0,
                        "type": "(fragment)", "slot": None, "reg": None,
                        "imm": None, "insns": len(seg),
                        "live_loads": lv_l, "live_stores": lv_s})
            hist["(fragment)"] += 1
            continue
        seg_vmcode = detect_seg_vmcode(seg, vmreg_base, vmcode_off, mapped)
        ctx = {"vmreg_base": vmreg_base, "seg_vmcode": seg_vmcode,
               "vmstack_off": vstack_off, "vmstack_direct": vdr_off,
               "live_loads": lv_l, "live_stores": lv_s}
        res = classify(seg, ctx)
        if res["slot"] is not None:
            nm = slot_map.get((vmreg_base or 0) + res["slot"] * 8)
            res["reg"] = name_by_off.get(nm) if nm is not None else None
            if not res["reg"]:
                res["reg"] = f"vmReg[{res['slot']}]"
        res["seg"], res["entry"] = idx, seg[0].addr if seg else 0
        res["insns"] = len(seg)
        res["live_loads"], res["live_stores"] = lv_l, lv_s
        res["seg_vmcode"] = rname(seg_vmcode)
        out.append(res)
        hist[res["type"]] += 1

    print(f"\n# 类型分布（{len(segs)} 段）")
    for t, c in hist.most_common(args.top):
        print(f"  {t:<12} {c:>5}  ({100.0 * c / max(1, len(segs)):.1f}%)")

    print("\n# 前 24 段明细（seg | 入口 | 类型 | 读槽 | 写槽 | slot/reg | imm | live L/S | n）")
    for r in out[:24]:
        rd = ",".join(str(x) for x in (r.get("slots_read") or []))[:18] or "-"
        wr = ",".join(str(x) for x in (r.get("slots_written") or []))[:18] or "-"
        print(f"  {r['seg']:>5}  {r['entry']:#012x}  {r['type']:<14}"
              f" R[{rd:<18}] W[{wr:<18}]"
              f" slot={str(r['slot'] if r['slot'] is not None else '-'):>3}"
              f" reg={str(r['reg'] or '-'):>5}"
              f" imm={('' if r['imm'] is None else hex(r['imm'])):>12}"
              f"  L/S={r['live_loads']}/{r['live_stores']:<3} n={r['insns']}")

    if args.profile:
        print("\n# unknown 段的形状（live L/S 直方图）—— 判据缺口就从这里长出来")
        cnt = collections.Counter((r["live_loads"], r["live_stores"])
                                  for r in out if r["type"] == "unknown")
        for (l, s), c in cnt.most_common(12):
            print(f"   L/S={l}/{s}  x{c}")
        ent = collections.Counter(r["entry"] for r in out if r.get("entry"))
        print(f"\n# 不同段入口 {len(ent)} 个；"
              f"最深入口执行 {ent.most_common(1)[0][1] if ent else 0} 次")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump({"segments": out, "histogram": dict(hist),
                       "vmreg_base": hex(vmreg_base) if vmreg_base else None,
                       "vmcode": name_by_off.get(vmcode_off) if vmcode_off else None,
                       "vmstack": name_by_off.get(vstack_off) if vstack_off else None},
                      f, ensure_ascii=False, indent=1)
        print(f"\nJSON -> {args.json}", file=sys.stderr)


if __name__ == "__main__":
    main()
