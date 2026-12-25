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
    if not (n.startswith('leg_') or n.startswith('hanger') or n.startswith('guard_post') or n.startswith('cage') or n.startswith('rail') and False or n.startswith('deck') or n.startswith('flange')): continue
    mw=o.matrix_world
    pts=[mw@v.co for v in o.data.vertices]
    mn=[min(p[k] for p in pts) for k in range(3)]
    mx=[max(p[k] for p in pts) for k in range(3)]
    print('%-14s tris=%5d loc=(%.3f,%.3f,%.3f) scale=(%.3f,%.3f,%.3f)'%(n,len(o.data.polygons),*o.location,*o.scale))
    print('   world bbox [%.3f %.3f %.3f]..[%.3f %.3f %.3f]'%(*mn,*mx))
