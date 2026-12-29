import re, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
path = sys.argv[1]
d = open(path, 'rb').read()
# GBK chinese strings: runs of bytes >=0x81 followed by 0x40-0xFE, plus ascii mixed
out = []
i = 0
n = len(d)
cur = bytearray()
start = 0
def flush():
    global cur
    if len(cur) >= 4:
        out.append((start, bytes(cur)))
    cur = bytearray()
i = 0
while i < n:
    b = d[i]
    if b >= 0x81 and i + 1 < n and 0x40 <= d[i+1] <= 0xfe:
        if not cur: start = i
        cur += d[i:i+2]; i += 2; continue
    elif 0x20 <= b < 0x7f:
        if not cur: start = i
        cur.append(b); i += 1; continue
    else:
        flush(); i += 1
flush()
print('strings', len(out))
kw = sys.argv[2:] 
with open(path + '.gbk.txt', 'w', encoding='utf-8') as f:
    for s, raw in out:
        try:
            t = raw.decode('gbk', errors='replace')
        except Exception:
            continue
        f.write(f'{hex(s)}\t{t}\n')
print('written', path + '.gbk.txt')
