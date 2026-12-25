import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); WANT = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type != 'MESH' or o.name not in WANT: continue
    M = o.matrix_world.to_3x3()
    lx = M @ Vector((1,0,0)); ly = M @ Vector((0,1,0)); lz = M @ Vector((0,0,1))
    c = o.matrix_world.translation
    r = math.hypot(c.x, c.y); u = math.atan2(c.x, c.y)
    radial = Vector((math.sin(u), math.cos(u), 0)); tang = Vector((math.cos(u), -math.sin(u), 0))
    def ang(v, ref):
        v = Vector((v.x, v.y, 0))
        if v.length < 1e-6: return 0
        return round(math.degrees(math.acos(max(-1, min(1, v.normalized().dot(ref))))), 1)
    print("%-18s u=%.3f r=%.2f | lx: rad=%.1f tang=%.1f | ly: rad=%.1f tang=%.1f | lz=(%.2f,%.2f,%.2f)" % (
        o.name, u, r, ang(lx, radial), ang(lx, tang), ang(ly, radial), ang(ly, tang), lz.x, lz.y, lz.z))
