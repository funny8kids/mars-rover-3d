"""WP-M3 geometry audit (Blender headless).

Usage:
  blender --background --python scripts/geo_audit.py -- <file.glb> [--json out.json] [--label name]

Imports a GLB and measures, in world space, a fixed set of geometric quality
proxies on welded topology (weld = 0.1 mm):

  * objects / tris / verts / boundary / non-manifold / degenerate / loose
  * connected components (islands), and for every island: tri count, world
    bbox, centroid, signed volume, min-z, ground contact, nearest distance to
    any other island (KD-tree), winding-consistency / flipped shared edges
  * coplanar overlapping face pairs (z-fight proxy) and duplicate faces
  * sharp edges (dihedral > 45 deg / > 60 deg) and flat-shaded triangle share
  * materials used per tri, UV presence, image/texture counts
  * world bbox per object and total

The JSON is deterministic (no set iteration order).
"""
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
LABEL = os.path.basename(GLB)
OUTJSON = None
i = 1
while i < len(argv):
    if argv[i] == "--json":
        OUTJSON = argv[i + 1]; i += 2
    elif argv[i] == "--label":
        LABEL = argv[i + 1]; i += 2
    else:
        i += 1

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
bpy.context.view_layer.update()

WELD = 1e-4          # 0.1 mm weld quantum (world space)
DEGEN_AREA = 1e-10   # m^2
GROUND_EPS = 0.015   # metres: island within this of global min-z counts as grounded
FLOAT_GAP = 0.02     # metres: island farther than this from every other island and ground
COPL_EPS_D = 2e-3    # metres: coplanar plane offset tolerance
COPL_MIN_AREA = 2e-5 # m^2: minimum overlap area reported
SHARP_ANGLE = math.radians(45.0)
VERY_SHARP = math.radians(60.0)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']

# ---------------------------------------------------------------- gather world tris
all_v = []      # list of Vector (raw world positions)
all_t = []      # list of (a,b,c) raw indices into all_v (per-mesh concatenated)
all_mat = []    # material name per tri
all_obj = []    # object name per tri
obj_info = {}
offset = 0
for o in meshes:
    me = o.data
    me.calc_loop_triangles()
    mw = o.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    all_v.extend(vs)
    matnames = [m.name if m else "<none>" for m in me.materials]
    lt = me.loop_triangles
    ntri = len(lt)
    for t in lt:
        vi = t.vertices
        all_t.append((offset + vi[0], offset + vi[1], offset + vi[2]))
        mi = me.polygons[t.polygon_index].material_index if t.polygon_index < len(me.polygons) else 0
        all_mat.append(matnames[mi] if mi < len(matnames) else "<none>")
        all_obj.append(o.name)
    # per-object bbox
    if vs:
        mn = [min(v[k] for v in vs) for k in range(3)]
        mx = [max(v[k] for v in vs) for k in range(3)]
    else:
        mn = [0, 0, 0]; mx = [0, 0, 0]
    obj_info[o.name] = {
        "verts": len(me.vertices), "tris": ntri,
        "bbox_min": [round(x, 5) for x in mn], "bbox_max": [round(x, 5) for x in mx],
        "materials": matnames,
        "loc": [round(x, 5) for x in o.matrix_world.translation],
    }
    offset += len(vs)

NT = len(all_t)
NV = len(all_v)

# welded vertex ids
weld_map = {}
weld_id = []
for v in all_v:
    key = (round(v.x / WELD), round(v.y / WELD), round(v.z / WELD))
    if key not in weld_map:
        weld_map[key] = len(weld_map)
    weld_id.append(weld_map[key])
NW = len(weld_map)

# welded representative positions (average)
wpos = [Vector((0, 0, 0)) for _ in range(NW)]
wcount = [0] * NW
for i, v in enumerate(all_v):
    wpos[weld_id[i]] += v
    wcount[weld_id[i]] += 1
