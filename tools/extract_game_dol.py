import sys
s=open(sys.argv[1],'rb').read();assert s[0]==0x11
n=int.from_bytes(s[1:4],'little');p=4
if n==0:n=int.from_bytes(s[4:8],'little');p=8
o=bytearray()
while len(o)<n:
    f=s[p];p+=1
    for b in range(7,-1,-1):
        if len(o)>=n:break
        if not f>>b&1:o.append(s[p]);p+=1;continue
        h=s[p]>>4
        if h==0: l=((s[p]&15)<<4|s[p+1]>>4)+0x11;dd=((s[p+1]&15)<<8|s[p+2])+1;p+=3
        elif h==1: l=((s[p]&15)<<12|s[p+1]<<4|s[p+2]>>4)+0x111;dd=((s[p+2]&15)<<8|s[p+3])+1;p+=4
        else: l=h+1;dd=((s[p]&15)<<8|s[p+1])+1;p+=2
        assert dd<=len(o)
        for _ in range(l):o.append(o[-dd])
assert len(o)==n
open(sys.argv[2],'wb').write(o);print('out',n,'consumed',p,'of',len(s))
