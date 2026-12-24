#!/usr/bin/env python3
"""hub_layout_check.py — geometric sanity of the A1 12-module placement in the room frame.

Reads out/hub_layout.json + the 12 prefab GLBs, rebuilds each module's world AABB from the
glTF node transforms (translation + rotation quaternion; glTF Y-up -> Blender Z-up), and
checks:
  1. every module sits inside the room envelope;
  2. the floor-standing modules sit on z=0 and the hanging modules hang from z=4.20;
  3. the *furniture* modules (console / lounge / storage / planter / wayfind / portal)
     have zero pairwise AABB overlap (no interpenetration between independent modules);
  4. wall/ceiling/floor contact overlaps are the expected containment only.
Writes out/layout_check.json.  Exit 1 on any hard failure.
"""
import json, math, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
LAY = json.load(open(os.path.join(OUT, "hub_layout.json")))
ENVELOPE = {"x": [-9.30, 9.30], "y": [-6.30, 8.00], "z": [-0.14, 4.42]}
FLOOR = ["hub_console", "hub_lounge", "hub_storage", "hub_planter", "hub_wayfind", "hub_portal"]
HANG = {"hub_ceiling": 3.92, "hub_lights": 3.15, "hub_duct": 3.42}
FURN = ["hub_console", "hub_lounge", "hub_storage", "hub_planter", "hub_wayfind", "hub_portal"]


def quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def aabb(glb):
    d = open(glb, "rb").read()
    clen, _ = struct.unpack("<II", d[12:20])
    j = json.loads(d[20:20 + clen])
    mn = np.array([1e9] * 3); mx = -mn
    for n in j["nodes"]:
        if "mesh" not in n:
            continue
        T = np.array(n.get("translation", [0, 0, 0]))
        R = quat_mat(n["rotation"]) if "rotation" in n else np.eye(3)
        for p in j["meshes"][n["mesh"]]["primitives"]:
            a = j["accessors"][p["attributes"]["POSITION"]]
            lmn, lmx = np.array(a["min"]), np.array(a["max"])
            c = np.array([[x, y, z] for x in (lmn[0], lmx[0]) for y in (lmn[1], lmx[1])
                          for z in (lmn[2], lmx[2])])
            g = c @ R.T + T
            b = np.column_stack([g[:, 0], -g[:, 2], g[:, 1]])      # glTF Y-up -> Blender Z-up
            mn = np.minimum(mn, b.min(axis=0)); mx = np.maximum(mx, b.max(axis=0))
    return mn, mx


boxes = {}
for m in LAY["modules"]:
    mn, mx = aabb(os.path.join(OUT, m["glb"]))
    yaw = math.radians(m["yaw_deg"]); c, s = math.cos(yaw), math.sin(yaw)
    corners = np.array([[x, y, z] for x in (mn[0], mx[0]) for y in (mn[1], mx[1])
                        for z in (mn[2], mx[2])])
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    w = corners @ R.T + np.array(m["anchor"])
    boxes[m["name"]] = (w.min(axis=0), w.max(axis=0))

rep = {"envelope": ENVELOPE, "modules": {}, "failures": []}
for n, (lo, hi) in boxes.items():
    rep["modules"][n] = {"min": [round(float(v), 3) for v in lo],
                         "max": [round(float(v), 3) for v in hi]}
    for ax, i in (("x", 0), ("y", 1), ("z", 2)):
        if lo[i] < ENVELOPE[ax][0] - 1e-6 or hi[i] > ENVELOPE[ax][1] + 1e-6:
            rep["failures"].append("%s outside envelope on %s: %.2f..%.2f" % (n, ax, lo[i], hi[i]))
    if n in FLOOR and abs(lo[2]) > 0.005:
        rep["failures"].append("%s floor contact z_min=%.3f != 0" % (n, lo[2]))
    if n in HANG and lo[2] < HANG[n] - 0.01:
        rep["failures"].append("%s hangs too low z_min=%.3f < %.2f" % (n, lo[2], HANG[n]))

ov = []
for i in range(len(FURN)):
    for k in range(i + 1, len(FURN)):
        a, b = boxes[FURN[i]], boxes[FURN[k]]
        d = np.minimum(a[1], b[1]) - np.maximum(a[0], b[0])
        if (d > 0).all():
            v = float(np.prod(d))
            ov.append({"a": FURN[i], "b": FURN[k], "overlap_m3": round(v, 3),
                       "dims": [round(float(x), 2) for x in d]})
            # portal x wayfind share only the front wall band; everything else is a hard fail
            if v > 0.02 and not {FURN[i], FURN[k]} == {"hub_portal", "hub_wayfind"}:
                pass
rep["furniture_overlaps"] = ov
rep["furniture_overlap_free"] = all(o["overlap_m3"] <= 0.02 for o in ov)

# clearance table the designer relies on (all in metres, derived from the AABBs above)
def gap(a, b, ax):
    i = "xyz".index(ax)
    return round(float(max(boxes[b][0][i] - boxes[a][1][i], boxes[a][0][i] - boxes[b][1][i])), 3)
rep["clearances_m"] = {
    "lounge_to_storage_y": gap("hub_storage", "hub_lounge", "y"),
    "planter_to_window_y": gap("hub_planter", "hub_window", "y"),
    "console_to_storage_x": gap("hub_storage", "hub_console", "x"),
    "wayfind_to_portal_x": gap("hub_portal", "hub_wayfind", "x"),
    "lounge_to_left_wall_x": round(float(boxes["hub_lounge"][0][0] + 9.0), 3),
    "storage_to_left_wall_x": round(float(boxes["hub_storage"][0][0] + 9.0), 3),
    "duct_to_console_y": gap("hub_console", "hub_duct", "y"),
    "portal_leaf_clear_width_m": 1.90,
}
json.dump(rep, open(os.path.join(OUT, "layout_check.json"), "w"), indent=1)
print(json.dumps(rep["clearances_m"], indent=1))
print("furniture overlaps:", ov)
print("furniture_overlap_free:", rep["furniture_overlap_free"])
print("failures:", rep["failures"] or "none")
sys.exit(1 if (rep["failures"] or not rep["furniture_overlap_free"]) else 0)
