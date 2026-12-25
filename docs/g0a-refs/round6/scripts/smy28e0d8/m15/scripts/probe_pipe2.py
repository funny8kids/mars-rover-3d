import bpy, bmesh, sys, os, math
sys.path.insert(0, 'scripts')
from glbtool import part_text, Part, import_glb, export_glb
from mathutils import Matrix, Vector
objs = import_glb('../../../public/assets/arch.glb')
def rotx(a): return Matrix.Rotation(a,4,'X')
def rotz(a): return Matrix.Rotation(a,4,'Z')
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
for nm, body, size, ex, bev, bres, resu, z_up in [
    ('wordmark_1',"RED STARBASE",0.30,0.022,0.003,0,3,3.74),
    ('wordmark_-1',"RED STARBASE",0.30,0.022,0.003,0,3,3.74),
    ('subtitle_1',"GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2,3.50),
    ('subtitle_-1',"GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2,3.50)]:
    sgn = 1 if nm.endswith('_1') else -1
    t = objs[nm].matrix_world.translation
    loc = Vector((0.0, t.y, z_up))
    rot = rotx(math.radians(90)) if sgn < 0 else rotz(math.radians(180)) @ rotx(math.radians(90))
    p = Part(); p.add(part_text(body,size,ex,bev,bres,resu, Matrix.Translation(loc)@rot))
    check(p.bm, nm+' pre-bake')
    p.bake(objs[nm], sharp_deg=40.0)
    bm=bmesh.new(); bm.from_mesh(objs[nm].data); check(bm, nm+' post-bake'); bm.free()
export_glb('audits/rt/pipetest.glb', root_name='arch')
# reimport and check
objs2 = import_glb('audits/rt/pipetest.glb')
for nm in ['wordmark_1','wordmark_-1','subtitle_1','subtitle_-1']:
    bm=bmesh.new(); bm.from_mesh(objs2[nm].data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    check(bm, nm+' reimported'); bm.free()
