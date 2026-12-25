#!/usr/bin/env python3
# m8 / RED STARBASE round-8 — mega_arch.glb  ("天穹巨拱" / Sky Arch)
# Run:  PYTHONHASHSEED=0 blender --background --python scripts/build_mega_arch.py [-- out.glb]
# Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.
#
# Layout (Blender space: +X span, +Y depth with -Y = the +Z glTF front, +Z up:
#   podium : 540 x 90 x 30 slab (z -30..0) + 546 x 96 trim brim (top z 1.6) + keel to -36
#   towers : twin pylons centred x = +-240, 56x56 footing z -50..3.2, tapering 48m shaft to 400,
#            capital to z = 460 (+ mast / Y-fork to ~508)
#   arch   : parabola z = 520 - 90*(x/260)^2, springs (+-260, 430) hidden in tower crowns,
#            8-pt glowing-ridge rib + 2 side ribs + cross beams + crown lantern spire (~573)
#   deck   : bottom chord girder x +-264, 24 x 13 at z 423..436
#   truss  : 9 hangers + 16 diagonals + gussets between arch and deck
#   liner  : suspended corridor building x +-132, 26 x 40 at z 384..424 (windows/neon/ribs/keel)
#   bridges: 2 sky corridors at z 214..224, y = +-14, x +-222, with corbels/ribs
#   cables : 8 stay cables (4 per tower) from crown lugs to deck lugs
# Single node: arch_assembly (all solids in one mesh, origin = span midpoint ground)
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "out"))
TEX = os.path.join(OUTDIR, "mega_arch_windows.png")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_arch.glb")
TAU = math.tau
D2R = math.pi / 180.0

# ---- master dimensions -----------------------------------------------------
SPAN = 260.0        # arch half span (springings at x = +-260)
CROWN = 520.0       # arch centreline crown height
RISE = 90.0         # crown - springing (520 - 430)
TOWER_X = 240.0
DECK_TOP = 1.6      # podium deck surface
UVS = 16.0          # world metres per mega_windows tile

# ============================================================================
# materials (shared round-7 palette; 11 for this GLB)
# ============================================================================
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_trim", "mega_glass",
             "mega_windows", "neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red"]


