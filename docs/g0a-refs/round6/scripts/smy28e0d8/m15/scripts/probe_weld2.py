import bpy, bmesh, sys, math
sys.path.insert(0,'scripts')
from glbtool import part_text
from mathutils import Matrix
def check(bm):
    inc=0; man=0
    for e in bm.edges:
        lf=e.link_faces
        if len(lf)==2:
            man+=1
            d=[]
            for f in lf:
                for l in f.loops:
                    if l.edge==e: d.append((l.vert.index,l.link_loop_next.vert.index)); break
            if len(d)==2 and d[0]==d[1]: inc+=1
    return inc, man
cases=[("RED STARBASE",0.30,0.022,0.003,0,3),
       ("RED STARBASE",0.30,0.022,0.003,1,3),
       ("RED STARBASE",0.30,0.022,0.003,0,4),
       ("RED STARBASE",0.30,0.025,0.0,0,3),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,2),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.010,0.001,0,2),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,1,2),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,3),
       ("GATE 01 · SECTOR AMAZONIS",0.075,0.010,0.001,1,2)]
for body,size,ex,bev,br,ru in cases:
    bm = part_text(body,size,ex,bev,br,ru,Matrix.Identity(4))
    v0=len(bm.verts); f0=len(bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    inc,man=check(bm)
    print('C %-11s sz%.3f ex%.3f bev%.3f br%d ru%d -> tris %d rawv %d weldv %d incons %d/%d' % (
        body[:9], size, ex, bev, br, ru, f0, v0, len(bm.verts), inc, man))
    bm.free()
