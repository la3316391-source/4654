# -*- coding: utf-8 -*-
r"""
quickstart.py — 阶段 A 一键取证（易语言/原生壳 + 云验证类样本）
用法: python quickstart.py "<样本.rar|.7z|.zip|目录|exe>" <项目名> [--no-launch]
产出: F:\work\<项目名>\{_src,dump,tools,deliver}
      dump\static_triage.txt  dump\ui_dump.txt  dump\win_list.txt  dump\modules.txt
      dump\mem_hits.txt  dump\tcp.txt  dump\triage_summary.txt
"""
import ctypes, os, re, shutil, subprocess, sys, time
from ctypes import wintypes

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
u = ctypes.windll.user32
k32 = ctypes.windll.kernel32
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                  ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]

KEYS = ['卡密', '卡号', '到期', '剩余', '点数', '授权', '登录成功', 'license.dat', '验证',
        '服务器', '端口', '尝试破解', '抓包', 'WPE', '心跳', '云之盾', '网络验证', 'pBIF']
ENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)


def wtext(h):
    b = ctypes.create_unicode_buffer(8192)
    u.SendMessageW(h, 0x000D, 8192, b)
    return b.value


def enum_windows(pid, out_lines, only_top=False):
    """列出 pid 的全部窗口+子控件，返回 [(hwnd, cls, title, rect)]"""
    rows = []

    def dump(h, depth):
        p = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value != pid:
            return
        cls = ctypes.create_unicode_buffer(256); u.GetClassNameW(h, cls, 256)
        t = ctypes.create_unicode_buffer(1024); u.GetWindowTextW(h, t, 1024)
        r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
        w, hh = r.right - r.left, r.bottom - r.top
        line = "%s%s | %s | %s | %s | (%d,%d,%d,%d) | vis=%s en=%s" % ('  ' * depth, hex(h), cls.value, t.value,
                                                       wtext(h)[:400], r.left, r.top, w, hh, bool(u.IsWindowVisible(h)), bool(u.IsWindowEnabled(h)))
        out_lines.append(line)
        rows.append((h, cls.value, t.value, (r.left, r.top, w, hh)))
        kids = []

        def cb(k, l):
            kids.append(k); return True
        u.EnumChildWindows(h, ENUM(cb), 0)
        for k in kids:
            if u.GetParent(k) == h:
                dump(k, depth + 1)

    tops = []

    def cb(h, l):
        tops.append(h); return True
    u.EnumWindows(ENUM(cb), 0)
    for h in tops:
        dump(h, 0)
    return rows


class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p),
                ('AllocationProtect', wintypes.DWORD), ('RegionSize', ctypes.c_size_t),
                ('State', wintypes.DWORD), ('Protect', wintypes.DWORD), ('Type', wintypes.DWORD)]


def mem_scan(pid, keys):
    """扫内存：UTF-16LE / UTF-8 / GBK 三种编码"""
    pats = []
    for k in keys:
        pats.append((k, k.encode('utf-16-le')))
        try:
            pats.append((k, k.encode('utf-8')))
        except Exception:
            pass
        try:
            pats.append((k, k.encode('gbk')))
        except Exception:
            pass
    h = k32.OpenProcess(0x0410, False, pid)
    hits, addr, mbi = [], 0, MBI()
    while k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        if mbi.State == 0x1000 and (mbi.Protect & 0xF0) != 0x10 and mbi.RegionSize < 64 * 1024 * 1024:
            buf = ctypes.create_string_buffer(mbi.RegionSize)
            got = ctypes.c_size_t(0)
            if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, mbi.RegionSize, ctypes.byref(got)):
                data = buf.raw[:got.value]
                for name, pat in pats:
                    i = data.find(pat)
                    while i >= 0:
                        seg = data[max(0, i - 40): i + 160]
                        txt = seg.decode('utf-16-le', 'ignore') if pat is not None and b'\x00' in pat else seg.decode('gbk', 'ignore')
                        txt = re.sub(r'[\x00-\x1f]+', ' ', txt).strip()
                        hits.append((addr + i, name, txt[:200]))
                        i = data.find(pat, i + len(pat))
        addr = (mbi.BaseAddress or 0) + mbi.RegionSize
        if addr <= 0 or addr > 0x7FFFFFFF0000:
            break
    seen, out = set(), []
    for a, n, t in hits:
        key = (n, t[:60])
        if key not in seen:
            seen.add(key); out.append("[%08X] %-10s %s" % (a, n, t))
    return out