for i in range(NW):
    wpos[i] = wpos[i] / max(1, wcount[i])

# ------------------------------------------------ topology on welded mesh
edge_faces = {}    # (min,max) -> list of (tri_index, direction)
tri_area = [0.0] * NT
tri_n = [None] * NT
degenerate = 0
deg_samples = []
for ti, (a, b, c) in enumerate(all_t):
    wa, wb, wc = weld_id[a], weld_id[b], weld_id[c]
    pa, pb, pc = all_v[a], all_v[b], all_v[c]
    n = (pb - pa).cross(pc - pa)
    ar = n.length * 0.5
    tri_area[ti] = ar
    tri_n[ti] = n.normalized() if ar > 1e-16 else Vector((0, 0, 0))
    collapsed = (wa == wb or wb == wc or wa == wc)
    if ar < DEGEN_AREA or collapsed:
        degenerate += 1
        if len(deg_samples) < 12:
            deg_samples.append({"tri": ti, "obj": all_obj[ti], "mat": all_mat[ti],
                                "pos": [round(x, 4) for x in ((pa + pb + pc) / 3)],
                                "area": ar, "collapsed": collapsed})
        continue
    for (u, v) in ((wa, wb), (wb, wc), (wc, wa)):
        k = (u, v) if u < v else (v, u)
        edge_faces.setdefault(k, []).append((ti, u, v))

boundary_edges = 0
nonmanifold_edges = 0
manifold_edges = 0
inconsistent_edges = 0
sharp45 = 0
sharp60 = 0
boundary_samples = []
nm_samples = []
inc_samples = []
for k in sorted(edge_faces.keys()):
    lst = edge_faces[k]
    if len(lst) == 1:
        boundary_edges += 1
        if len(boundary_samples) < 12:
            p = wpos[k[0]]
            boundary_samples.append([round(p.x, 4), round(p.y, 4), round(p.z, 4)])
    elif len(lst) == 2:
        manifold_edges += 1
        (t1, u1, v1), (t2, u2, v2) = lst
        if u1 == u2 and v1 == v2:
            inconsistent_edges += 1
            if len(inc_samples) < 12:
                p = wpos[k[0]]
                inc_samples.append({"pos": [round(p.x, 4), round(p.y, 4), round(p.z, 4)],
                                    "t1": t1, "t2": t2, "objs": [all_obj[t1], all_obj[t2]]})
        ang = tri_n[t1].angle(tri_n[t2], 0.0) if tri_n[t1].length and tri_n[t2].length else 0.0
        if ang > SHARP_ANGLE:
            sharp45 += 1
        if ang > VERY_SHARP:
            sharp60 += 1
    else:
        nonmanifold_edges += 1
        if len(nm_samples) < 12:
            p = wpos[k[0]]
            nm_samples.append({"pos": [round(p.x, 4), round(p.y, 4), round(p.z, 4)], "faces": len(lst)})

# loose verts (welded vertices not referenced by any non-degenerate tri)
used = [False] * NW
for ti, (a, b, c) in enumerate(all_t):
    if tri_area[ti] < DEGEN_AREA:
        continue
    used[weld_id[a]] = used[weld_id[b]] = used[weld_id[c]] = True
loose_verts = sum(1 for u in used if not u)

# duplicate faces (same welded vertex triple)
face_key = {}
dup_faces = 0
for ti, (a, b, c) in enumerate(all_t):
    if tri_area[ti] < DEGEN_AREA:
        continue
    s = tuple(sorted((weld_id[a], weld_id[b], weld_id[c])))
    if s in face_key:
        dup_faces += 1
    else:
        face_key[s] = ti

# ------------------------------------------------ connected components (union-find)
parent = list(range(NW))
def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
for ti, (a, b, c) in enumerate(all_t):
    if tri_area[ti] < DEGEN_AREA:
        continue
    wa, wb, wc = weld_id[a], weld_id[b], weld_id[c]
    union(wa, wb); union(wb, wc)

