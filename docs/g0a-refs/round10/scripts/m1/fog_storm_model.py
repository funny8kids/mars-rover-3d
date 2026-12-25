#!/usr/bin/env python3
"""m1 (R10) offline fog + storm-lift audit model (deterministic, no browser).

* Night fog opacity table (FogExp2 T = exp(-(d*rho)^2)) for the R9 contract anchor
  FOG_NIGHT = 0.00105 times tune.fogScale.
* Night fog colour table: v4 NIGHT_FOG * tune.fogColorMul vs the R9 effective colour
  (0.028,0.034,0.105) * 0.85 as shipped in main.js.
* Storm-lift response: applies a linear-radiance scale to the real R9 storm screenshot
  (docs/g0a-refs/round9/previews/r9_storm.png, median 30.4 / mean 36.6) for the fog gain
  F = 1 + 0.62 * stormLift * 0.9274, with three fog-fraction assumptions (100 % / 90 % / 80 %
  of the pixel radiance belongs to the fog-dominated storm field).  This is a 5-parameter
  scaling model anchored on the real frame, NOT a new WebGL capture.
Writes audits/fog_storm_model.json and previews/fog_storm_r10.png.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = MEMBER
while not os.path.exists(os.path.join(REPO, "src", "utils", "noise.js")) and os.path.dirname(REPO) != REPO:
    REPO = os.path.dirname(REPO)

FOG_NIGHT_R9 = 0.00105
FOG_DUSK = 0.00175
FOG_DAY = 0.00280
NIGHT_FOG_R9 = np.array([0.028, 0.034, 0.105])
NIGHT_FOG_V4 = np.array([0.038, 0.036, 0.078])
R9_MAIN_FOG_MUL = 0.85
STORM_LIFT_FOG = 0.62
STORM_LIFT_LIGHT = 0.32
STORM_F = 0.9274


def srgb_to_lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 0) ** (1 / 2.4) - 0.055)


def luma_lin(rgb):
    return float(0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2])


def to_hex_linear(rgb):
    # three.js Color.getHexString applies sRGB OETF to linear components then rounds to 8 bit
    srgb = lin_to_srgb(np.clip(np.asarray(rgb, dtype=np.float64), 0, 1))
    b = np.clip(np.round(srgb * 255), 0, 255).astype(int)
    return "#%02X%02X%02X" % (b[0], b[1], b[2])


def fog_frac(rho, d):
    return 1.0 - math.exp(-((d * rho) ** 2))


def main():
    out = {"tool": "m1 fog_storm_model.py", "constants": {
        "FOG_NIGHT": FOG_NIGHT_R9, "FOG_DUSK": FOG_DUSK, "FOG_DAY": FOG_DAY,
        "NIGHT_FOG_R9": NIGHT_FOG_R9.tolist(), "NIGHT_FOG_V4": NIGHT_FOG_V4.tolist(),
        "R9_MAIN_FOG_MUL": R9_MAIN_FOG_MUL, "STORM_LIFT_FOG": STORM_LIFT_FOG,
        "STORM_LIFT_LIGHT": STORM_LIFT_LIGHT, "STORM_F": STORM_F}}

    # 1) fog density table
    scales = [0.90, 0.95, 0.977, 1.00, 1.05, 1.10]
    dens = []
    for s in scales:
        rho = FOG_NIGHT_R9 * s
        row = {"fogScale": s, "rho": round(rho, 8)}
        for d in (110, 500, 820, 1100):
            row["p%d" % d] = round(fog_frac(rho, d) * 100.0, 2)
        row["under72_at_1100"] = row["p1100"] <= 72.0
        dens.append(row)
    out["fogDensityTable"] = dens
    out["fogDensityDefaults"] = {
        "day": {"rho": FOG_DAY, "p110": round(fog_frac(FOG_DAY, 110) * 100, 2)},
        "dusk": {"rho": FOG_DUSK, "p500": round(fog_frac(FOG_DUSK, 500) * 100, 2)},
        "night": {"rho": FOG_NIGHT_R9, "p110": round(fog_frac(FOG_NIGHT_R9, 110) * 100, 2),
                  "p500": round(fog_frac(FOG_NIGHT_R9, 500) * 100, 2),
                  "p820": round(fog_frac(FOG_NIGHT_R9, 820) * 100, 2),
                  "p1100": round(fog_frac(FOG_NIGHT_R9, 1100) * 100, 2)},
    }

    # 2) fog colour table
    cols = []
    r9eff = NIGHT_FOG_R9 * R9_MAIN_FOG_MUL
    for mul in (0.85, 0.90, 0.95, 1.00):
        c = NIGHT_FOG_V4 * mul
        cols.append({"fogColorMul": mul, "linear": [round(float(x), 6) for x in c],
                     "hex": to_hex_linear(c), "luma": round(luma_lin(c), 5),
                     "blueRed": round(float(c[2] / c[0]), 3),
                     "lumaVsR9Effective": round(luma_lin(c) / luma_lin(r9eff), 4)})
    out["fogColorTable"] = cols
    out["r9EffectiveFog"] = {"linear": [round(float(x), 6) for x in r9eff], "hex": to_hex_linear(r9eff),
                             "luma": round(luma_lin(r9eff), 5), "blueRed": round(float(r9eff[2] / r9eff[0]), 3)}
    c4 = NIGHT_FOG_V4 * 0.85
    out["v4EffectiveFogAtMul085"] = {"linear": [round(float(x), 6) for x in c4], "hex": to_hex_linear(c4),
                                     "luma": round(luma_lin(c4), 5), "blueRed": round(float(c4[2] / c4[0]), 3),
                                     "lumaVsR9Effective": round(luma_lin(c4) / luma_lin(r9eff), 4)}

    # 3) storm lift model from the real R9 storm frame
    png = os.path.join(REPO, "docs", "g0a-refs", "round9", "previews", "r9_storm.png")
    img = np.asarray(Image.open(png).convert("RGB")).astype(np.float64) / 255.0
    lin = srgb_to_lin(img)
    lw = np.array([0.2126, 0.7152, 0.0722])
    base_l = lin @ lw
    base_med = float(np.median(base_l) * 255)
    base_mean = float(base_l.mean() * 255)
    rows = []
    for lift in (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5):
        F = 1.0 + STORM_LIFT_FOG * lift * STORM_F
        row = {"stormLift": lift, "fogGain": round(F, 4),
               "lightGain": round(1.0 + STORM_LIFT_LIGHT * lift * STORM_F, 4)}
        for w, tag in ((1.0, "fog100"), (0.9, "fog90"), (0.8, "fog80")):
            m = lin * (1.0 + (F - 1.0) * w)
            b = lin_to_srgb(np.clip(m, 0, 1))
            l = b @ lw
            row[tag] = {"median": round(float(np.median(l) * 255), 1),
                        "mean": round(float(l.mean() * 255), 1)}
        rows.append(row)
    nominal = [r for r in rows if r["stormLift"] == 1.0][0]
    out["stormLiftModel"] = {
        "source": "docs/g0a-refs/round9/previews/r9_storm.png (R9 storm, median %.1f / mean %.1f)" % (base_med, base_mean),
        "note": "post-sRGB linear scaling model anchored on the real R9 storm frame; fog fraction w = 1.0 / 0.9 / 0.8 of pixel radiance; target median >= 38",
        "base": {"median": round(base_med, 1), "mean": round(base_mean, 1)},
        "rows": rows,
        "nominalStormLift1": nominal,
        "meets38": {"fog100": nominal["fog100"]["median"] >= 38.0,
                    "fog90": nominal["fog90"]["median"] >= 38.0,
                    "fog80": nominal["fog80"]["median"] >= 38.0},
    }

    os.makedirs(os.path.join(MEMBER, "audits"), exist_ok=True)
    with open(os.path.join(MEMBER, "audits", "fog_storm_model.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)

    # 4) preview figure
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.4), dpi=130)
        # panel 1: fog opacity
        ds = np.linspace(50, 1200, 400)
        for s in scales:
            rho = FOG_NIGHT_R9 * s
            op = (1 - np.exp(-((ds * rho) ** 2))) * 100
            lw_ = 2.2 if s in (0.977, 1.0) else 1.2
            axes[0].plot(ds, op, lw=lw_, label="fogScale %.3f (rho %.5f)" % (s, rho))
        axes[0].axhline(72, color="k", ls="--", lw=1, alpha=0.6)
        axes[0].axvline(1100, color="k", ls=":", lw=1, alpha=0.6)
        axes[0].set_xlabel("distance (m)")
        axes[0].set_ylabel("FogExp2 opacity (%)")
        axes[0].set_title("R10 night fog density (FOG_NIGHT 0.00105 x fogScale)")
        axes[0].legend(fontsize=6.5, loc="lower right")
        axes[0].grid(alpha=0.25)
        # panel 2: palette swatches (linear->sRGB)
        swatches = [
            ("R9 NIGHT_FOG x0.85", r9eff),
            ("R10 NIGHT_FOG x0.85", NIGHT_FOG_V4 * 0.85),
            ("R10 NIGHT_FOG x0.90", NIGHT_FOG_V4 * 0.90),
            ("R10 NIGHT_FOG x1.00", NIGHT_FOG_V4 * 1.00),
            ("R9 NIGHT_SKY", np.array([0.07125, 0.15375, 0.31125])),
            ("R10 NIGHT_SKY", np.array([0.105, 0.150, 0.250])),
            ("R10 NIGHT_SKY_WARM", np.array([0.135, 0.150, 0.215])),
            ("R9 MOONLIGHT", np.array([0.56, 0.80, 1.0])),
            ("R10 MOONLIGHT_WARM", np.array([0.76, 0.80, 0.82])),
            ("R9 FILL_MAGENTA", np.array([1.0, 0.10, 0.62])),
            ("R10 FILL_MAGENTA", np.array([1.0, 0.14, 0.56])),
            ("R9 FILL_CYAN", np.array([0.06, 0.82, 1.0])),
            ("R10 FILL_CYAN", np.array([0.10, 0.82, 0.94])),
        ]
        for i, (name, linrgb) in enumerate(swatches):
            rgb = np.clip(lin_to_srgb(np.asarray(linrgb)), 0, 1)
            axes[1].add_patch(plt.Rectangle((0.0, len(swatches) - 1 - i), 0.22, 0.9, color=rgb))
            axes[1].text(0.26, len(swatches) - 0.55 - i,
                         "%s  %s  luma %.3f  B/R %.2f" % (name, to_hex_linear(linrgb), luma_lin(linrgb), linrgb[2] / linrgb[0]),
                         fontsize=7, va="center")
        axes[1].set_xlim(0, 1.4)
        axes[1].set_ylim(-0.3, len(swatches) + 0.1)
        axes[1].axis("off")
        axes[1].set_title("R9 -> R10 night palette (linear->sRGB)")
        # panel 3: storm lift curve
        lifts = [r["stormLift"] for r in rows]
        for tag, ls in (("fog100", "-"), ("fog90", "--"), ("fog80", ":")):
            axes[2].plot(lifts, [r[tag]["median"] for r in rows], ls, marker="o", ms=3, label="median, %s" % tag)
        axes[2].axhline(38, color="r", ls="--", lw=1.2, label="target 38")
        axes[2].axhline(base_med, color="k", ls=":", lw=1, label="R9 base %.1f" % base_med)
        axes[2].axvline(1.0, color="g", ls=":", lw=1, label="default stormLift=1")
        axes[2].set_xlabel("tune.stormLift")
        axes[2].set_ylabel("predicted storm median (0..255)")
        axes[2].set_title("Storm-night lift model (R9 storm frame, stormF 0.9274)")
        axes[2].legend(fontsize=6.5, loc="lower right")
        axes[2].grid(alpha=0.25)
        fig.tight_layout()
        os.makedirs(os.path.join(MEMBER, "previews"), exist_ok=True)
        fig.savefig(os.path.join(MEMBER, "previews", "fog_storm_r10.png"))
        plt.close(fig)
        out["preview"] = "previews/fog_storm_r10.png"
    except Exception as exc:  # noqa: BLE001
        out["previewError"] = str(exc)

    print(json.dumps({
        "ok": True,
        "defaultDensity": out["fogDensityDefaults"]["night"],
        "v4FogEffective": out["v4EffectiveFogAtMul085"],
        "stormNominalFogGain": nominal["fogGain"],
        "stormNominal": {"fog100": nominal["fog100"], "fog90": nominal["fog90"], "fog80": nominal["fog80"]},
        "meets38": out["stormLiftModel"]["meets38"],
    }))


if __name__ == "__main__":
    main()
