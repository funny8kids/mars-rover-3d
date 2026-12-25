#!/usr/bin/env python3
"""sync_snapshot.py — regenerate the R8 layout snapshot baked into out/neon_life.js from m12's
out/round8_plan.json (between the `>>> R8 SNAPSHOT` / `<<< R8 SNAPSHOT` markers). Deterministic:
no timestamps; records the source file sha256 + placement counts. Run after m12 updates its plan.

Usage: python3 scripts/sync_snapshot.py [--check]
  --check  exit 1 if the baked snapshot is out of date (does not write).
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
SRC_JS = os.path.join(BASE, "out", "neon_life.js")
PLAN = os.path.join(BASE, "..", "m12", "out", "round8_plan.json")
AUDIT = os.path.join(BASE, "audits", "snapshot_sync.json")

NODE_BY_MONUMENT = {
    "pyramid": "pyramid_assembly",
    "stadium": "stadium_assembly",
    "arch": "arch_assembly",
    "holotower": "holotower_assembly",
}


def fmt_num(v):
    s = repr(float(v))
    if s.endswith(".0"):
        s = s[:-2] + ".0"
    return s


def build_block(plan, sha):
    r8 = plan["round8"]
    keep = r8["rimwall"]["kept"]
    rw = r8["rimwall"]
    sk = r8["skyring"]
    mon = r8["monuments"]
    mbs = r8["megablocks"]
    ships = [f for f in r8["flagship"] if "mothership" in (f.get("node") or "")]
    n_drop = len(r8["rimwall"]["dropped"])
    lines = []
    lines.append("// >>> R8 SNAPSHOT (synced from m12 round8_plan.json by scripts/sync_snapshot.py)")
    lines.append("// source sha256: %s" % sha)
    lines.append("// rimwall kept %d/12 (dropped %d); skyring %d spans + %d piers at placedRadius %s;"
                 % (len(keep), n_drop, sk["segments"], len(sk["piers"]), fmt_num(sk["placedRadius"])))
    lines.append("// colossi %d; megablocks %d; motherships %d. Regenerate: python3 scripts/sync_snapshot.py"
                 % (len(mon), len(mbs), len(ships)))
    lines.append("const DEFAULT_MEGABLOCKS = [")
    row = []
    for m in mbs:
        row.append("[%r, %s, %s]" % (m["node"], fmt_num(m["azDeg"]), fmt_num(m.get("r", m.get("ringR")))))
    lines.append("  " + ", ".join(row[:5]) + ",")
    lines.append("  " + ", ".join(row[5:]) + ",")
    lines.append("];")
    lines.append("const DEFAULT_RIMWALL = [%s];"
                 % ", ".join("[%d, %s, %r]" % (k["index"], fmt_num(k["azDeg"]), k["node"]) for k in keep))
    lines.append("const DEFAULT_SKYRING_PIERS = [%s];" % ", ".join(str(int(i)) for i in sk["piers"]))
    lines.append("const DEFAULT_MONUMENTS = [")
    for m in mon:
        key = m.get("name") or m.get("key")
        lines.append("  [%r, %r, %r, %s, %s],"
                     % (key, "mega_" + key, NODE_BY_MONUMENT[key], fmt_num(m["ring"]), fmt_num(m["azDeg"])))
    lines.append("];")
    lines.append("const RIMWALL_PLACE_R = %s;   // m12 placedRadius = 440*cos15deg" % fmt_num(rw["placedRadius"]))
    lines.append("const SKYRING_PLACE_R = %s;   // m12 placedRadius = 264*cos15deg" % fmt_num(sk["placedRadius"]))
    lines.append("const DEFAULT_RIMWALL_SX = %s;   // 2*440*sin15deg / 228" % fmt_num(rw["sx"]))
    lines.append("const DEFAULT_SKYRING_SX = %s;   // 2*264*sin15deg / 136" % fmt_num(sk["sx"]))
    lines.append("// <<< R8 SNAPSHOT")
    return "\n".join(lines)


def main():
    check = "--check" in sys.argv[1:]
    data = open(PLAN, "rb").read()
    sha = hashlib.sha256(data).hexdigest()
    plan = json.loads(data.decode("utf8"))
    block = build_block(plan, sha)
    src = open(SRC_JS, encoding="utf8").read()
    m = re.search(r"// >>> R8 SNAPSHOT.*?// <<< R8 SNAPSHOT", src, re.S)
    if not m:
        raise SystemExit("snapshot markers not found in out/neon_life.js")
    cur = m.group(0)
    changed = cur != block
    if check:
        print(json.dumps({"snapshot": "up-to-date" if not changed else "STALE", "plan_sha256": sha}))
        return 1 if changed else 0
    if changed:
        src = src[:m.start()] + block + src[m.end():]
        open(SRC_JS, "w", encoding="utf8").write(src)
    r8 = plan["round8"]
    audit = {
        "plan": "../m12/out/round8_plan.json",
        "plan_sha256": sha,
        "changed": changed,
        "rimwall_kept": len(r8["rimwall"]["kept"]),
        "rimwall_dropped": len(r8["rimwall"]["dropped"]),
        "skyring_spans": r8["skyring"]["segments"],
        "skyring_piers": len(r8["skyring"]["piers"]),
        "monuments": {m.get("name") or m.get("key"): m["azDeg"] for m in r8["monuments"]},
        "megablocks": [{"node": m["node"], "azDeg": m["azDeg"], "r": m.get("r", m.get("ringR"))} for m in r8["megablocks"]],
    }
    os.makedirs(os.path.dirname(AUDIT), exist_ok=True)
    with open(AUDIT, "w", encoding="utf8") as f:
        json.dump(audit, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"snapshot": "updated" if changed else "unchanged", "plan_sha256": sha}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
