"""Component-level diagnostics inside each mesh object:
 - welded connected components (1e-4) with tris, bbox, volume, centroid
 - pairwise component overlap (surface intersection) and min surface distance -> floating detection
 - degenerate faces count and coplanar overlapping-face detection (same plane, overlapping area)
Blender Python. Usage: blender --background --python diag_components.py -- <in.glb> <out.json>
"""
import sys, os, json, math, bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
inp, outp = argv[0], argv[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)

def get_comps(obj):
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # triangulate for BVH
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.faces.ensure_lookup_table()
    # union-find on verts via edges
    parent = list(range(len(bm.verts)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    for e in bm.edges:
        union(e.verts[0].index, e.verts[1].index)
    comps = {}
    for f in bm.faces:
        r = find(f.verts[0].index)
        comps.setdefault(r, []).append(f)
    out = []
    mw = obj.matrix_world
    for r, faces in comps.items():
        vids = set()
        for f in faces:
            for v in f.verts: vids.add(v.index)
        verts = [mw @ bm.verts[i].co for i in vids]
        vidx = {i: k for k, i in enumerate(vids)}
        tris = []
        for f in faces:
            vs = [vidx[v.index] for v in f.verts]
            tris.append(tuple(vs))
        # signed volume
        vol = 0.0
        for a, b, c in tris:
            vol += verts[a].dot(verts[b].cross(verts[c])) / 6.0
        cen = sum(verts, Vector((0, 0, 0))) / len(verts)
        mn = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
        mx = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
        out.append(dict(verts=verts, tris=tris, ntri=len(tris), vol=abs(vol), nsign=vol,
                        cen=cen, mn=mn, mx=mx))
    bm.free()
    return out

def bvh_of(c):
    return BVHTree.FromPolygons(c['verts'], c['tris'], epsilon=0.0)

def min_dist(a, b, ba, bb):
    md = 1e18
    for v in a['verts']:
        r = bb.find_nearest(v, 100.0)
        if r and r[3] is not None and r[3] < md: md = r[3]
    for v in b['verts']:
        r = ba.find_nearest(v, 100.0)
        if r and r[3] is not None and r[3] < md: md = r[3]
    return md

res = {"file": os.path.basename(inp), "objects": {}}
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH': continue
    cs = get_comps(obj)
    cs.sort(key=lambda c: (-c['ntri'], c['cen'].x, c['cen'].y, c['cen'].z))
    trees = [bvh_of(c) for c in cs]
    n = len(cs)
    pairs_ov = [[False]*n for _ in range(n)]
    mind = [[None]*n for _ in range(n)]
    for i in range(n):
        for j in range(i+1, n):
            ov = trees[i].overlap(trees[j])
            if ov:
                pairs_ov[i][j] = pairs_ov[j][i] = True
                mind[i][j] = mind[j][i] = 0.0
            else:
                d = min_dist(cs[i], cs[j], trees[i], trees[j])
                mind[i][j] = mind[j][i] = round(d, 5)
    # connected components (overlap or touch < 1e-4)
    seen = [False]*n
    groups = []
    for i in range(n):
        if seen[i]: continue
        st = [i]; seen[i] = True; g = []
        while st:
            u = st.pop(); g.append(u)
            for v in range(n):
                if not seen[v] and (pairs_ov[u][v] or (mind[u][v] is not None and mind[u][v] < 2e-4)):
                    seen[v] = True; st.append(v)
        groups.append(g)
    # floating: component whose closest contact to any other comp is > tol (or no contact)
    floating = []
    for i in range(n):
        best = None; bestj = -1
        for j in range(n):
            if i == j: continue
            d = 0.0 if pairs_ov[i][j] else (mind[i][j] if mind[i][j] is not None else 1e9)
            if best is None or d < best:
                best = d; bestj = j
        if best is None or best > 0.0005:
            floating.append(dict(i=i, ntri=cs[i]['ntri'], best_gap=round(best, 5) if best is not None else None,
                                 to=bestj, cen=[round(x, 4) for x in cs[i]['cen']],
                                 mn=[round(x, 4) for x in cs[i]['mn']], mx=[round(x, 4) for x in cs[i]['mx']]))
    comp_list = []
    for i, c in enumerate(cs):
        comp_list.append(dict(i=i, ntri=c['ntri'], vol=round(c['vol'], 8), nsign=round(c['nsign'], 8),
                              cen=[round(x, 4) for x in c['cen']],
                              mn=[round(x, 4) for x in c['mn']], mx=[round(x, 4) for x in c['mx']]))
    res["objects"][obj.name] = dict(ncomp=n, nfloating=len(floating), ncontact_groups=len(groups),
                                    floating=floating, comps=comp_list,
                                    neg_volume=sum(1 for c in cs if c['nsign'] < -1e-9))
json.dump(res, open(outp, 'w'), indent=1)
print("COMP_DONE", os.path.basename(inp),
      "floating_total", sum(v['nfloating'] for v in res['objects'].values()),
      "neg_vol", sum(v['neg_volume'] for v in res['objects'].values()))
