import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for name in argv[1:]:
    o = bpy.data.objects[name]
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    print("###", name, "verts", len(vs), "matrix", [round(x,3) for row in o.matrix_world for x in row])
    # bin by z
    import collections
    zs = sorted(set(round(v.z, 2) for v in vs))
    print("z levels", zs[:20], "...", len(zs))
    ys = sorted(set(round(v.y, 2) for v in vs))
    print("y levels", ys[:30], len(ys))
    xs = sorted(set(round(v.x, 2) for v in vs))
    print("x levels", xs[:30], len(xs))
    # print 12 vertices
    for v in vs[:16]: print("   ", round(v.x,2), round(v.y,2), round(v.z,2))
