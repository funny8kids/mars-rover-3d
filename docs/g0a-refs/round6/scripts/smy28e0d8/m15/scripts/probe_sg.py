import bpy, sys
from mathutils import Vector
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
for nm in ('chevron1_0','chevron-1_1','antenna','sign_bolt-1_-6.2','rung1_0','clamp1_0.6','hoop1_0'):
    o = bpy.data.objects[nm]
    me = o.data
    xs=[v.co.x for v in me.vertices]; ys=[v.co.y for v in me.vertices]; zs=[v.co.z for v in me.vertices]
    wm = o.matrix_world
    print(nm, 'loc', [round(x,4) for x in wm.translation], 'rot', [round(x,4) for x in o.rotation_quaternion] if o.rotation_mode=='QUATERNION' else o.rotation_euler[:], 'mode', o.rotation_mode)
    print('   local bbox', [round(min(xs),4),round(min(ys),4),round(min(zs),4)], [round(max(xs),4),round(max(ys),4),round(max(zs),4)])
    print('   matrix', [[round(wm[i][j],4) for j in range(4)] for i in range(3)])
