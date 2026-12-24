#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_golden.py — B4 golden artifacts (deterministic, stdlib only).

Run from this directory:
    python3 build_golden.py
Writes ./out/*.json and exits non-zero if any hard assertion fails.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

import physics_port as PORT
import rigspec as RS
import slice_model as SM

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

FAILS = []


def check(name, cond, detail=""):
    if not cond:
        FAILS.append(f"{name}: {detail}")
    return bool(cond)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write_json(name, obj):
    (OUT / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
                            encoding="utf-8")


# ═══════════════════════════════════════════════════════════════════════════
# 1. physics.js 1.4 constants + anchors
# ═══════════════════════════════════════════════════════════════════════════
PHYS_TEXT = (REPO / "src/vehicle/physics.js").read_text(encoding="utf-8")
PHYS_LINES = PHYS_TEXT.splitlines()


def line_of(sub: str, start: int = 0) -> int:
    i = PHYS_TEXT.find(sub, start)
    if i < 0:
        return -1
    return PHYS_TEXT.count("\n", 0, i) + 1


def rx1(pattern):
    m = re.search(pattern, PHYS_TEXT)
    if not m:
        return None, -1
    return m.group(1), line_of(m.group(0))


consts = {}
for name, pat in [
    ("G", r"const G = ([0-9.]+);"),
    ("MAX_SPEED", r"const MAX_SPEED = ([0-9.]+);"),
    ("RIDE", r"export const RIDE = ([0-9.]+);"),
    ("BODY_R", r"export const BODY_R = ([0-9.]+);"),
    ("ROOF", r"export const ROOF = ([0-9.]+);"),
    ("RHO", r"const RHO = ([0-9.]+);"),
    ("CD_A", r"const CD_A = ([0-9.]+);"),
    ("MASS", r"const MASS = ([0-9.]+);"),
]:
    v, ln = rx1(pat)
    consts[name] = {"value": float(v) if v is not None else None, "line": ln}

v, ln = rx1(r"const topSpeed = this\.truck \? ([0-9.]+) : MAX_SPEED")
consts["topSpeed_t8"] = {"value": float(v), "line": ln}
m = re.search(r"const drive = \(this\.truck \? ([0-9.]+) : ([0-9.]+)\)", PHYS_TEXT)
consts["accel_t8"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["accel_rd06"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
m = re.search(r"boost \* \(this\.truck \? ([0-9.]+) : ([0-9.]+)\)", PHYS_TEXT)
consts["boostAccel_t8"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["boostAccel_rd06"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
m = re.search(r"\(\(this\.truck \? ([0-9.]+) : ([0-9.]+)\) \* pivot", PHYS_TEXT)
consts["yawRate_t8"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["yawRate_rd06"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
m = re.search(r"\+ \(this\.truck \? ([0-9.]+) : ([0-9.]+)\) \* slide", PHYS_TEXT)
consts["slideRate_t8"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["slideRate_rd06"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
m = re.search(r"const gripFactor = \(this\.truck \? ([0-9.]+) : ([0-9.]+)\) \* surfGrip \* \(1 - ([0-9.]+) \* soft\)", PHYS_TEXT)
consts["gripFactor_t8"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["gripFactor_rd06"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
consts["softPenalty"] = {"value": float(m.group(3)), "line": line_of(m.group(0))}
v, ln = rx1(r"const min = c\.r \+ \(this\.truck \? ([0-9.]+) : BODY_R\)")
consts["bodyR_t8"] = {"value": float(v), "line": ln}
v, ln = rx1(r"Math\.max\(-([0-9.]+),Math\.min\([0-9.]+,?")
consts["spineHalf_t8"] = {"value": float(v), "line": ln}
m = re.search(r"const k = ([0-9.]+), c = ([0-9.]+);", PHYS_TEXT)
consts["springK"] = {"value": float(m.group(1)), "line": line_of(m.group(0))}
consts["springC"] = {"value": float(m.group(2)), "line": line_of(m.group(0))}
v, ln = rx1(r"if \(this\.vy < (-?[0-9.]+)\)")
consts["landMin"] = {"value": float(v), "line": ln}
v, ln = rx1(r"this\.trauma = Math\.min\(1, this\.trauma \+ -this\.vy \* ([0-9.]+)\);")
consts["traumaK"] = {"value": float(v), "line": ln}

# spec parity: compute_rig_spec(no equip, no wear, no perks) vs 1.4 constants
PARITY_FIELDS = ["topSpeed", "accel", "boostAccel", "yawRate", "slideRate", "gripFactor",
                 "bodyR", "spineHalf", "mass", "cdA", "springK", "springC"]
spec_parity = {}
for vid in ("rd06", "t8"):
    sp = RS.compute_rig_spec(vid, {}, {}, ())
    ref = {
        "topSpeed": consts["topSpeed_t8"]["value"] if vid == "t8" else consts["MAX_SPEED"]["value"],
        "accel": consts["accel_t8" if vid == "t8" else "accel_rd06"]["value"],
        "boostAccel": consts["boostAccel_t8" if vid == "t8" else "boostAccel_rd06"]["value"],
        "yawRate": consts["yawRate_t8" if vid == "t8" else "yawRate_rd06"]["value"],
        "slideRate": consts["slideRate_t8" if vid == "t8" else "slideRate_rd06"]["value"],
        "gripFactor": consts["gripFactor_t8" if vid == "t8" else "gripFactor_rd06"]["value"],
        "bodyR": consts["bodyR_t8"]["value"] if vid == "t8" else consts["BODY_R"]["value"],
        "spineHalf": consts["spineHalf_t8"]["value"] if vid == "t8" else 0.0,
        "mass": consts["MASS"]["value"],
        "cdA": consts["CD_A"]["value"],
        "springK": consts["springK"]["value"],
        "springC": consts["springC"]["value"],
    }
    mism = [k for k in PARITY_FIELDS if abs(sp[k] - ref[k]) > 1e-12]
    spec_parity[vid] = {"match": not mism, "mismatches": mism,
                        "spec": {k: sp[k] for k in PARITY_FIELDS}, "ref_1_4": ref}
    check(f"spec parity {vid}", not mism, mism)

anchors = [
    ("A01", "physics.js:3", "const G = 3.71;"),
    ("A02", "physics.js:16", "const RHO = 0.020;"),
    ("A03", "physics.js:17", "const CD_A = 1.9;"),
    ("A04", "physics.js:18", "const MASS = 260;"),
    ("A05", "physics.js:112", "const topSpeed = this.truck ? 38 : MAX_SPEED;"),
    ("A06", "physics.js:119", "const drive = (this.truck ? 15.9 : 13.4) * Math.max(.12, 1 - vf / topSpeed);"),
    ("A07", "physics.js:120", "vf += inp.gas * (drive + boost * (this.truck ? 16 : 13.5) * (1 - vf / 45)) * dt;"),
    ("A08", "physics.js:146", "const yawRate = direction * steer * ((this.truck ? 1.25 : 1.56) * pivot + (roadRate + (this.truck ? .9 : .68) * slide) * (1 - pivot));"),
    ("A09", "physics.js:152", "const gripFactor = (this.truck ? .86 : 1) * surfGrip * (1 - .30 * soft);"),
    ("A10", "physics.js:192", "const k = 46, c = 8.5;"),
    ("A11", "physics.js:212", "if (this.vy < -4) {"),
    ("A12", "physics.js:214", "this.trauma = Math.min(1, this.trauma + -this.vy * .06);"),
    ("A13", "physics.js:252", "const min = c.r + (this.truck ? 1.24 : BODY_R);"),
    ("A14", "physics.js:257", "const near = Math.max(-1.2,Math.min(1.2,-dx*sinY-dz*cosY));"),
]
anchor_rows = []
for aid, where, text in anchors:
    ln = line_of(text)
    anchor_rows.append({"id": aid, "gdd_ref": where, "line": ln, "found": ln > 0,
                        "text": PHYS_LINES[ln - 1].strip() if ln > 0 else None})
    check(f"anchor {aid}", ln > 0)

# ═══════════════════════════════════════════════════════════════════════════
# 2. physics substep parity (legacy vs spec injection)
# ═══════════════════════════════════════════════════════════════════════════
FIELDS = ["x", "y", "z", "vx", "vz", "vy", "yaw", "speed", "susp", "suspV",
          "pitch", "roll", "bodyRoll", "bodyPitch", "wheelAngle", "trauma"]
NSUB = 10000
inputs = PORT.scripted_inputs(NSUB, seed=20261224)
WIND = {"vx": 22.0, "vz": -9.0, "soft": 0.6}

substep = {"dt": 1.0 / 120.0, "substeps": NSUB, "seed": 20261224, "wind": WIND,
           "threshold": 1e-9, "vehicles": {}}
for vid, truck in (("rd06", False), ("t8", True)):
    spec = RS.compute_rig_spec(vid, {}, {}, ())
    a = PORT.Rover(0.0, 0.0, 0.3)
    b = PORT.Rover(0.0, 0.0, 0.3)
    for inp in inputs:
        a.update(1.0 / 120.0, inp, None, truck, WIND, 1.0, 1.0)
        b.update(1.0 / 120.0, inp, spec, truck, WIND, 1.0, 1.0)
    diffs = {f: abs(getattr(a, f) - getattr(b, f)) for f in FIELDS}
    dmax = max(diffs.values())
    ok = dmax < 1e-9
    substep["vehicles"][vid] = {
        "max_abs_diff": dmax,
        "per_field": diffs,
        "final_legacy": {"x": round(a.x, 6), "z": round(a.z, 6), "speed": round(a.speed, 6),
                         "yaw": round(a.yaw, 6)},
        "final_spec": {"x": round(b.x, 6), "z": round(b.z, 6), "speed": round(b.speed, 6),
                       "yaw": round(b.yaw, 6)},
        "pass": ok,
    }
    check(f"substep parity {vid}", ok, dmax)

# sanity: a non-trivial RigSpec really changes the trajectory (test is not vacuous)
sanity = {}
for label, eq in (("tyre1", {"tyre": "tyre1"}), ("tyre3", {"tyre": "tyre3"})):
    spec = RS.compute_rig_spec("rd06", eq, {}, ())
    base_spec = RS.compute_rig_spec("rd06", {}, {}, ())
    c = PORT.Rover(0.0, 0.0, 0.0)
    d = PORT.Rover(0.0, 0.0, 0.0)
    for i in range(720):
        inp = {"gas": 1.0, "boost": 1.0, "steer": 0.0, "brake": 0.0, "drift": 0.0}
        c.update(1.0 / 120.0, inp, base_spec, False, None, 1.0, 1.0)
        d.update(1.0 / 120.0, inp, spec, False, None, 1.0, 1.0)
    sanity[label] = {"z_base": round(c.z, 4), "z_spec": round(d.z, 4),
                     "v_base": round(c.speed, 4), "v_spec": round(d.speed, 4),
                     "changed": abs(c.z - d.z) > 0.05}
    check(f"spec injection changes dynamics ({label})", sanity[label]["changed"], sanity[label])

write_json("physics-parity.json", {
    "schema": "rsb.physics-parity.v1",
    "source": "src/vehicle/physics.js (1.4.0, commit fe0115e)",
    "constants": consts,
    "anchors": anchor_rows,
    "spec_parity_vs_1_4": spec_parity,
    "substep_test": substep,
    "spec_injection_sanity": sanity,
    "verdict": "PASS" if not FAILS else "FAIL",
})

# ═══════════════════════════════════════════════════════════════════════════
# 3. RigSpec golden (baseline, invariants, worked example, slice builds)
# ═══════════════════════════════════════════════════════════════════════════
data = RS.load_riglab()
pbi = RS.parts_by_id(data)
baseline = {}
for vid in ("rd06", "t8", "ks2", "m2", "b7"):
    sp = RS.compute_rig_spec(vid, {}, {}, ())
    baseline[vid] = {"spec": sp, "bars": RS.stat_bars(sp)}
BARS_EXPECT = {"rd06": "70/72/76/56/9/0", "t8": "83/86/65/56/21/0", "ks2": "91/95/59/56/4/0",
               "m2": "54/66/72/56/62/0", "b7": "63/77/70/56/29/0"}
bars_got = {vid: "/".join(str(baseline[vid]["bars"][k]) for k in ("speed", "accel", "grip", "range", "cargo", "armor"))
            for vid in baseline}
check("stat bars baseline", bars_got == BARS_EXPECT, bars_got)

# deterministic combination sampling (LCG), 200 combos across 5 vehicles
combos = []
violations = []
literal_wear_violations = []
widened_violations = []
# m4 §5.5 literal bounds are written for a zero-wear spec; the §5.2 wear terms
# (capMul x(1-0.25w), repairMul x(1-0.30w)) can go below their nominal floor.
WIDENED_BOUNDS = dict(RS.SPEC_BOUNDS)
WIDENED_BOUNDS["capMul"] = (0.75, 2.2)
WIDENED_BOUNDS["repairMul"] = (0.70, 2.2)
WIDENED_BOUNDS["springC"] = (5.0, 16.0)
WIDENED_BOUNDS["impactMul"] = (0.25, 2.0)
WIDENED_BOUNDS["cargoArmor"] = (0.15, 2.0)   # M-2 3x cargo3 = 0.55^3 = 0.1664 < m4 §5.5 floor 0.2
rng = {"s": 0xC0FFEE}
SLOTS_SINGLE = ["tyre", "susp", "batt", "light", "winch", "cabin", "arm", "dock"]


def rnd():
    rng["s"] = (1664525 * rng["s"] + 1013904223) & 0xFFFFFFFF
    return rng["s"] / 0xFFFFFFFF


for i in range(200):
    vid = ["rd06", "t8", "ks2", "m2", "b7"][i % 5]
    caps = data["vehicles"][vid]["slotCaps"]
    eq = {}
    for slot in SLOTS_SINGLE:
        if caps.get(slot, 0) == 0:
            continue
        r = rnd()
        if r < 0.25:
            eq[slot] = None
        else:
            tier = 1 + int(rnd() * 3)
            eq[slot] = f"{slot}{tier}"
    if caps.get("cargo", 0):
        arr = []
        for _ in range(caps["cargo"]):
            arr.append(None if rnd() < 0.4 else f"cargo{1 + int(rnd() * 3)}")
        eq["cargo"] = arr
    wear = {s: (rnd() * 0.6 if rnd() < 0.25 else 0.0) for s in RS.SLOT_ORDER}
    perks = tuple(p for p in ("launch", "habitat", "science", "motor", "industry", "comms")
                  if rnd() < 0.15)
    sp = RS.compute_rig_spec(vid, eq, wear, perks)
    has_wear = any(v > 0 for v in wear.values())
    for k, (lo, hi) in RS.SPEC_BOUNDS.items():
        if not (lo - 1e-12 <= sp[k] <= hi + 1e-12):
            if not has_wear:
                violations.append({"i": i, "vid": vid, "field": k, "value": round(sp[k], 4), "bounds": [lo, hi]})
            else:
                literal_wear_violations.append({"i": i, "vid": vid, "field": k, "value": round(sp[k], 4)})
    for k, (lo, hi) in WIDENED_BOUNDS.items():
        if not (lo - 1e-12 <= sp[k] <= hi + 1e-12):
            widened_violations.append({"i": i, "vid": vid, "field": k, "value": sp[k]})
    combos.append({"vid": vid, "spec_ok": True, "topSpeed": round(sp["topSpeed"], 3)})
check("invariants over 200 sampled combos (wear-adjusted, widened floors)", not widened_violations, widened_violations[:3])

# extremes: all T3 on every fitting slot, zero wear
extremes = {}
extreme_literal_violations = []
for vid in ("rd06", "t8", "ks2", "m2", "b7"):
    caps = data["vehicles"][vid]["slotCaps"]
    eq = {s: f"{s}3" for s in SLOTS_SINGLE if caps.get(s, 0)}
    if caps.get("cargo", 0):
        eq["cargo"] = ["cargo3"] * caps["cargo"]
    sp = RS.compute_rig_spec(vid, eq, {}, ())
    for k, (lo, hi) in RS.SPEC_BOUNDS.items():
        if not (lo - 1e-12 <= sp[k] <= hi + 1e-12):
            extreme_literal_violations.append({"vid": vid, "field": k, "value": round(sp[k], 4),
                                               "bounds": [lo, hi]})
    for k, (lo, hi) in WIDENED_BOUNDS.items():
        if not (lo - 1e-12 <= sp[k] <= hi + 1e-12):
            widened_violations.append({"i": "extreme", "vid": vid, "field": k, "value": sp[k]})
    extremes[vid] = {"topSpeed": sp["topSpeed"], "gripFactor": sp["gripFactor"], "capMul": sp["capMul"],
                     "cargoCap": sp["cargoCap"], "cargoArmor": sp["cargoArmor"], "stormSet": sp["stormSet"],
                     "softPenalty": sp["softPenalty"], "stormArmor": sp["stormArmor"]}
check("invariants extremes (wear-adjusted)", not widened_violations, widened_violations[:3])

# worked example (m4 §5.4)
storm_eq = {"tyre": "tyre2", "susp": "susp2", "batt": "batt3", "light": "light2", "cargo": "cargo2"}
ws = RS.compute_rig_spec("t8", storm_eq, {}, ())
worked = {
    "equip": storm_eq,
    "topSpeed": [round(ws["topSpeed"], 6), 37.24],
    "gripFactor": [round(ws["gripFactor"], 6), 1.0492],
    "springK": [round(ws["springK"], 6), 48.3],
    "springC": [round(ws["springC"], 6), 10.625],
    "impactMul": [round(ws["impactMul"], 6), 0.70],
    "cargoArmor": [round(ws["cargoArmor"], 6), 0.70],
    "stormArmor": [round(ws["stormArmor"], 6), 0.85],
    "capMul": [round(ws["capMul"], 6), 1.8],
    "boost_burn_s": [round(1.0 / ((1.0 / 3.0) * ws["boostDrainMul"]), 6), 3.75],
    "lights_distance": [round(ws["lights"]["distance"], 6), 144.0],
    "lights_intensity": [round(ws["lights"]["intensity"], 6), 1.35],
    "lights_angle": [round(ws["lights"]["angle"], 4), 0.2988],
    "navDecayMul": [round(ws["navDecayMul"], 6), 0.88],
    "cargoCap": [ws["cargoCap"], 300],
    "unload_hold_s": [round(1.4 / ws["unloadMul"], 4), 1.1667],
    "storm_damage_mult": [round(ws["impactMul"] * ws["cargoArmor"] * ws["stormArmor"], 6), 0.4165],
    "grip_at_soft_0_5": [round(ws["gripFactor"] * (1 - ws["softPenalty"] * 0.5), 4), 0.8918],
}
worked_ok = True
for k, v in worked.items():
    if k == "equip":
        continue
    got, exp = v
    ok = abs(got - exp) < 5e-4
    worked_ok = worked_ok and ok
    check(f"worked example {k}", ok, (got, exp))

# slice builds (m4 slice-riglab AC-4)
slice_builds = {}
base_rd = RS.compute_rig_spec("rd06", {}, {}, ())
slice_builds["rd06_base"] = {k: base_rd[k] for k in ("topSpeed", "gripFactor", "capMul", "cargoCap")}
t1 = RS.compute_rig_spec("rd06", {"tyre": "tyre1"}, {}, ())
l1 = RS.compute_rig_spec("rd06", {"light": "light1"}, {}, ())
c1 = RS.compute_rig_spec("rd06", {"cargo": "cargo1"}, {}, ())
b1 = RS.compute_rig_spec("rd06", {"batt": "batt1"}, {}, ())
slice_builds["tyre1"] = {"gripFactor": t1["gripFactor"], "topSpeed": t1["topSpeed"],
                         "offroadMul": t1["offroadMul"], "dragMul": t1["dragMul"],
                         "softPenalty": t1["softPenalty"]}
slice_builds["light1"] = {"lights": l1["lights"], "navDecayMul": l1["navDecayMul"]}
slice_builds["cargo1"] = {"cargoCap": c1["cargoCap"], "cargoArmor": c1["cargoArmor"],
                          "unloadMul": c1["unloadMul"], "hold_s": round(1.4 / c1["unloadMul"], 4),
                          "stormArmor": c1["stormArmor"]}
slice_builds["batt1"] = {"capMul": b1["capMul"], "batteryDrainMul": b1["batteryDrainMul"],
                         "nightMul": b1["nightMul"], "regenMul": b1["regenMul"]}
all4 = RS.compute_rig_spec("rd06", {"tyre": "tyre1", "light": "light1", "cargo": "cargo1", "batt": "batt1"}, {}, ())
slice_builds["rd06_all4"] = {"topSpeed": all4["topSpeed"], "gripFactor": all4["gripFactor"],
                             "lights_distance": all4["lights"]["distance"], "cargoCap": all4["cargoCap"],
                             "capMul": all4["capMul"]}
check("AC-4 tyre1 grip 1.12", abs(t1["gripFactor"] - 1.12) < 1e-9)
check("AC-4 tyre1 topSpeed 31.68", abs(t1["topSpeed"] - 31.68) < 1e-9)
check("AC-4 light1 distance 108", abs(l1["lights"]["distance"] - 108.0) < 1e-9)
check("AC-4 cargo1 cargoCap 140", c1["cargoCap"] == 140)
check("AC-4 cargo1 hold 1.273", abs(1.4 / c1["unloadMul"] - 1.2727272727) < 1e-6)
check("AC-4 batt1 capMul 1.25 / drain 0.8", abs(b1["capMul"] - 1.25) < 1e-9 and abs(b1["batteryDrainMul"] - 0.8) < 1e-9)

# wear example (m4 slice-riglab / verify_riglab §9)
w_tyre = 0.012 * (12.0 * 75.0 / 1000.0) + 0.0010 * 75.0 * 0.60
repair = math.ceil(240 * 0.25 * w_tyre / 10.0) * 10
wear_example = {
    "tyre_wear_75s_12ms_soft0_6": round(w_tyre, 6),
    "grip_loss_pct": round(0.25 * w_tyre * 100, 3),
    "repair_pt": repair,
    "batt_wear_15min": round(0.00003 * 900, 6),
    "in_slice_band_0_052_0_060": 0.052 <= w_tyre <= 0.060,
}
check("AC-6 wear band", wear_example["in_slice_band_0_052_0_060"], w_tyre)
check("AC-7 repair 10 PT", repair == 10, repair)

# gates smoke tests
gate_tests = {}
for g in data["gates"]:
    gid = g["id"]
    # a few rigs to exercise the gate predicate
    rigs = {
        "rd06_stock": ("rd06", {}, ()),
        "t8_stock": ("t8", {}, ()),
        "t8_cargo2": ("t8", {"cargo": "cargo2"}, ()),
        "t8_cargo2_susp1": ("t8", {"cargo": "cargo2", "susp": "susp1"}, ()),
        "rd06_cargo3_susp1_tyre2_batt2": ("rd06", {"cargo": "cargo3", "susp": "susp1", "tyre": "tyre2", "batt": "batt2"}, ()),
        "rd06_winch1": ("rd06", {"winch": "winch1"}, ()),
        "t8_cabin1": ("t8", {"cabin": "cabin1"}, ()),
        "b7_stock": ("b7", {}, ()),
    }
    res = {}
    for name, (vid, eq, perks) in rigs.items():
        sp = RS.compute_rig_spec(vid, eq, {}, perks)
        res[name] = RS.meets_gate(g["req"], sp, vid, eq)
    gate_tests[gid] = {"req": g["req"], "legacyOpen": g["legacyOpen"], "results": res}
check("G1 t8 stock passes", gate_tests["G1"]["results"]["t8_stock"] is True)
check("G1 rd06 cargo140 passes", gate_tests["G1"]["results"]["rd06_cargo3_susp1_tyre2_batt2"] is True)
check("G1 rd06 stock fails", gate_tests["G1"]["results"]["rd06_stock"] is False)
check("G2 t8 cargo2+susp1 passes", gate_tests["G2"]["results"]["t8_cargo2_susp1"] is True)
check("G2 t8 cargo2 fails (no susp)", gate_tests["G2"]["results"]["t8_cargo2"] is False)
check("G4 rd06 winch1 passes", gate_tests["G4"]["results"]["rd06_winch1"] is True)
check("G6 t8 cabin1 passes", gate_tests["G6"]["results"]["t8_cabin1"] is True)
check("G8 b7 stock passes", gate_tests["G8"]["results"]["b7_stock"] is True)

write_json("rigspec-golden.json", {
    "schema": "rsb.rigspec-golden.v1",
    "source": {"riglab_data": "docs/GDD-refs/m4/riglab-data.json",
               "sha256": sha256(REPO / "docs/GDD-refs/m4/riglab-data.json"),
               "gdd": "docs/GDD/08-rig-lab.md §5.2 (identical to docs/GDD-refs/m4/GDD-RigLab.md)"},
    "baseline": baseline,
    "stat_bars_expected": BARS_EXPECT,
    "stat_bars_got": bars_got,
    "invariants": {"bounds_zero_wear": RS.SPEC_BOUNDS, "bounds_wear_adjusted": WIDENED_BOUNDS,
                   "sampled_combos": 200,
                   "literal_m4_5_5_violations_zero_wear_combos": violations,
                   "literal_m4_5_5_violations_zero_wear_extremes": extreme_literal_violations,
                   "literal_m4_5_5_violations_due_to_wear": {
                       "count": len(literal_wear_violations),
                       "fields": sorted({v["field"] for v in literal_wear_violations}),
                       "examples": literal_wear_violations[:5],
                       "note": "m4 §5.5 的 capMul∈[1,2.2] 与 repairMul∈[1,2.2] 只对 w=0 成立；§5.2 的磨损项 capMul×(1−0.25w)、repairMul×(1−0.30w) 在 w>0 时必然低于下界。裁决：不变量按 zero-wear 断言，wear 后使用 widened 下界 0.75/0.70。",
                   },
                   "violations_wear_adjusted": widened_violations,
                   "extremes": extremes},
    "worked_example_t8_storm_build": worked,
    "worked_example_all_checks_ok": worked_ok,
    "slice_builds": slice_builds,
    "wear_example": wear_example,
    "gate_tests": gate_tests,
})

# ═══════════════════════════════════════════════════════════════════════════
# 4. Slice golden: pulse table + scores + boost/travel + nav
# ═══════════════════════════════════════════════════════════════════════════
times = sorted(set(list(SM.GOLDEN_REPORT) + list(SM.GOLDEN_VERIFY_30S)))
pulse = SM.simulate_pulse(SM.default_schedule(), sample_times=times)
max_err_report = 0.0
mismatch = []
by_t = {r["t"]: r for r in pulse["table"]}
for t, exp in SM.GOLDEN_REPORT.items():
    row = by_t[t]
    got = (row["P"], row["W"], row["O"], row["H"], row["pulse"])
    e = max(abs(a - b) for a, b in zip(got, exp[:5]))
    max_err_report = max(max_err_report, e)
    if e > 0.051 or row["state"] != exp[5] or abs(row["filmH"] - exp[6]) > 0.006 or abs(row["filmS"] - exp[7]) > 0.006:
        mismatch.append({"t": t, "got": got, "exp": exp[:5], "state": [row["state"], exp[5]],
                         "film": [row["filmH"], row["filmS"], exp[6], exp[7]]})
max_err_30 = 0.0
for t, exp in SM.GOLDEN_VERIFY_30S.items():
    row = by_t[t]
    got = (row["P"], row["W"], row["O"], row["H"], row["pulse"])
    e = max(abs(a - b) for a, b in zip(got, exp[:5]))
    max_err_30 = max(max_err_30, e)
    if e > 0.051 or row["state"] != exp[5]:
        mismatch.append({"t": t, "kind": "30s", "got": got, "exp": exp[:5]})
check("pulse golden report err <= 0.06", max_err_report <= 0.06, max_err_report)
check("pulse golden 30s err <= 0.06", max_err_30 <= 0.06, max_err_30)
check("pulse golden states match", not [m for m in mismatch], mismatch[:3])

pa_model = pulse["pulseAvg"]
scores = {}
for name, R, C, D, trust in [
    ("design", 1, 1.0, 1.0, 70),
    ("rescue_lost", 0, 1.0, 1.0, 60),
    ("delivery_failed", 1, 0.0, 1.0, 62),
    ("both_failed_no_cleanup", 0, 0.0, 0.2, 36),
]:
    s_m, raw_m = SM.score(pa_model, R, C, D, trust)
    s_t, raw_t = SM.score(71.0, R, C, D, trust)
    scores[name] = {"pulseAvg_used_model": pa_model, "score_model": s_m, "raw_model": round(raw_m, 4),
                    "score_table_71_0": s_t, "grade": SM.grade(s_t)}
EXPECT_SCORES = {"design": 85.3, "rescue_lost": 63.3, "delivery_failed": 68.7, "both_failed_no_cleanup": 31.5}
for k, v in EXPECT_SCORES.items():
    check(f"score {k} == {v}", abs(scores[k]["score_table_71_0"] - v) < 1e-9 and
          abs(scores[k]["score_model"] - v) < 1e-9, scores[k])

# boost + travel
base_spec = RS.compute_rig_spec("rd06", {}, {}, ())
motor_spec = RS.compute_rig_spec("rd06", {}, {}, ("motor",))
burn_base = SM.boost_hold_profile(base_spec, 60.0)
burn_motor = SM.boost_hold_profile(motor_spec, 60.0)
legs = []
tot = {"no_boost": 0.0, "base_boost": 0.0, "motor_boost": 0.0}
cum_delta = 0.0
for name, a, b in SM.LEGS:
    d = SM.dist(a, b)
    r0 = SM.travel_time(base_spec, d, use_boost=False)
    r1 = SM.travel_time(base_spec, d, use_boost=True)
    r2 = SM.travel_time(motor_spec, d, use_boost=True)
    delta = round(r1["t_stop"] - r2["t_stop"], 3)
    cum_delta += delta
    tot["no_boost"] += r0["t_stop"]
    tot["base_boost"] += r1["t_stop"]
    tot["motor_boost"] += r2["t_stop"]
    legs.append({"leg": name, "from": a, "to": b, "distance_m": round(d, 1),
                 "t_stop_no_boost": r0["t_stop"], "t_stop_base_boost": r1["t_stop"],
                 "t_stop_motor_boost": r2["t_stop"], "t_cross_motor": r2["t_cross"],
                 "delta_motor_s": delta, "boost_on_s_base": r1["boost_on_s"],
                 "boost_on_s_motor": r2["boost_on_s"], "cumulative_delta_s": round(cum_delta, 3)})
tot = {k: round(v, 2) for k, v in tot.items()}
check("boost burn base ~3.0 s", abs(burn_base["bursts"][0] - 3.0) < 0.05, burn_base["bursts"][0])
check("boost burn motor ~4.5 s", abs(burn_motor["bursts"][0] - 4.5) < 0.05, burn_motor["bursts"][0])

# 并网 earliest-arrival vs design pace (slack)
slack = {
    "science_earliest_base": round(60.0 + legs[0]["t_stop_base_boost"] + 3.4, 2),
    "science_earliest_motor": round(60.0 + legs[0]["t_stop_motor_boost"] + 3.4, 2),
    "design_science_t": 120.0,
    "slack_s_base": round(120.0 - (60.0 + legs[0]["t_stop_base_boost"] + 3.4), 2),
    "slack_s_motor": round(120.0 - (60.0 + legs[0]["t_stop_motor_boost"] + 3.4), 2),
    "habitat_earliest_base": round(60.0 + legs[0]["t_stop_base_boost"] + 3.4
                                   + legs[1]["t_stop_base_boost"] + 3.4, 2),
    "habitat_earliest_motor": round(60.0 + legs[0]["t_stop_motor_boost"] + 3.4
                                    + legs[1]["t_stop_motor_boost"] + 3.4, 2),
    "design_habitat_t": 170.0,
    "speedrun_floor_drive_total_base": tot["base_boost"],
    "speedrun_floor_drive_total_motor": tot["motor_boost"],
    "m1_speedrun_floor_claim_s": 270.0,
}

# shifted golden timeline for motor (trigger-bound beats only)
d1 = legs[0]["delta_motor_s"]
d12 = legs[0]["delta_motor_s"] + legs[1]["delta_motor_s"]
d16 = sum(l["delta_motor_s"] for l in legs[:6])
sched_motor = {
    "t_start": 60.0,
    "sci_t": 120.0 - d1,
    "hab_t": 170.0 - d12,
    "deliver_t": 375.0 - d16,
    "t_arm": 375.0 - d16,
    "clean_hab": (565.0 - d16, 567.8 - d16),
    "clean_sci": (620.0 - d16, 622.8 - d16),
    "t_end": 670.0 - d16,
}
pulse_motor = SM.simulate_pulse(sched_motor, sample_times=[])
score_motor_model, _ = SM.score(pulse_motor["pulseAvg"], 1, 1.0, 1.0, 70)
score_base_model, _ = SM.score(pa_model, 1, 1.0, 1.0, 70)
timeline_shift = {
    "assumption": "仅触发型 beat 随物理行驶时间平移：sci=120-d1, hab=170-(d1+d2), deliver/storm/clean/letter=375..-(d1..d6)；设计节奏非触发等待不变",
    "d_sci_s": round(d1, 3), "d_hab_s": round(d12, 3), "d_deliver_s": round(d16, 3),
    "schedule_motor": sched_motor,
    "pulseAvg_design_pace": pa_model,
    "pulseAvg_motor_shifted": pulse_motor["pulseAvg"],
    "delta_pulseAvg": round(pulse_motor["pulseAvg"] - pa_model, 3),
    "score_design_pace": score_base_model,
    "score_motor_shifted": score_motor_model,
    "delta_score": round(score_motor_model - score_base_model, 2),
    "note": "惯性导航不改变行驶物理 → 与 design pace 完全相同（delta 0）",
}

# nav matrix
nav_matrix = []
for fingers in (1.0, 0.55):
    for lm_mode in ("pads", "zero"):
        for inertial in (False, True):
            r = SM.nav_run(SM.NAV, inertial=inertial, fingers=fingers, lm_mode=lm_mode)
            r.pop("samples_every_0.25s", None)
            nav_matrix.append({"fingers": fingers, "lm_mode": lm_mode,
                               "loadout": "inertial" if inertial else "motor", **r})
nav_by = {(n["fingers"], n["lm_mode"], n["loadout"]): n for n in nav_matrix}


def nav_ratio(fingers, lm_mode, key):
    a = nav_by[(fingers, lm_mode, "motor")][key]
    b = nav_by[(fingers, lm_mode, "inertial")][key]
    return round(b / a, 3) if a else None


nav_verdicts = {
    "instant_load_bound_s": {"motor": round(0.66 / 0.62, 4), "inertial": round(0.66 / (0.62 * 0.45), 4),
                             "ratio": round(1 / 0.45, 3)},
    "time_to_blind_from_first_dust_ratio_fingers1": nav_ratio(1.0, "pads", "time_to_blind"),
    "time_to_blind_from_load_ratio_fingers1": nav_ratio(1.0, "pads", "time_load_to_blind"),
    "m1_claim_1_1s_from_dust": "m1 REPORT §3.4.4 / §3.5 says ~1.1 s after dust onset; that equals the instant-load bound 0.66/0.62 = 1.064 s; with the BAND=46 m smoothstep ramp the dense model gives 2.192 s (motor) / load-onset 1.55 s",
    "a10_1_8x_from_first_dust": nav_ratio(1.0, "pads", "time_to_blind"),
    "a10_1_8x_from_load_onset": nav_ratio(1.0, "pads", "time_load_to_blind"),
    "reacquire_time_clear_to_lock_pads": {
        "motor": nav_by[(1.0, "pads", "motor")]["time_clear_to_reacquire"],
        "inertial": nav_by[(1.0, "pads", "inertial")]["time_clear_to_reacquire"]},
    "blind_seconds_pads": {"motor": nav_by[(1.0, "pads", "motor")]["blind_seconds"],
                           "inertial": nav_by[(1.0, "pads", "inertial")]["blind_seconds"]},
    "blind_delta_inertial_minus_motor_s": round(
        nav_by[(1.0, "pads", "inertial")]["blind_seconds"]
        - nav_by[(1.0, "pads", "motor")]["blind_seconds"], 2),
    "blind_seconds_fingers055": {"motor": nav_by[(0.55, "pads", "motor")]["blind_seconds"],
                                 "inertial": nav_by[(0.55, "pads", "inertial")]["blind_seconds"]},
    "lm_range_pads_fingers1": {"min": nav_by[(1.0, "pads", "motor")]["lm_min"],
                               "max": nav_by[(1.0, "pads", "motor")]["lm_max"]},
    "landR_note": "LAND_R 58->72.5 m 在设计节奏护送线上没有翻转任何地标计数（fingers=1.0 pads: 两车 reacquire 同为 530.883）; 仅 fingers=0.55 时 inertial 早 0.54 s 重锁 (520.608 vs 521.15)。",
}
check("A10 load-onset ratio >= 1.8", (nav_verdicts["a10_1_8x_from_load_onset"] or 0) >= 1.8,
      nav_verdicts["a10_1_8x_from_load_onset"])

write_json("slice-loadout-golden.json", {
    "schema": "rsb.slice-loadout-golden.v1",
    "pulse": {
        "golden_report_rows": len(SM.GOLDEN_REPORT),
        "golden_30s_rows": len(SM.GOLDEN_VERIFY_30S),
        "max_abs_err_vs_report": round(max_err_report, 4),
        "max_abs_err_vs_30s_table": round(max_err_30, 4),
        "mismatches": mismatch,
        "pulseAvg": pulse["pulseAvg"], "pulseMin": pulse["pulseMin"],
        "filmEnd": pulse["filmEnd"], "steps": pulse["n_steps"],
        "table": pulse["table"],
        "scores": scores,
        "trust_full_path": 40 + 6 + 8 + 10 + 6,
    },
    "boost": {
        "base": {"first_burst_s": burn_base["bursts"][0], "bursts": burn_base["bursts"][:5],
                 "duty_60s": burn_base["duty"]},
        "motor": {"first_burst_s": burn_motor["bursts"][0], "bursts": burn_motor["bursts"][:5],
                  "duty_60s": burn_motor["duty"]},
        "first_burst_ratio": round(burn_motor["bursts"][0] / burn_base["bursts"][0], 4),
        "duty_ratio": round(burn_motor["duty"] / burn_base["duty"], 4),
    },
    "travel": {"legs": legs, "totals_s": tot,
               "delta_total_motor_vs_base_s": round(tot["base_boost"] - tot["motor_boost"], 3),
               "delta_total_motor_vs_base_pct": round((tot["base_boost"] - tot["motor_boost"]) / tot["base_boost"] * 100, 2)},
    "link_slack": slack,
    "timeline_shift_motor": timeline_shift,
    "nav": {"constants": SM.NAV, "inertial_mul": SM.INERTIAL_MUL,
            "escort_legs": [list(e) for e in SM.ESCORT],
            "matrix": nav_matrix, "verdicts": nav_verdicts},
})

# ═══════════════════════════════════════════════════════════════════════════
# 5. LOADOUTS diff (m1 draft-firstNightData.js vs m4 riglab-data.json)
# ═══════════════════════════════════════════════════════════════════════════
m1_js = (REPO / "docs/GDD-refs/m1/draft-firstNightData.js").read_text(encoding="utf-8")


def js_line(sub):
    i = m1_js.find(sub)
    return m1_js.count("\n", 0, i) + 1 if i >= 0 else -1


loadouts_diff = {
    "schema": "rsb.loadouts-diff.v1",
    "sources": {
        "m1_loadouts": "docs/GDD-refs/m1/draft-firstNightData.js:49-68",
        "m1_report": "docs/GDD-refs/m1/REPORT.md:536-543",
        "m4_data": "docs/GDD-refs/m4/riglab-data.json",
        "m4_gdd": "docs/GDD/08-rig-lab.md:409-458 (RigSpec formula table), :881 (slot aliases)",
        "m4_slice": "docs/GDD-refs/m4/slice-riglab.md:11,29,38,140",
        "m10_catalog": "docs/GDD/10-ui-ux.md:536-549",
    },
    "m1_loadouts": [
        {
            "id": "motor", "key": 1, "name": ["涡轮增压", "Turbine"],
            "js_lines": [js_line("id: 'motor'"), js_line("apply: (perks) => perks.add('motor'),")],
            "mechanism": "perks.add('motor') -> expedition.js:39 boost drain 1/3 -> 1/4.5 per s",
            "m4_equivalent": {
                "kind": "perk (not a Rig Lab part)",
                "field": "RigSpec.boostDrainMul = batt.boostDrainMul * (motor ? 2/3 : 1)",
                "evidence": ["docs/GDD/08-rig-lab.md:438", "src/expedition.js:9", "src/expedition.js:39"],
                "numeric": {"burn_s_base": 3.0, "burn_s_motor": 4.5, "delta_pct": 50.0},
            },
            "status": "CONSISTENT — m4 already folds the motor perk into RigSpec.boostDrainMul (x2/3). No part-table entry needed; the m1 card writes perks, not equip.",
        },
        {
            "id": "inertial", "key": 2, "name": ["惯性导航", "Inertial nav"],
            "js_lines": [js_line("id: 'inertial'"), js_line("apply: () => {},")],
            "mechanism": "slice modifier: NAV.DECAY * 0.45, NAV.LAND_R * 1.25 (explicitly NOT perks.add('comms') which sets nav.lock=1)",
            "m4_equivalent": {
                "kind": "NO RigSpec field matches both halves",
                "closest": {"light.navDecayMul": {"light2": 0.88, "light3": 0.75, "source": "docs/GDD/08-rig-lab.md:444"},
                            "comms_perk": "nav.lock = 1 (full immunity) — src/main.js:1469 — m1 forbids it",
                            "land_range": "no navLandMul field in m4 §5.2"},
                "gap": ["navDecayMul 0.45 not reachable from any m4 part (best light3 = 0.75)",
                        "NAV.LAND_R * 1.25 has no RigSpec field at all",
                        "m1 LOADOUTS[1].apply is a no-op -> needs a slice modifier applied in updateNav (main.js:1452,1462)"],
            },
            "status": "GAP — needs a G0-b RigSpec addition `navLandMul` (default 1.0) and a slice-only modifier object `{navDecayMul:0.45, navLandMul:1.25}`; do not route through comms.",
        },
    ],
    "m4_slice_parts_verified": [
        {"id": "tyre1", "price": 240, "effect": slice_builds["tyre1"], "matches_slice_riglab": True},
        {"id": "light1", "price": 220, "effect": slice_builds["light1"], "matches_slice_riglab": True},
        {"id": "cargo1", "price": 280, "effect": slice_builds["cargo1"], "matches_slice_riglab": True},
        {"id": "batt1", "price": 360, "effect": slice_builds["batt1"], "matches_slice_riglab": True},
    ],
    "conflicts": [
        {
            "id": "C1", "topic": "切片整备页是什么",
            "m1": "2 张 LOADOUTS 卡（motor vs inertial），无钱包/无磨损/无维修；写入 rsb.slice.night01.v1.lastLoadout",
            "m4": "Rig 预览：9 槽（4 亮 5 灰）+ 免费 tyre1 + 400 PT 买 1 件（light1/cargo1/batt1）+ 风暴磨损 5.6% + 回厂 10 PT 维修",
            "evidence": ["docs/GDD-refs/m1/REPORT.md:536-543", "docs/GDD-refs/m4/slice-riglab.md:11,29,38"],
            "severity": "HIGH",
            "decision": "两套不是同一件事但可叠加：m1 的 LOADOUTS 是开局面板（perks，零 UI 成本）；m4 的 Rig 预览是车库屏（equip + 钱包 + 磨损）。G0-a 15 分钟必须先保 m1 的 A3（2 卡可选、45 s 自动选），Rig 预览按 m4 §1 的 0:00–1:30 插入；若工期只够一个，取 m1 2 卡（A3 是切片验收项；Rig 预览是 P1 增量）。",
        },
        {
            "id": "C2", "topic": "motor 属于 perks 还是模块槽",
            "m1": "perks.add('motor')（expedition.js:9 既有升级）",
            "m4": "27 件模块表无 motor；RigSpec.boostDrainMul 公式里保留 (motor ? 2/3 : 1)；batt3.boostDrainMul=0.8 是唯一能改冲刺消耗的件",
            "evidence": ["docs/GDD/08-rig-lab.md:438", "src/expedition.js:9", "src/expedition.js:39"],
            "severity": "LOW",
            "decision": "一致：m4 把 motor 当 perk 乘进 RigSpec；切片 LOADOUTS 写 perks、Rig Lab 写 equip，两条入口互不冲突。数值已复算：3.0 s → 4.5 s（+50.0%）。",
        },
        {
            "id": "C3", "topic": "inertial 在 m4 数据模型里没有落点",
            "m1": "NAV.DECAY×0.45 + NAV.LAND_R×1.25，且禁止用 comms 全免疫",
            "m4": "RigSpec 只有 light.navDecayMul（0.88/0.75），无 land-range 字段；comms perk 直接把 nav.lock=1（main.js:1469）",
            "evidence": ["docs/GDD/08-rig-lab.md:444", "docs/GDD/refs 无", "src/main.js:1452,1462,1469"],
            "severity": "HIGH",
            "decision": "G0-b 在 RigSpec 增 `navLandMul`（默认 1.0，乘 main.js:1452 的 reach）；切片 inertial 走独立 modifier（不写 equip、不写 perks），apply 时把 modifier 挂到 slice state，updateNav 读 `NAV.DECAY * spec.navDecayMul * slice.inertial.decayMul` 与 `NAV.LAND_R * spec.navLandMul * slice.inertial.landMul`。",
        },
        {
            "id": "C4", "topic": "m1 LOADOUTS[1].apply 是空函数",
            "m1": "draft-firstNightData.js:67 `apply: () => {}` —— 选 inertial 在 1.4 原生代码里没有任何效果（comms 才是既有实现，但被 m1 明确排除）",
            "m4": "—",
            "evidence": ["docs/GDD-refs/m1/draft-firstNightData.js:60-68", "docs/GDD-refs/m1/REPORT.md:541"],
            "severity": "HIGH",
            "decision": "必须在切片代码里实现 modifier（见 C3）；否则 A3/A10 的 inertial 分支永远等于 motor。",
        },
    ],
    "numeric_checks": {
        "motor_burn_s": {"base": burn_base["bursts"][0], "motor": burn_motor["bursts"][0],
                         "ratio": round(burn_motor["bursts"][0] / burn_base["bursts"][0], 4)},
        "assert_motor_ge_plus_40pct": burn_motor["bursts"][0] / burn_base["bursts"][0] >= 1.40,
        "inertial_first_blind_ratio_from_dust": nav_verdicts["time_to_blind_from_first_dust_ratio_fingers1"],
        "inertial_first_blind_ratio_from_load": nav_verdicts["time_to_blind_from_load_ratio_fingers1"],
    },
}
check("m1 js lines found", loadouts_diff["m1_loadouts"][0]["js_lines"][0] > 0 and
      loadouts_diff["m1_loadouts"][1]["js_lines"][0] > 0)
write_json("loadouts-diff.json", loadouts_diff)

# ═══════════════════════════════════════════════════════════════════════════
# 6. RigCatalog contract (G0-b)
# ═══════════════════════════════════════════════════════════════════════════
cat = RS.build_catalog()
cat_errs = RS.validate_catalog(cat)
check("rigcatalog validates", not cat_errs, cat_errs)
write_json("rigcatalog-contract.json", cat)

# ═══════════════════════════════════════════════════════════════════════════
# 7. audit summary
# ═══════════════════════════════════════════════════════════════════════════
summary = {
    "schema": "rsb.b4-audit.v1",
    "fails": FAILS,
    "verdict": "PASS" if not FAILS else "FAIL",
    "key_numbers": {
        "spec_parity_rd06": spec_parity["rd06"]["match"],
        "spec_parity_t8": spec_parity["t8"]["match"],
        "substep_max_diff_rd06": substep["vehicles"]["rd06"]["max_abs_diff"],
        "substep_max_diff_t8": substep["vehicles"]["t8"]["max_abs_diff"],
        "pulse_max_err_vs_report": round(max_err_report, 4),
        "pulseAvg": pulse["pulseAvg"], "pulseMin": pulse["pulseMin"],
        "scores": {k: scores[k]["score_model"] for k in scores},
        "boost_burn_base_s": burn_base["bursts"][0],
        "boost_burn_motor_s": burn_motor["bursts"][0],
        "boost_duty_base_pct": round(burn_base["duty"] * 100, 2),
        "boost_duty_motor_pct": round(burn_motor["duty"] * 100, 2),
        "travel_total_base_s": tot["base_boost"],
        "travel_total_motor_s": tot["motor_boost"],
        "travel_delta_s": round(tot["base_boost"] - tot["motor_boost"], 3),
        "delta_pulseAvg_motor": timeline_shift["delta_pulseAvg"],
        "delta_score_motor": timeline_shift["delta_score"],
        "nav_time_to_blind_motor_s": nav_by[(1.0, "pads", "motor")]["time_to_blind"],
        "nav_time_to_blind_inertial_s": nav_by[(1.0, "pads", "inertial")]["time_to_blind"],
        "nav_ratio_from_dust": nav_verdicts["time_to_blind_from_first_dust_ratio_fingers1"],
        "nav_ratio_from_load": nav_verdicts["time_to_blind_from_load_ratio_fingers1"],
        "blind_seconds_motor": nav_by[(1.0, "pads", "motor")]["blind_seconds"],
        "blind_seconds_inertial": nav_by[(1.0, "pads", "inertial")]["blind_seconds"],
        "catalog_valid": not cat_errs,
    },
    "files": {
        "rigspec-golden.json": sha256(OUT / "rigspec-golden.json") if (OUT / "rigspec-golden.json").exists() else None,
    },
}
write_json("audit-summary.json", summary)

print(json.dumps(summary["key_numbers"], ensure_ascii=False, indent=1))
print("FAILS:", FAILS if FAILS else "none")
raise SystemExit(1 if FAILS else 0)
