# Detailed inspection of cryo_tank.glb with the m2 audit's conventions (read-only).
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

GLB = sys.argv[sys.argv.index('--') + 1]
OUTJ = sys.argv[sys.argv.index('--') + 2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == 'MESH']
o = [x for x in meshes if x.name == 'cryo_body'][0]
me = o.data
MW = o.matrix_world
print('materials:', [m.name for m in me.materials])

# ---- per-polygon world data (unwelded, as m2 coplanar) ----
polys = []
for p in me.polygons:
    vs = [MW @ me.vertices[vi].co for vi in p.vertices]
    n = (MW.inverted().transposed().to_3x3() @ p.normal).normalized()
    polys.append(dict(pi=p.index, mat=me.materials[p.material_index].name if me.materials else '?',
                      n=np.array(n), vs=np.array([list(v) for v in vs]),
                      c=np.mean(np.array([list(v) for v in vs]), axis=0)))
print('polys', len(polys))
# bbox
allp = np.concatenate([x['vs'] for x in polys])
print('world bbox', allp.min(0), allp.max(0))

# ---- weld & topology (m2 convention: weld_eps=size*2e-5) ----
size = max(allp.max(0) - allp.min(0))
eps = max(1e-5, size * 2e-5)
bm = bmesh.new(); bm.from_mesh(me); bm.transform(MW)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=eps)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
bm.normal_update()
print('welded: verts', len(bm.verts), 'edges', len(bm.edges), 'faces', len(bm.faces))

# inconsistent edges
inc = []
for e in bm.edges:
    if len(e.link_faces) == 2:
        loops = e.link_loops
        if len(loops) == 2:
            def dirsign(l):
                nxt = l.link_loop_next
                return 1 if (l.vert == e.verts[0] and nxt.vert == e.verts[1]) else -1
            if dirsign(loops[0]) == dirsign(loops[1]):
                inc.append(dict(v0=[round(x,4) for x in e.verts[0].co], v1=[round(x,4) for x in e.verts[1].co],
                                f0=loops[0].face.index, f1=loops[1].face.index))
print('inconsistent edges', len(inc))
for x in inc[:40]: print('  INC', x)

# components (welded) with material & tris & bbox
visited = set(); comps = []
for f in bm.faces:
    if f.index in visited: continue
    st = [f]; visited.add(f.index); fl = []
    while st:
        cur = st.pop(); fl.append(cur)
        for e in cur.edges:
            for nf in e.link_faces:
                if nf.index not in visited:
                    visited.add(nf.index); st.append(nf)
    comps.append(fl)
print('components', len(comps))

# bvh of all welded faces for gap checks
bm.faces.ensure_lookup_table()

# ---- helper: surface distance from a set of points to all OTHER faces ----
# Build bvh from welded mesh triangles
faces_bvh = []
for f in bm.faces:
    vs = [v.co.copy() for v in f.verts]
    for i in range(1, len(vs) - 1):
        faces_bvh.append((vs[0], vs[i], vs[i + 1], f.index))
bvh_verts = [v for t in faces_bvh for v in t[:3]]
bvh_polys = [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(faces_bvh))]
gv = BVHTree.FromPolygons(bvh_verts, bvh_polys)
tri_owner = [t[3] for t in faces_bvh]

# floating components per m2 logic: surface distance > gap_tol
gap_tol = max(0.003, size * 0.002)
search_r = max(0.02, size * 0.012)
print('gap_tol', gap_tol, 'search_r', search_r)
face2comp = {}
for ci, fl in enumerate(comps):
    for f in fl: face2comp[f.index] = ci
