
import mmap, struct, json, os, re
import pefile, brotli
EXE=os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)
f=open(EXE,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
pe=pefile.PE(EXE, fast_load=True); base=pe.OPTIONAL_HEADER.ImageBase
secs=[(s.Name.rstrip(b'\x00').decode(), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+max(vs,rs): return ro+(rva-va)
    return None
def q(off): return struct.unpack_from('<Q', m, off)[0]
TAB=0xcc197e0
entries=[]
off=TAB
while True:
    kp,kl,dp,dl = q(off),q(off+8),q(off+16),q(off+24)
    if not (base < kp < base+0x20000000 and base < dp < base+0x20000000 and 0<kl<400 and 0<dl<10_000_000): break
    ko=rva2off(kp-base); do=rva2off(dp-base)
    key=m[ko:ko+kl].decode('utf8')
    entries.append((off,key,dp,dl,do))
    off+=32
print("entries:", len(entries))
info=[]
tot=0
for off,key,dp,dl,do in entries:
    raw=m[do:do+dl]
    try:
        out=brotli.decompress(raw); comp=True
    except Exception:
        out=raw; comp=False
    tot+=len(out)
    name=key.lstrip('/').replace('/','__')
    p=os.path.join(OUT,name)
    open(p,'wb').write(out)
    info.append({"key":key,"table_off":off,"data_ptr":dp,"comp_len":dl,"comp":comp,"raw_len":len(out),"file":name})
print("total decompressed: %.1f MB" % (tot/1048576))
json.dump(info, open(r"manifest.json","w"), indent=1)
# category stats
import collections
ext=collections.Counter(os.path.splitext(i['key'])[1] for i in info)
print(ext.most_common(20))
print("non-compressed:", sum(1 for i in info if not i['comp']))
big=sorted(info,key=lambda x:-x['raw_len'])[:10]
for b in big: print(b['raw_len'], b['key'])
