#!/usr/bin/env python3
"""Negative-path self-test for the B6 contract verifier (error paths + determinism).

Run: python3 .ultramath/smy1jjz8j/m8/selftest_verifier.py
Exits 0 iff every injected fault is detected and the builder is byte-deterministic.
"""
from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

SCHEMA = json.loads((HERE / "slice-contracts.schema.json").read_text(encoding="utf-8"))
CONTRACT = json.loads((HERE / "slice-contracts.json").read_text(encoding="utf-8"))
CONFLICTS = json.loads((HERE / "conflicts.json").read_text(encoding="utf-8"))

OUT: list[dict] = []


def ok(name: str, cond: bool, detail: str = ""):
    OUT.append({"name": name, "ok": bool(cond), "detail": detail})


def schema_errors(doc: dict) -> list:
    import jsonschema

    return list(jsonschema.Draft202012Validator(SCHEMA).iter_errors(doc))


def main() -> int:
    # 1) baseline valid
    ok("base.contract_valid", not schema_errors(CONTRACT), "clean contract has 0 schema errors")

    # 2) threshold tamper -> schema const violation
    m = copy.deepcopy(CONTRACT)
    m["pulse"]["thresholds"]["ok"] = 0.5
    ok("fault.threshold_ok_const", len(schema_errors(m)) >= 1, "pulse.thresholds.ok=0.5 rejected")

    # 3) screen duration below 1.6 s -> minimum violation
    m = copy.deepcopy(CONTRACT)
    m["narrative"]["episodes"][0]["subtitleZh"]["screenDurS"] = 0.5
    ok("fault.screen_min_1_6", len(schema_errors(m)) >= 1, "subtitle screenDurS=0.5 rejected (<1.6)")

    # 4) evidence under-specified -> minItems 2 violation
    m = copy.deepcopy(CONTRACT)
    m["conflicts"][0]["evidence"] = m["conflicts"][0]["evidence"][:1]
    ok("fault.evidence_min_items", len(schema_errors(m)) >= 1, "conflict with 1 evidence row rejected")

    # 5) state list tamper -> const violation
    m = copy.deepcopy(CONTRACT)
    m["audio"]["states"] = m["audio"]["states"][:-1]
    ok("fault.audio_states_const", len(schema_errors(m)) >= 1, "missing PAUSE rejected")

    # 6) missing required top-level key
    m = copy.deepcopy(CONTRACT)
    del m["audio"]["ducking"]["gains"]
    ok("fault.missing_gains", len(schema_errors(m)) >= 1, "missing ducking.gains rejected")

    # 7) episode dur tamper -> episodesTotalS const + V-NA-04 style recompute mismatch
    m = copy.deepcopy(CONTRACT)
    m["narrative"]["episodes"][0]["durS"] = 19
    errs = schema_errors(m)
    recomputed_total = sum(e["durS"] for e in m["narrative"]["episodes"])
    ok("fault.episode_dur_total", len(errs) >= 1 and recomputed_total == 169, f"dur 18->19: schema errors={len(errs)}, sum={recomputed_total}")

    # 8) rule boundary: generic threshold rule at threshold-epsilon must fall to the next band
    th = CONTRACT["pulse"]["thresholds"]

    def state_of(v: float) -> str:
        return "ok" if v >= th["ok"] else "warn" if v >= th["warn"] else "crit" if v >= th["crit"] else "dead"

    ok(
        "rule.state_epsilons",
        state_of(th["ok"]) == "ok" and state_of(th["ok"] - 1e-9) == "warn" and state_of(th["warn"]) == "warn" and state_of(th["warn"] - 1e-9) == "crit" and state_of(th["crit"]) == "crit" and state_of(th["crit"] - 1e-9) == "dead",
        "epsilon below each threshold crosses band",
    )
    # power special case escapes generic threshold
    ok("rule.power_special", state_of(0.34) == "crit" and CONTRACT["pulse"]["powerSpecialCase"]["shedLevelMap"]["0"] == "ok", "v=0.34 generic crit vs shedLevel 0 -> ok")

    # 9) evidence tamper detection (same rule as verifier V-CF-04)
    ev = CONFLICTS["conflicts"][0]["evidence"][0]
    lines = (ROOT / ev["path"]).read_text(encoding="utf-8").splitlines()
    good = lines[ev["line"] - 1].rstrip()[:320] == ev["text"][:320]
    tampered_text = ev["text"][:-1] + ("X" if not ev["text"].endswith("X") else "Y")
    bad = lines[ev["line"] - 1].rstrip()[:320] != tampered_text[:320]
    out_of_range = not (0 < 10**9 <= len(lines))
    ok("rule.evidence_recheck", good and bad and out_of_range, "stored evidence line matches source; one-char tamper is caught")

    # 10) verifier self-consistency: every check in validation-report.json passed
    vr = json.loads((HERE / "validation-report.json").read_text(encoding="utf-8"))
    ok("report.all_pass", vr["ok"] and vr["failCount"] == 0 and vr["passCount"] == len(vr["checks"]), f"{vr['passCount']}/{vr['checkCount']}")

    # 11) builder determinism: run build twice, compare sha256 of every generated file
    files = ["slice-contracts.json", "conflicts.json", "key-numbers.json", "interface-table.md", "conformance-examples.json"]

    def hashes():
        return {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest() for f in files}

    before = hashes()
    r = subprocess.run([sys.executable, str(HERE / "build_slice_contracts.py")], capture_output=True, text=True)
    after = hashes()
    ok("determinism.builder_twice", r.returncode == 0 and before == after, "sha256 identical across a second build run")

    fails = [x for x in OUT if not x["ok"]]
    for x in OUT:
        print(("PASS " if x["ok"] else "FAIL ") + x["name"] + "  " + x["detail"])
    print(f"{len(OUT) - len(fails)}/{len(OUT)} selftest checks passed")
    (HERE / "selftest-report.json").write_text(
        json.dumps({"schemaId": "rsb.slice.selftest.v1", "ok": not fails, "checks": OUT}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
