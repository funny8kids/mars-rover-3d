"""Diagnostic for high_bay.glb: reproduce m2 visual_audit coplanar pairs,
non-manifold edges, and below-ground components with attribution.
Run: blender --background --python diag.py -- <glb> [out.json]
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1]) if len(argv) > 1 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
obj_names = [o.name for o in meshes]

mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
size = max((mxs - mns)[i] for i in range(3))
weld_eps = max(1e-5, size * 2e-5)
print("SIZE", size, "weld_eps", weld_eps, "copl_tol", max(0.0008, size*0.0008))

# ---------- nonmanifold edges per object (bmesh welded) ----------
nm_info = []
for oi, o in enumerate(meshes):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bm.normal_update()
    for e in bm.edges:
        lf = len(e.link_faces)
        if lf > 2:
            cen = (e.verts[0].co + e.verts[1].co) / 2
            nm_info.append(dict(obj=o.name, nfaces=lf,
                                a=[round(v, 4) for v in e.verts[0].co],
                                b=[round(v, 4) for v in e.verts[1].co],
                                cen=[round(v, 4) for v in cen],
                                len=round((e.verts[0].co - e.verts[1].co).length, 5),
                                face_area=[round(f.calc_area(), 6) for f in e.link_faces],
                                face_n=[[round(v, 3) for v in f.normal] for f in e.link_faces]))
    bm.free()
print("NM_EDGES", len(nm_info))
for r in nm_info:
    print("  NM", json.dumps(r))

# ---------- below-zero components ----------
def components_of_object(o):
    me = o.data
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    eps = weld_eps
    key = {}
    p = {}
    def find(a):
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]
            a = p[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            p[ra] = rb
    vk = []
    for v in vs:
        k = (round(v.x / eps), round(v.y / eps), round(v.z / eps))
        vk.append(key.setdefault(k, len(key)))
    tri_ids = []
    for poly in me.polygons:
        ids = [vk[i] for i in poly.vertices]
        for i in range(1, len(ids)):
            union(ids[0], ids[i])
        tri_ids.append(ids)
    comps = {}
    for ti, ids in enumerate(tri_ids):
        comps.setdefault(find(ids[0]), []).append(ti)
    out = []
    for r, tl in comps.items():
        mn = [1e9] * 3; mx = [-1e9] * 3
        for ti in tl:
            for vi in me.polygons[ti].vertices:
                v = vs[vi]
                for k in range(3):
                    mn[k] = min(mn[k], v[k]); mx[k] = max(mx[k], v[k])
        out.append(dict(root=r, tris=tl, min=[round(x, 4) for x in mn], max=[round(x, 4) for x in mx]))
    return out

below = []
shells_all = {}
poly_shell = {}
for oi, o in enumerate(meshes):
    comps = components_of_object(o)
    shells_all[o.name] = comps
    m = {}
    for ci, c in enumerate(comps):
        for ti in c['tris']:
            m[ti] = ci
        if c['min'][2] < -1e-6:
            below.append(dict(obj=o.name, tris=len(c['tris']), min=c['min'], max=c['max']))
    poly_shell[o.name] = m
print("BELOW_ZERO", len(below))
for r in below:
    print("  BELOW", json.dumps(r))
print("N_SHELLS", {k: len(v) for k, v in shells_all.items()})

# ---------- coplanar pairs, exact audit replica ----------
faces = []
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
        faces.append(dict(fi=len(faces), oi=oi, pi=p.index, vs=vs, n=n, d=d, mi=p.material_index))

buckets = {}
for f in faces:
    n = f['n']
    key = (round(n.x * 50), round(n.y * 50), round(n.z * 50),
           round(f['d'] / max(1e-3, size * 0.0005)))
    buckets.setdefault(key, []).append(f)

copl_tol = max(0.0008, size * 0.0008)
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

pairs = []
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000:
        continue
    n = items[0]['n']
    ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = n.cross(ax).normalized()
    v = n.cross(u).normalized()
    proj = {}
    for it in items:
        pts2 = [(p.dot(u), p.dot(v)) for p in it['vs']]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[it['fi']] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda it: proj[it['fi']][0])
    for ii in range(len(arr)):
        fi = arr[ii]['fi']
        ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj]['fi']
            bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9:
                break
            if bb[1] >= ab[3] or bb[3] <= ab[1]:
                continue
            n1 = arr[ii]['n']; n2 = arr[jj]['n']
            if abs(n1.dot(n2)) < 0.997:
                continue
            p0 = arr[ii]['vs'][0]
            pj = arr[jj]['vs']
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
            if area > eps2:
                same_side = n1.dot(n2) > 0
                nrmv = n1 if same_side else -n1
                ctr = [sum(p[k] for p in arr[ii]['vs']) / len(arr[ii]['vs']) for k in range(3)]
                sa = poly_shell[obj_names[arr[ii]['oi']]][arr[ii]['pi']]
                sb = poly_shell[obj_names[arr[jj]['oi']]][arr[jj]['pi']]
                pairs.append(dict(a=obj_names[arr[ii]['oi']], b=obj_names[arr[jj]['oi']],
                                  fa=fi, fb=fj, oa=arr[ii]['oi'], ob=arr[jj]['oi'],
                                  sa=sa, sb=sb,
                                  bba=shells_all[obj_names[arr[ii]['oi']]][sa]['min'] + shells_all[obj_names[arr[ii]['oi']]][sa]['max'],
                                  bbb=shells_all[obj_names[arr[jj]['oi']]][sb]['min'] + shells_all[obj_names[arr[jj]['oi']]][sb]['max'],
                                  same=same_side, area=area,
                                  n=[round(nrmv.x, 3), round(nrmv.y, 3), round(nrmv.z, 3)],
                                  dev=round(dev, 5),
                                  pa=[round(x, 3) for x in ctr],
                                  pb=[round(sum(p[k] for p in arr[jj]['vs']) / len(arr[jj]['vs']), 3) for k in range(3)]))

vis = [p for p in pairs if p['n'][2] >= -0.5]
print("COPL pairs", len(pairs), "vis", len(vis), "vis_area", round(sum(p['area'] for p in vis), 4),
      "tot_area", round(sum(p['area'] for p in pairs), 4))

agg = {}
for p in vis:
    k = (tuple(sorted((p['a'], p['b']))), p['n'][0], p['n'][1], p['n'][2])
    r = agg.setdefault(k, dict(area=0.0, n=0, devmin=9, devmax=0, pts=[]))
    r['area'] += p['area']; r['n'] += 1
    r['devmin'] = min(r['devmin'], p['dev']); r['devmax'] = max(r['devmax'], p['dev'])
    if len(r['pts']) < 4:
        r['pts'].append(p['pa'])
print("AGG by (pair,normal):")
for k, r in sorted(agg.items(), key=lambda kv: -kv[1]['area']):
    print("  %-45s n=(%g,%g,%g) area=%8.4f pairs=%4d dev=[%.4f..%.4f] pts=%s" % (
        "%s~%s" % k[0], k[1], k[2], k[3], r['area'], r['n'], r['devmin'], r['devmax'], r['pts']))

agg2 = {}
for p in vis:
    f = faces[p['fa']]; n = f['n']; d = n.dot(f['vs'][0])
    k = (tuple(sorted((p['a'], p['b']))), tuple(round(x, 1) for x in (n.x, n.y, n.z)), round(d, 1))
    r = agg2.setdefault(k, dict(area=0.0, n=0))
    r['area'] += p['area']; r['n'] += 1
print("AGG by (pair,normal,plane):")
for k, r in sorted(agg2.items(), key=lambda kv: -kv[1]['area']):
    print("  %-40s n=%s d~%s area=%8.4f pairs=%4d" % ("%s~%s" % k[0], k[1], k[2], r['area'], r['n']))

print("AGG by (pair,shells):")
aggS = {}
for p in vis:
    k = (p['a'], p['sa'], p['b'], p['sb'])
    r = aggS.setdefault(k, dict(area=0.0, n=0, nrm=p['n'], bba=p['bba'], bbb=p['bbb'],
                                 pa=p['pa'], pb=p['pb']))
    r['area'] += p['area']; r['n'] += 1
for k, r in sorted(aggS.items(), key=lambda kv: -kv[1]['area']):
    print("  %s#%d~%s#%d n=%s area=%.4f pairs=%d" % (k[0], k[1], k[2], k[3], r['nrm'], r['area'], r['n']))
    print("      A bbox=%s pa=%s" % (r['bba'], r['pa']))
    print("      B bbox=%s pb=%s" % (r['bbb'], r['pb']))

if OUT:
    dump = dict(size=size, weld_eps=weld_eps, copl_tol=copl_tol,
                nm=nm_info, below=below,
                pairs=[dict(a=p['a'], b=p['b'], same=p['same'], area=round(p['area'], 5),
                            n=p['n'], dev=p['dev'], pa=p['pa'], pb=p['pb'],
                            fa=p['fa'], fb=p['fb'], sa=p['sa'], sb=p['sb'],
                            bba=p['bba'], bbb=p['bbb']) for p in pairs])
    with open(OUT, 'w') as f:
        json.dump(dump, f, indent=1)
    print("WROTE", OUT)
