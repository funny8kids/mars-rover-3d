#!/usr/bin/env python3
"""mega_arcology_b.glb  WP m3 (Round 7 swarm smy2g33zh)  -- twin mega-towers.

A deterministic, op-primitive-free Blender 5.2 (bpy + bmesh) builder.
Layout (Blender Z-up; glTF export_yup turns it into Y-up):
  arcology_b_root (empty, origin = midpoint of the twin axis at ground)
    podium         joined podium, y -40 .. +80 m (+ roof plant up to ~120 m)
    twin_a         tall tower 520 m, base centre (-120, 0, 0)   (magenta rail)
    twin_b         short tower 460 m, base centre (+120, 0, 0)  (cyan rail)
    skybridge_1..3  y = 180 / 300 / 390 m, origin = mid-span at deck height
Everything is closed, outward-facing, UV-mapped geometry; the only materials are
the shared Round-7 palette (10 names, mega_windows uses a self-generated 1024 px
emissive tile).

Run:  PYTHONHASHSEED=0 <blender> --background --python scripts/build_arcology_b.py
"""
import os, sys, math, time
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.environ.get("RSB_OUT") or os.path.join(HERE, "..", "out"))
os.makedirs(OUT, exist_ok=True)
TEX = os.path.abspath(os.path.join(HERE, "..", "out", "tex", "mega_windows.png"))
GLB = os.path.join(OUT, "mega_arcology_b.glb")
TAU = math.tau

# ----------------------------------------------------------------- materials
M_DARK, M_STEEL, M_HULL, M_GLASS, M_TRIM, M_WIN, M_CYAN, M_MAG, M_AMB, M_RED = range(10)
MAT_NAMES = ["mega_dark", "mega_steel", "mega_hull", "mega_glass", "mega_trim",
             "mega_windows", "neon_cyan", "neon_magenta", "neon_amber", "neon_red"]


