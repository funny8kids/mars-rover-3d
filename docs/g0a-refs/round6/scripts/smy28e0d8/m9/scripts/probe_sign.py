import bpy, sys, os, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]; me=o.data; mw=o.matrix_world
me.calc_loop_triangles()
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
comps=[]
for r in np.unique(troot):
    sel=np.where(troot==r)[0]; t=tris[sel]; used=np.unique(t); remap=-np.ones(len(co),dtype=np.int64); remap[used]=np.arange(len(used))
    v=co[used]; f=remap[t]; mn=v.min(0); mx=v.max(0)
    comps.append((mn,mx,v,f))
bv=[BVHTree.FromPolygons([tuple(p) for p in c[2]],[tuple(x) for x in c[3]],all_triangles=True) for c in comps]
# find sign board
for i,c in enumerate(comps):
    mn,mx=c[0],c[1]
    if abs(mn[0]+1.8)<0.02 and abs(mx[0]-1.8)<0.02 and abs(mn[1]-2.155)<0.02:
        print('SIGN comp',i,mn,mx)
        for j,d in enumerate(comps):
            if abs(d[0][0]+1.83)<0.5 and abs(d[0][2]-9.0)<1.0 and d[0][1]>1.6: print('   NEAR', j, d[0], d[1])
        for j,d in enumerate(comps):
            if j==i: continue
            if np.any(np.maximum(d[0]-mx, mn-d[1])>0.01): continue
            ov=bv[i].overlap(bv[j])
            if ov: print('  OVERLAP with', j, d[0], d[1], 'n', len(ov))
