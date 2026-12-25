# Headless Blender contact/assembly audit for a GLB.
# Reports: connected clusters (surface-intersection / touching), floating clusters,
# and suspicious near-gaps between components.
# usage: AppRun --background --python contact_audit.py -- out.json <glb> [ground_z]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
GLB = os.path.abspath(argv[1])
GROUND = float(argv[2]) if len(argv) > 2 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

comps = []
objdata = []
for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    me = o.data
    mw = o.matrix_world
    matnames = [m.name if m else '' for m in me.materials]
    me.calc_loop_triangles()
    co = np.array([tuple(mw @ v.co) for v in me.vertices], dtype=np.float64)
    key = np.round(co * 1e4).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    nv = int(inv.max()) + 1 if len(inv) else 0
    parent = list(range(nv))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    tris = []
    tmat = []
    for lt in me.loop_triangles:
        vs = lt.vertices
        a, b, c = int(inv[vs[0]]), int(inv[vs[1]]), int(inv[vs[2]])
        union(a, b); union(b, c)
        tris.append((vs[0], vs[1], vs[2]))
        tmat.append(matnames[lt.material_index] if lt.material_index < len(matnames) else '')
    tris = np.array(tris, dtype=np.int64).reshape(-1, 3)
    roots = np.array([find(int(inv[v])) for v in range(len(co))])
    troot = roots[tris[:, 0]] if len(tris) else np.zeros(0, dtype=int)
    for r in np.unique(troot):
        sel = np.where(troot == r)[0]
        t = tris[sel]
        used = np.unique(t)
        remap = -np.ones(len(co), dtype=np.int64)
        remap[used] = np.arange(len(used))
        v = co[used]
        f = remap[t]
        mn = v.min(axis=0); mx = v.max(axis=0)
        e1 = v[f[:, 1]] - v[f[:, 0]]; e2 = v[f[:, 2]] - v[f[:, 0]]
        area = float(np.linalg.norm(np.cross(e1, e2), axis=1).sum() * 0.5)
        comp_mats = sorted(set(tmat[i] for i in sel))
        comps.append(dict(node=o.name, mn=mn, mx=mx, v=v, f=f, area=area, tris=int(len(sel)), mats=comp_mats))
    objdata.append(dict(name=o.name, tris=len(tris), verts=len(co)))

print("CONTACT_COMPS", len(comps), "objects", len(objdata))
n = len(comps)
bvhs = [BVHTree.FromPolygons([tuple(p) for p in c['v']], [tuple(f) for f in c['f']], all_triangles=True) for c in comps]
mn = np.array([c['mn'] for c in comps]); mx = np.array([c['mx'] for c in comps])
edges = {}
near = []
for i in range(n):
    sep = np.maximum(0.0, np.maximum(mn - mx[i], mn[i] - mx))
    d = np.sqrt((sep ** 2).sum(axis=1))
    cand = np.where(((d < 0.06) & (d > 0)) | ((d == 0) & (np.arange(n) > i)))[0]
    for j in cand:
        if j <= i:
            continue
        ov = bvhs[i].overlap(bvhs[j])
        if ov:
            edges[(i, j)] = dict(kind='intersect', gap=0.0)
            continue
        a, b = (i, j) if comps[i]['tris'] <= comps[j]['tris'] else (j, i)
        va, fa = comps[a]['v'], comps[a]['f']
        pts = [va[fa[:, 0]], va[fa[:, 1]], va[fa[:, 2]],
               (va[fa[:, 0]] + va[fa[:, 1]]) * 0.5, (va[fa[:, 1]] + va[fa[:, 2]]) * 0.5,
               (va[fa[:, 2]] + va[fa[:, 0]]) * 0.5,
               (va[fa[:, 0]] + va[fa[:, 1]] + va[fa[:, 2]]) / 3.0]
        pts = np.concatenate(pts, axis=0)
        best = 1e9
        for p in pts:
            loc, nor, idx, dist = bvhs[b].find_nearest(Vector(p), 0.5)
            if dist is not None and dist < best:
                best = dist
        if best < 0.03:
            if best < 0.002:
                edges[(i, j)] = dict(kind='touch', gap=float(best))
            else:
                near.append(dict(i=int(i), j=int(j), gap=round(float(best), 4),
                                 a=comps[i]['node'], actr=[round(float(x), 3) for x in (mn[i] + mx[i]) / 2],
                                 asz=[round(float(x), 3) for x in mx[i] - mn[i]],
                                 b=comps[j]['node'], bctr=[round(float(x), 3) for x in (mn[j] + mx[j]) / 2],
                                 bsz=[round(float(x), 3) for x in mx[j] - mn[j]],
                                 atris=int(comps[i]['tris']), btris=int(comps[j]['tris']),
                                 amat=comps[i]['mats'][:2], bmat=comps[j]['mats'][:2]))
