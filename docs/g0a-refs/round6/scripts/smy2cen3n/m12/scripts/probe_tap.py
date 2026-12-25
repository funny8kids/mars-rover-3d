import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
for o in sorted(bpy.data.objects, key=lambda o:o.name):
    if o.type!='MESH': continue
    n=o.name
    if not (n.startswith('brace') or n.startswith('guardrail') or n.startswith('rail')): continue
    mw=o.matrix_world
    pts=[mw@v.co for v in o.data.vertices]
    mn=[min(p[k] for p in pts) for k in range(3)]
    mx=[max(p[k] for p in pts) for k in range(3)]
    lb=[[round(v,3) for v in b] for b in (o.bound_box[0],o.bound_box[6])]
    print('%-12s tris=%3d loc=%s rot=%s scale=%s'%(n,len(o.data.polygons),tuple(round(v,3) for v in o.location),tuple(round(v,3) for v in o.rotation_euler),tuple(round(v,3) for v in o.scale)))
    print('   world bbox [%.3f %.3f %.3f]..[%.3f %.3f %.3f]'%(*mn,*mx))