out_comps = []
for ci, fl in enumerate(comps):
    pts = []
    for f in fl:
        for v in f.verts: pts.append(v.co.copy())
    pts_a = np.array([list(p) for p in pts])
    mn, mx = pts_a.min(0), pts_a.max(0)
    # nearest other comp
    best = 1e9; nearest_tri = None
    for p in pts:
        hits = gv.find_nearest_range(p, min(best, search_r))
        for (co, nrm, idx, dist) in hits:
            if face2comp[tri_owner[idx]] != ci and dist < best:
                best = dist; nearest_tri = (co, nrm, idx)
    rec = dict(ci=ci, faces=len(fl), tris=sum(len(f.verts) - 2 for f in fl),
               mat=[me.materials[f.material_index].name for f in fl][:5],
               min=[round(float(x),4) for x in mn], max=[round(float(x),4) for x in mx],
               nverts=len(fl), gap=round(best,5) if best < 1e8 else None,
               grounded=bool(mn[2] <= max(0.005, size * 0.0015)))
    if nearest_tri is not None:
        rec['nearest_pt'] = [round(float(x),4) for x in nearest_tri[0]]
        rec['nearest_n'] = [round(float(x),3) for x in nearest_tri[1]]
        rec['nearest_face_comp'] = face2comp[tri_owner[nearest_tri[2]]]
        rec['nearest_face_mat'] = [me.materials[f.material_index].name for f in bm.faces if f.index == tri_owner[nearest_tri[2]]][0]
    out_comps.append(rec)

# candidates: ungrounded & far
far = [c for c in out_comps if (not c['grounded']) and c['gap'] is not None and c['gap'] > gap_tol]
print('far comps:', len(far))
for c in sorted(far, key=lambda x: -x['gap'])[:20]:
    print('  FAR', json.dumps(c))

# ---- coplanar pairs (m2 algorithm, exact copy of key/clip) ----
from collections import defaultdict
buckets = defaultdict(list)
addrs = []
for q in polys:
    n = q['n']; vs = [Vector(v) for v in q['vs']]
    d = n.dot(np.array(vs[0]))
    key = (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / max(1e-3, size * 0.0005)))
    buckets[key].append(q['pi'])
# reuse m2 clip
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

pairs = []
eps2 = max(1e-5, (size * 0.0005) ** 2)
for key, items in buckets.items():
    if len(items) < 2 or len(items) > 4000: continue
    n = polys[items[0]]['n']
    ax = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(n, ax); u /= np.linalg.norm(u)
    v = np.cross(n, u); v /= np.linalg.norm(v)
    proj = {}
    for fi in items:
        pts2 = [(float(np.dot(p, u)), float(np.dot(p, v))) for p in polys[fi]['vs']]
        xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
        proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
    arr = sorted(items, key=lambda fi: proj[fi][0])
    def tris2(pts2): return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]
    for ii in range(len(arr)):
        fi = arr[ii]; ab = proj[fi]
        for jj in range(ii + 1, len(arr)):
            fj = arr[jj]; bb = proj[fj]
            if bb[0] >= ab[2] - 1e-9: break
            if bb[1] >= ab[3] or bb[3] <= ab[1]: continue
            n1 = polys[fi]['n']; n2 = polys[fj]['n']
            if abs(np.dot(n1, n2)) < 0.997: continue
            copl_tol = max(0.0008, size * 0.0008)
            p0 = polys[fi]['vs'][0]; dev = 0.0
            for p in polys[fj]['vs']:
                dd = abs(np.dot(n1, p - p0))
                if dd > dev: dev = dd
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
                same = bool(np.dot(n1, n2) > 0)
                nrmv = n1 if same else -n1
                pairs.append(dict(pi=fi, pj=fj, mi=polys[fi]['mat'], mj=polys[fj]['mat'],
                                  area=round(area, 6), same=same, vis=bool(nrmv[2] >= -0.5),
                                  n=[round(float(x), 3) for x in nrmv],
                                  pi_c=[round(float(x), 4) for x in polys[fi]['c']],
                                  pj_c=[round(float(x), 4) for x in polys[fj]['c']],
                                  pi_v=[[round(float(x), 4) for x in p] for p in polys[fi]['vs']],
                                  pj_v=[[round(float(x), 4) for x in p] for p in polys[fj]['vs']],
                                  dev=round(float(dev), 5)))
print('coplanar pairs', len(pairs), 'vis area', round(sum(p['area'] for p in pairs if p['vis']), 5),
      'down area', round(sum(p['area'] for p in pairs if not p['vis']), 5))
# cluster pairs by approximate region
pairs.sort(key=lambda x: -x['area'])
with open(OUTJ, 'w') as fp:
    json.dump(dict(comps=out_comps, far=far, inc=inc, pairs=pairs), fp, indent=1)
print('wrote', OUTJ)
