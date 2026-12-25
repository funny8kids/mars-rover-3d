# Detailed coplanar-overlap report for a GLB, same algorithm/tolerances as
# visual_audit.py but prints every offending pair with bounding boxes.
# Run: blender --background --python coplanar_report.py -- <name> [<asset_dir>]
import bpy, sys, os, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
name = argv[0]
asset_dir = argv[1] if len(argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + "/../out"
glb = os.path.join(asset_dir, name + ".glb")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
if size <= 0: size = 1.0

faces = []   # (obj, mat, vs, n, bbox)
for o in meshes:
    me = o.data; mw = o.matrix_world
    nmat = mw.inverted().transposed().to_3x3()
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (nmat @ p.normal).normalized()
        if n.length < 0.5: continue
        d = n.dot(vs[0])
        key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / max(1e-3, size * 0.0005)))
        bb = (min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs), min(v.z for v in vs), max(v.z for v in vs))
        mat = me.materials[p.material_index].name if p.material_index < len(me.materials) and me.materials[p.material_index] else "?"
        faces.append(dict(o=o.name, mat=mat, vs=vs, n=n, key=key, bb=bb, fi=p.index))
buckets = {}
for i, f in enumerate(faces):
    buckets.setdefault(f["key"], []).append(i)

def clip_area(t1, t2):
    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5
    def ccw(poly): return poly if area2(poly) >= 0 else list(reversed(poly))
    a = ccw(list(t1)); b = ccw(list(t2)); out = a
    for i in range(len(b)):
        x1, y1 = b[i]; x2, y2 = b[(i + 1) % len(b)]
        inp = out; out = []
        if not inp: break
        ex, ey = x2 - x1, y2 - y1
        def side(p): return ex * (p[1] - y1) - ey * (p[0] - x1)
        prev = inp[-1]; sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc); out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc); out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0

eps2 = max(1e-5, (size * 0.0005) ** 2)
copl_tol = max(0.0008, size * 0.0008)
pairs = []
for key, idxs in buckets.items():
    if len(idxs) < 2 or len(idxs) > 4000: continue
    n = faces[idxs[0]]["n"]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized(); v = n.cross(u).normalized()
    items = []
    for fi in idxs:
        vs = faces[fi]["vs"]
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        items.append((fi, min(xs), min(ys), max(xs), max(ys), pts2))
    items.sort(key=lambda it: it[1])
    for ii in range(len(items)):
        fi = items[ii][0]; ab = items[ii]
        for jj in range(ii + 1, len(items)):
            fj = items[jj][0]; bb = items[jj]
            if bb[1] >= ab[3] - 1e-9: break
            if bb[2] >= ab[4] or bb[4] <= ab[2]: continue
            n1 = faces[fi]["n"]; n2 = faces[fj]["n"]
            if abs(n1.dot(n2)) < 0.997: continue
            p0 = faces[fi]["vs"][0]; dev = 0.0
            for p in faces[fj]["vs"]:
                dev = max(dev, abs(n1.dot(p - p0)))
            if dev > copl_tol: continue
            t1s = [(ab[5][0], ab[5][i], ab[5][i + 1]) for i in range(1, len(ab[5]) - 1)]
            t2s = [(bb[5][0], bb[5][i], bb[5][i + 1]) for i in range(1, len(bb[5]) - 1)]
            area = 0.0
            for t1 in t1s:
                for t2 in t2s:
                    area += clip_area(t1, t2)
            if area > eps2:
                same = n1.dot(n2) > 0
                nm = n1 if same else -n1
                pairs.append((area, same, nm, dev, faces[fi], faces[fj]))
pairs.sort(key=lambda x: -x[0])
print("COPLANAR_PAIRS", len(pairs), "size", size, "bucket", size * 0.0005)
for (area, same, nm, dev, fa, fb) in pairs:
    def fmt(f):
        b = f["bb"]
        return "%s[%s] x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]" % (f["o"], f["mat"], b[0], b[1], b[2], b[3], b[4], b[5])
    print("A=%8.3f dev=%.3f n=(%.0f,%.0f,%.0f) %s | %s" % (area, dev, nm.x, nm.y, nm.z, fmt(fa), fmt(fb)))
