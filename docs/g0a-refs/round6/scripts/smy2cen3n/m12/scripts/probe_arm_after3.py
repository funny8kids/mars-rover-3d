import bpy, sys, os
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
o=bpy.data.objects['clamp_arm_0']; me=o.data; mw=o.matrix_world
T=mw.translation; nmt=mw.inverted().transposed().to_3x3()
for p in me.polygons:
    n=(nmt@p.normal).normalized()
    if n.dot(Vector((0,0,-1)))<0.995: continue
    vs=[mw@me.vertices[i].co - T for i in p.vertices]
    c=sum(vs,Vector())/len(vs)
    if abs(c.z+0.19)<0.01:
        area=0.0
        for i in range(1,len(vs)-1): area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
        print('poly %3d n=(%.3f,%.3f,%.3f) c=(%.4f,%.4f,%.4f) area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.4f,%.4f]'%(p.index,n.x,n.y,n.z,c.x,c.y,c.z,area,min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
