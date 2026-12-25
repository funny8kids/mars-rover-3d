import bpy, bmesh, sys, math
def mk(body, size, extrude, bev, bevres, resu):
    bpy.ops.object.text_add()
    t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.align_x='CENTER'; t.data.align_y='CENTER'
    t.data.extrude = extrude; t.data.bevel_depth = bev; t.data.bevel_resolution = bevres
    t.data.resolution_u = resu
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object
    me = o.data
    tris = sum(len(p.vertices)-2 for p in me.polygons)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bnd = sum(1 for e in bm.edges if len(e.link_faces)==1); nm = sum(1 for e in bm.edges if len(e.link_faces)>2)
    xs=[v.co.x for v in me.vertices]; ys=[v.co.y for v in me.vertices]; zs=[v.co.z for v in me.vertices]
    bb=(round(min(xs),3),round(max(xs),3),round(min(ys),3),round(max(ys),3),round(min(zs),4),round(max(zs),4))
    bm.free(); bpy.data.objects.remove(o, do_unlink=True)
    return tris, len(me.vertices), bnd, nm, bb
for body,size,ex,bev,br,ru in [
    ("RED STARBASE",0.30,0.022,0.003,1,12),
    ("RED STARBASE",0.30,0.022,0.003,1,4),
    ("RED STARBASE",0.30,0.022,0.003,1,3),
    ("RED STARBASE",0.30,0.022,0.003,0,3),
    ("RED STARBASE",0.30,0.022,0.003,1,2),
    ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,1,12),
    ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,3),
    ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.003,0,2),
    ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.002,0,2),
    ("GATE 01 · SECTOR AMAZONIS",0.075,0.008,0.001,0,2),
]:
    try:
        print("TEXT", repr(body[:12]), "ru",ru,"br",br,"bev",bev, "->", mk(body,size,ex,bev,br,ru))
    except Exception as e:
        print("ERR", e)
