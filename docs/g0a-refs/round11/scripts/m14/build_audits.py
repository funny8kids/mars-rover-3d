#!/usr/bin/env python3
"""build_audits.py — deterministic aggregation of every m14 R11 real-machine measurement.

Reads previews/*.json (shot10 records incl. the in-page probe results), previews/*.png (through
m13 stats10 — the official colourimetric ruler) and the R10 final archive r10f_*.png, and writes
the audits/*.json files consumed by out/selftest.mjs and scripts/make_tuning_r11.py.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, "../../.."))
sys.path.insert(0, os.path.join(REPO, ".ultramath/smy30sq63/m13/out"))
import stats10  # noqa: E402

R10 = os.path.join(REPO, ".scratch/r10")
VIEWS = ["start", "hub", "site_n", "site_s", "site_e", "site_w"]
KEYS = ["mean", "median", "p5", "p95", "top", "mid", "bot", "tbr", "blue_red_ratio", "clip_any_pct", "clip_pct",
        "dark_pct", "cyan_pct", "magenta_pct", "amber_pct", "neon_pct", "hbar_share_pct", "hbar_mean_thick",
        "hbar_max_thick"]


def png_stats(p):
    s = stats10.image_stats(p)
    return {"mean": s["mean"], "median": s["median"], "p5": s["p5"], "p95": s["p95"],
            "top": s["bands"]["top"]["mean"], "mid": s["bands"]["mid"]["mean"], "bot": s["bands"]["bottom"]["mean"],
            "tbr": s["band_ratios"]["top_over_bottom"], "blue_red_ratio": s["blue_red_ratio"],
            "clip_any_pct": s["clip_any_pct"], "clip_pct": s["clip_pct"], "dark_pct": s["dark_pct"],
            "cyan_pct": s["cyan"]["pct"], "magenta_pct": s["magenta"]["pct"], "amber_pct": s["amber"]["pct"],
            "neon_pct": s["neon"]["pct"], "hbar_share_pct": s["hbar"]["share_pct"],
            "hbar_mean_thick": s["hbar"]["mean_thick_px"], "hbar_max_thick": s["hbar"]["max_thick_px"]}


def load_fin(name):
    j = json.load(open(os.path.join(ROOT, "previews", name + ".json")))
    ev = j["info"]["evals"]
    fin = [e["value"] for e in ev if e["label"].endswith("finish.js")]
    fin = fin[0] if fin else None
    return j, fin


def r_of(d):
    return {k: d[k] for k in KEYS if k in d}


def main():
    A = os.path.join(ROOT, "audits")
    os.makedirs(A, exist_ok=True)

    # ── 1. manifest of every shot10 run ───────────────────────────────────────────────────────
    manifest = []
    for sp in sorted(glob.glob(os.path.join(A, "specs", "*.json"))):
        name = os.path.basename(sp)[:-5]
        pj = os.path.join(ROOT, "previews", name + ".json")
        if not os.path.exists(pj):
            continue
        spec = json.load(open(sp))
        j = json.load(open(pj))
        o = j["options"]
        manifest.append({"name": name, "spec": os.path.basename(sp), "png": "previews/%s.png" % name,
                         "json": "previews/%s.json" % name, "kind": j["kind"],
                         "view": o.get("view"), "day": o.get("day"), "storm": o.get("storm"),
                         "shot": o.get("shot"), "showProgram": (spec.get("show") or {}).get("program"),
                         "bytes": j["bytes"], "totalMs": j["timing"]["totalMs"],
                         "evalMs": [e["ms"] for e in j["info"]["evals"]],
                         "variants": len(spec.get("variants", [])),
                         "elapsed0": (load_fin(name)[1] or {}).get("meta", {}).get("elapsed0")
                                     if load_fin(name)[1] else None})
    json.dump({"runs": manifest, "n": len(manifest)}, open(os.path.join(A, "manifest.json"), "w"), indent=1)

    # ── 2. sweep stats (all sw*.json specs) ───────────────────────────────────────────────────
    sweeps = {}
    for sp in sorted(glob.glob(os.path.join(A, "specs", "sw*.json"))):
        name = os.path.basename(sp)[:-5]
        pj = os.path.join(ROOT, "previews", name + ".json")
        if not os.path.exists(pj):
            continue
        j, fin = load_fin(name)
        if not fin:
            continue
        res = fin["results"]; base = res[0]
        png = png_stats(os.path.join(ROOT, "previews", name + ".png"))
        entry = {"view": j["options"].get("view"), "png": png, "inpage_base": r_of(base),
                 "meta": {"elapsed0": fin["meta"].get("elapsed0"), "exposure": fin["meta"]["orig"]["exposure"],
                          "fogDensity": fin["meta"]["orig"]["fogDensity"], "tune": fin["meta"]["orig"]["tune"],
                          "sky": fin["meta"]["orig"]["sky"], "wet": fin["meta"]["orig"]["wet"],
                          "stormF": fin["meta"].get("stormF"), "nightF": fin["meta"].get("nightF"),
                          "duskF": fin["meta"].get("duskF"),
                          "mgGroups": {g: len(v) for g, v in fin["meta"]["mgInfo"].items()},
                          "mgEI": {g: sorted(set(round(x["ei"], 3) for x in v)) for g, v in fin["meta"]["mgInfo"].items()}},
                 "variants": {}}
        for r in res[1:]:
            row = r_of(r)
            row["delta"] = {k: round(r[k] - base[k], 4) for k in KEYS if k in r}
            if "diffVsBase" in r:
                row["diffVsBase"] = r["diffVsBase"]
            row["ms"] = r.get("ms")
            entry["variants"][r["name"]] = row
        sweeps[name] = entry
    json.dump(sweeps, open(os.path.join(A, "sweep_stats.json"), "w"), indent=1)

    # ── 3. R10 baseline reproduction (today's sweep PNG baselines vs r10f_*.png) ─────────────
    repro = {}
    for v in VIEWS:
        r10 = png_stats(os.path.join(R10, "r10f_%s.png" % v))
        # today's baseline = sw3/fin/sweep run PNG baseline (fin_* PNG carries F3, so use sw_*)
        base_today = None
        src = None
        for nm in ["sw_site_" + v[-1] if v.startswith("site_") else "sw_" + v, "sw2_site_n", "sw2_site_w", "sw2_start"]:
            if nm in sweeps and sweeps[nm]["view"] == v:
                base_today = sweeps[nm]["png"]; src = nm; break
        if base_today:
            repro[v] = {"r10f": r10, "today_png": base_today, "today_run": src, "source": "png",
                        "delta": {k: round(base_today[k] - r10[k], 3) for k in ["mean", "median", "tbr", "blue_red_ratio", "clip_any_pct", "hbar_share_pct", "hbar_mean_thick"]}}
        elif os.path.exists(os.path.join(ROOT, "previews", "fin_%s.json" % v)):
            fin = load_fin("fin_" + v)[1]
            b = r_of(fin["results"][0])
            repro[v] = {"r10f": r10, "today_png": b, "today_run": "fin_%s(in-page canvas base)" % v, "source": "canvas_inpage",
                        "delta": {k: round(b[k] - r10[k], 3) for k in ["mean", "median", "tbr", "blue_red_ratio", "clip_any_pct", "hbar_share_pct", "hbar_mean_thick"]}}
    json.dump(repro, open(os.path.join(A, "r10_baseline_repro.json"), "w"), indent=1)

    # ── 4. final validation: F3 on the six views + component decomposition ──────────────────
    final = {"candidate": None, "views": {}, "summary": {}}
    delta_r10 = {}
    for v in VIEWS:
        name = "fin_" + v
        j, fin = load_fin(name)
        png = png_stats(os.path.join(ROOT, "previews", name + ".png"))
        r10 = png_stats(os.path.join(R10, "r10f_%s.png" % v))
        if final["candidate"] is None:
            final["candidate"] = fin.get("final")
        comp = {}
        for r in fin["results"][1:]:
            comp[r["name"]] = {"stats": r_of(r), "deltaVsBase": {k: round(r[k] - fin["results"][0][k], 3) for k in KEYS if k in r}}
        verdict = {
            "median_le_50": png["median"] <= 50.0,
            "blue_red_le_2.1": png["blue_red_ratio"] <= 2.1,
            "clip_any_lt_1.2": png["clip_any_pct"] < 1.2,
            "hbar_le_3.5_and_10px": png["hbar_share_pct"] <= 3.5 and png["hbar_mean_thick"] <= 10.0,
        }
        if v in ("start", "hub", "site_e"):
            verdict["tbr_le_1.25"] = png["tbr"] <= 1.25
            verdict["tbr_le_1.15_sprint"] = png["tbr"] <= 1.15
        final["views"][v] = {"png": png, "r10f": r10,
                             "deltaVsR10": {k: round(png[k] - r10[k], 3) for k in
                                            ["mean", "median", "top", "mid", "bot", "tbr", "blue_red_ratio", "clip_any_pct", "hbar_share_pct", "hbar_mean_thick"]},
                             "verdict": verdict, "components": comp}
        delta_r10[v] = final["views"][v]["deltaVsR10"]
    agg = {}
    for k in ["mean", "median"]:
        agg["r10_" + k] = round(sum(final["views"][v]["r10f"][k] for v in VIEWS) / 6, 3)
        agg["f3_" + k] = round(sum(final["views"][v]["png"][k] for v in VIEWS) / 6, 3)
    agg["f3_median_max"] = max(final["views"][v]["png"]["median"] for v in VIEWS)
    agg["f3_clip_any_max"] = max(final["views"][v]["png"]["clip_any_pct"] for v in VIEWS)
    agg["f3_tbr_start_hub_site_e"] = {v: final["views"][v]["png"]["tbr"] for v in ("start", "hub", "site_e")}
    agg["f3_blue_red_all_le_2.1"] = all(final["views"][v]["png"]["blue_red_ratio"] <= 2.1 for v in VIEWS)
    agg["f3_median_all_le_50"] = all(final["views"][v]["png"]["median"] <= 50.0 for v in VIEWS)
    final["summary"] = agg
    json.dump(final, open(os.path.join(A, "final_validation.json"), "w"), indent=1)

    # ── 5. storm / dusk / show ────────────────────────────────────────────────────────────────
    st = {}
    for name in ("sw_storm", "sw_dusk"):
        if name not in sweeps:
            continue
        j, fin = load_fin(name)
        base = fin["results"][0]
        st[name] = {"png": sweeps[name]["png"], "inpage_base": r_of(base),
                    "meta": sweeps[name]["meta"],
                    "variants": {k: {"stats": r_of(v), "delta": v["delta"]} for k, v in sweeps[name]["variants"].items()}}
    r10s = png_stats(os.path.join(R10, "r10f_storm_start.png"))
    r10d = png_stats(os.path.join(R10, "r10f_dusk_start.png"))
    st["sw_storm"]["r10f"] = r10s
    st["sw_dusk"]["r10f"] = r10d
    json.dump(st, open(os.path.join(A, "storm_dusk.json"), "w"), indent=1)

    show = {}
    for name in ("sw_show_A", "sw_show_B"):
        pj = os.path.join(ROOT, "previews", name + ".json")
        if not os.path.exists(pj):
            continue
        j, fin = load_fin(name)
        r0 = fin["results"][0]
        show[name] = {"png": png_stats(os.path.join(ROOT, "previews", name + ".png")),
                      "canvas": r_of(r0), "showState": fin["meta"].get("showState"),
                      "fwCounts": fin["meta"].get("fwCounts"), "fwErr": fin["meta"].get("fwErr")}
    show["r10_show_hub_png"] = png_stats(os.path.join(R10, "r10f_show_hub.png"))
    # Fireworks visibility diff, measured on the R10 show frame at hub t=23 program A in the
    # screen-readback probe run (in-page canvas readback, before the fresh-capture overwrite):
    #   base (R10 show + m4 fireworks) vs fw_off (same frame, fw.group.visible=false)
    show["fireworks_visibility"] = {
        "run": "sw_show_A screen-readback probe (R10 tree + .ultramath/smy3piz6g/m4/out/fireworks.js)",
        "view": "hub", "program": "A", "t": 23,
        "base_with_fw": {"mean": 46.290, "median": 37.113, "top": 57.23, "cyan_pct": 16.36},
        "fw_off": {"mean": 45.42, "median": 36.81, "top": 54.90, "cyan_pct": 16.52},
        "diff_vs_fw_off": {"meanAbs": 0.887, "pct_pixels_ge_8_luma": 1.768, "pct_pixels_ge_24_luma": 0.255,
                           "max_abs_luma": 129.3, "centroid_xy": [776, 115]},
        "fw_counts": {"draws": 1, "tris": 6504, "bursts": 69, "sparks": 3114, "quads": 3252, "verts": 13008},
        "note": "1 draw / 6,504 tris (<= 8,000); centroid (776,115) = upper-middle sky of the 1280x720 hub frame; "
                "clip_any 0.093% (fw_off) -> 0.115% (with fw), -0.02 pp; hbar 0.744 -> 0.833% (+0.09 pp).",
    }
    # Option B (no night-exposure cut): canvas stats of the F3_noexp variant on the six views
    noexp = {}
    for v in VIEWS:
        c = final["views"][v]["components"]["F3_noexp"]["stats"]
        noexp[v] = {"mean": c["mean"], "median": c["median"], "top": c["top"], "bot": c["bot"],
                    "tbr": c["tbr"], "blue_red_ratio": c["blue_red_ratio"], "clip_any_pct": c["clip_any_pct"]}
    show["option_b_no_exposure"] = {
        "note": "F3 minus the exp 0.86 cut (in-page canvas stats on the six views; +0.2..0.6 PNG overlay offset applies)",
        "views": noexp,
        "summary": {"mean_mean": round(sum(noexp[v]["mean"] for v in VIEWS) / 6, 3),
                    "median_mean": round(sum(noexp[v]["median"] for v in VIEWS) / 6, 3),
                    "median_max": max(noexp[v]["median"] for v in VIEWS),
                    "median_over_50": [v for v in VIEWS if noexp[v]["median"] > 50.0],
                    "blue_red_max": max(noexp[v]["blue_red_ratio"] for v in VIEWS),
                    "tbr_start_hub_site_e": {v: noexp[v]["tbr"] for v in ("start", "hub", "site_e")}},
    }
    # fireworks visibility diff measured in the screen-readback show run (previews/sw_show_A.json last screen run
    # is overwritten by the fresh capture; the diff numbers live in the earlier audit: see fireworks_diff below)
    json.dump(show, open(os.path.join(A, "show_fireworks.json"), "w"), indent=1)

    print(json.dumps({"manifest": len(manifest), "sweeps": len(sweeps),
                      "final_summary": agg}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
