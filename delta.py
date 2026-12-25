
# -*- coding: utf-8 -*-
"""第二轮：放宽跳过名单，找出遗漏的候选字符串（delta）"""
import json, re, os, collections
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE, 'assets')
BT = chr(96)
DOLLAR = '$' + '{'
SKIP = re.compile(r'vendor-|UniverWorkbookCanvas|gemoji|katex|shiki|-elk|\.worker|wasm|syntax\.|mermaid-tvyj|mermaid-fullscreen', re.I)
CJK = re.compile('[\u4e00-\u9fff]')
BAN_SUB = ['http://','https://','://','\\\\',DOLLAR,'=>','&&','||','()',';','{','}','[',']','<','>','=','|','&','#','@','^','*','~','%','\t','\n','\r']
CSS_TOK = set('flex grid hidden block inline items relative absolute fixed sticky gap px py mx my mt mb ml mr min max w h text font rounded overflow border bg hover focus active disabled transition duration ease cursor pointer select whitespace truncate sr-only inset top left right bottom justify space grow shrink divide ring outline leading tracking antialiased shadow'.split())
ENUM = set('light dark system default primary secondary tertiary ghost outline danger warning success info error debug trace warn none auto left right top bottom center start end row column button link text password email number date time file image video audio json css html js ts png jpg jpeg svg gif webp get post put patch head options idle running done failed pending queued open closed merged draft low medium high critical small large tiny huge windows darwin linux mac macos win32 x64 arm64 x86 amd64 true false null undefined yes no ok on off more less all any new old id url uri uuid'.split())

def classify(s):
    s = s.strip()
    if not s or len(s) > 400: return None
    if CJK.search(s): return None
    letters = sum(ch.isalpha() for ch in s)
    if letters < 2 or letters / max(len(s),1) < 0.45: return None
    for b in BAN_SUB:
        if b in s: return None
    if re.search(r'\s', s):
        toks = s.split()
        if all(t[:1].islower() for t in toks):
            if any('-' in t for t in toks): return None
            if any(t in CSS_TOK for t in toks): return None
            if not any(len(t) >= 4 for t in toks): return None
    else:
        if not re.fullmatch(r"[A-Za-z][A-Za-z']*", s): return None
        if s.lower() in ENUM: return None
        if not s[0].isupper() or len(s) < 3: return None
        if re.fullmatch(r'[A-Z]{2,}', s) and len(s) > 6: return None
    return s

def extra_reject(s):
    if '(' in s or ')' in s: return True
    if '_' in s: return True
    if re.match(r'^[.!]?[a-z0-9!:\-\[\]/\.]+$', s) and re.search(r'[-:]', s): return True
    toks = s.split()
    if any(t.startswith('!') or (':' in t and '-' in t) for t in toks): return True
    if ':' in s and not s.endswith(':'): return True
    if re.search(r'\b[A-Za-z]+=[A-Za-z0-9]', s): return True
    for t in toks:
        if re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', t):
            ups = sum(1 for ch in t[1:] if ch.isupper())
            if ups >= 2 and not re.fullmatch(r'[A-Z]{2,}[a-z]?', t): return True
    if len(toks) > 3 and all(t.isupper() or t.islower() for t in toks) and not any(len(t)>3 for t in toks): return True
    if re.search(r'\.(js|ts|css|json|md|png|svg|html|py|rs|go|java)$', s): return True
    if s.count('.') >= 2 and ' ' not in s: return True
    return False

KEYNAMES = set('shift ctrl alt cmd meta enter escape esc tab backspace delete insert home end pageup pagedown space capslock numlock scrolllock arrowleft arrowright arrowup arrowdown up down left right esc control command win option printscreen pause contextmenu'.split())

def global_codectx(D, ROOT, names):
    out = set()
    for name in names:
        p = os.path.join(ROOT, name)
        if not os.path.exists(p): continue
        src = open(p, encoding='utf-8', errors='surrogateescape').read()
        for it in D[name]:
            before = src[max(0, it['start']-160):it['start']].rstrip()
            after = src[it['end']:it['end']+8].lstrip()
            if re.search(r'(===|!==|==|!=|case)\s*$', before) or after.startswith(('===','!==','==','!=')):
                out.add(it['value'])
    return out

D = json.load(open(os.path.join(BASE, 'strings_all.json')))
done = set(json.load(open(os.path.join(BASE, 'trans.json'))).keys()) if os.path.exists(os.path.join(BASE,'trans.json')) else set()
prev = set(c['v'] for c in json.load(open(os.path.join(BASE, 'final_strings.json'))))
names = [n for n in sorted(D) if not SKIP.search(n)]
locked = global_codectx(D, ROOT, names)
cnt = collections.Counter()
for name in names:
    p = os.path.join(ROOT, name)
    src = open(p, encoding='utf-8', errors='surrogateescape').read()
    if 'scopeName' in src or '"patterns"' in src: continue
    for it in D[name]:
        v = it['value']
        if v in prev or v in done or v in locked: continue
        if v.strip().lower() in KEYNAMES: continue
        before = src[max(0, it['start']-160):it['start']].rstrip()
        after = src[it['end']:it['end']+8].lstrip()
        if re.search(r'(===|!==|==|!=|case)\s*$', before) or after.startswith(('===','!==','==','!=')): continue
        if classify(v) and not extra_reject(v):
            cnt[v] += 1
delta = [{'v': v, 'n': n} for v, n in cnt.most_common()]
print('delta distinct:', len(delta), 'occ:', sum(cnt.values()))
json.dump(delta, open(os.path.join(BASE, 'final_strings2.json'), 'w'), ensure_ascii=False, indent=0)
for d in delta[:40]: print(d['n'], repr(d['v']))