def static_triage(exe):
    d = open(exe, 'rb').read()
    low = d.lower()
    marks = [('VMProtect', b'VMProtect'), ('.svmp', b'.svmp'), ('QZdun', b'QZdun'),
             ('E.App(易语言)', b'E.App'), ('krnln', b'krnln'), ('Push ebp(易语言)', b'push ebp')]
    found = [n for n, m in marks if m.lower() in low]
    # 节区名
    secs = []
    pe = d.find(b'PE\x00\x00')
    if pe > 0:
        nsec = int.from_bytes(d[pe + 6: pe + 8], 'little')
        off = pe + 24 + int.from_bytes(d[pe + 20: pe + 22], 'little')
        for i in range(nsec):
            e = off + i * 40
            secs.append(d[e:e + 8].rstrip(b'\0').decode('latin1', 'ignore'))
    lines = ["exe: %s  size=%d" % (exe, len(d)), "节区: %s" % ' '.join(secs), "命中: %s" % ' '.join(found)]
    verdict = []
    if 'VMProtect' in found or '.svmp' in found:
        verdict.append('代码虚拟化(VMP) -> 不要打补丁')
    if 'QZdun' in found:
        verdict.append('奇正壳')
    if 'E.App(易语言)' in found or 'krnln' in found:
        verdict.append('易语言(E.App)')
    lines.append("初判: %s" % ('; '.join(verdict) if verdict else '见内存取证'))
    return lines


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    src, name = os.path.abspath(sys.argv[1]), sys.argv[2]
    launch = '--no-launch' not in sys.argv
    root = os.path.join('F:\\work', name) if os.path.isdir('F:\\') else os.path.join(r'C:\Users\PC\work', name)
    for s in ('_src', 'dump', 'tools', 'deliver'):
        os.makedirs(os.path.join(root, s), exist_ok=True)
    dumpdir = os.path.join(root, 'dump')
    for f in os.listdir(HERE):
        if f.endswith('.py'):
            shutil.copy2(os.path.join(HERE, f), os.path.join(root, 'tools', f))

    # 1) 解包或复制
    if os.path.isdir(src):
        dest = os.path.join(root, '_src')
        for n in os.listdir(src):
            s2, d2 = os.path.join(src, n), os.path.join(dest, n)
            if os.path.isdir(s2):
                shutil.copytree(s2, d2, dirs_exist_ok=True)
            else:
                shutil.copy2(s2, d2)
    elif src.lower().endswith(('.rar', '.7z', '.zip')):
        z = shutil.which('7z') or r'C:\Program Files\7-Zip\7z.exe'
        subprocess.run([z, 'x', src, '-o' + os.path.join(root, '_src'), '-y'], check=False)
    else:
        shutil.copy2(src, os.path.join(root, '_src', os.path.basename(src)))

    exes = []
    for dp, _, fs in os.walk(os.path.join(root, '_src')):
        for f in fs:
            if f.lower().endswith('.exe'):
                exes.append((os.path.getsize(os.path.join(dp, f)), os.path.join(dp, f)))
    if not exes:
        print('[!] 没找到 exe'); return
    exe = max(exes)[1]
    print('[+] 主程序:', exe)

    # 2) 静态查壳
    st = static_triage(exe)
    open(os.path.join(dumpdir, 'static_triage.txt'), 'w', encoding='utf-8').write('\n'.join(st))
    print('\n'.join(st))
    if not launch:
        return

    # 3) 启动 + 抓 UI
    p = subprocess.Popen([exe], cwd=os.path.dirname(exe))
    pid = p.pid
    lines, rows = [], []
    for _ in range(10):                      # 轮询等窗口出现，最多 ~15s
        time.sleep(1.5)
        lines, rows = [], []
        rows = enum_windows(pid, lines)
        if rows:
            break
    open(os.path.join(dumpdir, 'ui_dump.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
    open(os.path.join(dumpdir, 'win_list.txt'), 'w', encoding='utf-8').write(
        '\n'.join(r for r in lines if not r.startswith(' ')))
    print('[+] 窗口/控件 %d 个 -> dump\\ui_dump.txt' % len(rows))

    # 4) 模块
    r = subprocess.run([sys.executable, os.path.join(HERE, 'dump_modules.py'), str(pid), os.path.join(dumpdir, 'mods')],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    open(os.path.join(dumpdir, 'modules.txt'), 'w', encoding='utf-8').write((r.stdout or '') + (r.stderr or ''))

    # 5) 内存关键词（三编码）
    try:
        hits = mem_scan(pid, KEYS)
    except Exception as e:
        hits = ['[!] mem_scan 失败: %r' % e]
    open(os.path.join(dumpdir, 'mem_hits.txt'), 'w', encoding='utf-8').write('\n'.join(hits))
    print('[+] 内存关键词命中 %d 条 -> dump\\mem_hits.txt' % len(hits))

    # 6) TCP（静默 6s）
    r = subprocess.run([sys.executable, os.path.join(HERE, 'tcp_sniff.py'), str(pid), '6'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    open(os.path.join(dumpdir, 'tcp.txt'), 'w', encoding='utf-8').write((r.stdout or '') + (r.stderr or ''))

    # 7) 定性小结
    blob = '\n'.join(hits) + (r.stdout or '')
    cloud = any(k in blob for k in ['云之盾', '网络验证', 'pBIF', '121.43', '禁止抓包', '服务器'])
    summ = ['== 静态 =='] + st
    summ += ['== 内存命中(前 40) =='] + hits[:40]
    summ += ['== 定性 ==']
    summ.append('疑似云端 SaaS 型（内存出现云验证/服务器特征）→ 直接走阶段 B 复刻，不要在 x64dbg 里磨'
                if cloud else '未发现云特征：按本地型继续（license.dat / 分支补丁 / 脱壳），见 SKILL.md 第 3 节判定表')
    summ.append('PID=%d  下一次取证: python tools\\probe_card.py %d   （填卡密点登录后再跑 tcp_sniff.py）' % (pid, pid))
    open(os.path.join(dumpdir, 'triage_summary.txt'), 'w', encoding='utf-8').write('\n'.join(summ))
    print('\n'.join(summ[-4:]))
    print('[DONE] 证据目录:', dumpdir)


if __name__ == '__main__':
    main()
