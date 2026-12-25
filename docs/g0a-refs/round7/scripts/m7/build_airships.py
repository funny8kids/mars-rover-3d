#!/usr/bin/env python3
"""m7 · mega_airships.glb — night-city airship fleet for RED STARBASE round 7.

Run (from repo root or this directory):
  PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
      --python .ultramath/smy2g33zh/m7/scripts/build_airships.py

Outputs out/mega_airships.glb. Node layout (Blender X,Y,Z -> glTF X,Z,-Y):
  airship_a  172m cargo airship   : glTF node origin (0, 62, 0)    mesh centred on body
  airship_b   96m patrol craft    : glTF node origin (108, 38, 0)  mesh centred on body
  flyer_a      9m teardrop shuttle: glTF node origin (162, 30, 42) mesh centred on body
  flyer_b     14m boxy van craft  : glTF node origin (178, 30, 6)  mesh centred on body
In every node: +Z (glTF) = nose / forward, +Y = up, origin = body centre (per m7 spec).
"""
import math
import os
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import airkit as K
from airkit import (MB, Profile, ring_y, ads_cell, make_materials,
                    M_HULL, M_STEEL, M_TRIM, M_GLASS, M_WINDOWS, M_ADS,
                    M_CYAN, M_MAGENTA, M_RED, M_WHITE)

OUT = HERE.parent / "out"
TEX = OUT / "tex"
GLB = OUT / "mega_airships.glb"
TAU = math.tau
LOG = []


def note(mb, tag, prev):
    LOG.append("%-12s %-26s %6d tris" % (mb.name, tag, mb.ntris - prev))
    return mb.ntris


# ---------------------------------------------------------------- body helpers
def body_params(st, y):
    """st = [(y, w, h, zc), ...] full width w, full height h."""
    if y <= st[0][0]:
        return st[0][1], st[0][2], st[0][3]
    if y >= st[-1][0]:
        return st[-1][1], st[-1][2], st[-1][3]
    for i in range(len(st) - 1):
        y0, y1 = st[i][0], st[i + 1][0]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            a, b = st[i], st[i + 1]
            return (a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t)
    return st[-1][1], st[-1][2], st[-1][3]


def body_x(st, expo, y, z):
    w, h, zc = body_params(st, y)
    q = abs(z - zc) / (h * 0.5)
    if q >= 1.0:
        return 0.0
    return (w * 0.5) * (1.0 - q ** expo) ** (1.0 / expo)


def body_belt(mb, st, expo, y, halfw, out, inn, mat, seg=16, smooth=True):
    rings = []
    for yy, off in ((y - halfw, -inn), (y - halfw, out), (y + halfw, out), (y + halfw, -inn)):
        w, h, zc = body_params(st, yy)
        rings.append(ring_y(yy, w * 0.5 + off, h * 0.5 + off, seg, expo, zc=zc))
    return mb.add_grid(rings, mat, smooth=smooth, closed=True)


def body_side_strip(mb, st, expo, side, ys, zc, z_half, embed, proud, mat,
                    uv_fn=None, smooth=False):
    rings = []
    for y in ys:
        z0, z1 = zc - z_half, zc + z_half
        x0 = body_x(st, expo, y, z0)
        x1 = body_x(st, expo, y, z1)
        rings.append([Vector((side * (x0 - embed), y, z0)),
                      Vector((side * (x1 - embed), y, z1)),
                      Vector((side * (x1 + proud), y, z1)),
                      Vector((side * (x0 + proud), y, z0))])
    return mb.add_grid(rings, mat, smooth=smooth, uv_fn=uv_fn)


def body_window_strip(mb, st, expo, side, ys, zc, z_half, embed, proud, period):
    cum = [0.0]
    for i in range(1, len(ys)):
        cum.append(cum[-1] + abs(ys[i] - ys[i - 1]))
    vrep = (2.0 * z_half) / period

    def uv_fn(m, n):
        nn = n % 4
        if nn in (2, 3):
            return (cum[m] / period, vrep if nn == 2 else 0.0)
        return (0.03 + 0.01 * (m % 5), 0.996)
    return body_side_strip(mb, st, expo, side, ys, zc, z_half, embed, proud, M_WINDOWS, uv_fn=uv_fn)


def super_patch(mb, st, expo, y_list, n_lo, n_hi, seg, out, inn, mat, smooth=True):
    """Closed thick patch hugging a superellipse body between corner indices n_lo..n_hi."""
    bm = mb.bm

    def pt(y, n, off):
        w, h, zc = body_params(st, y)
        a = TAU * n / seg
        x, z = K.super_coords(a, w * 0.5 + off, h * 0.5 + off, expo)
        return Vector((x, y, zc + z))

    ny = len(y_list)
    nn = n_hi - n_lo + 1
    Vo = [[bm.verts.new(pt(y, n_lo + j, out)) for j in range(nn)] for y in y_list]
    Vi = [[bm.verts.new(pt(y, n_lo + j, -inn)) for j in range(nn)] for y in y_list]
    faces = []
    for i in range(ny - 1):
        for j in range(nn - 1):
            mb._face([Vo[i][j], Vo[i + 1][j], Vo[i + 1][j + 1], Vo[i][j + 1]], mat, smooth, None, faces)
            mb._face([Vi[i][j], Vi[i][j + 1], Vi[i + 1][j + 1], Vi[i + 1][j]], mat, smooth, None, faces)
    for i in range(ny - 1):
        mb._face([Vo[i][0], Vo[i + 1][0], Vi[i + 1][0], Vi[i][0]], mat, False, None, faces)
        mb._face([Vo[i][nn - 1], Vi[i][nn - 1], Vi[i + 1][nn - 1], Vo[i + 1][nn - 1]], mat, False, None, faces)
    for j in range(nn - 1):
        mb._face([Vo[0][j], Vi[0][j], Vi[0][j + 1], Vo[0][j + 1]], mat, False, None, faces)
        mb._face([Vo[ny - 1][j], Vo[ny - 1][j + 1], Vi[ny - 1][j + 1], Vi[ny - 1][j]], mat, False, None, faces)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def hull_z_strip(mb, hull, side, ys, zc, z_half, embed, proud, mat, smooth=False):
    rings = []
    for y in ys:
        z0, z1 = zc - z_half, zc + z_half
        x0 = hull.sx(y, z0)
        x1 = hull.sx(y, z1)
        rings.append([Vector((side * (x0 - embed), y, z0)),
                      Vector((side * (x1 - embed), y, z1)),
                      Vector((side * (x1 + proud), y, z1)),
                      Vector((side * (x0 + proud), y, z0))])
    return mb.add_grid(rings, mat, smooth=smooth)


