# Blender builder for the RED STARBASE A3 signage kit: a real light-box
# `sign_panel` (fascia size, 7.831 x 1.069 m face — the exact slot the runtime
# draws in src/world/districts.js:117), a `storm_panel` (1.2 x 0.6 m warning
# board), a language-switched twin (`sign_panel_en`, identical geometry with
# only the face UV moved to the English strip) and `signs_kit` (all 6 district
# signs + 3 storm levels on one gantry, merged into ONE mesh with ONE material
# so the whole screen is 1 draw call — the P0 gate is <=2).
#
# What the primitives could not do: in 1.4 the six district signs are unlit
# CanvasTextures painted at runtime (districts.js:16-54, MeshBasicMaterial):
# they cannot glow, cannot be localised without rebuilding the canvas, and
# cost 12 textures / 18 draws for 6 buildings. This builder gives the atlas a
# body: a folded aluminium light-box — a casing with a gasket bed, a raised
# mitered bezel with machined corner caps and hex bolts, a hooded visor on
# three tabs with folded end cheeks and a hem, a drip lip, side end caps with
# screws, wall standoffs and back rails, a junction box with a cable gland and
# conduit stub, and hazard labels on the top deck.
#
# One material, one page: every surface — face AND hardware — samples the
# single 2048x2048 atlas (`sign_panel`: baseColor + emissive from the same
# page; docs/GDD/12-art-pipeline.md:271). Hardware swatches in that page are
# deliberately low-luminance so the shared emissive map stays dark on the
# frame at the night cap (1.92).
#
# Local frame: metres, z up, the face looks toward Blender +Y (exports to the
# app's -Z, same convention as hazard_sign / telemetry_board), x symmetric
# about 0, origin (0,0,0) on the wall-mount plane at the panel's vertical and
# horizontal centre — drop it at the legacy plane's local position
# (0, 4.485, 4.935) in districts.js:118 and the fascia slot lines up.
#
# Run (from this directory):
#   PYTHONHASHSEED=0 RSB_OUT="$PWD/out" \
#     ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sign_panel.py
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender"))
from rsbkit import (TAU, crash_guard, cyl, empty, export, join, purge, rbox, smooth_angle)

ATLAS = os.path.join(HERE, "atlas", "signs_atlas_2048.png")
MANIFEST = json.load(open(os.path.join(HERE, "atlas", "signs_atlas_manifest.json"), encoding="utf-8"))
ENTRIES = {e["id"]: e for e in MANIFEST["entries"]}
HW = MANIFEST["hardware"]
AW = AH = 2048

PARTS = []
_MAT = None


