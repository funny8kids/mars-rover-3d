import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
def bvh(name):
    o=F.get(name); W=F.world_verts(o)
    return BVHTree.FromPolygons([tuple(w) for w in W],[list(map(int,p.vertices)) for p in o.data.polygons]), W
b1,W1=bvh('mastbase'); b2,W2=bvh('deck')
print("mastbase zmin", W1[:,2].min(), "deck zmax", W2[:,2].max(), "overlap tris", len(b1.overlap(b2)))
print("nearest from mastbase bottom center", b2.find_nearest((0.58,-1.02,float(W1[:,2].min())), 0.1))
mid=W1.mean(0); print("mastbase center", np.round(mid,3))
# is the point inside deck flat top?
for pt in [(0.58,-1.02,float(W1[:,2].min())), (0.43,-1.17,float(W1[:,2].min())), (0.73,-0.87,float(W1[:,2].min()))]:
    r=b2.find_nearest(pt, 0.1); print(pt, "->", None if r[0] is None else (np.round(r[0],4), round(r[3],5)))
