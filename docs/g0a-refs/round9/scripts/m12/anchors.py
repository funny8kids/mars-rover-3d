#!/usr/bin/env python3
# m12 -- suggested placement/beam anchors in each node's local glTF frame (Y-up, +Z front).
# Derived from the same constants as build_mega_show_arrays.py; written to audits/anchors.json.
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "audits", "anchors.json")
D2R = math.pi / 180.0

def bl2gl(p):
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]

def bl2gl_dir(p):
    return [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]

out = {}
# ---- beam_pod ----
C30, S30 = math.cos(30 * D2R), math.sin(30 * D2R)
PIV = (0.0, 0.0, 14.0)
AU = (0.0, S30, C30); AA = (0.0, -C30, S30)
def gp(s, t, l):
    return (PIV[0] + s + t * AU[0] + l * AA[0], PIV[1] + t * AU[1] + l * AA[1], PIV[2] + t * AU[2] + l * AA[2])
out["beam_pod"] = {
    "bbox_gltf": {"min": [-6.95, -4.0, -6.503], "max": [6.95, 22.242, 8.008]},
    "size": [13.9, 26.242, 14.511],
    "footprint": "12x12 slab, top y=-1, bottom y=-4 (embed >=1 m below ground plane y=0)",
    "lens_mouth": bl2gl(gp(0.0, 0.0, 7.17)),
    "beam_dir": bl2gl_dir(AA),
    "beam_pitch_deg": 30.0,
    "lens_radius": 3.75,
    "trunnion_pivot": [0.0, 14.0, 0.0],
    "top_beacon": bl2gl(gp(0.0, 7.15, 2.9)),
}
# ---- ring_emitter ----
rm = 26.35
out["ring_emitter"] = {
    "bbox_gltf": {"min": [-26.35, -2.0, -26.35], "max": [26.35, 11.16, 26.35]},
    "size": [52.7, 13.16, 52.7],
    "ring_center": [0.0, 6.0, 0.0],
    "ring_major_radius": 18.0, "tube_radius": 3.0, "ring_outer_radius": 21.0,
    "footprint": "4 foot pads bottom y=-2 (embed >=1 m); ring tube spans y 3..9 (thickness 6)",
    "pod_muzzles": [[rm, 7.0, 0.0], [0.0, 7.0, -rm], [-rm, 7.0, 0.0], [0.0, 7.0, rm]],
    "pod_dirs": [[1, 0, 0], [0, 0, -1], [-1, 0, 0], [0, 0, 1]],
    "beacons": [[21.8, 10.62, 0.0], [0.0, 10.62, -21.8], [-21.8, 10.62, 0.0], [0.0, 10.62, 21.8]],
}
# ---- holo_lens ----
C20, S20 = math.cos(20 * D2R), math.sin(20 * D2R)
O = (0.0, -2.70, 19.44)
DD = (0.0, -C20, S20)
def dp(s, t, d):
    return (O[0] + s, O[1] + t * S20 + d * DD[1], O[2] + t * C20 + d * DD[2])
out["holo_lens"] = {
    "bbox_gltf": {"min": [-6.83, -2.0, -4.3], "max": [6.83, 26.474, 5.122]},
    "size": [13.66, 28.474, 9.422],
    "footprint": "8x8 base, y -2..4 (embed 2 m); mast top plate y 21.7..22.5; whip to 24.8",
    "dish_center": bl2gl(O),
    "dish_dir": bl2gl_dir(DD),
    "dish_pitch_deg": 20.0,
    "dish_outer_radius": 6.83,
    "lens_center": bl2gl(dp(0.0, 0.0, -1.82)),
    "top_beacon": bl2gl(dp(0.0, 7.02, 0.0)),
}
# ---- laser_mast ----
C12, S12 = math.cos(12 * D2R), math.sin(12 * D2R)
P2 = (0.0, 0.0, 57.8)
def hp(s, t, l):
    return (P2[0] + s, P2[1] + t * S12 + l * (-C12), P2[2] + t * C12 + l * S12)
out["laser_mast"] = {
    "bbox_gltf": {"min": [-3.0, -10.0, -3.0], "max": [3.0, 60.276, 3.0]},
    "size": [6.0, 70.276, 6.0],
    "footprint": "6x6x2 footing y -10..-8 (embed 10 m); mast y -8..56; head top 60.28",
    "head_pivot": [0.0, 57.8, 0.0],
    "lens_center": bl2gl(hp(0.0, 0.0, 2.68)),
    "beam_dir": bl2gl_dir((0.0, -C12, S12)),
    "beam_pitch_deg": 12.0,
    "lens_radius": 0.82,
    "platforms_y": [15.2, 36.4, 52.3],
    "bands_y": [25.8, 47.0],
    "top_beacon": bl2gl(hp(0.0, 2.27, -0.5)),
    "beacons_top_platform": bl2gl(hp(0.0, 2.27, -0.5)),
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
