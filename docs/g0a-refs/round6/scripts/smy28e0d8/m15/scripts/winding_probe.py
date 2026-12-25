import bpy, bmesh, sys, os, math
p = sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
bad = []
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.edges.ensure_lookup_table()
    inc = 0; man = 0
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2:
            man += 1
            d = []
            for f in lf:
                for l in f.loops:
                    if l.edge == e:
                        d.append((l.vert.index, l.link_loop_next.vert.index)); break
            if len(d) == 2 and d[0] == d[1]:
                inc += 1
    if inc:
        bad.append((o.name, inc, man, len(bm.faces)))
    bm.free()
bad.sort(key=lambda x: -x[1])
print("INCONSISTENT objects:", len(bad))
for b in bad[:20]: print("  ", b)
