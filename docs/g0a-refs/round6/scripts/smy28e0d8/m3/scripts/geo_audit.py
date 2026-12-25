# Geometry audit v2 for RED STARBASE vehicle GLBs (Blender Python).
# Island-level: welded boundary/non-manifold/degenerate, watertightness, contact graph,
# floating islands, interpenetration, coplanar overlap (z-fight proxy).
# Usage: blender --background --python geo_audit.py -- <in.glb> <out.json>
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:]
GLB = os.path.abspath(argv[0]); OUT = argv[1]
EPS_WELD = 1e-4
CONTACT = 0.004   # 4 mm: touching if surfaces within this (or intersecting)
GROUND_Z = 0.03

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs = [o for o in bpy.data.objects if o.type == 'MESH']

islands = []   # dict: obj, name, mat, verts(world list), tris(local idx triples), bbox, ...
obj_summary = []
mat_stats = {}

for oi, o in enumerate(objs):
    me = o.data
    mw = np.array(o.matrix_world, dtype=np.float64)
    vs = np.array([v.co[:] for v in me.vertices], dtype=np.float64)
    ws = (vs @ mw[:3, :3].T + mw[:3, 3])
    # weld topology via bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=EPS_WELD)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    # bmesh indices are local welded indices; get welded coordinates back
    # (map via vertex index order after remove_doubles: read coords directly)
    wco = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
    wco_w = wco @ mw[:3, :3].T + mw[:3, 3]
    # connected components via union-find on edges
    nv = len(bm.verts)
    par = list(range(nv))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b: par[b] = a
    comp = {}
    for v in bm.verts:
        comp.setdefault(find(v.index), []).append(v.index)
    # edge metrics per island & face assignment
    face_comp = {}; face_area = []; face_normal = []
    for f in bm.faces:
        r = find(f.verts[0].index)
        face_comp.setdefault(r, []).append(f.index)
        face_area.append(f.calc_area())
    # per-island metrics
    bnd_tot = nm_tot = deg_tot = 0
    comp_info = {}
    for e in bm.edges:
        r = find(e.verts[0].index)
        n = len(e.link_faces)
        if n == 1:
            info = comp_info.setdefault(r, {'bnd': 0, 'nm': 0}); info['bnd'] += 1; bnd_tot += 1
        elif n > 2:
            info = comp_info.setdefault(r, {'bnd': 0, 'nm': 0}); info['nm'] += 1; nm_tot += 1
    # bmesh face index -> area/degenerate
    deg_faces = []
    for fi, f in enumerate(bm.faces):
        if face_area[fi] < 1e-9:
            r = find(f.verts[0].index)
            deg_tot += 1
            if len(deg_faces) < 400:
                c = wco_w[f.verts[0].index]
                deg_faces.append([round(float(x), 4) for x in c])
    matname = me.materials[0].name if me.materials and me.materials[0] else None
    for p in me.polygons:
        mn_ = me.materials[p.material_index].name if (me.materials and p.material_index < len(me.materials) and me.materials[p.material_index]) else matname
        mat_stats.setdefault(mn_, {'tris': 0, 'islands': 0, 'bnd': 0, 'deg': 0})
        mat_stats[mn_]['tris'] += 1
    mat_stats.setdefault(matname, {'tris': 0, 'islands': 0, 'bnd': 0, 'deg': 0})
    mat_stats[matname]['bnd'] += bnd_tot
    mat_stats[matname]['deg'] += deg_tot
    # build island records
    for r, vids in comp.items():
        vids = sorted(vids)
        vid_map = {v: i for i, v in enumerate(vids)}
        pts = wco_w[vids]
        fis = face_comp.get(r, [])
        tris = []
        for fi in fis:
            f = bm.faces[fi]
            tris.append([vid_map[v.index] for v in f.verts])
        info = comp_info.get(r, {'bnd': 0, 'nm': 0})
        mn = pts.min(axis=0); mx = pts.max(axis=0)
        islands.append(dict(obj=oi, objname=o.name, mat=matname, verts=pts, tris=tris, nv=len(vids), nt=len(tris),
                            bnd=info['bnd'], nm=info['nm'], bmin=mn, bmax=mx))
        mat_stats[matname]['islands'] += 1
    obj_summary.append(dict(idx=oi, name=o.name, mesh=me.name, mat=matname, tris=len(me.polygons),
                            verts=len(me.vertices), wverts=nv, boundary=bnd_tot, nonmanifold=nm_tot,
                            degenerate=deg_tot, islands=len(comp), deg_centers=deg_faces,
                            bmin=[round(float(x), 4) for x in ws.min(axis=0)],
                            bmax=[round(float(x), 4) for x in ws.max(axis=0)],
                            smooth_faces=sum(1 for p in me.polygons if p.use_smooth)))
    bm.free()

