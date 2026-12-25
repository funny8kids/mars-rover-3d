import bpy, bmesh, sys, math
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
def mk(body,size,ex,bev,br,ru, order):
    bpy.ops.object.text_add(); t=bpy.context.object
    t.data.body=body; t.data.size=size; t.data.align_x='CENTER'; t.data.align_y='CENTER'
    t.data.extrude=ex; t.data.bevel_depth=bev; t.data.bevel_resolution=br; t.data.resolution_u=ru
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active=t
    bpy.ops.object.convert(target='MESH'); o=bpy.context.object
    bm=bmesh.new(); bm.from_mesh(o.data)
    me=o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    if order == 'weld_first':
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    elif order == 'weld_tri_norecalc':
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='FIXED', ngon_method='EAR_CLIP')
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    inc, man = check(bm)
    tris=len(bm.faces); v=len(bm.verts)
    bm.free()
    return tris, v, inc, man
for body,size,ex,bev,br,ru in [("RED STARBASE",0.30,0.022,0.003,0,3),("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,2),("GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2)]:
    for order in ('weld_first','weld_tri_norecalc'):
        print('R', repr(body[:8]), 'bev',bev,'ru',ru, order, '->', mk(body,size,ex,bev,br,ru,order))
