#!/usr/bin/env python3
"""check_mega_holotower.py - deterministic self-check for out/mega_holotower.glb (m6, R8).

Checks (all must PASS, exit 0/1):
  budget        tris <= 25000, verts <= 30000, bytes <= 3072 KB, tex px*4 <= 6 MB,
                max image dim <= 1024, materials <= 12
  palette       every material name is one of the shared R7/R8 palette entries
  emissive      neon strengths 5.0/5.0/4.5/4.0/6.0, mega_windows 2.6, mega_ads 3.5
                via KHR_materials_emissive_strength; windows/ads carry emissive textures
  node          exactly one node named holotower_assembly; bbox y in [-45, 430],
                x/z symmetric within 70 (ring radius 65 + pods)
  uv            every primitive has TEXCOORD_0
  closed        per-primitive boundary edges == 0 (weld Q=1e4, same rule as
                tools/audit_double_sided.mjs with RSB_SHEET=0)
  ads_uv        mega_ads front-face UVs stay inside the two 328x1024 atlas panels
                (u in [0.0468,0.3672] or [0.6328,0.9532], v any) plus the dark texel
  addition      no material other than the 12 listed; one mesh with 12 primitives

Run: python3 scripts/check_mega_holotower.py [glb]
"""
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "out", "mega_holotower.glb"))

PALETTE = {"mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red",
           "mega_windows", "mega_ads"}
EXPECT_MATS = {"mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_trim",
               "mega_windows", "mega_ads", "neon_cyan", "neon_magenta", "neon_amber",
               "neon_white", "neon_red"}
NEON_STR = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0, "neon_red": 6.0}
TEX_STR = {"mega_windows": 2.6, "mega_ads": 3.5}

fails = []


def chk(cond, label, detail=""):
    print("%-4s %-28s %s" % ("PASS" if cond else "FAIL", label, detail))
    if not cond:
        fails.append(label)


data = open(GLB, "rb").read()
clen, ctype = struct.unpack_from("<II", data, 12)
j = json.loads(data[20:20 + clen].decode("utf8"))
boff = 20 + clen + 8
acc = j["accessors"]
bvs = j["bufferViews"]
COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_acc(ai):
    a = acc[ai]
    bv = bvs[a["bufferView"]]
    fmt, sz = COMP[a["componentType"]]
    nc = NC[a["type"]]
    off = boff + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or sz * nc
    vals = []
    for i in range(a["count"]):
        vals.append(struct.unpack_from("<" + fmt * nc, data, off + i * stride))
    return vals, nc


# ---- stats ----
tris = verts = 0
for m in j["meshes"]:
    for p in m["primitives"]:
        pos = p["attributes"]["POSITION"]
        verts += acc[pos]["count"]
        tris += acc[p["indices"]]["count"] // 3 if "indices" in p else acc[pos]["count"] // 3
imgs = []
for im in j.get("images", []):
    v = bvs[im["bufferView"]]
    b = data[boff + v.get("byteOffset", 0): boff + v.get("byteOffset", 0) + v["byteLength"]]
    w = h = 0
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", b[16:24])
    imgs.append((im.get("name", ""), w, h))
px = sum(w * h for _, w, h in imgs)
maxres = max([max(w, h) for _, w, h in imgs] + [0])
kb = len(data) / 1024.0
mats = [m.get("name", "") for m in j.get("materials", [])]
chk(tris <= 25000, "budget.tris", "%d <= 25000" % tris)
chk(verts <= 30000, "budget.verts", "%d <= 30000" % verts)
chk(kb <= 3072, "budget.kb", "%.1f <= 3072 KB" % kb)
chk(px * 4 / 1e6 <= 6.0, "budget.texMB", "%.3f <= 6 MB (%d px)" % (px * 4 / 1e6, px))
chk(maxres <= 1024, "budget.maxRes", "%d <= 1024" % maxres)
chk(len(mats) <= 12, "budget.mats", "%d <= 12" % len(mats))

chk(set(mats) <= PALETTE, "palette.subset", ",".join(sorted(set(mats) - PALETTE)) or "ok")
chk(set(mats) == EXPECT_MATS, "palette.exact12", "%d names" % len(mats))

# ---- emissive ----
ems = {}
for m in j["materials"]:
    e = m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength")
    ems[m["name"]] = (e, "emissiveTexture" in m)
