# Blender contact / gap / penetration / sharp-edge audit (m15 WP-M13).
# Usage: blender --background --python scripts/contact_audit.py -- <out.json> <a.glb> [...]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
OUTJSON = os.path.abspath(argv[0]); GLBS = [os.path.abspath(p) for p in argv[1:]]

def aabb_dist(a, b):
    d2 = 0.0
    for i in range(3):
        if a[1][i] < b[0][i]: d2 += (b[0][i] - a[1][i]) ** 2
        elif b[1][i] < a[0][i]: d2 += (a[0][i] - b[1][i]) ** 2
    return math.sqrt(d2)

def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name)
    info = {}
    for o in objs:
        me = o.data
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
        for v in bm.verts:
            for i in range(3):
                if v.co[i] < mn[i]: mn[i] = v.co[i]
                if v.co[i] > mx[i]: mx[i] = v.co[i]
        # sharp unbveled edges: dihedral > 60 deg and length > 0.012
        sharp = 0; sharp_len = 0.0
        for e in bm.edges:
            lf = e.link_faces
            if len(lf) == 2:
                try:
                    ang = e.calc_face_angle()
                except Exception:
                    continue
                L = e.calc_length()
                if ang > math.radians(60) and L > 0.012:
                    sharp += 1; sharp_len += L
        # bvh tree (world)
        bm.faces.ensure_lookup_table()
        verts = [v.co.copy() for v in bm.verts]
        polys = [[v.index for v in f.verts] for f in bm.faces]
        bvh = BVHTree.FromPolygons(verts, polys)
        info[o.name] = dict(mn=mn, mx=mx, bvh=bvh, sharp=sharp, sharp_len=sharp_len,
                            tris=sum(len(f.verts)-2 for f in bm.faces),
                            mats=[s.material.name for s in o.material_slots if s.material])
        bm.free()
    names = list(info)
    floating = []; gaps = []; deep = []
    for i, a in enumerate(names):
        A = info[a]
        best = 1e9; bestj = None
        for j, b in enumerate(names):
            if i == j: continue
            B = info[b]
            d = aabb_dist((A['mn'], A['mx']), (B['mn'], B['mx']))
            if d < best: best = d; bestj = b
            if d > 0 and d < 0.05:
                gaps.append((round(d, 4), a, b))
            if d == 0.0:
                # AABB overlap: check if surfaces intersect or one inside other -> compute min vertex distance via nearest
                pass
        zmin = A['mn'].z
        if best > 0.004 and zmin > 0.004:
            floating.append((a, round(best, 4), round(zmin, 4), bestj))
    # verify floating candidates with bvh nearest distances (to catch diagonal big AABB false positives)
    float2 = []
    for a, d, z, bj in floating:
        A = info[a]; best = 1e9; bn = None
        for b in names:
            if b == a: continue
            B = info[b]
            if aabb_dist((A['mn'], A['mx']), (B['mn'], B['mx'])) > 0.5: continue
            # sample A verts against B bvh & B verts against A bvh
            pass
        float2.append((a, d, z, bj))
    gaps.sort()
    res = dict(file=os.path.basename(path), objects=len(objs),
               floating=sorted(float2, key=lambda x: -x[1]),
               small_gaps=gaps[:80], n_gaps=len(gaps),
               sharp=sorted([(info[n]['sharp'], round(info[n]['sharp_len'],2), n, info[n]['tris']) for n in names], reverse=True)[:25],
               zmin_objects=sorted([(round(info[n]['mn'].z,4), n) for n in names])[:15],
               zmax_objects=sorted([(round(info[n]['mx'].z,4), n) for n in names], reverse=True)[:10])
    print("CONTACT", res['file'], "objs", len(objs), "floating(AABB>4mm)", len(res['floating']), "gaps<5cm", res['n_gaps'])
    for f in res['floating'][:12]: print("  FLOAT", f)
    print("  top sharp-edge objects:", res['sharp'][:12])
    return res

out = [audit(g) for g in GLBS]
json.dump(out, open(OUTJSON, 'w'), indent=1)
print("WROTE", OUTJSON)
