import bpy, bmesh, sys, os
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
for o in sorted([o for o in bpy.data.objects if o.type=='MESH'], key=lambda o:o.name):
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    nv0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    # duplicate faces by sorted vertex coords
    seen = {}; dup = 0
    for f in bm.faces:
        key = tuple(sorted((round(v.co.x,4), round(v.co.y,4), round(v.co.z,4)) for v in f.verts))
        if key in seen: dup += 1
        seen[key] = 1
    print("OBJ %-8s rawv=%d weldv=%d faces=%d bd=%d nm=%d dup=%d" % (o.name, nv0, len(bm.verts), len(bm.faces), bd, nm, dup))
    bm.free()