def hull_z_strip_uv(mb, hull, side, ys, zc, z_half, embed, proud, mat, uv_fn):
    rings = []
    for y in ys:
        z0, z1 = zc - z_half, zc + z_half
        x0 = hull.sx(y, z0)
        x1 = hull.sx(y, z1)
        rings.append([Vector((side * (x0 - embed), y, z0)),
                      Vector((side * (x1 - embed), y, z1)),
                      Vector((side * (x1 + proud), y, z1)),
                      Vector((side * (x0 + proud), y, z0))])
    return mb.add_grid(rings, mat, smooth=False, uv_fn=uv_fn)


def hull_bottom_strip(mb, hull, ys, w, embed, proud, mat):
    rings = []
    for y in ys:
        zb = -hull.r(y) * hull.rzs
        rings.append([Vector((-w, y, zb + embed)), Vector((w, y, zb + embed)),
                      Vector((w, y, zb - proud)), Vector((-w, y, zb - proud))])
    return mb.add_grid(rings, mat, smooth=False)


def pair(mb, fn, *args, **kw):
    fn(mb, 1, *args, **kw)
    fn(mb, -1, *args, **kw)


def ads_slab(mb, side, cy, cz, x_in, x_out, hal, haz, cell):
    """Flat screen solid on the flank of a small craft: outer face (+-X) carries the ad card."""
    u0, v0, u1, v1 = cell
    bm = mb.bm
    p = {}
    for xi, x in enumerate((side * x_in, side * x_out)):
        for yi, y in enumerate((cy - hal, cy + hal)):
            for zi, z in enumerate((cz - haz, cz + haz)):
                p[(xi, yi, zi)] = bm.verts.new(Vector((x, y, z)))
    faces = []
    if side > 0:
        q = [p[(1, 0, 0)], p[(1, 1, 0)], p[(1, 1, 1)], p[(1, 0, 1)]]
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        iq = [p[(0, 0, 0)], p[(0, 0, 1)], p[(0, 1, 1)], p[(0, 1, 0)]]
    else:
        q = [p[(1, 0, 0)], p[(1, 0, 1)], p[(1, 1, 1)], p[(1, 1, 0)]]
        uvs = [(u1, v0), (u1, v1), (u0, v1), (u0, v0)]
        iq = [p[(0, 0, 0)], p[(0, 1, 0)], p[(0, 1, 1)], p[(0, 0, 1)]]
    mb._face(q, M_ADS, False, uvs, faces)
    dk = (0.020, 0.980)   # dark atlas corner so rim/inner faces stay near-black
    mb._face(iq, M_ADS, False, [dk] * len(iq), faces)
    for yi in (0, 1):
        mb._face([p[(0, yi, 0)], p[(1, yi, 0)], p[(1, yi, 1)], p[(0, yi, 1)]],
                 M_ADS, False, [dk] * 4, faces)
    for zi in (0, 1):
        mb._face([p[(0, 0, zi)], p[(1, 0, zi)], p[(1, 1, zi)], p[(0, 1, zi)]],
                 M_ADS, False, [dk] * 4, faces)
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


