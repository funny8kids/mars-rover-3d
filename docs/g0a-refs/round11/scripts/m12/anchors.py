#!/usr/bin/env python3
# m12 (R11) -- mount anchors for mega_festival_kit.glb in each node's local glTF frame
# (Y-up, +Z front; origin = bottom-centre ground reference; bases embedded below y=0).
# Derived from scripts/kit_spec.py (same constants as build_mega_festival_kit.py) plus measured
# per-node bbox / tri counts parsed straight from out/mega_festival_kit.glb.
# Writes audits/anchors.json (mounts_probe.mjs later appends recommended_mounts).
import json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit_spec as K

OUT = os.path.join(HERE, "..", "audits", "anchors.json")
GLB = os.path.join(HERE, "..", "out", "mega_festival_kit.glb")


# ---- read measured per-node bboxes / tris straight from the GLB -----------------------------
def glb_nodes(path):
    data = open(path, "rb").read()
    clen, _ = struct.unpack_from("<II", data, 12)
    j = json.loads(data[20:20 + clen].decode("utf8"))
    boff = 20 + clen + 8
    COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
    NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(ai):
        a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
        fmt, sz = COMP[a["componentType"]]; nc = NC[a["type"]]
        off = boff + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride") or sz * nc
        return [struct.unpack_from("<" + fmt * nc, data, off + k * stride) for k in range(a["count"])]

    out = {}
    for n in j["nodes"]:
        if "mesh" not in n:
            continue
        mesh = j["meshes"][n["mesh"]]
        mn = [1e30] * 3; mx = [-1e30] * 3
        tris = 0
        for p in mesh["primitives"]:
            pos = acc(p["attributes"]["POSITION"])
            idx = acc(p["indices"]) if "indices" in p else None
            tris += (len(idx) // 3) if idx else (len(pos) // 3)
            for (x, y, z) in pos:
                for k, v in enumerate((x, y, z)):
                    if v < mn[k]: mn[k] = v
                    if v > mx[k]: mx[k] = v
        out[n["name"]] = {"tris": tris,
                          "bbox_gltf": {"min": [round(v, 3) for v in mn], "max": [round(v, 3) for v in mx]},
                          "size": [round(mx[k] - mn[k], 3) for k in range(3)],
                          "node_translation": n.get("translation", [0, 0, 0])}
    return out


def g3(p):
    return K.gl(p)


MEAS = glb_nodes(GLB)
out = {
    "asset": "mega_festival_kit",
    "version": "R11",
    "units": "metres",
    "frame": ("glTF node-local: +X right, +Y up, +Z front (Blender -Y); origin = bottom-centre ground "
              "reference, base embedded below y=0. The node TRS stored in the GLB only lays the three "
              "nodes apart along +X for inspection (translation.x > 0) and must be reset to 0 on use."),
    "palette": list(K.MAT_ORDER),
    "neon_strength": dict(K.NEON),
    "node_order": list(K.NODE_NAMES),
}

# ============================================================================
# mortar_pod
# ============================================================================
muzzles = []
for t in K.mp_tubes():
    muzzles.append({
        "index": t["index"], "row": t["row"], "row_i": t["row_i"], "col": t["col"],
        "base": g3(t["base_b"]),
        "muzzle_center": g3(t["muzzle_b"]),
        "dir": K.gl_dir(t["dir_b"]),
        "elev_deg": t["elev_deg"], "az_deg": t["az_deg"],
        "accent": t["accent"], "radius": t["radius"],
        "collar_radius": t["collar_radius"], "length": t["length"],
    })
out["mortar_pod"] = {
    "role": "festival firework mortar battery: 12 tubes (3 rows x 4 columns) on a chamfered plinth",
    "tris": MEAS["mortar_pod"]["tris"],
    "bbox_gltf": MEAS["mortar_pod"]["bbox_gltf"],
    "size": MEAS["mortar_pod"]["size"],
    "embed_m": K.MP_EMBED,
    "plinth_top_y": 0.80,
    "base_footprint": [K.MP_SKIRT[0], K.MP_SKIRT[1]],
    "slew_center": g3((0.0, 0.05, 1.05)),
    "slew_radius": 3.00,
    "ring_radius": 3.35,
    "ring_top_y": 1.36,
    "muzzle_count": 12,
    "tube_length": K.MP_TUBE_LEN,
    "muzzle_anchor_d": K.MP_MUZZLE_D,
    "muzzle_radius": K.MP_TUBE_R,
    "collar_radius": K.MP_COLLAR_R,
    "fan": {"elev_deg": [68.0, 80.0], "az_deg": [-19.0, 19.0],
            "rows": {r[0]: {"y_blender": r[1], "base_y_gltf": r[2], "elev_deg": r[3]} for r in K.MP_ROWS}},
    "muzzles": muzzles,
    "service_hatch": g3((0.0, -4.15, 0.10)),
    "front_ramp_z": 4.90,
    "console": g3((1.90, -3.06, 1.50)),
    "exhaust_stack_top": g3((0.85, 4.15, 1.95)),
    "corner_beacons": [g3((sx * 3.55, sy * 2.85, 1.64)) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)],
    "firework_use": ("muzzles[].muzzle_center are local launch origins and muzzles[].dir launch directions "
                     "(12 shells per pod; accent = tube glow band). World positions depend on the mount: "
                     "recommended_mounts puts the pods on the pyramid outer merlon ring (y~814) — see "
                     "firework_launch_points / firework_launch_note."),
}

