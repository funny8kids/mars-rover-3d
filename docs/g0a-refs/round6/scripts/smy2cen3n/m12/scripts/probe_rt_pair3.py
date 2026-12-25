import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
def rt(v): return Vector((v.x, v.z, -v.y))
pt=Vector((11.634,3.949,11.704)); nrm=Vector((0.70710678,0.0,0.70710678))
for nm in ['clamp_hyd_0','clamp_arm_0']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    nmt=mw.inverted().transposed().to_3x3()
    cands=[]
    for p in me.polygons:
        n=(nmt@p.normal).normalized(); nr=rt(n); nr.normalize()
        dot=nr.dot(nrm)
        if dot<0.99: continue
        vs=[rt(mw@me.vertices[i].co) for i in p.vertices]
        c=sum(vs,Vector())/len(vs)
        d=c.dot(nrm)-pt.dot(nrm)
        cands.append((abs(d),d,p.index,dot,c,vs))
    cands.sort(key=lambda x:x[0])
    print('===',nm,'candidates',len(cands))
    for a,d,pidx,dot,c,vs in cands[:8]:
        area=0.0
        for i in range(1,len(vs)-1): area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
        print('  poly %3d dot=%.4f plane_off=%+.5f c=(%.3f,%.3f,%.3f) area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(pidx,dot,d,c.x,c.y,c.z,area,min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
