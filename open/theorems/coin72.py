"""coin72.py : reference of rule 28, arm C (JUMP=True) or B. Block positions from Simon32/64 of the block number."""
from coin71 import *
JUMP=True
class Loop:
    def __init__(s): s.i=-1; s.m=0; s.sn=s.hs=s.ph=0; s.c={}
    def hop(s):
        """start of a hop; must come before the choice of K"""
        s.i+=1
        if s.i&31==0:
            if s.sn: s.m=(max(s.m+128,1024) if s.ph and JUMP else s.m+128) if s.hs else max(s.m-1,0)
            s.ph=s.sn&s.hs; s.sn=s.hs=0
    def coin(s,k):
        b=s.i>>5
        if b==0: return True
        if (b,k) not in s.c: s.c[b,k]=(simon(b,k)>>16)&31
        return s.c[b,k]==(s.i&31) or (s.i&31==31 and not s.sn)
    def flag(s,f):
        """result of a finished probe"""
        if s.i>>5==0: s.m=s.m+128 if f else max(s.m-1,0)
        else: s.sn=1; s.hs|=int(f)
def closed72(cs,EIs,flags,keys,L,pick,GRI,top):
    R=[]
    for t in range(len(cs)):
        L.hop(); p=L.coin(keys[t]); j=pick(cs[t],EIs[t],L.m); R.append((top if p else int(GRI[j]),int(p),int(GRI[j]),L.m))
        if p: L.flag(j<13 and flags(t,j))
    return np.array(R)
def forcekeys(h):
    """two keys for a slot switch at hop h//2+1 in block 1: old position not reached yet, new position already passed, so only the forced probe is left"""
    t=h//2+1; assert t>>5==1; o=t&31; return [next(k for i in range(9999) for k in [drawkey("f",i,q)] if (((simon(1,k)>>16)&31)>=o)==(q==0)) for q in range(2)]
