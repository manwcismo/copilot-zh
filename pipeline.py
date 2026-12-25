
# -*- coding: utf-8 -*-
"""GitHub Copilot 桌面版底层汉化流水线
用法:
  python pipeline.py discover   # 从当前 github.exe 重新定位资源表并导出全部资源
  python pipeline.py build      # 用 trans.json / trans_partial.json / trans_delta.json 生成汉化 exe
  python pipeline.py install    # 备份原 exe 并安装汉化版
"""
import json, mmap, os, re, shutil, struct, sys
import brotli
import build as B

BASE = os.path.dirname(os.path.abspath(__file__))
INSTALL = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot")
EXE = os.path.join(INSTALL, 'github.exe')
ASSETS = os.path.join(BASE, 'assets')
MANIFEST = os.path.join(BASE, 'manifest.json')

def u64(b, o): return struct.unpack_from('<Q', b, o)[0]

def discover(exe_path=None):
    exe_path = exe_path or EXE
    f = open(exe_path, 'rb'); m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    pe = B.parse_pe(m)
    base = pe['imgbase']
    rdata = [s for s in pe['secs'] if s['name'] == '.rdata'][0]
    hay = bytes(m[rdata['rawptr']:rdata['rawptr'] + rdata['rawsize']])
    def rva2off(rva):
        for s in pe['secs']:
            if s['vaddr'] <= rva < s['vaddr'] + max(s['vsize'], s['rawsize']):
                d = rva - s['vaddr']
                if d < s['rawsize']: return s['rawptr'] + d
        return None
    # 1) 资源键字符串（形如 /assets/xxx-HASH.js、/index.html）
    keys = {}
    for mm in re.finditer(rb'/?(?:assets/[\w.\-/]+|[\w.\-]+\.(?:html|js|css|json|svg|png|woff2?|ttf|glb|mp4|ico))', hay):
        k = mm.group().decode('latin1')
        if k.startswith('/'): keys.setdefault(k, rdata['rawptr'] + mm.start())
    rva2key = {}
    for k, off in keys.items():
        rva = rdata['vaddr'] + (off - rdata['rawptr'])
        rva2key[rva] = k
    # 2) 指针表：8 字节绝对地址指向键字符串，stride 32
    hits = {}
    for s in pe['secs']:
        if s['name'] not in ('.rdata', '.data'): continue
        blob = bytes(m[s['rawptr']:s['rawptr'] + s['rawsize']])
        for i in range(0, len(blob) - 8, 8):
            v = struct.unpack_from('<Q', blob, i)[0]
            if v >> 32 != base >> 32: continue
            k = rva2key.get(v - base)
            if k: hits.setdefault(s['rawptr'] + i, k)
    if not hits: raise SystemExit('未找到资源表')
    # 3) 以最小偏移为表头，顺序读 stride 32
    start = min(hits)
    while start - 32 in hits or (start - 32) > 0 and u64(m, start - 32) >> 32 == base >> 32 and (u64(m, start-32) - base) in rva2key:
        start -= 32
    entries = []
    off = start
    while True:
        kp, kl, dp, dl = u64(m, off), u64(m, off+8), u64(m, off+16), u64(m, off+24)
        if not (base < kp < base + 0x40000000 and base < dp < base + 0x40000000 and 0 < kl < 400 and 0 < dl < 20000000):
            break
        ko = rva2off(kp - base); do = rva2off(dp - base)
        if ko is None or do is None: break
        key = bytes(m[ko:ko+kl]).decode('utf-8', 'replace')
        entries.append(dict(key=key, table_off=off, data_ptr=dp, comp_len=dl, data_off=do))
        off += 32
    print('table at', hex(start), 'entries', len(entries))
    os.makedirs(ASSETS, exist_ok=True)
    manifest = []
    for e in entries:
        raw = bytes(m[e['data_off']:e['data_off'] + e['comp_len']])
        try: out = brotli.decompress(raw)
        except Exception: out = raw
        name = e['key'].lstrip('/').replace('/', '__')
        open(os.path.join(ASSETS, name), 'wb').write(out)
        manifest.append(dict(key=e['key'], table_off=e['table_off'], data_ptr=e['data_ptr'],
                             comp_len=e['comp_len'], file=name, raw_len=len(out)))
    json.dump(manifest, open(MANIFEST, 'w'), indent=1)
    print('assets extracted:', len(manifest))

def tokenize_assets():
    os.system('%s "%s"' % (sys.executable, os.path.join(BASE, 'xtract_strings.py')))

def build():
    if not os.path.exists(MANIFEST): discover(); tokenize_assets()
    manifest = json.load(open(MANIFEST))
    allstrings = json.load(open(os.path.join(BASE, 'strings_all.json')))
    trans = json.load(open(os.path.join(BASE, 'trans.json'), encoding='utf-8'))
    partial = json.load(open(os.path.join(BASE, 'trans_partial.json'), encoding='utf-8'))
    dp = os.path.join(BASE, 'trans_delta.json')
    if os.path.exists(dp): trans.update(json.load(open(dp, encoding='utf-8')))
    segs_data = None
    trans_segs = None
    sp = os.path.join(BASE, 'tmpl_segs.json')
    tp = os.path.join(BASE, 'trans_segs.json')
    if os.path.exists(sp) and os.path.exists(tp):
        segs_data = json.load(open(sp))
        trans_segs = json.load(open(tp, encoding='utf-8'))
        print('template segments:', len(trans_segs))
    changed, nrepl = B.apply_translations(ASSETS, allstrings, trans, partial, segs_data, trans_segs)
    rev = {it['file']: it['key'] for it in manifest}
    new_assets = {rev[k]: v for k, v in changed.items() if k in rev}
    src = os.path.join(BASE, 'backup', 'github.exe.orig')
    if not os.path.exists(src): src = EXE
    print('source exe:', src)
    r = B.build(new_assets, manifest, os.path.join(BASE, 'github.zh.exe'), src)
    print('replacements:', nrepl)
    print(json.dumps(r, ensure_ascii=False))

def install():
    bk = os.path.join(BASE, 'backup')
    os.makedirs(bk, exist_ok=True)
    bkp = os.path.join(bk, 'github.exe.orig')
    if not os.path.exists(bkp): shutil.copy2(EXE, bkp); print('backup ->', bkp)
    shutil.copy2(os.path.join(BASE, 'github.zh.exe'), EXE)
    print('installed ->', EXE)

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'build'
    {'discover': discover, 'build': build, 'install': install, 'tokenize': tokenize_assets}[cmd]()
