# -*- coding: utf-8 -*-
"""Geometry audit for docs/GDD-assets source-library GLBs (m14 / WP-M12).

Usage:
  AppRun --background --python scripts/gdd_audit.py -- --glb <path> --out <json>
  AppRun --background --python scripts/gdd_audit.py -- --list <txt> --out <json>

Metrics are computed on a welded bmesh copy (dist=1e-5 m) because glTF stores
per-normal / per-UV split vertices; welding recovers the true geometric
topology.  Cross-object checks (floating components, coplanar overlap) are
done on the whole asset so material-split sub-meshes are compared together.
"""
import bpy, bmesh, sys, os, json, math, struct
from mathutils import Vector

EPS_WELD = 1e-5
EPS_DEGEN = 1e-9       # m^2
EPS_NEAR_DEGEN = 1e-7
EPS_FLOAT_GAP = 0.02   # m, component bbox gap
EPS_GROUND = 0.02      # m
MAX_PLANE_GROUP = 600


def args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    d = {}
    i = 0
    while i < len(a):
        if a[i].startswith("--"):
            d[a[i][2:]] = a[i + 1] if i + 1 < len(a) else ""
            i += 2
        else:
            i += 1
    return d


def glb_header_stats(path):
    data = open(path, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    bvs = j.get("bufferViews", [])
    maxres = 0
    px = 0
    for im in j.get("images", []):
        v = bvs[im["bufferView"]]
        b = data[20 + clen + 8 + v.get("byteOffset", 0): 20 + clen + 8 + v.get("byteOffset", 0) + v["byteLength"]]
        w = h = 0
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", b[16:24])
        elif b[:2] == b"\xff\xd8":
            k = 2
            while k < len(b) - 9:
                if b[k] != 0xFF:
                    k += 1
                    continue
                m = b[k + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">HH", b[k + 5:k + 9])
                    break
                k += 2 + struct.unpack(">H", b[k + 2:k + 4])[0]
        px += w * h
        maxres = max(maxres, w, h)
    mats = [m.get("name", "") for m in j.get("materials", [])]
    nodes = [n.get("name", "") for n in j.get("nodes", [])]
    return dict(bytes=len(data), kb=round(len(data) / 1024.0, 1), images=len(j.get("images", [])),
                max_res=maxres, img_mb=round(px * 4 / 1e6, 2), materials=mats,
                nodes=nodes, meshes=len(j.get("meshes", [])))


def plane_key(n, d):
    # SIGNED plane key: only same-facing coplanar faces can z-fight on the
    # visible exterior; back-to-back contact interfaces are internal/hidden.
    return (round(n[0], 3), round(n[1], 3), round(n[2], 3), round(d, 4))


def poly_overlap_area_2d(pa, pb):
    """Convex polygon intersection area via Sutherland-Hodgman clipping."""
    def area(p):
        s = 0.0
        for i in range(len(p)):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % len(p)]
            s += x1 * y2 - x2 * y1
        return s / 2.0
    if area(pa) < 0:
        pa = pa[::-1]
    if area(pb) < 0:
        pb = pb[::-1]
    out = pa
    n = len(pb)
    for i in range(n):
        ax, ay = pb[i]
        bx, by = pb[(i + 1) % n]
        ex, ey = bx - ax, by - ay

        def inside(p):
            return ex * (p[1] - ay) - ey * (p[0] - ax) >= -1e-12
        inp = out
        out = []
        if not inp:
            break
        for k in range(len(inp)):
            p = inp[k]
            q = inp[(k + 1) % len(inp)]
            pin, qin = inside(p), inside(q)
            if pin:
                out.append(p)
            if pin != qin:
                dx, dy = q[0] - p[0], q[1] - p[1]
                den = dx * ey - dy * ex
                if abs(den) > 1e-15:
                    t = ((ax - p[0]) * ey - (ay - p[1]) * ex) / den
                    out.append((p[0] + t * dx, p[1] + t * dy))
    if len(out) < 3:
        return 0.0, (0.0, 0.0)
    a = abs(area(out))
    cx = sum(p[0] for p in out) / len(out)
    cy = sum(p[1] for p in out) / len(out)
    return a, (cx, cy)


def cgap(a, b):
    d = 0.0
    for k in range(3):
        if a["bmax"][k] < b["bmin"][k]:
            d += (b["bmin"][k] - a["bmax"][k]) ** 2
        elif b["bmax"][k] < a["bmin"][k]:
            d += (a["bmin"][k] - b["bmax"][k]) ** 2
    return math.sqrt(d)


