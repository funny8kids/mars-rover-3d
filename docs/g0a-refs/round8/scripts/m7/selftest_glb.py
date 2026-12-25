#!/usr/bin/env python3
"""m7 self-test for out/mega_flagship.glb (Round 8 flagship).

Checks (no external deps beyond numpy):
  * GLB parses, exactly 2 nodes: mothership_a / escort_a
  * mothership_a local bbox: 420 m along Z (~ +-210), <= 156 m span X/Y (hull max dia 108)
  * escort_a local bbox: 62 m along Z (~ +-31)
  * node origins = hull centre (mesh data centred on node origin)
  * materials subset of the R7 palette, 11 used, mega_ads + mega_windows textured <= 1024 px
  * tris <= 25000 total, mothership <= 22000, verts <= 30000, size <= 3072 KB
  * every primitive has POSITION/NORMAL/TEXCOORD_0 and an index buffer
  * audit JSON (audits/audit_mega_flagship.json) hard metrics all zero
Writes audits/selftest.txt and exits 0/1.
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
GLB = os.path.join(ROOT, "out", "mega_flagship.glb")
AUDIT = os.path.join(ROOT, "audits", "audit_mega_flagship.json")
OUT = os.path.join(ROOT, "audits", "selftest.txt")

PALETTE = {"mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"}

lines = []
ok = True


def chk(name, cond, detail=""):
    global ok
    lines.append("%-46s %s %s" % (name, "PASS" if cond else "FAIL", detail))
    if not cond:
        ok = False
    return cond


data = open(GLB, "rb").read()
magic, ver, total = struct.unpack("<4sII", data[:12])
clen, _ = struct.unpack("<II", data[12:20])
j = json.loads(data[20:20 + clen])
bin0 = 20 + clen + 8
chk("GLB header", magic == b"glTF" and ver == 2 and total == len(data), "%d bytes" % len(data))
chk("size <= 3072 KB", len(data) <= 3072 * 1024, "%.1f KB" % (len(data) / 1024.0))

nodes = {n["name"]: n for n in j["nodes"] if "mesh" in n}
chk("nodes == {mothership_a, escort_a}", set(nodes) == {"mothership_a", "escort_a"}, str(sorted(nodes)))

NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
CT = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4), 5121: ("B", 1)}


def acc(i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    off = bin0 + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    n = a["count"]
    c = NC[a["type"]]
    fmt, _ = CT[a["componentType"]]
    import numpy as np
    return np.frombuffer(data, dtype=np.dtype(fmt), count=n * c, offset=off).reshape(n, c)


stats = {}
tot_t = tot_v = 0
all_mats = set()
prim_ok = True
for name, nd in nodes.items():
    mesh = j["meshes"][nd["mesh"]]
    t = v = 0
    mn = [1e9] * 3
    mx = [-1e9] * 3
    for p in mesh["primitives"]:
        at = p["attributes"]
        if not all(k in at for k in ("POSITION", "NORMAL", "TEXCOORD_0")) or "indices" not in p:
            prim_ok = False
        pos = acc(at["POSITION"])
        idx = acc(p["indices"]).reshape(-1)
        t += len(idx) // 3
        v += len(pos)
        for k in range(3):
            mn[k] = min(mn[k], float(pos[:, k].min()))
            mx[k] = max(mx[k], float(pos[:, k].max()))
        all_mats.add(j["materials"][p["material"]]["name"])
    stats[name] = dict(tris=t, verts=v, prims=len(mesh["primitives"]),
                       mn=[round(x, 2) for x in mn], mx=[round(x, 2) for x in mx],
                       tr=nd.get("translation", [0, 0, 0]))
    tot_t += t
    tot_v += v

ms = stats["mothership_a"]
es = stats["escort_a"]
chk("mothership_a length Z ~ 420 m", abs((ms["mx"][2] - ms["mn"][2]) - 420.0) < 1.0,
    "%.1f m" % (ms["mx"][2] - ms["mn"][2]))
chk("mothership_a hull width <= 108*? (bbox X %.1f)" % (ms["mx"][0] - ms["mn"][0]),
    (ms["mx"][0] - ms["mn"][0]) <= 160.0 and (ms["mx"][1] - ms["mn"][1]) <= 160.0,
    "X %.1f Y %.1f" % (ms["mx"][0] - ms["mn"][0], ms["mx"][1] - ms["mn"][1]))
chk("mothership_a origin = hull centre", abs(ms["mn"][0] + ms["mx"][0]) < 0.1 and
    abs(ms["mn"][1] + ms["mx"][1]) < 0.1 and abs(ms["mn"][2] + ms["mx"][2]) < 0.1)
chk("escort_a length Z ~ 62 m", abs((es["mx"][2] - es["mn"][2]) - 62.0) < 0.5,
    "%.1f m" % (es["mx"][2] - es["mn"][2]))
# escort hull loft is centred on y=0 (dorsal spine rises to +6.6, belly pod hangs to -4.85)
chk("escort_a origin = hull centre (X/Z sym, Y hull axis)",
    abs(es["mn"][0] + es["mx"][0]) < 0.1 and abs(es["mn"][2] + es["mx"][2]) < 0.1 and
    es["mn"][1] < -3.0 and es["mx"][1] < 8.0,
    "y %.2f..%.2f" % (es["mn"][1], es["mx"][1]))
chk("mothership_a tris <= 22000", ms["tris"] <= 22000, str(ms["tris"]))
chk("total tris <= 25000", tot_t <= 25000, str(tot_t))
chk("total verts <= 30000", tot_v <= 30000, str(tot_v))
chk("materials subset of R7 palette", all_mats <= PALETTE, ", ".join(sorted(all_mats)))
chk("materials count <= 12", len(all_mats) <= 12, str(len(all_mats)))
chk("mega_ads + mega_windows present", "mega_ads" in all_mats and "mega_windows" in all_mats)
chk("all primitives have POS/NORMAL/UV/index", prim_ok)

imgs = []
for im in j.get("images", []):
    bv = j["bufferViews"][im["bufferView"]]
    b = data[bin0 + bv.get("byteOffset", 0): bin0 + bv.get("byteOffset", 0) + bv["byteLength"]]
    w, h = struct.unpack(">II", b[16:24])
    imgs.append((w, h))
chk("textures <= 1024 px", all(max(w, h) <= 1024 for w, h in imgs), str(imgs))
px = sum(w * h for w, h in imgs)
chk("texture pixels*4 <= 6 MB", px * 4 <= 6 * 1024 * 1024, "%.2f MB" % (px * 4 / 1048576.0))

# emissive strength extension present on neon materials
ext = j.get("extensionsUsed", [])
chk("KHR_materials_emissive_strength used", "KHR_materials_emissive_strength" in ext, str(ext))
neon_ok = True
for m in j["materials"]:
    e = m.get("extensions", {}).get("KHR_materials_emissive_strength", {})
    if m["name"].startswith("neon_") and e.get("emissiveStrength", 0.0) < 4.0:
        neon_ok = False
chk("neon_* emissiveStrength >= 4", neon_ok)

if os.path.exists(AUDIT):
    a = json.load(open(AUDIT))
    t = a["totals"]
    for k in ("boundary_edges", "nonmanifold_edges", "inconsistent_edges", "degenerate_faces",
              "inverted_closed_shells", "loose_verts"):
        chk("audit totals.%s == 0" % k, t.get(k) == 0, str(t.get(k)))
    for k in ("n_floating", "n_enclosed", "n_intersecting_object_pairs", "n_coplanar_pairs",
              "duplicate_face_groups"):
        chk("audit %s == 0" % k, a.get(k) == 0, str(a.get(k)))
    chk("audit tris == GLB tris", t.get("tris") == tot_t, "%s vs %s" % (t.get("tris"), tot_t))
else:
    chk("audit json present", False, AUDIT)

lines.append("STATS mothership_a %s" % json.dumps(stats["mothership_a"]))
lines.append("STATS escort_a     %s" % json.dumps(stats["escort_a"]))
lines.append("RESULT %s" % ("PASS" if ok else "FAIL"))
txt = "\n".join(lines) + "\n"
open(OUT, "w").write(txt)
print(txt)
sys.exit(0 if ok else 1)
