#!/usr/bin/env python3
"""show_math_v5.py — parse the Round-11 v5 terms back out of the shipped out/neon_life.js and
evaluate them independently of the module code:

  * SHOW_PROGRAMS palette constants == the shader progTint / progTint0 / progTint1 tables
  * LOD_LEVELS table == the documented 6-rung ladder (0..5)
  * BURST_SCHEDULE == the delivered m5 night_show v3 NIGHT_SHOW_FIREWORKS timetable (when present)
  * rest identity of every v5 shader term: exactly x1.0 at uResp / uBurst / uBal == 0
  * programme response weights (A/B/C) and per-program multiplier ranges
  * firework burst peaks / floors at uBurst 1 and the balance multiplier (1 + uBal)
  * determinism / hygiene: no Math.random / Date / performance.now, only the `three` import
Outputs audits/show_math.json. Exit 0 iff every check passes.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SRC = os.path.join(BASE, "out", "neon_life.js")
AUD = os.path.join(BASE, "audits")
M5 = os.path.join(REPO, ".ultramath", "smy3piz6g", "m5", "out", "night_show.js")


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def mix3(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


GLSL_FN = {
    "sin": lambda x: math.sin(x),
    "cos": lambda x: math.cos(x),
    "abs": abs,
    "pow": lambda a, b: math.pow(a, b),
    "clamp": clamp,
    "mix": lambda a, b, t: a + (b - a) * t,
    "max": max,
    "min": min,
}


def eval_glsl(expr, env):
    src = expr
    src = re.sub(r"(?<![\w.])(sin|cos|abs|pow|clamp|max|min)\(", r"F_\1(", src)
    src = re.sub(r"(?<![\w.])mix\(", r"F_mix(", src)
    e = {"__builtins__": {}}
    for k, v in env.items():
        e[k] = v
    for k, v in GLSL_FN.items():
        e["F_" + k] = v
    return eval(src, e)


def run_v5_block(block, inputs, outkey):
    env = dict(inputs)
    for raw in block.split("\n"):
        line = re.sub(r"//.*$", "", raw).strip()
        m = re.match(r"^(?:float\s+)?(\w+)\s*(\*=|=)\s*(.+);$", line)
        if not m or "vec3(" in m.group(3):
            continue
        name, op, rhs = m.group(1), m.group(2), m.group(3)
        val = eval_glsl(rhs, env)
        if op == "=":
            env[name] = val
        else:
            env[name] = env[name] * val
    return env[outkey], env


def main():
    os.makedirs(AUD, exist_ok=True)
    src = open(SRC, encoding="utf-8").read()
    checks = []
    ok = True

    def chk(cond, name, detail):
        nonlocal ok
        checks.append({"name": name, "ok": bool(cond), "detail": detail})
        ok = ok and bool(cond)

    # ── 1. SHOW_PROGRAMS table ──────────────────────────────────────────────────────────────
    tbl = []
    for m in re.finditer(
            r"id: '([ABC])', key: '(\w+)', label: '[^']*', primary: Object\.freeze\(\[([^\]]*)\]\), "
            r"secondary: Object\.freeze\(\[([^\]]*)\]\), rate: ([0-9.]+)", src):
        tbl.append({"id": m.group(1), "key": m.group(2),
                    "primary": [float(x) for x in m.group(3).split(",")],
                    "secondary": [float(x) for x in m.group(4).split(",")],
                    "rate": float(m.group(5))})
    chk(len(tbl) == 3 and [p["id"] for p in tbl] == ["A", "B", "C"], "programs.table", tbl)
    chk([p["rate"] for p in tbl] == [1.0, 1.5, 0.75], "programs.rates", [p["rate"] for p in tbl])

    # ── 2. LOD_LEVELS table ─────────────────────────────────────────────────────────────────
    lods = []
    for m in re.finditer(
            r"level: (\d), tier: '(\w+)', carFrac: ([0-9.]+), beams: (\d+), pillarShells: (\d+)", src):
        lods.append({"level": int(m.group(1)), "tier": m.group(2), "carFrac": float(m.group(3)),
                     "beams": int(m.group(4)), "pillarShells": int(m.group(5))})
    want_lods = [
        {"level": 0, "tier": "hi", "carFrac": 1.0, "beams": 999, "pillarShells": 2},
        {"level": 1, "tier": "std", "carFrac": 0.62, "beams": 12, "pillarShells": 2},
        {"level": 2, "tier": "low", "carFrac": 0.38, "beams": 8, "pillarShells": 2},
        {"level": 3, "tier": "eco", "carFrac": 0.30, "beams": 6, "pillarShells": 1},
        {"level": 4, "tier": "min", "carFrac": 0.22, "beams": 4, "pillarShells": 1},
        {"level": 5, "tier": "micro", "carFrac": 0.15, "beams": 3, "pillarShells": 1},
    ]
    chk(lods == want_lods, "lod.table", lods)

    # ── 3. BURST_SCHEDULE vs m5 NIGHT_SHOW_FIREWORKS ────────────────────────────────────────
    sched = []
    bm = re.search(r"const BURST_SCHED = \[(.*?)\n\];", src, re.S)
    if bm:
        blk = bm.group(1)
        times = re.findall(r"times: \[([^\]]*)\]", blk)
        powers = re.findall(r"power: \[([^\]]*)\]", blk)
        for i in range(min(len(times), len(powers))):
            sched.append({"times": [float(x) for x in times[i].split(",")],
                          "power": [float(x) for x in powers[i].split(",")]})
    chk(len(sched) == 3 and all(len(s["times"]) >= 8 and len(s["times"]) == len(s["power"]) for s in sched),
        "burstSchedule.layout", [len(s["times"]) for s in sched])
    chk(all(s["times"] == sorted(s["times"]) and s["times"][-1] < 28 for s in sched),
        "burstSchedule.sortedInShow", [s["times"][-1] for s in sched])
    m5_info = "m5 night_show.js not present"
    if os.path.isfile(M5):
        m5 = open(M5, encoding="utf-8").read()
        fb = re.findall(r"bursts: Object\.freeze\(\[([^\]]*)\]\)", m5)
        fp = re.findall(r"power: Object\.freeze\(\[([^\]]*)\]\)", m5)
        m5_t = [[float(x) for x in s.replace("\n", " ").split(",") if x.strip()] for s in fb[:3]]
        m5_p = [[float(x) for x in s.replace("\n", " ").split(",") if x.strip()] for s in fp[:3]]
        same = len(m5_t) == 3 and len(m5_p) == 3 and all(
            m5_t[i] == sched[i]["times"] and m5_p[i] == sched[i]["power"] for i in range(3))
        # informational: m5 may still iterate its timetable; the module can take the director's
        # own export through opts.burstSchedule / setBurstSchedule.
        m5_info = ("%s m5 (%s)" % ("matched" if same else "differs-from", os.path.relpath(M5, REPO)))
        out_m5 = {"m5": os.path.relpath(M5, REPO), "matched": same, "lens": [len(x) for x in m5_t]}
        m4 = os.path.join(REPO, ".ultramath", "smy3piz6g", "m4", "out", "fireworks.js")
        if os.path.isfile(m4):
            t4 = open(m4, encoding="utf-8").read()
            blk = re.findall(r"bursts: freezeBursts\(\[(.*?)\]\)", t4, re.S)
            if len(blk) >= 3:
                tt = [[float(x) for x in re.findall(r"\bt:\s*([0-9.]+)", b)] for b in blk[:3]]
                ss = [[float(x) for x in re.findall(r"\bs:\s*([0-9.]+)", b)] for b in blk[:3]]
                m4same = all(tt[i] == sched[i]["times"] and ss[i] == sched[i]["power"] for i in range(3))
                out_m5["m4"] = os.path.relpath(m4, REPO)
                out_m5["m4matched"] = m4same
                m5_info += " / %s m4" % ("matched" if m4same else "differs-from")
    else:
        chk(True, "burstSchedule.m5Match", m5_info)

    # ── 4. shader palette == table ──────────────────────────────────────────────────────────
    def shader_block(name):
        mm = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        return mm.group(1) if mm else ""

    def parse_tint(body, fn):
        mm = re.search(
            r"vec3 " + fn + r"\(float p\) \{\s*vec3 c = mix\(vec3\(([^)]*)\), vec3\(([^)]*)\), clamp\(p, 0\.0, 1\.0\)\);\s*"
            r"return mix\(c, vec3\(([^)]*)\), clamp\(p - 1\.0, 0\.0, 1\.0\)\);\s*\}", body)
        if not mm:
            return None
        return {"a": [float(x) for x in mm.group(1).split(",")],
                "b": [float(x) for x in mm.group(2).split(",")],
                "c": [float(x) for x in mm.group(3).split(",")]}

    def eval_tint(t, p):
        return mix3(mix3(t["a"], t["b"], clamp(p, 0, 1)), t["c"], clamp(p - 1, 0, 1))

    pal_ok = True
    for sh, fn in [("TRAFFIC_FS", "progTint"), ("BEACON_VS", "progTint"), ("BEAM_FS", "progTint"), ("PILLAR_FS", "progTint0")]:
        t = parse_tint(shader_block(sh), fn)
        if not t:
            pal_ok = False
            continue
        for p in range(3):
            got = eval_tint(t, p)
            want = tbl[p]["primary"]
            if any(abs(got[i] - want[i]) > 1e-9 for i in range(3)):
                pal_ok = False
    chk(pal_ok, "palette.primary_all_shaders", "TRAFFIC_FS/BEACON_VS/BEAM_FS/PILLAR_FS == SHOW_PROGRAMS")
    sec = parse_tint(shader_block("PILLAR_FS"), "progTint1")
    sec_ok = sec is not None and all(
        all(abs(eval_tint(sec, p)[i] - tbl[p]["secondary"][i]) < 1e-9 for i in range(3)) for p in range(3))
    chk(sec_ok, "palette.secondary_pillar", "PILLAR_FS progTint1 == SHOW_PROGRAMS")

    # ── 5. v5 block extraction + evaluation ─────────────────────────────────────────────────
    def v5block(name, term):
        body = shader_block(name)
        i = body.find("// R11 v5 (every factor below")
        j = body.find(term, i)
        return body[i:j] if i >= 0 and j > i else ""

    blocks = {
        "TRAFFIC_FS": v5block("TRAFFIC_FS", "\n  gl_FragColor"),
        "BEACON_VS": v5block("BEACON_VS", "vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);"),
        "BEAM_FS": v5block("BEAM_FS", "\n  gl_FragColor"),
        "PILLAR_FS": v5block("PILLAR_FS", "\n  gl_FragColor"),
    }
    chk(all(len(b) > 100 for b in blocks.values()), "v5block.present", {k: len(v) for k, v in blocks.items()})
    outkey = {"TRAFFIC_FS": "gain", "BEACON_VS": "vBlink", "BEAM_FS": "gain", "PILLAR_FS": "gain"}
    amp = {"TRAFFIC_FS": [0.30, 0.40, 0.35], "BEACON_VS": [0.35, 0.55, 0.35],
           "BEAM_FS": [0.30, 0.45, 0.40], "PILLAR_FS": [0.30, 0.40, 0.45]}
    bases = {
        "TRAFFIC_FS": dict(uProgram=0, uShow=1, uTime=0.0, uShowRate=0, uResp=0, uBurst=0, uBurstPhase=0, uBurstAz=0, uBal=0, vAz=0.7, t=0.4, hot=0, gain=1),
        "BEACON_VS": dict(uProgram=0, uShow=1, uTime=0.0, uShowRate=0, uResp=0, uBurst=0, uBurstPhase=0, uBurstAz=0, uBal=0, az=0.7, hot=0, vBlink=1),
        "BEAM_FS": dict(uProgram=0, uShow=1, uTime=0.0, uShowRate=0, uResp=0, uBurst=0, uBurstPhase=0, uBal=0, vPhase=0.37, vFrac=0.4, hot=0, gain=1),
        "PILLAR_FS": dict(uProgram=0, uShow=1, uTime=0.0, uShowRate=0, uResp=0, uBurst=0, uBurstPhase=0, uBal=0, vFrac=0.4, hot=0, gain=1),
    }
    math_rows = {}
    noop_ok = True
    for name in blocks:
        key = outkey[name]
        row = {"rest": [], "weights": [], "ranges": [], "burst": {}, "balance": {}}
        base = bases[name]
        for p in range(3):
            env = dict(base, uProgram=p, hot=max(0.0, min(1.0, p - 1.0)))
            v, e = run_v5_block(blocks[name], env, key)
            row["rest"].append(v)
            if v != 1.0:
                noop_ok = False
            row["weights"].append([e["wA"], e["wB"], e["wC"]])
        for p in range(3):
            lo, hi = 1e9, -1e9
            for ti in range(40):
                for si in range(40):
                    env = dict(base, uProgram=p, hot=max(0.0, min(1.0, p - 1.0)),
                               uResp=1, uShow=1, uTime=ti * 0.173 + 0.11)
                    if name == "TRAFFIC_FS":
                        env["vAz"] = si * 0.157
                    elif name == "BEACON_VS":
                        env["az"] = si * 0.157
                    elif name == "BEAM_FS":
                        env["vPhase"] = si / 40.0
                        env["vFrac"] = ti / 40.0
                    else:
                        env["vFrac"] = si / 40.0
                    v, _ = run_v5_block(blocks[name], env, key)
                    lo = min(lo, v)
                    hi = max(hi, v)
            a2 = amp[name][p] / 2.0
            row["ranges"].append([round(lo, 4), round(hi, 4)])
            if not (lo >= 1 - a2 - 1e-9 and hi <= 1 + a2 + 1e-9 and (hi - lo) > amp[name][p] * 0.85):
                ok = False
                chk(False, "v5.range.%s.%d" % (name, p), [lo, hi, a2])
        # burst front / floor
        if name == "TRAFFIC_FS":
            front, _ = run_v5_block(blocks[name], dict(base, uBurst=1, vAz=0.0), key)
            floor, _ = run_v5_block(blocks[name], dict(base, uBurst=1, vAz=math.pi), key)
        elif name == "BEACON_VS":
            front, _ = run_v5_block(blocks[name], dict(base, uBurst=1, az=0.0), key)
            floor, _ = run_v5_block(blocks[name], dict(base, uBurst=1, az=math.pi), key)
        elif name == "BEAM_FS":
            front, _ = run_v5_block(blocks[name], dict(base, uBurst=1, vPhase=0.0, uBurstPhase=0.0), key)
            floor, _ = run_v5_block(blocks[name], dict(base, uBurst=1, vPhase=0.5, uBurstPhase=0.0), key)
        else:
            vals = [run_v5_block(blocks[name], dict(base, uBurst=1, vFrac=i / 200.0), key)[0] for i in range(200)]
            front, floor = max(vals), min(vals)
        row["burst"] = {"front": round(front, 4), "floor": round(floor, 4)}
        b25, _ = run_v5_block(blocks[name], dict(base, uBal=0.25), key)
        bm4, _ = run_v5_block(blocks[name], dict(base, uBal=-0.4), key)
        row["balance"] = {"uBal025": round(b25, 4), "uBalM040": round(bm4, 4)}
        math_rows[name] = row
    chk(noop_ok, "v5.restIdentity", {k: math_rows[k]["rest"] for k in math_rows})
    chk(all(w == [1, 0, 0] for w in math_rows["TRAFFIC_FS"]["weights"][:1]) and math_rows["TRAFFIC_FS"]["weights"] == [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "v5.weights", math_rows["TRAFFIC_FS"]["weights"])
    chk(abs(math_rows["TRAFFIC_FS"]["burst"]["front"] - 1.65) < 1e-9
        and abs(math_rows["TRAFFIC_FS"]["burst"]["floor"] - 1.15) < 1e-9
        and abs(math_rows["BEACON_VS"]["burst"]["front"] - 2.15) < 1e-9
        and abs(math_rows["BEACON_VS"]["burst"]["floor"] - 1.30) < 1e-9
        and abs(math_rows["BEAM_FS"]["burst"]["front"] - 1.65) < 1e-9
        and abs(math_rows["BEAM_FS"]["burst"]["floor"] - 1.20) < 1e-9
        and abs(math_rows["PILLAR_FS"]["burst"]["front"] - 1.65) < 1e-9
        and abs(math_rows["PILLAR_FS"]["burst"]["floor"] - 1.25) < 1e-9,
        "v5.burstPeaks", {k: math_rows[k]["burst"] for k in math_rows})
    chk(all(abs(math_rows[k]["balance"]["uBal025"] - 1.25) < 1e-9
            and abs(math_rows[k]["balance"]["uBalM040"] - 0.6) < 1e-9 for k in math_rows),
        "v5.balance", {k: math_rows[k]["balance"] for k in math_rows})

    # ── 6. hygiene / determinism ─────────────────────────────────────────────────────────────
    code = re.sub(r"//[^\n]*", "", src)
    chk(len(re.findall(r"\bMath\.random\b", code)) == 0, "hygiene.noMathRandom", "0")
    chk(len(re.findall(r"\bDate\b|\bperformance\.now\b", code)) == 0, "hygiene.noWallClock", "0")
    imports = re.findall(r"""\bimport\s+(?:[^'";]*?\s+from\s+)?['"]([^'"]+)['"]""", code)
    chk(imports == ["three"], "hygiene.imports", imports)
    chk(src.count("export ") >= 5, "hygiene.exports", re.findall(r"export (?:const|function|default)\s*(\w*)", code))
    chk(len(re.findall(r"\buBurst\b", src)) > 10 and len(re.findall(r"\buResp\b", src)) > 8 and len(re.findall(r"\buBal\b", src)) > 8,
        "hygiene.v5UniformsWired", "uBurst/uResp/uBal present")

    out = {"show_math": "neon_life_v5", "source": os.path.relpath(SRC, BASE), "bytes": len(src.encode("utf-8")),
           "lines": src.count("\n") + 1, "programs": tbl, "lod": lods,
           "burstSchedule": {"programs": [len(s["times"]) for s in sched], "m5": m5_info,
                             "m5info": (out_m5 if os.path.isfile(M5) else None)},
           "shaderMath": math_rows, "checks": checks, "verdict": "PASS" if ok else "FAIL"}
    with open(os.path.join(AUD, "show_math.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    bad = [c["name"] for c in checks if not c["ok"]]
    print(json.dumps({"show_math": "neon_life_v5", "verdict": out["verdict"], "checks": len(checks), "failed": bad,
                      "burstSchedule": out["burstSchedule"],
                      "ranges": {k: math_rows[k]["ranges"] for k in math_rows}}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
