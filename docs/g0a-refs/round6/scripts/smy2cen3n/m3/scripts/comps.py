import sys, os, numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset

path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
j,bin_,objs=load_asset(path)
def comps_of(o, eps=1e-4):
    tris=o['tris']
    pts=tris.reshape(-1,3)
    key=np.round(pts/eps).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    vid=inv.reshape(-1,3)
    nv=int(vid.max())+1
    par=list(range(nv))
    def find(a):
        while par[a]!=a:
            par[a]=par[par[a]]; a=par[a]
        return a
    for a,b,c in vid:
        ra,rb,rc=find(int(a)),find(int(b)),find(int(c))
        if ra!=rb: par[ra]=rb
        ra=find(int(a)); rc=find(int(c))
        if ra!=rc: par[ra]=rc
    roots=np.array([find(int(v)) for v in vid[:,0]])
    order=np.argsort(roots, kind='stable')
    comps=[]
    for r in np.unique(roots):
        ti=np.where(roots==r)[0]
        t=tris[ti]
        p=t.reshape(-1,3)
        mn=p.min(0); mx=p.max(0)
        cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        area=0.5*np.linalg.norm(cr,axis=1).sum()
        comps.append(dict(tris=len(ti), area=float(area), mn=mn, mx=mx, ti=ti))
    comps.sort(key=lambda c:-c['area'])
    return comps
if __name__=='__main__':
    want=sys.argv[2:] if len(sys.argv)>2 else None
    for o in objs:
        if want and o['name'] not in want: continue
        cs=comps_of(o)
        print(f"### {o['name']}: tris={len(o['tris'])} comps={len(cs)} area={sum(c['area'] for c in cs):.1f}")
        for i,c in enumerate(cs[:14]):
            mn,mx=c['mn'],c['mx']; sz=mx-mn
            print(f"  c{i:2d} tris={c['tris']:5d} area={c['area']:9.2f} bbox=[{mn[0]:7.2f},{mn[1]:6.2f},{mn[2]:6.2f}]..[{mx[0]:7.2f},{mx[1]:6.2f},{mx[2]:6.2f}] size=[{sz[0]:6.2f},{sz[1]:5.2f},{sz[2]:6.2f}]")
        if len(cs)>14:
            print(f"  ... rest {len(cs)-14} comps, rest area {sum(c['area'] for c in cs[14:]):.2f}")
