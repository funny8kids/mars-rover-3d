#!/usr/bin/env python3
"""m8 mega_arch — one-shot acceptance summary (budget / palette / nodes / emissive / closed shells / audit / load).
Run from anywhere:  python3 .ultramath/smy2ic203/m8/scripts/selfcheck.py"""
import hashlib, json, os, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "out"))
AUD = os.path.abspath(os.path.join(HERE, "..", "audits"))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MEMBER, "..", "..", ".."))
GLB = os.path.join(OUT, "mega_arch.glb")
PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red", "mega_windows", "mega_ads"]
NODES = ["arch_assembly"]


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
    imgs = []
    for im in j.get("images", []):
        bv = j["bufferViews"][im["bufferView"]]
        imgs.append((im.get("mimeType"), bv["byteLength"]))
    r = dict(glb=GLB, bytes=len(data), kb=round(len(data) / 1024.0, 1), tris=tris, verts=verts,
             meshes=len(j["meshes"]), primitives=sum(len(m["primitives"]) for m in j["meshes"]),
             nodes=names, materials=mats,
             emissiveStrength={k: v for k, v in em.items() if v is not None},
             images=imgs, sha256=hashlib.sha256(data).hexdigest())
    print("GLB", json.dumps(r, indent=1))

    def chk(name, cond):
        nonlocal ok
        print("  %-24s %s" % (name, "PASS" if cond else "FAIL"))
        ok = ok and bool(cond)

    print("GATES:")
    chk("budget (prop_kit)", tris <= 25000 and verts <= 30000 and len(data) <= 3072 * 1024
        and len(mats) <= 12 and sum(b for _, b in imgs) <= 6 * 1024 * 1024)
    chk("palette subset<=12", set(mats) <= set(PALETTE) and len(mats) <= 12 and "mega_ads" not in mats)
    chk("single node", names == NODES and len(j["meshes"]) == 1)
    chk("identity transform", all(("translation" not in n and "rotation" not in n and "scale" not in n)
                                  for n in j["nodes"]))
    em_mats = [m for m in mats if m.startswith("neon_") or m == "mega_windows"]
    chk("emissive_strength", all(em.get(m) is not None for m in em_mats)
        and all(em.get(m) is None for m in mats if m not in em_mats))
    chk("uv+normal on every prim", all("TEXCOORD_0" in p["attributes"] and "NORMAL" in p["attributes"]
                                       for m in j["meshes"] for p in m["primitives"]))
    chk("one 512px atlas image", len(imgs) == 1 and imgs[0][1] < 30000)

    # external gates
    p = subprocess.run([sys.executable, os.path.join(REPO, "docs/GDD-refs/m14/art_budget_check.py"),
                        "--repo", REPO, GLB], stdout=subprocess.PIPE, text=True)
    print(" ", p.stdout.strip().splitlines()[-1])
    chk("art_budget_check", p.returncode == 0)
    node = os.path.join(REPO, ".scratch/node/bin/node")
    tlc = os.path.join(REPO, ".ultramath/smy2cen3n/m16/scripts/three_load_check.mjs")
    p = subprocess.run([node, tlc, GLB], stdout=subprocess.PIPE, text=True)
    d = json.loads(p.stdout)
    rl = d["files"][GLB]
    chk("three_load_check", p.returncode == 0 and d.get("ok") is True and rl["nodeCount"] == 1)
    print("  three_load: meshObjects(primitives)=%d nodes=%d tris=%d verts=%d mats=%d" % (rl["meshes"], rl["nodeCount"], rl["tris"], rl["verts"], len(rl["materials"])))
    a = os.path.join(AUD, "audit_mega_arch.json")
    if os.path.exists(a):
        ad = json.load(open(a))
        t = ad["totals"]
        chk("audit inverted=0", t["inverted_closed_shells"] == 0)
        chk("audit degenerate=0", t["degenerate_faces"] == 0)
        chk("audit bnd/nm=0 (closed shells)", t["boundary_edges"] == 0 and t["nonmanifold_edges"] == 0)
        chk("audit floating=0", ad["n_floating"] == 0 and ad["n_enclosed"] == 0)
        chk("audit coplanar=0", ad["n_coplanar_pairs"] == 0)
        chk("audit inter=0", ad["n_intersecting_object_pairs"] == 0)
        print("  audit: tris=%d bnd=%d nm=%d deg=%d inv=%d float=%d copl=%d z=[%.1f,%.1f]" % (
            t["tris"], t["boundary_edges"], t["nonmanifold_edges"], t["degenerate_faces"],
            t["inverted_closed_shells"], ad["n_floating"], ad["n_coplanar_pairs"],
            ad["ground"]["zmin"], ad["ground"]["zmax"]))
    else:
        chk("audit file present", False)
    print("SELFCHECK", "PASS" if ok else "FAIL")
    return 0 if ok else 1


sys.exit(main())