# ================================================================ AIRSHIP A
def build_airship_a(mats):
    """172m 'Leviathan' cargo airship. y=-86 nose .. +86 tail, max diameter 46m."""
    mb = MB("airship_a")
    P = [
        (-86.0, 0.75), (-85.0, 2.40), (-82.5, 4.80), (-78.5, 7.60), (-73.0, 10.50),
        (-66.0, 13.50), (-57.5, 16.40), (-47.5, 18.90), (-36.0, 20.90), (-23.0, 22.20),
        (-9.0, 22.90), (5.0, 22.80), (18.0, 22.00), (30.0, 20.80), (41.0, 19.00),
        (51.0, 16.70), (60.0, 14.00), (68.0, 11.20), (75.0, 8.30), (80.5, 5.60),
        (84.0, 3.40), (86.0, 1.90),
    ]
    hull = Profile(P, expo=2.15, rxs=1.000, rzs=0.930)
    seg = 24
    t0 = mb.ntris

    # ---- 1. envelope skin ---------------------------------------------------
    rings = [ring_y(y, r * hull.rxs, r * hull.rzs, seg, hull.expo) for (y, r) in P]
    mb.add_grid(rings, M_HULL, smooth=True, cap0=True, cap1=True)
    t0 = note(mb, "envelope", t0)

    # ---- 2. armour belts ----------------------------------------------------
    for yc, hw, mat, out, inn in ((-76.0, 0.72, M_STEEL, 0.42, 0.55), (-60.0, 1.15, M_TRIM, 0.60, 0.65),
                                  (-37.0, 1.35, M_STEEL, 0.60, 0.65), (-6.0, 1.60, M_TRIM, 0.60, 0.65),
                                  (23.0, 1.40, M_STEEL, 0.60, 0.65), (49.0, 1.20, M_TRIM, 0.60, 0.65)):
        mb.hull_belt(hull, yc, hw, out=out, inn=inn, mat=mat, seg=seg)
    t0 = note(mb, "belts x6", t0)

    # ---- 3. dorsal spine + cyan ribbon + domes + mast ------------------------
    spine_spec = ([(-58.0, 0.70, 0.30, 0.28), (-54.0, 1.50, 0.65, 0.68)]
                  + [(-44.0 + i * 10.0, 2.20, 1.00, 1.00) for i in range(12)]
                  + [(66.0, 1.50, 0.65, 0.68), (69.5, 0.70, 0.30, 0.28)])
    srings = []
    for y, wb, wt, lt in spine_spec:
        zt = hull.r(y) * hull.rzs
        srings.append([Vector((-wb, y, zt - 0.75 * min(1.0, lt + 0.3))), Vector((wb, y, zt - 0.75 * min(1.0, lt + 0.3))),
                       Vector((wt, y, zt + lt)), Vector((-wt, y, zt + lt))])
    mb.add_grid(srings, M_STEEL, smooth=True)
    top_ys = [-46.0 + i * 8.5 for i in range(13)]           # -46 .. 56
    trs = []
    for y in top_ys:
        zt = hull.r(y) * hull.rzs
        trs.append([Vector((-0.32, y, zt + 0.90)), Vector((0.32, y, zt + 0.90)),
                    Vector((0.32, y, zt + 1.52)), Vector((-0.32, y, zt + 1.52))])
    mb.add_grid(trs, M_CYAN, smooth=False)
    for y, R in ((-28.0, 1.75), (33.0, 1.45)):
        zt = hull.r(y) * hull.rzs + 1.0
        mb.ball((0.0, y, zt - 0.25), R, M_GLASS, seg=10, rings=5)
    # sensor blister on the flank (below spine, starboard)
    yb, tb = 20.0, 46.0
    pb = hull.pt(yb, tb) - hull.normal(yb, tb) * 0.25
    mb.ball(pb, 1.9, M_GLASS, seg=10, rings=5)
    # main antenna mast
    ym = 47.0
    zt = hull.r(ym) * hull.rzs + 1.0
    mb.tube((0, ym, zt - 0.5), (0, ym + 1.6, zt + 8.6),
            [(0.0, 0.62), (0.5, 0.36), (1.0, 0.15)], M_STEEL, seg=8)
    mb.tube((-4.4, ym + 0.9, zt + 4.6), (4.4, ym + 0.9, zt + 4.6),
            [(0.0, 0.10), (0.5, 0.17), (1.0, 0.10)], M_STEEL, seg=6)
    mb.ball((0, ym + 1.6, zt + 8.62), 0.55, M_RED, seg=8, rings=4)
    # short blade antenna aft
    mb.box_between((0, 62.0, hull.r(62.0) * hull.rzs + 0.4), (0, 64.5, hull.r(62.0) * hull.rzs + 5.6),
                   0.3, 0.9, M_STEEL, up=(0, 1, 0))
    t0 = note(mb, "dorsal spine+mast", t0)

    # ---- 4. ventral gondola -------------------------------------------------
    G = [
        (-34.5, 3.2, 3.2, -26.7), (-33.0, 9.2, 8.4, -26.2), (-30.0, 15.6, 12.8, -25.1),
        (-25.0, 20.8, 16.0, -24.5), (-17.0, 24.4, 17.8, -24.1), (-6.0, 25.8, 18.4, -24.0),
        (6.0, 25.8, 18.4, -24.0), (16.0, 24.8, 17.6, -24.1), (23.0, 22.0, 16.0, -24.4),
        (28.0, 17.2, 13.2, -24.9), (31.0, 10.8, 8.8, -25.6), (32.5, 4.4, 4.0, -26.3),
    ]
    gexp = 2.7
    gseg = 16
    grings = [ring_y(y, w * 0.5, h * 0.5, gseg, gexp, zc=zc) for (y, w, h, zc) in G]
    mb.add_grid(grings, M_STEEL, smooth=True)
    # keel skid + cyan keel light
    keel = []
    for i in range(12):
        y = -19.5 + i * 3.55
        w, h, zc = body_params(G, max(-32.0, min(31.0, y)))
        zb = zc - h * 0.5
        f = 0.32 if i in (0, 11) else 1.0
        keel.append([Vector((-0.95 * f, y, zb + 0.6 * f)), Vector((0.95 * f, y, zb + 0.6 * f)),
                     Vector((0.30 * f, y, zb - 2.1 * f)), Vector((-0.30 * f, y, zb - 2.1 * f))])
    mb.add_grid(keel, M_TRIM, smooth=False)
    kglow = []
    for i in range(10):
        y = -16.2 + i * 3.6
        w, h, zc = body_params(G, y)
        zb = zc - h * 0.5 - 2.1
        kglow.append([Vector((-0.27, y, zb + 0.30)), Vector((0.27, y, zb + 0.30)),
                      Vector((0.27, y, zb - 0.42)), Vector((-0.27, y, zb - 0.42))])
    mb.add_grid(kglow, M_CYAN, smooth=False)
    # gondola window bands (mega_windows) on both flanks
    gys = [-28.5, -23.0, -17.0, -11.0, -5.0, 1.0, 7.0, 13.0, 19.0, 24.0, 27.5]
    body_window_strip(mb, G, gexp, 1, gys, -23.5, 1.15, 0.48, 0.38, 9.2)
    body_window_strip(mb, G, gexp, -1, gys, -23.5, 1.15, 0.48, 0.38, 9.2)
    # gondola underside cyan landing bars
    for sx in (1, -1):
        bars = []
        for i in range(9):
            y = -15.0 + i * 3.75
            w, h, zc = body_params(G, y)
            xb = 3.3 * sx
            q = min(1.0, abs(xb) / (w * 0.5))
            zb = zc - (h * 0.5) * (1.0 - q ** gexp) ** (1.0 / gexp)
            bars.append([Vector((xb - 0.32, y, zb + 0.22)), Vector((xb + 0.32, y, zb + 0.22)),
                         Vector((xb + 0.32, y, zb - 0.40)), Vector((xb - 0.32, y, zb - 0.40))])
        mb.add_grid(bars, M_CYAN, smooth=False)
    t0 = note(mb, "gondola", t0)

    # ---- 5. bridge pod (glass canopy merged into the gondola nose) -----------
    B = [
        (-38.2, 1.4, 1.0, -22.6), (-36.4, 4.8, 2.9, -22.4), (-33.6, 6.9, 4.3, -22.5),
        (-30.0, 7.9, 5.0, -23.0), (-26.0, 7.0, 4.7, -23.9), (-22.8, 4.4, 3.2, -24.7),
    ]
    bexp = 2.4
    brings = [ring_y(y, w * 0.5, h * 0.5, gseg, bexp, zc=zc) for (y, w, h, zc) in B]
    mb.add_grid(brings, M_STEEL, smooth=True)
    # raised wrap-around glass canopy (its own closed solid so mega_glass stays closed per primitive)
    super_patch(mb, B, bexp, [-36.6, -33.6, -30.0, -26.2], 1, 7, gseg, 0.28, 0.35, M_GLASS)
    body_belt(mb, B, bexp, -36.0, 0.36, 0.62, 0.60, M_TRIM, seg=gseg)
    body_belt(mb, B, bexp, -33.0, 0.45, 0.62, 0.60, M_TRIM, seg=gseg)
    body_belt(mb, B, bexp, -26.8, 0.45, 0.60, 0.60, M_TRIM, seg=gseg)
    t0 = note(mb, "bridge pod", t0)

    # ---- 6. flank neon_magenta racing stripes (housing + core) ---------------
    st_ys = [-63.5 + i * 10.58 for i in range(13)]          # -63.5 .. 63.5
    st_ys2 = [-62.7 + i * 10.45 for i in range(13)]         # -62.7 .. 62.7 (caps inset)
    for s in (1, -1):
        mb.hull_side_strip(hull, s, 12.0, st_ys, 1.0, 0.55, 0.55, M_STEEL)
        mb.hull_side_strip(hull, s, 12.0, st_ys2, 0.40, -0.20, 0.95, M_MAGENTA)
    t0 = note(mb, "magenta flank stripes", t0)

    # ---- 7. belly neon_cyan strips -------------------------------------------
    bys = [-64.0 + i * 9.85 for i in range(14)]             # -64 .. 64
    for s in (1, -1):
        mb.hull_side_strip(hull, s, -66.0, bys, 0.40, 0.42, 0.58, M_CYAN)
    hull_bottom_strip(mb, hull, [-68.0, -59.0, -50.0, -41.0, -34.0], 0.34, 0.42, 0.55, M_CYAN)
    hull_bottom_strip(mb, hull, [33.0, 40.0, 49.0, 58.0, 67.0], 0.34, 0.42, 0.55, M_CYAN)
    pin_ys = [-58.0 + i * 10.55 for i in range(12)]
    for s in (1, -1):
        mb.hull_side_strip(hull, s, -40.0, pin_ys, 0.24, 0.35, 0.52, M_CYAN)
    t0 = note(mb, "belly + pin cyan strips", t0)

    # crew deck window band high on both flanks (mega_windows)
    wy = [-36.0 + i * 7.0 for i in range(11)]
    for s in (1, -1):
        cumw = [i * 7.0 for i in range(11)]

        def wuv(m, n, cumw=cumw):
            nn = n % 4
            if nn in (2, 3):
                return (cumw[m] / 8.0, 0.25 if nn == 2 else 0.0)
            return (0.03 + 0.01 * (m % 5), 0.996)
        hull_z_strip_uv(mb, hull, s, wy, 11.3, 1.0, 0.42, 0.32, M_WINDOWS, wuv)
    # dark vent grilles on the aft flanks
    for s in (1, -1):
        for yv in (34.0, 38.0, 42.0):
            xv = hull.sx(yv, -10.5)
            mb.box((s * (xv + 0.25), yv, -10.5), (0.8, 2.4, 2.8), M_GLASS)
    t0 = note(mb, "windows band + vents", t0)

    # ---- 8. flank mega_ads screens -------------------------------------------
    for side, card in ((1, "RED_STARBASE"), (-1, "ARCO")):
        mb.ads_panel(hull, side, -16.0, 12.0, -7.0, 7.0, ads_cell(card), ny=9, nz=5, out=0.80, inn=0.35)
        rail_ys = [-16.6, -9.5, -2.5, 4.5, 12.6]
        hull_z_strip(mb, hull, side, rail_ys, 7.46, 0.42, 0.20, 1.05, M_TRIM)
        hull_z_strip(mb, hull, side, rail_ys, -7.46, 0.42, 0.20, 1.05, M_TRIM)
    # vertical mullions at panel ends (thin trim bars hugging hull)
    for side in (1, -1):
        for yy in (-16.55, 12.55):
            rings = []
            for z in (-8.2, -4.0, 0.0, 4.0, 8.2):
                x = hull.sx(yy, z)
                rings.append([Vector((side * (x - 0.15), yy - 0.30, z)),
                              Vector((side * (x + 0.95), yy - 0.30, z)),
                              Vector((side * (x + 0.95), yy + 0.30, z)),
                              Vector((side * (x - 0.15), yy + 0.30, z))])
            mb.add_grid(rings, M_TRIM, smooth=False)
    t0 = note(mb, "mega_ads flank screens", t0)

    # ---- 9. tail fins (4 cruciform + 2 upper diagonal) + neon edges ----------
    fin_main = [(44.0, 15.8, 17.0, 2.2), (52.0, 14.6, 23.5, 3.0), (60.0, 11.6, 28.5, 2.8),
                (68.0, 8.8, 33.5, 2.4), (75.0, 6.4, 37.0, 1.8), (80.0, 3.9, 38.5, 1.3),
                (84.0, 2.1, 38.0, 0.9), (85.7, 0.9, 35.0, 0.55)]
    dirs4 = [((0, 0, 1), M_CYAN), ((0, 0, -1), M_CYAN), ((1, 0, 0), M_MAGENTA), ((-1, 0, 0), M_MAGENTA)]
    for d, smat in dirs4:
        mb.hull_fin(d, fin_main, M_STEEL)
        mb.fin_strip(d, [7.0, 12.0, 17.0, 22.0, 27.0, 31.5, 35.0], 84.25, 85.45, 0.90, smat)
        dv = Vector(d)
        mb.ball(dv * 37.9 + Vector((0, 79.6, 0)), 0.85, M_RED, seg=8, rings=4)
    fin_diag = [(56.0, 12.0, 19.0, 2.0), (63.0, 9.2, 24.5, 1.9), (70.0, 6.8, 29.0, 1.6),
                (76.5, 4.6, 32.0, 1.2), (82.0, 2.6, 32.5, 0.8), (84.8, 1.3, 30.5, 0.5),
                (85.7, 0.8, 27.0, 0.4)]
    for d in ((0.70711, 0, 0.70711), (-0.70711, 0, 0.70711)):
        mb.hull_fin(d, fin_diag, M_STEEL)
    t0 = note(mb, "fins x6", t0)

    # ---- 10. engine pods x4 + pylons -----------------------------------------
    pod_prof = [(-13.0, 1.35), (-12.4, 2.35), (-11.4, 2.75), (-9.5, 2.88), (-6.0, 3.06),
                (0.0, 3.15), (6.0, 3.06), (10.0, 2.86), (13.0, 2.56), (15.0, 2.24)]
    for px, py, pz in ((30.3, -10.0, -4.0), (-30.3, -10.0, -4.0),
                       (30.3, 32.0, -4.0), (-30.3, 32.0, -4.0)):
        prings = [ring_y(py + yl, r, r, 16, 2.0, zc=pz, xc=px) for (yl, r) in pod_prof]
        mb.add_grid(prings, M_STEEL, smooth=True)
        mb.tube((px, py - 13.45, pz), (px, py - 12.55, pz),
                [(0.0, 1.20), (1.0, 1.28)], M_GLASS, seg=16)
        mb.ring_band((px, py - 6.5, pz), (0, 1, 0), 3.10, 0.85, 0.24, 0.50, M_TRIM, seg=16)
        mb.ring_band((px, py + 11.6, pz), (0, 1, 0), 2.68, 0.38, 0.30, 0.50, M_CYAN, seg=16)
        mb.tube((px, py + 14.6, pz), (px, py + 16.5, pz),
                [(0.0, 2.02), (0.55, 2.02), (0.75, 1.80), (1.0, 1.50)], M_CYAN, seg=12)
        mb.tube((px, py - 14.0, pz), (px, py - 12.1, pz),
                [(0.0, 0.16), (0.45, 0.50), (1.0, 0.72)], M_TRIM, seg=10)
        # pylon strut: hull -> pod
        xr = math.copysign(hull.sx(py, pz) - 1.8, px)
        xm = xr + 0.45 * (px - xr)
        secs = [(xr, py, 10.5, 2.9), (xm, py - 0.30, 8.4, 2.1), (px, py - 0.65, 6.6, 1.4)]
        rings = []
        for (x, yc, ch, th) in secs:
            ymn = yc - ch * 0.5
            ymp = yc + ch * 0.5
            ymid = ymn + 0.56 * ch
            rings.append([Vector((x, ymn, pz)), Vector((x, ymid, pz + th * 0.5)),
                          Vector((x, ymp, pz)), Vector((x, ymid, pz - th * 0.5))])
        mb.add_grid(rings, M_STEEL, smooth=True)
        mb.ball((px, py - 9.0, pz + 2.72), 0.50, M_WHITE, seg=8, rings=4)
    t0 = note(mb, "engines x4 + pylons", t0)

    # ---- 11. navigation lights (red / white) ---------------------------------
    for y, th, R in ((-79.0, 82.0, 0.72), (-50.0, -90.0, 0.75), (50.0, -90.0, 0.72)):
        p = hull.pt(y, th)
        n = hull.normal(y, th)
        mb.ball(p + n * (R * 0.30), R, M_WHITE, seg=8, rings=4)
    for sx in (1, -1):
        p = hull.pt(-37.0, 34.0 if sx > 0 else 146.0)
        n = hull.normal(-37.0, 34.0 if sx > 0 else 146.0)
        mb.ball(p + n * 0.20, 0.62, M_WHITE, seg=8, rings=4)
    t0 = note(mb, "nav lights", t0)
    return mb, mats


