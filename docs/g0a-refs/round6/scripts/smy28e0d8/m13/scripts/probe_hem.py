import bpy, bmesh, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mw = o.matrix_world
vs = [mw @ v.co for v in o.data.vertices]
mx = max(vs, key=lambda v: v.x); mn = min(vs, key=lambda v: v.x)
top = max(vs, key=lambda v: v.z); bot = min(vs, key=lambda v: v.z)
print("maxx", [round(x,4) for x in mx], "minx", [round(x,4) for x in mn], "top", [round(x,4) for x in top], "bot", [round(x,4) for x in bot])
for cname, c in [('far', mx), ('top', top), ('bot', bot)]:
    near = sorted(vs, key=lambda v: (v - c).length)[:14]
    print(cname, "nearest:", [[round(x,3) for x in v] for v in near])
# count faces/verts within 0.04 of far corner
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
near_verts = [v for v in bm.verts if (v.co - mx).length < 0.05]
near_faces = [f for f in bm.faces if all((v.co - mx).length < 0.08 for v in f.verts)]
print("far corner verts", len(near_verts), "faces", len(near_faces))
for f in near_faces[:12]:
    print("  face n=%d area=%.5f c=%s nrm=%s" % (len(f.verts), f.calc_area(), [round(x,3) for x in f.calc_center_median()], [round(x,2) for x in f.normal]))