# ============================================================================
# lantern_rig
# ============================================================================
lanterns = []
for L in K.lr_lanterns():
    c = L["center_b"]
    lanterns.append({
        "index": L["index"], "tier": L["tier"], "side": L["side"],
        "center": g3(c),
        "top": g3(L["top_b"]),
        "hang_from": g3(L["hang_from_b"]),
        "arm_z": L["arm_z"], "arm_h": L["arm_h"], "drop": L["drop"],
        "radius": L["radius"], "half_height": L["half_height"],
        "tassel_tip": g3((c[0], 0.0, c[2] - L["half_height"] - K.LR_LANT_TASSEL)),
        "color": "neon_amber",
    })
swags = []
for i, (sgn, tier, x_end, z0, z1, sag) in enumerate(K.LR_SWAGS):
    pts = K.lr_swag_points(sgn, x_end, z0, z1, sag)
    swags.append({
        "index": i, "tier": tier, "side": "L" if sgn < 0 else "R",
        "points": [g3(p) for p in pts],
        "bulb_count": len(pts) - 2,
    })
arms = {}
for tier in ("upper", "lower"):
    pts = K.LR_ARM[tier]["pts"]
    arms[tier] = {
        "points_xz_blender": [[p[0], p[1]] for p in pts],
        "tip_pos_x": g3((pts[-1][0], 0.0, pts[-1][1])),
        "tip_neg_x": g3((-pts[-1][0], 0.0, pts[-1][1])),
        "span_half_m": pts[-1][0],
        "section_w": list(K.LR_ARM[tier]["w"]),
        "section_h": list(K.LR_ARM[tier]["h"]),
    }
out["lantern_rig"] = {
    "role": "lantern mast: 13.5 m tapered lattice mast, two tiers of upturned arms, 12 ribbed lanterns, 4 light strings",
    "tris": MEAS["lantern_rig"]["tris"],
    "bbox_gltf": MEAS["lantern_rig"]["bbox_gltf"],
    "size": MEAS["lantern_rig"]["size"],
    "embed_m": K.LR_EMBED,
    "base_top_y": 0.65,
    "base_footprint": [5.15, 4.75],
    "mast": {"base_y": 0.55, "top_y": K.LR_MAST_TOP, "half_width_base": 0.92, "half_width_top": 0.52,
             "frames_y": list(K.LR_FRAMES_Z),
             "bands": [{"color": c, "y": y} for c, y in K.LR_BANDS],
             "ladder_rungs_y": list(K.LR_LADDER_Z)},
    "head_drum": {"center": [0.0, 10.51, 0.0], "radius": 1.05, "y_range": [10.12, 10.90]},
    "flange": {"radius": 1.20, "y_range": [10.70, 11.00]},
    "finial_lantern": {"center": g3((0.0, 0.0, 11.98)), "radius": 0.52, "half_height": 0.676,
                       "color": "neon_amber"},
    "spire_tip": [0.0, 13.58, 0.0],
    "mast_top_beacon": [0.0, 13.66, 0.0],
    "arm_tiers": arms,
    "lantern_count": len(lanterns),
    "lanterns": lanterns,
    "light_strings": swags,
    "corner_beacons": [g3((sx * 1.75, sy * 1.55, 1.28)) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0)],
    "light_use": ("lanterns[].center are the glowing bodies (neon_amber) for per-lantern sway/bloom; "
                  "light_strings[].points are the 4 sagging swags with alternating cyan/magenta/white/amber bulbs."),
}

# ============================================================================
# stage_sign
# ============================================================================
bulbs = []
for bl in K.ss_marquee_bulbs():
    bulbs.append({"row": bl["row"], "x": bl["x"], "y": bl["z"], "z": 0.36, "color": bl["color"]})
for sgn, side in ((-1.0, "L"), (1.0, "R")):
    for k in range(6):
        zz = 4.35 + 0.56 * k
        col = K.SS_MARQUEE_COLORS[(k + (0 if sgn < 0 else 2)) % 4]
        bulbs.append({"row": "side", "side": side, "x": round(sgn * 4.55, 4), "y": round(zz, 4),
                      "z": 0.36, "color": col})
