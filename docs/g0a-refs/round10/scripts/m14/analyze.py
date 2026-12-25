#!/usr/bin/env python3
"""m14 R10: turn audits/sweep_stats.json + R9 previews into sensitivity tables.

Outputs:
  audits/sensitivity.json   — per-shot full compact stats + deltas vs its R9 baseline + derivatives
  audits/sensitivity.csv    — flat table
  audits/final_vs_r9.json   — final_start/hub/site_e/storm vs R9 baseline + target verdicts
  audits/tb_budget.json     — required ΔT/ΔB to reach T/B<=1.15 at start/hub/site_e
No randomness; deterministic; reads only files in this directory and docs/g0a-refs/round9/previews.
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import m14lib  # noqa: E402
import stats as st  # noqa: E402

R9DIR = os.path.join(m14lib.REPO, "docs/g0a-refs/round9/previews")
AUD = os.path.join(OUT, "audits")

TARGET_R10 = {
    "median_max": 50.0, "median_mean_max": 46.0, "clip_max": 1.2,
    "tb_max": 1.15, "tb_views": ["start", "hub", "site_e"],
    "br_max": 2.10, "hbar_max": 3.5, "hbar_thick_max": 10.0, "storm_median_min": 38.0,
}

# shot -> (baseline view key, lever description, knob value description)
LEVERS = [
    ("s_exp044", "start", "exposure", "M=0.44 (uExposure 0.88; R9 M=0.50)"),
    ("s_exp054", "start", "exposure", "M=0.54 (uExposure 1.08)"),
    ("s_glow070", "start", "uGlowW", "0.70 (R9 0.85)"),
    ("s_glow100", "start", "uGlowW", "1.00 (R9 0.85)"),
    ("h_glow070", "hub", "uGlowW", "0.70 (R9 0.85)"),
    ("s_fogS090", "start", "fogScale", "0.90 (R9 0.977)"),
    ("s_fogS110", "start", "fogScale", "1.10 (R9 0.977)"),
    ("s_fogC065", "start", "fogColorMul", "0.65 (R9 0.85)"),
    ("s_warm1", "start", "warmKey", "keyB 0.78 / hemiB 0.85 (~m1 nightKeyWarm 0.5)"),
    ("s_warm2", "start", "warmKey", "keyB 0.60 / hemiB 0.72 (~m1 nightKeyWarm 1.0)"),
    ("s_fillRatio", "start", "fillRatio", "fillCyan x0.60, fillMag x1.30 (= m1 nightFillWarm 1.0)"),
    ("s_wet020", "start", "wetWetness", "0.20 (R9 0.40)"),
    ("s_wetRefl19", "start", "wetRefl", "1.90 (R9 1.25)"),
    ("s_postS060", "start", "postSplit", "S=0.60"),
    ("s_postS035", "start", "postSplit", "S=0.35"),
    ("storm_lift080", "storm", "stormLift(light-dominant)", "L=0.80 (lights x(1+L*stormF), fog x(1+0.5*L*stormF))"),
    ("final_start", "start", "COMBINED", "M0.44+glow.70+wet.46/refl1.6+keyB.80/hemiB.86+fill.60/1.30+split.55(+stormLiftM1 1.45 unused in clear)"),
    ("final_hub", "hub", "COMBINED", "same as final_start"),
    ("final_site_e", "site_e", "COMBINED", "same as final_start"),
    ("final_storm", "storm", "COMBINED", "same + m1-exact stormLift 1.45"),
]

FIELDS = ["mean", "median", "clip_any_pct", "T", "M", "B", "T/B", "T/M", "B/R", "B/G",
          "sat", "cyan", "magenta", "amber", "hbar", "hbar_thick", "hbar_bright",
          "top20", "horizon", "bottom20", "dark_pct"]


def main():
    S = json.load(open(os.path.join(AUD, "sweep_stats.json")))
    r9 = {v: st.image_stats(os.path.join(R9DIR, "r9_%s.png" % v))
          for v in ["start", "hub", "site_n", "site_s", "site_e", "site_w", "storm", "dusk", "day", "show_hub", "bolt"]}
    json.dump(r9, open(os.path.join(AUD, "r9_baseline_stats.json"), "w"), indent=1)
    c = m14lib.compact
    base = {"start": c(S["s_base"]["full"]), "hub": c(r9["hub"]), "site_e": c(r9["site_e"]),
            "storm": c(r9["storm"]), "site_n": c(r9["site_n"]), "site_w": c(r9["site_w"])}
    # control comparison (s_base vs r9_start)
    ctrl = {}
    for k in FIELDS:
        a, b = c(S["s_base"]["full"])[k], c(r9["start"])[k]
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            ctrl[k] = {"s_base": round(a, 3), "r9_start": round(b, 3), "delta": round(a - b, 3)}

    rows = []
    out = {"targets": TARGET_R10, "baselines": {"s_base": c(S["s_base"]["full"]), **{("r9_" + k): v for k, v in base.items()}},
           "control_s_base_vs_r9_start": ctrl, "shots": {}}
    for name, view, lever, val in LEVERS:
        if name not in S:
            continue
        x = c(S[name]["full"])
        b = base[view]
        deltas = {k: round(x[k] - b[k], 3) for k in FIELDS if isinstance(x.get(k), (int, float)) and isinstance(b.get(k), (int, float))}
        rec = {"name": name, "view": view, "lever": lever, "value": val, "abs": x, "delta": deltas,
               "png": S[name]["png"], "evals": S[name]["evals"]}
        out["shots"][name] = rec
        rows.append({"shot": name, "view": view, "lever": lever, "value": val,
                     **{k: round(x[k], 3) for k in FIELDS if isinstance(x.get(k), (int, float))},
                     **{("d_" + k): deltas[k] for k in deltas}})

    # ---- derivatives (per unit of the native knob, linear fit through the baseline where 2 points exist
    #      else one-sided difference from baseline) ----
    sb = base["start"]
    der = {}
    e44, e54 = c(S["s_exp044"]["full"]), c(S["s_exp054"]["full"])
    der["exposure_mul"] = {
        "d_median_dM": round((e54["median"] - e44["median"]) / 0.10, 2),
        "d_mean_dM": round((e54["mean"] - e44["mean"]) / 0.10, 2),
        "d_TB_dM": round((e54["T/B"] - e44["T/B"]) / 0.10, 4),
        "d_BR_dM": round((e54["B/R"] - e44["B/R"]) / 0.10, 4),
        "d_T_dM": round((e54["T"] - e44["T"]) / 0.10, 2),
        "d_B_dM": round((e54["B"] - e44["B"]) / 0.10, 2),
        "rel_gamma_ln_median": round((__import__("math").log(e54["median"] / e44["median"])) / (__import__("math").log(0.54 / 0.44)), 3),
    }
    g70, g100 = c(S["s_glow070"]["full"]), c(S["s_glow100"]["full"])
    der["uGlowW_start"] = {
        "d_T_dGlow": round((g100["T"] - g70["T"]) / 0.30, 2),
        "d_mean_dGlow": round((g100["mean"] - g70["mean"]) / 0.30, 2),
        "d_TB_dGlow": round((g100["T/B"] - g70["T/B"]) / 0.30, 4),
        "d_B_dGlow": round((g100["B"] - g70["B"]) / 0.30, 2),
    }
    hb, h70 = base["hub"], c(S["h_glow070"]["full"])
    der["uGlowW_hub"] = {
        "d_T_dGlow": round((h70["T"] - hb["T"]) / (0.70 - 0.85), 2),
        "d_mean_dGlow": round((h70["mean"] - hb["mean"]) / (0.70 - 0.85), 2),
        "d_TB_dGlow": round((h70["T/B"] - hb["T/B"]) / (0.70 - 0.85), 4),
    }
    f90, f110 = c(S["s_fogS090"]["full"]), c(S["s_fogS110"]["full"])
    der["fogScale_start"] = {
        "d_mean_dFog": round((f110["mean"] - f90["mean"]) / 0.20, 2),
        "d_T_dFog": round((f110["T"] - f90["T"]) / 0.20, 2),
        "d_TB_dFog": round((f110["T/B"] - f90["T/B"]) / 0.20, 4),
        "d_median_dFog": round((f110["median"] - f90["median"]) / 0.20, 2),
    }
    w1, w2 = c(S["s_warm1"]["full"]), c(S["s_warm2"]["full"])
    der["warmKey_start"] = {"dB/R_warm1": round(w1["B/R"] - sb["B/R"], 3), "dB/R_warm2": round(w2["B/R"] - sb["B/R"], 3),
                            "dcyan_warm1": round(w1["cyan"] - sb["cyan"], 2), "dcyan_warm2": round(w2["cyan"] - sb["cyan"], 2),
                            "dT_B_warm1": round(w1["T/B"] - sb["T/B"], 3), "dT_B_warm2": round(w2["T/B"] - sb["T/B"], 3)}
    fl = c(S["s_fillRatio"]["full"])
    der["fillRatio_start"] = {k: round(fl[k] - sb[k], 3) for k in ["B/R", "cyan", "magenta", "T/B", "mean", "median", "T", "B"]}
    w020, wr19 = c(S["s_wet020"]["full"]), c(S["s_wetRefl19"]["full"])
    der["wetWetness_start"] = {"d_median_dWet": round((w020["median"] - sb["median"]) / (-0.20), 2),
                               "d_mean_dWet": round((w020["mean"] - sb["mean"]) / (-0.20), 2),
                               "d_TB_dWet": round((w020["T/B"] - sb["T/B"]) / (-0.20), 4),
                               "d_B_dWet": round((w020["B"] - sb["B"]) / (-0.20), 2)}
    der["wetRefl_start"] = {"d_median_dRefl": round((wr19["median"] - sb["median"]) / 0.65, 2),
                            "d_mean_dRefl": round((wr19["mean"] - sb["mean"]) / 0.65, 2),
                            "d_TB_dRefl": round((wr19["T/B"] - sb["T/B"]) / 0.65, 4),
                            "d_T_dRefl": round((wr19["T"] - sb["T"]) / 0.65, 2)}
    p06, p035 = c(S["s_postS060"]["full"]), c(S["s_postS035"]["full"])
    der["postSplit_start"] = {
        "S1.00_B/R": sb["B/R"], "S0.60_B/R": p06["B/R"], "S0.35_B/R": p035["B/R"],
        "d_BR_dS_1_to_06": round((p06["B/R"] - sb["B/R"]) / -0.40, 3),
        "d_BR_dS_06_to_035": round((p035["B/R"] - p06["B/R"]) / -0.25, 3),
        "d_mag_dS_1_to_06": round((p06["magenta"] - sb["magenta"]) / -0.40, 2),
        "d_cyan_dS_1_to_06": round((p06["cyan"] - sb["cyan"]) / -0.40, 2),
        "d_median_S060": round(p06["median"] - sb["median"], 2),
        "d_clip_S060": round(p06["clip_any_pct"] - sb["clip_any_pct"], 3),
    }
    # storm response
    st0 = base["storm"]; sl = c(S["storm_lift080"]["full"]); fs = c(S["final_storm"]["full"])
    der["stormLift"] = {
        "r9_storm_median": st0["median"], "r9_storm_mean": st0["mean"],
        "lift080_median": sl["median"], "lift080_mean": sl["mean"],
        "delta_median_per_L": round((sl["median"] - st0["median"]) / 0.80, 2),
        "delta_median_per_0.1L": round((sl["median"] - st0["median"]) / 8.0, 2),
        "final_S1.45_M0.44_median": fs["median"], "final_S1.45_M0.44_mean": fs["mean"],
        "final_delta_vs_r9": round(fs["median"] - st0["median"], 2),
        # median ~ F^gamma with gamma=1.05 (measured on exposure, start); F = 1 + 0.62*S*stormF(0.9273)
        "required_s_for_38_at_M044": round(1.45 + max(0.0, 38.0 - fs["median"]) /
                                            (1.05 * fs["median"] / (1 + 0.62 * 1.45 * 0.9273) * (0.62 * 0.9273)), 2),
    }
    out["derivatives"] = der

    # ---- T/B budget: what ΔT or ΔB is needed to reach 1.15 on the R9-tree final frames ----
    tb = {}
    for name, v in [("final_start", "start"), ("final_hub", "hub"), ("final_site_e", "site_e")]:
        x = c(S[name]["full"])
        T, B = x["T"], x["B"]
        tb[v] = {"T": round(T, 2), "B": round(B, 2), "T/B": round(x["T/B"], 3),
                 "T_for_1.15_if_B_fixed": round(1.15 * B, 1), "dT_needed": round(1.15 * B - T, 1),
                 "dT_pct": round(100 * (1.15 * B - T) / T, 1),
                 "B_for_1.15_if_T_fixed": round(T / 1.15, 1), "dB_needed": round(T / 1.15 - B, 1),
                 "dB_pct": round(100 * (T / 1.15 - B) / B, 1)}
    # diagnostic: hiding the sky dome
    ns = c(S["diag_nosky"]["full"])
    tb["sky_hide_diag"] = {
        "base": {k: sb[k] for k in ["mean", "median", "T", "M", "B", "T/B"]},
        "nosky": {k: ns[k] for k in ["mean", "median", "T", "M", "B", "T/B"]},
        "delta": {k: round(ns[k] - sb[k], 2) for k in ["mean", "median", "T", "M", "B", "T/B"]},
    }
    out["tb_budget"] = tb

    # ---- final vs R9 + verdicts ----
    fin = {}
    for name, v in [("final_start", "start"), ("final_hub", "hub"), ("final_site_e", "site_e"), ("final_storm", "storm")]:
        x = c(S[name]["full"]); b = base[v]
        verdict = {
            "median<=50": x["median"] <= 50.0, "clip<1.2": x["clip_any_pct"] < 1.2,
            "B/R<=2.1": x["B/R"] <= 2.10, "hbar<=3.5": x["hbar"] <= 3.5, "hbar_thick<=10": x["hbar_thick"] <= 10.0,
        }
        if v in ("start", "hub", "site_e"):
            verdict["T/B<=1.15"] = x["T/B"] <= 1.15
        if v == "storm":
            verdict["storm_median>=38"] = x["median"] >= 38.0
        fin[name] = {"view": v, "r9": {k: round(b[k], 3) for k in FIELDS if isinstance(b.get(k), (int, float))},
                     "final": {k: round(x[k], 3) for k in FIELDS if isinstance(x.get(k), (int, float))},
                     "delta": {k: round(x[k] - b[k], 3) for k in FIELDS if isinstance(x.get(k), (int, float)) and isinstance(b.get(k), (int, float))},
                     "verdict": verdict}
    out["final_vs_r9"] = fin

    # projected six-view median with the m7+v4 model at M=0.44 (documented in TUNING-R10.md §6)
    m7_med = {"start": 47.29, "hub": 32.17, "site_n": 67.88, "site_s": 47.94, "site_e": 45.29, "site_w": 60.61}
    proj = {}
    for M in (0.50, 0.47, 0.45, 0.44, 0.42):
        rel = M / 0.50
        vals = {k: round(v * (rel ** 1.02), 1) for k, v in m7_med.items()}
        proj["M=%.2f" % M] = {"medians": vals, "mean": round(sum(vals.values()) / 6.0, 2),
                              "max": max(vals.values()), "n_over_50": sum(1 for v in vals.values() if v > 50.0)}
    out["projection_m7_base"] = proj

    # sweep manifest (22 shots, budget, per-shot record pointers)
    man = {"tool": "m14/sweep_manifest", "version": 1, "tree": "HEAD faf9383 (R9)",
           "budget_max_shots": 22, "count": len(S), "excluding_control": len([n for n in S if n != "s_base"]),
           "shots": [{"name": n, "view": S[n]["view"], "storm": S[n]["storm"], "tag": S[n]["tag"],
                      "cfg": S[n]["cfg"], "png": S[n]["png"], "json": S[n]["json"], "bytes": S[n]["bytes"],
                      "evals": [{"ok": e["ok"], "value": e.get("value")} for e in S[n]["evals"]]}
                     for n in sorted(S)],
           "tool_copy": "scripts/shot9.mjs (sha256 of .ultramath/smy2mscs2/m13/scripts/shot9.mjs; unmodified)",
           "stats": "scripts/stats.py (copy of m13)",
           "final_cfg": "scripts/final_cfg.json"}
    json.dump(man, open(os.path.join(AUD, "sweep_manifest.json"), "w"), indent=1)
    json.dump(out, open(os.path.join(AUD, "sensitivity.json"), "w"), indent=1)
    json.dump(fin, open(os.path.join(AUD, "final_vs_r9.json"), "w"), indent=1)
    json.dump(tb, open(os.path.join(AUD, "tb_budget.json"), "w"), indent=1)

    with open(os.path.join(AUD, "sensitivity.csv"), "w", newline="") as f:
        keys = list(rows[0].keys())
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow(r)

    # console summary
    print("control s_base vs r9_start: mean %.2f/%.2f d%+.2f  med %.2f/%.2f d%+.2f  T/B %.3f/%.3f  B/R %.3f/%.3f" % (
        ctrl["mean"]["s_base"], ctrl["mean"]["r9_start"], ctrl["mean"]["delta"],
        ctrl["median"]["s_base"], ctrl["median"]["r9_start"], ctrl["median"]["delta"],
        ctrl["T/B"]["s_base"], ctrl["T/B"]["r9_start"], ctrl["B/R"]["s_base"], ctrl["B/R"]["r9_start"]))
    print("derivatives:", json.dumps(der, indent=0))
    print("tb_budget:", json.dumps(tb, indent=0))
    print("projection:", json.dumps({k: (v["mean"], v["max"], v["n_over_50"]) for k, v in proj.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
