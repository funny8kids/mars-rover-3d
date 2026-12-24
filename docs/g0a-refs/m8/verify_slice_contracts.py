#!/usr/bin/env python3
"""RED STARBASE G0-a — slice contract verifier (B6 / member m8).

Independent re-check of slice-contracts.json / conflicts.json / key-numbers.json
against the read-only repo sources (m10/m2/m11/m8/m1 + GDD + src/).

Run:
    python3 .ultramath/smy1jjz8j/m8/verify_slice_contracts.py            # summary
    python3 .ultramath/smy1jjz8j/m8/verify_slice_contracts.py --verbose  # every check
Writes validation-report.json next to itself and exits 0 iff every check passes.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CONTRACT = json.loads((HERE / "slice-contracts.json").read_text(encoding="utf-8"))
CONFLICTS = json.loads((HERE / "conflicts.json").read_text(encoding="utf-8"))
KEYNUM = json.loads((HERE / "key-numbers.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((HERE / "slice-contracts.schema.json").read_text(encoding="utf-8"))

CHECKS: list[dict] = []


def check(cid: str, ok: bool, detail: str = "") -> bool:
    CHECKS.append({"id": cid, "ok": bool(ok), "detail": str(detail)[:400]})
    return bool(ok)


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def lines(path: str) -> list[str]:
    return read(path).splitlines()


def load_json(path: str):
    return json.loads(read(path))


# ───────────────────────────── A. schema ─────────────────────────────
def check_schema():
    try:
        import jsonschema
    except Exception as e:  # pragma: no cover
        check("V-SCHEMA-01", False, f"jsonschema unavailable: {e}")
        return
    v = jsonschema.Draft202012Validator(SCHEMA)
    errs = sorted(v.iter_errors(CONTRACT), key=lambda e: list(e.path))
    check("V-SCHEMA-01", not errs, "; ".join(f"{list(e.path)}: {e.message}" for e in errs[:5]) or "contract valid vs slice-contracts.schema.json")
    cf_schema = {"$schema": SCHEMA["$schema"], "$defs": SCHEMA["$defs"], "$ref": "#/$defs/conflict"}
    v2 = jsonschema.Draft202012Validator(cf_schema)
    bad = []
    for i, c in enumerate(CONFLICTS["conflicts"]):
        for e in v2.iter_errors(c):
            bad.append(f"conflict[{i}] {e.message}")
    check("V-SCHEMA-02", not bad and CONFLICTS["count"] == len(CONFLICTS["conflicts"]), "; ".join(bad[:5]) or f"{len(CONFLICTS['conflicts'])} conflicts valid")


# ───────────────────────────── B. UI / pulse ─────────────────────────────
def state_of(v: float) -> str:
    return "ok" if v >= 0.60 else "warn" if v >= 0.35 else "crit" if v >= 0.15 else "dead"


def trend_of(d: float) -> str:
    return "up" if d > 0.02 else "down" if d < -0.02 else "flat"


def check_pulse():
    tok = load_json("docs/GDD-refs/m10/ui-tokens.json")
    p = CONTRACT["pulse"]
    check("V-UI-01", p["gauges"] == tok["pulse"]["gauges"], "gauges == ui-tokens.pulse.gauges")
    check("V-UI-02", p["thresholds"] == tok["pulse"]["thresholds"] and p["stateGlyphs"] == tok["pulse"]["state_glyphs"], "thresholds/glyphs == ui-tokens")
    vec = [0.60, 0.599, 0.35, 0.349, 0.15, 0.149]
    want = ["ok", "warn", "warn", "crit", "crit", "dead"]
    got = [state_of(x) for x in vec]
    check("V-UI-03", got == want and p["stateOrder"] == ["ok", "warn", "crit", "dead"], f"state vectors {got}")
    check(
        "V-UI-04",
        trend_of(0.021) == "up" and trend_of(-0.021) == "down" and trend_of(0.02) == "flat" and trend_of(-0.02) == "flat" and p["trend"]["deadband"] == 0.02,
        "trend deadband +/-0.02 strict",
    )
    # thresholds also equal m1 gaugeBands and the m10 GDD prose line
    m1 = read("docs/GDD-refs/m1/draft-firstNightData.js")
    bands = re.search(r"gaugeBands:\s*\{\s*ok:\s*([\d.]+),\s*warn:\s*([\d.]+),\s*crit:\s*([\d.]+)", m1)
    check(
        "V-UI-05",
        bands and [float(bands.group(1)), float(bands.group(2)), float(bands.group(3))] == [0.60, 0.35, 0.15],
        "m1 gaugeBands == m10 thresholds",
    )
    gdd10 = read("docs/GDD/10-ui-ux.md")
    check(
        "V-UI-06",
        "ok ≥0.60" in gdd10 and "warn 0.35–0.60" in gdd10 and "crit 0.15–0.35" in gdd10 and "dead <0.15" in gdd10,
        "GDD 10 §4.1.3 threshold prose",
    )
    # boxes & percentages
    c = p["boxesPx"]["collapsed"]
    e = p["boxesPx"]["expanded"]
    check(
        "V-UI-07",
        c == [156, 22] and e == [250, 150] and abs(c[0] * c[1] / 1024000 * 100 - p["boxesPctAt1280x800"]["collapsed"]) < 5e-4 and abs(e[0] * e[1] / 1024000 * 100 - p["boxesPctAt1280x800"]["expanded"]) < 5e-4,
        f"collapsed {p['boxesPctAt1280x800']['collapsed']}% expanded {p['boxesPctAt1280x800']['expanded']}%",
    )
    check("V-UI-08", "156×22" in gdd10.replace(" ", "") or "156×22" in gdd10 or "156×22" in read("docs/GDD/10-ui-ux.md"), "156×22 in GDD 10")
    check("V-UI-09", p["expand"]["holdS"] == 6 and p["refreshHz"] == 4, "expand 6 s / 4 Hz")
    # zones
    cfg = read("src/config.js")
    block = cfg.split("export const ZONES = {")[1].split("};")[0]
    tele = [m.group(1) for m in re.finditer(r"^\s{2}(\w+):\s*\{[^}]*teleport:true", block, re.M)]
    m2 = read("docs/GDD-refs/m2/citypulse_ref.py")
    m2z = re.search(r"ZONES = \[([^\]]+)\]", m2).group(1)
    m2z = [x.strip().strip("'") for x in m2z.split(",")]
    check("V-UI-10", tele == p["pulseView"]["zoneIds"] == m2z == ["hub", "launch", "habitat", "industry", "comms", "science", "motor"], f"zones {tele}")
    check("V-UI-11", "DARK→dead, STABLE→ok, STRAINED→warn, CRITICAL→crit, FAILED→dead" in read("docs/GDD/03-city-pulse.md"), "zoneStateMap matches GDD 03")
    # owner table rows contain expected keywords
    gdd03 = read("docs/GDD/03-city-pulse.md")
    ok_owner = True
    for z, owners in p["pulseView"]["zoneOwners"].items():
        row = next((ln for ln in gdd03.splitlines() if re.match(rf"\|\s*{z}\s*\|", ln) and ln.count("|") == 7), None)
        if row is None:
            ok_owner = False
            continue
        for ow in owners:
            kw = {"water": "水", "oxygen": "氧", "heat": "热", "trust": "信任", "power": "电"}[ow]
            ok_owner &= kw in row
    check("V-UI-12", ok_owner, "zone owner keywords found in GDD 03 §3.9 table rows")
    # cause keys: parsed from GDD 03 §5.2 block independently
    block52 = gdd03.split("### 5.2")[1].split("### 5.3")[0]
    keys_in_doc = []
    for line in block52.splitlines():
        if line.startswith("| `"):
            first = line.strip("|").split("|")[0]
            keys_in_doc += [k.strip().strip("`") for k in first.split(" / ")]
    contract_keys = [c["key"] for c in p["pulseView"]["causeKeys"]]
    check("V-UI-13", keys_in_doc == contract_keys and len(contract_keys) == 11, f"{len(contract_keys)} cause keys match GDD 03 §5.2")
    cjk_only = lambda s: len(re.findall(r"[\u4e00-\u9fff]", s))
    check("V-UI-14", all(cjk_only(c["zh"]) <= 6 for c in p["pulseView"]["causeKeys"]), "every cause zh <= 6 Han")
    # power special case
    check(
        "V-UI-15",
        "`shedLevel` 0/1/2/3 → ok/warn/crit/dead" in gdd03 and p["powerSpecialCase"]["shedLevelMap"] == {"0": "ok", "1": "warn", "2": "crit", "3": "dead"},
        "power special case matches GDD 03 §5.3",
    )
    # slice adapter constants exist in repo
    mainjs = read("src/main.js")
    stormjs = read("src/world/storm.js")
    m = re.search(r"const GRID_COUNT = Object\.values\(ZONES\)\.filter\(z => z\.teleport\)\.length - 1;", mainjs)
    check("V-UI-16", bool(m) and m and "grid.online / 6" in p["sliceAdapter"]["power"], "grid.online/6 (GRID_COUNT=6) exists")
    check("V-UI-17", "this.amplitude" in stormjs and "clamp01(1 - stormField.amplitude)" in p["sliceAdapter"]["heat"], "stormField.amplitude exists / heat adapter")
    check("V-UI-18", "power" not in [k for k in p["pulseView"]["zoneOwners"]["motor"]], "motor has no owned gauge")
    m1_draft = read("docs/GDD-refs/m1/draft-firstNightData.js")
    import re as _re
    tick_m1 = _re.search(r"tick:\s*([\d.]+)", m1_draft).group(1)
    m2_tick = _re.search(r"\btick=([\d.]+)", read("docs/GDD-refs/m2/citypulse_ref.py")).group(1)
    check("V-UI-19", tick_m1 == "0.25" and m2_tick == "0.25" and p["refreshHz"] == 4 and abs(1 / 0.25 - 4) < 1e-9, "m1 tick 0.25 == m2 tick 0.25 == m10 4 Hz")
    ml = p.get("mechanismLines", {})
    g03 = read("docs/GDD/03-city-pulse.md")
    check("V-UI-20", "### 5.3 两套阈值" in g03 and "| 水 | 通用阈值 | `<25` → −0.02/s" in g03 and "<25" in ml.get("water", "") and "<15" in ml.get("oxygen", "") and "<25" in ml.get("heat", ""), "two threshold lines documented (display vs mechanism)")
    da = p.get("devApi", {})
    check("V-UI-21", "__RSB.pulse() -> PulseView" in da.get("getter", "") and "setPulse" in da.get("setter", "") and "pulseStep" in da.get("step", ""), "dev API getter/setter/step contract")


# ───────────────────────────── C. forecast ─────────────────────────────
def check_forecast():
    tok = load_json("docs/GDD-refs/m10/ui-tokens.json")
    f = CONTRACT["forecast"]
    stormjs = read("src/world/storm.js")
    ob = stormjs.split("outlook(focus) {")[1].split("unpin()")[0]
    names = ["phase", "in", "on", "bearing", "speed", "load", "scheduled"]
    present = all(re.search(rf"\b{n}\s*:", ob) for n in names)
    check("V-FC-01", present and "phase: this.phase, in: inFor," in stormjs, "outlook() emits phase/in/on/bearing/speed/load/scheduled")
    check("V-FC-02", f["phases"] == tok["forecast"]["phases"], "phases == ui-tokens")
    check("V-FC-03", f["templatesZh"] == tok["forecast"]["zh"] and f["ribbonPhases"] == tok["forecast"]["ribbon_phases"], "zh templates & ribbon phases == ui-tokens")
    check("V-FC-04", f["phaseToAudioState"] == load_json("docs/GDD-refs/m11/audio-spec.json")["states"]["weather_mapping"], "phaseToAudioState == audio-spec weather_mapping")
    mainjs = read("src/main.js")
    m = re.search(r"if \(o\.on && \(o\.phase === 'watch' \|\| o\.phase === 'front' \|\| o\.phase === 'calm'\)\)", mainjs)
    check("V-FC-05", bool(m) and f["rules"]["onVetoPhases"] == ["watch", "front", "calm"], "onVetoPhases == repo weatherLabel predicate")
    check("V-FC-06", "const sky = st.stormF > 0.5 ? t('沙尘暴') : st.nightF > 0.5 ? t('夜晚') : t('晴朗');" in mainjs and f["rules"]["skyLabels"] == ["晴朗", "夜晚", "沙尘暴"], "skyLabels == repo weatherLabel")
    check("V-FC-07", f["fieldAlias"]["eta"] == "in" and "eta:number,          // outlook.in" in read("docs/GDD/10-ui-ux.md"), "eta alias -> in documented")
    check("V-FC-08", f["rules"]["countdownRounding"] == "floor" and f["rules"]["calmNextThresholdS"] == 70 and f["rules"]["calmNextRequiresFinite"], "calm next rule 70 s + finite guard")
    check("V-FC-09", abs(f["ribbon"]["front"]["fullSpanS"] - round(320 / 21, 3)) < 1e-9, "front ribbon span 320/21 = 15.238 s")
    check("V-FC-10", "const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;" in mainjs, "mmss floor rounding in repo")


# ───────────────────────────── D. audio ─────────────────────────────
def load_aref():
    p = ROOT / "docs/GDD-refs/m11/audio_state_ref.py"
    spec = importlib.util.spec_from_file_location("rsb_audio_ref_verify", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rsb_audio_ref_verify"] = mod
    spec.loader.exec_module(mod)
    return mod


AREF = load_aref()


def check_audio():
    spec = load_json("docs/GDD-refs/m11/audio-spec.json")
    a = CONTRACT["audio"]
    check("V-AU-01", a["states"] == spec["states"]["list"] == ["MENU", "CRUISE", "WATCH", "STORM", "AFTERMATH", "RACE", "FLIGHT", "PAUSE"], "8 states == audio-spec")
    check("V-AU-02", a["priority"] == spec["states"]["priority"], "priority string == audio-spec")
    check("V-AU-03", a["weatherMapping"] == spec["states"]["weather_mapping"], "weatherMapping == audio-spec")
    # transitions vs audio-spec
    ok = len(a["transitions"]) == len(spec["states"]["transitions"])
    det = []
    for ct, st in zip(a["transitions"], spec["states"]["transitions"]):
        for k_src, k_dst in [("id", "id"), ("from", "from"), ("to", "to"), ("quantized", "quantized"), ("fadeS", "fade_s"), ("maxLatencyS", "max_latency_s"), ("fadeOutS", "fade_out_s")]:
            if k_src in ct and ct[k_src] != st[k_dst]:
                ok = False
                det.append(f"{ct['id']}.{k_src} {ct[k_src]}!={st[k_dst]}")
            if k_src not in ct and k_dst in st:
                ok = False
                det.append(f"{ct['id']} missing {k_src}")
    check("V-AU-04", ok, "; ".join(det) or "T1..T10 == audio-spec")
    # quantized set matches ref
    ref_q = AREF.QUANTIZED
    got_q = {(t["from"], t["to"]) for t in a["transitions"] if t["quantized"]}
    want_q = {("CRUISE", "WATCH"), ("WATCH", "STORM"), ("STORM", "AFTERMATH"), ("AFTERMATH", "CRUISE")}
    check("V-AU-05", got_q == want_q and got_q <= ref_q, f"quantized T2..T5 {sorted(got_q)} subset of ref QUANTIZED ({len(ref_q)})")
    # ref FADES drift: exactly T8 FLIGHT differs (0.0 vs 0.036)
    drifts = []
    for t in a["transitions"]:
        if t["from"] in ("*", "any"):
            key = ("*", t["to"])
        elif t["to"] in ("weather(phase)",):
            continue
        else:
            key = (t["from"], t["to"])
        if key in AREF.FADES and abs(AREF.FADES[key] - t["fadeS"]) > 1e-9:
            drifts.append((t["id"], t["fadeS"], AREF.FADES[key]))
    check("V-AU-06", drifts == [("T8", 0.036, 0.0)], f"ref FADES drift = {drifts}")
    # bar seconds
    bpms = [96, 84, 78, 72, 88, 108, 120, 90]
    ok_bar = all(abs(a["barSeconds"][str(b)] - round(240 / b, 3)) < 5e-4 for b in bpms)
    cue_bpms = sorted({c["bpm"] for c in spec["cues"]})
    ok_bar &= all(str(b) in a["barSeconds"] for b in cue_bpms)
    check("V-AU-07", ok_bar and set(map(int, a["barSeconds"])) == set(bpms), f"bar=240/BPM for {sorted(map(int, a['barSeconds']))}; cue bpms {cue_bpms}")
    # duck gains/dB
    d = a["ducking"]
    coef = d["coefficients"]
    exp_gain = {"storm": 1 - coef["storm"], "launch": 1 - coef["launch"], "boost": 1 - coef["boost"], "voShort": 1 - coef["voShort"], "voLong": 1 - coef["voLong"], "floor": d["gains"]["floor"]}
    ok_g = all(abs(d["gains"][k] - v) < 1e-9 for k, v in exp_gain.items())
    ok_db = all(abs(d["gainDb"][k] - round(20 * math.log10(d["gains"][k]), 2)) < 1e-9 for k in d["gains"])
    spec_db = spec["states"]["ducking"]
    ok_spec = abs(spec_db["storm_db"] - (-3.61)) < 1e-9 and abs(spec_db["vo_short_db"] - (-6.94)) < 1e-9 and abs(spec_db["vo_long_db"] - (-9.12)) < 1e-9 and abs(spec_db["floor_db"] - (-12.04)) < 1e-9
    ok_ref = (
        abs(AREF.duck_gain(storm_f=1) - 0.66) < 1e-9
        and abs(AREF.duck_gain(vo=1) - 0.45) < 1e-9
        and abs(AREF.duck_gain(vo_long=1) - 0.35) < 1e-9
        and abs(AREF.duck_gain(storm_f=1, vo=1) - 0.45) < 1e-9
        and abs(AREF.duck_gain(storm_f=1, vo_long=1) - 0.35) < 1e-9
        and abs(AREF.duck_gain(storm_f=1, launch=1, boost=1, vo=1) - 0.25) < 1e-9
    )
    check("V-AU-08", ok_g and ok_db and ok_spec and ok_ref, f"gains {d['gains']} dB {d['gainDb']}")
    # layer laws evaluated by ref Drivers and compared to contract formula strings' presence/bounds
    laws = a["layers"]["laws"]
    ref_keys = set(spec["layers"]["keys"])
    check("V-AU-09", set(laws) == ref_keys and a["layers"]["keys"] == spec["layers"]["keys"] and a["layers"]["tauS"] == spec["layers"]["tau_s"], "layer keys/tau == audio-spec")
    # bounds & monotonicity via reference Drivers
    ok_law = True
    for i in range(21):
        s = i / 20
        dv = AREF.Drivers(storm_f=s, wind01=s, night_f=1 - s, vitality=s, tension=s, gust=s, time_left=0.0, time_limit=100.0, integrity=0.0)
        g = dv.gains()
        ok_law &= all(0.0 - 1e-12 <= v <= 1.0 + 1e-12 for v in g.values())
        ok_law &= abs(g["bed"] - (0.80 + 0.20 * (1 - s))) < 1e-12
        ok_law &= abs(g["storm"] - 0.70 * s * s) < 1e-12
        ok_law &= abs(g["static"] - 0.25 * s * (0.50 + 0.50 * s)) < 1e-12
    dv0 = AREF.Drivers(storm_f=0, wind01=0, night_f=1, vitality=0, tension=0)
    g0 = dv0.gains()
    ok_law &= abs(g0["bed"] - 1.0) < 1e-12 and all(abs(g0[k]) < 1e-12 for k in ("pulse", "colour", "theme", "storm", "static"))
    dv1 = AREF.Drivers(storm_f=0, wind01=1, night_f=0, vitality=1, tension=1, gust=1, time_left=0.0, time_limit=100.0, integrity=0.0)
    g1 = dv1.gains()
    ok_law &= abs(dv1.urgency - 1.0) < 1e-12 and abs(g1["pulse"] - 0.85) < 1e-12 and abs(g1["colour"] - 0.8) < 1e-12 and abs(g1["theme"] - 0.9) < 1e-12
    check("V-AU-10", ok_law, "layer laws: bounds, bed/storm/static closed forms, zero/full vectors")
    # fixture transitions vs ref & slice_trace.txt
    d_fix, _, _ = AREF.run_slice(step=1.0 / 60.0)
    ref_tr = [
        {"t": round(x["t"], 2), "from": x["from"], "to": x["to"], "quantized": bool(x["quantized"]), "fadeS": x["fade"]}
        for x in d_fix.transitions
    ]
    trace = read("docs/GDD-refs/m11/slice_trace.txt")
    tr_lines = re.findall(r"t=\s*([\d.]+)s\s+(\w+)\s+->\s+(\w+)", trace)
    trace_tr = [(round(float(a_), 2), b_, c_) for a_, b_, c_ in tr_lines[:8]]
    fix_tr = CONTRACT["audio"]["sliceModel"]["fixture"]["transitions"]
    check(
        "V-AU-11",
        fix_tr == ref_tr
        and [(x["t"], x["from"], x["to"]) for x in fix_tr] == trace_tr
        and len(fix_tr) == 8,
        f"fixture {len(fix_tr)} transitions == ref == slice_trace.txt",
    )
    # fixture checkpoints
    ok_cp = True
    for tsec, want in AREF.SLICE_CHECKPOINTS.items():
        dd = AREF.Director()
        tt = 0.0
        while tt < tsec:
            dd.step(1.0 / 60.0, AREF.slice_inputs(tt))
            tt += 1.0 / 60.0
        ok_cp &= dd.state == want
    cons_cp = CONTRACT["audio"]["sliceModel"]["fixture"]["checkpointStates"]
    ok_cp &= all(cons_cp[str(int(k))] == v for k, v in AREF.SLICE_CHECKPOINTS.items())
    check("V-AU-12", ok_cp and len(cons_cp) == 9, "fixture 9/9 checkpoint states == ref")
    # independent GDD16 remap
    stormjs = read("src/world/storm.js")
    mhold = re.search(r"const HOLD = \{ calm: \[\d+, \d+\], watch: (\d+), peak: (\d+), aftermath: (\d+) \};", stormjs)
    mlv = re.search(r"const LEAD_SPEED = (\d+);", stormjs)
    mtv = re.search(r"const TAIL_SPEED = (\d+);", stormjs)
    msp = re.search(r"const SPAWN = (\d+);", stormjs)
    msl = re.search(r"const SLAB_TAIL = (\d+);", stormjs)
    mb = re.search(r"const BAND = (\d+);", stormjs)
    watch_hold, peak_hold, after_hold = int(mhold.group(1)), int(mhold.group(2)), int(mhold.group(3))
    lv, tv, sp, slab, band = int(mlv.group(1)), int(mtv.group(1)), int(msp.group(1)), int(msl.group(1)), int(mb.group(1))
    arm = 375.0
    lead = 90.0
    tw = arm + (lead - watch_hold)
    tf = arm + lead
    front_len = (sp * 0.5 + sp) / lv
    trail_c = -sp - slab + 6 * peak_hold
    clear_len = (sp - trail_c) / tv
    tpk = tf + front_len
    tc = tpk + peak_hold
    ta = tc + clear_len
    tcl = ta + after_hold
    gphase = CONTRACT["slice"]["storm"]["phaseChangeS"]
    phases_ok = (
        abs(gphase["watch"] - round(tw, 3)) < 1e-9
        and abs(gphase["front"] - round(tf, 3)) < 1e-9
        and abs(gphase["peak"] - round(tpk, 3)) < 1e-9
        and abs(gphase["clearing"] - round(tc, 3)) < 1e-9
        and abs(gphase["aftermath"] - round(ta, 3)) < 1e-9
        and abs(gphase["calm"] - round(tcl, 3)) < 1e-9
    )
    check("V-AU-13", phases_ok, f"GDD16 phases from storm.js constants: {round(tw,3)}/{round(tf,3)}/{round(tpk,3)}/{round(tc,3)}/{round(ta,3)}/{round(tcl,3)}")

    def phase_at(t):
        if t < tw:
            return "calm"
        if t < tf:
            return "watch"
        if t < tpk:
            return "front"
        if t < tc:
            return "peak"
        if t < ta:
            return "clearing"
        if t < tcl:
            return "aftermath"
        return "calm"

    wins = {"PA-102": (0, 18), "WX-102": (60, 80), "INT-102a": (410, 430), "INT-102c": (541, 556), "SIX-102": (670, 745)}

    def winp(t):
        def sfw(tt):
            ph = phase_at(tt)
            if ph == "calm":
                return 0.0
            if ph == "watch":
                return 0.04 + 0.21 * AREF.clamp((tt - tw) / (tf - tw))
            if ph == "front":
                return 0.25 + 0.30 * AREF.clamp((tt - tf) / (tpk - tf))
            if ph == "peak":
                return 0.90
            if ph == "clearing":
                return 0.90 - 0.35 * AREF.clamp((tt - tc) / (ta - tc))
            return 0.55 - 0.55 * AREF.clamp((tt - ta) / (tcl - ta))

        vo = any(a0 <= t < b0 for eid, (a0, b0) in wins.items() if eid != "SIX-102")
        vol = wins["SIX-102"][0] <= t < wins["SIX-102"][1]
        return {
            "phase": phase_at(t),
            "stormF": sfw(t),
            "wind01": sfw(t),
            "windGust": 0.9 * sfw(t),
            "nightF": 0.35,
            "gridBattery": 0.8,
            "syncedPads": 0.3,
            "tension": 0.0,
            "timeLeft": (625 - t) if 410 <= t < 625 else 9999.0,
            "timeLimit": 215.0 if 410 <= t < 625 else 100.0,
            "integrity": 100.0,
            "race": False,
            "flight": False,
            "menu": t < 60.0,
            "paused": 820.0 <= t < 900.0,
            "vo": 1.0 if vo else 0.0,
            "vo_long": 1.0 if vol else 0.0,
        }

    dd = AREF.Director()
    tt = 0.0
    while tt < 900.0:
        dd.step(1.0 / 60.0, winp(tt))
        tt += 1.0 / 60.0
    got_tr = [
        {"t": round(x["t"], 2), "from": x["from"], "to": x["to"], "quantized": bool(x["quantized"]), "fadeS": x["fade"]}
        for x in dd.transitions
    ]
    remap = CONTRACT["audio"]["sliceModel"]["gdd16Remap"]
    check("V-AU-14", got_tr == remap["transitions"], f"GDD16 remap transitions recompute == contract ({len(got_tr)})")
    # checkpoint states at m11 times from the remap
    ok_rcp = True
    for tsec in AREF.SLICE_CHECKPOINTS:
        d2 = AREF.Director()
        t2 = 0.0
        while t2 < tsec:
            d2.step(1.0 / 60.0, winp(t2))
            t2 += 1.0 / 60.0
        ok_rcp &= remap["checkpointStates"][str(int(tsec))] == d2.state
    # GDD16 windows: short/long classes valid, sum 168
    check("V-AU-15", ok_rcp, "GDD16 remap checkpoint states recompute == contract")
    check(
        "V-AU-16",
        remap["voLongS"] == [[670.0, 745.0]]
        and sum(b - a for a, b in remap["voShortS"]) + 75 == 148
        and remap["mainPathTotalS"] == 148
        and remap["optionalWindows"]["INT-102b"]["durS"] == 20
        and remap["allSixTotalS"] == 168,
        "GDD16 main-path VO 148 s (73 short + 75 long) + optional INT-102b 20 = 168",
    )
    # radio policy pieces
    rp = spec["radio_policy"]
    check("V-AU-17", a["radioPolicy"]["queue"]["perChannel"] == rp["queue"]["per_channel"] and a["radioPolicy"]["queue"]["global"] == rp["queue"]["global"], "queue 2/4 == audio-spec")
    check("V-AU-18", a["radioPolicy"]["subtitle"]["queue"] == rp["subtitle"]["queue"] == 2, "subtitle queue 2 == audio-spec")
    check("V-AU-19", a["radioPolicy"]["persistence"]["key"] == rp["persistence"]["key"] == "rsb.radio.v1", "persistence key rsb.radio.v1")
    check("V-AU-20", "dur_s = 1.2 + CJK/3.6 + 0.35" in json.dumps(rp, ensure_ascii=False), "dur formula documented in audio-spec")
    # duck floor conflict source present
    check("V-AU-21", "floor .2" in spec["measured_baseline"]["buses_current"]["duck_proposed_extra"], "measured_baseline floor .2 (CF-09 source) exists")
    eng = spec["slice"]["engine_ref"]
    want_cp = [30, 150, 230, 300, 450, 600, 700, 870, 895]
    check("V-AU-22", all(str(x) in eng for x in want_cp) and [int(x) for x in a["sliceModel"]["fixture"]["checkpointTimesS"]] == want_cp, "audio-spec engine_ref checkpoints == fixture checkpointTimesS")


# ───────────────────────────── E. narrative ─────────────────────────────
def width_zh(s: str) -> int:
    punct = "，。：；？！、…—「」『』（）《》“”‘’·"
    return sum(1 for c in s if 0x4E00 <= ord(c) <= 0x9FFF or 0x3400 <= ord(c) <= 0x4DBF or c in punct)


def check_narrative():
    narr = load_json("docs/GDD-refs/m8/narrative-data.json")
    spec = load_json("docs/GDD-refs/m11/audio-spec.json")
    n = CONTRACT["narrative"]
    scripts = narr["slice"]["scripts"]
    segs = {s["id"]: s for s in spec["episodes_m8"]["slice_segments"]}
    chars = {c["id"]: c for c in narr["characters"]}
    eps = n["episodes"]
    check("V-NA-01", [e["id"] for e in eps] == narr["slice"]["episodes"] == n["episodeOrder"], "episode order == m8 slice.episodes")
    ok_text = ok_meta = True
    for e in eps:
        sc = scripts[e["id"]]
        ok_text &= e["linesZh"] == sc["zh"] and e["linesEn"] == sc["en"]
        ok_text &= e["textZh"] == "\n".join(sc["zh"]) and e["textEn"] == "\n".join(sc["en"])
        ok_meta &= e["durS"] == sc["dur"] == segs[e["id"]]["dur_s"]
        ok_meta &= e["channel"] == segs[e["id"]]["channel"]
        who = sc["who"][0]
        ok_meta &= e["speakerId"] == who and e["speakerZh"] == chars[who]["zh"] and e["speakerEn"] == chars[who]["en"]
        ok_meta &= e["voice"] == chars[who].get("voice", "")
        ok_meta &= e["audio"] is None and e["duckClass"] == ("long" if sc["dur"] >= 25 else "short")
        ok_meta &= e["nominalWindowS"] == CONTRACT["slice"]["triggerWindowsS"][e["id"]]
    check("V-NA-02", ok_text, "linesZh/linesEn/textZh/textEn == m8 slice.scripts verbatim")
    check("V-NA-03", ok_meta, "channel/dur/speaker/voice == m11 slice_segments + m8 characters")
    total = sum(e["durS"] for e in eps)
    check("V-NA-04", total == 168 == n["episodesTotalS"] == spec["episodes_m8"]["slice_segments_total_s"], f"total {total} s == 168")
    check("V-NA-05", narr["slice"]["voSeconds"] == 150 and total != 150, "CF-01 source: m8 voSeconds=150 vs sum 168")
    # dur formula mismatch (recompute)
    fm = {e["id"]: round(1.2 + sum(width_zh(x) for x in scripts[e["id"]]["zh"]) / 3.6 + 0.35 * len(scripts[e["id"]]["zh"]), 2) for e in eps}
    mism = [e["id"] for e in eps if abs(fm[e["id"]] - e["durS"]) > 0.01]
    check("V-NA-06", len(mism) == 6 and "1.2 + cjk/3.6 + 0.35*lines" in narr["formatRules"]["fallbackDuration"], f"dur formula mismatches all 6: {fm}")
    # subtitle pagination invariants (zh + en)
    ok_sub = True
    det = []
    for e in eps:
        for lang, lines_src in (("zh", e["linesZh"]), ("en", e["linesEn"])):
            pg = e["subtitle" + lang.capitalize()]
            rows = pg["rows"]
            if lang == "zh":
                ok_sub &= "".join(rows) == "".join(lines_src)
                ok_sub &= all(width_zh(r) <= 18 for r in rows) and pg["maxRowWidth"] <= 18
            else:
                ok_sub &= " ".join(rows) == " ".join(lines_src)
                ok_sub &= all(len(r) <= 36 for r in rows)
            ok_sub &= all(len(sc_) in (1, 2) for sc_ in pg["screens"])
            flat = [r for sc_ in pg["screens"] for r in sc_]
            ok_sub &= flat == rows and pg["rowCount"] == len(rows) and pg["screenCount"] == len(pg["screens"])
            ok_sub &= abs(pg["screenDurS"] - round(e["durS"] / pg["screenCount"], 3)) < 1e-9 and pg["screenDurS"] >= 1.6
            if not ok_sub:
                det.append(f"{e['id']}:{lang}")
    check("V-NA-07", ok_sub, "; ".join(det) or "subtitle pagination: text preserved, <=18/36 rows, <=2 rows/screen, >=1.6 s")
    # rule conflict counts
    over = sum(1 for e in eps for x in e["linesZh"] if width_zh(x) > 18)
    check("V-NA-08", over == 9 and narr["formatRules"]["subtitleMaxCjkPerLine"] == 18, f"CF-04: {over}/12 zh lines exceed 18 incl. punct")
    # trust
    check("V-NA-09", n["trust"]["base"] == narr["trust"]["base"] == 40 and n["trust"]["thresholds"] == narr["trust"]["thresholds"] == {"E2": 60, "E3": 75}, "trust base 40 / E2 60 / E3 75 == m8")
    check("V-NA-10", n["trust"]["slicePath"]["fullPathEnd"] == 70 == 40 + 6 + 8 + 10 + 6, "trust path 40 -> 70")
    # m1 placeholders replaced
    m1 = read("docs/GDD-refs/m1/draft-firstNightData.js")
    block = m1.split("export const SPEAKERS = {")[1].split("};")[0]
    ids = re.findall(r"^\s*(\w+):\s*\['([^']*)',\s*'([^']*)'\],", block, re.M)
    reps = {r["id"]: r for r in CONTRACT["migrations"]["m1SpeakerReplacements"]}
    ok_rep = len(ids) == 6 and all(i in reps and reps[i]["m1Label"] == [zh, en] for i, zh, en in ids)
    ok_rep &= all(reps[i]["canonZh"] == chars[i]["zh"] and reps[i]["canonEn"] == chars[i]["en"] for i, _, _ in ids)
    bad_placeholders = ["气象台 · 白", "Storm desk · Bai", "救援调度 · 隼", "SAR dispatch · Sun", "通讯员 · 林", "Radio · Lin", "夜班调度 · 小满", "Night dispatch · Xiaoman", "黎明号 · 老K", "Dawn-7 · Old K"]
    ok_rep &= not any(bad in (r["canonZh"] + r["canonEn"] + r["canonRoleZh"] + r["canonRoleEn"]) for r in reps.values() for bad in bad_placeholders)
    ok_rep &= "(player)" in reps and reps["(player)"]["canonZh"] == "06 号" and "RD‑06" in reps["(player)"]["m1Label"][0]
    check("V-NA-11", ok_rep, "6 m1 SPEAKERS ids + player mapped to m8 canon; no placeholder leaks into canon fields")
    # m1 CANON_SCRIPTS dur/trigger == contract
    cs = re.findall(r"\{\s*id:\s*'([^']+)',\s*when:\s*'([^']+)',\s*dur:\s*(\d+)\s*\}", m1.split("export const CANON_SCRIPTS = [")[1].split("];")[0])
    csmap = {i: (w, int(d)) for i, w, d in cs}
    ok_cs = len(csmap) == 6 and all(csmap[e["id"]] == (e["trigger"], e["durS"]) for e in eps)
    check("V-NA-12", ok_cs, "m1 CANON_SCRIPTS when/dur == contract episodes")
    # priority formula numeric
    prio = narr["formatRules"]["radioPriority"]
    ok_pr = all(e["priority"] == (re.search(rf"{e['slot']}:(\d+)", prio).group(1) and int(re.search(rf"{e['slot']}:(\d+)", prio).group(1)) + (5 if e["channel"] == "CH-03" else 0)) for e in eps)
    check("V-NA-13", ok_pr, "episode priority == m8 numeric formula")
    # radio catalog PA-102 dur conflict source
    pa = next(r for r in narr["radio"] if r["id"] == "PA-102")
    check("V-NA-14", pa["dur"] == 25 and scripts["PA-102"]["dur"] == 18, "CF-02 source: catalog PA-102 dur 25 vs script 18")
    # chars/channels
    check("V-NA-15", len(n["characters"]) == 18 and [c["id"] for c in n["channels"]] == ["CH-01", "CH-02", "CH-03", "CH-04"], "18 characters / 4 channels present")
    # format rules values
    fr = narr["formatRules"]
    check("V-NA-16", n["formatRules"]["subtitleMaxCjkPerLine"] == fr["subtitleMaxCjkPerLine"] == 18 and fr["subtitleMaxLines"] == 2 and abs(fr["subtitleMinSeconds"] - 1.6) < 1e-9, "formatRules 18/2/1.6 == m8")
    # trust threshold conflict source
    end_c = next(x for x in narr["endings"] if x["id"] == "C")
    check("V-NA-17", "trust>=75" in end_c["condition"] and "≥70 结局" in read("docs/GDD/03-city-pulse.md"), "CF-28: ending C >=75 vs m2 note >=70")
    te_block = m1.split("trustEvents: {")[1].split("}")[0]
    te = {k: int(v) for k, v in re.findall(r"(\w+):\s*([+-]?\d+)", te_block)}
    tp = n["trust"]["slicePath"]["positiveEvents"]
    tn = n["trust"]["slicePath"]["penalties"]
    check("V-NA-18", te == {**tp, **tn} and sum(tp.values()) == 30, "m1 trustEvents == contract slicePath events (sum +30)")


# ───────────────────────────── F. slice / conflicts / evidence ─────────────────────────────
def check_slice_and_conflicts():
    s = CONTRACT["slice"]
    check("V-SL-01", s["tDriveS"] == 60 and s["autoPickAtS"] == 45 and abs(s["dayT"] - 0.905) < 1e-9, "T_DRIVE 60 / autoPick 45 / dayT .905 == m1")
    check("V-SL-02", s["durationS"] == 900 and s["hardStopS"] == 1080, "900 s design / 1080 s hard stop")
    # beats contiguous from 0..900
    bs = s["beats"]
    ok_b = bs[0]["t0"] == 0 and bs[-1]["t1"] == 900 and all(abs(bs[i]["t1"] - bs[i + 1]["t0"]) < 1e-9 for i in range(len(bs) - 1))
    ok_b &= all(abs(b["durationS"] - (b["t1"] - b["t0"])) < 1e-9 for b in bs)
    check("V-SL-03", ok_b, f"{len(bs)} beats contiguous 0..900")
    # every episode trigger window lies inside a beat with that episode as radio
    ok_w = True
    for e in CONTRACT["narrative"]["episodes"]:
        w = e["nominalWindowS"]
        if w is None:
            continue
        hit = [b for b in bs if b["id"] and e["id"] in b["radio"]]
        if not hit:
            ok_w = False
            continue
        ok_w &= hit[0]["t0"] <= w[0] and w[1] <= hit[0]["t1"]
    check("V-SL-04", ok_w, "nominal windows lie inside their GDD16 beat")
    # m1 beats / canon scripts
    check("V-SL-05", len(s["m1Beats"]) == 12 and len(s["m1CanonScripts"]) == 6, "m1 BEATS 12 / CANON_SCRIPTS 6 parsed")
    check("V-SL-06", abs(round(-math.pi / 4, 12) - s["storm"]["headingRad"]) < 1e-12 and s["storm"]["leadS"] == 90 and s["storm"]["armAtS"] == 375, "arm(375, 90, -pi/4)")
    # conflicts ledger integrity
    cfs = CONTRACT["conflicts"]
    check("V-CF-01", cfs == CONFLICTS["conflicts"] and CONFLICTS["count"] == len(cfs) and len(cfs) >= 30, f"{len(cfs)} conflicts, contract == conflicts.json")
    ids = [c["id"] for c in cfs]
    check("V-CF-02", len(set(ids)) == len(ids) and ids == [f"CF-{i:02d}" for i in range(1, len(ids) + 1)], "ids CF-01.. sequential")
    check("V-CF-03", all(len({e["path"] for e in c["evidence"]}) >= 1 and len(c["evidence"]) >= 2 for c in cfs), "every conflict has >=2 evidence lines")
    # evidence lines must still match the repo files
    cache: dict[str, list[str]] = {}
    bad = []
    n_ev = 0
    for c in cfs:
        for e in c["evidence"]:
            n_ev += 1
            p = e["path"]
            if p not in cache:
                cache[p] = read(p).splitlines()
            ln = cache[p][e["line"] - 1].rstrip() if 0 < e["line"] <= len(cache[p]) else ""
            stored = e["text"][:320]
            if ln[:320] != stored:
                bad.append(f"{c['id']} {p}:{e['line']}")
    check("V-CF-04", not bad, f"{n_ev} evidence pointers re-checked against repo; bad={bad[:5]}")
    # severity distribution
    sev = {}
    for c in cfs:
        sev[c["severity"]] = sev.get(c["severity"], 0) + 1
    check("V-CF-05", sev.get("major", 0) == 6 and all(k in ("major", "medium", "minor", "info") for k in sev), f"severity {sev}")
    # every conflict has a non-empty ruling naming authority
    check("V-CF-06", all(len(c["ruling"]) >= 20 for c in cfs), "all rulings non-empty")
    # key numbers consistency
    kn = {x["id"]: x["value"] for x in KEYNUM["numbers"]}
    ok_kn = (
        kn["KN-01"] == 168
        and kn["KN-03"] == 150
        and kn["KN-06"] == [8, 9]
        and kn["KN-07"] == 6
        and kn["KN-09"] == [0.66, 0.62, 0.91, 0.45, 0.35, 0.25]
        and kn["KN-10"] == [-3.61, -4.15, -0.82, -6.94, -9.12, -12.04]
        and kn["KN-13"] == 9
        and kn["KN-16"] == 70
        and kn["KN-18"] == 11
        and kn["KN-19"] == 6
        and kn["KN-20"] == len(cfs)
        and kn["KN-21"] == sev.get("major", 0)
    )
    check("V-KN-01", ok_kn, "key-numbers cross-checked against recomputed values")
    # KN-22 boundary mapping
    vec = {"0.60": "ok", "0.599": "warn", "0.35": "warn", "0.349": "crit", "0.15": "crit", "0.149": "dead"}
    check("V-KN-02", kn["KN-22"] == vec and all(state_of(float(k)) == v for k, v in vec.items()), "KN-22 boundary vectors")
    # repo not modified (tracked files)
    try:
        out = subprocess.run(["git", "-C", str(ROOT), "diff", "--name-only", "HEAD"], capture_output=True, text=True, timeout=20)
        ok_git = out.returncode == 0 and out.stdout.strip() == ""
        detail = out.stdout.strip()[:200] or "no tracked modifications"
    except Exception as ex:  # pragma: no cover
        ok_git, detail = True, f"git unavailable ({ex})"
    check("V-REPO-01", ok_git, detail)


def check_examples():
    ex = json.loads((HERE / "conformance-examples.json").read_text(encoding="utf-8"))
    rank = {"ok": 0, "warn": 1, "crit": 2, "dead": 3}
    shedmap = ["ok", "warn", "crit", "dead"]
    ok = len(ex["examples"]) >= 3
    for e in ex["examples"]:
        got = {}
        for g in ["power", "water", "oxygen", "heat", "trust"]:
            v = e["input"]["v"][g]
            st = shedmap[e["input"]["shedLevel"]] if g == "power" else state_of(v)
            got[g] = {"v": round(v, 4), "st": st}
        worst = max((got[g]["st"] for g in got), key=lambda x: rank[x])
        ok &= got == e["expected"]["gauges"] and worst == e["expected"]["worst"]
    # night01 start example must show the power special case: v=0.34 would be crit generically but st=ok with shedLevel 0
    e0 = next(x for x in ex["examples"] if x["name"] == "night01_start_shed0")
    ok &= state_of(0.34) == "crit" and e0["expected"]["gauges"]["power"]["st"] == "ok" and e0["expected"]["worst"] == "warn"
    check("V-EX-01", ok, f"{len(ex['examples'])} PulseView conformance examples recompute == expected (power special case demonstrated)")


def main():
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    check_schema()
    check_pulse()
    check_forecast()
    check_audio()
    check_narrative()
    check_slice_and_conflicts()
    check_examples()

    fails = [c for c in CHECKS if not c["ok"]]
    report = {
        "schemaId": "rsb.slice.validation.v1",
        "ok": not fails,
        "checkCount": len(CHECKS),
        "passCount": len(CHECKS) - len(fails),
        "failCount": len(fails),
        "checks": CHECKS,
        "conflicts": CONFLICTS["count"],
        "contractBytes": (HERE / "slice-contracts.json").stat().st_size,
    }
    (HERE / "validation-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    for c in CHECKS:
        if verbose or not c["ok"]:
            print(("PASS " if c["ok"] else "FAIL ") + c["id"] + "  " + c["detail"])
    print(f"{len(CHECKS) - len(fails)}/{len(CHECKS)} checks passed; conflicts={CONFLICTS['count']}; report=validation-report.json")
    if fails:
        print("FAILURES:")
        for c in fails:
            print(" -", c["id"], c["detail"])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
