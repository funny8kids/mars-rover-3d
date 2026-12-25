import bpy, sys, os, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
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
    tris=np.array(tris); roots=np.array([find(int(inv[v])) for v in range(len(co))]); troot=roots[tris[:,0]]
    for r in np.unique(troot):
        sel=np.where(troot==r)[0]; t=tris[sel]; used=np.unique(t); remap=-np.ones(len(co),dtype=np.int64); remap[used]=np.arange(len(used))
        v=co[used]; f=remap[t]; comps.append((v.min(0),v.max(0),v,f))
# find bar
bar=[i for i,c in enumerate(comps) if abs(c[0][0]+6.2)<0.01 and abs(c[0][2]-0.5)<0.01 and abs(c[1][0]+5.22)<0.05 and abs(c[0][1]+0.59)<0.01]
print('bar',bar)
bi=bar[0]
bv=[BVHTree.FromPolygons([tuple(p) for p in c[2]],[tuple(x) for x in c[3]],all_triangles=True) for c in comps]
for j,c in enumerate(comps):
    if j==bi: continue
    mn,mx=c[0],c[1]
    if mx[0]<-6.1 and mn[1]<-0.5 and mx[1]>-0.6 and mn[2]<0.6 and mx[2]>0.5:
        print('cand',j,np.round(mn,3),np.round(mx,3),'ntri',len(c[3]),'first verts',np.round(c[2][:4],3).tolist())
        ov=bv[bi].overlap(bv[j]); print('  overlap',len(ov))
        d=min((bv[j].find_nearest(Vector(p),2.0)[3] or 9) for p in np.concatenate([c[2][c[3][:,0]],c[2][c[3][:,1]],c[2][c[3][:,2]]],0))
        print('  bar-to-cand d',d)
        d2=min((bv[bi].find_nearest(Vector(p),2.0)[3] or 9) for p in c[2])
        print('  cand-to-bar d',d2)
