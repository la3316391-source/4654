#!/usr/bin/env python3
"""Single-step ptrace tracer for x86-64 Linux ELF, emitting the vmp-reverse
trace TSV format consumed by trace_slice.py / pcode_lift.py:

    序号 \t 绝对地址 \t RVA \t "asm" \t {读寄存器} \t {写寄存器} \t {内存}

Why this exists: the ARM64 workflow gets its trace from unidbg or a real
device.  On a Linux x86-64 host there is no equivalent in the skill, and a VMP
handler stream cannot be sliced without a trace.  ptrace(PTRACE_SINGLESTEP) is
the only facility guaranteed to be present: qemu-user, rr, perf and Intel PT
are all optional and were absent on the reference machine.

Read columns hold the values *before* the instruction, write columns the values
*after* it, which is what pcode_lift.py folds into varnodes.

Cost: one ptrace round trip per instruction, roughly 20-40 us.  The dynamic
loader runs before the target does, so use --from-addr/--lo to start recording
only once execution reaches the interesting image.
"""
import argparse
import ctypes
import json
import os
import sys
from ctypes import c_ulonglong

try:
    import capstone
except ImportError:
    sys.stderr.write("trace_x86: needs capstone (pip install capstone)\n")
    raise

PTRACE_TRACEME = 0
PTRACE_CONT = 7
PTRACE_SINGLESTEP = 9
PTRACE_GETREGS = 12

libc = ctypes.CDLL("libc.so.6", use_errno=True)
libc.ptrace.restype = ctypes.c_long
libc.ptrace.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_void_p,
                        ctypes.c_void_p]


class UserRegs(ctypes.Structure):
    _fields_ = [
        ("r15", c_ulonglong), ("r14", c_ulonglong), ("r13", c_ulonglong),
        ("r12", c_ulonglong), ("rbp", c_ulonglong), ("rbx", c_ulonglong),
        ("r11", c_ulonglong), ("r10", c_ulonglong), ("r9", c_ulonglong),
        ("r8", c_ulonglong), ("rax", c_ulonglong), ("rcx", c_ulonglong),
        ("rdx", c_ulonglong), ("rsi", c_ulonglong), ("rdi", c_ulonglong),
        ("orig_rax", c_ulonglong), ("rip", c_ulonglong), ("cs", c_ulonglong),
        ("eflags", c_ulonglong), ("rsp", c_ulonglong), ("ss", c_ulonglong),
        ("fs_base", c_ulonglong), ("gs_base", c_ulonglong), ("ds", c_ulonglong),
        ("es", c_ulonglong), ("fs", c_ulonglong), ("gs", c_ulonglong),
    ]


REPORTED = ["RAX", "RBX", "RCX", "RDX", "RSI", "RDI", "RBP", "RSP",
            "R8", "R9", "R10", "R11", "R12", "R13", "R14", "R15"]

# capstone reports sub-registers (eax/al/ax ...); fold them onto the full one.
PARENT = {}
for _full, _subs in {
    "RAX": ("eax", "ax", "al", "ah"),
    "RBX": ("ebx", "bx", "bl", "bh"),
    "RCX": ("ecx", "cx", "cl", "ch"),
    "RDX": ("edx", "dx", "dl", "dh"),
    "RSI": ("esi", "si", "sil"),
    "RDI": ("edi", "di", "dil"),
    "RBP": ("ebp", "bp", "bpl"),
    "RSP": ("esp", "sp", "spl"),
}.items():
    PARENT[_full.lower()] = _full          # the 64-bit name folds onto itself
    for _s in _subs:
        PARENT[_s] = _full
for _i in range(8, 16):
    PARENT["r%d" % _i] = "R%d" % _i        # capstone spells r8-r15 without suffix
    for _suffix in ("d", "w", "b"):
        PARENT["r%d%s" % (_i, _suffix)] = "R%d" % _i


def read_regs(pid):
    regs = UserRegs()
    if libc.ptrace(PTRACE_GETREGS, pid, None, ctypes.byref(regs)) != 0:
        raise OSError(ctypes.get_errno(), "PTRACE_GETREGS")
    return regs


def fold(name):
    """capstone register name -> reported name, or None to skip it."""
    name = name.lower()
    if name in PARENT:
        return PARENT[name]
    if name in ("rip", "eflags", "rflags"):
        return name.upper()
    return None


def field(name):
    """Reported register name -> UserRegs attribute name."""
    n = name.lower()
    if n == "rflags":
        return "eflags"
    if n in PARENT:
        return PARENT[n].lower()
    return n


def reg_value(regs, cname):
    return getattr(regs, field(cname), 0)


def read_mem(fd, addr, size):
    try:
        data = os.pread(fd, size, addr)
    except OSError:
        return None
    if len(data) != size:
        return None
    return int.from_bytes(data, "little")


def mem_operand(md, insn, regs):
    """Effective address of the first memory operand, or None."""
    for op in insn.operands:
        if op.type == capstone.x86.X86_OP_MEM:
            m = op.mem
            addr = m.disp
            if m.base != 0:
                addr += reg_value(regs, md.reg_name(m.base))
            if m.index != 0:
                addr += reg_value(regs, md.reg_name(m.index)) * m.scale
            return addr & 0xFFFFFFFFFFFFFFFF
    return None


