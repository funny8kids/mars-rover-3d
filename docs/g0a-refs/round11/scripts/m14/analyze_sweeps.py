#!/usr/bin/env python3
"""analyze_sweeps.py — turn previews/sw_*.json into audits/sweep_stats.json + printed tables.

For every sweep: PNG stats via m13 stats10 (the official ruler), the in-page baseline row and
every variant row, and the delta vs the in-page baseline.  The in-page readback is the canvas
frame (no DOM overlay), so the PNG baseline differs from the in-page baseline by the photo-mode
DOM pill (#photo-ui .photo-tip at the top, #photo-share bottom-right); the delta column is the
lever's effect and pred_png = PNG baseline + delta is the projected official-ruler number.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, "../../.."))
sys.path.insert(0, os.path.join(REPO, ".ultramath/smy30sq63/m13/out"))
import stats10  # noqa: E402

def discover():
    import glob
    out = {}
    for sp in sorted(glob.glob(os.path.join(ROOT, "audits", "specs", "sw*.json"))):
        name = os.path.basename(sp)[:-5]
        spec = json.load(open(sp))
        view = None
        for a in spec.get("shot_args", []):
            if a.startswith("--view="):
                view = a.split("=", 1)[1]
        if view and os.path.exists(os.path.join(ROOT, "previews", name + ".json")):
            out[name] = view
    return out
KEYS = ["mean", "median", "top", "mid", "bot", "tbr", "blue_red_ratio", "clip_any_pct", "dark_pct",
        "cyan_pct", "magenta_pct", "amber_pct", "neon_pct", "hbar_share_pct", "hbar_mean_thick", "hbar_max_thick"]


def png_row(p):
    s = stats10.image_stats(p)
    return {"mean": s["mean"], "median": s["median"], "top": s["bands"]["top"]["mean"],
            "mid": s["bands"]["mid"]["mean"], "bot": s["bands"]["bottom"]["mean"],
            "tbr": s["band_ratios"]["top_over_bottom"], "blue_red_ratio": s["blue_red_ratio"],
            "clip_any_pct": s["clip_any_pct"], "clip_pct": s["clip_pct"], "dark_pct": s["dark_pct"],
            "cyan_pct": s["cyan"]["pct"], "magenta_pct": s["magenta"]["pct"], "amber_pct": s["amber"]["pct"],
            "neon_pct": s["neon"]["pct"], "hbar_share_pct": s["hbar"]["share_pct"],
            "hbar_mean_thick": s["hbar"]["mean_thick_px"], "hbar_max_thick": s["hbar"]["max_thick_px"]}


def main():
    out = {}
    for name, view in discover().items():
        jp = os.path.join(ROOT, "previews", name + ".json")
        if not os.path.exists(jp):
            continue
        j = json.load(open(jp))
        ev = j["info"]["evals"]
        fin = [e["value"] for e in ev if e["label"].endswith("finish.js")]
        if not fin:
            print("no finish for", name); continue
        fin = fin[0]
        res = fin["results"]
        base = res[0]
        assert base["name"] == "__base__"
        png = png_row(os.path.join(ROOT, "previews", name + ".png"))
        entry = {
            "view": view, "png": png, "inpage_base": {k: base[k] for k in KEYS},
            "meta": {"elapsed0": fin["meta"]["elapsed0"], "orig": fin["meta"]["orig"],
                     "mgInfo": {g: [{"n": x["n"], "ei": x["ei"], "map": x["map"]} for x in v]
                                for g, v in fin["meta"]["mgInfo"].items()},
                     "holo": fin["meta"]["holo"]},
            "variants": {},
        }
        for r in res[1:]:
            row = {k: r[k] for k in KEYS if k in r}
            row["delta"] = {k: round(r[k] - base[k], 4) for k in KEYS if k in r}
            if "diffVsBase" in r:
                row["diffVsBase"] = r["diffVsBase"]
            row["ms"] = r.get("ms")
            entry["variants"][r["name"]] = row
        out[name] = entry
        # print table
        print(f"\n=== {name} ({view}): PNG mean {png['mean']:.3f} med {png['median']:.3f} top {png['top']:.2f} "
              f"bot {png['bot']:.2f} T/B {png['tbr']:.3f} B/R {png['blue_red_ratio']:.3f} clipany {png['clip_any_pct']:.3f} "
              f"hbar {png['hbar_share_pct']:.3f}/{png['hbar_mean_thick']:.2f}")
        print(f"    canvas base: mean {base['mean']:.3f} med {base['median']:.3f} top {base['top']:.2f} mid {base['mid']:.2f} "
              f"bot {base['bot']:.2f} T/B {base['tbr']:.3f} B/R {base['blue_red_ratio']:.3f} clipany {base['clip_any_pct']:.3f}")
        print(f"    {'variant':14s} {'dMean':>7s} {'dMed':>7s} {'dTop':>7s} {'dMid':>6s} {'dBot':>6s} {'T/B':>6s} {'B/R':>6s} "
              f"{'dT/B':>6s} {'dB/R':>6s} {'clipA':>6s} {'cyan':>6s} {'mag':>5s} {'hbar%':>6s} {'thk':>5s}")
        for vn, r in entry["variants"].items():
            d = r["delta"]
            print(f"    {vn:14s} {d.get('mean',0):+7.2f} {d.get('median',0):+7.2f} {d.get('top',0):+7.2f} "
                  f"{d.get('mid',0):+6.2f} {d.get('bot',0):+6.2f} {r['tbr']:6.3f} {r['blue_red_ratio']:6.3f} "
                  f"{d.get('tbr',0):+6.3f} {d.get('blue_red_ratio',0):+6.3f} {r['clip_any_pct']:6.3f} "
                  f"{r['cyan_pct']:6.2f} {r['magenta_pct']:5.2f} {r['hbar_share_pct']:6.3f} {r['hbar_mean_thick']:5.2f}")
    outp = os.path.join(ROOT, "audits", "sweep_stats.json")
    json.dump(out, open(outp, "w", encoding="utf-8"), indent=1)
    print("\nwrote", outp)


if __name__ == "__main__":
    main()
