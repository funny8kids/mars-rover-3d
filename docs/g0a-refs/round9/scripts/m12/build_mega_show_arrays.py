#!/usr/bin/env python3
# m12 / RED STARBASE round-9 -- mega_show_arrays.glb  ("天穹演出灯阵套件" / Sky Show Arrays kit)
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_mega_show_arrays.py [-- out.glb]
#
# 4 nodes, each authored around its own bottom-centre origin (ground z=0, base embedded below),
# +Z up (Blender) = +Y up (glTF), front = -Y (Blender) = +Z (glTF); the four objects are only
# laid out apart along +X in the exported kit (coordinator resets node TRS to place them).
#   beam_pod     : 12x12x3 footing (bottom -4) + slew ring + Y yoke + 10x11x12 beam cannon
#                  (octagonal chamfered shell, front lens o7.5 white core + cyan ring, +30 deg
#                  elevation toward +Z, 8 fins, amber strips, top red beacon, ladder + cables)
#   ring_emitter : o40 torus ring (major 18, tube 3, 48x12) + 12 armor blocks + 8 clamps +
#                  12 alternating cyan/magenta inner arcs + 4 outer launch pods + 4 legs/pads +
#                  4 red beacons
#   holo_lens    : 8x8x6 base + truss mast to 22 m + o14 concave projection dish (32 seg,
#                  cyan/white lens, +20 deg elevation toward +Z) + tripod + 4 fins + beacon
#   laser_mast   : 6x6x2 footing (bottom -10) + octagonal lattice mast to 56 m (4 chords +
#                  diagonals + 3 platforms) + gimbal emitter head (magenta lens) + 2 bands +
#                  red beacons, top ~60 m
# Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "out"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_show_arrays.glb")
TAU = math.tau
D2R = math.pi / 180.0
GAP = 4.0
UVS = 8.0

MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_trim", "mega_glass",
             "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red"]


