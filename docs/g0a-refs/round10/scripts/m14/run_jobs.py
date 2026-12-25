#!/usr/bin/env python3
"""Run m14 sweep jobs sequentially through shot9.mjs, resume-safe, and record stats."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import m14lib  # noqa: E402
import jobs_r10  # noqa: E402

FINAL_CFG = None
FINAL_PATH = os.path.join(HERE, "final_cfg.json")
if os.path.exists(FINAL_PATH):
    FINAL_CFG = json.load(open(FINAL_PATH))


def main(argv):
    want = argv[1:]
    os.makedirs(m14lib.AUDITS, exist_ok=True)
    stats_path = os.path.join(m14lib.AUDITS, "sweep_stats.json")
    sweep = {}
    if os.path.exists(stats_path):
        sweep = json.load(open(stats_path))
    for job in jobs_r10.JOBS:
        name = job["name"]
        if want and name not in want:
            continue
        cfg = job["cfg"]
        if cfg == "FINAL":
            if FINAL_CFG is None:
                print("[skip] %s: final_cfg.json missing" % name)
                continue
            cfg = FINAL_CFG
        r = m14lib.run_shot(name, job["view"], cfg, storm=bool(job.get("storm")), raw=job.get("raw"))
        if r.get("ok") is False:
            print("[FAIL] %s rc=%s %s" % (name, r.get("rc"), (r.get("stderr") or "")[-400:]))
            return 1
        d = r["json"]
        evs = [{"label": e["label"][:80], "ok": e["ok"], "value": e.get("value")} for e in d["info"].get("evals", [])]
        st = m14lib.stat_of(name)
        sweep[name] = {
            "name": name, "view": job["view"], "storm": bool(job.get("storm")), "cfg": cfg,
            "tag": job.get("tag"), "desc": job.get("desc", ""),
            "png": d["png"], "json": d["json"], "bytes": d["bytes"],
            "timing": {k: d["timing"][k] for k in ("totalMs", "bootMs", "startMs", "waitMs", "framesMs", "shotMs")},
            "calls": d["info"].get("calls"), "tris": d["info"].get("tris"),
            "envState": {k: d["info"].get("envState", {}).get(k) for k in ("nightF", "duskF", "dayF", "stormF")},
            "fogDensity": d["info"].get("fogDensity"),
            "lights": d["info"].get("lights"),
            "envTune": d["info"].get("envTune"),
            "skyUniforms": d["info"].get("skyUniforms"),
            "evals": evs,
            "consoleErrors": len(d["info"].get("console", {}).get("errors", [])),
            "consoleExceptions": len(d["info"].get("console", {}).get("exceptions", [])),
            "stats": m14lib.compact(st),
            "full": st,
        }
        with open(stats_path, "w") as f:
            json.dump(sweep, f, indent=1)
        s = sweep[name]["stats"]
        print("%-14s %-6s mean %5.1f med %5.1f clip %4.2f T/B %4.2f B/R %4.2f hbar %4.2f%%/%4.1fpx exp %.2f glow %.2f | %s" % (
            name, job["view"], s["mean"], s["median"], s["clip_any_pct"], s["T/B"], s["B/R"], s["hbar"], s["hbar_thick"],
            (d["info"].get("skyUniforms") or {}).get("uGlowW", 0), (evs[0]["value"] or {}).get("uExposure", 1) if evs and isinstance(evs[0]["value"], dict) else 1,
            "skip" if r.get("skipped") else ("%.0fs" % r["sec"])))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
