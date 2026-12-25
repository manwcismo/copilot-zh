
import json, subprocess, threading
reqs = [
 {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}},
 {"jsonrpc":"2.0","method":"notifications/initialized"},
 {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}},
]
p = subprocess.Popen(['markdown-mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
for r in reqs:
    p.stdin.write(json.dumps(r) + "\n")
p.stdin.flush()
lines = []
def rd():
    for _ in range(3):
        ln = p.stdout.readline()
        if not ln: break
        lines.append(ln.strip())
t = threading.Thread(target=rd, daemon=True); t.start(); t.join(15)
p.kill()
for ln in lines:
    o = json.loads(ln)
    if o.get('id') == 1:
        print('server:', o['result']['serverInfo'])
    if o.get('id') == 2:
        for tl in o['result']['tools']:
            print('tool:', tl['name'], '-', tl.get('description','')[:70])
