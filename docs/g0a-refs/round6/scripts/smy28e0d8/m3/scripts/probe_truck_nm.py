import bpy, bmesh, sys, numpy as np
argv=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for nm in ('T8_tread_0','T8_shell'):
    o=bpy.data.objects[nm]; me=o.data
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    nm_e=[]
    from collections import Counter
    for e in bm.edges:
        if len(e.link_faces)>2:
            c=(e.verts[0].co+e.verts[1].co)/2
            nm_e.append((round(c.x,2),round(c.y,2),round(c.z,2),len(e.link_faces)))
    print(nm, "nm:", len(nm_e), "top clusters:", Counter((x,y,z) for x,y,z,n in nm_e).most_common(12))
