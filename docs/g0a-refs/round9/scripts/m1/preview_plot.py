#!/usr/bin/env python3
"""m1 weather v3 parameter audit figure (no WebGL capture — m13/m16 own real screenshots).

Four panels, all drawn from the exact constants in out/neon_weather.js and audits/metrics.json:
  1. Gust envelope over 20 s: 0.15 Hz, 0.55–1.0×, exact period 6.667 s.
  2. Splash ring lifecycle: radius 0.15 → 0.70 m over 0.35 s and the shader fade envelope.
  3. Rain drop slant (10–18.5° baked, ≤ 20.85° at full storm) and streak length 1.0–2.4 m.
  4. Budgets per quality tier vs the ≤ 12k tris / ≤ 5 draws caps.
Writes previews/weather_v3_params.png and previews/weather_v3_params.json.
"""
import json
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
METRICS = json.load(open(os.path.join(ROOT, "audits", "metrics.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "previews")
os.makedirs(OUT, exist_ok=True)

# ── exact constants mirrored from out/neon_weather.js ─────────────────────────
GUST_HZ = 0.15
W = 2 * math.pi * GUST_HZ
RAW_MIN = -0.98793603759
RAW_SPAN = 1.62546649425
CYCLE = 0.35
R0, R1 = 0.15, 0.70
LEAN_MIN, LEAN_SPREAD = 10.0, 8.5
LEN_MIN, LEN_MAX = 1.0, 2.4


def gust(t):
    raw = 0.6 * np.sin(W * t) + 0.4 * np.sin(2 * W * t + 1.1)
    g01 = np.clip((raw - RAW_MIN) / RAW_SPAN, 0.0, 1.0)
    return 0.55 + 0.45 * g01


def splash_env(life):
    q = 1.0 - life
    env = np.clip(life / 0.07, 0, 1) ** 2 * (3 - 2 * np.clip(life / 0.07, 0, 1)) * q * (0.35 + 0.65 * q)
    return env


fig, ax = plt.subplots(2, 2, figsize=(13.5, 8.6), dpi=110)
fig.suptitle("RED STARBASE R9 · m1 neon_weather.js v3 — parameter audit (deterministic, no WebGL capture)",
             fontsize=13, fontweight="bold")

# 1. gust envelope
t = np.linspace(0, 20, 4000)
g = gust(t)
a = ax[0, 0]
a.plot(t, g, color="#1f9bcf", lw=2)
a.axhline(0.55, color="#888", ls="--", lw=0.8)
a.axhline(1.0, color="#888", ls="--", lw=0.8)
a.fill_between(t, 0.55, g, color="#1f9bcf", alpha=0.12)
for k in range(0, 4):
    a.axvline(k / GUST_HZ, color="#bbb", lw=0.6)
a.set_title("Gust envelope · 0.15 Hz (T = 6.667 s), 0.55–1.0×")
a.set_xlabel("elapsed (s)")
a.set_ylabel("gust multiplier")
a.set_xlim(0, 20)
a.set_ylim(0.5, 1.05)
a.grid(alpha=0.25)

# 2. splash lifecycle
life = np.linspace(0, 1, 400)
rad = R0 + (R1 - R0) * life
env = splash_env(life)
a = ax[0, 1]
a.plot(life * CYCLE, rad, color="#38c7ff", lw=2, label="ring radius R (m)")
a.set_xlabel("ring age (s)  [cycle 0.35 s]")
a.set_ylabel("radius (m)", color="#1a7fa8")
a.tick_params(axis="y", labelcolor="#1a7fa8")
a.set_ylim(0, 0.8)
a.grid(alpha=0.25)
a2 = a.twinx()
a2.fill_between(life * CYCLE, 0, env, color="#c0ecff", alpha=0.75, label="fade envelope ×(0.9 ring + echo + crown)")
a2.set_ylabel("normalised alpha envelope", color="#555")
a2.set_ylim(0, 1.0)
a.set_title("Splash ripple · 0.15 → 0.70 m over 0.35 s, uTime driven, cold cyan-white")
h1, l1 = a.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.5, framealpha=0.9)

# 3. rain slant & streak length
rng = np.random.default_rng(0x20770414)
u1 = rng.random(2800)
u2 = rng.random(2800)
lean = LEAN_MIN + u1 * LEAN_SPREAD
length = LEN_MIN + u2 * (LEN_MAX - LEN_MIN)
a = ax[1, 0]
a.hist(lean, bins=np.linspace(9.5, 22.5, 53), color="#4a9fe0", alpha=0.85, label="baked lean 10–18.5°")
storm_extra = np.degrees(np.arctan2(np.tan(np.radians(lean)) * 26.0 + 1.4, 26.0)) - lean
a.hist(lean + storm_extra, bins=np.linspace(9.5, 22.5, 53), color="#e08a3c", alpha=0.55,
       label="with storm drift (≤ 20.85°)")
a.axvspan(10, 22, color="#4caf50", alpha=0.07, label="WP window 10–22°")
a.set_title("Rain drop slant (2800 baked velocities) — streak length 1.0–2.4 m")
a.set_xlabel("degrees off vertical")
a.set_ylabel("drops")
a.legend(fontsize=8)
a.grid(alpha=0.25)
ins = a.inset_axes([0.62, 0.42, 0.34, 0.42])
ins.hist(length, bins=np.linspace(1.0, 2.4, 29), color="#7ec8a3")
ins.set_title("streak length (m)", fontsize=8)
ins.tick_params(labelsize=7)
ins.grid(alpha=0.25)

# 4. budgets per tier
tiers = ["low", "std", "hi", "ultra"]
rain_tris = [METRICS["tiers"][k]["rainDrops"] * 2 for k in tiers]
splash_tris = [METRICS["tiers"][k]["splashes"] * 2 for k in tiers]
mist_tris = [METRICS["tiers"][k]["mistActive"] * 2 for k in tiers]
x = np.arange(len(tiers))
a = ax[1, 1]
a.bar(x, rain_tris, color="#4a9fe0", label="rain quads")
a.bar(x, splash_tris, bottom=rain_tris, color="#38c7ff", label="splash quads")
a.bar(x, mist_tris, bottom=np.array(rain_tris) + np.array(splash_tris), color="#b07ad8", label="mist sheets")
a.axhline(12000, color="#d64545", ls="--", lw=1.2, label="cap 12 000 tris")
for i, k in enumerate(tiers):
    tot = METRICS["tiers"][k]["tris"]
    a.text(i, tot + 220, f"{tot}\n{METRICS['tiers'][k]['draws']} draws", ha="center", fontsize=8)
a.set_xticks(x)
a.set_xticklabels([f"{k}\n({METRICS['tiers'][k]['rainDrops']} drops / {METRICS['tiers'][k]['splashes']} rings)" for k in tiers])
a.set_ylim(0, 13000)
a.set_ylabel("triangles")
a.set_title("Budgets per quality tier · max 4 draws / 7 406 tris (caps: 5 / 12 000)")
a.legend(fontsize=8, loc="upper left")
a.grid(alpha=0.25, axis="y")

plt.tight_layout(rect=[0, 0, 1, 0.96])
png = os.path.join(OUT, "weather_v3_params.png")
plt.savefig(png)
summary = {
    "preview": "weather_v3_params.png",
    "panels": ["gust envelope 0.15 Hz 0.55-1.0x", "splash ring 0.15->0.70 m / 0.35 s",
               "rain lean 10-18.5 (<=20.85 storm) + streak 1.0-2.4 m", "budgets per tier"],
    "gust_samples": {"min": float(g.min()), "max": float(g.max())},
    "splash": {"r0": R0, "r1": R1, "cycle": CYCLE},
    "sha256_metrics": METRICS["sha256"],
}
json.dump(summary, open(os.path.join(OUT, "weather_v3_params.json"), "w"), indent=1)
print(png, os.path.getsize(png), "bytes")
