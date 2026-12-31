"""coin71.py : reference of the keyed coin and of the margin that lives from reset to reset. Simon32/64 (NSA 2013), checked with its published test vector."""
import numpy as np
Z0="11111010001001010110000111001101111101000100101011000011100110"; M=0xffff
def rol(v,n): return ((v<<n)|(v>>(16-n)))&M
def simon(pt,key):
    k=[(key>>(16*i))&M for i in range(4)]; x,y=pt>>16,pt&M
    for i in range(32):
        x,y=y^(rol(x,1)&rol(x,8))^rol(x,2)^k[0],x; t=rol(k[3],13)^k[1]; k=k[1:]+[(~k[0]&M)^t^rol(t,15)^int(Z0[i%62])^3]
    return x<<16|y
assert simon(0x65656877,0x1918111009080100)==0xc69be9bb
KW=[26+4*u for u in range(13,21)]
def key(w): return sum((int(w[i])>>56)<<(8*n) for n,i in enumerate(KW))
def setkey(w,k):
    w=w.copy()
    for n,i in enumerate(KW): w[i]=np.uint64((int(w[i])&((1<<56)-1))|((k>>(8*n))&255)<<56)
    return w
def drawkey(*a): import hashlib; return int.from_bytes(hashlib.sha256(repr(a).encode()).digest()[:8],"little")   # tests only. A product draws it from a random source at each load.
class Loop:
    def __init__(s): s.n=0; s.m=0
    def coin(s,k): s.n+=1; return s.n<=32 or (simon(s.n&0xffffffff,k)>>16)&31==0
def closed71(cs,EIs,flags,keys,L,pick,GRI,top):
    """one job: cs, EIs, keys per hop. L keeps counter and margin between jobs."""
    R=[]
    for t in range(len(cs)):
        p=L.coin(keys[t]); j=pick(cs[t],EIs[t],L.m); R.append((top if p else int(GRI[j]),int(p),int(GRI[j]),L.m))
        if p: L.m=L.m+128 if (j<13 and flags(t,j)) else max(L.m-1,0)
    return np.array(R)
