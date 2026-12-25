# Full coplanar-pair dump using the exact m2 visual_audit bucketing/clip predicates.
# Usage: blender --background --python copl_probe.py -- <glb> <out.json>
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

# global bbox (same as m2)
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
if size <= 0:
    size = 1.0

obj_names = [o.name for o in meshes]
all_faces = []  # (oi, poly_idx, vs, n, matname)
for oi, o in enumerate(meshes):
    me = o.data
    mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (nmat @ p.normal).normalized()
        if n.length < 0.5:
            continue
        matname = o.material_slots[p.material_index].material.name if o.material_slots and o.material_slots[p.material_index].material else None
        all_faces.append((oi, p.index, vs, n, matname))

buckets = {}
for fi, (oi, pi, vs, n, matname) in enumerate(all_faces):
    d = n.dot(vs[0])
    key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / max(1e-3, size * 0.0005)))
    buckets.setdefault(key, []).append(fi)

eps2 = max(1e-5, (size * 0.0005) ** 2)
copl_tol = max(0.0008, size * 0.0008)

def tris2(pts2):
    return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]

def clip_poly(t1, t2):
    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5
    def ccw(poly):
        return poly if area2(poly) >= 0 else list(reversed(poly))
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
    return out

pairs = []
for key, fis in buckets.items():
    if len(fis) < 2 or len(fis) > 4000:
        continue
    n = all_faces[fis[0]][3]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized()
    v = n.cross(u).normalized()
    proj = {}
    for fi in fis:
        vs = all_faces[fi][2]
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(fis, key=lambda fi: proj[fi][0])
    for ii in range(len(arr)):
        fi = arr[ii]
        ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj]
            bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9:
                break
            if bb[1] >= ab[3] or bb[3] <= ab[1]:
                continue
            n1 = all_faces[fi][3]; n2 = all_faces[fj][3]
            if abs(n1.dot(n2)) < 0.997:
                continue
            p0 = all_faces[fi][2][0]
            dev = 0.0
            for p in all_faces[fj][2]:
                dd = abs(n1.dot(p - p0))
                if dd > dev:
                    dev = dd
            if dev > copl_tol:
                continue
            t1s = tris2(ab[4]); t2s = tris2(bb[4])
            area = 0.0
            cpts = []
            for t1 in t1s:
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in t2s:
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                        continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                        continue
                    cp = clip_poly(t1, t2)
                    if len(cp) >= 3:
                        ar = 0.5 * sum(cp[i][0] * cp[(i + 1) % len(cp)][1] - cp[(i + 1) % len(cp)][0] * cp[i][1] for i in range(len(cp)))
                        a_abs = abs(ar)
                        area += a_abs
                        if a_abs > 1e-12:
                            cpts.append((cp, a_abs))
            if area > eps2:
                same_side = n1.dot(n2) > 0
                nrmv = n1 if same_side else -n1
                oi, pi, vs, _, matname = all_faces[fi]
                oj, pj, vsj, _, matnamej = all_faces[fj]
                ca = [round(sum(p[k] for p in vs) / len(vs), 4) for k in range(3)]
                cb = [round(sum(p[k] for p in vsj) / len(vsj), 4) for k in range(3)]
                cent = None
                if cpts:
                    tot = sum(ar for _, ar in cpts)
                    ux = sum(sum(p[0] for p in cp) / len(cp) * ar for cp, ar in cpts) / tot
                    uy = sum(sum(p[1] for p in cp) / len(cp) * ar for cp, ar in cpts) / tot
                    nd = n.dot(vs[0])
                    cent = [round((u * ux + v * uy + n * nd)[k], 4) for k in range(3)]
                pairs.append({
                    "a": obj_names[oi], "b": obj_names[oj],
                    "pa": pi, "pb": pj,
                    "ma": matname, "mb": matnamej,
                    "same_side": bool(same_side), "area": round(area, 6),
                    "point": cent, "normal": [round(nrmv.x, 4), round(nrmv.y, 4), round(nrmv.z, 4)],
                    "n": [round(n1.x, 4), round(n1.y, 4), round(n1.z, 4)],
                    "d": round(n1.dot(vs[0]), 5),
                    "ca": ca, "cb": cb,
                    "va": [[round(p[k], 5) for k in range(3)] for p in vs],
                    "vb": [[round(p[k], 5) for k in range(3)] for p in vsj],
                    "visible": bool(nrmv.z >= -0.5),
                })

pairs.sort(key=lambda x: -x["area"])
vis = [p for p in pairs if p["visible"]]
down = [p for p in pairs if not p["visible"]]
objinfo = []
for o in meshes:
    mn = [1e9]*3; mx = [-1e9]*3
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    objinfo.append({"name": o.name, "verts": len(o.data.vertices), "polys": len(o.data.polygons),
                    "tris": sum(len(p.vertices) - 2 for p in o.data.polygons),
                    "mats": [s.material.name if s.material else None for s in o.material_slots],
                    "min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx]})
res = {"glb": GLB, "size": size, "copl_tol": copl_tol, "eps2": eps2,
       "bbox_min": [round(v, 5) for v in mns], "bbox_max": [round(v, 5) for v in mxs],
       "objects": objinfo,
       "n_pairs": len(pairs), "n_visible_pairs": len(vis), "n_down_pairs": len(down),
       "vis_area": round(sum(p["area"] for p in vis), 4), "down_area": round(sum(p["area"] for p in down), 4),
       "pairs": pairs}
json.dump(res, open(OUT, "w"), indent=1)
print("COPL_PROBE", OUT, "n_pairs", len(pairs), "vis", len(vis), round(res["vis_area"], 4), "down", len(down), round(res["down_area"], 4))
