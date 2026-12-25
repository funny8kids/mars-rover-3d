import bpy, sys, os
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
for spec in args:
    asset=os.path.basename(spec)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=spec)
    print("=== ", asset)
    for o in bpy.data.objects:
        if o.type!='MESH': continue
        if not any(k in o.name for k in ('ground','end_','wall','arch_0','cable_0','beam_left_-2.25_-2.25','leg','tower','pillar','door','wall_','roof','arm_beam_0','arm_finger_0_1.2','bollard_0','clamp_base_0','buffer_0_body','ch4_0_body','ground')): continue
        mn=[1e9]*3; mx=[-1e9]*3
        for c in o.bound_box:
            w=o.matrix_world @ Vector(c)
            for i in range(3): mn[i]=min(mn[i],w[i]); mx[i]=max(mx[i],w[i])
        print("   %-28s min=[%.2f,%.2f,%.2f] max=[%.2f,%.2f,%.2f]" % (o.name,mn[0],mn[1],mn[2],mx[0],mx[1],mx[2]))
