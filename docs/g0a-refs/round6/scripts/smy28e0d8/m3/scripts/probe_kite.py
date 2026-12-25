import bpy, bmesh, sys, os, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
def wv(o):
    mw=np.array(o.matrix_world); vs=np.array([v.co[:] for v in o.data.vertices]); return vs@mw[:3,:3].T+mw[:3,3], mw
# impeller local radii
for i in range(4):
    o=bpy.data.objects['impeller_%d_alloy'%i]
    W,mw=wv(o); r=np.hypot(W[:,0]-W[:,0].mean(), W[:,1]-W[:,1].mean())
    # use mesh-local coords
    L=np.array([v.co[:] for v in o.data.vertices]); rr=np.hypot(L[:,0],L[:,1])
    print("impeller",i,"local bbox",np.round(L.min(0),3),np.round(L.max(0),3),"rmax",round(float(rr.max()),4),"z",round(float(L[:,2].min()),3),round(float(L[:,2].max()),3), "world center", np.round(W.mean(0),3))
# kite_bare nonmanifold edges
o=bpy.data.objects['kite_bare']; me=o.data
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
nm=[]
for e in bm.edges:
    if len(e.link_faces)>2:
        c=(e.verts[0].co+e.verts[1].co)/2
        nm.append((round(c.x,3),round(c.y,3),round(c.z,3),len(e.link_faces)))
print("kite_bare nm edges:", len(nm), "sample:", nm[:16])
from collections import Counter
print("by rounded pos:", Counter((round(x,1),round(y,1),round(z,1)) for x,y,z,n in nm).most_common(10))
