import numpy as np

MAG = 0xE5
sg=lambda v,n:v-(1<<n) if v>>(n-1) else v
class Img:
    def __init__(s,W):
        W=[int(x) for x in W]; assert W[0]>>56==MAG; s.EI13=W[0]>>20&8191; s.zs=W[0]>>16&15; s.z0=sg(W[0]&65535,16); e=[(W[1+i//2]>>(28*(i&1)))&(2**28-1) for i in range(43)]; ix=list(range(14))*2+list(range(14,43))
        s.c=np.array([sg(e[i]&65535,16) for i in ix]); s.m=np.array([e[i]>>16&255 for i in ix]); s.t=np.array([e[i]>>24 for i in ix]); U=[sum(W[23+4*j+k]<<(64*k) for k in range(4)) for j in range(24)]; V=[W[119+2*i]|W[120+2*i]<<64 for i in range(13)][::-1]
        s.W1=np.array([[sg(u>>(4*f)&15,4) for u in U] for f in range(57)]); s.B1=np.array([sg(u>>228&65535,16) for u in U]); s.sh=np.array([u>>244&15 for u in U]); s.W2=np.array([[sg(v>>(4*j)&15,4) for v in V] for j in range(24)]); s.B2=np.array([sg(v>>96&65535,16) for v in V]); s.EI=np.array([v>>112&8191 for v in V]+[s.EI13]); s.T=np.array([W[145+i//4]>>(16*(i&3))&8191 for i in range(64)])
    def z(s,x): return np.matmul(np.minimum(np.maximum(np.matmul(x, s.W1)+s.B1,0)>>s.sh,255), s.W2)+s.B2
    def K(s,x):
        z=s.z(x); assert abs(z).max()<2**23; c=s.T[np.clip((z-s.z0)>>s.zs,0,63)]; c=np.maximum.accumulate(c[:,::-1],1)[:,::-1]; return np.argmin(np.hstack([c,np.zeros((len(c),1),int)])+s.EI,1)
