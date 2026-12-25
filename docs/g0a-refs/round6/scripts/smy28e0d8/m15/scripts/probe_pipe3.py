import bpy, bmesh, sys, os, math
sys.path.insert(0, 'scripts')
from glbtool import Part, import_glb, export_glb
from mathutils import Matrix, Vector
def part_text_tri(body, size, extrude, bevel_depth, bevel_res, res_u, matrix):
    bpy.ops.object.text_add(); t = bpy.context.object
    t.data.body=body; t.data.size=size; t.data.align_x='CENTER'; t.data.align_y='CENTER'
    t.data.extrude=extrude; t.data.bevel_depth=bevel_depth; t.data.bevel_resolution=bevel_res; t.data.resolution_u=res_u
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active=t
    bpy.ops.object.convert(target='MESH'); o=bpy.context.object
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(matrix)
    me=o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm
objs = import_glb('../../../public/assets/arch.glb')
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
    print('CHK', label, 'tris', len(bm.faces), 'incons', inc, '/', man)
for nm, body, size, ex, bev, bres, resu, z_up in [
    ('wordmark_1',"RED STARBASE",0.30,0.022,0.003,0,3,3.74),
    ('subtitle_1',"GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2,3.50)]:
    t = objs[nm].matrix_world.translation
    loc = Vector((0.0, t.y, z_up))
    rot = Matrix.Rotation(math.radians(90),4,'X')
    p = Part(); p.add(part_text_tri(body,size,ex,bev,bres,resu, Matrix.Translation(loc)@rot))
    p.bake(objs[nm], sharp_deg=40.0, recalc=False)
    bm=bmesh.new(); bm.from_mesh(objs[nm].data); check(bm, nm+' post-bake'); bm.free()
export_glb('audits/rt/pipetest3.glb', root_name='arch')
objs2 = import_glb('audits/rt/pipetest3.glb')
for nm in ['wordmark_1','subtitle_1']:
    bm=bmesh.new(); bm.from_mesh(objs2[nm].data); check(bm, nm+' reimported'); bm.free()
