import ctypes, sys, struct, re
from ctypes import wintypes
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

k32 = ctypes.windll.kernel32
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]

pid = int(sys.argv[1])
keys = [k.encode('utf-8') for k in sys.argv[2:]] or ['卡号不存在'.encode('utf-8')]
keys = sum([[k, k.decode('utf-8').encode('utf-16-le')] for k in keys], [])
h = k32.OpenProcess(0x0410, False, pid)

class MBI(ctypes.Structure):
    _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p), ('AllocationProtect', wintypes.DWORD),
                ('RegionSize', ctypes.c_size_t), ('State', wintypes.DWORD), ('Protect', wintypes.DWORD), ('Type', wintypes.DWORD)]

addr = 0
out = []
while True:
    mbi = MBI()
    if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
        break
    base = mbi.BaseAddress or 0
    if mbi.State == 0x1000 and (mbi.Protect & 0xEE) and mbi.RegionSize < 300 * 1024 * 1024:
        buf = ctypes.create_string_buffer(mbi.RegionSize)
        got = ctypes.c_size_t(0)
        ok = k32.ReadProcessMemory(h, ctypes.c_void_p(base), buf, mbi.RegionSize, ctypes.byref(got))
        if ok:
            data = buf.raw[:got.value]
            for k in keys:
                start = 0
                while True:
                    i = data.find(k, start)
                    if i < 0: break
                    ctx = data[max(0, i - 120):i + 160]
                    out.append((base + i, k[:12], ctx))
                    start = i + 1
                    if len(out) > 400: break
    addr = base + mbi.RegionSize
    if addr > 0x7FFFFFFF: break

print('hits', len(out))
for a, k, ctx in out[:120]:
    s = ''.join(chr(c) if 32 <= c < 127 else ('.') for c in ctx)
    print(hex(a), k, '|', s[:260])
