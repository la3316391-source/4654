"""Windows 进程内存 dump + 关键字/指针搜索。

用法:
  python mem_dump.py dump <exe路径> [工作目录] [等待秒数] [输出目录]
  python mem_dump.py search <dump目录> <关键字...>

示例:
  python mem_dump.py dump "C:/x/target.exe" "C:/x" 3 ./dump
  python mem_dump.py search ./dump "机器码" "授权文件"

注意:
  - 目标若要求管理员，本脚本需以管理员运行。
  - dump 保留基址映射（map.txt），文件名为 8 位十六进制基址.bin。
"""
import ctypes, ctypes.wintypes as wt, os, struct, subprocess, sys, time

k32 = ctypes.windll.kernel32


def read(pid, addr, n):
    h = k32.OpenProcess(0x10 | 0x400, False, pid)
    if not h:
        return None
    got = ctypes.c_size_t()
    data = (ctypes.c_char * n)()
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(addr), data, n, ctypes.byref(got))
    k32.CloseHandle(h)
    return bytes(data[:got.value]) if ok else None


def regions(pid):
    h = k32.OpenProcess(0x10 | 0x400, False, pid)
    if not h:
        return []
    out = []
    addr = 0
    while addr < 0x80000000:
        mbi = (ctypes.c_char * 48)()
        if k32.VirtualQueryEx(h, ctypes.c_void_p(addr), mbi, 48) != 48:
            break
        base = struct.unpack('<Q', mbi[0:8])[0]
        rsize = struct.unpack('<Q', mbi[24:32])[0]
        state = struct.unpack('<I', mbi[32:36])[0]
        protect = struct.unpack('<I', mbi[36:40])[0]
        typ = struct.unpack('<I', mbi[40:44])[0]
        if state == 0x1000:
            out.append((base, rsize, protect, typ))
        addr = base + rsize
        if rsize == 0:
            addr += 0x10000
    k32.CloseHandle(h)
    return out


def cmd_dump(exe, wd, wait, outdir):
    p = subprocess.Popen([exe], cwd=wd)
    time.sleep(float(wait))
    os.makedirs(outdir, exist_ok=True)
    meta = []
    for base, rsize, protect, typ in regions(p.pid):
        if rsize == 0 or rsize > 0x8000000 or base < 0x400000 or base > 0x20000000:
            continue
        data = read(p.pid, base, rsize)
        if data is None:
            continue
        fn = os.path.join(outdir, '%08X.bin' % base)
        with open(fn, 'wb') as f:
            f.write(data)
        meta.append((base, rsize, protect, typ))
    with open(os.path.join(outdir, 'map.txt'), 'w') as f:
        for base, rsize, protect, typ in meta:
            f.write('%08X %08X %08X %08X\n' % (base, rsize, protect, typ))
    print('dumped %d regions -> %s' % (len(meta), outdir))
    if p.poll() is None:
        p.terminate()


def cmd_search(outdir, keywords):
    encs = [('gbk', lambda s: s.encode('gbk', 'ignore')),
            ('utf16', lambda s: s.encode('utf-16-le', 'ignore')),
            ('ascii', lambda s: s.encode('ascii', 'ignore'))]
    for fn in sorted(os.listdir(outdir)):
        if not fn.endswith('.bin'):
            continue
        base = int(fn[:-4], 16)
        b = open(os.path.join(outdir, fn), 'rb').read()
        for kw in keywords:
            for enc, fenc in encs:
                pat = fenc(kw)
                if not pat:
                    continue
                i = b.find(pat)
                while i != -1:
                    print('%s [%s] @0x%X in %s' % (kw, enc, base + i, fn))
                    i = b.find(pat, i + 1)


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    mode = sys.argv[1]
    if mode == 'dump':
        exe = sys.argv[2]
        wd = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(exe)
        wait = sys.argv[4] if len(sys.argv) > 4 else '3'
        outdir = sys.argv[5] if len(sys.argv) > 5 else './memdump'
        cmd_dump(exe, wd, wait, outdir)
    elif mode == 'search':
        cmd_search(sys.argv[2], sys.argv[3:])
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
