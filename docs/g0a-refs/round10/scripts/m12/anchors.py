#!/usr/bin/env python3
# m12 (R10) -- mount anchors for mega_sky_crown.glb in each node's local glTF frame
# (Y-up, +Z front; origin = bottom-centre mount reference; base embedded 1.6-2.0 m below y=0).
# Derived from the same constants as build_mega_sky_crown.py -> audits/anchors.json
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "audits", "anchors.json")
D2R = math.pi / 180.0


def bl2gl(p):
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]


def bl2gl_dir(p):
    return [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]


out = {}

# ---------------- sky_fan ----------------
ELEV = (28.0, 36.0, 31.0, 38.0, 26.0, 34.0, 30.0, 40.0)
tubes = []
for k in range(8):
    az = 22.5 + 45.0 * k
    a = az * D2R
    ca, sa = math.cos(a), math.sin(a)
    el = ELEV[k]
    ce, se = math.cos(el * D2R), math.sin(el * D2R)
    p0 = (24.9 * ca, 24.9 * sa, 8.55)
    dv = (ce * ca, ce * sa, se)
    lens = (p0[0] + dv[0] * 11.90, p0[1] + dv[1] * 11.90, p0[2] + dv[2] * 11.90)
    tip = (p0[0] + dv[0] * 12.62, p0[1] + dv[1] * 12.62, p0[2] + dv[2] * 12.62)
    tubes.append({
        "index": k,
        "azimuth_deg": az,                  # Blender/model azimuth (0 = +X, 90 = +Y/back; front +Z = -90)
        "elevation_deg": el,                # 26..40 (WP 25-40 band)
        "base": bl2gl(p0),
        "lens_center": bl2gl(lens),         # neon_cyan ring / neon_white core centre
        "muzzle_tip": bl2gl(tip),
        "beam_dir": bl2gl_dir(dv),
        "lens_radius": 1.58,
    })
beacons = []
for k in range(4):
    a = (45.0 + 90.0 * k) * D2R
    beacons.append(bl2gl((24.9 * math.cos(a), 24.9 * math.sin(a), 9.10)))
out["sky_fan"] = {
    "bbox_gltf": {"min": [-33.88, -1.60, -33.48], "max": [33.73, 17.45, 33.56]},
    "size": [67.61, 19.05, 67.04],
    "ring_center": bl2gl((0.0, 0.0, 6.0)),
    "ring_major_radius": 24.9, "ring_tube_radius": 1.20,
    "ring_outer_radius": 26.1, "ring_diameter": 52.2,
    "inner_ring_radius": 22.3,
    "mount_hub_bottom": bl2gl((0.0, 0.0, -1.6)),
    "hub_top_beacon": bl2gl((0.0, 0.0, 4.28)),
    "mount_footprint": "central hub o6.7 at origin (bottom y=-1.6, embed 1.6 m); ring hovers y 4.8..7.2",
    "beam_tubes": tubes,
    "ring_beacons": beacons,
}

# ---------------- cloud_lens ----------------
A52 = 52.0 * D2R
C52, S52 = math.cos(A52), math.sin(A52)
O = (0.0, -2.5, 132.0)
DX = (1.0, 0.0, 0.0)
DU = (0.0, S52, C52)
DD = (0.0, -C52, S52)


def dp(s, t, d):
    return (O[0] + s * DX[0] + t * DU[0] + d * DD[0],
            O[1] + s * DX[1] + t * DU[1] + d * DD[1],
            O[2] + s * DX[2] + t * DU[2] + d * DD[2])


def _reg_oct(a):
    t = math.tan(22.5 * D2R)
    return [(a, a * t), (a * t, a), (-a * t, a), (-a, a * t),
            (-a, -a * t), (-a * t, -a), (a * t, -a), (a, -a * t)]


def _hz(z):
    return 4.20 - 2.20 * (z - 0.40) / 127.6


_plat_beacons = []
for _z in (45.0, 91.0):
    _A = math.sqrt(2.0) * _hz(_z) + 0.85
    _pts = _reg_oct(_A - 0.45)
    for _i in (0, 2, 4, 6):
        _x, _y = _pts[_i]
        _plat_beacons.append([round(_x, 3), round(_z + 1.68, 3), round(-_y, 3)])

out["cloud_lens"] = {
    "bbox_gltf": {"min": [-13.66, -2.00, -9.34], "max": [13.66, 141.53, 13.23]},
    "size": [27.32, 143.53, 22.57],
    "base_footprint": "14x14 chamfered slab, bottom y=-2.0 (embed 2 m), top y=1.0; trim 15x15",
    "tower_height_m": 129.8,
    "tower_shaft_top": [0.0, 128.0, 0.0],
    "platforms_y": [45.0, 91.0],
    "bands": [{"color": "neon_amber", "y": 30.0}, {"color": "neon_cyan", "y": 59.0},
              {"color": "neon_amber", "y": 82.0}, {"color": "neon_magenta", "y": 105.0}],
    "platform_beacons": _plat_beacons,
    "dish_center": bl2gl(O),
    "dish_dir": bl2gl_dir(DD),
    "dish_pitch_deg": 52.0,
    "dish_outer_radius": 13.66,
    "dish_diameter": 27.32,
    "dish_top_dir": bl2gl_dir(DU),
    "lens_center": bl2gl(dp(0.0, 0.0, -3.64)),
    "top_beacon": bl2gl(dp(0.0, 14.06, 0.0)),
}

# ---------------- holo_ribbon ----------------
top_segs = []
for k in range(12):
    top_segs.append({
        "index": k, "color": "neon_cyan" if k % 2 == 0 else "neon_magenta",
        "center": [round(-45.65 + 8.3 * k, 3), 27.2, 0.82],
        "size": [7.2, 1.7, 0.72],
    })
low_segs = []
for k in range(8):
    low_segs.append({
        "index": k, "color": "neon_magenta" if k % 2 == 0 else "neon_cyan",
        "center": [round(-41.3 + 11.8 * k, 3), 21.8, 0.60],
        "size": [5.0, 1.25, 0.62],
    })
pods = []
for k in range(8):
    x = round(-44.1 + 12.6 * k, 3)
    pods.append({"index": k, "lens_center": [x, 29.90, 0.0], "muzzle_tip": [x, 30.10, 0.0],
                 "beam_dir": [0.0, 1.0, 0.0], "lens_radius": 0.76})
out["holo_ribbon"] = {
    "bbox_gltf": {"min": [-54.05, -1.80, -3.05], "max": [54.05, 33.85, 3.05]},
    "size": [108.10, 35.65, 6.10],
    "span_length_m": 108.1,
    "mast_a_base": [-51.0, 0.0, 0.0],
    "mast_b_base": [51.0, 0.0, 0.0],
    "mast_top_lens": [[-51.0, 33.05, 0.0], [51.0, 33.05, 0.0]],
    "mast_head_dir": [0.0, 1.0, 0.0],
    "deck_top_y": 31.15,
    "upper_rail_y": 27.6,
    "lower_rail_y": 21.8,
    "footprint": "two 5.4x5.4 footings at x=+-51 (bottom y=-1.8, embed 1.8 m); trim 6.1x6.1",
    "top_segments": top_segs,
    "lower_segments": low_segs,
    "emitter_pods": pods,
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