print("islands", len(islands))
# BVH per island
for isl in islands:
    isl['bvh'] = BVHTree.FromPolygons([tuple(v) for v in isl['verts']], isl['tris'])

# global bbox
allmn = np.min([i['bmin'] for i in islands], axis=0); allmx = np.max([i['bmax'] for i in islands], axis=0)
res = dict(asset=os.path.basename(GLB), n_objects=len(objs), n_islands=len(islands),
           tris=int(sum(o['tris'] for o in obj_summary)), verts=int(sum(o['verts'] for o in obj_summary)),
           welded_verts=int(sum(o['wverts'] for o in obj_summary)),
           boundary=int(sum(o['boundary'] for o in obj_summary)),
           nonmanifold=int(sum(o['nonmanifold'] for o in obj_summary)),
           degenerate=int(sum(o['degenerate'] for o in obj_summary)),
           world_bbox_min=[round(float(x), 5) for x in allmn], world_bbox_max=[round(float(x), 5) for x in allmx],
           materials=[dict(name=k, **v) for k, v in sorted(mat_stats.items(), key=lambda kv: str(kv[0]))],
           objects=obj_summary)

def sample_pts(isl, maxn=48):
    vs = isl['verts']; tr = isl['tris']
    pts = list(vs)
    # face centroids + edge midpoints give interior coverage for large flat faces
    for t in tr:
        pts.append((vs[t[0]] + vs[t[1]] + vs[t[2]]) / 3.0)
    for t in tr:
        pts.append((vs[t[0]] + vs[t[1]]) / 2.0)
        pts.append((vs[t[1]] + vs[t[2]]) / 2.0)
        pts.append((vs[t[0]] + vs[t[2]]) / 2.0)
    arr = np.array(pts)
    if len(arr) > maxn:
        idx = np.linspace(0, len(arr) - 1, maxn).astype(int)
        arr = arr[idx]
    return arr

# ---- island contact graph: pairs whose AABB (padded by CONTACT) overlap
N = len(islands)
pad = CONTACT
par = list(range(N))
def find(a):
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b):
    a, b = find(a), find(b)
    if a != b: par[b] = a
# quick candidate pairs using bbox list
cand = 0
pair_overlap = []   # (count, i, j, coplanar_pairs)
contact_edges = []
for i in range(N):
    a = islands[i]
    for j in range(i + 1, N):
        b = islands[j]
        if a['bmin'][0] - pad > b['bmax'][0] or b['bmin'][0] - pad > a['bmax'][0]: continue
        if a['bmin'][1] - pad > b['bmax'][1] or b['bmin'][1] - pad > a['bmax'][1]: continue
        if a['bmin'][2] - pad > b['bmax'][2] or b['bmin'][2] - pad > a['bmax'][2]: continue
        cand += 1
        touched = False
        ov = a['bvh'].overlap(b['bvh'])
        if ov:
            touched = True
            # coplanar overlap proxy: triangles nearly parallel & same plane
            cop = 0
            for (ti, tj) in ov[:600]:
                ta = a['tris'][ti]; tb = b['tris'][tj]
                pa = a['verts'][ta]; pb = b['verts'][tb]
                na = np.cross(pa[1] - pa[0], pa[2] - pa[0]); nb = np.cross(pb[1] - pb[0], pb[2] - pb[0])
                la = np.linalg.norm(na); lb = np.linalg.norm(nb)
                if la < 1e-12 or lb < 1e-12: continue
                d = abs(float(np.dot(na / la, pb[0] - pa[0])))
                if float(np.dot(na / la, nb / lb)) > 0.999 and d < 5e-4:
                    cop += 1
            pair_overlap.append((len(ov), i, j, cop))
        else:
            # surface distance: sample BOTH ways (a small-footprint island against a large
            # flat neighbour only registers when the small one is the sampled side)
            for (s, t) in ((a, b), (b, a)):
                pts = sample_pts(s, 200 if s['nv'] + s['nt'] * 3 <= 400 else 96)
                best = 1e9
                for p in pts:
                    loc, nor, idxf, dist = t['bvh'].find_nearest((float(p[0]), float(p[1]), float(p[2])), CONTACT * 1.5)
                    if dist is not None and dist < best:
                        best = dist
                        if best < 1e-5: break
                if best < CONTACT:
                    touched = True; break
        if touched:
            union(i, j)
            contact_edges.append((i, j))

