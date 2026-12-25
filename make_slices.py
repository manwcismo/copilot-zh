# -*- coding: utf-8 -*-
import json, os
fs = json.load(open(r'final_strings.json'))
work = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tr")
os.makedirs(work, exist_ok=True)
N = 8
items = [{'i': idx+1, 'en': c['v'], 'n': c['n']} for idx, c in enumerate(fs)]
size = (len(items) + N - 1)//N
for k in range(N):
    part = items[k*size:(k+1)*size]
    if not part: continue
    p = os.path.join(work, 'src_%d.jsonl' % (k+1))
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        for it in part:
            fh.write(json.dumps({'i': it['i'], 'en': it['en']}, ensure_ascii=False) + '\n')
    print(p, len(part))
print('total', len(items))
