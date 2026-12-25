
# -*- coding: utf-8 -*-
"""合并所有译者的输出为 trans.json（en -> zh），并做覆盖校验"""
import json, os, glob
BASE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(BASE, 'tr')
trans = {}
problems = []
missing = []
srcs = sorted(glob.glob(os.path.join(TR, 'src_*.jsonl')))
for src in srcs:
    tag = os.path.basename(src)[4:-6]
    srcmap = {}
    for line in open(src, encoding='utf-8'):
        line = line.strip()
        if not line: continue
        o = json.loads(line)
        srcmap[o['i']] = o['en']
    outs = [os.path.join(TR, 'zh_%s.jsonl' % tag)] + sorted(glob.glob(os.path.join(TR, 'zh_%s_*.jsonl' % tag)))
    got = {}
    for p in outs:
        if not os.path.exists(p): continue
        for ln, line in enumerate(open(p, encoding='utf-8'), 1):
            line = line.strip()
            if not line: continue
            try: o = json.loads(line)
            except Exception as e:
                problems.append((os.path.basename(p), ln, 'parse', str(e)[:50])); continue
            if 'i' not in o or 'zh' not in o:
                problems.append((os.path.basename(p), ln, 'shape', line[:50])); continue
            got[o['i']] = o['zh']
    miss = [i for i in srcmap if i not in got]
    if miss: missing.append((tag, len(srcmap), len(got), miss[:6]))
    for i, en in srcmap.items():
        if i in got: trans[en] = got[i]
dp = os.path.join(BASE, 'trans_delta.json')
if os.path.exists(dp):
    extra = json.load(open(dp, encoding='utf-8')); trans.update(extra); print('delta:', len(extra))
print('merged:', len(trans), 'problems:', len(problems), problems[:4])
print('missing/incomplete slices:', missing if missing else 'none')
json.dump(trans, open(os.path.join(BASE,'trans.json'),'w'), ensure_ascii=False, indent=0)
