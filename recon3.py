import os

import mmap, struct, json
import pefile, brotli
EXE = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "GitHub Copilot", "github.exe")
f=open(EXE,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
pe=pefile.PE(EXE, fast_load=True); base=pe.OPTIONAL_HEADER.ImageBase
secs=[(s.Name.rstrip(b'\x00').decode(), s.VirtualAddress, s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def rva2off(rva):
    for n,va,vs,ro,rs in secs:
        if va <= rva < va+max(vs,rs): return ro+(rva-va)
    return None
def q(off): return struct.unpack_from('<Q', m, off)[0]

for off in (214013920, 214013952, 214014080, 214020000):
    kp,kl,dp,dl = q(off), q(off+8), q(off+16), q(off+24)
    ko = rva2off(kp-base); do = rva2off(dp-base) if dp>base>>1 else None
    key = m[ko:ko+kl].decode('utf8','replace') if ko else '?'
    print(hex(off), 'keylen',kl,'key',key,'| datap',hex(dp),'datalen',dl,'dataoff',do)
    if do:
        raw = m[do:do+dl]
        ok=False
        for dec in ('brotli',):
            try:
                out = brotli.decompress(raw); ok=True
                print('   brotli ok, decompressed', len(out), 'head:', out[:120])
            except Exception as e:
                print('   brotli fail', e)
        if not ok: print('   head bytes', raw[:32].hex())
