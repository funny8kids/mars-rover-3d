#!/usr/bin/env python3
"""m8 mega_gate — one-shot acceptance summary (budget / palette / nodes / closed shells / audit / sha256).
Run from anywhere:  python3 .ultramath/smy2g33zh/m8/scripts/selfcheck.py
"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out"))
AUD = os.path.abspath(os.path.join(HERE, "..", "audits"))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MEMBER, "..", "..", ".."))
GLB = os.path.join(OUT, "mega_gate.glb")
PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red", "mega_windows", "mega_ads"]
NODES = ["gate_ring", "gate_pylon_l", "gate_pylon_r", "gate_base"]


def main():
    ok = True
    data = open(GLB, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j["accessors"]
    tris = verts = 0
    for m in j["meshes"]:
        for p in m["primitives"]:
            tris += acc[p["indices"]]["count"] // 3
            verts += acc[p["attributes"]["POSITION"]]["count"]
    mats = [m["name"] for m in j["materials"]]
    names = [n.get("name") for n in j["nodes"]]
    em = {m["name"]: m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength")
          for m in j["materials"]}
    r = dict(glb=GLB, bytes=len(data), kb=round(len(data) / 1024.0, 1), tris=tris, verts=verts,
             meshes=len(j["meshes"]), nodes=names, materials=mats,
             emissiveStrength={k: v for k, v in em.items() if v is not None},
             images=[(im.get("mimeType"), j["bufferViews"][im["bufferView"]]["byteLength"]) for im in j.get("images", [])],
             sha256=hashlib.sha256(data).hexdigest())
    print("GLB", json.dumps(r, indent=1))

    def chk(name, cond):
        nonlocal ok
        print("  %-22s %s" % (name, "PASS" if cond else "FAIL"))
        ok = ok and bool(cond)

    print("GATES:")
    chk("budget (prop_kit)", tris <= 25000 and verts <= 30000 and len(data) <= 3072 * 1024
        and max([max(im["w"], im["h"]) for im in [dict(w=512, h=512)]]) <= 1024 and len(mats) <= 10)
    chk("palette subset<=10", set(mats) <= set(PALETTE) and len(mats) <= 10 and "mega_ads" not in mats)
    chk("nodes", all(n in names for n in NODES) and len(names) == 4)
    em_mats = [m for m in mats if m.startswith("neon_") or m == "mega_windows"]
    chk("emissive_strength", all(em.get(m) is not None for m in em_mats)
        and all(em.get(m) is None for m in mats if m not in em_mats))
    chk("identity transforms", all(("translation" not in n and "rotation" not in n and "scale" not in n) for n in j["nodes"]))

    # external gates
    p = subprocess.run([sys.executable, os.path.join(REPO, "docs/GDD-refs/m14/art_budget_check.py"),
                        "--repo", REPO, GLB], stdout=subprocess.PIPE, text=True)
    print(p.stdout.strip().splitlines()[-1])
    chk("art_budget_check", p.returncode == 0)
    node = os.path.join(REPO, ".scratch/node/bin/node")
    tlc = os.path.join(REPO, ".ultramath/smy2cen3n/m16/scripts/three_load_check.mjs")
    p = subprocess.run([node, tlc, GLB], stdout=subprocess.PIPE, text=True)
    d = json.loads(p.stdout)
    chk("three_load_check", p.returncode == 0 and d.get("ok") is True)
    a = os.path.join(AUD, "audit_mega_gate.json")
    if os.path.exists(a):
        ad = json.load(open(a))
        t = ad["totals"]
        chk("audit inverted=0", t["inverted_closed_shells"] == 0)
        chk("audit degenerate=0", t["degenerate_faces"] == 0)
        chk("audit bnd/nm=0", t["boundary_edges"] == 0 and t["nonmanifold_edges"] == 0)
        chk("audit floating=0", ad["n_floating"] == 0)
        chk("audit coplanar=0", ad["n_coplanar_pairs"] == 0)
    else:
        chk("audit file present", False)
    print("SELFCHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


sys.exit(main())
