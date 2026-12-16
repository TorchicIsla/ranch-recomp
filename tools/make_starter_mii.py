"""Write a Wii Mii database (RFL_DB.dat) holding one original starter Mii."""
import struct,sys,os
def bits(*f):
    v=n=0
    for val,w in f: assert 0<=val<1<<w; v=v<<w|val; n+=w
    assert n in(16,32); return struct.pack('>H' if n==16 else '>I',v)
nm=lambda s:s.encode('utf-16-be').ljust(20,b'\0')
m=bits((0,1),(0,1),(0,4),(0,5),(5,4),(1,1))+nm('Rancher')+bytes([64,64])
m+=bytes.fromhex('8a12c3b4')+bytes.fromhex('5c21a0b7')
m+=bits((0,3),(0,3),(0,4),(0,3),(0,1),(0,1),(0,1))
m+=bits((33,7),(1,3),(0,1),(0,5))
m+=bits((6,5),(0,1),(6,4),(0,6),(1,3),(4,4),(10,5),(2,4))
m+=bits((2,6),(0,2),(4,3),(12,5),(0,3),(0,1),(4,3),(2,4),(0,5))
m+=bits((1,4),(4,4),(9,5),(0,3))+bits((23,5),(0,2),(4,4),(13,5))
m+=bits((0,4),(0,3),(0,1),(4,3),(10,5))+bits((0,2),(0,2),(0,3),(4,4),(10,5))
m+=bits((0,1),(4,4),(20,5),(2,5),(0,1))+nm('')
assert len(m)==0x4a
d=bytearray(0xBE6C0);d[0:4]=b'RNOD';d[4:4+0x4a]=m;d[0x1cec]=0x80
d[0x1d00:0x1d04]=b'RNHD';d[0x1d04:0x1d08]=bytes.fromhex('7fff7fff')
c=0
for b in d[:0x1f1de]:
    c^=b<<8
    for _ in range(8): c=(c<<1^0x1021 if c&0x8000 else c<<1)&0xffff
d[0x1f1de:0x1f1e0]=struct.pack('>H',c)
os.makedirs(os.path.dirname(sys.argv[1]),exist_ok=True);open(sys.argv[1],'wb').write(d)