comp_tris = {}
comp_mats = {}
tri_comp = [-1] * NT
for ti, (a, b, c) in enumerate(all_t):
    if tri_area[ti] < DEGEN_AREA:
        continue
    r = find(weld_id[a])
    tri_comp[ti] = r
    comp_tris.setdefault(r, []).append(ti)
    comp_mats.setdefault(r, {})
    comp_mats[r][all_mat[ti]] = comp_mats[r].get(all_mat[ti], 0) + 1

roots = sorted(comp_tris.keys(), key=lambda r: (-len(comp_tris[r]), r))

# per-comp bbox/volume/inconsistent edges
comp_bbox = {}
comp_vol = {}
for r in roots:
    mn = [1e9] * 3; mx = [-1e9] * 3
    vol = 0.0
    for ti in comp_tris[r]:
        a, b, c = all_t[ti]
        pa, pb, pc = all_v[a], all_v[b], all_v[c]
        for p in (pa, pb, pc):
            for k in range(3):
                if p[k] < mn[k]: mn[k] = p[k]
                if p[k] > mx[k]: mx[k] = p[k]
        vol += pa.dot(pb.cross(pc)) / 6.0
    comp_bbox[r] = (mn, mx)
    comp_vol[r] = vol

comp_inc = {}
for k, lst in edge_faces.items():
    if len(lst) == 2:
        (t1, u1, v1), (t2, u2, v2) = lst
        if u1 == u2 and v1 == v2 and tri_comp[t1] >= 0:
            r = tri_comp[t1]
            comp_inc[r] = comp_inc.get(r, 0) + 1

gminz = min((p.z for p in all_v), default=0.0)
gmaxz = max((p.z for p in all_v), default=0.0)
gmin = [min((p[k] for p in all_v), default=0.0) for k in range(3)]
gmax = [max((p[k] for p in all_v), default=0.0) for k in range(3)]

# KD-tree over welded representative vertices for nearest-other-island
kd = KDTree(NW)
for wi in range(NW):
    kd.insert(wpos[wi], wi)
kd.balance()
comp_root_w = {}
for wi in range(NW):
    comp_root_w[wi] = find(wi)
comp_verts = {}
for wi in range(NW):
    comp_verts.setdefault(comp_root_w[wi], []).append(wi)

islands = []
for r in roots:
    mn, mx = comp_bbox[r]
    ntri = len(comp_tris[r])
    # nearest vertex on a different island
    best = 1e9
    best_w = -1
    verts_r = comp_verts.get(r, [])
    for wi in verts_r:
        for (co, idx, dist) in kd.find_range(wpos[wi], 1.0):
            if comp_root_w[idx] != r and dist < best:
                best = dist; best_w = idx
    grounded = (mn[2] <= gminz + GROUND_EPS)
    centroid = [(mn[k] + mx[k]) * 0.5 for k in range(3)]
    islands.append({
        "root": r, "tris": ntri, "verts": len(verts_r),
        "bbox_min": [round(x, 4) for x in mn], "bbox_max": [round(x, 4) for x in mx],
        "centroid": [round(x, 4) for x in centroid],
        "volume": round(comp_vol[r], 5),
        "signed_volume_negative": comp_vol[r] < -1e-7,
        "min_z": round(mn[2], 4), "grounded": grounded,
        "nearest_other_m": None if best > 1e8 else round(best, 5),
        "floating": (not grounded) and best > FLOAT_GAP,
        "inconsistent_edges": comp_inc.get(r, 0),
        "materials": dict(sorted(comp_mats[r].items())),
    })

# ------------------------------------------------ per-object topology counts
obj_edges = {}
for k, lst in edge_faces.items():
    for (ti, u, v) in lst:
        o = all_obj[ti]
        d = obj_edges.setdefault(o, {"boundary": 0, "nonmanifold": 0})
        if len(lst) == 1:
            d["boundary"] += 1
        elif len(lst) > 2:
            d["nonmanifold"] += 1