uplights = []
for k in range(4):
    import math
    a = (45.0 + 90.0 * k) * K.D2R
    uplights.append([round(1.85 * math.cos(a), 3), 0.68, round(-(K.SS_DECK_CY + 1.85 * math.sin(a)), 3)])
out["stage_sign"] = {
    "role": "festival marquee light sign: 13.6 m twin-pylon board with firework emblem, glyphs, crest fan and stage deck",
    "tris": MEAS["stage_sign"]["tris"],
    "bbox_gltf": MEAS["stage_sign"]["bbox_gltf"],
    "size": MEAS["stage_sign"]["size"],
    "embed_m": K.SS_EMBED,
    "pylon_x": [-K.SS_PYLON_X, K.SS_PYLON_X],
    "pylon_top": {"spire_tip": [K.SS_PYLON_X, 9.82, 0.0], "beacon": [K.SS_PYLON_X, 9.90, 0.0]},
    "board": {
        "center": [0.0, K.SS_BOARD_Z, -0.16],
        "frame_outer": [K.SS_FRAME_OUT[0], K.SS_FRAME_OUT[1]],
        "aperture": [K.SS_FRAME_IN[0], K.SS_FRAME_IN[1]],
        "panel": [K.SS_PANEL[0], K.SS_PANEL[1]],
        "frame_front_z": -K.SS_FRAME_Y[0],
        "panel_front_z": -K.SS_PANEL_Y[0],
        "hull_back_z": -K.SS_HULL_Y[1],
    },
    "face": {"center": [0.0, K.SS_BOARD_Z, -K.SS_PANEL_Y[0]], "normal": [0.0, 0.0, 1.0],
             "width": K.SS_FRAME_IN[0], "height": K.SS_FRAME_IN[1]},
    "emblem": {"center": [0.0, K.SS_BOARD_Z, 0.52], "medallion_radius": 0.46,
               "ray_inner": K.SS_EMBLEM["r0"], "ray_outer": K.SS_EMBLEM["r1"], "rays": 8,
               "ray_colors": list(K.SS_EMBLEM_RAY_COLORS)},
    "glyphs": [{"side": "L", "center": [-K.SS_GLYPH_X, K.SS_BOARD_Z, 0.26]},
               {"side": "R", "center": [K.SS_GLYPH_X, K.SS_BOARD_Z, 0.26]}],
    "crest": {"pivot": [0.0, K.SS_CREST_PIVOT[1], -0.14], "blade_count": len(K.SS_CREST_ANGLES),
              "angles_deg": list(K.SS_CREST_ANGLES), "radius": list(K.SS_CREST_R),
              "blade_width": K.SS_CREST_W, "hub_radius": 0.42, "core_radius": 0.27,
              "top": [0.0, K.SS_CREST_PIVOT[1] + K.SS_CREST_R[1], -0.14],
              "colors": list(K.SS_CREST_COLORS)},
    "marquee": {"count": len(bulbs), "front_z": 0.36, "top_row_y": K.SS_MARQUEE_ZT,
                "bottom_row_y": K.SS_MARQUEE_ZB, "side_x": [-4.55, 4.55], "bulbs": bulbs},
    "pylon_light_bars": [
        {"side": "L", "face": "front", "center": [-K.SS_PYLON_X, 5.15, 0.62], "color": "neon_amber", "length": 2.40},
        {"side": "L", "face": "outward", "center": [-K.SS_PYLON_X - 0.58, 4.20, 0.0], "color": "neon_cyan", "length": 2.40},
        {"side": "R", "face": "front", "center": [K.SS_PYLON_X, 5.15, 0.62], "color": "neon_amber", "length": 2.40},
        {"side": "R", "face": "outward", "center": [K.SS_PYLON_X + 0.58, 4.20, 0.0], "color": "neon_cyan", "length": 2.40},
    ],
    "pylon_rings": [
        {"side": "L", "y": 3.73, "color": "neon_cyan"}, {"side": "L", "y": 6.68, "color": "neon_magenta"},
        {"side": "R", "y": 3.73, "color": "neon_magenta"}, {"side": "R", "y": 6.68, "color": "neon_cyan"},
    ],
    "stage_deck": {"center": [0.0, 0.38, -K.SS_DECK_CY], "radius": K.SS_DECK_R, "top_y": 0.38,
                   "embed_m": 0.55, "trim_radius": 2.50, "amber_radius": 2.44,
                   "uplights": uplights},
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as f:
    json.dump(out, f, indent=1)
print("ANCHORS_WRITTEN", OUT, "nodes", list(k for k in ("mortar_pod", "lantern_rig", "stage_sign") if k in out))
