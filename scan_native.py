import os

import mmap, re, json, random
EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
f=open(EXE,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
lo, hi = 0xbcbea00, 0xbcbea00 + 281233920
run = re.compile(rb'[ -~]{16,220}')
BAD = set('\\{}/<>|@#$%^*~' + chr(96))
cands = []
for mm in run.finditer(m[lo:hi]):
    s = mm.group(); txt = s.decode('ascii')
    if '  ' in txt: continue
    if not re.search(r'[a-z]{3}', txt): continue
    if not re.search(r'[A-Za-z] [A-Za-z]', txt): continue
    if len(txt.split()) < 3: continue
    if any(ch in BAD for ch in txt): continue
    if txt.count(':') > 1: continue
    if re.search(r'\.(rs|js|ts|json|exe|dll)\b', txt): continue
    if re.search(r'\b[a-z]+_[a-z_]+\b', txt): continue
    cands.append((lo+mm.start(), len(s), txt))
seen=set(); uniq=[]
for o,l,txt in cands:
    if txt in seen: continue
    seen.add(txt); uniq.append((o,l,txt))
print('native 候选句子:', len(cands), '去重:', len(uniq))
json.dump([{'off':o,'len':l,'en':t} for o,l,t in uniq], open(r"native_cands.json","w"), ensure_ascii=False, indent=0)
random.seed(3)
for o,l,t in random.sample(uniq, 25): print(l, repr(t))
