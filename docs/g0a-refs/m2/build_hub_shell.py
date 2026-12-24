#!/usr/bin/env python3
"""build_hub_shell.py — A1 室内 hub shell v1: the atrium 广场圆厅 relay control room.

What this builds: one enterable 18 m x 12 m x 4.2 m interior (the GDD 3.7 #6 atrium hub,
theme #ffb63a) assembled from exactly 12 prefab modules, each exported on its own
(out/hub_<module>.glb, origin at its own anchor) and then placed, joined per material and
exported again as the combined scene (out/hub_shell_v1.glb) whose 8 materials = 8 draws.

Local frame (repo convention, same as build_crate.py): metres, z up, +Y is the module's
front (for the shell modules +Y is the street / entrance side), which the glTF exporter
turns into the app's -Z.  Room origin is the centre of the finished floor at z = 0;
interior extents x in [-9, 9], y in [-6, 6], ceiling underside z = 4.2, wall thickness .30.

Run (cwd = this directory):
  python3 forge_hub_tex.py
  RSB_OUT=$PWD/out PYTHONHASHSEED=0 \
    <repo>/.scratch/blender/squashfs-root/AppRun --background --python build_hub_shell.py
"""
import os, sys, math, json, bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender"))
import rsbkit as K  # noqa: E402
from rsbkit import (mat, mat_pbr, img, uv_cube, rbox as k_rbox, ball as k_ball,
                    cyl as k_cyl, cone as k_cone, torus as k_torus, empty, purge, export,
                    join, apply_scale, act, compact_materials, limb, crash_guard, set_in)

OUTDIR = os.path.join(HERE, "out")
TEXDIR = os.path.join(OUTDIR, "tex")
TEX = json.load(open(os.path.join(TEXDIR, "manifest_hub.json")))
ATLAS = TEX["atlas"]
bpy.ops.wm.read_factory_settings(use_empty=True)

# ────────────────────────────── materials: exactly 8 ──────────────────────────────
# 3 tiled PBR fields (9 images) + 1 emissive screen atlas (1 image) + 4 flat materials.
MATS = {}
for _k, _metal in (("hub_wall", 0.0), ("hub_deck", 0.18), ("hub_steel", 0.55)):
    _d = TEX["fields"][_k]
    MATS[_k] = {"m": mat_pbr(_k, _d["maps"], rough=1.0, metal=_metal), "tile": _d["v_m"]}


def _flat(key, color, rough, metal=0.0, emis=None, estr=0.0):
    MATS[key] = {"m": mat(key, color, rough=rough, metal=metal, emis=emis, estr=estr),
                 "tile": None}


_flat("hub_rubber", (0.030, 0.029, 0.028), 0.86)
_flat("hub_amber", (1.0, 0.47, 0.045), 0.42, 0.12)          # #ffb63a in linear
_flat("hub_warm", (1.0, 0.78, 0.50), 0.32, 0.0, emis=(1.0, 0.70, 0.36), estr=2.8)
_flat("hub_leaf", (0.115, 0.27, 0.075), 0.58)

_m = bpy.data.materials.new("hub_screen"); _m.use_nodes = True
_nt = _m.node_tree; _b = _nt.nodes.get("Principled BSDF")
_tn = _nt.nodes.new("ShaderNodeTexImage"); _tn.image = img(ATLAS["image"])
_nt.links.new(_tn.outputs["Color"], _b.inputs["Base Color"])
_nt.links.new(_tn.outputs["Color"], _b.inputs["Emission Color"])
_b.inputs["Emission Strength"].default_value = 2.4
set_in(_b, "Roughness", 0.22)
MATS["hub_screen"] = {"m": _m, "tile": None}

MATERIAL_ORDER = ["hub_wall", "hub_deck", "hub_steel", "hub_amber", "hub_rubber",
                  "hub_warm", "hub_leaf", "hub_screen"]

CUR = []


def emit(o, key, uv=None):
    ent = MATS[key]
    o.data.materials.clear()
    o.data.materials.append(ent["m"])
    if uv is None:
        uv = ent["tile"] is not None
    if uv and ent["tile"]:
        uv_cube(o, ent["tile"])
    CUR.append(o)
    return o


