# WP-Q2 geometric "visual red-team" audit (does NOT modify any GLB).
# Detects the visible-flaw classes from geometry + render framing:
#   ground penetration / hovering, detached & floating components, loose seam gaps,
#   cross-object interpenetration (BVH overlap), coplanar overlapping faces (z-fight),
#   degenerate faces, boundary / non-manifold / inconsistent winding, inverted closed shells,
#   right-angle (unbevelled) edges, axis-aligned blockiness, materials/textures/images.
# Usage: blender --background --python visual_audit.py -- <asset> [<asset> ...]
#   env RSB_REPO, RSB_DATA_DIR
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = os.environ.get("RSB_REPO") or os.getcwd()
DATADIR = os.environ.get("RSB_DATA_DIR") or os.path.join(REPO, ".ultramath/smy28e0d8/m2/data")
os.makedirs(DATADIR, exist_ok=True)


class UF:
    def __init__(self):
        self.p = {}
    def find(self, a):
        p = self.p
        while p.setdefault(a, a) != a:
            p[a] = p[p[a]]
            a = p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[ra] = rb


def tri_area(a, b, c):
    return ((b - a).cross(c - a)).length * 0.5


def analyze(asset):
    asset_dir = os.environ.get("RSB_ASSET_DIR") or os.path.join(REPO, "public", "assets")
    glb = os.path.join(asset_dir, asset + ".glb")
    if not os.path.exists(glb):
        glb = os.path.join(REPO, "public", "assets", asset + ".glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    deps = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']

    # ---- global bbox (world) ----
    mns = Vector((1e9,) * 3); mxs = Vector((-1e9,) * 3)
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mns[i] = min(mns[i], w[i]); mxs[i] = max(mxs[i], w[i])
    size = max((mxs - mns)[i] for i in range(3))
    if size <= 0:
        size = 1.0
    weld_eps = max(1e-5, size * 2e-5)
    gap_tol = max(0.003, size * 0.002)
    ground_eps = max(0.005, size * 0.0015)

    out = {"asset": asset, "glb": glb, "bbox_min": [round(v, 5) for v in mns], "bbox_max": [round(v, 5) for v in mxs],
           "size": round(size, 5), "n_meshes": len(meshes), "objects": [], "materials": [],
           "images": []}

    # material / image inventory
    mats = {}
    for o in meshes:
        for s in o.material_slots:
            m = s.material
            if not m:
                continue
            dm = mats.setdefault(m.name, {"name": m.name, "objects": 0, "tris": 0,
                                          "double_sided": not m.use_backface_culling})
            dm["objects"] += 1
    for im in bpy.data.images:
        if im.size[0] == 0:
            continue
        out["images"].append({"name": im.name, "w": im.size[0], "h": im.size[1]})
    out["n_images"] = len(out["images"])
    out["n_materials"] = len(mats)

    # ---- per object topology (welded in world space) ----
    all_tris = []       # (v0,v1,v2, obj_idx)
    obj_tris = []       # per-object list of tri indices
    obj_names = []
    total_boundary = total_nonmanifold = total_inconsistent = 0
    total_degenerate = total_loose_v = total_loose_e = 0
    total_right = total_sharp = total_edges = total_narrow_faces = total_faces = 0
    total_smooth = total_flat = 0
    axis_area = 0.0
    total_area = 0.0
    total_tris_hint = 0
    inverted_shells = 0

    for oi, o in enumerate(meshes):
        me = o.data
        obj_names.append(o.name)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        if weld_eps > 0:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld_eps)
        bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        bm.normal_update()

        boundary = nonmanifold = inconsistent = 0
        right = sharp = chamfer = 0
        for e in bm.edges:
            lf = len(e.link_faces)
            if lf == 1:
                boundary += 1
            elif lf > 2:
                nonmanifold += 1
            elif lf == 2:
                total_edges += 1
                try:
                    ang = math.degrees(e.calc_face_angle(0.0))
                except Exception:
                    ang = 0.0
                if ang > 45.0:
                    sharp += 1
                if 80.0 <= ang <= 100.0:
                    right += 1
                elif 30.0 <= ang <= 60.0:
                    chamfer += 1
                # winding consistency: two loops should traverse edge in opposite directions
                loops = e.link_loops
                if len(loops) == 2:
                    def dirsign(l):
                        nxt = l.link_loop_next
                        return 1 if (l.vert == e.verts[0] and nxt.vert == e.verts[1]) else -1
                    # loop.vert is loop start; loop edge is loop.vert -> loop.link_loop_next.vert
                    try:
                        if dirsign(loops[0]) == dirsign(loops[1]):
                            inconsistent += 1
                    except Exception:
                        pass
        loose_v = sum(1 for v in bm.verts if not v.link_faces)
        loose_e = sum(1 for e in bm.edges if not e.link_faces)

        # faces: area / degenerate / axis-aligned / narrow (chamfer-strip proxy)
        obj_degen = 0
        obj_axis = 0.0
        obj_area = 0.0
        obj_narrow = 0
        obj_faces = len(bm.faces)
        obj_smooth = 0
        # faces -> world triangles for global processing
        base_tri = len(all_tris)
        local_tris = []
        face_data = []
        for f in bm.faces:
            vs = [v.co.copy() for v in f.verts]
            n = f.normal.copy()
            if f.smooth:
                obj_smooth += 1
            # polygon area via fan
            a = 0.0
            for i in range(1, len(vs) - 1):
                a += tri_area(vs[0], vs[i], vs[i + 1])
            obj_area += a
            if a <= max(1e-9, size * size * 1e-9):
                obj_degen += 1
            an = max(abs(n.x), abs(n.y), abs(n.z))
            if an > 0.999:
                obj_axis += a
            # narrow face proxy: edge length aspect
            el = []
            nv = len(vs)
            for i in range(nv):
                el.append((vs[(i + 1) % nv] - vs[i]).length)
            if min(el) > 0 and max(el) / min(el) > 4.0:
                obj_narrow += 1
            # triangulate
            for i in range(1, len(vs) - 1):
                if tri_area(vs[0], vs[i], vs[i + 1]) > 0:
                    local_tris.append((vs[0], vs[i], vs[i + 1]))
            face_data.append((f, vs, n))
        for t in local_tris:
            all_tris.append((t[0], t[1], t[2], oi))
        obj_tris.append(list(range(base_tri, len(all_tris))))

        # inverted closed shell check on connected components of this object (manifold only)
        # count closed components via bmesh: use linked faces
        visited = set()
        for f in bm.faces:
            if f.index in visited:
                continue
            stack = [f]; comp_faces = []
            visited.add(f.index)
            closed = True
            while stack:
                cur = stack.pop(); comp_faces.append(cur)
                for e in cur.edges:
                    if len(e.link_faces) != 2:
                        closed = False
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index); stack.append(nf)
            if closed and len(comp_faces) >= 4:
                vol = 0.0
                for cf in comp_faces:
                    vs = [v.co for v in cf.verts]
                    for i in range(1, len(vs) - 1):
                        vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
                if vol < 0:
                    inverted_shells += 1

        # count tris for reporting (from actual polygons)
        out["objects"].append({
            "name": o.name, "verts": len(bm.verts), "faces": obj_faces,
            "tris": sum(len(f.verts) - 2 for f in bm.faces),
            "materials": [s.material.name if s.material else None for s in o.material_slots],
            "boundary_edges": boundary, "nonmanifold_edges": nonmanifold,
            "inconsistent_edges": inconsistent,
            "degenerate_faces": obj_degen, "loose_verts": loose_v, "loose_edges": loose_e,
            "sharp_edges": sharp, "right_edges": right, "chamfer_edges": chamfer,
            "narrow_faces": obj_narrow, "smooth_faces": obj_smooth, "flat_faces": obj_faces - obj_smooth,
            "area": round(obj_area, 4), "axis_area_frac": round(obj_axis / obj_area, 3) if obj_area > 0 else 0.0,
        })
        total_boundary += boundary; total_nonmanifold += nonmanifold
        total_inconsistent += inconsistent; total_degenerate += obj_degen
        total_loose_v += loose_v; total_loose_e += loose_e
        total_right += right; total_sharp += sharp
        total_narrow_faces += obj_narrow; total_faces += obj_faces
        total_smooth += obj_smooth; total_flat += obj_faces - obj_smooth
        axis_area += obj_axis; total_area += obj_area
        total_tris_hint += sum(len(f.verts) - 2 for f in bm.faces)
        if total_tris_hint > 60000 and len(all_tris) > 200000:
            pass
        bm.free()

    out["totals"] = {
        "tris": total_tris_hint, "verts": sum(x["verts"] for x in out["objects"]),
        "boundary_edges": total_boundary, "nonmanifold_edges": total_nonmanifold,
        "inconsistent_edges": total_inconsistent, "degenerate_faces": total_degenerate,
        "loose_verts": total_loose_v, "loose_edges": total_loose_e,
        "sharp_edges": total_sharp, "right_edges": total_right,
        "narrow_faces": total_narrow_faces, "faces": total_faces,
        "smooth_faces": total_smooth, "flat_faces": total_flat,
        "axis_aligned_area_frac": round(axis_area / total_area, 3) if total_area > 0 else 0.0,
        "inverted_closed_shells": inverted_shells,
        "n_objects": len(meshes),
    }

    # ---- global welded connected components ----
    eps = max(1e-4, size * 2e-4)
    vkey = {}
    vid = []
    for (a, b, c, _) in all_tris:
        ids = []
        for p in (a, b, c):
            k = (round(p.x / eps), round(p.y / eps), round(p.z / eps))
            if k not in vkey:
                vkey[k] = len(vkey)
            ids.append(vkey[k])
        vid.append(ids)
    uf = UF()
    for ids in vid:
        uf.union(ids[0], ids[1]); uf.union(ids[0], ids[2])
    comps = {}
    for ti, ids in enumerate(vid):
        r = uf.find(ids[0])
        comps.setdefault(r, []).append(ti)
    comp_list = []
    # map vertex-key -> list of points (for gap computation)
    comp_pts = {}
    for r, tlist in comps.items():
        mn = [1e9] * 3; mx = [-1e9] * 3
        pts = []
        area = 0.0
        for ti in tlist:
            a, b, c, oi = all_tris[ti]
            area += tri_area(a, b, c)
            for p in (a, b, c):
                if p.x < mn[0]: mn[0] = p.x
                if p.y < mn[1]: mn[1] = p.y
                if p.z < mn[2]: mn[2] = p.z
                if p.x > mx[0]: mx[0] = p.x
                if p.y > mx[1]: mx[1] = p.y
                if p.z > mx[2]: mx[2] = p.z
                pts.append(p)
        # subsample pts for KDTree
        step = max(1, len(pts) // 1500)
        pts = pts[::step]
        comp_pts[r] = pts
        comp_list.append({"root": r, "tris": len(tlist), "area": round(area, 5),
                          "min": [round(v, 4) for v in mn], "max": [round(v, 4) for v in mx],
                          "minz": round(mn[2], 4), "maxz": round(mx[2], 4),
                          "cx": round((mn[0] + mx[0]) / 2, 4), "cy": round((mn[1] + mx[1]) / 2, 4)})
    comp_list.sort(key=lambda c: -c["tris"])
    out["n_components"] = len(comp_list)
    out["components_top"] = comp_list[:12]

    # ---- component gaps via surface distance (BVH find_nearest_range) ----
    # A part is attached if its surface is within gap_tol of another component's surface
    # (touching or penetrating). Grounded = crosses/touches the z=0 ground plane.
    roots = [c["root"] for c in comp_list]
    comp_of_tri = [0] * len(all_tris)
    for ci, r in enumerate(roots):
        for ti in comps[r]:
            comp_of_tri[ti] = ci
    bvh_verts = []
    bvh_polys = []
    for a, b, c, _ in all_tris:
        k = len(bvh_verts)
        bvh_verts.extend((a, b, c))
        bvh_polys.append((k, k + 1, k + 2))
    global_bvh = BVHTree.FromPolygons(bvh_verts, bvh_polys) if bvh_polys else None
    search_r = max(0.02, size * 0.012)

    floating = []
    loose_gaps = []
    enclosed = []
    # per-comp triangle lists for penetration test
    comp_tris = {c["root"]: comps[c["root"]] for c in comp_list}
    comp_idx = {c["root"]: i for i, c in enumerate(comp_list)}
    for ci, c in enumerate(comp_list):
        r = c["root"]
        pts = comp_pts[r]
        if len(pts) > 220:
            step = max(1, len(pts) // 220)
            pts = pts[::step]
        # include triangle centroids so face-face crossings are not missed by vertex-only sampling
        qpts = list(pts)
        tl = comp_tris[r]
        if len(tl) <= 200:
            for ti in tl:
                a, b, c2, _ = all_tris[ti]
                qpts.append((a + b + c2) / 3.0)
        best = search_r + 1.0
        penetrating = False
        if global_bvh is not None and len(comp_list) > 1:
            for p in qpts:
                try:
                    hits = global_bvh.find_nearest_range(p, min(best, search_r))
                except Exception:
                    hits = []
                for (co, nrm, idx, dist) in hits:
                    if comp_of_tri[idx] != ci and dist < best:
                        best = dist
            if best > gap_tol:
                # exact surface-crossing test between this component and all other components
                ct = comp_tris[r]
                cv = []
                cp = []
                for ti in ct:
                    a, b, c2, _ = all_tris[ti]
                    k0 = len(cv)
                    cv.extend((a, b, c2))
                    cp.append((k0, k0 + 1, k0 + 2))
                cbvh = BVHTree.FromPolygons(cv, cp)
                ov = cbvh.overlap(global_bvh)
                for (ii, jj) in ov:
                    if comp_of_tri[jj] != ci:
                        penetrating = True
                        break
                if penetrating:
                    best = 0.0
        c["gap"] = 0.0 if (penetrating or best <= 0.0) else (round(best, 5) if best <= search_r else None)
        c["penetrating"] = bool(penetrating)
        grounded = c["minz"] <= ground_eps
        c["grounded"] = bool(grounded)
        is_enclosed = False
        if (not grounded) and best > gap_tol:
            for ci2, c2 in enumerate(comp_list):
                if ci2 == ci:
                    continue
                if (c2["min"][0] < c["min"][0] and c2["min"][1] < c["min"][1] and c2["min"][2] < c["min"][2] and
                        c2["max"][0] > c["max"][0] and c2["max"][1] > c["max"][1] and c2["max"][2] > c["max"][2]):
                    is_enclosed = True
                    break
        if (not grounded) and best > gap_tol:
            rec = {"tris": c["tris"], "minz": c["minz"],
                   "gap": round(best, 4) if best <= search_r else ">%.3f" % search_r,
                   "bbox": [c["min"], c["max"]], "cx": c["cx"], "cy": c["cy"]}
            if is_enclosed:
                enclosed.append(rec)
            else:
                floating.append(rec)
        if 0.0 < best <= max(0.02, size * 0.01) and c["tris"] >= 4:
            loose_gaps.append({"tris": c["tris"], "gap": round(best, 4), "minz": c["minz"],
                               "grounded": bool(grounded), "bbox": [c["min"], c["max"]]})
    floating.sort(key=lambda f: -f["tris"])
    out["floating_components"] = floating[:25]
    out["n_floating"] = len(floating)
    out["enclosed_components"] = enclosed[:10]
    out["n_enclosed"] = len(enclosed)
    loose_gaps.sort(key=lambda f: -f["gap"])
    out["loose_gap_components"] = loose_gaps[:15]
    out["n_loose_gap"] = len(loose_gaps)

    # ---- cross-object interpenetration (BVHTree.overlap) ----
    # Some GLBs are kits of modules superposed at the origin and split/placed at runtime
    # (sol_districts: 6 districts cloned by name; sol_outposts: 4 stations cloned by prefix).
    # For those, cross-module overlaps/coplanarity are by design and must not be reported.
    GROUP_OF = {"sol_districts": lambda n: n.split("_")[0], "sol_outposts": lambda n: n.split("_")[0]}
    gfun = GROUP_OF.get(asset)
    obj_group = [gfun(n) if gfun else None for n in obj_names]
    if gfun:
        gb = {}
        for oi, o in enumerate(out["objects"]):
            # world bbox per object recomputed from all_tris
            g = obj_group[oi]
            tris = [(all_tris[ti][0], all_tris[ti][1], all_tris[ti][2]) for ti in obj_tris[oi]]
            rec = gb.setdefault(g, {"objs": 0, "tris": 0, "min": [1e9] * 3, "max": [-1e9] * 3})
            rec["objs"] += 1; rec["tris"] += o["tris"]
            for t in tris:
                for p in t:
                    for k in range(3):
                        rec["min"][k] = min(rec["min"][k], p[k]); rec["max"][k] = max(rec["max"][k], p[k])
        out["modules"] = {g: {"objs": r["objs"], "tris": r["tris"],
                              "min": [round(v, 3) for v in r["min"]], "max": [round(v, 3) for v in r["max"]]}
                          for g, r in sorted(gb.items())}
    bvhs = []
    oaabbs = []
    for oi in range(len(meshes)):
        tris = [(all_tris[ti][0], all_tris[ti][1], all_tris[ti][2]) for ti in obj_tris[oi]]
        if not tris:
            bvhs.append(None); oaabbs.append(None); continue
        bvhs.append(BVHTree.FromPolygons([v for t in tris for v in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]))
        mn = [min(t[0][k] for t in tris) for k in range(3)]
        for t in tris:
            for p in t:
                for k in range(3):
                    if p[k] < mn[k]: mn[k] = p[k]
        mx = [max(t[0][k] for t in tris) for k in range(3)]
        for t in tris:
            for p in t:
                for k in range(3):
                    if p[k] > mx[k]: mx[k] = p[k]
        oaabbs.append((mn, mx))
    inter = []
    for i in range(len(meshes)):
        if bvhs[i] is None:
            continue
        for j in range(i + 1, len(meshes)):
            if bvhs[j] is None:
                continue
            if gfun and obj_group[i] != obj_group[j]:
                continue
            amn, amx = oaabbs[i]; bmn, bmx = oaabbs[j]
            overlap = all(amn[k] <= bmx[k] + 1e-6 and bmn[k] <= amx[k] + 1e-6 for k in range(3))
            if not overlap:
                continue
            prs = bvhs[i].overlap(bvhs[j])
            if prs:
                inter.append({"a": obj_names[i], "b": obj_names[j], "tri_pairs": len(prs)})
    inter.sort(key=lambda x: -x["tri_pairs"])
    out["object_intersections"] = inter[:25]
    out["n_intersecting_object_pairs"] = len(inter)

    # ---- coplanar overlapping faces (z-fight proxy) ----
    # bucket faces by quantized plane; exact 2D polygon overlap area via convex clip on triangulated faces
    buckets = {}
    all_faces = []
    # gather world-space polygons per mesh (unwelded original polygons keep material id)
    for oi, o in enumerate(meshes):
        me = o.data
        mw = o.matrix_world
        nmat = mw.inverted().transposed().to_3x3()
        for p in me.polygons:
            vs = [mw @ me.vertices[vi].co for vi in p.vertices]
            n = (nmat @ p.normal).normalized()
            if n.length < 0.5:
                continue
            d = n.dot(vs[0])
            key = (round(n.x * 50), round(n.y * 50), round(n.z * 50), round(d / max(1e-3, size * 0.0005)))
            buckets.setdefault(key, []).append((len(all_faces), vs, n, oi, p.material_index))
            all_faces.append((vs, n, oi))
    coplanar = []
    coplanar_count = 0
    coplanar_same = 0
    coplanar_opp = 0
    coplanar_area = 0.0
    coplanar_vis_area = 0.0
    coplanar_down_area = 0.0
    coplanar_vis_pairs = 0
    for key, items in buckets.items():
        if len(items) < 2 or len(items) > 4000:
            continue
        n = items[0][2]
        # basis
        ax = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
        u = n.cross(ax).normalized()
        v = n.cross(u).normalized()
        proj = {}
        for (fi, vs, nn, oi, mi) in items:
            pts2 = [(p.dot(u), p.dot(v)) for p in vs]
            xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
            proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
        # sort by min x for sweep
        arr = sorted(items, key=lambda it: proj[it[0]][0])
        eps2 = max(1e-5, (size * 0.0005) ** 2)

        def tris2(pts2):
            return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]

        def clip_area(t1, t2):
            # Sutherland-Hodgman clip t1 by t2 (both CCW or any orientation -> ensure orientation)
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
                if not inp:
                    break
                ex, ey = x2 - x1, y2 - y1
                def side(p):
                    return ex * (p[1] - y1) - ey * (p[0] - x1)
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

        for ii in range(len(arr)):
            fi = arr[ii][0]
            ab = proj[fi]
            for jj in range(ii + 1, len(arr)):
                fj = arr[jj][0]
                bb = proj[fj]
                if bb[0] >= ab[2] - 1e-9:
                    break
                if bb[1] >= ab[3] or bb[3] <= ab[1]:
                    continue
                if gfun:
                    ga = obj_group[arr[ii][3]]; gb2 = obj_group[arr[jj][3]]
                    if ga != gb2:
                        continue
                n1 = arr[ii][2]; n2 = arr[jj][2]
                if abs(n1.dot(n2)) < 0.997:
                    continue
                # true coplanarity: every vertex of j within copl_tol of i's plane
                copl_tol = max(0.0008, size * 0.0008)
                p0 = arr[ii][1][0]
                pj = arr[jj][1]
                dev = 0.0
                for p in pj:
                    dd = abs(n1.dot(p - p0))
                    if dd > dev:
                        dev = dd
                if dev > copl_tol:
                    continue
                # candidate overlap; compute exact area
                t1s = tris2(ab[4]); t2s = tris2(bb[4])
                area = 0.0
                for t1 in t1s:
                    ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                    ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                    for t2 in t2s:
                        if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                            continue
                        if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                            continue
                        area += clip_area(t1, t2)
                if area > eps2:
                    n1 = arr[ii][2]; n2 = arr[jj][2]
                    same_side = n1.dot(n2) > 0
                    coplanar_count += 1
                    if same_side: coplanar_same += 1
                    else: coplanar_opp += 1
                    coplanar_area += area
                    nrmv = n1 if same_side else -n1
                    if nrmv.z >= -0.5:
                        coplanar_vis_area += area
                        coplanar_vis_pairs += 1
                    else:
                        coplanar_down_area += area
                    ctr = [round(sum(p[k] for p in arr[ii][1]) / len(arr[ii][1]), 3) for k in range(3)]
                    nrm = n1 if same_side else -n1
                    mi1 = arr[ii][4]; mi2 = arr[jj][4]
                    rec = {"a": obj_names[arr[ii][3]], "b": obj_names[arr[jj][3]],
                           "same_side": bool(same_side), "area": round(area, 5),
                           "point": ctr, "normal": [round(nrm.x, 2), round(nrm.y, 2), round(nrm.z, 2)],
                           "m1": meshes[arr[ii][3]].data.materials[mi1].name if mi1 < len(meshes[arr[ii][3]].data.materials) else "?",
                           "m2": meshes[arr[jj][3]].data.materials[mi2].name if mi2 < len(meshes[arr[jj][3]].data.materials) else "?",
                           "bb1": [round(min(p[k] for p in arr[ii][1]),2) for k in range(3)] + [round(max(p[k] for p in arr[ii][1]),2) for k in range(3)],
                           "bb2": [round(min(p[k] for p in arr[jj][1]),2) for k in range(3)] + [round(max(p[k] for p in arr[jj][1]),2) for k in range(3)]}
                    coplanar.append(rec)
    coplanar.sort(key=lambda x: -x["area"])
    coplanar.sort(key=lambda x: -x["area"])
    import io
    _dbg = os.environ.get("RSB_DUMP_ALL")
    if _dbg:
        with open(os.path.join(os.path.dirname(_dbg + "/x"), "coplanar_all.json"), "w") as f:
            json.dump(coplanar, f)
        with open(os.path.join(os.path.dirname(_dbg + "/x"), "loose_all.json"), "w") as f:
            json.dump(loose_gaps, f)
        with open(os.path.join(os.path.dirname(_dbg + "/x"), "floating_all.json"), "w") as f:
            json.dump(floating, f)
    out["coplanar_overlaps"] = coplanar[:25]
    out["n_coplanar_pairs"] = coplanar_count
    out["n_coplanar_same_side"] = coplanar_same
    out["n_coplanar_opposite_side"] = coplanar_opp
    out["coplanar_area_total"] = round(coplanar_area, 4)
    out["n_coplanar_visible_pairs"] = coplanar_vis_pairs
    out["coplanar_visible_area"] = round(coplanar_vis_area, 4)
    out["coplanar_down_area"] = round(coplanar_down_area, 4)

    # ---- exact duplicate / coincident faces (same welded vertex set) ----
    dup_map = {}
    for oi, o in enumerate(meshes):
        me = o.data
        mw = o.matrix_world
        for p in me.polygons:
            vs = [mw @ me.vertices[vi].co for vi in p.vertices]
            key = tuple(sorted((round(v.x, 4), round(v.y, 4), round(v.z, 4)) for v in vs))
            dup_map.setdefault(key, []).append((oi, p.index))
    dup_groups = [v for v in dup_map.values() if len(v) > 1]
    out["duplicate_face_groups"] = len(dup_groups)
    out["duplicate_face_examples"] = [
        {"objs": [obj_names[oi] for oi, _ in g[:3]], "n": len(g),
         "pt": [round(x, 3) for x in all_faces[0][0][0]] if False else None}
        for g in dup_groups[:10]]
    # fill example point properly: first vertex of the duplicated polygon
    for ex, g in zip(out["duplicate_face_examples"], dup_groups[:10]):
        oi, pidx = g[0]
        me = meshes[oi].data
        ex["pt"] = [round(x, 3) for x in (meshes[oi].matrix_world @ me.vertices[me.polygons[pidx].vertices[0]].co)]

    # ---- ground relation ----
    out["ground"] = {"zmin": round(mns.z, 4), "zmax": round(mxs.z, 4),
                     "below_zero_depth": round(max(0.0, -mns.z), 4),
                     "above_zero_gap": round(max(0.0, mns.z), 4),
                     "ground_eps": round(ground_eps, 4)}

    # materials with tris
    for o in out["objects"]:
        for mn_ in o["materials"]:
            if mn_ in mats:
                mats[mn_]["tris"] += o["tris"]
    out["materials"] = sorted(mats.values(), key=lambda m: -m["tris"])

    os.makedirs(DATADIR, exist_ok=True)
    with open(os.path.join(DATADIR, "audit_%s.json" % asset), "w") as f:
        json.dump(out, f, indent=1)
    t = out["totals"]
    print("AUDIT_DONE %-20s obj=%d tris=%d bnd=%d nm=%d deg=%d right=%d sharp=%d axis=%.2f comps=%d float=%d gap=%d inter=%d copl=%d z=[%.3f,%.3f]" % (
        asset, t["n_objects"], t["tris"], t["boundary_edges"], t["nonmanifold_edges"], t["degenerate_faces"],
        t["right_edges"], t["sharp_edges"], t["axis_aligned_area_frac"], out["n_components"],
        out["n_floating"], out["n_loose_gap"], out["n_intersecting_object_pairs"], out["n_coplanar_pairs"],
        mns.z, mxs.z), flush=True)


for a in argv:
    try:
        analyze(a)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print("AUDIT_FAIL", a, repr(e), flush=True)
print("AUDIT_BATCH_DONE", len(argv))
