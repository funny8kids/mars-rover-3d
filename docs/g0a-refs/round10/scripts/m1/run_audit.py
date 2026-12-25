#!/usr/bin/env python3
"""m1 (R10) one-shot deterministic audit: rebuild -> node --check -> selftest -> numeric ->
real-sky integration -> fog/storm model -> repo check-js (staged + full src) -> check-imports
(staged full src) -> diff -> hashes.

Usage: PYTHONHASHSEED=0 python3 scripts/run_audit.py   (exit 0 iff every step passes)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = MEMBER
while not os.path.exists(os.path.join(REPO, "src", "utils", "noise.js")) and os.path.dirname(REPO) != REPO:
    REPO = os.path.dirname(REPO)
NODE = os.path.join(REPO, ".scratch", "node", "bin", "node")
AUD = os.path.join(MEMBER, "audits")
os.makedirs(AUD, exist_ok=True)
STEPS = []


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def step(name, cmd, cwd=None, out_json=None, env=None):
    e = dict(os.environ)
    e["PYTHONHASHSEED"] = "0"
    if env:
        e.update(env)
    p = subprocess.run(cmd, cwd=cwd or MEMBER, env=e, capture_output=True, text=True)
    ok = p.returncode == 0
    rec = {"name": name, "ok": ok, "rc": p.returncode, "cmd": " ".join(cmd)}
    if out_json:
        with open(os.path.join(AUD, out_json), "w", encoding="utf-8") as f:
            f.write(p.stdout)
        try:
            j = json.loads(p.stdout)
            rec["jsonOk"] = bool(j.get("ok", True))
            ok = ok and rec["jsonOk"]
            rec["ok"] = ok
        except Exception:
            pass
    if not ok:
        rec["stderr"] = p.stderr[-2000:]
        rec["stdoutTail"] = p.stdout[-1500:]
    STEPS.append(rec)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " :: " + p.stderr[-300:]))
    return ok, p


all_ok = True
ok, _ = step("build_v4", [sys.executable, os.path.join(HERE, "build_v4.py")])
all_ok &= ok
sha1 = sha(os.path.join(MEMBER, "out", "environment.js"))
ok, _ = step("build_v4_repeat", [sys.executable, os.path.join(HERE, "build_v4.py")])
all_ok &= ok
sha2 = sha(os.path.join(MEMBER, "out", "environment.js"))
all_ok &= (sha1 == sha2)

ok, _ = step("node_check_environment", [NODE, "--check", os.path.join(MEMBER, "out", "environment.js")])
all_ok &= ok
ok, _ = step("node_check_selftest", [NODE, "--check", os.path.join(MEMBER, "out", "selftest.mjs")])
all_ok &= ok
ok, _ = step("selftest", [NODE, os.path.join(MEMBER, "out", "selftest.mjs")], out_json="selftest.json")
all_ok &= ok
ok, _ = step("numeric_audit", [NODE, os.path.join(HERE, "numeric_audit.mjs")], out_json="numeric_audit_console.txt")
all_ok &= ok
ok, _ = step("integration_real_deps", [NODE, os.path.join(HERE, "integration_real_deps.mjs")], out_json="integration_console.txt")
all_ok &= ok
ok, _ = step("fog_storm_model", [sys.executable, os.path.join(HERE, "fog_storm_model.py")], out_json="fog_storm_console.txt")
all_ok &= ok
ok, _ = step("cross_m6_sky", [NODE, os.path.join(HERE, "cross_m6_sky.mjs")], out_json="cross_m6_sky_console.txt")
all_ok &= ok

# staged check-js (out/environment.js + utils/noise.js + package.json)
stage = os.path.join(HERE, ".stage")
if os.path.isdir(stage):
    shutil.rmtree(stage)
os.makedirs(os.path.join(stage, "src", "world"))
os.makedirs(os.path.join(stage, "src", "utils"))
shutil.copyfile(os.path.join(MEMBER, "out", "environment.js"), os.path.join(stage, "src", "world", "environment.js"))
shutil.copyfile(os.path.join(REPO, "src", "utils", "noise.js"), os.path.join(stage, "src", "utils", "noise.js"))
shutil.copyfile(os.path.join(REPO, "package.json"), os.path.join(stage, "package.json"))
ok, _ = step("check_js_staged", [NODE, os.path.join(REPO, "tools", "qa", "check-js.mjs"), "--root", stage,
                                 "--roots", "src", "--json", "--out", os.path.join(AUD, "check_js_environment.json")])
all_ok &= ok

# full src tree with out/environment.js swapped in: check-js + check-imports
stage_full = os.path.join(HERE, ".stage_full")
if os.path.isdir(stage_full):
    shutil.rmtree(stage_full)
shutil.copytree(os.path.join(REPO, "src"), os.path.join(stage_full, "src"))
shutil.copyfile(os.path.join(REPO, "package.json"), os.path.join(stage_full, "package.json"))
shutil.copyfile(os.path.join(MEMBER, "out", "environment.js"), os.path.join(stage_full, "src", "world", "environment.js"))
ok, _ = step("check_js_full_src", [NODE, os.path.join(REPO, "tools", "qa", "check-js.mjs"), "--root", stage_full,
                                   "--roots", "src", "--json", "--out", os.path.join(AUD, "check_js_full_src.json")])
all_ok &= ok
os.makedirs(os.path.join(stage_full, "tools", "qa"), exist_ok=True)
shutil.copyfile(os.path.join(REPO, "tools", "qa", "check-imports.mjs"), os.path.join(stage_full, "tools", "qa", "check-imports.mjs"))
ok, p = step("check_imports_full_src", [NODE, os.path.join(stage_full, "tools", "qa", "check-imports.mjs"), "--json"])
all_ok &= ok
with open(os.path.join(AUD, "check_imports_full_src.json"), "w", encoding="utf-8") as f:
    f.write(p.stdout)

# unified diff vs the frozen R9 baseline
p = subprocess.run(["diff", "-u", os.path.join(HERE, "baseline_r9_environment.js"), os.path.join(MEMBER, "out", "environment.js")],
                   capture_output=True, text=True)
with open(os.path.join(AUD, "environment.diff"), "w", encoding="utf-8") as f:
    f.write(p.stdout)
diff_lines = len(p.stdout.splitlines())

summary = {
    "tool": "m1 run_audit.py", "ok": bool(all_ok), "steps": STEPS,
    "hashes": {
        "baseline_r9_environment.js": sha(os.path.join(HERE, "baseline_r9_environment.js")),
        "out/environment.js": sha1, "out/environment.js_rebuild": sha2,
        "out/selftest.mjs": sha(os.path.join(MEMBER, "out", "selftest.mjs")),
        "build_v4.py": sha(os.path.join(HERE, "build_v4.py")),
        "numeric_audit.mjs": sha(os.path.join(HERE, "numeric_audit.mjs")),
        "integration_real_deps.mjs": sha(os.path.join(HERE, "integration_real_deps.mjs")),
        "fog_storm_model.py": sha(os.path.join(HERE, "fog_storm_model.py")),
        "cross_m6_sky.mjs": sha(os.path.join(HERE, "cross_m6_sky.mjs")),
    },
    "diffLines": diff_lines,
    "deterministicRebuild": sha1 == sha2,
}
with open(os.path.join(AUD, "run_audit_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=1)
print(json.dumps({"ok": summary["ok"], "steps": len(STEPS), "failed": [s["name"] for s in STEPS if not s["ok"]],
                  "environmentSha256": sha1, "diffLines": diff_lines}))
sys.exit(0 if all_ok else 1)