from collections import defaultdict
comps = defaultdict(list)
for i in range(N): comps[find(i)].append(i)
comp_list = []
for r, mem in comps.items():
    mnz = min(float(islands[i]['bmin'][2]) for i in mem)
    comp_list.append(dict(n=len(mem), min_z=round(mnz, 4), grounded=bool(mnz < GROUND_Z),
                          tris=int(sum(islands[i]['nt'] for i in mem)),
                          members=sorted(set(islands[i]['objname'] for i in mem))))
comp_list.sort(key=lambda c: -c['n'])
res['contact_components'] = comp_list
res['n_contact_components'] = len(comp_list)
res['ungrounded_components'] = [c for c in comp_list if not c['grounded']]

# floating islands: no contact edge at all
deg = [0] * N
for i, j in contact_edges:
    deg[i] += 1; deg[j] += 1
floating = []
for i in range(N):
    if deg[i] == 0:
        isl = islands[i]
        # exact nearest distance to any other island (bbox candidates)
        best = 1e9; bj = -1
        for j in range(N):
            if j == i: continue
            b = islands[j]
            if isl['bmin'][0] - 0.3 > b['bmax'][0] or b['bmin'][0] - 0.3 > isl['bmax'][0]: continue
            if isl['bmin'][1] - 0.3 > b['bmax'][1] or b['bmin'][1] - 0.3 > isl['bmax'][1]: continue
            if isl['bmin'][2] - 0.3 > b['bmax'][2] or b['bmin'][2] - 0.3 > isl['bmax'][2]: continue
            for pt in sample_pts(isl, 96):
                loc, nor, idxf, dist = b['bvh'].find_nearest((float(pt[0]), float(pt[1]), float(pt[2])), 0.3)
                if dist is not None and dist < best:
                    best = dist; bj = j
        floating.append(dict(obj=isl['objname'], mat=isl['mat'], tris=isl['nt'],
                             bmin=[round(float(x), 4) for x in isl['bmin']],
                             bmax=[round(float(x), 4) for x in isl['bmax']],
                             gap_mm=round(best * 1000, 1),
                             nearest=islands[bj]['objname'] if bj >= 0 else None))
floating.sort(key=lambda d: -d['gap_mm'])
res['floating_islands'] = floating

# penetration summary (island pairs with overlap tri pairs), ignore tiny fastener overlaps later
pair_overlap.sort(key=lambda t: -t[0])
res['n_intersect_pairs'] = len(pair_overlap)
res['coplanar_overlap_pairs'] = sum(1 for p in pair_overlap if p[3] > 0)
res['top_intersections'] = [dict(pairs=p[0], coplanar=p[3], a=islands[p[1]]['objname'], amat=islands[p[1]]['mat'],
                                 b=islands[p[2]]['objname'], bmat=islands[p[2]]['mat']) for p in pair_overlap[:30]]
res['coplanar_top'] = [dict(coplanar=p[3], pairs=p[0], a=islands[p[1]]['objname'], b=islands[p[2]]['objname'])
                       for p in sorted(pair_overlap, key=lambda t: -t[3]) if p[3] > 0][:30]

json.dump(res, open(OUT, 'w'), indent=1)
print("AUDIT", res['asset'], "objs", res['n_objects'], "islands", res['n_islands'], "tris", res['tris'],
      "bnd", res['boundary'], "nm", res['nonmanifold'], "deg", res['degenerate'],
      "comps", res['n_contact_components'], "ungrounded", len(res['ungrounded_components']),
      "floating", len(floating), "xpair", res['n_intersect_pairs'], "coplanar", res['coplanar_overlap_pairs'])
