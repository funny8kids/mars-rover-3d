import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb_io import load_asset
from comps import comps_of
path=sys.argv[1]; objname=sys.argv[2]; ti=int(sys.argv[3])
j,bin_,objs=load_asset(path)
o=[o for o in objs if o['name']==objname][0]
cs=comps_of(o)
for ci,c in enumerate(cs):
    if ti in set(c['ti'].tolist()):
        print('component',ci,'tris',c['tris'],'area',round(c['area'],3),'bbox',np.round(c['mn'],3),np.round(c['mx'],3))
        for t in c['ti']:
            vs=o['tris'][t]; n=o['normals'][t]
            a=0.5*np.linalg.norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
            print(f' ti={t:5d} n={np.round(n,2)} area={a:8.4f} bbox={np.round(vs.min(0),3)} .. {np.round(vs.max(0),3)}')
        break
