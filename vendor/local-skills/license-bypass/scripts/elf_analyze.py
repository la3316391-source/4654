"""ELF 静态分析：架构 / 节表 / 字符串 / 熵扫描 / ARM64 字符串 xref。

用法:
  python elf_analyze.py info <elf路径>
  python elf_analyze.py strings <elf路径> <关键字...>
  python elf_analyze.py entropy <elf路径> [块大小十六进制,默认0x10000]
  python elf_analyze.py xref <elf路径> <字符串地址(十六进制)...>

依赖: capstone (pip install capstone)
"""
import math, re, struct, sys
from collections import Counter


def load(p):
    return open(p, 'rb').read()


def entropy(b):
    if not b:
        return 0.0
    c = Counter(b)
    n = len(b)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def cmd_info(p):
    d = load(p)
    if d[:4] != b'\x7fELF':
        print('非 ELF 文件')
        return
    cls = d[4]
    data = d[5]
    is64 = cls == 2
    e_machine = struct.unpack('<H', d[18:20])[0]
    e_type = struct.unpack('<H', d[16:18])[0]
    e_entry = struct.unpack('<Q' if is64 else '<I', d[24:32] if is64 else d[24:28])[0]
    e_shoff = struct.unpack('<Q' if is64 else '<I', d[40:48] if is64 else d[32:36])[0]
    e_shentsize = struct.unpack('<H', d[58:60])[0]
    e_shnum = struct.unpack('<H', d[60:62])[0]
    e_shstrndx = struct.unpack('<H', d[62:64])[0]
    mach = {0x3e: 'x86_64', 0xb7: 'AArch64(ARM64)', 0x28: 'ARM', 0x03: 'x86'}.get(e_machine, hex(e_machine))
    print('class=%dbit data=%s type=0x%x machine=%s entry=0x%x' % (64 if is64 else 32, data, e_type, mach, e_entry))
    # 节表
    def read_sh(i):
        off = e_shoff + i * e_shentsize
        if is64:
            name, typ, flags, addr, shoff, size = struct.unpack('<IIQQQQ', d[off:off + 40])
            return name, typ, addr, shoff, size
        name, typ, flags, addr, shoff, size = struct.unpack('<IIIIII', d[off:off + 24])
        return name, typ, addr, shoff, size
    shstr = read_sh(e_shstrndx)
    strtab = d[shstr[3]:shstr[3] + shstr[4]]
    print('--- 节表 ---')
    for i in range(e_shnum):
        name, typ, addr, shoff, size = read_sh(i)
        no = struct.unpack('<I', d[e_shoff + i * e_shentsize:e_shoff + i * e_shentsize + 4])[0]
        end = strtab.find(b'\x00', no)
        nm = strtab[no:end].decode('utf-8', 'replace')
        if nm and size:
            print('[%2d] %-24s type=%d addr=0x%x size=0x%x' % (i, nm, typ, addr, size))


def cmd_strings(p, keywords):
    d = load(p)
    for kw in keywords:
        pat = kw.encode('utf-8')
        i = d.find(pat)
        hits = []
        while i != -1:
            hits.append(i)
            i = d.find(pat, i + 1)
        print('[%s] %s' % (kw, [hex(h) for h in hits[:10]]))


def cmd_entropy(p, blk):
    d = load(p)
    print('--- 熵扫描（块 0x%X）---' % blk)
    for off in range(0, len(d), blk):
        e = entropy(d[off:off + blk])
        tag = ' <== 疑似加密' if e > 7.2 else (' <== 低熵' if e < 4.0 else '')
        print('0x%X: %.3f%s' % (off, e, tag))


def cmd_xref(p, addrs):
    from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM
    d = load(p)
    targets = {int(a, 16) for a in addrs}
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    md.detail = True
    # 只扫 .text（从第一个 LOAD 段大致判断，这里按全文件扫会慢，限制 64MB 内）
    adrp_base = {}
    hits = []
    for ins in md.disasm(d, 0):
        if ins.mnemonic == 'adrp' and len(ins.operands) == 2 and ins.operands[1].type == 2:
            reg = ins.reg_name(ins.operands[0].reg)
            adrp_base[reg] = ins.operands[1].imm & ~0xFFF
        elif ins.mnemonic == 'add' and len(ins.operands) == 3:
            src = ins.reg_name(ins.operands[1].reg)
            if src in adrp_base and ins.operands[2].type == 2:
                va = adrp_base[src] + ins.operands[2].imm
                if va in targets:
                    hits.append((ins.address, va))
    print('xref 命中 %d 处' % len(hits))
    for a, va in hits:
        print('0x%X -> 0x%X' % (a, va))


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    mode, p = sys.argv[1], sys.argv[2]
    if mode == 'info':
        cmd_info(p)
    elif mode == 'strings':
        cmd_strings(p, sys.argv[3:])
    elif mode == 'entropy':
        blk = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x10000
        cmd_entropy(p, blk)
    elif mode == 'xref':
        cmd_xref(p, sys.argv[3:])
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
