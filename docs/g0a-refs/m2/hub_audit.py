#!/usr/bin/env python3
"""hub_audit.py — A1 audit: every prefab GLB and the combined hub shell against the m14
prop_kit class (the default class art_budget_check.py falls back to for a new asset name)
plus the GDD 6.1 P0 #1 specifics (per-module <= 2500 tris, combined <= 8 draws, tex <= 2048).

Usage:  python3 hub_audit.py [--repo <repo-root>] [--out <audit_after.json>]
Also writes audit_before.json (the 51 shipped root GLBs, same metric code path) on --before.
"""
import argparse, glob, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO_DEFAULT, "docs", "GDD-refs", "m14"))
import art_budget_check as ABC  # noqa: E402   (the repo's own gate)

# the gate the new assets fall into in art_budget_check.DEFAULT_BUDGETS (catch-all prop_kit)
GATE = ABC.DEFAULT_BUDGETS["prop_kit"]
GDD61 = {"module_max_tris": 2500, "combined_max_draws": 8, "tex_max_px": 2048}


def stats(path):
    s = ABC.glb_stats(path)
    data = open(path, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    prims = sum(len(m.get("primitives", [])) for m in j.get("meshes", []))
    meshnodes = sum(1 for n in j.get("nodes", []) if "mesh" in n)
    return dict(file=os.path.basename(path), bytes=s["bytes"], kb=round(s["kb"], 1),
                tris=s["tris"], verts=s["verts"], images=s["images"],
                imgMB=round(s["imgMB"], 3), maxResPx=s["maxResPx"], mats=s["mats"],
                matNames=s["matNames"], draws=prims, meshnodes=meshnodes)


def gate(st, extra=None):
    v = []
    if st["tris"] > GATE["maxTris"]: v.append("tris %d>%d" % (st["tris"], GATE["maxTris"]))
    if st["verts"] > GATE["maxVerts"]: v.append("verts %d>%d" % (st["verts"], GATE["maxVerts"]))
    if st["kb"] > GATE["maxKB"]: v.append("kb %.0f>%d" % (st["kb"], GATE["maxKB"]))
    if st["maxResPx"] > GATE["maxResPx"]: v.append("res %d>%d" % (st["maxResPx"], GATE["maxResPx"]))
    if st["mats"] > GATE["maxMats"]: v.append("mats %d>%d" % (st["mats"], GATE["maxMats"]))
    if st["imgMB"] > GATE["maxImgMB"]: v.append("tex %.2f>%d" % (st["imgMB"], GATE["maxImgMB"]))
    if extra: v += extra
    return (not v), v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=REPO_DEFAULT)
    ap.add_argument("--out", default=os.path.join(HERE, "audit_after.json"))
    ap.add_argument("--before", action="store_true")
    a = ap.parse_args()

    outdir = os.path.join(HERE, "out")
    layout = json.load(open(os.path.join(outdir, "hub_layout.json")))
    report = {"gate": dict(class_="prop_kit", **{k: GATE[k] for k in
                        ("maxTris", "maxVerts", "maxKB", "maxResPx", "maxMats", "maxImgMB")}),
              "gdd_6_1": GDD61, "assets": [], "module_checks": [], "combined_checks": {}}

    names = [m["name"] + ".glb" for m in layout["modules"]] + ["hub_shell_v1.glb"]
    all_ok = True
    for fn in names:
        st = stats(os.path.join(outdir, fn))
        ok, v = gate(st)
        mod = next((m for m in layout["modules"] if m["glb"] == fn), None)
        if mod is not None and st["tris"] > GDD61["module_max_tris"]:
            ok = False; v.append("module tris %d>%d" % (st["tris"], GDD61["module_max_tris"]))
        report["assets"].append(dict(**st, ok=ok, violations=v))
        all_ok = all_ok and ok
        print("%-20s tris %6d verts %6d draws %2d mats %d KB %6.0f texMB %5.2f res %4d  %s"
              % (st["file"], st["tris"], st["verts"], st["draws"], st["mats"], st["kb"],
                 st["imgMB"], st["maxResPx"], "PASS" if ok else "FAIL " + "; ".join(v)))

    comb = next(s for s in report["assets"] if s["file"] == "hub_shell_v1.glb")
    chk = {"draws<=8": comb["draws"] <= GDD61["combined_max_draws"],
           "tex<=2048": comb["maxResPx"] <= GDD61["tex_max_px"],
           "one_material_per_draw": comb["draws"] == comb["mats"] == comb["meshnodes"]}
    report["combined_checks"] = chk
    all_ok = all_ok and all(chk.values())
    for m in layout["modules"]:
        st = next(s for s in report["assets"] if s["file"] == m["glb"])
        c = {"name": m["name"], "tris": st["tris"], "le2500": st["tris"] <= GDD61["module_max_tris"],
             "anchor": m["anchor"], "yaw_deg": m["yaw_deg"]}
        report["module_checks"].append(c)
        if not c["le2500"]:
            all_ok = False
    report["all_ok"] = all_ok
    json.dump(report, open(a.out, "w"), indent=1)
    print("\nSUMMARY assets=%d all_ok=%s combined( tris=%d verts=%d draws=%d mats=%d KB=%.0f tex=%.2fMB res=%d )"
          % (len(report["assets"]), all_ok, comb["tris"], comb["verts"], comb["draws"],
             comb["mats"], comb["kb"], comb["imgMB"], comb["maxResPx"]))
    print("checks", chk)
    print("written", a.out)

    if a.before:
        files = sorted(glob.glob(os.path.join(a.repo, "public", "assets", "*.glb")))
        rows = []
        fails = 0
        for f in files:
            nm = os.path.splitext(os.path.basename(f))[0]
            cls, b = ABC.classify(nm, ABC.DEFAULT_BUDGETS)
            st = stats(f)
            s = ABC.glb_stats(f)
            v = []
            if s["tris"] > b["maxTris"]: v.append("tris")
            if s["verts"] > b["maxVerts"]: v.append("verts")
            if s["kb"] > b["maxKB"]: v.append("kb")
            if s["maxResPx"] > b["maxResPx"]: v.append("res")
            if s["mats"] > b["maxMats"]: v.append("mats")
            if s["imgMB"] > b["maxImgMB"]: v.append("tex")
            fails += bool(v)
            rows.append(dict(st, cls=cls, ok=not v, violations=v))
        json.dump({"assets": rows, "total": len(rows), "pass": len(rows) - fails, "fail": fails},
                  open(os.path.join(HERE, "audit_before.json"), "w"), indent=1)
        print("BEFORE library: %d assets, %d pass, %d fail" % (len(rows), len(rows) - fails, fails))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
