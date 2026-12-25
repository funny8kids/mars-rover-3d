# probe: nearest components to a target bbox in a GLB (Blender)
# usage: probe_near.py <glb> <x0,y0,z0,x1,y1,z1> [topn]
import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv=sys.argv[sys.argv.index('--')+1:]
GLB=os.path.abspath(argv[0]); box=[float(v) for v in argv[1].split(',')]; topn=int(argv[2]) if len(argv)>2 else 12
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
comps=[]
for o in [o for o in bpy.context.scene.objects if o.type=='MESH']:
    me=o.data; mw=o.matrix_world; me.calc_loop_triangles()
    co=np.array([tuple(mw@v.co) for v in me.vertices])
    key=np.round(co*1e4).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True)
    nv=inv.max()+1; par=list(range(nv))
    def find(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: par[ra]=rb
    tris=[]
    for lt in me.loop_triangles:
        vs=lt.vertices; a,b,c=[int(inv[v]) for v in vs]; union(a,b); union(b,c); tris.append((vs[0],vs[1],vs[2]))
    tris=np.array(tris); roots=np.array([find(int(inv[v])) for v in range(len(co))])
    troot=roots[tris[:,0]]
    for r in np.unique(troot):
        sel=np.where(troot==r)[0]; t=tris[sel]; used=np.unique(t); remap=-np.ones(len(co),dtype=np.int64); remap[used]=np.arange(len(used))
        v=co[used]; f=remap[t]; mn=v.min(0); mx=v.max(0)
        comps.append((mn,mx,v,f,o.name))
bv=[BVHTree.FromPolygons([tuple(p) for p in c[2]],[tuple(x) for x in c[3]],all_triangles=True) for c in comps]
tmn=np.array(box[:3]); tmx=np.array(box[3:])
tgt=[i for i,c in enumerate(comps) if np.all(c[0]>=tmn-1e-3) and np.all(c[1]<=tmx+1e-3)]
print('TARGETS',len(tgt))
for i in tgt[:4]:
    c=comps[i]; print(' target', i, c[0], c[1], c[4])
dists=[]
for i in tgt[:1]:
    for j,c in enumerate(comps):
        if j==i: continue
        sep=np.maximum(0,np.maximum(c[0]-comps[i][1], comps[i][0]-c[1]))
        if np.linalg.norm(sep)>0.25: continue
        ov=bv[i].overlap(bv[j])
        if ov: d=0.0
        else:
            pts=np.concatenate([comps[i][2][comps[i][3][:,0]],comps[i][2][comps[i][3][:,1]],comps[i][2][comps[i][3][:,2]]],0)
            d=min((bv[j].find_nearest(Vector(p),1.0)[3] or 9) for p in pts)
        dists.append((d,j,ov))
dists.sort()
for d,j,ov in dists[:topn]:
    c=comps[j]; print('  d=%.4f ov=%s #%d %s mn %s mx %s' % (d,bool(ov),j,c[4],np.round(c[0],3),np.round(c[1],3)))
