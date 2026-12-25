"""Group-level component contact / floating / coplanar-overlap audit (Blender Python).
Usage: blender --background --python diag_floating.py -- <in.glb> <out.json>
Groups = each child EMPTY of the scene root if present, else the root itself.
Within a group, every mesh object is split into welded connected components (1e-4);
components are linked when their surfaces intersect (BVH overlap) or their min surface
distance < TOL.  Each connected cluster is reported with its min gap to any other cluster;
clusters with no contact are 'detached'.  Coplanar overlapping triangle pairs (z-fight
proxy) are counted for every intersecting pair.
"""
import sys, os, json, math, bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
inp, outp = argv[0], argv[1]
TOL = 0.0005  # 0.5 mm contact tolerance

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=inp)

def descendants(o):
    out = [o]
    for c in o.children: out += descendants(c)
    return out

roots = [o for o in bpy.context.scene.objects if o.parent is None]
# groups: children empties of root if any, else root
groups = []
for r in roots:
    ch_empty = [c for c in r.children if c.type == 'EMPTY' and any(d.type == 'MESH' for d in descendants(c))]
    if ch_empty:
        for c in ch_empty: groups.append((c.name, descendants(c)))
    else:
        groups.append((r.name, descendants(r)))

def components_of(obj):
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    par = list(range(len(bm.verts)))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in bm.edges:
        ra, rb = find(e.verts[0].index), find(e.verts[1].index)
        if ra != rb: par[rb] = ra
    buckets = {}
    for f in bm.faces:
        buckets.setdefault(find(f.verts[0].index), []).append(f)
    mw = obj.matrix_world
    out = []
    for faces in buckets.values():
        vids = sorted({v.index for f in faces for v in f.verts})
        vidx = {i: k for k, i in enumerate(vids)}
        verts = [mw @ bm.verts[i].co for i in vids]
        tris = [tuple(vidx[v.index] for v in f.verts) for f in faces]
        # world-space normals per tri
        nrm = []
        area = []
        for a, b, c in tris:
            n = (verts[b] - verts[a]).cross(verts[c] - verts[a])
            l = n.length
            area.append(l * 0.5)
            nrm.append(n / l if l > 1e-14 else Vector((0, 0, 0)))
        cen = sum(verts, Vector((0, 0, 0))) / len(verts)
        mn = Vector((min(v.x for v in verts), min(v.y for v in verts), min(v.z for v in verts)))
        mx = Vector((max(v.x for v in verts), max(v.y for v in verts), max(v.z for v in verts)))
        out.append(dict(obj=obj.name, verts=verts, tris=tris, nrm=nrm, area=area, cen=cen, mn=mn, mx=mx))
    bm.free()
    return out

def bvh(c):
    return BVHTree.FromPolygons(c['verts'], c['tris'], epsilon=0.0)

def surf_gap(A, B, ta, tb):
    md = 1e18
    for v in A['verts']:
        r = tb.find_nearest(v, 100.0)
        if r and r[3] is not None and r[3] < md: md = r[3]
    for v in B['verts']:
        r = ta.find_nearest(v, 100.0)
        if r and r[3] is not None and r[3] < md: md = r[3]
    return md

def coplanar_pairs(A, B, overlapping_pairs):
    """Count tri pairs that overlap and are coplanar (z-fight proxy)."""
    n = 0
    for fa, fb in overlapping_pairs:
        na, nb = A['nrm'][fa], B['nrm'][fb]
        if na.length == 0 or nb.length == 0: continue
        if abs(na.dot(nb)) < 0.9995:  # >~1.8 deg
            continue
        va = A['verts'][A['tris'][fa][0]]
        vb = B['verts'][B['tris'][fb][0]]
        d = abs((vb - va).dot(na))
        if d < 2e-5:
            n += 1
    return n

