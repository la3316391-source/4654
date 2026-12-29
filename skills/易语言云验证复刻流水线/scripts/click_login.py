import ctypes, sys, time, subprocess, re
from ctypes import wintypes
u = ctypes.windll.user32
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

card = sys.argv[1] if len(sys.argv) > 1 else 'AAAA-BBBB-CCCC-DDDD'
edit = int('0x1870726', 16)
btn = int('0x880b4c', 16)
buf = ctypes.create_unicode_buffer(card)
u.SendMessageW(edit, 0x000C, 0, buf)  # WM_SETTEXT
time.sleep(0.3)
u.PostMessageW(btn, 0x00F5, 0, 0)     # BM_CLICK
t0 = time.time()
seen = set()
while time.time() - t0 < 6:
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True, errors='replace').stdout
    for line in out.splitlines():
        if re.search(r'\s12804\s*$', line):
            k = line.strip()
            if k not in seen:
                seen.add(k); print('NET:', k)
    time.sleep(0.3)
print('done, lines:', len(seen))
