# Coplanar overlapping face detector (z-fight proxy).
# Run: blender --background --python scripts/coplanar_check.py -- <in.glb> <out.json>
import bpy, bmesh, sys, json, math, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
SRC, OUTJ = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

objs = [o for o in bpy.data.objects if o.type == 'MESH']
items = []
for o in objs:
    mw = o.matrix_world
    me = o.data
    me.calc_loop_triangles()
    co = [mw @ v.co for v in me.vertices]
    tris = []
    for lt in me.loop_triangles:
        a, b, c = co[lt.vertices[0]], co[lt.vertices[1]], co[lt.vertices[2]]
        n = (b - a).cross(c - a)
        if n.length < 1e-12: continue
        n.normalize()
        d = n.dot(a)
        tris.append((a, b, c, n, d))
    xs = [v.x for v in co]; ys = [v.y for v in co]; zs = [v.z for v in co]
    items.append(dict(name=o.name, tris=tris, bbox=([min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)])))

def bbox_overlap(A, B, eps=1e-5):
    for i in range(3):
        if A[0][i] > B[1][i] + eps or B[0][i] > A[1][i] + eps: return False
    return True

def tri_plane_key(t):
    a, b, c, n, d = t
    k = max(range(3), key=lambda i: abs(n[i]))
    if n[k] < 0:
        n = -n; d = -d
    return n, d

def clip_area_2d(P, Q):
    def inside(p, a, b):
        return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0]) >= -1e-12
    def inter(p1, p2, a, b):
        x1,y1 = p1; x2,y2 = p2; x3,y3 = a; x4,y4 = b
        den = (x1-x2)*(y3-y4) - (y1-y2)*(x3-x4)
        if abs(den) < 1e-15: return p2
        t = ((x1-x3)*(y3-y4) - (y1-y3)*(x3-x4)) / den
        return (x1 + t*(x2-x1), y1 + t*(y2-y1))
    out = list(P)
    for i in range(len(Q)):
        a, b = Q[i], Q[(i+1) % len(Q)]
        inp = out; out = []
        if not inp: break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b): out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    if len(out) < 3: return 0.0
    ar = 0.0
    for i in range(len(out)):
        x1,y1 = out[i]; x2,y2 = out[(i+1) % len(out)]
        ar += x1*y2 - x2*y1
    return abs(ar) / 2

def plane_basis(n):
    k = max(range(3), key=lambda i: abs(n[i]))
    if k == 0: u = Vector((0, 1, 0))
    elif k == 1: u = Vector((0, 0, 1))
    else: u = Vector((1, 0, 0))
    u = (u - n * u.dot(n)).normalized()
    w = n.cross(u).normalized()
    return u, w

res = []
for i in range(len(items)):
    for j in range(i+1, len(items)):
        A, B = items[i], items[j]
        if not bbox_overlap(A['bbox'], B['bbox']): continue
        # bucket B tris by plane key (round d, normal to 3 decimals)
        buckets = {}
        for tb in B['tris']:
            nb, db = tri_plane_key(tb)
            key = (round(nb.x, 2), round(nb.y, 2), round(nb.z, 2), round(db, 3))
            buckets.setdefault(key, []).append(tb)
        for ta in A['tris']:
            na, da = tri_plane_key(ta)
            # candidate buckets within d tolerance
            for (kx, ky, kz, kd) in buckets:
                if abs(kd - da) > 6e-4: continue
                if abs(kx - na.x) > 0.02 or abs(ky - na.y) > 0.02 or abs(kz - na.z) > 0.02: continue
                u, w = plane_basis(na)
                PA = [(u.dot(p), w.dot(p)) for p in ta[:3]]
                for tb in buckets[(kx, ky, kz, kd)]:
                    nb, db = tri_plane_key(tb)
                    if abs(db - da) > 2e-4 or (nb - na).length > 2e-3: continue
                    PB = [(u.dot(p), w.dot(p)) for p in tb[:3]]
                    area = clip_area_2d(PA, PB)
                    if area > 2e-5:
                        ctr = (ta[0] + ta[1] + ta[2] + tb[0] + tb[1] + tb[2]) / 6
                        res.append(dict(a=A['name'], b=B['name'], area=round(area, 6),
                                        normal=[round(x, 3) for x in na],
                                        center=[round(x, 3) for x in ctr]))
agg = {}
for r in res:
    key = (r['a'], r['b'])
    e = agg.setdefault(key, dict(a=r['a'], b=r['b'], area=0.0, faces=0, centers=[]))
    e['area'] += r['area']; e['faces'] += 1
    if len(e['centers']) < 4: e['centers'].append(r['center'])
out = sorted([dict(a=v['a'], b=v['b'], area=round(v['area'], 5), faces=v['faces'],
                   sample_centers=v['centers']) for v in agg.values()], key=lambda x: -x['area'])
os.makedirs(os.path.dirname(os.path.abspath(OUTJ)), exist_ok=True)
json.dump(out, open(OUTJ, 'w'), indent=1)
print("COPLANAR_DONE", SRC, "pairs", len(out), "top", [(x['a'], x['b'], x['area']) for x in out[:5]])
