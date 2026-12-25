#!/usr/bin/env python3
# m8 / RED STARBASE round-7 — mega_gate.glb  ("星门巨环门" / stargate mega ring gate)
# Run:  PYTHONHASHSEED=0 blender --background --python scripts/build_mega_gate.py [-- out.glb]
# Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.
#
# Layout (Blender space: X right, Y depth with -Y = the playfield-facing front, Z up):
#   ring  : torus centreline R=78, tube r=14, centred at z=100, ring plane = XZ (axis = Y -> glTF Z)
#           outer radius 92 (outer dia 184), inner radius 64
#   pylons: x in [68,94] (right) / [-94,-68] (left), y in [-20,20], z -30..230 (+ antenna to 243)
#   beam  : truss arms z 213.5..230 from each pylon crown into a central emitter core (x +-15, z 201..236)
#   base  : 190 x 70 platform, z -30..0 (top = y0). Cradle + deck hardware above z=0.
# Nodes (all at layout origin): gate_ring, gate_pylon_l, gate_pylon_r, gate_base
import bpy, bmesh, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "out"))
TEX = os.path.join(OUTDIR, "mega_gate_windows.png")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_gate.glb")
TAU = math.tau
D2R = math.pi / 180.0

# ---- master dimensions -----------------------------------------------------
R = 78.0          # ring centreline radius
RT = 14.0         # ring tube radius
YC = 100.0        # ring centre height
PX = 81.0         # pylon centre |x|
UVS = 16.0        # world metres per UV tile (mega_windows tile = 16 m)

# ============================================================================
# materials (shared round-7 palette; exactly 10 for this GLB)
# ============================================================================
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_trim",
             "mega_windows", "neon_cyan", "neon_magenta", "neon_amber", "neon_red"]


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
    pbr("mega_rust", (0.21, 0.10, 0.055), 0.40, 0.80)
    pbr("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40)
    pbr("neon_cyan", (0.018, 0.028, 0.032), 0.0, 0.35, (0.05, 0.92, 1.0), 5.0)
    pbr("neon_magenta", (0.028, 0.018, 0.028), 0.0, 0.35, (1.0, 0.08, 0.62), 5.0)
    pbr("neon_amber", (0.028, 0.024, 0.018), 0.0, 0.35, (1.0, 0.42, 0.05), 4.5)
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

    def part(self, verts, faces, mat, smooth=False, smooth_faces=None):
        """Add a closed solid. Winding is fixed by signed volume (reversed if inward)."""
        n = len(verts)
        cx = sum(p[0] for p in verts) / n
        cy = sum(p[1] for p in verts) / n
        cz = sum(p[2] for p in verts) / n
        vol = 0.0
        for f in faces:
            p0 = (verts[f[0]][0] - cx, verts[f[0]][1] - cy, verts[f[0]][2] - cz)
            for i in range(1, len(f) - 1):
                p1 = (verts[f[i]][0] - cx, verts[f[i]][1] - cy, verts[f[i]][2] - cz)
                p2 = (verts[f[i + 1]][0] - cx, verts[f[i + 1]][1] - cy, verts[f[i + 1]][2] - cz)
                vol += (p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
                        - p0[1] * (p1[0] * p2[2] - p1[2] * p2[0])
                        + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0]))
        if vol < 0:
            faces = [tuple(reversed(f)) for f in faces]
        base = len(self.v)
        for p in verts:
            self.v.append((float(p[0]), float(p[1]), float(p[2])))
        for k, f in enumerate(faces):
            sm = smooth if smooth_faces is None else smooth_faces[k]
            self.f.append((tuple(base + i for i in f), mat, sm))


# ---- 2D footprints ---------------------------------------------------------
def chamfer_rect(sx, sy, ch):
    hx, hy = sx * 0.5, sy * 0.5
    ch = min(ch, hx * 0.6, hy * 0.6)
    return [(hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch), (hx - ch, hy),
            (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy)]


def circle_pts(r, n, phase=0.0):
    return [(r * math.cos(phase + TAU * i / n), r * math.sin(phase + TAU * i / n)) for i in range(n)]


def band_prof(r_in, r_out, a0, a1, n):
    """Closed profile polygon in (radial-offset, axial) space: outer arc a0->a1, inner arc back."""
    outer = [(r_out * math.cos(a0 + (a1 - a0) * i / (n - 1)),
              r_out * math.sin(a0 + (a1 - a0) * i / (n - 1))) for i in range(n)]
    inner = [(r_in * math.cos(a1 + (a0 - a1) * i / (n - 1)),
              r_in * math.sin(a1 + (a0 - a1) * i / (n - 1))) for i in range(n)]
    return outer + inner


