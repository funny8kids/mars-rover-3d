import bpy, sys
from mathutils import Vector
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    print('OBJ', o.name, o.type, 'parent', o.parent.name if o.parent else None)
    print('  matrix_world', [round(x,4) for row in o.matrix_world for x in row])
    print('  location', [round(x,4) for x in o.location], 'rot_euler', [round(x,4) for x in o.rotation_euler], 'scale', [round(x,4) for x in o.scale])
    if o.type == 'MESH':
        xs=[o.matrix_world @ v.co for v in o.data.vertices]
        mn=[min(v[i] for v in xs) for i in range(3)]
        mx=[max(v[i] for v in xs) for i in range(3)]
        print('  world bbox', [round(x,4) for x in mn], [round(x,4) for x in mx])
        lmn=[min(v.co[i] for v in o.data.vertices) for i in range(3)]
        lmx=[max(v.co[i] for v in o.data.vertices) for i in range(3)]
        print('  local bbox', [round(x,4) for x in lmn], [round(x,4) for x in lmx])
