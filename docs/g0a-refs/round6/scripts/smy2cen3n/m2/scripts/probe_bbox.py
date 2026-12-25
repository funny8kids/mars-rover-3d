import bpy, sys, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    mw=o.matrix_world
    xs=[];ys=[];zs=[]
    for v in o.data.vertices:
        w=mw@v.co
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
    print('%-16s x[%.4f,%.4f] y[%.4f,%.4f] z[%.4f,%.4f] v=%d' % (o.name,min(xs),max(xs),min(ys),max(ys),min(zs),max(zs),len(o.data.vertices)))
print('root objs:', [(o.name,o.type,tuple(round(x,3) for x in o.matrix_world.translation)) for o in bpy.data.objects if o.type!='MESH'])
