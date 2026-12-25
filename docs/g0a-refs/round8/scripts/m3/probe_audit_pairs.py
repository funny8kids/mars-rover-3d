import bpy, sys, os, math
from mathutils import Vector, kdtree
argv = sys.argv[sys.argv.index("--") + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
o = meshes[0]
me = o.data
mw = o.matrix_world
size = 840.0
tol_bucket = max(1e-3, size * 0.0005)
copl_tol = max(0.0008, size * 0.0008)
eps2 = max(1e-5, (size * 0.0005) ** 2)
faces = []
for p in me.polygons:
    vs = [mw @ me.vertices[vi].co for vi in p.vertices]
    nmat = mw.inverted().transposed().to_3x3()
    n = (nmat @ p.normal).normalized()
    d = n.dot(vs[0])
    faces.append((p.index, vs, n, p.material_index))
buckets = {}
for fi, vs, n, mi in faces:
    key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / tol_bucket))
    buckets.setdefault(key, []).append((fi, vs, n, mi))
print("nfaces", len(faces), "buckets", len(buckets))
# near-duplicate vertex pairs (weld 0.0168)
kd = kdtree.KDTree(len(me.vertices))
for i, v in enumerate(me.vertices):
    kd.insert(mw @ v.co, i)
kd.balance()
eps = size * 2e-5
pairs = []
for i, v in enumerate(me.vertices):
    w = mw @ v.co
    res = kd.find_range(w, eps)
    for (co, j, dist) in res:
        if j > i and dist > 0:
            pairs.append((round(dist, 5), [round(c, 3) for c in w], j))
print("near_duplicate_pairs", len(pairs), pairs[:12])

def tri_area(a, b, c): return ((b - a).cross(c - a)).length * 0.5
def tris2(pts2): return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]
def clip_area(t1, t2):
    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5
    def ccw(poly): return poly if area2(poly) >= 0 else list(reversed(poly))
    a = ccw(list(t1)); b = ccw(list(t2))
    out = a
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
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0

found = []
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = items[0][2]
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized(); v = n.cross(u).normalized()
    proj = {}
    for (fi, vs, nn, mi) in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in vs]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it[0]][0])
    for ii in range(len(arr)):
        fi = arr[ii][0]; ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj][0]; bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9: break
            if bb[1] >= ab[3] or bb[3] <= ab[1]: continue
            n1 = arr[ii][2]; n2 = arr[jj][2]
            if abs(n1.dot(n2)) < 0.997: continue
            p0 = arr[ii][1][0]
            dev = max(abs(n1.dot(p - p0)) for p in arr[jj][1])
            if dev > copl_tol: continue
            area = 0.0
            for t1 in tris2(ab[4]):
                ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                for t2 in tris2(bb[4]):
                    if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1: continue
                    if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1: continue
                    area += clip_area(t1, t2)
            if area > eps2:
                found.append((area, arr[ii], arr[jj], dev))
found.sort(key=lambda x: -x[0])
print("FOUND", len(found))
for area, A, B, dev in found[:20]:
    mnames = [s.material.name if s.material else None for s in o.material_slots]
    print(" area %.4f dev %.3f  nA %s nB %s  A_c %s B_c %s  A_mat %s B_mat %s" % (
        area, dev, [round(c, 3) for c in A[2]], [round(c, 3) for c in B[2]],
        [round(sum(p[k] for p in A[1]) / len(A[1]), 2) for k in range(3)],
        [round(sum(p[k] for p in B[1]) / len(B[1]), 2) for k in range(3)],
        mnames[A[3]], mnames[B[3]]))
    print("    A verts", [[round(c, 2) for c in p] for p in A[1]])
    print("    B verts", [[round(c, 2) for c in p] for p in B[1]])