def rect_prof(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


# ---- primitives ------------------------------------------------------------
def poly_prism(b, pts, z0, z1, ox, oy, mat, smooth=True):
    n = len(pts)
    vs = [(ox + x, oy + y, z0) for x, y in pts] + [(ox + x, oy + y, z1) for x, y in pts]
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    faces.append(tuple(range(n, 2 * n))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def box(b, cx, cy, cz, sx, sy, sz, mat, rotz=0.0):
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    c, s = math.cos(rotz), math.sin(rotz)
    vs = []
    for dz in (-hz, hz):
        for dx, dy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            vs.append((cx + dx * c - dy * s, cy + dx * s + dy * c, cz + dz))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    b.part(vs, faces, mat)


def obb(b, c, u, v, w, mat):
    c = Vector(c); u = Vector(u); v = Vector(v); w = Vector(w)
    vs = []
    for sw in (-1, 1):
        for sv, su in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = c + u * su + v * sv + w * sw
            vs.append((p.x, p.y, p.z))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    b.part(vs, faces, mat)


def beam(b, p0, p1, w, h, mat, up=(0, 0, 1)):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    upv = Vector(up)
    s = dn.cross(upv)
    if s.length < 1e-6:
        s = dn.cross(Vector((1, 0, 0)))
    s.normalize()
    hv = s.cross(dn).normalized()
    obb(b, (p0 + p1) * 0.5, dn * (L * 0.5), s * (w * 0.5), hv * (h * 0.5), mat)


def cyl(b, p0, p1, r, n, mat, smooth=True, phase=0.0):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    a = Vector((1, 0, 0)) if abs(dn.x) < 0.9 else Vector((0, 1, 0))
    u = dn.cross(a).normalized(); v = dn.cross(u).normalized()
    vs = []
    for p in (p0, p1):
        for i in range(n):
            th = phase + TAU * i / n
            q = p + u * (r * math.cos(th)) + v * (r * math.sin(th))
            vs.append((q.x, q.y, q.z))
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    faces.append(tuple(range(n, 2 * n))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def ring_sweep(b, Rr, yc, profile, phi0, phi1, nseg, mat, closed=False, smooth=True):
    """Sweep a closed 2D profile (a = radial offset from Rr, b = axial Y) around the ring axis (Y)."""
    m = len(profile)
    nring = nseg if closed else nseg + 1
    vs = []
    for k in range(nring):
        phi = phi0 + (phi1 - phi0) * (k / nseg)
        cp, sp = math.cos(phi), math.sin(phi)
        for (a, bb) in profile:
            rad = Rr + a
            vs.append((rad * cp, bb, yc + rad * sp))
    faces, sf = [], []
    for k in range(nseg):
        k2 = (k + 1) % nring if closed else k + 1
        for i in range(m):
            i2 = (i + 1) % m
            faces.append((k * m + i, k * m + i2, k2 * m + i2, k2 * m + i)); sf.append(smooth)
    if not closed:
        faces.append(tuple(range(m - 1, -1, -1))); sf.append(False)
        faces.append(tuple(range((nring - 1) * m, nring * m))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def ring_pt(phi_deg, rad, axial=0.0, yc=YC):
    p = phi_deg * D2R
    return (rad * math.cos(p), axial, yc + rad * math.sin(p))


def ring_box(b, phi_deg, rad, axial, sr, sa, sarc, mat):
    """Oriented box on the ring: sr radial, sa axial (Y), sarc tangential arc length."""
    p = phi_deg * D2R
    er = Vector((math.cos(p), 0.0, math.sin(p)))
    ey = Vector((0.0, 1.0, 0.0))
    et = Vector((-math.sin(p), 0.0, math.cos(p)))
    c = Vector(ring_pt(phi_deg, rad, axial))
    obb(b, c, er * (sr * 0.5), ey * (sa * 0.5), et * (sarc * 0.5), mat)


def octa(b, c, r, mat, rz=1.0):
    cx, cy, cz = c
    vs = [(cx + r, cy, cz), (cx - r, cy, cz), (cx, cy + r, cz), (cx, cy - r, cz),
          (cx, cy, cz + r * rz), (cx, cy, cz - r * rz)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    b.part(vs, faces, mat)


# ============================================================================
# gate_ring : main ring + armour plates + clamps + inner glow track + halo +
#             top emitter core + suspension cables
# ============================================================================
def build_ring(b):
    # 1) main structural torus 72 x 16
    ring_sweep(b, R, YC, circle_pts(RT, 16), 0.0, TAU, 72, "mega_steel", closed=True)

    # 2) 18 outer armour plates (20 deg pitch, 18 deg arc, seams = 2 deg) + spine strip
    prof = band_prof(13.5, 15.4, -55 * D2R, 55 * D2R, 5)     # 10-pt curved slab profile
    for k in range(18):
        pc = 20.0 * k
        a0, a1 = (pc - 9.0) * D2R, (pc + 9.0) * D2R
        ring_sweep(b, R, YC, prof, a0, a1, 3, "mega_hull")
        # raised centre spine (trim)
        ring_sweep(b, R, YC, rect_prof(15.1, 16.0, -1.7, 1.7), (pc - 8.0) * D2R, (pc + 8.0) * D2R, 2, "mega_trim")
        # two small bolt pads near the plate ends (dark)
        for s in (-5.6, 5.6):
            ring_box(b, pc + s, 93.15, 0.0, 0.9, 4.6, 2.2, "mega_steel")

    # 3) 6 heavy structure clamps (every 60 deg) + beacon pod
    clamp_prof = [(5.5, -12.5), (18.0, -12.5), (19.5, -11.0), (19.5, 11.0),
                  (18.0, 12.5), (5.5, 12.5), (4.5, 11.0), (4.5, -11.0)]
    for k in range(6):
        pc = 30.0 + 60.0 * k
        ring_sweep(b, R, YC, clamp_prof, (pc - 4.5) * D2R, (pc + 4.5) * D2R, 3, "mega_trim")
        ring_box(b, pc, 97.6, 0.0, 1.6, 6.0, 6.6, "mega_dark")
        ring_box(b, pc, 98.6, 0.0, 0.9, 3.4, 4.0, "neon_red")
        # two side lugs on the clamp
        for s in (-8.2, 8.2):
            ring_box(b, pc, 96.6, s, 2.6, 2.2, 5.4, "mega_hull")

    # 3b) rim marker pods (amber, every 30 deg on the plate spines) + cyan spine glows
    for k in range(12):
        ring_box(b, 7.5 + 30.0 * k, 94.1, 0.0, 1.2, 2.4, 2.4, "neon_amber")
    for pc in (20.0, 80.0, 140.0, 200.0, 260.0, 320.0):
        ring_sweep(b, R, YC, rect_prof(15.8, 16.4, -0.9, 0.9),
                   (pc - 6.0) * D2R, (pc + 6.0) * D2R, 2, "neon_cyan")

    # 4) 4 outer truss fins (at 60/120/240/300 deg, between clamps)
    fin_prof = [(13.5, -2.4), (20.4, -2.4), (21.5, -1.2), (21.5, 1.2), (20.4, 2.4), (13.5, 2.4)]
    for pc in (60.0, 120.0, 240.0, 300.0):
        ring_sweep(b, R, YC, fin_prof, (pc - 1.7) * D2R, (pc + 1.7) * D2R, 2, "mega_hull")
        ring_box(b, pc, 99.3, 0.0, 1.0, 1.8, 3.4, "neon_amber")
        # diagonal tie back to the plates
        ring_box(b, pc, 94.2, 0.0, 2.0, 4.6, 6.0, "mega_dark")

    # 5) inner rim rails (dark lips flanking the glow track)
    for b0, b1 in ((8.4, 12.4), (-12.4, -8.4)):
        ring_sweep(b, R, YC, rect_prof(-13.6, -7.6, b0, b1), 0.0, TAU, 72, "mega_dark", closed=True)

    # 6) 24 inner glow segments (alternating cyan / magenta), 11 deg each on 15 deg pitch
    glow_prof = [(-17.6, 0.0), (-16.4, -3.2), (-13.6, -3.2), (-12.4, 0.0), (-13.6, 3.2), (-16.4, 3.2)]
    for k in range(24):
        pc = 15.0 * k
        mat = "neon_cyan" if (k % 2 == 0) else "neon_magenta"
        ring_sweep(b, R, YC, glow_prof, (pc - 5.6) * D2R, (pc + 5.6) * D2R, 3, mat)
        # dark emitter socket behind each glow arc
        ring_box(b, pc, 63.1, 0.0, 1.4, 8.2, 3.2, "mega_dark")

    # 7) inner halo ring (R=52, r=1.7, 64x6) + 8 spokes into the glow track
    ring_sweep(b, 52.0, YC, circle_pts(1.7, 8), 0.0, TAU, 64, "neon_cyan", closed=True)
    for k in range(8):
        ph = 45.0 * k
        cyl(b, ring_pt(ph, 51.0), ring_pt(ph, 63.0), 0.70, 12, "mega_trim")
        # small hub collar on the halo
        ring_box(b, ph, 52.0, 0.0, 3.2, 3.2, 2.6, "mega_trim")
        ring_box(b, ph, 61.0, 0.0, 2.0, 5.4, 2.4, "mega_dark")

    # 8) suspension cables (to the top-beam bottom chords z=216) + lugs
    for ph in (65.0, 77.0, 103.0, 115.0):
        x_top = 92.0 * math.cos(ph * D2R) * 0.94
        cyl(b, ring_pt(ph, 90.0), (x_top, 0.0, 216.0), 0.55, 12, "mega_trim")
        ring_box(b, ph, 93.9, 0.0, 2.2, 7.0, 5.0, "mega_dark")

    # 9) central emitter core on top of the ring
    poly_prism(b, chamfer_rect(30, 18, 4), 201.0, 236.0, 0, 0, "mega_steel")
    poly_prism(b, chamfer_rect(32.5, 20.5, 4.5), 209.0, 212.5, 0, 0, "mega_trim")
    poly_prism(b, chamfer_rect(27, 16, 3.5), 200.0, 203.5, 0, 0, "mega_dark")
    poly_prism(b, chamfer_rect(26, 15.5, 3.5), 231.5, 236.5, 0, 0, "mega_hull")
    # front lens (facing -Y = playfield)
    cyl(b, (0, -12.6, 221.0), (0, -8.6, 221.0), 8.2, 24, "mega_trim")
    cyl(b, (0, -13.4, 221.0), (0, -11.6, 221.0), 6.3, 24, "neon_amber")
    cyl(b, (0, -14.1, 221.0), (0, -12.9, 221.0), 2.5, 16, "neon_cyan")
    # rear lens
    cyl(b, (0, 8.6, 221.0), (0, 11.9, 221.0), 6.0, 20, "mega_trim")
    cyl(b, (0, 10.6, 221.0), (0, 12.5, 221.0), 4.2, 20, "neon_cyan")
    # side + front vertical slots
    for sx in (-1.0, 1.0):
        box(b, 15.05 * sx, 0.0, 219.0, 1.2, 5.6, 26.0, "neon_cyan")
        box(b, 11.6 * sx, -8.85, 219.5, 1.3, 1.2, 30.0, "neon_cyan")
        box(b, 11.6 * sx, 8.85, 219.5, 1.3, 1.2, 30.0, "neon_magenta")
    # crown mast + beacon + crossbars
    cyl(b, (0, 0, 236.0), (0, 0, 250.0), 0.9, 12, "mega_steel")
    octa(b, (0, 0, 251.6), 2.3, "neon_red", rz=1.25)
    box(b, 0, 0, 243.6, 6.6, 0.7, 0.7, "mega_trim")
    box(b, 0, 0, 244.0, 0.7, 6.6, 0.7, "mega_trim")
    # two thick hanger struts from core bottom into the ring crown
    for sx in (-1.0, 1.0):
        cyl(b, (6.5 * sx, 0, 202.4), (6.5 * sx, 0, 190.0), 1.10, 12, "mega_trim")


# ============================================================================
# gate_pylon_r / gate_pylon_l : tower + ring clamp arcs + stays + top-beam arm
# ============================================================================
def build_pylon(b, side, ident):
    sx = PX * side
    # --- stepped tower stack (each tier overlaps 0.5 m, different footprint -> no coplanar) ---
    poly_prism(b, chamfer_rect(26, 40, 5), -30.6, 3.0, sx, 0, "mega_dark")       # pile cap (buried to -30.6)
    poly_prism(b, chamfer_rect(27, 39, 3.8), 2.5, 10.5, sx, 0, "mega_hull")      # base plinth
    poly_prism(b, chamfer_rect(28.4, 40.4, 4.0), 5.8, 7.4, sx, 0, "neon_amber")  # plinth light band
    poly_prism(b, chamfer_rect(24, 34, 5), 10.0, 96.0, sx, 0, "mega_steel")      # lower shaft
    poly_prism(b, chamfer_rect(28.0, 38.0, 5.6), 92.0, 118.0, sx, 0, "mega_trim")  # ring hub band
    poly_prism(b, chamfer_rect(29.0, 39.0, 5.8), 103.2, 104.8, sx, 0, ident)     # hub neon band
    poly_prism(b, chamfer_rect(22, 32, 5), 117.5, 204.0, sx, 0, "mega_hull")     # upper shaft
    poly_prism(b, chamfer_rect(26.0, 36.0, 5.6), 203.5, 213.0, sx, 0, "mega_trim")  # shoulder
    poly_prism(b, chamfer_rect(27.2, 37.2, 5.8), 207.0, 208.4, sx, 0, ident)     # shoulder neon band
    poly_prism(b, chamfer_rect(20, 30, 5), 212.5, 227.0, sx, 0, "mega_steel")    # crown
    poly_prism(b, chamfer_rect(22.6, 32.6, 5.4), 219.4, 220.8, sx, 0, "mega_trim")
    poly_prism(b, chamfer_rect(15, 24, 4), 226.5, 230.5, sx, 0, "mega_hull")     # crown top
    poly_prism(b, chamfer_rect(16.4, 25.4, 4.2), 228.4, 229.4, sx, 0, "neon_amber")

    for z in (24.0, 40.0, 56.0, 72.0, 88.0):                                     # lower belts
        poly_prism(b, chamfer_rect(26.6, 36.6, 5.5), z - 0.7, z + 0.7, sx, 0, "mega_trim")
    for z in (133.0, 151.0, 169.0, 187.0):                                       # upper belts
        poly_prism(b, chamfer_rect(24.6, 34.6, 5.4), z - 0.65, z + 0.65, sx, 0, "mega_trim")

    # --- window strips + vertical neon slots ---------------------------------
    # front / back faces of lower shaft (y = -+17) and upper shaft (y = -+16)
    for ys in (-1.0, 1.0):
        # lower shaft
        yf = 17.0 * ys
        for dx in (-6.0, 6.0):
            box(b, sx + dx, yf + 0.05 * ys, 53.0, 4.6, 0.6, 76.0, "mega_windows")
        box(b, sx, yf + 0.05 * ys, 53.0, 2.0, 0.8, 80.0, ident if ys < 0 else "neon_amber")
        # upper shaft
        yf = 16.0 * ys
        for dx in (-5.5, 5.5):
            box(b, sx + dx, yf + 0.05 * ys, 161.0, 3.6, 0.6, 78.0, "mega_windows")
        box(b, sx, yf + 0.05 * ys, 161.5, 1.8, 0.75, 81.0, ident if ys < 0 else "neon_amber")

    # outer face strips (away from the ring)
    for (half, z0, z1, wy, soff, sw) in ((12.0, 15.0, 91.0, 5.5, 9.5, 1.6), (11.0, 122.0, 200.0, 5.2, 8.2, 1.5)):
        xf = sx + side * half
        zc = (z0 + z1) * 0.5; zl = z1 - z0
        box(b, xf + side * 0.05, 0.0, zc, 0.6, wy, zl, "mega_windows")
        for yy in (-soff, soff):
            box(b, xf + side * 0.05, yy, zc, 0.75, sw, zl + 1.0, ident)
    # inner face: extra strips beyond the ring shadow (lower z 13..33, upper z 166..200)
    xin2 = sx - side * 12.0
    box(b, xin2 - side * 0.05, 0.0, 23.0, 0.6, 5.5, 20.0, "mega_windows")
    for yy in (-8.5, 8.5):
        box(b, xin2 - side * 0.05, yy, 23.0, 0.75, 1.4, 21.0, ident)
    xin3 = sx - side * 11.0
    box(b, xin3 - side * 0.05, 0.0, 183.0, 0.6, 4.5, 34.0, "mega_windows")
    for yy in (-7.5, 7.5):
        box(b, xin3 - side * 0.05, yy, 184.0, 0.75, 1.4, 34.0, ident)

    # --- vertical corner neon strips on the four chamfer faces --------------
    for zc, hz, mx, my, nt in ((54.0, 39.0, 9.5, 14.5, 0.45), (162.0, 40.0, 8.5, 13.5, 0.42)):
        for cnx, cny in ((1.0, 1.0), (-1.0, 1.0), (-1.0, -1.0), (1.0, -1.0)):
            nrm = Vector((side * cnx * 0.70710678, cny * 0.70710678, 0.0))
            tan = Vector((0.0, 0.0, 1.0)).cross(nrm)
            ctr = Vector((sx + side * mx * cnx, my * cny, zc)) + nrm * 0.10
            obb(b, ctr, nrm * nt, tan * 1.45, Vector((0.0, 0.0, hz)), ident)

    # --- crown louver stack + hub marker lights ------------------------------
    for k in range(5):
        box(b, sx, -15.2, 214.2 + 2.0 * k, 14.0, 0.7, 0.9, "mega_dark")
    box(b, sx, -19.15, 99.0, 12.0, 0.7, 1.2, "neon_amber")
    for dx in (-10.0, 10.0):
        box(b, sx + dx, -19.15, 110.5, 2.4, 0.7, 1.6, "neon_red")

    # --- twin service pipes on the outer face (rust) + clamps ----------------
    px = sx + side * 13.0
    for yy in (-7.5, 7.5):
        cyl(b, (px, yy, 5.5), (px, yy, 226.0), 1.3, 12, "mega_rust")
        for z in (24.0, 40.0, 56.0, 72.0, 88.0, 133.0, 151.0, 169.0, 187.0):
            box(b, px, yy, z, 3.2, 3.6, 2.4, "mega_dark")

    # --- ring clamp arcs around the ring where it enters the pylon -----------
    if side > 0:
        spans = ((20.0, 44.0), (-44.0, -20.0))
    else:
        spans = ((136.0, 160.0), (200.0, 224.0))
    for (a0, a1) in spans:
        ring_sweep(b, R, YC, circle_pts(19.0, 10), a0 * D2R, a1 * D2R, 4, "mega_trim")
        ring_box(b, (a0 + a1) * 0.5, 97.4, 0.0, 1.5, 4.8, 3.2, "neon_amber")

    # --- diagonal stay cables from the shoulder into the ring ----------------
    anchor = (sx - side * 2.5, 0.0, 207.5)
    if side > 0:
        angs = (40.0, 62.0)
    else:
        angs = (140.0, 118.0)
    for ph in angs:
        cyl(b, anchor, ring_pt(ph, 90.4), 0.55, 12, "mega_trim")

    # --- base transformer block on the front of the plinth -------------------
    box(b, sx, -22.4, 3.2, 12.0, 5.0, 7.0, "mega_rust")
    box(b, sx, -25.0, 3.4, 8.0, 0.7, 2.4, "neon_amber")
    box(b, sx, -22.4, 6.6, 10.0, 6.0, 0.9, "mega_dark")

    # --- top-beam arm (Warren truss) from this pylon into the emitter core ----
    x0, x1 = 10.0, 86.0                       # inner (core) .. outer (crown) extents
    cx = (x0 + x1) * 0.5 * side
    box(b, cx, 0.0, 228.0, x1 - x0, 11.0, 4.0, "mega_steel")              # top chord
    bx0, bx1 = 12.0, 80.0
    box(b, (bx0 + bx1) * 0.5 * side, 0.0, 215.5, bx1 - bx0, 8.0, 4.0, "mega_steel")  # bottom chord
    for x in (24.0, 36.0, 48.0, 60.0, 72.0):
        box(b, side * x, 0.0, 221.5, 1.4, 5.5, 12.0, "mega_trim")
    bays = (24.0, 36.0, 48.0, 60.0)
    for k, xa in enumerate(bays):
        xb = xa + 12.0
        yo = 0.32 * (k % 2)          # stagger the two planes so crossing braces never share a plane
        if k % 2 == 0:
            beam(b, (side * xa, yo, 216.8), (side * xb, yo, 226.8), 0.9, 0.9, "mega_trim")
        else:
            beam(b, (side * xa, yo, 226.8), (side * xb, yo, 216.8), 0.9, 0.9, "mega_trim")
    box(b, side * 47.0, -5.75, 228.0, 62.0, 0.7, 1.3, ident)              # neon strip on the chord
    for x in (30.0, 48.0, 66.0):                                          # hanging lamp pods
        box(b, side * x, 0.0, 212.6, 2.6, 3.2, 3.0, "mega_dark")
        box(b, side * x, 0.0, 211.1, 1.6, 2.0, 1.0, ident)

    # --- crown antenna + beacon ---------------------------------------------
    cyl(b, (sx, -2.0, 230.0), (sx, -2.0, 243.0), 0.8, 10, "mega_steel")
    octa(b, (sx, -2.0, 244.3), 2.0, "neon_red", rz=1.2)
    box(b, sx, -2.0, 238.2, 5.0, 0.6, 0.6, "mega_trim")
    box(b, sx, -2.0, 238.55, 0.6, 5.0, 0.6, "mega_trim")


# ============================================================================
# gate_base : 190x70x30 platform (top z=0, buried to z=-30) + cradle + deck fit-out
# ============================================================================
def build_base(b):
    # --- platform slabs (max extents exactly 190 x 70, z -30..0) ---
    poly_prism(b, chamfer_rect(190, 70, 8), -30.0, -22.0, 0, 0, "mega_dark")
    poly_prism(b, chamfer_rect(186, 66, 8), -22.5, -4.0, 0, 0, "mega_steel")
    poly_prism(b, chamfer_rect(180, 60, 8), -4.5, 0.0, 0, 0, "mega_hull")

    # ribs on the long faces + short faces
    for ys in (-1.0, 1.0):
        for x in range(-84, 85, 14):
            box(b, float(x), 33.7 * ys, -13.25, 2.4, 2.4, 17.5, "mega_dark")
    for xs in (-1.0, 1.0):
        for y in (-18.0, 0.0, 18.0):
            box(b, 93.5 * xs, y, -13.25, 2.8, 2.4, 17.5, "mega_dark")

    # --- deck perimeter neon lines (embedded 0.45, proud 0.55) ---
    box(b, 0, -28.6, 0.05, 150, 0.9, 1.0, "neon_cyan")
    box(b, 0, 28.6, 0.05, 150, 0.9, 1.0, "neon_cyan")
    for xs in (-1.0, 1.0):
        box(b, 88.2 * xs, 0, 0.05, 0.9, 46, 1.0, "neon_cyan")
        box(b, 55.0 * xs, -21.5, 0.05, 30, 0.7, 0.9, "neon_magenta")

    # --- central cradle (4 stepped tiers the ring bottom plugs into) ---
    poly_prism(b, chamfer_rect(76, 50, 6), -0.35, 7.0, 0, 0, "mega_hull")
    poly_prism(b, chamfer_rect(60, 42, 6), 6.5, 15.0, 0, 0, "mega_steel")
    poly_prism(b, chamfer_rect(44, 34, 5), 14.5, 21.5, 0, 0, "mega_hull")
    poly_prism(b, chamfer_rect(30, 27, 4), 21.0, 28.0, 0, 0, "mega_trim")
    # cradle detail
    box(b, 0, -13.65, 24.8, 3.2, 0.8, 5.8, "neon_amber")
    for xs in (-1.0, 1.0):
        box(b, 22.2 * xs, 0, 18.0, 0.8, 5.0, 5.0, "neon_amber")
    box(b, 0, -17.15, 18.0, 26.0, 0.7, 1.2, "neon_cyan")
    box(b, 0, -21.15, 10.75, 34.0, 0.6, 5.0, "mega_windows")
    for xs in (-1.0, 1.0):
        box(b, 30.15 * xs, 0, 10.75, 0.6, 22.0, 5.0, "mega_windows")
    for dx in (-22.0, 0.0, 22.0):
        box(b, dx, -25.15, 3.2, 8.0, 0.7, 1.3, "neon_cyan")
    for xs in (-1.0, 1.0):
        box(b, 38.15 * xs, 0, 3.2, 0.7, 10.0, 1.3, "neon_amber")

    # --- front emitter bollards ---
    for xs in (-1.0, 1.0):
        x = 52.0 * xs
        poly_prism(b, chamfer_rect(6, 6, 1.5), -0.9, 17.0, x, -26.0, "mega_steel")
        box(b, x, -26.0, 17.1, 4.6, 4.6, 1.3, "mega_dark")
        box(b, x, -26.0, 17.9, 3.0, 3.0, 0.9, "neon_cyan")
        box(b, x, -29.05, 8.0, 2.0, 0.7, 9.0, "neon_amber")
        x = 81.0 * xs
        poly_prism(b, chamfer_rect(5, 5, 1.2), -0.9, 13.0, x, -26.5, "mega_steel")
        box(b, x, -26.5, 13.35, 2.8, 2.8, 1.2, "neon_amber")

    # --- front runway dashes ---
    for x in (-34.0, -20.0, 20.0, 34.0):
        box(b, x, -26.9, 0.05, 6.0, 0.7, 0.8, "neon_amber")

    # --- control halls (rear-left / rear-right) ---
    box(b, -66, 23.0, 3.7, 28.0, 11.5, 9.0, "mega_steel")
    box(b, -66, 23.0, 8.5, 29.5, 12.6, 1.1, "mega_trim")
    box(b, -68, 17.0, 5.0, 18.0, 0.6, 2.8, "mega_windows")
    box(b, -55.5, 17.05, 3.2, 3.0, 0.8, 5.4, "neon_amber")
    box(b, -73.0, 23.5, 9.7, 6.0, 5.0, 2.4, "mega_rust")
    box(b, -60.0, 22.5, 9.6, 4.5, 4.0, 2.4, "mega_rust")
    box(b, -70.0, 23.0, 11.0, 8.0, 0.7, 0.8, "neon_cyan")

    box(b, 66, 23.0, 2.8, 24.0, 11.5, 7.2, "mega_steel")
    box(b, 66, 23.0, 6.7, 25.5, 12.6, 1.1, "mega_trim")
    box(b, 66, 17.0, 4.2, 18.0, 0.6, 2.2, "mega_windows")
    box(b, 66, 16.85, 6.1, 16.0, 0.9, 0.8, "neon_cyan")
    cyl(b, (77.0, 26.5, 6.8), (77.0, 26.5, 19.0), 0.45, 10, "mega_steel")
    octa(b, (77.0, 26.5, 19.8), 1.2, "neon_red")

    # --- rear transformer banks (rust) with cooling fins ---
    for xs in (-1.0, 1.0):
        x = 44.0 * xs
        box(b, x, 23.5, 4.75, 16.0, 9.5, 11.3, "mega_rust")
        for dx in (-6.0, -3.0, 0.0, 3.0, 6.0):
            box(b, x + dx, 23.5, 5.2, 0.7, 10.4, 7.2, "mega_dark")
        box(b, x, 23.5, 10.6, 14.0, 8.0, 1.0, "mega_dark")
        box(b, x, 18.45, 4.5, 10.0, 0.9, 1.4, "neon_amber")

    # --- cable drums + rear manifold pipe ---
    for x0 in (-24.0, 18.0):
        cyl(b, (x0, 26.5, 2.9), (x0 + 7.0, 26.5, 2.9), 3.2, 16, "mega_rust")
        cyl(b, (x0 - 0.6, 26.5, 2.9), (x0 + 7.6, 26.5, 2.9), 1.1, 12, "mega_dark")
    cyl(b, (-50.0, 28.0, 2.0), (50.0, 28.0, 2.0), 0.9, 12, "mega_rust")
    for x in (-20.0, 0.0, 20.0):
        box(b, x, 28.15, 0.55, 2.0, 2.5, 2.7, "mega_dark")

    # --- power core block (rear centre, under the gate mouth) ---
    poly_prism(b, chamfer_rect(26, 14, 4), -1.24, 5.0, 0, 22.0, "mega_steel")
    box(b, 0, 22.0, 5.0, 18.0, 2.4, 0.8, "neon_cyan")
    for xs in (-1.0, 1.0):
        box(b, 13.2 * xs, 22.0, 2.6, 0.7, 5.4, 1.4, "neon_amber")
    box(b, 0, 14.85, 2.6, 14.0, 0.6, 1.2, "neon_magenta")

    # --- side emitter banks ---
    for xs in (-1.0, 1.0):
        x = 54.0 * xs
        box(b, x, 6.0, 3.1, 14.0, 22.0, 7.1, "mega_steel")
        box(b, x, 6.0, 6.95, 15.4, 23.4, 1.1, "mega_trim")
        box(b, x, -5.15, 4.0, 10.0, 0.6, 2.6, "mega_windows")
        box(b, x, 6.0, 7.7, 2.4, 18.0, 0.9, "neon_amber")

    # --- pump skids between power core and transformers ---
    for xs in (-1.0, 1.0):
        x = 24.5 * xs
        box(b, x, 22.0, 1.1, 10.0, 8.0, 5.4, "mega_rust")
        box(b, x, 22.0, 3.9, 6.0, 0.8, 0.8, "neon_amber")

    # --- 2 side landing / emitter pads ---------------------------------------
    for xs in (-1.0, 1.0):
        x = 72.0 * xs
        poly_prism(b, chamfer_rect(18.0, 18.0, 5.0), -0.4, 0.5, x, -11.5, "mega_dark")
        poly_prism(b, chamfer_rect(12.5, 12.5, 4.0), 0.25, 0.85, x, -11.5, "neon_amber")
        poly_prism(b, chamfer_rect(7.5, 7.5, 2.5), 0.7, 1.15, x, -11.5, "mega_dark")

    # --- front deck bollard lights -------------------------------------------
    for x in (-70.0, -48.0, -26.0, 26.0, 48.0, 70.0):
        box(b, x, -27.45, 0.25, 2.4, 1.1, 1.3, "mega_dark")
        box(b, x, -27.45, 1.1, 1.6, 0.7, 0.6, "neon_cyan")

    # --- power conduits from the cradle to the side banks ---------------------
    for xs in (-1.0, 1.0):
        box(b, 42.0 * xs, 2.0, 1.0, 14.0, 1.4, 1.2, "mega_rust")

    # --- roof vents on the side banks -----------------------------------------
    for xs in (-1.0, 1.0):
        for (dx, yy) in ((-3.4, 1.0), (3.4, 11.0)):
            box(b, 54.0 * xs + dx, yy, 8.15, 4.0, 3.5, 1.5, "mega_dark")

    # --- 4 corner beacon masts ---
    for xs in (-1.0, 1.0):
        for ys in (-1.0, 1.0):
            x, y = 84.5 * xs, 26.0 * ys
            box(b, x, y, 1.0, 4.0, 4.0, 2.8, "mega_dark")
            cyl(b, (x, y, 1.5), (x, y, 21.0), 0.55, 10, "mega_steel")
            box(b, x, y, 18.5, 4.2, 0.5, 0.5, "mega_trim")
            box(b, x, y, 12.0, 1.5, 1.5, 0.8, "neon_cyan")
            octa(b, (x, y, 22.0), 1.5, "neon_red")


# ============================================================================
# mesh finalisation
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
    # box-projected UVs in world metres / UVS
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

    br = B("gate_ring");     build_ring(br)
    bl = B("gate_pylon_l");  build_pylon(bl, -1.0, "neon_magenta")
    bp = B("gate_pylon_r");  build_pylon(bp, +1.0, "neon_cyan")
    bb = B("gate_base");     build_base(bb)

    obs = []
    for b in (br, bl, bp, bb):
        ob = make_object(b, mats)
        obs.append(ob)
        rec = self_check(ob)
        print("NODE %-14s verts=%5d faces=%5d tris=%5d boundary=%d nonmanifold=%d loose=%d degen=%d"
              % (rec["name"], rec["verts"], rec["faces"], rec["tris"], rec["boundary"],
                 rec["nonmanifold"], rec["loose"], rec["degenerate"]))

    # bbox report (world)
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    for ob in obs:
        for v in ob.data.vertices:
            for i in range(3):
                mn[i] = min(mn[i], v.co[i]); mx[i] = max(mx[i], v.co[i])
    print("BBOX blender min", [round(v, 2) for v in mn], "max", [round(v, 2) for v in mx])

    bpy.ops.object.select_all(action='DESELECT')
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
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
