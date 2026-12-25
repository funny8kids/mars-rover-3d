# Detailed coplanar + nonmanifold probe for gantry_service.glb, replicating m2 visual_audit logic
# Usage: blender --background --python probe_gantry.py -- <glb> <out.json>
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb = os.path.abspath(argv[0]); outp = os.path.abspath(argv[1])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
mns = Vector((1e9,)*3); mxs = Vector((-1e9,)*3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)

obj_names = []
mats_names = []
face_owner = []
face_mat = []
all_faces = []
buckets = {}
for oi, o in enumerate(meshes):
    me = o.data; mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    obj_names.append(o.name)
    mats_names.append([m.name if m else None for m in me.materials])
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (nmat @ p.normal).normalized()
        if n.length < 0.5:
            continue
        d = n.dot(vs[0])
        key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / max(1e-3, size * 0.0005)))
        fi = len(all_faces)
        face_owner.append(oi); face_mat.append(p.material_index)
        all_faces.append((vs, n, oi, p.material_index, p.index))
        buckets.setdefault(key, []).append((fi, vs, n, oi, p.material_index))

def tris2(pts2):
    return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]

def area2(poly):
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return s * 0.5

def ccw(poly):
    return poly if area2(poly) >= 0 else list(reversed(poly))

def clip_area(t1, t2):
    a = ccw(list(t1)); b = ccw(list(t2))
    out = a
    for i in range(len(b)):
        x1, y1 = b[i]; x2, y2 = b[(i + 1) % len(b)]
        inp = out; out = []
        if not inp:
            break
        ex, ey = x2 - x1, y2 - y1
        def side(p):
            return ex * (p[1] - y1) - ey * (p[0] - x1)
        prev = inp[-1]; sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0

pairs = []
eps2 = max(1e-5, (size * 0.0005) ** 2)
copl_tol = max(0.0008, size * 0.0008)
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = items[0][2]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized(); v = n.cross(u).normalized()
    proj = {}
    for (fi, vs, nn, oi, mi) in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it[0]][0])
    for ii in range(len(arr)):
        fi = arr[ii][0]; ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj][0]; bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9:
                break
            if bb[1] >= ab[3] or bb[3] <= ab[1]:
                continue
            n1 = arr[ii][2]; n2 = arr[jj][2]
            if abs(n1.dot(n2)) < 0.997:
                continue
            p0 = arr[ii][1][0]; pj = arr[jj][1]
            dev = 0.0
            for p in pj:
                dd = abs(n1.dot(p - p0))
                if dd > dev: dev = dd
            if dev > copl_tol:
                continue
            t1s = tris2(ab[4]); t2s = tris2(bb[4])
            area = 0.0
            for t1 in t1s:
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in t2s:
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1: continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1: continue
                    area += clip_area(t1, t2)
            if area > eps2:
                same = n1.dot(n2) > 0
                nrmv = n1 if same else -n1
                vis = nrmv.z >= -0.5
                pairs.append({
                    "i": fi, "j": fj, "area": round(area, 6), "same_side": bool(same),
                    "visible": bool(vis), "dev": round(dev, 5),
                    "mat_i": mats_names[arr[ii][3]][arr[ii][4]],
                    "mat_j": mats_names[arr[jj][3]][arr[jj][4]],
                    "pi": arr[ii][4], "pj": arr[jj][4],
                    "n": [round(x, 2) for x in nrmv],
                    "ci": [round(sum(p[k] for p in arr[ii][1]) / len(arr[ii][1]), 4) for k in range(3)],
                    "cj": [round(sum(p[k] for p in arr[jj][1]) / len(arr[jj][1]), 4) for k in range(3)],
                    "vi": [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in arr[ii][1]],
                    "vj": [[round(p.x, 4), round(p.y, 4), round(p.z, 4)] for p in arr[jj][1]],
                    "key": key,
                })

print("PROBE pairs=%d vis=%d area=%.4f vis_area=%.4f" % (
    len(pairs), sum(1 for p in pairs if p['visible']),
    sum(p['area'] for p in pairs), sum(p['area'] for p in pairs if p['visible'])))

# ---- non-manifold edges after weld ----
nm_recs = []
dup_recs = []
for oi, o in enumerate(meshes):
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    for e in bm.edges:
        if len(e.link_faces) > 2:
            mid = (e.verts[0].co + e.verts[1].co) / 2
            nm_recs.append({
                "obj": o.name, "mid": [round(x, 4) for x in mid],
                "a": [round(x, 4) for x in e.verts[0].co], "b": [round(x, 4) for x in e.verts[1].co],
                "nfaces": len(e.link_faces), "len": round(e.calc_length(), 5),
                "faces": [{
                    "idx": f.index,
                    "mat": mats_names[oi][f.material_index],
                    "center": [round(x, 4) for x in f.calc_center_median()],
                    "area": round(f.calc_area(), 6),
                    "nv": len(f.verts),
                    "verts": [[round(x, 4) for x in v.co] for v in f.verts],
                } for f in e.link_faces],
            })
    bm.free()

# ---- duplicate face groups ----
dup_map = {}
for oi, o in enumerate(meshes):
    me = o.data; mw = o.matrix_world
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        k = tuple(sorted((round(v.x, 4), round(v.y, 4), round(v.z, 4)) for v in vs))
        dup_map.setdefault(k, []).append((p.index, mats_names[oi][p.material_index]))
dups = []
for k, g in dup_map.items():
    if len(g) > 1:
        dups.append({"n": len(g), "faces": g})

json.dump({"size": size, "weld_eps": weld_eps, "copl_tol": copl_tol,
           "pairs": pairs, "nm_edges": nm_recs, "dup_groups": dups}, open(outp, "w"), indent=0)
print("PROBE nm=%d dup_groups=%d -> %s" % (len(nm_recs), len(dups), outp))
