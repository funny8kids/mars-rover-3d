import bpy, sys, os, math
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
for nm in ['clamp_arm_0','clamp_hyd_0']:
    o=bpy.data.objects[nm]; me=o.data; mw=o.matrix_world
    T=mw.translation
    print('=====',nm,'loc',tuple(round(v,4) for v in T))
    nmt=mw.inverted().transposed().to_3x3()
    rows=[]
    for p in me.polygons:
        n=(nmt@p.normal).normalized()
        vs=[mw@me.vertices[i].co for i in p.vertices]
        c=sum(vs,Vector())/len(vs)
        area=0.0
        for i in range(1,len(vs)-1):
            area += ((vs[i]-vs[0]).cross(vs[i+1]-vs[0])).length*0.5
        rows.append((p.index,n,c-T,area,vs))
    # faces with normal mostly -z or +z
    for pidx,n,c,area,vs in rows:
        if abs(n.z)>0.99 and abs(c.z)<0.35:
            print('  poly %d nz=%.3f cz=%.5f cy=%.5f cx=%.5f area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.5f,%.5f]'%(
                pidx,n.z,c.z,c.y,c.x,area,min(v.x for v in vs),max(v.x for v in vs),min(v.y for v in vs),max(v.y for v in vs),min(v.z for v in vs),max(v.z for v in vs)))
