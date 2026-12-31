"""Exercise the C++ feedback path with synthetic checks, without touching study inputs."""
import ctypes as ct
import numpy as np
lib=ct.CDLL('./replay.so')
lib.replay.restype=None
for wanted,expected in [(897,4),(1023,4),(1024,13)]:
    # Eight warmup hits reach 1024. Clear probes then lower the margin by one each.
    clears=1024-wanted
    n=32+clears+1
    flags=np.zeros((n,14),np.uint8)
    flags[24:32,:]=1
    coins=np.zeros((n,40),np.uint8)
    coins[-1,:]=127
    pred=np.full((n,9),2,np.uint8)
    pred[:,8]=4
    need=np.zeros(n,np.uint8)
    grid=np.arange(14,dtype=np.uint8)
    energy=np.arange(16,dtype=np.float64)
    energy[14:]=0
    out=np.empty(4)
    args=[need,flags,pred,grid,coins,energy,out]
    lib.replay(n,0,0,3,62,*[ct.c_void_p(x.ctypes.data) for x in args])
    assert abs(out[0]*n-expected)<1e-10 and out[1]==0 and abs(out[3]*n-(n-1))<1e-10
print('Synthetic margin boundary cases checked at 897, 1023, 1024')
