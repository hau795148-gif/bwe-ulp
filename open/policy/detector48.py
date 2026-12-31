import json
from pathlib import Path
import numpy as np

constants = json.loads((Path(__file__).resolve().parents[2] / "weights_and_fits/policy").joinpath("detector_constants.json").read_text())
LO, HI, ST = (np.asarray(constants[key], dtype=np.int64) for key in ("LO", "HI", "ST"))
SH = {int(key): value for key, value in constants["SH"].items()}
TH = constants["TH"]
LUT = np.asarray(constants["LUT"], dtype=np.int64)
C0, GUARD = constants["C0"], constants["GUARD"]

def theta(l):
    """8-bit thresholds. E >= 2^46/3*10^((r-65+TH)/10)  ->  16*log2(E) >= t + 16*r/3.0103"""
    dB=16/(10*np.log10(2)); q=np.array(TH[l],float)-GUARD
    for b in SH: d=TH[l][b]-TH[l][b-2]; assert d>3; q[b]+=10*np.log10(1-10**(-d/10))   # if the shared bin alone matters, band b-2 flags (d dB lower threshold)
    t=16*(46-np.log2(3))+dB*(q-65); return np.clip(np.floor((t-C0)/2),0,255).astype(int)
def sq(v):
    """upper bound of v^2: 7-bit mantissa rounded up"""
    v=np.abs(v).astype(np.int64); n=np.frexp(v.astype(float))[1]-1; s=np.maximum(n-6,0); m=(v>>s)+(n>6); return (m*m)<<(2*s)
def elog(E):
    n=np.where(E>0,np.frexp(np.maximum(E,1).astype(float))[1]-1,0); n=np.where((np.maximum(E,1)>>n)==0,n-1,n); f=np.where(n>=6,E>>np.maximum(n-6,0),E<<np.maximum(6-n,0))&63; return 16*n+LUT[f]
def level(rq): return (int(rq)*213)>>8
def bands(re,im,k):
    P=sq(re)+sq(im); P[:,:k+1]=0; c=np.hstack([np.zeros((len(P),1),np.int64),np.cumsum(P,1)]); assert c.max()<2**62; return c[:,HI+1]-c[:,ST]
def flag(re,im,k,th,rq): E=bands(re,im,k); return ((E>0)&(elog(E)+1>=C0+2*th+level(rq))).any(1)
