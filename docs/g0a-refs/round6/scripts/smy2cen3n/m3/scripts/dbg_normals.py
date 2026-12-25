import bpy, sys
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
import numpy as np
bad=0; tot=0; flip=0
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data; mw=o.matrix_world; nmat=mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        gn=(vs[1]-vs[0]).cross(vs[2]-vs[0])
        if gn.length<1e-12: continue
        gn.normalize()
        n=(nmat@p.normal).normalized()
        d=n.dot(gn)
        tot+=1
        if d<0.5: bad+=1
        if d<0: flip+=1
print('TRI',tot,'bad',bad,'flip',flip)
# also check object winding volume sign for catch_plus_weld components
for name in ('catch_plus_weld',):
    o=bpy.data.objects[name]; me=o.data; mw=o.matrix_world
    vol=0.0
    for p in me.polygons:
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        vol+=vs[0].dot(vs[1].cross(vs[2]))/6.0
    print(name,'signed vol',vol)
    # geometric normal volume
    vol2=0.0
    for p in me.polygons:
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        gn=(vs[1]-vs[0]).cross(vs[2]-vs[0])
        if gn.normalized().dot((mw.inverted().transposed().to_3x3()@p.normal).normalized())<0:
            vol2+=vs[0].dot(vs[2].cross(vs[1]))/6.0
        else:
            vol2+=vs[0].dot(vs[1].cross(vs[2]))/6.0
    print(name,'geom vol',vol2)
