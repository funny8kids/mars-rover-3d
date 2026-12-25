import bpy, sys, os
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
o=bpy.data.objects['clamp_arm_0']; me=o.data; mw=o.matrix_world
T=mw.translation; nmt=mw.inverted().transposed().to_3x3()
for target_n, target_d, label in [(Vector((-0.7071,0,-0.7071)), -0.9110, 'diag -x-z'), (Vector((0,0,1)), 0.1727, 'top z')]:
    print('=====', label, target_n, target_d)
    for p in me.polygons:
        n=(nmt@p.normal).normalized()
        if abs(n.dot(target_n))<0.995: continue
        vs=[mw@me.vertices[i].co - T for i in p.vertices]
        c=sum(vs,Vector())/len(vs)
        d=(n.dot(c) if n.dot(target_n)>0 else -n.dot(c))
        # use signed plane along target_n
        c2=[(mw@me.vertices[i].co - T) for i in p.vertices]
        dvals=[target_n.dot(v) for v in c2]
        if min(dvals)-0.04 < target_d < max(dvals)+0.04:
            area=0.0
            for i in range(1,len(c2)-1): area += ((c2[i]-c2[0]).cross(c2[i+1]-c2[0])).length*0.5
            print(' poly %3d n=(%.3f,%.3f,%.3f) d=[%.4f..%.4f] area=%.5f bbox x[%.3f,%.3f] y[%.3f,%.3f] z[%.3f,%.3f]'%(p.index,n.x,n.y,n.z,min(dvals),max(dvals),area,min(v.x for v in c2),max(v.x for v in c2),min(v.y for v in c2),max(v.y for v in c2),min(v.z for v in c2),max(v.z for v in c2)))
