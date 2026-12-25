# Full coplanar-pair diagnostic reproducing m2 visual_audit.py's bucket/tolerance logic,
# but reporting EVERY pair (up to a cap) with object names, polygon indices and world coords.
# Usage: blender --background --python copl_diag.py -- <glb> <out.json> [min_area]
import bpy, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = argv[0]
OUT = argv[1]
MIN_AREA = float(argv[2]) if len(argv) > 2 else 0.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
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

buckets = {}
all_faces = []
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
        buckets.setdefault(key, []).append((len(all_faces), vs, n, oi, p.material_index, p.index))
        all_faces.append((vs, n, oi))

coplanar = []
coplanar_count = 0
vis_area = 0.0
down_area = 0.0
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = items[0][2]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized()
    v = n.cross(u).normalized()
    proj = {}
    for (fi, vs, nn, oi, mi, pidx) in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it[0]][0])
    eps2 = max(1e-5, (size * 0.0005) ** 2)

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

    for ii in range(len(arr)):
        fi = arr[ii][0]
        ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj][0]
            bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9:
                break
            if bb[1] >= ab[3] or bb[3] <= ab[1]:
                continue
            n1 = arr[ii][2]; n2 = arr[jj][2]
            if abs(n1.dot(n2)) < 0.997:
                continue
            copl_tol = max(0.0008, size * 0.0008)
            p0 = arr[ii][1][0]
            pj = arr[jj][1]
            dev = 0.0
            for p in pj:
                dd = abs(n1.dot(p - p0))
                if dd > dev:
                    dev = dd
            if dev > copl_tol:
                continue
            t1s = tris2(ab[4]); t2s = tris2(bb[4])
            area = 0.0
            for t1 in t1s:
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in t2s:
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                        continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                        continue
                    area += clip_area(t1, t2)
            if area > eps2 and area >= MIN_AREA:
                coplanar_count += 1
                same_side = n1.dot(n2) > 0
                nrmv = n1 if same_side else -n1
                vis = nrmv.z >= -0.5
                if vis:
                    vis_area += area
                else:
                    down_area += area
                a_item = arr[ii]; b_item = arr[jj]
                coplanar.append({
                    "a": meshes[a_item[3]].name, "b": meshes[b_item[3]].name,
                    "a_poly": a_item[5], "b_poly": b_item[5],
                    "same_side": bool(same_side), "vis": bool(vis),
                    "area": round(area, 5), "dev": round(dev, 6),
                    "a_n": [round(x, 4) for x in n1], "b_n": [round(x, 4) for x in n2],
                    "a_pts": [[round(x, 4) for x in p] for p in a_item[1]],
                    "b_pts": [[round(x, 4) for x in p] for p in b_item[1]],
                    "a_mat": a_item[4], "b_mat": b_item[4],
                    "plane_d": round(n1.dot(a_item[1][0]), 5),
                })
coplanar.sort(key=lambda x: -x["area"])
res = {"glb": GLB, "size": size, "n_pairs": coplanar_count, "vis_area": round(vis_area, 4),
       "down_area": round(down_area, 4), "pairs": coplanar}
with open(OUT, "w") as f:
    json.dump(res, f, indent=1)
print("COPL_DIAG pairs=%d vis_area=%.3f down_area=%.3f -> %s" % (coplanar_count, vis_area, down_area, OUT))