def _set_in(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val
        return True
    return False


def _flat(name, color, metal, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True   # closed solids -> export doubleSided:false
    b = m.node_tree.nodes.get("Principled BSDF")
    _set_in(b, "Base Color", (*color, 1.0))
    _set_in(b, "Metallic", metal)
    _set_in(b, "Roughness", rough)
    return m


def _neon(name, color, strength):
    m = _flat(name, (0.012, 0.012, 0.016), 0.0, 0.35)
    b = m.node_tree.nodes.get("Principled BSDF")
    _set_in(b, "Emission Color", (*color, 1.0))
    _set_in(b, "Emission Strength", strength)
    return m


def build_materials():
    mats = []
    mats.append(_flat("mega_dark", (0.015, 0.016, 0.022), 0.35, 0.55))
    mats.append(_flat("mega_steel", (0.075, 0.085, 0.11), 0.85, 0.32))
    mats.append(_flat("mega_hull", (0.16, 0.17, 0.20), 0.25, 0.68))
    mats.append(_flat("mega_glass", (0.01, 0.02, 0.045), 0.10, 0.12))
    mats.append(_flat("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40))
    # mega_windows: near-black base + self-generated 1024 px emissive window tile
    m = _flat("mega_windows", (0.006, 0.008, 0.013), 0.12, 0.42)
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = bpy.data.images.load(TEX, check_existing=True)
    tn.location = (b.location.x - 520, b.location.y)
    nt.links.new(tn.outputs["Color"], b.inputs["Emission Color"])
    _set_in(b, "Emission Strength", 2.6)
    mats.append(m)
    mats.append(_neon("neon_cyan", (0.05, 0.92, 1.0), 5.0))
    mats.append(_neon("neon_magenta", (1.0, 0.08, 0.62), 5.0))
    mats.append(_neon("neon_amber", (1.0, 0.42, 0.05), 4.5))
    mats.append(_neon("neon_red", (1.0, 0.05, 0.03), 6.0))
    return mats


# ----------------------------------------------------------------- vector / uv helpers
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vnorm(a):
    l = math.sqrt(vdot(a, a)) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def _face_normal(verts, face):
    nx = ny = nz = 0.0
    n = len(face)
    for i in range(n):
        a = verts[face[i]]
        b = verts[face[(i + 1) % n]]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / l, ny / l, nz / l


def box_uv(verts, face, scale=16.0):
    nx, ny, nz = _face_normal(verts, face)
    ax, ay, az = abs(nx), abs(ny), abs(nz)
    out = []
    for i in face:
        x, y, z = verts[i]
        if az >= ax and az >= ay:
            u, v = x, y
        elif ax >= ay:
            u, v = y, z
        else:
            u, v = x, z
        out.append((u / scale, v / scale))
    return out


class Acc:
    """Accumulates disjoint closed solids (their own vertices) into one mesh."""

    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []
        self.fmat = []
        self.fsmooth = []
        self.fuv = []

    def add(self, verts, faces, mats, smooth=True, uvs=None):
        assert len(faces) == len(mats) == len(smooth) == len(uvs)
        base = len(self.v)
        self.v.extend(verts)
        for i, face in enumerate(faces):
            self.f.append(tuple(base + k for k in face))
            self.fmat.append(mats[i])
            self.fsmooth.append(smooth[i])
            self.fuv.append(uvs[i])

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def add_loft(acc, rings, uvgrid, strip_mat, cap0=None, cap1=None, smooth=True, u_wrap=0.0):
    """Closed-ring loft: rings[j][k], k wraps.  cap0/cap1 = (mat, smooth_flag) or None."""
    m = len(rings)
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces, mats, sm, uvs = [], [], [], []
    for j in range(m - 1):
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((j * n + k, j * n + k2, (j + 1) * n + k2, (j + 1) * n + k))
            mats.append(strip_mat(j, k) if callable(strip_mat) else strip_mat)
            u0 = uvgrid[j][k]
            u1 = uvgrid[j][k2]
            u2 = uvgrid[j + 1][k2]
            u3 = uvgrid[j + 1][k]
            if k == n - 1 and u_wrap:
                u1 = (u1[0] + u_wrap, u1[1])
                u2 = (u2[0] + u_wrap, u2[1])
            uvs.append([u0, u1, u2, u3])
            sm.append(smooth if isinstance(smooth, bool) else smooth[j])
    if cap0 is not None:
        f = tuple(range(n - 1, -1, -1))
        faces.append(f); mats.append(cap0[0]); sm.append(cap0[1])
        uvs.append(box_uv(verts, f))
    if cap1 is not None:
        base = (m - 1) * n
        f = tuple(base + k for k in range(n))
        faces.append(f); mats.append(cap1[0]); sm.append(cap1[1])
        uvs.append(box_uv(verts, f))
    acc.add(verts, faces, mats, sm, uvs)


def add_ring_band(acc, cx, cy, prof, nseg, mat, uv_u=16.0, uv_v=16.0, smooth=True):
    """Sweep a closed (r, z) cross-section loop around the vertical axis at (cx, cy)."""
    n = len(prof)
    rmean = sum(p[0] for p in prof) / n
    nrep = max(1, int(round(TAU * rmean / uv_u)))
    s = [0.0]
    for i in range(n):
        a = prof[i]; b = prof[(i + 1) % n]
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rings, uvgrid = [], []
    for j in range(nseg + 1):
        ang = TAU * j / nseg
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([(cx + p[0] * ca, cy + p[0] * sa, p[1]) for p in prof])
        uvgrid.append([(j / nseg * nrep, s[k] / uv_v) for k in range(n)])
    add_loft(acc, rings, uvgrid, lambda j, k: mat, cap0=None, cap1=None, smooth=smooth,
             u_wrap=0.0)


def add_torus_ring(acc, cx, cy, zc, R, a, b, nseg, mat, ncross=6):
    prof = [(R + a * math.cos(TAU * i / ncross), zc + b * math.sin(TAU * i / ncross))
            for i in range(ncross)]
    add_ring_band(acc, cx, cy, prof, nseg, mat, uv_u=16.0, uv_v=8.0)


def chamfer_rect(w, d, c):
    hw, hd = w * 0.5, d * 0.5
    return [(-(hw - c), -hd), (hw - c, -hd), (hw, -(hd - c)), (hw, hd - c),
            (hw - c, hd), (-(hw - c), hd), (-hw, hd - c), (-hw, -(hd - c))]


def poly_perim(poly):
    s = [0.0]
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s


def add_poly_loft(acc, layers, strips_mat, top_mat=M_DARK, bot_mat=M_DARK,
                  u_tile=32.0, v_tile=24.0, smooth=False, bottom_smooth=False):
    """layers = [(poly2d, z), ...] same topology; strips_mat = list/callable(j, k)."""
    poly0 = layers[0][0]
    sp = poly_perim(poly0)
    n = len(poly0)
    rings, uvgrid = [], []
    for (poly, z) in layers:
        rings.append([(p[0], p[1], z) for p in poly])
        uvgrid.append([(sp[k] / u_tile, z / v_tile) for k in range(n)])
    add_loft(acc, rings, uvgrid, strips_mat, cap0=(bot_mat, bottom_smooth), cap1=(top_mat, False),
             smooth=smooth, u_wrap=0.0)


def add_vloft(acc, cx, cy, stations, nseg, strip_mat, cap0=None, cap1=None,
              u_tile=32.0, v_tile=24.0, phase=0.5, smooth=True):
    """stations = [(z, r), ...] circular loft around the vertical axis."""
    rmean = sum(r for _, r in stations) / len(stations)
    nrep = max(2, int(round(TAU * rmean / u_tile)))
    rings, uvgrid = [], []
    for (z, r) in stations:
        rings.append([(cx + r * math.cos((k + phase) * TAU / nseg),
                       cy + r * math.sin((k + phase) * TAU / nseg), z) for k in range(nseg)])
        uvgrid.append([(k / nseg * nrep, z / v_tile) for k in range(nseg)])
    add_loft(acc, rings, uvgrid, strip_mat, cap0=cap0, cap1=cap1, smooth=smooth, u_wrap=nrep)


def add_vcyl(acc, x, y, z0, z1, r0, r1, mat, nside=8, cap0_smooth=True, cap1=True, mat_cap=None):
    def ring(z, r):
        return [(x + r * math.cos(TAU * (i + 0.5) / nside),
                 y + r * math.sin(TAU * (i + 0.5) / nside), z) for i in range(nside)]
    rings = [ring(z0, r0), ring(z1, r1)]
    uvgrid = [[(i / nside, z0 / 16.0) for i in range(nside)],
              [(i / nside, z1 / 16.0) for i in range(nside)]]
    mc = mat if mat_cap is None else mat_cap
    add_loft(acc, rings, uvgrid, lambda j, k: mat,
             cap0=(mc, cap0_smooth), cap1=(mc, cap1), smooth=True, u_wrap=1.0)


def add_rod(acc, p0, p1, r, mat, nside=6, smooth=True, cap0_smooth=False, cap1_smooth=False):
    ax = vnorm(vsub(p1, p0))
    ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.92 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(ax, ref))
    v = vcross(ax, u)
    L = math.sqrt(vdot(vsub(p1, p0), vsub(p1, p0)))
    rings, uvgrid = [], []
    for (p, tt) in ((p0, 0.0), (p1, L)):
        ring = []
        for i in range(nside):
            a = TAU * i / nside
            c, s = math.cos(a) * r, math.sin(a) * r
            ring.append((p[0] + u[0] * c + v[0] * s, p[1] + u[1] * c + v[1] * s,
                         p[2] + u[2] * c + v[2] * s))
        rings.append(ring)
        uvgrid.append([(i / nside, tt / 16.0) for i in range(nside)])
    add_loft(acc, rings, uvgrid, lambda j, k: mat,
             cap0=(mat, cap0_smooth), cap1=(mat, cap1_smooth), smooth=smooth, u_wrap=1.0)


def add_xbeam(acc, x0, x1, y, z, r, mat, nside=8, nseg=4):
    """Horizontal tube along +X from x0 to x1, centred on (y, z)."""
    rings, uvgrid = [], []
    for j in range(nseg + 1):
        x = x0 + (x1 - x0) * j / nseg
        rings.append([(x, y + r * math.cos(TAU * i / nside), z + r * math.sin(TAU * i / nside))
                      for i in range(nside)])
        uvgrid.append([(i / nside, x / 16.0) for i in range(nside)])
    add_loft(acc, rings, uvgrid, lambda j, k: mat,
             cap0=(mat, True), cap1=(mat, False), smooth=True, u_wrap=1.0)


def add_beacon(acc, x, y, zbase, r, mat=M_RED, nside=8, squat=0.55):
    """Octagonal bipyramid: bottom apex at zbase, equator at zbase+r, top apex zbase+2r."""
    zc = zbase + r
    eq = [(x + r * squat * math.cos(TAU * i / nside), y + r * squat * math.sin(TAU * i / nside), zc)
          for i in range(nside)]
    verts = eq + [(x, y, zc + r), (x, y, zc - r)]
    faces, mats, sm, uvs = [], [], [], []
    top = nside
    bot = nside + 1
    for i in range(nside):
        j = (i + 1) % nside
        faces.append((i, j, top)); mats.append(mat); sm.append(True)
        uvs.append([(i / nside, 0.5), ((i + 1) / nside, 0.5), ((i + 0.5) / nside, 1.0)])
        faces.append((j, i, bot)); mats.append(mat); sm.append(True)
        uvs.append([((i + 1) / nside, 0.5), (i / nside, 0.5), ((i + 0.5) / nside, 0.0)])
    acc.add(verts, faces, mats, sm, uvs)


def add_hex_pod(acc, cx, cy, yc, az, Rp, r0, r1, toff, mat_sleeve, mat_rim, mat_cap, cap_uv=None):
    """Hexagonal capsule pod growing radially out of the tower at azimuth az.
    er = radial, et = tangential, ez = vertical.  Pod spans radius r0 -> r1 along er,
    centre offset `toff` along et, hexagon in (et, z) with circumradius Rp."""
    ca, sa = math.cos(az), math.sin(az)
    er = (ca, sa, 0.0)
    et = (-sa, ca, 0.0)
    hx = [(Rp * math.cos(TAU * i / 6.0), Rp * math.sin(TAU * i / 6.0)) for i in range(6)]
    rhos = [r0, r1 - 1.25, r1]
    rings, uvgrid = [], []
    for rho in rhos:
        ring = []
        for (t, v) in hx:
            ring.append((cx + er[0] * rho + et[0] * (toff + t),
                         cy + er[1] * rho + et[1] * (toff + t),
                         yc + v))
        rings.append(ring)
        uvgrid.append([(i / 6.0, rho / 12.0) for i in range(6)])
    verts = [p for ring in rings for p in ring]
    faces, mats, sm, uvs = [], [], [], []
    for j in range(2):
        m = mat_sleeve if j == 0 else mat_rim
        for k in range(6):
            k2 = (k + 1) % 6
            faces.append((j * 6 + k, j * 6 + k2, (j + 1) * 6 + k2, (j + 1) * 6 + k))
            mats.append(m); sm.append(True)
            u0, u1 = k / 6.0, (k + 1) / 6.0
            v0, v1 = uvgrid[j][k][1], uvgrid[j + 1][k][1]
            uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    # inner cap (hidden inside the shaft), smooth so its rim vertices stay shared
    faces.append(tuple(range(5, -1, -1))); mats.append(mat_sleeve); sm.append(True)
    uvs.append(box_uv(verts, faces[-1]))
    # outer cap, flat; optional planar UV square onto the window atlas
    cap_f = tuple(12 + k for k in range(6))
    faces.append(cap_f); mats.append(mat_cap); sm.append(False)
    if cap_uv is not None:
        u0, v0, du, dv = cap_uv
        uvs.append([(u0 + (hx[k][0] / (2 * Rp) + 0.5) * du, v0 + (hx[k][1] / (2 * Rp) + 0.5) * dv)
                    for k in range(6)])
    else:
        uvs.append(box_uv(verts, cap_f))
    acc.add(verts, faces, mats, sm, uvs)


# ----------------------------------------------------------------- profiles / strips
def lerp_pairs(pairs, x):
    if x <= pairs[0][0]:
        return pairs[0][1]
    for i in range(len(pairs) - 1):
        x0, v0 = pairs[i]; x1, v1 = pairs[i + 1]
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return v0 + (v1 - v0) * t
    return pairs[-1][1]


PROF_A = [(76, 45.0), (82, 45.0), (110, 43.7), (150, 42.0), (170, 41.0), (220, 34.2),
          (260, 28.0), (300, 27.5), (340, 27.5), (430, 30.0), (472, 34.5)]
PROF_B = [(76, 45.0), (82, 45.0), (110, 43.4), (140, 41.5), (190, 37.5), (240, 28.5),
          (275, 27.5), (310, 27.5), (370, 29.5), (424, 33.5)]

STRIPS_A = [(76, 84, M_DARK), (84, 92, M_STEEL), (92, 118, M_WIN), (118, 126, M_HULL),
            (126, 146, M_WIN), (146, 160, M_DARK), (160, 180, M_WIN), (180, 190, M_STEEL),
            (190, 214, M_WIN), (214, 226, M_HULL), (226, 246, M_WIN), (246, 268, M_DARK),
            (268, 286, M_HULL), (286, 306, M_WIN), (306, 316, M_STEEL), (316, 340, M_WIN),
            (340, 352, M_HULL), (352, 380, M_WIN), (380, 394, M_DARK), (394, 420, M_WIN),
            (420, 436, M_HULL), (436, 462, M_WIN), (462, 472, M_STEEL)]
STRIPS_B = [(76, 84, M_DARK), (84, 92, M_STEEL), (92, 114, M_WIN), (114, 122, M_HULL),
            (122, 142, M_WIN), (142, 154, M_DARK), (154, 172, M_WIN), (172, 182, M_STEEL),
            (182, 206, M_WIN), (206, 218, M_HULL), (218, 238, M_WIN), (238, 258, M_DARK),
            (258, 276, M_HULL), (276, 296, M_WIN), (296, 304, M_STEEL), (304, 328, M_WIN),
            (328, 338, M_HULL), (338, 364, M_WIN), (364, 382, M_DARK), (382, 412, M_WIN),
            (412, 424, M_STEEL)]

SPEC_A = dict(
    tag="twin_a", cx=-120.0, cy=0.0, top=520.0, shaft_top=472.0, prof=PROF_A, strips=STRIPS_A,
    rail_mat=M_MAG, ring_mat=M_CYAN, pipe_az=330.0,
    rib_z=[76, 90, 150, 200, 260, 300, 340, 410, 450, 488],
    rib_w=[9.0, 8.8, 7.6, 6.6, 5.4, 5.0, 4.8, 4.4, 4.0, 3.2],
    rib_d=[8.5, 8.2, 7.0, 6.2, 5.2, 4.8, 4.6, 4.4, 4.2, 4.0],
    collar_z=[151.0, 259.0, 337.0],
    clusters=[(30, 130), (90, 130), (150, 130), (270, 130), (30, 224), (90, 224), (210, 224),
              (30, 356), (150, 356), (270, 356), (90, 448), (270, 448)],
    turret=[(466.0, 35.8), (472.0, 36.2), (480.0, 35.6), (488.0, 34.6), (496.0, 32.0),
            (502.0, 26.0), (506.0, 18.0)],
    turret_mats=[M_DARK, M_WIN, M_HULL, M_GLASS, M_HULL, M_DARK],
    crown_z=490.0, crown_R=34.0, crown_a=2.6, crown_b=2.6,
    neon_z=486.7, neon_R=34.2, neon_a=0.95, neon_b=0.65,
    mast_z0=505.0, mast_z1=517.0, mast_r=1.25, mast_arms=[510.4, 514.4], arm_len=9.0,
    top_beacon_z=516.2, top_beacon_r=1.9,
    ring_beacon_z=496.4, ring_beacon_r=1.3,
    pipe_top=402.0, pipe_brackets=[112.0, 172.0, 232.0, 292.0, 352.0],
)

SPEC_B = dict(
    tag="twin_b", cx=120.0, cy=0.0, top=460.0, shaft_top=424.0, prof=PROF_B, strips=STRIPS_B,
    rail_mat=M_CYAN, ring_mat=M_MAG, pipe_az=270.0,
    rib_z=[76, 90, 140, 190, 240, 275, 310, 370, 410, 440],
    rib_w=[9.0, 8.8, 7.6, 6.4, 5.4, 5.0, 4.8, 4.4, 3.8, 3.0],
    rib_d=[8.5, 8.2, 7.0, 6.0, 5.2, 4.8, 4.6, 4.4, 4.0, 3.8],
    collar_z=[141.0, 243.0, 311.0],
    clusters=[(30, 126), (90, 126), (210, 126), (330, 126), (30, 212), (150, 212),
              (90, 336), (210, 336), (330, 336), (90, 412), (150, 412)],
    turret=[(418.0, 35.0), (424.0, 35.4), (430.0, 34.8), (438.0, 33.8), (446.0, 31.2),
            (451.0, 25.0), (454.5, 17.5)],
    turret_mats=[M_DARK, M_WIN, M_HULL, M_GLASS, M_HULL, M_DARK],
    crown_z=440.0, crown_R=32.0, crown_a=2.5, crown_b=2.3,
    neon_z=436.6, neon_R=32.6, neon_a=0.95, neon_b=0.65,
    mast_z0=453.5, mast_z1=458.0, mast_r=1.15, mast_arms=[455.6], arm_len=7.5,
    top_beacon_z=456.5, top_beacon_r=1.75,
    ring_beacon_z=446.0, ring_beacon_r=1.25,
    pipe_top=372.0, pipe_brackets=[112.0, 162.0, 212.0, 272.0, 332.0],
)

BRIDGE_H = [180.0, 300.0, 390.0]


# ----------------------------------------------------------------- tower parts
def prof_r(prof, z):
    return lerp_pairs(prof, z)


def rib_face_r(spec, z):
    return prof_r(spec["prof"], z) - 1.3 + lerp_pairs(list(zip(spec["rib_z"], spec["rib_d"])), z)


def build_shaft(acc, spec):
    prof, strips = spec["prof"], spec["strips"]
    zb = sorted(set([75.0] + [s[0] for s in strips] + [s[1] for s in strips] +
                    [z for z, _ in prof if strips[0][0] < z < strips[-1][1]]))
    step = TAU / 16.0
    rmid = sum(prof_r(prof, z) for z in zb) / len(zb)
    nrep = max(4, int(round(TAU * rmid / 32.0)))
    rings, uvgrid = [], []
    for z in zb:
        r = prof_r(prof, z)
        rings.append([(r * math.cos((k + 0.5) * step), r * math.sin((k + 0.5) * step), z)
                      for k in range(16)])
        uvgrid.append([(k / 16.0 * nrep, z / 24.0) for k in range(16)])

    def strip_mat(j, k):
        zm = 0.5 * (zb[j] + zb[j + 1])
        for (a, b, m) in strips:
            if a - 1e-6 <= zm <= b + 1e-6:
                return m
        return M_DARK

    add_loft(acc, rings, uvgrid, strip_mat, cap0=(M_DARK, False), cap1=(M_STEEL, False),
             smooth=True, u_wrap=nrep)
    return nrep


def add_rib_and_rail(acc, spec, az):
    prof = spec["prof"]
    er = (math.cos(az), math.sin(az))
    et = (-math.sin(az), math.cos(az))
    EMBED = 1.3
    zs, ws, ds = spec["rib_z"], spec["rib_w"], spec["rib_d"]
    # rib: 8-gon chamfered rectangle swept along z following the tower profile
    rings, uvgrid = [], []
    for z, w, d in zip(zs, ws, ds):
        rc = prof_r(prof, z)
        cr = rc + d * 0.5 - EMBED
        a, b = w * 0.5, d * 0.5
        c = min(a, b) * 0.42
        pts2 = [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b),
                (-a + c, b), (-a, b - c), (-a, -b + c)]
        rings.append([(er[0] * (cr + pr) + et[0] * pt, er[1] * (cr + pr) + et[1] * pt, z)
                      for (pt, pr) in pts2])
        uvgrid.append([(k / 8.0 * 2.0, z / 16.0) for k in range(8)])
    add_loft(acc, rings, uvgrid, lambda j, k: M_HULL, cap0=(M_HULL, True), cap1=(M_HULL, False),
             smooth=True, u_wrap=2.0)
    # neon rail on the outer face of the rib
    rz = sorted(set([88.0] + [z for z in zs if 88.0 < z < zs[-1] - 0.3] + [zs[-1] - 0.6]))
    ws_p = list(zip(zs, ws)); ds_p = list(zip(zs, ds))
    rings, uvgrid = [], []
    for z in rz:
        rc = prof_r(prof, z)
        w = lerp_pairs(ws_p, z); d = lerp_pairs(ds_p, z)
        rface = rc - EMBED + d
        cr = rface + 0.10
        rx, ry = 0.85, 0.62
        pts2 = [(rx * math.cos(TAU * i / 6.0), ry * math.sin(TAU * i / 6.0)) for i in range(6)]
        rings.append([(er[0] * (cr + pr) + et[0] * pt, er[1] * (cr + pr) + et[1] * pt, z)
                      for (pt, pr) in pts2])
        uvgrid.append([(k / 6.0, z / 12.0) for k in range(6)])
    add_loft(acc, rings, uvgrid, lambda j, k: spec["rail_mat"], cap0=(spec["rail_mat"], True),
             cap1=(spec["rail_mat"], False), smooth=True, u_wrap=1.0)


def add_pods(acc, spec):
    prof = spec["prof"]
    # 2x1.5-cell atlas squares chosen on the brightest lit blocks of mega_windows
    cap_uvs = [(0.02, 0.77, 0.25, 0.1875), (0.26, 0.77, 0.25, 0.1875),
               (0.74, 0.645, 0.25, 0.1875), (0.74, 0.77, 0.25, 0.1875),
               (0.50, 0.52, 0.25, 0.1875), (0.50, 0.645, 0.25, 0.1875),
               (0.26, 0.27, 0.25, 0.1875), (0.26, 0.02, 0.25, 0.1875)]
    for ci, (azd, yc) in enumerate(spec["clusters"]):
        az = math.radians(azd)
        rc = prof_r(prof, yc)
        r0 = rc - 5.0
        # centre pod: bigger, amber glowing cap
        add_hex_pod(acc, 0.0, 0.0, yc, az, 4.6, r0, r0 + 16.2, 0.0,
                    M_HULL, spec["rail_mat"], M_AMB, cap_uv=None)
        s = 8.05
        for q in range(6):
            ang = math.radians(30.0 + 60.0 * q)
            dt = s * math.cos(ang)
            dv = s * math.sin(ang)
            L = 14.7 + (0.6 if q % 2 == 0 else -0.25) + 0.2 * ((ci + q) % 3 - 1)
            add_hex_pod(acc, 0.0, 0.0, yc + dv, az, 4.0, r0, r0 + L, dt,
                        M_HULL, spec["rail_mat"], M_WIN,
                        cap_uv=cap_uvs[(ci * 3 + q) % len(cap_uvs)])


def add_collars(acc, spec):
    prof = spec["prof"]
    for zc in spec["collar_z"]:
        rc = prof_r(prof, zc)
        add_ring_band(acc, 0.0, 0.0,
                      [(rc - 1.6, zc - 3.6), (rc + 2.1, zc - 3.6), (rc + 2.1, zc + 3.6), (rc - 1.6, zc + 3.6)],
                      16, M_STEEL, uv_u=16.0, uv_v=16.0)
        add_ring_band(acc, 0.0, 0.0,
                      [(rc - 1.2, zc - 1.8), (rc + 2.7, zc - 1.8), (rc + 2.7, zc + 1.8), (rc - 1.2, zc + 1.8)],
                      32, spec["ring_mat"], uv_u=16.0, uv_v=8.0)
    for h in BRIDGE_H:
        rc = prof_r(prof, h)
        add_ring_band(acc, 0.0, 0.0,
                      [(rc - 1.6, h - 4.2), (rc + 2.6, h - 4.2), (rc + 2.6, h + 4.2), (rc - 1.6, h + 4.2)],
                      16, M_STEEL, uv_u=16.0, uv_v=16.0)


def add_base_skirt(acc, spec):
    add_ring_band(acc, 0.0, 0.0,
                  [(43.5, 74.0), (53.5, 74.0), (47.0, 98.0), (43.5, 98.0)],
                  32, M_STEEL, uv_u=16.0, uv_v=16.0)
    add_ring_band(acc, 0.0, 0.0,
                  [(42.7, 94.4), (49.0, 94.4), (48.2, 97.6), (42.7, 97.6)],
                  32, spec["ring_mat"], uv_u=16.0, uv_v=8.0)


def add_conduits(acc, spec):
    prof = spec["prof"]
    top = spec["pipe_top"]
    zs = sorted(set([78.0] + [z for z, _ in prof if 78.0 < z < top] + [top]))
    for sgn in (-1.0, 1.0):
        az = math.radians(spec["pipe_az"] + sgn * 4.6)
        ca, sa = math.cos(az), math.sin(az)
        rings, uvgrid = [], []
        for z in zs:
            rc = prof_r(prof, z)
            cr = rc + 1.15
            cx1, cy1 = cr * ca, cr * sa
            rings.append([(cx1 + 2.0 * math.cos(TAU * i / 12.0), cy1 + 2.0 * math.sin(TAU * i / 12.0), z)
                          for i in range(12)])
            uvgrid.append([(i / 12.0 * 2.0, z / 16.0) for i in range(12)])
        add_loft(acc, rings, uvgrid, lambda j, k: M_STEEL, cap0=(M_STEEL, True),
                 cap1=(M_STEEL, False), smooth=True, u_wrap=2.0)
        # brackets: small 4-gon clamp blocks tying the pipe into the shaft
        for zb in spec["pipe_brackets"]:
            rc = prof_r(prof, zb)
            r_in, r_out = rc - 1.0, rc + 4.0
            hw, hh = 1.5, 0.8
            pts = [(r_in, -hw), (r_out, -hw), (r_out, hw), (r_in, hw)]
            bz = [zb - hh, zb + hh]
            rings = [[(p[0] * ca + (-sa) * p[1], p[0] * sa + ca * p[1], z) for p in pts] for z in bz]
            uvgrid = [[(k / 4.0, z / 8.0) for k in range(4)] for z in bz]
            add_loft(acc, rings, uvgrid, lambda j, k: M_TRIM, cap0=(M_TRIM, False),
                     cap1=(M_TRIM, False), smooth=False, u_wrap=0.0)


def add_crown(acc, spec):
    # stepped lantern turret
    add_vloft(acc, 0.0, 0.0, spec["turret"], 16, lambda j, k: spec["turret_mats"][j],
              cap0=(M_DARK, True), cap1=(M_DARK, False), u_tile=28.0, v_tile=22.0)
    # crown ring + under-neon ring
    add_torus_ring(acc, 0.0, 0.0, spec["crown_z"], spec["crown_R"], spec["crown_a"], spec["crown_b"],
                   48, M_HULL, ncross=6)
    add_torus_ring(acc, 0.0, 0.0, spec["neon_z"], spec["neon_R"], spec["neon_a"], spec["neon_b"],
                   48, spec["ring_mat"], ncross=4)
    # beacon mast with cross-arms + red beacons
    add_vcyl(acc, 0.0, 0.0, spec["mast_z0"], spec["mast_z1"], spec["mast_r"], spec["mast_r"] * 0.62,
             M_STEEL, nside=8, cap0_smooth=True, cap1=True)
    for za in spec["mast_arms"]:
        half = spec["arm_len"] * 0.5
        add_xbeam(acc, -half, half, 0.0, za, 0.42, M_TRIM, nside=6, nseg=1)
        for sx in (-1.0, 1.0):
            add_beacon(acc, sx * (half - 0.1), 0.0, za - 0.25, 1.3, M_RED)
    add_beacon(acc, 0.0, 0.0, spec["top_beacon_z"], spec["top_beacon_r"], M_RED, squat=0.62)
    # four ring beacons on the crown ring
    for q in range(4):
        a = math.radians(45.0 + 90.0 * q)
        x = spec["crown_R"] * math.cos(a)
        y = spec["crown_R"] * math.sin(a)
        ztop = spec["crown_z"] + spec["crown_b"] - 0.4
        add_vcyl(acc, x, y, ztop, spec["ring_beacon_z"] + 0.2, 0.34, 0.28, M_STEEL, nside=6,
                 cap0_smooth=True, cap1=True)
        add_beacon(acc, x, y, spec["ring_beacon_z"], spec["ring_beacon_r"], M_RED)


def build_tower(spec):
    acc = Acc(spec["tag"])
    build_shaft(acc, spec)
    for i in range(6):
        add_rib_and_rail(acc, spec, i * TAU / 6.0)
    add_base_skirt(acc, spec)
    add_collars(acc, spec)
    add_pods(acc, spec)
    add_conduits(acc, spec)
    add_crown(acc, spec)
    return acc


# ----------------------------------------------------------------- skybridge
def build_bridge(idx, h):
    acc = Acc("skybridge_%d" % idx)
    x0 = -120.0 + rib_face_r(SPEC_A, h) - 0.8
    x1 = 120.0 - rib_face_r(SPEC_B, h) + 0.8
    xs = [x0, x0 + 6.0, x0 + 14.0, x1 - 14.0, x1 - 6.0, x1]

    # ---- main deck: chamfered octagon, window-gallery sides
    dy, dz, ch = 5.0, 1.3, 0.6
    prof2 = [(-(dy - ch), -dz), (dy - ch, -dz), (dy, -(dz - ch)), (dy, dz - ch),
             (dy - ch, dz), (-(dy - ch), dz), (-dy, dz - ch), (-dy, -(dz - ch))]
    n = len(prof2)
    s = poly_perim(prof2)
    verts = []
    for x in xs:
        for (py, pz) in prof2:
            verts.append((x, py, pz))
    faces, mats, sm, uvs = [], [], [], []
    side_mats = [M_DARK, M_DARK, M_WIN, M_HULL, M_HULL, M_HULL, M_WIN, M_DARK]
    for j in range(len(xs) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((j * n + k, j * n + k2, (j + 1) * n + k2, (j + 1) * n + k))
            mats.append(M_STEEL if j in (0, len(xs) - 2) else side_mats[k])
            sm.append(True)
            if j not in (0, len(xs) - 2) and k in (2, 6):
                uvs.append([(xs[j] / 32.0, 0.774), (xs[j] / 32.0, 0.842),
                            (xs[j + 1] / 32.0, 0.842), (xs[j + 1] / 32.0, 0.774)])
            else:
                uvs.append([(xs[j] / 32.0, s[k] / 12.0), (xs[j] / 32.0, s[k2] / 12.0),
                            (xs[j + 1] / 32.0, s[k2] / 12.0), (xs[j + 1] / 32.0, s[k] / 12.0)])
    f0 = tuple(range(n - 1, -1, -1))
    faces.append(f0); mats.append(M_STEEL); sm.append(False); uvs.append(box_uv(verts, f0))
    base = (len(xs) - 1) * n
    f1 = tuple(base + k for k in range(n))
    faces.append(f1); mats.append(M_STEEL); sm.append(False); uvs.append(box_uv(verts, f1))
    acc.add(verts, faces, mats, sm, uvs)

    # ---- roof spine beam
    sy, sz0, sz1, sc = 2.2, 1.22, 3.05, 0.45
    prof3 = [(-(sy - sc), sz0), (sy - sc, sz0), (sy, sz0 + sc), (sy, sz1 - sc),
             (sy - sc, sz1), (-(sy - sc), sz1), (-sy, sz1 - sc), (-sy, sz0 + sc)]
    s3 = poly_perim(prof3)
    xs_sp = [x0 + 0.5] + xs[1:-1] + [x1 - 0.5]
    rings, uvgrid = [], []
    for x in xs_sp:
        rings.append([(x, py, pz) for (py, pz) in prof3])
        uvgrid.append([(x / 32.0, s3[k] / 12.0) for k in range(8)])

    def spine_mat(j, k):
        if j in (0, len(xs_sp) - 2):
            return M_DARK
        return M_DARK if k in (0, 4) else M_STEEL

    add_loft(acc, rings, uvgrid, spine_mat, cap0=(M_DARK, False), cap1=(M_DARK, False),
             smooth=True, u_wrap=0.0)

    # ---- neon rails
    def add_box_beam(xa, xb, y0, y1, za, zb, mat):
        pts = [(y0, za), (y1, za), (y1, zb), (y0, zb)]
        rgs = [[(xa, p[0], p[1]) for p in pts], [(xb, p[0], p[1]) for p in pts]]
        uvg = [[(p[0] / 8.0, p[1] / 8.0) for p in pts], [(p[0] / 8.0, p[1] / 8.0) for p in pts]]
        add_loft(acc, rgs, uvg, lambda j, k: mat, cap0=(mat, False), cap1=(mat, False),
                 smooth=False, u_wrap=0.0)

    add_box_beam(x0 + 6.0, x1 - 6.0, -0.28, 0.28, 2.70, 3.45, M_CYAN)
    add_box_beam(x0 + 6.0, x1 - 6.0, 4.27, 4.83, 0.95, 1.85, M_CYAN)
    add_box_beam(x0 + 6.0, x1 - 6.0, -4.83, -4.27, 0.95, 1.85, M_CYAN)
    add_box_beam(x0 + 6.0, x1 - 6.0, -0.5, 0.5, -1.95, -0.95, M_AMB)

    # ---- under-deck truss (2 planes y = +-3.6)
    tx0, tx1 = x0 + 3.0, x1 - 3.0
    for sy_ in (-3.6, 3.6):
        add_xbeam(acc, tx0, tx1, sy_, -5.35, 0.56, M_STEEL, nside=8, nseg=5)
        nb = 10
        step = (tx1 - tx0) / nb
        for b in range(nb):
            xa = tx0 + step * b
            xb = xa + step
            if b % 2 == 0:
                p0, p1 = (xa, sy_, -5.35), (xb, sy_, -1.35)
            else:
                p0, p1 = (xa, sy_, -1.35), (xb, sy_, -5.35)
            add_rod(acc, p0, p1, 0.30, M_STEEL, nside=4, smooth=False, cap0_smooth=True)
    for t in range(5):
        xt = tx0 + (tx1 - tx0) * (t + 0.5) / 5.0
        add_rod(acc, (xt, -3.6, -5.35), (xt, 3.6, -5.35), 0.30, M_STEEL, nside=4, smooth=False)

    # ---- socket collars where the deck leaves the buttress ribs
    for (xa, xb) in ((x0 - 0.6, x0 + 4.6), (x1 - 4.6, x1 + 0.6)):
        py, pz, cc = 5.45, 1.72, 0.7
        prof4 = [(-(py - cc), -pz), (py - cc, -pz), (py, -(pz - cc)), (py, pz - cc),
                 (py - cc, pz), (-(py - cc), pz), (-py, pz - cc), (-py, -(pz - cc))]
        rgs = [[(xa, p[0], p[1]) for p in prof4], [(xb, p[0], p[1]) for p in prof4]]
        uvg = [[(k / 8.0, 0.0) for k in range(8)], [(k / 8.0, 1.0) for k in range(8)]]
        add_loft(acc, rgs, uvg, lambda j, k: M_STEEL, cap0=(M_STEEL, False),
                 cap1=(M_STEEL, False), smooth=True, u_wrap=0.0)

    # ---- mid-span antenna masts + red beacons on bridges 1 and 3
    if idx != 2:
        for xm in (x0 + (x1 - x0) * 0.3, x0 + (x1 - x0) * 0.7):
            add_vcyl(acc, xm, 0.0, 2.0, 6.6, 0.42, 0.28, M_STEEL, nside=6, cap0_smooth=True)
            add_beacon(acc, xm, 0.0, 6.3, 1.05, M_RED)

    # ---- skybridge_2 hub: octagonal transfer drum wrapped around the deck at mid-span
    if idx == 2:
        hub = [(-8.2, 10.6), (-6.6, 12.8), (-2.2, 13.5), (2.6, 13.5), (5.2, 11.8),
               (7.0, 8.6), (9.2, 4.8)]
        hmats = [M_DARK, M_WIN, M_HULL, M_WIN, M_DARK, M_STEEL]
        add_vloft(acc, 0.0, 0.0, hub, 16, lambda j, k: hmats[j],
                  cap0=(M_DARK, True), cap1=(M_DARK, False), u_tile=28.0, v_tile=20.0)
        add_ring_band(acc, 0.0, 0.0,
                      [(12.4, 3.3), (14.1, 3.3), (14.1, 4.7), (12.4, 4.7)],
                      16, M_AMB, uv_u=16.0, uv_v=8.0)
        add_vcyl(acc, 0.0, 0.0, 8.4, 12.2, 0.5, 0.32, M_STEEL, nside=6, cap0_smooth=True)
        add_beacon(acc, 0.0, 0.0, 12.0, 1.7, M_RED)
    return acc


# ----------------------------------------------------------------- podium
def add_pilaster(acc, wx, wy, nx, ny, a, depth, z0, z1, mat=M_STEEL):
    """Battered pilaster on a wall plane: face through (wx, wy) with outward normal (nx, ny)."""
    c = 0.7
    pts = [(-a, -0.8), (a, -0.8), (a, depth - c), (a - c, depth), (-a + c, depth), (-a, depth - c)]
    tx, ty = -ny, nx

    def world(pt, z):
        t, d = pt
        return (wx + tx * t + nx * d, wy + ty * t + ny * d, z)

    rings = [[world(p, z0) for p in pts], [world(p, z1) for p in pts]]
    uvg = [[(k / 6.0, z0 / 16.0) for k in range(6)], [(k / 6.0, z1 / 16.0) for k in range(6)]]
    add_loft(acc, rings, uvg, lambda j, k: mat, cap0=(mat, True), cap1=(mat, False),
             smooth=False, u_wrap=0.0)


def add_fin_x(acc, xc, yz, thick, mat=M_STEEL):
    """Slanted buttress fin: (y, z) quad profile extruded along x."""
    rgs = [[(xc - thick * 0.5, p[0], p[1]) for p in yz],
           [(xc + thick * 0.5, p[0], p[1]) for p in yz]]
    uvg = [[(k / 4.0, 0.0) for k in range(4)], [(k / 4.0, 1.0) for k in range(4)]]
    add_loft(acc, rgs, uvg, lambda j, k: mat, cap0=(mat, False), cap1=(mat, False),
             smooth=False, u_wrap=0.0)


def add_fin_y(acc, yc, xz, thick, mat=M_STEEL):
    """Slanted buttress fin: (x, z) quad profile extruded along y."""
    rgs = [[(p[0], yc - thick * 0.5, p[1]) for p in xz],
           [(p[0], yc + thick * 0.5, p[1]) for p in xz]]
    uvg = [[(k / 4.0, 0.0) for k in range(4)], [(k / 4.0, 1.0) for k in range(4)]]
    add_loft(acc, rgs, uvg, lambda j, k: mat, cap0=(mat, False), cap1=(mat, False),
             smooth=False, u_wrap=0.0)


def build_podium():
    acc = Acc("podium")

    # ---- buried plinth (-40..-18) + sub-plinth (-19..0)
    add_poly_loft(acc, [(chamfer_rect(392, 178, 44), -40.0), (chamfer_rect(392, 178, 44), -18.0)],
                  lambda j, k: M_DARK, top_mat=M_DARK, bot_mat=M_DARK)
    add_poly_loft(acc, [(chamfer_rect(378, 166, 40), -19.0), (chamfer_rect(378, 166, 40), 0.0)],
                  lambda j, k: M_STEEL, top_mat=M_DARK, bot_mat=M_DARK)

    # ---- tier 1: z -1 .. 40, chamfered 362 x 152
    P1 = chamfer_rect(362, 152, 38)
    t1 = [(-1.0, 1.0), (9.0, 1.0), (13.0, 1.0), (27.0, 1.0), (31.0, 1.0), (38.0, 1.0), (40.0, 1.0)]
    t1m = [M_DARK, M_STEEL, M_WIN, M_HULL, M_WIN, M_STEEL]
    layers = [([(x * sc, y * sc) for (x, y) in P1], z) for z, sc in t1]
    add_poly_loft(acc, layers, lambda j, k: t1m[j], top_mat=M_DARK, bot_mat=M_DARK)

    # ---- belt 1 (terrace cornice + amber neon band)
    add_poly_loft(acc, [(chamfer_rect(368, 158, 39), 37.5), (chamfer_rect(368, 158, 39), 43.5)],
                  lambda j, k: M_STEEL, top_mat=M_HULL, bot_mat=M_DARK)
    add_poly_loft(acc, [(chamfer_rect(371, 161, 40), 40.5), (chamfer_rect(371, 161, 40), 43.0)],
                  lambda j, k: M_AMB, top_mat=M_AMB, bot_mat=M_AMB)

    # ---- tier 2: z 39 .. 80, chamfered 348 x 132 (fully covers both tower footprints)
    P2 = chamfer_rect(348, 132, 34)
    t2 = [(39.0, 1.0), (50.0, 1.0), (62.0, 1.0), (68.0, 1.0), (76.0, 1.0), (80.0, 1.0)]
    t2m = [M_DARK, M_WIN, M_HULL, M_WIN, M_STEEL]
    layers = [([(x * sc, y * sc) for (x, y) in P2], z) for z, sc in t2]
    add_poly_loft(acc, layers, lambda j, k: t2m[j], top_mat=M_DARK, bot_mat=M_DARK)

    # ---- belt 2 (roof cornice + cyan neon parapet band)
    add_poly_loft(acc, [(chamfer_rect(354, 138, 35), 77.0), (chamfer_rect(354, 138, 35), 82.4)],
                  lambda j, k: M_STEEL, top_mat=M_HULL, bot_mat=M_DARK)
    add_poly_loft(acc, [(chamfer_rect(357, 141, 36), 79.6), (chamfer_rect(357, 141, 36), 81.8)],
                  lambda j, k: M_CYAN, top_mat=M_CYAN, bot_mat=M_CYAN)

    # ---- tier 1 pilasters (long sides y=+-76, short sides x=+-181, chamfer corners)
    for sy in (-1.0, 1.0):
        for x in (-126.0, -84.0, -42.0, 0.0, 42.0, 84.0, 126.0):
            add_pilaster(acc, x, sy * 76.0, 0.0, sy, 2.4, 1.7, -0.4, 41.0)
    for sx in (-1.0, 1.0):
        for y in (-18.0, 18.0):
            add_pilaster(acc, sx * 181.0, y, sx, 0.0, 2.4, 1.7, -0.4, 41.0)
        for sy in (-1.0, 1.0):
            add_pilaster(acc, sx * 162.0, sy * 57.0, sx * 0.7071, sy * 0.7071, 2.2, 1.7, -0.4, 41.0)

    # ---- tier 2 pilasters (long sides y=+-66, short sides x=+-174, chamfer corners)
    for sy in (-1.0, 1.0):
        for x in (-112.0, -56.0, 0.0, 56.0, 112.0):
            add_pilaster(acc, x, sy * 66.0, 0.0, sy, 2.2, 1.6, 39.6, 78.0)
    for sx in (-1.0, 1.0):
        add_pilaster(acc, sx * 174.0, 0.0, sx, 0.0, 2.2, 1.6, 39.6, 78.0)
        for sy in (-1.0, 1.0):
            add_pilaster(acc, sx * 157.0, sy * 49.0, sx * 0.7071, sy * 0.7071, 2.0, 1.6, 39.6, 78.0)

    # ---- tier 1 facade neon slits (amber) between the long-side pilasters
    for sy in (-1.0, 1.0):
        for x in (-105.0, -63.0, -21.0, 21.0, 63.0, 105.0):
            pts = [(x - 0.45, sy * 75.55), (x + 0.45, sy * 75.55),
                   (x + 0.45, sy * 76.65), (x - 0.45, sy * 76.65)]
            rgs = [[(p[0], p[1], 14.0) for p in pts], [(p[0], p[1], 37.0) for p in pts]]
            uvg = [[(k / 4.0, 0.0) for k in range(4)], [(k / 4.0, 1.0) for k in range(4)]]
            add_loft(acc, rgs, uvg, lambda j, k: M_AMB, cap0=(M_AMB, False),
                     cap1=(M_AMB, False), smooth=False, u_wrap=0.0)

    # ---- terrace buttress fins (belt 1 top -> tier 2 wall)
    for sy in (-1.0, 1.0):
        yz = [(sy * 65.4, 41.0), (sy * 78.6, 41.0), (sy * 67.6, 67.5), (sy * 65.2, 67.5)]
        for x in (-104.0, -52.0, 0.0, 52.0, 104.0):
            add_fin_x(acc, x, yz, 2.8)
    for sx in (-1.0, 1.0):
        xz = [(sx * 173.2, 67.5), (sx * 175.6, 67.5), (sx * 182.6, 41.0), (sx * 172.5, 41.0)]
        for y in (-24.0, 0.0, 24.0):
            add_fin_y(acc, y, xz, 2.6)

    # ---- podium long-side service pipes + clamps
    for sy in (-1.0, 1.0):
        add_xbeam(acc, -124.0, 124.0, sy * 77.2, 22.0, 1.1, M_STEEL, nside=8, nseg=4)
        for xb in (-108.0, -54.0, 0.0, 54.0, 108.0):
            pts = [(75.8, 20.4), (79.4, 20.4), (79.4, 23.6), (75.8, 23.6)]
            rgs = [[(xb - 0.9, sy * p[0], p[1]) for p in pts], [(xb + 0.9, sy * p[0], p[1]) for p in pts]]
            uvg = [[(k / 4.0, 0.0) for k in range(4)], [(k / 4.0, 1.0) for k in range(4)]]
            add_loft(acc, rgs, uvg, lambda j, k: M_TRIM, cap0=(M_TRIM, False),
                     cap1=(M_TRIM, False), smooth=False, u_wrap=0.0)

    # ---- roof plant (all within |x| <= 65, clear of the tower skirts)
    # central service spine
    PS = chamfer_rect(44, 36, 8)
    sp = [(79.0, 1.0), (86.0, 1.0), (92.0, 1.0), (96.0, 1.0), (100.0, 0.96)]
    spm = [M_DARK, M_WIN, M_GLASS, M_STEEL]
    layers = [([(x * sc, y * sc) for (x, y) in PS], z) for z, sc in sp]
    add_poly_loft(acc, layers, lambda j, k: spm[j], top_mat=M_DARK, bot_mat=M_DARK,
                  u_tile=24.0, v_tile=18.0)
    add_poly_loft(acc, [(chamfer_rect(46.6, 38.6, 8.6), 95.0), (chamfer_rect(46.6, 38.6, 8.6), 97.0)],
                  lambda j, k: M_MAG, top_mat=M_MAG, bot_mat=M_MAG)
    for (ax, a_top) in ((-11.0, 112.0), (0.0, 120.0), (11.0, 115.0)):
        add_vcyl(acc, ax, 0.0, 99.4, a_top, 0.62, 0.3, M_STEEL, nside=6, cap0_smooth=True)
        add_beacon(acc, ax, 0.0, a_top - 0.25, 1.05, M_RED)

    # roof pipes + supports
    for sy in (-1.0, 1.0):
        add_xbeam(acc, -26.0, 26.0, sy * 23.0, 81.3, 1.15, M_STEEL, nside=8, nseg=2)
        for xb in (-22.0, 0.0, 22.0):
            rgs = [[(xb - 0.9, sy * 23.0 - 1.4, 79.2), (xb + 0.9, sy * 23.0 - 1.4, 79.2),
                    (xb + 0.9, sy * 23.0 + 1.4, 79.2), (xb - 0.9, sy * 23.0 + 1.4, 79.2)],
                   [(xb - 0.9, sy * 23.0 - 1.4, 82.6), (xb + 0.9, sy * 23.0 - 1.4, 82.6),
                    (xb + 0.9, sy * 23.0 + 1.4, 82.6), (xb - 0.9, sy * 23.0 + 1.4, 82.6)]]
            add_loft(acc, rgs, [[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]] * 2,
                     lambda j, k: M_TRIM, cap0=(M_TRIM, False), cap1=(M_TRIM, False),
                     smooth=False, u_wrap=0.0)

    # two helipads at (+-38, 0) with amber ring + H mark
    for hx in (-38.0, 38.0):
        add_vcyl(acc, hx, 0.0, 79.2, 81.2, 12.0, 12.0, M_DARK, nside=16, cap0_smooth=True, cap1=False,
                 mat_cap=M_STEEL)
        add_ring_band(acc, hx, 0.0, [(9.4, 80.7), (10.9, 80.7), (10.9, 81.45), (9.4, 81.45)],
                      16, M_AMB, uv_u=16.0, uv_v=8.0)
        for (xa, xb, ya, yb) in ((-4.0, 4.0, -3.2, -2.2), (-4.0, 4.0, 2.2, 3.2),
                                 (-2.6, 2.6, -0.5, 0.5)):
            rgs = [[(hx + xa, ya, 80.6), (hx + xb, ya, 80.6), (hx + xb, yb, 80.6), (hx + xa, yb, 80.6)],
                   [(hx + xa, ya, 81.45), (hx + xb, ya, 81.45), (hx + xb, yb, 81.45), (hx + xa, yb, 81.45)]]
            add_loft(acc, rgs, [[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]] * 2,
                     lambda j, k: M_TRIM, cap0=(M_TRIM, False), cap1=(M_TRIM, False),
                     smooth=False, u_wrap=0.0)

    # vent stacks + AC drums
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            add_vcyl(acc, sx * 56.0, sy * 40.0, 79.0, 89.5, 2.7, 2.1, M_STEEL, nside=12,
                     cap0_smooth=True, cap1=False, mat_cap=M_DARK)
            add_ring_band(acc, sx * 56.0, sy * 40.0,
                          [(1.65, 89.6), (2.7, 89.6), (2.7, 90.6), (1.65, 90.6)], 12, M_AMB,
                          uv_u=12.0, uv_v=8.0)
            add_vcyl(acc, sx * 59.0, sy * 20.0, 79.0, 85.0, 4.4, 3.6, M_HULL, nside=6,
                     cap0_smooth=True, cap1=False, mat_cap=M_DARK)
    # two roof blockhouses
    for sy in (-1.0, 1.0):
        PB = chamfer_rect(12.0, 9.0, 1.6)
        layers = [([(x, sy * 46.0 + y) for (x, y) in PB], 79.0),
                  ([(x, sy * 46.0 + y) for (x, y) in PB], 84.5)]
        add_poly_loft(acc, layers, lambda j, k: M_HULL, top_mat=M_DARK, bot_mat=M_DARK,
                      u_tile=16.0, v_tile=12.0)
    return acc


# ----------------------------------------------------------------- Blender scene / export
def recalc_and_verify(me, name):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.faces.ensure_lookup_table()
    visited = set()
    neg = 0
    nis = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        stack = [f]
        visited.add(f.index)
        comp = []
        while stack:
            c = stack.pop()
            comp.append(c)
            for e in c.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        vol = 0.0
        for cf in comp:
            vs = [v.co for v in cf.verts]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
        nis += 1
        if vol < 0.0:
            neg += 1
            print("NEGATIVE_ISLAND", name, "faces", len(comp), "vol", vol)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return nis, neg


def make_object(acc, mats, loc=(0.0, 0.0, 0.0)):
    me = bpy.data.meshes.new(acc.name)
    me.from_pydata(acc.v, [], acc.f)
    me.update()
    for m in mats:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UVMap")
    for pi, p in enumerate(me.polygons):
        p.material_index = acc.fmat[pi]
        p.use_smooth = acc.fsmooth[pi]
        uv = acc.fuv[pi]
        for k, li in enumerate(p.loop_indices):
            uvl.data[li].uv = uv[k]
    nis, neg = recalc_and_verify(me, acc.name)
    o = bpy.data.objects.new(acc.name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    print("OBJECT %-14s tris=%6d rawverts=%6d islands=%4d neg=%d" %
          (acc.name, acc.tris(), len(acc.v), nis, neg))
    if neg:
        raise RuntimeError("negative islands in " + acc.name)
    return o


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()

    accs = {}
    accs["podium"] = build_podium()
    accs["twin_a"] = build_tower(SPEC_A)
    accs["twin_b"] = build_tower(SPEC_B)
    for i, h in enumerate(BRIDGE_H):
        accs["skybridge_%d" % (i + 1)] = build_bridge(i + 1, h)

    root = bpy.data.objects.new("arcology_b_root", None)
    bpy.context.collection.objects.link(root)

    objs = {}
    objs["podium"] = make_object(accs["podium"], mats, (0.0, 0.0, 0.0))
    objs["twin_a"] = make_object(accs["twin_a"], mats, (SPEC_A["cx"], SPEC_A["cy"], 0.0))
    objs["twin_b"] = make_object(accs["twin_b"], mats, (SPEC_B["cx"], SPEC_B["cy"], 0.0))
    for i, h in enumerate(BRIDGE_H):
        nm = "skybridge_%d" % (i + 1)
        objs[nm] = make_object(accs[nm], mats, (0.0, 0.0, h))
    for nm in ("podium", "twin_a", "twin_b", "skybridge_1", "skybridge_2", "skybridge_3"):
        objs[nm].parent = root

    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for nm in ("podium", "twin_a", "twin_b", "skybridge_1", "skybridge_2", "skybridge_3"):
        objs[nm].select_set(True)
    bpy.context.view_layer.objects.active = root
    path = GLB
    t_start = time.time() - 2.0
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                                   export_yup=True, export_apply=True)
    size = os.path.getsize(path) if os.path.exists(path) else -1
    fresh = size > 0 and os.path.getmtime(path) >= t_start
    print("EXPORT", path, size, rc, "fresh", fresh)
    if not fresh or rc != {'FINISHED'}:
        raise SystemExit(1)
    total_tris = sum(a.tris() for a in accs.values())
    print("BUILD_OK total_tris=%d rawverts=%d secs=%.1f" %
          (total_tris, sum(len(a.v) for a in accs.values()), time.time() - t0))


if __name__ == "__main__":
    main()
