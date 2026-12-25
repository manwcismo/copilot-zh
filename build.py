
# -*- coding: utf-8 -*-
import json, os, re, struct, sys
import brotli

BASE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
BT = chr(96)
DOLLAR_BRACE = '$' + '{'

def u16(b, o): return struct.unpack_from('<H', b, o)[0]
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]
def p16(b, o, v): struct.pack_into('<H', b, o, v)
def p32(b, o, v): struct.pack_into('<I', b, o, v)
def p64(b, o, v): struct.pack_into('<Q', b, o, v)
def align(x, a): return (x + a - 1) // a * a

def parse_pe(b):
    e = u32(b, 0x3C)
    opt = e + 24
    nsec = u16(b, e + 6)
    optsz = u16(b, e + 20)
    magic = u16(b, opt)
    imgbase = u64(b, opt + 24) if magic == 0x20b else u32(b, opt + 28)
    sect_align = u32(b, opt + 32)
    file_align = u32(b, opt + 36)
    size_hdrs = u32(b, opt + 60)
    sec_tab = opt + optsz
    secs = []
    for i in range(nsec):
        o = sec_tab + i * 40
        secs.append(dict(i=i, hdr=o,
                         name=bytes(b[o:o+8]).rstrip(b'\x00').decode('latin1'),
                         vsize=u32(b, o+8), vaddr=u32(b, o+12),
                         rawsize=u32(b, o+16), rawptr=u32(b, o+20)))
    return dict(e=e, opt=opt, nsec=nsec, optsz=optsz, magic=magic, imgbase=imgbase,
                sect_align=sect_align, file_align=file_align, size_hdrs=size_hdrs,
                sec_tab=sec_tab, secs=secs)

def make_literal(orig_raw, text):
    q = orig_raw[0]
    body = text.replace('\\', '\\\\').replace(q, '\\' + q)
    if q == BT:
        body = body.replace(DOLLAR_BRACE, '\\' + DOLLAR_BRACE)
    body = body.replace('\n', '\\n').replace('\r', '\\r')
    return q + body + q

KEYS = {'n':'\n','t':'\t','r':'\r','b':'\b','f':'\f','v':'\v','0':'\0','\\':'\\','"':'"',"'":"'",BT:BT,'$':'$'}

def unesc(body):
    s = body; res = []; k = 0
    while k < len(s):
        ch = s[k]
        if ch == '\\' and k+1 < len(s):
            nx = s[k+1]
            if nx in KEYS: res.append(KEYS[nx]); k += 2; continue
            if nx == 'u':
                if k+2 < len(s) and s[k+2] == '{':
                    e = s.find('}', k+3); res.append(chr(int(s[k+3:e],16))); k = e+1; continue
                res.append(chr(int(s[k+2:k+6],16))); k += 6; continue
            if nx == 'x': res.append(chr(int(s[k+2:k+4],16))); k += 4; continue
            res.append(nx); k += 2; continue
        res.append(ch); k += 1
    return ''.join(res)

def norm(v):
    try: return v.encode('utf-16','surrogatepass').decode('utf-16', errors='replace')
    except Exception: return v

def literal_ok(src, s, e, value):
    raw = src[s:e]
    if not raw or len(raw) < 2 or raw[0] not in ("'", '"', BT) or raw[-1] != raw[0]: return False
    try: return norm(unesc(raw[1:-1])) == value
    except Exception: return False

def in_cmp_ctx(src, s, e):
    before = src[max(0, s-60):s].rstrip()
    after = src[e:e+8].lstrip()
    return bool(re.search(r'(===|!==|==|!=|case)\s*$', before)) or after.startswith(('===','!==','==','!='))

def apply_translations(assets_dir, allstrings, trans, partial=None, segs_data=None, trans_segs=None):
    partial = partial or {}
    trans_scope_partial = partial
    segs_by_file = {}
    if segs_data and trans_segs:
        for occ in segs_data['occ']:
            if occ['seg'] in trans_segs:
                segs_by_file.setdefault(occ['file'], []).append(occ)
    changed = {}
    nrepl = 0
    names = set(allstrings) | set(segs_by_file)
    for name in names:
        items = allstrings.get(name, [])
        path = os.path.join(assets_dir, name)
        if not os.path.exists(path): continue
        src = open(path, 'r', encoding='utf-8', errors='surrogateescape').read()
        todo = []
        for it in items:
            v = it['value']
            zh = trans.get(v)
            if v in partial and (zh is None or zh == v): zh = partial[v]
            if zh is None or zh == v: continue
            if v in trans_scope_partial and in_cmp_ctx(src, it['start'], it['end']): continue
            if not literal_ok(src, it['start'], it['end'], v): continue
            raw = src[it['start']:it['end']]
            todo.append((it['start'], it['end'], make_literal(raw, zh)))
        for occ in segs_by_file.get(name, []):
            s, e = occ['start'], occ['end']
            if src[s:e] != occ['seg']: continue
            zh = trans_segs[occ['seg']]
            body = zh.replace(chr(92), chr(92)*2).replace(BT, chr(92)+BT).replace(DOLLAR_BRACE, chr(92)+DOLLAR_BRACE)
            todo.append((s, e, body))
        if not todo: continue
        todo.sort(key=lambda x: -x[0])
        out = src
        last_start = None
        for s, e, rep in todo:
            if last_start is not None and e > last_start:
                continue
            out = out[:s] + rep + out[e:]
            last_start = s
            nrepl += 1
        changed[name] = out.encode('utf-8', 'surrogateescape')
    return changed, nrepl

