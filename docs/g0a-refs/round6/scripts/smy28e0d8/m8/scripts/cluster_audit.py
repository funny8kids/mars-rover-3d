# Cluster-level floating audit: contact graph (precise surface distance <= 2mm), then
# report clusters whose min distance to any other cluster exceeds 5 mm (floating sub-assemblies).
# blender --background --python cluster_audit.py -- <glb> <out.json>
import bpy, bmesh, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--')+1:]
GLB, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

comps = []
for o in sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name):
    mw = o.matrix_world; me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    W = {}; wid = []
    for v in bm.verts:
        p = mw @ v.co; k = (round(p.x*1e4), round(p.y*1e4), round(p.z*1e4))
        wid.append(W.setdefault(k, len(W)))
    parent = list(range(len(W)))
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for f in bm.faces:
        vs = [wid[v.index] for v in f.verts]; r = find(vs[0])
        for v in vs[1:]:
            q = find(v)
            if q != r: parent[q] = r
    groups = {}
    for f in bm.faces: groups.setdefault(find(wid[f.verts[0].index]), []).append(f)
    mats = [m.name if m else '?' for m in me.materials]
    for r, faces in groups.items():
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3); area = 0.0
        verts = []; polys = []; vmap = {}; fmat = {}
        for f in faces:
            area += f.calc_area()
            fmat[mats[f.material_index]] = fmat.get(mats[f.material_index], 0) + 1
            idxs = []
            for v in f.verts:
                p = mw @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
                key = (round(p.x,5), round(p.y,5), round(p.z,5))
                vi = vmap.get(key)
                if vi is None:
                    vi = len(verts); vmap[key] = vi; verts.append(tuple(p))
                idxs.append(vi)
            if len(idxs) == 3: polys.append(idxs)
            else:
                for k in range(1, len(idxs)-1): polys.append([idxs[0], idxs[k], idxs[k+1]])
        samples = list(verts); ek = set()
        for poly in polys:
            samples.append(tuple(sum(verts[k][d] for k in poly)/3.0 for d in range(3)))
            for k in range(3):
                a, b = poly[k], poly[(k+1)%3]
                e = (min(a,b), max(a,b))
                if e not in ek:
                    ek.add(e); samples.append(tuple((verts[a][d]+verts[b][d])/2.0 for d in range(3)))
        comps.append(dict(obj=o.name, faces=len(faces), area=round(area, 6),
                          mn=[round(x, 4) for x in mn], mx=[round(x, 4) for x in mx],
                          mat=max(fmat, key=fmat.get) if fmat else '?',
                          verts=verts, polys=polys, samples=samples))
    bm.free()
for c in comps: c['bvh'] = BVHTree.FromPolygons(c['verts'], c['polys'])
n = len(comps)
def bbox_dist(a, b):
    return max(max(a['mn'][i]-b['mx'][i], b['mn'][i]-a['mx'][i], 0.0) for i in range(3))
def surf_dist(i, j, cutoff):
    a, b = comps[i], comps[j]
    d = cutoff
    for p in a['samples']:
        r = b['bvh'].find_nearest(p, d)
        if r[0] is not None and r[3] < d: d = r[3]
    for p in b['samples']:
        r = a['bvh'].find_nearest(p, d)
        if r[0] is not None and r[3] < d: d = r[3]
    return d
# all pairs within bbox 0.12
pairs = []
LIM = 0.12
for i in range(n):
    for j in range(i+1, n):
        if bbox_dist(comps[i], comps[j]) > LIM: continue
        d = surf_dist(i, j, LIM)
        pairs.append((d, i, j))
# union-find contact <= 2.5mm
par = list(range(n))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for d, i, j in pairs:
    if d <= 0.0025:
        a, b = find(i), find(j)
        if a != b: par[a] = b
from collections import defaultdict
cl = defaultdict(list)
for i in range(n): cl[find(i)].append(i)
cid = {}
for k, (root, mem) in enumerate(cl.items()):
    for m in mem: cid[m] = k
# cluster-to-cluster min gap
cmin = {}
for d, i, j in pairs:
    a, b = cid[i], cid[j]
    if a == b: continue
    key = (min(a,b), max(a,b))
    if key not in cmin or d < cmin[key][0]: cmin[key] = (d, i, j)
members = list(cl.values())
floats = []
for k, mem in enumerate(members):
    best = 9.0; who = -1
    for (a, b), (d, i, j) in cmin.items():
        if a == k and d < best: best = d; who = b
        elif b == k and d < best: best = d; who = a
    if best > 0.005:
        floats.append((best, k, mem, who))
floats.sort(key=lambda t: -t[0])
res = dict(glb=GLB, n=n, clusters=len(members), floating_clusters=len(floats))
OUTJ = []
for best, k, mem, who in floats:
    ws = [comps[m] for m in mem]
    mn = [min(w['mn'][d] for w in ws) for d in range(3)]
    mx = [max(w['mx'][d] for w in ws) for d in range(3)]
    rec = dict(gap=round(best, 4), ncomp=len(mem), faces=sum(w['faces'] for w in ws),
               c=[round((mn[d]+mx[d])/2, 3) for d in range(3)],
               size=[round(mx[d]-mn[d], 3) for d in range(3)],
               mats=sorted({w['mat'] for w in ws}),
               nearest_c=[round((comps[who]['mn'][d]+comps[who]['mx'][d])/2,3) for d in range(3)] if who>=0 else [])
    OUTJ.append(rec)
res['floaters'] = OUTJ
json.dump(res, open(OUT, 'w'), indent=1)
print('CLUSTER', GLB.split('/')[-1], 'comps', n, 'clusters', len(members), 'floating_clusters(gap>5mm)', len(floats))
for r in OUTJ[:30]:
    print('  CLGAP %.4f n=%d faces=%d mats=%s c=(%.2f,%.2f,%.2f) size=(%.2f,%.2f,%.2f)' % (
        r['gap'], r['ncomp'], r['faces'], ','.join(r['mats']), r['c'][0], r['c'][1], r['c'][2], r['size'][0], r['size'][1], r['size'][2]))