for o, d in obj_edges.items():
    if o in obj_info:
        obj_info[o]["boundary"] = d["boundary"]
        obj_info[o]["nonmanifold"] = d["nonmanifold"]

# ------------------------------------------------ island surface attachment via BVH
from mathutils.bvhtree import BVHTree
bvh_verts = []
widx = {}
bvh_polys = []
poly_island = []
for ti in range(NT):
    if tri_area[ti] < DEGEN_AREA:
        continue
    poly = []
    for k in all_t[ti]:
        wi = weld_id[k]
        if wi not in widx:
            widx[wi] = len(bvh_verts)
            bvh_verts.append(wpos[wi])
        poly.append(widx[wi])
    bvh_polys.append(tuple(poly))
    poly_island.append(tri_comp[ti])
bvh = BVHTree.FromPolygons(bvh_verts, bvh_polys, all_triangles=True) if bvh_polys else None

def surface_gap(verts_r, own_root, radius=0.05):
    """min distance from island vertices to a triangle of another island, capped at radius"""
    if bvh is None:
        return None
    best = None
    r = radius
    for wi in verts_r:
        p = wpos[wi]
        for loc, nor, idx, dist in bvh.find_nearest_range(p, r if best is None else min(r, best)):
            if poly_island[idx] != own_root:
                if best is None or dist < best:
                    best = dist
                if best < 1e-4:
                    return 0.0
    return best

def island_tris_bvh(r):
    """BVH over one island's triangles (welded representative coords)."""
    vs = []
    vm = {}
    polys = []
    for ti in comp_tris[r]:
        poly = []
        for k in all_t[ti]:
            wi = weld_id[k]
            if wi not in vm:
                vm[wi] = len(vs)
                vs.append(wpos[wi])
            poly.append(vm[wi])
        polys.append(tuple(poly))
    return BVHTree.FromPolygons(vs, polys, all_triangles=True) if polys else None

for isl in islands:
    r = isl["root"]
    objs = {}
    for ti in comp_tris[r]:
        objs[all_obj[ti]] = objs.get(all_obj[ti], 0) + 1
    isl["objs"] = dict(sorted(objs.items()))
    if isl["tris"] <= 4000 and bvh is not None:
        ib = island_tris_bvh(r)
        hits = ib.overlap(bvh)
        inter = any(poly_island[j] != r for (i, j) in hits) if hits else False
        g = None if inter else surface_gap(comp_verts.get(r, []), r, 0.05)
        isl["intersects_other"] = bool(inter)
        isl["surface_gap_m"] = 0.0 if inter else (None if g is None else round(g, 5))
        isl["attached"] = inter or isl["grounded"] or (g is not None)
        isl["floating"] = not isl["attached"]
        isl["inside_other"] = False
        if isl["floating"] and bvh is not None:
            # ray-cast containment test from a few vertices (odd hit count = inside another shell)
            import math as _m
            inside_votes = 0
            total = 0
            for wi in comp_verts.get(r, [])[:40]:
                p = wpos[wi]
                for dirv in (Vector((1, 0, 0)), Vector((0.37, 0.81, 0.45)).normalized()):
                    hits = 0
                    org = p.copy()
                    for _ in range(64):
                        hit = bvh.ray_cast(org, dirv, 1e4)
                        if hit[0] is None:
                            break
                        if poly_island[hit[2]] != r:
                            hits += 1
                        org = hit[0] + dirv * 1e-4
                    total += 1
                    if hits % 2 == 1:
                        inside_votes += 1
            isl["inside_other"] = (total > 0 and inside_votes * 2 > total)
            isl["floating"] = isl["floating"] and not isl["inside_other"]
    else:
        isl["intersects_other"] = True
        isl["surface_gap_m"] = 0.0
        isl["attached"] = True
        isl["floating"] = False
        isl["inside_other"] = False

