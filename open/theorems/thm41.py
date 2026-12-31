"""thm41.py : machine check of Theorem 41. Simon32/64 coins with random keys, a worst-case adversary for the input (always a miss while m < M), many keys. Also the per-job form of the old chip."""
import numpy as np
from coin71 import Z0
def coins(keys,N):
    k=[np.array([(x>>(16*i))&0xffff for x in keys],np.uint32)[:,None] for i in range(4)]; n=np.arange(1,N+1,dtype=np.uint32)[None]; x,y=n>>16,n&0xffff
    x=np.broadcast_to(x,(len(keys),N)).copy(); y=np.broadcast_to(y,x.shape).copy(); r=lambda v,s:((v<<s)|(v>>(16-s)))&0xffff
    for i in range(32): x,y=y^(r(x,1)&r(x,8))^r(x,2)^k[0],x; t=r(k[3],13)^k[1]; k=k[1:]+[(~k[0]&0xffff)^t^r(t,15)^np.uint32(int(Z0[i%62])^3)]
    return (x&31)==0
g=np.random.default_rng(41); N=48000; tot=[]; W=32; M=8
for b in range(8):
    c=coins([int(v) for v in g.integers(0,2**63,64)],N); c[:,:W]=True; m=np.zeros(64); E=np.zeros(64); n=np.zeros(64); miss=np.zeros(64); w=-9
    for t in range(N):
        e=m<M; p=c[:,t]; miss+=e&~p; E+=e&p; n+=p; w=max(w,(E-n/128).max()); m=np.where(p,np.where(e,m+1,np.maximum(m-1/128,0)),m)
    assert w<=9; tot+=list(miss)
tot=np.array(tot); pm=(2**27-N)/(2**32-N); B=(1-pm)/pm*((W+N/32)/128+M+1)
print(f"512 keys, {N} hops, adversary: probe excess <= 9 in all; mean misses outside probes {tot.mean():.1f} +- {tot.std()/len(tot)**.5:.1f}, bound {B:.1f}; mean rate {tot.mean()/N*100:.2f} %")
al=1/128; st=31*(W*al+9); print("old chip, one job of T s: bound below 2 % only for T >",round(st/(.02-31/32*al)*.005,1),"s; new chip: start-up term",round(st*.005,2),"s of misses once per reset")
for h in(1,8,24,48): n=h*720000; p=(2**27-n)/(2**32-n); print(h,"h: bound %.3f %%"%(100*(1-p)/p*((W+n/32)/128+9)/n))
