# -*- coding: utf-8 -*-
import json, re, collections
D = json.load(open(r'strings_all.json'))
CJK = re.compile(r'[\u4e00-\u9fff]')
BAN_SUB = ['http://','https://','://','\\\\','${','=>','&&','||','()',';','{','}','[',']','<','>','=','|','&','#','@','^','*','~','`','%']
CSS_TOK = set('flex grid hidden block inline items relative absolute fixed sticky w-full h-full gap px py mx my mt mb ml mr text-sm text-xs text-lg font-bold rounded rounded-md rounded-lg rounded-full overflow border bg-white bg-black bg-transparent hover focus active disabled transition duration ease cursor pointer select-none whitespace truncate sr-only inset top left right bottom z-10 z-20 z-50 min-w-0 max-w-full flex-1 flex-col flex-row justify-between items-center items-start gap-1 gap-2 gap-3 gap-4 space-y-1 space-y-2 grow shrink divide-y ring outline-none leading-none tracking-tight antialiased shadow-sm shadow-md'.split())
ENUM = set('light dark system default primary secondary ghost outline danger warning success info error debug trace warn none auto left right top bottom center start end row column button link text password email number date time file image video audio json css html js ts png jpg jpeg svg gif webp get post put patch head options idle running done failed pending queued open closed merged draft low medium high critical small large tiny huge windows darwin linux mac macos win32 x64 arm64 x86 amd64 true false null undefined yes no ok'.split())
def classify(v):
    s = v.strip()
    if not s or len(s) > 400: return None
    if CJK.search(s): return None
    letters = sum(ch.isalpha() for ch in s)
    if letters < 2: return None
    if letters / max(len(s),1) < 0.45: return None
    for b in BAN_SUB:
        if b in s: return None
    if re.search(r'\s', s):
        toks = s.split()
        low = [t for t in toks if t[:1].islower()]
        if len(low) == len(toks) and (any('-' in t for t in toks) or any(t in CSS_TOK for t in toks)): return None
        if any(t in CSS_TOK for t in toks) and len(toks) <= 4 and not any(t[:1].isupper() for t in toks): return None
        if s[0].islower() and len(toks) == 1: return None
    else:
        if not re.fullmatch(r'[A-Za-z][A-Za-z\']*', s): return None
        if s.lower() in ENUM: return None
        if not s[0].isupper(): return None
        if len(s) < 3: return None
        if re.fullmatch(r'[A-Z]{2,}', s):
            if len(s) > 6: return None
    return s
cand = collections.Counter()
per_file = collections.Counter()
for f, items in D.items():
    for it in items:
        c = classify(it['value'])
        if c: cand[c] += 1; per_file[f] += 1
print('candidate occurrences:', sum(cand.values()), 'distinct:', len(cand))
open(r'candidates.txt','w',encoding='utf-8').write('\n'.join(c for c,_ in cand.most_common()))
for f,c in per_file.most_common(25): print(c, f)
print('--- longest samples ---')
for v,_ in sorted(cand.items(), key=lambda x:-len(x[0]))[:15]: print(repr(v))
print('--- common samples ---')
for v,c in cand.most_common(60): print(c, repr(v))