n_floating = sum(1 for x in islands if x["floating"])
n_grounded = sum(1 for x in islands if x["grounded"])
n_neg_vol = sum(1 for x in islands if x["signed_volume_negative"])
neg_islands = [x for x in islands if x["signed_volume_negative"]]
print("NEG_ISLANDS", len(neg_islands))
for x in neg_islands[:60]:
    print("  neg", x["tris"], x["materials"], x["objs"], "bbox", x["bbox_min"], x["bbox_max"], "vol", x["volume"])
print("FLOATING_ISLANDS", n_floating)
for x in sorted([x for x in islands if x["floating"]], key=lambda y: -y["tris"])[:50]:
    print("  float", x["tris"], x["materials"], x["objs"], "centroid", x["centroid"], "gap", x["surface_gap_m"], "nearest", x["nearest_other_m"])

# ------------------------------------------------ coplanar overlapping faces (z-fight proxy)
# bucket by coarse plane key; verify exactly and compute 2D overlap area.
plane_buckets = {}
for ti in range(NT):
    if tri_area[ti] < DEGEN_AREA:
        continue
    n = tri_n[ti]
    a, b, c = all_t[ti]
    p0 = all_v[a]
    d = n.dot(p0)
    key = (round(n.x * 25), round(n.y * 25), round(n.z * 25), round(d * 50))
    plane_buckets.setdefault(key, []).append(ti)

def tri2d(pa, pb, pc, u, v):
    return [(pa.dot(u), pa.dot(v)), (pb.dot(u), pb.dot(v)), (pc.dot(u), pc.dot(v))]

def poly_area(poly):
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def clip_poly(subject, clip):
    # Sutherland-Hodgman, clip is convex CCW
    def inside(p, a, b):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0
    def inter(p, q, a, b):
        x1, y1 = p; x2, y2 = q; x3, y3 = a; x4, y4 = b
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-18:
            return q
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den
        return (x1 + t * (x2 - x1), y1 + t * (y2 - y1))
    out = subject
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp = out; out = []
        if not inp: break
        s = inp[-1]
        for e in inp:
            if inside(e, a, b):
                if not inside(s, a, b):
                    out.append(inter(s, e, a, b))
                out.append(e)
            elif inside(s, a, b):
                out.append(inter(s, e, a, b))
            s = e
    return out

coplanar_pairs = []
coplanar_area_total = 0.0
for key in sorted(plane_buckets.keys()):
    lst = plane_buckets[key]
    if len(lst) < 2:
        continue
    # sort by bbox along x for sweep
    items = []
    for ti in lst:
        a, b, c = all_t[ti]
        xs = (all_v[a].x, all_v[b].x, all_v[c].x)
        ys = (all_v[a].y, all_v[b].y, all_v[c].y)
        zs = (all_v[a].z, all_v[b].z, all_v[c].z)
        items.append((min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), ti))
    items.sort()
    n_items = len(items)
    if n_items > 1500:
        continue  # too many facets share this coarse plane key; skip to stay tractable
    for ii in range(n_items):
        x0a, x1a, y0a, y1a, z0a, z1a, ta = items[ii]
        na = tri_n[ta]
        da = na.dot(all_v[all_t[ta][0]])
        for jj in range(ii + 1, n_items):
            x0b, x1b, y0b, y1b, z0b, z1b, tb = items[jj]
            if x0b > x1a + 1e-6:
                break
            if x1b < x0a - 1e-6 or y1b < y0a - 1e-6 or y0b > y1a + 1e-6 or z1b < z0a - 1e-6 or z0b > z1a + 1e-6:
                continue
            nb = tri_n[tb]
            if na.dot(nb) < 0.9999:
                continue
            db = nb.dot(all_v[all_t[tb][0]])
            if abs(da - db) > COPL_EPS_D:
                continue
            # 2D basis
            u = na.orthogonal().normalized()
            v = na.cross(u).normalized()
            a3 = [all_v[k] for k in all_t[ta]]
            b3 = [all_v[k] for k in all_t[tb]]
            pa = tri2d(a3[0], a3[1], a3[2], u, v)
            pb = tri2d(b3[0], b3[1], b3[2], u, v)
            # ensure CCW
            def ccw(poly):
                s = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
                return poly if s >= 0 else list(reversed(poly))
            pa, pb = ccw(pa), ccw(pb)
            inter = clip_poly(pa, pb)
            if len(inter) >= 3:
                ar = poly_area(inter)
                if ar >= COPL_MIN_AREA:
                    coplanar_area_total += ar
                    if len(coplanar_pairs) < 400:
                        coplanar_pairs.append({
                            "area": round(ar, 6),
                            "pos": [round((a3[0][k] + a3[1][k] + a3[2][k]) / 3.0, 3) for k in range(3)],
                            "objs": [all_obj[ta], all_obj[tb]],
                            "mats": [all_mat[ta], all_mat[tb]],
                        })

