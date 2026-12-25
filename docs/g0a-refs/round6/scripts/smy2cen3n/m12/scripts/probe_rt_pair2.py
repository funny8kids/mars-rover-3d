import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
def rt(v): return Vector((v.x, v.z, -v.y))
for nm in ['clamp_arm_0']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    nmt=mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs=[rt(mw@me.vertices[i].co) for i in p.vertices]
        c=sum(vs,Vector())/len(vs)
        n=(nmt@p.normal).normalized(); nr=rt(n); nr.normalize()
        if abs(c.y-4.12)<0.12 and c.x<12.5 and c.z>11.5:
            area=0.0
            for i in range(1,len(vs)-1): area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
            print('poly %3d n=(%.3f,%.3f,%.3f) c=(%.3f,%.3f,%.3f) area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(p.index,nr.x,nr.y,nr.z,c.x,c.y,c.z,area,min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
