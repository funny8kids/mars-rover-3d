# Coplanar-overlap probe (same tolerance logic as visual_audit.py) — prints full pair detail.
# Usage: blender --background --python scripts/coplanar_probe.py -- <asset> <glb>
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSET = argv[0]
GLB = argv[1]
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
q = max(1e-3, size * 0.0005)
copl_tol = max(0.0008, size * 0.0008)
print("PROBE size=%.2f bucket_q=%.4f copl_tol=%.4f" % (size, q, copl_tol))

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
        key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / q))
        buckets.setdefault(key, []).append((len(all_faces), vs, n, oi, p.material_index))
        all_faces.append((vs, n, oi, o.name, p.material_index))
matname = {}
for oi, o in enumerate(meshes):
    for i, s in enumerate(o.material_slots):
        matname[(oi, i)] = s.material.name if s.material else '?'

eps2 = max(1e-5, (size * 0.0005) ** 2)


def tri2(pts2):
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


pairs = []
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = items[0][2]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized()
    v = n.cross(u).normalized()
    proj = {}
    for (fi, vs, nn, oi, mi) in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [p[0] for p in pts2]; ys = [p[1] for p in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it[0]][0])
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
            p0 = arr[ii][1][0]
            dev = max(abs(n1.dot(p - p0)) for p in arr[jj][1])
            if dev > copl_tol:
                continue
            area = 0.0
            for t1 in tri2(ab[4]):
                for t2 in tri2(bb[4]):
                    area += clip_area(t1, t2)
            if area > eps2:
                va = arr[ii][1]; vb = arr[jj][1]
                pairs.append((area, arr[ii][3], matname.get((arr[ii][3], arr[ii][4]), '?'),
                              matname.get((arr[jj][3], arr[jj][4]), '?'),
                              [round(x, 2) for x in n1],
                              [round(min(p[k] for p in va), 2) for k in range(3)],
                              [round(max(p[k] for p in va), 2) for k in range(3)],
                              [round(min(p[k] for p in vb), 2) for k in range(3)],
                              [round(max(p[k] for p in vb), 2) for k in range(3)]))
pairs.sort(key=lambda x: -x[0])
print("COPLANAR_PAIRS", len(pairs), "area", round(sum(p[0] for p in pairs), 2))
for (ar, oi, ma, mb, nrm, amin, amax, bmin, bmax) in pairs[:300]:
    print("  %.2f  %-10s %s/%s n=%s  A=%s..%s  B=%s..%s" % (ar, meshes[oi].name, ma, mb, nrm, amin, amax, bmin, bmax))
