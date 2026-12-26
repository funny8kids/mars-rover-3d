#!/usr/bin/env python3
"""sync_burst_schedule.py — re-sync BURST_SCHED in scripts/build_neon_life_v5.py with the
current R11 fireworks timetable exported by m4 (FIREWORKS_PROGRAMS: bursts[{t,s}]) or, when m4
is absent, m5 (night_show.js NIGHT_SHOW_FIREWORKS: bursts[], power[]).
Idempotent; prints the source sha + per-program shell counts. Run before build_neon_life_v5.py.
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
BUILD = os.path.join(HERE, "build_neon_life_v5.py")
M4 = os.path.join(REPO, ".ultramath", "smy3piz6g", "m4", "out", "fireworks.js")
M5 = os.path.join(REPO, ".ultramath", "smy3piz6g", "m5", "out", "night_show.js")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    tables = None
    src = None
    if os.path.isfile(M4):
        txt = open(M4, encoding="utf-8").read()
        blocks = re.findall(r"bursts: freezeBursts\(\[(.*?)\]\)", txt, re.S)
        if len(blocks) >= 3:
            tables = []
            for b in blocks[:3]:
                t = [float(x) for x in re.findall(r"\bt:\s*([0-9.]+)", b)]
                s = [float(x) for x in re.findall(r"\bs:\s*([0-9.]+)", b)]
                if len(t) != len(s) or not t:
                    raise SystemExit("FAIL m4 program parse mismatch")
                tables.append((t, s))
            src = M4
    if tables is None and os.path.isfile(M5):
        txt = open(M5, encoding="utf-8").read()
        fb = re.findall(r"bursts: Object\.freeze\(\[([^\]]*)\]\)", txt)
        fp = re.findall(r"power: Object\.freeze\(\[([^\]]*)\]\)", txt)
        tables = []
        for i in range(3):
            t = [float(x) for x in fb[i].replace("\n", " ").split(",") if x.strip()]
            s = [float(x) for x in fp[i].replace("\n", " ").split(",") if x.strip()]
            tables.append((t, s))
        src = M5
    if tables is None:
        raise SystemExit("FAIL no m4/m5 timetable source found")

    def fmt(vals):
        return ", ".join(("%.2f" % v if (round(v * 100) == v * 100) else repr(v)) for v in vals)

    lines = ["const BURST_SCHED = ["]
    for i, (t, s) in enumerate(tables):
        lines.append("  { times: [%s]," % fmt(t))
        lines.append("    power: [%s] }," % fmt(s))
    lines.append("];")
    block = "\n".join(lines)

    b = open(BUILD, encoding="utf-8").read()
    m = re.search(r"const BURST_SCHED = \[.*?\n\];", b, re.S)
    if not m:
        raise SystemExit("FAIL BURST_SCHED block not found in build script")
    b = b[:m.start()] + block + b[m.end():]
    open(BUILD, "w", encoding="utf-8", newline="").write(b)
    print("synced BURST_SCHED from %s sha %s -> counts %s" % (
        os.path.relpath(src, REPO), sha(src)[:16], [len(t) for t, _ in tables]))


if __name__ == "__main__":
    main()
