#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — B4 regression / self-test (rc=0 on success).

Run from this directory AFTER (or instead of) build_golden.py:
    python3 selftest.py
It re-runs build_golden.py twice to prove determinism, then asserts every
golden number from the emitted JSON files and exercises edge cases on the
library functions directly.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import rigspec as RS
import slice_model as SM
import physics_port as PORT

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
N = {"pass": 0, "fail": 0}
FAILS = []


def ok(name, cond, detail=""):
    if cond:
        N["pass"] += 1
    else:
        N["fail"] += 1
        FAILS.append(f"{name}: {detail}")
        print(f"FAIL {name} {detail}")
    return cond


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def sha(p: Path):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_build():
    r = subprocess.run([sys.executable, "build_golden.py"], cwd=str(HERE),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


def main():
    # ── 0. determinism: build twice, same bytes ─────────────────────────────
    run_build()
    names = ["rigspec-golden.json", "physics-parity.json", "slice-loadout-golden.json",
             "loadouts-diff.json", "rigcatalog-contract.json", "audit-summary.json"]
    h1 = {n: sha(OUT / n) for n in names}
    run_build()
    h2 = {n: sha(OUT / n) for n in names}
    ok("deterministic rebuild (byte-identical JSON)", h1 == h2, h1)
    ok("all 6 output files exist", all((OUT / n).exists() for n in names))

    # ── 1. physics parity ───────────────────────────────────────────────────
    pp = load("physics-parity.json")
    ok("14/14 physics anchors found", all(a["found"] for a in pp["anchors"])
       and len(pp["anchors"]) == 14)
    ok("spec parity RD-06", pp["spec_parity_vs_1_4"]["rd06"]["match"] is True)
    ok("spec parity T-8", pp["spec_parity_vs_1_4"]["t8"]["match"] is True)
    for vid in ("rd06", "t8"):
        st = pp["substep_test"]["vehicles"][vid]
        ok(f"substep parity {vid} < 1e-9", st["max_abs_diff"] < 1e-9, st["max_abs_diff"])
        ok(f"substep parity {vid} ran 10000 steps", pp["substep_test"]["substeps"] == 10000)
    ok("spec injection is not vacuous (tyre1)", pp["spec_injection_sanity"]["tyre1"]["changed"] is True)
    ok("spec injection is not vacuous (tyre3)", pp["spec_injection_sanity"]["tyre3"]["changed"] is True)

    # ── 2. RigSpec golden ───────────────────────────────────────────────────
    rg = load("rigspec-golden.json")
    ok("stat bars baseline match m4 §9.2", rg["stat_bars_got"] == rg["stat_bars_expected"],
       rg["stat_bars_got"])
    ok("no wear-adjusted invariant violations", not rg["invariants"]["violations_wear_adjusted"],
       rg["invariants"]["violations_wear_adjusted"][:2])
    ok("worked example T-8 storm build all pass", rg["worked_example_all_checks_ok"] is True)
    sb = rg["slice_builds"]
    ok("AC-4 tyre1 grip 1.12", abs(sb["tyre1"]["gripFactor"] - 1.12) < 1e-9)
    ok("AC-4 tyre1 topSpeed 31.68", abs(sb["tyre1"]["topSpeed"] - 31.68) < 1e-9)
    ok("AC-4 light1 distance 108", abs(sb["light1"]["lights"]["distance"] - 108.0) < 1e-9)
    ok("AC-4 cargo1 cargoCap 140", sb["cargo1"]["cargoCap"] == 140)
    ok("AC-4 cargo1 unload hold 1.273", abs(sb["cargo1"]["hold_s"] - 1.2727) < 1e-3)
    ok("AC-4 batt1 capMul 1.25 / drain 0.8",
       abs(sb["batt1"]["capMul"] - 1.25) < 1e-9 and abs(sb["batt1"]["batteryDrainMul"] - 0.8) < 1e-9)
    ok("AC-6 wear 75 s in [0.052, 0.060]", 0.052 <= rg["wear_example"]["tyre_wear_75s_12ms_soft0_6"] <= 0.060)
    ok("AC-7 repair = 10 PT", rg["wear_example"]["repair_pt"] == 10)
    ok("gates: G1 t8 stock passes", rg["gate_tests"]["G1"]["results"]["t8_stock"] is True)
    ok("gates: G1 rd06 stock fails", rg["gate_tests"]["G1"]["results"]["rd06_stock"] is False)
    ok("gates: G2 t8 cargo2 fails (needs susp1)", rg["gate_tests"]["G2"]["results"]["t8_cargo2"] is False)
    ok("gates: G2 t8 cargo2+susp1 passes", rg["gate_tests"]["G2"]["results"]["t8_cargo2_susp1"] is True)
    ok("gates: G4 rd06 winch1 passes", rg["gate_tests"]["G4"]["results"]["rd06_winch1"] is True)
    ok("gates: G8 b7 stock passes", rg["gate_tests"]["G8"]["results"]["b7_stock"] is True)
    # m4 §5.5 literal bound inconsistency is *recorded* (finding F2/F3), not hidden
    ok("finding recorded: m4 §5.5 literal cargoArmor bound violated by M-2 3xcargo3",
       any(v["vid"] == "m2" and v["field"] == "cargoArmor"
           for v in rg["invariants"]["literal_m4_5_5_violations_zero_wear_extremes"]))
    ok("finding recorded: wear breaks literal capMul/repairMul floors",
       {"capMul", "repairMul"}.issubset(set(rg["invariants"]["literal_m4_5_5_violations_due_to_wear"]["fields"])))

    # ── 3. slice loadout golden ─────────────────────────────────────────────
    sl = load("slice-loadout-golden.json")
    ok("pulse golden table (report rows) max err <= 0.06",
       sl["pulse"]["max_abs_err_vs_report"] <= 0.06, sl["pulse"]["max_abs_err_vs_report"])
    ok("pulse golden 30 s table max err <= 0.06",
       sl["pulse"]["max_abs_err_vs_30s_table"] <= 0.06, sl["pulse"]["max_abs_err_vs_30s_table"])
    ok("pulse has no row/state mismatches", sl["pulse"]["mismatches"] == [])
    ok("pulseAvg 71.0 (model 71.021)", abs(sl["pulse"]["pulseAvg"] - 71.0) < 0.1, sl["pulse"]["pulseAvg"])
    ok("pulseMin 42.5 (model 42.54)", abs(sl["pulse"]["pulseMin"] - 42.5) < 0.1)
    sc = sl["pulse"]["scores"]
    for k, v in (("design", 85.3), ("rescue_lost", 63.3), ("delivery_failed", 68.7),
                 ("both_failed_no_cleanup", 31.5)):
        ok(f"score {k} == {v}", abs(sc[k]["score_model"] - v) < 1e-9 and
           abs(sc[k]["score_table_71_0"] - v) < 1e-9, sc[k])
    ok("trust full path 40->70", sl["pulse"]["trust_full_path"] == 70)
    b = sl["boost"]
    ok("boost burn base ~3.0 s", abs(b["base"]["first_burst_s"] - 3.0) < 0.05)
    ok("boost burn motor ~4.5 s", abs(b["motor"]["first_burst_s"] - 4.5) < 0.05)
    ok("A3 motor boost duration +40%..+55%", 1.40 <= b["first_burst_ratio"] <= 1.55, b["first_burst_ratio"])
    ok("boost duty 60 s motor > base", b["motor"]["duty_60s"] > b["base"]["duty_60s"])
    tr = sl["travel"]
    ok("9 golden-path legs measured", len(tr["legs"]) == 9)
    ok("motor saves time on the golden path", tr["delta_total_motor_vs_base_s"] > 0)
    ok("link slack at science > 40 s (design pace is not physics-limited)",
       sl["link_slack"]["slack_s_base"] > 40)
    ok("link earliest motor < base",
       sl["link_slack"]["science_earliest_motor"] < sl["link_slack"]["science_earliest_base"])
    ts = sl["timeline_shift_motor"]
    ok("shifted-timeline score unchanged at 1 decimal", ts["delta_score"] == 0.0, ts["delta_score"])
    ok("shifted pulseAvg delta tiny (<=0.1)", abs(ts["delta_pulseAvg"]) <= 0.1, ts["delta_pulseAvg"])
    nv = sl["nav"]["verdicts"]
    ok("A10 ratio from load onset >= 1.8", nv["a10_1_8x_from_load_onset"] >= 1.8,
       nv["a10_1_8x_from_load_onset"])
    ok("finding recorded: ratio from first dust < 1.8", nv["a10_1_8x_from_first_dust"] < 1.8,
       nv["a10_1_8x_from_first_dust"])
    ok("inertial blind seconds < motor",
       nv["blind_seconds_pads"]["inertial"] < nv["blind_seconds_pads"]["motor"])
    ok("reacquire = dust clear + HOLD + 1/rate (2.792 s with 2 landmarks)",
       abs(nv["reacquire_time_clear_to_lock_pads"]["motor"] - 2.792) < 0.01)
    ok("A10 满尘后 <=3 s blind (fingers=1.0 motor)",
       sl["nav"]["matrix"][0]["time_to_blind"] <= 3.0, sl["nav"]["matrix"][0]["time_to_blind"])

    # ── 4. LOADOUTS diff ────────────────────────────────────────────────────
    ld = load("loadouts-diff.json")
    ok("4 conflicts recorded", len(ld["conflicts"]) == 4)
    ok("every conflict has evidence", all(c.get("evidence") for c in ld["conflicts"]))
    ok("motor numeric check passes +40%", ld["numeric_checks"]["assert_motor_ge_plus_40pct"] is True)
    ok("inertial gap flagged (no m4 field)", "GAP" in ld["m1_loadouts"][1]["status"])
    ok("motor consistent with m4 boostDrainMul", "CONSISTENT" in ld["m1_loadouts"][0]["status"])

    # ── 5. RigCatalog contract ──────────────────────────────────────────────
    cat = load("rigcatalog-contract.json")
    errs = RS.validate_catalog(cat)
    ok("RigCatalog validates", errs == [], errs)
    ok("RigCatalog 9 slots / 5 vehicles / 27 modules / 27 tree",
       len(cat["slots"]) == 9 and len(cat["vehicles"]) == 5
       and len(cat["modules"]) == 27 and len(cat["tree"]) == 27)
    ok("RigCatalog slot aliases complete",
       cat["slotAliases"] == {"tyre": "tire", "susp": "suspension", "batt": "battery",
                              "light": "lamp", "winch": "winch", "cargo": "cargo",
                              "cabin": "cabin", "arm": "arm", "dock": "droneDock"})
    ok("RigCatalog slice block 4 lit 5 locked",
       len(cat["slice"]["litSlots"]) == 4 and len(cat["slice"]["lockedSlots"]) == 5)
    ok("RigCatalog slice wallet 400 / free tyre1 / choices",
       cat["slice"]["wallet0"] == 400 and cat["slice"]["freePart"] == "tyre1"
       and cat["slice"]["buyChoices"] == ["light1", "cargo1", "batt1"])
    # vehicle stats computed from baseline spec must equal the m4 numbers
    vmap = {v["id"]: v["stats"] for v in cat["vehicles"]}
    ok("RigCatalog vehicle bars rd06 70/72/76/56/9/0",
       "/".join(str(vmap["rd06"][k]) for k in ("speed", "accel", "grip", "range", "cargo", "armor")) == "70/72/76/56/9/0")
    ok("RigCatalog m2 cargo bar 62", vmap["m2"]["cargo"] == 62)

    # ── 6. audit summary ────────────────────────────────────────────────────
    au = load("audit-summary.json")
    ok("audit verdict PASS", au["verdict"] == "PASS" and au["fails"] == [])
    ok("audit key numbers src", au["key_numbers"]["substep_max_diff_rd06"] == 0.0
       and au["key_numbers"]["substep_max_diff_t8"] == 0.0)

    # ── 7. library edge cases / numerical stability ─────────────────────────
    # purity
    a = RS.compute_rig_spec("b7", {"cargo": ["cargo2", "cargo1"], "tyre": "tyre2"}, {"tyre": 0.3}, ("motor",))
    b2 = RS.compute_rig_spec("b7", {"cargo": ["cargo2", "cargo1"], "tyre": "tyre2"}, {"tyre": 0.3}, ("motor",))
    ok("compute_rig_spec pure (deep equal)", a == b2)
    # cargo stack: 2 x cargo3 on T-8 => capBase 140 + 520 = 660, armor .55^2, stormArmor .6^2*.85
    s = RS.compute_rig_spec("t8", {"cargo": ["cargo3", "cargo3"], "tyre": "tyre3", "batt": "batt3"})
    ok("T-8 2x cargo3 stack: cap 660", s["cargoCap"] == 660, s["cargoCap"])
    ok("T-8 2x cargo3 stack: armor .3025", abs(s["cargoArmor"] - 0.3025) < 1e-12, s["cargoArmor"])
    ok("T-8 storm set: stormArmor .306", abs(s["stormArmor"] - 0.306) < 1e-12, s["stormArmor"])
    ok("T-8 storm set: softPenalty .16", abs(s["softPenalty"] - 0.16) < 1e-12, s["softPenalty"])
    # cargo list padding: single-element list on T-8 is padded to 2 nulls
    ok("T-8 cargo list padded", RS.compute_rig_spec("t8", {"cargo": ["cargo1"]})["cargoCap"] == 220)
    # wear clamps + non-finite
    ok("wear NaN -> 0", RS.compute_rig_spec("rd06", {}, {"tyre": float("nan")})["gripFactor"] == 1.0)
    ok("wear >1 clamps to 1", abs(RS.compute_rig_spec("rd06", {}, {"tyre": 5})["gripFactor"] - 0.75) < 1e-12)
    ok("unknown part id raises KeyError (error path)",
       _raises(lambda: RS.compute_rig_spec("rd06", {"tyre": "nope"})))
    # ks-2 cannot fit cargo: cargo slot ignored
    ok("KS-2 cannot fit cargo", RS.compute_rig_spec("ks2", {"cargo": "cargo3"})["cargoCap"] == 30)
    # pulse dt convergence (numerical stability)
    p1 = SM.simulate_pulse(SM.default_schedule())
    p2 = SM.simulate_pulse(SM.default_schedule(), dt=0.125)
    ok("pulse dt 0.25 vs 0.125 converges (|dPA| <= 0.02)",
       abs(p1["pulseAvg"] - p2["pulseAvg"]) <= 0.02, abs(p1["pulseAvg"] - p2["pulseAvg"]))
    # nav dt stability at 1/240 equals 1/120 to 1 ms
    n1 = SM.nav_run(SM.NAV, inertial=False, dt=1 / 120)
    n2 = SM.nav_run(SM.NAV, inertial=False, dt=1 / 240)
    ok("nav first_blind stable across dt (<=1 ms)", abs(n1["first_blind"] - n2["first_blind"]) <= 1e-3)
    # pulse trust / event boundaries: never below 0 or above 100 on extreme schedule
    extreme = SM.default_schedule()
    extreme.update({"sci_t": 60.0, "hab_t": 60.0, "deliver_t": 60.0, "clean_hab": (60.0, 60.0),
                    "clean_sci": (60.0, 60.0), "t_end": 200.0})
    pe = SM.simulate_pulse(extreme, sample_times=[60, 100, 150, 200])
    ok("extreme schedule stays within 0..100",
       all(0 <= r["P"] <= 100 and 0 <= r["W"] <= 100 and 0 <= r["O"] <= 100 and 0 <= r["H"] <= 100
           for r in pe["table"]))
    # empty/no-op schedule: gauges drain but stay clamped
    ext2 = dict(extreme)
    ext2.update({"sci_t": 1e9, "hab_t": 1e9, "deliver_t": 1e9, "t_end": 600.0})
    pe2 = SM.simulate_pulse(ext2, sample_times=[600])
    ok("offline schedule P hits 0 and clamps", pe2["table"][0]["P"] == 0.0)

    print(f"\nselftest: {N['pass']} passed, {N['fail']} failed")
    if FAILS:
        for f in FAILS:
            print(" -", f)
        return 1
    return 0


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


if __name__ == "__main__":
    raise SystemExit(main())
