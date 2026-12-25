import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
def isl(name):
    o=F.get(name); W=F.world_verts(o)
    tris=[[int(v) for v in p.vertices] for p in o.data.polygons]
    return W, tris, BVHTree.FromPolygons([tuple(w) for w in W], tris)
Wa,ta,ba=isl('mastbase'); Wb,tb,bb=isl('deck')
print("mastbase z min/max", Wa[:,2].min(), Wa[:,2].max(), "nt", len(ta))
print("deck z min/max", Wb[:,2].min(), Wb[:,2].max(), "nt", len(tb))
print("overlap", len(ba.overlap(bb)))
best=9; 
for p in Wa:
    loc,nor,idx,dist=bb.find_nearest(tuple(float(x) for x in p), 0.006)
    if dist is not None and dist<best: best=dist
print("best vertex dist", best)
# sample face centers
for t in ta[:50]:
    c=Wa[t].mean(0)
    loc,nor,idx,dist=bb.find_nearest(tuple(float(x) for x in c), 0.006)
    if dist is not None and dist<best: best=dist
print("best incl centers", best)
for md in (0.006, 0.01):
    loc,nor,idx,dist=bb.find_nearest(tuple(float(x) for x in Wa[:,2].min() and Wa[np.argmin(Wa[:,2])]), md)
    print("max_dist", md, "->", dist, loc)