# ================================================================ AIRSHIP B
def build_airship_b(mats):
    """96m patrol craft: diameter 22m, twin engine nacelles, belly searchlight bay."""
    mb = MB("airship_b")
    P = [
        (-48.0, 0.70), (-47.2, 2.10), (-45.5, 3.70), (-42.5, 5.60), (-38.0, 7.40),
        (-32.0, 8.90), (-24.0, 10.10), (-14.0, 10.80), (-4.0, 11.00), (6.0, 10.80),
        (16.0, 10.10), (25.0, 9.00), (33.0, 7.50), (39.5, 5.90), (44.0, 4.30),
        (46.5, 2.90), (48.0, 1.70),
    ]
    hull = Profile(P, expo=2.0, rxs=1.000, rzs=1.000)
    seg = 20
    t0 = mb.ntris
    rings = [ring_y(y, r * hull.rxs, r * hull.rzs, seg, hull.expo) for (y, r) in P]
    mb.add_grid(rings, M_HULL, smooth=True)
    t0 = note(mb, "envelope", t0)

    for yc, hw, mat, out, inn in ((-38.0, 0.60, M_TRIM, 0.34, 0.45), (-30.0, 0.80, M_STEEL, 0.42, 0.50),
                                  (-4.0, 0.95, M_TRIM, 0.42, 0.50), (24.0, 0.85, M_STEEL, 0.42, 0.50)):
        mb.hull_belt(hull, yc, hw, out=out, inn=inn, mat=mat, seg=seg)
    t0 = note(mb, "belts x4", t0)

    # dorsal spine + cyan ribbon + domes + mast
    spine_ys = [-20.0, -11.0, -2.0, 7.0, 16.0, 25.0, 34.0]
    mb.hull_top_sweep(hull, spine_ys, 1.6, 0.72, 0.55, 0.72, M_STEEL)
    top_ys = [-14.0, -7.0, 0.0, 7.0, 14.0, 21.0, 28.0]
    trs = []
    for y in top_ys:
        zt = hull.r(y) * hull.rzs
        trs.append([Vector((-0.24, y, zt + 0.64)), Vector((0.24, y, zt + 0.64)),
                    Vector((0.24, y, zt + 1.10)), Vector((-0.24, y, zt + 1.10))])
    mb.add_grid(trs, M_CYAN, smooth=False)
    for y, R in ((-6.0, 1.05), (15.0, 0.85)):
        zt = hull.r(y) * hull.rzs + 0.72
        mb.ball((0.0, y, zt - 0.15), R, M_GLASS, seg=10, rings=5)
    ym = 26.0
    zt = hull.r(ym) * hull.rzs + 0.72
    mb.tube((0, ym, zt - 0.4), (0, ym + 0.9, zt + 5.6),
            [(0.0, 0.40), (0.5, 0.24), (1.0, 0.10)], M_STEEL, seg=8)
    mb.tube((-2.6, ym + 0.5, zt + 3.2), (2.6, ym + 0.5, zt + 3.2),
            [(0.0, 0.07), (0.5, 0.12), (1.0, 0.07)], M_STEEL, seg=6)
    mb.ball((0, ym + 0.9, zt + 5.62), 0.40, M_RED, seg=8, rings=4)
    t0 = note(mb, "spine+mast+domes", t0)

    # cockpit canopy (glass blister on the nose top)
    C = [(-41.5, 1.0, 0.7, 6.45), (-39.5, 4.0, 2.2, 6.95), (-36.0, 5.8, 3.1, 7.30),
         (-31.0, 6.0, 3.0, 7.62), (-26.5, 4.4, 2.1, 7.86), (-23.5, 1.4, 0.8, 7.95)]
    carings = [ring_y(y, w * 0.5, h * 0.5, 10, 2.0, zc=zc) for (y, w, h, zc) in C]
    mb.add_grid(carings, M_GLASS, smooth=True)
    body_belt(mb, C, 2.0, -36.5, 0.34, 0.14, 0.42, M_TRIM, seg=10)
    t0 = note(mb, "canopy", t0)

    # flank intake scoops
    for side in (1, -1):
        th = 30.0 if side > 0 else 150.0
        ys = [-6.0, -2.5, 2.0, 7.0, 11.5]
        prof_w = [1.2, 2.2, 2.5, 2.3, 1.2]
        prof_h = [0.5, 1.0, 1.2, 1.1, 0.5]
        rings = []
        for y, ww, hh in zip(ys, prof_w, prof_h):
            p = hull.pt(y, th)
            n = hull.normal(y, th)
            c = p + n * 0.02
            t = Vector((0, 1, 0)).cross(n).normalized() * side
            ring = []
            for k in range(8):
                a = TAU * k / 8
                ring.append(c + t * (math.cos(a) * ww * 0.5) + n * (math.sin(a) * hh * 0.5))
            rings.append(ring)
        mb.add_grid(rings, M_STEEL, smooth=True)
    t0 = note(mb, "intake scoops", t0)

    # twin engine nacelles + stub pylons
    nac = [(-20.0, 0.85), (-18.5, 1.70), (-16.0, 2.25), (-12.0, 2.72), (-6.0, 3.00),
           (0.0, 3.10), (6.0, 3.00), (11.0, 2.72), (15.0, 2.32), (18.0, 2.02), (20.0, 1.80)]
    for sx in (1, -1):
        px, py, pz = 14.8 * sx, 26.0, -1.8
        nr = [ring_y(py + yl, r, r, 16, 2.0, zc=pz, xc=px) for (yl, r) in nac]
        mb.add_grid(nr, M_STEEL, smooth=True)
        mb.tube((px, py - 20.30, pz), (px, py - 19.20, pz),
                [(0.0, 0.62), (1.0, 0.88)], M_GLASS, seg=16)
        mb.ring_band((px, py - 10.0, pz), (0, 1, 0), 2.86, 0.55, 0.20, 0.45, M_TRIM, seg=16)
        mb.ring_band((px, py + 13.4, pz), (0, 1, 0), 2.50, 0.34, 0.26, 0.45, M_MAGENTA, seg=16)
        mb.tube((px, py + 19.2, pz), (px, py + 21.6, pz),
                [(0.0, 1.62), (0.5, 1.62), (0.78, 1.36), (1.0, 1.05)], M_CYAN, seg=12)
        xr = sx * (hull.sx(py - 2.0, pz) - 1.4)
        xm = xr + 0.45 * (px - xr)
        secs = [(xr, py - 2.0, 12.0, 2.6), (xm, py - 2.3, 9.4, 1.9), (px, py - 2.8, 7.2, 1.3)]
        rings = []
        for (x, yc, ch, th) in secs:
            ymn = yc - ch * 0.5
            ymp = yc + ch * 0.5
            ymid = ymn + 0.56 * ch
            rings.append([Vector((x, ymn, pz)), Vector((x, ymid, pz + th * 0.5)),
                          Vector((x, ymp, pz)), Vector((x, ymid, pz - th * 0.5))])
        mb.add_grid(rings, M_STEEL, smooth=True)
    t0 = note(mb, "nacelles x2 + pylons", t0)

    # belly searchlight bay
    SB = [(-12.0, 2.0, 1.8, -11.4), (-10.0, 4.6, 3.2, -11.8), (-6.0, 5.8, 3.8, -12.0),
          (0.0, 6.0, 4.0, -12.0), (6.0, 5.8, 3.7, -12.0), (10.0, 4.6, 3.0, -11.8),
          (12.0, 2.0, 1.6, -11.4)]
    sbexp = 2.5
    sbrings = [ring_y(y, w * 0.5, h * 0.5, 14, sbexp, zc=zc) for (y, w, h, zc) in SB]
    mb.add_grid(sbrings, M_STEEL, smooth=True)
    # main searchlight turret on the bay front underside
    p0 = Vector((0.0, -8.4, -12.1))
    ddir = Vector((0.0, -0.82, -0.57)).normalized()
    p1 = p0 + ddir * 2.5
    mb.tube(p0, p1, [(0.0, 1.50), (0.75, 1.50), (1.0, 1.34)], M_STEEL, seg=14)
    mb.ring_band(p1 - ddir * 0.15, ddir, 1.44, 0.22, 0.20, 0.30, M_TRIM, seg=14)
    mb.tube(p1 - ddir * 0.10, p1 + ddir * 0.42, [(0.0, 1.24), (0.8, 1.24), (1.0, 1.02)],
            M_WHITE, seg=14)
    # two smaller side spotlights (cyan)
    for sx in (1, -1):
        q0 = Vector((2.3 * sx, -5.5, -12.4))
        qd = Vector((0.42 * sx, -0.80, -0.43)).normalized()
        q1 = q0 + qd * 1.9
        mb.tube(q0, q1, [(0.0, 0.72), (0.8, 0.72), (1.0, 0.60)], M_STEEL, seg=10)
        mb.tube(q1 - qd * 0.05, q1 + qd * 0.30, [(0.0, 0.52), (0.85, 0.52), (1.0, 0.40)],
                M_CYAN, seg=10)
    # police light bar under the bay (alternating cyan / magenta blocks)
    for i in range(6):
        yb = -4.5 + i * 1.7
        mb.box((0.0, yb, -14.02), (0.9, 1.35, 0.42), M_CYAN if i % 2 == 0 else M_MAGENTA)
    # bay window strip (mega_windows)
    sbys = [-8.5, -5.0, -1.5, 2.0, 5.5, 8.5]
    body_window_strip(mb, SB, sbexp, 1, sbys, -12.6, 0.75, 0.42, 0.30, 5.8)
    body_window_strip(mb, SB, sbexp, -1, sbys, -12.6, 0.75, 0.42, 0.30, 5.8)
    t0 = note(mb, "searchlight bay", t0)

    # flank stripes + belly cyan
    st_ys = [-42.5 + i * 8.5 for i in range(11)]            # -42.5 .. 42.5
    st_ys2 = [-41.8 + i * 8.36 for i in range(11)]          # -41.8 .. 41.8 (caps inset)
    for s in (1, -1):
        mb.hull_side_strip(hull, s, 15.0, st_ys, 0.78, 0.45, 0.45, M_STEEL)
        mb.hull_side_strip(hull, s, 15.0, st_ys2, 0.30, -0.18, 0.82, M_MAGENTA)
    bys = [-40.0 + i * 8.0 for i in range(11)]              # -40 .. 40
    for s in (1, -1):
        mb.hull_side_strip(hull, s, -66.0, bys, 0.30, 0.34, 0.48, M_CYAN)
    pinb = [-36.0 + i * 8.0 for i in range(10)]
    for s in (1, -1):
        mb.hull_side_strip(hull, s, -42.0, pinb, 0.20, 0.28, 0.42, M_CYAN)
    hull_bottom_strip(mb, hull, [-44.0, -36.0, -28.0, -20.0], 0.26, 0.34, 0.45, M_CYAN)
    hull_bottom_strip(mb, hull, [18.0, 26.0, 34.0, 42.0], 0.26, 0.34, 0.45, M_CYAN)
    t0 = note(mb, "stripes + belly", t0)

    # flank mega_ads screens
    for side, card in ((1, "NIGHT_MARKET"), (-1, "2077")):
        mb.ads_panel(hull, side, -16.0, 0.0, -4.0, 4.0, ads_cell(card), ny=7, nz=4, out=0.62, inn=0.30)
        rail_ys = [-16.6, -11.0, -5.5, 0.0, 0.55]
        hull_z_strip(mb, hull, side, rail_ys, 4.30, 0.30, 0.15, 0.82, M_TRIM)
        hull_z_strip(mb, hull, side, rail_ys, -4.30, 0.30, 0.15, 0.82, M_TRIM)
        for yy in (-16.5, 0.5):
            rings = []
            for z in (-4.8, -2.4, 0.0, 2.4, 4.8):
                x = hull.sx(yy, z)
                rings.append([Vector((side * (x - 0.12), yy - 0.24, z)),
                              Vector((side * (x + 0.74), yy - 0.24, z)),
                              Vector((side * (x + 0.74), yy + 0.24, z)),
                              Vector((side * (x - 0.12), yy + 0.24, z))])
            mb.add_grid(rings, M_TRIM, smooth=False)
    t0 = note(mb, "mega_ads screens", t0)

    # fins: 2 canted upper + 2 lower strakes
    fin_up = [(26.0, 7.5, 13.0, 1.8), (31.0, 6.0, 19.0, 1.6), (37.0, 4.5, 21.5, 1.2),
              (42.0, 3.0, 22.0, 0.8), (46.0, 1.8, 19.5, 0.5), (47.7, 0.9, 15.0, 0.3)]
    fin_lo = [(28.0, 7.0, 11.5, 1.5), (34.0, 5.4, 16.0, 1.3), (40.0, 3.6, 18.0, 0.9),
              (45.0, 2.0, 17.0, 0.5), (47.7, 1.0, 12.0, 0.3)]
    c35, s35 = math.cos(math.radians(35)), math.sin(math.radians(35))
    for sx in (1, -1):
        d = (s35 * sx, 0, c35)
        mb.hull_fin(d, fin_up, M_STEEL)
        mb.fin_strip(d, [7.0, 11.0, 15.0, 18.5, 20.5], 46.55, 47.42, 0.62, M_MAGENTA)
        dv = Vector(d)
        mb.ball(dv * 21.6 + Vector((0, 42.0, 0)), 0.52, M_RED, seg=8, rings=4)
        d2 = (0.70711 * sx, 0, -0.70711)
        mb.hull_fin(d2, fin_lo, M_STEEL)
    t0 = note(mb, "fins x4", t0)

    # nav lights
    for y, th, R, mat in ((-45.8, 90.0, 0.52, M_WHITE), (-2.0, -90.0, 0.5, M_WHITE),
                          (44.5, 90.0, 0.45, M_RED)):
        p = hull.pt(y, th)
        n = hull.normal(y, th)
        mb.ball(p + n * (R * 0.30), R, mat, seg=8, rings=4)
    for sx in (1, -1):
        mb.ball((14.8 * sx, 11.0, 0.52), 0.45, M_WHITE, seg=8, rings=4)
    t0 = note(mb, "nav lights", t0)
    return mb, mats


