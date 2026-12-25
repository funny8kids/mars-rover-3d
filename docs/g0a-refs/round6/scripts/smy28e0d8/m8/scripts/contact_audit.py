# True surface-gap audit between welded connected components (world space, BVH).
# blender --background --python contact_audit.py -- <glb> <out.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--')+1:]
GLB, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

comps = []
for o in sorted([o for o in bpy.data.objects if o.type == 'MESH'], key=lambda o: o.name):
    mw = o.matrix_world
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    W = {}; wid = []
    for v in bm.verts:
        p = mw @ v.co
        k = (round(p.x*1e4), round(p.y*1e4), round(p.z*1e4))
        wid.append(W.setdefault(k, len(W)))
    parent = list(range(len(W)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for f in bm.faces:
        vs = [wid[v.index] for v in f.verts]
        r = find(vs[0])
        for v in vs[1:]:
            q = find(v)
            if q != r: parent[q] = r
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(wid[f.verts[0].index]), []).append(f)
    mats = [m.name if m else '?' for m in me.materials]
    for r, faces in groups.items():
        mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3); area = 0.0
        verts = []; polys = []; vmap = {}
        fmat = {}
        for f in faces:
            area += f.calc_area()
            nm = mats[f.material_index] if f.material_index < len(mats) else '?'
            fmat[nm] = fmat.get(nm, 0) + 1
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
        # extra sample points: edge midpoints + face centres
        samples = list(verts)
        ekeys = set()
        for poly in polys:
            c = [sum(verts[k][d] for k in poly)/3.0 for d in range(3)]
            samples.append(tuple(c))
            for k in range(3):
                a, b = poly[k], poly[(k+1)%3]
                ek = (min(a,b), max(a,b))
                if ek not in ekeys:
                    ekeys.add(ek)
                    samples.append(tuple((verts[a][d]+verts[b][d])/2.0 for d in range(3)))
        comps.append(dict(obj=o.name, faces=len(faces), area=round(area, 6),
                          mn=[round(x, 4) for x in mn], mx=[round(x, 4) for x in mx],
                          mat=max(fmat, key=fmat.get) if fmat else '?', verts=verts, polys=polys, samples=samples))
    bm.free()

for c in comps:
    c['bvh'] = BVHTree.FromPolygons(c['verts'], c['polys'])
n = len(comps)
def bbox_dist(a, b):
    g = 0.0
    for i in range(3):
        d = max(a['mn'][i] - b['mx'][i], b['mn'][i] - a['mx'][i], 0.0)
        g = max(g, d)
    return g

res = []
for i in range(n):
    a = comps[i]
    best = 1e9; who = -1
    for j in range(n):
        if j == i: continue
        b = comps[j]
        if bbox_dist(a, b) > min(best, 0.5): continue
        bvh = b['bvh']
        d = 1e9
        for p in a['samples']:
            r = bvh.find_nearest(p, d)
            if r[0] is not None and r[3] < d: d = r[3]
        bvha = a['bvh']
        for p in b['samples']:
            r = bvha.find_nearest(p, d)
            if r[0] is not None and r[3] < d: d = r[3]
        if d < best: best = d; who = j
    res.append(dict(i=i, obj=a['obj'], faces=a['faces'], mat=a['mat'], area=a['area'],
                    c=[round((a['mn'][k]+a['mx'][k])/2, 3) for k in range(3)],
                    size=[round(a['mx'][k]-a['mn'][k], 3) for k in range(3)],
                    gap=round(best, 5), nearest=who,
                    near_obj=comps[who]['obj'] if who >= 0 else '',
                    near_c=[round((comps[who]['mn'][k]+comps[who]['mx'][k])/2, 3) for k in range(3)] if who>=0 else []))
free = sorted([r for r in res if r['gap'] > 0.0008], key=lambda r: -r['gap'])
json.dump(dict(glb=GLB, n=n, floaters=free, comps=[{k: v for k, v in r.items()} for r in res]), open(OUT, 'w'), indent=1)
print('CONTACT', GLB.split('/')[-1], 'comps', n, 'detached(gap>0.8mm)', len(free))
for r in free[:40]:
    print('  GAP %.4f i=%d %s %s faces=%d c=(%.2f,%.2f,%.2f) size=(%.2f,%.2f,%.2f) nearest=%s@(%.2f,%.2f,%.2f)' % (
        r['gap'], r['i'], r['obj'], r['mat'], r['faces'], r['c'][0], r['c'][1], r['c'][2],
        r['size'][0], r['size'][1], r['size'][2], r['near_obj'], r['near_c'][0], r['near_c'][1], r['near_c'][2]))
