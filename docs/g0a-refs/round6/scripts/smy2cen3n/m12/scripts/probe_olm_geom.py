import bpy, sys, os, math, json
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
glb=os.path.abspath(argv[0])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
bpy.context.view_layer.update()
for name in ['water_ring_0','water_ring_1','water_ring_2','pad.001','clamp_base_0','clamp_base_1','clamp_base_2','clamp_base_3','clamp_arm_0','clamp_hyd_0','bollard_0']:
    o=bpy.data.objects.get(name)
    if not o: print('MISSING',name); continue
    me=o.data; mw=o.matrix_world
    zs=sorted(set(round((mw@v.co).z,5) for v in me.vertices))
    rs=[math.hypot((mw@v.co).x,(mw@v.co).y) for v in me.vertices]
    mats=[s.material.name if s.material else None for s in o.material_slots]
    print('==',name,'verts',len(me.vertices),'polys',len(me.polygons),'mats',mats,'loc',tuple(round(v,4) for v in o.matrix_world.translation))
    print('  z range',round(min(zs),4),round(max(zs),4),'z levels',zs[:20],('...' if len(zs)>20 else ''))
    print('  r range',round(min(rs),3),round(max(rs),3))
    # faces by z-level (normal z)
    from collections import Counter
    lv=Counter()
    for p in me.polygons:
        wn=(mw.inverted().transposed().to_3x3()@p.normal).normalized()
        if abs(wn.z)>0.9:
            vs=[mw@me.vertices[i].co for i in p.vertices]
            z=sum(v.z for v in vs)/len(vs)
            lv[(round(z,4),round(wn.z))]+=1
    print('  horiz faces (z,nz):',sorted(lv.items())[:30])
