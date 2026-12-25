#!/usr/bin/env python3
"""show_math.py — parse the round-9 show-gain expressions out of the shipped out/neon_life.js
shaders (not hand-typed), evaluate them at show levels 0..1 and write audits/show_gains.json.

It proves from the deliverable itself that:
  * every uShow term reduces to ×1.0 / +0.0 at level 0 (exact R8 baseline), and
  * at level 1 the gains equal the WP targets: beam 1.9 / swing 1.8, pillar 2.2 (+3 Hz pulse),
    traffic 1.35, beacon 1.45 base + sync wave.

Usage: python3 scripts/show_math.py
"""
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SRC = os.path.join(BASE, "out", "neon_life.js")
OUT = os.path.join(BASE, "audits", "show_gains.json")

SHADERS = ["TRAFFIC_VS", "TRAFFIC_FS", "BEACON_VS", "BEACON_FS", "BEAM_VS", "BEAM_FS", "PILLAR_VS", "PILLAR_FS"]


def shader_body(src, name):
    m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
    if not m:
        raise SystemExit("missing shader " + name)
    return m.group(1)


def grab(body, pattern, label):
    m = re.search(pattern, body)
    if not m:
        raise SystemExit("missing expression: " + label)
    return m.group(1).strip()


def to_py(expr):
    # GLSL `pow(a, b)` -> python `((a)**(b))`; float literals are valid Python already.
    e = re.sub(r"pow\(([^,()]+),\s*([^()]+)\)", r"((\1)**(\2))", expr)
    if not re.fullmatch(r"[0-9eE\.\+\-\*/\(\)\sA-Za-z_]+", e):
        raise SystemExit("unexpected character in expression: " + e)
    return e


def ev(expr, **vars_):
    return float(eval(to_py(expr), {"__builtins__": {}}, dict(vars_)))


