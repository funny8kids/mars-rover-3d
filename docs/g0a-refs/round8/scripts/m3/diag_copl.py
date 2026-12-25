#!/usr/bin/env python3
"""Offline diagnostics on build_pyramid.build_acc(): coplanar overlaps, boundary edges,
degenerate faces -- reported by construction tag so fixes can be targeted.
Run under Blender (needs bpy import from build_pyramid):
  blender --background --python scripts/diag_copl.py
"""
import sys, os, math, struct


def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_pyramid as bp  # noqa: E402


def tri_area(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    return 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)


def main():
    acc = bp.build_acc()
    size = 895.0
    tol_bucket = max(1e-3, size * 0.0005)
    copl_tol = max(0.0008, size * 0.0008)
    eps2 = max(1e-5, (size * 0.0005) ** 2)

    V = [tuple(f32(c) for c in p) for p in acc.v]
    # ---- boundary edges & degenerate faces by tag
    from collections import defaultdict
    edge_faces = defaultdict(list)
    deg = defaultdict(int)
    for fi, f in enumerate(acc.f):
        tag = acc.ftag[fi]
        vs = [V[i] for i in f]
        a = 0.0
        for i in range(1, len(vs) - 1):
            a += tri_area(vs[0], vs[i], vs[i + 1])
        if a <= max(1e-9, size * size * 1e-9):
            deg[tag] += 1
        n = len(f)
        for i in range(n):
            p = V[f[i]]; q = V[f[(i + 1) % n]]
            kp = (p[0], p[1], p[2]); kq = (q[0], q[1], q[2])
            key = (kp, kq) if kp <= kq else (kq, kp)
            edge_faces[key].append(fi)
    bnd = defaultdict(int)
    nm = defaultdict(int)
    for key, fl in edge_faces.items():
        if len(fl) == 1:
            bnd[acc.ftag[fl[0]]] += 1
        elif len(fl) > 2:
            nm[acc.ftag[fl[0]]] += 1
    print("DEGENERATE_BY_TAG", dict(deg))
    print("BOUNDARY_BY_TAG", dict(bnd))
    print("NONMANIFOLD_BY_TAG", dict(nm))

    # ---- coplanar overlaps (audit algorithm, simplified)
    buckets = {}
    for fi, f in enumerate(acc.f):
        vs = [V[i] for i in f]
        n = bp._face_normal(V, f)
        d = n[0] * vs[0][0] + n[1] * vs[0][1] + n[2] * vs[0][2]
        key = (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / tol_bucket))
        buckets.setdefault(key, []).append((fi, vs, n))

    def clip_area(t1, t2):
        def area2(poly):
            s = 0.0
            for i in range(len(poly)):
                x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
                s += x1 * y2 - x2 * y1
            return s * 0.5

        def ccw(poly):
            return poly if area2(poly) >= 0 else list(reversed(poly))
        a = ccw(list(t1)); b = ccw(list(t2))
        out = a
        for i in range(len(b)):
            x1, y1 = b[i]; x2, y2 = b[(i + 1) % len(b)]
            inp = out; out = []
            if not inp:
                break
            ex, ey = x2 - x1, y2 - y1

            def side(p):
                return ex * (p[1] - y1) - ey * (p[0] - x1)
            prev = inp[-1]; sp = side(prev)
            for cur in inp:
                sc = side(cur)
                if sc >= 0:
                    if sp < 0:
                        t = sp / (sp - sc)
                        out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                    out.append(cur)
                elif sp >= 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                prev = cur; sp = sc
        return abs(area2(out)) if len(out) >= 3 else 0.0

    pair_area = defaultdict(float)
    pair_cnt = defaultdict(int)
    for key, items in buckets.items():
        if len(items) < 2 or len(items) > 4000:
            continue
        n = items[0][2]
        ax = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)

        def cross(a, b):
            return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])

        def norm(a):
            l = math.sqrt(sum(c * c for c in a)) or 1.0
            return (a[0] / l, a[1] / l, a[2] / l)
        u = norm(cross(n, ax))
        v = norm(cross(n, u))
        proj = {}
        for (fi, vs, nn) in items:
            pts2 = [(p[0] * u[0] + p[1] * u[1] + p[2] * u[2], p[0] * v[0] + p[1] * v[1] + p[2] * v[2]) for p in vs]
            xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
            proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
        arr = sorted(items, key=lambda it: proj[it[0]][0])
        for ii in range(len(arr)):
            fi = arr[ii][0]; ab = proj[fi]
            for jj in range(ii + 1, len(arr)):
                fj = arr[jj][0]; bb = proj[fj]
                if bb[0] >= ab[2] - 1e-9:
                    break
                if bb[1] >= ab[3] or bb[3] <= ab[1]:
                    continue
                n1 = arr[ii][2]; n2 = arr[jj][2]
                if abs(n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]) < 0.997:
                    continue
                p0 = arr[ii][1][0]
                dev = 0.0
                for p in arr[jj][1]:
                    dd = abs(n1[0] * (p[0] - p0[0]) + n1[1] * (p[1] - p0[1]) + n1[2] * (p[2] - p0[2]))
                    if dd > dev:
                        dev = dd
                if dev > copl_tol:
                    continue
                t1s = [(ab[4][0], ab[4][i], ab[4][i + 1]) for i in range(1, len(ab[4]) - 1)]
                t2s = [(bb[4][0], bb[4][i], bb[4][i + 1]) for i in range(1, len(bb[4]) - 1)]
                area = 0.0
                for t1 in t1s:
                    ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                    ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                    for t2 in t2s:
                        if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                            continue
                        if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                            continue
                        area += clip_area(t1, t2)
                if area > eps2:
                    ta, tb = acc.ftag[fi], acc.ftag[fj]
                    tagpair = (ta, tb) if ta <= tb else (tb, ta)
                    pair_area[tagpair] += area
                    pair_cnt[tagpair] += 1
                    # record sample
                    samples.setdefault(tagpair, []).append(
                        (round(area, 3), [round(c, 2) for c in n1], [round(sum(p[k] for p in arr[ii][1]) / len(arr[ii][1]), 2) for k in range(3)],
                         round(dev, 3)))
    print("COPLANAR_PAIRS total", sum(pair_cnt.values()), "area", round(sum(pair_area.values()), 2))
    for tp in sorted(pair_cnt, key=lambda k: -pair_area[k]):
        print("  %-28s pairs=%4d area=%9.2f  e.g. %s" % (str(tp), pair_cnt[tp], pair_area[tp], sorted(samples[tp], key=lambda x: -x[0])[:4]))


samples = {}
if __name__ == "__main__":
    main()
