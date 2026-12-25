import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, fixlib as F
from mathutils.bvhtree import BVHTree
F.import_glb(sys.argv[sys.argv.index('--')+1])
objs={o.name:o for o in F.mesh_objs()}
def bvh_of(o):
    W=F.world_verts(o); return BVHTree.FromPolygons([tuple(w) for w in W],[list(map(int,p.vertices)) for p in o.data.polygons]), W
wh=[n for n in objs if n.startswith('wh0_n_') or n.startswith('wh0_p_')]
others=[n for n in objs if not (n.startswith('wh0_'))]
cache={}
for n in wh:
    b,W=bvh_of(objs[n]); cache[n]=(b,W)
for n in others:
    if n in ('rkn_boss_x0','rkp_boss_x0','diff_bar','rkn_rocker','rkp_rocker','rkn_bogie','rkp_bogie','rock','hull','deck','skirt_z1','skirt_z-1','stringer'):
        cache[n]=bvh_of(objs[n])
for n in wh:
    b,W=cache[n]; best=(1e9,None)
    for m in ('rkn_boss_x0','rkp_boss_x0','diff_bar'):
        if (n.startswith('wh0_n_') and m=='rkp_boss_x0') or (n.startswith('wh0_p_') and m=='rkn_boss_x0'): continue
        mb,MW=cache[m]
        ov=b.overlap(mb)
        if ov: best=(0.0,m+'(overlap)'); break
        for k in range(0,len(W),max(1,len(W)//30)):
            r=mb.find_nearest(tuple(W[k]),0.1)
            if r and r[3] is not None and r[3]<best[0]: best=(r[3],m)
    if best[0]<0.02: print("CONTACT", n, best)
