import bpy, bmesh, math
from mathutils import Matrix
def mk(body, size, extrude, bev, bevres, resu):
    bpy.ops.object.text_add()
    t = bpy.context.object
    t.data.body = body; t.data.size = size; t.data.align_x='CENTER'; t.data.align_y='CENTER'
    t.data.extrude = extrude; t.data.bevel_depth = bev; t.data.bevel_resolution = bevres; t.data.resolution_u = resu
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.object; me = o.data
    tris = sum(len(p.vertices)-2 for p in me.polygons)
    print("TX", repr(body[:10]), 'ru',resu,'bev',bev,'ext',extrude,'->', tris, len(me.vertices), [round(x,4) for x in (min(v.co.z for v in me.vertices), max(v.co.z for v in me.vertices))])
    bpy.data.objects.remove(o, do_unlink=True)
mk("GATE 01 · SECTOR AMAZONIS", 0.075, 0.008, 0.0, 0, 2)
mk("GATE 01 · SECTOR AMAZONIS", 0.075, 0.011, 0.0, 0, 2)
mk("GATE 01 · SECTOR AMAZONIS", 0.075, 0.011, 0.0, 0, 3)
mk("RED STARBASE", 0.30, 0.025, 0.0, 0, 3)
# bmesh append test
bm = bmesh.new()
for i in range(2):
    b2 = bmesh.new(); bmesh.ops.create_cube(b2, size=1.0); bmesh.ops.translate(b2, verts=b2.verts, vec=(i*2.0,0,0))
    me = bpy.data.meshes.new("tmp"); b2.to_mesh(me); b2.free()
    bm.from_mesh(me); bpy.data.meshes.remove(me)
print("APPEND bounds verts", len(bm.verts), len(bm.faces))
bm.free()
