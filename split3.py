
# -*- coding: utf-8 -*-
import json, os
TR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tr")
lines = [json.loads(l) for l in open(os.path.join(TR,'src_3.jsonl'), encoding='utf-8') if l.strip()]
half = len(lines)//2
for tag, part in (('3a', lines[:half]), ('3b', lines[half:])):
    p = os.path.join(TR, 'src_%s.jsonl' % tag)
    with open(p,'w',encoding='utf-8',newline='\n') as fh:
        for o in part: fh.write(json.dumps(o, ensure_ascii=False)+'\n')
    print(p, len(part), part[0]['i'], part[-1]['i'])
os.remove(os.path.join(TR,'src_3.jsonl'))
print('removed src_3.jsonl')
