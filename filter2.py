# -*- coding: utf-8 -*-
import json, re, collections, os, random
cand = json.load(open(r'cand.json'))
CJK = re.compile(r'[\u4e00-\u9fff]')
def extra_reject(s):
    if '(' in s or ')' in s or ',' in s and re.search(r'\d(px|rem|em|vh|vw|%)', s): return True
    if '_' in s: return True
    if re.match(r'^[.!]?[a-z0-9!:\-\[\]/\.]+$', s) and re.search(r'[-:]', s): return True
    toks = s.split()
    if any(t.startswith('!') or (':' in t and '-' in t) for t in toks): return True
    if ':' in s and not s.endswith(':'): return True
    if re.search(r'\b[A-Za-z]+=[A-Za-z0-9]', s): return True
    # camelCase / PascalCase suspiciously long identifiers
    for t in toks:
        if re.fullmatch(r'[A-Za-z][A-Za-z0-9]*', t):
            ups = sum(1 for ch in t[1:] if ch.isupper())
            if ups >= 2 and not re.fullmatch(r'[A-Z]{2,}[a-z]?', t): return True
    # all-caps keyword lists
    if len(toks) > 3 and all(t.isupper() or t.islower() for t in toks) and not any(len(t)>3 for t in toks): return True
    if re.search(r'\.(js|ts|css|json|md|png|svg|html|py|rs|go|java)$', s): return True
    if s.count('.') >= 2 and ' ' not in s: return True
    return False
keep = [c for c in cand if not extra_reject(c['v'])]
print('kept distinct:', len(keep), 'occurrences:', sum(c['n'] for c in keep))
json.dump(keep, open(r'final_strings.json','w'), ensure_ascii=False, indent=0)
random.seed(7)
print('--- random 60 after filter ---')
for c in random.sample(keep, 60): print(repr(c['v']))
