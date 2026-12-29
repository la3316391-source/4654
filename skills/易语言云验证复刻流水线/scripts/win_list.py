import ctypes, sys
from ctypes import wintypes
u = ctypes.windll.user32
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
pid_target = int(sys.argv[1])

def gettext(h):
    buf = ctypes.create_unicode_buffer(8192)
    u.SendMessageW(h, 0x000D, 8192, buf)
    return buf.value

def walk(h, depth):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value != pid_target:
        return
    cls = ctypes.create_unicode_buffer(256); u.GetClassNameW(h, cls, 256)
    t = ctypes.create_unicode_buffer(1024); u.GetWindowTextW(h, t, 1024)
    r = wintypes.RECT(); u.GetWindowRect(h, ctypes.byref(r))
    print(' ' * depth, hex(h), cls.value, '|', t.value, '|', gettext(h)[:400], '|', (r.left, r.top, r.right - r.left, r.bottom - r.top), 'vis', u.IsWindowVisible(h), 'en', u.IsWindowEnabled(h))
    kids = []
    def cb(k, l):
        kids.append(k); return True
    u.EnumChildWindows(h, EnumProc(cb), 0)
    for k in kids:
        if u.GetParent(k) == h:
            walk(k, depth + 1)

res = []
def cb(h, l):
    res.append(h); return True
u.EnumWindows(EnumProc(cb), 0)
for h in res:
    walk(h, 0)
