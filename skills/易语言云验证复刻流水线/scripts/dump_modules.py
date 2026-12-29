import ctypes, sys, struct, os
from ctypes import wintypes
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
k32 = ctypes.windll.kernel32
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
psapi = ctypes.windll.psapi
psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]

pid = int(sys.argv[1]); outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
h = k32.OpenProcess(0x1F0FFF, False, pid)
arr = (wintypes.HMODULE * 2048)(); need = wintypes.DWORD()
psapi.EnumProcessModulesEx(h, arr, ctypes.sizeof(arr), ctypes.byref(need), 3)
n = need.value // ctypes.sizeof(wintypes.HMODULE)

def read(addr, size):
    buf = ctypes.create_string_buffer(size); got = ctypes.c_size_t(0)
    ok = k32.ReadProcessMemory(h, ctypes.c_void_p(addr), buf, size, ctypes.byref(got))
    return buf.raw[:got.value] if ok else b''

for i in range(n):
    buf = ctypes.create_unicode_buffer(1024)
    psapi.GetModuleFileNameExW(h, arr[i], buf, 1024)
    base = arr[i]
    hdr = read(base, 0x1000)
    if len(hdr) < 0x40: continue
    e_lfanew = struct.unpack_from('<I', hdr, 0x3c)[0]
    sizeimg = struct.unpack_from('<I', hdr, e_lfanew + 24 + 56)[0]
    name = os.path.basename(buf.value)
    # only dump non-system modules (app dir)
    if 'Windows' in buf.value and '_src' not in buf.value: continue
    data = read(base, sizeimg)
    out = os.path.join(outdir, name)
    open(out, 'wb').write(data)
    print(f'{hex(base)} {sizeimg} {name} -> {out} ({len(data)} bytes)')
