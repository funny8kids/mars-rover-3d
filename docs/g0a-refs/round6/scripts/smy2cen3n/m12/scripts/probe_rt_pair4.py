import bpy, sys, os
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
def rt(v): return Vector((v.x, v.z, -v.y))
import json
d=json.load(open('.ultramath/smy2cen3n/m12/audits/rt/audit_olmsim.json'))
rec=[o for o in d['coplanar_all'] if o['a']=='clamp_base_0' and o['b']=='clamp_hyd_0']
for r in rec[:2]:
    p=r['point']; pt=Vector((p[0], p[2], -p[1]))  # blender point -> runtime
    n=r['normal']; nrm=Vector((n[0], n[2], -n[1]))
    print('PAIR',r['area'],'runtime pt',pt,'nrm',nrm)
    for nm in ['clamp_base_0','clamp_hyd_0']:
        o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
        nmt=mw.inverted().transposed().to_3x3()
        for pol in me.polygons:
            nv=(nmt@pol.normal).normalized(); nr=rt(nv); nr.normalize()
            if abs(nr.dot(nrm))<0.995: continue
            vs=[rt(mw@me.vertices[i].co) for i in pol.vertices]
            c=sum(vs,Vector())/len(vs)
            if abs(nr.dot(c-pt))<0.035:
                area=0.0
                for i in range(1,len(vs)-1): area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
                print('  ',nm,'poly',pol.index,'n=(%.3f,%.3f,%.3f)'%(nr.x,nr.y,nr.z),'c=(%.3f,%.3f,%.3f)'%(c.x,c.y,c.z),'area=%.5f'%area,'bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
