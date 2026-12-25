import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
def bvh(name):
    o=F.get(name); W=F.world_verts(o)
    return BVHTree.FromPolygons([tuple(w) for w in W],[list(map(int,p.vertices)) for p in o.data.polygons]), W
bt,Wt=bvh('star_torso'); bh,Wh=bvh('star_helm')
ov=bt.overlap(bh); print("overlap pairs:", len(ov))
best=1e9
for i in range(0,len(Wh),3):
    r=bt.find_nearest(tuple(Wh[i]),1.0)
    if r and r[3] is not None: best=min(best,r[3])
print("helm->torso min dist", best)
# torso top verts z near max
top=[w for w in Wt if w[2]>Wt[:,2].max()-0.01]
print("torso top verts", len(top), "x", np.min([p[0] for p in top]),np.max([p[0] for p in top]), "y", np.min([p[1] for p in top]),np.max([p[1] for p in top]), "z", Wt[:,2].max())
print("helm bottom low verts z", Wh[:,2].min(), "x", Wh[:,0].min(), Wh[:,0].max())
