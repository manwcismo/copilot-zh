
import mmap, struct, json, re, os
import pefile, brotli

EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
f = open(EXE,'rb'); m = mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
pe = pefile.PE(EXE, fast_load=True); base = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode(), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def off2rva(off):
    for n,va,vs,ro,rs in secs:
        if ro <= off < ro+rs: return va + (off-ro)
    return None
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+max(vs,rs): return ro + (rva-va)
    return None

raw = json.load(open(r"_keys_raw.json"))
keyoff = {k: v[0] for k,v in raw.items()}
keyrva = {k: off2rva(o) for k,o in keyoff.items()}
rva2key = {v:k for k,v in keyrva.items()}
print("keys with rva:", len(rva2key), "sample", hex(list(rva2rva:=list(rva2key))[0]) if rva2key else None)

# scan .rdata and .data for 8-byte absolute pointers to key strings
hits = []  # (pos_off, key)
for n,va,vs,ro,rs in secs:
    if n not in ('.rdata','.data'): continue
    start = ro; end = ro+rs
    # iterate 8-byte aligned and unaligned? Rust statics are 8-aligned within section
    blob = m[start:end]
    for i in range(0, len(blob)-8, 8):
        v = struct.unpack_from('<Q', blob, i)[0]
        if v >> 32 == base >> 32:
            k = rva2key.get(v - base)
            if k is not None:
                hits.append((start+i, k))
print("pointer hits:", len(hits))
hits.sort()
for h in hits[:5]: print(h)
# cluster
offs = [h[0] for h in hits]
print("first off", offs[0], "last off", offs[-1], "span", offs[-1]-offs[0])
json.dump([[o,k] for o,k in hits], open(r"_ptr_hits.json","w"), indent=1)
