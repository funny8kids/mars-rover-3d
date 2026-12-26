#!/usr/bin/env python3
# m12 / RED STARBASE round-11 -- mega_festival_kit.glb  ("盛典节庆套件" / Festival kit)
# Run: PYTHONHASHSEED=0 blender --background --python scripts/build_mega_festival_kit.py [-- out.glb]
#
# 3 nodes, each authored around its own bottom-centre origin (ground z=0, base embedded below),
# +Z up (Blender) = +Y up (glTF), front = -Y (Blender) = +Z (glTF); the three objects are only
# laid out apart along +X in the exported kit (coordinator resets node TRS to place them).
#   mortar_pod : 12-tube firework mortar battery on a chamfered plinth (9.8 x 8.4 m, embed 0.85):
#                12-gon slew drum + trim flange + amber status ring, stepped twin cheek plates
#                with trunnions/tie rods/actuators, 3 stepped rails, 3 rows x 4 columns of
#                10-gon mortar tubes fanning 68-80 deg elevation / -19..+19 deg azimuth
#                (hull body + glow lip + trim muzzle collar + white shell cap), rear power pack
#                with exhaust stack, service hatch, control console, 4 corner beacon lamps.
#   lantern_rig: 13.5 m lantern mast: chamfered plinth (embed 1.2), tapered 4-chord square lattice
#                mast (5 frames, 5 bays of diagonals, cyan/magenta collar bands, front ladder),
#                12-gon head drum + flange, two tiers of upturned 6-gon arms (upper +-6.15 m,
#                lower +-3.20 m, sweep sections), 12 ribbed amber lanterns on hanger rods, 4 sagging
#                light strings with bulbs, amber finial lantern + spire (top 13.7 m).
#   stage_sign : 13.6 x 10.2 m festival marquee: twin pylons at x=+-5 (plinth + trim collar,
#                chamfered front/rear buttress blocks, 3-band tapered 8-gon column with trim/neon
#                rings + vertical light bars + amber finial), low stage sill + cyan/amber strips,
#                9.9 x 5.1 m board (hull back shell + trim aperture frame + dark face panel),
#                8-ray firework emblem + medallion, left/right 4-bar glyphs + diamond dots,
#                7-blade crest fan (pivot y 8.30, blades to 9.98) + trim hub, 22-bulb marquee rows,
#                12-gon stage deck drum (r 2.35, embed 1.0) with trim/amber rings and 4 uplight cans.
# Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.
# Shared palette subset: exactly 8 materials (mega_dark/steel/hull/trim + neon_cyan/magenta/
# amber/white), no textures; every primitive closed manifold (winding fixed by signed volume).
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit_spec as K

OUTDIR = os.path.abspath(os.path.join(HERE, "..", "out"))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_festival_kit.glb")
TAU = math.tau
D2R = math.pi / 180.0
GAP = K.GAP
UVS = K.UVS
MAT_ORDER = K.MAT_ORDER


# ============================================================================
# materials (shared round-7 palette; exactly 8, no textures)
# ============================================================================
def build_materials():
    mats = {}
    for name in MAT_ORDER:
        col, metal, rough, emis, estr = K.PBR[name]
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


def chamfer_pts(sx, sz, ch, cx=0.0, cz=0.0):
    return [(x + cx, z + cz) for x, z in chamfer_rect(sx, sz, ch)]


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


def prism_y(b, pts_xz, y0, y1, side_mat, front_mat, back_mat, smooth=False):
    rings = [[(x, y0, z) for x, z in pts_xz], [(x, y1, z) for x, z in pts_xz]]
    loft(b, rings, [side_mat], [smooth], front_mat, back_mat)


def prism_x(b, pts_yz, x0, x1, side_mat, cap0_mat, cap1_mat, smooth=False):
    rings = [[(x0, y, z) for y, z in pts_yz], [(x1, y, z) for y, z in pts_yz]]
    loft(b, rings, [side_mat], [smooth], cap0_mat, cap1_mat)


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


def cylp(b, p0, p1, r0, r1, n, mat, phase=0.0, cap_mat=None):
    """Tapered n-gon rod with a phase offset (avoids coplanar faces vs neighbouring chords)."""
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