# ============================================================================
# materials (shared round-7 palette; exactly 10, no textures)
# ============================================================================
def build_materials():
    mats = {}

    def pbr(name, col, metal, rough, emis=None, estr=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        b.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        if emis is not None:
            b.inputs["Emission Color"].default_value = (emis[0], emis[1], emis[2], 1.0)
            b.inputs["Emission Strength"].default_value = estr
        mats[name] = m
        return m

    pbr("mega_dark", (0.015, 0.016, 0.022), 0.35, 0.55)
    pbr("mega_steel", (0.075, 0.085, 0.11), 0.85, 0.32)
    pbr("mega_hull", (0.16, 0.17, 0.20), 0.25, 0.68)
    pbr("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40)
    pbr("mega_glass", (0.010, 0.020, 0.045), 0.10, 0.12)
    pbr("neon_cyan", (0.018, 0.028, 0.032), 0.0, 0.35, (0.05, 0.92, 1.0), 5.0)
    pbr("neon_magenta", (0.028, 0.018, 0.028), 0.0, 0.35, (1.0, 0.08, 0.62), 5.0)
    pbr("neon_amber", (0.028, 0.024, 0.018), 0.0, 0.35, (1.0, 0.42, 0.05), 4.5)
    pbr("neon_white", (0.024, 0.024, 0.028), 0.0, 0.35, (0.85, 0.95, 1.0), 4.0)
    pbr("neon_red", (0.028, 0.012, 0.010), 0.0, 0.35, (1.0, 0.05, 0.03), 6.0)
    return mats


# ============================================================================
# mesh builder (closed solids; winding fixed by signed volume)
# ============================================================================
class B:
    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []   # (indices, mat, smooth)

    def solid(self, verts, faces):
        x0, y0, z0 = verts[0]
        vol = 0.0
        for idx, _, _ in faces:
            a = verts[idx[0]]
            for k in range(1, len(idx) - 1):
                b = verts[idx[k]]; c = verts[idx[k + 1]]
                ax, ay, az = a[0] - x0, a[1] - y0, a[2] - z0
                bx, by, bz = b[0] - x0, b[1] - y0, b[2] - z0
                cx, cy, cz = c[0] - x0, c[1] - y0, c[2] - z0
                vol += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
        base = len(self.v)
        for p in verts:
            self.v.append((float(p[0]), float(p[1]), float(p[2])))
        rev = vol < 0.0
        for idx, mat, sm in faces:
            ii = tuple(base + i for i in (reversed(idx) if rev else idx))
            self.f.append((ii, mat, bool(sm)))


# ---- 2D helpers -------------------------------------------------------------
def chamfer_rect(sx, sy, ch):
    hx, hy = sx * 0.5, sy * 0.5
    ch = min(ch, hx * 0.6, hy * 0.6)
    return [(hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch), (hx - ch, hy),
            (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy)]


def oct_poly_rect(hx, hy, c):
    return [(hx, -(hy - c)), (hx, hy - c), (hx - c, hy), (-(hx - c), hy),
            (-hx, hy - c), (-hx, -(hy - c)), (-(hx - c), -hy), (hx - c, -hy)]


def oct_poly(h, c):
    return oct_poly_rect(h, h, c)


def oct_ring(h, c, z):
    return [(x, y, z) for x, y in oct_poly(h, c)]


# ---- generic loft -----------------------------------------------------------
def loft(b, rings, mats, smooths, cap_bot=None, cap_top=None):
    n = len(rings[0]); m = len(rings)
    verts = []
    for ring in rings:
        verts.extend(ring)
    faces = []
    for i in range(m - 1):
        mi = mats[i]; si = smooths[i]
        for j in range(n):
            j2 = (j + 1) % n
            idx = (i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j)
            mm = mi[j] if isinstance(mi, (list, tuple)) else mi
            ss = si[j] if isinstance(si, (list, tuple)) else si
            faces.append((idx, mm, bool(ss)))
    if cap_bot is not None:
        faces.append((tuple(range(n - 1, -1, -1)), cap_bot, False))
    if cap_top is not None:
        faces.append((tuple(range((m - 1) * n, m * n)), cap_top, False))
    b.solid(verts, faces)


# ---- primitives -------------------------------------------------------------
BOXF = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(b, cx, cy, cz, sx, sy, sz, mat):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    vs = [(cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
          (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
          (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
          (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz)]
    b.solid(vs, [(f, mat, False) for f in BOXF])


def obox(b, c, ex, ey, ez, sx, sy, sz, mat):
    vs = []
    for k in (-1.0, 1.0):
        for (i, j) in ((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)):
            vs.append((c[0] + ex[0] * i * sx * 0.5 + ey[0] * j * sy * 0.5 + ez[0] * k * sz * 0.5,
                       c[1] + ex[1] * i * sx * 0.5 + ey[1] * j * sy * 0.5 + ez[1] * k * sz * 0.5,
                       c[2] + ex[2] * i * sx * 0.5 + ey[2] * j * sy * 0.5 + ez[2] * k * sz * 0.5))
    b.solid(vs, [(f, mat, False) for f in BOXF])


def prism_z(b, pts, z0, z1, side_mat, top_mat, bot_mat, smooth=False):
    rings = [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]]
    loft(b, rings, [side_mat], [smooth], bot_mat, top_mat)


def lathe(b, cx, cy, prof, n, mats, cap_bot=None, cap_top=None, phase=0.0, smooth=True):
    rings = []
    for (r, z) in prof:
        rings.append([(cx + r * math.cos(phase + TAU * i / n),
                       cy + r * math.sin(phase + TAU * i / n), z) for i in range(n)])
    loft(b, rings, mats, [smooth] * (len(prof) - 1), cap_bot, cap_top)


def lathe_axis(b, origin, ex, ey, ez, prof, n, mats, cap0=None, cap1=None, smooth=True):
    rings = []
    for (r, d) in prof:
        ox = origin[0] + ez[0] * d; oy = origin[1] + ez[1] * d; oz = origin[2] + ez[2] * d
        ring = []
        for i in range(n):
            a = TAU * i / n; ca, sa = math.cos(a), math.sin(a)
            ring.append((ox + (ex[0] * ca + ey[0] * sa) * r,
                         oy + (ex[1] * ca + ey[1] * sa) * r,
                         oz + (ex[2] * ca + ey[2] * sa) * r))
        rings.append(ring)
    loft(b, rings, mats, [smooth] * (len(prof) - 1), cap0, cap1)


def lathe_loop(b, origin, ex, ey, ez, prof, n, mats, smooth=True):
    """Revolve a CLOSED profile loop (r, d) about ez; band k joins point k -> k+1 (wrapping)."""
    m = len(prof)
    verts = []
    for (r, d) in prof:
        ox = origin[0] + ez[0] * d; oy = origin[1] + ez[1] * d; oz = origin[2] + ez[2] * d
        for i in range(n):
            a = TAU * i / n; ca, sa = math.cos(a), math.sin(a)
            verts.append((ox + (ex[0] * ca + ey[0] * sa) * r,
                          oy + (ex[1] * ca + ey[1] * sa) * r,
                          oz + (ex[2] * ca + ey[2] * sa) * r))
    faces = []
    for k in range(m):
        k2 = (k + 1) % m
        mk = mats[k] if isinstance(mats, (list, tuple)) else mats
        sk = smooth[k] if isinstance(smooth, (list, tuple)) else smooth
        for i in range(n):
            i2 = (i + 1) % n
            faces.append(((k * n + i, k * n + i2, k2 * n + i2, k2 * n + i), mk, bool(sk)))
    b.solid(verts, faces)


def cyl(b, p0, p1, r0, r1, n, mat, cap_mat=None):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    a = Vector((1, 0, 0)) if abs(dn.x) < 0.9 else Vector((0, 1, 0))
    u = dn.cross(a).normalized(); v = dn.cross(u).normalized()
    rings = []
    for (p, r) in ((p0, r0), (p1, r1)):
        rings.append([(p.x + u.x * r * math.cos(TAU * i / n) + v.x * r * math.sin(TAU * i / n),
                       p.y + u.y * r * math.cos(TAU * i / n) + v.y * r * math.sin(TAU * i / n),
                       p.z + u.z * r * math.cos(TAU * i / n) + v.z * r * math.sin(TAU * i / n)) for i in range(n)])
    cm = cap_mat or mat
    loft(b, rings, [mat], [True], cm, cm)


def beam(b, p0, p1, w, h, mat, up=(0, 0, 1)):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    upv = Vector(up)
    s = dn.cross(upv)
    if s.length < 1e-6:
        s = dn.cross(Vector((1, 0, 0)))
    s.normalize()
    hv = s.cross(dn).normalized()
    c = (p0 + p1) * 0.5
    u1 = dn * (L * 0.5); v1 = s * (w * 0.5); w1 = hv * (h * 0.5)
    vs = []
    for sw in (-1, 1):
        for sv, su in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = c + u1 * su + v1 * sv + w1 * sw
            vs.append((p.x, p.y, p.z))
    b.solid(vs, [(f, mat, False) for f in BOXF])


def octa(b, c, r, mat, rz=1.0):
    cx, cy, cz = c
    vs = [(cx + r, cy, cz), (cx - r, cy, cz), (cx, cy + r, cz), (cx, cy - r, cz),
          (cx, cy, cz + r * rz), (cx, cy, cz - r * rz)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    b.solid(vs, [(f, mat, False) for f in faces])


def ring_sector_box(b, R0, R1, z0, z1, a0, a1, nseg, mat, smooth=False):
    rings = []
    for i in range(nseg + 1):
        a = a0 + (a1 - a0) * i / nseg
        ca, sa = math.cos(a), math.sin(a)
        rings.append([(R0 * ca, R0 * sa, z0), (R1 * ca, R1 * sa, z0),
                      (R1 * ca, R1 * sa, z1), (R0 * ca, R0 * sa, z1)])
    loft(b, rings, [mat] * nseg, [smooth] * nseg, mat, mat)


def reg_oct(a):
    """Regular octagon with apothem a, flats at 0/45/90..., CCW."""
    t = math.tan(22.5 * D2R)
    return [(a, a * t), (a * t, a), (-a * t, a), (-a, a * t),
            (-a, -a * t), (-a * t, -a), (a * t, -a), (a, -a * t)]


def oct_washer(b, a_out, a_in, z0, z1, mat):
    """Closed regular-octagon washer (8 outer + 8 inner walls + top/bottom annuli)."""
    vo = reg_oct(a_out); vi = reg_oct(a_in)
    verts = ([(x, y, z0) for x, y in vo] + [(x, y, z1) for x, y in vo] +
             [(x, y, z0) for x, y in vi] + [(x, y, z1) for x, y in vi])
    faces = []
    for i in range(8):
        i2 = (i + 1) % 8
        faces.append(((i, i2, 8 + i2, 8 + i), mat, False))
        faces.append(((16 + i, 24 + i, 24 + i2, 16 + i2), mat, False))
        faces.append(((8 + i, 8 + i2, 24 + i2, 24 + i), mat, False))
        faces.append(((i, 16 + i, 16 + i2, i2), mat, False))
    b.solid(verts, faces)


def rect_washer(b, so, si, z0, z1, mat):
    """Closed square washer frame (outer half so, inner half si)."""
    po = [(-so, -so), (so, -so), (so, so), (-so, so)]
    pi_ = [(-si, -si), (si, -si), (si, si), (-si, si)]
    verts = ([(x, y, z0) for x, y in po] + [(x, y, z1) for x, y in po] +
             [(x, y, z0) for x, y in pi_] + [(x, y, z1) for x, y in pi_])
    faces = []
    for i in range(4):
        i2 = (i + 1) % 4
        faces.append(((i, i2, 4 + i2, 4 + i), mat, False))
        faces.append(((8 + i, 12 + i, 12 + i2, 8 + i2), mat, False))
        faces.append(((4 + i, 4 + i2, 12 + i2, 12 + i), mat, False))
        faces.append(((i, 8 + i, 8 + i2, i2), mat, False))
    b.solid(verts, faces)


# ============================================================================
# NODE 1: beam_pod
# ============================================================================
def build_beam_pod(b):
    # ---- footing 12x12x3, z -4..-1 + trim collar + 4 corner blocks ----
    prism_z(b, chamfer_rect(12.0, 12.0, 1.5), -4.0, -1.0, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(12.7, 12.7, 1.6), -2.5, -1.7, 'mega_trim', 'mega_trim', 'mega_trim')
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            box(b, sx * 3.9, sy * 3.9, -0.55, 2.4, 2.4, 1.3, 'mega_steel')     # z -1.2..0.1

    # ---- 24-gon plinth (z -1.4..1.4) + cyan band ----
    lathe(b, 0.0, 0.0, [(4.9, -1.4), (4.9, 0.55), (4.55, 1.4)], 24,
          ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_steel')
    lathe(b, 0.0, 0.0, [(5.1, 0.05), (5.1, 0.55)], 24, ['neon_cyan'], 'neon_cyan', 'neon_cyan')
    # ---- slew ring (z 1.15..2.45) + 12 bolts ----
    lathe(b, 0.0, 0.0, [(4.15, 1.15), (4.55, 1.55), (4.55, 2.05), (4.15, 2.45)], 24,
          ['mega_steel', 'mega_trim', 'mega_steel'], 'mega_steel', 'mega_trim')
    for i in range(12):
        a = TAU * (i + 0.5) / 12.0
        lathe(b, 3.55 * math.cos(a), 3.55 * math.sin(a), [(0.24, 2.15), (0.24, 2.95)], 6,
              ['mega_trim'], 'mega_trim', 'mega_trim')
    # ---- octagonal pedestal (z 2.1..7.5) + front hatch ----
    loft(b, [oct_ring(3.0, 0.95, 2.1), oct_ring(2.65, 0.85, 5.4), oct_ring(2.25, 0.72, 7.5)],
         ['mega_steel', 'mega_steel'], [False, False], 'mega_dark', 'mega_dark')
    box(b, 0.0, -2.78, 4.2, 1.7, 0.6, 2.2, 'mega_dark')
    # ---- yoke crossbeam (z 7.0..8.8) + 2 cheeks + trunnion shaft/hubs ----
    box(b, 0.0, 0.0, 7.9, 13.0, 3.5, 1.8, 'mega_steel')
    for sx in (-1.0, 1.0):
        x0, x1 = sx * 5.3, sx * 6.4
        rings = []
        for (z, yh) in ((8.3, 1.75), (12.2, 1.5), (14.6, 0.95)):
            rings.append([(x0, -yh, z), (x1, -yh, z), (x1, yh, z), (x0, yh, z)])
        loft(b, rings, ['mega_steel', 'mega_steel'], [False, False], 'mega_steel', 'mega_trim')
    cyl(b, (-6.6, 0.0, 14.0), (6.6, 0.0, 14.0), 1.05, 1.05, 16, 'mega_trim')
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 6.2, 0.0, 14.0), (sx * 6.95, 0.0, 14.0), 1.6, 1.6, 16, 'mega_steel')

    # ---- beam cannon head: local (s=X, t=U, l=A), A pitched +30 deg toward -Y (glTF +Z) ----
    T30 = 30.0 * D2R
    C30, S30 = math.cos(T30), math.sin(T30)
    PIV = (0.0, 0.0, 14.0)
    AX = (1.0, 0.0, 0.0)
    AU = (0.0, S30, C30)
    AA = (0.0, -C30, S30)

    def gp(s, t, l):
        return (PIV[0] + s * AX[0] + t * AU[0] + l * AA[0],
                PIV[1] + s * AX[1] + t * AU[1] + l * AA[1],
                PIV[2] + s * AX[2] + t * AU[2] + l * AA[2])

    def gring(hx, hy, c, l):
        return [gp(px, py, l) for (px, py) in oct_poly_rect(hx, hy, c)]

    # main shell 10 x 11, l -2.2..5.6
    loft(b, [gring(5.0, 5.5, 1.9, -2.2), gring(5.0, 5.5, 1.9, 5.6)],
         ['mega_hull'], [False], 'mega_dark', 'mega_dark')
    # mid steel band
    loft(b, [gring(5.3, 5.8, 2.0, -0.75), gring(5.3, 5.8, 2.0, 0.85)],
         ['mega_steel'], [False], 'mega_steel', 'mega_steel')
    # rear recoil housing + trim ring
    loft(b, [gring(3.7, 4.0, 1.35, -5.2), gring(3.7, 4.0, 1.35, -1.7)],
         ['mega_steel'], [False], 'mega_dark', 'mega_dark')
    loft(b, [gring(4.05, 4.35, 1.45, -4.3), gring(4.05, 4.35, 1.45, -3.5)],
         ['mega_trim'], [False], 'mega_trim', 'mega_trim')

    # front lens stack (32-gon): socket drum / cyan ring o7.5 / white dome core
    lathe_axis(b, PIV, AX, AU, AA, [(4.25, 5.0), (4.25, 6.0), (3.95, 6.25)], 32,
               ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_dark')
    lathe_axis(b, PIV, AX, AU, AA, [(3.75, 5.9), (3.75, 6.55)], 32,
               ['neon_cyan'], 'neon_cyan', 'neon_cyan')
    lathe_axis(b, PIV, AX, AU, AA,
               [(2.9, 6.2), (2.82, 6.5), (2.45, 6.8), (1.75, 7.0), (0.95, 7.12), (0.22, 7.17)],
               32, ['neon_white'] * 5, 'neon_white', 'neon_white', smooth=True)
    # 8 lens latches
    for k in range(8):
        a = TAU * (k + 0.5) / 8.0
        ca, sa = math.cos(a), math.sin(a)
        er = (AX[0] * ca + AU[0] * sa, AX[1] * ca + AU[1] * sa, AX[2] * ca + AU[2] * sa)
        et = (-AX[0] * sa + AU[0] * ca, -AX[1] * sa + AU[1] * ca, -AX[2] * sa + AU[2] * ca)
        obox(b, gp(4.45 * ca, 4.45 * sa, 6.0), er, et, AA, 0.9, 0.75, 1.1, 'mega_trim')

    # 8 cooling fins (4 per side)
    for sx in (-1.0, 1.0):
        for lc in (1.5, 2.6, 3.7, 4.8):
            obox(b, gp(sx * 5.45, 0.0, lc), AX, AU, AA, 1.5, 4.4, 0.45, 'mega_dark')
    # amber warning strips (2 sides)
    for sx in (-1.0, 1.0):
        obox(b, gp(sx * 5.05, -2.7, 1.6), AX, AU, AA, 0.6, 0.7, 6.4, 'neon_amber')
    # top armor plate
    obox(b, gp(0.0, 5.55, 2.9), AX, AU, AA, 4.6, 0.7, 3.4, 'mega_steel')
    # rear-top sensor block + glass window
    obox(b, gp(0.0, 5.7, -2.0), AX, AU, AA, 1.6, 1.0, 1.8, 'mega_dark')
    obox(b, gp(0.0, 6.1, -2.0), AX, AU, AA, 0.9, 0.4, 0.9, 'mega_glass')
    # top red beacon
    cyl(b, gp(0.0, 5.6, 2.9), gp(0.0, 6.95, 2.9), 0.30, 0.26, 8, 'mega_trim')
    octa(b, gp(0.0, 7.15, 2.9), 0.5, 'neon_red', rz=1.2)

    # ladder on the back (+Y): 2 rails (8-gon) + 10 rungs
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 0.55, 3.35, -1.25), (sx * 0.55, 3.35, 7.3), 0.10, 0.10, 8, 'mega_trim')
    for k in range(10):
        box(b, 0.0, 3.35, 0.35 + 0.7 * k, 1.24, 0.08, 0.12, 'mega_trim')
    # 2 cable conduits slab -> crossbeam
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 2.6, 3.2, -1.15), (sx * 2.9, 1.25, 7.4), 0.17, 0.17, 8, 'mega_dark')
    # 2 recoil pistons cradle -> gun belly
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 2.6, -0.9, 8.5), (sx * 2.6, -3.28, 10.12), 0.32, 0.32, 12, 'mega_trim')


