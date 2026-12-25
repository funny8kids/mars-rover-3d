import bpy, sys, os, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
tris=[]; mats=[]; owners=[]
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    me=o.data; me.calc_loop_triangles(); mw=o.matrix_world
    co=np.array([tuple(mw@v.co) for v in me.vertices])
    matnames=[m.name for m in me.materials]
    for lt in me.loop_triangles:
        a,b,c=co[lt.vertices[0]],co[lt.vertices[1]],co[lt.vertices[2]]
        tris.append(np.stack([a,b,c])); mats.append(matnames[lt.material_index]); owners.append(o.name)
T=np.array(tris); mats=np.array(mats)
n=np.cross(T[:,1]-T[:,0], T[:,2]-T[:,0]); area=np.linalg.norm(n,axis=1)*0.5
ok=area>1e-12
T=T[ok]; n=n[ok]/np.linalg.norm(n[ok],axis=1,keepdims=True); area=area[ok]; mats=mats[ok]
dom=np.argmax(np.abs(n),axis=1); sgn=np.where(n[np.arange(len(n)),dom]<0,-1,1); nc=n*sgn[:,None]
d=np.einsum('ij,ij->i', nc, T[:,0])
qn=np.rint(nc/1e-3).astype(np.int64); qd=np.rint(d/1e-4).astype(np.int64)
key=np.column_stack([qn,qd])
order=np.lexsort(key.T[::-1]); key=key[order]; T=T[order]; area=area[order]; mats=mats[order]; nc=nc[order]
# group consecutive
bounds=np.where(np.any(key[1:]!=key[:-1],axis=1))[0]+1
groups=np.split(np.arange(len(key)), bounds)
res=[]
from mathutils.geometry import intersect_tri_tri_2d
for g in groups:
    if len(g)<2 or len(g)>40: continue
    # pair overlaps via 2D SAT area (approx using shapely-free clip): use bbox + triangle clip area
    k=int(np.argmax(np.abs(nc[g[0]])))
    ua,va=(1,2) if k==0 else ((0,2) if k==1 else (0,1))
    pts=T[g][:,:,[ua,va]]
    mn=pts.min(axis=1); mx=pts.max(axis=1)
    for i in range(len(g)):
        for j in range(i+1,len(g)):
            if np.any(mn[i]>=mx[j]-1e-9) or np.any(mn[j]>=mx[i]-1e-9): continue
            # Sutherland-Hodgman clip tri i by tri j
            def clip(poly, A,B,C):
                out=[]
                for s,e in zip(poly, poly[1:]+poly[:1]):
                    ds=(B[0]-A[0])*(s[1]-A[1])-(B[1]-A[1])*(s[0]-A[0])
                    de=(B[0]-A[0])*(e[1]-A[1])-(B[1]-A[1])*(e[0]-A[0])
                    ds=-ds; de=-de
                    if ds>=0: out.append(s)
                    if (ds>0 and de<0) or (ds<0 and de>0):
                        t=ds/(ds-de); out.append((s[0]+t*(e[0]-s[0]), s[1]+t*(e[1]-s[1])))
                return out
            P=[tuple(x) for x in pts[i]]
            Q=[tuple(x) for x in pts[j]]
            if (Q[1][0]-Q[0][0])*(Q[2][1]-Q[0][1])-(Q[2][0]-Q[0][0])*(Q[1][1]-Q[0][1])<0: Q=[Q[0],Q[2],Q[1]]
            for a in range(3): P=clip(P,Q[a],Q[(a+1)%3],Q[(a+2)%3])
            if len(P)<3: continue
            ar=0.0
            for q in range(1,len(P)-1):
                ar+=abs((P[q][0]-P[0][0])*(P[q+1][1]-P[0][1])-(P[q+1][0]-P[0][0])*(P[q][1]-P[0][1]))*0.5
            if ar>2e-4:
                c=T[g[i]].mean(axis=0)
                res.append((ar, tuple(np.round(c,2)), mats[g[i]], mats[g[j]]))
res.sort(reverse=True)
print('PAIRS', len(res), 'total area', round(sum(r[0] for r in res),3))
# aggregate by rounded position grid 0.5m
from collections import defaultdict
agg=defaultdict(lambda:[0,0.0])
for ar,c,m1,m2 in res:
    k=(round(c[0]*2)/2, round(c[1]*2)/2, round(c[2]*2)/2)
    agg[k][0]+=1; agg[k][1]+=ar
for k,v in sorted(agg.items(), key=lambda kv:-kv[1][1])[:25]:
    print('  pos',k,'pairs',v[0],'area',round(v[1],4))
