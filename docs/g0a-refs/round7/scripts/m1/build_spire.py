#!/usr/bin/env python3
# build_spire.py — m1 WP: orbital-elevator "通天塔" mega_spire.glb
# Deterministic procedural Blender builder (Blender 5.2).  Run:
#   .scratch/blender/squashfs-root/AppRun --background --python <this> [-- out.glb]
# Nodes: spire_base, spire_shaft, spire_crown, spire_tether, spire_climber_1..3
import bpy, math, os, sys

TAU = math.tau
UV_M = 24.0
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(os.path.dirname(HERE), "out")
TEXPATH = os.path.join(HERE, "tex", "mega_windows.png")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(OUTDIR, "mega_spire.glb")

# ─────────────────────────── small vector helpers ───────────────────────────
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(vdot(a, a))
def vnorm(a):
    l = vlen(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 0 else (0.0, 0.0, 1.0)

# ─────────────────────────── mesh accumulator ───────────────────────────
class Mesh:
    def __init__(self, name):
        self.name = name
        self.V = []
        self.F = []   # (idx tuple, mat, smooth, uvs)

    def vert(self, p):
        self.V.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.V) - 1

    def face(self, idx, mat, smooth, uvs):
        self.F.append((tuple(idx), mat, bool(smooth), tuple(uvs)))

def planar_uv(pts, uv_m=UV_M):
    """box projection in metres from the face normal"""
    if len(pts) < 3:
        return [(0.0, 0.0)] * len(pts)
    n = vcross(vsub(pts[1], pts[0]), vsub(pts[2], pts[0]))
    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
    if az >= ax and az >= ay:
        return [(p[0] / uv_m, p[1] / uv_m) for p in pts]
    if ax >= ay:
        return [(p[1] / uv_m, p[2] / uv_m) for p in pts]
    return [(p[0] / uv_m, p[2] / uv_m) for p in pts]

def emit_poly(M, pts, mat, smooth=False, uv_m=UV_M, uvs=None):
    if uvs is None:
        uvs = planar_uv(pts, uv_m)
    idx = [M.vert(p) for p in pts]
    M.face(idx, mat, smooth, uvs)

