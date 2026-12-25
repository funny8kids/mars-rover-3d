import sys, os, numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset
path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
j,bin_,objs=load_asset(path)
planes=defaultdict(lambda: dict(n=0, area=0.0, objs=defaultdict(lambda:[0,0.0]), mn=np.array([1e9]*3), mx=np.array([-1e9]*3)))
for o in objs:
    for ti in range(len(o['tris'])):
        vs=o['tris'][ti]; n=o['normals'][ti]
        a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
        d=float(n@vs[0])
        key=(round(float(n[0]),2), round(float(n[1]),2), round(float(n[2]),2), round(d,3))
        p=planes[key]
        p['n']+=1; p['area']+=a; p['objs'][o['name']][0]+=1; p['objs'][o['name']][1]+=a
        p['mn']=np.minimum(p['mn'],vs.min(0)); p['mx']=np.maximum(p['mx'],vs.max(0))
items=sorted(planes.items(), key=lambda kv:-kv[1]['area'])
print('planes',len(items))
minarea=float(sys.argv[2]) if len(sys.argv)>2 else 50.0
for k,p in items:
    if p['area']<minarea: break
    mn,mx=p['mn'],p['mx']
    print(f"n={k[0]:5.2f},{k[1]:5.2f},{k[2]:5.2f} d={k[3]:9.3f} area={p['area']:9.2f} nf={p['n']:5d} bbox=[{mn[0]:7.2f},{mn[1]:6.2f},{mn[2]:7.2f}]..[{mx[0]:7.2f},{mx[1]:6.2f},{mx[2]:7.2f}]  " +
          ' '.join(f"{nm}:{v[1]:.1f}" for nm,v in sorted(p['objs'].items())))
