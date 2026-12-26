#!/usr/bin/env python3
"""run_shot.py — run m13 shot10.mjs with the argv recorded in audits/evals/<name>.argv.json.

Usage: python3 scripts/run_shot.py <name> <outPrefix> [--extra=...]
Logs stdout/stderr to .scratch/<outPrefix basename>.log and prints a short summary.
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, "../../.."))
SHOT10 = os.path.join(REPO, ".ultramath/smy30sq63/m13/out/shot10.mjs")
NODE = os.path.join(REPO, ".scratch/node/bin/node")

def main(argv):
    if len(argv) < 3:
        print(__doc__); return 64
    name, prefix = argv[1], argv[2]
    extra = [a for a in argv[3:] if a.startswith("--extra=")]
    av = json.load(open(os.path.join(ROOT, "audits/evals", name + ".argv.json")))
    args = [NODE, SHOT10, prefix] + [a for a in av["argv"][1:]]
    for e in extra:
        args.append(e.split("=", 1)[1])
    logf = os.path.join(ROOT, ".scratch", os.path.basename(prefix) + ".log")
    t0 = time.time()
    with open(logf, "w") as f:
        f.write(" ".join(args) + "\n")
        f.flush()
        p = subprocess.run(args, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    dt = time.time() - t0
    out = open(logf).read().splitlines()
    tail = out[-1] if out else ""
    print(json.dumps({"name": name, "prefix": prefix, "exit": p.returncode, "sec": round(dt, 1),
                      "tail": tail[:600]}))
    return p.returncode

if __name__ == "__main__":
    sys.exit(main(sys.argv))
