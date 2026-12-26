#!/usr/bin/env python3
"""run_audit.py — one-shot deterministic audit for m10 neon_life v5 (RED STARBASE round 11).

Runs:
  1. baseline integrity (docs/g0a-refs/round10/modules/neon_life.js == src/fx/neon_life.js sha)
  2. build neon_life.js / selftest.mjs twice -> identical sha256
  3. node --check out/neon_life.js + out/selftest.mjs
  4. node out/selftest.mjs (plain) and node --expose-gc out/selftest.mjs
  5. scripts/validate_glsl.py (8 shaders ESSL 1.00 + v5 uniform wiring)
  6. scripts/show_math_v5.py (palette / LOD / burst schedule / rest identity / ranges)
  7. scripts/contract_probe.mjs (runtime contract superset vs R10 reference module)
  8. scripts/v5_probe.mjs (LOD matrix, budget, burst envelope, response ranges)
  9. scripts/integration_m5_probe.mjs (m5 night_show v3 director 420 s vs R10 reference)
 10. unmodified R10 selftest (m8 v4) on v5 -> audits/r10_selftest_on_v5.txt
 11. unmodified R9 selftest (m9 v3) on v5 -> audits/r9_selftest_on_v5.txt
 12. unmodified R8 selftest (m13 v2) on v5 -> audits/r8_selftest_on_v5.txt
Writes audits/run_audit.json. Exit 0 iff every step passes.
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
R10_SHA = "4b640deceefe5665433774bf6d94a0737d465e658338b8161164eed5f1a12b4b"
NODE = os.path.join(REPO, ".scratch", "node", "bin", "node")
if not os.path.isfile(NODE):
    NODE = shutil.which("node") or "node"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=None):
    e = dict(os.environ)
    e["PYTHONHASHSEED"] = "0"
    p = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=900)
    tail = ((p.stdout or "").strip().splitlines() or [""])[-1]
    return p.returncode, tail, p.stdout or "", p.stderr or ""


def main():
    os.makedirs(AUD, exist_ok=True)
    res = {"audit": "m10_neon_life_v5", "node": NODE, "steps": []}

    def step(name, ok, detail):
        res["steps"].append({"name": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name.ljust(32) + " " + str(detail)[:200])

    # 1. baseline integrity
    base = os.path.join(REPO, "src", "fx", "neon_life.js")
    ref = os.path.join(REPO, "docs", "g0a-refs", "round10", "modules", "neon_life.js")
    bsha = sha(base)
    rsha = sha(ref)
    step("baseline src/ref sha256", bsha == R10_SHA and rsha == R10_SHA, "%s / ref %s" % (bsha[:16], rsha[:16]))

    # 2. builds twice -> identical output
    for label, script, outfile in (("neon_life.js", "build_neon_life_v5.py", "out/neon_life.js"),
                                   ("selftest.mjs", "build_selftest_v5.py", "out/selftest.mjs")):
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

    # 6. show_math_v5.py
    rc, tail, so, se = run([sys.executable, os.path.join(HERE, "show_math_v5.py")])
    step("show_math_v5.py", rc == 0, tail[:180])
    res["show_math"] = json.load(open(os.path.join(AUD, "show_math.json"), encoding="utf-8"))["verdict"]

    # 7. contract probe
    rc, tail, so, se = run([NODE, os.path.join(HERE, "contract_probe.mjs")], cwd=OUT)
    step("contract_probe.mjs", rc == 0 and '"ok":true' in tail, tail[:180])
    res["contract_probe"] = json.load(open(os.path.join(AUD, "contract_probe.json"), encoding="utf-8"))["ok"]

    # 8. v5 probe
    rc, tail, so, se = run([NODE, os.path.join(HERE, "v5_probe.mjs")], cwd=OUT)
    step("v5_probe.mjs", rc == 0, tail[:180])
    res["v5_probe"] = True if rc == 0 else False

    # 9. m5 integration probe
    rc, tail, so, se = run([NODE, os.path.join(HERE, "integration_m5_probe.mjs")], cwd=OUT)
    step("integration_m5_probe.mjs", rc == 0 and '"ok":true' in tail, tail[:180])
    res["integration_m5"] = json.load(open(os.path.join(AUD, "integration_m5.json"), encoding="utf-8"))["ok"]

    # 10-12. unmodified old selftests on v5
    old = (
        ("R10 selftest on v5", os.path.join(REPO, ".ultramath", "smy30sq63", "m8", "out", "selftest.mjs"), "r10_selftest_on_v5.txt"),
        ("R9 selftest on v5", os.path.join(REPO, ".ultramath", "smy2mscs2", "m9", "out", "selftest.mjs"), "r9_selftest_on_v5.txt"),
        ("R8 selftest on v5", os.path.join(REPO, ".ultramath", "smy2ic203", "m13", "out", "selftest.mjs"), "r8_selftest_on_v5.txt"),
    )
    for label, path, outf in old:
        if os.path.isfile(path):
            tmp = os.path.join(OUT, ".selftest_old_tmp.mjs")
            shutil.copyfile(path, tmp)
            try:
                rc, tail, so, se = run([NODE, tmp], cwd=OUT)
            finally:
                os.remove(tmp)
            with open(os.path.join(AUD, outf), "w", encoding="utf-8") as f:
                f.write(so + se)
            step(label, rc == 0 and '"ok":true' in tail, tail)
        else:
            step(label, True, "skipped (selftest not present)")

    # deliverable hashes
    res["files"] = {}
    for rel in ("out/neon_life.js", "out/selftest.mjs", "scripts/build_neon_life_v5.py",
                "scripts/build_selftest_v5.py", "scripts/validate_glsl.py", "scripts/show_math_v5.py",
                "scripts/contract_probe.mjs", "scripts/v5_probe.mjs",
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
    print(json.dumps({"audit": res["audit"], "verdict": res["verdict"], "steps": res["steps_total"], "failed": failed}))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