# ────────────────────────────── primitive helpers ──────────────────────────────
def ub(name, sx, sy, sz, loc, key, rot=(0, 0, 0)):
    """Plain 12-tri box (no bevel) — panels, wall runs, strips."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = act(bpy.context.object); o.name = name
    o.scale = (sx, sy, sz); apply_scale(o)
    for l in list(o.data.uv_layers):
        o.data.uv_layers.remove(l)
    return emit(o, key)


def bx(name, sx, sy, sz, loc, key, bevel=0.02, segs=1, rot=(0, 0, 0)):
    """Beveled box (44 tris at segs=1) — every edge a highlight can catch."""
    o = k_rbox(name, sx, sy, sz, loc, None, bevel_r=bevel, segs=segs, rot=rot)
    return emit(o, key)


def cy(name, r, d, loc, key, rot=(0, 0, 0), verts=12, br=0.0):
    o = k_cyl(name, r, d, loc, None, rot=rot, verts=verts, br=br, bsegs=1)
    return emit(o, key)


def cn(name, r1, r2, d, loc, key, rot=(0, 0, 0), verts=16, br=0.0):
    o = k_cone(name, r1, r2, d, loc, None, rot=rot, verts=verts, br=br)
    return emit(o, key)


def sp(name, r, loc, key, segs=12, scale=None):
    o = k_ball(name, r, loc, None, segs=segs, scale=scale)
    return emit(o, key)


def rod(name, p0, p1, r, key, verts=8):
    """A round rod between two points (tie rods, cables, hangers)."""
    a = Vector(p0); b = Vector(p1); d = b - a
    o = k_cyl(name, r, d.length, tuple((a + b) / 2), None, rot=(0, 0, 0), verts=verts, br=0.0)
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return emit(o, key)


def uv_atlas(o, rect, w, h):
    """Planar map onto an atlas sub-rect.  u runs with +X for a -Y-facing viewer and
    against +X for a +Y-facing one (the handedness build_hazard_sign's uv_face documents)."""
    if not o.data.uv_layers:
        nl = o.data.uv_layers.new(name="UVMap"); o.data.uv_layers.active = nl
    elif o.data.uv_layers.active is None:
        o.data.uv_layers.active = o.data.uv_layers[0]
    uvl = o.data.uv_layers.active
    me = o.data
    u0, v0, u1, v1 = rect
    for p in me.polygons:
        sgn = -1.0 if p.normal.y > 0 else 1.0
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u = 0.5 + sgn * co.x / w
            v = 0.5 + co.z / h
            uvl.data[li].uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
    return o


def screenf(name, w, h, thick, loc, region, rot=(0, 0, 0)):
    """One emissive display face: a box w x thick x h mapped 1:1 onto an atlas rect."""
    o = ub(name, w, thick, h, loc, "hub_screen", rot=rot)
    uv_atlas(o, ATLAS[region], w, h)
    return o


# ══════════════════════════════ M01  hub_floor ══════════════════════════════
def build_floor():
    ub("deck", 18.0, 12.0, 0.14, (0, 0, -0.07), "hub_deck")
    for sx, sy, x, y in ((18.0, 0.22, 0, -5.89), (18.0, 0.22, 0, 5.89),
                         (0.22, 11.56, -8.89, 0), (0.22, 11.56, 8.89, 0)):
        ub("margin", sx, sy, 0.012, (x, y, 0.006), "hub_steel")
    # amber guide inlay: door -> console, with a console-end cross bar
    ub("inlay_ns", 0.10, 8.70, 0.010, (0.0, 0.60, 0.005), "hub_amber")
    ub("inlay_ew", 2.80, 0.10, 0.010, (0.0, -3.68, 0.005), "hub_amber")
    for x in (-1.40, 1.40):
        ub("inlay_tick", 0.10, 0.55, 0.010, (x, -3.68, 0.005), "hub_amber")
    # door mat
    ub("dmat", 3.00, 0.90, 0.020, (0.0, 5.42, 0.011), "hub_rubber")
    for x in (-1.58, 1.58):
        ub("dmat_edge", 0.08, 0.98, 0.028, (x, 5.42, 0.014), "hub_steel")
    # floor drain at (-6.2, -2.2)
    for sx, sy, x, y in ((0.70, 0.08, -6.2, -2.55), (0.70, 0.08, -6.2, -1.85),
                         (0.08, 0.62, -6.51, -2.2), (0.08, 0.62, -5.89, -2.2)):
        ub("drain_f", sx, sy, 0.016, (x, y, 0.008), "hub_steel")
    for i in range(6):
        ub("drain_s", 0.56, 0.035, 0.022, (-6.2, -2.46 + i * 0.104, 0.011), "hub_rubber")
    # service access hatch at (5.6, -3.0)
    for sx, sy, x, y in ((1.30, 0.08, 5.6, -2.51), (1.30, 0.08, 5.6, -3.49),
                         (0.08, 0.90, 4.99, -3.0), (0.08, 0.90, 6.21, -3.0)):
        ub("hatch_f", sx, sy, 0.016, (x, y, 0.008), "hub_steel")
    bx("hatch_p", 1.06, 0.86, 0.018, (5.6, -3.0, 0.013), "hub_steel", bevel=0.008)
    for x in (5.25, 5.95):
        ub("hatch_h", 0.14, 0.03, 0.014, (x, -3.0, 0.028), "hub_amber")
    # 4 bolted deck plates flanking the console
    for x, y in ((-3.1, -4.6), (3.1, -4.6), (-3.1, -2.9), (3.1, -2.9)):
        bx("plate", 1.45, 1.0, 0.014, (x, y, 0.007), "hub_steel", bevel=0.010)
    # cable grommets under the console front
    for x in (-1.25, 1.25):
        cy("grommet", 0.09, 0.02, (x, -3.78, 0.012), "hub_steel", verts=12)
    for x in (-2.4, -1.2, 1.2, 2.4):
        cy("deck_bolt", 0.035, 0.016, (x, -2.62, 0.012), "hub_steel", verts=6)
    for y in (-5.35, 5.35):
        ub("joint", 17.4, 0.025, 0.006, (0, y, 0.003), "hub_rubber")


# ══════════════════════════════ M02  hub_walls ══════════════════════════════
def build_walls():
    H, T = 4.2, 0.30
    ub("wall_back", 18.6, T, H, (0, -6.0 - T / 2, H / 2), "hub_wall")
    ub("wall_l", T, 12.0, H, (-9.0 - T / 2, 0, H / 2), "hub_wall")
    ub("wall_r", T, 12.0, H, (9.0 + T / 2, 0, H / 2), "hub_wall")
    fy = 6.0 + T / 2
    front = [("fw_pier_l", 0.50, H, -9.05, H / 2), ("fw_sill", 6.20, 1.55, -5.70, 0.775),
             ("fw_head", 6.20, 1.15, -5.70, 3.625), ("fw_p1", 1.00, H, -2.10, H / 2),
             ("fw_ph", 3.20, 1.50, 0.00, 3.45), ("fw_p2", 1.00, H, 2.10, H / 2),
             ("fw_r", 6.70, H, 5.95, H / 2)]
    for nm, w, h, x, z in front:
        ub(nm, w, T, h, (x, fy, z), "hub_wall")
    # interior corner posts
    for x in (-8.82, 8.82):
        for y in (-5.82, 5.82):
            bx("post", 0.36, 0.36, H, (x, y, H / 2), "hub_steel", bevel=0.03)
    # pilasters: 5 on the back wall, 2 + 2 on the side walls
    for x in (-6.0, -3.0, 0.0, 3.0, 6.0):
        bx("pil_b", 0.34, 0.16, H, (x, -5.92, H / 2), "hub_steel", bevel=0.025)
    for y in (-3.4, 3.4):
        bx("pil_l", 0.16, 0.34, H, (-8.92, y, H / 2), "hub_steel", bevel=0.025)
        bx("pil_r", 0.16, 0.34, H, (8.92, y, H / 2), "hub_steel", bevel=0.025)
    # dark steel wainscot, 0.03 proud, z 0.10..1.32, + amber-free cap rail at 1.36
    runs = [(18.0, 0.03, 0.0, -5.985), (0.03, 12.0, -8.985, 0.0), (0.03, 12.0, 8.985, 0.0),
            (7.4, 0.03, -5.30, 5.985), (7.4, 0.03, 5.30, 5.985)]
    for sx, sy, x, y in runs:
        ub("wains", sx, sy, 1.22, (x, y, 0.71), "hub_steel")
        ub("wains_cap", sx + 0.02, sy + 0.02, 0.06, (x, y, 1.35), "hub_amber")
    # cable trunking at z 1.62 on back + both sides, with junction boxes
    ub("trunk_b", 17.0, 0.07, 0.09, (0.0, -5.965, 1.64), "hub_steel")
    ub("trunk_l", 0.07, 11.2, 0.09, (-8.965, 0.0, 1.64), "hub_steel")
    ub("trunk_r", 0.07, 11.2, 0.09, (8.965, 0.0, 1.64), "hub_steel")
    for x in (-4.5, 0.0, 4.5):
        bx("jbox", 0.26, 0.09, 0.18, (x, -5.95, 1.64), "hub_steel", bevel=0.012)
    # two louvered wall vents high on the back wall
    for x in (-7.3, 7.3):
        ub("vent_f", 0.74, 0.06, 0.52, (x, -5.96, 3.42), "hub_steel")
        for i in range(5):
            ub("vent_s", 0.64, 0.03, 0.055, (x, -5.925, 3.24 + i * 0.09), "hub_steel",
               rot=(0.45, 0, 0))
    # conduit drop + junction by the console, and a wall extinguisher by the right corner
    rod("conduit", (3.3, -5.94, 4.15), (3.3, -5.94, 1.75), 0.022, "hub_steel", verts=8)
    bx("conduit_box", 0.22, 0.10, 0.22, (3.3, -5.95, 1.75), "hub_steel", bevel=0.012)
    cy("ext_body", 0.085, 0.46, (8.15, -5.88, 1.02), "hub_amber", verts=12)
    cy("ext_cap", 0.042, 0.08, (8.15, -5.88, 1.29), "hub_steel", verts=10)
    ub("ext_br", 0.20, 0.05, 0.10, (8.15, -5.96, 1.10), "hub_steel")
    # acoustic slat banks on the right wall (12 vertical slats)
    for y0 in (0.4, 2.0):
        for i in range(5):
            ub("slat", 0.05, 0.075, 1.50, (8.975, y0 + i * 0.16, 2.55), "hub_steel")
        ub("slat_rail", 0.06, 0.70, 0.05, (8.965, y0 + 0.32, 1.80), "hub_steel")
        ub("slat_rail2", 0.06, 0.70, 0.05, (8.965, y0 + 0.32, 3.30), "hub_steel")
    # intercom plates on the two front piers, side-wall conduits, back kick strip
    for x in (-2.25, 2.25):
        bx("intercom", 0.26, 0.08, 0.22, (x, 5.93, 1.72), "hub_steel", bevel=0.012)
        ub("intercom_led", 0.14, 0.012, 0.03, (x, 5.885, 1.78), "hub_warm")
    for sx in (-1, 1):
        rod("scond", (sx * 8.94, -2.0, 4.10), (sx * 8.94, -2.0, 1.72), 0.020, "hub_steel", verts=6)
        bx("scond_box", 0.10, 0.22, 0.22, (sx * 8.93, -2.0, 1.72), "hub_steel", bevel=0.010)
    ub("kick", 18.0, 0.05, 0.10, (0.0, -5.965, 0.05), "hub_steel")


# ══════════════════════════════ M03  hub_ceiling ══════════════════════════════
def build_ceiling():
    ub("slab", 18.6, 12.6, 0.22, (0, 0, 0.11), "hub_wall")
    for y in (-3.0, 0.0, 3.0):
        bx("beam_x", 17.4, 0.26, 0.28, (0, y, -0.14), "hub_steel", bevel=0.03)
    for x in (-4.5, 4.5):
        bx("beam_y", 0.22, 11.4, 0.18, (x, 0, -0.09), "hub_steel", bevel=0.025)
    ub("cove_b", 18.0, 0.34, 0.20, (0, -5.80, -0.10), "hub_wall")
    ub("cove_f", 18.0, 0.34, 0.20, (0, 5.80, -0.10), "hub_wall")
    ub("cove_l", 0.34, 11.30, 0.20, (-8.80, 0, -0.10), "hub_wall")
    ub("cove_r", 0.34, 11.30, 0.20, (8.80, 0, -0.10), "hub_wall")
    # access hatch
    for sx, sy, x, y in ((1.06, 0.07, 5.6, -4.50), (1.06, 0.07, 5.6, -3.50),
                         (0.07, 0.94, 5.10, -4.0), (0.07, 0.94, 6.10, -4.0)):
        ub("ch_f", sx, sy, 0.045, (x, y, -0.022), "hub_steel")
    ub("ch_p", 0.92, 0.92, 0.03, (5.6, -4.0, -0.022), "hub_steel")
    # recessed downlights (4) — these are real emitters in the interior preview
    for x in (-6.5, 6.5):
        for y in (-4.4, 4.4):
            cy("dl_ring", 0.115, 0.045, (x, y, -0.022), "hub_steel", verts=12)
            cy("dl_lens", 0.085, 0.025, (x, y, -0.046), "hub_warm", verts=12)
    # sprinkler heads + smoke detectors
    for x, y in ((-6.0, -1.5), (0.0, 1.6), (6.0, -1.5)):
        cy("sprink", 0.030, 0.075, (x, y, -0.038), "hub_steel", verts=6)
    for x, y in ((-2.0, 4.6), (2.0, 4.6)):
        cy("smoke", 0.095, 0.045, (x, y, -0.022), "hub_rubber", verts=12)
    for x in (-6.5, 6.5):
        for y in (-1.4, 1.4):
            cy("dl_ring2", 0.115, 0.045, (x, y, -0.022), "hub_steel", verts=12)
            cy("dl_lens2", 0.085, 0.025, (x, y, -0.046), "hub_warm", verts=12)
    # emissive cove strips tucked just inside the cornice
    ub("cove_led_b", 17.0, 0.05, 0.02, (0, -5.60, -0.205), "hub_warm")
    ub("cove_led_f", 17.0, 0.05, 0.02, (0, 5.60, -0.205), "hub_warm")
    ub("cove_led_l", 0.05, 10.6, 0.02, (-8.60, 0, -0.205), "hub_warm")
    ub("cove_led_r", 0.05, 10.6, 0.02, (8.60, 0, -0.205), "hub_warm")


# ══════════════════════════════ M04  hub_portal ══════════════════════════════
def build_portal():
    # jambs and head beam fill the 3.2 x 2.70 wall opening (local y 0 = wall mid-plane)
    for x in (-1.51, 1.51):
        bx("jamb", 0.18, 0.36, 2.70, (x, 0, 1.35), "hub_steel", bevel=0.02)
    bx("head", 3.40, 0.36, 0.24, (0, 0, 2.82), "hub_steel", bevel=0.025)
    bx("threshold", 3.30, 0.52, 0.03, (0, 0.02, 0.015), "hub_steel", bevel=0.01)
    for y in (-0.20, 0.24):
        ub("th_haz", 3.30, 0.05, 0.012, (0, y, 0.032), "hub_amber")
    # exterior sliding track + hanger brackets + end stops
    bx("track", 4.90, 0.10, 0.12, (0, 0.335, 2.88), "hub_steel", bevel=0.015)
    for x in (-2.25, -0.95, 0.95, 2.25):
        ub("track_br", 0.07, 0.08, 0.20, (x, 0.19, 2.88), "hub_steel")
    for x in (-2.47, 2.47):
        ub("stop", 0.06, 0.12, 0.16, (x, 0.335, 2.88), "hub_amber")
    # two sliding leaves parked OPEN against the front wall (1.6 m clear passage)
    for s in (-1, 1):
        cx = s * 1.60
        ub("leaf_pan", 1.16, 0.03, 2.40, (cx, 0.300, 1.36), "hub_wall")
        for sx in (-0.60, 0.60):
            bx("leaf_stile", 0.09, 0.075, 2.60, (cx + sx, 0.300, 1.36), "hub_steel",
               bevel=0.012)
        for z in (0.11, 1.36, 2.61):
            ub("leaf_rail", 1.30, 0.075, 0.10, (cx, 0.300, z), "hub_steel")
        ub("leaf_diag", 1.50, 0.03, 0.055, (cx, 0.345, 1.36), "hub_steel",
           rot=(0, 0.62 * s, 0))
        for sx in (-0.45, 0.45):
            ub("strap", 0.08, 0.035, 0.34, (cx + sx, 0.355, 2.68), "hub_steel")
        cy("pull", 0.018, 0.30, (cx - s * 0.47, 0.372, 1.30), "hub_amber", verts=8)
    # header sign box above the door + emissive face + amber frame
    bx("sign_box", 3.40, 0.16, 0.66, (0, 0.27, 3.56), "hub_steel", bevel=0.02)
    screenf("sign_face", 3.24, 0.617, 0.02, (0, 0.360, 3.56), "sign_header")
    for z in (3.215, 3.905):
        ub("sign_fr_h", 3.44, 0.06, 0.06, (0, 0.368, z), "hub_amber")
    for x in (-1.72, 1.72):
        ub("sign_fr_v", 0.06, 0.06, 0.75, (x, 0.368, 3.56), "hub_amber")
    for x in (-1.2, 1.2):
        ub("sign_br", 0.09, 0.10, 0.10, (x, 0.21, 3.88), "hub_steel")
    # cantilevered canopy over the door
    bx("canopy", 4.60, 1.55, 0.06, (0, 0.98, 3.10), "hub_steel", bevel=0.02, rot=(-0.10, 0, 0))
    bx("canopy_edge", 4.60, 0.07, 0.15, (0, 1.735, 3.02), "hub_amber", bevel=0.015)
    for x in (-2.05, 2.05):
        rod("tie", (x, 0.18, 3.85), (x, 1.66, 3.075), 0.018, "hub_steel", verts=8)
        ub("tie_br", 0.10, 0.08, 0.14, (x, 0.19, 3.86), "hub_steel")
    # bollard lights flanking the entrance
    for x in (-2.05, 2.05):
        cy("bol_base", 0.17, 0.05, (x, 1.05, 0.025), "hub_steel", verts=12)
        cy("bol_post", 0.075, 0.88, (x, 1.05, 0.49), "hub_steel", verts=12, br=0.012)
        cy("bol_glow", 0.082, 0.12, (x, 1.05, 0.94), "hub_warm", verts=12)
        cy("bol_cap", 0.090, 0.05, (x, 1.05, 1.025), "hub_steel", verts=12)
    # free-standing entry pedestal (keypad) right of the threshold
    bx("ped_post", 0.14, 0.14, 0.95, (2.55, 0.55, 0.475), "hub_steel", bevel=0.015)
    bx("ped_head", 0.26, 0.10, 0.32, (2.55, 0.55, 1.10), "hub_steel", bevel=0.015, rot=(-0.18, 0, 0))
    screenf("ped_face", 0.20, 0.13, 0.012, (2.55, 0.607, 1.115), "screen_side", rot=(-0.18, 0, 0))
    # under-canopy downlight cans + door guide rollers
    for x in (-1.1, 1.1):
        cy("can_light", 0.070, 0.05, (x, 0.95, 3.035), "hub_steel", verts=12)
        cy("can_lens", 0.055, 0.02, (x, 0.95, 3.005), "hub_warm", verts=12)
    for x in (-0.93, 0.93):
        ub("guide_roll", 0.06, 0.05, 0.10, (x, 0.30, 0.10), "hub_steel")


# ══════════════════════════════ M05  hub_window ══════════════════════════════
def build_window():
    # bay fills the 6.2 x 1.50 front-wall opening (z 1.55..3.05), local y 0 = wall mid-plane
    bx("sill", 6.24, 0.35, 0.07, (0, -0.125, 1.515), "hub_steel", bevel=0.015)
    bx("head", 6.24, 0.36, 0.09, (0, 0.0, 3.095), "hub_steel", bevel=0.015)
    for x in (-3.07, -1.03, 1.03, 3.07):
        bx("post", 0.10, 0.30, 1.50, (x, 0.0, 2.30), "hub_steel", bevel=0.015)
    for x in (-2.05, 0.0, 2.05):
        ub("pane", 1.94, 0.04, 1.42, (x, 0.04, 2.30), "hub_warm")
    for z in (2.02, 2.58):
        for x in (-2.05, 0.0, 2.05):
            ub("hbar", 1.94, 0.06, 0.045, (x, 0.01, z), "hub_steel")
    for x in (-2.05, 0.0, 2.05):
        ub("vbar", 0.045, 0.06, 1.42, (x, 0.01, 2.30), "hub_steel")
        ub("latch", 0.12, 0.05, 0.035, (x + 0.55, -0.03, 1.62), "hub_steel")
    # exterior roller-shutter cassette over the head + eyebrow awning
    bx("cassette", 6.24, 0.20, 0.16, (0, 0.25, 3.20), "hub_steel", bevel=0.015)
    for x in (-2.8, 0.0, 2.8):
        ub("cass_br", 0.10, 0.16, 0.08, (x, 0.19, 3.20), "hub_steel")
    bx("eyebrow", 6.30, 0.52, 0.05, (0, 0.43, 3.42), "hub_steel", bevel=0.015, rot=(-0.12, 0, 0))
    bx("eyebrow_f", 6.30, 0.06, 0.10, (0, 0.68, 3.385), "hub_amber", bevel=0.012)
    # interior blind cassette + shelf brackets + under-sill light strips
    bx("blind", 6.20, 0.13, 0.13, (0, -0.215, 3.10), "hub_steel", bevel=0.015)
    for x in (-2.6, -0.9, 0.9, 2.6):
        ub("sill_br", 0.05, 0.24, 0.13, (x, -0.15, 1.44), "hub_steel")
        ub("ulight", 0.55, 0.055, 0.028, (x, -0.075, 1.405), "hub_warm")
    # two exterior spot lights on the eyebrow
    for x in (-2.1, 2.1):
        ub("spot_br", 0.08, 0.10, 0.12, (x, 0.33, 3.40), "hub_steel")
        cy("spot_body", 0.062, 0.16, (x, 0.45, 3.34), "hub_steel", rot=(1.9, 0, 0), verts=10)
        cy("spot_lens", 0.050, 0.02, (x, 0.512, 3.30), "hub_warm", rot=(1.9, 0, 0), verts=10)
    # part-lowered venetian drop blinds, mullion caps, exterior sill flashing, sill cans
    for x in (-2.05, 0.0, 2.05):
        ub("blind_v", 1.86, 0.025, 0.34, (x, -0.075, 2.86), "hub_wall")
        ub("blind_rail", 1.88, 0.05, 0.035, (x, -0.075, 2.68), "hub_steel")
        bx("sill_can", 0.26, 0.16, 0.12, (x + 0.5, -0.16, 1.61), "hub_amber", bevel=0.02)
    for x in (-3.07, -1.03, 1.03, 3.07):
        ub("mcap", 0.14, 0.32, 0.05, (x, 0.0, 3.045), "hub_steel")
    ub("sill_flash", 6.24, 0.14, 0.04, (0, 0.20, 1.48), "hub_steel")


# ══════════════════════════════ M06  hub_wayfind ══════════════════════════════
def build_wayfind():
    # exterior backlit lightbox (local y 0 = wall mid-plane, exterior face +0.15)
    bx("box", 3.62, 0.11, 0.86, (0, 0.215, 2.15), "hub_steel", bevel=0.02)
    screenf("face", 3.44, 0.655, 0.02, (0, 0.280, 2.15), "sign_header")
    for z in (1.80, 2.50):
        ub("fr_h", 3.68, 0.06, 0.07, (0, 0.288, z), "hub_amber")
    for x in (-1.82, 1.82):
        ub("fr_v", 0.07, 0.06, 0.86, (x, 0.288, 2.15), "hub_amber")
    for x in (-1.35, 1.35):
        ub("arm", 0.10, 0.10, 0.08, (x, 0.185, 2.62), "hub_steel")
        rod("stay", (x, 0.17, 2.86), (x, 0.25, 2.60), 0.014, "hub_steel", verts=6)
        cy("bolt", 0.028, 0.03, (x, 0.245, 1.74), "hub_steel", rot=(1.5708, 0, 0), verts=8)
    # two LED wash bars above the lightbox
    for x in (-1.1, 1.1):
        ub("wash_h", 0.60, 0.09, 0.06, (x, 0.21, 2.70), "hub_steel")
        ub("wash_l", 0.54, 0.04, 0.02, (x, 0.24, 2.665), "hub_warm")
    # interior: status board (frame + atlas face) facing the room (-Y)
    bx("ibox", 2.24, 0.09, 0.86, (0, -0.205, 2.26), "hub_steel", bevel=0.02)
    screenf("iface", 2.06, 0.72, 0.02, (0, -0.262, 2.26), "screen_status")
    for z in (1.80, 2.72):
        ub("ifr_h", 2.30, 0.05, 0.06, (0, -0.268, z), "hub_amber")
    for x in (-1.12, 1.12):
        ub("ifr_v", 0.06, 0.05, 0.86, (x, -0.268, 2.26), "hub_amber")
    # hanging double-sided blade sign inside, near the door
    uv_atlas(ub("blade", 0.95, 0.045, 0.30, (0, -0.62, 3.42), "hub_screen"),
             ATLAS["blade"], 0.95, 0.30)
    ub("blade_br", 0.34, 0.07, 0.04, (0, -0.62, 3.595), "hub_steel")
    for x in (-0.36, 0.36):
        rod("blade_rod", (x, -0.62, 4.20), (x, -0.62, 3.59), 0.010, "hub_steel", verts=6)
    # interior wayfinding plaques (2) with amber arrow inlays
    for x in (-1.35, 1.35):
        ub("plq", 0.86, 0.035, 0.22, (x, -0.172, 1.32), "hub_steel")
        ub("plq_ar", 0.30, 0.012, 0.06, (x + (0.12 if x < 0 else -0.12), -0.192, 1.32),
           "hub_amber")
    # interior notice board (deck-textured cork board in a steel frame)
    ub("nb", 1.10, 0.035, 0.78, (0, -0.172, 1.06), "hub_deck")
    for z in (0.65, 1.47):
        ub("nb_fh", 1.18, 0.05, 0.05, (0, -0.182, z), "hub_steel")
    for x in (-0.565, 0.565):
        ub("nb_fv", 0.05, 0.05, 0.87, (x, -0.182, 1.06), "hub_steel")
    # floor-standing directory totem just inside the door (right of the amber guide line)
    bx("totem_base", 0.52, 0.38, 0.06, (1.55, -0.72, 0.03), "hub_steel", bevel=0.015)
    bx("totem_post", 0.14, 0.09, 1.02, (1.55, -0.72, 0.57), "hub_steel", bevel=0.015)
    bx("totem_head", 0.50, 0.08, 0.40, (1.55, -0.72, 1.22), "hub_steel", bevel=0.02,
       rot=(-0.30, 0, 0))
    screenf("totem_face", 0.42, 0.28, 0.012, (1.55, -0.686, 1.236), "screen_side",
            rot=(-0.30, 0, 0))
    for x in (-0.19, 0.19):
        cy("totem_bolt", 0.028, 0.02, (1.55 + x, -0.72, 0.068), "hub_amber", verts=8)
    for x in (-2.55, 2.55):
        ub("plq2", 0.60, 0.035, 0.20, (x, -0.172, 1.32), "hub_steel")
        ub("plq2_ar", 0.22, 0.012, 0.05, (x, -0.192, 1.32), "hub_amber")
    for x in (-1.65, 1.65):
        for z in (1.80, 2.50):
            cy("abolt", 0.026, 0.02, (x, 0.288, z), "hub_amber", rot=(1.5708, 0, 0), verts=6)


# ══════════════════════════════ M07  hub_console ══════════════════════════════
def build_console():
    # footprint centre at local origin, screens face +Y
    ub("plinth", 3.50, 0.56, 0.09, (0, -0.32, 0.045), "hub_steel")
    bx("body", 3.50, 0.62, 0.66, (0, -0.30, 0.42), "hub_steel", bevel=0.025)
    bx("top", 3.64, 0.82, 0.06, (0, -0.26, 0.79), "hub_steel", bevel=0.02)
    ub("raceway", 3.50, 0.08, 0.10, (0, 0.07, 0.70), "hub_steel")
    ub("tray", 2.80, 0.12, 0.06, (0, -0.44, 0.20), "hub_steel")
    ub("modesty", 3.30, 0.03, 0.50, (0, -0.02, 0.42), "hub_steel")
    for x in (-1.72, 1.72):
        ub("side_pan", 0.04, 0.60, 0.60, (x, -0.30, 0.42), "hub_steel")

    def monitor(tag, w, h, region, loc, tilt, yaw=0.0, arm_z=1.0):
        nx = -math.sin(yaw) * math.cos(tilt)
        ny = math.cos(yaw) * math.cos(tilt)
        nz = math.sin(tilt)
        bx("bez_" + tag, w + 0.10, 0.075, h + 0.09, loc, "hub_steel", bevel=0.018,
           rot=(tilt, 0, yaw))
        screenf("scr_" + tag, w, h, 0.02,
                (loc[0] + nx * 0.048, loc[1] + ny * 0.048, loc[2] + nz * 0.048),
                region, rot=(tilt, 0, yaw))
        rod("arm_" + tag, (loc[0], loc[1] - 0.06, arm_z), (loc[0], loc[1] - 0.02, loc[2] - 0.08),
            0.026, "hub_steel", verts=8)
        ub("clamp_" + tag, 0.14, 0.10, 0.08, (loc[0], loc[1] - 0.06, arm_z), "hub_steel")

    monitor("c", 0.96, 0.545, "screen_main", (0.0, 0.175, 1.30), 0.16, 0.0)
    monitor("l", 0.70, 0.465, "screen_side", (-1.06, 0.155, 1.25), 0.12, -0.24)
    monitor("r", 0.70, 0.465, "screen_side", (1.06, 0.155, 1.25), 0.12, 0.24)
    # keyboard + two trackballs
    ub("kbd", 0.56, 0.21, 0.028, (0, 0.06, 0.835), "hub_rubber")
    ub("keys", 0.48, 0.15, 0.014, (0, 0.06, 0.855), "hub_steel")
    for x in (-0.72, 0.72):
        cy("tb_base", 0.075, 0.035, (x, 0.06, 0.835), "hub_steel", verts=12)
        sp("tb_ball", 0.045, (x, 0.06, 0.875), "hub_amber", segs=10)
    # sloped button bay with an atlas pip strip
    bx("bay", 1.30, 0.30, 0.10, (-1.15, 0.05, 0.87), "hub_steel", bevel=0.015, rot=(0.32, 0, 0))
    screenf("bay_pips", 0.60, 0.20, 0.012, (-1.15, 0.075, 0.928), "pips", rot=(0.32, 0, 0))
    for x in (-1.58, -1.38, -0.92, -0.72):
        cy("knob", 0.026, 0.035, (x, 0.11, 0.945), "hub_rubber", rot=(0.32, 0, 0), verts=8)
    # City Pulse status beacon stack on the right end of the desk
    rod("beacon_pole", (1.50, -0.12, 0.82), (1.50, -0.12, 1.16), 0.022, "hub_steel", verts=8)
    cy("beacon_g", 0.055, 0.075, (1.50, -0.12, 1.20), "hub_warm", verts=12)
    cy("beacon_a", 0.055, 0.075, (1.50, -0.12, 1.285), "hub_amber", verts=12)
    cy("beacon_r", 0.055, 0.075, (1.50, -0.12, 1.37), "hub_rubber", verts=12)
    # two operator stools on the +Y side
    for x in (-0.95, 0.95):
        cy("stool_seat", 0.19, 0.06, (x, 0.98, 0.52), "hub_amber", verts=12, br=0.015)
        cy("stool_post", 0.036, 0.42, (x, 0.98, 0.30), "hub_steel", verts=8)
        cy("stool_base", 0.22, 0.04, (x, 0.98, 0.02), "hub_steel", verts=12)
        cy("stool_ring", 0.145, 0.028, (x, 0.98, 0.19), "hub_steel", verts=12)
    # overhead hanging status display (atlas screen_status)
    for x in (-0.92, 0.92):
        rod("hd_rod", (x, -0.05, 4.20), (x, -0.05, 3.70), 0.014, "hub_steel", verts=6)
    bx("hd_frame", 2.02, 0.08, 0.76, (0, -0.05, 3.32), "hub_steel", bevel=0.02)
    screenf("hd_face", 1.86, 0.65, 0.02, (0, 0.005, 3.32), "screen_status")
    # equipment rack behind the desk, left side
    bx("rack", 0.56, 0.56, 1.72, (-1.42, -0.58, 0.86), "hub_steel", bevel=0.02)
    for z in (0.45, 0.80, 1.15, 1.50):
        ub("rack_f", 0.44, 0.03, 0.24, (-1.42, -0.288, z), "hub_rubber")
        ub("rack_led", 0.10, 0.012, 0.03, (-1.52, -0.270, z + 0.07), "hub_warm")
    # cables from desk underside to a floor grommet
    emit(limb("cable_a", [(-0.35, -0.30, 0.24), (-0.35, -0.05, 0.06), (-0.30, 0.16, 0.03),
                          (-0.25, 0.36, 0.02)], 0.022, steps=5, verts=6), "hub_rubber")
    emit(limb("cable_b", [(0.42, -0.30, 0.24), (0.42, -0.06, 0.06), (0.38, 0.14, 0.03),
                          (0.32, 0.33, 0.02)], 0.018, steps=5, verts=6), "hub_rubber")


# ══════════════════════════════ M08  hub_lounge ══════════════════════════════
def build_lounge():
    # footprint x [-2.0, 2.0], y [-1.0, 1.1]; back wall plane is local y = -1.0, front +Y
    ub("rug", 3.60, 2.00, 0.020, (0, 0.15, 0.011), "hub_rubber")
    ub("rug_b1", 3.60, 0.07, 0.026, (0, -0.80, 0.013), "hub_amber")
    ub("rug_b2", 3.60, 0.07, 0.026, (0, 1.10, 0.013), "hub_amber")
    for x in (-1.76, 1.76):
        ub("rug_bv", 0.07, 1.83, 0.026, (x, 0.15, 0.013), "hub_amber")
    # sofa: plinth, seat cushion, leaning back shell, 3 back cushions, 2 arms
    bx("sofa_plinth", 2.60, 0.86, 0.30, (0, -0.50, 0.19), "hub_steel", bevel=0.025)
    for y in (-0.12, -0.88):
        ub("sofa_foot", 2.36, 0.06, 0.05, (0, y, 0.025), "hub_steel")
    bx("sofa_seat", 2.56, 0.82, 0.17, (0, -0.48, 0.43), "hub_amber", bevel=0.04, segs=1)
    bx("sofa_back", 2.60, 0.16, 0.62, (0, -0.84, 0.66), "hub_amber", bevel=0.035,
       rot=(-0.10, 0, 0))
    for x in (-0.84, 0.0, 0.84):
        bx("sofa_cush", 0.80, 0.13, 0.42, (x, -0.69, 0.70), "hub_amber", bevel=0.03,
           rot=(-0.18, 0, 0))
    for x in (-1.30, 1.30):
        bx("sofa_arm", 0.16, 0.78, 0.56, (x, -0.48, 0.48), "hub_steel", bevel=0.03)
    bx("throw_cush", 0.42, 0.14, 0.36, (-0.72, -0.56, 0.70), "hub_steel", bevel=0.03,
       rot=(0.15, 0, 0.3))
    # low table with thermos, mug and a data slate
    bx("tbl_top", 1.25, 0.62, 0.05, (0.10, 0.28, 0.44), "hub_steel", bevel=0.015)
    for x in (-0.42, 0.62):
        bx("tbl_leg", 0.055, 0.50, 0.40, (x, 0.28, 0.22), "hub_steel", bevel=0.012)
    cy("thermos", 0.045, 0.27, (-0.14, 0.18, 0.60), "hub_amber", verts=12)
    cy("thermos_cap", 0.036, 0.05, (-0.14, 0.18, 0.755), "hub_steel", verts=10)
    cy("mug", 0.040, 0.10, (0.18, 0.38, 0.515), "hub_wall", verts=10)
    ub("slate", 0.30, 0.20, 0.020, (0.36, 0.16, 0.475), "hub_steel", rot=(0, 0, 0.25))
    screenf("slate_face", 0.25, 0.16, 0.010, (0.36, 0.16, 0.488), "screen_side", rot=(0, 0, 0.25))
    # credenza on the right: body, top, 2 doors, handles, plinth, 2 boxes + lantern on top
    bx("cred_body", 0.42, 1.50, 0.72, (1.70, 0.0, 0.44), "hub_steel", bevel=0.02)
    ub("cred_top", 0.46, 1.56, 0.05, (1.70, 0.0, 0.825), "hub_steel")
    for y in (-0.38, 0.38):
        ub("cred_door", 0.03, 0.72, 0.60, (1.485, y, 0.45), "hub_wall")
        ub("cred_pull", 0.03, 0.035, 0.22, (1.462, y - 0.24 * (1 if y > 0 else -1), 0.50),
           "hub_amber")
    ub("cred_plinth", 0.36, 1.40, 0.08, (1.70, 0.0, 0.04), "hub_steel")
    bx("cred_box", 0.30, 0.36, 0.22, (1.70, -0.42, 0.96), "hub_wall", bevel=0.015)
    cy("lantern", 0.055, 0.18, (1.70, 0.35, 0.94), "hub_warm", verts=12)
    cy("lantern_cap", 0.075, 0.03, (1.70, 0.35, 1.045), "hub_steel", verts=12)
    # floor lamp at the left end
    cy("fl_base", 0.14, 0.035, (-1.55, -0.20, 0.018), "hub_steel", verts=12)
    rod("fl_pole", (-1.55, -0.20, 0.03), (-1.55, -0.20, 1.50), 0.020, "hub_steel", verts=8)
    cn("fl_shade", 0.10, 0.22, 0.28, (-1.55, -0.20, 1.50), "hub_amber", verts=16)
    cy("fl_glow", 0.17, 0.02, (-1.55, -0.20, 1.44), "hub_warm", verts=12)
    # framed board above the sofa (on the back wall plane local y = -1.0)
    bx("art_frame", 1.70, 0.05, 0.86, (0.0, -0.972, 2.15), "hub_steel", bevel=0.015)
    ub("art_panel", 1.54, 0.02, 0.70, (0.0, -0.944, 2.15), "hub_deck")
    ub("art_bar", 1.40, 0.012, 0.06, (0.0, -0.930, 1.86), "hub_amber")
    # two floor cushions
    bx("fcush1", 0.46, 0.46, 0.14, (-0.95, 0.62, 0.08), "hub_amber", bevel=0.05)
    bx("fcush2", 0.42, 0.42, 0.13, (-0.42, 0.72, 0.075), "hub_steel", bevel=0.05)
    # wall shelf over the credenza + 4 objects, and a coat stand at the left end
    bx("shelf", 1.30, 0.24, 0.045, (1.62, 0.15, 1.72), "hub_steel", bevel=0.012)
    for y in (-0.30, 0.60):
        ub("shelf_br", 0.22, 0.05, 0.16, (1.72, y, 1.63), "hub_steel")
    bx("sh_box1", 0.26, 0.22, 0.20, (1.62, -0.12, 1.845), "hub_wall", bevel=0.015)
    cy("sh_can1", 0.055, 0.18, (1.62, 0.18, 1.835), "hub_amber", verts=10)
    cy("sh_can2", 0.045, 0.14, (1.62, 0.36, 1.815), "hub_wall", verts=10)
    bx("sh_book", 0.24, 0.16, 0.07, (1.62, 0.56, 1.78), "hub_rubber", bevel=0.012)
    cy("coat_base", 0.16, 0.04, (-1.72, 0.72, 0.02), "hub_steel", verts=12)
    rod("coat_pole", (-1.72, 0.72, 0.04), (-1.72, 0.72, 1.62), 0.022, "hub_steel", verts=8)
    for a in (0.3, 2.4, 4.5):
        rod("coat_hook", (-1.72, 0.72, 1.55),
            (-1.72 + 0.14 * math.cos(a), 0.72 + 0.14 * math.sin(a), 1.46), 0.012, "hub_steel", verts=6)
    bx("coat_drape", 0.34, 0.20, 0.62, (-1.60, 0.78, 1.22), "hub_amber", bevel=0.05)


# ══════════════════════════════ M09  hub_storage ══════════════════════════════
def build_storage():
    # pallet rack on the left (x -1.60..0.75), locker bank on the right (x 0.83..1.60)
    for x in (-1.55, 0.70):
        for y in (-0.28, 0.28):
            bx("upright", 0.07, 0.07, 2.15, (x, y, 1.075), "hub_steel", bevel=0.012)
    for z in (0.45, 1.05, 1.65):
        for y, w in ((0.30, 0.06), (-0.30, 0.06)):
            ub("sbeam", 2.42, w, 0.11, (-0.425, y, z), "hub_steel")
        ub("sdeck", 2.30, 0.58, 0.03, (-0.425, 0.0, z + 0.07), "hub_steel")
        ub("slabel", 0.50, 0.012, 0.07, (-1.10, 0.335, z), "hub_amber")
    for x in (-1.55, 0.70):
        ub("brace_f", 0.045, 0.045, 1.06, (x, 0.0, 0.78), "hub_steel", rot=(0.556, 0, 0))
        ub("brace_b", 0.045, 0.045, 1.06, (x, 0.0, 1.36), "hub_steel", rot=(-0.556, 0, 0))
    # rack contents
    for i, x in enumerate((-1.12, -0.45, 0.22)):
        bx("bin", 0.54, 0.40, 0.26, (x, 0.0, 0.66 + 0.14), "hub_wall", bevel=0.02)
        ub("bin_lbl", 0.24, 0.012, 0.06, (x, 0.205, 0.79), "hub_amber")
    bx("crate_a", 0.62, 0.44, 0.32, (-1.10, 0.0, 1.19 + 0.16), "hub_amber", bevel=0.02)
    bx("crate_b", 0.52, 0.42, 0.28, (-0.40, 0.0, 1.19 + 0.14), "hub_steel", bevel=0.02)
    for x in (-1.20, -0.60):
        cy("drum", 0.17, 0.44, (x, 0.0, 1.79 + 0.22), "hub_steel", verts=12, br=0.02)
    for x in (-1.05, 0.20):
        cy("drum_lo", 0.17, 0.44, (x, 0.0, 0.59 + 0.22), "hub_wall", verts=12, br=0.02)
    # locker bank
    bx("lock_body", 0.76, 0.50, 2.05, (1.20, 0.0, 1.025), "hub_steel", bevel=0.02)
    for x in (1.015, 1.385):
        ub("lock_door", 0.35, 0.03, 1.85, (x, 0.262, 1.03), "hub_wall")
        ub("lock_pull", 0.03, 0.035, 0.18, (x + 0.12, 0.285, 1.02), "hub_amber")
        for i in range(3):
            ub("lock_vent", 0.24, 0.02, 0.025, (x, 0.283, 1.78 + i * 0.05), "hub_steel")
    ub("lock_plinth", 0.70, 0.44, 0.06, (1.20, 0.0, 0.03), "hub_steel")
    ub("lock_cap", 0.82, 0.54, 0.045, (1.20, 0.0, 2.07), "hub_steel")
    # floor crates + a rolled cable coil on the rack end (torus 16x6)
    bx("fcrate1", 0.52, 0.46, 0.42, (-0.10, 0.02, 0.21), "hub_wall", bevel=0.02)
    bx("fcrate2", 0.44, 0.40, 0.30, (-0.11, 0.02, 0.57), "hub_steel", bevel=0.02)
    emit(k_torus("coil", (0.70, 0.36, 1.92), (0, 1, 0), (1, 0, 0), 0.17, 0.045, None,
                 maj=16, mino=6), "hub_rubber")
    bx("stool_top", 0.38, 0.30, 0.05, (-0.25, 0.62, 0.42), "hub_steel", bevel=0.012)
    for x in (-0.40, -0.10):
        for y in (0.50, 0.74):
            ub("stool_leg", 0.04, 0.04, 0.42, (x, y, 0.21), "hub_steel")
    bx("fcrate3", 0.40, 0.36, 0.26, (0.50, 0.05, 0.13), "hub_amber", bevel=0.02)
    bx("fcrate4", 0.34, 0.30, 0.22, (0.50, 0.05, 0.37), "hub_wall", bevel=0.02)


# ══════════════════════════════ M10  hub_planter ══════════════════════════════
def build_planter():
    # trough x [-1.45, 1.45], grow-light bar over it, 6 plant stations
    bx("trough", 2.90, 0.56, 0.50, (0, 0, 0.57), "hub_steel", bevel=0.025)
    bx("trough_rim", 2.96, 0.62, 0.05, (0, 0, 0.845), "hub_steel", bevel=0.015)
    for x in (-1.35, 1.35):
        for y in (-0.22, 0.22):
            bx("tleg", 0.08, 0.08, 0.32, (x, y, 0.16), "hub_steel", bevel=0.012)
    ub("soil", 2.80, 0.48, 0.03, (0, 0, 0.862), "hub_rubber")
    for x in (-1.40, 1.40):
        bx("gpost", 0.04, 0.04, 0.88, (x, -0.24, 1.30), "hub_steel", bevel=0.008)
    bx("gbar", 2.86, 0.10, 0.06, (0, -0.24, 1.76), "hub_steel", bevel=0.012)
    ub("glight", 2.70, 0.05, 0.015, (0, -0.24, 1.722), "hub_warm")
    for x in (-1.43, 1.43):
        ub("gcap", 0.06, 0.12, 0.08, (x, -0.24, 1.76), "hub_amber")
    # irrigation tank + feed pipe + valve on the left end
    cy("tank", 0.105, 0.40, (-1.44, 0.33, 0.22), "hub_wall", verts=12)
    cy("tank_cap", 0.05, 0.05, (-1.44, 0.33, 0.445), "hub_steel", verts=10)
    rod("feed", (-1.44, 0.33, 0.42), (-1.44, 0.05, 0.80), 0.016, "hub_steel", verts=6)
    ub("valve", 0.07, 0.07, 0.07, (-1.44, 0.05, 0.80), "hub_amber")
    # six plant stations: stem + 7 diamond-section leaves fanned out
    for i, x in enumerate((-1.16, -0.70, -0.24, 0.24, 0.70, 1.16)):
        tall = 0.34 + 0.12 * (i % 3 == 0) - 0.06 * (i % 2)
        rod("stem", (x, 0.02, 0.87), (x + 0.03 * ((i % 3) - 1), 0.0, 0.87 + tall),
            0.013, "hub_leaf", verts=6)
        for j in range(9):
            ang = j * (math.tau / 9.0) + i * 0.5
            out = 0.17 + 0.05 * ((j + i) % 2)
            tilt = 0.55 + 0.28 * (j % 3)
            px_ = x + math.cos(ang) * out * 0.55
            py_ = math.sin(ang) * out * 0.55
            pz_ = 0.87 + tall * 0.72 + 0.03 * (j % 2)
            cn("leaf", 0.052, 0.004, out * 2.0, (px_, py_, pz_), "hub_leaf", verts=4,
               rot=(tilt * math.sin(ang), tilt * math.cos(ang), 0))
    # two taller potted plants at the trough ends
    for x in (-1.30, 1.30):
        cy("pot", 0.10, 0.16, (x, 0.12, 0.96), "hub_amber", verts=12, br=0.015)
        for j in range(5):
            ang = j * (math.tau / 5.0) + 0.4
            cn("leaf2", 0.045, 0.004, 0.42, (x + math.cos(ang) * 0.10, 0.12 + math.sin(ang) * 0.10,
                                               1.22), "hub_leaf", verts=4,
               rot=(0.62 * math.sin(ang), 0.62 * math.cos(ang), 0))


# ══════════════════════════════ M11  hub_lights ══════════════════════════════
def build_lights():
    # local z = 0 is the ceiling underside; everything hangs below (z negative)
    for x in (-2.8, 2.8):
        for y in (-2.2, 2.2):
            cy("canopy", 0.070, 0.05, (x, y, -0.025), "hub_steel", verts=12)
            rod("cable", (x, y, -0.05), (x, y, -0.56), 0.012, "hub_steel", verts=6)
            cn("shade", 0.10, 0.34, 0.30, (x, y, -0.72), "hub_steel", verts=20)
            cy("pglow", 0.30, 0.02, (x, y, -0.865), "hub_warm", verts=16)
            for a in (0.0, 2.094, 4.189):
                ub("shade_rib", 0.02, 0.30, 0.012, (x + 0.20 * math.cos(a),
                                                    y + 0.20 * math.sin(a), -0.66),
                   "hub_steel", rot=(0, 0.65, a))
    # 2 wash bars on the back wall + 2 on the side walls
    for x in (-4.6, 4.6):
        ub("washh", 1.50, 0.10, 0.08, (x, -5.90, -0.55), "hub_steel")
        ub("washl", 1.42, 0.04, 0.03, (x, -5.845, -0.565), "hub_warm")
        for xx in (x - 0.70, x + 0.70):
            ub("wash_br", 0.06, 0.05, 0.14, (xx, -5.94, -0.55), "hub_steel")
    for sx in (-1, 1):
        for y in (-1.6, 1.6):
            ub("washh_side", 0.10, 1.50, 0.08, (sx * 8.90, y, -0.55), "hub_steel")
            ub("washl_side", 0.04, 1.42, 0.03, (sx * 8.845, y, -0.565), "hub_warm")
    # amber emergency beacon at the right wall, near the door
    bx("beacon_base", 0.12, 0.12, 0.20, (8.90, 5.30, -0.68), "hub_steel", bevel=0.015)
    sp("beacon_dome", 0.075, (8.82, 5.30, -0.80), "hub_amber", segs=10)
    # two smaller pendants over the console
    for x in (-1.55, 1.55):
        cy("canopy2", 0.060, 0.045, (x, -4.30, -0.022), "hub_steel", verts=12)
        rod("cable2", (x, -4.30, -0.045), (x, -4.30, -0.78), 0.011, "hub_steel", verts=6)
        cn("shade2", 0.09, 0.28, 0.24, (x, -4.30, -0.92), "hub_steel", verts=16)
        cy("pglow2", 0.25, 0.02, (x, -4.30, -1.045), "hub_warm", verts=14)


# ══════════════════════════════ M12  hub_duct ══════════════════════════════
def build_duct():
    # local z = 0 ceiling underside; main duct runs along X at y = -0.70
    bx("duct_main", 8.40, 0.44, 0.32, (0, -0.70, -0.46), "hub_steel", bevel=0.025)
    for x in (-4.15, -2.8, 0.0, 2.8, 4.15):
        bx("flange", 0.05, 0.50, 0.38, (x, -0.70, -0.46), "hub_steel", bevel=0.012)
    for x in (-2.8, 2.8):
        ub("hanger", 0.05, 0.50, 0.04, (x, -0.70, -0.28), "hub_steel")
        for y in (-0.90, -0.50):
            rod("hrod", (x, y, -0.28), (x, y, 0.0), 0.011, "hub_steel", verts=6)
    # two round service pipes parallel to the duct
    for y in (0.22, 0.54):
        cy("pipe", 0.05, 8.40, (0, y, -0.34), "hub_steel", rot=(0, math.pi / 2, 0), verts=12)
        for x in (-3.6, -1.2, 1.2, 3.6):
            ub("pclamp", 0.05, 0.14, 0.14, (x, y, -0.30), "hub_steel")
    # in-line extract fan
    bx("fan_house", 0.80, 0.60, 0.44, (3.45, -0.70, -0.52), "hub_steel", bevel=0.025)
    cy("fan_grille", 0.22, 0.04, (3.45, -0.70, -0.76), "hub_steel", verts=16)
    for i in range(3):
        ub("fan_slat", 0.36, 0.03, 0.02, (3.45, -0.70 - 0.12 + i * 0.12, -0.775), "hub_rubber")
    for x in (3.15, 3.75):
        rod("fan_rod", (x, -0.70, -0.30), (x, -0.70, 0.0), 0.011, "hub_steel", verts=6)
    # two ceiling registers (louvred) at (-3.2, 1.6) and (3.2, 1.6)
    for x in (-3.2, 3.2):
        ub("reg_f", 0.62, 0.62, 0.05, (x, 1.6, -0.025), "hub_steel")
        for i in range(4):
            ub("reg_s", 0.52, 0.07, 0.02, (x, 1.36 + i * 0.16, -0.055), "hub_steel",
               rot=(0.5, 0, 0))
    # valve pair on the lower pipe
    for x in (-1.9, 0.9):
        ub("vbody", 0.13, 0.13, 0.11, (x, 0.54, -0.28), "hub_steel")
        cy("vwheel", 0.060, 0.02, (x, 0.54, -0.215), "hub_amber", verts=12)
        cy("vstem", 0.014, 0.05, (x, 0.54, -0.235), "hub_steel", verts=6)
    # cable tray along X at y = 2.6
    ub("tray_b", 8.0, 0.22, 0.02, (0.0, 2.6, -0.20), "hub_steel")
    for y in (2.49, 2.71):
        ub("tray_side", 8.0, 0.02, 0.07, (0.0, y, -0.17), "hub_steel")
    for y in (2.54, 2.60, 2.66):
        cy("tray_cable", 0.018, 7.8, (0.0, y, -0.175), "hub_rubber",
           rot=(0, math.pi / 2, 0), verts=6)
    for x in (-3.2, -1.05, 1.05, 3.2):
        ub("tray_hang", 0.04, 0.30, 0.03, (x, 2.6, -0.15), "hub_steel")
    # branch duct dropping to the front-left register (passes under the service pipes)
    bx("branch", 0.36, 2.60, 0.26, (-3.2, 0.55, -0.62), "hub_steel", bevel=0.02)
    ub("branch_riser", 0.36, 0.36, 0.56, (-3.2, 1.60, -0.20), "hub_steel")
    for y in (0.2, 1.1):
        rod("branch_rod", (-3.2, y, -0.49), (-3.2, y, 0.0), 0.011, "hub_steel", verts=6)


MODULES = [
    ("hub_floor", build_floor, (0.0, 0.0, 0.0), 0.0,
     "deck slab 18x12, margin trim, amber guide inlay, door mat, drain grate, hatch, plates"),
    ("hub_walls", build_walls, (0.0, 0.0, 0.0), 0.0,
     "perimeter shell with 3 front openings, corner posts, pilasters, wainscot, trunking, vents"),
    ("hub_ceiling", build_ceiling, (0.0, 0.0, 4.2), 0.0,
     "slab + coffer beams, cornice, hatch, 4 recessed downlights, sprinklers, detectors"),
    ("hub_portal", build_portal, (0.0, 6.15, 0.0), 0.0,
     "door frame 3.2x2.7, threshold, sliding track, 2 leaves parked open, header sign, canopy, bollards"),
    ("hub_window", build_window, (-5.70, 6.15, 0.0), 0.0,
     "warm window band 6.2x1.5: sill, mullions, 3 emissive panes, bars, cassette, eyebrow, spots"),
    ("hub_wayfind", build_wayfind, (5.70, 6.15, 0.0), 0.0,
     "exterior lightbox + interior status board, hanging blade, plaques, notice board"),
    ("hub_console", build_console, (0.0, -4.35, 0.0), 0.0,
     "City Pulse relay console: desk, 3 angled monitors, keyboard, beacon stack, 2 stools, overhead display, rack"),
    ("hub_lounge", build_lounge, (-7.90, 1.00, 0.0), -math.pi / 2,
     "sofa, low table, credenza, floor lamp, rug, framed board, floor cushions"),
    ("hub_storage", build_storage, (-8.35, -4.20, 0.0), -math.pi / 2,
     "pallet rack with bins/crates/drums, locker bank, floor crates, cable coil"),
    ("hub_planter", build_planter, (-5.70, 5.45, 0.0), math.pi,
     "hydroponic trough, grow-light bar, 6 plant stations, 2 pots, irrigation tank"),
    ("hub_lights", build_lights, (0.0, 0.0, 4.2), 0.0,
     "4 pendants, 4 wall wash bars, emergency beacon"),
    ("hub_duct", build_duct, (0.0, 0.0, 4.2), 0.0,
     "main rect duct + flanges + hangers, 2 pipes, extract fan, 2 registers, valves, cable tray"),
]

if __name__ == "__main__":
    crash_guard("HUBSHELL")
    purge()
    placed = []
    layout = {"room": {"interior_xy_m": [18.0, 12.0], "height_m": 4.2, "wall_t_m": 0.30,
                       "floor_z": 0.0, "ceiling_z": 4.2,
                       "frame": "metres, z up, +Y = street/entrance side (exports to -Z)"},
              "modules": [], "materials": MATERIAL_ORDER}
    for name, fn, anchor, yaw, note in MODULES:
        CUR.clear()
        fn()
        objs = list(CUR)
        # bounding box in local frame (before placement)
        root = empty(name)
        for o in objs:
            o.parent = root
        export(root, name + ".glb")
        for o in objs:
            o.parent = None
        c, s = math.cos(yaw), math.sin(yaw)
        ax, ay, az = anchor
        for o in objs:
            lx, ly, lz = o.location
            o.location = (ax + c * lx - s * ly, ay + s * lx + c * ly, az + lz)
            o.rotation_euler.z += yaw
        tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)
        vtx = sum(len(o.data.vertices) for o in objs)
        mats = sorted({o.data.materials[0].name for o in objs})
        placed.extend(objs)
        layout["modules"].append({"name": name, "glb": name + ".glb", "anchor": list(anchor),
                                  "yaw_deg": round(math.degrees(yaw), 1), "tris": tris,
                                  "mesh_verts": vtx, "objects": len(objs), "materials": mats,
                                  "note": note})
        print("MODULE %-12s tris=%5d verts=%5d objs=%3d mats=%d" % (name, tris, vtx, len(objs), len(mats)))

    # combined scene: join per material -> one primitive per material -> 8 draws
    groups = {}
    for o in placed:
        groups.setdefault(o.data.materials[0].name, []).append(o)
    joined = []
    for key in MATERIAL_ORDER:
        if key not in groups:
            continue
        j = join(groups[key], "hub_shell__" + key)
        compact_materials(j)
        joined.append(j)
    root = empty("hub_shell_v1")
    for j in joined:
        j.parent = root
    export(root, "hub_shell_v1.glb")
    ctris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in joined)
    layout["combined"] = {"glb": "hub_shell_v1.glb", "tris": ctris,
                          "draws": len(joined), "materials": [o.name.split("__")[1] for o in joined]}
    print("COMBINED tris=%d draws=%d materials=%s" % (ctris, len(joined), layout["combined"]["materials"]))
    with open(os.path.join(OUTDIR, "hub_layout.json"), "w") as f:
        json.dump(layout, f, indent=1)
    print("HUBSHELL_DONE")
