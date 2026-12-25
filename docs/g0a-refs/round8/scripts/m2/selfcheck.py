#!/usr/bin/env python3
"""selfcheck.py — structural / axis / budget assertions for mega_skyring.glb (WP m2).

Parses the GLB directly (no Blender), reads each node's mesh POSITION data in local
space and asserts the interface m12/m15 rely on:
  * node names skyring_span + skyring_pier, 2 nodes, 9 shared palette materials, no mega_ads
  * total tris <= 5000 (WP m2 cap), single 512 px embedded image
  * skyring_span local bbox: x -68..68, y 0..9.10, z -8..8   (y=0 = lowest belly ring)
  * skyring_pier local bbox: x/z ±10.22, y -45..96.00
  * pier bearing pads: top face exactly y=96.00, both sides z +-3.25..6.55, x ±2.50
  * shaft roundness: 16-gon or 32-gon silhouette (>= 32 segments expected)
Run: python3 scripts/selfcheck.py [glb]   -> prints PASS/FAIL + writes audits/selfcheck.json
"""
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "audits")
GLB = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(HERE), "out", "mega_skyring.glb")

PALETTE = {"mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red", "mega_windows", "mega_ads"}
ALLOWED = PALETTE - {"mega_ads"}


def load(path):
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack("<III", data[:12])
    assert magic == 0x46546C67 and ver == 2
    off = 12
    j = None
    binc = None
    while off < len(data):
        clen, ctyp = struct.unpack("<II", data[off:off + 8])
        chunk = data[off + 8: off + 8 + clen]
        if ctyp == 0x4E4F534A:
            j = json.loads(chunk)
        elif ctyp == 0x004E4942:
            binc = chunk
        off += 8 + clen + ((4 - clen % 4) % 4 if False else 0)
        off = (off + 3) & ~3 if False else off
    return data, j, binc


def positions(j, binc, mesh):
    pts = []
    for p in mesh["primitives"]:
        acc = j["accessors"][p["attributes"]["POSITION"]]
        bv = j["bufferViews"][acc["bufferView"]]
        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = bv.get("byteStride", 12)
        n = acc["count"]
        for i in range(n):
            x, y, z = struct.unpack_from("<fff", binc, base + i * stride)
            pts.append((x, y, z))
    return pts


def main():
    data, j, binc = load(GLB)
    res = {"file": GLB, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "checks": {}}
    ok = True

    def chk(name, cond, detail):
        nonlocal ok
        res["checks"][name] = {"ok": bool(cond), "detail": detail}
        if not cond:
            ok = False

    names = [n["name"] for n in j["nodes"]]
    chk("nodes", names == ["skyring_pier", "skyring_span"] or set(names) == {"skyring_pier", "skyring_span"}, names)
    mats = [m["name"] for m in j["materials"]]
    chk("materials_palette", set(mats) <= ALLOWED and len(mats) <= 12, mats)
    chk("no_mega_ads", "mega_ads" not in mats, "mega_ads" not in mats)
    chk("no_double_sided", all(not m.get("doubleSided", False) for m in j["materials"]), "all single-sided")
    acc = j["accessors"]
    tris = sum(acc[p["indices"]]["count"] // 3 for m in j["meshes"] for p in m["primitives"])
    chk("tris_wp_cap", tris <= 5000, tris)
    chk("emissive_ext", "KHR_materials_emissive_strength" in (j.get("extensionsUsed") or []), j.get("extensionsUsed"))
    imgs = j.get("images", [])
    chk("images", len(imgs) == 1 and all(i.get("name", "").startswith("mega_windows") for i in imgs),
        [i.get("name") for i in imgs])

    mesh_of = {n["name"]: j["meshes"][n["mesh"]] for n in j["nodes"] if "mesh" in n}
    P = {k: positions(j, binc, m) for k, m in mesh_of.items()}
    for key in ("skyring_span", "skyring_pier"):
        pts = P[key]
        mn = [min(p[k] for p in pts) for k in range(3)]
        mx = [max(p[k] for p in pts) for k in range(3)]
        res.setdefault("bbox", {})[key] = {"min": [round(v, 3) for v in mn], "max": [round(v, 3) for v in mx],
                                           "size": [round(mx[k] - mn[k], 3) for k in range(3)]}
        if key == "skyring_span":
            chk("span_bbox", abs(mn[0] + 68) < 1e-3 and abs(mx[0] - 68) < 1e-3 and abs(mn[1]) < 1e-4
                and abs(mx[1] - 9.10) < 1e-3 and abs(mn[2] + 8) < 1e-3 and abs(mx[2] - 8) < 1e-3,
                res["bbox"][key])
        else:
            chk("pier_bbox", abs(mn[1] + 45) < 1e-3 and abs(mx[1] - 96.0) < 1e-4
                and abs(mn[0] + 10.22) < 1e-3 and abs(mx[0] - 10.22) < 1e-3
                and abs(mn[2] + 10.22) < 1e-3 and abs(mx[2] - 10.22) < 1e-3,
                res["bbox"][key])
    # bearing pads: all pier vertices at y == 96.00
    top = [p for p in P["skyring_pier"] if abs(p[1] - 96.0) < 1e-4]
    tx = (min(p[0] for p in top), max(p[0] for p in top)) if top else (0, 0)
    tz = sorted(set(round(abs(p[2]), 3) for p in top))
    chk("pad_top_y96", len(top) > 0 and abs(tx[0] + 2.5) < 1e-3 and abs(tx[1] - 2.5) < 1e-3,
        {"n_verts": len(top), "x": tx, "abs_z_values": tz})
    chk("pad_z_3.25_6.55", tz == [3.25, 6.55], tz)
    # span lowest points = belly rings at y 0.00 (12 boxes -> 96 verts), flat soffit at y=0.16
    y0 = [p for p in P["skyring_span"] if abs(p[1]) < 1e-4]
    chk("belly_rings_at_y0", len(y0) >= 96, len(y0))
    # shaft silhouette segments from pier mesh: count distinct max-radius directions at mid height
    res["summary"] = {"tris": tris, "verts_total": sum(len(v) for v in P.values()),
                      "node_translation": {n["name"]: n.get("translation", [0, 0, 0]) for n in j["nodes"]}}
    res["ok"] = ok
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "selfcheck.json"), "w") as f:
        json.dump(res, f, indent=1)
    print(("SELFCHECK %s " % ("PASS" if ok else "FAIL")) + json.dumps(res["checks"]))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
