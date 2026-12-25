# -*- coding: utf-8 -*-
import json, re, os, collections
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
BT = chr(96)
DOLLAR_BRACE = '$' + '{'
SKIP_NAME = re.compile(r'vendor-|mermaid|elk|univer|katex|gemoji|shiki|hljs|worker|wasm|\.css|syntax\.|UniverWorkbookCanvas', re.I)
CJK = re.compile(r'[\u4e00-\u9fff]')
BAN_SUB = ['http://','https://','://','\\\\','$' + '{','=>','&&','||','()',';','{','}','[',']','<','>','=','|','&','#','@','^','*','~','%','\t','\n','\r']
CSS_TOK = set('flex grid hidden block inline items relative absolute fixed sticky gap px py mx my mt mb ml mr min max w h text font rounded overflow border bg hover focus active disabled transition duration ease cursor pointer select whitespace truncate sr-only inset top left right bottom justify space grow shrink divide ring outline leading tracking antialiased shadow'.split())
ENUM = set('light dark system default primary secondary tertiary ghost outline danger warning success info error debug trace warn none auto left right top bottom center start end row column button link text password email number date time file image video audio json css html js ts png jpg jpeg svg gif webp get post put patch head options idle running done failed pending queued open closed merged draft low medium high critical small large tiny huge windows darwin linux mac macos win32 x64 arm64 x86 amd64 true false null undefined yes no ok on off more less all any new old id url uri uuid'.split())

def classify(s):
    s = s.strip()
    if not s or len(s) > 400: return None
    if CJK.search(s): return None
    letters = sum(ch.isalpha() for ch in s)
    if letters < 2: return None
    if letters / max(len(s),1) < 0.45: return None
    for b in BAN_SUB:
        if b in s: return None
    if re.search(r'\s', s):
        toks = s.split()
        if all(t[:1].islower() for t in toks):
            if any('-' in t for t in toks): return None
            if any(t in CSS_TOK for t in toks): return None
            if not any(len(t) >= 4 for t in toks): return None
    else:
        if not re.fullmatch(r'[A-Za-z][A-Za-z\']*', s): return None
        if s.lower() in ENUM: return None
        if not s[0].isupper(): return None
        if len(s) < 3: return None
        if re.fullmatch(r'[A-Z]{2,}', s) and len(s) > 6: return None
    return s

def split_template(body):
    # split template body into literal / expr segments, handling nested braces
    segs = []; i = 0; lit_start = 0; n = len(body)
    while i < n:
        ch = body[i]
        if ch == '\\': i += 2; continue
        if body.startswith(DOLLAR_BRACE, i):
            if lit_start < i: segs.append(('lit', body[lit_start:i]))
            depth = 1; j = i + 2
            while j < n and depth > 0:
                c2 = body[j]
                if c2 == '\\': j += 2; continue
                if c2 in ('"', "'", BT):
                    q = c2; j += 1
                    while j < n:
                        if body[j] == '\\': j += 2; continue
                        if body[j] == q: j += 1; break
                        j += 1
                    continue
                if c2 == '{': depth += 1
                elif c2 == '}': depth -= 1
                j += 1
            segs.append(('expr', body[i:j]))
            i = j; lit_start = j; continue
        i += 1
    if lit_start < n: segs.append(('lit', body[lit_start:n]))
    return segs

D = json.load(open(r'strings_all.json'))
cand = collections.OrderedDict()
occ = {}
codectx = set()
skipped_files = []
for name in sorted(D):
    if SKIP_NAME.search(name):
        skipped_files.append(name); continue
    src = open(os.path.join(ROOT, name), encoding='utf-8', errors='surrogateescape').read()
    if 'scopeName' in src or '"patterns"' in src:
        skipped_files.append(name); continue
    lst = []
    gt = src.find('</script>')
    for it in D[name]:
        s = it['start']; e = it['end']; v = it['value']
        before = src[max(0, s-160):s]
        after = src[e:e+8]
        btrim = before.rstrip()
        iscmp = bool(re.search(r'(===|!==|==|!=|case)\s*$', btrim)) or after.lstrip().startswith(('===','!==','==','!='))
        if iscmp:
            codectx.add(v); continue
        if classify(v):
            lst.append(it)
            cand.setdefault(v, {'n':0,'files':set()})
            cand[v]['n'] += 1
            cand[v]['files'].add(name)
    if lst: occ[name] = lst
print('candidate files:', len(occ), 'skipped:', len(skipped_files))
print('candidate occurrences:', sum(len(v) for v in occ.values()), 'distinct:', len(cand))
vals = [v for v in cand if v not in codectx]
print('after code-ctx removal distinct:', len(vals), 'occurrences:', sum(cand[v]['n'] for v in vals))
out = []
for v in sorted(vals, key=lambda x: (-cand[x]['n'], x)):
    out.append({'v': v, 'n': cand[v]['n']})
json.dump(out, open(r'cand.json','w'), ensure_ascii=False, indent=0)
json.dump(skipped_files, open(r'skipped_files.json','w'), indent=1)
with open(r'cand.txt','w',encoding='utf-8') as fh:
    for v in sorted(vals, key=lambda x: (-cand[x]['n'], x)):
        fh.write('%5d\t%s\n' % (cand[v]['n'], v))
print('skipped sample:', skipped_files[:25])
