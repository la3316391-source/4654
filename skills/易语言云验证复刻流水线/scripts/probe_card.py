import ctypes, sys, time, subprocess, re
from ctypes import wintypes
u = ctypes.windll.user32
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
PID = 12804
EDIT = 0x1870726
BTN = 0x880b4c

def gettext(h):
    buf = ctypes.create_unicode_buffer(8192)
    u.SendMessageW(h, 0x000D, 8192, buf)
    return buf.value

def dialogs():
    out = []
    def cb(h, l):
        pid = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == PID:
            cls = ctypes.create_unicode_buffer(256); u.GetClassNameW(h, cls, 256)
            if cls.value == '#32770':
                txt = []
                def cbk(k, l2):
                    c2 = ctypes.create_unicode_buffer(256); u.GetClassNameW(k, c2, 256)
                    if c2.value == 'Static':
                        txt.append(gettext(k))
                    return True
                u.EnumChildWindows(h, EnumProc(cbk), 0)
                out.append((h, u.GetWindowTextW(h, ctypes.create_unicode_buffer(256), 256), [t for t in txt if t]))
        return True
    u.EnumWindows(EnumProc(cb), 0)
    return out

def close_dialogs():
    for h, _, _ in dialogs():
        # click first Button child
        btn = []
        def cbk(k, l):
            c2 = ctypes.create_unicode_buffer(256); u.GetClassNameW(k, c2, 256)
            if c2.value == 'Button': btn.append(k)
            return True
        u.EnumChildWindows(h, EnumProc(cbk), 0)
        if btn: u.PostMessageW(btn[0], 0x00F5, 0, 0)
        else: u.PostMessageW(h, 0x0010, 0, 0)
        time.sleep(0.4)

def netlines():
    outp = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, errors='replace').stdout
    return [l.strip() for l in outp.splitlines() if re.search(r'\s12804\s*$', l)]

for n in [6, 8, 10, 12, 15, 16, 18, 19, 20, 21, 22, 24, 25, 26, 28, 30, 32, 33, 35, 36, 40]:
    card = 'A' * n
    buf = ctypes.create_unicode_buffer(card)
    u.SendMessageW(EDIT, 0x000C, 0, buf)
    time.sleep(0.15)
    u.PostMessageW(BTN, 0x00F5, 0, 0)
    time.sleep(1.2)
    ds = dialogs()
    msgs = []
    for h, title, txt in ds:
        t = ctypes.create_unicode_buffer(256); u.GetWindowTextW(h, t, 256)
        msgs.append(t.value + ' :: ' + '/'.join(txt))
    nl = netlines()
    print(f'len={n:3d} msg={msgs} net={nl[:3]}')
    close_dialogs()
    time.sleep(0.4)
