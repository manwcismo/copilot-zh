# -*- coding: utf-8 -*-
import os, json
KW_BEFORE_REGEX = set(['return','typeof','instanceof','in','of','new','delete','void','do','else','case','yield','await'])
BT = '\x60'
DOLLAR_BRACE = '$' + '{'

def tokenize(src):
    i = 0; n = len(src); out = []; last_sig = ''
    while i < n:
        c = src[i]
        if c == '/' and i+1 < n and src[i+1] == '/':
            j = src.find('\n', i); i = n if j < 0 else j; continue
        if c == '/' and i+1 < n and src[i+1] == '*':
            j = src.find('*/', i+2); i = n if j < 0 else j+2; continue
        if c in ('"', "'", BT):
            q = c; j = i+1
            while j < n:
                ch = src[j]
                if ch == '\\': j += 2; continue
                if ch == q: break
                j += 1
            raw = src[i:j+1]; body = src[i+1:j]
            kind = 'tmpl' if q == BT else 'str'
            out.append((kind, i, j+1, raw, body))
            last_sig = 'STR'; i = j+1; continue
        if c == '/':
            if last_sig in KW_BEFORE_REGEX or last_sig == '' or last_sig in '(,=:[!&|?{};+-*%<>~^':
                j = i+1; ok = False; incls = False
                while j < n:
                    ch = src[j]
                    if ch == '\\': j += 2; continue
                    if ch == '\n': break
                    if ch == '[': incls = True
                    elif ch == ']': incls = False
                    elif ch == '/' and not incls: ok = True; j += 1; break
                    j += 1
                if ok:
                    while j < n and src[j].isalpha(): j += 1
                    out.append(('regex', i, j, src[i:j], None))
                    last_sig = 'RE'; i = j; continue
            last_sig = '/'; i += 1; continue
        if c.isalnum() or c in '_$':
            j = i
            while j < n and (src[j].isalnum() or src[j] in '_$'): j += 1
            last_sig = src[i:j]; i = j; continue
        if c.isspace(): i += 1; continue
        last_sig = c; i += 1
    return out

def unescape(body):
    s = body; res = []; k = 0
    mp = {'n':'\n','t':'\t','r':'\r','b':'\b','f':'\f','v':'\v','0':'\0','\\':'\\','"':'"',"'":"'",BT:BT,'$':'$'}
    try:
        while k < len(s):
            ch = s[k]
            if ch == '\\' and k+1 < len(s):
                nx = s[k+1]
                if nx in mp: res.append(mp[nx]); k += 2; continue
                if nx == 'u':
                    if k+2 < len(s) and s[k+2] == '{':
                        e = s.find('}', k+3); res.append(chr(int(s[k+3:e],16))); k = e+1; continue
                    res.append(chr(int(s[k+2:k+6],16))); k += 6; continue
                if nx == 'x': res.append(chr(int(s[k+2:k+4],16))); k += 4; continue
                res.append(nx); k += 2; continue
            res.append(ch); k += 1
    except Exception:
        return None
    return ''.join(res)

def norm(v):
    try:
        return v.encode('utf-16','surrogatepass').decode('utf-16', errors='replace')
    except Exception:
        return v

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
files = sorted([x for x in os.listdir(root) if x.lower().endswith('.js')])
res = {}; tot = 0
for name in files:
    src = open(os.path.join(root,name), 'r', encoding='utf-8', errors='surrogateescape').read()
    items = []
    for kind, s, e, raw, body in tokenize(src):
        if kind == 'regex': continue
        if kind == 'tmpl' and DOLLAR_BRACE in body: continue
        val = unescape(body)
        if val is None: continue
        items.append({'start': s, 'end': e, 'value': norm(val)})
    res[name] = items; tot += len(items)
json.dump(res, open(r'strings_all.json','w'), ensure_ascii=False)
print('files:', len(files), 'literals:', tot)
vals = set()
for v in res.values():
    for it in v: vals.add(it['value'])
print('distinct:', len(vals))
