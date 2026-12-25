#!/usr/bin/env python3
# build_mega_stadium.py — WP m4 R8 `mega_stadium.glb`: giant ribbed-dome stadium.
#
# Single node `stadium_assembly` (origin = layout centre, base y=0, foundation y=-45).
#   * Ø360 m podium: 3 setback tiers (mega_windows bands, amber belts, colonnaded gallery ring)
#   * Ø320 m ribbed dome: 96-seg mega_windows shell + 48 swept ribs with cyan crest lines
#     + amber halo ring + crown lantern ring + spire
#   * 4 support megatowers 260/305/345/380 m on the diagonals (cyan/magenta slots, antennas,
#     red beacons) tied to the dome by 4 enclosed skybridges
#   * 4 cardinal entrance portals with glowing cores, canopies and steps
#   * 12 rooftop floodlight masts with amber beacons
#
# Run:  PYTHONHASHSEED=0 <repo>/.scratch/blender/squashfs-root/AppRun --background \
#         --python scripts/build_mega_stadium.py
# Deterministic (fixed constants; no set/dict iteration in geometry order).
import os
import sys
import json
import math
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stadium_lib as L  # noqa: E402

OUT = os.path.abspath(os.path.join(HERE, "..", "out"))
WIN = os.path.join(OUT, "tex", "mega_windows_1024.png")
SEED = 20840601
TAU = math.tau

# ── master dimensions ────────────────────────────────────────────────────────────────
POD_R = 180.0          # podium outer radius at ground (Ø360)
DOME_R0 = 160.0        # dome spring radius (Ø320)
DOME_Z0 = 60.0         # dome spring z
DOME_H = 195.0         # dome rise (to unfilleted apex)
DOME_TMAX = math.radians(77.0)
DOME_N = 96            # dome shell segments
RIB_N = 48             # ribs
RIB_STEPS = 6
LANTERN_TOP = None     # filled by build_lantern
T_R = 172.0            # tower centre radius
TOWER_RV_SHAFT = 21.0
TOWER_INR = TOWER_RV_SHAFT * math.cos(math.pi / 8.0)   # 19.4015 face inradius

# (azimuth deg, tower roof height H, slot A, slot B, bridge theta deg)
TOWERS = [
    (45.0, 380.0, "neon_cyan", "neon_magenta", 52.0),
    (135.0, 305.0, "neon_magenta", "neon_cyan", 40.0),
    (225.0, 345.0, "neon_cyan", "neon_magenta", 46.0),
    (315.0, 260.0, "neon_magenta", "neon_cyan", 40.0),
]
ENTRANCE_AZ = [0.0, 90.0, 180.0, 270.0]

SECTIONS = []


def dome_r(th):
    return DOME_R0 * (math.cos(th) ** 0.92)


def dome_z(th):
    return DOME_Z0 + DOME_H * (math.sin(th) ** 0.94)


def polar(r, az):
    return (r * math.cos(az), r * math.sin(az))


def beacon(mb, x, y, z, r=1.6, mat="neon_red", h=None, uoff=0.0, voff=0.0):
    L.octa(mb, x, y, z, r, h if h else r * 1.7, mat, uoff=uoff, voff=voff)


def mark(name, f0, v0):
    SECTIONS.append((name, mb_ref[0].tris() - f0, len(mb_ref[0].v) - v0))


mb_ref = [None]


