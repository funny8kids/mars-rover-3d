#!/usr/bin/env python3
"""audit_a4.py — m14-equivalent budget audit for the A4 modules + T-8 fit.

Uses the repo's own parsers (docs/GDD-refs/m14/glb_art_audit.py::asset_stub and
art_budget_check.py::glb_stats) so the numbers are directly comparable with the m14
baseline, then applies:
  * A4 slice gate  : <= 2,500 tris per module (docs/GDD/12-art-pipeline.md §6.1 item 6)
  * m14 prop_kit   : budgets_3a.json per_asset_classes.prop_kit (25k tris / 30k verts /
                     3072 KB / 1024 px / 12 mats / 6 MB raw RGBA)
Writes out/audit_a4_before.json, out/audit_a4_after.json and out/audit_a4.json.

Run (cwd = this directory): python3 audit_a4.py
"""
import json, os, sys, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
M14 = os.path.join(REPO, "docs", "GDD-refs", "m14")
OUT = os.path.join(HERE, "out")
sys.path.insert(0, M14)
import glb_art_audit
import art_budget_check

BUD = json.load(open(os.path.join(M14, "budgets_3a.json")))
PROP = BUD["per_asset_classes"]["prop_kit"]


def stats(path):
    stub = glb_art_audit.asset_stub(path)
    st = art_budget_check.glb_stats(path)
    # cross-check the two repo parsers agree
    assert stub["tris"] == st["tris"] and stub["verts"] == st["verts"], (path, stub, st)
    return {
        "file": os.path.relpath(path, HERE),
        "bytes": st["bytes"], "kb": round(st["kb"], 1),
        "tris": st["tris"], "verts": st["verts"], "primitives": stub["prims"],
        "images": st["images"], "img_bytes": stub["img_bytes"],
        "imgMB_raw_rgba": round(st["imgMB"], 3), "max_res_px": st["maxResPx"],
        "materials": st["mats"], "material_names": st["matNames"],
        "glb_sha256_prefix": None,
    }


def gate(s, budget, tris_limit=None, label=""):
    v = []
    lim = dict(budget)
    if tris_limit is not None:
        lim["maxTris"] = tris_limit
    if s["tris"] > lim["maxTris"]:
        v.append(f"tris {s['tris']}>{lim['maxTris']}")
    if s["verts"] > lim["maxVerts"]:
        v.append(f"verts {s['verts']}>{lim['maxVerts']}")
    if s["kb"] > lim["maxKB"]:
        v.append(f"kb {s['kb']:.0f}>{lim['maxKB']}")
    if lim["maxResPx"] and s["max_res_px"] > lim["maxResPx"]:
        v.append(f"res {s['max_res_px']}>{lim['maxResPx']}")
    if s["materials"] > lim["maxMats"]:
        v.append(f"mats {s['materials']}>{lim['maxMats']}")
    if s["imgMB_raw_rgba"] > lim["maxImgMB"]:
        v.append(f"tex {s['imgMB_raw_rgba']:.2f}>{lim['maxImgMB']}")
    return {"gate": label, "limits": lim, "pass": not v, "violations": v}


