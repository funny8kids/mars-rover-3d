import sys, numpy as np
sys.path.insert(0, '.ultramath/smy2cen3n/m4/scripts')
import glbsol
glb = sys.argv[1] if len(sys.argv)>1 else '.scratch/latest/sol_districts.glb'
j, meshes = glbsol.load_glb(glb)
for name, m in meshes.items():
    cid,_ = glbsol.components(m); m['cid']=cid; m['st']=glbsol.comp_stats(m,cid)
def dump(obj, cids):
    m=meshes[obj]; v=m['v']; tris=m['tris']; cid=m['cid']
    for ci in cids:
        s=m['st'][ci]
        print(f"--- {obj}#{ci}: tri={s['n_tri']} area={s['area']:.4f} bbox=({s['min'][0]:.4f},{s['min'][1]:.4f},{s['min'][2]:.4f})..({s['max'][0]:.4f},{s['max'][1]:.4f},{s['max'][2]:.4f})")
        ts=tris[cid==ci]
        # unique verts and faces grouped by normal
        fmap={}
        for t in ts:
            a,b,c=v[t[0]],v[t[1]],v[t[2]]
            n=glbsol.tri_normal(a,b,c)
            key=tuple(np.round(n,3))
            fmap.setdefault(key,[]).append((a,b,c))
        for key,fs in sorted(fmap.items(), key=lambda kv:-len(kv[1])):
            pts=np.array([p for f in fs for p in f])
            mn=pts.min(axis=0); mx=pts.max(axis=0)
            # plane d
            d=float(np.dot(np.array(key), fs[0][0]))
            area=sum(glbsol.tri_area(*f) for f in fs)
            print(f"   n={key} d={d:.4f} ntri={len(fs)} area={area:.4f} bbox=({mn[0]:.4f},{mn[1]:.4f},{mn[2]:.4f})..({mx[0]:.4f},{mx[1]:.4f},{mx[2]:.4f})")
if __name__ == '__main__':
    for spec in sys.argv[2:]:
        obj, cs = spec.split(':')
        ids=[int(x) for x in cs.split(',')]
        dump(obj, ids)
