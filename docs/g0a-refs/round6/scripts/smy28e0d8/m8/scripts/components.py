# Dump connected components (welded) per object with bbox/area/centroid for a GLB.
# blender --background --python components.py -- <glb> [objectSubstr]
import bpy, bmesh, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--')+1:]
GLB = argv[0]; FILT = argv[1] if len(argv) > 1 else ''
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name):
    if FILT and FILT not in o.name: continue
    me = o.data; mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    # weld by pos
    W = {}
    wid = []
    for v in bm.verts:
        p = mw @ v.co
        k = (round(p.x,4), round(p.y,4), round(p.z,4))
        wid.append(W.setdefault(k, len(W)))
    parent = list(range(len(W)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for f in bm.faces:
        vs = [wid[v.index] for v in f.verts]
        r = find(vs[0])
        for v in vs[1:]:
            q = find(v)
            if q != r: parent[q] = r
    comps = {}
    for f in bm.faces:
        r = find(wid[f.verts[0].index])
        comps.setdefault(r, []).append(f)
    print('OBJ', o.name, 'tris', len(bm.faces), 'comps', len(comps), 'verts', len(bm.verts))
    rows = []
    for r, faces in comps.items():
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3); area = 0.0
        for f in faces:
            area += f.calc_area()
            for v in f.verts:
                p = mw @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
        c = (mn + mx) / 2
        rows.append((len(faces), mn, mx, area, c))
    rows.sort(key=lambda t: (round(t[4].z,2), round(t[4].x,2), round(t[4].y,2)))
    for n, mn, mx, area, c in rows:
        print(f"  comp f={n:4d} c=({c.x:+.3f},{c.y:+.3f},{c.z:+.3f}) min=({mn.x:+.3f},{mn.y:+.3f},{mn.z:+.3f}) max=({mx.x:+.3f},{mx.y:+.3f},{mx.z:+.3f}) size=({mx.x-mn.x:.3f},{mx.y-mn.y:.3f},{mx.z-mn.z:.3f}) area={area:.4f}")
    bm.free()