def parse_addr(text):
    return None if text is None else int(text, 0)


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", required=True, help="target ELF")
    ap.add_argument("--base", default="0", help="image base for the RVA column")
    ap.add_argument("--out", default="-", help="output TSV ('-' = stdout)")
    ap.add_argument("--max-steps", type=int, default=200000,
                    help="hard stop (one ptrace round trip per step)")
    ap.add_argument("--from-addr", default=None,
                    help="start recording at this address (absolute)")
    ap.add_argument("--lo", default=None, help="record only RIP >= lo")
    ap.add_argument("--hi", default=None, help="record only RIP < hi")
    ap.add_argument("--args", nargs="*", default=[], help="program arguments")
    ap.add_argument("--count-only", action="store_true",
                    help="no asm/registers, just count executed instructions")
    args = ap.parse_args()

    base = int(args.base, 0)
    lo, hi = parse_addr(args.lo), parse_addr(args.hi)
    start_at = parse_addr(args.from_addr)

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True

    exe = os.path.abspath(args.exe)
    argv = [exe] + list(args.args)

    pid = os.fork()
    if pid == 0:
        libc.ptrace(PTRACE_TRACEME, 0, None, None)
        try:
            os.execv(exe, argv)
        except OSError as exc:
            sys.stderr.write("trace_x86: exec failed: %s\n" % exc)
            os._exit(127)

    os.waitpid(pid, 0)                      # stop on the execve trap
    mem_fd = os.open("/proc/%d/mem" % pid, os.O_RDONLY)

    out = sys.stdout if args.out == "-" else open(args.out, "w")
    prev = read_regs(pid)
    recording = start_at is None
    seq = 0
    steps = 0
    stopped = None

    try:
        while steps < args.max_steps:
            # Decode *before* stepping: the memory column must see the
            # pre-state, otherwise before/after are both post-instruction and a
            # memory write can never be told apart from a read.
            rip = prev.rip
            if start_at is not None and not recording and rip == start_at:
                recording = True
            in_range = (recording and (lo is None or rip >= lo)
                        and (hi is None or rip < hi))
            insn, ea, before = None, None, None
            if in_range and not args.count_only:
                code = os.pread(mem_fd, 16, rip)
                insns = list(md.disasm(code, rip, 1))
                if insns:
                    insn = insns[0]
                    ea = mem_operand(md, insn, prev)
                    if ea is not None:
                        before = read_mem(mem_fd, ea, 8)

            if libc.ptrace(PTRACE_SINGLESTEP, pid, None, None) != 0:
                stopped = "ptrace failed, errno=%d" % ctypes.get_errno()
                break
            _, status = os.waitpid(pid, 0)
            steps += 1
            if os.WIFEXITED(status) or os.WIFSIGNALED(status):
                stopped = ("exit=%d" % os.WEXITSTATUS(status)
                           if os.WIFEXITED(status)
                           else "signal=%d" % os.WTERMSIG(status))
                break
            if not os.WIFSTOPPED(status):
                continue

            cur = read_regs(pid)
            if in_range and not args.count_only:
                seq += 1
                if insn is None:
                    out.write("%d\t0x%x\t0x%x\t\"db\"\t{}\t{}\t{}\n"
                              % (seq, rip, rip - base))
                else:
                    # capstone's regs_access() reports only the *implicit*
                    # operands (flags, string registers); the explicit register
                    # operands of `sub r9, 1` are not in there.  Without the
                    # loop below the read column is empty for almost every
                    # instruction and trace folding silently does nothing.
                    rds, wrs = insn.regs_access()
                    rds, wrs = set(rds), set(wrs)
                    for op in insn.operands:
                        if op.type == capstone.x86.X86_OP_REG:
                            if op.access & capstone.CS_AC_READ:
                                rds.add(op.reg)
                            if op.access & capstone.CS_AC_WRITE:
                                wrs.add(op.reg)
                    read_col = {}
                    for rid in rds:
                        n = fold(insn.reg_name(rid))
                        if n:
                            read_col[n] = "0x%x" % reg_value(prev, n)
                    write_col = {}
                    for rid in wrs:
                        n = fold(insn.reg_name(rid))
                        if n:
                            write_col[n] = "0x%x" % reg_value(cur, n)
                    mem_col = {}
                    if ea is not None:
                        after = read_mem(mem_fd, ea, 8)
                        if after is not None and before != after:
                            mem_col["0x%x" % ea] = "0x%x" % after
                        elif before is not None:
                            mem_col["0x%x" % ea] = "0x%x" % before
                    out.write("%d\t0x%x\t0x%x\t\"%s\"\t%s\t%s\t%s\t%s\n" % (
                        seq, rip, rip - base,
                        ("%s %s" % (insn.mnemonic, insn.op_str)).strip(),
                        json.dumps(read_col), json.dumps(write_col),
                        json.dumps(mem_col),
                        # 第 8 列：原始机器码。汇编文本是 capstone 的解释，
                        # 而编码器对个别合法 x86 指令会拒绝再编码
                        # （实测 `bt r9, 0xfa`：imm8 允许超过操作数宽度），
                        # 字节才是真相 —— 下游优先用这一列，别再拿文本回汇编。
                        insn.bytes.hex()))
            prev = cur
    finally:
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        os.close(mem_fd)
        if out is not sys.stdout:
            out.close()

    sys.stderr.write("trace_x86: %d steps, %d recorded (%s)\n"
                     % (steps, seq, stopped or "step limit"))


if __name__ == "__main__":
    main()
