#!/usr/bin/env python3
# m12 / RED STARBASE round-10 -- mega_sky_crown.glb  ("天穹灯冠套件" / Sky Crown kit)
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_mega_sky_crown.py [-- out.glb]
#
# 3 nodes, each authored around its own bottom-centre origin (ground z=0, base embedded below),
# +Z up (Blender) = +Y up (glTF), front = -Y (Blender) = +Z (glTF); the three objects are only
# laid out apart along +X in the exported kit (coordinator resets node TRS to place them).
#   sky_fan     : o52.2 ring truss (outer torus R24.9/t1.2 40x8 + inner torus R22.3 + 16 zig-zag
#                 braces + cyan equator band) on a central mount hub/8 radial arms, 8 beam tubes
#                 at 26-40 deg elevation (10-gon hull tube, trim collar, cyan ring + white core
#                 lens, 2 fins), 4 ring red beacons + hub beacon + 4 glass windows
#   cloud_lens  : 14x14x3 base (bottom -2) + 130 m tapered 4-chord lattice tower (9 octagonal
#                 frames, 10 bays of diagonals, 2 octagonal service platforms, 4 collar bands,
#                 8 platform beacons) + crown slew drum + o27.32 concave dish (32 seg, cyan ring
#                 / white bowl / hull back + trim rim torus) tilted up 52 deg toward +Z
#   holo_ribbon : twin 31 m square lattice masts (5 frames + 5 bays, 2 bands, deck + railing,
#                 magenta lens head + beacon) at x = +-51 m linked by two rails + 10 hangers +
#                 12 cyan/magenta top ribbon segments + 8 lower segments + 8 upward emitter pods
# Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.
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
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_sky_crown.glb")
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


def cylp(b, p0, p1, r0, r1, n, mat, phase=0.0, cap_mat=None):
    """Tapered n-gon rod with a phase offset (avoids coplanar faces vs the 6-gon chords)."""
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    a = Vector((1, 0, 0)) if abs(dn.x) < 0.9 else Vector((0, 1, 0))
    u = dn.cross(a).normalized(); v = dn.cross(u).normalized()
    rings = []
    for (p, r) in ((p0, r0), (p1, r1)):
        rings.append([(p.x + u.x * r * math.cos(phase + TAU * i / n) + v.x * r * math.sin(phase + TAU * i / n),
                       p.y + u.y * r * math.cos(phase + TAU * i / n) + v.y * r * math.sin(phase + TAU * i / n),
                       p.z + u.z * r * math.cos(phase + TAU * i / n) + v.z * r * math.sin(phase + TAU * i / n))
                      for i in range(n)])
    cm = cap_mat or mat
    loft(b, rings, [mat], [True], cm, cm)


