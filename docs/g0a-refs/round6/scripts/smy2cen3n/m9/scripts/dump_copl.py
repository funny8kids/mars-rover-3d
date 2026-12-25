# Diagnostic: full coplanar-pair dump replicating visual_audit.py's algorithm exactly.
# usage: blender -b --python dump_copl.py -- <glb> <out.json>
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
glb, outp = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']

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
faces = []  # (oi, pidx, vs_world, n_world, mi)
buckets = {}
for oi, o in enumerate(meshes):
    me = o.data
    mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (nmat @ p.normal).normalized()
        if n.length < 0.5:
            continue
        d = n.dot(vs[0])
        key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / max(1e-3, size * 0.0005)))
        fi = len(faces)
        faces.append((oi, p.index, vs, n, p.material_index))
        buckets.setdefault(key, []).append(fi)

def tris2(pts2):
    return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]

def clip_area(t1, t2):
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
    return abs(area2(out)) if len(out) >= 3 else 0.0

eps2 = max(1e-5, (size * 0.0005) ** 2)
copl_tol = max(0.0008, size * 0.0008)
pairs = []
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = faces[items[0]][3]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized()
    v = n.cross(u).normalized()
    proj = {}
    for fi in items:
        vs = faces[fi][2]
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda fi: proj[fi][0])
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
            n1 = faces[fi][3]; n2 = faces[fj][3]
            if abs(n1.dot(n2)) < 0.997:
                continue
            p0 = faces[fi][2][0]
            dev = max(abs(n1.dot(p - p0)) for p in faces[fj][2])
            if dev > copl_tol:
                continue
            area = 0.0
            t1s = tris2(ab[4]); t2s = tris2(bb[4])
            for t1 in t1s:
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in t2s:
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                        continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                        continue
                    area += clip_area(t1, t2)
            if area > eps2:
                same_side = n1.dot(n2) > 0
                nrmv = n1 if same_side else -n1
                ctr = [sum(p[k] for p in faces[fi][2]) / len(faces[fi][2]) for k in range(3)]
                pairs.append({
                    "a": obj_names[faces[fi][0]], "b": obj_names[faces[fj][0]],
                    "a_poly": faces[fi][1], "b_poly": faces[fj][1],
                    "same_side": bool(same_side), "area": area,
                    "point": [round(x, 4) for x in ctr],
                    "normal": [round(x, 3) for x in nrmv],
                    "dev": round(dev, 5),
                    "bucket_key": list(key),
                    "a_plane_d": round(n1.dot(faces[fi][2][0]), 5),
                    "b_plane_d": round(n2.dot(faces[fj][2][0]), 5),
                    "a_center": [round(sum(p[k] for p in faces[fi][2]) / len(faces[fi][2]), 4) for k in range(3)],
                    "b_center": [round(sum(p[k] for p in faces[fj][2]) / len(faces[fj][2]), 4) for k in range(3)],
                })

# per-object info
objs = []
for oi, o in enumerate(meshes):
    me = o.data
    mw = o.matrix_world
    wmin = Vector((1e9,)*3); wmax = Vector((-1e9,)*3)
    lmin = Vector((1e9,)*3); lmax = Vector((-1e9,)*3)
    for v in me.vertices:
        w = mw @ v.co
        for i in range(3):
            wmin[i] = min(wmin[i], w[i]); wmax[i] = max(wmax[i], w[i])
            lmin[i] = min(lmin[i], v.co[i]); lmax[i] = max(lmax[i], v.co[i])
    objs.append({"name": o.name, "tris": sum(len(p.vertices) - 2 for p in me.polygons),
                 "world_min": [round(x, 4) for x in wmin], "world_max": [round(x, 4) for x in wmax],
                 "local_min": [round(x, 4) for x in lmin], "local_max": [round(x, 4) for x in lmax],
                 "loc": [round(x, 4) for x in o.location]})

visible = [p for p in pairs if p["normal"][2] >= -0.5]
down = [p for p in pairs if p["normal"][2] < -0.5]

def agg(lst):
    g = {}
    for p in lst:
        k = (p["a"], p["b"]) if p["a"] <= p["b"] else (p["b"], p["a"])
        nk = (k[0], k[1], round(p["normal"][0], 1), round(p["normal"][1], 1), round(p["normal"][2], 1))
        r = g.setdefault(nk, {"area": 0.0, "n": 0})
        r["area"] += p["area"]; r["n"] += 1
    return [{"pair": list(k), "area": round(v["area"], 4), "n": v["n"]} for k, v in sorted(g.items(), key=lambda kv: -kv[1]["area"])]

out = {
    "size": size, "copl_tol": copl_tol, "d_bucket": max(1e-3, size * 0.0005),
    "n_pairs": len(pairs),
    "visible_area": round(sum(p["area"] for p in visible), 4),
    "visible_pairs": len(visible),
    "down_area": round(sum(p["area"] for p in down), 4),
    "down_pairs": len(down),
    "visible_by_pair": agg(visible),
    "down_by_pair": agg(down),
    "pairs_visible": sorted(visible, key=lambda p: -p["area"]),
    "pairs_down": sorted(down, key=lambda p: -p["area"])[:80],
    "objects": objs,
}
os.makedirs(os.path.dirname(outp), exist_ok=True)
json.dump(out, open(outp, "w"), indent=1)
print("DUMP_DONE", len(pairs), "visible", out["visible_area"], "down", out["down_area"])
