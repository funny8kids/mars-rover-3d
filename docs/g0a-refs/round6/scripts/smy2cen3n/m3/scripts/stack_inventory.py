import sys, os, numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset
path=sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_tower.glb'
j,bin_,objs=load_asset(path)
size=146.0; q=max(1e-3,size*0.0005); tol=max(0.0008,size*0.0008)
planes=defaultdict(lambda: dict(nf=0, area=0.0, objs=defaultdict(lambda:[0,0.0]), mn=np.array([1e9]*3), mx=np.array([-1e9]*3)))
for o in objs:
    for ti in range(len(o['tris'])):
        vs=o['tris'][ti]; n=o['normals'][ti]
        a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
        # canonical: dominant axis positive
        ax=int(np.argmax(np.abs(n)))
        if abs(n[ax])<0.999: 
            key=('oblique', round(float(n[0]),2), round(float(n[1]),2), round(float(n[2]),2), round(float(n@vs[0]),2))
        else:
            s=1.0 if n[ax]>0 else -1.0
            nc=n*s; d=float(nc@vs[0])
            key=('XYZ'[ax], round(d,4))
            if s<0: pass
        p=planes[key]
        p['nf']+=1; p['area']+=a; p['objs'][o['name']][0]+=1; p['objs'][o['name']][1]+=a
        p['mn']=np.minimum(p['mn'],vs.min(0)); p['mx']=np.maximum(p['mx'],vs.max(0))
fam=sys.argv[2] if len(sys.argv)>2 else 'x'
minarea=float(sys.argv[3]) if len(sys.argv)>3 else 0.3
rows=[]
for k,p in planes.items():
    if k[0]!=fam: continue
    if p['area']<minarea: continue
    d=k[1]
    rows.append((d,p))
rows.sort(key=lambda r:r[0])
print(f'=== family {fam}  quantum={q:.4f}  bucket boundaries every {q:.4f} ===')
for d,p in rows:
    b=round(d/q)
    lo=(b-0.5)*q; hi=(b+0.5)*q
    mn,mx=p['mn'],p['mx']
    # which extents vary?
    print(f"d={d:9.4f} b={b:5d} [{lo:8.4f},{hi:8.4f}) area={p['area']:8.2f} nf={p['nf']:5d} " +
          ' '.join(f"{nm}:{v[1]:.1f}({v[0]})" for nm,v in sorted(p['objs'].items())) +
          f"  ext=({mn[0]:.2f}..{mx[0]:.2f}, {mn[1]:.2f}..{mx[1]:.2f}, {mn[2]:.2f}..{mx[2]:.2f})")
