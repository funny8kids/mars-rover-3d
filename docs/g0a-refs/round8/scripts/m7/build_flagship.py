#!/usr/bin/env python3
"""m7 · mega_flagship.glb — Round 8 母舰「利维坦」+ 护卫艇 (RED STARBASE).

Run from repo root:
  PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
      --python .ultramath/smy2ic203/m7/scripts/build_flagship.py

Nodes (Blender X,Y,Z -> glTF X,Z,-Y):
  mothership_a  420 m mothership "Leviathan": hull along Blender y -210..+210
                (= glTF z +210..-210, nose = +Z). max hull diameter 108 m.
                origin = hull centre (0,0,0).
  escort_a       62 m twin-engine escort: nose Blender y=-31 (glTF +Z = -31->+31).
                origin = hull centre.

Layout: mothership_a at glTF (0,0,0); escort_a displayed at Blender x=+95
(= glTF (95,0,0)), mesh data is centred on its own origin in both cases —
reset node translation to 0 for placement.
"""
import math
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
                    M_CYAN, M_MAGENTA, M_AMBER, M_RED, M_WHITE)

OUT = HERE.parent / "out"
TEX = OUT / "tex"
GLB = OUT / "mega_flagship.glb"
TAU = math.tau
LOG = []


def note(mb, tag, prev):
    LOG.append("%-13s %-30s %6d tris" % (mb.name, tag, mb.ntris - prev))
    return mb.ntris


# ============================================================ small maths helpers
def interp(y, tab):
    """tab = [(y, a, b, ...), ...] sorted by y -> tuple of interpolated a,b,..."""
    if y <= tab[0][0]:
        return tab[0][1:]
    if y >= tab[-1][0]:
        return tab[-1][1:]
    for i in range(len(tab) - 1):
        y0, y1 = tab[i][0], tab[i + 1][0]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
            a, b = tab[i], tab[i + 1]
            return tuple(a[k] + (b[k] - a[k]) * t for k in range(1, len(a)))
    return tab[-1][1:]


def body_params(st, y):
    """st = [(y, w, h, zc), ...] -> (w, h, zc) at y."""
    if y <= st[0][0]:
        return st[0][1], st[0][2], st[0][3]
    if y >= st[-1][0]:
        return st[-1][1], st[-1][2], st[-1][3]
    for i in range(len(st) - 1):
        y0, y1 = st[i][0], st[i + 1][0]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
            a, b = st[i], st[i + 1]
            return (a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t,
                    a[3] + (b[3] - a[3]) * t)
    return st[-1][1], st[-1][2], st[-1][3]


def body_x(st, expo, y, z):
    w, h, zc = body_params(st, y)
    q = abs(z - zc) / (h * 0.5)
    if q >= 1.0:
        return 0.0
    return (w * 0.5) * (1.0 - q ** expo) ** (1.0 / expo)


# ============================================================ geometry helpers
def strip_on(mb, sxfn, side, ys, z0fn, z1fn, embed, proud, mat, uv_fn=None,
             smooth=False, xoff=0.0):
    """Closed 4-ring loft strip hugging a hull flank (sxfn(y,z) -> half width)."""
    rings = []
    for y in ys:
        z0, z1 = z0fn(y), z1fn(y)
        x0, x1 = sxfn(y, z0), sxfn(y, z1)
        rings.append([Vector((xoff + side * (x0 - embed), y, z0)),
                      Vector((xoff + side * (x1 - embed), y, z1)),
                      Vector((xoff + side * (x1 + proud), y, z1)),
                      Vector((xoff + side * (x0 + proud), y, z0))])
    return mb.add_grid(rings, mat, smooth=smooth, uv_fn=uv_fn)


def win_uv(ys, period, vrep):
    """UV factory for strips skinned with the tiling mega_windows texture."""
    cum = [0.0]
    for i in range(1, len(ys)):
        cum.append(cum[-1] + abs(ys[i] - ys[i - 1]))

    def uv_fn(m, n):
        nn = n % 4
        if nn in (2, 3):
            return (cum[m] / period, vrep if nn == 2 else 0.0)
        return (0.03 + 0.01 * (m % 5), 0.996)
    return uv_fn


