import importlib,json,numpy as np,sys
m=importlib.import_module(sys.argv[1])
n=len(m.HI); width=int(m.HI[-1])+1
rng=np.random.default_rng(503)
re,im=rng.integers(-(1<<23),1<<23,size=(2,32,width))
rq=(-100,-50,0)
answer={name:[m.theta(name).tolist(),*[m.flag(re,im,width//2,m.theta(name),r).astype(int).tolist() for r in rq]] for name in sorted(m.TH)}
print(json.dumps(answer,sort_keys=True))
