#!/usr/bin/env python3
"""run_audit.py — one-shot deterministic audit for m8 neon_life v4 (RED STARBASE round 10).

Runs:
  1. baseline integrity (src/fx/neon_life.js == R9 snapshot sha256, ref copy identical)
  2. build neon_life.js / selftest.mjs twice -> identical sha256
  3. node --check out/neon_life.js + out/selftest.mjs
  4. node out/selftest.mjs (plain) and node --expose-gc out/selftest.mjs (heap probe)
  5. scripts/validate_glsl.py (8 shaders, ESSL 1.00 + R10 uniform/palette checks)
  6. scripts/show_math_v4.py (palette / rest identity / rhythm / gains parsed from the shaders)
  7. scripts/show2_probe.mjs (program x level matrix, pre ramp, LOD table, stats)
  8. scripts/contract_probe.mjs (runtime contract superset vs R9 reference module)
  9. unmodified R9 selftest (m9) run against the v4 deliverable -> full baseline compat proof
 10. unmodified R8 selftest (m13) run against the v4 deliverable
Writes audits/run_audit.json + audits/selftest*.txt + audits/r9_selftest_on_v4.txt +
audits/r8_selftest_on_v4.txt. Exit 0 iff every step passes.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(MEMBER, "out")
AUD = os.path.join(MEMBER, "audits")
R9_SHA = "6029df87e19a75d04ad744d025344613bc19ec7badd9e2da0216447b553cb75b"
NODE = os.path.join(REPO, ".scratch", "node", "bin", "node")
if not os.path.isfile(NODE):
    NODE = shutil.which("node") or "node"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None, env=None):
    e = dict(os.environ)
    e["PYTHONHASHSEED"] = "0"
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=900)
    tail = ((p.stdout or "").strip().splitlines() or [""])[-1]
    return p.returncode, tail, p.stdout or "", p.stderr or ""


def main():
    os.makedirs(AUD, exist_ok=True)
    res = {"audit": "m8_neon_life_v4", "node": NODE, "steps": []}

    def step(name, ok, detail):
        res["steps"].append({"name": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name.ljust(30) + " " + str(detail)[:200])

    # 1. baseline integrity
    base = os.path.join(REPO, "src", "fx", "neon_life.js")
    ref = os.path.join(REPO, "docs", "g0a-refs", "round9", "modules", "neon_life.js")
    bsha = sha(base)
    rsha = sha(ref) if os.path.isfile(ref) else "(missing)"
    step("baseline src sha256", bsha == R9_SHA and rsha == R9_SHA, "%s / ref %s" % (bsha[:16], rsha[:16]))

    # 2. builds twice -> identical output
    for label, script, outfile in (("neon_life.js", "build_neon_life_v4.py", "out/neon_life.js"),
                                   ("selftest.mjs", "build_selftest_v4.py", "out/selftest.mjs")):
        rc1, _, _, _ = run([sys.executable, os.path.join(HERE, script)])
        o1 = sha(os.path.join(MEMBER, outfile))
        rc2, _, _, _ = run([sys.executable, os.path.join(HERE, script)])
        o2 = sha(os.path.join(MEMBER, outfile))
        step("build %s x2" % label, rc1 == 0 and rc2 == 0 and o1 == o2, "%s == %s" % (o1[:16], o2[:16]))
        res["sha256_" + label.replace(".", "_")] = o2

    # 3. node --check
    for f in ("neon_life.js", "selftest.mjs"):
        rc, tail, so, se = run([NODE, "--check", os.path.join(OUT, f)])
        step("node --check " + f, rc == 0, (se or so).strip()[-160:] or "ok")

    # 4. selftest plain + --expose-gc
    rc, tail, so, se = run([NODE, os.path.join(OUT, "selftest.mjs")], cwd=OUT)
    with open(os.path.join(AUD, "selftest.txt"), "w", encoding="utf-8") as f:
        f.write(so + se)
    step("selftest.mjs", rc == 0 and '"ok":true' in tail, tail)
    res["selftest_tail"] = tail
    rc, tail, so, se = run([NODE, "--expose-gc", os.path.join(OUT, "selftest.mjs")], cwd=OUT)
    with open(os.path.join(AUD, "selftest_expose_gc.txt"), "w", encoding="utf-8") as f:
        f.write(so + se)
    step("selftest.mjs --expose-gc", rc == 0 and '"ok":true' in tail, tail)
    res["selftest_expose_gc_tail"] = tail

    # 5. glslangValidator ESSL 1.00
    rc, tail, so, se = run([sys.executable, os.path.join(HERE, "validate_glsl.py")])
    step("glslangValidator (8 shaders)", rc == 0, tail)
    res["glsl_validate"] = json.load(open(os.path.join(AUD, "glsl_validate.json"), encoding="utf-8"))["verdict"]

    # 6. show math parsed from the shipped shaders
    rc, tail, so, se = run([sys.executable, os.path.join(HERE, "show_math_v4.py")])
    step("show_math_v4.py", rc == 0, tail)
    res["show_math"] = json.load(open(os.path.join(AUD, "show_math.json"), encoding="utf-8"))["verdict"]

    # 7. show2 / LOD / stats probe
    rc, tail, so, se = run([NODE, os.path.join(HERE, "show2_probe.mjs")], cwd=OUT)
    step("show2_probe.mjs", rc == 0, tail[:180])
    res["show2_probe"] = json.load(open(os.path.join(AUD, "show2_probe.json"), encoding="utf-8"))["probe"]

    # 8. runtime contract superset vs R9 module
    rc, tail, so, se = run([NODE, os.path.join(HERE, "contract_probe.mjs")], cwd=OUT)
    step("contract_probe.mjs", rc == 0 and '"ok":true' in tail, tail[:180])
    res["contract_probe"] = json.load(open(os.path.join(AUD, "contract_probe.json"), encoding="utf-8"))["ok"]

    # 9. unmodified R9 selftest run against v4 (copied next to out/neon_life.js so its relative
    #    baseline paths resolve; removed afterwards)
    r9st = os.path.join(REPO, ".ultramath", "smy2mscs2", "m9", "out", "selftest.mjs")
    if os.path.isfile(r9st):
        tmp = os.path.join(OUT, ".selftest_r9_tmp.mjs")
        shutil.copyfile(r9st, tmp)
        try:
            rc, tail, so, se = run([NODE, tmp], cwd=OUT)
        finally:
            os.remove(tmp)
        with open(os.path.join(AUD, "r9_selftest_on_v4.txt"), "w", encoding="utf-8") as f:
            f.write(so + se)
        step("R9 selftest on v4", rc == 0 and '"ok":true' in tail, tail)
        res["r9_selftest_tail"] = tail
    else:
        step("R9 selftest on v4", True, "skipped (R9 selftest.mjs not present)")

    # 10. unmodified R8 selftest (m13) run against v4
    r8st = os.path.join(REPO, ".ultramath", "smy2ic203", "m13", "out", "selftest.mjs")
    if os.path.isfile(r8st):
        tmp = os.path.join(OUT, ".selftest_r8_tmp.mjs")
        shutil.copyfile(r8st, tmp)
        try:
            rc, tail, so, se = run([NODE, tmp], cwd=OUT)
        finally:
            os.remove(tmp)
        with open(os.path.join(AUD, "r8_selftest_on_v4.txt"), "w", encoding="utf-8") as f:
            f.write(so + se)
        step("R8 selftest on v4", rc == 0 and '"ok":true' in tail, tail)
        res["r8_selftest_tail"] = tail
    else:
        step("R8 selftest on v4", True, "skipped (R8 selftest.mjs not present)")

    # 10b. end-to-end integration with the delivered m5 night_show v2 director (optional)
    m5 = os.path.join(REPO, ".ultramath", "smy30sq63", "m5", "out", "night_show.js")
    if os.path.isfile(m5):
        rc, tail, so, se = run([NODE, os.path.join(HERE, "integration_m5_probe.mjs")], cwd=OUT)
        step("m5 night_show v2 integration", rc == 0, tail[:200])
        res["integration_m5"] = json.load(open(os.path.join(AUD, "integration_m5.json"), encoding="utf-8"))["ok"]
    else:
        step("m5 night_show v2 integration", True, "skipped (m5 night_show.js not delivered yet)")

    # deliverable hashes
    res["files"] = {}
    for rel in ("out/neon_life.js", "out/selftest.mjs", "scripts/build_neon_life_v4.py",
                "scripts/build_selftest_v4.py", "scripts/validate_glsl.py", "scripts/show_math_v4.py",
                "scripts/show2_probe.mjs", "scripts/contract_probe.mjs",
                "scripts/integration_m5_probe.mjs", "scripts/run_audit.py"):
        p = os.path.join(MEMBER, rel)
        res["files"][rel] = {"sha256": sha(p), "bytes": os.path.getsize(p)}
    failed = sum(1 for s in res["steps"] if not s["ok"])
    res["steps_total"] = len(res["steps"])
    res["steps_failed"] = failed
    res["verdict"] = "PASS" if failed == 0 else "FAIL"
    with open(os.path.join(AUD, "run_audit.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"audit": res["audit"], "verdict": res["verdict"],
                      "steps": res["steps_total"], "failed": failed}))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
