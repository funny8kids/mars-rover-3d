import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
def rt(v): return Vector((v.x, v.z, -v.y))
spots=[('hyd~arm',Vector((11.634,3.949,11.704)),Vector((0.70710678,0.0,0.70710678)),['clamp_hyd_0','clamp_arm_0'],0.006),
       ('hyd~arm2',Vector((11.704,3.931,11.634)),Vector((0.70710678,0.0,0.70710678)),['clamp_hyd_0','clamp_arm_0'],0.006)]
for label,pt,nrm,names,tol in spots:
    print('=====',label,pt,nrm)
    for nm in names:
        o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
        nmt=mw.inverted().transposed().to_3x3()
        for p in me.polygons:
            n=(nmt@p.normal).normalized(); nr=rt(n); nr.normalize()
            if abs(nr.dot(nrm))<0.997: continue
            vs=[rt(mw@me.vertices[i].co) for i in p.vertices]
            c=sum(vs,Vector())/len(vs)
            d=abs(nr.dot(c-pt))
            if d<tol:
                area=0.0
                for i in range(1,len(vs)-1):
                    area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
                print(' ',nm,'poly',p.index,'n=(%.3f,%.3f,%.3f)'%(nr.x,nr.y,nr.z),'c=(%.3f,%.3f,%.3f)'%(c.x,c.y,c.z),'area=%.5f'%area,'bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