# ================================================================ FLYER A
def build_flyer_a(mats):
    """9m teardrop flying car (~396 tris, instancing fodder)."""
    mb = MB("flyer_a")
    t0 = mb.ntris
    P = [(-4.5, 0.32, 0.26, -0.05), (-3.4, 1.02, 0.76, -0.02), (-1.6, 1.40, 1.02, 0.04),
         (0.4, 1.45, 1.06, 0.06), (2.4, 1.26, 0.92, 0.03), (4.5, 0.30, 0.24, -0.05)]
    rings = [ring_y(y, hw, hh, 8, 2.2, zc=zc) for (y, hw, hh, zc) in P]
    mb.add_grid(rings, M_HULL, smooth=True)
    t0 = note(mb, "teardrop body", t0)

    # glass canopy blister
    C = [(-2.6, 0.36, 0.16, 0.90), (-1.3, 0.72, 0.30, 0.94), (0.1, 0.64, 0.27, 0.94),
         (1.0, 0.30, 0.14, 0.90)]
    cr = [ring_y(y, hw, hh, 6, 2.0, zc=zc) for (y, hw, hh, zc) in C]
    mb.add_grid(cr, M_GLASS, smooth=True)

    # side thruster pods hugging the flanks
    for sx in (1, -1):
        pr = [(-1.1, 0.20), (-0.2, 0.40), (1.0, 0.36), (1.5, 0.18)]
        prings = []
        for (y, r) in pr:
            xc = body_x(P, 2.2, y, -0.28) + 0.10
            prings.append(ring_y(y, r, r, 6, 2.0, zc=-0.28, xc=sx * xc))
        mb.add_grid(prings, M_STEEL, smooth=True)
    t0 = note(mb, "canopy+pods", t0)

    # canted tail fins
    fin = [(2.4, 0.55, 0.92, 0.20), (3.4, 0.42, 1.42, 0.15), (4.45, 0.15, 1.25, 0.07)]
    for sx in (1, -1):
        mb.hull_fin((0.5 * sx, 0, 0.866), fin, M_STEEL, smooth=True)

    # nav rings: white nose band, red tail band
    PF = [(y, hw * 2, hh * 2, zc) for (y, hw, hh, zc) in P]
    body_belt(mb, PF, 2.2, -3.70, 0.10, 0.10, 0.20, M_WHITE, seg=6)
    body_belt(mb, PF, 2.2, 4.05, 0.10, 0.10, 0.22, M_RED, seg=6)
    # belly cyan glow bar
    mb.box((0.0, -0.1, -0.96), (1.8, 0.55, 0.44), M_CYAN)
    # tiny ads panels on the flanks (HELIOS / TENGU cards)
    ads_slab(mb, 1, 0.35, 0.20, 1.12, 1.72, 0.64, 0.30, ads_cell("HELIOS"))
    ads_slab(mb, -1, 0.35, 0.20, 1.12, 1.72, 0.64, 0.30, ads_cell("TENGU"))
    t0 = note(mb, "fins+lights+ads", t0)
    return mb, mats