def octa(b, c, r, mat, rz=1.0):
    cx, cy, cz = c
    vs = [(cx + r, cy, cz), (cx - r, cy, cz), (cx, cy + r, cz), (cx, cy - r, cz),
          (cx, cy, cz + r * rz), (cx, cy, cz - r * rz)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    b.solid(vs, [(f, mat, False) for f in faces])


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


def frame_washer_y(b, outer_xz, inner_xz, y0, y1, mat):
    """Closed frame solid in the X-Z plane between loops outer/inner (same vertex count), extruded Y."""
    n = len(outer_xz)
    verts = ([(x, y0, z) for x, z in outer_xz] + [(x, y1, z) for x, z in outer_xz] +
             [(x, y0, z) for x, z in inner_xz] + [(x, y1, z) for x, z in inner_xz])
    faces = []
    for i in range(n):
        i2 = (i + 1) % n
        faces.append(((i, i2, n + i2, n + i), mat, False))                 # outer wall
        faces.append(((2 * n + i, 3 * n + i, 3 * n + i2, 2 * n + i2), mat, False))   # inner wall
        faces.append(((n + i, n + i2, 3 * n + i2, 3 * n + i), mat, False))          # back annulus
        faces.append(((i, 2 * n + i, 2 * n + i2, i2), mat, False))                  # front annulus
    b.solid(verts, faces)


def disc_y(b, cx, cz, y0, y1, r, n, side_mat, front_mat, back_mat, phase=0.0, smooth=True):
    """n-gon disc/cylinder with axis along +Y, spanning y0 (front) .. y1 (back)."""
    lathe_axis(b, (cx, y0, cz), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, 1.0, 0.0),
               [(r, 0.0), (r, y1 - y0)], n, [side_mat], front_mat, back_mat, smooth=smooth)


def bar_xz(b, cx, y, cz, ang_deg, length, width, thick, mat):
    """Box bar in the X-Z plane centred (cx, y, cz), pointing at ang_deg from +X toward +Z."""
    a = ang_deg * D2R
    ca, sa = math.cos(a), math.sin(a)
    ex = (ca, 0.0, sa)
    ey = (0.0, 1.0, 0.0)
    ez = (-sa, 0.0, ca)
    obox(b, (cx, y, cz), ex, ey, ez, length, thick, width, mat)


def sweep_xz(b, pts, w0, w1, h0, h1, mat, y=0.0):
    """Sweep a symmetric chamfered hexagonal section (width w along Y, height h in the X-Z plane)
    along a polyline given as (x, z) control points.  Closed caps at both ends."""
    npts = len(pts)
    rings = []
    for i, (x, z) in enumerate(pts):
        if i == 0:
            dx, dz = pts[1][0] - x, pts[1][1] - z
        elif i == npts - 1:
            dx, dz = x - pts[i - 1][0], z - pts[i - 1][1]
        else:
            dx, dz = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dx, dz)
        tx, tz = dx / L, dz / L
        nx, nz = -tz, tx                    # in-plane normal (t x +Y)
        t = i / (npts - 1)
        w = w0 + (w1 - w0) * t
        h = h0 + (h1 - h0) * t
        ring = []
        for (u, v) in ((-0.45 * w, 0.5 * h), (0.45 * w, 0.5 * h), (0.5 * w, 0.0),
                       (0.45 * w, -0.5 * h), (-0.45 * w, -0.5 * h), (-0.5 * w, 0.0)):
            ring.append((x + nx * v, y + u, z + nz * v))
        rings.append(ring)
    loft(b, rings, [mat] * (npts - 1), [False] * (npts - 1), mat, mat)


def sweep_rod(b, pts, r, n, mat):
    """Continuous n-gon tube swept along a 3-D polyline (single closed shell; caps at both ends)."""
    pts = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            d = pts[1] - p
        elif i == len(pts) - 1:
            d = p - pts[i - 1]
        else:
            d = pts[i + 1] - pts[i - 1]
        dn = d.normalized()
        a = Vector((1, 0, 0)) if abs(dn.x) < 0.9 else Vector((0, 1, 0))
        u = dn.cross(a).normalized(); v = dn.cross(u).normalized()
        rings.append([(p.x + u.x * r * math.cos(TAU * k / n) + v.x * r * math.sin(TAU * k / n),
                       p.y + u.y * r * math.cos(TAU * k / n) + v.y * r * math.sin(TAU * k / n),
                       p.z + u.z * r * math.cos(TAU * k / n) + v.z * r * math.sin(TAU * k / n)) for k in range(n)])
    loft(b, rings, [mat] * (len(pts) - 1), [True] * (len(pts) - 1), mat, mat)


def lantern(b, cx, cy, cz, r, hh, body_mat="neon_amber", cap_mat="mega_trim", n=8):
    """Ribbed ovoid lantern (4-band 8-gon lathe + trim caps)."""
    prof = [(0.225 * r, 1.0 * hh), (0.75 * r, 0.654 * hh), (1.0 * r, 0.0),
            (0.75 * r, -0.654 * hh), (0.225 * r, -1.0 * hh)]
    lathe(b, cx, cy, [(pr, cz + dz) for (pr, dz) in prof], n, [body_mat] * 4, cap_mat, cap_mat, smooth=True)


