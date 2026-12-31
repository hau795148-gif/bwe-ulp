import json
from pathlib import Path
import numpy as np
from detector48 import sq, elog, level, C0, GUARD

constants = json.loads((Path(__file__).resolve().parents[2] / "weights_and_fits/policy").joinpath("detector16_constants.json").read_text())
LO, HI = (np.asarray(constants[key], dtype=np.int64) for key in ("LO", "HI"))
CAL, TH = constants["CAL"], constants["TH"]

def theta(l): t=16*(46-np.log2(2*CAL))+16/(10*np.log10(2))*(np.array(TH[l])-GUARD-65); q=np.floor((t-C0)/2); assert q.min()>=0; return np.clip(q,0,255).astype(int)
def bands(re,im,k):
    P=sq(re)+sq(im); P[:,:k+1]=0; c=np.hstack([np.zeros((len(P),1),np.int64),np.cumsum(P,1)]); return c[:,HI+1]-c[:,LO]
def flag(re,im,k,th,rq): E=bands(re,im,k); return ((E>0)&(elog(E)+1>=C0+2*th+level(rq))).any(1)