# ============================================================================
# NODE 1: sky_fan  (ring truss o52.2 + 8 beam tubes 26-40 deg elevation)
# ============================================================================
def build_sky_fan(b):
    R_MAJ, R_TUBE, ZC = 24.9, 1.20, 6.0
    # ---- outer ring truss chord: torus R 24.9 / tube 1.2 -> outer o52.2 (40 x 8) ----
    prof = [(R_MAJ + R_TUBE * math.cos(TAU * j / 8.0), ZC + R_TUBE * math.sin(TAU * j / 8.0))
            for j in range(8)]
    lathe_loop(b, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
               prof, 40, 'mega_hull', smooth=True)
    # ---- inner ring chord: torus R 22.3 / tube 0.75 (36 x 6) ----
    prof2 = [(22.3 + 0.75 * math.cos(TAU * j / 6.0), ZC + 0.75 * math.sin(TAU * j / 6.0))
             for j in range(6)]
    lathe_loop(b, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
               prof2, 36, 'mega_steel', smooth=True)
    # ---- 16 alternating zig-zag truss braces outer <-> inner ring ----
    for k in range(16):
        a = TAU * (k + 0.5) / 16.0
        ca, sa = math.cos(a), math.sin(a)
        if k % 2 == 0:
            z0, z1 = ZC + 0.55, ZC - 0.55
        else:
            z0, z1 = ZC - 0.55, ZC + 0.55
        cyl(b, (22.0 * ca, 22.0 * sa, z0), (25.1 * ca, 25.1 * sa, z1), 0.25, 0.25, 6, 'mega_dark')
    # ---- outer equator cyan light band (4-pt closed loop, 40 seg) ----
    band = [(25.45, ZC - 0.42), (26.38, ZC - 0.30), (26.38, ZC + 0.30), (25.45, ZC + 0.42)]
    lathe_loop(b, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0),
               band, 40, 'neon_cyan', smooth=False)

    # ---- central mount hub (grounded, bottom z = -1.6) ----
    lathe(b, 0.0, 0.0, [(3.35, -1.6), (3.35, 0.20), (2.95, 0.55)], 16,
          ['mega_hull', 'mega_hull'], 'mega_dark', 'mega_dark')
    lathe(b, 0.0, 0.0, [(2.05, 0.30), (2.05, 2.60), (1.70, 3.05)], 16,
          ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_trim')
    lathe(b, 0.0, 0.0, [(2.45, 1.55), (2.45, 2.15)], 16, ['mega_trim'], 'mega_trim', 'mega_trim')
    # 4 hub anchor bolts on the base top
    for k in range(4):
        a = TAU * (k + 0.5) / 4.0
        lathe(b, 2.72 * math.cos(a), 2.72 * math.sin(a), [(0.30, 0.45), (0.30, 1.15)], 6,
              ['mega_trim'], 'mega_trim', 'mega_trim')
    # ---- 8 radial arms hub -> outer ring (pass through the inner ring) ----
    for k in range(8):
        a = TAU * k / 8.0
        ca, sa = math.cos(a), math.sin(a)
        beam(b, (1.8 * ca, 1.8 * sa, 1.9), (24.3 * ca, 24.3 * sa, 5.4), 0.55, 0.90, 'mega_steel')

    # ---- 8 beam tubes at azimuth 22.5 + 45k, elevation 26..40 deg ----
    ELEV = (28.0, 36.0, 31.0, 38.0, 26.0, 34.0, 30.0, 40.0)
    for k in range(8):
        a = (22.5 + 45.0 * k) * D2R
        ca, sa = math.cos(a), math.sin(a)
        cx, cy = 24.9 * ca, 24.9 * sa
        # mounting drum (10-gon) planted into the outer ring top
        lathe(b, cx, cy, [(2.30, 7.0), (1.95, 9.35)], 10, ['mega_steel'], 'mega_dark', 'mega_trim')
        el = ELEV[k] * D2R
        ce, se = math.cos(el), math.sin(el)
        dv = (ce * ca, ce * sa, se)
        ex = (-sa, ca, 0.0)
        ey = (dv[1] * ex[2] - dv[2] * ex[1],
              dv[2] * ex[0] - dv[0] * ex[2],
              dv[0] * ex[1] - dv[1] * ex[0])
        p0 = (cx, cy, 8.55)
        # tube body: 10-gon 2 bands r 1.95 -> 1.75 -> 1.40, d 0..11.5
        lathe_axis(b, p0, ex, ey, dv, [(1.95, 0.0), (1.75, 6.2), (1.40, 11.5)], 10,
                   ['mega_hull', 'mega_hull'], 'mega_dark', 'mega_dark')
        # trim collar 8-gon
        lathe_axis(b, p0, ex, ey, dv, [(2.02, 4.7), (2.02, 5.4)], 8,
                   ['mega_trim'], 'mega_trim', 'mega_trim')
        # cyan lens ring 10-gon
        lathe_axis(b, p0, ex, ey, dv, [(1.58, 11.25), (1.58, 12.05)], 10,
                   ['neon_cyan'], 'neon_cyan', 'neon_cyan')
        # white-cyan core dome 8-gon
        lathe_axis(b, p0, ex, ey, dv, [(0.98, 11.75), (0.92, 12.30), (0.50, 12.62)], 8,
                   ['neon_white', 'neon_white'], 'neon_white', 'neon_white')
        # 2 dark cooling fins along the tube (tangential)
        for st in (-1.0, 1.0):
            fc = (p0[0] + dv[0] * 5.0 + ex[0] * st * 1.72,
                  p0[1] + dv[1] * 5.0 + ex[1] * st * 1.72,
                  p0[2] + dv[2] * 5.0 + ex[2] * st * 1.72)
            obox(b, fc, ex, ey, dv, 0.34, 1.1, 3.6, 'mega_dark')

    # ---- 4 red beacons on the outer ring ----
    for k in range(4):
        a = (45.0 + 90.0 * k) * D2R
        ca, sa = math.cos(a), math.sin(a)
        bx, by = 24.9 * ca, 24.9 * sa
        lathe(b, bx, by, [(0.24, 7.1), (0.24, 8.85)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
        octa(b, (bx, by, 9.10), 0.52, 'neon_red', rz=1.15)
    # ---- hub top red beacon + 4 glass sensor windows on the hub column ----
    lathe(b, 0.0, 0.0, [(0.30, 2.9), (0.26, 4.05)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
    octa(b, (0.0, 0.0, 4.28), 0.50, 'neon_red', rz=1.2)
    for sx in (-1.0, 1.0):
        box(b, sx * 2.0, 0.0, 1.0, 0.5, 0.8, 0.5, 'mega_glass')
        box(b, 0.0, sx * 2.0, 1.0, 0.8, 0.5, 0.5, 'mega_glass')


# ============================================================================
# NODE 2: cloud_lens  (130 m truss tower + o27.3 dish tilted up 52 deg)
# ============================================================================
def build_cloud_lens(b):
    # ---- base 14x14x3, z -2..1 + trim band + 4 steel corner caps + hatch ----
    prism_z(b, chamfer_rect(14.0, 14.0, 1.6), -2.0, 1.0, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(15.0, 15.0, 1.7), 0.40, 1.35, 'mega_trim', 'mega_trim', 'mega_trim')
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            box(b, sx * 5.4, sy * 5.4, 1.00, 2.6, 2.6, 1.6, 'mega_steel')   # z 0.2..1.8
            lathe(b, sx * 5.4, sy * 5.4, [(0.34, 1.40), (0.34, 2.05)], 8,
                  ['mega_trim'], 'mega_trim', 'mega_trim')
    box(b, 0.0, -7.25, 0.25, 2.8, 0.70, 2.4, 'mega_dark')                 # front hatch
    box(b, 0.0, -7.65, 0.85, 1.8, 0.55, 0.40, 'neon_amber')
    for sx in (-1.0, 1.0):
        box(b, sx * 7.30, 0.0, 0.25, 0.65, 3.4, 0.55, 'neon_cyan')

    # ---- 4 tapered main chords z 0.4..128 + 9 octagonal ring frames + 10 bays ----
    def hz(z):
        return 4.20 - 2.20 * (z - 0.40) / 127.6
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cyl(b, (sx * 4.2, sy * 4.2, 0.40), (sx * 2.0, sy * 2.0, 128.0),
                0.48, 0.27, 8, 'mega_steel')
    ZF = (9.0, 23.0, 37.0, 51.0, 65.0, 79.0, 93.0, 107.0, 121.0)
    for z in ZF:
        a = math.sqrt(2.0) * hz(z)
        oct_washer(b, a + 0.16, a - 0.16, z - 0.16, z + 0.16, 'mega_steel')
    ZLV = [0.90] + list(ZF) + [127.6]
    for j in range(len(ZLV) - 1):
        z0, z1 = ZLV[j], ZLV[j + 1]
        h0, h1 = hz(z0), hz(z1)
        sgn = 1.0 if (j % 2 == 0) else -1.0
        cylp(b, (sgn * h0, h0, z0), (-sgn * h1, h1, z1), 0.11, 0.11, 6, 'mega_dark', phase=math.pi / 12.0)
        cylp(b, (sgn * h0, -h0, z0), (-sgn * h1, -h1, z1), 0.11, 0.11, 6, 'mega_dark', phase=math.pi / 12.0)
        cylp(b, (h0, sgn * h0, z0), (h1, -sgn * h1, z1), 0.11, 0.11, 6, 'mega_dark', phase=math.pi / 12.0)
        cylp(b, (-h0, sgn * h0, z0), (-h1, -sgn * h1, z1), 0.11, 0.11, 6, 'mega_dark', phase=math.pi / 12.0)

    # ---- 2 octagonal service platforms (z 45 / 91): deck + 8 posts + 8 rails ----
    for z in (45.0, 91.0):
        A = math.sqrt(2.0) * hz(z) + 0.85
        prism_z(b, reg_oct(A), z - 0.22, z + 0.46, 'mega_hull', 'mega_trim', 'mega_dark')
        pts = reg_oct(A - 0.45)
        for i in range(8):
            x, y = pts[i]
            cyl(b, (x, y, z + 0.10), (x, y, z + 1.55), 0.09, 0.09, 6, 'mega_trim')
        for i in range(8):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % 8]
            cyl(b, (x0, y0, z + 1.42), (x1, y1, z + 1.42), 0.07, 0.07, 6, 'mega_trim')
        for i in (0, 2, 4, 6):
            x, y = pts[i]
            octa(b, (x, y, z + 1.68), 0.22, 'neon_red', rz=1.2)

    # ---- 4 collar bands (trim + neon) at z 30 amber / 59 cyan / 82 amber / 105 magenta ----
    for z, nmat in ((30.0, 'neon_amber'), (59.0, 'neon_cyan'), (82.0, 'neon_amber'), (105.0, 'neon_magenta')):
        a = math.sqrt(2.0) * hz(z)
        prism_z(b, reg_oct(a + 0.62), z - 0.60, z + 0.60, 'mega_trim', 'mega_trim', 'mega_dark')
        prism_z(b, reg_oct(a + 0.86), z - 0.28, z + 0.28, nmat, nmat, nmat)

    # ---- crown slew drum (16-gon, z 125.4..129.8) + glass window + amber strip ----
    lathe(b, 0.0, 0.0, [(3.85, 125.4), (3.85, 128.6), (3.25, 129.8)], 16,
          ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_dark')
    box(b, 0.0, -3.55, 127.2, 1.2, 0.90, 0.8, 'mega_glass')
    box(b, 0.0, -3.72, 129.05, 1.4, 0.70, 0.35, 'neon_amber')

    # ---- top dish: o27.32 (R 13.66), tilted up 52 deg toward front (-Y -> glTF +Z) ----
    A52 = 52.0 * D2R
    C52, S52 = math.cos(A52), math.sin(A52)
    DX = (1.0, 0.0, 0.0)
    DU = (0.0, S52, C52)
    DD = (0.0, -C52, S52)
    O = (0.0, -2.5, 132.0)

    def dp(s, t, d):
        return (O[0] + s * DX[0] + t * DU[0] + d * DD[0],
                O[1] + s * DX[1] + t * DU[1] + d * DD[1],
                O[2] + s * DX[2] + t * DU[2] + d * DD[2])

    cyan_prof = [(12.60, 0.00), (10.90, -0.64), (9.00, -1.40), (6.90, -2.16),
                 (6.90, -2.84), (9.00, -2.04), (10.90, -1.24), (12.60, -0.76)]
    lathe_loop(b, O, DX, DU, DD, cyan_prof, 32, 'neon_cyan', smooth=True)
    white_prof = [(7.20, -2.10), (4.80, -2.84), (2.70, -3.36), (0.50, -3.64),
                  (0.50, -4.40), (4.00, -3.90), (7.20, -3.00)]
    lathe_loop(b, O, DX, DU, DD, white_prof, 32, 'neon_white', smooth=True)
    hull_prof = [(12.40, -0.56), (13.30, -0.70), (12.30, -2.24), (10.20, -4.56),
                 (7.20, -6.50), (3.80, -7.70), (0.50, -8.10), (0.50, -4.56), (7.10, -3.60)]
    hull_mats = ['mega_trim', 'mega_hull', 'mega_hull', 'mega_hull', 'mega_hull', 'mega_hull',
                 'mega_dark', 'mega_hull', 'mega_hull']
    lathe_loop(b, O, DX, DU, DD, hull_prof, 32, hull_mats, smooth=True)
    # rim torus 32 x 8
    Rm, rm = 12.90, 0.76
    tprof = [(Rm + rm * math.cos(TAU * j / 8.0), -0.30 + rm * math.sin(TAU * j / 8.0))
             for j in range(8)]
    lathe_loop(b, O, DX, DU, DD, tprof, 32, 'mega_trim', smooth=True)
    # back hub (16-gon) penetrating crown drum
    lathe_axis(b, O, DX, DU, DD, [(3.30, -9.4), (3.30, -7.0)], 16,
               ['mega_steel'], 'mega_dark', 'mega_dark')
    # 2 support struts crown drum -> dish back hull
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 2.7, 0.0, 128.2), dp(sx * 5.6, 0.0, -6.0), 0.34, 0.30, 8, 'mega_trim')
    # 4 back fins
    for k in range(4):
        a = (45.0 + 90.0 * k) * D2R
        ca, sa = math.cos(a), math.sin(a)
        rad = (DX[0] * ca + DU[0] * sa, DX[1] * ca + DU[1] * sa, DX[2] * ca + DU[2] * sa)
        tan = (-DX[0] * sa + DU[0] * ca, -DX[1] * sa + DU[1] * ca, -DX[2] * sa + DU[2] * ca)
        obox(b, dp(7.8 * ca, 7.8 * sa, -7.2), rad, tan, DD, 6.8, 0.84, 2.8, 'mega_steel')
    # 8 lens latches around rim
    for k in range(8):
        a = TAU * (k + 0.5) / 8.0
        ca, sa = math.cos(a), math.sin(a)
        er = (DX[0] * ca + DU[0] * sa, DX[1] * ca + DU[1] * sa, DX[2] * ca + DU[2] * sa)
        et = (-DX[0] * sa + DU[0] * ca, -DX[1] * sa + DU[1] * ca, -DX[2] * sa + DU[2] * ca)
        obox(b, dp(12.6 * ca, 12.6 * sa, -0.4), er, et, DD, 1.5, 1.3, 1.7, 'mega_trim')
    # red beacon on dish top rim
    cyl(b, dp(0.0, 12.3, 0.0), dp(0.0, 13.7, 0.0), 0.40, 0.36, 8, 'mega_trim')
    octa(b, dp(0.0, 14.06, 0.0), 0.76, 'neon_red', rz=1.15)


# ============================================================================
# NODE 3: holo_ribbon (twin-mast 108 m light ribbon launcher)
# ============================================================================
def rect_washer_at(b, cx, so, si, z0, z1, mat):
    """Closed square washer frame shifted to x = cx."""
    po = [(-so, -so), (so, -so), (so, so), (-so, so)]
    pi_ = [(-si, -si), (si, -si), (si, si), (-si, si)]
    verts = ([(cx + x, y, z0) for x, y in po] + [(cx + x, y, z1) for x, y in po] +
             [(cx + x, y, z0) for x, y in pi_] + [(cx + x, y, z1) for x, y in pi_])
    faces = []
    for i in range(4):
        i2 = (i + 1) % 4
        faces.append(((i, i2, 4 + i2, 4 + i), mat, False))
        faces.append(((8 + i, 12 + i, 12 + i2, 8 + i2), mat, False))
        faces.append(((4 + i, 4 + i2, 12 + i2, 12 + i), mat, False))
        faces.append(((i, 8 + i, 8 + i2, i2), mat, False))
    b.solid(verts, faces)


def build_holo_ribbon(b):
    MX = 51.0

    def mh(z):
        return 1.55 - 0.60 * (z - 0.5) / 30.5

    ZFR = (5.0, 11.0, 17.0, 23.0, 29.0)
    for sx in (-1.0, 1.0):
        cx = sx * MX
        # ---- footing 5.4x5.4x2.7 (z -1.8..0.9) + trim collar + 4 corner blocks ----
        prism_z(b, [(cx + px, py) for px, py in chamfer_rect(5.4, 5.4, 0.9)], -1.8, 0.9,
                'mega_hull', 'mega_dark', 'mega_dark')
        prism_z(b, [(cx + px, py) for px, py in chamfer_rect(6.1, 6.1, 1.0)], 0.45, 1.25,
                'mega_trim', 'mega_trim', 'mega_trim')
        for bx in (-1.0, 1.0):
            for by in (-1.0, 1.0):
                box(b, cx + bx * 1.55, by * 1.55, 1.15, 1.5, 1.5, 0.9, 'mega_steel')  # z 0.70..1.60
        # ---- 4 tapered chords z 0.5..31 ----
        for qx in (-1.0, 1.0):
            for qy in (-1.0, 1.0):
                cyl(b, (cx + qx * 1.55, qy * 1.55, 0.50), (cx + qx * 0.95, qy * 0.95, 31.0),
                    0.21, 0.12, 6, 'mega_steel')
        # ---- 5 square frames ----
        for z in ZFR:
            h = mh(z)
            rect_washer_at(b, cx, h + 0.16, h - 0.16, z - 0.16, z + 0.16, 'mega_steel')
        # ---- 5 bays x 4 face diagonals (6-gon rods) ----
        ZLV = [1.0] + list(ZFR)
        for j in range(len(ZLV) - 1):
            z0, z1 = ZLV[j], ZLV[j + 1]
            h0, h1 = mh(z0), mh(z1)
            sgn = 1.0 if (j % 2 == 0) else -1.0
            cylp(b, (cx + sgn * h0, h0, z0), (cx - sgn * h1, h1, z1), 0.10, 0.10, 6, 'mega_dark', phase=math.pi / 12.0)
            cylp(b, (cx + sgn * h0, -h0, z0), (cx - sgn * h1, -h1, z1), 0.10, 0.10, 6, 'mega_dark', phase=math.pi / 12.0)
            cylp(b, (cx + h0, sgn * h0, z0), (cx + h1, -sgn * h1, z1), 0.10, 0.10, 6, 'mega_dark', phase=math.pi / 12.0)
            cylp(b, (cx - h0, sgn * h0, z0), (cx - h1, -sgn * h1, z1), 0.10, 0.10, 6, 'mega_dark', phase=math.pi / 12.0)
        # ---- 2 collar bands (trim + neon) at z 8.5 cyan / 25.5 magenta ----
        for z, nmat in ((8.5, 'neon_cyan'), (25.5, 'neon_magenta')):
            a = math.sqrt(2.0) * mh(z)
            prism_z(b, [(cx + px, py) for px, py in reg_oct(a + 0.62)], z - 0.55, z + 0.55,
                    'mega_trim', 'mega_trim', 'mega_dark')
            prism_z(b, [(cx + px, py) for px, py in reg_oct(a + 0.86)], z - 0.28, z + 0.28,
                    nmat, nmat, nmat)
        # ---- top deck + 4-post railing ----
        box(b, cx, 0.0, 30.75, 3.6, 3.6, 0.8, 'mega_trim')        # z 30.35..31.15
        pts = [(cx + 1.5, 1.5), (cx - 1.5, 1.5), (cx - 1.5, -1.5), (cx + 1.5, -1.5)]
        for i in range(4):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % 4]
            cyl(b, (x0, y0, 30.9), (x0, y0, 32.4), 0.10, 0.10, 6, 'mega_trim')
            cyl(b, (x0, y0, 32.2), (x1, y1, 32.2), 0.08, 0.08, 6, 'mega_trim')
        # ---- mast head emitter (12-gon drum + magenta lens + white core + red beacon) ----
        lathe(b, cx, 0.0, [(1.10, 30.5), (1.10, 32.1), (0.85, 32.5)], 12,
              ['mega_steel', 'mega_steel'], 'mega_dark', 'mega_dark')
        lathe(b, cx, 0.0, [(0.80, 32.15), (0.80, 32.80)], 10,
              ['neon_magenta'], 'neon_magenta', 'neon_magenta')
        lathe(b, cx, 0.0, [(0.44, 32.55), (0.44, 33.05)], 8,
              ['neon_white'], 'neon_white', 'neon_white')
        octa(b, (cx, 0.0, 33.35), 0.42, 'neon_red', rz=1.2)
        # amber warning strip + glass sensor on the mast front (-Y)
        box(b, cx, -1.06, 15.0, 1.2, 0.55, 0.45, 'neon_amber')
        box(b, cx, -1.08, 20.0, 0.9, 0.50, 0.55, 'mega_glass')

    # ---- upper / lower horizontal rails spanning the masts ----
    box(b, 0.0, 0.0, 27.6, 101.0, 1.3, 1.5, 'mega_steel')        # z 26.85..28.35
    box(b, 0.0, 0.0, 21.8, 101.0, 0.9, 1.0, 'mega_dark')         # z 21.3..22.3
    # ---- 10 vertical hangers ----
    for k in range(10):
        x = -45.0 + 10.0 * k
        box(b, x, 0.0, 24.7, 0.45, 0.55, 5.6, 'mega_dark')       # z 21.9..27.5
    # ---- top ribbon segments: 12 alternating cyan/magenta ----
    for k in range(12):
        x = -45.65 + 8.3 * k
        mat = 'neon_cyan' if (k % 2 == 0) else 'neon_magenta'
        box(b, x, -0.82, 27.2, 7.2, 0.72, 1.7, mat)              # y -1.18..-0.46; z 26.35..28.05
    # ---- lower ribbon segments: 8 alternating magenta/cyan ----
    for k in range(8):
        x = -41.3 + 11.8 * k
        mat = 'neon_magenta' if (k % 2 == 0) else 'neon_cyan'
        box(b, x, -0.60, 21.8, 5.0, 0.62, 1.25, mat)             # y -0.91..-0.29
    # ---- 8 upward emitter pods on the upper rail ----
    for k in range(8):
        x = -44.1 + 12.6 * k
        box(b, x, 0.0, 28.80, 1.9, 1.9, 1.3, 'mega_steel')       # z 28.15..29.45
        lathe(b, x, 0.0, [(0.76, 29.30), (0.76, 29.85)], 10, ['neon_cyan'], 'neon_cyan', 'neon_cyan')
        lathe(b, x, 0.0, [(0.42, 29.65), (0.42, 30.10)], 8, ['neon_white'], 'neon_white', 'neon_white')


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
    specs = [("sky_fan", build_sky_fan), ("cloud_lens", build_cloud_lens),
             ("holo_ribbon", build_holo_ribbon)]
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
    # lay the three kit nodes out apart along +X (4 m gaps); each node's own origin stays its base centre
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
