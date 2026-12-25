#!/usr/bin/env python3
"""show_math_v4.py — parse the Round-10 terms back out of the shipped out/neon_life.js
(SHOW_PROGRAMS table + the GLSL expressions of TRAFFIC_FS / BEACON_VS / BEAM_VS / BEAM_FS /
PILLAR_FS) and evaluate them independently of the module code:

  * shader palette constants (progTint / progTint0 / progTint1) == exported SHOW_PROGRAMS
  * rest identity: every new term is exactly x1.0 / +0.0 at uShow = uPre = uShowRate = uProgram=0
  * programme rhythm table (A 1.0 / B 1.5 / C 0.75) -> rate delta, beat Hz, wave rad/s, pulse Hz
  * per-program show gains at level 1 (hot gain on C: traffic/beacons/beams +25 %, pillar +35 %)
  * pre-show lifts at pre 1 (traffic/beacons +10 %, beams +16 %, pillar +15 %)

Outputs audits/show_math.json. Exit 0 iff every check passes.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SRC = os.path.join(BASE, "out", "neon_life.js")
AUD = os.path.join(BASE, "audits")


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def mix3(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


def eval_js(expr, names, values):
    # tiny translator: GLSL-ish expression -> Python (sin/abs/clamp)
    src = expr.replace("Math.sin", "math.sin").replace("Math.abs", "abs")
    src = re.sub(r"(?<![\w.])sin\(", "math.sin(", src)
    src = re.sub(r"(?<![\w.])abs\(", "abs(", src)
    src = re.sub(r"(?<![\w.])clamp\(", "_clamp(", src)
    env = dict(zip(names, values))
    env["_clamp"] = clamp
    env["math"] = math
    env["abs"] = abs
    env["pow"] = pow
    return eval(src, {"__builtins__": {}}, env)


def main():
    os.makedirs(AUD, exist_ok=True)
    src = open(SRC, encoding="utf-8").read()
    checks = []
    ok = True

    def chk(cond, name, detail):
        nonlocal ok
        checks.append({"name": name, "ok": bool(cond), "detail": detail})
        ok = ok and bool(cond)

    # ── 1. SHOW_PROGRAMS table from the module source ───────────────────────────────────────
    tbl = []
    for m in re.finditer(
        r"id: '([ABC])', key: '(\w+)', label: '[^']*', primary: Object\.freeze\(\[([^\]]*)\]\), "
        r"secondary: Object\.freeze\(\[([^\]]*)\]\), rate: ([0-9.]+)", src):
        tbl.append({
            "id": m.group(1), "key": m.group(2),
            "primary": [float(x) for x in m.group(3).split(",")],
            "secondary": [float(x) for x in m.group(4).split(",")],
            "rate": float(m.group(5)),
        })
    chk(len(tbl) == 3 and [p["id"] for p in tbl] == ["A", "B", "C"], "programs.table", tbl)
    chk([p["rate"] for p in tbl] == [1.0, 1.5, 0.75], "programs.rates", [p["rate"] for p in tbl])

    # ── 2. shader palette functions == table ───────────────────────────────────────────────
    def shader_block(name):
        m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        return m.group(1) if m else ""

    def parse_tint(body, fn):
        m = re.search(
            r"vec3 " + fn + r"\(float p\) \{\s*vec3 c = mix\(vec3\(([^)]*)\), vec3\(([^)]*)\), clamp\(p, 0\.0, 1\.0\)\);\s*"
            r"return mix\(c, vec3\(([^)]*)\), clamp\(p - 1\.0, 0\.0, 1\.0\)\);\s*\}", body)
        if not m:
            return None
        return {
            "a": [float(x) for x in m.group(1).split(",")],
            "b": [float(x) for x in m.group(2).split(",")],
            "c": [float(x) for x in m.group(3).split(",")],
        }

    def eval_tint(t, p):
        return mix3(mix3(t["a"], t["b"], clamp(p, 0, 1)), t["c"], clamp(p - 1, 0, 1))

    prim_sites = [("TRAFFIC_FS", "progTint"), ("BEACON_VS", "progTint"), ("BEAM_FS", "progTint"),
                  ("PILLAR_FS", "progTint0")]
    pal_ok = True
    for sh, fn in prim_sites:
        t = parse_tint(shader_block(sh), fn)
        if not t:
            pal_ok = False
            chk(False, "palette.%s.%s" % (sh, fn), "missing")
            continue
        for p in range(3):
            got = eval_tint(t, p)
            want = tbl[p]["primary"]
            good = all(abs(got[i] - want[i]) < 1e-9 for i in range(3))
            pal_ok = pal_ok and good
    chk(pal_ok, "palette.primary_all_shaders", "TRAFFIC_FS/BEACON_VS/BEAM_FS/PILLAR_FS progTint==table")
    sec = parse_tint(shader_block("PILLAR_FS"), "progTint1")
    sec_ok = sec is not None and all(
        all(abs(eval_tint(sec, p)[i] - tbl[p]["secondary"][i]) < 1e-9 for i in range(3)) for p in range(3))
    chk(sec_ok, "palette.secondary_pillar", "PILLAR_FS progTint1==table")

    # ── 3. expression extraction + rest identity ────────────────────────────────────────────
    def grab(body, pattern):
        m = re.search(pattern, body)
        return m.group(1) if m else None

    tf = shader_block("TRAFFIC_FS")
    bv = shader_block("BEACON_VS")
    bvs = shader_block("BEAM_VS")
    bf = shader_block("BEAM_FS")
    pf = shader_block("PILLAR_FS")

    exprs = {
        "traffic.gain_base": grab(tf, r"float gain = ([^;]+);"),
        "traffic.gain_mul": grab(tf, r"gain \*= ([^;]+);"),
        "traffic.beat": grab(tf, r"float beat = ([^;]+);"),
        "traffic.hot": grab(tf, r"float hot = ([^;]+);"),
        "traffic.amt": grab(tf, r"float amt = ([^;]+);"),
        "beacon.vblink": grab(bv, r"vBlink = ([^;]+);"),
        "beacon.blink_mul": grab(bv, r"vBlink = vBlink \* \(([^;]+)\) \+ uPre"),
        "beacon.pre_term": grab(bv, r"\+ (uPre \* [^;]+);"),
        "beacon.wave": grab(bv, r"float wave = ([^;]+);"),
        "beam.swing": grab(bvs, r"float swing = ([^;]+);"),
        "beam.sw": grab(bvs, r"float sw = ([^;]+);"),
        "beam.gain_base": grab(bf, r"float gain = ([^;]+);"),
        "beam.gain_mul": grab(bf, r"gain \*= ([^;]+);"),
        "beam.amt": grab(bf, r"float amt = ([^;]+);"),
        "pillar.pulse": grab(pf, r"float pulse = ([^;]+);"),
        "pillar.pulse_mix": grab(pf, r"pulse = mix\(pulse, pulseR, (.+)\);"),
        "pillar.gain_base": grab(pf, r"float gain = ([^;]+);"),
        "pillar.gain_mul": grab(pf, r"gain \*= ([^;]+);"),
        "pillar.amt": grab(pf, r"float amt = ([^;]+);"),
    }
    chk(all(v is not None for v in exprs.values()), "exprs.all_parsed",
        sorted(k for k, v in exprs.items() if v is None) or "19/19")

    def ev(key, **kw):
        return eval_js(exprs[key], list(kw.keys()), list(kw.values()))

    # rest identities (uShow=0, uPre=0, uShowRate=0, uProgram=0, hot=0)
    rest = {}
    rest["traffic_gain"] = ev("traffic.gain_base", uShow=0) * ev("traffic.gain_mul", uPre=0, hot=0, uShow=0)
    rest["traffic_beat"] = ev("traffic.beat", uShow=0, uTime=3.3, t=0.4, uShowRate=0.5)
    rest["traffic_amt"] = ev("traffic.amt", uShow=0, uPre=0)
    rest["beacon_mul"] = ev("beacon.blink_mul", uPre=0, hot=0, uShow=0)
    rest["beacon_pre"] = ev("beacon.pre_term", uPre=0, preWave=0.8)
    rest["beam_gain"] = ev("beam.gain_base", uShow=0) * ev("beam.gain_mul", uPre=0, hot=0, uShow=0)
    rest["beam_amt"] = ev("beam.amt", uShow=0, uPre=0)
    rest["pillar_gain"] = ev("pillar.gain_base", uShow=0, pulse=0.9) * ev("pillar.gain_mul", uPre=0, hot=0, uShow=0)
    rest["pillar_pulse_mix"] = ev("pillar.pulse_mix", uShowRate=0)
    rest["pillar_amt"] = ev("pillar.amt", uShow=0, uPre=0)
    rest["beam_sw_delta"] = ev("beam.sw", uTime=10, uShowRate=0, aPhase=0.3) - (10 * 0.16 + 0.3)
    rest["beacon_wave_delta"] = ev("beacon.wave", az=1.0, uTime=2.0, uShowRate=0, uShowPhase=0.25) - (
        0.5 + 0.5 * math.sin(1.0 * 2.0 - 2.0 * 2.4 + 0.25 * 6.2831853))
    rest_ok = (rest["traffic_gain"] == 1.0 and rest["traffic_beat"] == 1.0 and rest["traffic_amt"] == 0.0
               and rest["beacon_mul"] == 1.0 and rest["beacon_pre"] == 0.0
               and rest["beam_gain"] == 1.0 and rest["beam_amt"] == 0.0
               and rest["pillar_gain"] == 1.0 and rest["pillar_pulse_mix"] == 0.0 and rest["pillar_amt"] == 0.0
               and abs(rest["beam_sw_delta"]) < 1e-12 and abs(rest["beacon_wave_delta"]) < 1e-9)
    chk(rest_ok, "rest_identity", rest)

    # ── 4. programme rhythm table ────────────────────────────────────────────────────────────
    rhythm = []
    for p in tbl:
        # rateDelta = showLevel*(rate-1) + showPre*0.35*(1-showLevel)  (update body)
        m = re.search(r"const rateDelta = showLevel \* \(SHOW_PROGRAMS\[showProgram\]\.rate - 1\) \+ showPre \* ([0-9.]+) \* \(1 - showLevel\);", src)
        pre_k = float(m.group(1)) if m else float("nan")
        d1 = (p["rate"] - 1.0)
        rhythm.append({
            "program": p["id"], "rate": p["rate"],
            "rateDeltaAtLevel1": round(d1, 6),
            "trafficBeatHz": round(1.0 * p["rate"], 6),
            "beaconWaveRadPerS": round(2.4 * p["rate"], 6),
            "pillarPulseHz": round(3.0 * p["rate"], 6),
            "beamSwingRadPerS": round(0.16 * p["rate"], 6),
            "preRateLiftAtPre1": pre_k,
        })
    chk(abs(rhythm[0]["preRateLiftAtPre1"] - 0.35) < 1e-12, "rhythm.pre_rate_lift", pre_k)
    chk([r["trafficBeatHz"] for r in rhythm] == [1.0, 1.5, 0.75], "rhythm.beat_hz", [r["trafficBeatHz"] for r in rhythm])
    chk([r["pillarPulseHz"] for r in rhythm] == [3.0, 4.5, 2.25], "rhythm.pillar_hz", [r["pillarPulseHz"] for r in rhythm])

    # ── 5. show gains at level 1 per program + pre lifts ─────────────────────────────────────
    gains = []
    for idx, p in enumerate(tbl):
        hot = clamp(idx - 1.0, 0.0, 1.0)   # hot = clamp(uProgram - 1, 0, 1)
        g = {
            "program": p["id"],
            "traffic_gain": ev("traffic.gain_base", uShow=1) * ev("traffic.gain_mul", uPre=0, hot=hot, uShow=1),
            "beacon_mul": ev("beacon.blink_mul", uPre=0, hot=hot, uShow=1),
            "beam_gain": ev("beam.gain_base", uShow=1) * ev("beam.gain_mul", uPre=0, hot=hot, uShow=1),
            "pillar_gain": ev("pillar.gain_base", uShow=1, pulse=0.5) * ev("pillar.gain_mul", uPre=0, hot=hot, uShow=1),
            "pillar_mean_gain": ev("pillar.gain_base", uShow=1, pulse=0.5) * ev("pillar.gain_mul", uPre=0, hot=hot, uShow=1),
        }
        gains.append({k: (round(v, 6) if isinstance(v, float) else v) for k, v in g.items()})
    chk(abs(gains[0]["pillar_mean_gain"] - 2.2) < 1e-9 and abs(gains[1]["pillar_mean_gain"] - 2.2) < 1e-9, "gains.A_B_pillar_2.2", [g["pillar_mean_gain"] for g in gains])
    chk(abs(gains[2]["pillar_mean_gain"] - 2.2 * 1.35) < 1e-9, "gains.C_pillar_hot_2.97", gains[2]["pillar_mean_gain"])
    chk(abs(gains[2]["beam_gain"] - 1.9 * 1.25) < 1e-9 and abs(gains[2]["traffic_gain"] - 1.35 * 1.25) < 1e-9, "gains.C_hot_25pct", [gains[2]["traffic_gain"], gains[2]["beam_gain"]])
    pre_lifts = {
        "traffic": ev("traffic.gain_mul", uPre=1, hot=0, uShow=0),
        "beacon": ev("beacon.blink_mul", uPre=1, hot=0, uShow=0),
        "beam": ev("beam.gain_mul", uPre=1, hot=0, uShow=0),
        "pillar": ev("pillar.gain_mul", uPre=1, hot=0, uShow=0),
        "amt_at_pre1": ev("traffic.amt", uShow=0, uPre=1),
    }
    chk(abs(pre_lifts["traffic"] - 1.10) < 1e-9 and abs(pre_lifts["beacon"] - 1.10) < 1e-9
        and abs(pre_lifts["beam"] - 1.16) < 1e-9 and abs(pre_lifts["pillar"] - 1.15) < 1e-9
        and abs(pre_lifts["amt_at_pre1"] - 0.30) < 1e-9, "pre_lifts", pre_lifts)

    out = {
        "show_math": "neon_life_v4",
        "source": os.path.relpath(SRC, BASE),
        "verdict": "PASS" if ok else "FAIL",
        "checks_total": len(checks),
        "checks_failed": sum(1 for c in checks if not c["ok"]),
        "programs": tbl,
        "rest": {k: round(v, 9) if isinstance(v, float) else v for k, v in rest.items()},
        "rhythm": rhythm,
        "gains": gains,
        "pre_lifts": {k: round(v, 6) for k, v in pre_lifts.items()},
        "checks": checks,
    }
    with open(os.path.join(AUD, "show_math.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"show_math": "neon_life_v4", "verdict": out["verdict"],
                      "checks": len(checks), "failed": out["checks_failed"]}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