ok_e = True
for k, v in NEON_STR.items():
    got = ems.get(k, (None, False))[0]
    if got is None or abs(got - v) > 1e-4:
        ok_e = False
for k, v in TEX_STR.items():
    got = ems.get(k, (None, False))[0]
    if got is None or abs(got - v) > 1e-4 or not ems.get(k, (None, False))[1]:
        ok_e = False
chk(ok_e, "emissive.strengths", str({k: ems[k][0] for k in list(NEON_STR) + list(TEX_STR)}))
ext_ok = j.get("extensionsUsed") == ["KHR_materials_emissive_strength"]
chk(ext_ok, "emissive.extUsed", str(j.get("extensionsUsed")))
chk(sorted(n for n, _, _ in imgs) == ["mega_ads_atlas", "mega_windows"], "textures.names",
    str(imgs))

# ---- node + bbox ----
nodes = j.get("nodes", [])
chk(len(nodes) == 1 and nodes[0].get("name") == "holotower_assembly", "node.single",
    str([n.get("name") for n in nodes]))
chk(len(j["meshes"]) == 1 and len(j["meshes"][0]["primitives"]) == 12, "mesh.12prims",
    "%d prims" % len(j["meshes"][0]["primitives"]))

mn = [1e9] * 3
mx = [-1e9] * 3
for p in j["meshes"][0]["primitives"]:
    a = acc[p["attributes"]["POSITION"]]
    for i in range(3):
        mn[i] = min(mn[i], a["min"][i])
        mx[i] = max(mx[i], a["max"][i])
# glTF space: x, y(up), z ; Blender (x,y,z) -> glTF (x, z, -y)
chk(abs(mn[1] + 45.0) < 1e-3 and abs(mx[1] - 430.0) < 1e-3, "bbox.height", "y [%.2f, %.2f]" % (mn[1], mx[1]))
chk(abs(mx[0] - 66.0) < 0.1 and abs(mn[0] + 66.0) < 0.1, "bbox.width_x", "x [%.2f, %.2f]" % (mn[0], mx[0]))
chk(abs(mx[2] - 69.4) < 0.1 and abs(mn[2] + 69.4) < 0.1, "bbox.depth_z", "z [%.2f, %.2f]" % (mn[2], mx[2]))

# ---- UV + closed shells per primitive ----
uv_ok = True
bnd_total = 0
ads_uv_ok = True
for p in j["meshes"][0]["primitives"]:
    mname = mats[p["material"]]
    if "TEXCOORD_0" not in p["attributes"]:
        uv_ok = False
        continue
    pos, _ = read_acc(p["attributes"]["POSITION"])
    idx, _ = read_acc(p["indices"])
    idx = [v[0] for v in idx]
    Q = 1e4
    weld = {}
    edges = {}

    def vid(x, y, z):
        k = (round(x * Q), round(y * Q), round(z * Q))
        if k not in weld:
            weld[k] = len(weld)
        return weld[k]

    for t in range(0, len(idx), 3):
        a, b, c = (vid(*pos[idx[t + k]]) for k in range(3))
        for u, v in ((a, b), (b, c), (c, a)):
            k = (u, v) if u < v else (v, u)
            edges[k] = edges.get(k, 0) + 1
    bnd = sum(1 for c in edges.values() if c == 1)
    bnd_total += bnd
    if mname == "mega_ads":
        uv, _ = read_acc(p["attributes"]["TEXCOORD_0"])
        for u, v in uv:
            inA = 0.0468 <= u <= 0.3672
            inB = 0.6328 <= u <= 0.9532
            dark = abs(u - 0.012) < 1e-3 and abs(v - 0.012) < 1e-3
            if not (inA or inB or dark):
                ads_uv_ok = False
chk(uv_ok, "uv.all_prims", "TEXCOORD_0 on 12 prims")
chk(bnd_total == 0, "closed.per-primitive", "boundary edges = %d" % bnd_total)
chk(ads_uv_ok, "ads_uv.panels", "panel A u[.047,.367] / panel B u[.633,.953] / dark uv")

print("\nSUMMARY tris=%d verts=%d kb=%.1f texMB=%.2f mats=%d  %s" % (
    tris, verts, kb, px * 4 / 1e6, len(mats), "PASS" if not fails else "FAIL: " + ", ".join(fails)))
sys.exit(0 if not fails else 1)
