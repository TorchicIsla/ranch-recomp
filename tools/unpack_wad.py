"""Unpack a WAD. The console key table is read from a local Dolphin source file; nothing is embedded here."""
import sys,struct,hashlib,re,os
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
wad,iosc,out=sys.argv[1:4]
d=open(wad,'rb').read();os.makedirs(out,exist_ok=True)
def dec(k,iv,b):
    c=Cipher(algorithms.AES(k),modes.CBC(iv)).decryptor();return c.update(b)+c.finalize()
hs,_,_,cs,_,tks,tms,ds,fs=struct.unpack('>IHHIIIIII',d[:32]);a=lambda x:(x+63)&~63
o=a(hs)+a(cs);tik=d[o:o+tks];o+=a(tks);tmd=d[o:o+tms];o+=a(tms)
src=open(iosc).read();n=struct.unpack('>H',tmd[0x1de:0x1e0])[0]
runs=[bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]{2})\b',m)) for m in re.findall(r'\{\{?((?:\s*0x[0-9a-fA-F]{2}\s*,?){16})\s*\}',src)]
print('16-byte candidates in source:',len(runs))
cid,ix,t,sz=struct.unpack('>IHHQ',tmd[0x1e4:0x1f4]);first=d[o:o+((sz+15)&~15)]
for k in runs:
    tk=dec(k,tik[0x1dc:0x1e4]+bytes(8),tik[0x1bf:0x1cf])
    if hashlib.sha1(dec(tk,bytes(16),first)[:sz]).digest()==tmd[0x1f4:0x208]: break
else: sys.exit('no key produced a content 0 hash match')
bad=0
for i in range(n):
    e=0x1e4+36*i;cid,ix,t,sz=struct.unpack('>IHHQ',tmd[e:e+16]);p=dec(tk,struct.pack('>H',ix)+bytes(14),d[o:o+((sz+15)&~15)])[:sz]
    ok=hashlib.sha1(p).digest()==tmd[e+16:e+36];bad+=not ok
    open(f'{out}/{ix:08x}.app','wb').write(p);print(ix,sz,'OK' if ok else 'HASH MISMATCH',p[:16].hex(),p[:8]);o+=a(sz)
open(out+'/tmd.bin','wb').write(tmd);open(out+'/footer.bin','wb').write(d[a(o):])
print('bad',bad)