res = {"file": os.path.basename(inp), "tol": TOL, "groups": {}}
for gname, objs in groups:
    comps = []
    for o in objs:
        if o.type == 'MESH':
            comps += components_of(o)
    n = len(comps)
    for c in comps:
        c['tree'] = bvh(c)
    adj = [set() for _ in range(n)]
    gaps = {}
    copl = []
    for i in range(n):
        for j in range(i+1, n):
            ov = comps[i]['tree'].overlap(comps[j]['tree'])
            if ov:
                d = 0.0
                cp = coplanar_pairs(comps[i], comps[j], ov)
                if cp: copl.append(dict(a=i, b=j, n=cp, obj_a=comps[i]['obj'], obj_b=comps[j]['obj'],
                                        cen=[round(x,4) for x in (comps[i]['cen']+comps[j]['cen'])/2]))
            else:
                d = surf_gap(comps[i], comps[j], comps[i]['tree'], comps[j]['tree'])
            gaps[(i, j)] = gaps[(j, i)] = d
            if d < TOL:
                adj[i].add(j); adj[j].add(i)
    # clusters
    seen = [False]*n; clusters = []
    for i in range(n):
        if seen[i]: continue
        st = [i]; seen[i] = True; cl = []
        while st:
            u = st.pop(); cl.append(u)
            for v in adj[u]:
                if not seen[v]: seen[v] = True; st.append(v)
        clusters.append(sorted(cl))
    cluster_info = []
    for ci, cl in enumerate(clusters):
        best = None; bestother = None
        others = [k for k in range(n) if k not in cl]
        for a in cl:
            for b in others:
                d = gaps[(a, b)]
                if best is None or d < best:
                    best = d; bestother = b
        mn = Vector((min(comps[a]['mn'][k] for a in cl) for k in range(3)))
        mx = Vector((max(comps[a]['mx'][k] for a in cl) for k in range(3)))
        tris = sum(len(comps[a]['tris']) for a in cl)
        cluster_info.append(dict(id=ci, ncomp=len(cl), tris=tris, gap_to_rest=(round(best, 5) if best is not None else None),
                                 nearest_comp=bestother,
                                 cen=[round(x, 4) for x in (mn + mx) / 2],
                                 mn=[round(x, 4) for x in mn], mx=[round(x, 4) for x in mx],
                                 objs=sorted({comps[a]['obj'] for a in cl})))
    cluster_info.sort(key=lambda c: -c['tris'])
    detached = [c for c in cluster_info[1:] if c['gap_to_rest'] is None or c['gap_to_rest'] > TOL]
    # also report clusters that are detached from the biggest cluster specifically
    main = set(clusters[[c['id'] for c in cluster_info][0]]) if False else None
    # all-pairs debug for small detached clusters
    det_detail = []
    for c in detached:
        ci = c['id']; cl = clusters[ci]
        if len(cl) <= 6:
            det_detail.append(dict(cluster=c, comps=[dict(obj=comps[a]['obj'], tris=len(comps[a]['tris']),
                                                          cen=[round(x,4) for x in comps[a]['cen']],
                                                          mn=[round(x,4) for x in comps[a]['mn']],
                                                          mx=[round(x,4) for x in comps[a]['mx']],
                                                          gap=c['gap_to_rest']) for a in cl]))
    res["groups"][gname] = dict(ncomp=n, nclusters=len(clusters), ndetached=len(detached),
                                detached=detached, detached_detail=det_detail,
                                coplanar_overlaps=len(copl), coplanar_sample=copl[:20],
                                zmin=round(min(c['mn'].z for c in comps), 5) if comps else None,
                                zmax=round(max(c['mx'].z for c in comps), 5) if comps else None,
                                clusters=cluster_info)
json.dump(res, open(outp, 'w'), indent=1)
print("FLOAT_DONE", os.path.basename(inp),
      {g: (v['ncomp'], v['nclusters'], v['ndetached'], v['coplanar_overlaps']) for g, v in res["groups"].items()})
