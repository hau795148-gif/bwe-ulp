"""thm42.py : machine check of Theorem 42 with cipher positions, 512 random keys, 48,000 hops. Inputs: always a miss while m < M; a miss from a random hop on; random 50 % misses. Arms B and C."""
import numpy as np; from coin72 import Z0
def pos(keys,B):
    k=[np.array([(x>>(16*i))&0xffff for x in keys],np.uint32)[:,None] for i in range(4)]; n=np.arange(B,dtype=np.uint32)[None]; x=np.broadcast_to(n>>16,(len(keys),B)).copy(); y=np.broadcast_to(n&0xffff,x.shape).copy(); r=lambda v,s:((v<<s)|(v>>(16-s)))&0xffff
    for i in range(32): x,y=y^(r(x,1)&r(x,8))^r(x,2)^k[0],x; t=r(k[3],13)^k[1]; k=k[1:]+[(~k[0]&0xffff)^t^r(t,15)^np.uint32(int(Z0[i%62])^3)]
    return x&31
g=np.random.default_rng(42); S=512; N=48000; B=N//32; p=pos([int(v) for v in g.integers(0,2**63,S)],B); from coin72 import simon,drawkey; k=drawkey("t"); assert (pos([k],50)[0]==[(simon(b,k)>>16)&31 for b in range(50)]).all()
c=np.array([(p[:,1:]==j).mean() for j in range(32)]); print(f"positions: {p[:,1:].size} blocks, frequency of each offset {c.min()*32:.3f} to {c.max()*32:.3f} of 1/32")
for J in(False,True):
    for inp in("always","onset","half"):
        m=np.zeros(S,int); E=np.zeros(S,int); n=0; w=-9.; miss=np.zeros(S); run=np.zeros(S,int); best=run.copy(); pf=np.zeros(S,bool); on=g.integers(32,20000,S); hu=g.random((N,S))<.5; since=np.zeros(S,int)
        for b in range(B):
            hit=np.zeros(S,bool)
            for j in range(32):
                t=32*b+j; e=m<1024
                if inp=="onset": e=e&(t>=on)
                if inp=="half": e=e&hu[t]
                q=np.ones(S,bool) if b==0 else p[:,b]==j; f=e&~q; miss+=f; run=(run+1)*f; best=np.maximum(best,run); since+=f&(t<on+3200)
                if b==0: h=e; E+=h; n+=1; m=np.where(h,m+128,np.maximum(m-1,0)); w=max(w,(E-n/128).max())
                else: hit|=e&q
            if b: E+=hit; n+=1; m=np.where(hit,np.where(pf&J,np.maximum(m+128,1024),m+128),np.maximum(m-1,0)); pf=hit; w=max(w,(E-n/128).max())
        assert w<=9 and best.max()<=62; q=(2**27-B)/(2**32-B); bound=(1-q)/q*((32+B)/128+9)
        print(f"arm {'C' if J else 'B'} {inp:6s}: excess {w:.2f} (9), longest run {best.max()} (62), mean misses {miss.mean():.1f} +- {miss.std()/S**.5:.1f} (bound {bound:.1f})"+(f", misses in the first 16 s after the onset {since.max()} (bound {124 if J else 310})" if inp=="onset" else "")); assert miss.mean()<=bound+4*miss.std()/S**.5; assert inp!="onset" or since.max()<=(124 if J else 310)
for h in(1,8,24,48): n=h*720000; B=n/32; q=(2**27-B)/(2**32-B); print(h,"h: bound %.3f %%"%(100*(1-q)/q*((32+B)/128+9)/n))
