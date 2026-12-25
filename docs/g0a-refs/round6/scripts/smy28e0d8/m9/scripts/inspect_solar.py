import bpy, sys, os
from mathutils import Vector
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in sorted(bpy.context.scene.objects, key=lambda o:o.name):
    if o.type!='MESH': continue
    mw=o.matrix_world
    wb=[mw@Vector(c) for c in o.bound_box]
    mn=[round(min(p[i] for p in wb),3) for i in range(3)]; mx=[round(max(p[i] for p in wb),3) for i in range(3)]
    print('%-14s loc %-22s rot %-30s scl %-22s world %s..%s mats %s tris %d' % (o.name, [round(v,3) for v in o.location], [round(v,3) for v in o.rotation_euler], [round(v,3) for v in o.scale], mn, mx, [m.name for m in o.data.materials], sum(len(p.vertices)-2 for p in o.data.polygons)))
