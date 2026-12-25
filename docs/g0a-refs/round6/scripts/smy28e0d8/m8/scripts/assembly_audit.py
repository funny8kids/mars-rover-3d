# Assembly audit: welded connected components in world space across a GLB.
# Reports floating components (no bbox-touching neighbour), ground contact, bbox overlap pairs.
# blender --background --python assembly_audit.py -- <glb> <out.json> [--maxlist N]
import bpy, bmesh, sys, json, math
from mathutils import Vector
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
        fmat = {}
        for f in faces:
            area += f.calc_area()
            nm = mats[f.material_index] if f.material_index < len(mats) else '?'
            fmat[nm] = fmat.get(nm, 0) + 1
            for v in f.verts:
                p = mw @ v.co
                for i in range(3):
                    mn[i] = min(mn[i], p[i]); mx[i] = max(mx[i], p[i])
        comps.append(dict(obj=o.name, faces=len(faces), area=round(area, 6),
                          mn=[round(x, 4) for x in mn], mx=[round(x, 4) for x in mx],
                          mat=max(fmat, key=fmat.get) if fmat else '?'))
    bm.free()

def bbox_gap(a, b):
    g = 0.0
    for i in range(3):
        d = max(a['mn'][i] - b['mx'][i], b['mn'][i] - a['mx'][i], 0.0)
        g = max(g, d)
    return g

n = len(comps)
touch = [[] for _ in range(n)]
min_gap = [1e9] * n
min_who = [-1] * n
for i in range(n):
    for j in range(i + 1, n):
        g = bbox_gap(comps[i], comps[j])
        if g <= 0.002:
            touch[i].append(j); touch[j].append(i)
        if g < min_gap[i]: min_gap[i] = g; min_who[i] = j
        if g < min_gap[j]: min_gap[j] = g; min_who[j] = i

# connected clusters by bbox-touch
seen = [False] * n
clusters = []
for i in range(n):
    if seen[i]: continue
    st = [i]; seen[i] = True; cl = []
    while st:
        a = st.pop(); cl.append(a)
        for b in touch[a]:
            if not seen[b]: seen[b] = True; st.append(b)
    clusters.append(cl)

floating = [i for i in range(n) if not touch[i]]
res = dict(glb=GLB, n=len(comps), clusters=len(clusters),
           cluster_sizes=sorted([len(c) for c in clusters], reverse=True)[:20],
           floating=[dict(i=i, **comps[i], gap=round(min_gap[i], 3), nearest=comps[min_who[i]]['obj'] if min_who[i]>=0 else '') for i in floating],
           low_ground=[dict(i=i, **comps[i]) for i in range(n) if comps[i]['mn'][2] < -0.001],
           comps=comps)
json.dump(res, open(OUT, 'w'), indent=1)
print('ASSEMBLY', GLB.split('/')[-1], 'comps', n, 'clusters', len(clusters), 'floating', len(floating), 'below_ground', len(res['low_ground']), 'cluster_sizes', res['cluster_sizes'][:8])
for f in res['floating'][:25]:
    print('  FLOAT i=%d obj=%s faces=%d mat=%s c=(%.2f,%.2f,%.2f) size=(%.3f,%.3f,%.3f) gap=%.3f nearest=%s' % (
        f['i'], f['obj'], f['faces'], f['mat'],
        (f['mn'][0]+f['mx'][0])/2, (f['mn'][1]+f['mx'][1])/2, (f['mn'][2]+f['mx'][2])/2,
        f['mx'][0]-f['mn'][0], f['mx'][1]-f['mn'][1], f['mx'][2]-f['mn'][2], f['gap'], f['nearest']))
for f in res['low_ground'][:10]:
    print('  BELOW i=%d obj=%s faces=%d zmin=%.3f zmax=%.3f' % (f['i'], f['obj'], f['faces'], f['mn'][2], f['mx'][2]))
