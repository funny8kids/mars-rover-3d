# build_mega_skyline.py — WP m4 `mega_skyline.glb`: horizon skyline ring (28 towers + 3 landmarks).
#
# Run from this directory with:
#   PYTHONHASHSEED=0 <repo>/.scratch/blender/squashfs-root/AppRun --background --python scripts/build_mega_skyline.py
# Outputs out/mega_skyline.glb and out/skyline_manifest.json. Deterministic (fixed seed).
import os
import sys
import json
import math
import random
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import skyline_lib as L  # noqa: E402

OUT = os.path.abspath(os.path.join(HERE, "..", "out"))
WIN = os.path.join(OUT, "tex", "mega_windows_1024.png")
SEED = 20770401


def lerp(a, b, t):
    return a + (b - a) * t


def rlerp(z, z0, r0, z1, r1):
    if abs(z1 - z0) < 1e-9:
        return r0
    return r0 + (r1 - r0) * (z - z0) / (z1 - z0)


def beacon(mb, x, y, z, r=2.0, mat="neon_red", h=None, uv=None):
    L.octa(mb, x, y, z, r, h if h else r * 1.7, mat, uoff=(uv or {}).get("uoff", 0.0), voff=(uv or {}).get("voff", 0.0))


def rot_pt(x, y, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (x * c - y * s, x * s + y * c)


# ══════════════════════════════════════════════════════════════════════════════
# CLASS A — 退台巨楼 setback megatower
# ══════════════════════════════════════════════════════════════════════════════
def class_A(mb, H, W, rng, uv, pal, tilt=0.0):
    n = 8
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    z1, z2, z3, z4 = 0.30 * H, 0.54 * H, 0.75 * H, 0.895 * H
    add(W * 0.72, -45.0, None)
    add(W * 0.68, 0.0, "mega_dark")
    add(W * 0.68, 9.0, "mega_dark")
    add(W * 0.655, 11.5, "mega_steel")
    add(W * 0.655, 15.0, pal[2])
    add(W * 0.565, z1, "mega_windows")
    add(W * 0.615, z1 + 1.5, pal[0])
    add(W * 0.615, z1 + 4.9, pal[0])
    add(W * 0.470, z2, "mega_windows")
    add(W * 0.517, z2 + 1.4, pal[1])
    add(W * 0.517, z2 + 4.7, pal[1])
    add(W * 0.365, z3, "mega_windows")
    add(W * 0.405, z3 + 1.3, pal[2])
    add(W * 0.405, z3 + 4.1, pal[2])
    add(W * 0.262, z4, "mega_glass")
    add(W * 0.298, z4 + 1.3, pal[0])
    add(W * 0.298, z4 + 3.6, pal[0])
    add(W * 0.162, H * 0.952, "mega_dark")
    add(W * 0.062, H * 0.986, "mega_steel")
    add(0.0, H, "mega_steel")
    L.lathe(mb, 0, 0, 0, P, n, M, rot=tilt, **uv)

    # 4 corner buttress fins along tier 1
    for a in (0.0, math.pi / 2, math.pi, 1.5 * math.pi):
        x0, y0 = rot_pt(W * 0.645, 0, a + tilt)
        x1, y1 = rot_pt(W * 0.555, 0, a + tilt)
        L.prism(mb, (x0, y0, 11.0), (x1, y1, z1 - 1.0), 2.6, 1.5, 4, "mega_steel",
                phase=0.785, **uv)

    # 2 side wings on opposite flat faces (radial boxes) with neon edge strips
    for k in range(2):
        a = 0.3927 + k * math.pi + tilt   # 22.5 deg + 180
        rc = W * 0.575
        cx, cy = rot_pt(rc, 0, a)
        L.box(mb, cx, cy, 0.175 * H, W * 0.36, W * 0.44, 0.20 * H, "mega_windows",
              mat_top="mega_dark", mat_bot="mega_dark", rotz=a, uoff=uv["uoff"] + 0.21 * k, voff=uv["voff"])
        ox, oy = rot_pt(W * 0.753, 0, a)
        L.prism(mb, (ox, oy, 0.085 * H), (ox, oy, 0.265 * H), 1.1, 1.1, 4, pal[1], phase=0.785, **uv)

    # vertical neon ribs on tier 2 (4 flat faces; octagon face-centre inradius = cos(pi/8)*r)
    IR8 = math.cos(math.pi / 8.0)
    for k in range(4):
        a = 0.3927 + k * math.pi / 2 + tilt
        za, zb = z1 + 6.5, z2 - 2.5
        ra = IR8 * rlerp(za, z1 + 4.9, W * 0.615, z2, W * 0.470) - 0.2
        rb = IR8 * rlerp(zb, z1 + 4.9, W * 0.615, z2, W * 0.470) - 0.2
        xa, ya = rot_pt(ra, 0, a)
        xb, yb = rot_pt(rb, 0, a)
        L.prism(mb, (xa, ya, za), (xb, yb, zb), 1.7, 1.7, 6, pal[2] if k % 2 else pal[0], phase=0.1, **uv)

    # roof plant boxes on the crown ledge
    for k in range(2):
        a = 0.3927 + k * math.pi + tilt
        cx, cy = rot_pt(W * 0.25, 0, a)
        L.box(mb, cx, cy, z4 + 6.6, 0.15 * W, 0.11 * W, 8.0, "mega_dark", rotz=a + 0.3, **uv)

    # two shoulder antenna masts + red tips
    for k in range(2):
        a = 0.3927 + k * math.pi + tilt
        cx, cy = rot_pt(W * 0.34, 0, a)
        L.prism(mb, (cx, cy, z3 + 2.0), (cx, cy, z3 + 0.085 * H), 1.25, 0.6, 4, "mega_steel", phase=0.785, **uv)
        beacon(mb, cx, cy, z3 + 0.085 * H + 0.5, 1.5, "neon_red", uv=uv)

    # amber corner beacons on the glass tier + red apex beacon
    for k in range(4):
        a = k * math.pi / 2 + tilt
        cx, cy = rot_pt(W * 0.305, 0, a)
        beacon(mb, cx, cy, z4 + 3.4, 1.5, "neon_amber", uv=uv)
    beacon(mb, 0, 0, H + 0.3, 2.6, "neon_red", h=4.2, uv=uv)

    # podium entrance canopy
    a = 0.3927 + tilt
    cx, cy = rot_pt(W * 0.70, 0, a)
    L.box(mb, cx, cy, 6.5, 0.13 * W, 0.26 * W, 8.0, pal[2], mat_top="mega_dark", mat_bot="mega_dark",
          rotz=a, uoff=uv["uoff"], voff=uv["voff"])
    return H + 4.7


# ══════════════════════════════════════════════════════════════════════════════
# CLASS B — 双/三柱纺锤 twin / triple-column spindle
# ══════════════════════════════════════════════════════════════════════════════
def spindle_col(mb, cx, cy, H, rc, n, uv, pal, c0, c1):
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    add(rc * 1.14, -45.0, None)
    add(rc * 1.06, 0.0, "mega_dark")
    add(rc * 0.98, 12.0, "mega_dark")
    add(rc * 0.86, 0.16 * H, "mega_windows")
    add(rc * 1.00, 0.28 * H, "mega_windows")
    add(rc * 1.13, 0.40 * H, "mega_windows")
    add(rc * 1.22, 0.405 * H + 1.2, c0)
    add(rc * 1.20, 0.405 * H + 4.2, c0)
    add(rc * 1.06, 0.48 * H, "mega_windows")
    add(rc * 0.83, 0.66 * H, "mega_windows")
    add(rc * 0.90, 0.665 * H + 1.2, c1)
    add(rc * 0.89, 0.665 * H + 3.9, c1)
    add(rc * 0.70, 0.74 * H, "mega_windows")
    add(rc * 0.46, 0.84 * H, "mega_windows")
    add(rc * 0.62, 0.845 * H + 0.6, "mega_dark")
    add(rc * 0.60, 0.845 * H + 4.0, c0)
    add(rc * 0.34, 0.905 * H, "mega_dark")
    add(rc * 0.13, 0.965 * H, "mega_steel")
    add(0.0, H, "mega_steel")
    L.lathe(mb, cx, cy, 0, P, n, M, **uv)
    return [(cx, cy, 0.0)]


def class_B(mb, H, rc, cols, rng, uv, pal, rot):
    # columns are laid along local X, centred on the tower origin
    n = 8
    if cols == 2:
        S = rc * 3.1
        cxs = [-S * 0.5, S * 0.5]
    else:
        S = rc * 3.35
        cxs = [-S * 0.5, S * 0.5, 0.0]
        cys = [0.0, 0.0, S * 0.866]
    topos = []
    for i, cx in enumerate(cxs):
        cy = 0.0 if (cols == 2 or i < 2) else cys[2]
        hi = H * (1.0 if i == 0 else (0.94 if cols == 2 else (0.90 if i == 1 else 0.84)))
        spindle_col(mb, cx, cy, hi, rc * (1.0 if i < 2 else 0.92), n, uv, pal, pal[i % 2], pal[(i + 1) % 3])
        topos.append((cx, cy, hi))

    # sky links: boxes buried into both columns
    zs = [0.22 * H, 0.47 * H, 0.69 * H]
    for k, z in enumerate(zs):
        if cols == 2:
            L.box(mb, 0, 0, z, S + rc * 1.1, rc * 1.15, 0.037 * H, "mega_windows",
                  mat_top="mega_dark", mat_bot="mega_dark", uoff=uv["uoff"] + 0.17 * k, voff=uv["voff"])
        else:
            # three spokes from the centroid out to each column (staggered z/thickness:
            # no coplanar tops where the three boxes cross at the hub)
            for j, (cx, cy, hi) in enumerate(topos):
                ang = math.atan2(cy, cx)
                hh = 0.034 * H + 0.8 * j
                wd = rc * (1.0 + 0.45 * j)
                L.box(mb, cx * 0.55, cy * 0.55, z + 2.2 * (j - 1), S * 0.62, wd, hh, "mega_windows",
                      mat_top="mega_dark", mat_bot="mega_dark", rotz=ang, uoff=uv["uoff"] + 0.13 * k + 0.07 * j,
                      voff=uv["voff"])

    # halo ring binding the columns at ~0.80 H (only the twin variant)
    if cols == 2:
        zr = 0.80 * H
        rin = S * 0.5 + rc * 0.18
        rout = rin + 8.0
        L.ring_solid(mb, 0, 0, zr, rin, rout, 5.5, 16, pal[0], mat_in="mega_dark",
                     mat_top="mega_steel", mat_bot="mega_dark", sx=1.0, sy=0.82, **uv)
        for sg in (-1.0, 1.0):
            beacon(mb, 0.0, sg * (rout * 0.82 - 2.0), zr + 5.5 + 1.2, 2.0, "neon_amber", uv=uv)
    else:
        # crown disc over the three columns
        L.lathe(mb, 0, S * 0.289, 0, [(S * 0.56, 0.79 * H), (S * 0.62, 0.79 * H + 1.5), (S * 0.62, 0.79 * H + 5.0),
                                       (S * 0.50, 0.79 * H + 7.5)], 12,
                ["mega_steel", pal[1], "mega_dark"], cap_top=True, top_mat="mega_dark", bot_mat="mega_dark", **uv)

    # vertical neon guide rail on the outer flank of each column
    for i, (cx, cy, hi) in enumerate(topos):
        ang = math.atan2(cy, cx)
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (cx + ca * rc * 0.97, cy + sa * rc * 0.97, 14.0)
        p1 = (cx + ca * rc * 0.86, cy + sa * rc * 0.86, 0.63 * H)
        L.prism(mb, p0, p1, 1.4, 1.15, 6, pal[2 if i == 2 else i], phase=0.1, **uv)

    # masts on the two main columns
    for i in range(min(2, len(topos))):
        cx, cy, hi = topos[i]
        zt = hi + 0.040 * H
        L.prism(mb, (cx, cy, hi - 2.0), (cx, cy, zt), 1.5, 0.55, 4, "mega_steel", phase=0.785, **uv)
        beacon(mb, cx, cy, zt + 0.3, 2.2, "neon_red", h=4.0, uv=uv)
    # amber pod beacons on the bulb flank of each column (at that column's own height scale)
    for i, (cx, cy, hi) in enumerate(topos):
        ang = math.atan2(cy, cx)
        ca, sa = math.cos(ang), math.sin(ang)
        beacon(mb, cx + ca * rc * 0.87, cy + sa * rc * 0.87, 0.665 * hi + 2.6, 1.5, "neon_amber", uv=uv)
    # red tip on the third column (3-column variant)
    if cols == 3:
        cx, cy, hi = topos[2]
        L.prism(mb, (cx, cy, hi - 2.0), (cx, cy, hi + 0.035 * H), 1.3, 0.5, 4, "mega_steel", phase=0.785, **uv)
        beacon(mb, cx, cy, hi + 0.035 * H + 0.5, 1.9, "neon_red", h=3.6, uv=uv)
    return H + 0.040 * H + 4.3


# ══════════════════════════════════════════════════════════════════════════════
# CLASS C — 冠板板楼 crown-slab slab tower (broad face = local Y, wide = local X)
# ══════════════════════════════════════════════════════════════════════════════
def class_C(mb, H, w, rng, uv, pal, tilt=0.0):
    n = 12
    Lh = w * rng.uniform(2.15, 2.55)   # slab length
    sx, sy = Lh * 0.5, w * 0.5
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    z1, z2 = 0.42 * H, 0.74 * H
    add(1.09, -45.0, None)
    add(1.04, 0.0, "mega_dark")
    add(1.02, 10.0, "mega_dark")
    add(0.985, 12.5, "mega_steel")
    add(0.985, 15.5, pal[2])
    add(0.93, z1, "mega_windows")
    add(0.985, z1 + 1.3, pal[0])
    add(0.985, z1 + 4.2, pal[0])
    add(0.80, z2, "mega_windows")
    add(0.86, z2 + 1.2, pal[1])
    add(0.86, z2 + 3.8, pal[1])
    add(0.615, 0.858 * H, "mega_windows")

    def core_mat(k, j):
        m = M[k]
        if m == "mega_windows":
            if j in (2, 3):
                return pal[0]
            if j in (8, 9):
                return pal[1]
        return m

    # n=12 ellipse; vertices 3 (90 deg) and 9 (270 deg) carry a fused neon centre rib
    L.lathe(mb, 0, 0, 0, P, n, None, mat_fn=core_mat, rib_cols=(3, 9), rib_rel=0.05,
            sx=sx, sy=sy, rot=tilt, top_mat="mega_dark", bot_mat="mega_dark", **uv)

    # crown slab: wider + deeper than the neck (the "crown plate" silhouette)
    hc = 0.085 * H + 9.0
    zb = 0.852 * H
    csx, csy = sx * 1.30, sy * 1.62
    CP = [(0.90, 0.0), (0.935, 3.5), (0.935, hc - 8.0), (0.955, hc - 4.5), (0.94, hc), (0.62, hc + 3.0)]
    CM = ["mega_steel", "mega_windows", pal[0], "mega_dark", "mega_dark"]

    def crown_mat(k, j):
        m = CM[k]
        if m == "mega_windows" and j in (2, 3, 8, 9):
            return pal[0] if j in (2, 3) else pal[1]
        return m

    L.lathe(mb, 0, 0, zb, CP, n, None, mat_fn=crown_mat, rib_cols=(3, 9), rib_rel=0.045,
            sx=csx, sy=csy, rot=tilt, top_mat="mega_dark", bot_mat="mega_dark", **uv)

    # upper lantern slab on the crown
    lz = zb + hc + 1.0
    LP = [(0.62, 0.0), (0.58, 7.0), (0.60, 10.5), (0.52, 12.5)]
    LM = ["mega_windows", pal[1], "mega_dark"]
    L.lathe(mb, 0, 0, lz, LP, n, LM, sx=csx * 0.62, sy=csy * 0.56, rot=tilt, top_mat="mega_dark",
            bot_mat="mega_dark", **uv)
    top_roof = lz + 12.5

    # rooftop plant boxes, tucked on the crown roof outside the lantern footprint
    for k, (fx, fy) in enumerate(((-0.50, 0.26), (-0.50, -0.26), (0.50, 0.30), (0.50, -0.30))):
        bx = fx * csx
        by = fy * csy
        L.box(mb, bx, by, zb + hc + 4.6, 0.16 * csx, 0.38 * csy, 9.0, "mega_dark", rotz=tilt, **uv)

    # shoulder plant boxes on the 0.74H ledge
    for k in range(2):
        cx, cy = rot_pt(0.74 * sx, 0, tilt + k * math.pi)
        L.box(mb, cx, cy, z2 + 4.6, 0.20 * sx, 0.7 * sy, 11.0, "mega_windows",
              mat_top="mega_dark", mat_bot="mega_dark", rotz=tilt, uoff=uv["uoff"] + 0.3 * k, voff=uv["voff"])

    # masts + red beacons
    for k, fx in enumerate((-0.30, 0.30)):
        x, y = rot_pt(fx * csx * 0.62, 0.0, tilt)
        zt = top_roof + 0.040 * H + (6.0 if k == 0 else 1.0)
        L.prism(mb, (x, y, top_roof - 2.5), (x, y, zt), 1.7, 0.55, 4, "mega_steel", phase=0.785, **uv)
        beacon(mb, x, y, zt + 0.5, 2.0, "neon_red", h=3.8, uv=uv)
    for k in range(2):
        cx, cy = rot_pt(0.56 * csx * (1.0 if k else -1.0), 0, tilt)
        beacon(mb, cx, cy, zb + hc + 3.0 + 1.4, 1.7, "neon_amber", uv=uv)
    # podium canopy
    cx, cy = rot_pt(0.0, sy * 1.05, tilt)
    L.box(mb, cx, cy, 6.5, 0.46 * sx, 0.22 * sy, 8.0, pal[2], mat_top="mega_dark", mat_bot="mega_dark",
          rotz=tilt, uoff=uv["uoff"], voff=uv["voff"])
    return max(H, top_roof + 10.0)


# ══════════════════════════════════════════════════════════════════════════════
# CLASS D — 悬挑层叠 cantilever stacked
# ══════════════════════════════════════════════════════════════════════════════
def class_D(mb, H, w, rng, uv, pal, tilt=0.0):
    n = 8
    hr = w * 0.5
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    add(hr * 1.16, -45.0, None)
    add(hr * 1.10, 0.0, "mega_dark")
    add(hr * 1.02, 0.115 * H, "mega_dark")
    add(hr * 1.12, 0.12 * H, pal[2])
    add(hr * 0.80, 0.13 * H, "mega_windows")
    add(hr * 0.72, 0.50 * H, "mega_windows")
    add(hr * 0.80, 0.505 * H, pal[0])
    add(hr * 0.80, 0.54 * H, pal[0])
    add(hr * 0.50, 0.895 * H, "mega_windows")
    add(hr * 0.30, 0.94 * H, "mega_dark")
    add(hr * 0.065, 0.985 * H, "mega_steel")
    add(0.0, H, "mega_steel")
    L.lathe(mb, 0, 0, 0, P, n, M, rot=tilt, **uv)

    # stacked cantilever boxes (alternating sides), sunk into the core
    nb = 8
    zlo, zhi = 0.135 * H, 0.865 * H
    boxes = []
    for i in range(nb):
        t = i / (nb - 1.0)
        z = lerp(zlo, zhi, t)
        h = (0.050 + 0.028 * rng.random()) * H
        if i == nb - 1:
            # crown table spans both sides
            cxr, ln = 0.0, rng.uniform(3.0, 3.5) * w
            side = 0
        else:
            side = 1 if i % 2 == 0 else -1
            cxr = side * rng.uniform(0.62, 0.92) * w
            ln = rng.uniform(1.7, 2.35) * w
        wd = rng.uniform(0.86, 1.12) * w
        dz = rng.uniform(-0.006, 0.006) * H
        a = tilt
        cxx, cyy = rot_pt(cxr, 0, a)
        L.box(mb, cxx, cyy, z + dz, ln, wd, h, "mega_windows",
              mat_top="mega_dark", mat_bot="mega_dark", rotz=a + rng.uniform(-0.10, 0.10),
              uoff=uv["uoff"] + 0.091 * (i + 1), voff=uv["voff"] + 0.047 * i)
        boxes.append((side, cxr, z + dz, ln, h, wd))
        # underside neon strip along the cantilevered front edge
        if i < nb - 1:
            ox = cxr + side * (ln * 0.5 - 2.0)
            y0, y1 = -wd * 0.44, wd * 0.44
            p0 = rot_pt(ox, y0, a) + (z + dz - h * 0.5 - 0.4,)
            p1 = rot_pt(ox, y1, a) + (z + dz - h * 0.5 - 0.4,)
            L.prism(mb, p0, p1, 1.15, 1.15, 4, pal[i % 3], phase=0.785, **uv)
            # amber/red tip beacon on the outer top edge
            bx, by = rot_pt(cxr + side * (ln * 0.5 - 3.0), 0.0, a)
            beacon(mb, bx, by, z + dz + h * 0.5 + 0.8, 1.5, "neon_amber" if i % 2 else "neon_red", uv=uv)

    # diagonal mega-braces from the core to the outer cantilevers
    for i in (0, 2, 5):
        side, cxr, z, ln, h, wd = boxes[i]
        a = tilt
        ox = cxr + side * (ln * 0.5 - 3.5)
        x0, y0 = rot_pt(ox, 0.0, a)
        x1, y1 = rot_pt(0.0, 0.0, a)
        L.prism(mb, (x0, y0, z - h * 0.5 + 0.3), (x1, y1, z - 0.20 * H), 1.9, 1.5, 4, "mega_steel", phase=0.785, **uv)

    # roof antenna + beacon
    L.prism(mb, (0, 0, 0.935 * H), (0, 0, H - 1.0), 1.8, 0.6, 4, "mega_steel", phase=0.785, **uv)
    beacon(mb, 0, 0, H - 0.2, 2.4, "neon_red", h=4.4, uv=uv)

    # podium entry block
    ex, ey = rot_pt(0.58 * w, 0, tilt)
    L.box(mb, ex, ey, 5.5, 0.42 * w, 0.5 * w, 9.0, pal[2], mat_top="mega_dark", mat_bot="mega_dark",
          rotz=tilt, uoff=uv["uoff"], voff=uv["voff"])
    return H + 4.2


# ══════════════════════════════════════════════════════════════════════════════
# CLASS E — 针塔 needle tower
# ══════════════════════════════════════════════════════════════════════════════
def class_E(mb, H, rc, rng, uv, pal, tilt=0.0):
    n = 10
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    z1, z2, z3 = 0.27 * H, 0.50 * H, 0.70 * H
    add(rc * 1.18, -45.0, None)
    add(rc * 1.10, 0.0, "mega_dark")
    add(rc * 1.02, 10.0, "mega_dark")
    add(rc * 1.13, 12.5, "mega_steel")
    add(rc * 1.13, 16.0, pal[2])
    add(rc * 0.87, z1, "mega_windows")
    add(rc * 1.23, z1 + 1.6, "mega_steel")
    add(rc * 1.23, z1 + 4.4, pal[0])
    add(rc * 0.84, z1 + 6.4, "mega_windows")
    add(rc * 0.59, z2, "mega_windows")
    add(rc * 0.93, z2 + 1.5, pal[1])
    add(rc * 0.93, z2 + 4.3, pal[1])
    add(rc * 0.565, z2 + 6.2, "mega_windows")
    add(rc * 0.35, z3, "mega_windows")
    add(rc * 0.52, z3 + 2.0, "mega_dark")
    add(rc * 0.52, z3 + 9.5, "mega_windows")
    add(rc * 0.31, z3 + 13.5, "mega_dark")
    add(rc * 0.17, 0.865 * H, "mega_windows")
    add(rc * 0.27, 0.872 * H, pal[0])
    add(rc * 0.27, 0.883 * H, pal[0])
    add(rc * 0.12, 0.895 * H, "mega_dark")
    add(0.0, 0.90 * H, "mega_steel")
    def e_mat(k, j):
        m = M[k]
        if m in ("mega_windows", "mega_dark"):
            if j in (0, 1):
                return pal[0]
            if j in (5, 6):
                return pal[1]
        return m

    # n=10; vertices 1 (36 deg) and 6 (216 deg) carry fused vertical fins with lit faces
    L.lathe(mb, 0, 0, 0, P, n, None, mat_fn=e_mat, rib_cols=(1, 6), rib_rel=0.06, rot=tilt,
            top_mat="mega_steel", bot_mat="mega_dark", **uv)

    # mast above the main shell up to H
    L.lathe(mb, 0, 0, 0, [(rc * 0.28, 0.872 * H), (rc * 0.20, 0.925 * H), (rc * 0.12, 0.965 * H),
                           (rc * 0.045, H)], 6, ["mega_steel", "mega_steel", "mega_steel"],
            rot=tilt, cap_bot=True, cap_top=True, top_mat="mega_steel", bot_mat="mega_dark", **uv)

    # cross arms + tip beacons on the mast
    for k, zf in enumerate((0.925, 0.958)):
        z = zf * H
        x0, y0 = rot_pt(-rc * 0.95 * (1.0 - k * 0.35), 0, tilt + 0.5 * k)
        x1, y1 = rot_pt(rc * 0.95 * (1.0 - k * 0.35), 0, tilt + 0.5 * k)
        L.prism(mb, (x0, y0, z), (x1, y1, z), 1.35, 1.35, 4, "mega_steel", phase=0.785, **uv)
        beacon(mb, x0, y0, z + 1.2, 1.6, "neon_red", uv=uv)
        beacon(mb, x1, y1, z + 1.2, 1.6, "neon_red", uv=uv)
    beacon(mb, 0, 0, H + 0.4, 2.5, "neon_red", h=4.6, uv=uv)

    # 6 base fins around the podium
    for k in range(6):
        a = tilt + k * math.pi / 3.0 + 0.2
        x0, y0 = rot_pt(rc * 1.02, 0, a)
        x1, y1 = rot_pt(rc * 0.86, 0, a)
        L.prism(mb, (x0, y0, 6.0), (x1, y1, 0.16 * H), 2.5, 1.2, 4, "mega_steel", phase=0.785, **uv)

    # pod beacons
    for k in range(3):
        a = tilt + k * 2.0 * math.pi / 3.0
        cx, cy = rot_pt(rc * 0.33, 0, a)
        beacon(mb, cx, cy, z3 + 14.2, 1.5, "neon_amber", uv=uv)

    # entrance
    a = tilt + 0.31
    cx, cy = rot_pt(rc * 1.16, 0, a)
    L.box(mb, cx, cy, 6.0, rc * 0.36, rc * 1.1, 9.5, pal[2], mat_top="mega_dark", mat_bot="mega_dark",
          rotz=a, uoff=uv["uoff"], voff=uv["voff"])
    return H + 5.0


# ══════════════════════════════════════════════════════════════════════════════
# LANDMARK 1 — 巨蛋 ribbed arch dome (~300 m diameter)
# ══════════════════════════════════════════════════════════════════════════════
def landmark_dome(mb, uv):
    n = 48
    bands = 9
    # base drum (foundation embedded 35 m) with amber belt ring
    DP = [(172.0, -35.0), (170.0, 0.0), (167.0, 4.0), (169.0, 8.0), (169.0, 11.5), (157.0, 15.0)]
    DM = ["mega_dark", "mega_hull", "neon_amber", "mega_hull", "mega_dark"]
    L.lathe(mb, 0, 0, 0, DP, n, DM, cap_top=True, top_mat="mega_dark", **uv)

    # dome shell with raised ribs (ribs every 4th meridian; every other rib glows cyan)
    RD = 154.0
    ZB = 12.0
    HE = 110.0
    TMAX = math.radians(84.0)
    prof = []
    for k in range(bands + 1):
        th = TMAX * k / bands
        r = RD * (math.cos(th) ** 0.92)
        z = ZB + HE * (math.sin(th) ** 0.95)
        prof.append((r, z))

    def dome_mat(k, j):
        if j % 8 == 0:
            return "neon_cyan"
        if j % 4 == 0:
            return "mega_trim"
        return "mega_windows"

    L.lathe(mb, 0, 0, 0, prof, n, None, mat_fn=dome_mat, rib_cols=range(0, n, 4), rib_rel=0.055,
            cap_top=True, top_mat="mega_trim", cap_bot=True, bot_mat="mega_dark", **uv)
    z_apex = prof[-1][1]
    r_apex = prof[-1][0]

    # 8 radial buttress ribs leaning on the shell + neon edge
    for k in range(8):
        a = k * math.pi / 4.0 + 0.196
        p0 = (math.cos(a) * 176.0, math.sin(a) * 176.0, 2.0)
        r1 = RD * (math.cos(0.62) ** 0.92) * 0.97
        z1 = ZB + HE * (math.sin(0.62) ** 0.95)
        p1 = (math.cos(a) * r1, math.sin(a) * r1, z1)
        L.prism(mb, p0, p1, 5.2, 3.0, 4, "mega_hull", phase=0.785, **uv)
        q0 = (math.cos(a) * 180.0, math.sin(a) * 180.0, 4.0)
        q1 = (math.cos(a) * (r1 + 0.5), math.sin(a) * (r1 + 0.5), z1 + 1.0)
        L.prism(mb, q0, q1, 1.4, 1.1, 4, "neon_cyan" if k % 2 == 0 else "neon_magenta", phase=0.785, **uv)

    # apex lantern drum + spire (sits over the flat dome cap, base sunk inside)
    zb = z_apex
    LP = [(r_apex + 2.5, zb - 8.0), (r_apex + 1.0, zb + 1.0), (r_apex + 3.2, zb + 4.0),
          (r_apex + 3.2, zb + 9.5), (14.0, zb + 15.5), (5.0, zb + 30.0), (0.0, zb + 40.0)]
    LM = ["mega_dark", "neon_amber", "mega_steel", "neon_cyan", "mega_steel", "mega_steel"]
    L.lathe(mb, 0, 0, 0, LP, 16, LM, **uv)
    beacon(mb, 0, 0, zb + 41.0, 2.8, "neon_red", h=5.0, uv=uv)
    return zb + 46.5


# ══════════════════════════════════════════════════════════════════════════════
# LANDMARK 2 — 斜切独石巨碑 slanted-cut monolith obelisk (~420 m)
# ══════════════════════════════════════════════════════════════════════════════
def landmark_monolith(mb, uv):
    # two-tier octagonal plinth (smooth lathe) with an amber belt
    PP = [(60.0, -45.0), (58.0, 0.0), (52.0, 8.0), (54.0, 11.0), (54.0, 15.5), (46.0, 21.0)]
    PM = ["mega_dark", "mega_hull", "neon_amber", "mega_hull", "mega_dark"]
    L.lathe(mb, 0, 0, 0, PP, 8, PM, rot=math.pi / 8.0, **uv)

    # faceted shaft: base octagon (62 x 44 with chamfered corners) -> slanted top (z 338..420)
    def oct_ring(hx, hy, cx, z_fn):
        pts = [(hx, hy * 0.34), (hx * 0.52, hy), (-hx * 0.52, hy), (-hx, hy * 0.34),
               (-hx, -hy * 0.34), (-hx * 0.52, -hy), (hx * 0.52, -hy), (hx, -hy * 0.34)]
        return [(x + cx, y, z_fn(x)) for (x, y) in pts]

    z_lo, z_hi = 12.0, 420.0
    # slant: high on -X side, cut down toward +X
    ring0 = oct_ring(31.0, 21.0, 0.0, lambda x: z_lo)
    ring1 = oct_ring(17.0, 11.5, 0.0, lambda x: z_hi - (x + 17.0) * 1.30 + 0.0)
    # ensure the cut runs 338..420: at x=-17 -> 420 ; at x=+17 -> 420-44 = 376 -> steepen:
    ring1 = oct_ring(16.0, 11.0, 0.0, lambda x: 420.0 - (x + 16.0) * 1.65)
    L.flat_stack(mb, [ring0, ring1], ["mega_windows"], "mega_dark", "mega_dark", **uv)

    # glowing vertical slits on the two broad faces + corner chamfers
    L.prism(mb, (0.0, 21.0 - 3.0, 24.0), (0.0, 11.0 - 2.2, 388.0), 1.3, 1.0, 4, "neon_magenta", phase=0.785, **uv)
    L.prism(mb, (-6.0, -(21.0 - 3.0), 24.0), (-4.0, -(11.0 - 2.2), 372.0), 1.3, 1.0, 4, "neon_cyan", phase=0.785, **uv)
    for sx_ in (-1.0, 1.0):
        L.prism(mb, (sx_ * 29.5, 0.0, 26.0), (sx_ * 14.8, 0.0, 300.0), 1.5, 1.0, 4,
                "neon_amber" if sx_ < 0 else "neon_magenta", phase=0.785, **uv)

    # wrapping neon bands (thin octagonal belts following the taper)
    for zc, mat, hh in ((150.0, "neon_cyan", 3.2), (262.0, "neon_magenta", 3.0)):
        t = (zc - z_lo) / (z_hi - z_lo)
        hx = lerp(31.0, 16.0, t) + 0.9
        hy = lerp(21.0, 11.0, t) + 0.9
        def fn(x, zc=zc):
            return zc
        r_a = oct_ring(hx, hy, 0.0, lambda x, zc=zc: zc)
        r_b = oct_ring(hx, hy, 0.0, lambda x, zc=zc: zc + hh)
        L.flat_stack(mb, [r_a, r_b], [mat], mat, mat, **uv)

    # base access blocks + side fins
    L.box(mb, 0.0, 24.5, 12.0, 26.0, 12.0, 22.0, "mega_windows", mat_top="mega_dark", mat_bot="mega_dark",
          uoff=uv["uoff"] + 0.41, voff=uv["voff"])
    L.box(mb, 0.0, 29.0, 10.5, 12.0, 6.0, 13.0, "neon_amber", mat_top="mega_dark", mat_bot="mega_dark", **uv)
    for sx_ in (-1.0, 1.0):
        L.prism(mb, (sx_ * 44.0, 0.0, 3.0), (sx_ * 26.0, 0.0, 96.0), 4.2, 2.2, 4, "mega_steel", phase=0.785, **uv)

    # crown antenna on the high shoulder + red beacon
    xh = -13.0
    zh = 420.0 - (xh + 16.0) * 1.65
    L.prism(mb, (xh, 0.0, zh - 6.0), (xh, 0.0, 424.0), 1.6, 0.5, 4, "mega_steel", phase=0.785, **uv)
    beacon(mb, xh, 0.0, 424.6, 2.3, "neon_red", h=3.6, uv=uv)
    beacon(mb, 6.0, 0.0, 420.0 - 22.0 * 1.65 + 1.0, 1.8, "neon_amber", uv=uv)
    return 430.0


# ══════════════════════════════════════════════════════════════════════════════
# LANDMARK 3 — 带巨型天线阶梯塔 stepped tower with giant antenna (~420 m)
# ══════════════════════════════════════════════════════════════════════════════
def landmark_antenna(mb, uv):
    n = 12
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    H = 316.0
    add(52.0, -45.0, None)
    add(49.0, 0.0, "mega_dark")
    add(48.0, 16.0, "mega_dark")
    add(47.0, 18.0, "neon_amber")
    add(47.0, 23.0, "neon_amber")
    add(40.0, 62.0, "mega_windows")
    add(43.5, 64.0, "neon_cyan")
    add(43.5, 69.0, "neon_cyan")
    add(35.0, 112.0, "mega_windows")
    add(38.0, 114.0, "neon_magenta")
    add(38.0, 118.5, "neon_magenta")
    add(30.0, 158.0, "mega_windows")
    add(32.5, 160.0, "neon_amber")
    add(32.5, 164.0, "neon_amber")
    add(25.0, 202.0, "mega_windows")
    add(27.0, 204.0, "neon_cyan")
    add(27.0, 207.5, "neon_cyan")
    add(20.0, 244.0, "mega_windows")
    add(21.5, 246.0, "neon_magenta")
    add(21.5, 249.0, "neon_magenta")
    add(15.0, 280.0, "mega_glass")
    add(20.0, 284.0, "mega_steel")
    add(20.0, 292.0, "neon_amber")
    add(20.0, 297.0, "neon_amber")
    add(14.0, 305.0, "mega_dark")
    add(9.0, H, "mega_steel")
    L.lathe(mb, 0, 0, 0, P, n, M, **uv)

    # giant antenna mast: 316 -> 420 m, n=12, starts sunk inside the shell's top cone
    AZ = [(8.0, H - 7.0), (7.3, H), (8.3, H + 11.0), (7.4, H + 14.0), (7.4, H + 17.0), (5.6, H + 29.0),
          (6.6, H + 31.5), (6.6, H + 34.5), (4.4, H + 58.0), (5.2, H + 60.5), (5.2, H + 63.5),
          (3.1, H + 86.0), (3.9, H + 88.5), (3.9, H + 91.0), (2.0, H + 100.0), (0.0, H + 104.0)]
    AM = ["mega_steel", "mega_steel", "mega_steel", "neon_red", "mega_steel", "mega_steel", "neon_red",
          "mega_steel", "mega_steel", "neon_red", "mega_steel", "mega_steel", "neon_red", "mega_steel", "mega_steel"]
    L.lathe(mb, 0, 0, 0, AZ, 12, AM, cap_bot=True, bot_mat="mega_dark", cap_top=False, **uv)

    # antenna cross-arms + beacons
    for k, (zf, half) in enumerate(((0.30, 24.0), (0.58, 16.0), (0.82, 9.0))):
        z = H + 104.0 * zf
        L.box(mb, 0.0, 0.0, z, half * 2.0, 3.2, 2.6, "mega_steel", mat_top="mega_steel", mat_bot="mega_steel", **uv)
        for sg in (-1.0, 1.0):
            beacon(mb, sg * (half - 1.0), 0.0, z + 1.8, 1.9, "neon_red", uv=uv)
    # dishes bolted on the top cone wall (follow the wall slope, octa dish head)
    for k in range(3):
        a = k * 2.0 * math.pi / 3.0 + 0.4
        ca, sa = math.cos(a), math.sin(a)
        L.prism(mb, (ca * 18.6, sa * 18.6, 293.5), (ca * 14.6, sa * 14.6, 304.0), 1.7, 1.5, 6, "mega_steel", **uv)
        L.octa(mb, ca * 14.2, sa * 14.2, 306.0, 3.8, 2.3, "mega_hull", uoff=uv["uoff"], voff=uv["voff"])
    # vertical neon rails on the lower tiers
    for k in range(4):
        a = k * math.pi / 2.0 + 0.13
        for (za, zb, ra, rb, mat) in ((26.0, 60.0, 46.5, 40.5, "neon_cyan"),
                                      (72.0, 110.0, 43.0, 35.5, "neon_magenta"),
                                      (120.0, 156.0, 37.5, 30.5, "neon_amber")):
            xa, ya = math.cos(a) * (ra - 1.2), math.sin(a) * (ra - 1.2)
            xb, yb = math.cos(a) * (rb - 1.2), math.sin(a) * (rb - 1.2)
            L.prism(mb, (xa, ya, za), (xb, yb, zb), 1.4, 1.2, 4, mat, phase=0.785, **uv)
    # base buttresses
    for k in range(6):
        a = k * math.pi / 3.0 + 0.13
        p0 = (math.cos(a) * 51.0, math.sin(a) * 51.0, 4.0)
        p1 = (math.cos(a) * 43.0, math.sin(a) * 43.0, 58.0)
        L.prism(mb, p0, p1, 4.6, 2.4, 4, "mega_hull", phase=0.785, **uv)
    beacon(mb, 0.0, 0.0, H + 103.0, 1.9, "neon_red", h=3.2, uv=uv)
    return H + 106.2


# ══════════════════════════════════════════════════════════════════════════════
# layout
# ══════════════════════════════════════════════════════════════════════════════
SLOTS = 36
DEG = 360.0 / SLOTS
LANDMARK_SLOT = {0: "sky_landmark_dome", 12: "sky_landmark_monolith", 24: "sky_landmark_antenna"}
EMPTY = {1, 35, 6, 18, 30}
CLASS_SEQ = ["A", "C", "B", "E", "D", "C", "A", "E", "C", "B", "D", "A", "E", "C",
             "B", "D", "A", "C", "E", "D", "B", "C", "A", "E", "D", "A", "B", "D"]
HEIGHTS = {
    "A": [415, 360, 310, 275, 240, 200],
    "B": [396, 348, 300, 255, 215],
    "C": [392, 335, 290, 250, 205, 165],
    "D": [330, 295, 255, 215, 180, 135],
    "E": [413, 372, 325, 270, 228],
}


def main():
    assert len(CLASS_SEQ) == 28
    for i in range(len(CLASS_SEQ)):
        assert CLASS_SEQ[i] != CLASS_SEQ[(i + 1) % len(CLASS_SEQ)], (i, CLASS_SEQ[i])
    from collections import Counter
    assert Counter(CLASS_SEQ) == {"A": 6, "B": 5, "C": 6, "D": 6, "E": 5}, Counter(CLASS_SEQ)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    L.build_materials(WIN)
    rng = random.Random(SEED)

    used_slots = [s for s in range(SLOTS) if s not in EMPTY and s not in LANDMARK_SLOT]
    assert len(used_slots) == 28
    nodes = []

    def uv_for(idx):
        ut = rng.choice([28.0, 32.0, 36.0])
        vt = rng.choice([36.0, 40.0, 44.0])
        return dict(utile=ut, vtile=vt, uoff=rng.randrange(0, 8) / 8.0 + 0.03 * (idx % 7),
                    voff=rng.randrange(0, 10) / 10.0 + 0.02 * (idx % 5))

    def place(name, mb, slot, radius, kind, cls, height, top):
        th = math.radians(slot * DEG)
        xb, yb = radius * math.cos(th), radius * math.sin(th)
        vols = L.signed_volumes(mb)
        bad = [v for v in vols if v[2] <= 0.0]
        if bad:
            raise RuntimeError("non-positive shell volume in %s: %s" % (name, bad))
        if os.environ.get("RSB_DBG"):
            hits = L.check_coplanar(mb)
            iso, nsh = L.count_nonisecting_shells(mb)
            if hits or iso:
                print("DBG %s copl=%d isolated=%d/%d" % (name, len(hits), len(iso), nsh))
                for h in hits[:6]:
                    print("   copl", h)
                for it in iso[:10]:
                    print("   iso", it)
        ob = L.to_object(name, mb, (xb, yb, 0.0))
        nodes.append(dict(name=name, node=ob.name, kind=kind, cls=cls,
                          x=round(xb, 3), y=0.0, z=round(-yb, 3),
                          az_deg=round((math.degrees(math.atan2(-yb, xb)) + 360.0) % 360.0, 2),
                          r=round(radius, 2), ry=0.0,
                          height_m=round(height, 1), top_y=round(top, 1),
                          tris=mb.tris(), verts=len(mb.v), shells=len(vols)))
        return ob

    # ── 28 sky_tower_XX
    per_class_idx = {c: 0 for c in "ABCDE"}
    for ti, slot in enumerate(used_slots):
        cls = CLASS_SEQ[ti]
        h = HEIGHTS[cls][per_class_idx[cls]]
        per_class_idx[cls] += 1
        th = math.radians(slot * DEG)
        R = 820.0 + rng.uniform(-18.0, 18.0)
        uv = uv_for(ti)
        c0 = rng.choice(["neon_cyan", "neon_magenta", "neon_amber"])
        pal_items = [p for p in ["neon_cyan", "neon_magenta", "neon_amber"] if p != c0]
        rng.shuffle(pal_items)
        pal = (c0, pal_items[0], pal_items[1])
        mb = L.MB()
        # local build centred on origin, rotated to the slot
        if cls == "A":
            W = rng.uniform(46.0, 66.0)
            top = class_A(mb, h, W, rng, uv, pal, tilt=0.0)
            rot = th + rng.uniform(-0.22, 0.22)
            desc = dict(cls="A", H=h, W=round(W, 1))
        elif cls == "B":
            cols = 2 if per_class_idx["B"] in (1, 2, 4) else 3
            rc = rng.uniform(16.0, 24.0)
            top = class_B(mb, h, rc, cols, rng, uv, pal, 0.0)
            rot = th + math.pi / 2.0
            desc = dict(cls="B", H=h, rc=round(rc, 1), cols=cols)
        elif cls == "C":
            w = rng.uniform(24.0, 33.0)
            top = class_C(mb, h, w, rng, uv, pal, tilt=0.0)
            rot = th + math.pi / 2.0
            desc = dict(cls="C", H=h, w=round(w, 1))
        elif cls == "D":
            w = rng.uniform(30.0, 44.0)
            top = class_D(mb, h, w, rng, uv, pal, tilt=0.0)
            rot = th + (math.pi / 2.0 if ti % 2 else 0.0) + rng.uniform(-0.12, 0.12)
            desc = dict(cls="D", H=h, w=round(w, 1))
        else:
            rc = rng.uniform(12.0, 20.0)
            top = class_E(mb, h, rc, rng, uv, pal, tilt=0.0)
            rot = th + rng.uniform(0.0, math.tau)
            desc = dict(cls="E", H=h, rc=round(rc, 1))
        mb.rotate_z(rot)
        name = "sky_tower_%02d" % ti
        place(name, mb, slot, R, "tower", cls, h, top)
        nodes[-1].update(desc)
        nodes[-1]["slot_deg"] = slot * DEG

    # ── 3 landmarks
    mb = L.MB()
    top = landmark_dome(mb, dict(utile=32.0, vtile=40.0, uoff=0.11, voff=0.07))
    place("sky_landmark_dome", mb, 0, 820.0, "landmark", "dome", 122.0, top)
    nodes[-1].update(dict(H=122.0, diameter_m=344.0))

    mb = L.MB()
    top = landmark_monolith(mb, dict(utile=30.0, vtile=40.0, uoff=0.37, voff=0.05))
    place("sky_landmark_monolith", mb, 12, 820.0, "landmark", "monolith", 420.0, top)
    nodes[-1].update(dict(H=420.0))

    mb = L.MB()
    top = landmark_antenna(mb, dict(utile=34.0, vtile=40.0, uoff=0.57, voff=0.13))
    place("sky_landmark_antenna", mb, 24, 820.0, "landmark", "antenna", 420.0, top)
    nodes[-1].update(dict(H=420.0))

    glb = os.path.join(OUT, "mega_skyline.glb")
    L.export_glb(glb)
    tot_t = sum(n["tris"] for n in nodes)
    tot_v = sum(n["verts"] for n in nodes)
    man = dict(asset="mega_skyline", seed=SEED, ring_radius=820.0, slots=SLOTS,
               note="glTF Y-up. x/z in metres (glTF world), az_deg=atan2(z,x) in the glTF XZ plane, "
                    "y=0 ground, foundations extend to y=-45. Each node mesh local origin = base centre.",
               totals=dict(tris_build=tot_t, verts_build=tot_v, nodes=len(nodes)),
               nodes=nodes)
    with open(os.path.join(OUT, "skyline_manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print("SKYLINE_DONE nodes=%d tris=%d verts=%d" % (len(nodes), tot_t, tot_v))
    for n in nodes:
        print("  %-24s %-5s %-2s H=%5.1f top=%5.1f tris=%4d verts=%4d shells=%d" % (
            n["name"], n["kind"], n["cls"], n["height_m"], n["top_y"], n["tris"], n["verts"], n["shells"]))


if __name__ == "__main__":
    main()
