#!/usr/bin/env python3
"""glb_geo_audit.py — deterministic Blender/bmesh geometric defect atlas for RED STARBASE GLBs.

Run headless (Blender Python):
  PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python tools/qa/glb_geo_audit.py -- \
      [--repo <root>] [--out-dir <dir>] [--json <file>] [--md <file>] [--only a,b] [glb ...]

What it measures (all deterministic, sorted output):
  * raw GLB JSON stats: tris/verts (glTF accessor level), nodes, materials (names/doubleSided),
    images (PNG/JPEG resolved w,h), UV presence for textured primitives, extensionsUsed.
  * per mesh object (world space, vertices welded at --weld-tol, default 1e-4 m):
      boundary edges (1 face), wire edges (0 faces), non-manifold edges (>2 faces),
      degenerate faces (area < --deg-area), zero-length edges, loose verts,
      connected components + per-component detached/floating gap (KD-tree nearest other component),
      winding consistency rate (opposite edge traversal on shared edges),
      signed-volume inversion for closed components,
      dihedral angle histogram (smooth/bevel/boxy/sharp) -> blocky hard-edge proxy,
      smooth-shaded face ratio,
      world bbox / z-range and ground-contact classification,
      per-object material names, UV layer presence.
  * scene-level coplanar overlapping triangle pairs (BVH overlap + parallel normals +
    plane distance + 2-D triangle clip area) -> z-fighting proxy, with world centroids.
  * raw (pre-weld, as-imported) boundary/degenerate counts, so static metrics are compared fairly:
    glTF split vertices make raw boundary-edge counts meaningless; identical-position vertices are
    welded first, the raw count is kept only for provenance.

Outputs JSON + Markdown with severity ranking (P0/P1/P2). This tool is an *audit/localizer*, not a
pass/fail gate: intentional open shells (thin sheets, cloth/glass/decal names, doubleSided) are
labelled `intentional_open_shell` and not counted as P1.
"""
import argparse
import glob
import json
import math
import os
import re
import struct
import sys
import time

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import closest_point_on_tri

VERSION = "1.0"

# Budget class regexes copied verbatim from docs/GDD-refs/m14/art_budget_check.py (labels only;
# the authoritative budget gate is that script, not this audit).
BUDGET_CLASSES = [
    ("building_kit", r"^(sol_districts|sol_outposts)$"),
    ("landmark", r"^(starship_stack|sol_tower|gantry_service|watch_deck|spaceport_gate|habitat_dome|greenhouse|cryo_tank|lox_stand|hub_plaza|reactor_tap|feeder_pillar|lander)$"),
    ("cc0_hero", r"^(overhead_crane|pipe_kit|portable_generator)$"),
    ("vehicle", r"^(sol_rover|sol_truck|crew_rover|roadster|drone|sol_kite)$"),
    ("npc", r"^(astronaut|optimus_bot)$"),
    ("small_prop", r"^(lamp|crystal|beacon_kit|barrier_kit|hazard_sign|telemetry_board|comm_dish|flag_mast|flag_cloth|site_kit|drum_crate|telescope|teleport_pad|rim_rock|feeder_pillar)$"),
    ("prop_kit", r".*"),
]

# Names that strongly suggest an intentionally single-sided/open sheet (cloth, glazing, screens...)
INTENTIONAL_SHEET_RE = re.compile(
    r"(cloth|flag|banner|glass|glazing|decal|sign_?face|board_?face|screen|display|panel|sheet|plane|"
    r"dome|canopy|window|sail|leaf|blade|fin|spoke|grating|net|tarp|membrane|visor|antenna_?sail)",
    re.I,
)
# Assets whose node transforms/geometry are altered at load by src/world/assets.js
# alignLaunchFurniture() (lines 232-300 at HEAD); raw-GLB world-space findings for these must be
# re-checked in runtime space (the loader swaps node axes / moves clamps / extends legs).
RUNTIME_PATCHED = {
    "tank_farm": "alignLaunchFurniture: node p.set(x,-z,y) axis swap + ground/buffer/header/pipe/valve fixes",
    "olm": "alignLaunchFurniture: node p.set(x,-z,y) axis swap + clamp_base/arm/hyd remount, water_ring removed, nozzle y",
    "reactor_tap": "alignLaunchFurniture: leg_* extended to y=4.85/scale.y, tap_iron->tap_enamel material swaps",
}

TEXT_TEX_RE = re.compile(
    r"(sign|board|label|text|hud|decal|poster|logo|telemetry|hazard|gate|screen|display|font|glyph|stencil|mark)",
    re.I,
)


# ----------------------------------------------------------------------------- utils
def safe_name(s):
    return s if s else "<unnamed>"


def vkey(v, nd=4):
    return (round(v[0], nd), round(v[1], nd), round(v[2], nd))


def parse_glb(path):
    """Parse GLB container + JSON chunk. Returns (json_dict, info_dict)."""
    info = {"valid_container": False}
    try:
        data = open(path, "rb").read()
    except OSError as e:
        return None, {"valid_container": False, "error": str(e)}
    if len(data) < 20 or data[:4] != b"glTF":
        return None, {"valid_container": False, "error": "bad magic"}
    ver, total = struct.unpack("<II", data[4:12])
    clen, ctype = struct.unpack("<II", data[12:20])
    if ctype != 0x4E4F534A or 20 + clen > len(data):
        return None, {"valid_container": False, "error": "bad JSON chunk"}
    try:
        j = json.loads(data[20:20 + clen])
    except Exception as e:  # noqa: BLE001
        return None, {"valid_container": False, "error": f"json: {e}"}
    bin_off = 20 + clen + 8
    info = {
        "valid_container": ver == 2 and total == len(data) and bin_off <= len(data) + 8,
        "version": ver,
        "declared_len": total,
        "file_len": len(data),
        "bytes": len(data),
        "kb": round(len(data) / 1024.0, 1),
        "extensionsUsed": sorted(j.get("extensionsUsed", [])),
        "scene_count": len(j.get("scenes", [])),
        "node_count": len(j.get("nodes", [])),
        "mesh_count": len(j.get("meshes", [])),
        "animation_count": len(j.get("animations", [])),
        "skin_count": len(j.get("skins", [])),
    }
    acc = j.get("accessors", [])
    tris = verts = 0
    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            pos = p.get("attributes", {}).get("POSITION")
            if pos is not None:
                verts += acc[pos]["count"]
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                tris += acc[pos]["count"] // 3
    info["gltf_tris"] = tris
    info["gltf_verts"] = verts
    # instance-aware tris: sum tri counts once per node that references a mesh
    mesh_tris = []
    for m in j.get("meshes", []):
        t = 0
        for p in m.get("primitives", []):
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                t += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                t += acc[pos]["count"] // 3
        mesh_tris.append(t)
    mesh_node_uses = {}
    inst_tris = 0
    for n in j.get("nodes", []):
        if "mesh" in n and n["mesh"] < len(mesh_tris):
            mesh_node_uses[n["mesh"]] = mesh_node_uses.get(n["mesh"], 0) + 1
            inst_tris += mesh_tris[n["mesh"]]
    info["gltf_instanced_tris"] = inst_tris
    info["gltf_mesh_instances"] = len([n for n in j.get("nodes", []) if "mesh" in n])
    info["gltf_instanced_meshes"] = sorted(
        [{"mesh": safe_name(j["meshes"][mi].get("name", "")), "uses": u, "tris_each": mesh_tris[mi]}
         for mi, u in mesh_node_uses.items() if u > 1], key=lambda d: (-d["uses"], d["mesh"]))
    # materials
    mats = []
    for m in j.get("materials", []):
        tex_slots = [k for k in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture",
                                 "emissiveTexture", "occlusionTexture")
                     if k in m.get("pbrMetallicRoughness", {}) or k in m]
        pbr = m.get("pbrMetallicRoughness", {})
        for k in ("baseColorTexture", "metallicRoughnessTexture"):
            if k in pbr and k not in tex_slots:
                tex_slots.append(k)
        mats.append({
            "name": safe_name(m.get("name", "")),
            "doubleSided": bool(m.get("doubleSided", False)),
            "alphaMode": m.get("alphaMode", "OPAQUE"),
            "has_texture": bool(tex_slots),
            "tex_slots": sorted(set(tex_slots)),
        })
    info["materials"] = mats
    info["material_names"] = [m["name"] for m in mats]
    # textured primitives missing TEXCOORD_0
    missing_uv = []
    tex_mesh_ids = [i for i, m in enumerate(j.get("materials", [])) if mats[i]["has_texture"]]
    for mi, mesh in enumerate(j.get("meshes", [])):
        for pi, p in enumerate(mesh.get("primitives", [])):
            mat_idx = p.get("material")
            if mat_idx in tex_mesh_ids and "TEXCOORD_0" not in p.get("attributes", {}):
                missing_uv.append({"mesh": safe_name(mesh.get("name", "")), "prim": pi,
                                   "material": mats[mat_idx]["name"]})
    info["textured_prims_missing_uv"] = missing_uv
    # images: resolve PNG/JPEG size from embedded bufferViews
    bvs = j.get("bufferViews", [])
    images = []
    for idx, im in enumerate(j.get("images", [])):
        rec = {"name": safe_name(im.get("name", "")), "mime": im.get("mimeType", ""), "w": 0, "h": 0, "bytes": 0}
        if "bufferView" in im and im["bufferView"] < len(bvs):
            v = bvs[im["bufferView"]]
            off = bin_off + v.get("byteOffset", 0)
            b = data[off: off + v.get("byteLength", 0)]
            rec["bytes"] = len(b)
            if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
                rec["w"], rec["h"] = struct.unpack(">II", b[16:24])
            elif b[:2] == b"\xff\xd8":
                i = 2
                while i < len(b) - 9:
                    if b[i] != 0xFF:
                        i += 1
                        continue
                    mk = b[i + 1]
                    if mk in (0xC0, 0xC1, 0xC2):
                        rec["h"], rec["w"] = struct.unpack(">HH", b[i + 5:i + 9])
                        break
                    if mk in (0xD8, 0xD9) or 0xD0 <= mk <= 0xD7:
                        i += 2
                        continue
                    if i + 4 > len(b):
                        break
                    i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
        images.append(rec)
    info["images"] = images
    info["image_res_max"] = max([max(im["w"], im["h"]) for im in images] + [0])
    info["tiny_images"] = [im for im in images if im["w"] and min(im["w"], im["h"]) < 16]
    info["low_res_images"] = [im for im in images if im["w"] and max(im["w"], im["h"]) < 64]
    info["text_textures"] = [im for im in images if TEXT_TEX_RE.search(im["name"])]
    info["text_materials"] = [m["name"] for m in mats if TEXT_TEX_RE.search(m["name"])]
    info["double_sided_materials"] = [m["name"] for m in mats if m["doubleSided"]]
    return j, info