def apply_template_segments(assets_dir, segs_data, trans_segs):
    """在带插值的模板字符串里替换静态片段（如 "Search " -> "搜索 "）"""
    out = {}
    n = 0
    by_file = {}
    for occ in segs_data['occ']:
        if occ['seg'] in trans_segs:
            by_file.setdefault(occ['file'], []).append(occ)
    for name, occs in by_file.items():
        path = os.path.join(assets_dir, name)
        if not os.path.exists(path): continue
        src = open(path, 'r', encoding='utf-8', errors='surrogateescape').read()
        edits = []
        for o in occs:
            s, e = o['start'], o['end']
            if src[s:e] != o['seg']: continue
            zh = trans_segs[o['seg']]
            body = zh.replace('\\', '\\\\').replace(BT, '\\' + BT).replace(DOLLAR_BRACE, '\\' + DOLLAR_BRACE)
            edits.append((s, e, body))
        if not edits: continue
        edits.sort(key=lambda x: -x[0])
        for s, e, body in edits:
            src = src[:s] + body + src[e:]
            n += 1
        out[name] = src.encode('utf-8', 'surrogateescape')
    return out, n

def build(new_assets, manifest, out_exe, exe_path):
    data = bytearray(open(exe_path, 'rb').read())
    pe = parse_pe(data)
    base = pe['imgbase']
    blob = bytearray()
    placed = {}
    for item in manifest:
        key = item['key']
        if key not in new_assets: continue
        comp = brotli.compress(new_assets[key], quality=11, mode=brotli.MODE_TEXT, lgwin=24)
        while len(blob) % 16: blob.append(0)
        placed[key] = (len(blob), len(comp))
        blob += comp
    if not blob: raise SystemExit('nothing to patch')
    last = pe['secs'][-1]
    new_va = align(last['vaddr'] + max(last['vsize'], last['rawsize']), pe['sect_align'])
    new_raw = align(len(data), pe['file_align'])
    raw_size = align(len(blob), pe['file_align'])
    if pe['sec_tab'] + (pe['nsec'] + 1) * 40 > pe['size_hdrs']:
        raise SystemExit('no room for new section header')
    h = pe['sec_tab'] + pe['nsec'] * 40
    data[h:h+8] = b'.zh-CN\x00\x00'
    p32(data, h+8, len(blob))
    p32(data, h+12, new_va)
    p32(data, h+16, raw_size)
    p32(data, h+20, new_raw)
    p32(data, h+36, 0x40000040)
    p16(data, pe['e'] + 6, pe['nsec'] + 1)
    p32(data, pe['opt'] + 56, align(new_va + raw_size, pe['sect_align']))
    p32(data, pe['opt'] + 112 + 4 * 8, 0)
    p32(data, pe['opt'] + 112 + 4 * 8 + 4, 0)
    p32(data, pe['opt'] + 64, 0)
    patched = 0
    for item in manifest:
        key = item['key']
        if key not in placed: continue
        off, ln = placed[key]
        t = item['table_off']
        p64(data, t + 16, base + new_va + off)
        p64(data, t + 24, ln)
        patched += 1
    if len(data) < new_raw: data += b'\x00' * (new_raw - len(data))
    data += bytes(blob)
    data += b'\x00' * (raw_size - len(blob))
    open(out_exe, 'wb').write(data)
    return dict(patched=patched, new_va=hex(new_va), new_raw=hex(new_raw),
                blob=len(blob), out=out_exe, size=len(data))

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'test'
    manifest = json.load(open(os.path.join(BASE, 'manifest.json')))
    allstrings = json.load(open(os.path.join(BASE, 'strings_all.json')))
    assets = os.path.join(BASE, 'assets')
    if mode == 'test':
        html = open(os.path.join(assets, 'index.html'), encoding='utf-8').read()
        html2 = html.replace('<title>GitHub Copilot</title>', '<title>GitHub Copilot 中文汉化测试</title>')
        assert html2 != html
        r = build({'/index.html': html2.encode('utf-8')}, manifest,
                  os.path.join(BASE, 'github.test.exe'), EXE)
        print(json.dumps(r, ensure_ascii=False))
    else:
        trans = json.load(open(os.path.join(BASE, 'trans.json')))
        pp = os.path.join(BASE, 'trans_partial.json')
        partial = json.load(open(pp, encoding='utf-8')) if os.path.exists(pp) else {}
        changed, nrepl = apply_translations(assets, allstrings, trans, partial)
        pl = dict(trans); pl.update(partial); trans = pl
        print('files changed:', len(changed), 'replacements:', nrepl)
        rev = {it['file']: it['key'] for it in manifest}
        new_assets = {rev[k]: v for k, v in changed.items() if k in rev}
        r = build(new_assets, manifest, os.path.join(BASE, 'github.zh.exe'), EXE)
        print(json.dumps(r, ensure_ascii=False))