# ─────────────────────────── lathe / ring ───────────────────────────
def lathe(M, profile, segs, mats, cap_bot=None, cap_top=None, phase=0.0, v_off=0.0,
          tf=None, uv_m=UV_M):
    """revolve profile [(r,z)...] bottom->top around local Z; mats list per band (or str)."""
    n = len(profile)
    rings = []
    for (r, z) in profile:
        ring = []
        for i in range(segs):
            a = phase + i / segs * TAU
            p = (r * math.cos(a), r * math.sin(a), z)
            if tf:
                p = tf(p)
            ring.append(M.vert(p))
        rings.append(ring)
    for k in range(n - 1):
        r0, z0 = profile[k]
        r1, z1 = profile[k + 1]
        mat = mats[k] if isinstance(mats, (list, tuple)) else mats
        sm = abs(z1 - z0) > 1.05 * abs(r1 - r0)
        rm = 0.5 * (r0 + r1)
        urep = max(1, int(round(TAU * rm / uv_m)))
        v0 = z0 / uv_m + v_off
        v1 = z1 / uv_m + v_off
        for i in range(segs):
            a = rings[k][i]; b = rings[k][(i + 1) % segs]
            c = rings[k + 1][(i + 1) % segs]; d = rings[k + 1][i]
            u0 = i / segs * urep; u1 = (i + 1) / segs * urep
            M.face((a, b, c, d), mat, sm, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    if cap_bot:
        r0, z0 = profile[0]
        ring = list(reversed(rings[0]))
        uvs = []
        for i in reversed(range(segs)):
            a = phase + i / segs * TAU
            uvs.append((r0 * math.cos(a) / uv_m, r0 * math.sin(a) / uv_m))
        M.face(ring, cap_bot, False, uvs)
    if cap_top:
        r1, z1 = profile[-1]
        ring = list(rings[-1])
        uvs = []
        for i in range(segs):
            a = phase + i / segs * TAU
            uvs.append((r1 * math.cos(a) / uv_m, r1 * math.sin(a) / uv_m))
        M.face(ring, cap_top, False, uvs)

def ring_lathe(M, prof, segs, mats, phase=0.0, v_off=0.0, tf=None, uv_m=UV_M):
    """closed cross-section prof [(r,z)...] traversed clockwise in (r,z)."""
    n = len(prof)
    rings = []
    for (r, z) in prof:
        ring = []
        for i in range(segs):
            a = phase + i / segs * TAU
            p = (r * math.cos(a), r * math.sin(a), z)
            if tf:
                p = tf(p)
            ring.append(M.vert(p))
        rings.append(ring)
    for k in range(n):
        k2 = (k + 1) % n
        r0, z0 = prof[k]; r1, z1 = prof[k2]
        mat = mats[k] if isinstance(mats, (list, tuple)) else mats
        sm = abs(z1 - z0) > 1.05 * abs(r1 - r0)
        rm = 0.5 * (r0 + r1)
        urep = max(1, int(round(TAU * rm / uv_m)))
        v0 = z0 / uv_m + v_off; v1 = z1 / uv_m + v_off
        for i in range(segs):
            a = rings[k][i]; b = rings[k][(i + 1) % segs]
            c = rings[k2][(i + 1) % segs]; d = rings[k2][i]
            u0 = i / segs * urep; u1 = (i + 1) / segs * urep
            M.face((a, b, c, d), mat, sm, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

# ─────────────────────────── boxes / beams / fins ───────────────────────────
def obox(M, c, e1, e2, e3, hx, hy, hz, mat, smooth=False, uv_m=UV_M):
    def P(a, b, d):
        return vadd(c, vadd(vmul(e1, a * hx), vadd(vmul(e2, b * hy), vmul(e3, d * hz))))
    V = [P(-1, -1, -1), P(1, -1, -1), P(1, 1, -1), P(-1, 1, -1),
         P(-1, -1, 1), P(1, -1, 1), P(1, 1, 1), P(-1, 1, 1)]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for q in quads:
        pts = [V[i] for i in q]
        emit_poly(M, pts, mat, smooth, uv_m)

def zbox(M, center, sx, sy, sz, mat, rz=0.0, uv_m=UV_M):
    """box centered at `center` (z up), yawed rz about Z. sx along local x, sy local y, sz z."""
    e1 = (math.cos(rz), math.sin(rz), 0.0)
    e2 = (-math.sin(rz), math.cos(rz), 0.0)
    obox(M, center, e1, e2, (0.0, 0.0, 1.0), sx * 0.5, sy * 0.5, sz * 0.5, mat, False, uv_m)

def polar_box(M, theta, r_c, t_c, z_c, s_r, s_t, s_z, mat, uv_m=UV_M):
    """box in the radial frame at angle theta: center at radius r_c, tangential t_c, height z_c"""
    n = (math.cos(theta), math.sin(theta), 0.0)
    t = (-math.sin(theta), math.cos(theta), 0.0)
    c = vadd(vmul(n, r_c), vadd(vmul(t, t_c), (0.0, 0.0, z_c)))
    obox(M, c, n, t, (0.0, 0.0, 1.0), s_r * 0.5, s_t * 0.5, s_z * 0.5, mat, False, uv_m)

def beam(M, p0, p1, w0, d0, w1, d1, mat, uv_m=UV_M):
    t = vnorm(vsub(p1, p0))
    ref = (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(ref, t))
    v = vcross(t, u)
    def C(p, w, d, su, sv):
        return vadd(p, vadd(vmul(u, su * w * 0.5), vmul(v, sv * d * 0.5)))
    c00 = C(p0, w0, d0, -1, -1); c10 = C(p0, w0, d0, 1, -1); c11 = C(p0, w0, d0, 1, 1); c01 = C(p0, w0, d0, -1, 1)
    d00 = C(p1, w1, d1, -1, -1); d10 = C(p1, w1, d1, 1, -1); d11 = C(p1, w1, d1, 1, 1); d01 = C(p1, w1, d1, -1, 1)
    faces = [(c00, c01, c11, c10), (d00, d10, d11, d01),
             (c00, c10, d10, d00), (c10, c11, d11, d10), (c11, c01, d01, d11), (c01, c00, d00, d01)]
    for f in faces:
        emit_poly(M, f, mat, False, uv_m)

def fin(M, theta, z0, z1, d0, d1, w0, w1, out0, out1, mat, uv_m=UV_M, inward=False):
    """triangular ridge fin rooted flush on a flat facet (facet centre direction theta, plane
    distance d0/d1 at z0/z1).  inward=True builds an inward-protruding gusset instead."""
    n = (math.cos(theta), math.sin(theta), 0.0)
    t = (-math.sin(theta), math.cos(theta), 0.0)
    def P(d, w, z): return (d * n[0] + w * t[0], d * n[1] + w * t[1], z)
    v0 = P(d0, -w0, z0); v1 = P(d0, w0, z0); v2 = P(d0 + out0, 0.0, z0)
    v3 = P(d1, -w1, z1); v4 = P(d1, w1, z1); v5 = P(d1 + out1, 0.0, z1)
    tris = [[v0, v1, v2], [v3, v5, v4], [v0, v3, v4, v1], [v0, v2, v5, v3], [v1, v4, v5, v2]]
    if inward:
        tris = [list(reversed(q)) for q in tris]
    for q in tris:
        emit_poly(M, q, mat, False, uv_m)

def radial_flush_beam(M, theta, zs, d_start, ze, d_end, w0, d0, w1, d1, mat, uv_m=UV_M):
    """beam from a vertical/facet plane at distance d_start (at zs) to a facet plane at distance
    d_end (at ze); the start-cap edge (+v) and end-cap edge (+v) are tuned to lie exactly on
    those planes (so the auditor sees zero gap)."""
    n = (math.cos(theta), math.sin(theta), 0.0)
    r0 = d_start; r1 = d_end
    for _ in range(4):
        p0 = vadd(vmul(n, r0), (0.0, 0.0, zs))
        p1 = vadd(vmul(n, r1), (0.0, 0.0, ze))
        t = vnorm(vsub(p1, p0))
        dr = r1 - r0; dz = ze - zs; L = math.hypot(dr, dz)
        r0n = d_start + (d0 * 0.5) * (dz / L)
        r1n = d_end + (d1 * 0.5) * (dz / L)
        if abs(r0n - r0) < 1e-12 and abs(r1n - r1) < 1e-12:
            break
        r0, r1 = r0n, r1n
    p0 = vadd(vmul(n, r0), (0.0, 0.0, zs))
    p1 = vadd(vmul(n, r1), (0.0, 0.0, ze))
    t = vnorm(vsub(p1, p0))
    # basis matching beam(): u = ref x t (tangential), v = t x u
    ref = (0.0, 0.0, 1.0) if abs(t[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(ref, t))
    v = vcross(t, u)
    beam(M, p0, p1, w0, d0, w1, d1, mat, uv_m)
    return p0, p1, t, u, v

# ─────────────────────────── palette / materials ───────────────────────────
PALETTE = {
    'mega_dark':    dict(color=(0.015, 0.016, 0.022), metal=0.35, rough=0.55),
    'mega_steel':   dict(color=(0.075, 0.085, 0.110), metal=0.85, rough=0.32),
    'mega_hull':    dict(color=(0.160, 0.170, 0.200), metal=0.25, rough=0.68),
    'mega_glass':   dict(color=(0.010, 0.020, 0.045), metal=0.10, rough=0.12),
    'mega_trim':    dict(color=(0.300, 0.320, 0.360), metal=0.70, rough=0.40),
    'mega_windows': dict(color=(0.010, 0.012, 0.018), metal=0.15, rough=0.28, tex=True, estr=2.6),
    'neon_cyan':    dict(color=(0.02, 0.02, 0.02), emis=(0.05, 0.92, 1.00), estr=5.0, rough=0.4, metal=0.0),
    'neon_magenta': dict(color=(0.02, 0.02, 0.02), emis=(1.00, 0.08, 0.62), estr=5.0, rough=0.4, metal=0.0),
    'neon_amber':   dict(color=(0.02, 0.02, 0.02), emis=(1.00, 0.42, 0.05), estr=4.5, rough=0.4, metal=0.0),
    'neon_red':     dict(color=(0.02, 0.02, 0.02), emis=(1.00, 0.05, 0.03), estr=6.0, rough=0.4, metal=0.0),
}

# ─────────────────────────── spire geometry constants ───────────────────────────
# tiers: (z0, z1, r_wall_bottom, r_wall_top, neon_rim)
TIERS = [
    (8.0, 42.0, 82.5, 77.5, 'neon_cyan'),
    (42.0, 75.0, 66.5, 62.5, 'neon_magenta'),
    (75.0, 105.0, 53.5, 50.0, 'neon_amber'),
    (105.0, 133.0, 42.0, 39.0, 'neon_cyan'),
    (133.0, 160.0, 32.0, 29.5, 'neon_magenta'),
]
TIER_SEGS = 32
# shaft stages
ZS = [160.0, 240.0, 315.0, 385.0, 450.0, 510.0, 565.0, 615.0, 660.0, 700.0]
RS = [30.0, 27.4, 24.9, 22.5, 20.2, 18.0, 15.9, 13.9, 12.0, 10.2]
SHAFT_SEGS = 16
COS16 = math.cos(math.pi / SHAFT_SEGS)
SIN16 = math.sin(math.pi / SHAFT_SEGS)

def Rz(z):
    if z <= ZS[0]: return RS[0]
    if z >= ZS[-1]: return RS[-1]
    for s in range(len(ZS) - 1):
        if ZS[s] <= z <= ZS[s + 1]:
            t = (z - ZS[s]) / (ZS[s + 1] - ZS[s])
            return RS[s] + (RS[s + 1] - RS[s]) * t
    return RS[-1]

def shaft_stage_of(z):
    for s in range(len(ZS) - 1):
        if ZS[s] <= z <= ZS[s + 1]:
            return s
    return len(ZS) - 2

def stage_zs_za_zb(s):
    z0, z1 = ZS[s], ZS[s + 1]
    zs = z0 if s == 0 else z0 + 1.4
    za = zs + 0.26 * (z1 - 3.9 - zs)
    zb = zs + 0.70 * (z1 - 3.9 - zs)
    return zs, za, zb

TETH_Z0, TETH_Z1 = 900.0, 2600.0
def tether_r(z):
    return 1.90 - 0.90 * (z - TETH_Z0) / (TETH_Z1 - TETH_Z0)

# ═══════════════════════════ spire_base ═══════════════════════════
def build_base():
    M = Mesh('spire_base')
    # 1. buried skirt plinth (32-gon)
    lathe(M, [(95.0, -40.0), (95.0, -3.0), (93.5, 3.0), (90.5, 8.0)], 32,
          ['mega_dark', 'mega_steel', 'mega_trim'], cap_bot='mega_dark', cap_top='mega_hull')
    # 2. five stepped arcade tiers
    for (z0, z1, r0, r1, ncol) in TIERS:
        h = z1 - z0
        zc = z0 + 3.4
        zt = z1 - 3.8
        def rw(z, z0=z0, z1=z1, r0=r0, r1=r1, zc=zc, zt=zt):
            t = (z - zc) / (zt - zc)
            return (r0 + 2.6) + (r1 - (r0 + 2.6)) * t
        za = z0 + 0.30 * h
        zb = z0 + 0.72 * h
        ins = 0.9
        prof = [
            ((r0 - 2.5) if z0 == 8.0 else (r0 - 0.5), z0),
            (r0 + 4.0, z0 + 2.6),
            (r0 + 2.6, zc),
            (rw(za), za),
            (rw(za + 0.8) - ins, za + 0.8),
            (rw(zb) - ins, zb),
            (rw(zb + 0.8), zb + 0.8),
            (r1, zt),
            (r1 + 4.0, z1 - 1.8),
            (r1 + 4.0, z1),
        ]
        mats = ['mega_steel', 'mega_trim', 'mega_dark', 'mega_steel', 'mega_windows',
                'mega_trim', 'mega_steel', 'mega_trim', ncol]
        v_off = 0.137 * (len(M.V) % 7)  # deterministic variety
        lathe(M, prof, TIER_SEGS, mats, cap_bot='mega_dark', cap_top='mega_dark', v_off=v_off)
        # 3. 16 buttress fins flush on the tier wall facets
        cosD = math.cos(math.pi / TIER_SEGS)
        zf0 = zc + 0.35
        zf1 = zt - 0.05
        for k in range(16):
            th = (2 * k + 0.5) * (TAU / TIER_SEGS)  # facet centre of face 2k
            d0 = cosD * rw(zf0)
            d1 = cosD * rw(zf1)
            fin(M, th, zf0, zf1, d0, d1, 2.3, 1.55, 4.0, 2.5, 'mega_steel')
    # 4. grand portals on T1 (cardinal) and T3 (diagonals)
    def portal(theta, z0, r_c, half_w, jamb_w, depth, h_open, lintel_h, neon):
        jamb_top = z0 + h_open + 2.0
        # jambs (bottom flush on the terrace cap plane)
        for s in (-1, 1):
            polar_box(M, theta, r_c, s * (half_w + jamb_w * 0.5), (z0 + jamb_top) * 0.5,
                      depth, jamb_w, jamb_top - z0, 'mega_steel')
        # lintel: bottom sunk 0.3 into the jambs, ends flush on the jamb outer faces
        tot_w = 2 * (half_w + jamb_w)
        l_bot = jamb_top - 0.2
        polar_box(M, theta, r_c, 0.0, l_bot + lintel_h * 0.5,
                  depth, tot_w, lintel_h, 'mega_trim')
        # glowing door panel (recessed inside, bottom flush on terrace cap)
        polar_box(M, theta, r_c - depth * 0.5 + 1.2, 0.0, z0 + (h_open + 1.0) * 0.5,
                  1.2, 2 * half_w - 0.4, h_open + 1.0, 'mega_windows')
        # neon crown bar resting flush on the lintel top (2.7 m tall: clears the 2.1 m coplanar band)
        polar_box(M, theta, r_c, 0.0, l_bot + lintel_h + 1.35,
                  depth * 0.62, tot_w * 0.92, 2.7, neon)
    for th_deg in (0.0, 90.0, 180.0, 270.0):
        portal(math.radians(th_deg), 8.0, 84.5, 6.2, 3.2, 7.0, 24.0, 4.2, 'neon_cyan')
    for th_deg in (45.0, 135.0, 225.0, 315.0):
        portal(math.radians(th_deg), 75.0, 56.0, 4.4, 2.3, 5.0, 15.0, 3.0, 'neon_magenta')
    # 5. terrace clutter on each setback terrace
    terr = [(42.0, 75.5), (75.0, 61.5), (105.0, 49.5), (133.0, 39.0)]
    for ti, (zt, rmid) in enumerate(terr):
        for j in range(8):
            th = math.radians(45.0 * j + 22.5 * ti)
            kind = j % 4
            if kind == 0:      # mech penthouse
                sx, sy, sz = (5.2, 3.6, 3.3) if ti < 2 else (4.0, 2.8, 2.6)
                zbox(M, (rmid * math.cos(th), rmid * math.sin(th), zt + sz * 0.5),
                     sx, sy, sz, 'mega_steel' if j % 8 == 0 else 'mega_hull', rz=th)
            elif kind == 1:    # vent stack
                hh = 6.0 if ti < 2 else 4.5
                cx, cy = rmid * math.cos(th), rmid * math.sin(th)
                lathe(M, [(1.25, zt), (1.25, zt + hh), (0.85, zt + hh + 0.5)], 8,
                      ['mega_steel', 'mega_trim'], cap_bot='mega_dark', cap_top='mega_dark',
                      tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
            elif kind == 2:    # glowing skylight strip
                zbox(M, (rmid * math.cos(th), rmid * math.sin(th), zt + 0.7),
                     6.2, 2.2, 1.4, 'mega_windows', rz=th)
            else:              # dish
                cx, cy = rmid * math.cos(th), rmid * math.sin(th)
                lathe(M, [(2.3, zt), (1.5, zt + 1.1), (0.6, zt + 1.9)], 8,
                      ['mega_trim', 'mega_dark'], cap_bot='mega_dark', cap_top='mega_trim',
                      tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    # T5 crown terrace small clutter
    for j in range(6):
        th = math.radians(60.0 * j + 15.0)
        rmid = 31.2
        if j % 2 == 0:
            zbox(M, (rmid * math.cos(th), rmid * math.sin(th), 160.0 + 0.8),
                 2.0, 1.5, 1.6, 'mega_hull', rz=th)
        else:
            cx, cy = rmid * math.cos(th), rmid * math.sin(th)
            lathe(M, [(0.62, 160.0), (0.62, 163.2), (0.45, 163.6)], 6,
                  ['mega_steel', 'mega_trim'], cap_bot='mega_dark', cap_top='mega_dark',
                  tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    # 6. plaza light bollards + service risers around the skirt
    for j in range(16):
        th = (2 * j + 1) * TAU / 32.0
        cx, cy = 89.88 * math.cos(th), 89.88 * math.sin(th)
        lathe(M, [(0.62, 8.0), (0.62, 10.3), (0.45, 12.2)], 6,
              ['mega_steel', 'neon_cyan' if j % 2 == 0 else 'neon_amber'],
              cap_bot='mega_dark', cap_top='mega_dark',
              tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    for j in range(4):
        th = math.radians(45.0 + 90.0 * j)
        polar_box(M, th, 88.4, 0.0, 8.0 + 3.5, 2.0, 2.0, 7.0, 'mega_steel')
        polar_box(M, th, 88.4, 0.0, 15.0 + 0.4, 1.6, 1.6, 0.8, 'mega_trim')
    return M

# ═══════════════════════════ spire_shaft ═══════════════════════════
def build_shaft():
    M = Mesh('spire_shaft')
    prof = [(RS[0], ZS[0])]
    mats = []
    for s in range(len(ZS) - 1):
        z0, z1 = ZS[s], ZS[s + 1]
        r0, r1 = RS[s], RS[s + 1]
        h = z1 - z0
        zs, za, zb = stage_zs_za_zb(s)
        if s > 0:
            prof.append((Rz(zs), zs)); mats.append('mega_dark')      # setback in
        prof.append((Rz(za), za)); mats.append('mega_dark')           # lower wall
        prof.append((Rz(za + 0.8) - 0.75, za + 0.8)); mats.append('mega_steel')
        prof.append((Rz(zb) - 0.75, zb)); mats.append('mega_windows')
        prof.append((Rz(zb + 0.8), zb + 0.8)); mats.append('mega_trim')
        prof.append((Rz(z1 - 3.9), z1 - 3.9)); mats.append('mega_steel')
        prof.append((r1 + 2.4, z1 - 2.3)); mats.append('mega_trim')   # collar flare
        prof.append((r1 + 2.4, z1 - 1.0)); mats.append('neon_cyan' if s % 2 == 0 else 'neon_magenta')
        prof.append((r1 + 1.8, z1)); mats.append('mega_steel')        # collar top
    lathe(M, prof, SHAFT_SEGS, mats, cap_bot='mega_dark', cap_top='mega_dark', v_off=0.31)
    # external counterweight pods on facet centres
    pod_prof = [(4.2, 0.0), (4.2, 2.2), (6.3, 3.4), (7.5, 6.2), (7.5, 12.0), (7.5, 17.0),
                (7.5, 19.0), (7.5, 21.2), (6.8, 24.5), (4.6, 28.5), (2.4, 32.0), (1.6, 35.0)]
    pod_mats = ['mega_steel', 'mega_trim', 'mega_dark', 'mega_hull', 'mega_windows', 'mega_steel',
                'neon_cyan', 'mega_trim', 'mega_dark', 'mega_steel', 'mega_dark']
    pods = [(250.5, 0, 1.0, 'neon_cyan'), (250.5, 8, 1.0, 'neon_magenta'),
            (301.0, 4, 1.0, 'neon_magenta'), (301.0, 12, 1.0, 'neon_cyan'),
            (437.5, 2, 0.85, 'neon_cyan'), (437.5, 10, 0.85, 'neon_magenta')]
    cuts = {}
    for (zc, k, sc, ncol) in pods:
        cuts.setdefault(k, []).append((zc - 4.35 * sc - 1.6, zc + 4.35 * sc + 1.6))
    # vertical neon fins on every facet, alternating cyan / magenta (split around pods)
    for s in range(len(ZS) - 1):
        z0, z1 = ZS[s], ZS[s + 1]
        zs, za, zb = stage_zs_za_zb(s)
        zf0 = zs + 0.15
        zf1 = z1 - 4.0
        sc = 0.72 + 0.28 * (Rz(zf0) / RS[0])
        for k in range(SHAFT_SEGS):
            th = (k + 0.5) * (TAU / SHAFT_SEGS)
            mat = 'neon_cyan' if k % 2 == 0 else 'neon_magenta'
            segs_z = [(zf0, zf1)]
            for (c0, c1) in cuts.get(k, []):
                nxt = []
                for (a, b) in segs_z:
                    if c0 <= a or c1 >= b:
                        nxt.append((a, b))
                    else:
                        if c0 - a > 2.0:
                            nxt.append((a, c0))
                        if b - c1 > 2.0:
                            nxt.append((c1, b))
                segs_z = nxt
            for (a, b) in segs_z:
                d0 = COS16 * Rz(a)
                d1 = COS16 * Rz(b)
                fin(M, th, a, b, d0, d1, 1.45 * sc, 1.0 * sc, 3.4 * sc, 2.3 * sc, mat)
    for (zc, k, sc, ncol) in pods:
        th = (k + 0.5) * (TAU / SHAFT_SEGS)
        s = shaft_stage_of(zc)
        z0, z1 = ZS[s], ZS[s + 1]
        dRdz = (RS[s + 1] - RS[s]) / (z1 - z0)
        nh = (math.cos(th), math.sin(th), 0.0)
        thv = (-math.sin(th), math.cos(th), 0.0)
        zv = (0.0, 0.0, 1.0)
        a = vnorm(vadd(nh, vmul(zv, -dRdz * COS16)))     # facet plane normal (leans up)
        u = thv
        v = vcross(a, u)
        o = vadd(vmul(nh, COS16 * Rz(zc)), vmul(zv, zc))
        tf = lambda p, o=o, u=u, v=v, a=a: vadd(o, vadd(vmul(u, p[0]), vadd(vmul(v, p[1]), vmul(a, p[2]))))
        mats = [m if m != 'neon_cyan' else ncol for m in pod_mats]
        pr = [(r * sc, t * sc) for (r, t) in pod_prof]
        lathe(M, pr, 12, mats, cap_bot='mega_steel', cap_top='mega_dark', tf=tf, v_off=0.61)
        # red beacon on the pod nose
        tf2 = lambda p, o=o, u=u, v=v, a=a: vadd(o, vadd(vmul(u, p[0]), vadd(vmul(v, p[1]), vmul(a, p[2]))))
        lathe(M, [(0.9 * sc, 35.0 * sc), (0.9 * sc, 37.2 * sc), (0.55 * sc, 37.8 * sc)], 8,
              ['mega_steel', 'neon_red'], cap_bot='mega_dark', cap_top='mega_dark', tf=tf2)
    return M

# ═══════════════════════════ spire_crown ═══════════════════════════
def build_crown():
    M = Mesh('spire_crown')
    HUB_SEGS = 40
    RING_SEGS = 56
    # 1. hub collar & drum
    hub = [(11.5, 700.0), (11.5, 702.0), (16.5, 706.0), (19.0, 708.5), (21.0, 711.0),
           (21.0, 717.0), (24.5, 720.5), (27.0, 723.5), (27.0, 727.5), (29.5, 731.0),
           (29.5, 764.0), (32.0, 767.5), (32.0, 771.5), (29.0, 776.0), (25.0, 781.0),
           (22.0, 786.0), (22.0, 790.0)]
    hub_mats = ['mega_steel', 'mega_trim', 'mega_dark', 'mega_steel', 'mega_trim', 'mega_steel',
                'mega_trim', 'neon_magenta', 'mega_trim', 'mega_windows', 'mega_trim', 'neon_cyan',
                'mega_steel', 'mega_steel', 'mega_hull', 'mega_trim']
    lathe(M, hub, HUB_SEGS, hub_mats, cap_bot='mega_steel', cap_top='mega_dark', v_off=0.23)
    # 2. upper beacon tower / needle
    tower = [(15.0, 790.0), (15.0, 793.0), (12.5, 797.0), (12.5, 806.0), (12.5, 808.5),
             (10.0, 814.0), (10.0, 828.0), (12.0, 831.5), (12.0, 835.5), (7.5, 846.0),
             (6.2, 860.0), (6.2, 872.0), (4.0, 884.0), (3.2, 896.0), (3.2, 897.5), (2.6, 900.0)]
    tower_mats = ['mega_steel', 'mega_trim', 'mega_windows', 'neon_cyan', 'mega_steel',
                  'mega_windows', 'mega_trim', 'neon_magenta', 'mega_steel', 'mega_steel',
                  'mega_windows', 'mega_steel', 'mega_hull', 'neon_red', 'mega_steel']
    lathe(M, tower, 24, tower_mats, cap_bot='mega_steel', cap_top='mega_steel', v_off=0.47)
    # 3. crown ring (closed cross-section, 56 x 12)
    RING_PHASE = math.radians(4.5 - 180.0 / RING_SEGS)
    ring_prof = [
        (60.0, 790.5),   # inner-bottom
        (63.0, 787.5),   # bottom
        (74.0, 787.5),
        (79.5, 791.5),   # outer bottom chamfer
        (80.0, 792.5),
        (80.0, 794.0),
        (80.0, 798.5),   # cyan band 794..798.5
        (80.0, 802.5),   # windows band 798.5..802.5
        (78.0, 805.0),   # top-outer chamfer
        (66.0, 805.0),   # top face
        (61.0, 802.0),
        (60.0, 799.0),
    ]
    ring_mats = ['mega_steel', 'mega_dark', 'mega_trim', 'mega_steel', 'neon_cyan', 'neon_cyan',
                 'mega_windows', 'mega_trim', 'mega_dark', 'mega_steel', 'mega_steel', 'neon_magenta']
    ring_lathe(M, ring_prof, RING_SEGS, ring_mats, phase=RING_PHASE, v_off=0.71)
    # 4. eight spokes hub -> ring (flush edges both ends) + neon top strip
    d_hub = 29.5 * math.cos(math.pi / HUB_SEGS)
    d_ring = 60.0 * math.cos(math.pi / RING_SEGS)
    for j in range(8):
        th = math.radians(4.5 + 45.0 * j)
        p0, p1, t, u, v = radial_flush_beam(M, th, 752.0, d_hub, 793.5, d_ring,
                                            4.2, 5.6, 3.2, 3.6, 'mega_steel')
        # neon strip flush on the beam's top face
        L = vlen(vsub(p1, p0))
        ds = 0.55
        # strip centreline points offset along v by (d + ds)/2 (beam d taper 5.6 -> 3.6)
        def top_pt(p, d): return vadd(p, vmul(v, d))
        # build strip as a small beam between the two top-face midpoints
        ds = 2.3
        s0 = vadd(p0, vmul(v, 0.5 * 5.6 + 0.5 * ds))
        s1 = vadd(p1, vmul(v, 0.5 * 3.6 + 0.5 * ds))
        beam(M, s0, s1, 1.1, ds, 1.0, ds, 'neon_cyan')
    # 4b. eight inward gussets on the ring inner face under each spoke (flush on inner facets)
    for j in range(8):
        th = math.radians(4.5 + 45.0 * j)
        fin(M, th, 790.8, 798.8, d_ring, d_ring, 2.0, 2.0, -2.6, -2.6, 'mega_trim', inward=True)
    # 4c. fourteen rim clamps around the ring outer facet planes (flush backs, 3.2 m proud)
    d_out_ring = 80.0 * math.cos(math.pi / RING_SEGS)
    for j in range(14):
        th = RING_PHASE + (4 * j + 0.5) * (TAU / RING_SEGS)
        ctr_r = d_out_ring + 1.6
        zc = 796.0
        n = (math.cos(th), math.sin(th), 0.0)
        t = (-math.sin(th), math.cos(th), 0.0)
        c = vadd(vmul(n, ctr_r), (0.0, 0.0, zc))
        obox(M, c, n, t, (0.0, 0.0, 1.0), 1.6, 1.3, 3.2,
             'mega_trim' if j % 2 == 0 else 'mega_steel')
    # 4d. four slim beacon masts on the hub shoulder (cap z=790, r 17.5)
    for j in range(4):
        th = math.radians(22.5 + 90.0 * j)
        cx, cy = 17.5 * math.cos(th), 17.5 * math.sin(th)
        lathe(M, [(0.5, 790.0), (0.5, 803.0), (0.85, 803.3), (0.85, 805.2), (0.35, 805.6)], 6,
              ['mega_steel', 'mega_trim', 'neon_red', 'mega_trim'], cap_bot='mega_dark', cap_top='mega_dark',
              tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    # 5. eight red beacon masts on the ring top face (z=805, r 66..78)
    for j in range(8):
        th = math.radians(4.5 + 45.0 * j + 22.5)
        cx, cy = 72.0 * math.cos(th), 72.0 * math.sin(th)
        lathe(M, [(1.5, 805.0), (1.5, 806.5), (0.9, 806.9), (0.9, 809.2), (1.4, 809.5),
                  (1.4, 811.6), (0.6, 812.4)], 6,
              ['mega_steel', 'mega_trim', 'mega_steel', 'mega_trim', 'neon_red', 'mega_trim'],
              cap_bot='mega_dark', cap_top='mega_dark',
              tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    return M

# ═══════════════════════════ spire_tether ═══════════════════════════
def build_tether():
    M = Mesh('spire_tether')
    cols = [1150.0, 1400.0, 1650.0, 1900.0, 2150.0, 2400.0]
    prof = [(tether_r(TETH_Z0), TETH_Z0)]
    mats = []
    prev = TETH_Z0
    for zc in cols:
        zs = zc - 6.0
        prof.append((tether_r(zs), zs)); mats.append('mega_steel')
        prof.append((tether_r(zc) + 1.05, zc - 1.5)); mats.append('mega_trim')
        prof.append((tether_r(zc) + 1.05, zc + 4.0)); mats.append('neon_red')
        prof.append((tether_r(zc + 8.0), zc + 8.0)); mats.append('mega_steel')
        prev = zc + 8.0
    prof.append((tether_r(TETH_Z1), TETH_Z1)); mats.append('mega_steel')
    # terminal beacon
    prof.append((1.8, TETH_Z1 + 2.0)); mats.append('mega_trim')
    prof.append((1.8, TETH_Z1 + 6.0)); mats.append('neon_red')
    prof.append((0.8, TETH_Z1 + 8.5)); mats.append('mega_trim')
    lathe(M, prof, 12, mats, cap_bot='mega_dark', cap_top='mega_dark', v_off=0.13)
    return M

# ═══════════════════════════ spire_climber_N ═══════════════════════════
def build_climber(name, zc):
    M = Mesh(name)
    rc = tether_r(zc)
    # clamp collar around the cable (12-gon ring, inner radius inside the cable)
    ri = rc - 0.35
    cprof = [(ri, -2.6), (3.3, -2.6), (4.0, -2.0), (4.0, -0.9), (4.0, 0.9), (4.0, 2.0),
             (3.3, 2.6), (ri, 2.6)]
    cmats = ['mega_steel', 'mega_trim', 'mega_steel', 'neon_cyan', 'mega_steel', 'mega_trim',
             'mega_steel', 'mega_dark']
    ring_lathe(M, cprof, 12, cmats, phase=0.0)
    # cabin beside the collar: 12-gon lathe, inner facet flush on collar outer facet plane
    thc = math.radians(15.0)
    d_c = 4.0 * math.cos(math.pi / 12.0)
    r_cab = 2.9
    c_h = d_c + r_cab * math.cos(math.pi / 12.0)
    cx, cy = c_h * math.cos(thc), c_h * math.sin(thc)
    cab = [(1.1, -9.4), (2.2, -8.4), (2.9, -6.0), (2.9, -2.6), (2.9, 0.0), (2.9, 2.6), (2.9, 4.0),
           (2.9, 4.8), (2.9, 6.4), (2.0, 8.4), (1.0, 9.4)]
    cab_mats = ['mega_trim', 'mega_dark', 'mega_hull', 'mega_windows', 'mega_windows', 'mega_steel',
                'neon_cyan', 'mega_hull', 'mega_trim', 'mega_dark']
    lathe(M, cab, 12, cab_mats, cap_bot='mega_dark', cap_top='mega_dark', phase=math.pi,
          tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]), v_off=0.37)
    # red top beacon flush on cabin top cap
    lathe(M, [(0.55, 9.4), (0.55, 10.4), (0.8, 10.5), (0.8, 11.6), (0.3, 12.0)], 6,
          ['mega_steel', 'mega_trim', 'neon_red', 'mega_trim'], cap_bot='mega_dark', cap_top='mega_dark',
          tf=lambda p, cx=cx, cy=cy: (p[0] + cx, p[1] + cy, p[2]))
    # two stub thruster pods seated flush on cabin facet planes (facet centres at thc +/- 60 deg)
    d_cabf = r_cab * math.cos(math.pi / 12.0)
    d_thr = 0.9 * math.cos(math.pi / 6.0)
    for sgn in (-1, 1):
        ang = thc + sgn * math.radians(60.0)
        off = d_cabf + d_thr
        px, py = cx + off * math.cos(ang), cy + off * math.sin(ang)
        lathe(M, [(0.9, -2.2), (0.9, 1.4), (0.6, 2.0)], 6, ['mega_steel', 'mega_trim'],
              cap_bot='mega_dark', cap_top='mega_dark', phase=math.radians(45.0),
              tf=lambda p, px=px, py=py: (p[0] + px, p[1] + py, p[2]))
    return M

# ═══════════════════════════ Blender scene / export ═══════════════════════════
def make_material(name, spec):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    def setin(k, v):
        if k in b.inputs:
            b.inputs[k].default_value = v
    setin('Base Color', (*spec['color'], 1.0))
    setin('Metallic', spec.get('metal', 0.0))
    setin('Roughness', spec.get('rough', 0.5))
    if spec.get('emis'):
        setin('Emission Color', (*spec['emis'], 1.0))
        setin('Emission Strength', spec.get('estr', 1.0))
    if spec.get('tex'):
        im = bpy.data.images.load(TEXPATH)
        im.colorspace_settings.name = 'sRGB'
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = im
        tex.location = (b.location.x - 420, b.location.y + 120)
        nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
        setin('Emission Strength', spec.get('estr', 2.5))
    m.diffuse_color = (*spec['color'], 1.0)
    return m

def mesh_to_object(M, mats, origin=(0.0, 0.0, 0.0)):
    me = bpy.data.meshes.new(M.name)
    verts = [(p[0] - origin[0], p[1] - origin[1], p[2] - origin[2]) for p in M.V]
    faces = [f[0] for f in M.F]
    me.from_pydata(verts, [], faces)
    me.update()
    used = []
    for f in M.F:
        if f[1] not in used:
            used.append(f[1])
    slot = {}
    for i, mn in enumerate(used):
        me.materials.append(mats[mn])
        slot[mn] = i
    uv = me.uv_layers.new(name='UVMap')
    for pi, (idx, mn, sm, uvs) in enumerate(M.F):
        p = me.polygons[pi]
        p.material_index = slot[mn]
        p.use_smooth = sm
        for li in range(len(idx)):
            uv.data[p.loop_start + li].uv = uvs[li]
    o = bpy.data.objects.new(M.name, me)
    o.location = origin
    bpy.context.scene.collection.objects.link(o)
    return o

def main():
    if not os.path.exists(TEXPATH):
        raise SystemExit("missing texture %s — run make_window_tex.py first" % TEXPATH)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = {n: make_material(n, s) for n, s in PALETTE.items()}

    parts = []
    base = build_base(); parts.append((base, (0, 0, 0)))
    shaft = build_shaft(); parts.append((shaft, (0, 0, 0)))
    crown = build_crown(); parts.append((crown, (0, 0, 0)))
    tether = build_tether(); parts.append((tether, (0, 0, 0)))
    for i, zc in enumerate((1150.0, 1650.0, 2150.0)):
        cl = build_climber('spire_climber_%d' % (i + 1), zc)
        for vi in range(len(cl.V)):
            x, y, z = cl.V[vi]
            cl.V[vi] = (x, y, z + zc)
        parts.append((cl, (0, 0, 0)))

    objs = []
    tris = verts = 0
    for M, origin in parts:
        o = mesh_to_object(M, mats, origin)
        objs.append(o)
        t = sum(len(f[0]) - 2 for f in M.F)
        v = len(M.V)
        tris += t; verts += v
        mats_used = sorted(set(f[1] for f in M.F))
        print("PART %-16s verts=%5d tris=%5d bboxZ=[%.1f, %.1f] mats=%d" % (
            M.name, v, t, min(p[2] for p in M.V) + origin[2], max(p[2] for p in M.V) + origin[2],
            len(mats_used)))
    print("TOTAL verts=%d tris=%d materials=%d" % (verts, tris, len(PALETTE)))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    rc = bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True,
                                   export_yup=True, export_apply=True, export_cameras=False,
                                   export_lights=False, export_extras=False)
    print("EXPORTED", OUT, os.path.getsize(OUT), rc)

if __name__ == '__main__':
    main()