par = list(range(n))
def fnd(x):
    while par[x] != x:
        par[x] = par[par[x]]
        x = par[x]
    return x
for (i, j) in edges:
    a, b = fnd(i), fnd(j)
    if a != b:
        par[a] = b
cl = {}
for i in range(n):
    cl.setdefault(fnd(i), []).append(i)
clusters = []
for r, ids in cl.items():
    cmn = np.min([mn[i] for i in ids], axis=0); cmx = np.max([mx[i] for i in ids], axis=0)
    clusters.append(dict(ids=ids, n=len(ids), mn=[round(float(x), 3) for x in cmn],
                         mx=[round(float(x), 3) for x in cmx],
                         tris=int(sum(int(comps[i]['tris']) for i in ids)),
                         area=round(float(sum(comps[i]['area'] for i in ids)), 3),
                         nodes=sorted(set(comps[i]['node'] for i in ids))[:6]))
clusters.sort(key=lambda c: -c['n'])
floating_clusters = []
for c in clusters[1:]:
    zmin = c['mn'][2]
    if GROUND is not None and zmin <= GROUND + 0.01:
        continue
    floating_clusters.append(dict(n=c['n'], tris=c['tris'], area=c['area'], mn=c['mn'], mx=c['mx'], nodes=c['nodes']))
near.sort(key=lambda x: -x['gap'])
res = dict(file=os.path.basename(GLB), ncomp=n, edges_intersect=sum(1 for e in edges.values() if e['kind'] == 'intersect'),
           edges_touch=sum(1 for e in edges.values() if e['kind'] == 'touch'),
           clusters=[dict(n=c['n'], tris=c['tris'], area=c['area'], mn=c['mn'], mx=c['mx'], nodes=c['nodes']) for c in clusters[:12]],
           floating_clusters=floating_clusters, near_gaps=near[:150])
res['all_comps'] = [dict(mn=[round(float(x),3) for x in c['mn']], mx=[round(float(x),3) for x in c['mx']], tris=int(c['tris']), mats=c['mats'], node=c['node']) for c in comps]
json.dump(res, open(OUT, 'w'), indent=1)
print("CLUSTERS", len(clusters), "main", clusters[0]['n'] if clusters else 0, "floating_clusters", len(floating_clusters))
for c in floating_clusters[:20]:
    print("  FLOATCLUSTER n=%d tris=%d area=%.3f bbox=%s..%s nodes=%s" % (c['n'], c['tris'], c['area'], c['mn'], c['mx'], c['nodes']))
print("NEARGAPS", len(near))
for g in near[:40]:
    print("  GAP %.4f  %s @%s sz%s tris %d %s  <-> %s @%s sz%s tris %d %s" % (
        g['gap'], g['a'], g['actr'], g['asz'], g['atris'], g['amat'], g['b'], g['bctr'], g['bsz'], g['btris'], g['bmat']))
print("WROTE", OUT)
