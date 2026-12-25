
import mmap, struct, sys, re, json, os
import pefile, brotli

EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
f = open(EXE, 'rb')
m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
pe = pefile.PE(EXE, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode(), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
print("ImageBase", hex(base))
for s in secs: print(" ", s)

def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va + max(vs,rs):
            return ro + (rva - va)
    return None

data = m
L = len(data)
# 1) find ascii key strings in rdata
rdata = [s for s in secs if s[0]=='.rdata'][0]
n,va,vs,ro,rs = rdata
blob_start = ro
hay = data[ro:ro+rs]

key_re = re.compile(rb'/?(?:assets/[\w.\-/]+\.(?:js|css|html|svg|png|woff2?|json|ico))')
found = {}
for mm in key_re.finditer(hay):
    key = mm.group().decode('ascii')
    found.setdefault(key, []).append(ro + mm.start())
print("distinct asset keys found:", len(found))
print("sample:", list(found.items())[:5])
total_key_occ = sum(len(v) for v in found.values())
print("total key occurrences:", total_key_occ)
json.dump({k: v for k,v in found.items()}, open(r"_keys_raw.json","w"), indent=1)