# ════════════════════════════════════════════════════════════════════════════════════
# 1. PODIUM — Ø360 m, 3 setback tiers + amber belts + colonnaded gallery ring
# ════════════════════════════════════════════════════════════════════════════════════
def build_podium(mb):
    n = 64
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    # buried foundation + plinth
    add(188.0, -45.0, None)
    add(188.0, -16.0, "mega_dark")
    add(184.0, 0.0, "mega_hull")
    add(181.2, 1.8, "mega_trim")
    add(181.2, 4.6, "mega_dark")
    add(178.0, 5.8, "mega_trim")
    # tier 1 (z 5.8 .. 20.6) + amber belt
    add(177.8, 11.2, "mega_windows")
    add(179.0, 11.5, "mega_hull")
    add(179.0, 13.2, "neon_amber")
    add(177.6, 13.5, "mega_hull")
    add(177.6, 20.6, "mega_windows")
    # cornice 1 + terrace 1
    add(180.9, 21.6, "mega_hull")
    add(181.3, 24.9, "mega_hull")
    add(181.3, 25.7, "mega_trim")
    add(172.0, 26.2, "mega_dark")
    add(171.2, 26.8, "mega_dark")
    # tier 2 (z 27.8 .. 40.3) + amber belt
    add(169.8, 27.8, "mega_hull")
    add(169.8, 32.0, "mega_windows")
    add(170.9, 32.3, "mega_hull")
    add(170.9, 34.0, "neon_amber")
    add(169.6, 34.3, "mega_hull")
    add(169.6, 40.3, "mega_windows")
    # cornice 2 + terrace 2
    add(173.4, 41.3, "mega_hull")
    add(173.8, 44.6, "mega_hull")
    add(173.8, 45.2, "neon_amber")
    add(163.0, 45.8, "mega_dark")
    # tier 3 (z 46.6 .. 56.0) + cyan belt
    add(162.2, 46.6, "mega_dark")
    add(162.4, 56.0, "mega_windows")
    add(163.7, 56.4, "mega_hull")
    add(163.7, 57.9, "neon_cyan")
    add(162.4, 58.2, "mega_hull")
    # top cornice / dome deck
    add(166.2, 59.2, "mega_hull")
    add(166.6, 61.0, "mega_hull")
    add(166.6, 61.7, "neon_amber")
    add(166.6, 62.0, "mega_trim")
    add(160.0, 62.0, "mega_trim")

    def pod_mat(k, j):
        m = M[k]
        if m == "mega_windows" and j % 16 == 7:
            return "mega_dark"
        return m

    L.lathe(mb, 0.0, 0.0, 0.0, P, n, M, mat_fn=pod_mat, cap_top=True, top_mat="mega_dark",
            cap_bot=True, bot_mat="mega_dark", utile=32.0, vtile=40.0, uoff=0.0, voff=0.0)

    # 32 tier-1 vertical fins (relief piers), skipping nothing (cardinals ok: r=178.5 < portal 180)
    for k in range(32):
        a = math.radians(5.625 + 11.25 * k)
        cx, cy = polar(178.2, a)
        L.box(mb, cx, cy, 13.2, 3.2, 1.8, 14.4, "mega_steel", mat_top="mega_dark",
              mat_bot="mega_dark", rotz=a, utile=32.0, vtile=40.0, uoff=0.07, voff=0.03)

    # colonnaded gallery ring around tier 2 (z 42.2 .. 46.4)
    L.ring_solid(mb, 0.0, 0.0, 42.2, 166.0, 177.6, 2.7, n, "mega_trim", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark", utile=32.0, vtile=40.0, uoff=0.2, voff=0.1)
    L.ring_solid(mb, 0.0, 0.0, 44.2, 175.3, 178.4, 2.2, n, "neon_amber", mat_in="neon_amber",
                 mat_top="neon_amber", mat_bot="mega_dark", utile=32.0, vtile=40.0, uoff=0.4, voff=0.2)
    # 36 columns (skip those swallowed by the 4 diagonal towers)
    for k in range(48):
        a_deg = 7.5 * k
        dmin = min(min(abs(a_deg - d), 360.0 - abs(a_deg - d)) for d in (45.0, 135.0, 225.0, 315.0))
        if dmin < 9.0:
            continue
        a = math.radians(a_deg)
        cx, cy = polar(176.3, a)
        L.box(mb, cx, cy, 34.4, 1.9, 1.9, 17.8, "mega_steel", mat_top="mega_trim",
              mat_bot="mega_dark", rotz=a, utile=32.0, vtile=40.0, uoff=0.1, voff=0.05)

    # 12 rooftop floodlight masts on the top cornice (skip the 4 tower diagonals)
    for k in range(16):
        a_deg = 22.5 * k
        dmin = min(min(abs(a_deg - d), 360.0 - abs(a_deg - d)) for d in (45.0, 135.0, 225.0, 315.0))
        if dmin < 12.0:
            continue
        a = math.radians(a_deg)
        cx, cy = polar(164.4, a)
        L.prism(mb, (cx, cy, 60.0), (cx, cy, 74.2), 0.85, 0.5, 6, "mega_steel",
                uoff=0.1, voff=0.1)
        beacon(mb, cx, cy, 75.0, 1.15, "neon_amber", h=1.9)


# ════════════════════════════════════════════════════════════════════════════════════
# 2. DOME SHELL — Ø320 m, 96 segments, 12 bands
# ════════════════════════════════════════════════════════════════════════════════════
def build_dome_shell(mb):
    bands = 12
    prof = []
    for k in range(bands + 1):
        th = DOME_TMAX * k / bands
        prof.append((dome_r(th), dome_z(th)))
    mats = ["mega_windows"] * bands

    def dome_mat(k, j):
        m = mats[k]
        if m == "mega_windows" and j % 16 == 5:
            return "mega_dark"
        return m

    L.lathe(mb, 0.0, 0.0, 0.0, prof, DOME_N, mats, mat_fn=dome_mat, cap_bot=True,
            bot_mat="mega_dark", cap_top=True, top_mat="mega_dark",
            utile=32.0, vtile=40.0, uoff=0.13, voff=0.05)
    return prof


# ════════════════════════════════════════════════════════════════════════════════════
# 3. DOME RIBS — 48 swept hexagonal ribs, cyan crest lines
# ════════════════════════════════════════════════════════════════════════════════════
RIB_SECTION = [(-1.5, -1.25), (-1.5, 0.75), (-0.8, 1.95), (0.8, 1.95), (1.5, 0.75), (1.5, -1.25)]
RIB_EDGE_MATS = ["mega_steel", "mega_steel", "neon_cyan", "mega_steel", "mega_steel", "mega_dark"]


def build_ribs(mb):
    for k in range(RIB_N):
        a = TAU * k / RIB_N
        ca, sa = math.cos(a), math.sin(a)
        et = (-sa, ca, 0.0)
        rings = []
        # stem station 0.8 m below the dome spring (bottom cap hidden inside the podium)
        er = (ca, sa, 0.0)
        c0 = (DOME_R0 * ca, DOME_R0 * sa, DOME_Z0 - 0.8)
        rings.append([(c0[0] + et[0] * u + er[0] * w,
                       c0[1] + et[1] * u + er[1] * w,
                       c0[2] + w * 0.0) for (u, w) in RIB_SECTION])
        for i in range(RIB_STEPS + 1):
            th = DOME_TMAX * i / RIB_STEPS
            r = dome_r(th)
            z = dome_z(th)
            if i == 0:
                nr, nz = 1.0, 0.0
            else:
                eps = 1e-3
                th0 = max(0.0, th - eps); th1 = min(DOME_TMAX, th + eps)
                dr = dome_r(th1) - dome_r(th0)
                dz = dome_z(th1) - dome_z(th0)
                ln = math.hypot(dr, dz) or 1.0
                nr, nz = dz / ln, -dr / ln
            en = (nr * er[0], nr * er[1], nz)
            c = (r * ca, r * sa, z)
            ring = []
            for (u, w) in RIB_SECTION:
                ring.append((c[0] + et[0] * u + en[0] * w,
                             c[1] + et[1] * u + en[1] * w,
                             c[2] + en[2] * w))
            rings.append(ring)
        L.sweep_section(mb, rings, RIB_EDGE_MATS, utile=32.0, vtile=32.0,
                        uoff=0.07 + 0.003 * (k % 8), voff=0.03, smooth=True,
                        cap_mat="mega_steel")


def build_halo_ring(mb):
    th = math.radians(44.0)
    zh = dome_z(th)
    L.ring_solid(mb, 0.0, 0.0, zh, 110.0, 121.8, 5.0, 64, "mega_trim", mat_in="mega_dark",
                 mat_top="mega_trim", mat_bot="mega_dark", utile=32.0, vtile=40.0,
                 uoff=0.21, voff=0.11)
    # glowing amber collar nested around the ring (solids interpenetrate; offsets >= 0.8 m)
    L.ring_solid(mb, 0.0, 0.0, zh + 4.2, 111.0, 122.8, 1.6, 64, "neon_amber", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark", utile=32.0, vtile=40.0,
                 uoff=0.31, voff=0.17)
    return zh


# ════════════════════════════════════════════════════════════════════════════════════
# 4. LANTERN RING + CROWN + SPIRE (top of dome)
# ════════════════════════════════════════════════════════════════════════════════════
def build_lantern(mb):
    # drum lathe (sits over the dome oculus, base sunk inside the dome)
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    add(48.0, 241.0, None)
    add(48.0, 248.6, "mega_hull")
    add(50.2, 250.2, "mega_trim")
    add(50.2, 253.6, "neon_cyan")
    add(48.0, 254.4, "mega_steel")
    add(48.0, 260.4, "mega_windows")
    add(50.6, 261.2, "mega_hull")
    add(50.6, 264.0, "mega_trim")
    add(44.0, 265.0, "mega_dark")
    L.lathe(mb, 0.0, 0.0, 0.0, P, 48, M, cap_bot=True, bot_mat="mega_dark",
            cap_top=True, top_mat="mega_dark", utile=32.0, vtile=40.0, uoff=0.55, voff=0.09)

    # crown ring A (steel) + amber glow collar
    L.ring_solid(mb, 0.0, 0.0, 264.3, 37.0, 46.0, 3.6, 32, "mega_trim", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark", utile=32.0, vtile=40.0,
                 uoff=0.61, voff=0.13)
    L.ring_solid(mb, 0.0, 0.0, 265.4, 45.2, 47.4, 1.5, 32, "neon_amber", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark", utile=32.0, vtile=40.0,
                 uoff=0.67, voff=0.19)

    # 16 crown columns between ring A and ring B
    for k in range(16):
        a = TAU * (k + 0.5) / 16.0
        cx, cy = polar(42.0, a)
        L.box(mb, cx, cy, 272.5, 2.0, 2.0, 13.0, "mega_steel", mat_top="mega_trim",
              mat_bot="mega_dark", rotz=a, utile=24.0, vtile=32.0, uoff=0.1, voff=0.1)

    # crown ring B (top ring) with alternating lit top panels + red beacon finials
    L.ring_solid(mb, 0.0, 0.0, 277.2, 37.5, 45.8, 3.2, 32, "mega_trim", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark",
                 mat_top_fn=lambda j: ("neon_cyan" if j % 2 == 0 else "mega_trim"),
                 utile=32.0, vtile=40.0, uoff=0.71, voff=0.23)
    for k in range(8):
        a = TAU * (k + 0.5) / 8.0
        cx, cy = polar(41.7, a)
        beacon(mb, cx, cy, 281.0, 1.2, "neon_red", h=2.0)

    # central light core (glass + amber/cyan belts) rising into the spire
    CP, CM = [], []

    def cadd(r, z, mat):
        if CP:
            CM.append(mat)
        CP.append((r, z))

    cadd(33.0, 264.4, None)
    cadd(31.0, 270.0, "mega_windows")
    cadd(30.2, 271.0, "neon_amber")
    cadd(28.5, 272.2, "mega_hull")
    cadd(27.5, 279.0, "mega_windows")
    cadd(26.5, 280.0, "neon_cyan")
    cadd(21.0, 281.2, "mega_hull")
    cadd(14.0, 288.0, "mega_steel")
    cadd(6.0, 295.0, "mega_steel")
    cadd(3.0, 298.0, "mega_steel")
    L.lathe(mb, 0.0, 0.0, 0.0, CP, 24, CM, cap_bot=True, bot_mat="mega_dark",
            cap_top=True, top_mat="mega_dark", utile=24.0, vtile=32.0, uoff=0.33, voff=0.07)

    # mast + crossbars + red beacons
    L.prism(mb, (0.0, 0.0, 295.0), (0.0, 0.0, 319.0), 2.3, 0.7, 12, "mega_steel",
            uoff=0.1, voff=0.1)
    for (zc, half) in ((309.0, 8.0), (313.5, 5.5)):
        L.prism(mb, (-half, 0.0, zc), (half, 0.0, zc), 0.55, 0.55, 6, "mega_steel",
                uoff=0.2, voff=0.1)
        beacon(mb, -half, 0.0, zc, 0.95, "neon_red", h=1.8)
        beacon(mb, half, 0.0, zc, 0.95, "neon_red", h=1.8)
    beacon(mb, 0.0, 0.0, 320.3, 1.7, "neon_red", h=3.0)


# ════════════════════════════════════════════════════════════════════════════════════
# 5. SUPPORT MEGATOWERS (4) + SKYBRIDGES
# ════════════════════════════════════════════════════════════════════════════════════
def inr(rv):
    return rv * math.cos(math.pi / 8.0)


def face_box(mb, tcx, tcy, face_ang, r_face, z0, z1, depth, width, mat, embed=0.7,
             utile=24.0, vtile=32.0, uoff=0.0, voff=0.0, mat_top=None, mat_bot=None):
    rc = r_face + depth * 0.5 - embed
    cx = tcx + rc * math.cos(face_ang)
    cy = tcy + rc * math.sin(face_ang)
    L.box(mb, cx, cy, 0.5 * (z0 + z1), depth, width, z1 - z0, mat,
          mat_top=mat_top or mat, mat_bot=mat_bot or mat, rotz=face_ang,
          utile=utile, vtile=vtile, uoff=uoff, voff=voff)


def build_tower(mb, az_deg, H, slotA, slotB, theta_b, tuv):
    az = math.radians(az_deg)
    tcx, tcy = polar(T_R, az)
    rot = az - math.pi / 8.0
    P, M = [], []

    def add(r, z, mat):
        if P:
            M.append(mat)
        P.append((r, z))

    z1 = 0.40 * H
    z2 = 0.655 * H
    z3 = 0.84 * H
    bA = 0.115 * H
    bB = 0.255 * H
    bC = 0.525 * H
    bD = 0.75 * H
    zp0 = z3 + 2.4
    zp1 = 0.875 * H
    zp2 = 0.925 * H

    add(24.0, -44.0, None)
    add(24.0, -10.0, "mega_dark")
    add(23.2, -3.0, "mega_hull")
    add(23.0, 1.2, "mega_trim")
    add(22.4, 2.6, "mega_steel")
    add(22.4, 4.6, "mega_dark")
    add(21.0, 5.6, "mega_trim")
    add(21.0, bA - 1.2, "mega_windows")
    add(22.2, bA - 0.9, "mega_hull")
    add(22.2, bA + 0.8, slotA)
    add(21.0, bA + 1.1, "mega_hull")
    add(21.0, bB - 1.8, "mega_windows")
    add(22.3, bB - 1.5, "mega_hull")
    add(22.3, bB + 0.6, "mega_trim")
    add(21.0, bB + 1.1, "mega_hull")
    add(21.0, z1, "mega_windows")
    add(23.8, z1 + 1.2, "mega_hull")
    add(24.1, z1 + 3.0, "mega_trim")
    add(18.6, z1 + 3.8, "mega_dark")
    add(18.6, z1 + 4.4, "mega_dark")
    add(18.4, z1 + 5.2, "mega_hull")
    add(18.4, bC - 1.0, "mega_windows")
    add(19.6, bC - 0.7, "mega_hull")
    add(19.6, bC + 0.8, slotB)
    add(18.4, bC + 1.1, "mega_hull")
    add(18.4, z2, "mega_windows")
    add(21.0, z2 + 1.0, "mega_hull")
    add(21.3, z2 + 2.8, "mega_trim")
    add(16.2, z2 + 3.6, "mega_dark")
    add(16.2, z2 + 4.2, "mega_dark")
    add(16.0, z2 + 4.9, "mega_hull")
    add(16.0, bD - 0.9, "mega_windows")
    add(17.3, bD - 0.6, "mega_hull")
    add(17.3, bD + 0.6, slotA)
    add(16.0, bD + 0.9, "mega_hull")
    add(16.0, z3, "mega_windows")
    add(16.0, zp0 - 0.4, "mega_windows")
    add(20.8, zp0, "mega_hull")
    add(20.8, zp1 - 0.6, "mega_windows")
    add(20.8, zp1, "mega_hull")
    add(22.0, zp1 + 0.7, "mega_trim")
    add(22.0, zp2 - 0.8, "mega_trim")
    add(16.8, zp2, "mega_dark")
    add(13.0, 0.955 * H, "mega_hull")
    add(9.0, 0.985 * H, "mega_steel")
    add(4.5, H, "mega_steel")

    def tw_mat(k, j):
        m = M[k]
        if m == "mega_windows" and j in (1, 5):
            return "mega_dark"
        return m

    L.lathe(mb, tcx, tcy, 0.0, P, 8, M, mat_fn=tw_mat, rot=rot, cap_top=True,
            top_mat="mega_steel", cap_bot=True, bot_mat="mega_dark",
            utile=tuv["utile"], vtile=tuv["vtile"], uoff=tuv["uoff"], voff=tuv["voff"])

    # 4 vertical neon slots per tier (faces k=0,2,4,6 -> slotA, slotB, slotA, slotB)
    tiers = [
        (inr(21.0), 7.6, z1 - 1.8, 1.4, 2.6),
        (inr(18.4), z1 + 7.0, z2 - 1.8, 1.4, 2.4),
        (inr(16.0), z2 + 6.6, z3 - 1.8, 1.4, 2.2),
        (inr(20.8), zp0 + 1.6, zp1 - 1.6, 1.3, 2.0),
    ]
    for (rf, z0, z1s, dep, wid) in tiers:
        for k, mat in ((0, slotA), (2, slotB), (6, slotB)):
            fa = az + k * math.pi / 4.0
            face_box(mb, tcx, tcy, fa, rf, z0, z1s, dep, wid, mat, embed=0.8,
                     utile=24.0, vtile=32.0, uoff=tuv["uoff"] + 0.15, voff=tuv["voff"] + 0.1)

    # 4 diagonal buttress fins on the lower shaft
    for k in (1, 3, 5, 7):
        fa = az + k * math.pi / 4.0
        rc = inr(21.0) + 0.9
        cx = tcx + rc * math.cos(fa)
        cy = tcy + rc * math.sin(fa)
        L.box(mb, cx, cy, 0.5 * (4.0 + z1 + 0.8), 3.4, 3.2, z1 + 0.8 - 4.0, "mega_steel",
              mat_top="mega_trim", mat_bot="mega_dark", rotz=fa,
              utile=24.0, vtile=32.0, uoff=tuv["uoff"] + 0.3, voff=tuv["voff"] + 0.2)

    # crown halo ring around the roof deck
    L.ring_solid(mb, tcx, tcy, zp2 + 0.8, 12.0, 19.0, 2.4, 16, "mega_trim", mat_in="mega_dark",
                 mat_top="mega_dark", mat_bot="mega_dark",
                 mat_top_fn=lambda j: (slotA if j % 2 == 0 else "mega_dark"),
                 utile=24.0, vtile=32.0, uoff=tuv["uoff"] + 0.1, voff=tuv["voff"] + 0.1)

    # antennas: 2 octagonal-round masts (n=12) + crossbar + red beacons
    tx, ty = -math.sin(az), math.cos(az)
    m1 = (tcx + tx * 4.6, tcy + ty * 4.6)
    m2 = (tcx - tx * 6.2, tcy - ty * 6.2)
    L.prism(mb, (m1[0], m1[1], H - 4.0), (m1[0], m1[1], H + 17.0), 2.3, 0.75, 12,
            "mega_steel", uoff=0.1, voff=0.1)
    L.prism(mb, (m2[0], m2[1], H - 4.0), (m2[0], m2[1], H + 9.5), 1.8, 0.6, 12,
            "mega_steel", uoff=0.2, voff=0.1)
    zc = H + 11.2
    L.prism(mb, (m1[0] - tx * 8.0, m1[1] - ty * 8.0, zc), (m1[0] + tx * 8.0, m1[1] + ty * 8.0, zc),
            0.55, 0.55, 6, "mega_steel", uoff=0.3, voff=0.1)
    beacon(mb, m1[0] - tx * 8.0, m1[1] - ty * 8.0, zc, 0.95, "neon_red", h=1.8)
    beacon(mb, m1[0] + tx * 8.0, m1[1] + ty * 8.0, zc, 0.95, "neon_red", h=1.8)
    beacon(mb, m1[0], m1[1], H + 18.4, 1.55, "neon_red", h=2.8)
    beacon(mb, m2[0], m2[1], H + 10.9, 1.15, "neon_red", h=2.2)

    # skybridge from tower inner face to the dome at theta_b
    build_skybridge(mb, az, theta_b, slotA, tuv, H)
    return dict(az_deg=az_deg, H=H, top=round(H + 21.2, 1))


def tower_rv_at(H, z):
    """Circumradius of the tower shaft envelope at height z (max flare in cornice zones)."""
    z1 = 0.40 * H
    z2 = 0.655 * H
    if z < z1:
        return 21.0
    if z < z1 + 5.2:
        return 21.3
    if z < z2:
        return 18.4
    if z < z2 + 4.9:
        return 21.3
    return 16.0


def build_skybridge(mb, az, theta_b, slot_glow, tuv, H):
    th = math.radians(theta_b)
    z_b = dome_z(th)
    r_d = dome_r(th)
    r_in = T_R - inr(tower_rv_at(H, z_b))   # tower inner face at bridge height
    r_lo = r_d - 4.0
    r_hi = r_in + 3.0
    Lb = r_hi - r_lo
    r_mid = 0.5 * (r_hi + r_lo)
    ca, sa = math.cos(az), math.sin(az)

    def pt(r, t=0.0, z=0.0):
        return (r * ca - t * sa, r * sa + t * ca, z)

    cx, cy, _ = pt(r_mid)
    # enclosed window gallery (core): z_b-1.55 .. z_b+1.65, width 6.4
    L.box(mb, cx, cy, z_b + 0.05, Lb, 6.4, 3.2, "mega_windows", mat_top="mega_hull",
          mat_bot="mega_hull", rotz=az, utile=16.0, vtile=16.0,
          uoff=tuv["uoff"] + 0.05, voff=tuv["voff"] + 0.05)
    # deck: z_b-2.85 .. z_b-1.05, width 8.6, length Lb+1.2
    L.box(mb, cx, cy, z_b - 1.95, Lb + 1.2, 8.6, 1.8, "mega_hull", mat_top="mega_trim",
          mat_bot="mega_dark", rotz=az, utile=24.0, vtile=32.0,
          uoff=tuv["uoff"] + 0.2, voff=tuv["voff"] + 0.15)
    # roof: z_b+1.15 .. z_b+2.95, width 9.4, length Lb-1.0
    L.box(mb, cx, cy, z_b + 2.05, Lb - 1.0, 9.4, 1.8, "mega_trim", mat_top="mega_trim",
          mat_bot="mega_dark", rotz=az, utile=24.0, vtile=32.0,
          uoff=tuv["uoff"] + 0.35, voff=tuv["voff"] + 0.25)
    # rooftop light spine: z_b+2.35 .. z_b+3.55, width 2.8, length Lb-2.0
    L.box(mb, cx, cy, z_b + 2.95, Lb - 2.0, 2.8, 1.2, slot_glow, mat_top=slot_glow,
          mat_bot=slot_glow, rotz=az, utile=24.0, vtile=32.0,
          uoff=tuv["uoff"] + 0.5, voff=tuv["voff"] + 0.35)
    # 2 diagonal braces from the tower shaft to the deck underside
    for tside in (-2.6, 2.6):
        p0 = pt(r_in - 1.6, tside, z_b - 22.0)
        p1 = pt(r_in - 0.36 * Lb, tside, z_b - 2.25)
        L.prism(mb, p0, p1, 1.15, 0.85, 4, "mega_steel", phase=math.pi / 4.0,
                uoff=0.2, voff=0.1)


# ════════════════════════════════════════════════════════════════════════════════════
# 6. ENTRANCE PORTALS (cardinal directions)
# ════════════════════════════════════════════════════════════════════════════════════
def build_entrance(mb, az_deg):
    az = math.radians(az_deg)
    ca, sa = math.cos(az), math.sin(az)
    U = dict(utile=32.0, vtile=40.0, uoff=0.15, voff=0.08)

    def R(r, t, z):
        return (r * ca - t * sa, r * sa + t * ca, z)

    # main portal body: r 175..188, z 0..26
    x, y, _ = R(181.5, 0.0, 0.0)
    L.box(mb, x, y, 13.0, 13.0, 32.0, 26.0, "mega_hull", mat_top="mega_trim",
          mat_bot="mega_dark", rotz=az, **U)
    # glowing door core: r 187.3..190.3, z 2..20
    x, y, _ = R(188.8, 0.0, 0.0)
    L.box(mb, x, y, 11.0, 3.0, 22.0, 18.0, "neon_amber", mat_top="neon_amber",
          mat_bot="neon_amber", rotz=az, **U)
    # 2 dark mullions in front of the core (z 3..19)
    for ts in (-5.0, 5.0):
        x, y, _ = R(190.6, ts, 0.0)
        L.box(mb, x, y, 11.0, 1.4, 1.2, 16.0, "mega_dark", mat_top="mega_dark",
              mat_bot="mega_dark", rotz=az, **U)
    # canopy: r 177..195, z 25.2..27.4, 38 wide
    x, y, _ = R(186.0, 0.0, 0.0)
    L.box(mb, x, y, 26.3, 18.0, 38.0, 2.2, "mega_trim", mat_top="mega_trim",
          mat_bot="mega_dark", rotz=az, **U)
    # cyan canopy glow rim: r 194.3..195.9, z 26.0..26.9, 36 wide
    x, y, _ = R(195.1, 0.0, 0.0)
    L.box(mb, x, y, 26.45, 1.6, 36.0, 0.9, "neon_cyan", mat_top="neon_cyan",
          mat_bot="neon_cyan", rotz=az, **U)
    # 2 side pylons: tangential +-18.4, r 180..194, z -1..30
    for ts in (-18.4, 18.4):
        x, y, _ = R(187.0, ts, 0.0)
        L.box(mb, x, y, 14.5, 14.0, 3.2, 31.0, "mega_steel", mat_top="mega_trim",
              mat_bot="mega_dark", rotz=az, **U)
        # pylon amber cap light
        x, y, _ = R(187.0, ts, 0.0)
        L.box(mb, x, y, 29.9, 9.0, 1.6, 1.2, "neon_amber", mat_top="neon_amber",
              mat_bot="neon_amber", rotz=az, **U)
        # pylon cyan vertical light strip on the front face (embed 0.8 / protrude 0.8)
        x, y, _ = R(194.0, ts, 0.0)
        L.box(mb, x, y, 15.6, 1.6, 1.6, 22.0, "neon_cyan", mat_top="neon_cyan",
              mat_bot="neon_cyan", rotz=az, **U)
    # 3 steps (radial spans / z ranges staggered, bottoms differ by 0.5)
    steps = [
        (192.45, 10.1, 30.0, -1.0, 1.2),
        (191.15, 8.7, 28.0, -1.5, 2.4),
        (189.85, 7.3, 26.0, -2.0, 3.6),
    ]
    for (rc, sx, sy, zb, zt) in steps:
        x, y, _ = R(rc, 0.0, 0.0)
        L.box(mb, x, y, 0.5 * (zb + zt), sx, sy, zt - zb, "mega_dark", mat_top="mega_trim",
              mat_bot="mega_dark", rotz=az, **U)


# ════════════════════════════════════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════════════════════════════════════
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L.build_materials(WIN)
    mb = L.MB()
    mb_ref[0] = mb

    f0, v0 = mb.tris(), len(mb.v); build_podium(mb); mark("podium", f0, v0)
    f0, v0 = mb.tris(), len(mb.v); build_dome_shell(mb); mark("dome_shell", f0, v0)
    f0, v0 = mb.tris(), len(mb.v); build_ribs(mb); mark("ribs", f0, v0)
    f0, v0 = mb.tris(), len(mb.v); zh = build_halo_ring(mb); mark("halo_ring", f0, v0)
    f0, v0 = mb.tris(), len(mb.v); build_lantern(mb); mark("lantern", f0, v0)
    f0, v0 = mb.tris(), len(mb.v)
    tower_infos = []
    for i, (azd, H, sa, sb, thb) in enumerate(TOWERS):
        tuv = dict(utile=24.0 + 2.0 * (i % 2), vtile=34.0 + 2.0 * ((i // 2) % 2),
                   uoff=0.11 + 0.07 * i, voff=0.05 + 0.03 * i)
        tower_infos.append(build_tower(mb, azd, H, sa, sb, thb, tuv))
    mark("towers+bridges", f0, v0)
    f0, v0 = mb.tris(), len(mb.v)
    for azd in ENTRANCE_AZ:
        build_entrance(mb, azd)
    mark("entrances", f0, v0)

    # ── build-time checks ────────────────────────────────────────────────────────────
    vols = L.signed_volumes(mb)
    bad = [v for v in vols if v[2] <= 0.0]
    if bad:
        raise RuntimeError("non-positive shell volumes: %s" % (bad[:10],))
    print("STADIUM_SHELLS components=%d min_vol=%.3f" % (len(vols), min(v[2] for v in vols)))
    if os.environ.get("RSB_DBG"):
        bb = mb.bbox()
        sz = max(bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2])
        hits = L.check_coplanar(mb, size=sz)
        print("DBG size=%.2f tol=%.3f" % (sz, sz * 0.0008))
        print("DBG coplanar hits=%d" % len(hits))
        for h in hits[:25]:
            print("   copl", h)
        iso, nsh = L.count_nonisecting_shells(mb)
        print("DBG isolated=%d / %d shells" % (len(iso), nsh))
        for it in iso[:15]:
            print("   iso", it)

    name = "stadium_assembly"
    ob = L.to_object(name, mb)
    glb = os.path.join(OUT, "mega_stadium.glb")
    L.export_glb(glb)

    bbox = mb.bbox()
    top = max(bbox[5], 0.0)

    def g(r, az_deg, y):
        """Blender polar (radius, azimuth ccw from +X, height) -> glTF (x, y, z)."""
        a = math.radians(az_deg)
        return [round(r * math.cos(a), 2), round(y, 2), round(-r * math.sin(a), 2)]

    tw_anchors = []
    for (azd, H, sa, sb, thb) in TOWERS:
        th = math.radians(thb)
        z_b = dome_z(th)
        r_in = T_R - inr(tower_rv_at(H, z_b))
        tw_anchors.append(dict(
            az_deg_blender=azd,
            az_deg_gltf=round((360.0 - azd) % 360.0, 1),
            xz_gltf=g(T_R, azd, 0.0)[0::2],
            roof_top_gltf=g(T_R, azd, H),
            mast_top_gltf=g(T_R, azd, round(H + 21.2, 2)),
            bridge_gltf=dict(y=round(z_b, 2), r_low=round(dome_r(th) - 4.0, 2),
                             r_high=round(r_in + 3.0, 2), az_deg_gltf=round((360.0 - azd) % 360.0, 1))))
    halo_th = math.radians(44.0)
    man = dict(asset="mega_stadium", node=name, seed=SEED,
               note="glTF Y-up, origin = stadium centre, ground y=0, foundations y=-45. "
                    "Single node stadium_assembly. glTF (x,y,z) = Blender (x,z,-y); "
                    "glTF azimuth = atan2(z,x) (0 deg=+X, 90 deg=+Z); Blender azimuth = -glTF azimuth.",
               bbox=dict(min=[round(v, 3) for v in bbox[:3]], max=[round(v, 3) for v in bbox[3:]]),
               footprint=dict(foundation_skirt_r=188.0, podium_r=180.0, tower_plinth_outer_r=194.2,
                              entrance_step_outer_r=197.5, overall_r=197.5, diameter=395.0),
               height=dict(total_top=round(top, 2), tower_roofs=[260.0, 305.0, 345.0, 380.0],
                           dome_apex_oculus=round(dome_z(DOME_TMAX), 2), lantern_spire_top=323.3,
                           halo_ring_y=round(dome_z(halo_th), 2)),
               dome=dict(diameter=2 * DOME_R0, ribs=RIB_N, shell_segments=DOME_N,
                         spring_y=DOME_Z0, apex_oculus_y=round(dome_z(DOME_TMAX), 2)),
               podium=dict(diameter=2 * POD_R, tiers=3,
                           gallery_deck_y=42.2, gallery_rail_y=44.2,
                           cornice_top_y=62.0),
               towers=tower_infos,
               anchors_gltf=dict(
                   lantern_spire=[0.0, 323.3, 0.0],
                   dome_halo_ring=[0.0, round(dome_z(halo_th), 2), 0.0],
                   towers=tw_anchors,
                   entrances=[dict(az_deg_gltf=round((360.0 - a) % 360.0, 1),
                                   xz_gltf=g(190.0, a, 0.0)[0::2], top_y=30.5) for a in ENTRANCE_AZ],
               ),
               sections=[dict(name=n, tris=t, build_verts=v) for (n, t, v) in SECTIONS],
               totals=dict(tris=mb.tris(), build_verts=len(mb.v), shells=len(vols),
                           materials=sorted(set(mb.fm))))
    with open(os.path.join(OUT, "stadium_manifest.json"), "w") as f:
        json.dump(man, f, indent=1)
    print("STADIUM_DONE node=%s tris=%d build_verts=%d shells=%d bbox=%s" % (
        name, mb.tris(), len(mb.v), len(vols), [round(v, 1) for v in bbox]))
    for (n, t, v) in SECTIONS:
        print("  section %-16s tris=%5d build_verts=%5d" % (n, t, v))


if __name__ == "__main__":
    main()
