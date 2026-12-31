"""thm43.py : machine check of Theorem 43 (policy) with cipher coins, 512 random keys, 48,000 hops, reacting inputs. The same inputs against the block rule of block_probe_policy as contrast."""
import numpy as np,sys; from coin71 import Z0,simon,drawkey
def ciph(keys,n):
    k=[np.array([(x>>(16*i))&0xffff for x in keys],np.uint32)[:,None] for i in range(4)]; n=np.asarray(n,dtype=np.uint32)[None]; x=np.broadcast_to(n>>16,(len(keys),n.size)).copy(); y=np.broadcast_to(n&0xffff,x.shape).copy(); r=lambda v,s:((v<<s)|(v>>(16-s)))&0xffff
    for i in range(32): x,y=y^(r(x,1)&r(x,8))^r(x,2)^k[0],x; t=r(k[3],13)^k[1]; k=k[1:]+[(~k[0]&0xffff)^t^r(t,15)^np.uint32(int(Z0[i%62])^3)]
    return x
g=np.random.default_rng(43); S=512; N=48000; K=[int(v) for v in g.integers(0,2**63,S)]; kt=drawkey("t"); assert (ciph([kt],range(1,99))[0]==[simon(n,kt)>>16 for n in range(1,99)]).all()
C=(ciph(K,range(1,N+1))&127)<3; P=ciph(K,range(N//32))&31; q=(3*2**25-N)/(2**32-N); print(f"coin rate {C.mean():.5f} (3/128 = {3/128:.5f})")
def sim(rule,inp):
    m=np.zeros(S,int); E=np.zeros(S,int); n=np.zeros(S,int); gap=np.zeros(S,int); pf=np.zeros(S,bool); prev=pf.copy(); miss=np.zeros(S); run=np.zeros(S,int); best=run.copy(); w=-9.; h=pf.copy(); on=np.random.default_rng(1).integers(32,20000,S); u=np.random.default_rng(2).random((N,S)); since=np.zeros(S,int); ps=np.zeros(S,int); cl=np.zeros(S,int)
    for t in range(N):
        b0=t<32; e=m<1024; a=gap  # a = non-probe hops since the last probe; the input knows it
        if inp=="onset": e=e&(t>=on)
        if inp=="half": e=e&(u[t]<.5)
        if inp=="dodge": e=e&(a<62)                       # never at the forced probe
        if inp=="after": e=e&(ps==t>>5) if rule=="block" else e&(a<31)  # only when this block has had its probe; or only shortly after a probe
        if inp=="low": e=e&(m<512)                         # reacts to the margin
        pr=np.ones(S,bool) if b0 else (C[:,t]|(gap>=62) if rule=="floor" else P[:,t>>5]==t&31)
        f=e&~pr; miss+=f; run=(run+1)*f; best=np.maximum(best,run); hit=e&pr; ps=np.where(pr,t>>5,ps); gap=(gap+1)*~pr
        cl=np.where(hit,cl+1,cl); since+=f&(t<on+3200)
        if rule=="floor" or b0: E+=hit; n+=pr; m=np.where(pr,np.where(hit,np.where(pf&(not b0),np.maximum(m+128,1024),m+128),np.maximum(m-1,0)),m); pf=np.where(pr,hit,pf)
        else:
            h=h|hit
            if t&31==31: E+=h; n+=1; m=np.where(h,np.where(prev,np.maximum(m+128,1024),m+128),np.maximum(m-1,0)); prev=h; h=np.zeros(S,bool)
        w=max(w,(E-n/128).max())
    return miss,E,n,w,best.max(),since.max()
rule,inp=sys.argv[1:]; miss,E,n,w,best,since=sim(rule,inp); bd=(1-q)/q*(n.mean()/128+9)
print(f"{rule:5s} {inp:6s}: excess {w:.2f} (9), longest run {best} (62), probe rate {n.mean()/N:.4f}, misses {miss.mean():.1f} +- {miss.std()/S**.5:.1f} = {100*miss.mean()/N:.2f} %"+(f", bound {bd:.1f}" if rule=="floor" else "")+(f", first 16 s after the onset {since} (186)" if inp=="onset" else ""))
if rule=="floor": assert w<=9 and best<=62 and miss.mean()<=bd+4*miss.std()/S**.5 and (inp!="onset" or since<=186)
