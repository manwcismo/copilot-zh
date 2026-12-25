
import json, mmap, os, struct
import brotli, build as B
EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
BASE = os.path.dirname(os.path.abspath(__file__))
man = json.load(open(os.path.join(BASE,'manifest.json')))
f=open(EXE,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
pe=B.parse_pe(m); base=pe['imgbase']
def q(o): return struct.unpack_from('<Q', m, o)[0]
def rva2off(rva):
    for s in pe['secs']:
        if s['vaddr'] <= rva < s['vaddr'] + max(s['vsize'], s['rawsize']):
            d = rva - s['vaddr']
            if d < s['rawsize']: return s['rawptr'] + d
    return None
target = None
for it in man:
    if 'ExtensionsView' in it['key']:
        target = it; break
print('asset:', target['key'])
dp, dl = q(target['table_off']+16), q(target['table_off']+24)
off = rva2off(dp-base)
txt = brotli.decompress(bytes(m[off:off+dl])).decode('utf-8', 'replace')
print('size', len(txt))
for probe in ['更多操作：', '正在加载 ', '搜索 ', '操作：', '查看日志，', 'Search installed', 'Remove ']:
    print(repr(probe), '->', txt.count(probe))
