# Welded component analysis: floating-cluster detection + per-component dump.
# usage: blender --background --python parts_analysis.py -- <abs.glb> <out.json> [eps]
import bpy, bmesh, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = argv[0], argv[1]
EPS = float(argv[2]) if len(argv) > 2 else 1e-5
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
out = {}
for o in sorted(bpy.data.objects, key=lambda x: x.name):
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=EPS)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    parent = list(range(len(bm.verts)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a,b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    for e in bm.edges:
        union(e.verts[0].index, e.verts[1].index)
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(f.verts[0].index), []).append(f)
    comps = []
    for r, fs in groups.items():
        vs = set(v for f in fs for v in f.verts)
        mn = [min(v.co[i] for v in vs) for i in range(3)]
        mx = [max(v.co[i] for v in vs) for i in range(3)]
        ed = {}
        for f in fs:
            for e in f.edges: ed[e] = ed.get(e, 0) + 1
        bnd = sum(1 for c in ed.values() if c == 1)
        nm = sum(1 for c in ed.values() if c > 2)
        mats = sorted(set(f.material_index for f in fs))
        mnames = [o.material_slots[m].material.name if m < len(o.material_slots) and o.material_slots[m].material else str(m) for m in mats]
        area = sum(f.calc_area() for f in fs)
        comps.append(dict(f=len(fs), tris=sum(len(f.verts)-2 for f in fs), v=len(vs),
                          mn=[round(x,4) for x in mn], mx=[round(x,4) for x in mx],
                          bnd=bnd, nonman=nm, mats=mnames, area=round(area,4)))
    # cluster comps by bbox overlap (expand 0.002)
    n = len(comps)
    par = list(range(n))
    def f2(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    def u2(a,b):
        ra, rb = f2(a), f2(b)
        if ra != rb: par[ra] = rb
    E = 0.002
    order = sorted(range(n), key=lambda i: comps[i]['mn'][0])
    for ii in range(n):
        a = comps[ii]
        for jj in range(ii+1, n):
            b = comps[jj]
            if b['mn'][0] > a['mx'][0] + E: break
            if (a['mn'][1] <= b['mx'][1]+E and b['mn'][1] <= a['mx'][1]+E and
                a['mn'][2] <= b['mx'][2]+E and b['mn'][2] <= a['mx'][2]+E):
                u2(ii, jj)
    clusters = {}
    for i in range(n):
        clusters.setdefault(f2(i), []).append(i)
    cl = []
    for r, ids in clusters.items():
        mn = [min(comps[i]['mn'][k] for i in ids) for k in range(3)]
        mx = [max(comps[i]['mx'][k] for i in ids) for k in range(3)]
        cl.append(dict(n=len(ids), mn=mn, mx=mx, tris=sum(comps[i]['tris'] for i in ids),
                       area=round(sum(comps[i]['area'] for i in ids),3),
                       mats=sorted(set(m for i in ids for m in comps[i]['mats']))))
    cl.sort(key=lambda c: -c['area'])
    out[o.name] = dict(ncomp=n, comps=comps, clusters=cl)
    bm.free()
json.dump(out, open(OUT, 'w'))
for name, d in out.items():
    fl = [c for c in d['clusters'] if c['mn'][2] > 0.03 and c['mx'][2] < 1000]
    print(f"PARTS {name}: comps={d['ncomp']} clusters={len(d['clusters'])} floating_clusters(minz>0.03)={len(fl)}")
    for c in fl[:12]:
        print(f"    FLOAT tris={c['tris']:4d} n={c['n']:3d} x[{c['mn'][0]:.2f},{c['mx'][0]:.2f}] y[{c['mn'][1]:.2f},{c['mx'][1]:.2f}] z[{c['mn'][2]:.2f},{c['mx'][2]:.2f}] {','.join(c['mats'])}")
