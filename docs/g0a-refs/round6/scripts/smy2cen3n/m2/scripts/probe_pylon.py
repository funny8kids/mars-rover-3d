import bpy, sys, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type!='MESH': continue
    me=o.data; mw=o.matrix_world; nmat=mw.inverted().transposed().to_3x3()
    rows=[]
    for p in me.polygons:
        vs=[mw@me.vertices[vi].co for vi in p.vertices]
        n=(nmat@p.normal).normalized()
        if abs(n.z)>0.99:
            zs=[round(v.z,4) for v in vs]
            cen=sum(vs, Vector())/len(vs)
            rows.append((round(cen.z,4), round(cen.x,4), round(cen.y,4), round(p.area,6), len(p.vertices), zs[0] if max(zs)==min(zs) else zs))
    zs=sorted(set(r[0] for r in rows))
    if o.name in ('pylon','grid','grid.001','grid.002','edge_light','panel','node','foot'):
        print('OBJ', o.name, 'n_horiz_faces', len(rows), 'zlevels', zs[:12], '...' if len(zs)>12 else '')
        if o.name=='pylon':
            from collections import Counter
            c=Counter((r[0],round(r[3],6),r[4],str(r[5]) if isinstance(r[5],list) else r[0]) for r in rows)
            for k,v in sorted(c.items()):
                print('   z=%.4f area=%.6f nv=%d vs=%s x%d' % (k[0],k[1],k[2],k[3][:40] if isinstance(k[3],str) else '', v))
