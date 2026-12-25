import os

import mmap, re
EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
f = open(EXE,'rb'); m = mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
needles = [b'program not found', b'MCP server', b'spawn']
for nd in needles:
    idx = 0; hits = 0
    print('=====', nd.decode())
    while hits < 4:
        i = m.find(nd, idx)
        if i < 0: break
        lo = max(0, i-160); hi = min(len(m), i+160)
        ctx = bytes(m[lo:hi])
        print('  off', hex(i), '::', re.sub(rb'[^\x20-\x7e]', b'.', ctx).decode())
        idx = i+1; hits += 1
