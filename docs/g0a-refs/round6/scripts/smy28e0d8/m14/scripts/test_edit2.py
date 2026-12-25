import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--")+1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
def bevel_obj(o, offset=0.004, ang=math.radians(40), segs=1):
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
    bm.normal_update()
    edges = [e for e in bm.edges if len(e.link_faces)==2 and e.calc_face_angle(0.0) > ang and e.calc_length() > offset*2.5]
    if not edges:
        # still maybe write welded mesh? keep original to preserve split normals
        bm.free(); return 0
    res = bmesh.ops.bevel(bm, geom=edges, offset=offset, offset_type='OFFSET', segments=segs,
                          profile=0.5, affect='EDGES', clamp_overlap=True)
    # shading: flat on original faces, smooth on new bevel faces
    newf = set(res['faces'])
    for f in bm.faces:
        f.smooth = f in newf
    bm.normal_update()
    bm.to_mesh(me); bm.free(); me.update()
    return len(edges)
for name in ['fr_h', 'fr_v', 'box']:
    o = bpy.data.objects.get(name)
    if o:
        before = len(o.data.polygons)
        n = bevel_obj(o, 0.004)
        print("BEVEL", name, "edges", n, "polys", before, "->", len(o.data.polygons), "custom", o.data.has_custom_normals, "smooth", sum(1 for p in o.data.polygons if p.use_smooth))
root = bpy.data.objects.get('hub_wayfind')
me = bpy.data.meshes.new('fix_test')
bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.02, radius2=0.02, depth=0.01)
bm.to_mesh(me); bm.free()
uv = me.uv_layers.new(name='UVMap')
for l in me.loops:
    co = me.vertices[l.vertex_index].co
    uv.data[l.index].uv = (co.x/0.35, co.y/0.35)
o2 = bpy.data.objects.new('fix_test', me)
o2.data.materials.append(bpy.data.materials['hub_steel'])
bpy.context.scene.collection.objects.link(o2)
o2.parent = root
o2.location = (0, 0.288, 2.15)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_apply=False, export_yup=True,
                          export_normals=True, export_texcoords=True, export_materials='EXPORT',
                          export_image_format='AUTO', export_cameras=False, export_lights=False, export_extras=True)
print("EDIT_DONE", dst, os.path.getsize(dst))
