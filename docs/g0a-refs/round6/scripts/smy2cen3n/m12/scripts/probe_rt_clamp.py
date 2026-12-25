import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
# runtime coords = gltf (x, y, z); blender import gives blender=(x,-z,y) -> runtime = (bx, bz, -by)
def rt(v): return (v.x, v.z, -v.y)
for nm in ['clamp_base_0','clamp_arm_0','clamp_hyd_0']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    nmt=mw.inverted().transposed().to_3x3()
    print('=====',nm,'obj count',len(o.data.polygons))
    for p in me.polygons:
        n=(nmt@p.normal).normalized()
        nr=Vector((n.x,n.z,-n.y))  # runtime normal
        vs=[mw@me.vertices[i].co for i in p.vertices]
        rvs=[Vector(rt(v)) for v in vs]
        c=sum(rvs,Vector())/len(rvs)
        area=0.0
        for i in range(1,len(rvs)-1):
            area += ((rvs[i]-rvs[0]).cross(rvs[i+1]-rvs[0])).length*0.5
        # faces near the two pair spots
        if abs(c.y-4.12)<0.08 or (abs(c.y-3.94)<0.04):
            print('  poly %3d n=(%.3f,%.3f,%.3f) c=(%.3f,%.3f,%.3f) area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(
              p.index,nr.x,nr.y,nr.z,c.x,c.y,c.z,area,
              min(v.x for v in rvs),max(v.x for v in rvs),min(v.y for v in rvs),max(v.y for v in rvs),min(v.z for v in rvs),max(v.z for v in rvs)))
