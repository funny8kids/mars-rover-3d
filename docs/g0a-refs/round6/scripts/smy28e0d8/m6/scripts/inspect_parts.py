# Dump connected components of meshes in a GLB: size, closedness, bbox, material.
# usage: blender --background --python inspect_parts.py -- <abs.glb> [objname ...]
import bpy, bmesh, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = argv[0]; ONLY = argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    if ONLY and o.name not in ONLY: continue
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    # union-find over faces via shared edges (use vert index)
    parent = {}
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a,b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    for v in bm.verts: parent[v.index] = v.index
    for e in bm.edges:
        vs = [v.index for v in e.verts]
        union(vs[0], vs[1])
    groups = {}
    for f in bm.faces:
        r = find(f.verts[0].index)
        groups.setdefault(r, []).append(f)
    print(f"\n### {o.name}: {len(bm.faces)} faces, {len(groups)} comps")
    rows = []
    for r, fs in groups.items():
        vs = set(v for f in fs for v in f.verts)
        mn = [min(v.co[i] for v in vs) for i in range(3)]
        mx = [max(v.co[i] for v in vs) for i in range(3)]
        # closed if every edge in comp has >=2 faces within comp
        ed = {}
        for f in fs:
            for e in f.edges: ed[e] = ed.get(e, 0) + 1
        closed = all(c >= 2 for c in ed.values())
        mats = sorted(set(f.material_index for f in fs))
        mnames = [o.material_slots[m].material.name if m < len(o.material_slots) and o.material_slots[m].material else str(m) for m in mats]
        rows.append((len(fs), closed, mn, mx, mnames))
    rows.sort(key=lambda t: -t[0])
    for n, closed, mn, mx, mnames in rows[:60]:
        print(f"  f={n:4d} {'closed' if closed else 'OPEN  '} x[{mn[0]:7.2f},{mx[0]:7.2f}] y[{mn[1]:7.2f},{mx[1]:7.2f}] z[{mn[2]:7.2f},{mx[2]:7.2f}] {','.join(mnames)}")
    if len(rows) > 60: print(f"  ... +{len(rows)-60} more")
    bm.free()
