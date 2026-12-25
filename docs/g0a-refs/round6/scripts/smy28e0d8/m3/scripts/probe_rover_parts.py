import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
def bvh(name):
    o=F.get(name); W=F.world_verts(o)
    return BVHTree.FromPolygons([tuple(w) for w in W],[list(map(int,p.vertices)) for p in o.data.polygons]), W
cache={}
for nm in ('arm_palm','arm_wrist','finger_1','finger_-1','finger2_1','finger2_-1','arm_turret','mastbase','deck','mast','mastring_2','hingebar','hinge_knuckle_0','hinge_knuckle_1','hinge_knuckle_2','crate_1','crate_2','tray','cratestrap_0','buckle_0','headvisor','sensorhead','armbolt','mastbolt'):
    cache[nm]=bvh(nm)
def rel(a,b):
    ba,Wa=cache[a]; bb,Wb=cache[b]
    ov=ba.overlap(bb)
    best=1e9
    for k in range(0,len(Wa),max(1,len(Wa)//60)):
        r=bb.find_nearest(tuple(Wa[k]),0.3)
        if r and r[3] is not None: best=min(best,r[3])
    return len(ov), round(best,4)
for pair in [('arm_palm','arm_wrist'),('arm_palm','finger_1'),('finger_1','finger2_1'),('arm_turret','mastbase'),('mastbase','deck'),('mastring_2','mast'),('hingebar','hinge_knuckle_0'),('hingebar','hinge_knuckle_2'),('hingebar','hinge_knuckle_1'),('crate_1','tray'),('crate_2','tray'),('headvisor','sensorhead'),('armbolt','arm_turret')]:
    print(pair, rel(*pair))
print("arm_palm bbox", np.round(cache['arm_palm'][1].min(0),3), np.round(cache['arm_palm'][1].max(0),3))
print("arm_wrist bbox", np.round(cache['arm_wrist'][1].min(0),3), np.round(cache['arm_wrist'][1].max(0),3))
print("mastbase bbox", np.round(cache['mastbase'][1].min(0),3), np.round(cache['mastbase'][1].max(0),3))
print("deck bbox", np.round(cache['deck'][1].min(0),3), np.round(cache['deck'][1].max(0),3))
