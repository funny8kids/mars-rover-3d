import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bmesh, fixlib as F
F.import_glb(sys.argv[sys.argv.index('--')+1])
for nm in ('ladder_rail_y0.17','ladder_rail_y-0.17','rack_slat_x0.32','rkn_bogie','rkp_bogie','wh0_n_cleat0'):
    o=F.get(nm); me=o.data
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    nm_e=0; tris=[]
    for e in bm.edges:
        if len(e.link_faces)>2: nm_e+=1
    from collections import Counter
    cnt=Counter(tuple(sorted(v.index for v in f.verts)) for f in bm.faces)
    dup=sum(c-1 for c in cnt.values() if c>1)
    print("%-22s rawverts=%4d rawpolys=%4d welded_faces=%4d nm=%3d dup=%3d"%(nm,len(me.vertices),len(me.polygons),len(bm.faces),nm_e,dup))
    bm.free()