def analyze_asset(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    res = dict(file=path, header=glb_header_stats(path))
    objs_info = []
    gmin = Vector((1e9, 1e9, 1e9))
    gmax = Vector((-1e9, -1e9, -1e9))
    total_tris = 0
    total_verts = 0
    material_slots = set()
    all_comps = []
    all_groups = {}
    bvh_verts = []
    bvh_polys = []
    face_normals = []
    for o in objs:
        me = o.data
        mw = o.matrix_world
        tris = sum(max(len(p.vertices) - 2, 0) for p in me.polygons)
        verts = len(me.vertices)
        total_tris += tris
        total_verts += verts
        for ms in o.material_slots:
            if ms.material:
                material_slots.add(ms.material.name)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(mw)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        raw_boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=EPS_WELD)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        wire = sum(1 for e in bm.edges if len(e.link_faces) == 0)
        nonman_gt2 = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        loose_v = sum(1 for v in bm.verts if len(v.link_edges) == 0)
        degen = 0
        near_degen = 0
        sharp = 0
        smooth_edges = 0
        incon = 0
        for f in bm.faces:
            a = f.calc_area()
            if a < EPS_DEGEN:
                degen += 1
            elif a < EPS_NEAR_DEGEN:
                near_degen += 1
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    ang = e.calc_face_angle(0.0)
                except Exception:
                    ang = 0.0
                if ang > math.radians(60):
                    sharp += 1
                else:
                    smooth_edges += 1
                if not e.is_contiguous:
                    incon += 1
        if bm.verts:
            xs = [v.co.x for v in bm.verts]
            ys = [v.co.y for v in bm.verts]
            zs = [v.co.z for v in bm.verts]
            bmin = Vector((min(xs), min(ys), min(zs)))
            bmax = Vector((max(xs), max(ys), max(zs)))
        else:
            bmin = Vector((0, 0, 0)); bmax = Vector((0, 0, 0))
        for i in range(3):
            gmin[i] = min(gmin[i], bmin[i]); gmax[i] = max(gmax[i], bmax[i])
        seen = set()
        comps = []
        for v in bm.verts:
            if v.index in seen:
                continue
            stack = [v]
            seen.add(v.index)
            cverts = []
            while stack:
                u = stack.pop()
                cverts.append(u)
                for e in u.link_edges:
                    w = e.other_vert(u)
                    if w.index not in seen:
                        seen.add(w.index)
                        stack.append(w)
            cfaces = set()
            for u in cverts:
                for f in u.link_faces:
                    cfaces.add(f)
            cxs = [u.co.x for u in cverts]; cys = [u.co.y for u in cverts]; czs = [u.co.z for u in cverts]
            vol = 0.0
            for f in cfaces:
                vs = [l.vert.co for l in f.loops]
                for k in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[k].cross(vs[k + 1])) / 6.0
            closed = all(len(e.link_faces) == 2 for u in cverts for e in u.link_edges)
            comp = dict(obj=o.name, cindex=len(comps), verts=len(cverts), faces=len(cfaces),
                        bmin=[min(cxs), min(cys), min(czs)], bmax=[max(cxs), max(cys), max(czs)],
                        closed=closed, vol=round(vol, 5))
            comps.append(comp)
            all_comps.append(comp)
        for f in bm.faces:
            if f.calc_area() < 1e-6:
                continue
            n = f.normal
            if n.length < 1e-6:
                continue
            d = n.dot(f.calc_center_median())
            mname = ""
            if o.material_slots and f.material_index < len(o.material_slots) and o.material_slots[f.material_index].material:
                mname = o.material_slots[f.material_index].material.name
            pts3 = [tuple(l.vert.co) for l in f.loops]
            all_groups.setdefault((plane_key(n, d), mname), []).append((pts3, o.name))
            # global triangle soup for occlusion ray casts
            base = len(bvh_verts)
            for p in pts3:
                bvh_verts.append(tuple(p))
            for k in range(1, len(pts3) - 1):
                bvh_polys.append((base, base + k, base + k + 1))
                face_normals.append((n.x, n.y, n.z))
        objs_info.append(dict(
            name=o.name, tris=tris, verts_raw=verts,
            bbox_min=[round(v, 4) for v in bmin], bbox_max=[round(v, 4) for v in bmax],
            boundary_raw=raw_boundary, boundary=boundary, wire=wire, nonmanifold_gt2=nonman_gt2,
            loose_verts=loose_v, degenerate=degen, near_degenerate=near_degen,
            sharp_edges=sharp, smooth_edges=smooth_edges, inconsistent_edges=incon,
            components=len(comps), closed_components=sum(1 for c in comps if c["closed"]),
            comps=[dict(cindex=c["cindex"], verts=c["verts"], faces=c["faces"], closed=c["closed"],
                        vol=c["vol"], bmin=[round(x, 4) for x in c["bmin"]],
                        bmax=[round(x, 4) for x in c["bmax"]]) for c in (comps if len(comps) <= 16 else comps[:16])],
            mats=[ms.material.name for ms in o.material_slots if ms.material],
            uv_layers=len(me.uv_layers),
        ))
        bm.free()
    # support-gap floating check: a component floats when nothing below it
    # overlaps its XY footprint within EPS_FLOAT_GAP (or it is above the ground
    # with no support at all).  This catches stacks of floating items.
    floating = []
    for i, c in enumerate(all_comps):
        best = None
        for j, c2 in enumerate(all_comps):
            if i == j:
                continue
            ox = min(c["bmax"][0], c2["bmax"][0]) - max(c["bmin"][0], c2["bmin"][0])
            oy = min(c["bmax"][1], c2["bmax"][1]) - max(c["bmin"][1], c2["bmin"][1])
            if ox <= 1e-4 or oy <= 1e-4:
                continue
            if c2["bmax"][2] <= c["bmin"][2] + 0.01:
                if best is None or c2["bmax"][2] > best[0]:
                    best = (c2["bmax"][2], c2["obj"])
        if best is None:
            if c["bmin"][2] > EPS_GROUND:
                floating.append(dict(obj=c["obj"], cindex=c["cindex"], kind="no-support",
                                     gap=round(c["bmin"][2], 3), nearest="ground",
                                     zmin=round(c["bmin"][2], 3),
                                     bmin=[round(x, 3) for x in c["bmin"]],
                                     bmax=[round(x, 3) for x in c["bmax"]],
                                     faces=c["faces"], solid=c["closed"]))
        else:
            gap = c["bmin"][2] - best[0]
            if gap > EPS_FLOAT_GAP:
                floating.append(dict(obj=c["obj"], cindex=c["cindex"], kind="gap",
                                     gap=round(gap, 3), nearest=best[1],
                                     zmin=round(c["bmin"][2], 3),
                                     bmin=[round(x, 3) for x in c["bmin"]],
                                     bmax=[round(x, 3) for x in c["bmax"]],
                                     faces=c["faces"], solid=c["closed"]))
    coplanar_pairs = 0
    coplanar_area = 0.0
    coplanar_samples = []
    coplanar_by_mat = {}
    zfight_pairs = 0
    zfight_area = 0.0
    zfight_samples = []
    zfight_by_mat = {}
    bvh = None
    try:
        from mathutils.bvhtree import BVHTree
        if bvh_polys:
            bvh = BVHTree.FromPolygons(bvh_verts, bvh_polys, all_triangles=True)
    except Exception as ex:
        print("BVH_FAIL", ex)
    for key, fl in all_groups.items():
        if len(fl) < 2 or len(fl) > MAX_PLANE_GROUP:
            continue
        n = Vector(key[0][:3]).normalized()
        up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
        u = n.cross(up).normalized()
        w = n.cross(u)
        polys = []
        for pts3, _oname in fl:
            pts = [(u.dot(Vector(p)), w.dot(Vector(p))) for p in pts3]
            aminx = min(p[0] for p in pts); amaxx = max(p[0] for p in pts)
            aminy = min(p[1] for p in pts); amaxy = max(p[1] for p in pts)
            polys.append((pts, aminx, amaxx, aminy, amaxy, (pts3, _oname)))
        for i in range(len(polys)):
            pi = polys[i]
            for j in range(i + 1, len(polys)):
                pj = polys[j]
                if pi[2] < pj[1] - 1e-9 or pj[2] < pi[1] - 1e-9 or pi[4] < pj[3] - 1e-9 or pj[4] < pi[3] - 1e-9:
                    continue
                ov, cen2 = poly_overlap_area_2d(pi[0], pj[0])
                if ov > 1e-8:
                    coplanar_pairs += 1
                    coplanar_area += ov
                    mname = key[1]
                    coplanar_by_mat[mname] = coplanar_by_mat.get(mname, 0.0) + ov
                    # sample visibility of the overlap patch from the +normal side
                    p3 = u * cen2[0] + w * cen2[1] + n * key[0][3]
                    vis = True
                    if bvh is not None:
                        # All source-library materials are doubleSided, so any
                        # closer surface (either winding) occludes.  The patch is
                        # visible if it is the first hit from at least one side.
                        vis = False
                        for sgn in (1.0, -1.0):
                            o = p3 + n * (2.0 * sgn)
                            loc, nor, idx, dist = bvh.ray_cast(o, n * (-sgn), 2.2)
                            if loc is None or (o - p3).length - dist < 5e-3:
                                vis = True
                                break
                    if vis:
                        zfight_pairs += 1
                        zfight_area += ov
                        zfight_by_mat[mname] = zfight_by_mat.get(mname, 0.0) + ov
                        if len(zfight_samples) < 400:
                            zfight_samples.append(dict(area=round(ov, 6), mat=mname,
                                                       objs=sorted([pi[5][1], pj[5][1]]),
                                                       pos=[round(p3.x, 3), round(p3.y, 3), round(p3.z, 3)]))
                    if len(coplanar_samples) < 12:
                        coplanar_samples.append(dict(area=round(ov, 6), mat=mname, vis=vis,
                                                     objs=sorted([pi[5][1], pj[5][1]]),
                                                     pos=[round(p3.x, 3), round(p3.y, 3), round(p3.z, 3)]))
    coplanar_samples.sort(key=lambda s: -s["area"])
    res["objects"] = objs_info
    res["n_mesh_objects"] = len(objs)
    res["tris"] = total_tris
    res["verts_raw"] = total_verts
    res["bbox_min"] = [round(v, 4) for v in gmin]
    res["bbox_max"] = [round(v, 4) for v in gmax]
    res["size"] = [round(gmax[i] - gmin[i], 4) for i in range(3)]
    res["z_min"] = round(gmin.z, 4)
    res["z_max"] = round(gmax.z, 4)
    res["boundary"] = sum(o["boundary"] for o in objs_info)
    res["boundary_raw"] = sum(o["boundary_raw"] for o in objs_info)
    res["nonmanifold_gt2"] = sum(o["nonmanifold_gt2"] for o in objs_info)
    res["wire"] = sum(o["wire"] for o in objs_info)
    res["loose_verts"] = sum(o["loose_verts"] for o in objs_info)
    res["degenerate"] = sum(o["degenerate"] for o in objs_info)
    res["near_degenerate"] = sum(o["near_degenerate"] for o in objs_info)
    res["sharp_edges"] = sum(o["sharp_edges"] for o in objs_info)
    res["smooth_edges"] = sum(o["smooth_edges"] for o in objs_info)
    res["inconsistent_edges"] = sum(o["inconsistent_edges"] for o in objs_info)
    res["components"] = len(all_comps)
    res["floating"] = len(floating)
    res["floating_detail"] = floating[:30]
    res["coplanar_pairs"] = coplanar_pairs
    res["coplanar_area"] = round(coplanar_area, 6)
    res["coplanar_by_mat"] = {k: round(v, 4) for k, v in sorted(coplanar_by_mat.items(), key=lambda kv: -kv[1])[:8]}
    res["coplanar_obj"] = dict(res.get("coplanar_obj", {}))
    res["coplanar_samples"] = coplanar_samples
    res["zfight_pairs"] = zfight_pairs
    res["zfight_area"] = round(zfight_area, 6)
    res["zfight_by_mat"] = {k: round(v, 4) for k, v in sorted(zfight_by_mat.items(), key=lambda kv: -kv[1])[:8]}
    res["zfight_samples"] = sorted(zfight_samples, key=lambda s: -s["area"])
    res["material_slots_used"] = sorted(material_slots)
    res["object_names"] = [o.name for o in objs]
    return res


def main():
    a = args()
    out = a.get("out")
    paths = []
    if "glb" in a:
        paths = [a["glb"]]
    elif "list" in a:
        paths = [l.strip() for l in open(a["list"]) if l.strip()]
    results = []
    for p in paths:
        try:
            r = analyze_asset(p)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            r = dict(file=p, error=str(ex))
        results.append(r)
        print("AUDITED", os.path.basename(p), r.get("tris"), "tris bnd", r.get("boundary"),
              "nonm", r.get("nonmanifold_gt2"), "deg", r.get("degenerate"),
              "float", r.get("floating"), "copP", r.get("coplanar_pairs"), "copA", r.get("coplanar_area"),
              "ZF", r.get("zfight_pairs"), r.get("zfight_area"))
    if out:
        with open(out, "w") as f:
            json.dump(results, f, indent=1)
        print("WROTE", out)


if __name__ == "__main__":
    main()