# ============================================================================
# NODE 1: mortar_pod -- 12-tube firework mortar battery
# ============================================================================
def build_mortar_pod(b):
    # ---- plinth stack (embed 0.85; layered slab / dark skirt / trim armour belt) ----
    prism_z(b, chamfer_rect(*K.MP_PLINTH), -0.85, 0.80, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(*K.MP_SKIRT), -0.60, -0.10, 'mega_dark', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(*K.MP_BELT), 0.18, 0.62, 'mega_trim', 'mega_trim', 'mega_trim')
    # 4 chamfered corner buttress blocks + amber beacon lamps
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 3.55, sy * 2.85
            prism_z(b, chamfer_pts(1.7, 1.7, 0.35, px, py), 0.0, 1.50, 'mega_steel', 'mega_trim', 'mega_dark')
            octa(b, (px, py, 1.64), 0.20, 'neon_amber', rz=1.2)
    # front service hatch + amber strip
    box(b, 0.0, -3.95, 0.10, 2.8, 0.40, 1.3, 'mega_dark')
    box(b, 0.0, -4.12, 0.42, 1.8, 0.18, 0.18, 'neon_amber')
    # side cyan status strips on the trim belt
    for sx in (-1.0, 1.0):
        box(b, sx * 4.84, 0.0, 0.40, 0.14, 2.4, 0.22, 'neon_cyan')
    # front ramp step
    box(b, 0.0, -4.35, 0.02, 3.2, 1.10, 0.42, 'mega_hull')
    # rear power pack + vents + exhaust stack
    box(b, 0.0, 4.12, 0.20, 2.6, 0.75, 1.5, 'mega_steel')
    for sx in (-1.0, 1.0):
        box(b, sx * 0.65, 4.50, 0.35, 0.70, 0.12, 0.28, 'mega_dark')
    lathe(b, 0.85, 4.15, [(0.20, 0.80), (0.18, 1.95)], 6, ['mega_steel'], 'mega_dark', 'mega_trim')
    lathe(b, 0.85, 4.15, [(0.21, 1.72), (0.21, 1.90)], 6, ['neon_amber'], 'neon_amber', 'neon_amber')

    # ---- slew drum + trim flange + amber status ring ----
    lathe(b, 0.0, 0.05, [(3.00, 0.72), (3.00, 1.45)], 12, ['mega_steel'], 'mega_dark', 'mega_trim')
    lathe(b, 0.0, 0.05, [(3.35, 0.95), (3.35, 1.25)], 12, ['mega_trim'], 'mega_trim', 'mega_trim')
    lathe(b, 0.0, 0.05, [(3.30, 1.22), (3.30, 1.36)], 12, ['neon_amber'], 'neon_amber', 'neon_amber')
    # 4 brake / clamp blocks on the slew base
    for sx in (-1.0, 1.0):
        box(b, sx * 2.60, 0.05, 1.00, 1.30, 0.90, 0.75, 'mega_steel')
        box(b, 0.05, sx * 2.60, 1.00, 0.90, 1.30, 0.75, 'mega_steel')

    # ---- cradle: 3 stepped rails + twin cheek plates + trunnions + tie rods + actuators ----
    for (rname, ry, rz, elev) in K.MP_ROWS:
        box(b, 0.0, ry, rz - 0.30, 6.6, 0.62, 0.55, 'mega_steel')
    cheek = [(-1.95, 1.05), (1.95, 1.05), (1.95, 3.95), (0.95, 3.95),
             (0.95, 3.02), (-0.30, 3.02), (-0.30, 2.12), (-1.35, 2.12), (-1.95, 1.55)]
    prism_x(b, cheek, 2.95, 3.35, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_x(b, cheek, -3.35, -2.95, 'mega_hull', 'mega_dark', 'mega_dark')
    # trunnion hubs (10-gon discs, axis X) at the back-top of each cheek
    for sgn in (1.0, -1.0):
        lathe_axis(b, (sgn * 3.30, 1.50, 3.45), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (sgn, 0.0, 0.0),
                   [(0.58, 0.0), (0.50, 0.28)], 10, ['mega_steel'], 'mega_dark', 'mega_trim')
    # two cross tie rods between the cheeks
    cyl(b, (-3.15, 1.90, 3.60), (3.15, 1.90, 3.60), 0.09, 0.09, 6, 'mega_steel')
    cyl(b, (-3.15, -1.78, 1.32), (3.15, -1.78, 1.32), 0.09, 0.09, 6, 'mega_steel')
    # two elevation actuators (slew flange -> front rail)
    for sx in (-1.0, 1.0):
        cyl(b, (sx * 1.90, -2.30, 1.10), (sx * 1.90, -1.40, 1.55), 0.15, 0.12, 6, 'mega_steel')

    # ---- 12 mortar tubes (10-gon body + glow lip + trim muzzle collar + white shell cap) ----
    for t in K.mp_tubes():
        p0 = t["base_b"]; d = t["dir_b"]
        dv = Vector(d)
        a = Vector((0.0, 0.0, 1.0)) if abs(dv.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = dv.cross(a).normalized()
        v = dv.cross(u).normalized()
        ex = (u.x, u.y, u.z); ey = (v.x, v.y, v.z)
        acc = t["accent"]
        lathe_axis(b, p0, ex, ey, d,
                   [(0.47, 0.0), (0.44, 2.30), (0.42, 3.30), (0.42, K.MP_TUBE_LEN)],
                   10, ['mega_hull', 'mega_hull', acc], 'mega_dark', 'mega_trim')
        # loaded shell cap: separate CLOSED 6-gon neon_white solid (keeps neon_white primitive closed
        # so the integrated double-sided audit needs no new SHEET_MATERIALS name)
        lathe_axis(b, p0, ex, ey, d, [(0.415, 3.56), (0.415, 3.72)], 6, ['neon_white'],
                   'neon_white', 'neon_white')
        lathe_axis(b, p0, ex, ey, d,
                   [(K.MP_COLLAR_R, K.MP_COLLAR_D[0]), (K.MP_COLLAR_R, K.MP_COLLAR_D[1])],
                   8, ['mega_trim'], 'mega_dark', 'mega_trim')
        # trim base sleeve where the tube leaves the rack rail
        lathe_axis(b, p0, ex, ey, d, [(0.53, 0.30), (0.53, 0.58)], 8, ['mega_trim'],
                   'mega_dark', 'mega_trim')

    # ---- two ammo crates with trim straps on the plinth rear deck ----
    for sx in (-1.0, 1.0):
        box(b, sx * 1.55, 3.00, 1.10, 1.50, 0.90, 0.90, 'mega_hull')
        box(b, sx * 1.55, 3.00, 1.51, 0.34, 1.00, 0.14, 'mega_trim')

    # ---- control console + antenna ----
    box(b, 1.90, -3.05, 1.05, 1.20, 0.85, 0.65, 'mega_steel')
    box(b, 1.90, -3.06, 1.43, 0.90, 0.55, 0.14, 'neon_cyan')
    cyl(b, (2.42, -2.70, 1.30), (2.42, -2.70, 2.35), 0.055, 0.040, 6, 'mega_steel')
    octa(b, (2.42, -2.70, 2.42), 0.11, 'neon_amber')

    # ---- rear rack guard rail (2 rails + 2 end posts on the back step) ----
    for zz in (3.62, 4.18):
        cyl(b, (-3.05, 1.98, zz), (3.05, 1.98, zz), 0.06, 0.06, 4, 'mega_dark')
    for sx in (-2.9, 2.9):
        cyl(b, (sx, 1.98, 3.40), (sx, 1.98, 4.20), 0.06, 0.06, 4, 'mega_dark')


# ============================================================================
# NODE 2: lantern_rig -- 13.5 m lantern mast with 12 lanterns + light strings
# ============================================================================
def build_lantern_rig(b):
    # ---- base (embed 1.20) ----
    prism_z(b, chamfer_rect(4.6, 4.2, 0.85), -1.20, 0.65, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_z(b, chamfer_rect(5.0, 4.6, 0.90), 0.10, 0.52, 'mega_trim', 'mega_trim', 'mega_trim')
    prism_z(b, chamfer_rect(5.15, 4.75, 0.90), -1.05, -0.55, 'mega_dark', 'mega_dark', 'mega_dark')
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            px, py = sx * 1.75, sy * 1.55
            prism_z(b, chamfer_pts(1.1, 1.1, 0.25, px, py), 0.30, 1.15, 'mega_steel', 'mega_trim', 'mega_dark')
            octa(b, (px, py, 1.28), 0.17, 'neon_amber', rz=1.15)
    box(b, 0.0, -2.16, 0.05, 1.70, 0.34, 1.00, 'mega_dark')
    box(b, 0.0, -2.36, 0.22, 1.05, 0.24, 0.18, 'neon_amber')
    for sx in (-1.0, 1.0):
        box(b, sx * 2.56, 0.0, 0.36, 0.14, 2.00, 0.18, 'neon_cyan')

    # ---- tapered 4-chord square lattice mast ----
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cyl(b, (sx * 0.92, sy * 0.92, 0.55), (sx * 0.52, sy * 0.52, K.LR_MAST_TOP), 0.17, 0.11, 6, 'mega_steel')
    for z in K.LR_FRAMES_Z:
        so = K.lr_half_at(z) + 0.13
        rect_washer(b, so, so - 0.16, z - 0.14, z + 0.14, 'mega_steel')
    # top plate frame under the head drum
    so = K.lr_half_at(10.20) + 0.16
    rect_washer(b, so, so - 0.16, 10.05, 10.32, 'mega_steel')
    # 5 bays of diagonals (4-gon rods, phase 45 deg; trimmed 0.09 m at frame ends so adjacent
    # bays never overlap in-plane at the shared frame corner)
    lvl = [0.62] + list(K.LR_FRAMES_Z) + [10.20]
    for i in range(len(lvl) - 1):
        z0, z1 = lvl[i], lvl[i + 1]
        h0, h1 = K.lr_half_at(z0), K.lr_half_at(z1)
        # endpoints: pull in along the corner line for frame-to-frame ends
        f0 = 0.0 if i == 0 else 0.09
        f1 = 0.09
        # corner-line unit parameterisation: end A at (h0, z0), end B at (h1, z1)
        la = math.hypot(h1 - h0, z1 - z0)
        t0 = f0 / la; t1 = 1.0 - f1 / la
        ax = h0 + (h1 - h0) * t0; az0 = z0 + (z1 - z0) * t0
        bx = h0 + (h1 - h0) * t1; bz1 = z0 + (z1 - z0) * t1
        s = 1.0 if (i % 2 == 0) else -1.0
        segs = [((s * ax, ax, az0), (-s * bx, bx, bz1)),
                ((s * ax, -ax, az0), (-s * bx, -bx, bz1)),
                ((ax, s * ax, az0), (bx, -s * bx, bz1)),
                ((-ax, s * ax, az0), (-bx, -s * bx, bz1))]
        for (p0, p1) in segs:
            cylp(b, p0, p1, 0.055, 0.055, 4, 'mega_dark', phase=math.pi / 4.0)
    # collar bands (trim ring + neon strip)
    band_cols = [c for c, _ in K.LR_BANDS]
    for bi, (col, z) in enumerate(K.LR_BANDS):
        h = K.lr_half_at(z)
        rect_washer(b, h + 0.17, h - 0.05, z - 0.20, z + 0.20, 'mega_trim')
        rect_washer(b, h + 0.21, h + 0.02, z - 0.09, z + 0.09, col)
    # front ladder rungs (span between the front chords)
    for z in K.LR_LADDER_Z:
        h = K.lr_half_at(z)
        cylp(b, (-h, -h, z), (h, -h, z), 0.05, 0.05, 4, 'mega_dark', phase=math.pi / 4.0)

    # ---- head drum + flange + neck + finial lantern + spire ----
    lathe(b, 0.0, 0.0, [(1.05, 10.12), (0.90, 10.90)], 12, ['mega_steel'], 'mega_dark', 'mega_trim')
    lathe(b, 0.0, 0.0, [(1.20, 10.70), (1.20, 11.00)], 12, ['mega_trim'], 'mega_trim', 'mega_trim')
    lathe(b, 0.0, 0.0, [(0.16, 10.88), (0.16, 11.46)], 8, ['mega_steel'], 'mega_dark', 'mega_dark')
    lantern(b, 0.0, 0.0, 11.98, 0.52, 0.676, 'neon_amber', 'mega_trim', 8)
    lathe(b, 0.0, 0.0, [(0.20, 12.60), (0.20, 12.82)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
    cyl(b, (0.0, 0.0, 12.75), (0.0, 0.0, 13.58), 0.065, 0.035, 6, 'mega_steel')
    octa(b, (0.0, 0.0, 13.66), 0.16, 'neon_amber', rz=1.2)

    # ---- upturned arms (2 tiers x 2 sides) + tip spires ----
    for tier in ("upper", "lower"):
        pts = K.LR_ARM[tier]["pts"]
        w0, w1 = K.LR_ARM[tier]["w"]
        h0, h1 = K.LR_ARM[tier]["h"]
        for sgn in (1.0, -1.0):
            p2 = [(sgn * x, z) for (x, z) in pts]
            sweep_xz(b, p2, w0, w1, h0, h1, 'mega_hull')
            xt, zt = p2[-1]
            cyl(b, (xt - sgn * 0.06, 0.0, zt - 0.10), (xt + sgn * 0.10, 0.0, zt + 0.78),
                0.055, 0.030, 6, 'mega_steel')
            octa(b, (xt + sgn * 0.11, 0.0, zt + 0.86), 0.135, 'neon_amber', rz=1.2)
            # stay rod from mast to arm mid-span
            if tier == "upper":
                cyl(b, (sgn * 0.45, 0.0, 8.95), (sgn * 2.90, 0.0, 10.06), 0.055, 0.055, 4, 'mega_dark')
            else:
                cyl(b, (sgn * 0.48, 0.0, 6.90), (sgn * 2.20, 0.0, 7.66), 0.055, 0.055, 4, 'mega_dark')

    # ---- 12 lanterns: body + tassel + hanger rod ----
    for L in K.lr_lanterns():
        cx, cy, cz = L["center_b"]
        top = L["top_b"][2]
        hx, hy, hz = L["hang_from_b"]
        lantern(b, cx, 0.0, cz, K.LR_LANT_R, K.LR_LANT_HH, 'neon_amber', 'mega_trim', 8)
        # hanger rod from arm underside into the lantern top cap
        cyl(b, (hx, hy, hz + 0.10), (cx, 0.0, top - 0.06), 0.045, 0.045, 4, 'mega_dark')
        # tassel
        cyl(b, (cx, 0.0, cz - K.LR_LANT_HH + 0.08), (cx, 0.0, cz - K.LR_LANT_HH - K.LR_LANT_TASSEL),
            0.075, 0.030, 4, 'mega_trim')

    # ---- 4 sagging light strings with bulbs (continuous swept rods, bulbs on the nodes) ----
    swag_bulb_cols = ('neon_amber', 'neon_cyan', 'neon_magenta', 'neon_white')
    for si, (sgn, tier, x_end, z0, z1, sag) in enumerate(K.LR_SWAGS):
        pts = K.lr_swag_points(sgn, x_end, z0, z1, sag)
        sweep_rod(b, pts, 0.035, 4, 'mega_dark')
        for i in range(1, len(pts) - 1):
            px, py, pz = pts[i]
            octa(b, (px, py, pz), 0.105, swag_bulb_cols[(si + i) % 4], rz=1.15)


# ============================================================================
# NODE 3: stage_sign -- 13.6 x 10.2 m festival marquee sign on twin pylons
# ============================================================================
def build_stage_sign(b):
    px0 = K.SS_PYLON_X
    # ---- twin pylons ----
    for sgn in (-1.0, 1.0):
        px = sgn * px0
        prism_z(b, chamfer_pts(3.2, 3.0, 0.70, px, 0.0), -1.10, 0.70, 'mega_hull', 'mega_dark', 'mega_dark')
        prism_z(b, chamfer_pts(3.6, 3.4, 0.75, px, 0.0), 0.15, 0.58, 'mega_trim', 'mega_trim', 'mega_trim')
        prism_z(b, chamfer_pts(3.75, 3.55, 0.75, px, 0.0), -1.00, -0.45, 'mega_dark', 'mega_dark', 'mega_dark')
        for sy in (-1.0, 1.0):
            prism_z(b, chamfer_pts(1.6, 0.85, 0.22, px, sy * 1.05), 0.35, 1.30,
                    'mega_steel', 'mega_trim', 'mega_dark')
        # tapered 8-gon column
        lathe(b, px, 0.0, [(0.66, 0.55), (0.60, 2.80), (0.53, 5.60), (0.46, K.SS_PYLON_TOP)],
              8, ['mega_steel', 'mega_steel', 'mega_steel'], 'mega_dark', 'mega_trim')
        # collars / neon rings
        lathe(b, px, 0.0, [(0.78, 2.35), (0.78, 2.70)], 8, ['mega_trim'], 'mega_trim', 'mega_trim')
        lathe(b, px, 0.0, [(0.72, 3.60), (0.72, 3.86)], 8, ['neon_cyan' if sgn < 0 else 'neon_magenta'],
              'neon_cyan' if sgn < 0 else 'neon_magenta', 'neon_cyan' if sgn < 0 else 'neon_magenta')
        lathe(b, px, 0.0, [(0.68, 6.55), (0.68, 6.81)], 8, ['neon_magenta' if sgn < 0 else 'neon_cyan'],
              'neon_magenta' if sgn < 0 else 'neon_cyan', 'neon_magenta' if sgn < 0 else 'neon_cyan')
        # vertical light bars: amber on the front face, cyan on the outward face
        box(b, px, -0.62, 5.15, 0.14, 0.16, 2.40, 'neon_amber')
        box(b, px + sgn * 0.58, 0.0, 4.20, 0.16, 0.14, 2.40, 'neon_cyan')
        # 4 front ladder rungs across the 8-gon column
        for zr in (1.45, 1.95, 3.05, 4.05):
            cylp(b, (px - 0.24, -0.60, zr), (px + 0.24, -0.60, zr), 0.05, 0.05, 4, 'mega_dark',
                 phase=math.pi / 4.0)
        # finial: trim cap + spire + amber beacon
        lathe(b, px, 0.0, [(0.70, 8.30), (0.55, 8.74)], 8, ['mega_trim'], 'mega_dark', 'mega_trim')
        cyl(b, (px, 0.0, 8.66), (px, 0.0, 9.82), 0.070, 0.035, 6, 'mega_steel')
        octa(b, (px, 0.0, 9.90), 0.20, 'neon_amber', rz=1.25)

    # ---- low stage sill + trim lip + strips ----
    prism_y(b, chamfer_pts(10.4, 1.15, 0.28, 0.0, -0.45), -0.72, 0.72, 'mega_hull', 'mega_dark', 'mega_dark')
    prism_y(b, chamfer_pts(10.8, 0.32, 0.10, 0.0, 0.10), -0.78, 0.78, 'mega_trim', 'mega_trim', 'mega_trim')
    box(b, 0.0, -0.78, -0.32, 6.4, 0.20, 0.26, 'neon_amber')
    for sgn in (-1.0, 1.0):
        box(b, sgn * 4.60, -0.78, -0.32, 0.70, 0.20, 0.26, 'neon_cyan')

    # ---- board: back hull shell + trim aperture frame + dark face panel ----
    bz = K.SS_BOARD_Z
    prism_y(b, chamfer_pts(K.SS_BOARD_OUT[0], K.SS_BOARD_OUT[1], K.SS_BOARD_OUT[2], 0.0, bz),
            K.SS_HULL_Y[0], K.SS_HULL_Y[1], 'mega_hull', 'mega_dark', 'mega_dark')
    frame_washer_y(b,
                   chamfer_pts(K.SS_FRAME_OUT[0], K.SS_FRAME_OUT[1], K.SS_FRAME_OUT[2], 0.0, bz),
                   chamfer_pts(K.SS_FRAME_IN[0], K.SS_FRAME_IN[1], K.SS_FRAME_IN[2], 0.0, bz),
                   K.SS_FRAME_Y[0], K.SS_FRAME_Y[1], 'mega_trim')
    prism_y(b, chamfer_pts(K.SS_PANEL[0], K.SS_PANEL[1], K.SS_PANEL[2], 0.0, bz),
            K.SS_PANEL_Y[0], K.SS_PANEL_Y[1], 'mega_dark', 'mega_dark', 'mega_dark')

    # ---- firework emblem: medallion + 8 radial rays + 4 amber studs ----
    disc_y(b, 0.0, bz, -0.46, -0.10, 0.46, 8, 'mega_trim', 'mega_trim', 'mega_dark')
    disc_y(b, 0.0, bz, -0.52, -0.38, 0.29, 8, 'neon_white', 'neon_white', 'neon_white')
    em = K.SS_EMBLEM
    rmid = (em["r0"] + em["r1"]) * 0.5
    rlen = em["r1"] - em["r0"]
    for i in range(8):
        a = 45.0 * i
        ar = a * D2R
        cx = rmid * math.cos(ar)
        cz = bz + rmid * math.sin(ar)
        bar_xz(b, cx, em["y"], cz, a, rlen, em["width"], em["thick"], K.SS_EMBLEM_RAY_COLORS[i])
    for (dx, dz) in ((1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)):
        octa(b, (dx * K.SS_EMBLEM_STUD_R, -0.30, bz + dz * K.SS_EMBLEM_STUD_R), 0.13, 'neon_amber')

    # ---- left / right star-glyphs (4 bars + 2 diamond dots each) ----
    for sgn in (-1.0, 1.0):
        gx = sgn * K.SS_GLYPH_X
        for (dx, dz, ang, ln, wd) in K.SS_GLYPH_BARS:
            bar_xz(b, gx + dx, -0.26, bz + dz, ang, ln, wd, 0.32, 'neon_amber')
        for (dx, dz) in K.SS_GLYPH_DOTS:
            octa(b, (gx + dx, -0.30, bz + dz), 0.14, 'neon_cyan' if sgn < 0 else 'neon_magenta')

    # ---- crest fan: trim hub + neon core + 7 radial blades ----
    cvx, cvz = K.SS_CREST_PIVOT
    disc_y(b, cvx, cvz, -0.10, 0.44, 0.42, 8, 'mega_trim', 'mega_trim', 'mega_dark')
    disc_y(b, cvx, cvz, -0.18, 0.16, 0.27, 8, 'neon_white', 'neon_white', 'neon_white')
    cr0, cr1 = K.SS_CREST_R
    crmid = (cr0 + cr1) * 0.5
    crlen = cr1 - cr0
    for i, ang in enumerate(K.SS_CREST_ANGLES):
        ar = ang * D2R
        cx = cvx + crmid * math.cos(ar)
        cz = cvz + crmid * math.sin(ar)
        bar_xz(b, cx, 0.14, cz, ang, crlen, K.SS_CREST_W, 0.30, K.SS_CREST_COLORS[i])

    # ---- 22 marquee bulbs (top + bottom border rows) + 12 side border bulbs ----
    for bl in K.ss_marquee_bulbs():
        octa(b, (bl["x"], -0.36, bl["z"]), 0.13, bl["color"], rz=1.15)
    for sgn in (-1.0, 1.0):
        for k in range(6):
            zz = 4.35 + 0.56 * k
            col = K.SS_MARQUEE_COLORS[(k + (0 if sgn < 0 else 2)) % 4]
            octa(b, (sgn * 4.55, -0.36, zz), 0.12, col, rz=1.15)

    # ---- pylon / board clamps + braces + rear struts + ribs ----
    for sgn in (-1.0, 1.0):
        box(b, sgn * 4.55, 0.35, 8.42, 0.90, 0.70, 0.55, 'mega_steel')
        cyl(b, (sgn * 5.00, 0.30, 6.95), (sgn * 4.25, 0.30, 7.70), 0.085, 0.085, 6, 'mega_steel')
        cyl(b, (sgn * 5.00, 1.05, 0.55), (sgn * 4.25, 0.40, 3.55), 0.095, 0.095, 6, 'mega_steel')
        box(b, sgn * 2.40, 0.66, 5.75, 0.28, 0.24, 4.00, 'mega_trim')
    box(b, 0.0, 0.70, 4.40, 1.40, 0.35, 0.90, 'mega_dark')

    # ---- stage deck drum (top +0.38, embed 0.55) + trim/amber rings + 4 uplight cans ----
    dy = K.SS_DECK_CY
    lathe(b, 0.0, dy, [(2.35, -0.55), (2.35, 0.38)], 12, ['mega_hull'], 'mega_dark', 'mega_trim')
    lathe(b, 0.0, dy, [(2.50, -0.34), (2.50, 0.06)], 12, ['mega_trim'], 'mega_trim', 'mega_trim')
    lathe(b, 0.0, dy, [(2.44, 0.00), (2.44, 0.28)], 12, ['neon_amber'], 'neon_amber', 'neon_amber')
    for k in range(4):
        a = (45.0 + 90.0 * k) * D2R
        ux = 1.85 * math.cos(a)
        uy = dy + 1.85 * math.sin(a)
        box(b, ux, uy, 0.39, 0.42, 0.42, 0.42, 'mega_steel')
        octa(b, (ux, uy, 0.68), 0.115, 'neon_amber', rz=1.1)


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
    specs = [("mortar_pod", build_mortar_pod), ("lantern_rig", build_lantern_rig),
             ("stage_sign", build_stage_sign)]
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
        print("NODE %-11s tri=%5d (polys=%4d) verts=%5d faces=%5d bnd=%d nm=%d loose=%d deg=%d local bbox [%.2f %.2f %.2f]..[%.2f %.2f %.2f]"
              % (rec["name"], rec["tris"], len(b.f) - f0, rec["verts"], rec["faces"],
                 rec["boundary"], rec["nonmanifold"], rec["loose"], rec["degenerate"],
                 mn[0], mn[1], mn[2], mx[0], mx[1], mx[2]), flush=True)
        objs.append((ob, mn, mx))
    # lay the three kit nodes out apart along +X (GAP m gaps); each node's own origin stays its base centre
    cursor = 0.0
    for (ob, mn, mx) in objs:
        ob.location = (cursor - mn[0], 0.0, 0.0)
        print("PLACED %-11s x0=%.2f x1=%.2f" % (ob.name, cursor, cursor + (mx[0] - mn[0])), flush=True)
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
