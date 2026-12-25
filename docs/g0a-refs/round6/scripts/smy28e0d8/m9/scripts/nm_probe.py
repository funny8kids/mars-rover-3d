import bpy, sys, os, bmesh, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
for o in bpy.context.scene.objects:
    if o.type!='MESH': continue
    bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.edges.ensure_lookup_table()
    nm=[e for e in bm.edges if len(e.link_faces)>2]
    if nm:
        print('NM', o.name, len(nm))
        for e in nm[:10]:
            c=(e.verts[0].co+e.verts[1].co)/2
            print('   ', [round(x,3) for x in c], 'faces', len(e.link_faces), 'len', round(e.calc_length(),4))
    bm.free()
