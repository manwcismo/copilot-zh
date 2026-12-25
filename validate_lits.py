
# -*- coding: utf-8 -*-
"""校验词法抽取的字面量位置是否可无损往返（防止错位改坏代码）"""
import json, re, os
BASE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(BASE, 'strings_all.json')))
BT = chr(96)
DOLLAR = '$' + '{'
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

bad = 0; ok = 0; badsample = []
for name, items in D.items():
    p = os.path.join(BASE, 'assets', name)
    if not os.path.exists(p): continue
    src = open(p, encoding='utf-8', errors='surrogateescape').read()
    for it in items:
        raw = src[it['start']:it['end']]
        q = raw[0] if raw else ''
        good = raw and len(raw) >= 2 and q in ("'", '"', BT) and raw[-1] == q
        if good:
            body = raw[1:-1]
            good = norm(unesc(body)) == it['value']
        if good: ok += 1
        else:
            bad += 1
            if len(badsample) < 10: badsample.append((name, it['start'], raw[:60], it['value'][:40]))
print('ok:', ok, 'bad:', bad)
for b in badsample: print(b)
