import sys, bpy
from mathutils import Vector
inp = sys.argv[sys.argv.index("--") + 1]
names = sys.argv[sys.argv.index("--") + 2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)
for nm in names:
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and (o.name == nm or o.name.startswith(nm + '.'))]
    for o in objs:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        zs = sorted(set(round(v.z, 4) for v in vs))
        print("OBJ", o.name, "zlevels", len(zs))
        for z in zs[:: max(1, len(zs)//12)]:
            rs = [ (v.x**2 + v.y**2) ** 0.5 for v in vs if abs(v.z - z) < 2e-3 ]
            if rs: print("   z=%.4f r=%.4f..%.4f n=%d" % (z, min(rs), max(rs), len(rs)))
