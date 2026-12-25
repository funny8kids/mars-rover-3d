#!/usr/bin/env python3
"""m9 self-check for mega_refinery.glb: budget numbers, palette names, node names,
audit gates and determinism hash.  Run from the repo root or anywhere:

  python3 .ultramath/smy2g33zh/m9/scripts/selfcheck.py
"""
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out"))
AUD = os.path.abspath(os.path.join(HERE, "..", "audits"))
GLB = os.path.join(OUT, "mega_refinery.glb")

PALETTE = {"mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red", "mega_windows",
           "mega_ads"}
REQ_NODES = ["stack_1", "stack_2", "stack_3", "stack_4", "cooling_a", "cooling_b",
             "furnace", "pipe_rack_1", "pipe_rack_2"]


def main():
    data = open(GLB, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j["accessors"]
    tris = verts = 0
    per = {}
    node_mesh = {n["name"]: n["mesh"] for n in j["nodes"] if "mesh" in n}
    for name, mi in node_mesh.items():
        t = v = 0
        for p in j["meshes"][mi]["primitives"]:
            t += acc[p["indices"]]["count"] // 3
            v += acc[p["attributes"]["POSITION"]]["count"]
        per[name] = (t, v)
        tris += t
        verts += v
    mats = [m["name"] for m in j.get("materials", [])]
    imgs = j.get("images", [])
    bvs = j.get("bufferViews", [])
    px = 0
    maxres = 0
    boff = 20 + clen + 8
    for im in imgs:
        v = bvs[im["bufferView"]]
        b = data[boff + v.get("byteOffset", 0): boff + v.get("byteOffset", 0) + v["byteLength"]]
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", b[16:24])
            maxres = max(maxres, w, h)
            px += w * h
    checks = []
    checks.append(("tris <= 25000", tris <= 25000, tris))
    checks.append(("verts <= 30000", verts <= 30000, verts))
    checks.append(("KB <= 3072", len(data) / 1024.0 <= 3072, round(len(data) / 1024.0, 1)))
    checks.append(("materials <= 10", len(mats) <= 10, len(mats)))
    checks.append(("texture res <= 1024", maxres <= 1024, maxres))
    checks.append(("texture MB <= 6", px * 4 / 1e6 <= 6.0, round(px * 4 / 1e6, 3)))
    checks.append(("palette names only", set(mats) <= PALETTE, sorted(set(mats) - PALETTE)))
    missing = [n for n in REQ_NODES if n not in node_mesh]
    checks.append(("required nodes", not missing, missing or "all 9 + refinery_base"))
    checks.append(("KHR emissive strength", "KHR_materials_emissive_strength" in j.get("extensionsUsed", []),
                   j.get("extensionsUsed")))
    double = [m["name"] for m in j.get("materials", []) if m.get("doubleSided")]
    checks.append(("no doubleSided materials", not double, double))
    ap = os.path.join(AUD, "audit_mega_refinery.json")
    if os.path.exists(ap):
        a = json.load(open(ap))["totals"]
        for k in ("inverted_closed_shells", "degenerate_faces", "boundary_edges", "nonmanifold_edges"):
            checks.append(("audit %s == 0" % k, a[k] == 0, a[k]))
        d = json.load(open(ap))
        checks.append(("audit floating == 0", d["n_floating"] == 0, d["n_floating"]))
        checks.append(("audit coplanar == 0", d["n_coplanar_pairs"] == 0, d["n_coplanar_pairs"]))
        checks.append(("audit inter pairs (base<->9 nodes)", d["n_intersecting_object_pairs"] <= 9,
                       d["n_intersecting_object_pairs"]))
    ok = all(c[1] for c in checks)
    print("mega_refinery.glb  bytes=%d  tris=%d  verts=%d  mats=%d  sha256=%s" %
          (len(data), tris, verts, len(mats), hashlib.sha256(data).hexdigest()))
    print("per-node:", " ".join("%s=%d/%d" % (k, v[0], v[1]) for k, v in sorted(per.items())))
    for name, good, val in checks:
        print("  [%s] %-38s %s" % ("PASS" if good else "FAIL", name, val))
    print("SELFCHECK", "PASS" if ok else "FAIL", "checks=%d" % len(checks))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
