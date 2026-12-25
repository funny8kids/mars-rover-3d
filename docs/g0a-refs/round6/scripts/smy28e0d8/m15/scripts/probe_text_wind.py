import bpy, bmesh, math
def mk(body,size,ex,bev,br,ru,recalc):
    bpy.ops.object.text_add(); t=bpy.context.object
    t.data.body=body; t.data.size=size; t.data.align_x='CENTER'; t.data.align_y='CENTER'
    t.data.extrude=ex; t.data.bevel_depth=bev; t.data.bevel_resolution=br; t.data.resolution_u=ru
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active=t
    bpy.ops.object.convert(target='MESH'); o=bpy.context.object
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    inc=0; man=0; bnd=0; nm=0
    for e in bm.edges:
        lf=e.link_faces
        if len(lf)==2:
            man+=1
            d=[]
            for f in lf:
                for l in f.loops:
                    if l.edge==e: d.append((l.vert.index,l.link_loop_next.vert.index)); break
            if len(d)==2 and d[0]==d[1]: inc+=1
        elif len(lf)==1: bnd+=1
        else: nm+=1
    tris=sum(len(f.verts)-2 for f in bm.faces)
    bm.free(); me=o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
    print("TW", repr(body[:8]), 'ru',ru,'bev',bev,'rec',recalc,'-> tris',tris,'bnd',bnd,'nm',nm,'incons',inc,'/',man)
mk("GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2,False)
mk("GATE 01 · SECTOR AMAZONIS",0.075,0.011,0.0,0,2,True)
mk("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,2,False)
mk("RED STARBASE",0.30,0.022,0.003,0,3,False)
mk("RED STARBASE",0.30,0.022,0.003,0,3,True)