def lin(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def guard(name, sxfn, ys, z0fn, z1fn):
    """Warn if a flank strip runs off the superellipse section (body_x -> 0)."""
    bad = []
    for y in ys:
        for z in (z0fn(y), z1fn(y)):
            x = sxfn(y, z)
            if x < 0.25:
                bad.append((round(y, 1), round(z, 2), round(x, 2)))
    if bad:
        LOG.append("GUARD %s: %s" % (name, bad[:6]))


FACE_KEYS = {
    "-x": [(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)],
    "+x": [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
    "-y": [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
    "+y": [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],
    "-z": [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)],
    "+z": [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
}


def win_slab(mb, center, size, face="-y", period=14.0, mat=M_WINDOWS,
             dark=(0.03, 0.996), vscale=1.0):
    """Closed box; the named face carries tiling mega_windows UVs, the rest dark."""
    c = Vector(center)
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    bm = mb.bm
    P = {}
    for ix in (-1, 1):
        for iy in (-1, 1):
            for iz in (-1, 1):
                P[(ix, iy, iz)] = bm.verts.new(c + Vector((ix * hx, iy * hy, iz * hz)))

    def wuv(key):
        x, y, z = key[0] * hx, key[1] * hy, key[2] * hz
        if face in ("-y", "+y"):
            return ((x + hx) / period, (z + hz) / (period * vscale))
        if face in ("-x", "+x"):
            return ((y + hy) / period, (z + hz) / (period * vscale))
        return ((x + hx) / period, (y + hy) / (period * vscale))

    faces = []
    for k, keys in FACE_KEYS.items():
        vs = [P[q] for q in keys]
        uvs = [wuv(q) for q in keys] if k == face else [dark] * 4
        faces.append(mb._face(vs, mat, False, uvs))
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces


def tapered_block(mb, cx, cy, w0, l0, w1, l1, z0, z1, mat=M_STEEL, smooth=False):
    """4-vert lofted frustum block (closed)."""
    r0 = [Vector((cx - w0 / 2, cy - l0 / 2, z0)), Vector((cx + w0 / 2, cy - l0 / 2, z0)),
          Vector((cx + w0 / 2, cy + l0 / 2, z0)), Vector((cx - w0 / 2, cy + l0 / 2, z0))]
    r1 = [Vector((cx - w1 / 2, cy - l1 / 2, z1)), Vector((cx + w1 / 2, cy - l1 / 2, z1)),
          Vector((cx + w1 / 2, cy + l1 / 2, z1)), Vector((cx - w1 / 2, cy + l1 / 2, z1))]
    return mb.add_grid([r0, r1], mat, smooth=smooth)


def box_uv_solid(mb, center, size, mat, smooth=False, rot=None):
    return mb.box(center, size, mat, rot=rot, smooth=smooth)


# ============================================================ MOTHERSHIP
HULL_P = [
    (-210.0, 1.6), (-209.0, 4.6), (-206.5, 8.4), (-202.0, 13.0), (-195.0, 18.2),
    (-185.0, 23.6), (-172.0, 28.8), (-156.0, 33.8), (-138.0, 38.4), (-118.0, 42.6),
    (-96.0, 46.4), (-73.0, 49.6), (-49.0, 52.0), (-25.0, 53.5), (0.0, 54.0),
    (25.0, 53.8), (50.0, 53.0), (72.0, 51.4), (92.0, 48.8), (110.0, 45.6),
    (127.0, 41.8), (143.0, 37.4), (158.0, 32.4), (172.0, 26.8), (185.0, 20.6),
    (196.0, 14.4), (204.0, 8.4), (209.0, 4.2), (210.0, 1.4),
]
SEG = 32
HULL = Profile(HULL_P, expo=2.25, rxs=1.000, rzs=0.930)

# dorsal spine stations: (y, w_base, w_top, lift)
SPINE = [
    (-200.0, 1.8, 0.70, 0.35), (-190.0, 4.6, 1.60, 0.80), (-176.0, 7.2, 2.20, 1.20),
    (-160.0, 9.0, 2.60, 1.50), (-140.0, 10.0, 2.80, 1.70), (-122.0, 11.0, 3.00, 1.80),
    (-100.0, 11.5, 3.20, 1.90), (-80.0, 11.0, 3.00, 1.90), (-60.0, 10.0, 2.80, 1.80),
    (-30.0, 9.6, 2.80, 1.80), (10.0, 9.6, 2.80, 1.80), (50.0, 9.0, 2.60, 1.70),
    (90.0, 8.2, 2.40, 1.50), (120.0, 7.2, 2.00, 1.20), (140.0, 5.6, 1.50, 0.80),
    (152.0, 2.2, 0.70, 0.35),
]

# ventral hangar block: (y, width, protrusion below hull bottom)
VENT_SPEC = [
    (-152.0, 8.0, 3.0), (-140.0, 16.0, 7.0), (-122.0, 24.0, 11.0), (-100.0, 29.0, 13.5),
    (-70.0, 31.0, 15.0), (-35.0, 32.0, 16.0), (0.0, 32.0, 16.0), (40.0, 31.0, 15.5),
    (80.0, 29.0, 14.0), (112.0, 24.0, 11.0), (135.0, 16.0, 7.5), (150.0, 8.0, 3.5),
]
VENT_EXPO = 3.0
VENT_EMBED = 6.0


def hull_top(y):
    return HULL.r(y) * HULL.rzs


def hull_bot(y):
    return -HULL.r(y) * HULL.rzs


def make_vent():
    V = []
    for (y, w, d) in VENT_SPEC:
        zb = hull_bot(y)
        top = zb + VENT_EMBED
        bot = zb - d
        V.append((y, w, top - bot, 0.5 * (top + bot)))
    return V


VENT = make_vent()


def vent_sx(y, z):
    return body_x(VENT, VENT_EXPO, y, z)


def vent_zc(y):
    return body_params(VENT, y)[2]


def vent_hh(y):
    return body_params(VENT, y)[1] * 0.5


def vent_bot(y):
    return body_params(VENT, y)[2] - body_params(VENT, y)[1] * 0.5


def spine_lt(y):
    return interp(y, SPINE)[2]


def hull_surf_r(prof, y, az_deg):
    p = prof.pt(y, az_deg)
    return math.hypot(p.x, p.z)


ENG_AZ = [22.5, 67.5, 112.5, 157.5, 202.5, 337.5]
ENG_RC = 44.0
FIN_AZ = [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]


def build_mothership(mats):
    mb = MB("mothership_a")
    t0 = mb.ntris

    # ---- 1. main hull loft (32-seg superellipse, 29 stations) ----------------
    rings = [ring_y(y, r * HULL.rxs, r * HULL.rzs, SEG, HULL.expo) for (y, r) in HULL_P]
    mb.add_grid(rings, M_HULL, smooth=True, cap0=True, cap1=True)
    t0 = note(mb, "main hull", t0)

    # ---- 2. six armour hoops --------------------------------------------------
    hoops = [(-150.0, 4.0, 1.5, 2.0, M_TRIM), (-108.0, 5.5, 1.7, 2.2, M_STEEL),
             (-55.0, 6.5, 1.9, 2.4, M_TRIM), (0.0, 7.0, 2.0, 2.5, M_STEEL),
             (62.0, 6.5, 1.9, 2.4, M_TRIM), (122.0, 5.5, 1.7, 2.2, M_STEEL)]
    for (yc, hw, out, inn, mat) in hoops:
        def hring(y, dr):
            r = HULL.r(y) + dr
            return ring_y(y, r * HULL.rxs, r * HULL.rzs, SEG, HULL.expo)
        hr = [hring(yc - hw, -inn), hring(yc - hw, out - 0.55), hring(yc - hw + 0.9, out),
              hring(yc + hw - 0.9, out), hring(yc + hw, out - 0.55), hring(yc + hw, -inn)]
        mb.add_grid(hr, mat, smooth=True, closed=True)
    t0 = note(mb, "armour hoops x6", t0)

    # ---- 3. dorsal spine + light band + vents + domes + masts ----------------
    srings = []
    for (y, wb, wt, lt) in SPINE:
        zt = hull_top(y)
        srings.append([Vector((-wb, y, zt - 1.6)), Vector((wb, y, zt - 1.6)),
                       Vector((wt, y, zt + lt)), Vector((-wt, y, zt + lt))])
    mb.add_grid(srings, M_STEEL, smooth=True)
    band_ys = [-76.0, -56.0, -36.0, -16.0, 4.0, 24.0, 44.0, 64.0, 84.0, 104.0, 120.0, 136.0]
    brings = []
    for y in band_ys:
        zt = hull_top(y) + spine_lt(y)
        brings.append([Vector((-0.85, y, zt - 0.35)), Vector((0.85, y, zt - 0.35)),
                       Vector((0.85, y, zt + 0.55)), Vector((-0.85, y, zt + 0.55))])
    mb.add_grid(brings, M_CYAN, smooth=False)
    for y in (-48.0, 2.0, 102.0):
        zt = hull_top(y) + spine_lt(y)
        for sx in (1, -1):
            mb.box((2.6 * sx, y, zt + 0.30), (2.4, 5.2, 1.3), M_TRIM)
    for y in (-64.0, 86.0):
        mb.ball((0.0, y, hull_top(y) + spine_lt(y) + 0.20), 2.8, M_GLASS, seg=12, rings=5)
    # forward mast
    zt = hull_top(-186.0) + spine_lt(-186.0)
    mb.tube((0.0, -186.0, zt - 0.6), (0.0, -186.0, zt + 11.0),
            [(0.0, 0.95), (0.15, 0.70), (0.75, 0.40), (1.0, 0.26)], M_STEEL, seg=8)
    mb.box((0.0, -186.0, zt + 8.0), (4.2, 0.6, 0.6), M_TRIM)
    mb.ball((0.0, -186.0, zt + 11.3), 0.65, M_RED, seg=8, rings=4)
    # aft mast
    zt = hull_top(134.0) + spine_lt(134.0)
    mb.tube((0.0, 134.0, zt - 0.8), (0.0, 134.0, zt + 19.0),
            [(0.0, 1.30), (0.12, 0.95), (0.75, 0.50), (1.0, 0.30)], M_STEEL, seg=8)
    mb.box((0.0, 134.0, zt + 14.0), (7.0, 0.8, 0.8), M_TRIM)
    mb.box((0.0, 134.0, zt + 11.0), (0.8, 4.4, 0.8), M_TRIM)
    mb.ball((0.0, 134.0, zt + 19.3), 0.8, M_RED, seg=8, rings=4)
    t0 = note(mb, "spine/band/masts", t0)

    # ---- 4. bridge tower + glass dome (forward top) ---------------------------
    tapered_block(mb, 0.0, -106.0, 30.0, 40.0, 26.0, 35.0, 35.5, 50.0, M_STEEL)
    tapered_block(mb, 0.0, -108.0, 22.0, 29.0, 18.5, 24.0, 48.5, 60.0, M_HULL)
    tapered_block(mb, 0.0, -110.0, 16.5, 19.0, 13.5, 15.5, 58.5, 68.0, M_STEEL)
    # bridge window gallery (4 slabs on T3)
    win_slab(mb, (0.0, -119.4, 64.2), (13.5, 3.2, 4.6), "-y", period=9.0)
    win_slab(mb, (0.0, -100.6, 64.2), (13.5, 3.2, 4.6), "+y", period=9.0)
    win_slab(mb, (8.1, -110.0, 64.2), (3.0, 9.0, 4.6), "+x", period=9.0)
    win_slab(mb, (-8.1, -110.0, 64.2), (3.0, 9.0, 4.6), "-x", period=9.0)
    # dome + collar
    mb.ball((0.0, -110.0, 67.0), 9.5, M_GLASS, seg=24, rings=7, scale=(1.0, 1.15, 0.86))
    mb.ring_band((0.0, -110.0, 68.0), (0.0, 0.0, 1.0), 9.2, 1.1, 1.3, 1.5, M_TRIM, seg=24)
    mb.ring_band((0.0, -110.0, 65.3), (0.0, 0.0, 1.0), 9.6, 0.45, 0.9, 1.5, M_CYAN, seg=16)
    # forward sensor boom + red beacon
    mb.box_between((0.0, -124.0, 56.0), (0.0, -134.0, 55.0), 1.6, 1.2, M_STEEL)
    mb.ball((0.0, -134.2, 55.0), 0.85, M_RED, seg=8, rings=4)
    # T1 side sensor blisters
    for sx in (1, -1):
        mb.ball((14.4 * sx, -100.0, 46.0), 2.2, M_GLASS, seg=10, rings=4)
    t0 = note(mb, "bridge tower/dome", t0)

    # ---- 5. flank window bands + neon lines + ads screens --------------------
    # NOTE: starboard strips are split around the aft ad screen (y 24..84).
    # upper main deck windows
    ys_u_full = lin(-46.0, 152.0, 10)
    ys_u_s1 = lin(-46.0, 20.0, 5)
    ys_u_s2 = lin(92.0, 152.0, 4)
    for side in (1, -1):
        segs = [ys_u_full] if side < 0 else [ys_u_s1, ys_u_s2]
        for ys in segs:
            guard("upper_win", HULL.sx, ys, lambda y: 11.4, lambda y: 20.6)
            strip_on(mb, HULL.sx, side, ys, lambda y: 11.4, lambda y: 20.6, 0.8, 0.55,
                     M_WINDOWS, uv_fn=win_uv(ys, 24.0, 9.2 / 24.0))
    # high deck windows (thin upper band, z 28.0..31.6)
    ys_h = lin(-42.0, 148.0, 9)
    for side in (1, -1):
        guard("high_win", HULL.sx, ys_h, lambda y: 28.0, lambda y: 31.6)
        strip_on(mb, HULL.sx, side, ys_h, lambda y: 28.0, lambda y: 31.6, 0.8, 0.5,
                 M_WINDOWS, uv_fn=win_uv(ys_h, 16.0, 3.6 / 16.0))
    # bow cabin windows
    ys_b = lin(-184.0, -142.0, 4)
    for side in (1, -1):
        guard("bow_win", HULL.sx, ys_b, lambda y: 5.0, lambda y: 11.0)
        strip_on(mb, HULL.sx, side, ys_b, lambda y: 5.0, lambda y: 11.0, 0.7, 0.5,
                 M_WINDOWS, uv_fn=win_uv(ys_b, 14.0, 6.0 / 14.0))
    # lower deck windows
    ys_l = lin(-150.0, 147.0, 12)
    for side in (1, -1):
        guard("lower_win", HULL.sx, ys_l, lambda y: -21.4, lambda y: -14.6)
        strip_on(mb, HULL.sx, side, ys_l, lambda y: -21.4, lambda y: -14.6, 0.8, 0.5,
                 M_WINDOWS, uv_fn=win_uv(ys_l, 20.0, 6.8 / 20.0))
    # magenta belt line (split around the 3 screens)
    for side in (1, -1):
        segs = [lin(-180.0, -128.0, 3), lin(-44.0, 170.0, 9)] if side < 0 else \
               [lin(-180.0, -128.0, 3), lin(-44.0, 16.0, 4), lin(92.0, 170.0, 5)]
        for ys in segs:
            guard("magenta", HULL.sx, ys, lambda y: 4.7, lambda y: 6.3)
            strip_on(mb, HULL.sx, side, ys, lambda y: 4.7, lambda y: 6.3, 0.8, 0.55, M_MAGENTA)
    # cyan lower line
    ys_c = lin(-150.0, 152.0, 12)
    for side in (1, -1):
        guard("cyan_low", HULL.sx, ys_c, lambda y: -29.8, lambda y: -29.0)
        strip_on(mb, HULL.sx, side, ys_c, lambda y: -29.8, lambda y: -29.0, 0.8, 0.5, M_CYAN)
    # amber accent line (split around the 3 screens too)
    for side in (1, -1):
        segs = [lin(-44.0, 146.0, 9)] if side < 0 else [lin(-44.0, 16.0, 4), lin(92.0, 146.0, 4)]
        for ys in segs:
            guard("amber", HULL.sx, ys, lambda y: 23.8, lambda y: 24.9)
            strip_on(mb, HULL.sx, side, ys, lambda y: 23.8, lambda y: 24.9, 0.8, 0.5, M_AMBER)
    t0 = note(mb, "flank bands/neon", t0)

    # three giant side ad screens (2 port/starboard main + 1 aft starboard)
    mb.ads_panel(HULL, 1, -124.0, -52.0, 0.0, 34.0, ads_cell("RED_STARBASE"),
                 ny=11, nz=6, out=1.4, inn=1.0)
    mb.ads_panel(HULL, -1, -124.0, -52.0, 0.0, 34.0, ads_cell("ARCO"),
                 ny=11, nz=6, out=1.4, inn=1.0)
    mb.ads_panel(HULL, 1, 24.0, 84.0, 2.0, 26.0, ads_cell("2077"),
                 ny=10, nz=6, out=1.4, inn=1.0)
    t0 = note(mb, "ads screens x3", t0)

    # ---- 6. ventral hangar complex -------------------------------------------
    vrings = [ring_y(y, w * 0.5, h * 0.5, 24, VENT_EXPO, zc=zc) for (y, w, h, zc) in VENT]
    mb.add_grid(vrings, M_STEEL, smooth=True)
    # ventral flank bands: absolute offsets above the block bottom (delta in m),
    # staggered station lists so strip caps / vertices never coincide.
    def vband(ys, d0, d1):
        return (ys, lambda y, d0=d0: vent_bot(y) + d0, lambda y, d1=d1: vent_bot(y) + d1)
    ys_vA = lin(-128.0, 130.0, 14)
    ys_vB = lin(-126.6, 128.8, 13)
    ys_vC = lin(-129.2, 131.4, 12)
    ys_vD = lin(-127.4, 129.9, 11)
    for side in (1, -1):
        for tag, ys, d0, d1, mat, per in (
                ("vrowA", ys_vA, 5.7, 8.1, M_WINDOWS, 18.0),
                ("vrowB", ys_vB, 1.2, 2.85, M_WINDOWS, 16.0),
                ("vcyan", ys_vC, 4.3, 5.2, M_CYAN, 0.0),
                ("vamber", ys_vD, 3.15, 4.0, M_AMBER, 0.0)):
            ys_, f0, f1 = vband(ys, d0, d1)
            guard(tag, vent_sx, ys_, f0, f1)
            if mat == M_WINDOWS:
                strip_on(mb, vent_sx, side, ys_, f0, f1, 0.8, 0.55, mat,
                         uv_fn=win_uv(ys_, per, (d1 - d0) / per))
            else:
                strip_on(mb, vent_sx, side, ys_, f0, f1, 0.8, 0.55, mat)
    t0 = note(mb, "ventral block bands", t0)

    # lower twin pods
    pod_stations = [(-108.0, 2.4), (-100.0, 4.4), (-86.0, 6.2), (-60.0, 7.0), (0.0, 7.2),
                    (60.0, 7.0), (88.0, 6.0), (102.0, 4.2), (110.0, 2.2)]
    POD_X = 14.5
    for sx in (1, -1):
        prings = []
        Vp = []
        for (y, r) in pod_stations:
            zc = vent_bot(y) + 1.5
            prings.append(ring_y(y, r, r * 0.92, 16, 2.3, zc=zc, xc=POD_X * sx))
            Vp.append((y, 2.0 * r, 1.84 * r, zc))
        mb.add_grid(prings, M_HULL, smooth=True)
        # window strip on the outer flank of the pod
        ys_p = [-92.0, -74.0, -55.0, -36.0, -17.0, 2.0, 21.0, 40.0, 59.0, 78.0, 95.0]
        sxp = lambda y, z, Vp=Vp: body_x(Vp, 2.3, y, z)
        strip_on(mb, sxp, sx, ys_p,
                 lambda y, Vp=Vp: body_params(Vp, y)[2] - 1.75,
                 lambda y, Vp=Vp: body_params(Vp, y)[2] + 1.75, 0.5, 0.45, M_WINDOWS,
                 uv_fn=win_uv(ys_p, 13.0, 3.5 / 13.0), xoff=POD_X * sx)
        # cyan glow line low on the pod (follows the pod height profile)
        ys_p2 = lin(-98.0, 100.0, 11)
        def pz_lo(y, Vp=Vp):
            w_, h_, zc_ = body_params(Vp, y)
            return zc_ - 0.74 * (h_ * 0.5)
        def pz_hi(y, Vp=Vp):
            w_, h_, zc_ = body_params(Vp, y)
            return zc_ - 0.58 * (h_ * 0.5)
        guard("pod_cyan", sxp, ys_p2, pz_lo, pz_hi)
        strip_on(mb, sxp, sx, ys_p2, pz_lo, pz_hi, 0.5, 0.45, M_CYAN, xoff=POD_X * sx)
    t0 = note(mb, "ventral twin pods", t0)

    # central keel spine + keel light row
    k_ys = [-138.0, -120.0, -90.0, -50.0, 0.0, 50.0, 90.0, 120.0, 138.0]
    krings = []
    for y in k_ys:
        zb = vent_bot(y)
        krings.append([Vector((-2.4, y, zb + 3.2)), Vector((2.4, y, zb + 3.2)),
                       Vector((2.4, y, zb - 2.2)), Vector((-2.4, y, zb - 2.2))])
    mb.add_grid(krings, M_TRIM, smooth=False)
    kb_ys = [-130.0, -100.0, -70.0, -40.0, -10.0, 20.0, 50.0, 80.0, 110.0, 130.0]
    kb_rings = []
    for y in kb_ys:
        zb = vent_bot(y) - 2.2
        kb_rings.append([Vector((-0.7, y, zb + 0.35)), Vector((0.7, y, zb + 0.35)),
                         Vector((0.7, y, zb - 0.55)), Vector((-0.7, y, zb - 0.55))])
    mb.add_grid(kb_rings, M_CYAN, smooth=False)
    for i in range(14):
        y = -123.0 + i * 19.0
        zb = vent_bot(y) - 2.2
        mb.box((0.0, y, zb - 0.25), (2.6, 4.2, 1.1), M_WHITE)
    t0 = note(mb, "keel spine/light row", t0)

    # bow main hangar mouth
    mb.box((0.0, -148.0, -33.5), (30.0, 18.0, 13.0), M_STEEL)
    win_slab(mb, (0.0, -157.0, -34.5), (26.0, 1.4, 9.0), "-y", period=16.0)
    mb.box((0.0, -157.6, -29.4), (25.0, 1.8, 1.4), M_CYAN)       # top bar
    mb.box((0.0, -157.6, -39.6), (25.0, 1.8, 1.4), M_CYAN)       # bottom bar
    mb.box((-13.8, -158.0, -34.5), (1.5, 2.5, 11.2), M_MAGENTA)  # left bar
    mb.box((13.8, -158.0, -34.5), (1.5, 2.5, 11.2), M_MAGENTA)   # right bar
    for sx in (1, -1):
        mb.box((6.5 * sx, -158.2, -40.8), (9.0, 1.4, 1.2), M_AMBER)
    t0 = note(mb, "bow hangar mouth", t0)

    # side hangar bays (4: 2 per flank) with neon frames
    for side in (1, -1):
        for yc in (-38.0, 38.0):
            zc = vent_zc(yc) - 0.75
            win_slab(mb, (side * 15.3, yc, zc), (2.0, 44.0, 8.0),
                     "+x" if side > 0 else "-x", period=18.0)
            mb.box((side * 16.4, yc, zc + 4.55), (2.4, 47.5, 1.3), M_CYAN)
            mb.box((side * 16.4, yc, zc - 4.55), (2.4, 47.5, 1.2), M_CYAN)
            mb.box((side * 16.9, yc - 22.6, zc), (2.6, 1.8, 11.4), M_MAGENTA)
            mb.box((side * 16.9, yc + 22.6, zc), (2.6, 1.8, 11.4), M_MAGENTA)
    t0 = note(mb, "side hangar bays x4", t0)

    # ---- 7. six engine nacelles + pylons -------------------------------------
    nac_st = [(136.0, 7.0), (143.0, 9.0), (152.0, 9.6), (172.0, 9.6), (192.0, 9.5),
              (202.0, 8.4), (207.0, 6.2)]
    for az in ENG_AZ:
        a = math.radians(az)
        cx, cz = ENG_RC * math.cos(a), ENG_RC * math.sin(a)
        nrings = [ring_y(y, r, r, 20, 2.0, zc=cz, xc=cx) for (y, r) in nac_st]
        mb.add_grid(nrings, M_STEEL, smooth=True)
        # trim hoop band around nacelle
        mb.ring_band((cx, 168.0, cz), (0.0, 1.0, 0.0), 9.6, 2.6, 1.2, 1.3, M_TRIM, seg=20)
        # cyan exhaust ring
        mb.ring_band((cx, 205.6, cz), (0.0, 1.0, 0.0), 6.4, 2.0, 1.5, 1.2, M_CYAN, seg=20)
        # amber flame core
        mb.tube((cx, 203.0, cz), (cx, 209.6, cz), [(0.0, 5.1), (0.45, 4.1), (1.0, 1.5)],
                M_AMBER, seg=12)
        # white nav lamp on nacelle outer flank
        mx, mz = cx + 8.8 * math.cos(a), cz + 8.8 * math.sin(a)
        mb.ball((mx, 155.0, mz), 0.95, M_WHITE, seg=8, rings=4)
        # two swept pylon blades into the hull
        for blade in ([(139.0, 11.0), (161.0, 8.5), (183.0, 5.0)],
                      [(151.0, 9.5), (174.0, 7.0), (196.0, 3.8)]):
            secs = []
            for (y, th) in blade:
                sr = hull_surf_r(HULL, y, az)
                secs.append((y, 0.80 * sr, ENG_RC, th))
            mb.hull_fin((math.cos(a), 0.0, math.sin(a)), secs, M_STEEL, smooth=True)
    t0 = note(mb, "engines x6 + pylons", t0)

    # ---- 8. eight tail fins + neon edge blades + red tip lights --------------
    fin_card = [(146.0, 20.0, 34.0, 13.0), (158.0, 16.0, 55.0, 11.0), (174.0, 10.0, 71.0, 8.0),
                (192.0, 5.0, 76.0, 5.0), (207.0, 1.5, 69.0, 2.2)]
    fin_diag = [(146.0, 20.0, 32.0, 11.0), (158.0, 16.0, 50.0, 9.5), (174.0, 10.0, 65.0, 7.0),
                (192.0, 5.0, 70.0, 4.5), (207.0, 1.5, 63.0, 2.0)]
    neon_card = [(178.0, 52.0, 73.2, 4.4), (192.0, 46.0, 77.6, 3.6), (207.5, 38.0, 70.6, 1.8)]
    neon_diag = [(178.0, 48.0, 67.4, 4.0), (192.0, 43.0, 71.6, 3.2), (207.5, 35.0, 64.8, 1.6)]
    for az in FIN_AZ:
        a = math.radians(az)
        d = (math.cos(a), 0.0, math.sin(a))
        card = (int(az) % 90 == 0)
        mb.hull_fin(d, fin_card if card else fin_diag, M_STEEL, smooth=True)
        nmat = M_CYAN if card else M_MAGENTA
        mb.hull_fin(d, neon_card if card else neon_diag, nmat, smooth=True)
        s_tip = (75.2 if card else 69.2)
        mb.ball((d[0] * s_tip, 192.0, d[2] * s_tip), 2.0 if card else 1.9, M_RED,
                seg=8, rings=4)
    t0 = note(mb, "tail fins x8", t0)

    # ---- 9. aft engineering tower (secondary silhouette peak) ----------------
    zt = hull_top(60.0)
    tapered_block(mb, 0.0, 60.0, 18.0, 24.0, 14.0, 20.0, zt - 2.0, zt + 9.0, M_STEEL)
    tapered_block(mb, 0.0, 62.0, 11.0, 15.0, 8.5, 12.0, zt + 6.5, zt + 17.5, M_HULL)
    mb.ball((0.0, 62.0, zt + 17.0), 4.2, M_GLASS, seg=14, rings=5, scale=(1.0, 1.15, 0.85))
    mb.ring_band((0.0, 62.0, zt + 17.8), (0.0, 0.0, 1.0), 4.1, 0.8, 0.9, 1.1, M_TRIM, seg=16)
    for sx in (1, -1):
        win_slab(mb, (8.9 * sx, 60.0, zt + 4.4), (2.2, 12.0, 3.2),
                 "+x" if sx > 0 else "-x", period=7.0)
        mb.ball((7.4 * sx, 60.0, zt + 9.4), 0.7, M_RED, seg=8, rings=4)
    t0 = note(mb, "aft tower", t0)

    # ---- 10. flank sensor sponsons x6 (armoured blister + glass lens) ---------
    for side in (1, -1):
        for yc in (-36.0, 26.0, 96.0):
            sxh = HULL.sx(yc, -10.0)
            secs = []
            for (dy, th, ext) in ((-7.0, 5.0, -2.4), (0.0, 7.2, 0.0), (7.0, 5.0, -2.4)):
                yy = yc + dy
                srx = HULL.sx(yy, -10.0)
                secs.append((yy, 0.86 * srx, srx + 5.2 + ext, th))
            mb.hull_fin((float(side), 0.0, 0.0), secs, M_STEEL, smooth=True)
            s_eye = 0.86 * sxh + 0.70 * ((sxh + 5.2) - 0.86 * sxh)
            mb.ball((side * s_eye, yc, -10.0), 2.4, M_GLASS, seg=10, rings=4)
    t0 = note(mb, "sponsons x6", t0)

    # ---- 11. prow collar + sensor eyes + chin strake --------------------------
    def hring(y, dr):
        r = HULL.r(y) + dr
        return ring_y(y, r * HULL.rxs, r * HULL.rzs, SEG, HULL.expo)
    pr = [hring(-201.0, -1.4), hring(-201.0, 0.55), hring(-197.2, 1.0),
          hring(-193.0, 1.0), hring(-189.5, 0.55), hring(-189.5, -1.4)]
    mb.add_grid(pr, M_TRIM, smooth=True, closed=True)
    for az in (24.0, 156.0, 204.0, 336.0):
        pp = HULL.pt(-192.0, az)
        mb.ball((pp.x, -192.0, pp.z), 1.7, M_GLASS, seg=8, rings=4)
    # chin strake under the bow down to the hangar box
    st_ys = lin(-206.0, -156.0, 7)
    st_rings = []
    for y in st_ys:
        zb = hull_bot(y)
        st_rings.append([Vector((-1.7, y, zb + 1.2)), Vector((1.7, y, zb + 1.2)),
                         Vector((1.7, y, zb - 1.5)), Vector((-1.7, y, zb - 1.5))])
    mb.add_grid(st_rings, M_TRIM, smooth=False)
    t0 = note(mb, "prow collar/chin", t0)

    # ---- 12. forward canards x4 (2 upper, 2 lower) + red tip lights -----------
    for az, y0, y1, y2 in ((45.0, -181.0, -168.0, -155.0), (135.0, -181.0, -168.0, -155.0),
                           (225.0, -179.0, -167.0, -154.0), (315.0, -179.0, -167.0, -154.0)):
        a = math.radians(az)
        d = (math.cos(a), 0.0, math.sin(a))
        secs = []
        for yy, ext, th in ((y0, 5.6, 3.8), (y1, 6.2, 2.8), (y2, 5.4, 1.5)):
            srx = hull_surf_r(HULL, yy, az)
            secs.append((yy, 0.72 * srx, srx + ext, th))
        mb.hull_fin(d, secs, M_STEEL, smooth=True)
        srx = hull_surf_r(HULL, y1, az)
        mb.ball((d[0] * (srx + 5.5), y1, d[2] * (srx + 5.5)), 0.85, M_RED, seg=8, rings=4)
    t0 = note(mb, "forward canards x4", t0)

    # ---- 13. radar dishes on the spine ----------------------------------------
    for y, r0, r1 in ((-154.0, 2.2, 3.5), (110.0, 2.0, 3.1)):
        zt = hull_top(y) + spine_lt(y)
        mb.tube((0.0, y, zt - 0.7), (0.0, y, zt + 2.0),
                [(0.0, r0), (0.55, r1), (1.0, r1 * 0.86)], M_TRIM, seg=14)
    t0 = note(mb, "radar dishes x2", t0)

    # ---- 14. curved trim rails framing the 3 ad screens ------------------------
    rail_specs = [(1, lin(-124.0, -52.0, 5), 34.2, 35.6), (1, lin(-124.0, -52.0, 5), -1.7, -0.25),
                  (-1, lin(-124.0, -52.0, 5), 34.2, 35.6), (-1, lin(-124.0, -52.0, 5), -1.7, -0.25),
                  (1, lin(24.0, 84.0, 5), 26.3, 27.7), (1, lin(24.0, 84.0, 5), 0.3, 1.75)]
    for side, ys, z0, z1 in rail_specs:
        guard("screen_rail", HULL.sx, ys, lambda y, z0=z0: z0, lambda y, z1=z1: z1)
        strip_on(mb, HULL.sx, side, ys, lambda y, z0=z0: z0, lambda y, z1=z1: z1,
                 1.0, 1.55, M_TRIM, smooth=False)
    t0 = note(mb, "screen rails x6", t0)

    # ---- 15. hangar door ribs (3 vertical trim bars on the bow mouth) ----------
    for x in (-6.5, 0.0, 6.5):
        mb.box((x, -158.3, -34.5), (0.9, 1.4, 8.0), M_TRIM)
    t0 = note(mb, "hangar door ribs", t0)

    return mb, mats


# ============================================================ ESCORT
ESC_P = [(-31.0, 0.5), (-30.0, 1.6), (-28.0, 2.9), (-25.0, 4.0), (-21.0, 4.9),
         (-16.0, 5.6), (-10.0, 6.1), (-3.0, 6.4), (4.0, 6.4), (11.0, 6.2),
         (17.0, 5.8), (22.0, 5.2), (26.5, 4.3), (29.5, 3.0), (31.0, 1.5)]


def build_escort(mats):
    mb = MB("escort_a")
    t0 = mb.ntris
    hull = Profile(ESC_P, expo=2.5, rxs=1.0, rzs=0.62)
    seg = 20
    rings = [ring_y(y, r * hull.rxs, r * hull.rzs, seg, hull.expo) for (y, r) in ESC_P]
    mb.add_grid(rings, M_HULL, smooth=True)
    t0 = note(mb, "escort hull", t0)

    # dorsal spine + cyan ribbon
    sp = [(-24.0, 1.2, 0.5, 0.30), (-18.0, 1.8, 0.7, 0.55), (-6.0, 2.0, 0.75, 0.60),
          (8.0, 2.0, 0.75, 0.60), (18.0, 1.6, 0.6, 0.45), (23.0, 0.9, 0.4, 0.2)]
    sr = []
    for (y, wb, wt, lt) in sp:
        zt = hull.r(y) * hull.rzs
        sr.append([Vector((-wb, y, zt - 0.45)), Vector((wb, y, zt - 0.45)),
                   Vector((wt, y, zt + lt)), Vector((-wt, y, zt + lt))])
    mb.add_grid(sr, M_STEEL, smooth=True)
    br = []
    for y in (-20.0, -12.0, -4.0, 4.0, 12.0, 20.0):
        zt = hull.r(y) * hull.rzs + interp(y, sp)[2]
        br.append([Vector((-0.30, y, zt - 0.12)), Vector((0.30, y, zt - 0.12)),
                   Vector((0.30, y, zt + 0.30)), Vector((-0.30, y, zt + 0.30))])
    mb.add_grid(br, M_CYAN, smooth=False)
    t0 = note(mb, "escort spine", t0)

    # cockpit canopy (glass blister)
    mb.ball((0.0, -11.0, 4.15), 2.6, M_GLASS, seg=14, rings=5, scale=(0.72, 2.0, 0.95))
    # trim canopy collar
    mb.ring_band((0.0, -11.0, 4.0), (0.0, 1.0, 0.0), 2.05, 0.5, 0.35, 0.5, M_TRIM, seg=12)
    t0 = note(mb, "escort canopy", t0)

    # flank window strips + neon lines
    ys_w = [-20.0, -14.0, -8.0, -2.0, 4.0, 10.0, 16.0]
    for side in (1, -1):
        strip_on(mb, hull.sx, side, ys_w, lambda y: 0.5, lambda y: 2.5, 0.35, 0.32,
                 M_WINDOWS, uv_fn=win_uv(ys_w, 6.0, 2.0 / 6.0))
        ys_m = [-24.0, -16.0, -8.0, 0.0, 8.0, 16.0, 24.0]
        strip_on(mb, hull.sx, side, ys_m, lambda y: -0.2, lambda y: 0.5, 0.35, 0.30, M_MAGENTA)
        strip_on(mb, hull.sx, side, ys_m, lambda y: -2.5, lambda y: -1.8, 0.35, 0.30, M_CYAN)
    t0 = note(mb, "escort bands", t0)

    # twin engine nacelles
    nac = [(8.0, 1.4), (11.0, 2.0), (15.0, 2.3), (22.0, 2.3), (26.0, 1.9), (28.0, 1.25)]
    for sx in (1, -1):
        ex = 5.6 * sx
        nr = [ring_y(y, r, r, 16, 2.0, zc=-0.6, xc=ex) for (y, r) in nac]
        mb.add_grid(nr, M_STEEL, smooth=True)
        mb.ring_band((ex, 28.0, -0.6), (0.0, 1.0, 0.0), 1.35, 1.0, 0.7, 0.8, M_CYAN, seg=14)
        mb.tube((ex, 27.4, -0.6), (ex, 31.0, -0.6), [(0.0, 1.15), (0.5, 0.95), (1.0, 0.35)],
                M_AMBER, seg=10)
        mb.ball((ex + 2.05 * sx, 20.0, 0.45), 0.45, M_WHITE, seg=6, rings=3)
        mb.ball((ex, 26.5, 1.55), 0.42, M_RED, seg=6, rings=3)
    t0 = note(mb, "escort engines x2", t0)

    # swept winglets + cyan edge blades
    wing = [(-6.0, 4.2, 8.6, 2.0), (3.0, 4.4, 10.4, 1.5), (10.0, 3.9, 8.6, 0.8)]
    wing_n = [(3.5, 8.4, 10.9, 0.85), (10.5, 6.6, 9.4, 0.45)]
    for sx in (1, -1):
        mb.hull_fin((float(sx), 0.0, 0.05), wing, M_HULL, smooth=True)
        mb.hull_fin((float(sx), 0.0, 0.05), wing_n, M_CYAN, smooth=True)
        mb.ball((9.6 * sx, 6.5, 0.55), 0.50, M_RED, seg=6, rings=3)
    # tail fins x4 (2 upper canted, 2 lower smaller)
    for sx in (1, -1):
        up = [(17.0, 1.2, 4.2, 2.4), (22.0, 1.0, 6.8, 1.8), (28.0, 0.4, 6.0, 0.8)]
        lo = [(18.0, 1.4, 3.6, 1.8), (23.0, 1.0, 5.4, 1.3), (28.0, 0.4, 4.8, 0.7)]
        du = (0.72 * sx, 0.0, 0.69)
        dl = (0.62 * sx, 0.0, -0.78)
        mb.hull_fin(du, up, M_STEEL, smooth=True)
        mb.hull_fin(dl, lo, M_STEEL, smooth=True)
        mb.ball((du[0] * 6.3, 24.6, du[2] * 6.3), 0.55, M_RED, seg=6, rings=3)
        mb.ball((dl[0] * 5.0, 24.8, dl[2] * 5.0), 0.50, M_RED, seg=6, rings=3)
    t0 = note(mb, "escort wings/fins", t0)

    # belly sensor pod + cyan strip
    Vp = [(-8.0, 3.4, 1.6, -3.5), (-4.0, 5.0, 1.8, -3.5), (2.0, 5.4, 1.8, -3.5),
          (8.0, 4.8, 1.7, -3.5), (12.0, 3.2, 1.4, -3.5)]
    pr = [ring_y(y, w * 0.5, h * 0.5, 12, 2.6, zc=zc) for (y, w, h, zc) in Vp]
    mb.add_grid(pr, M_STEEL, smooth=True)
    kb_rings = []
    for y in (-5.0, 0.0, 5.0, 9.0):
        w_, h_, zc_ = body_params(Vp, y)
        zb = zc_ - h_ * 0.5
        kb_rings.append([Vector((-0.8, y, zb + 0.35)), Vector((0.8, y, zb + 0.35)),
                         Vector((0.8, y, zb - 0.45)), Vector((-0.8, y, zb - 0.45))])
    mb.add_grid(kb_rings, M_CYAN, smooth=False)
    # nose lamp + dorsal beacon
    mb.ball((0.0, -30.2, 0.1), 0.55, M_WHITE, seg=6, rings=3)
    mb.ball((0.0, -24.5, 2.3), 0.50, M_RED, seg=6, rings=3)
    t0 = note(mb, "escort pod/lights", t0)

    return mb, mats


# ============================================================ main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials(TEX)
    builders = [
        (build_mothership, (0.0, 0.0, 0.0)),      # glTF (0, 0, 0)
        (build_escort, (95.0, 0.0, 0.0)),         # glTF (95, 0, 0) display slot
    ]
    objs = []
    total_tris = 0
    for fn, loc in builders:
        mb, _ = fn(mats)
        total_tris += mb.ntris
        o = mb.to_object(mats, location=loc)
        objs.append(o)
        print("BUILT %-13s tris=%6d verts=%6d" % (mb.name, mb.ntris, len(o.data.vertices)))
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
