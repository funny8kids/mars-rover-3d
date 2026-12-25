import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
o=bpy.data.objects['clamp_hyd_0']; me=o.data; mw=o.matrix_world
T=mw.translation; nmt=mw.inverted().transposed().to_3x3()
for p in me.polygons:
    n=(nmt@p.normal).normalized()
    vs=[mw@me.vertices[i].co for i in p.vertices]
    c=sum(vs,Vector())/len(vs)-T
    area=0.0
    for i in range(1,len(vs)-1):
        area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
    if abs(n.y)>0.97 and abs(abs(c.y)-0.17)<0.05:
        print('poly %3d ny=%+.3f cy=%+.4f cx=%+.4f cz=%+.4f area=%.5f bbox x[%.3f,%.3f] z[%.3f,%.3f]'%(p.index,n.y,c.y,c.x,c.z,area,min(v.x for v in vs)-T.x,max(v.x for v in vs)-T.x,min(v.z for v in vs)-T.z,max(v.z for v in vs)-T.z))
