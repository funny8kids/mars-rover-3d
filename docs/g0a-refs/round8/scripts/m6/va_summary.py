#!/usr/bin/env python3
"""Summarize va_dump output: coplanar pairs grouped, loose gaps, floating components."""
import json, collections, sys, os

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audits")
c = json.load(open(os.path.join(D, "coplanar_all.json")))
print("COP total", len(c), "area %.1f" % sum(x["area"] for x in c))


def key(x):
    n = x["normal"]; p = x["point"]
    d = sum(n[i] * p[i] for i in range(3))
    return (tuple(n), round(d, 1))


g = collections.defaultdict(lambda: [0, 0.0, collections.Counter(), None])
for x in c:
    k = key(x)
    g[k][0] += 1; g[k][1] += x["area"]
    g[k][2][(x["m1"], x["m2"])] += 1
    if g[k][3] is None:
        g[k][3] = (x["bb1"], x["bb2"])
for k, v in sorted(g.items(), key=lambda kv: -kv[1][1])[:30]:
    print(" ", k, "n=%d area=%.1f" % (v[0], v[1]), dict(v[2]), v[3])
l = json.load(open(os.path.join(D, "loose_all.json")))
print("LOOSE", len(l))
# loose gaps sorted by gap descending, print top few
l2 = sorted(l, key=lambda x: -x["gap"])
for x in l2[:8]:
    print("  loose gap=%.3f tris=%d grounded=%s bbox=%s" % (x["gap"], x["tris"], x["grounded"], x["bbox"]))
fl = json.load(open(os.path.join(D, "floating_all.json")))
print("FLOAT", len(fl))
for x in fl[:10]:
    print("  float", x)
a = json.load(open(os.path.join(D, "audit_mega_holotower.json")))
t = a["totals"]
print("TOTALS tris=%d bnd=%d nm=%d deg=%d inv=%d" % (t["tris"], t["boundary_edges"], t["nonmanifold_edges"],
                                                     t["degenerate_faces"], t["inverted_closed_shells"]))