def build_materials():
    mats = {}

    def pbr(name, col, metal, rough, emis=None, estr=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF")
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

    mw = pbr("mega_windows", (0.012, 0.014, 0.02), 0.20, 0.50)
    nt = mw.node_tree
    b = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(TEX, check_existing=True)
    tex.image.colorspace_settings.name = 'sRGB'
    tex.interpolation = 'Linear'
    tex.location = (b.location.x - 420, b.location.y - 80)
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 2.6
    return mats


# ============================================================================
# mesh builder
# ============================================================================
class B:
    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []   # (indices, mat, smooth)

    def solid(self, verts, faces):
        """Add a closed solid. faces: [(idx_tuple, mat, smooth)]. Winding fixed by signed volume."""
        # signed volume about vertex 0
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


def circle_pts(r, n, phase=0.0):
    return [(r * math.cos(phase + TAU * i / n), r * math.sin(phase + TAU * i / n)) for i in range(n)]


def oct_pts(h, c):
    return [(h, -h + c), (h, h - c), (h - c, h), (-h + c, h),
            (-h, h - c), (-h, -h + c), (-h + c, -h), (h - c, -h)]


# ---- generic loft -----------------------------------------------------------
def loft(b, rings, mats, smooths, cap_bot=None, cap_top=None):
    """rings: list of equal-length point lists (bottom -> top, CCW).
    mats / smooths: per segment i (between ring i and i+1): str/bool or per-column list."""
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


def prism_z(b, pts, z0, z1, side_mat, top_mat, bot_mat, smooth=False):
    rings = [[(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts]]
    loft(b, rings, [side_mat], [smooth], bot_mat, top_mat)


def prism_x(b, prof_yz, x0, x1, mats, smooths, cap0, cap1):
    """Extrude a YZ profile (list of (y,z)) along X."""
    rings = [[(x0, y, z) for y, z in prof_yz], [(x1, y, z) for y, z in prof_yz]]
    loft(b, rings, [mats], [smooths], cap0, cap1)


def lathe(b, cx, cy, prof, n, mats, cap_bot=None, cap_top=None, phase=0.0, smooth=True):
    rings = []
    for (r, z) in prof:
        rings.append([(cx + r * math.cos(phase + TAU * i / n), cy + r * math.sin(phase + TAU * i / n), z)
                      for i in range(n)])
    loft(b, rings, mats, [smooth] * (len(prof) - 1), cap_bot, cap_top)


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


def beam(b, p0, p1, w, h, mat, up=(0, 1, 0)):
    """Oriented box p0->p1; w = in-plane (perp to up) thickness, h = along up."""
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


def taper_o(b, c0, c1, w0, d0, w1, d1, ux, uy, mat, top_mat=None):
    """Tapered box between c0 and c1: cross-section w (tangential v=(-uy,ux)) x d (radial u)."""
    vx, vy = -uy, ux

    def ring(c, w, d):
        x, y, z = c
        return [(x + ux * sd * d * 0.5 + vx * sw * w * 0.5,
                 y + uy * sd * d * 0.5 + vy * sw * w * 0.5, z) for (sd, sw) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    loft(b, [ring(c0, w0, d0), ring(c1, w1, d1)], [mat], [False], mat, top_mat or mat)


def taper_z(b, c0, c1, wx0, wy0, wx1, wy1, mat, top_mat=None):
    """Axis-aligned taper: wx = X size, wy = Y size."""
    def ring(c, wx, wy):
        x, y, z = c
        return [(x - wx * 0.5, y - wy * 0.5, z), (x + wx * 0.5, y - wy * 0.5, z),
                (x + wx * 0.5, y + wy * 0.5, z), (x - wx * 0.5, y + wy * 0.5, z)]
    loft(b, [ring(c0, wx0, wy0), ring(c1, wx1, wy1)], [mat], [False], mat, top_mat or mat)


def octa(b, c, r, mat, rz=1.0):
    cx, cy, cz = c
    vs = [(cx + r, cy, cz), (cx - r, cy, cz), (cx, cy + r, cz), (cx, cy - r, cz),
          (cx, cy, cz + r * rz), (cx, cy, cz - r * rz)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    b.solid(vs, [(f, mat, False) for f in faces])


# ============================================================================
# ARCH curve
# ============================================================================
def arch_z(x):
    return CROWN - RISE * (x / SPAN) ** 2


# ============================================================================
# PODIUM  (slab 540x90x30, trim brim, parapets, portals, annexes, tanks, masts)
# ============================================================================
def build_podium(b):
    # main slab 540 x 90 x 30 (z -30..0), chamfer 12
    prism_z(b, chamfer_rect(540, 90, 12), -30.0, 0.0, 'mega_hull', 'mega_dark', 'mega_dark')
    # under-keel 500 x 70 (z -36..-28)
    prism_z(b, chamfer_rect(500, 70, 10), -36.0, -28.0, 'mega_dark', 'mega_dark', 'mega_dark')
    # trim brim 546 x 96 (z -5..1.6): the visible deck surface
    prism_z(b, chamfer_rect(546, 96, 13), -5.0, 1.6, 'mega_trim', 'mega_dark', 'mega_dark')

    # --- long-side parapets + neon top strips ---------------------------------
    for sy in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            box(b, sx * 151.5, sy * 45.0, 2.5, 209.0, 1.8, 3.8, 'mega_hull')    # z 0.6..4.4, |x| 47..256
            box(b, sx * 151.5, sy * 45.0, 4.35, 207.0, 1.0, 1.5, 'neon_cyan')   # z 3.6..5.1, |x| 48..255

    # --- deck amber guide strips ---------------------------------------------
    for sy in (-1.0, 1.0):
        box(b, 0.0, sy * 20.0, 1.6, 480.0, 1.2, 2.0, 'neon_amber')       # z 0.6..2.6

    # --- landing pads (x = +-140, r = 15, 16-gon) -----------------------------
    for sx in (-1.0, 1.0):
        prism_z(b, [(140.0 * sx + x, y) for x, y in circle_pts(15.0, 24)], 0.6, 2.2,
                'mega_dark', 'mega_trim', 'mega_dark', smooth=True)
        prism_z(b, [(140.0 * sx + x, y) for x, y in circle_pts(9.5, 24)], 1.4, 3.4,
                'mega_dark', 'mega_dark', 'mega_dark', smooth=True)
        prism_z(b, [(140.0 * sx + x, y) for x, y in circle_pts(3.2, 16)], 2.6, 4.6,
                'mega_dark', 'neon_amber', 'mega_dark', smooth=True)

    # --- monumental portals (front -Y and back +Y) ----------------------------
    for sy in (-1.0, 1.0):
        box(b, 0.0, sy * 37.5, 5.5, 72.0, 17.0, 9.8, 'mega_hull')           # z 0.6..10.4
        box(b, 0.0, sy * 39.0, 10.0, 56.0, 15.0, 16.0, 'mega_dark')         # z 2.0..18.0
        box(b, 0.0, sy * 37.2, 18.7, 66.0, 15.6, 3.4, 'mega_trim')          # z 17.0..20.4, y 29.4..45.0
        box(b, 0.0, sy * 45.8, 6.2, 16.0, 5.6, 13.6, 'neon_amber')          # door glow z -0.6..13.0
        for sx in (-1.0, 1.0):
            box(b, sx * 11.5, sy * 46.4, 6.9, 5.0, 6.0, 16.2, 'mega_trim')  # jambs z -1.2..15.0, y 43.4..49.4
            box(b, sx * 21.5, sy * 48.0, 8.0, 11.0, 1.6, 5.0, 'mega_windows')  # side windows z 5.5..10.5, y 47.2..48.8
        box(b, 0.0, sy * 45.7, 15.6, 30.0, 6.0, 2.4, 'mega_dark')           # lintel z 14.4..16.8
        box(b, 0.0, sy * 45.6, 19.2, 44.0, 2.4, 1.4, 'neon_cyan')           # crown sign z 18.5..19.9, y 44.4..46.8
        # flanking gate pillars
        for sx in (-1.0, 1.0):
            box(b, sx * 42.0, sy * 38.5, 12.3, 7.0, 9.0, 23.4, 'mega_steel')   # z 0.6..24.0
            box(b, sx * 42.0, sy * 38.5, 24.2, 9.0, 11.0, 2.4, 'mega_trim')    # z 23.0..25.4
            box(b, sx * 42.0, sy * 43.4, 13.0, 2.0, 3.2, 16.0,
                'neon_cyan' if sx < 0 else 'neon_magenta')                     # z 5..21
            octa(b, (sx * 42.0, sy * 38.5, 26.8), 1.5, 'neon_amber')

    # --- annex towers (4): 20 x 16, x = +-150, y = +-30 -------------------------
    annex = [(150.0, -30.0, 44.0, 'neon_cyan'), (150.0, 30.0, 34.0, 'neon_magenta'),
             (-150.0, -30.0, 34.0, 'neon_magenta'), (-150.0, 30.0, 44.0, 'neon_cyan')]
    for (ax, ay, hh, nmat) in annex:
        box(b, ax, ay, (0.6 + hh) * 0.5, 20.0, 16.0, hh - 0.6, 'mega_hull')              # z 0.6..hh
        box(b, ax, ay, hh + 1.0, 23.0, 19.0, 4.0, 'mega_trim')                            # z hh-1..hh+3
        for sy in (-1.0, 1.0):
            box(b, ax, ay + sy * 8.2, (5.0 + hh - 4.0) * 0.5, 14.0, 2.8, hh - 9.0, 'mega_windows')
        # vertical neon corner fin
        box(b, ax + 10.4, ay + 8.4, (0.2 + hh - 3.0) * 0.5, 1.8, 1.8, hh - 3.2, nmat)
        octa(b, (ax, ay, hh + 3.0 + 1.6), 1.6, 'neon_red')

    # --- storage tanks (4) -----------------------------------------------------
    for (tx, ty) in ((-90.0, -34.0), (90.0, -34.0), (-90.0, 34.0), (90.0, 34.0)):
        lathe(b, tx, ty, [(3.6, 0.4), (3.6, 10.6), (3.0, 11.6)], 12, ['mega_hull', 'mega_trim'],
              'mega_dark', 'mega_trim')

    # --- containers (8): 12 x 5 x 4.2 -------------------------------------------
    cont = [(-204.0, -39.5, 'mega_hull'), (-191.0, -39.5, 'mega_dark'), (-178.0, -39.5, 'mega_hull'),
            (178.0, -39.5, 'mega_dark'), (191.0, -39.5, 'mega_hull'), (204.0, -39.5, 'mega_dark'),
            (-191.0, 39.5, 'mega_hull'), (191.0, 39.5, 'mega_dark')]
    for (cx, cy, cm) in cont:
        box(b, cx, cy, 2.7, 12.0, 5.0, 4.2, cm)      # z 0.6..4.8

    # --- control towers (2) at x = +-201, y = 0 --------------------------------
    for sx in (-1.0, 1.0):
        cx0 = sx * 201.0
        prism_z(b, [(cx0 + xx, yy) for xx, yy in chamfer_rect(16.0, 16.0, 3.0)], 0.6, 26.0,
                'mega_hull', 'mega_dark', 'mega_dark')
        prism_z(b, [(cx0 + xx, yy) for xx, yy in chamfer_rect(19.0, 19.0, 3.4)], 25.0, 27.6,
                'mega_trim', 'mega_trim', 'mega_dark')
        for sy in (-1.0, 1.0):
            box(b, cx0, sy * 8.6, 14.0, 10.0, 2.8, 14.0, 'mega_windows')
        box(b, cx0, 0.0, 28.6, 13.0, 13.0, 1.6, 'neon_amber')
        octa(b, (cx0, 0.0, 31.0), 1.7, 'neon_red')

    # --- warehouse halls (4) in front of/behind the tower footings -------------
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            wx, wy = sx * 238.0, sy * 36.5
            prism_z(b, [(wx + xx, wy + yy) for xx, yy in chamfer_rect(46.0, 12.0, 2.0)], 0.6, 12.0,
                    'mega_steel', 'mega_dark', 'mega_dark')
            prism_z(b, [(wx + xx, wy + yy) for xx, yy in chamfer_rect(48.0, 14.0, 2.4)], 11.0, 13.4,
                    'mega_trim', 'mega_trim', 'mega_dark')
            box(b, wx, wy + sy * 5.9, 6.5, 34.0, 2.0, 5.0, 'mega_windows')
            box(b, wx, wy, 13.5, 44.0, 1.0, 1.4, 'neon_amber')

    # --- silos (4) at x = +-120, y = +-36 --------------------------------------
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            lathe(b, sx * 120.0, sy * 36.0, [(3.8, 0.2), (3.8, 14.0), (3.0, 15.8)], 12,
                  ['mega_hull', 'mega_trim'], 'mega_dark', 'mega_trim')

    # --- light masts (4): x = +-100, y = +-27.5 ---------------------------------
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            mx, my = sx * 100.0, sy * 27.5
            box(b, mx, my, 1.6, 3.6, 3.6, 2.0, 'mega_dark')                     # z 0.6..2.6
            lathe(b, mx, my, [(0.75, 1.2), (0.45, 26.0)], 8, ['mega_steel'], 'mega_steel', 'mega_trim')
            box(b, mx, my, 24.4, 7.0, 0.6, 0.6, 'mega_trim')
            octa(b, (mx, my, 27.2), 1.1, 'neon_red')

    # --- misc deck machinery blocks ---------------------------------------------
    for (mx, my, mz, mw_, md_, mh_, mm) in (
            (-52.0, -36.0, 3.0, 9.0, 7.0, 4.8, 'mega_dark'),
            (52.0, -36.0, 3.0, 9.0, 7.0, 4.8, 'mega_hull'),
            (-52.0, 36.0, 2.7, 8.0, 6.0, 4.2, 'mega_dark'),
            (52.0, 36.0, 2.7, 8.0, 6.0, 4.2, 'mega_dark'),
            (-180.0, 0.0, 2.4, 14.0, 9.0, 3.6, 'mega_steel'),
            (180.0, 0.0, 2.4, 14.0, 9.0, 3.6, 'mega_steel')):
        box(b, mx, my, mz, mw_, md_, mh_, mm)


# ============================================================================
# TOWER  (one loft shell + feet, corner buttresses, neon grooves, beacons, mast/Y-fork)
# ============================================================================
def shaft_h(z):
    return 24.0 - 6.0 * (z - 12.8) / (400.0 - 12.8)


WIN_MATS = ['mega_windows', 'mega_dark'] * 4
GAL_MATS = ['mega_windows', 'mega_hull'] * 4

SHAFT_PLAN = [
    ('plain', 12.8, 26.0, None),
    ('window', 26.0, 38.0, None),
    ('plain', 38.0, 50.0, None),
    ('neon', 50.0, 53.0, 'neon_cyan'),
    ('plain', 53.0, 66.0, None),
    ('window', 66.0, 78.0, None),
    ('plain', 78.0, 90.0, None),
    ('gallery', 90.0, 96.0, None),
    ('plain', 96.0, 110.0, None),
    ('neon', 110.0, 113.0, 'neon_magenta'),
    ('plain', 113.0, 126.0, None),
    ('window', 126.0, 138.0, None),
    ('plain', 138.0, 150.0, None),
    ('gallery', 150.0, 156.0, None),
    ('plain', 156.0, 170.0, None),
    ('neon', 170.0, 173.0, 'neon_cyan'),
    ('plain', 173.0, 188.0, None),
    ('window', 188.0, 200.0, None),
    ('gallery', 200.0, 206.0, None),
    ('plain', 206.0, 226.0, None),
    ('window', 226.0, 238.0, None),
    ('plain', 238.0, 241.0, None),
    ('neon', 241.0, 244.0, 'neon_amber'),
    ('plain', 244.0, 250.0, None),
    ('neon', 250.0, 253.0, 'neon_magenta'),
    ('plain', 253.0, 270.0, None),
    ('gallery', 270.0, 276.0, None),
    ('plain', 276.0, 280.0, None),
    ('neon', 280.0, 283.0, 'neon_amber'),
    ('plain', 283.0, 292.0, None),
    ('window', 292.0, 304.0, None),
    ('plain', 304.0, 310.0, None),
    ('neon', 310.0, 313.0, 'neon_amber'),
    ('plain', 313.0, 318.0, None),
    ('neon', 318.0, 321.0, 'neon_cyan'),
    ('plain', 321.0, 338.0, None),
    ('window', 338.0, 350.0, None),
    ('plain', 350.0, 352.0, None),
    ('neon', 352.0, 355.0, 'neon_amber'),
    ('plain', 355.0, 358.0, None),
    ('gallery', 358.0, 364.0, None),
    ('plain', 364.0, 370.0, None),
    ('neon', 370.0, 373.0, 'neon_amber'),
    ('plain', 373.0, 380.0, None),
    ('window', 380.0, 392.0, None),
    ('plain', 392.0, 400.0, None),
]


def build_tower(b, sx):
    tx = sx * TOWER_X
    nodes = []   # (z, h, mat_from_prev, smooth_from_prev)

    def put(z, h, mat=None, sm=False):
        nodes.append((z, h, mat, sm))

    put(-50.0, 28.0)
    put(3.2, 28.0, 'mega_dark', False)
    put(3.2, 26.0, 'mega_trim', False)
    put(12.0, 26.0, 'mega_hull', True)
    put(12.8, 24.0, 'mega_dark', False)
    for typ, z0, z1, m in SHAFT_PLAN:
        if typ == 'plain':
            put(z1, shaft_h(z1), 'mega_steel', True)
        elif typ == 'window':
            put(z0 + 0.7, shaft_h(z0 + 0.7) + 0.9, 'mega_dark', False)
            put(z1 - 0.7, shaft_h(z1 - 0.7) + 0.9, WIN_MATS, True)
            put(z1, shaft_h(z1), 'mega_dark', False)
        elif typ == 'gallery':
            put(z0 + 0.8, shaft_h(z0 + 0.8) + 3.0, 'mega_dark', False)
            put(z1 - 0.8, shaft_h(z1 - 0.8) + 3.0, GAL_MATS, True)
            put(z1, shaft_h(z1), 'mega_dark', False)
        elif typ == 'neon':
            put(z0 + 0.45, shaft_h(z0 + 0.45) + 1.3, 'mega_dark', False)
            put(z1 - 0.45, shaft_h(z1 - 0.45) + 1.3, m, True)
            put(z1, shaft_h(z1), 'mega_dark', False)
    # capital
    put(406.0, 23.0, 'mega_hull', False)
    put(407.2, 25.6, 'mega_trim', False)
    put(409.5, 25.6, 'mega_trim', True)
    put(410.5, 24.6, 'mega_hull', False)
    put(413.0, 24.6, 'mega_hull', True)
    put(413.7, 25.5, 'mega_dark', False)
    put(426.3, 25.5, WIN_MATS, True)
    put(427.0, 24.6, 'mega_dark', False)
    put(436.0, 24.6, 'mega_hull', True)
    put(437.0, 27.0, 'mega_trim', False)
    put(438.6, 27.0, 'mega_trim', True)
    put(439.6, 25.4, 'mega_hull', False)
    put(452.0, 25.4, 'mega_hull', True)
    put(453.0, 27.2, 'mega_trim', False)
    put(456.6, 27.2, 'mega_trim', True)
    put(457.6, 25.4, 'mega_dark', False)
    put(460.0, 23.0, 'mega_hull', False)

    rings = [[(tx + x, y, z) for (x, y) in oct_pts(h, 0.20 * h)] for (z, h, _, _) in nodes]
    mats = [n[2] for n in nodes[1:]]
    smooths = [n[3] for n in nodes[1:]]
    loft(b, rings, mats, smooths, 'mega_dark', 'mega_dark')

    hz = shaft_h

    # --- 4 raking buttress feet on the main faces ------------------------------
    h64 = hz(64.0)
    for (ux, uy) in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
        c0 = (tx + ux * 28.5, uy * 28.5, 2.0)
        c1 = (tx + ux * (h64 + 0.3), uy * (h64 + 0.3), 64.0)
        taper_o(b, c0, c1, 14.0, 7.0, 5.0, 2.6, ux, uy, 'mega_hull')

    # --- 4 corner buttresses on the chamfer faces ------------------------------
    d = 0.70710678
    for (ux, uy) in ((d, d), (d, -d), (-d, d), (-d, -d)):
        r14 = 1.2728 * hz(14.0)
        r392 = 1.2728 * hz(392.0)
        c0 = (tx + ux * (r14 + 2.75), uy * (r14 + 2.75), 14.0)
        c1 = (tx + ux * (r392 + 0.2), uy * (r392 + 0.2), 391.0)
        taper_o(b, c0, c1, 9.0, 7.5, 4.0, 2.4, ux, uy, 'mega_hull')

    # --- 8 vertical neon grooves (2 per main face) -----------------------------
    h18 = hz(18.0)
    h396 = hz(396.0)
    for (ux, uy) in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
        vx, vy = -uy, ux
        for k, off in enumerate((-6.0, 6.0)):
            mat = 'neon_cyan' if k == 0 else 'neon_magenta'
            c0 = (tx + ux * (h18 + 1.2) + vx * off, uy * (h18 + 1.2) + vy * off, 18.0)
            c1 = (tx + ux * (h396 + 1.2) + vx * off, uy * (h396 + 1.2) + vy * off, 396.0)
            taper_o(b, c0, c1, 3.2, 5.4, 3.2, 5.4, ux, uy, mat)

    # --- red beacons: 4 crown corners + 4 on the corner buttresses -------------
    for (ox, oy) in ((20.0, 20.0), (20.0, -20.0), (-20.0, 20.0), (-20.0, -20.0)):
        octa(b, (tx + ox, oy, 462.2), 2.4, 'neon_red')
    for (ux, uy) in ((d, d), (d, -d), (-d, d), (-d, -d)):
        rr = 1.2728 * hz(310.0) + 3.4
        octa(b, (tx + ux * rr, uy * rr, 311.5), 2.2, 'neon_red')

    # --- crown mast + Y-fork cradle --------------------------------------------
    lathe(b, tx, 0.0, [(2.4, 458.0), (2.0, 474.0), (1.1, 489.0)], 8, ['mega_steel', 'mega_trim'],
          'mega_dark', 'mega_trim')
    lathe(b, tx, 0.0, [(0.5, 488.0), (0.28, 507.0)], 6, ['mega_trim'], 'mega_dark', 'mega_trim')
    octa(b, (tx, 0.0, 508.6), 1.7, 'neon_red')
    beam(b, (tx - 13.0, 0.0, 456.0), (tx - 1.8, 0.0, 477.0), 5.0, 4.2, 'mega_hull')
    beam(b, (tx + 13.0, 0.0, 456.0), (tx + 1.8, 0.0, 477.0), 5.0, 3.0, 'mega_hull')
    lathe(b, tx, 0.0, [(3.7, 476.4), (3.7, 480.6)], 8, ['mega_trim'], 'mega_dark', 'mega_trim')
    octa(b, (tx, 0.0, 483.4), 2.6, 'neon_white')
    # 2 side whips
    for sy in (-1.0, 1.0):
        lathe(b, tx, sy * 18.5, [(0.55, 458.5), (0.30, 478.0)], 6, ['mega_trim'], 'mega_dark', 'mega_trim')
        octa(b, (tx, sy * 18.5, 479.4), 1.2, 'neon_red')

    # --- 12 trim collars (octagonal prisms slightly proud of the taper) ---------
    for zc_ in (44.0, 60.0, 84.0, 100.0, 144.0, 162.0, 209.0, 246.0, 288.0, 316.0, 332.0, 376.0):
        hc = hz(zc_) + 1.9
        prism_z(b, [(tx + xx, yy) for xx, yy in oct_pts(hc, 0.20 * hc)], zc_, zc_ + 2.6,
                'mega_trim', 'mega_trim', 'mega_dark', smooth=True)

    # --- 4 crown antenna masts --------------------------------------------------
    for (ox, oy) in ((17.0, 17.0), (17.0, -17.0), (-17.0, 17.0), (-17.0, -17.0)):
        lathe(b, tx + ox, oy, [(0.50, 459.0), (0.30, 473.0)], 6, ['mega_trim'], 'mega_dark', 'mega_trim')
        octa(b, (tx + ox, oy, 474.1), 0.95, 'neon_red')

    # --- 4 capital corner blades (chamfer faces) --------------------------------
    for (ux, uy) in ((d, d), (d, -d), (-d, d), (-d, -d)):
        rr = 33.65
        c0 = (tx + ux * rr, uy * rr, 411.0)
        c1 = (tx + ux * rr, uy * rr, 452.0)
        taper_o(b, c0, c1, 5.0, 6.6, 5.0, 6.6, ux, uy, 'mega_steel')

    # --- springer saddle on the crown inner edge -------------------------------
    box(b, sx * 217.0, 0.0, 460.0, 18.0, 26.0, 18.0, 'mega_trim')   # z 451..469
    for sy in (-1.0, 1.0):
        octa(b, (sx * 217.0, sy * 9.0, 470.3), 1.5, 'neon_amber')


# ============================================================================
# ARCH  (main glowing-ridge rib + 2 side ribs + cross beams + gussets + beacons)
# ============================================================================
ARCH_PROF = [(-7.0, -3.0), (7.0, -3.0), (7.0, 2.4), (2.6, 2.4),
             (1.8, 4.2), (-1.8, 4.2), (-2.6, 2.4), (-7.0, 2.4)]


def build_arch(b):
    nseg = 44
    rings = []
    for k in range(nseg + 1):
        x = -SPAN + 2.0 * SPAN * k / nseg
        z = arch_z(x)
        dz = -2.0 * RISE * x / (SPAN * SPAN)
        L = math.hypot(1.0, dz)
        nx_, nz_ = -dz / L, 1.0 / L
        rings.append([(x + nx_ * u, v, z + nz_ * u) for (v, u) in ARCH_PROF])
    mats = []
    smooths = []
    for k in range(nseg):
        glow = 'neon_magenta' if (k % 3 == 2) else 'neon_cyan'
        sh = 'neon_amber' if (k % 4 == 1) else 'mega_hull'
        mats.append(['mega_dark', 'mega_steel', sh, 'mega_trim', glow, 'mega_trim', sh, 'mega_steel'])
        smooths.append([False, True, False, False, False, False, False, True])
    loft(b, rings, mats, smooths, 'mega_steel', 'mega_steel')

    # --- 2 secondary side ribs --------------------------------------------------
    nseg2 = 34
    for sy in (-1.0, 1.0):
        v0 = sy * 9.2
        prof = [(v0 - 1.6, -2.4), (v0 + 1.6, -2.4), (v0 + 1.6, 2.6), (v0 - 1.6, 2.6)]
        rr = []
        for k in range(nseg2 + 1):
            x = -SPAN + 2.0 * SPAN * k / nseg2
            z = arch_z(x)
            dz = -2.0 * RISE * x / (SPAN * SPAN)
            L = math.hypot(1.0, dz)
            nx_, nz_ = -dz / L, 1.0 / L
            rr.append([(x + nx_ * u, v, z + nz_ * u) for (v, u) in prof])
        rm = []; rs = []
        for k in range(nseg2):
            topm = 'neon_amber' if (k % 4 == 2) else 'mega_trim'
            rm.append(['mega_dark', 'mega_steel', topm, 'mega_steel'])
            rs.append([False, True, False, True])
        loft(b, rr, rm, rs, 'mega_steel', 'mega_steel')

    # --- cross beams main rib <-> side ribs (7 stations x 2 sides) -------------
    for k in (4, 9, 13, 17, 21, 25, 30):
        x = -SPAN + 2.0 * SPAN * k / nseg2
        z = arch_z(x) + 1.0
        for sy in (-1.0, 1.0):
            box(b, x, sy * 8.0, z, 2.0, 3.8, 2.0, 'mega_steel')
    # --- ridge clamp caps over the arch at hanger stations ----------------------
    for x in HANGER_X:
        box(b, x, 0.0, arch_z(x) + 4.6, 4.4, 12.4, 3.4, 'mega_trim')

    # --- 4 red beacons on the ridge ---------------------------------------------
    for xb in (-130.0, -65.0, 65.0, 130.0):
        octa(b, (xb, 0.0, arch_z(xb) + 5.2), 2.0, 'neon_red')


# ============================================================================
# CROWN LANTERN (hex glass pod + spire) at arch crown x = 0
# ============================================================================
def build_crown(b):
    box(b, 0.0, 0.0, 524.8, 15.0, 20.4, 5.0, 'mega_trim')                      # z 522.3..527.3
    prism_z(b, circle_pts(9.5, 6, math.pi / 6.0), 526.8, 533.0, 'mega_glass', 'mega_dark', 'mega_dark', smooth=True)
    prism_z(b, circle_pts(7.5, 6, math.pi / 6.0), 532.4, 539.0, 'mega_glass', 'mega_dark', 'mega_dark', smooth=True)
    prism_z(b, circle_pts(10.4, 6, math.pi / 6.0), 534.0, 535.6, 'mega_trim', 'mega_trim', 'mega_trim', smooth=True)
    for k in range(6):
        a = math.pi / 6.0 + k * TAU / 6.0
        ux, uy = math.cos(a), math.sin(a)
        taper_o(b, (ux * 8.3, uy * 8.3, 531.0), (ux * 16.2, uy * 16.2, 543.0), 2.4, 5.6, 1.0, 2.2,
                ux, uy, 'mega_steel')
    lathe(b, 0.0, 0.0, [(2.2, 538.0), (1.8, 556.0), (1.3, 584.0), (0.9, 606.0)],
          8, ['mega_steel', 'mega_trim', 'mega_steel'], 'mega_dark', 'mega_trim')
    box(b, 0.0, 0.0, 546.0, 7.0, 0.8, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 554.0, 0.8, 6.0, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 562.0, 5.0, 0.8, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 572.0, 0.8, 4.6, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 582.0, 4.0, 0.8, 0.8, 'mega_trim')
    box(b, 0.0, 0.0, 594.0, 0.8, 3.4, 0.8, 'mega_trim')
    octa(b, (0.0, 0.0, 566.0), 2.2, 'neon_white')
    lathe(b, 0.0, 0.0, [(0.32, 605.0), (0.20, 624.0)], 6, ['mega_trim'], 'mega_dark', 'mega_trim')
    octa(b, (0.0, 0.0, 608.6), 1.4, 'neon_white')
    octa(b, (0.0, 0.0, 625.6), 2.0, 'neon_red')


# ============================================================================
# DECK GIRDER  (x +-264, 24 wide x 13 tall at z 423..436) + fittings
# ============================================================================
HANGER_X = [-208.0, -156.0, -104.0, -52.0, 0.0, 52.0, 104.0, 156.0, 208.0]


def build_deck(b):
    prof = [(y, 429.5 + z) for (y, z) in chamfer_rect(24.0, 13.0, 2.4)]
    dm = ['neon_cyan', 'mega_hull', 'mega_steel', 'mega_dark', 'mega_steel', 'mega_hull', 'neon_cyan', 'mega_dark']
    prism_x(b, prof, -264.0, 264.0, dm, [False] * 8, 'mega_steel', 'mega_steel')

    for sy in (-1.0, 1.0):
        # side window band (z 427..431.5, y 11.0..13.8)
        box(b, 0.0, sy * 12.4, 429.25, 420.0, 2.8, 4.5, 'mega_windows')
        # parapet (z 434.8..438.4) + neon top (z 437.1..439.3)
        box(b, 0.0, sy * 11.0, 436.6, 420.0, 1.4, 3.6, 'mega_hull')
        box(b, 0.0, sy * 11.0, 438.2, 414.0, 0.9, 2.2, 'neon_magenta')

    # underside ribs at hanger stations (z 419.6..425.0, y +-8.8)
    for x in HANGER_X:
        box(b, x, 0.0, 422.3, 3.2, 17.6, 5.4, 'mega_dark')

    # deck-top equipment blocks at x = +-130 and +-78
    for x in (-130.0, 130.0, -78.0, 78.0):
        box(b, x, 0.0, 437.6, 18.0, 16.0, 5.6, 'mega_hull')      # z 434.8..440.4
        box(b, x, 0.0, 440.2, 20.0, 18.0, 1.6, 'mega_trim')      # z 439.4..441.0

    # longitudinal under-deck spine girder (y +-3.4, z 420.5..425.0)
    box(b, 0.0, 0.0, 423.1, 420.0, 6.8, 5.4, 'mega_steel')
    # 2 more equipment blocks near the towers
    for x in (-182.0, 182.0):
        box(b, x, 0.0, 437.3, 14.0, 14.0, 5.0, 'mega_steel')
        box(b, x, 0.0, 439.8, 16.0, 16.0, 1.4, 'mega_trim')

    # 2 small antenna masts on the deck near the towers
    for sx in (-1.0, 1.0):
        lathe(b, sx * 196.0, 0.0, [(0.8, 434.4), (0.45, 452.0)], 6, ['mega_trim'], 'mega_dark', 'mega_trim')
        octa(b, (sx * 196.0, 0.0, 453.3), 1.2, 'neon_red')


# ============================================================================
# TRUSS WEB  (9 tapered hangers + 16 diagonals + arch gussets)
# ============================================================================
def build_truss(b):
    for x in HANGER_X:
        zb = arch_z(x) - 3.0
        # gusset under arch (z zb-2 .. zb+3)
        box(b, x, 0.0, zb + 0.5, 5.0, 11.0, 5.0, 'mega_trim')
        # tapered hanger: deck top 435.2 -> zb+2.0
        taper_z(b, (x, 0.0, 435.2), (x, 0.0, zb + 2.0), 4.0, 3.6, 2.2, 2.8, 'mega_steel')
    for i in range(len(HANGER_X) - 1):
        xa = HANGER_X[i]; xb = HANGER_X[i + 1]
        za = arch_z(xa) - 3.0 + 1.6
        zb = arch_z(xb) - 3.0 + 1.6
        beam(b, (xa, 0.85, za), (xb, 0.85, 435.2), 1.5, 2.4, 'mega_steel')
        beam(b, (xa, -0.85, 435.2), (xb, -0.85, zb), 1.5, 2.4, 'mega_steel')


# ============================================================================
# SUSPENDED CORRIDOR BUILDING (z 384..424, x +-132, 26 wide)
# ============================================================================
def build_liner(b):
    zc = 404.0
    base = chamfer_rect(26.0, 40.0, 5.0)     # (y, zoff)
    stations = [(-136.0, 0.12), (-132.0, 0.28), (-128.0, 0.42), (-124.0, 0.58), (-112.0, 0.85),
                (-96.0, 1.0), (0.0, 1.0), (96.0, 1.0), (112.0, 0.85), (124.0, 0.58),
                (128.0, 0.42), (132.0, 0.28), (136.0, 0.12)]
    rings = []
    for (x, s) in stations:
        rings.append([(x, y * s, zc + zo * s) for (y, zo) in base])
    mats = [['mega_steel', 'mega_hull', 'mega_steel', 'mega_dark',
             'mega_steel', 'mega_hull', 'mega_steel', 'mega_dark']] * (len(stations) - 1)
    loft(b, rings, mats, [[False] * 8] * (len(stations) - 1), 'mega_dark', 'mega_dark')

    for sy in (-1.0, 1.0):
        # main window band z 399.5..412.5 (y 11.2..14.8)
        box(b, 0.0, sy * 13.0, 406.0, 184.0, 3.6, 13.0, 'mega_windows')
        # bridge window z 416..420 (y 11.2..14.6)
        box(b, 0.0, sy * 12.9, 418.0, 96.0, 3.4, 4.0, 'mega_windows')
        # cyan lower strip z 395..398 (y 10.4..15.6)
        box(b, 0.0, sy * 13.0, 396.5, 190.0, 5.2, 3.0, 'neon_cyan')
        # magenta upper strip z 420.6..422.4 (y 10.4..15.4)
        box(b, 0.0, sy * 12.9, 421.5, 184.0, 5.0, 1.8, 'neon_magenta')
        # 9 exoskeleton ribs (z 379..429, y 9.6..16.8)
        for xr in (-85.0, -68.0, -51.0, -34.0, -17.0, 0.0, 17.0, 34.0, 51.0, 68.0, 85.0):
            box(b, xr, sy * 13.2, 404.0, 2.4, 7.2, 50.0, 'mega_steel')
    # keel + amber strip + pods
    box(b, 0.0, 0.0, 382.5, 150.0, 10.0, 5.0, 'mega_dark')                 # z 380..385
    box(b, 0.0, 0.0, 379.4, 140.0, 3.0, 2.8, 'neon_amber')                 # z 378.0..380.8
    for xp in (-70.0, -32.0, 32.0, 70.0):
        box(b, xp, 0.0, 378.4, 12.0, 8.0, 6.0, 'mega_hull')                # z 375.4..381.4
    for sx in (-1.0, 1.0):
        box(b, sx * 136.8, 0.0, 404.0, 4.6, 5.0, 5.0, 'mega_dark')
        octa(b, (sx * 139.6, 0.0, 404.0), 2.1, 'neon_white')
        # engine pods under the belly near the ends
        cyl(b, (sx * 92.0, 0.0, 380.0), (sx * 126.0, 0.0, 380.0), 5.0, 4.6, 12, 'mega_hull', 'mega_dark')
        cyl(b, (sx * 126.0, 0.0, 380.0), (sx * 129.4, 0.0, 380.0), 5.4, 5.4, 12, 'mega_trim', 'mega_trim')
        cyl(b, (sx * 129.4, 0.0, 380.0), (sx * 131.6, 0.0, 380.0), 4.2, 3.6, 12, 'neon_cyan', 'neon_cyan')


# ============================================================================
# 220 m SKY CORRIDORS (2, y = +-14, x +-222, z 214..224)
# ============================================================================
def build_corridors(b):
    for sy in (-1.0, 1.0):
        yc = sy * 14.0
        prof = [(yc + y, 219.0 + z) for (y, z) in chamfer_rect(12.0, 10.0, 1.8)]
        cm = ['mega_dark', 'mega_hull', 'mega_steel', 'mega_dark', 'mega_dark', 'mega_hull', 'mega_steel', 'mega_dark']
        prism_x(b, prof, -222.0, 222.0, cm, [False] * 8, 'mega_hull', 'mega_hull')
        # outer window strip
        box(b, 0.0, yc + sy * 6.2, 219.5, 360.0, 3.4, 5.0, 'mega_windows')
        # under neon strip
        box(b, 0.0, yc, 213.0, 400.0, 4.0, 2.6, 'neon_cyan')
        # top amber line
        box(b, 0.0, yc, 224.6, 420.0, 0.9, 2.8, 'neon_amber')
        # ribs
        for k in range(13):
            xr = -204.0 + 34.0 * k
            box(b, xr, yc, 219.0, 2.6, 15.0, 12.6, 'mega_steel')
        for xb in (-180.0, 0.0, 180.0):
            octa(b, (xb, yc, 226.8), 1.5, 'neon_red')
        # zigzag lower chord braces (6-gon rods)
        for k in range(12):
            xa = -204.0 + 34.0 * k
            xb = xa + 34.0
            if k % 2 == 0:
                cyl(b, (xa, yc, 214.8), (xb, yc, 208.6), 0.62, 0.62, 6, 'mega_steel')
            else:
                cyl(b, (xa, yc, 208.6), (xb, yc, 214.8), 0.62, 0.62, 6, 'mega_steel')
        # corbels at both ends
        for sx in (-1.0, 1.0):
            beam(b, (sx * 216.5, yc, 197.0), (sx * 197.0, yc, 214.2), 2.4, 2.4, 'mega_hull')
            beam(b, (sx * 216.5, yc, 241.0), (sx * 202.0, yc, 224.0), 2.4, 2.4, 'mega_hull')


# ============================================================================
# STAY CABLES (8: 4 per tower) + lugs
# ============================================================================
def build_cables(b):
    for sx in (-1.0, 1.0):
        # crown lug (x 210..220 for sx=+1)
        box(b, sx * 215.0, 0.0, 452.0, 10.0, 30.0, 8.0, 'mega_trim')
        for (x, y) in ((sx * 156.0, -8.6), (sx * 156.0, 8.6), (sx * 104.0, -8.6), (sx * 104.0, 8.6)):
            box(b, x, y, 436.6, 5.0, 3.2, 3.2, 'mega_trim')          # z 435.0..438.2
        for (xa, ya, z0v, xb) in ((156.0, 8.6, 452.5, 156.0), (156.0, -8.6, 452.5, 156.0),
                                  (104.0, 8.6, 449.5, 104.0), (104.0, -8.6, 449.5, 104.0)):
            cyl(b, (sx * 212.0, 10.0 if ya > 0 else -10.0, z0v), (sx * xb, ya, 437.6), 0.85, 0.85, 12, 'mega_trim')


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

    b = B("arch_assembly")

    def sec(name, fn):
        v0 = len(b.v); t0_ = sum(len(f[0]) - 2 for f in b.f)
        fn()
        print("SECTION %-10s tris=%6d verts=%6d" % (name, sum(len(f[0]) - 2 for f in b.f) - t0_, len(b.v) - v0))

    sec("podium", lambda: build_podium(b))
    for sx in (1.0, -1.0):
        sec("tower", lambda sx=sx: build_tower(b, sx))
    sec("arch", lambda: build_arch(b))
    sec("crown", lambda: build_crown(b))
    sec("deck", lambda: build_deck(b))
    sec("truss", lambda: build_truss(b))
    sec("liner", lambda: build_liner(b))
    sec("corridors", lambda: build_corridors(b))
    sec("cables", lambda: build_cables(b))

    ob = make_object(b, mats)
    rec = self_check(ob)
    print("NODE %-16s verts=%5d faces=%5d tris=%5d boundary=%d nonmanifold=%d loose=%d degen=%d"
          % (rec["name"], rec["verts"], rec["faces"], rec["tris"], rec["boundary"],
             rec["nonmanifold"], rec["loose"], rec["degenerate"]))
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    for v in ob.data.vertices:
        for i in range(3):
            mn[i] = min(mn[i], v.co[i]); mx[i] = max(mx[i], v.co[i])
    print("BBOX blender min", [round(v, 2) for v in mn], "max", [round(v, 2) for v in mx])

    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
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


main()
