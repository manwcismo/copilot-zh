
import json, subprocess, sys, threading, time
cmd = sys.argv[1] if len(sys.argv) > 1 else 'markdown-mcp'
req = {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1"}}}
try:
    p = subprocess.Popen([cmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
except Exception as e:
    print('SPAWN FAIL:', e); raise SystemExit(1)
p.stdin.write(json.dumps(req) + "\n"); p.stdin.flush()
box = {}
def rd():
    try: box['line'] = p.stdout.readline()
    except Exception as e: box['err'] = str(e)
t = threading.Thread(target=rd, daemon=True); t.start()
t.join(20)
went = 'line' in box and box['line']
print('spawned ok, alive=', p.poll() is None)
if went:
    print('RESP:', box['line'][:400])
else:
    print('no response in 20s')
    err = ''
    try:
        p.kill()
        err = p.stderr.read()[:600]
    except Exception: pass
    print('STDERR:', err)
try: p.kill()
except Exception: pass