# ============================================================================
# NODE 2: ring_emitter
# ============================================================================
def build_ring_emitter(b):
    ZC = 6.0
    R_MAJ, R_MIN = 18.0, 3.0
    # main torus: 48 ring segments x 12 cross-section
    prof = [(R_MAJ + R_MIN * math.cos(TAU * j / 12.0), ZC + R_MIN * math.sin(TAU * j / 12.0))
            for j in range(12)]
    lathe_loop(b, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
               prof, 48, 'mega_hull', smooth=True)

    def frame(a):
        ca, sa = math.cos(a), math.sin(a)
        return (ca, sa, 0.0), (-sa, ca, 0.0), (0.0, 0.0, 1.0)

    def rp(er, et, rad, tt, zz):
        return (er[0] * rad + et[0] * tt, er[1] * rad + et[1] * tt, zz)

    # ---- 12 armor blocks (theta = 15 + 30k), amber strip on every 3rd ----
    for k in range(12):
        a = (15.0 + 30.0 * k) * D2R
        er, et, ez = frame(a)
        r0, r1 = 19.2, 22.6
        vs = [rp(er, et, r0, -2.5, 4.3), rp(er, et, r0, 2.5, 4.3),
              rp(er, et, r0, 2.5, 8.5), rp(er, et, r0, -2.5, 8.5),
              rp(er, et, r1, -2.0, 4.8), rp(er, et, r1, 2.0, 4.8),
              rp(er, et, r1, 2.0, 8.0), rp(er, et, r1, -2.0, 8.0)]
        b.solid(vs, [(f, 'mega_hull', False) for f in BOXF])
        if k % 3 == 0:
            obox(b, rp(er, et, 22.575, 0.0, 6.4), er, et, ez, 0.75, 0.9, 0.6, 'neon_amber')

    # ---- 8 clamps (theta = 22.5 + 45k): arc sleeve + oct boss + cyan LED ----
    for k in range(8):
        a = (22.5 + 45.0 * k) * D2R
        d = 2.8 * D2R
        ring_sector_box(b, 15.3, 21.5, 4.0, 8.2, a - d, a + d, 2, 'mega_trim')
        er, et, ez = frame(a)
        bx, by = er[0] * 17.9, er[1] * 17.9
        lathe(b, bx, by, [(1.05, 8.0), (1.05, 9.35)], 8, ['mega_steel'], 'mega_dark', 'mega_trim')
        lathe(b, bx, by, [(0.42, 9.05), (0.42, 9.55)], 6, ['neon_cyan'], 'neon_cyan', 'neon_cyan')

    # ---- 12 inner arcs (alternating cyan / magenta, theta = 30k, +-11 deg) ----
    for k in range(12):
        a0 = (30.0 * k - 11.0) * D2R
        a1 = (30.0 * k + 11.0) * D2R
        mat = 'neon_cyan' if (k % 2 == 0) else 'neon_magenta'
        ring_sector_box(b, 14.4, 16.2, 5.0, 7.0, a0, a1, 5, mat)

    # ---- 4 outer launch pods (theta = 90k) ----
    for k in range(4):
        a = (90.0 * k) * D2R
        er, et, ez = frame(a)
        vs = [rp(er, et, 18.8, -4.4, 4.2), rp(er, et, 18.8, 4.4, 4.2),
              rp(er, et, 18.8, 4.4, 9.8), rp(er, et, 18.8, -4.4, 9.8),
              rp(er, et, 24.4, -3.2, 5.0), rp(er, et, 24.4, 3.2, 5.0),
              rp(er, et, 24.4, 3.2, 9.0), rp(er, et, 24.4, -3.2, 9.0)]
        b.solid(vs, [(f, 'mega_hull', False) for f in BOXF])
        for st in (-1.0, 1.0):
            obox(b, rp(er, et, 22.0, st * 3.75, 7.4), er, et, ez, 2.6, 1.1, 1.6, 'mega_steel')

        def pp(rad):
            return (er[0] * rad, er[1] * rad, 7.0)
        cyl(b, pp(24.0), pp(25.7), 1.95, 1.95, 16, 'mega_trim')
        cyl(b, pp(25.3), pp(26.1), 1.45, 1.45, 16, 'neon_cyan')
        cyl(b, pp(25.8), pp(26.35), 0.8, 0.8, 12, 'neon_white')
        obox(b, rp(er, et, 20.2, 0.0, 9.55), er, et, ez, 2.4, 0.7, 0.8, 'neon_amber')
        bcx, bcy = er[0] * 21.8, er[1] * 21.8
        lathe(b, bcx, bcy, [(0.22, 8.9), (0.22, 10.35)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
        octa(b, (bcx, bcy, 10.62), 0.45, 'neon_red', rz=1.2)

    # ---- 4 legs / foot pads / eyelet collars / braces (theta = 90k) ----
    for k in range(4):
        a = (90.0 * k) * D2R
        er, et, ez = frame(a)
        vs = [rp(er, et, 16.5, -1.65, -1.7), rp(er, et, 19.5, -1.65, -1.7),
              rp(er, et, 19.5, 1.65, -1.7), rp(er, et, 16.5, 1.65, -1.7),
              rp(er, et, 16.9, -1.2, 5.2), rp(er, et, 19.1, -1.2, 5.2),
              rp(er, et, 19.1, 1.2, 5.2), rp(er, et, 16.9, 1.2, 5.2)]
        b.solid(vs, [(f, 'mega_steel', False) for f in BOXF])
        obox(b, rp(er, et, 18.0, 0.0, -1.5), er, et, ez, 4.4, 5.0, 1.0, 'mega_trim')
        vs = [rp(er, et, 16.3, -1.85, 1.4), rp(er, et, 19.7, -1.85, 1.4),
              rp(er, et, 19.7, 1.85, 1.4), rp(er, et, 16.3, 1.85, 1.4),
              rp(er, et, 16.3, -1.85, 2.2), rp(er, et, 19.7, -1.85, 2.2),
              rp(er, et, 19.7, 1.85, 2.2), rp(er, et, 16.3, 1.85, 2.2)]
        b.solid(vs, [(f, 'mega_dark', False) for f in BOXF])
        for s2 in (-1.0, 1.0):
            a2 = a + s2 * 10.0 * D2R
            e2 = frame(a2)
            tgt = rp(e2[0], e2[1], 15.8, 0.0, 4.9)
            cyl(b, rp(er, et, 18.0, 0.0, 0.3 + 0.35 * s2), tgt, 0.28, 0.28, 8, 'mega_dark')


# ============================================================================
# NODE 3: holo_lens
# ============================================================================
def build_holo_lens(b):
    # ---- base 8x8x6 (z -2..4): main hull + steel deck cap + trim band ----
    prism_z(b, chamfer_rect(8.0, 8.0, 1.2), -2.0, 3.6, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(7.4, 7.4, 1.1), 3.2, 4.0, 'mega_steel', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(8.6, 8.6, 1.35), 2.4, 2.95, 'mega_trim', 'mega_trim', 'mega_trim')
    # front hatch + amber strip; 2 side cyan slits
    box(b, 0.0, -4.05, 0.8, 2.4, 0.7, 2.8, 'mega_dark')
    box(b, 0.0, -4.45, 1.85, 1.6, 0.6, 0.4, 'neon_amber')
    for sx in (-1.0, 1.0):
        box(b, sx * 4.15, 0.0, 1.0, 0.7, 3.2, 0.55, 'neon_cyan')
    # 4 corner bolts on the deck cap
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lathe(b, sx * 2.9, sy * 2.9, [(0.32, 3.7), (0.32, 4.35)], 8,
                  ['mega_trim'], 'mega_trim', 'mega_trim')

    # ---- truss mast: 4 chords (z 3.6..22.0), 6 frames, 5 bays of diagonals, 2 collars ----
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cyl(b, (sx * 0.9, sy * 0.9, 3.6), (sx * 0.9, sy * 0.9, 22.0), 0.26, 0.22, 8, 'mega_steel')
    ZLV = [4.4, 7.4, 10.4, 13.4, 16.4, 21.3]
    for z in ZLV:
        rect_washer(b, 1.08, 0.72, z - 0.18, z + 0.18, 'mega_steel')
    for j in range(len(ZLV) - 1):
        z0, z1 = ZLV[j], ZLV[j + 1]
        sgn = 1.0 if (j % 2 == 0) else -1.0
        cyl(b, (sgn * 0.9, 0.9, z0), (-sgn * 0.9, 0.9, z1), 0.10, 0.10, 6, 'mega_dark')
        cyl(b, (sgn * 0.9, -0.9, z0), (-sgn * 0.9, -0.9, z1), 0.10, 0.10, 6, 'mega_dark')
        cyl(b, (0.9, sgn * 0.9, z0), (0.9, -sgn * 0.9, z1), 0.10, 0.10, 6, 'mega_dark')
        cyl(b, (-0.9, sgn * 0.9, z0), (-0.9, -sgn * 0.9, z1), 0.10, 0.10, 6, 'mega_dark')
    for z in (10.4, 16.4):
        prism_z(b, oct_poly(1.42, 0.6), z - 0.40, z + 0.40, 'mega_trim', 'mega_trim', 'mega_dark')

    # ---- tripod (3 struts + foot pads) ----
    for ang, tgt in ((90.0, (0.0, 0.9, 7.4)), (210.0, (-0.9, -0.52, 7.4)), (330.0, (0.9, -0.52, 7.4))):
        a = ang * D2R
        fx, fy = 3.0 * math.cos(a), 3.0 * math.sin(a)
        lathe(b, fx, fy, [(0.52, 3.65), (0.52, 4.35)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
        cyl(b, (fx, fy, 3.7), tgt, 0.30, 0.24, 8, 'mega_steel')

    # ---- top plate (z 21.7..22.5) + sensor block + whip ----
    box(b, 0.0, 0.0, 22.1, 2.6, 2.2, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 22.70, 1.0, 1.0, 1.0, 'mega_trim')       # z 22.2..23.2
    cyl(b, (0.3, 0.25, 22.9), (0.3, 0.25, 24.6), 0.07, 0.04, 6, 'mega_trim')
    octa(b, (0.3, 0.25, 24.78), 0.22, 'neon_red', rz=1.2)

    # ---- o14 dish (+20 deg elevation toward -Y / glTF +Z) ----
    A20 = 20.0 * D2R
    C20, S20 = math.cos(A20), math.sin(A20)
    DX, DU, DD = (1.0, 0.0, 0.0), (0.0, S20, C20), (0.0, -C20, S20)
    O = (0.0, -2.70, 19.44)

    def dp(s, t, d):
        return (O[0] + s * DX[0] + t * DU[0] + d * DD[0],
                O[1] + s * DX[1] + t * DU[1] + d * DD[1],
                O[2] + s * DX[2] + t * DU[2] + d * DD[2])

    # dish = 3 closed revolved shells so every material primitive is a closed shell on its own:
    #  (a) neon_cyan outer lens ring, (b) neon_white inner bowl, (c) mega_hull back shell + rim bevel
    cyan_prof = [(6.30, 0.00), (5.45, -0.32), (4.50, -0.70), (3.45, -1.08),
                 (3.45, -1.42), (4.50, -1.02), (5.45, -0.62), (6.30, -0.38)]
    lathe_loop(b, O, DX, DU, DD, cyan_prof, 32, 'neon_cyan', smooth=True)
    white_prof = [(3.60, -1.05), (2.40, -1.42), (1.35, -1.68), (0.25, -1.82),
                  (0.25, -2.20), (2.00, -1.95), (3.60, -1.50)]
    lathe_loop(b, O, DX, DU, DD, white_prof, 32, 'neon_white', smooth=True)
    hull_prof = [(6.20, -0.28), (6.65, -0.35), (6.15, -1.12), (5.10, -2.28), (3.60, -3.25),
                 (1.90, -3.85), (0.25, -4.05), (0.25, -2.28), (3.55, -1.80)]
    hull_mats = ['mega_trim', 'mega_hull', 'mega_hull', 'mega_hull', 'mega_hull', 'mega_hull',
                 'mega_dark', 'mega_hull', 'mega_hull']
    lathe_loop(b, O, DX, DU, DD, hull_prof, 32, hull_mats, smooth=True)
    # rim torus 32 x 8
    Rm, rm = 6.45, 0.38
    tprof = [(Rm + rm * math.cos(TAU * j / 8.0), -0.15 + rm * math.sin(TAU * j / 8.0)) for j in range(8)]
    lathe_loop(b, O, DX, DU, DD, tprof, 32, 'mega_trim', smooth=True)
    # back hub (penetrates dish back and the two rear mast chords)
    lathe_axis(b, O, DX, DU, DD, [(1.7, -4.7), (1.7, -3.5)], 16, ['mega_steel'], 'mega_dark', 'mega_dark')
    # support strut top plate -> hub
    cyl(b, (0.0, 0.6, 22.0), (0.0, 1.35, 18.4), 0.32, 0.32, 8, 'mega_trim')
    # 4 back fins (45 deg diagonals)
    for k in range(4):
        a = (45.0 + 90.0 * k) * D2R
        ca, sa = math.cos(a), math.sin(a)
        rad = (DX[0] * ca + DU[0] * sa, DX[1] * ca + DU[1] * sa, DX[2] * ca + DU[2] * sa)
        tan = (-DX[0] * sa + DU[0] * ca, -DX[1] * sa + DU[1] * ca, -DX[2] * sa + DU[2] * ca)
        obox(b, dp(3.9 * ca, 3.9 * sa, -3.6), rad, tan, DD, 3.4, 0.42, 1.4, 'mega_steel')
    # red beacon on dish top rim
    cyl(b, dp(0.0, 6.15, 0.0), dp(0.0, 6.85, 0.0), 0.20, 0.18, 8, 'mega_trim')
    octa(b, dp(0.0, 7.02, 0.0), 0.38, 'neon_red', rz=1.15)


# ============================================================================
# NODE 4: laser_mast
# ============================================================================
def build_laser_mast(b):
    # ---- footing 6x6x2 at z -10..-8 + oct base collar + trim ring ----
    prism_z(b, chamfer_rect(6.0, 6.0, 0.8), -10.0, -8.0, 'mega_hull', 'mega_trim', 'mega_dark')
    loft(b, [oct_ring(2.5, 0.75, -8.4), oct_ring(2.25, 0.68, -6.4)],
         ['mega_steel'], [False], 'mega_dark', 'mega_dark')
    loft(b, [oct_ring(2.65, 0.78, -7.5), oct_ring(2.65, 0.78, -6.8)],
         ['mega_trim'], [False], 'mega_trim', 'mega_trim')

    def hz(z):
        return 1.70 - 0.75 * (z + 8.0) / 64.0

    # ---- 4 tapered main chords (z -8.3..56.0) ----
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cyl(b, (sx * 1.70, sy * 1.70, -8.3), (sx * 0.95, sy * 0.95, 56.0), 0.30, 0.21, 8, 'mega_steel')

    # ---- octagonal ring frames (regular-octagon washers around the 4 chords) ----
    ZPLAT = (15.2, 36.4, 52.3)
    ZLV = [-6.0, -0.7, 4.6, 9.9, 15.2, 20.5, 25.8, 31.1, 36.4, 41.7, 47.0, 52.3, 56.0]
    for z in ZLV:
        if z in ZPLAT:
            continue
        a = math.sqrt(2.0) * hz(z)
        oct_washer(b, a + 0.13, a - 0.13, z - 0.13, z + 0.13, 'mega_steel')

    # ---- 12 bays x 4 face diagonals (6-gon rods) ----
    for j in range(len(ZLV) - 1):
        z0, z1 = ZLV[j], ZLV[j + 1]
        h0, h1 = hz(z0), hz(z1)
        sgn = 1.0 if (j % 2 == 0) else -1.0
        cyl(b, (sgn * h0, h0, z0), (-sgn * h1, h1, z1), 0.11, 0.11, 6, 'mega_dark')
        cyl(b, (sgn * h0, -h0, z0), (-sgn * h1, -h1, z1), 0.11, 0.11, 6, 'mega_dark')
        cyl(b, (h0, sgn * h0, z0), (h1, -sgn * h1, z1), 0.11, 0.11, 6, 'mega_dark')
        cyl(b, (-h0, sgn * h0, z0), (-h1, -sgn * h1, z1), 0.11, 0.11, 6, 'mega_dark')

    # ---- 3 platforms (z 15.2, 36.4, 52.3): oct deck + 8 posts + 8 rails + 4 braces ----
    for z in ZPLAT:
        h = hz(z)
        A = math.sqrt(2.0) * h + 0.85
        prism_z(b, reg_oct(A), z - 0.2, z + 0.42, 'mega_hull', 'mega_trim', 'mega_dark')
        pts = reg_oct(A)
        for i in range(8):
            x, y = pts[i]
            cyl(b, (x, y, z + 0.0), (x, y, z + 1.55), 0.09, 0.09, 8, 'mega_trim')
        for i in range(8):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % 8]
            cyl(b, (x0, y0, z + 1.42), (x1, y1, z + 1.42), 0.07, 0.07, 8, 'mega_trim')
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                beam(b, (sx * hz(z - 1.2), sy * hz(z - 1.2), z - 1.2),
                     (sx * A * 0.52, sy * A * 0.52, z - 0.1), 0.16, 0.16, 'mega_steel', up=(0, 0, 1))
        if z > 50.0:
            for i in (1, 3, 5, 7):
                x, y = pts[i]
                octa(b, (x, y, z + 1.75), 0.26, 'neon_red', rz=1.2)

    # ---- 2 collar bands (z 25.8, 47.0): trim oct + cyan oct ----
    for z in (25.8, 47.0):
        a = math.sqrt(2.0) * hz(z)
        prism_z(b, reg_oct(a + 0.62), z - 0.55, z + 0.55, 'mega_trim', 'mega_trim', 'mega_dark')
        prism_z(b, reg_oct(a + 0.86), z - 0.38, z + 0.38, 'neon_cyan', 'neon_cyan', 'neon_cyan')

    # ---- gimbal emitter head ----
    lathe(b, 0.0, 0.0, [(1.75, 55.3), (1.75, 56.3), (1.45, 56.6)], 16,
          ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_steel')
    box(b, 0.0, 0.0, 56.65, 3.3, 2.5, 0.9, 'mega_trim')       # z 56.2..57.1
    for sx in (-1.0, 1.0):
        rings = []
        for (z, yh) in ((56.9, 0.95), (58.9, 0.62)):
            rings.append([(sx * 1.4, -yh, z), (sx * 2.0, -yh, z), (sx * 2.0, yh, z), (sx * 1.4, yh, z)])
        loft(b, rings, ['mega_steel'], [False], 'mega_steel', 'mega_trim')
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 1.8, 0.0, 57.8), (sx * 2.35, 0.0, 57.8), 0.7, 0.7, 12, 'mega_trim')
    cyl(b, (-1.9, 0.0, 57.8), (1.9, 0.0, 57.8), 0.42, 0.42, 12, 'mega_trim')

    P2 = (0.0, 0.0, 57.8)
    A12 = 12.0 * D2R
    C12, S12 = math.cos(A12), math.sin(A12)
    CX, CU, CA_ = (1.0, 0.0, 0.0), (0.0, S12, C12), (0.0, -C12, S12)

    def hp(s, t, l):
        return (P2[0] + s * CX[0] + t * CU[0] + l * CA_[0],
                P2[1] + s * CX[1] + t * CU[1] + l * CA_[1],
                P2[2] + s * CX[2] + t * CU[2] + l * CA_[2])

    def hring(hx, hy, c, l):
        return [hp(px, py, l) for (px, py) in oct_poly_rect(hx, hy, c)]

    loft(b, [hring(1.15, 1.05, 0.40, -1.75), hring(1.15, 1.05, 0.40, 1.75)],
         ['mega_hull'], [False], 'mega_dark', 'mega_dark')
    lathe_axis(b, P2, CX, CU, CA_, [(1.05, 1.45), (1.05, 2.10), (0.95, 2.25)], 16,
               ['mega_trim', 'mega_trim'], 'mega_dark', 'mega_dark')
    lathe_axis(b, P2, CX, CU, CA_, [(0.82, 1.95), (0.82, 2.55)], 16,
               ['neon_magenta'], 'neon_magenta', 'neon_magenta')
    lathe_axis(b, P2, CX, CU, CA_, [(0.36, 2.30), (0.36, 2.68)], 8,
               ['neon_white'], 'neon_white', 'neon_white')
    cyl(b, hp(0.0, 1.05, -0.5), hp(0.0, 2.10, -0.5), 0.14, 0.11, 6, 'mega_trim')
    octa(b, hp(0.0, 2.27, -0.5), 0.30, 'neon_red', rz=1.2)


# ============================================================================
# mesh finalisation / export
# ============================================================================
def make_object(b, mats):
    me = bpy.data.meshes.new(b.name)
    me.from_pydata(b.v, [], [f[0] for f in b.f])
    me.update()
    used = [m for m in MAT_ORDER if any(f[1] == m for f in b.f)]
    for m in used:
        me.materials.append(mats[m])
    idx_of = {m: i for i, m in enumerate(used)}
    for p, (_, mat, sm) in zip(me.polygons, b.f):
        p.material_index = idx_of[mat]
        p.use_smooth = bool(sm)
    uv = me.uv_layers.new(name="UVMap")
    verts = me.vertices
    for p in me.polygons:
        n = p.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in p.loop_indices:
            co = verts[me.loops[li].vertex_index].co
            if az >= ax and az >= ay:
                u, v = co.x / UVS, co.y / UVS
            elif ax >= ay:
                u, v = co.y / UVS, co.z / UVS
            else:
                u, v = co.x / UVS, co.z / UVS
            uv.data[li].uv = (u, v)
    ob = bpy.data.objects.new(b.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def self_check(ob):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    loose = sum(1 for v in bm.verts if not v.link_faces)
    degen = sum(1 for f in bm.faces if f.calc_area() <= 1e-9)
    bm.free()
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    return dict(name=ob.name, verts=len(me.vertices), faces=len(me.polygons), tris=tris,
                boundary=boundary, nonmanifold=nonman, loose=loose, degenerate=degen)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()
    specs = [("beam_pod", build_beam_pod), ("ring_emitter", build_ring_emitter),
             ("holo_lens", build_holo_lens), ("laser_mast", build_laser_mast)]
    objs = []
    total_tris = 0
    for name, fn in specs:
        b = B(name)
        n0 = len(b.v); f0 = len(b.f)
        fn(b)
        ob = make_object(b, mats)
        rec = self_check(ob)
        total_tris += rec["tris"]
        vs = [v.co for v in ob.data.vertices]
        mn = [min(v[i] for v in vs) for i in range(3)]
        mx = [max(v[i] for v in vs) for i in range(3)]
        print("NODE %-13s tri=%5d (polys=%4d) verts=%5d faces=%5d bnd=%d nm=%d loose=%d deg=%d local bbox [%.2f %.2f %.2f]..[%.2f %.2f %.2f]"
              % (rec["name"], rec["tris"], len(b.f) - f0, rec["verts"], rec["faces"],
                 rec["boundary"], rec["nonmanifold"], rec["loose"], rec["degenerate"],
                 mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]), flush=True)
        objs.append((ob, mn, mx))
    # lay the four kit nodes out apart along +X (4 m gaps); each node's own origin stays its base centre
    cursor = 0.0
    for (ob, mn, mx) in objs:
        ob.location = (cursor - mn[0], 0.0, 0.0)
        print("PLACED %-13s x0=%.2f x1=%.2f" % (ob.name, cursor, cursor + (mx[0] - mn[0])), flush=True)
        cursor += (mx[0] - mn[0]) + GAP
    print("TOTAL_TRIS", total_tris, flush=True)

    bpy.ops.object.select_all(action='DESELECT')
    for (ob, _, _) in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0][0]
    os.makedirs(os.path.dirname(OUTFILE), exist_ok=True)
    if os.path.exists(OUTFILE):
        os.remove(OUTFILE)
    rc = bpy.ops.export_scene.gltf(
        filepath=OUTFILE, export_format='GLB', use_selection=True, export_yup=True,
        export_apply=True, export_materials='EXPORT', export_image_format='AUTO',
        export_texcoords=True, export_normals=True, export_tangents=False,
        export_cameras=False, export_lights=False, export_extras=False,
        export_animations=False, export_skins=False, export_morph=False)
    size = os.path.getsize(OUTFILE) if os.path.exists(OUTFILE) else -1
    print("EXPORTED", OUTFILE, "bytes", size, "rc", rc, "t=%.1fs" % (time.time() - t0))
    if rc != {'FINISHED'} or size <= 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
