#!/usr/bin/env python3
"""run_audit.py — one-shot deterministic audit for m9 neon_life v3.

Runs:
  1. baseline integrity (src/fx/neon_life.js == R8 snapshot sha256)
  2. build twice -> identical sha256
  3. node --check out/neon_life.js + out/selftest.mjs
  4. node out/selftest.mjs (plain) and node --expose-gc out/selftest.mjs (heap probe)
  5. scripts/validate_glsl.py (8 shaders, ESSL 1.00)
  6. scripts/show_math.py (gain table parsed from shipped shaders)
  7. scripts/show_wave_probe.mjs (beacon wave over the real 54 beacon seats)
Writes audits/run_audit.json (+ audits/selftest.txt, audits/selftest_expose_gc.txt via shell).
Exit 0 iff every step passes.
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
R8_SHA = "5fae15b25fa910f84f7de8f1275c23602ad3efb6370775f802e7c5015c157836"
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
    p = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=600)
    tail = ((p.stdout or "").strip().splitlines() or [""])[-1]
    return p.returncode, tail, p.stdout or "", p.stderr or ""


def main():
    os.makedirs(AUD, exist_ok=True)
    res = {"audit": "m9_neon_life_v3", "node": NODE, "steps": []}

    def step(name, ok, detail):
        res["steps"].append({"name": name, "ok": bool(ok), "detail": detail})
        print(("PASS " if ok else "FAIL ") + name.ljust(28) + " " + str(detail)[:200])

    # 1. baseline integrity
    base = os.path.join(REPO, "src", "fx", "neon_life.js")
    bsha = sha(base)
    step("baseline src sha256", bsha == R8_SHA, bsha)

    # 2. build twice -> identical output
    rc1, t1, _, _ = run([sys.executable, os.path.join(HERE, "build_neon_life_v3.py")])
    o1 = sha(os.path.join(OUT, "neon_life.js"))
    rc2, t2, _, _ = run([sys.executable, os.path.join(HERE, "build_neon_life_v3.py")])
    o2 = sha(os.path.join(OUT, "neon_life.js"))
    step("build deterministic x2", rc1 == 0 and rc2 == 0 and o1 == o2, "%s == %s" % (o1[:16], o2[:16]))
    res["neon_life_sha256"] = o2

    # 3. node --check
    for f in ("neon_life.js", "selftest.mjs"):
        rc, tail, so, se = run([NODE, "--check", os.path.join(OUT, f)])
        step("node --check " + f, rc == 0, (se or so).strip()[-160:] or "ok")

    # 4. selftest plain + --expose-gc
    rc, tail, so, se = run([NODE, os.path.join(OUT, "selftest.mjs")], cwd=OUT)
    with open(os.path.join(AUD, "selftest.txt"), "w", encoding="utf-8") as f:
        f.write(so + se)
    step("selftest.mjs", rc == 0, tail)
    res["selftest_tail"] = tail
    rc, tail, so, se = run([NODE, "--expose-gc", os.path.join(OUT, "selftest.mjs")], cwd=OUT)
    with open(os.path.join(AUD, "selftest_expose_gc.txt"), "w", encoding="utf-8") as f:
        f.write(so + se)
    step("selftest.mjs --expose-gc", rc == 0, tail)
    res["selftest_expose_gc_tail"] = tail

    # 5. glslangValidator ESSL 1.00
    rc, tail, so, se = run([sys.executable, os.path.join(HERE, "validate_glsl.py")])
    step("glslangValidator (8 shaders)", rc == 0, tail)
    res["glsl_validate"] = json.load(open(os.path.join(AUD, "glsl_validate.json"), encoding="utf-8"))["verdict"]

    # 6. show gain table
    rc, tail, so, se = run([sys.executable, os.path.join(HERE, "show_math.py")])
    step("show_math.py", rc == 0, "verdict " + (json.load(open(os.path.join(AUD, "show_gains.json"), encoding="utf-8"))["verdict"] if rc == 0 else "FAIL"))

    # 7. beacon wave probe
    rc, tail, so, se = run([NODE, os.path.join(HERE, "show_wave_probe.mjs")], cwd=OUT)
    step("show_wave_probe.mjs", rc == 0, tail)

    # 8. unmodified Round-8 selftest (neon_life_v2, m13) run against the v3 deliverable
    r8st = os.path.join(REPO, ".ultramath", "smy2ic203", "m13", "out", "selftest.mjs")
    if os.path.isfile(r8st):
        tmpd = os.path.join(AUD, ".r8_selftest")
        os.makedirs(tmpd, exist_ok=True)
        shutil.copyfile(r8st, os.path.join(tmpd, "selftest_r8.mjs"))
        shutil.copyfile(os.path.join(OUT, "neon_life.js"), os.path.join(tmpd, "neon_life.js"))
        rc, tail, so, se = run([NODE, "selftest_r8.mjs"], cwd=tmpd)
        with open(os.path.join(AUD, "r8_selftest_on_v3.txt"), "w", encoding="utf-8") as f:
            f.write(so + se)
        shutil.rmtree(tmpd, ignore_errors=True)
        step("R8 selftest on v3", rc == 0 and '"ok":true' in tail, tail)
    else:
        step("R8 selftest on v3", True, "skipped (R8 m13 selftest.mjs not present)")

    # deliverable hashes
    res["files"] = {}
    for rel in ("out/neon_life.js", "out/selftest.mjs", "scripts/build_neon_life_v3.py",
                "scripts/validate_glsl.py", "scripts/show_math.py", "scripts/show_wave_probe.mjs",
                "scripts/run_audit.py"):
        p = os.path.join(MEMBER, rel)
        if os.path.isfile(p):
            res["files"][rel] = {"sha256": sha(p), "bytes": os.path.getsize(p)}
    res["verdict"] = "PASS" if all(s["ok"] for s in res["steps"]) else "FAIL"
    with open(os.path.join(AUD, "run_audit.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"audit": res["audit"], "verdict": res["verdict"], "steps": len(res["steps"])}))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