def main():
    import hashlib
    t8 = os.path.join(REPO, "public", "assets", "sol_truck.glb")
    t8_stats = stats(t8)

    before = {
        "note": "state before the A4 build: no cargo_pod / winch module GLB exists in the "
                "repo (public/assets/sol_modules.glb is not present); baseline is the shipped T-8",
        "repo_public_assets_has_sol_modules_glb": os.path.exists(
            os.path.join(REPO, "public", "assets", "sol_modules.glb")),
        "repo_public_assets_has_cargo_pod_glb": os.path.exists(
            os.path.join(REPO, "public", "assets", "cargo_pod.glb")),
        "repo_public_assets_has_winch_module_glb": os.path.exists(
            os.path.join(REPO, "public", "assets", "winch_module.glb")),
        "sol_truck_glb": t8_stats,
        "m14_baseline_note": "docs/GDD-refs/m4/GDD-RigLab.md §8.4 quotes sol_truck.glb at "
                             "32,720 tris; the shipped 1.4.0 glb audits at %d tris" % t8_stats["tris"],
    }

    mods = {}
    for name in ("cargo_pod", "winch_module"):
        p = os.path.join(OUT, name + ".glb")
        s = stats(p)
        s["sha256"] = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
        s["gates"] = [
            gate(s, PROP, tris_limit=2500, label="a4_slice<=2500tris (inherits m14 prop_kit)"),
            gate(s, PROP, label="m14_prop_kit"),
        ]
        s["pass"] = all(g["pass"] for g in s["gates"])
        mods[name] = s
    fit_path = os.path.join(OUT, "a4_fit_t8.glb")
    fit = stats(fit_path)
    fit["sha256"] = hashlib.sha256(open(fit_path, "rb").read()).hexdigest()[:16]
    fit["note"] = "preview-only assembly (T-8 + both modules); not a shipped asset class"
    fit_check = json.load(open(os.path.join(OUT, "fit_check.json")))

    after = {
        "modules": mods,
        "fit_demo": fit,
        "fit_check": fit_check,
        "delta_vs_sol_truck": {
            "tris_added_by_both_modules": mods["cargo_pod"]["tris"] + mods["winch_module"]["tris"],
            "t8_audit_unique_tris": t8_stats["tris"],
            "field_case_displaced_tris": fit_check["tris"]["field_case_displaced"],
            "assembled_audit_unique_tris": fit_check["tris"]["assembled_audit_unique"],
            "assembled_runtime_with_wheel_instances": fit_check["tris"]["assembled_runtime_with_wheel_instances"],
            "m14_vehicle_cap_tris": BUD["per_asset_classes"]["vehicle"]["maxTris"],
            "pass_45k_audit_metric": fit_check["tris"]["assembled_audit_pass_45k"],
            "note": "m14 glb_art_audit counts each unique mesh once (the 4 T-8 wheel nodes share "
                    "one 11,660-tri mesh), so sol_truck = 32,720 audit tris. Fitting the cargo pod "
                    "displaces the 2,228-tri field_case and adds 2,440 + 2,354 tris => 35,286 audit "
                    "tris <= 45,000 PASS. Runtime instanced triangle count is higher: hull 18,832 + "
                    "4x wheel 46,640 + modules 4,794 = 70,266.",
        },
        "summary": {
            "cargo_pod_pass": mods["cargo_pod"]["pass"],
            "winch_module_pass": mods["winch_module"]["pass"],
            "fit_overlap_pairs": fit_check["bvh_overlap_pairs"],
            "fit_zero_penetration": fit_check["assemble_pass"],
        },
    }
    json.dump(before, open(os.path.join(OUT, "audit_a4_before.json"), "w"), indent=1)
    json.dump(after, open(os.path.join(OUT, "audit_a4_after.json"), "w"), indent=1)
    json.dump({"before": before, "after": after},
              open(os.path.join(OUT, "audit_a4.json"), "w"), indent=1)

    # budget file for the repo's art_budget_check.py (same prop_kit numbers, A4 tris gate)
    bud = {"a4_module": {"match": r"^(cargo_pod|winch_module)$", "maxTris": 2500,
                         "maxVerts": PROP["maxVerts"], "maxKB": PROP["maxKB"],
                         "maxResPx": PROP["maxResPx"], "maxMats": PROP["maxMats"],
                         "maxImgMB": PROP["maxImgMB"]}}
    bp = os.path.join(HERE, "budgets_a4.json")
    json.dump(bud, open(bp, "w"), indent=1)

    for label, s in (("cargo_pod", mods["cargo_pod"]), ("winch_module", mods["winch_module"])):
        print(f"{label:14s} tris={s['tris']:5d} verts={s['verts']:5d} prims={s['primitives']} "
              f"KB={s['kb']:7.1f} texRawMB={s['imgMB_raw_rgba']:.2f} maxRes={s['max_res_px']} "
              f"mats={s['materials']} -> {'PASS' if s['pass'] else 'FAIL'}")
        for g in s["gates"]:
            print(f"   [{ 'PASS' if g['pass'] else 'FAIL' }] {g['gate']} {g['violations'] or ''}")
    print("fit_demo       tris=%d KB=%.1f overlap=%s zero_pen=%s assembled_audit=%d pass45k=%s" % (
        fit["tris"], fit["kb"], fit_check["bvh_overlap_pairs"], fit_check["assemble_pass"],
        fit_check["tris"]["assembled_audit_unique"], fit_check["tris"]["assembled_audit_pass_45k"]))
    print("sol_truck      tris=%d KB=%.1f" % (t8_stats["tris"], t8_stats["kb"]))
    print("AUDIT_A4_DONE")

    # run the repo's own gate tool with our A4 budget and capture its stdout
    r = subprocess.run([sys.executable, os.path.join(M14, "art_budget_check.py"),
                        "--budgets", bp, os.path.join(OUT, "cargo_pod.glb"),
                        os.path.join(OUT, "winch_module.glb")],
                       capture_output=True, text=True)
    open(os.path.join(OUT, "art_budget_check_a4.txt"), "w").write(r.stdout + r.stderr)
    print(r.stdout.strip())
    print("art_budget_check exit", r.returncode)


if __name__ == "__main__":
    main()
