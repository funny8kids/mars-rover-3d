import bpy, bmesh, sys, os, math
sys.path.insert(0, 'scripts')
from glbtool import part_text, Part, import_glb
from mathutils import Matrix
objs = import_glb('../../../public/assets/arch.glb')
o = objs['wordmark_1']
print('loc', o.matrix_world.translation)
def check(bm, label):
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
    print('CHK', label, 'faces', len(bm.faces), 'incons', inc, '/', man)
p = Part()
sub = part_text("RED STARBASE", 0.30, 0.022, 0.003, 0, 3, Matrix.Translation((0,-0.475,3.74)) @ Matrix.Rotation(math.radians(90),4,'X'))
check(sub, 'after part_text')
p.add(sub)
check(p.bm, 'after add')
bmesh.ops.recalc_face_normals(p.bm, faces=p.bm.faces[:])
check(p.bm, 'after recalc')
p.bake(o, sharp_deg=40.0)
bm = bmesh.new(); bm.from_mesh(o.data)
check(bm, 'after bake (mesh local)')
bm.free()
