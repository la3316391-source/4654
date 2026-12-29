import ctypes, sys
from ctypes import wintypes
u = ctypes.windll.user32
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def gettext(h):
    buf = ctypes.create_unicode_buffer(4096)
    u.SendMessageW(h, 0x000D, 4096, buf)
    return buf.value

def dump(h, depth=0, pid=None):
    t = ctypes.create_unicode_buffer(1024)
    u.GetWindowTextW(h, t, 1024)
    cls = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(h, cls, 256)
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    txt = gettext(h)
    print(' ' * depth, hex(h), cls.value, '|', t.value, '|', txt, '|', (r.left, r.top, r.right - r.left, r.bottom - r.top),
          'vis', u.IsWindowVisible(h), 'en', u.IsWindowEnabled(h))
    kids = []
    def cb(k, l):
        kids.append(k); return True
    u.EnumChildWindows(h, EnumProc(cb), 0)
    for k in kids:
        if u.GetParent(k) == h:
            dump(k, depth + 1, pid)

if __name__ == '__main__':
    h = int(sys.argv[1], 16)
    dump(h)
