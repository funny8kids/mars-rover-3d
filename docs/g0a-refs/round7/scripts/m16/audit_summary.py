#!/usr/bin/env python3
"""audit_summary.py — merge the m16 gate snapshot, perf_measured.json and the official
visual_audit.py JSONs (audits/va/audit_<name>.json) into audits/GLB-AUDIT.md."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
OUT = os.path.join(HOME, "audits", "GLB-AUDIT.md")
ORDER = ["mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_skyline", "mega_maglev",
         "mega_holo_ads", "mega_airships", "mega_gate", "mega_refinery"]
MEM = {"mega_spire": "m1", "mega_arcology_a": "m2", "mega_arcology_b": "m3", "mega_skyline": "m4",
       "mega_maglev": "m5", "mega_holo_ads": "m6", "mega_airships": "m7", "mega_gate": "m8", "mega_refinery": "m9"}

def main():
    snap = os.path.join(HOME, "audits", "verify_snapshot.json")
    subprocess.run([sys.executable, os.path.join(HOME, "out", "verify_round7.py"), "--quiet", "--json", snap],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ver = json.load(open(snap, encoding="utf8"))
    perf = json.load(open(os.path.join(HOME, "audits", "perf_measured.json"), encoding="utf8"))
    va = {}
    for n in ORDER:
        p = os.path.join(HOME, "audits", "va", "audit_%s.json" % n)
        if os.path.isfile(p):
            va[n] = json.load(open(p, encoding="utf8"))
    L = []; A = L.append
    A("# GLB-AUDIT — Round 7 nine megacity GLBs (m16 consolidated)")
    A("")
    A("Sources: `out/verify_round7.py --json` (budget = `docs/GDD-refs/m14/art_budget_check.py`, palette, nodes, three_load_check,")
    A("closed shells = all primitives of each mesh node welded at 0.1 mm), `scripts/collect_perf.py` (node-local measurement) and the")
    A("official `.ultramath/smy28e0d8/m2/scripts/visual_audit.py` run by m16 on every member's GLB (`audits/va/audit_<name>.json`).")
    A("")
    A("## Gate (out/verify_round7.py, member mode)")
    A("")
    A("| asset | mem | tris | verts | KB | mats | img / max px | budget | palette | nodes | three_load | closed shells | verdict |")
    A("|---|---|---:|---:|---:|---:|---|---|---|---|---|---|---|")
    for a in ver["assets"]:
        i = a["info"]; c = a["checks"]
        P = lambda k: "PASS" if c[k]["pass_"] else "FAIL"
        A("| %s | %s | %s | %s | %s | %s | %s / %s | %s | %s | %s | %s | %s | **%s** |" % (
            a["asset"], a["member"], i.get("tris", "–"), i.get("verts", "–"), ("%.0f" % i["kb"]) if "kb" in i else "–",
            i.get("mats", "–"), i.get("images", "–"), i.get("maxRes", "–"),
            P("budget"), P("palette"), P("nodes"), P("three_load_check"), P("closed_shells"),
            "PASS" if a["pass_"] else "FAIL"))
    A("")
    A("## Official visual_audit.py (Blender, per-object weld `size*2e-5`)")
    A("")
    A("| asset | tris | bnd | nm | deg | inverted | floating | loose_gap | coplanar pairs | intersecting pairs | bbox y (m) |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for n in ORDER:
        j = va.get(n)
        if not j: A("| %s | – | – | – | – | – | – | – | – | – | – |" % n); continue
        t = j["totals"]
        A("| %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %.1f .. %.1f |" % (
            n, t["tris"], t["boundary_edges"], t["nonmanifold_edges"], t["degenerate_faces"], t["inverted_closed_shells"],
            j["n_floating"], j["n_loose_gap"], j["n_coplanar_pairs"], j["n_intersecting_object_pairs"],
            j["bbox_min"][2], j["bbox_max"][2]))
    A("")
    A("## audit_double_sided forecast (per-primitive, what `tools/audit_double_sided.mjs` will classify)")
    A("")
    A("The repo tool audits each glTF **primitive** alone; Blender exports split one closed solid across materials")
    A("(side wall in `mega_steel`, caps in `mega_dark`), so those materials look like sheets to it. After copying the GLBs into")
    A("`public/assets`, `node tools/audit_double_sided.mjs --check` will list the missing names below (plus `mega_ads`, `mega_windows`)")
    A("until either `--emit` regenerates `SHEET_MATERIALS` in `src/world/assets.js`, or the builder closes every primitive by itself (as m5/m8 do).")
    A("")
    A("| asset | per-primitive open materials (non-exempt) | node-closed solids | allowed thin sheets |")
    A("|---|---|---|---|")
    fc_union = set()
    for a in ver["assets"]:
        i = a["info"]
        fc = i.get("sheet_forecast", [])
        fc_union |= set(fc)
        A("| %s | %s | %s/%s | %s |" % (a["asset"], ", ".join(fc) or "none", i.get("nodes_closed", "–"), i.get("nodes_total", "–"),
                                        ", ".join(i.get("allowed_sheets", [])) or "none"))
    A("")
    A("Forecast union of names needing `SHEET_MATERIALS`: **%s** (plus mega_ads / mega_windows if their primitives stay open)." % ", ".join(sorted(fc_union)))
    A("")
    A("## Failures / notes")
    A("")
    fails = [a for a in ver["assets"] if not a["pass_"]]
    if not fails:
        A("- no failing asset.")
    for a in fails:
        for k, c in a["checks"].items():
            if not c["pass_"]:
                A("- **%s** `%s`: %s" % (a["asset"], k, c["detail"]))
    for n in ORDER:
        j = va.get(n)
        if not j: continue
        t = j["totals"]
        notes = []
        if t["nonmanifold_edges"]: notes.append("nm=%d" % t["nonmanifold_edges"])
        if j["n_coplanar_pairs"]: notes.append("coplanar pairs=%d (visible %d)" % (j["n_coplanar_pairs"], j["n_coplanar_visible_pairs"]))
        if j["n_intersecting_object_pairs"]: notes.append("intersecting object pairs=%d" % j["n_intersecting_object_pairs"])
        if notes: A("- **%s** visual_audit: %s" % (n, "; ".join(notes)))
    A("")
    A("STATUS: %s" % ("9/9 PASS" if not fails else "%d/9 PASS" % (9 - len(fails))))
    A("")
    open(OUT, "w", encoding="utf8").write("\n".join(L) + "\n")
    print("wrote", OUT, "(%d bytes)" % os.path.getsize(OUT))
    return 0

if __name__ == "__main__":
    sys.exit(main())
