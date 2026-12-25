#!/usr/bin/env python3
"""build_mega_holotower.py - RED STARBASE round-8, m6: mega_holotower.glb ("全息广播塔").

Blender 5.2 builder (run with .scratch/blender/squashfs-root/AppRun --background --python).
Deterministic: fixed constants only, no RNG, no set/dict iteration into geometry.

Single node `holotower_assembly` at its own base origin (Blender z=0 = glTF y=0, +Z up):
  base    90x90x60 stepped podium (buried -45 m): 3 chamfered tiers, amber/cyan waist belts,
          window bands, entrance portal + canopy + stair, roof slab + towers / tanks / vents /
          masts / pipes and the shaft collar
  shaft   hexagonal, 8 setback sections 61.4 -> 392 m (R 29.0 -> 12.4), trim hoops + neon collars,
          6 giant corner ribs (full height), 96 window panels + 48 vertical neon channels,
          2 open service galleries (188.6-191 / 276.6-279 m), rust service pipes on the rear face
  rings   3 emitter rings 266 / 326 / 386 m, dia 130 / 96 / 64 m, 6 m tall: chamfered main band
          (64/56/48 seg), 12 armour plates + 12 clamps + 12 inner glow arcs (cyan/magenta) +
          12 amber ticks + 6 truss spokes to the shaft + 6 emitter pods per ring
  crown   neck collar -> circular deck 394-400 (R 21, amber rim, railing band, 8 posts) ->
          pedestal -> neon_white crystal prism (408-430 m) in an amber ring cage ->
          large 36 m dish (tilted 38 deg, neon_white rim ring, amber feed horn, yoke) ->
          4 corner masts with crossbars + neon_red beacons (top 427.2 m)
  ads     2 side blades 18 x 56 m (z 118-174) on +X / -X, mega_ads atlas panels, steel frame,
          cyan/magenta neon edges, amber caps, spine + arms + diagonal braces

Materials: 12 shared-palette names (mega_dark, mega_steel, mega_hull, mega_rust, mega_trim,
mega_windows, mega_ads, neon_cyan, neon_magenta, neon_amber, neon_white, neon_red).
Every solid is a closed single-material shell -> every exported primitive is closed.
Coplanar-face avoidance: overlapping parallel faces are kept >= 0.45 m apart in plane offset
(audit copl_tol = size*0.0008 = 0.38 m) or have non-overlapping projections.
"""
import bpy
import math
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.abspath(os.path.join(HERE, "..", "out"))
TEX_W = os.path.join(OUTDIR, "tex", "mega_windows.png")
TEX_A = os.path.join(OUTDIR, "tex", "mega_ads_atlas.png")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTFILE = os.path.abspath(argv[0]) if argv else os.path.join(OUTDIR, "mega_holotower.glb")
TAU = math.tau
D2R = math.pi / 180.0
UVS = 16.0          # world metres per mega_windows tile (8x8 cells -> 2 m cell)
DARK_UV = (0.012, 0.988)
ADS_RECT_A = (0.046875, 0.0, 0.3671875, 1.0)     # PANEL_A px (48,0)-(376,1024)
ADS_RECT_B = (0.6328125, 0.0, 0.953125, 1.0)     # PANEL_B px (648,0)-(976,1024)

# ============================================================================
# materials
# ============================================================================
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_trim",
             "mega_windows", "mega_ads", "neon_cyan", "neon_magenta", "neon_amber",
             "neon_white", "neon_red"]


