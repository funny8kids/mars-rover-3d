import bpy, struct, sys, os, json
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
meshes=[o for o in bpy.data.objects if o.type=='MESH']
allf=[]
for oi,o in enumerate(meshes):
    me=o.data; mw=o.matrix_world
    for pi,p in enumerate(me.polygons):
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        allf.append((o.name,pi,vs,p.normal.copy()))
d=json.load(open(sys.argv[sys.argv.index('--')+2]))
cs=d['coplanar_overlaps']
import collections
for c in cs:
    if c['a']=='pylon' and c['area']>=0.00045:
        for tag in ('fi','fj'):
            nm,pi,vs,n=allf[c[tag]]
            print(tag, c[tag], nm, 'poly',pi, 'area',round(c['area'],5), 'verts', [tuple(round(x,4) for x in v) for v in vs], 'n', tuple(round(x,3) for x in n))
        print()
