import ctypes, sys, time, struct
from ctypes import wintypes
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
iphlp = ctypes.windll.iphlpapi
PID = int(sys.argv[1]) if len(sys.argv) > 1 else 12804
duration = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0

class MIB_TCPROW2(ctypes.Structure):
    _fields_ = [('dwState', wintypes.DWORD), ('dwLocalAddr', wintypes.DWORD), ('dwLocalPort', wintypes.DWORD),
                ('dwRemoteAddr', wintypes.DWORD), ('dwRemotePort', wintypes.DWORD), ('dwOwningPid', wintypes.DWORD),
                ('dwOffloadState', wintypes.DWORD)]

class MIB_TCPTABLE2(ctypes.Structure):
    _fields_ = [('dwNumEntries', wintypes.DWORD), ('table', MIB_TCPROW2 * 1)]

def ipstr(x):
    return '.'.join(str((x >> s) & 0xff) for s in (0, 8, 16, 24))

def portstr(p):
    return ((p & 0xff) << 8) | ((p >> 8) & 0xff)

seen = {}
t0 = time.time()
while time.time() - t0 < duration:
    size = wintypes.DWORD(0)
    iphlp.GetTcpTable2(None, ctypes.byref(size), False)
    buf = ctypes.create_string_buffer(size.value + 64)
    sz = wintypes.DWORD(len(buf))
    r = iphlp.GetTcpTable2(buf, ctypes.byref(sz), False)
    if r == 0:
        n = struct.unpack_from('<I', buf.raw, 0)[0]
        for i in range(n):
            st, la, lp, ra, rp, pid, off = struct.unpack_from('<7I', buf.raw, 4 + i * 28)
            if pid == PID:
                key = (ipstr(la), portstr(lp), ipstr(ra), portstr(rp), st)
                if key not in seen:
                    seen[key] = time.time() - t0
                    print('T=%.3f %s:%d -> %s:%d state=%d' % (time.time() - t0, ipstr(la), portstr(lp), ipstr(ra), portstr(rp), st))
    time.sleep(0.01)
print('captured', len(seen))