def sign_material():
    """The one `sign_panel` material: base colour + emissive both from the atlas page."""
    global _MAT
    if _MAT is not None:
        return _MAT
    m = bpy.data.materials.new("sign_panel")
    m.use_nodes = True
    m.use_backface_culling = True          # closed solids; exports doubleSided:false
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    im = bpy.data.images.load(ATLAS, check_existing=True)
    im.colorspace_settings.name = "sRGB"
    tb = nt.nodes.new("ShaderNodeTexImage")
    tb.image = im
    tb.location = (-700, 260)
    te = nt.nodes.new("ShaderNodeTexImage")
    te.image = im
    te.location = (-700, -180)
    nt.links.new(tb.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(te.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0   # runtime scales 0..1.92 (nightCap)
    b.inputs["Roughness"].default_value = 0.44
    b.inputs["Metallic"].default_value = 0.16
    _MAT = m
    return m


def uv_bounds(rect_px):
    x, y, w, h = rect_px
    return x / AW, 1.0 - (y + h) / AH, (x + w) / AW, 1.0 - y / AH


def uvlayer(o):
    me = o.data
    uvl = me.uv_layers.get("UVMap")
    if uvl is None:
        uvl = me.uv_layers.new(name="UVMap")
    return uvl


def uv_fit(o, rect_px, span_m):
    """Aspect-preserving box projection into one atlas swatch.

    Each face projects along its dominant normal; the face's larger extent is
    fitted to `span_m` of the swatch (never stretched), so a 7.8 m rail and a
    20 mm bolt both sample real brushed-metal detail from the same page.
    """
    u0, v0, u1, v1 = uv_bounds(rect_px)
    uvl = uvlayer(o)
    me = o.data
    for poly in me.polygons:
        n = poly.normal
        ax = 0 if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z) else (1 if abs(n.y) >= abs(n.z) else 2)
        pts = []
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                a, b = co.y, co.z
            elif ax == 1:
                a, b = co.x, co.z
            else:
                a, b = co.x, co.y
            pts.append((a, b, li))
        au = sum(p[0] for p in pts) / len(pts)
        av = sum(p[1] for p in pts) / len(pts)
        ext = max(max(abs(p[0] - au) for p in pts) * 2.0, max(abs(p[1] - av) for p in pts) * 2.0, 1e-6)
        k = 1.0 if ext <= span_m else span_m / ext
        for a, b, li in pts:
            fu = 0.5 + (a - au) * k / span_m
            fv = 0.5 + (b - av) * k / span_m
            uvl.data[li].uv = (u0 + fu * (u1 - u0), v0 + fv * (v1 - v0))
    return o


def uv_face(o, rect_px, face_w, face_h, scrap_px):
    """Planar UV on the +Y face (U runs against +X so text reads left-to-right
    from the viewer's side — the same convention hazard_sign measured); every
    other loop is pinned to a clean hardware texel."""
    u0, v0, u1, v1 = uv_bounds(rect_px)
    su0, sv0, su1, sv1 = uv_bounds(scrap_px)
    cu, cv = (su0 + su1) * 0.5, (sv0 + sv1) * 0.5
    uvl = uvlayer(o)
    me = o.data
    for poly in me.polygons:
        front = poly.normal.y > 0.90
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if front:
                uu = 0.5 - co.x / face_w
                vv = 0.5 + co.z / face_h
                uvl.data[li].uv = (u0 + uu * (u1 - u0), v0 + vv * (v1 - v0))
            else:
                uvl.data[li].uv = (cu, cv)
    return o


SWATCH = {
    "metal": ("metal_dark", 2.0),
    "paint": ("paint_warm", 2.0),
    "steel": ("steel_trim", 2.0),
    "hazard": ("hazard", 1.2),
    "gasket": ("gasket", 1.0),
    "back": ("back_plate", 1.2),
}


def dressed(o, kind):
    m = sign_material()
    o.data.materials.clear()
    o.data.materials.append(m)
    if kind == "face":
        return o  # uv_face already applied
    sw, span = SWATCH[kind]
    uv_fit(o, HW[sw]["rect_px"], span)
    PARTS.append(o)
    return o


def box(name, sx, sy, sz, loc, kind, bevel_r=0.0, segs=1, rot=(0, 0, 0)):
    o = rbox(name, sx, sy, sz, loc, None, bevel_r=bevel_r, segs=segs, rot=rot)
    return dressed(o, kind)


def bolt(name, r, d, loc, kind="steel", rot=(math.pi / 2, 0, 0), verts=6):
    o = cyl(name, r, d, loc, None, rot=rot, verts=verts, br=0.0)
    return dressed(o, kind)


def panel_parts(entry, lang, dx=0.0, dy=0.0, dz=0.0, name_prefix=""):
    """One light-box panel. Face size comes from the manifest entry (district
    7.831x1.069 m, storm 1.2x0.6 m); every fitting scales with face_h so the
    two form factors share one design language."""
    face_w, face_h = entry["panel_m"]
    s = face_h / 1.069
    bez = 0.075 * s
    gap = 0.008 * s
    case_t = 0.160 * s
    bez_t = 0.060 * s
    plate_t = 0.012 * s
    clear = 0.010 * s
    outer_w = face_w + 2 * (bez + gap)
    outer_h = face_h + 2 * (bez + gap)
    y_back = 0.050 * s                       # wall plane -> casing back (standoff depth)
    cf = y_back + case_t                     # casing front plane
    pfx = name_prefix

    def P(x, y, z):
        return (dx + x, dy + y, dz + z)

    # ── back: standoffs to the wall + pressed stiffening rails ─────────────────────
    for sx in (-1, 1):
        box(pfx + "standoff", 0.09 * s, y_back, outer_h * 0.62,
            P(sx * outer_w * 0.30, y_back * 0.5, 0), "metal", bevel_r=0.008 * s, segs=1)
        box(pfx + "back_rail", outer_w * 0.62, 0.030 * s, 0.075 * s,
            P(0, y_back - 0.015 * s, sx * outer_h * 0.33), "back", bevel_r=0.008 * s, segs=1)

    # ── casing (folded aluminium box, 160 mm deep on the fascia) ───────────────────
    box(pfx + "casing", outer_w, case_t, outer_h, P(0, y_back + case_t * 0.5, 0),
        "metal", bevel_r=0.018 * s, segs=2)

    # ── gasket bed around the aperture (dark line in the shadow gap) ───────────────
    gy = cf + clear * 0.5
    for sz in (-1, 1):
        box(pfx + "gasket_h", face_w + 0.040 * s, 0.016 * s, 0.014 * s,
            P(0, gy, sz * (face_h * 0.5 + 0.010 * s)), "gasket", bevel_r=0.002 * s, segs=1)
        box(pfx + "gasket_v", 0.014 * s, 0.016 * s, face_h + 0.040 * s,
            P(sz * (face_w * 0.5 + 0.010 * s), gy, 0), "gasket", bevel_r=0.002 * s, segs=1)

    # ── the lit face: one quad-carrier plate, front UV -> atlas strip ──────────────
    plate = rbox(pfx + "face", face_w, plate_t, face_h,
                 P(0, cf + clear + plate_t * 0.5, 0), None, bevel_r=0.0015 * s, segs=1)
    uv_face(plate, entry[lang]["rect_px"], face_w, face_h,
            HW["metal_dark"]["rect_px"])
    m = sign_material()
    plate.data.materials.clear()
    plate.data.materials.append(m)
    PARTS.append(plate)

    # ── raised mitered bezel ───────────────────────────────────────────────────────
    for sz in (-1, 1):
        box(pfx + "bezel_h", outer_w, bez_t, bez,
            P(0, cf + bez_t * 0.5, sz * (outer_h * 0.5 - bez * 0.5)),
            "paint", bevel_r=0.009 * s, segs=2)
    for sx in (-1, 1):
        box(pfx + "bezel_v", bez, bez_t, outer_h - 2 * bez,
            P(sx * (outer_w * 0.5 - bez * 0.5), cf + bez_t * 0.5, 0),
            "paint", bevel_r=0.009 * s, segs=2)

    # ── machined corner caps + hex bolts ───────────────────────────────────────────
    cap = 0.155 * s
    cap_t = bez_t + 0.022 * s
    cap_y = cf + bez_t * 0.5
    cap_front = cap_y + cap_t * 0.5
    cx_cap = outer_w * 0.5 - cap * 0.5 + 0.002 * s
    cz_cap = outer_h * 0.5 - cap * 0.5 + 0.002 * s
    for sx in (-1, 1):
        for sz in (-1, 1):
            box(pfx + "corner_cap", cap, cap_t, cap, P(sx * cx_cap, cap_y, sz * cz_cap),
                "metal", bevel_r=0.012 * s, segs=2)
            bolt(pfx + "corner_bolt", 0.016 * s, 0.016 * s,
                 P(sx * cx_cap, cap_front + 0.006 * s, sz * cz_cap), "steel")
    # two more bolts on each long rail, outboard of centre
    for sx in (-1, 1):
        for sz in (-1, 1):
            bolt(pfx + "rail_bolt", 0.011 * s, 0.012 * s,
                 P(sx * outer_w * 0.30, cf + bez_t + 0.004 * s, sz * (outer_h * 0.5 - bez * 0.5)),
                 "steel")

    # ── visor: hood plate on three tabs, folded hem + end cheeks ───────────────────
    tilt = 0.30
    visor_len = 0.340 * s
    visor_th = 0.020 * s
    hy = cf + 0.012 * s
    hz = outer_h * 0.5 + 0.032 * s
    dyv, dzv = math.cos(tilt), -math.sin(tilt)
    vcy = hy + dyv * visor_len * 0.5
    vcz = hz + dzv * visor_len * 0.5
    box(pfx + "visor", outer_w, visor_len, visor_th, P(0, vcy, vcz),
        "paint", bevel_r=0.007 * s, segs=2, rot=(-tilt, 0, 0))
    box(pfx + "visor_hem", outer_w, 0.030 * s, 0.032 * s,
        P(0, hy + dyv * visor_len + 0.006 * s, hz + dzv * visor_len - 0.014 * s),
        "steel", bevel_r=0.005 * s, segs=1, rot=(-tilt, 0, 0))
    for x in (-outer_w * 0.40, 0.0, outer_w * 0.40):
        box(pfx + "visor_tab", 0.060 * s, 0.090 * s, 0.130 * s,
            P(x, cf - 0.005 * s, outer_h * 0.5 + 0.030 * s),
            "metal", bevel_r=0.006 * s, segs=1, rot=(-0.15, 0, 0))
    for sx in (-1, 1):
        box(pfx + "visor_cheek", 0.020 * s, visor_len * 0.72, 0.055 * s,
            P(sx * (outer_w * 0.5 - 0.010 * s), hy + dyv * visor_len * 0.40,
              hz + dzv * visor_len * 0.40),
            "metal", bevel_r=0.005 * s, segs=1, rot=(-tilt, 0, 0))

    # ── drip lip under the bottom edge ─────────────────────────────────────────────
    a2 = 0.55
    l2 = 0.070 * s
    box(pfx + "drip", outer_w - 0.060 * s, l2, 0.012 * s,
        P(0, cf + 0.020 * s + math.cos(a2) * l2 * 0.5, -outer_h * 0.5 - 0.006 * s - math.sin(a2) * l2 * 0.5),
        "metal", bevel_r=0.004 * s, segs=1, rot=(-a2, 0, 0))

    # ── side end caps + screws + hazard labels on the top deck ─────────────────────
    for sx in (-1, 1):
        box(pfx + "end_cap", 0.022 * s, case_t, outer_h - 0.050 * s,
            P(sx * (outer_w * 0.5 + 0.010 * s), y_back + case_t * 0.5, 0),
            "metal", bevel_r=0.006 * s, segs=2)
        for yy, zz in ((0.25, -0.30), (0.75, 0.30)):
            bolt(pfx + "end_screw", 0.008 * s, 0.010 * s,
                 P(sx * (outer_w * 0.5 + 0.023 * s), y_back + case_t * yy, outer_h * zz),
                 "steel", rot=(0, math.pi * 0.5, 0))
        box(pfx + "hazard_tag", 0.240 * s, 0.090 * s, 0.006 * s,
            P(sx * outer_w * 0.38, y_back + case_t * 0.38, outer_h * 0.5 + 0.003 * s),
            "hazard", bevel_r=0.002 * s, segs=1)

    # ── junction box + gland + conduit stub under the right end ────────────────────
    jx = outer_w * 0.34
    jy = y_back + 0.040 * s
    jz = -outer_h * 0.5 - 0.060 * s
    box(pfx + "jbox", 0.260 * s, 0.085 * s, 0.115 * s, P(jx, jy, jz),
        "metal", bevel_r=0.008 * s, segs=1)
    for sx in (-1, 1):
        bolt(pfx + "jbox_screw", 0.008 * s, 0.010 * s,
             P(jx + sx * 0.085 * s, jy + 0.046 * s, jz + 0.030 * s), "steel")
    box(pfx + "gland", 0.040 * s, 0.040 * s, 0.050 * s,
        P(jx + 0.060 * s, jy, jz - 0.0575 * s - 0.025 * s), "gasket", bevel_r=0.010 * s, segs=1)
    box(pfx + "conduit", 0.024 * s, 0.024 * s, 0.160 * s,
        P(jx + 0.060 * s, jy, jz - 0.0575 * s - 0.050 * s - 0.080 * s), "steel", bevel_r=0.004 * s, segs=1)
    bolt(pfx + "earth_stud", 0.010 * s, 0.016 * s,
         P(-outer_w * 0.36, y_back + 0.040 * s, -outer_h * 0.5 - 0.006 * s), "steel", rot=(0, 0, 0))
    return outer_w, outer_h


def finish(name, fname):
    """Join every part into ONE mesh (one primitive -> one draw), parent to a root empty, export."""
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in PARTS)
    mesh = join(PARTS, name)
    mesh.name = name
    mesh.data.name = name
    # join() keeps the first part's origin; bake the transform so the mesh's local
    # coordinates ARE the authored world coordinates (root empty at true origin).
    bpy.ops.object.select_all(action='DESELECT')
    mesh.select_set(True)
    bpy.context.view_layer.objects.active = mesh
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    root = empty(name + "_root", (0, 0, 0))
    mesh.parent = root
    # bounds in the exported frame
    xs = [v.co.x for v in mesh.data.vertices]
    ys = [v.co.y for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    export(root, fname)
    print("SIGN_BUILT %s parts=%d tris=%d bounds_x=[%.3f,%.3f] y=[%.3f,%.3f] z=[%.3f,%.3f] mats=%d" % (
        fname, len(PARTS), tris, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
        len(mesh.data.materials)))
    return mesh


def build_single(name, entry_id, lang, fname):
    purge()
    PARTS.clear()
    panel_parts(ENTRIES[entry_id], lang)
    return finish(name, fname)


def build_kit(name, fname):
    purge()
    PARTS.clear()
    # 6 district fascia panels stacked on a gantry: 8.0 m wide x 1.235 m each
    face_w, face_h = ENTRIES["district_cargo"]["panel_m"]
    s = face_h / 1.069
    bez = 0.075 * s
    gap = 0.008 * s
    outer_w = face_w + 2 * (bez + gap)          # 7.997
    outer_h = face_h + 2 * (bez + gap)          # 1.235
    row_gap = 0.160
    z0 = 2.08
    order = ["district_cargo", "district_ice", "district_farm",
             "district_hab", "district_arcade", "district_atrium"]
    panel_y0 = 0.130
    row_tops = []
    for i, eid in enumerate(order):
        cz = z0 + outer_h * 0.5 + i * (outer_h + row_gap)
        panel_parts(ENTRIES[eid], "zh", dx=0.0, dy=panel_y0, dz=cz, name_prefix="d%d_" % i)
        row_tops.append((cz - outer_h * 0.5, cz + outer_h * 0.5))

    # gantry: posts, cross rails at every row boundary, footings
    post_x = outer_w * 0.5 + 0.140
    post_h = row_tops[-1][1] + 0.310
    for sx in (-1, 1):
        box("post", 0.140, 0.140, post_h, (sx * post_x, 0.0, post_h * 0.5), "metal", bevel_r=0.015, segs=2)
        box("footing", 0.560, 0.560, 0.160, (sx * post_x, 0.0, 0.080), "metal", bevel_r=0.020, segs=2)
        box("foot_plate", 0.420, 0.420, 0.030, (sx * post_x, 0.0, 0.175), "steel", bevel_r=0.008, segs=1)
        for bx in (-1, 1):
            for by in (-1, 1):
                bolt("anchor", 0.022, 0.020, (sx * post_x + bx * 0.155, by * 0.155, 0.200), "steel", rot=(0, 0, 0), verts=8)
    boundaries = [r[0] - row_gap * 0.5 for r in row_tops] + [row_tops[-1][1] + row_gap * 0.5]
    boundaries[0] = z0 - row_gap * 0.5
    boundaries[-1] = row_tops[-1][1] + 0.120
    for bz in boundaries:
        box("cross_rail", 2 * post_x - 0.140, 0.060, 0.100, (0.0, 0.100, bz), "metal", bevel_r=0.010, segs=1)

    # 3 storm boards on posts in front of the stack
    for k, eid in enumerate(("storm_l1", "storm_l2", "storm_l3")):
        sx = (k - 1) * 1.70
        box("storm_post", 0.080, 0.080, 1.780, (sx, 1.300, 0.890), "metal", bevel_r=0.010, segs=2)
        box("storm_foot", 0.300, 0.300, 0.120, (sx, 1.300, 0.060), "metal", bevel_r=0.014, segs=2)
        panel_parts(ENTRIES[eid], "zh", dx=sx, dy=1.340, dz=1.280, name_prefix="s%d_" % k)
    return finish(name, fname)


if __name__ == "__main__":
    crash_guard("SIGN_PANEL")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    # 1) the reusable fascia prefab, default language zh
    build_single("sign_panel", "district_cargo", "zh", "sign_panel.glb")
    # 2) identical geometry, face UV moved to the English strip (0 reload proof)
    build_single("sign_panel_en", "district_cargo", "en", "sign_panel_en.glb")
    # 3) the storm-warning board prefab (level 3, zh)
    build_single("storm_panel", "storm_l3", "zh", "storm_panel.glb")
    # 4) all 9 signs + gantry, ONE mesh / ONE material / 1 draw
    build_kit("signs_kit", "signs_kit.glb")
    print("SIGN_PANEL_DONE")