def main():
    raw = open(SRC, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    src = raw.decode("utf-8")
    b = {n: shader_body(src, n) for n in SHADERS}

    g_traffic = grab(b["TRAFFIC_FS"], r"float gain = ([^;]+);", "TRAFFIC_FS gain")
    v_blink = grab(b["BEACON_VS"], r"vBlink = ([^;]+);", "BEACON_VS vBlink")
    swing = grab(b["BEAM_VS"], r"float swing = ([^;]+);", "BEAM_VS swing")
    g_beam = grab(b["BEAM_FS"], r"float gain = ([^;]+);", "BEAM_FS gain")
    pulse = grab(b["PILLAR_FS"], r"float pulse = ([^;]+);", "PILLAR_FS pulse")
    g_pillar = grab(b["PILLAR_FS"], r"float gain = ([^;]+);", "PILLAR_FS gain")
    hz_m = re.search(r"sin\(uTime \* ([0-9\.]+)\)", pulse)
    if not hz_m:
        raise SystemExit("cannot parse pillar pulse frequency")
    omega = float(hz_m.group(1))
    hz = omega / (2.0 * math.pi)

    # sanity: R8 base constants still present in the gain application lines
    apply = {
        "TRAFFIC_FS": ("a * uLevel * 1.35 * gain", "a * uLevel * 1.35 * gain" in b["TRAFFIC_FS"]),
        "BEAM_FS": ("a * uLevel * 0.62 * gain", "a * uLevel * 0.62 * gain" in b["BEAM_FS"]),
        "PILLAR_FS": ("a * uLevel * 1.20 * gain", "a * uLevel * 1.20 * gain" in b["PILLAR_FS"]),
        "BEACON_VS": ("base * (1.0 + 0.45 * uShow) + uShow * (0.18 + 0.95 * pow(wave, 4.0))",
                      v_blink == "base * (1.0 + 0.45 * uShow) + uShow * (0.18 + 0.95 * pow(wave, 4.0))"),
    }

    levels = [0.0, 0.25, 0.5, 0.75, 1.0]
    rows = []
    for L in levels:
        rows.append({
            "level": L,
            "traffic_brightness": round(ev(g_traffic, uShow=L), 6),
            "beam_brightness": round(ev(g_beam, uShow=L), 6),
            "beam_swing_ratio": round(ev(swing, uShow=L) / 0.44, 6),
            "beam_swing_offset": round(ev(swing, uShow=L), 6),
            "pillar_mean_gain": round(ev(g_pillar, uShow=L, pulse=0.5), 6),
            "pillar_pulse_min": round(ev(g_pillar, uShow=L, pulse=0.0), 6),
            "pillar_pulse_max": round(ev(g_pillar, uShow=L, pulse=1.0), 6),
            "beacon_base_gain": round(ev("1.0 + 0.45 * uShow", uShow=L), 6),
            "beacon_wave_min": round(ev(v_blink, uShow=L, base=0.0, wave=0.0), 6),
            "beacon_wave_max": round(ev(v_blink, uShow=L, base=0.0, wave=1.0), 6),
            "beacon_total_base0.4_wave1": round(ev(v_blink, uShow=L, base=0.4, wave=1.0), 6),
        })

    checks = []
    def chk(name, cond, detail):
        checks.append({"check": name, "ok": bool(cond), "detail": detail})
        if not cond:
            print("FAIL", name, detail)

    # level 0 exact baseline
    chk("L0 traffic == 1", ev(g_traffic, uShow=0.0) == 1.0, ev(g_traffic, uShow=0.0))
    chk("L0 beam == 1", ev(g_beam, uShow=0.0) == 1.0, ev(g_beam, uShow=0.0))
    chk("L0 swing == 0.44", ev(swing, uShow=0.0) == 0.44, ev(swing, uShow=0.0))
    chk("L0 pillar == 1 (pulse 0)", ev(g_pillar, uShow=0.0, pulse=0.0) == 1.0, ev(g_pillar, uShow=0.0, pulse=0.0))
    chk("L0 pillar == 1 (pulse 1)", ev(g_pillar, uShow=0.0, pulse=1.0) == 1.0, ev(g_pillar, uShow=0.0, pulse=1.0))
    chk("L0 beacon == base", ev(v_blink, uShow=0.0, base=0.4, wave=1.0) == 0.4, ev(v_blink, uShow=0.0, base=0.4, wave=1.0))
    # level 1 WP targets
    chk("L1 traffic == 1.35", abs(ev(g_traffic, uShow=1.0) - 1.35) < 1e-12, ev(g_traffic, uShow=1.0))
    chk("L1 beam == 1.9", abs(ev(g_beam, uShow=1.0) - 1.9) < 1e-12, ev(g_beam, uShow=1.0))
    chk("L1 swing ratio == 1.8", abs(ev(swing, uShow=1.0) / 0.44 - 1.8) < 1e-12, ev(swing, uShow=1.0))
    chk("L1 pillar mean == 2.2", abs(ev(g_pillar, uShow=1.0, pulse=0.5) - 2.2) < 1e-12, ev(g_pillar, uShow=1.0, pulse=0.5))
    chk("L1 pillar pulse == 1.54..2.86", abs(ev(g_pillar, uShow=1.0, pulse=0.0) - 1.54) < 1e-12 and abs(ev(g_pillar, uShow=1.0, pulse=1.0) - 2.86) < 1e-12,
        [ev(g_pillar, uShow=1.0, pulse=0.0), ev(g_pillar, uShow=1.0, pulse=1.0)])
    chk("pillar pulse 2..4 Hz", 2.0 <= hz <= 4.0, hz)
    chk("L1 beacon base == 1.45", abs(ev("1.0 + 0.45 * uShow", uShow=1.0) - 1.45) < 1e-12, ev("1.0 + 0.45 * uShow", uShow=1.0))
    chk("L1 beacon wave == 0.18..1.13", abs(ev(v_blink, uShow=1.0, base=0.0, wave=0.0) - 0.18) < 1e-12 and abs(ev(v_blink, uShow=1.0, base=0.0, wave=1.0) - 1.13) < 1e-12,
        [ev(v_blink, uShow=1.0, base=0.0, wave=0.0), ev(v_blink, uShow=1.0, base=0.0, wave=1.0)])
    for k, (txt, good) in apply.items():
        chk(k + " apply line", good, txt)

    out = {
        "audit": "neon_life_v3_show_gains",
        "source": "out/neon_life.js",
        "sha256": sha,
        "expressions": {
            "traffic_gain": g_traffic,
            "beacon_vBlink": v_blink,
            "beam_swing": swing,
            "beam_gain": g_beam,
            "pillar_pulse": pulse,
            "pillar_gain": g_pillar,
        },
        "pillar_pulse_omega": omega,
        "pillar_pulse_hz": round(hz, 4),
        "beacon_wave_omega": 2.4,
        "beacon_wave_period_s": round(2.0 * math.pi / 2.4, 4),
        "beacon_wave_lobes": 2,
        "table": rows,
        "checks": checks,
        "verdict": "PASS" if all(c["ok"] for c in checks) else "FAIL",
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"audit": out["audit"], "verdict": out["verdict"], "checks": len(checks),
                      "pillar_hz": out["pillar_pulse_hz"], "table": rows}, sort_keys=True))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
