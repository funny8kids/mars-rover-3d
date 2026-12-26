#!/usr/bin/env python3
# m12 (R11) -- machine-readable copy of the official art_budget_check verdict for
# out/mega_festival_kit.glb -> audits/art_budget.json (same limits / classifier as
# docs/GDD-refs/m14/art_budget_check.py, imported read-only).
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
GLB = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(HERE, "..", "out", "mega_festival_kit.glb")
OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, "..", "audits", "art_budget.json")

spec = importlib.util.spec_from_file_location("art_budget_check", os.path.join(REPO, "docs", "GDD-refs", "m14", "art_budget_check.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

name = os.path.splitext(os.path.basename(GLB))[0]
s = mod.glb_stats(GLB)
cls, b = mod.classify(name, mod.DEFAULT_BUDGETS)
viol = []
if s["tris"] > b["maxTris"]: viol.append("tris %d>%d" % (s["tris"], b["maxTris"]))
if s["verts"] > b["maxVerts"]: viol.append("verts %d>%d" % (s["verts"], b["maxVerts"]))
if s["kb"] > b["maxKB"]: viol.append("kb %.0f>%d" % (s["kb"], b["maxKB"]))
if s["maxResPx"] > b["maxResPx"]: viol.append("res %d>%d" % (s["maxResPx"], b["maxResPx"]))
if s["mats"] > b["maxMats"]: viol.append("mats %d>%d" % (s["mats"], b["maxMats"]))
if s["imgMB"] > b["maxImgMB"]: viol.append("tex %.1f>%d" % (s["imgMB"], b["maxImgMB"]))
report = {
    "asset": name, "file": GLB, "class": cls, "verdict": "PASS" if not viol else "FAIL",
    "violations": viol,
    "measured": {k: (round(s[k], 2) if isinstance(s[k], float) else s[k]) for k in
                 ("bytes", "kb", "tris", "verts", "images", "imgMB", "maxResPx", "mats")},
    "matNames": s["matNames"],
    "limits": {k: b[k] for k in ("maxTris", "maxVerts", "maxKB", "maxResPx", "maxMats", "maxImgMB")},
    "wp_limits": {"maxTris": 8000, "maxMats": 8, "textures": 0, "nodes": 3},
    "wp_ok": s["tris"] <= 8000 and s["mats"] <= 8 and s["images"] == 0,
    "source": "docs/GDD-refs/m14/art_budget_check.py (imported, not modified)",
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(json.dumps(report, indent=1) + "\n")
print(json.dumps({"asset": name, "class": cls, "verdict": report["verdict"], "wp_ok": report["wp_ok"],
                  "tris": s["tris"], "mats": s["mats"], "kb": round(s["kb"], 1)}))
sys.exit(0 if (not viol and report["wp_ok"]) else 1)