coplanar_pairs.sort(key=lambda x: -x["area"])
coplanar_count = len(coplanar_pairs)

# ------------------------------------------------ material / uv summary
mat_tris = {}
for ti in range(NT):
    mat_tris[all_mat[ti]] = mat_tris.get(all_mat[ti], 0) + 1
uv_meshes = sum(1 for o in meshes if o.data.uv_layers)
flat_tris = 0
for o in meshes:
    flat_tris += sum(1 for p in o.data.polygons if not p.use_smooth)

report = {
    "label": LABEL, "file": GLB, "bytes": os.path.getsize(GLB),
    "objects": len(meshes), "tris": NT, "verts": NV, "welded_verts": NW,
    "boundary_edges": boundary_edges, "nonmanifold_edges": nonmanifold_edges,
    "manifold_edges": manifold_edges, "inconsistent_edges": inconsistent_edges,
    "degenerate_tris": degenerate, "loose_verts": loose_verts, "duplicate_faces": dup_faces,
    "sharp45_edges": sharp45, "sharp60_edges": sharp60,
    "coplanar_overlap_pairs": coplanar_count, "coplanar_overlap_area_m2": round(coplanar_area_total, 5),
    "coplanar_samples": coplanar_pairs[:25],
    "islands": len(islands), "islands_grounded": n_grounded, "islands_floating": n_floating,
    "islands_negative_volume": n_neg_vol,
    "world_bbox_min": [round(x, 5) for x in gmin], "world_bbox_max": [round(x, 5) for x in gmax],
    "world_min_z": round(gminz, 5), "world_max_z": round(gmaxz, 5),
    "materials": dict(sorted(mat_tris.items())), "uv_meshes": uv_meshes,
    "images": len(bpy.data.images), "flat_tris": flat_tris,
    "degenerate_samples": deg_samples, "boundary_samples": boundary_samples,
    "nonmanifold_samples": nm_samples, "inconsistent_samples": inc_samples,
    "island_list": islands,
    "objects_info": obj_info,
}

if OUTJSON:
    os.makedirs(os.path.dirname(OUTJSON), exist_ok=True)
    with open(OUTJSON, "w") as f:
        json.dump(report, f, indent=1, sort_keys=True)

print("GEO_AUDIT", LABEL, "objs", len(meshes), "tris", NT, "verts", NV,
      "boundary", boundary_edges, "nonmanifold", nonmanifold_edges,
      "degen", degenerate, "loose", loose_verts, "dup", dup_faces,
      "sharp45", sharp45, "sharp60", sharp60,
      "coplanar_pairs", coplanar_count, "coplanar_area", round(coplanar_area_total, 4),
      "islands", len(islands), "floating", n_floating, "grounded", n_grounded,
      "inc_edges", inconsistent_edges, "negvol", n_neg_vol,
      "bbox", [round(x, 3) for x in gmin], [round(x, 3) for x in gmax])
