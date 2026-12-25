import bpy, bmesh, sys
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bad = 0; tot = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            tot += 1
            if not e.is_contiguous: bad += 1
    if bad:
        print('WIND', o.name, bad, '/', tot)
    bm.free()
