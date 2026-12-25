#!/usr/bin/env python3
"""finalize.py — one-command refresh for m13 deliverables: sync the m12 plan snapshot, syntax
check, run the selftest, dump metrics, validate GLSL, redraw the CPU projection previews and
re-sync REPORT.md's data-driven parts. Deterministic (no timestamps in any output).

Usage: python3 scripts/finalize.py [--no-sync]
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
NODE = os.path.abspath(os.path.join(BASE, "../../../.scratch/node/bin/node"))


def run(cmd, cwd=BASE, ok_codes=(0,), capture=True):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if p.returncode not in ok_codes:
        sys.stderr.write("FAILED: %s\n%s\n%s\n" % (" ".join(cmd), p.stdout[-2000:], p.stderr[-2000:]))
        raise SystemExit(1)
    return p.stdout


def read(p):
    return open(os.path.join(BASE, p), encoding="utf8").read()


def write(p, s):
    open(os.path.join(BASE, p), "w", encoding="utf8").write(s)


def main():
    if "--no-sync" not in sys.argv[1:]:
        print(run([sys.executable, "scripts/sync_snapshot.py"]).strip())
    print(run([sys.executable, "scripts/sync_snapshot.py", "--check"]).strip())
    run([NODE, "--check", "out/neon_life.js"])
    st = run([NODE, "out/selftest.mjs"])
    st_last = [l for l in st.strip().splitlines() if l.startswith("{")][-1]
    st_json = json.loads(st_last)
    m12 = json.loads(st.strip().splitlines()[-3] if False else st_last)  # placeholder
    print(run([NODE, "scripts/metrics.mjs"]).strip().splitlines()[-1])
    print(run([sys.executable, "scripts/validate_glsl.py"]).strip().splitlines()[-1])
    prev = json.loads(run([NODE, "scripts/sky_preview.mjs"]).strip())
    run([sys.executable, "scripts/draw_preview.py"])
    run([sys.executable, "scripts/report_sync.py"])
    met = json.load(open(os.path.join(BASE, "audits/metrics.json")))
    snap = json.load(open(os.path.join(BASE, "audits/snapshot_sync.json")))
    print(json.dumps({"selftest_ok": st_json["ok"], "module_sha256": met["sha256"],
                      "plan_sha256": snap["plan_sha256"], "previews": prev["views"]}))


if __name__ == "__main__":
    main()
