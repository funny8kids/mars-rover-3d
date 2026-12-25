import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
def object_bvh(name):
    o=F.get(name); W=F.world_verts(o)
    tris=[[W[v] for v in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons([tuple(w) for w in W],[list(map(int,p.vertices)) for p in o.data.polygons])
body=object_bvh('body'); cab=object_bvh('cabin'); gl=object_bvh('glass')
for nm in ('line_hood','line_deck','line_door_x0.9','line_door_x-0.9','mirror_x0.98','mirror_stay_x0.98','splitter','headlamp_x0.62','spoiler'):
    o=F.get(nm); W=F.world_verts(o)
    best=[1e9,None]
    for k in range(0,len(W),max(1,len(W)//80)):
        for tag,b in (('body',body),('cabin',cab),('glass',gl)):
            r=b.find_nearest(tuple(W[k]), 0.5)
            if r and r[3] is not None and r[3]<best[0]: best=[r[3],tag]
    print("%-16s bbox %s..%s  nearest=%s %.4f"%(nm,np.round(W.min(0),3),np.round(W.max(0),3),best[1],best[0]))
for nm in ('star_torso','star_helm','star_visor','star_arm_l','star_arm_r','star_leg_l','star_leg_r'):
    o=F.get(nm); W=F.world_verts(o); print("  %-11s bbox %s..%s"%(nm,np.round(W.min(0),3),np.round(W.max(0),3)))