# ================================================================ FLYER B
def build_flyer_b(mats):
    """14m boxy van craft (rounded superellipse shell, 4 lift pods, rear thrusters)."""
    mb = MB("flyer_b")
    t0 = mb.ntris
    P = [(-7.0, 3.50, 2.70, 0.05), (-6.7, 4.00, 3.24, 0.05), (-6.1, 4.32, 3.64, 0.05),
         (-5.0, 4.46, 3.86, 0.05), (-2.0, 4.50, 3.90, 0.05), (1.6, 4.50, 3.90, 0.05),
         (3.6, 4.32, 3.76, 0.05), (5.2, 3.86, 3.30, 0.05), (6.4, 2.96, 2.42, 0.05),
         (7.0, 1.90, 1.50, 0.05)]
    vexp = 3.0
    vseg = 12
    rings = [ring_y(y, w * 0.5, h * 0.5, vseg, vexp, zc=zc) for (y, w, h, zc) in P]
    mb.add_grid(rings, M_HULL, smooth=True)
    t0 = note(mb, "van shell", t0)

    # wrap-around windshield band (glass on upper arc, steel elsewhere)
    vis = []
    for y in (-6.55, -5.65):
        w, h, zc = body_params(P, y)
        vis.append(ring_y(y, w * 0.5 + 0.14, h * 0.5 + 0.14, vseg, vexp, zc=zc))

    mb.add_grid(vis, M_GLASS, smooth=True)
    t0 = note(mb, "windshield band", t0)

    # side window strips (mega_windows) + neon magenta beltline
    wys = [-5.0, -3.2, -1.2, 0.8, 2.4]
    body_window_strip(mb, P, vexp, 1, wys, 1.05, 0.50, 0.46, 0.32, 7.4)
    body_window_strip(mb, P, vexp, -1, wys, 1.05, 0.50, 0.46, 0.32, 7.4)
    nys = [-5.4, -3.0, -0.5, 2.0, 4.2, 5.4]
    for s in (1, -1):
        rings = []
        for y in nys:
            z0, z1 = -1.70, -1.30
            x0 = body_x(P, vexp, y, z0)
            x1 = body_x(P, vexp, y, z1)
            if x0 < 0.05 or x1 < 0.05:
                continue
            rings.append([Vector((s * (x0 - 0.40), y, z0)), Vector((s * (x1 - 0.40), y, z1)),
                          Vector((s * (x1 + 0.34), y, z1)), Vector((s * (x0 + 0.34), y, z0))])
        mb.add_grid(rings, M_MAGENTA, smooth=False)
    # belly cyan glow bar
    mb.box((0.0, 0.2, -1.94), (2.0, 7.6, 0.40), M_CYAN)
    t0 = note(mb, "windows+neon", t0)

    # ads slabs on the flanks
    ads_slab(mb, 1, -1.1, -0.40, 1.82, 2.46, 1.50, 0.75, ads_cell("NIGHT_CITY_CN"))
    ads_slab(mb, -1, -1.1, -0.40, 1.82, 2.46, 1.50, 0.75, ads_cell("AFTERGLOW"))
    t0 = note(mb, "ads slabs", t0)

    # roof cargo pod + rails
    mb.box((0.0, 0.6, 2.02), (3.0, 4.2, 0.62), M_STEEL)
    mb.box((0.0, -3.6, 1.98), (2.2, 1.4, 0.42), M_TRIM)
    # roof light bar (cyan)
    mb.box((0.0, 3.0, 1.98), (2.6, 0.5, 0.50), M_CYAN)
    t0 = note(mb, "roof kit", t0)

    # 4 thruster nacelles: 2 rear main + 2 front lift pods
    for sx in (1, -1):
        # rear main thruster
        px, pz = 2.35 * sx, -0.95
        pr = [(1.6, 0.38), (2.4, 0.78), (4.2, 0.86), (6.0, 0.74), (6.9, 0.42)]
        rings = [ring_y(y, r, r, 10, 2.0, zc=pz, xc=px) for (y, r) in pr]
        mb.add_grid(rings, M_STEEL, smooth=True)
        mb.tube((px, 1.18, pz), (px, 1.92, pz), [(0.0, 0.30), (1.0, 0.42)], M_GLASS, seg=10)
        mb.tube((px, 6.55, pz), (px, 6.98, pz), [(0.0, 0.44), (0.65, 0.44), (1.0, 0.26)],
                M_CYAN, seg=10)
        # front lift pod
        px2, py2, pz2 = 2.45 * sx, -4.4, -1.10
        pr2 = [(-1.0, 0.22), (-0.5, 0.50), (0.3, 0.56), (0.9, 0.44), (1.2, 0.24)]
        rings = [ring_y(py2 + yl, r, r, 8, 2.0, zc=pz2, xc=px2) for (yl, r) in pr2]
        mb.add_grid(rings, M_STEEL, smooth=True)
    t0 = note(mb, "thrusters x4", t0)

    # tail lights: red bar ring + white headlight band
    body_belt(mb, P, vexp, 6.45, 0.16, 0.12, 0.28, M_RED, seg=vseg)
    body_belt(mb, P, vexp, -6.72, 0.14, 0.12, 0.26, M_WHITE, seg=vseg)
    t0 = note(mb, "nav bands", t0)
    return mb, mats


