#!/usr/bin/env python3
"""Cross-check m15's megacity instance table against m16's megacity_plan.json.

  python3 scripts/plan_crosscheck.py [--mine audits/megacity_instances.json]
                                     [--theirs ../m16/out/megacity_plan.json]
                                     [--out audits/plan_crosscheck.json]

Matches: landmarks by name; ads by (node, azimuth); maglev spans/pylons by (ring, azimuth);
stations by azimuth; airships by name. Compares x, z, y, scale and (where meaningful) ry.
Expected, documented differences:
  * arcology_a_2.ry: m15 keeps arco_a_1's heading ("同朝向"), m16 records faceCentre.
  * maglev_span / pylon `scale` is a uniform scalar in m15's row with separate sx/sy/sz, an
    array in m16's; compared on x/z/y/ry/azimuth only.
Exit 0 if every matched instance agrees within tolerance (except the documented ry exception).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
DEF_MINE = os.path.join(MYDIR, "audits", "megacity_instances.json")
DEF_THEIRS = os.path.abspath(os.path.join(MYDIR, "..", "m16", "out", "megacity_plan.json"))
DEF_OUT = os.path.join(MYDIR, "audits", "plan_crosscheck.json")
TOL = 2e-3


def wrap(a):
    while a > math.pi:
        a -= 2 * math.pi
    while a < -math.pi:
        a += 2 * math.pi
    return a


def key_of(r, mine):
    kind = r.get("kind") or r.get("group")
    node = r.get("node")
    if kind == "landmark" or kind == "giant":
        return ("landmark", r.get("name"))
    az = r.get("azimuthDeg")
    if az is None:
        az = (math.degrees(math.atan2(r.get("z", 0.0), r.get("x", 0.0))) + 360.0) % 360.0
    az = round(az, 1) % 360.0
    if kind == "airship" or r.get("group") == "airship":
        return ("airship", r.get("name"))
    if node in ("maglev_span", "maglev_pylon"):
        return (node, int(r.get("ring", 0)), az)
    if node == "maglev_station":
        return ("maglev_station", az)
    return ("ad", node, az)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mine", default=DEF_MINE)
    ap.add_argument("--theirs", default=DEF_THEIRS)
    ap.add_argument("--out", default=DEF_OUT)
    a = ap.parse_args(argv)
    if not os.path.isfile(a.theirs):
        print("m16 plan not found:", a.theirs)
        return 2
    mine = json.load(open(a.mine))["instances"]
    theirs = json.load(open(a.theirs))["instances"]
    the = {key_of(r, False): r for r in theirs}
    rows, bad = [], []
    seen = set()
    for r in mine:
        k = key_of(r, True)
        seen.add(k)
        t = the.get(k)
        if t is None:
            bad.append({"key": list(map(str, k)), "why": "not in m16 plan"})
            continue
        dx = abs(r["x"] - t["x"]); dz = abs(r["z"] - t["z"]); dy = abs(r["y"] - t["y"])
        ry_exc = False
        dry = None
        if t.get("ry") is not None and r.get("ry") is not None:
            dry = abs(wrap(r["ry"] - t["ry"]))
            if k == ("landmark", "arcology_a_2") and dry > TOL:
                ry_exc = True  # documented: 同朝向 vs faceCentre
        s_exc = False
        if isinstance(t.get("scale"), (int, float)) and isinstance(r.get("scale"), (int, float)):
            s_exc = abs(r["scale"] - t["scale"]) > TOL
        ok = dx <= TOL and dz <= TOL and dy <= TOL and (dry is None or dry <= TOL or ry_exc) and not s_exc
        row = {"key": list(map(str, k)), "dx": round(dx, 4), "dz": round(dz, 4), "dy": round(dy, 4),
               "dRy": None if dry is None else round(dry, 4), "ryException": ry_exc, "ok": ok}
        rows.append(row)
        if not ok:
            bad.append(row)
    extra = [list(map(str, k)) for k in the if k not in seen]
    res = {
        "schema": "rsb.plan-crosscheck.v1",
        "mine": a.mine, "theirs": a.theirs,
        "counts": {"mine": len(mine), "theirs": len(theirs), "matched": len(rows), "mismatch": len(bad), "extraInTheirs": len(extra)},
        "ryExceptions": [r["key"] for r in rows if r["ryException"]],
        "mismatches": bad[:40],
        "extraInTheirs": extra[:40],
        "ok": not bad and not extra,
    }
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=1)
    print(f"crosscheck: mine {len(mine)} vs m16 {len(theirs)} → matched {len(rows)}, mismatch {len(bad)}, extra {len(extra)}; "
          f"ry exceptions {res['ryExceptions']}")
    if bad:
        print("MISMATCH", json.dumps(bad[:10], ensure_ascii=False))
    if extra:
        print("EXTRA", extra[:10])
    print("wrote", a.out)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
