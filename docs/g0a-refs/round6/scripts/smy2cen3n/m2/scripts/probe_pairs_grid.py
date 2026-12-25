import bpy, sys, os, json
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
want=sys.argv[sys.argv.index('--')+3] if len(sys.argv)>sys.argv.index('--')+3 else 'grid'
for c in cs:
    if c['a']==want and c['b']==want:
        rows=[]
        for tag in ('fi','fj'):
            nm,pi,vs,n=allf[c[tag]]
            rows.append('%s poly%d area=%.5f ctr=(%.3f,%.3f,%.3f) verts=%s n=%s' % (tag, pi, c['area'],
                sum(v.x for v in vs)/len(vs), sum(v.y for v in vs)/len(vs), sum(v.z for v in vs)/len(vs),
                [tuple(round(x,4) for x in v) for v in vs], tuple(round(x,2) for x in n)))
        print(' | '.join(rows))