# ================================================================ main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials(TEX)
    builders = [
        (build_airship_a, (0.0, 0.0, 62.0)),      # glTF (0, 62, 0)
        (build_airship_b, (108.0, 0.0, 38.0)),    # glTF (108, 38, 0)
        (build_flyer_a, (162.0, -42.0, 30.0)),    # glTF (162, 30, 42)
        (build_flyer_b, (178.0, -6.0, 30.0)),     # glTF (178, 30, 6)
    ]
    objs = []
    total_tris = 0
    for fn, loc in builders:
        mb, _ = fn(mats)
        total_tris += mb.ntris
        o = mb.to_object(mats, location=loc)
        objs.append(o)
        print("BUILT %-10s tris=%6d verts=%6d" % (mb.name, mb.ntris, len(o.data.vertices)))
    for line in LOG:
        print("  ", line)
    print("TOTAL_TRIS", total_tris, "objects", [o.name for o in objs])

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    OUT.mkdir(parents=True, exist_ok=True)
    rc = bpy.ops.export_scene.gltf(
        filepath=str(GLB), export_format='GLB', use_selection=True, export_yup=True,
        export_apply=True, export_texcoords=True, export_normals=True, export_tangents=False,
        export_materials='EXPORT', export_image_format='AUTO', export_vertex_color='NONE',
        export_animations=False, export_cameras=False, export_lights=False)
    size = GLB.stat().st_size if GLB.exists() else -1
    print("EXPORTED", GLB, size, "bytes", "rc", rc)
    if size <= 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