def res_ground_status(zmin, zmax):
    h = zmax - zmin
    if abs(zmin + zmax) <= max(0.02, 0.05 * max(h, 1e-6)) and zmin < -0.02:
        return "origin_centered"
    if zmin < -0.05:
        return "sunk"
    if zmin > 0.05:
        return "floating"
    return "grounded"


def budget_class(name):
    for cls, pat in BUDGET_CLASSES:
        if re.search(pat, name):
            return cls
    return "prop_kit"


# ----------------------------------------------------------------------------- geometry
def tri_area2d(a, b, c):
    return 0.5 * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def clip_poly_against_tri(poly, tri):
    """Sutherland-Hodgman: clip 2D convex polygon `poly` by CCW triangle `tri`. Returns polygon."""
    def orient(t):
        return tri_area2d(t[0], t[1], t[2])

    t = list(tri)
    if orient(t) < 0:
        t = [t[0], t[2], t[1]]
    out = list(poly)
    for i in range(3):
        a = t[i]
        b = t[(i + 1) % 3]
        if not out:
            return []
        inp = out
        out = []
        ex, ey = b[0] - a[0], b[1] - a[1]

        def side(p):
            return ex * (p[1] - a[1]) - ey * (p[0] - a[0])

        prev = inp[-1]
        sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= -1e-12:
                if sp < -1e-12:
                    # enter: intersection prev->cur
                    den = sp - sc
                    tt = sp / den if abs(den) > 1e-30 else 0.0
                    out.append((prev[0] + tt * (cur[0] - prev[0]), prev[1] + tt * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= -1e-12:
                den = sp - sc
                tt = sp / den if abs(den) > 1e-30 else 0.0
                out.append((prev[0] + tt * (cur[0] - prev[0]), prev[1] + tt * (cur[1] - prev[1])))
            prev, sp = cur, sc
    return out


def poly_area2d(poly):
    if len(poly) < 3:
        return 0.0
    s = 0.0
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def tri_tri_overlap_area(a, b, n):
    """2D overlap area of coplanar triangles a,b (3D tuples), normal n."""
    ax = max(range(3), key=lambda i: abs(n[i]))
    keep = [i for i in range(3) if i != ax]

    def proj(p):
        return (p[keep[0]], p[keep[1]])

    ta = [proj(p) for p in a]
    tb = [proj(p) for p in b]
    if abs(tri_area2d(*ta)) < 1e-14 or abs(tri_area2d(*tb)) < 1e-14:
        return 0.0
    # clip b by a
    clipped = clip_poly_against_tri(tb, ta)
    return poly_area2d(clipped)


def analyze_file(path, args):
    t_start = time.time()
    name = os.path.splitext(os.path.basename(path))[0]
    j, info = parse_glb(path)
    res = {
        "name": name,
        "file": os.path.relpath(path, args.repo) if args.repo else os.path.basename(path),
        "budget_class": budget_class(name),
        "runtime_patch": RUNTIME_PATCHED.get(name),
        "gltf": info,
        "params": {"weld_tol_m": args.weld_tol, "deg_area_m2": args.deg_area,
                   "detach_gap_m": args.detach_gap, "coplanar_plane_tol_m": args.coplanar_plane_tol,
                   "coplanar_min_area_m2": args.coplanar_min_area},
    }
    if j is None:
        res["fatal"] = info.get("error", "parse failed")
        return res

    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:  # noqa: BLE001
        res["fatal"] = f"gltf import: {e}"
        return res

    scene = bpy.context.scene
    mesh_objs = sorted([o for o in bpy.data.objects if o.type == "MESH"], key=lambda o: o.name)
    all_objs = sorted(list(bpy.data.objects), key=lambda o: o.name)

    def root_ancestor(o):
        cur = o
        while cur.parent is not None:
            cur = cur.parent
        return cur

    # kit grouping: multiple top-level roots each holding >=2 mesh descendants (e.g. sol_districts
    # districts, sol_outposts stations) are independent runtime variants -> never compared against
    # each other for detachment/coplanar z-fight. Otherwise the whole file is one assembly.
    root_mesh_count = {}
    root_has_mesh = {}
    for o in mesh_objs:
        r = root_ancestor(o)
        root_mesh_count[r.name] = root_mesh_count.get(r.name, 0) + 1
        root_has_mesh[r.name] = True
    kit_mode = ((len(root_mesh_count) > 1 and len(mesh_objs) >= 12
                 and all(c >= 2 for c in root_mesh_count.values()))
                or name == "pipe_kit")  # pipe_kit = 8 root-level modules cloned individually by src/world/props.js
    group_of = {}
    for o in mesh_objs:
        r = root_ancestor(o).name
        group_of[o.name] = r if kit_mode else "__all__"
    res["kit_mode"] = bool(kit_mode)
    res["kit_roots"] = {k: v for k, v in sorted(root_mesh_count.items())} if kit_mode else None
    res["objects_total"] = len(all_objs)
    res["mesh_objects"] = len(mesh_objs)
    res["non_mesh_objects"] = [o.name for o in all_objs if o.type != "MESH"]

    # ---- raw (pre-weld) stats + per-object
    per_obj = []
    raw_boundary = raw_nonmanifold = raw_wire = raw_deg = 0
    raw_tris = raw_verts = 0
    global_gverts = []
    global_gtris = []  # (i0,i1,i2,obj_idx)
    global_zmin = float("inf")
    global_zmax = float("-inf")
    global_min = [float("inf")] * 3
    global_max = [float("-inf")] * 3
    all_comps = []  # every connected component of every mesh object (for scene-wide gap)
    obj_world_verts = []  # per object list of Vector

    for oi, o in enumerate(mesh_objs):
        me = o.data
        mw = o.matrix_world.copy()
        det = mw.determinant()
        mirrored = det < 0
        me.calc_loop_triangles()
        obj_raw_tris = len(me.loop_triangles)
        obj_raw_verts = len(me.vertices)
        raw_tris += obj_raw_tris
        raw_verts += obj_raw_verts
        mat_names = [safe_name(s.material.name) if s.material else "<none>" for s in o.material_slots]
        double_sided = False
        for s in o.material_slots:
            if s.material is not None and not s.material.use_backface_culling:
                double_sided = True
        me_uv = len(me.uv_layers) > 0
        smooth_faces = sum(1 for p in me.polygons if p.use_smooth)
        smooth_ratio = (smooth_faces / len(me.polygons)) if len(me.polygons) else 0.0

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(mw)
        if mirrored:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        # raw counts before weld (provenance)
        raw_boundary += sum(1 for e in bm.edges if len(e.link_faces) == 1)
        raw_nonmanifold += sum(1 for e in bm.edges if len(e.link_faces) > 2)
        raw_wire += sum(1 for e in bm.edges if len(e.link_faces) == 0)
        raw_deg += sum(1 for f in bm.faces if f.calc_area() < args.deg_area)
        # weld
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=args.weld_tol)
        bm.verts.index_update()
        bm.edges.index_update()
        bm.faces.index_update()
        bm.normal_update()

        nv, ne, nf = len(bm.verts), len(bm.edges), len(bm.faces)
        ntris = sum(max(0, len(f.verts) - 2) for f in bm.faces)
        b_edges = nm_edges = wire_edges = 0
        zero_len_edges = 0
        two_face_edges = 0
        consistent_edges = 0
        dih = {"smooth_lt15": 0, "bevel_15_75": 0, "boxy_75_105": 0, "sharp_gt105": 0}
        sharp_edges = 0
        boxy_edges = 0
        for e in bm.edges:
            lf = len(e.link_faces)
            if lf == 1:
                b_edges += 1
            elif lf == 0:
                wire_edges += 1
            elif lf > 2:
                nm_edges += 1
            if e.calc_length() < 1e-6:
                zero_len_edges += 1
            if lf == 2:
                two_face_edges += 1
                la, lb = e.link_loops
                if la.vert.index != lb.vert.index:
                    consistent_edges += 1
                f1, f2 = e.link_faces[0], e.link_faces[1]
                n1, n2 = f1.normal, f2.normal
                if n1.length > 1e-12 and n2.length > 1e-12:
                    ang = math.degrees(n1.angle(n2, 0.0))
                else:
                    ang = 0.0
                if ang < 15.0:
                    dih["smooth_lt15"] += 1
                elif ang < 75.0:
                    dih["bevel_15_75"] += 1
                elif ang <= 105.0:
                    dih["boxy_75_105"] += 1
                    boxy_edges += 1
                else:
                    dih["sharp_gt105"] += 1
                if ang > 60.0:
                    sharp_edges += 1
        deg_faces = 0
        min_area = float("inf")
        for f in bm.faces:
            a = f.calc_area()
            if a < min_area:
                min_area = a
            if a < args.deg_area:
                deg_faces += 1
        loose_verts = sum(1 for v in bm.verts if len(v.link_edges) == 0)
        # exact duplicate triangles (same 3 welded vertices) -> coincident faces / z-fight
        dup_map = {}
        for f in bm.faces:
            fv = f.verts
            if len(fv) < 3:
                continue
            vids = [v.index for v in fv]
            for i in range(1, len(fv) - 1):
                key = tuple(sorted((vids[0], vids[i], vids[i + 1])))
                dup_map[key] = dup_map.get(key, 0) + 1
        dup_count = sum(c - 1 for c in dup_map.values() if c > 1)
        dup_groups = sum(1 for c in dup_map.values() if c > 1)
        dup_examples = []
        if dup_count:
            cnt = 0
            for key, c in sorted(dup_map.items(), key=lambda kv: (-kv[1], kv[0])):
                if c > 1 and cnt < 6:
                    pts = [vco[i] for i in key]
                    ctr = [round(sum(q[k] for q in pts) / 3.0, 3) for k in range(3)]
                    dup_examples.append({"copies": c, "center": ctr})
                    cnt += 1

        # components over welded verts
        parent = list(range(nv))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                if ra < rb:
                    parent[rb] = ra
                else:
                    parent[ra] = rb

        for e in bm.edges:
            vs = e.verts
            if len(vs) == 2:
                union(vs[0].index, vs[1].index)
        # map faces to components
        base = len(global_gverts)
        comp_stats = {}
        vco = [v.co.copy() for v in bm.verts]
        for vi in range(nv):
            r = find(vi)
            st = comp_stats.get(r)
            if st is None:
                st = {"verts": 0, "tris": 0, "faces": 0, "min": [1e30, 1e30, 1e30],
                      "max": [-1e30, -1e30, -1e30], "boundary": 0, "vol": 0.0, "gids": []}
                comp_stats[r] = st
            st["verts"] += 1
            st["gids"].append(base + vi)
            c = vco[vi]
            for k in range(3):
                if c[k] < st["min"][k]:
                    st["min"][k] = c[k]
                if c[k] > st["max"][k]:
                    st["max"][k] = c[k]
        for f in bm.faces:
            r = find(f.verts[0].index)
            st = comp_stats.get(r)
            if st is None:
                continue
            st["faces"] += 1
            st["tris"] += max(0, len(f.verts) - 2)
            # signed volume fan
            fv = f.verts
            v0 = vco[fv[0].index]
            for i in range(1, len(fv) - 1):
                v1 = vco[fv[i].index]
                v2 = vco[fv[i + 1].index]
                st["vol"] += v0.dot(v1.cross(v2)) / 6.0
        for e in bm.edges:
            if len(e.link_faces) == 1:
                r = find(e.verts[0].index)
                if r in comp_stats:
                    comp_stats[r]["boundary"] += 1
        ncomps = len(comp_stats)
        comp_list = []
        inv_components = []
        for r, st in sorted(comp_stats.items(), key=lambda kv: (-kv[1]["tris"], kv[0])):
            ct = [round((st["min"][k] + st["max"][k]) * 0.5, 3) for k in range(3)]
            comp_list.append({
                "tris": st["tris"], "verts": st["verts"], "boundary": st["boundary"],
                "center": ct,
                "size": [round(st["max"][k] - st["min"][k], 3) for k in range(3)],
                "z_min": round(st["min"][2], 3),
                "closed": st["boundary"] == 0 and st["faces"] > 0,
                "signed_volume_m3": round(st["vol"], 6) if st["boundary"] == 0 else None,
            })
            if st["boundary"] == 0 and st["tris"] >= 4 and st["vol"] < -1e-7:
                inv_components.append({"tris": st["tris"], "center": ct, "volume_m3": round(st["vol"], 5)})
            st["root"] = r

        # register all components for scene-wide gap analysis (after all objects)
        root_uid = {}
        for r, st in comp_stats.items():
            if st["tris"] == 0 and st["verts"] == 0:
                continue
            root_uid[r] = len(all_comps)
            all_comps.append({
                "uid": len(all_comps),
                "object": o.name,
                "group": group_of.get(o.name, "__all__"),
                "z_min": float(st["min"][2]),
                "tris": st["tris"],
                "verts": st["verts"],
                "gids": st["gids"],
                "center": [round((st["min"][k] + st["max"][k]) * 0.5, 3) for k in range(3)],
                "size": [round(st["max"][k] - st["min"][k], 3) for k in range(3)],
                "bbox_min": list(st["min"]), "bbox_max": list(st["max"]),
                "boundary": st["boundary"], "closed": st["boundary"] == 0 and st["faces"] > 0,
                "obj_total_comps": None, "obj_total_tris": None,
            })

        # bbox of object
        if nv:
            omin = [min(v.co[k] for v in bm.verts) for k in range(3)]
            omax = [max(v.co[k] for v in bm.verts) for k in range(3)]
        else:
            omin = [0, 0, 0]
            omax = [0, 0, 0]
        for k in range(3):
            global_min[k] = min(global_min[k], omin[k])
            global_max[k] = max(global_max[k], omax[k])
        global_zmin = min(global_zmin, omin[2])
        global_zmax = max(global_zmax, omax[2])

        # collect global triangles (world welded) for coplanar pass
        for c in vco:
            global_gverts.append((c[0], c[1], c[2]))
        for f in bm.faces:
            fv = f.verts
            if len(fv) < 3:
                continue
            cu = root_uid.get(find(fv[0].index), -1)
            i0 = base + fv[0].index
            for i in range(1, len(fv) - 1):
                i1 = base + fv[i].index
                i2 = base + fv[i + 1].index
                global_gtris.append((i0, i1, i2, oi, cu))
        obj_world_verts.append(len(vco))
        for ci, st in enumerate(comp_stats.values()):
            st["gids"] = st["gids"]
        # record total comps/tris on the just-registered components of this object
        for rec in reversed(all_comps):
            if rec["object"] != o.name or rec["obj_total_comps"] is not None:
                break
            rec["obj_total_comps"] = ncomps
            rec["obj_total_tris"] = ntris

        weld_verts = nv
        boundary_ratio = (b_edges / ne) if ne else 0.0
        winding_rate = (consistent_edges / two_face_edges) if two_face_edges else 1.0
        dih_total = sum(dih.values())
        obj_rec = {
            "name": o.name,
            "group": group_of.get(o.name, "__all__"),
            "materials": mat_names,
            "double_sided": double_sided,
            "has_uv": me_uv,
            "raw_tris": obj_raw_tris,
            "raw_verts": obj_raw_verts,
            "welded_verts": nv,
            "edges": ne,
            "faces": nf,
            "tris": ntris,
            "boundary_edges": b_edges,
            "boundary_ratio": round(boundary_ratio, 4),
            "nonmanifold_edges": nm_edges,
            "wire_edges": wire_edges,
            "degenerate_faces": deg_faces,
            "min_face_area_m2": round(min_area, 12) if min_area < 1e20 else None,
            "zero_length_edges": zero_len_edges,
            "loose_verts": loose_verts,
            "duplicate_faces": dup_count,
            "duplicate_groups": dup_groups,
            "duplicate_examples": dup_examples,
            "components": ncomps,
            "comp_list": comp_list[:12],
            "winding_consistent_rate": round(winding_rate, 5),
            "inconsistent_edges": two_face_edges - consistent_edges,
            "inverted_components": inv_components,
            "dihedral": dih,
            "boxy_edge_ratio": round(boxy_edges / two_face_edges, 4) if two_face_edges else 0.0,
            "sharp_edge_ratio": round(sharp_edges / two_face_edges, 4) if two_face_edges else 0.0,
            "bevel_edge_ratio": round(dih["bevel_15_75"] / two_face_edges, 4) if two_face_edges else 0.0,
            "smooth_face_ratio": round(smooth_ratio, 4),
            "mirrored_negative_scale": bool(mirrored),
            "bbox_min": [round(x, 4) for x in omin],
            "bbox_max": [round(x, 4) for x in omax],
            "size": [round(omax[k] - omin[k], 4) for k in range(3)],
            "flat_thickness_m": round(min(omax[k] - omin[k] for k in range(3)), 5),
            "intentional_sheet_name": bool(INTENTIONAL_SHEET_RE.search(o.name)),
        }
        per_obj.append(obj_rec)
        bm.free()

    res["raw"] = {
        "objects_total": len(all_objs),
        "mesh_objects": len(mesh_objs),
        "tris": raw_tris,
        "verts": raw_verts,
        "boundary_edges_preweld": raw_boundary,
        "nonmanifold_edges_preweld": raw_nonmanifold,
        "wire_edges_preweld": raw_wire,
        "degenerate_faces_preweld": raw_deg,
    }
    res["objects"] = per_obj

    # ---- aggregate object-level metrics
    mesh_objs_with_uv = sum(1 for o in per_obj if o["has_uv"])
    res["uv"] = {
        "mesh_objects_with_uv": mesh_objs_with_uv,
        "mesh_objects_total": len(per_obj),
        "textured_prims_missing_uv": res["gltf"].get("textured_prims_missing_uv", []),
    }
    wv = sum(o["welded_verts"] for o in per_obj)
    edges = sum(o["edges"] for o in per_obj)
    faces = sum(o["faces"] for o in per_obj)
    tris = sum(o["tris"] for o in per_obj)
    boundary = sum(o["boundary_edges"] for o in per_obj)
    nm = sum(o["nonmanifold_edges"] for o in per_obj)
    wire = sum(o["wire_edges"] for o in per_obj)
    degf = sum(o["degenerate_faces"] for o in per_obj)
    loose = sum(o["loose_verts"] for o in per_obj)
    dups = sum(o["duplicate_faces"] for o in per_obj)
    zero_len = sum(o["zero_length_edges"] for o in per_obj)
    comps = sum(o["components"] for o in per_obj)
    # ---- floating-island analysis. Components (connected shells) of all objects in the same
    #      logical group are linked when their surfaces are <= detach_gap apart OR one is embedded
    #      inside the other's closed shell. Linked components form an "island". The main island is
    #      the one with the most triangles; any other island that does NOT rest on the ground plane
    #      (z_min > 0.05) is a floating/ detached sub-assembly -> P0 if gap > 0.05, else P1.
    #      Surface proximity uses a 0.5 m uniform 3-D grid over triangles expanded by detach_gap,
    #      so a vertex resting on a huge face interior (far from that face's vertices) counts as
    #      contact; vertex KD-only would miss it.
    detached = []
    separate_siblings = []
    if all_comps and global_gverts:
        comp_tris = {}
        for ti, tr in enumerate(global_gtris):
            comp_tris.setdefault(tr[4], []).append(ti)
        bvh_cache = {}

        def comp_bvh(uid):
            bv = bvh_cache.get(uid)
            if bv is None:
                tris = comp_tris.get(uid, [])
                if not tris:
                    bvh_cache[uid] = False
                    return False
                polys = [(global_gtris[t][0], global_gtris[t][1], global_gtris[t][2]) for t in tris]
                try:
                    bv = BVHTree.FromPolygons(global_gverts, polys, all_triangles=True, epsilon=0.0)
                except Exception:  # noqa: BLE001
                    bv = False
                bvh_cache[uid] = bv
            return bv

        _ray_d = Vector((1.0, 0.000137, 0.000071)).normalized()

        def point_inside(uid, p):
            bv = comp_bvh(uid)
            if not bv:
                return False
            org = Vector(p)
            hits = 0
            for _ in range(16):
                loc, _n, _idx, _dist = bv.ray_cast(org, _ray_d)
                if loc is None:
                    break
                hits += 1
                org = loc + _ray_d * 1e-5
            return (hits % 2) == 1

        def pt_tri_dist(p, tr):
            cp = closest_point_on_tri(p, Vector(global_gverts[tr[0]]),
                                      Vector(global_gverts[tr[1]]), Vector(global_gverts[tr[2]]))
            return (cp - p).length

        groups = {}
        for rec in all_comps:
            groups.setdefault(rec["group"], []).append(rec)
        CELL = 0.5
        for gname in sorted(groups):
            gcomps = groups[gname]
            if len(gcomps) < 2:
                continue  # single component in this group -> nothing to be detached from
            # 3-D grid of all group triangles (AABB expanded by detach_gap)
            grid = {}
            large = []
            for rec in gcomps:
                for ti in comp_tris.get(rec["uid"], []):
                    tr = global_gtris[ti]
                    a = global_gverts[tr[0]]
                    b = global_gverts[tr[1]]
                    c = global_gverts[tr[2]]
                    lo = [min(a[k], b[k], c[k]) - args.detach_gap for k in range(3)]
                    hi = [max(a[k], b[k], c[k]) + args.detach_gap for k in range(3)]
                    r0 = [int(math.floor(lo[k] / CELL)) for k in range(3)]
                    r1 = [int(math.floor(hi[k] / CELL)) for k in range(3)]
                    ncell = (r1[0] - r0[0] + 1) * (r1[1] - r0[1] + 1) * (r1[2] - r0[2] + 1)
                    if ncell > 512:
                        large.append(ti)
                        continue
                    for ix in range(r0[0], r1[0] + 1):
                        for iy in range(r0[1], r1[1] + 1):
                            for iz in range(r0[2], r1[2] + 1):
                                grid.setdefault((ix, iy, iz), []).append(ti)
            # vertex KD for gap estimate between islands
            gverts_idx = []
            gvert_comp = {}
            for rec in gcomps:
                for g in rec["gids"]:
                    gverts_idx.append(g)
                    gvert_comp[g] = rec["uid"]
            if not gverts_idx:
                continue
            kd = KDTree(len(gverts_idx))
            for li, gi in enumerate(gverts_idx):
                c = global_gverts[gi]
                kd.insert((c[0], c[1], c[2]), li)
            kd.balance()
            ng = len(gverts_idx)

            # ---- links (proximity <= detach_gap or containment)
            links = {rec["uid"]: set() for rec in gcomps}
            for rec in gcomps:
                uid = rec["uid"]
                gids = rec["gids"]
                if not gids:
                    continue
                step = max(1, len(gids) // 32)
                sample = gids[::step][:32] or gids[:1]
                for gi in sample:
                    p = Vector(global_gverts[gi])
                    cellk = (int(math.floor(p[0] / CELL)), int(math.floor(p[1] / CELL)),
                             int(math.floor(p[2] / CELL)))
                    cand = grid.get(cellk, ())
                    for ti in cand:
                        tr = global_gtris[ti]
                        ou = tr[4]
                        if ou == uid or ou in links[uid]:
                            continue
                        if pt_tri_dist(p, tr) <= args.detach_gap:
                            links[uid].add(ou)
                            if uid in links.get(ou, ()):
                                pass
                            else:
                                links.setdefault(ou, set()).add(uid)
                    for ti in large:
                        tr = global_gtris[ti]
                        ou = tr[4]
                        if ou == uid or ou in links[uid]:
                            continue
                        if pt_tri_dist(p, tr) <= args.detach_gap:
                            links[uid].add(ou)
                            links.setdefault(ou, set()).add(uid)
                for _pg in sample[:4]:
                    pr = global_gverts[_pg]
                    for other in gcomps:
                        ouid = other["uid"]
                        if ouid == uid or ouid in links[uid]:
                            continue
                        if not other["closed"] or other["tris"] < 4:
                            continue
                        if not all(other["bbox_min"][k] - 1e-6 <= pr[k] <= other["bbox_max"][k] + 1e-6
                                   for k in range(3)):
                            continue
                        if point_inside(ouid, pr):
                            links[uid].add(ouid)
                            links[ouid].add(uid)

            # ---- union-find into islands
            uids = [rec["uid"] for rec in gcomps]
            uf = {u: u for u in uids}

            def uf_find(x):
                while uf[x] != x:
                    uf[x] = uf[uf[x]]
                    x = uf[x]
                return x

            def uf_union(a, b):
                ra, rb = uf_find(a), uf_find(b)
                if ra != rb:
                    if ra < rb:
                        uf[rb] = ra
                    else:
                        uf[ra] = rb

            for a in uids:
                for b in links.get(a, ()):
                    if b in uf:
                        uf_union(a, b)
            isl = {}
            for rec in gcomps:
                root = uf_find(rec["uid"])
                isl.setdefault(root, []).append(rec)
            island_list = []
            for root, recs in isl.items():
                bmin = [min(r["bbox_min"][k] for r in recs) for k in range(3)]
                bmax = [max(r["bbox_max"][k] for r in recs) for k in range(3)]
                objs = sorted(set(r["object"] for r in recs))
                island_list.append({
                    "root": root, "recs": recs, "uids": set(r["uid"] for r in recs),
                    "tris": sum(r["tris"] for r in recs), "verts": sum(r["verts"] for r in recs),
                    "n_comps": len(recs), "objects": objs,
                    "bbox_min": bmin, "bbox_max": bmax,
                    "center": [round((bmin[k] + bmax[k]) * 0.5, 3) for k in range(3)],
                    "size": [round(bmax[k] - bmin[k], 3) for k in range(3)],
                    "z_min": bmin[2],
                })
            island_list.sort(key=lambda d: (-d["tris"], -d["verts"], d["objects"][0]))
            main_root = island_list[0]["root"] if island_list else None
            uid_to_island = {}
            for il in island_list:
                for r in il["recs"]:
                    uid_to_island[r["uid"]] = il["root"]

            def island_gap(il):
                own_n = il["verts"]
                kbig = min(ng, own_n + 16)
                step = max(1, len(il["recs"]) // 24 + 1)
                samples = []
                for r in il["recs"]:
                    gids = r["gids"]
                    if not gids:
                        continue
                    st = max(1, len(gids) // 8)
                    samples.extend(gids[::st][:8])
                samples = samples[:48]
                best = None
                for gi in samples:
                    c = global_gverts[gi]
                    hits = kd.find_n((c[0], c[1], c[2]), min(32, ng))
                    for (_co, hidx, hd) in hits:
                        g2 = gverts_idx[hidx]
                        if uid_to_island.get(gvert_comp[g2]) != il["root"]:
                            if best is None or hd < best:
                                best = hd
                            break
                    else:
                        if kbig > min(32, ng):
                            for (_co, hidx, hd) in kd.find_n((c[0], c[1], c[2]), kbig):
                                g2 = gverts_idx[hidx]
                                if uid_to_island.get(gvert_comp[g2]) != il["root"]:
                                    if best is None or hd < best:
                                        best = hd
                                    break
                return best

            floating_islands = []
            origin_centered = res_ground_status(global_zmin, global_zmax) == "origin_centered"
            for il in island_list:
                if il["root"] == main_root:
                    continue
                item = {
                    "object": il["objects"][0] if len(il["objects"]) == 1 else "+".join(il["objects"][:3]) + (
                        f"+{len(il['objects']) - 3}" if len(il["objects"]) > 3 else ""),
                    "objects": il["objects"], "group": gname,
                    "tris": il["tris"], "verts": il["verts"], "comps": il["n_comps"],
                    "center": il["center"], "size": il["size"], "z_min_obj": round(il["z_min"], 4),
                }
                # ground-resting sibling island (rock boulders, kit props touching the floor)
                if not origin_centered and il["z_min"] <= 0.05:
                    item["gap_m"] = None
                    separate_siblings.append(item)
                    continue
                g = island_gap(il)
                item["gap_m"] = round(g, 4) if g is not None else None
                item["gap_exact_m"] = None
                floating_islands.append(item)

            # exact gap refinement for worst 25 floating islands: local BVH of other-island tris
            floating_islands.sort(key=lambda d: (-(d["gap_m"] if d["gap_m"] is not None else 999.0), -d["tris"], d["object"]))
            for item in floating_islands[:25]:
                il = next(x for x in island_list if x["center"] == item["center"] and x["tris"] == item["tris"]
                          and len(x["objects"]) == len(item["objects"]))
                lo = [il["bbox_min"][k] - 1.0 for k in range(3)]
                hi = [il["bbox_max"][k] + 1.0 for k in range(3)]
                r0 = [int(math.floor(lo[k] / CELL)) for k in range(3)]
                r1 = [int(math.floor(hi[k] / CELL)) for k in range(3)]
                ncell = (r1[0] - r0[0] + 1) * (r1[1] - r0[1] + 1) * (r1[2] - r0[2] + 1)
                if ncell > 4000:
                    continue
                cand = set()
                for ix in range(r0[0], r1[0] + 1):
                    for iy in range(r0[1], r1[1] + 1):
                        for iz in range(r0[2], r1[2] + 1):
                            for ti in grid.get((ix, iy, iz), ()):
                                if global_gtris[ti][4] not in il["uids"]:
                                    cand.add(ti)
                if not cand:
                    continue
                polys = [(global_gtris[t][0], global_gtris[t][1], global_gtris[t][2]) for t in sorted(cand)]
                try:
                    lbv = BVHTree.FromPolygons(global_gverts, polys, all_triangles=True, epsilon=0.0)
                except Exception:  # noqa: BLE001
                    continue
                ex = None
                for r in il["recs"]:
                    gids = r["gids"]
                    if not gids:
                        continue
                    st = max(1, len(gids) // 12)
                    for gi in gids[::st][:12]:
                        p = Vector(global_gverts[gi])
                        loc, _n, _idx, dist = lbv.find_nearest(p)
                        if dist is not None and (ex is None or dist < ex):
                            ex = dist
                if ex is not None:
                    item["gap_exact_m"] = round(ex, 4)
                    item["gap_m"] = round(ex, 4)
            detached.extend(floating_islands)
        detached.sort(key=lambda d: (-(d["gap_m"] if d["gap_m"] is not None else 999.0), -d["tris"], d["object"]))
        separate_siblings.sort(key=lambda d: (-d["tris"], d["object"]))
    res["component_gap_scanned"] = len(all_comps)
    dih_sum = {"smooth_lt15": 0, "bevel_15_75": 0, "boxy_75_105": 0, "sharp_gt105": 0}
    for o in per_obj:
        for k in dih_sum:
            dih_sum[k] += o["dihedral"][k]
    two_face = sum(dih_sum.values())
    inconsistent = sum(o["inconsistent_edges"] for o in per_obj)
    two_face_edges = two_face  # same definition
    inv_objs = []
    for o in per_obj:
        for c in o["inverted_components"]:
            cc = dict(c)
            cc["object"] = o["name"]
            inv_objs.append(cc)
    res["geometry"] = {
        "welded_verts": wv,
        "edges": edges,
        "faces": faces,
        "tris": tris,
        "boundary_edges": boundary,
        "boundary_ratio": round(boundary / edges, 5) if edges else 0.0,
        "nonmanifold_edges": nm,
        "wire_edges": wire,
        "degenerate_faces": degf,
        "loose_verts": loose,
        "duplicate_faces": dups,
        "zero_length_edges": zero_len,
        "components": comps,
        "detached_components": detached[:5000],
        "detached_count": len(detached),
        "separate_siblings_count": len(separate_siblings),
        "separate_siblings": separate_siblings[:30],
        "inconsistent_edges": inconsistent,
        "winding_consistent_rate": round((two_face_edges - inconsistent) / two_face_edges, 5) if two_face_edges else 1.0,
        "inverted_components": inv_objs[:20],
        "dihedral": dih_sum,
        "boxy_edge_ratio": round(dih_sum["boxy_75_105"] / two_face_edges, 4) if two_face_edges else 0.0,
        "sharp_edge_ratio": round((dih_sum["boxy_75_105"] + dih_sum["sharp_gt105"]) / two_face_edges, 4) if two_face_edges else 0.0,
        "bevel_edge_ratio": round(dih_sum["bevel_15_75"] / two_face_edges, 4) if two_face_edges else 0.0,
        "smooth_face_ratio": round(sum(o["smooth_face_ratio"] * o["faces"] for o in per_obj) / faces, 4) if faces else 1.0,
    }
    res["bbox"] = {
        "min": [round(x, 4) for x in global_min],
        "max": [round(x, 4) for x in global_max],
        "size": [round(global_max[k] - global_min[k], 4) for k in range(3)],
        "z_min": round(global_zmin, 4),
        "z_max": round(global_zmax, 4),
        "height": round(global_zmax - global_zmin, 4),
    }

    res["object_detached"] = []
    res["object_detached_count"] = 0

    # ---- coplanar overlap (BVH)
    cop = {"pairs": 0, "area_m2": 0.0, "examples": [], "capped": False, "skipped": None}
    ntris_global = len(global_gtris)
    if ntris_global == 0:
        cop["skipped"] = "no triangles"
    elif ntris_global > args.max_coplanar_tris:
        cop["skipped"] = f"too many tris ({ntris_global} > {args.max_coplanar_tris})"
    else:
        try:
            bvh = BVHTree.FromPolygons(global_gverts, [(t[0], t[1], t[2]) for t in global_gtris],
                                       all_triangles=True, epsilon=0.0)
            pairs = bvh.overlap(bvh)
        except Exception as e:  # noqa: BLE001
            pairs = []
            cop["skipped"] = f"bvh error: {e}"
        ex = []
        walls = 0
        cop_by_group = {}
        # deterministic order
        pairs.sort()
        max_pairs = 400000
        if len(pairs) > max_pairs:
            cop["capped"] = True
            pairs = pairs[:max_pairs]
        norm_cache = {}

        def tnorm(ti):
            n = norm_cache.get(ti)
            if n is None:
                i0, i1, i2, _o, _cu = global_gtris[ti]
                p0 = Vector(global_gverts[i0])
                p1 = Vector(global_gverts[i1])
                p2 = Vector(global_gverts[i2])
                n = (p1 - p0).cross(p2 - p0)
                ln = n.length
                if ln > 1e-16:
                    n = n / ln
                norm_cache[ti] = n
            return n

        for (i, k) in pairs:
            if i == k:
                continue
            if i > k:
                i, k = k, i
            ti = global_gtris[i]
            tk = global_gtris[k]
            if kit_mode and group_of.get(per_obj[ti[3]]["name"], "__all__") != group_of.get(per_obj[tk[3]]["name"], "__all__"):
                continue  # independent runtime kit variants are never co-present
            if ti[3] == tk[3]:
                # same object: skip triangles sharing a welded vertex (adjacent by construction)
                if (ti[0] == tk[0] or ti[0] == tk[1] or ti[0] == tk[2] or
                        ti[1] == tk[0] or ti[1] == tk[1] or ti[1] == tk[2] or
                        ti[2] == tk[0] or ti[2] == tk[1] or ti[2] == tk[2]):
                    continue
            ni = tnorm(i)
            nk = tnorm(k)
            if ni.length < 0.5 or nk.length < 0.5:
                continue
            if abs(ni.dot(nk)) < args.coplanar_normal_dot:
                continue
            pa = Vector(global_gverts[ti[0]])
            pb = Vector(global_gverts[tk[0]])
            if abs((pb - pa).dot(ni)) > args.coplanar_plane_tol:
                continue
            a = (global_gverts[ti[0]], global_gverts[ti[1]], global_gverts[ti[2]])
            b = (global_gverts[tk[0]], global_gverts[tk[1]], global_gverts[tk[2]])
            area = tri_tri_overlap_area(a, b, ni)
            if area < args.coplanar_min_area:
                continue
            walls += 1
            cop["area_m2"] += area
            if kit_mode:
                gname = per_obj[ti[3]].get("group", "__all__")
                cbg = cop_by_group.setdefault(gname, [0, 0.0])
                cbg[0] += 1
                cbg[1] += area
            ctr = [(a[0][c] + a[1][c] + a[2][c] + b[0][c] + b[1][c] + b[2][c]) / 6.0 for c in range(3)]
            if len(ex) < 40:
                oi = ti[3]
                ok = tk[3]
                ex.append({
                    "area_m2": round(area, 6),
                    "center": [round(c, 3) for c in ctr],
                    "obj_a": per_obj[oi]["name"], "mat_a": (per_obj[oi]["materials"] or ["?"])[0],
                    "obj_b": per_obj[ok]["name"], "mat_b": (per_obj[ok]["materials"] or ["?"])[0],
                    "cross_object": oi != ok,
                })
        cop["pairs"] = walls
        cop["area_m2"] = round(cop["area_m2"], 5)
        cop["by_group"] = {k: {"pairs": v[0], "area_m2": round(v[1], 5)} for k, v in sorted(cop_by_group.items())} if kit_mode else None
        ex.sort(key=lambda e: (-e["area_m2"], e["center"]))
        cop["examples"] = ex[:15]
    res["coplanar"] = cop

    # ---- ground / origin classification
    zmin, zmax, h = res["bbox"]["z_min"], res["bbox"]["z_max"], res["bbox"]["height"]
    ground = res_ground_status(zmin, zmax)
    if name == "flag_cloth":
        ground = "origin_anchored"  # origin = hoist head; cloth hangs downwind (NO_RECENTRE contract)
    if name in ("tank_farm", "olm"):
        ground = "runtime_transformed"  # raw Z-up node layout is remapped by alignLaunchFurniture
    res["ground"] = {"status": ground, "z_min": zmin, "z_max": zmax, "depth_below_zero": round(max(0.0, -zmin), 4)}

    # ---- axis-misassembly detector: ground/floor slabs and roofs must be horizontal in Y-up
    #      (Blender Z-up after glTF import -> thin axis must be z). A vertical "ground"/"roof"
    #      slab means the builder placed height along the wrong axis (whole assembly suspect).
    ground_re = re.compile(r"(^|_)(ground|floor|plinth|paving|foundation|terrace|apron|slab|base|pad)(_|$|\d)", re.I)
    roof_re = re.compile(r"(^|_)(roof|ceiling|awning)(_|$|\d)", re.I)
    not_slab_re = re.compile(r"(lip|trim|edge|rim|rail|bar|bracket|beam|post|stile|strip|board|plate_(?!ground))", re.I)
    axis_anom = []
    for o in per_obj:
        sz = o["size"]
        if min(sz) <= 0:
            continue
        thin = min(range(3), key=lambda k: sz[k])
        ratio = sz[thin] / max(1e-9, max(sz))
        is_g = bool(ground_re.search(o["name"])) and not bool(not_slab_re.search(o["name"]))
        is_r = bool(roof_re.search(o["name"])) and not bool(not_slab_re.search(o["name"]))
        lim = 0.45 if (is_g and re.search(r"(ground|floor|plinth|paving|foundation|slab|base|pad)", o["name"], re.I)) else 0.25
        if is_r:
            lim = 0.25
        if (is_g or is_r) and thin != 2 and ratio < lim:
            axis_anom.append({"object": o["name"], "kind": "ground" if is_g else "roof",
                              "size_xyz_blender": sz, "thin_axis": "xyz"[thin],
                              "thin_ratio": round(ratio, 3),
                              "center": [round((o["bbox_min"][k] + o["bbox_max"][k]) * 0.5, 3) for k in range(3)]})
    res["axis_anomalies"] = axis_anom

    # ---- per-group summary for kit assets (independent runtime roots)
    res["groups"] = []
    if kit_mode:
        for gname in sorted(set(o.get("group", "__all__") for o in per_obj)):
            objs = [o for o in per_obj if o.get("group") == gname]
            gmin = [min(o["bbox_min"][k] for o in objs) for k in range(3)]
            gmax = [max(o["bbox_max"][k] for o in objs) for k in range(3)]
            det_g = sum(1 for d in detached if d["group"] == gname)
            det_gap = [d["gap_m"] for d in detached if d["group"] == gname and d["gap_m"] is not None]
            cg = (cop.get("by_group") or {}).get(gname, {"pairs": 0, "area_m2": 0.0})
            dih_g = {"boxy": 0, "twoface": 0}
            for o in objs:
                dih_g["boxy"] += o["dihedral"]["boxy_75_105"]
                dih_g["twoface"] += sum(o["dihedral"].values())
            res["groups"].append({
                "group": gname, "mesh_objects": len(objs),
                "tris": sum(o["tris"] for o in objs),
                "boundary_edges": sum(o["boundary_edges"] for o in objs),
                "nonmanifold_edges": sum(o["nonmanifold_edges"] for o in objs),
                "degenerate_faces": sum(o["degenerate_faces"] for o in objs),
                "components": sum(o["components"] for o in objs),
                "bbox_min": [round(x, 3) for x in gmin], "bbox_max": [round(x, 3) for x in gmax],
                "z_min": round(gmin[2], 3), "z_max": round(gmax[2], 3),
                "detached_count": det_g,
                "detached_max_gap_m": round(max(det_gap), 4) if det_gap else None,
                "coplanar_pairs": cg["pairs"], "coplanar_area_m2": cg["area_m2"],
                "boxy_edge_ratio": round(dih_g["boxy"] / dih_g["twoface"], 4) if dih_g["twoface"] else 0.0,
            })

    # ---- defect list & severity
    defects = []
    g = res["geometry"]

    def add(sev, code, detail, obj=None, loc=None):
        defects.append({"sev": sev, "code": code, "object": obj,
                        "loc": [round(x, 3) for x in loc] if loc else None, "detail": detail})

    # P1/P0 geometry
    if g["degenerate_faces"] > 0:
        objs = [(o["name"], o["degenerate_faces"]) for o in per_obj if o["degenerate_faces"] > 0]
        objs.sort(key=lambda t: (-t[1], t[0]))
        add("P1", "degenerate_faces", f"{g['degenerate_faces']} faces area<{args.deg_area:g}m² in {objs[:6]}",
            objs[0][0])
    if g["duplicate_faces"] > 0:
        dobjs = [(o["name"], o["duplicate_faces"]) for o in per_obj if o["duplicate_faces"] > 0]
        dobjs.sort(key=lambda t: (-t[1], t[0]))
        dex = []
        for o in per_obj:
            for e in o.get("duplicate_examples", [])[:2]:
                dex.append((o["name"], e["copies"], e["center"]))
        add("P0", "duplicate_faces_hidden",
            f"{g['duplicate_faces']} exact duplicate triangles (same 3 welded verts) in "
            f"{[(n, c) for n, c in dobjs[:6]]}; examples {dex[:4]} — coincident faces guaranteed z-fight "
            f"(same-object pairs excluded from coplanar scan by shared-vertex rule)", dobjs[0][0]) if dobjs else None
    if g["nonmanifold_edges"] > 0:
        objs = [(o["name"], o["nonmanifold_edges"]) for o in per_obj if o["nonmanifold_edges"] > 0]
        objs.sort(key=lambda t: (-t[1], t[0]))
        add("P1", "nonmanifold_edges", f"{g['nonmanifold_edges']} edges with >2 faces in {objs[:6]}", objs[0][0])
    if g["wire_edges"] > 0 or g["loose_verts"] > 0:
        add("P2", "loose_geometry", f"wire_edges={g['wire_edges']} loose_verts={g['loose_verts']}")
    if g["inconsistent_edges"] > 0 or g["winding_consistent_rate"] < 0.98:
        objs = [(o["name"], o["inconsistent_edges"]) for o in per_obj if o["inconsistent_edges"] > 0]
        objs.sort(key=lambda t: (-t[1], t[0]))
        add("P0", "inconsistent_winding",
            f"{g['inconsistent_edges']} shared edges with same-direction face traversal "
            f"(rate {g['winding_consistent_rate']}); worst {objs[:5]}", objs[0][0] if objs else None)
    if g["inverted_components"]:
        c = g["inverted_components"][0]
        add("P0", "inverted_normals",
            f"{len(g['inverted_components'])} closed component(s) with negative signed volume, e.g. {c['object']} "
            f"vol={c['volume_m3']}m³", c["object"], c["center"])
    if axis_anom and name in RUNTIME_PATCHED:
        a0 = axis_anom[0]
        add("INFO", "axis_zup_runtime_swapped",
            f"{len(axis_anom)} {a0['kind']}-like slab(s) are vertical in raw GLB space (thin_{a0['thin_axis']}); "
            f"this asset is Z-up authored and node axes are swapped at load by src/world/assets.js "
            f"alignLaunchFurniture (see runtime_patch) — do NOT re-export rotated without changing that code",
            a0["object"], a0["center"])
    elif axis_anom:
        a0 = axis_anom[0]
        add("P0", "axis_misassembly",
            f"{len(axis_anom)} {a0['kind']}-like slab(s) are vertical in Y-up space: "
            f"{[(a['object'], a['kind'], a['size_xyz_blender'], 'thin_' + a['thin_axis']) for a in axis_anom[:4]]} "
            f"— whole assembly likely built with height on the wrong axis (re-export orientation / rebuild)",
            a0["object"], a0["center"])
    # open shells (aggregate to keep the ledger readable)
    open_single = []
    open_review = []
    for o in per_obj:
        if o["boundary_edges"] == 0:
            continue
        intentional = (o["flat_thickness_m"] < 0.003 or o["intentional_sheet_name"])
        if intentional and (o["double_sided"] or o["flat_thickness_m"] < 0.003 or o["intentional_sheet_name"]):
            continue
        if (not intentional) and (o["boundary_ratio"] > 0.05 or o["boundary_edges"] > 8):
            item = (o["name"], o["boundary_edges"], round(o["boundary_ratio"], 3),
                    o["flat_thickness_m"], o["double_sided"])
            (open_review if o["double_sided"] else open_single).append(item)
    if open_single:
        open_single.sort(key=lambda t: -t[1])
        add("P1", "open_shell",
            f"{len(open_single)} single-sided solid-looking object(s) with open boundary: {open_single[:6]}", open_single[0][0])
    if open_review:
        open_review.sort(key=lambda t: -t[1])
        add("P2", "open_shell_review",
            f"{len(open_review)} double-sided open shell(s) (intentional thin/open tube likely; verify): "
            f"{[(t[0], t[1]) for t in open_review[:8]]}", open_review[0][0])
    # detached components
    if g.get("separate_siblings_count", 0) > 0:
        add("INFO", "separate_grounded_siblings",
            f"{g['separate_siblings_count']} detached island(s) rest on/into the ground plane (z_min<=0.05) and are "
            f"sibling props/rocks, not floating parts: {[(d['object'], d['tris'], d['z_min_obj']) for d in g['separate_siblings'][:6]]}")
    if g["detached_count"] > 0:
        det_all = g["detached_components"]
        n_p0 = sum(1 for d in det_all if d.get("gap_m") is not None and d["gap_m"] > 0.05)
        n_none = sum(1 for d in det_all if d.get("gap_m") is None)
        by_obj = {}
        for d in det_all:
            by_obj[d["object"]] = by_obj.get(d["object"], 0) + 1
        by_obj_s = sorted(by_obj.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
        d0 = det_all[0]
        sev = "P0" if (n_p0 > 0 or n_none > 0) else "P1"
        add(sev, "detached_component",
            f"{g['detached_count']} floating island(s) >{args.detach_gap:g}m from the main structure "
            f"(P0 gap>0.05: {n_p0}, gap unknown: {n_none}, max gap {d0['gap_m']}); worst {d0['object']} "
            f"comps={d0.get('comps')} tris={d0['tris']} gap={d0['gap_m']}m size={d0['size']} "
            f"at {d0['center']}; top objects {by_obj_s[:6]}", d0["object"], d0["center"])
    # coplanar / z-fight
    if cop["pairs"] > 0:
        sev = "P0" if cop["area_m2"] >= 0.01 else "P1"
        e0 = cop["examples"][0] if cop["examples"] else None
        add(sev, "coplanar_overlap", f"{cop['pairs']} coplanar overlapping tri pairs, area={cop['area_m2']}m²"
            + (f", worst {e0['obj_a']}/{e0['obj_b']} area={e0['area_m2']}m²" if e0 else ""),
            e0["obj_a"] if e0 else None, e0["center"] if e0 else None)
    # ground
    if res.get("runtime_patch"):
        add("INFO", "runtime_patch_caveat",
            f"raw-GLB world-space metrics altered at load: {res['runtime_patch']} — re-check detached/coplanar/"
            f"ground findings in runtime space (apply the patch or inspect in browser)")
    if ground == "sunk":
        add("P1", "sunk_below_ground", f"z_min={zmin}m (depth {res['ground']['depth_below_zero']}m)")
    elif ground == "floating":
        add("P1", "floating_above_ground", f"z_min={zmin}m")
    # blocky / low poly / hard edges
    if g["boxy_edge_ratio"] > 0.15 and g["dihedral"]["boxy_75_105"] >= 40:
        worst = max(per_obj, key=lambda o: (o["boxy_edge_ratio"] * o["dihedral"]["boxy_75_105"]))
        add("P1", "boxy_hard_edges", f"90° boxy edges={g['dihedral']['boxy_75_105']} "
            f"({g['boxy_edge_ratio']:.1%} of 2-face edges), bevel-band={g['bevel_edge_ratio']:.1%}, "
            f"smooth-face={g['smooth_face_ratio']:.0%}; worst {worst['name']}", worst["name"])
    elif g["boxy_edge_ratio"] > 0.08 and g["dihedral"]["boxy_75_105"] >= 20:
        add("P2", "boxy_hard_edges_polish", f"90° boxy edges={g['dihedral']['boxy_75_105']} "
            f"({g['boxy_edge_ratio']:.1%}), bevel-band={g['bevel_edge_ratio']:.1%}")
    if tris < 400 and max(res["bbox"]["size"]) >= 1.0:
        add("P1", "low_tri_density", f"only {tris} tris for bbox {res['bbox']['size']}m (blocky silhouette risk)")
    elif tris < 1200 and max(res["bbox"]["size"]) >= 2.0:
        add("P2", "low_tri_density_polish", f"{tris} tris for bbox {res['bbox']['size']}m")
    # UV / textures
    if res["uv"]["textured_prims_missing_uv"]:
        add("P1", "missing_uv", f"{len(res['uv']['textured_prims_missing_uv'])} textured prims without TEXCOORD_0: "
            f"{res['uv']['textured_prims_missing_uv'][:3]}")
    if res["gltf"].get("textured_prims_missing_uv") and mesh_objs_with_uv < len(per_obj):
        pass
    if res["gltf"].get("tiny_images"):
        add("P2", "tiny_texture", f"{len(res['gltf']['tiny_images'])} images with min dimension <16px")
    if res["gltf"].get("low_res_images"):
        add("P2", "low_res_texture", f"{len(res['gltf']['low_res_images'])} images with max dimension <64px: "
            f"{[(im['name'], im['w'], im['h']) for im in res['gltf']['low_res_images'][:6]]}")
    if not res["gltf"]["valid_container"]:
        add("P0", "invalid_glb", "GLB container invalid")
    if res["gltf"].get("gltf_instanced_tris", 0) > res["gltf"].get("gltf_tris", 0) * 1.02:
        add("INFO", "mesh_instancing",
            f"unique tris={res['gltf']['gltf_tris']} but node-instanced tris={res['gltf']['gltf_instanced_tris']} "
            f"via {res['gltf'].get('gltf_instanced_meshes')} (m14 budget gate counts unique accessors only)")
    if res["gltf"].get("text_textures") or res["gltf"].get("text_materials"):
        tt = res["gltf"].get("text_textures", [])
        add("INFO", "text_texture_present", f"text-like textures: {[(t['name'], t['w'], t['h']) for t in tt]}; "
            f"materials={res['gltf'].get('text_materials')} (cmap/ink check owned by sign/text owners)")

    sev_order = {"P0": 0, "P1": 1, "P2": 2, "INFO": 3}
    defects.sort(key=lambda d: (sev_order[d["sev"]], d["code"], d["object"] or "", d["detail"]))
    res["defects"] = defects
    res["severity_counts"] = {s: sum(1 for d in defects if d["sev"] == s) for s in ("P0", "P1", "P2")}
    res["score"] = 1000 * res["severity_counts"]["P0"] + 100 * res["severity_counts"]["P1"] + 10 * res["severity_counts"]["P2"]
    res["elapsed_s"] = round(time.time() - t_start, 2)
    return res


# ----------------------------------------------------------------------------- markdown
def fmt_loc(loc):
    if not loc:
        return "-"
    return "(" + ", ".join(f"{x:.2f}" for x in loc) + ")"


def write_markdown(results, out_path, args):
    L = []
    L.append("# RED STARBASE · 51 件运行时 GLB 几何体检（WP-Q1 自动化度量）")
    L.append("")
    L.append(f"- 工具：`tools/qa/glb_geo_audit.py` v{VERSION}（Blender {bpy.app.version_string} headless + bmesh，确定性排序）")
    L.append(f"- 输入：`public/assets/*.glb` 共 {len(results)} 件；本报告只读测量，不改 GLB。")
    L.append("- 阈值：weld=" + f"{args.weld_tol:g}m；退化面积<{args.deg_area:g}m²；悬空阈值={args.detach_gap:g}m；"
             f"共面判定：|n·n|≥{args.coplanar_normal_dot}、平面距≤{args.coplanar_plane_tol:g}m、2D 重叠≥{args.coplanar_min_area:g}m²。")
    L.append("")
    L.append("## 关键口径：必须焊缝后再计边界边")
    L.append("")
    L.append("glTF 顶点在法线/UV 缝处被拆分（同一位置多份顶点），因此**未焊缝的 boundary edge 数严重虚高**：")
    L.append("例如 astronaut 原始 boundary=13,822，按 1e-4 m 焊缝后 boundary=0（水密）。")
    L.append("本工具同时输出 preweld 与 welded 两套计数，所有严重度判定基于 **welded** 拓扑。")
    L.append("")
    L.append("## 严重度排名（score=1000·P0+100·P1+10·P2）")
    L.append("")
    L.append("| # | asset | score | P0/P1/P2 | tris | objs | boundary(welded) | nonman | deg | comps | detached | coplanar pairs/m² | boxy% | winding | z-range | ground | defects |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(results):
        if r.get("fatal"):
            L.append(f"| {i+1} | {r['name']} | FATAL | - | - | - | - | - | - | - | - | - | - | - | - | {r['fatal']} |")
            continue
        g = r["geometry"]
        bb = r["bbox"]
        sc = r["severity_counts"]
        codes = ",".join(sorted(set(d["code"] for d in r["defects"] if d["sev"] in ("P0", "P1")))) or "clean"
        L.append(f"| {i+1} | {r['name']} | {r['score']} | {sc['P0']}/{sc['P1']}/{sc['P2']} | {g['tris']} | "
                 f"{r['raw']['objects_total']} | {g['boundary_edges']} ({g['boundary_ratio']:.1%}) | {g['nonmanifold_edges']} | "
                 f"{g['degenerate_faces']} | {g['components']} | {g['detached_count']} | "
                 f"{r['coplanar']['pairs']}/{r['coplanar']['area_m2']} | {g['boxy_edge_ratio']:.1%} | "
                 f"{g['winding_consistent_rate']:.3f} | [{bb['z_min']:.2f},{bb['z_max']:.2f}] | {r['ground']['status']} | {codes} |")
    L.append("")
    L.append("## 每件资产明细（缺陷位置 / 对象 / 严重度）")
    L.append("")
    for r in results:
        L.append(f"### {r['name']}  ({r.get('budget_class', '?')}, score {r.get('score', 'FATAL')})")
        if r.get("fatal"):
            L.append(f"- FATAL: {r['fatal']}")
            L.append("")
            continue
        g = r["geometry"]
        bb = r["bbox"]
        gl = r["gltf"]
        L.append(f"- 体量: tris={g['tris']} (gltf {gl.get('gltf_tris')}), verts(welded)={g['welded_verts']} (raw {r['raw']['verts']}), "
                 f"objs={r['raw']['objects_total']} (mesh {r['raw']['mesh_objects']}), mats={len(gl.get('materials', []))}, "
                 f"images={len(gl.get('images', []))}, maxRes={gl.get('image_res_max')}, kb={gl.get('kb')}")
        L.append(f"- BBox: min={bb['min']} max={bb['max']} size={bb['size']} z=[{bb['z_min']},{bb['z_max']}] ground={r['ground']['status']}")
        L.append(f"- 拓扑: preweld boundary={r['raw']['boundary_edges_preweld']} deg={r['raw']['degenerate_faces_preweld']} → "
                 f"welded boundary={g['boundary_edges']} ({g['boundary_ratio']:.2%}), nonmanifold={g['nonmanifold_edges']}, "
                 f"wire={g['wire_edges']}, degenerate={g['degenerate_faces']}, loose={g['loose_verts']}, zeroLen={g['zero_length_edges']}")
        L.append(f"- 分量: comps={g['components']} (scene-wide scanned {r.get('component_gap_scanned')}), "
                 f"detached_islands(gap>{args.detach_gap:g}m)={g['detached_count']}, inverted={len(g['inverted_components'])}")
        L.append(f"- 法线/平滑: winding={g['winding_consistent_rate']}, inconsistent_edges={g['inconsistent_edges']}, "
                 f"smooth_faces={g['smooth_face_ratio']:.1%}; dihedral smooth/bevel/boxy/sharp = "
                 f"{g['dihedral']['smooth_lt15']}/{g['dihedral']['bevel_15_75']}/{g['dihedral']['boxy_75_105']}/{g['dihedral']['sharp_gt105']} "
                 f"(boxy {g['boxy_edge_ratio']:.1%}, bevel-band {g['bevel_edge_ratio']:.1%})")
        L.append(f"- 共面重叠(z-fight 代理): pairs={r['coplanar']['pairs']}, area={r['coplanar']['area_m2']}m²"
                 + (f", skipped={r['coplanar']['skipped']}" if r['coplanar'].get('skipped') else ""))
        if r.get("runtime_patch"):
            L.append(f"- **runtime_patch**: {r['runtime_patch']}（下列 raw-GLB 空间度量需在运行时空间复验）")
        if gl.get("text_textures") or gl.get("text_materials"):
            L.append(f"- 文字贴图: {[(t['name'], t['w'], t['h']) for t in gl.get('text_textures', [])]} mats={gl.get('text_materials')}")
        if r.get("groups"):
            L.append(f"- kit 根分组({len(r['groups'])} 个独立运行体，组间不做悬空/共面比较):")
            L.append("")
            L.append("| group | objs | tris | boundary | nonman | deg | comps | z-range | detached | coplanar pairs/m² | boxy |")
            L.append("|---|---|---|---|---|---|---|---|---|---|---|")
            for gg in r["groups"]:
                L.append(f"| {gg['group']} | {gg['mesh_objects']} | {gg['tris']} | {gg['boundary_edges']} | {gg['nonmanifold_edges']} | "
                         f"{gg['degenerate_faces']} | {gg['components']} | [{gg['z_min']:.2f},{gg['z_max']:.2f}] | {gg['detached_count']} "
                         f"(max {gg['detached_max_gap_m']}) | {gg['coplanar_pairs']}/{gg['coplanar_area_m2']} | {gg['boxy_edge_ratio']:.1%} |")
            L.append("")
        for d in r["defects"]:
            L.append(f"- **{d['sev']}** `{d['code']}` obj={d['object'] or '-'} loc={fmt_loc(d['loc'])} — {d['detail']}")
        if r["coplanar"].get("examples"):
            L.append("- 共面重叠 examples:")
            for e in r["coplanar"]["examples"][:6]:
                L.append(f"  - area={e['area_m2']}m² at {fmt_loc(e['center'])} {e['obj_a']} × {e['obj_b']}"
                         + (" (cross-object)" if e["cross_object"] else ""))
        if r["geometry"].get("detached_components"):
            L.append("- 悬空岛 examples: " + "; ".join(
                f"{d['object']}({d.get('comps')}c/{d['tris']}t) gap={d['gap_m']}m center={d['center']}"
                + (f"[{d['group']}]" if d.get('group') and d['group'] != '__all__' else "")
                for d in r["geometry"]["detached_components"][:8]))
        if gl.get("gltf_instanced_tris", 0) > gl.get("gltf_tris", 0) * 1.02:
            L.append(f"- 实例化: unique tris={gl['gltf_tris']} → node-instanced tris={gl['gltf_instanced_tris']} "
                     f"({gl.get('gltf_instanced_meshes')})")
        L.append("")
    L.append("## 复跑命令")
    L.append("")
    L.append("```bash")
    L.append(f"PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python tools/qa/glb_geo_audit.py -- \\")
    L.append(f"  --repo . --out-dir {os.path.relpath(args.out_dir, args.repo) if os.path.isabs(args.out_dir) else args.out_dir}")
    L.append("```")
    L.append("")
    L.append("## 方法/阈值说明")
    L.append("")
    L.append("- **焊缝**：`bmesh.ops.remove_doubles(dist=weld_tol)`；glTF 拆分顶点必须先合并才能谈水密/边界。")
    L.append("- **boundary**：1 个邻面的边；**non-manifold**：>2 面；wire：0 面；退化面：面积 < deg_area。")
    L.append("- **连通分量/悬空**：按焊接顶点 union-find；每分量取 ≤1200 顶点用 KD-tree 查最近异分量顶点距离 `gap_m`；"
             ">detach_gap 记 detached；对象间也做同样检查（floating_object）。")
    L.append("- **法线一致率**：2 面共享边两侧绕行方向相反记一致；闭合分量符号体积<0 判 inverted_normals。")
    L.append("- **硬边无倒角代理**：二面角 75°–105° 记 boxy（典型 90° 积木硬边），15°–75° 记 bevel band（真实倒角/过渡环）。"
             "boxy 占比高且 bevel band 低 ⇒ 硬插积木感。")
    L.append("- **共面重叠 z-fight 代理**：BVH 自身 overlap 候选 → 法线近平行（|dot|≥0.9995）、平面距≤tol、"
             "2D 三角形裁剪重叠面积≥min_area；同对象排除共享顶点（相邻面），跨对象不排除（贴花/面板共面闪面）。")
    L.append("- **扎地/悬空**：z_min<-0.05 sunk、z_min>0.05 floating；若 |z_min+z_max|≤max(0.02,5%高) 判 origin_centered（飞行/居中资产）。")
    L.append("- 有意开壳（薄片厚度<3mm 或名称 cloth/flag/glass/decal/panel… 且双面/薄）不计 P1 open_shell；其余大边界记为 P1 可疑开壳。")
    L.append("")
    open(out_path, "w", encoding="utf-8").write("\n".join(L) + "\n")


# ----------------------------------------------------------------------------- main
def main():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.getcwd())
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    ap.add_argument("--only", default=None, help="comma-separated asset basenames")
    ap.add_argument("--weld-tol", type=float, default=1e-4)
    ap.add_argument("--deg-area", type=float, default=1e-9)
    ap.add_argument("--detach-gap", type=float, default=0.02)
    ap.add_argument("--coplanar-normal-dot", type=float, default=0.9995)
    ap.add_argument("--coplanar-plane-tol", type=float, default=2e-4)
    ap.add_argument("--coplanar-min-area", type=float, default=1e-5)
    ap.add_argument("--max-coplanar-tris", type=int, default=160000)
    ap.add_argument("glbs", nargs="*")
    args = ap.parse_args(argv)
    args.repo = os.path.abspath(args.repo)
    if args.out_dir is None:
        args.out_dir = os.path.join(args.repo, ".ultramath", "smy28e0d8", "m1")
    args.out_dir = os.path.abspath(args.out_dir)
    os.makedirs(args.out_dir, exist_ok=True)
    json_path = args.json or os.path.join(args.out_dir, "geo_audit.json")
    md_path = args.md or os.path.join(args.out_dir, "GEO-AUDIT.md")

    files = args.glbs or sorted(glob.glob(os.path.join(args.repo, "public", "assets", "*.glb")))
    if args.only:
        want = set(x.strip() for x in args.only.split(",") if x.strip())
        files = [f for f in files if os.path.splitext(os.path.basename(f))[0] in want]
    files = [os.path.abspath(f) for f in files]
    print(f"[glb_geo_audit] {len(files)} files, out={args.out_dir}", flush=True)

    results = []
    for f in files:
        t0 = time.time()
        try:
            r = analyze_file(f, args)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            r = {"name": os.path.splitext(os.path.basename(f))[0], "fatal": f"exception: {e}", "score": 999999,
                 "severity_counts": {"P0": 1, "P1": 0, "P2": 0}, "defects": []}
        results.append(r)
        print(f"[glb_geo_audit] {r['name']:20s} elapsed={time.time()-t0:5.1f}s score={r.get('score')} "
              f"P0={r.get('severity_counts', {}).get('P0')} P1={r.get('severity_counts', {}).get('P1')} "
              f"P2={r.get('severity_counts', {}).get('P2')}", flush=True)

    results.sort(key=lambda r: (-r.get("score", 0), r["name"]))
    payload = {
        "tool": "tools/qa/glb_geo_audit.py",
        "version": VERSION,
        "blender": bpy.app.version_string,
        "params": {
            "weld_tol_m": args.weld_tol, "deg_area_m2": args.deg_area, "detach_gap_m": args.detach_gap,
            "coplanar_normal_dot": args.coplanar_normal_dot, "coplanar_plane_tol_m": args.coplanar_plane_tol,
            "coplanar_min_area_m2": args.coplanar_min_area,
        },
        "summary": {
            "assets": len(results),
            "total_P0": sum(r.get("severity_counts", {}).get("P0", 0) for r in results),
            "total_P1": sum(r.get("severity_counts", {}).get("P1", 0) for r in results),
            "total_P2": sum(r.get("severity_counts", {}).get("P2", 0) for r in results),
            "assets_with_P0": sum(1 for r in results if r.get("severity_counts", {}).get("P0", 0)),
            "assets_with_P1": sum(1 for r in results if r.get("severity_counts", {}).get("P1", 0)),
        },
        "assets": results,
    }
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, sort_keys=False)
    write_markdown(results, md_path, args)
    print(f"[glb_geo_audit] wrote {json_path} and {md_path}", flush=True)


if __name__ == "__main__":
    main()