def build_materials():
    mats = {}

    def pbr(name, col, metal, rough, emis=None, estr=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = True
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

    def emissive_tex(name, col, metal, rough, texpath, estr):
        m = pbr(name, col, metal, rough)
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(texpath, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB"
        tex.interpolation = "Linear"
        tex.location = (b.location.x - 420, b.location.y - 80)
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = estr
        return m

    pbr("mega_dark", (0.015, 0.016, 0.022), 0.35, 0.55)
    pbr("mega_steel", (0.075, 0.085, 0.11), 0.85, 0.32)
    pbr("mega_hull", (0.16, 0.17, 0.20), 0.25, 0.68)
    pbr("mega_rust", (0.21, 0.10, 0.055), 0.40, 0.80)
    pbr("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40)
    pbr("neon_cyan", (0.010, 0.012, 0.016), 0.0, 0.40, (0.05, 0.92, 1.0), 5.0)
    pbr("neon_magenta", (0.010, 0.012, 0.016), 0.0, 0.40, (1.0, 0.08, 0.62), 5.0)
    pbr("neon_amber", (0.010, 0.012, 0.016), 0.0, 0.40, (1.0, 0.42, 0.05), 4.5)
    pbr("neon_white", (0.010, 0.012, 0.016), 0.0, 0.40, (0.85, 0.95, 1.0), 4.0)
    pbr("neon_red", (0.010, 0.012, 0.016), 0.0, 0.40, (1.0, 0.05, 0.03), 6.0)
    emissive_tex("mega_windows", (0.012, 0.014, 0.020), 0.20, 0.50, TEX_W, 2.6)
    emissive_tex("mega_ads", (0.010, 0.011, 0.016), 0.05, 0.35, TEX_A, 3.5)
    return mats


# ============================================================================
# mesh builder: one B collector, closed solids, winding fixed by signed volume
# ============================================================================
class B:
    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []   # (indices, mat, smooth, uvs_or_None)

    def part(self, verts, faces, mat, smooth=False, smooth_faces=None, face_uvs=None):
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
            if smooth_faces is not None:
                smooth_faces = list(reversed(smooth_faces))
            if face_uvs is not None:
                face_uvs = [list(reversed(u)) for u in face_uvs]
        base = len(self.v)
        for p in verts:
            self.v.append((float(p[0]), float(p[1]), float(p[2])))
        for k, f in enumerate(faces):
            sm = smooth if smooth_faces is None else smooth_faces[k]
            uvs = None if face_uvs is None else face_uvs[k]
            self.f.append((tuple(base + i for i in f), mat, sm, uvs))


# ---- footprints / profiles --------------------------------------------------
def chamfer_rect(sx, sy, ch):
    hx, hy = sx * 0.5, sy * 0.5
    ch = min(ch, hx * 0.6, hy * 0.6)
    return [(hx - ch, -hy), (hx, -hy + ch), (hx, hy - ch), (hx - ch, hy),
            (-hx + ch, hy), (-hx, hy - ch), (-hx, -hy + ch), (-hx + ch, -hy)]


def ngon_pts(r, n, phase=0.0):
    return [(r * math.cos(phase + TAU * i / n), r * math.sin(phase + TAU * i / n)) for i in range(n)]


def hex_pts(r):
    return ngon_pts(r, 6, 0.0)


# ---- primitives ------------------------------------------------------------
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


def cyl_taper(b, p0, p1, r0, r1, n, mat, smooth=True, phase=0.0):
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0; L = d.length; dn = d / L
    a = Vector((1, 0, 0)) if abs(dn.x) < 0.9 else Vector((0, 1, 0))
    u = dn.cross(a).normalized(); v = dn.cross(u).normalized()
    vs = []
    for (p, rr) in ((p0, r0), (p1, r1)):
        for i in range(n):
            th = phase + TAU * i / n
            q = p + u * (rr * math.cos(th)) + v * (rr * math.sin(th))
            vs.append((q.x, q.y, q.z))
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    faces.append(tuple(range(n, 2 * n))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def cyl(b, p0, p1, r, n, mat, smooth=True, phase=0.0):
    cyl_taper(b, p0, p1, r, r, n, mat, smooth, phase)


def octa(b, c, r, mat, rz=1.0):
    cx, cy, cz = c
    vs = [(cx + r, cy, cz), (cx - r, cy, cz), (cx, cy + r, cz), (cx, cy - r, cz),
          (cx, cy, cz + r * rz), (cx, cy, cz - r * rz)]
    faces = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    b.part(vs, faces, mat)


def prism(b, pts, z0, z1, mat, smooth=True):
    n = len(pts)
    vs = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    faces.append(tuple(range(n, 2 * n))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def frustum(b, pts0, z0, pts1, z1, mat, smooth=True):
    n = len(pts0)
    vs = [(x, y, z0) for x, y in pts0] + [(x, y, z1) for x, y in pts1]
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    faces.append(tuple(range(n, 2 * n))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def pyramid(b, pts, z0, apex, mat, smooth=True):
    """Closed pyramid: n-gon base at z0 + apex point (ax, ay, az)."""
    n = len(pts)
    vs = [(x, y, z0) for x, y in pts] + [tuple(apex)]
    faces, sf = [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n)); sf.append(smooth)
    faces.append(tuple(range(n - 1, -1, -1))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def sweep_z(b, Rc, prof, th0, th1, nseg, mat, closed=False, sf_prof=None):
    """Sweep a closed (radial offset a, z) profile around the Z axis.
    prof ordered CCW in (a, z): bottom -> outer -> top -> inner."""
    m = len(prof)
    nring = nseg if closed else nseg + 1
    vs = []
    for k in range(nring):
        th = th0 + (th1 - th0) * k / nseg
        c, s = math.cos(th), math.sin(th)
        for (a, zz) in prof:
            rad = Rc + a
            vs.append((rad * c, rad * s, zz))
    faces, sf = [], []
    for k in range(nseg):
        k2 = (k + 1) % nring if closed else k + 1
        for i in range(m):
            i2 = (i + 1) % m
            faces.append((k * m + i, k * m + i2, k2 * m + i2, k2 * m + i))
            sf.append(True if sf_prof is None else sf_prof[i])
    if not closed:
        faces.append(tuple(range(m - 1, -1, -1))); sf.append(False)
        faces.append(tuple(range((nring - 1) * m, nring * m))); sf.append(False)
    b.part(vs, faces, mat, smooth_faces=sf)


def ring_arc(b, Rc, z0, z1, a0, a1, th0, th1, nseg, mat, closed=False, smooth=True):
    prof = [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]
    sfp = [False, smooth, False, smooth]
    sweep_z(b, Rc, prof, th0, th1, nseg, mat, closed=closed, sf_prof=sfp)


def ring_box(b, Rr, zc, phi_deg, rad, w_rad, w_tan, w_z, mat):
    p = phi_deg * D2R
    er = Vector((math.cos(p), math.sin(p), 0.0))
    et = Vector((-math.sin(p), math.cos(p), 0.0))
    c = er * rad + Vector((0.0, 0.0, zc))
    obb(b, c, et * (w_tan * 0.5), Vector((0.0, 0.0, w_z * 0.5)), er * (w_rad * 0.5), mat)


def face_box(b, phi_deg, a_face, t_off, zc, w_t, w_z, thick, lift, mat, proj_uv=False):
    """Oriented box on a vertical prism face: radial normal at phi_deg, tangential offset t_off.
    proj_uv=True: smooth shading + one tangential/z projection for all faces so the 8 corners
    stay welded in the GLB (emissive panels; saves 16 verts per box)."""
    p = phi_deg * D2R
    n = Vector((math.cos(p), math.sin(p), 0.0))
    t = Vector((-math.sin(p), math.cos(p), 0.0))
    c = n * (a_face + lift) + t * t_off + Vector((0.0, 0.0, zc))
    u = t * (w_t * 0.5)
    v = Vector((0.0, 0.0, w_z * 0.5))
    w = n * (thick * 0.5)
    vs = []
    for sw in (-1, 1):
        for sv, su in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            q = c + u * su + v * sv + w * sw
            vs.append((q.x, q.y, q.z))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if not proj_uv:
        b.part(vs, faces, mat, smooth=False)
    else:
        uvs = [[((vs[i][0] * t.x + vs[i][1] * t.y) / UVS, vs[i][2] / UVS) for i in f] for f in faces]
        b.part(vs, faces, mat, smooth=True, face_uvs=uvs)


def ads_slab(b, c, n, t, w_half, h_half, th_half, rect):
    """Closed slab in mega_ads: +n face maps to rect, every other face to DARK_UV."""
    c = Vector(c); n = Vector(n).normalized(); t = Vector(t).normalized()
    u = t * w_half
    v = Vector((0.0, 0.0, 1.0)) * h_half
    w = n * th_half
    vs = []
    for sw in (-1, 1):
        for sv, su in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = c + u * su + v * sv + w * sw
            vs.append((p.x, p.y, p.z))
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    u0, v0, u1, v1 = rect
    front_uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    dk = [DARK_UV] * 4
    face_uvs = [dk, front_uv, dk, dk, dk, dk]
    b.part(vs, faces, "mega_ads", smooth=False, face_uvs=face_uvs)


# ============================================================================
# master layout
# ============================================================================
BURIAL = -45.0
# section z-ranges overlap by 0.8 m so adjacent caps never share a plane
SECS = [(61.4, 100.8, 29.0), (100.0, 140.8, 26.2), (140.0, 180.8, 23.6), (180.0, 220.8, 21.2),
        (220.0, 260.8, 19.0), (260.0, 300.8, 16.8), (300.0, 340.8, 14.6), (340.0, 392.0, 12.4)]
RINGS = [(266.0, 65.0, 64), (326.0, 48.0, 56), (386.0, 32.0, 48)]
HOOP_NEON = ["neon_cyan", "neon_magenta", "neon_amber", "neon_cyan",
             "neon_magenta", "neon_amber", "neon_cyan"]
SLOT_COL = ["neon_cyan", "neon_magenta", "neon_cyan", "neon_magenta",
            "neon_cyan", "neon_amber", "neon_magenta", "neon_cyan"]
HEX_FACE_PHASE = 30.0      # flat-face normals at 30 + 60k deg


def shaft_R(z):
    for (z0, z1, R) in SECS:
        if z0 <= z <= z1:
            return R
    return SECS[-1][2] if z > SECS[-1][1] else SECS[0][2]


# ============================================================================
# 1) base podium  (-45 .. 63 m)
# ============================================================================
def build_base(b):
    # ---- foundation / apron / plinth ----
    prism(b, chamfer_rect(86, 86, 12), BURIAL, 2.4, "mega_dark")
    prism(b, chamfer_rect(102, 102, 14), -0.6, 2.0, "mega_dark")
    prism(b, chamfer_rect(94, 94, 12), 1.4, 8.6, "mega_steel")

    # ---- tier 1: 90 x 90, z 7.8 .. 27.2 ----
    prism(b, chamfer_rect(90, 90, 11), 7.8, 27.2, "mega_hull")
    prism(b, chamfer_rect(93.0, 93.0, 11.5), 11.6, 13.5, "neon_amber")      # amber waist belt (1.5 proud)
    prism(b, chamfer_rect(93.0, 93.0, 11.5), 25.7, 27.9, "mega_trim")       # top cornice (1.5 proud)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(b, sx * 40.6, sy * 40.6, 17.8, 6.2, 6.2, 21.6, "mega_trim")  # corner pilasters z 7.0..28.6
    # mid-face pilasters (protrude 2.0 through the belt): front/back at x=+-13.5, sides at y=+-8.5
    for x in (-13.5, 13.5):
        box(b, x, -45.0, 17.9, 2.2, 4.0, 17.0, "mega_trim")                 # y -47..-43, z 9.4..26.4
        box(b, x, 45.0, 17.9, 2.2, 4.0, 17.0, "mega_trim")
    for y in (-8.5, 8.5):
        box(b, 45.0, y, 17.9, 4.0, 2.2, 17.0, "mega_trim")
        box(b, -45.0, y, 17.9, 4.0, 2.2, 17.0, "mega_trim")

    # window bands + neon accents (radial 44.70..45.60)
    for x in (-25.5, 25.5):
        face_box(b, 270.0, 45.0, x, 19.8, 11.0, 10.4, 0.9, 0.15, "mega_windows", proj_uv=True)
    for x in (-21.5, 21.5):
        face_box(b, 90.0, 45.0, x, 19.8, 13.0, 10.4, 0.9, 0.15, "mega_windows", proj_uv=True)
    for y in (-21.5, 21.5):
        face_box(b, 0.0, 45.0, y, 19.8, 13.0, 10.4, 0.9, 0.15, "mega_windows", proj_uv=True)
        face_box(b, 180.0, 45.0, y, 19.8, 13.0, 10.4, 0.9, 0.15, "mega_windows", proj_uv=True)
    face_box(b, 90.0, 45.0, 0.0, 19.8, 1.2, 10.8, 0.9, 0.18, "neon_cyan", proj_uv=True)
    face_box(b, 0.0, 45.0, 0.0, 19.8, 1.2, 10.8, 0.9, 0.18, "neon_cyan", proj_uv=True)
    face_box(b, 180.0, 45.0, 0.0, 19.8, 1.2, 10.8, 0.9, 0.18, "neon_magenta", proj_uv=True)

    # ---- entrance portal on the front (-Y = glTF +Z) ----
    box(b, 0.0, -45.0, 16.8, 18.0, 2.0, 14.8, "mega_trim")                 # frame y -46.0..-44.0, z 9.4..24.2
    box(b, 0.0, -46.45, 16.4, 12.6, 1.2, 12.8, "neon_cyan")                # door core y -47.05..-45.85, z 10..22.8
    for x in (-4.2, 4.2):
        box(b, x, -47.05, 16.4, 0.9, 1.3, 12.0, "mega_dark")               # mullions y -47.7..-46.4, z 10.4..22.4
    box(b, 0.0, -47.6, 16.0, 13.0, 0.8, 0.9, "mega_dark")                  # transom y -48.0..-47.2, z 15.55..16.45
    box(b, 0.0, -47.6, 22.0, 14.0, 0.8, 0.9, "neon_amber")                 # lintel y -48.0..-47.2, z 21.55..22.45
    box(b, 0.0, -47.9, 25.4, 26.0, 4.4, 1.2, "mega_steel")                 # canopy y -50.1..-45.7, z 24.8..26.0
    box(b, 0.0, -49.6, 24.4, 23.0, 0.7, 0.7, "neon_cyan")                  # canopy edge light z 24.05..24.75
    for sx in (-1, 1):
        beam(b, (sx * 10.8, -45.2, 20.6), (sx * 10.8, -49.4, 24.6), 0.9, 0.9, "mega_steel")
        box(b, sx * 11.8, -46.6, 10.6, 1.5, 1.5, 4.0, "mega_trim")         # guard posts z 8.6..12.6
    # stair (4 steps down to ground)
    steps = [(6.5, 8.6, -49.6, 2.6, 20.4, "mega_hull"), (4.4, 6.6, -51.4, 2.6, 21.4, "mega_dark"),
             (2.3, 4.5, -53.2, 2.6, 22.4, "mega_hull"), (0.2, 2.4, -55.0, 2.6, 23.4, "mega_dark")]
    for (za, zb, yc, dy, sw, mat) in steps:
        box(b, 0.0, yc, (za + zb) * 0.5, sw, dy, zb - za, mat)

    # ---- tier 2: 72 x 72, z 26.6 .. 45.4 ----
    prism(b, chamfer_rect(72, 72, 9), 26.6, 45.4, "mega_steel")
    prism(b, chamfer_rect(74.6, 74.6, 9.3), 30.0, 31.7, "neon_amber")       # 1.3 proud belt
    prism(b, chamfer_rect(74.6, 74.6, 9.3), 43.5, 45.9, "mega_trim")        # 1.3 proud cornice
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(b, sx * 34.0, sy * 34.0, 36.3, 5.2, 5.2, 19.4, "mega_trim")  # z 26.6..46.0
    faces4 = [(270.0, "neon_magenta"), (90.0, "neon_magenta"), (0.0, "neon_cyan"), (180.0, "neon_cyan")]
    for (phi, ncol) in faces4:
        a_face = 36.0
        for t in (-12.6, 12.6):
            face_box(b, phi, a_face, t, 37.8, 11.2, 10.4, 0.9, 0.15, "mega_windows", proj_uv=True)
        face_box(b, phi, a_face, 0.0, 37.8, 1.2, 12.0, 0.9, 0.18, ncol, proj_uv=True)

    # ---- tier 3: 56 x 56, z 44.6 .. 60.4 ----
    prism(b, chamfer_rect(56, 56, 8), 44.6, 60.4, "mega_hull")
    prism(b, chamfer_rect(58.6, 58.6, 8.4), 57.0, 58.7, "neon_cyan")        # 1.3 proud belt
    for (phi, _c) in faces4:
        a_face = 28.0
        for t in (-10.2, 10.2):
            face_box(b, phi, a_face, t, 52.2, 8.6, 9.2, 0.9, 0.15, "mega_windows", proj_uv=True)
        face_box(b, phi, a_face, 0.0, 52.2, 1.1, 11.4, 0.9, 0.18, "neon_amber", proj_uv=True)

    # ---- roof slab (chamfer 58) z 59.9 .. 62.6 + front light bar ----
    prism(b, chamfer_rect(58, 58, 8), 59.9, 62.6, "mega_trim")
    box(b, 0.0, -29.15, 61.3, 40.0, 0.9, 0.7, "neon_amber")                 # embedded in slab front wall

    # ---- roof deck equipment (sits on slab top z=62.6) ----
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 21.5, sy * 21.5
            box(b, cx, cy, 65.2, 6.6, 6.6, 6.6, "mega_steel")               # z 61.9..68.5
            box(b, cx, cy, 68.5, 7.6, 7.6, 1.2, "mega_trim")                # cap z 67.9..69.1
            box(b, cx - sx * 3.25, cy, 65.3, 0.5, 3.8, 4.2, "mega_windows")  # z 63.2..67.4
            box(b, cx, cy - sy * 3.25, 65.3, 3.8, 0.5, 4.2, "mega_windows")
            cyl_taper(b, (cx, cy, 68.6), (cx, cy, 75.6), 0.55, 0.30, 10, "mega_steel")
            octa(b, (cx, cy, 76.6), 1.15, "neon_red", rz=1.3)
    # cooling tanks (rust) + band + cone
    for sx in (-1, 1):
        cyl(b, (sx * 10.5, -20.5, 62.2), (sx * 10.5, -20.5, 69.0), 2.5, 16, "mega_rust")
        cyl(b, (sx * 10.5, -20.5, 66.9), (sx * 10.5, -20.5, 67.8), 2.85, 16, "mega_trim")
        cyl_taper(b, (sx * 10.5, -20.5, 68.5), (sx * 10.5, -20.5, 70.7), 2.5, 0.9, 16, "mega_steel")
    # vents + transformer block at the back
    for sx in (-1, 1):
        box(b, sx * 13.5, 20.0, 64.7, 5.0, 4.0, 3.2, "mega_dark")          # z 63.1..66.3
        box(b, sx * 13.5, 20.0, 66.3, 5.6, 4.6, 1.0, "mega_trim")          # z 65.8..66.8
    box(b, 0.0, 6.0, 64.8, 9.0, 5.0, 3.4, "mega_rust")                     # z 63.1..66.5
    box(b, 0.0, 6.0, 66.475, 9.6, 5.6, 0.95, "mega_trim")                  # z 66.0..66.95
    # service pipes deck -> shaft collar
    for sx in (-1, 1):
        cyl(b, (sx * 6.5, 13.5, 62.0), (sx * 6.5, 13.5, 70.0), 0.75, 12, "mega_rust")
    # shaft base collar (hex 30.8, z 60.9..64.5) + amber band (hex 31.4, z 63.3..64.0)
    prism(b, hex_pts(30.8), 60.9, 64.5, "mega_trim")
    prism(b, hex_pts(31.4), 63.3, 64.0, "neon_amber")

    # ---- 4 corner buttresses: diagonal flying beam + footing pad + amber inlay ----
    for k in range(4):
        th = (45.0 + 90.0 * k) * D2R
        er = Vector((math.cos(th), math.sin(th), 0.0))
        et = Vector((-math.sin(th), math.cos(th), 0.0))
        beam(b, er * 50.0 + Vector((0, 0, 25.0)), er * 61.0 + Vector((0, 0, 2.0)), 7.0, 5.0, "mega_steel", up=(0, 0, 1))
        obb(b, er * 60.5 + Vector((0, 0, 0.8)), et * 5.0, Vector((0, 0, 2.7)), er * 5.0, "mega_dark")
        obb(b, er * 60.5 + Vector((0, 0, 3.75)), et * 3.0, Vector((0, 0, 0.45)), er * 3.0, "mega_trim")
        obb(b, er * 60.5 + Vector((0, 0, 4.5)), et * 1.4, Vector((0, 0, 0.35)), er * 1.4, "neon_amber")


# ============================================================================
# 2) hexagonal shaft  (61.4 .. 392 m)
# ============================================================================
def build_shaft(b):
    # ---- 8 setback sections (z ranges overlap 0.8 m) ----
    for i, (z0, z1, R) in enumerate(SECS):
        mat = "mega_steel" if i < 4 else "mega_hull"
        prism(b, hex_pts(R), z0, z1, mat)
    # ---- trim hoops + neon collars at the 7 section joints ----
    for i in range(1, len(SECS)):
        zc = SECS[i][0]
        Rlo = SECS[i - 1][2]
        prism(b, hex_pts(Rlo + 1.35), zc - 1.7, zc + 1.7, "mega_trim")
        prism(b, hex_pts(Rlo + 1.05), zc + 1.25, zc + 2.45, HOOP_NEON[i - 1])
    # ---- 6 giant corner ribs (full height, vertical within each section) ----
    for k in range(6):
        th = 60.0 * k * D2R
        er = Vector((math.cos(th), math.sin(th), 0.0))
        et = Vector((-math.sin(th), math.cos(th), 0.0))
        for i, (z0, z1, R) in enumerate(SECS):
            zz0 = z0 - (0.8 if i == 0 else 0.45)
            zz1 = z1 + (0.9 if i == 7 else 0.45)
            w_t = 5.4 - 0.42 * i
            c = er * (R + 0.85) + Vector((0.0, 0.0, (zz0 + zz1) * 0.5))
            obb(b, c, er * 1.0, et * (w_t * 0.5), Vector((0.0, 0.0, (zz1 - zz0) * 0.5)), "mega_steel")
        # rib collars above the hoops at z = 142, 222, 302, 344
        for (zc_arr, idx) in ((144.0, 2), (224.0, 4), (304.0, 6), (346.0, 7)):
            Rr = SECS[idx][2]
            w_t = (5.4 - 0.42 * idx) + 1.3
            c = er * (Rr + 1.35) + Vector((0.0, 0.0, zc_arr))
            obb(b, c, er * 2.25, et * (w_t * 0.5), Vector((0.0, 0.0, 1.05)), "mega_dark")
        # amber tick on the highest collar (proud of its outer face)
        c = er * (SECS[7][2] + 3.55) + Vector((0.0, 0.0, 346.0))
        obb(b, c, er * 0.65, et * 0.7, Vector((0.0, 0.0, 0.5)), "neon_amber")

    # ---- face window panels + vertical neon channels ----
    for i, (z0, z1, R) in enumerate(SECS):
        a_face = R * math.cos(30.0 * D2R)
        zc = (z0 + z1) * 0.5
        wz = (z1 - z0) * 0.70
        for k in range(6):
            phi = HEX_FACE_PHASE + 60.0 * k
            for t in (-R * 0.235, R * 0.235):
                face_box(b, phi, a_face, t, zc, R * 0.27, wz, 0.9, 0.15, "mega_windows", proj_uv=True)
            face_box(b, phi, a_face, 0.0, zc, max(0.9, R * 0.045), (z1 - z0) * 0.78,
                     0.9, 0.18, SLOT_COL[i], proj_uv=True)

    # ---- 2 open service galleries (hex slabs + glow belt + dark under-band + brackets) ----
    for (zg, idx, belt) in ((189.8, 3, "neon_amber"), (277.8, 5, "neon_cyan")):
        Rg = SECS[idx][2]
        prism(b, hex_pts(Rg + 4.4), zg - 1.2, zg + 1.2, "mega_hull")        # slab
        prism(b, hex_pts(Rg + 4.9), zg + 0.7, zg + 1.8, belt)               # glow belt
        prism(b, hex_pts(Rg + 4.7), zg - 2.4, zg - 0.6, "mega_dark")        # dark under-band
        for k in range(6):
            th = (30.0 + 60.0 * k) * D2R
            er = Vector((math.cos(th), math.sin(th), 0.0))
            p0 = er * (Rg * 0.80) + Vector((0.0, 0.0, zg - 2.0))
            p1 = er * (Rg + 2.6) + Vector((0.0, 0.0, zg + 0.4))
            beam(b, p0, p1, 1.5, 1.0, "mega_steel")

    # ---- rust service pipes on the back face (phi=90), sections 0..3 ----
    phi = 90.0 * D2R
    n = Vector((math.cos(phi), math.sin(phi), 0.0))
    t = Vector((-math.sin(phi), math.cos(phi), 0.0))
    for i in range(4):
        z0, z1, R = SECS[i]
        a_face = R * math.cos(30.0 * D2R)
        for s in (-1, 1):
            c = n * (a_face + 0.85) + t * (s * R * 0.43)
            cyl(b, (c.x, c.y, z0 + 2.2), (c.x, c.y, z1 - 0.4), 0.85, 12, "mega_rust")
            obb(b, c + Vector((0.0, 0.0, (z0 + z1) * 0.5)),
                t * 1.2, Vector((0.0, 0.0, 0.55)), n * 0.55, "mega_dark")


# ============================================================================
# 3) three emitter rings
# ============================================================================
def build_ring(b, zc, Rn, nseg):
    a_in = -3.2
    # main chamfered band: profile CCW in (a, z)
    band = [(a_in, zc - 3.0), (-1.1, zc - 3.0), (0.0, zc - 1.9), (0.0, zc + 1.9),
            (-1.1, zc + 3.0), (a_in, zc + 3.0)]
    sfp = [False, True, True, True, False, True]
    sweep_z(b, Rn, band, 0.0, TAU, nseg, "mega_steel", closed=True, sf_prof=sfp)

    # 12 outer armour plates (30 deg pitch, 19 deg arc, 3 sub-segments)
    plate = [(a_in + 0.5, zc - 3.6), (1.1, zc - 3.6), (1.1, zc + 3.6), (a_in + 0.5, zc + 3.6)]
    psp = [False, True, False, True]
    for k in range(12):
        pc = 30.0 * k
        sweep_z(b, Rn, plate, (pc - 9.5) * D2R, (pc + 9.5) * D2R, 3, "mega_hull", sf_prof=psp)

    # 12 clamps (at 15 deg + 30k) wrapping the band, radial Rn-4.2..Rn+1.6, z +-1.6
    clamp = [(a_in - 1.0, zc - 1.6), (1.6, zc - 1.6), (1.6, zc + 1.6), (a_in - 1.0, zc + 1.6)]
    csp = [False, True, False, True]
    for k in range(12):
        pc = 15.0 + 30.0 * k
        sweep_z(b, Rn, clamp, (pc - 2.6) * D2R, (pc + 2.6) * D2R, 2, "mega_trim", sf_prof=csp)
        # amber tick on the clamp: radial Rn+1.0..Rn+2.2 (crosses clamp outer face Rn+1.6)
        ring_box(b, Rn, zc, pc, Rn + 1.6, 1.2, 1.3, 1.0, "neon_amber")

    # 12 inner glow arcs: alternating cyan / magenta (22 deg arc, 8 deg gaps), radial Rn-4.1..Rn-2.6
    for k in range(12):
        pc = 30.0 * k
        mat = "neon_cyan" if (k % 2 == 0) else "neon_magenta"
        ring_arc(b, Rn, zc - 1.35, zc + 1.35, a_in - 0.9, a_in + 0.6,
                 (pc - 11.0) * D2R, (pc + 11.0) * D2R, 4, mat)

    # 6 emitter pods on the outer rim (30 + 60k): radial Rn+0.4..Rn+3.8, z +-1.4
    for k in range(6):
        pc = 30.0 + 60.0 * k
        ring_box(b, Rn, zc, pc, Rn + 2.1, 3.4, 3.4, 2.8, "mega_dark")
        ring_box(b, Rn, zc, pc, Rn + 3.8, 1.2, 1.6, 1.5, "neon_white")     # spans Rn+3.2..Rn+4.4

    # 6 truss spokes from the ring inner edge to the shaft (hex vertex angles)
    rs = shaft_R(zc)
    r_in = rs + 0.3
    r_out = Rn + a_in - 0.05            # 0.05 outside the band inner wall (Rn-3.2)
    L = r_out - r_in
    for k in range(6):
        th = 60.0 * k * D2R
        er = Vector((math.cos(th), math.sin(th), 0.0))
        et = Vector((-math.sin(th), math.cos(th), 0.0))
        # end column bridging into the band: radial Rn-3.8..Rn-2.2, z +-2.3, tangential +-1.2
        obb(b, er * (Rn - 3.0) + Vector((0, 0, zc)), et * 1.2, Vector((0, 0, 2.3)), er * 0.8, "mega_trim")
        # chords at zc +-2.2 (half 0.55) -> zc-2.75..zc-1.65 / zc+1.65..zc+2.75, tangential +-0.7
        obb(b, er * ((r_in + r_out) * 0.5) + Vector((0, 0, zc + 2.2)),
            et * 0.7, Vector((0, 0, 0.55)), er * (L * 0.5), "mega_trim")
        obb(b, er * ((r_in + r_out) * 0.5) + Vector((0, 0, zc - 2.2)),
            et * 0.7, Vector((0, 0, 0.55)), er * (L * 0.5), "mega_trim")
        # diagonal truss web (3 diagonals, zig-zag), ends tucked into the chords (w 0.75, h 0.55)
        q1 = r_in + L / 3.0
        q2 = r_in + 2.0 * L / 3.0
        beam(b, er * r_in + Vector((0, 0, zc - 2.3)), er * q1 + Vector((0, 0, zc + 2.3)), 0.75, 0.55, "mega_trim", up=(0, 1, 0))
        beam(b, er * (q1 + 0.9) + Vector((0, 0, zc + 2.3)), er * q2 + Vector((0, 0, zc - 2.3)), 0.75, 0.55, "mega_trim", up=(0, 1, 0))
        beam(b, er * (q2 + 0.9) + Vector((0, 0, zc - 2.3)), er * r_out + Vector((0, 0, zc + 2.3)), 0.75, 0.55, "mega_trim", up=(0, 1, 0))
        # vertical posts (tangential +-1.15, radial +-0.5, z +-2.0)
        obb(b, er * q1 + Vector((0, 0, zc)), et * 1.15, Vector((0, 0, 2.0)), er * 0.5, "mega_dark")
        obb(b, er * q2 + Vector((0, 0, zc)), et * 1.15, Vector((0, 0, 2.0)), er * 0.5, "mega_dark")


def build_rings(b):
    for (zc, Rn, nseg) in RINGS:
        build_ring(b, zc, Rn, nseg)
    # 12 tension cables linking the rings (A->B and B->C, 6 each at 30 + 60k)
    pairs = [((266.0, 65.0), (326.0, 48.0)), ((326.0, 48.0), (386.0, 32.0))]
    for (z0, R0), (z1, R1) in pairs:
        for k in range(6):
            th = (30.0 + 60.0 * k) * D2R
            er = Vector((math.cos(th), math.sin(th), 0.0))
            p0 = er * (R0 - 2.4) + Vector((0, 0, z0 + 2.8))
            p1 = er * (R1 - 1.6) + Vector((0, 0, z1 - 2.8))
            cyl(b, p0, p1, 0.30, 12, "mega_trim")


# ============================================================================
# 4) crown (390 .. 430 m): deck, crystal prism, 36 m dish, 4 masts
# ============================================================================
def build_crown(b):
    # neck collar (hex 14.4, z 390.0..395.6) + cyan belt (hex 15.0, z 391.2..392.4)
    prism(b, hex_pts(14.4), 390.0, 395.6, "mega_trim")
    prism(b, hex_pts(15.0), 391.2, 392.4, "neon_cyan")
    # circular crown deck (32-gon R 21, z 394.4..399.8) + amber rim band straddling R 21
    prism(b, ngon_pts(21.0, 32), 394.4, 399.8, "mega_hull", smooth=True)
    ring_arc(b, 21.0, 396.0, 397.6, -0.55, 0.75, 0.0, TAU, 32, "neon_amber", closed=True)
    prism(b, ngon_pts(18.2, 32), 399.2, 401.4, "mega_steel", smooth=True)
    # railing band (ring R 20.2, z 401.2..403.4) + 8 posts (z 398.8..404.2, through the deck top)
    ring_arc(b, 20.2, 401.2, 403.4, -0.55, 0.55, 0.0, TAU, 32, "mega_trim", closed=True)
    for k in range(8):
        th = (22.5 + 45.0 * k) * D2R
        c = (20.2 * math.cos(th), 20.2 * math.sin(th), 401.5)
        box(b, c[0], c[1], c[2], 1.0, 1.0, 5.4, "mega_dark", rotz=th)

    # pedestal (24-gon frustum R 12.6 -> 9.6, z 400.8..408.2) + collar (R 13.2, z 400.2..402.6)
    frustum(b, ngon_pts(12.6, 24), 400.8, ngon_pts(9.6, 24), 408.2, "mega_trim", smooth=True)
    prism(b, ngon_pts(13.2, 24), 400.2, 402.6, "mega_dark", smooth=True)

    # crystal prism core (octagonal, neon_white) 408.4 -> 430.0
    oc = ngon_pts(2.8, 8, 22.5 * D2R)
    om = ngon_pts(5.6, 8, 22.5 * D2R)
    prism(b, ngon_pts(7.4, 8, 22.5 * D2R), 407.6, 412.4, "mega_dark", smooth=False)   # core base block
    frustum(b, oc, 408.4, om, 415.2, "neon_white", smooth=False)
    prism(b, om, 414.9, 422.4, "neon_white", smooth=False)
    pyramid(b, om, 421.6, (0.0, 0.0, 430.0), "neon_white", smooth=False)
    # amber cage rings around the crystal (24 seg), both intersect the 4 cage struts (r 9.0..10.2)
    ring_arc(b, 8.9, 413.6, 414.7, -0.38, 0.38, 0.0, TAU, 24, "neon_amber", closed=True)
    ring_arc(b, 9.6, 419.4, 420.5, -0.50, 0.50, 0.0, TAU, 24, "neon_amber", closed=True)
    # 4 cage struts around the core (radius 9.6, z 406.6..424.2) + top braces into the crystal
    for k in range(4):
        th = (45.0 + 90.0 * k) * D2R
        c = (9.6 * math.cos(th), 9.6 * math.sin(th), 415.4)
        box(b, c[0], c[1], c[2], 1.2, 1.2, 17.6, "mega_trim", rotz=th)
        beam(b, (9.6 * math.cos(th), 9.6 * math.sin(th), 423.4),
             (2.6 * math.cos(th), 2.6 * math.sin(th), 425.2), 0.7, 0.7, "mega_trim", up=(0, 0, 1))

    # ---- 36 m dish (lathe, 32 az segments), axis tilted 38 deg toward -X ----
    tilt = 38.0 * D2R
    n = Vector((-math.sin(tilt), 0.0, math.cos(tilt)))
    e1 = Vector((math.cos(tilt), 0.0, math.sin(tilt)))
    e2 = Vector((0.0, 1.0, 0.0))
    C = Vector((-24.0, 0.0, 405.0))
    radii = [1.0, 4.5, 8.5, 12.5, 15.5, 18.0]
    F = 16.0
    thick = 0.9
    nseg = 32
    hs = [r * r / (4.0 * F) for r in radii]

    def dp(j, k, off):
        ps = TAU * k / nseg
        er = e1 * math.cos(ps) + e2 * math.sin(ps)
        return C + n * (hs[j] + off) + er * radii[j]

    vs = []
    for j in range(len(radii)):
        for off in (0.0, thick):
            for k in range(nseg):
                p = dp(j, k, off)
                vs.append((p.x, p.y, p.z))

    def vid(j, off_i, k):
        return (j * 2 + off_i) * nseg + (k % nseg)

    faces, sf = [], []
    for j in range(len(radii) - 1):
        for k in range(nseg):
            k2 = (k + 1) % nseg
            faces.append((vid(j, 0, k), vid(j + 1, 0, k), vid(j + 1, 0, k2), vid(j, 0, k2))); sf.append(True)
            faces.append((vid(j, 1, k), vid(j, 1, k2), vid(j + 1, 1, k2), vid(j + 1, 1, k))); sf.append(True)
    jm = len(radii) - 1
    for k in range(nseg):
        k2 = (k + 1) % nseg
        faces.append((vid(jm, 0, k), vid(jm, 0, k2), vid(jm, 1, k2), vid(jm, 1, k))); sf.append(False)
    faces.append(tuple(vid(0, 0, k) for k in range(nseg))); sf.append(False)
    faces.append(tuple(vid(0, 1, k) for k in range(nseg - 1, -1, -1))); sf.append(False)
    b.part(vs, faces, "mega_hull", smooth_faces=sf)

    # dish rim band (neon_white), 32 seg, follows the rim circle
    jr = len(radii) - 1
    prof = [(-0.1, 0.0), (0.55, 0.0), (0.55, 0.75), (-0.1, 0.75)]
    vs = []
    for k in range(nseg):
        ps = TAU * k / nseg
        er = e1 * math.cos(ps) + e2 * math.sin(ps)
        for (dr, dh) in prof:
            p = C + n * (hs[jr] + dh - 0.15) + er * (radii[jr] + dr)
            vs.append((p.x, p.y, p.z))
    faces, sf = [], []
    for k in range(nseg):
        k2 = (k + 1) % nseg
        for i in range(4):
            i2 = (i + 1) % 4
            faces.append((k * 4 + i, k * 4 + i2, k2 * 4 + i2, k2 * 4 + i)); sf.append(i in (1, 3))
    b.part(vs, faces, "neon_white", smooth_faces=sf)

    # feed horn on 3 struts
    Pf = C + n * 15.4
    cyl_taper(b, C + n * 16.4, C + n * 12.6, 0.9, 2.5, 12, "neon_amber", smooth=True)
    octa(b, (C + n * 16.9).to_tuple(), 0.95, "neon_white")
    for ps_deg in (90.0, 210.0, 330.0):
        ps = ps_deg * D2R
        er = e1 * math.cos(ps) + e2 * math.sin(ps)
        p_rim = C + n * (hs[jr] + 0.2) + er * (radii[jr] - 0.4)
        beam(b, p_rim, Pf, 0.45, 0.45, "mega_trim")

    # yoke: arm from the deck edge to a pivot block + hub into the dish back
    beam(b, (-17.6, 0.0, 398.6), (-24.6, 0.0, 404.2), 3.4, 3.0, "mega_steel", up=(0, 1, 0))
    obb(b, (-24.4, 0.0, 404.0), Vector((5.0, 0, 0)), Vector((0, 5.4, 0)), Vector((0, 0, 3.8)), "mega_trim")
    cyl_taper(b, C - n * 1.9, C + n * 1.3, 2.7, 2.7, 12, "mega_steel")

    # ---- 4 masts with crossbars + red beacons (az 45/135/225/315, R 17.2) ----
    for k in range(4):
        az = (45.0 + 90.0 * k) * D2R
        mx, my = 17.2 * math.cos(az), 17.2 * math.sin(az)
        box(b, mx, my, 401.6, 2.6, 2.6, 2.2, "mega_trim", rotz=az)          # z 400.5..402.7
        cyl_taper(b, (mx, my, 402.2), (mx, my, 423.8), 0.85, 0.38, 10, "mega_steel")
        box(b, mx, my, 419.0, 4.4, 0.5, 0.5, "mega_trim", rotz=az)
        box(b, mx, my, 414.0, 3.2, 0.45, 0.45, "mega_trim", rotz=az)
        box(b, mx, my, 410.4, 1.5, 1.5, 0.8, "neon_amber", rotz=az)
        octa(b, (mx, my, 425.2), 1.55, "neon_red", rz=1.3)
        ring_arc(b, 17.2, 403.0, 403.8, -0.32, 0.32, az - 0.13, az + 0.13, 2, "mega_dark")


# ============================================================================
# 5) two side mega_ads screens 18 x 56 m (z 118 .. 174)
# ============================================================================
def build_ads(b):
    zc = 146.0
    zh = 28.0      # half height -> 56 m
    wh = 9.0       # half width  -> 18 m
    for side, rect, neon_side, neon_cap in ((1.0, ADS_RECT_A, "neon_cyan", "neon_amber"),
                                             (-1.0, ADS_RECT_B, "neon_magenta", "neon_amber")):
        n = Vector((side, 0.0, 0.0))
        t = Vector((0.0, side, 0.0))          # screen "right" seen from outside
        xc = side * 30.2
        # screen slab x 29.7..30.7, y +-9, z 118..174 (closed, mega_ads only)
        ads_slab(b, (xc, 0.0, zc), n, t, wh, zh, 0.5, rect)
        # frame bars x 29.2..31.15 (sx 1.95)
        xf = side * 30.175
        box(b, xf, 0.0, 174.4, 1.95, 20.4, 2.0, "mega_steel")          # top bar z 173.4..175.4
        box(b, xf, 0.0, 117.4, 1.95, 20.4, 2.0, "mega_steel")          # bottom bar z 116.4..118.4
        for sy in (-1.0, 1.0):
            box(b, xf, sy * 9.4, 145.9, 1.95, 1.6, 54.0, "mega_steel")  # side bars y 8.6..10.2, z 118.9..172.9
        # neon edge strips: x 30.5..31.6 (crosses bar outer face 31.15)
        xn = side * 31.05
        for sy in (-1.0, 1.0):
            box(b, xn, sy * 9.4, zc, 1.1, 0.7, 51.8, neon_side)        # y +-9.05..9.75, z 120.1..171.9
        # top / bottom cap lights
        box(b, side * 30.15, 0.0, 175.55, 0.9, 17.0, 1.3, neon_cap)    # z 174.9..176.2
        box(b, side * 30.15, 0.0, 116.35, 0.9, 17.0, 1.1,
            "neon_magenta" if side > 0 else "neon_cyan")                # z 115.8..116.9
        # emitter pods at the top corners (on the top bar, outside the caps)
        for sy in (-1.0, 1.0):
            box(b, side * 30.2, sy * 9.3, 175.1, 0.7, 1.0, 1.4, "mega_dark")   # y 8.8..9.8, z 174.4..175.8
        # back spine (x 28.2..30.1) + 2 horizontal arms (x 24.2..29.6) + diagonal braces from the rib
        box(b, side * 29.15, 0.0, 146.0, 1.9, 2.8, 57.2, "mega_steel")
        for zarm in (168.0, 124.0):
            box(b, side * 26.9, 0.0, zarm, 5.4, 2.4, 1.6, "mega_steel")   # x 24.2..29.6
        for (zstart, zend) in ((147.0, 164.5), (145.0, 127.5)):
            beam(b, (side * 25.4, 0.0, zstart), (side * 29.2, 0.0, zend), 1.1, 1.1, "mega_steel", up=(0, 1, 0))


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
    for p, (ids, mat, sm, uvs) in zip(me.polygons, b.f):
        p.material_index = idx_of[mat]
        p.use_smooth = bool(sm)
    uv = me.uv_layers.new(name="UVMap")
    verts = me.vertices
    for p, (ids, mat, sm, uvs) in zip(me.polygons, b.f):
        if uvs is not None:
            for li, uvval in zip(p.loop_indices, uvs):
                uv.data[li].uv = uvval
            continue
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
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    return dict(name=ob.name, verts=len(me.vertices), faces=len(me.polygons), tris=tris)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()
    b = B("holotower_assembly")
    build_base(b)
    n_base = len(b.f)
    build_shaft(b)
    n_shaft = len(b.f)
    build_rings(b)
    n_rings = len(b.f)
    build_crown(b)
    n_crown = len(b.f)
    build_ads(b)
    n_ads = len(b.f)

    def tris_of(faces):
        return sum(len(f[0]) - 2 for f in faces)

    print("PART tris base=%d shaft=%d rings=%d crown=%d ads=%d total=%d" % (
        tris_of(b.f[:n_base]), tris_of(b.f[n_base:n_shaft]), tris_of(b.f[n_shaft:n_rings]),
        tris_of(b.f[n_rings:n_crown]), tris_of(b.f[n_crown:n_ads]), tris_of(b.f)))
    mat_tris = {}
    for f in b.f:
        mat_tris[f[1]] = mat_tris.get(f[1], 0) + (len(f[0]) - 2)
    print("MATS", ", ".join("%s:%d" % (m, mat_tris.get(m, 0)) for m in MAT_ORDER))

    ob = make_object(b, mats)
    rec = self_check(ob)
    print("NODE %-20s verts_bl=%6d faces=%6d tris=%6d" % (rec["name"], rec["verts"], rec["faces"], rec["tris"]))

    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
    for v in ob.data.vertices:
        for i in range(3):
            mn[i] = min(mn[i], v.co[i]); mx[i] = max(mx[i], v.co[i])
    print("BBOX blender min", [round(v, 2) for v in mn], "max", [round(v, 2) for v in mx])

    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(os.path.dirname(OUTFILE), exist_ok=True)
    if os.path.exists(OUTFILE):
        os.remove(OUTFILE)
    rc = bpy.ops.export_scene.gltf(
        filepath=OUTFILE, export_format="GLB", use_selection=True, export_yup=True,
        export_apply=True, export_materials="EXPORT", export_image_format="AUTO",
        export_texcoords=True, export_normals=True, export_tangents=False,
        export_cameras=False, export_lights=False, export_extras=False,
        export_animations=False, export_skins=False, export_morph=False)
    size = os.path.getsize(OUTFILE) if os.path.exists(OUTFILE) else -1
    print("EXPORTED", OUTFILE, "bytes", size, "rc", rc, "t=%.1fs" % (time.time() - t0))
    if rc != {"FINISHED"} or size <= 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
