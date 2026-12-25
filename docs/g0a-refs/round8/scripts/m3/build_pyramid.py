#!/usr/bin/env python3
"""mega_pyramid.glb  -- WP m3 (Round 8 swarm smy2ic203)  --  阶梯金字塔「日冕方尖城」

A deterministic, op-primitive-free Blender 5.2 (bpy + bmesh) builder.
Single node `pyramid_assembly`, origin = base centre at ground, +Y up in glTF
(Blender +Z up), +Z front in glTF (Blender -Y front).

Layout (Blender Z-up, metres):
  base 240 x 240 chamfered octagon (hw 120 @ z=0), buried to z = -55
  8 stepped terraces (batter 3.5 %, setback 8.5 m, 3 deg cumulative twist/tier)
  wall tops A = 123.5 .. 775, eave tops T = 130 .. 780
  crown: pedestal + obelisk + amber pyramidion + red beacon tip at z = 840.0
  front (+Z glTF) gate: stair, cheek walls, twin neon pylons, lintel, lit door core

Run:  PYTHONHASHSEED=0 <blender> --background --python scripts/build_pyramid.py
"""
import os, sys, math, time
import bpy, bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.environ.get("RSB_OUT") or os.path.join(HERE, "..", "out"))
os.makedirs(OUT, exist_ok=True)
TEX = os.path.abspath(os.path.join(HERE, "..", "out", "tex", "mega_windows.png"))
GLB = os.path.join(OUT, "mega_pyramid.glb")
TAU = math.tau

# ----------------------------------------------------------------- materials
(M_DARK, M_STEEL, M_HULL, M_GLASS, M_TRIM, M_WIN,
 M_CYAN, M_MAG, M_AMB, M_RED) = range(10)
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
    m.use_backface_culling = True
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


# ----------------------------------------------------------------- vector helpers
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vnorm(a):
    l = math.sqrt(vdot(a, a)) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def rot2(x, y, rad):
    c, s = math.cos(rad), math.sin(rad)
    return (x * c - y * s, x * s + y * c)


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


def box_uv2(verts, face, su=16.0, sv=16.0):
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
        out.append((u / su, v / sv))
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
        self.ftag = []
        self.tags = {}

    def add(self, verts, faces, mats, smooth, uvs, tag=None):
        assert len(faces) == len(mats) == len(smooth) == len(uvs)
        base = len(self.v)
        if tag:
            self.tags[tag] = self.tags.get(tag, 0) + sum(len(f) - 2 for f in faces)
        if isinstance(smooth, bool):
            smooth = [smooth] * len(faces)
        self.v.extend(verts)
        for i, face in enumerate(faces):
            self.f.append(tuple(base + k for k in face))
            self.fmat.append(mats[i])
            self.fsmooth.append(smooth[i])
            self.fuv.append(uvs[i])
            self.ftag.append(tag or "?")

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def add_loft(acc, rings, uvgrid, strip_mat, cap0=None, cap1=None, smooth=True, u_wrap=0.0, tag=None):
    """Closed-ring loft: rings[j][k], k wraps for 0..n-1 (ring not repeated).
    strip_mat = callable(j,k) or int.  cap0/cap1 = (mat, smooth) or None."""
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
        uvs.append(box_uv2(verts, f))
    if cap1 is not None:
        base = (m - 1) * n
        f = tuple(base + k for k in range(n))
        faces.append(f); mats.append(cap1[0]); sm.append(cap1[1])
        uvs.append(box_uv2(verts, f))
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


# ----------------------------------------------------------------- octagon helpers
def oct_poly(hw, c, rot_deg=0.0, cx=0.0, cy=0.0):
    """Chamfered square, CCW, vertex 0 at (-(hw-c), -hw) (front-left)."""
    r = math.radians(rot_deg)
    pts = [(-(hw - c), -hw), (hw - c, -hw), (hw, -(hw - c)), (hw, hw - c),
           (hw - c, hw), (-(hw - c), hw), (-hw, hw - c), (-hw, -(hw - c))]
    c_, s_ = math.cos(r), math.sin(r)
    return [(cx + x * c_ - y * s_, cy + x * s_ + y * c_) for (x, y) in pts]


def poly_perim(poly):
    s = [0.0]
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return s


def add_oct_loft(acc, seq, top_mat=M_DARK, bot_mat=M_DARK, rot=0.0,
                 u_tile=32.0, v_tile=24.0, top_smooth=False, tag=None):
    """seq = [(z, hw, c, strip_mat_from_prev_or_None), ...] -- closed octagonal loft."""
    rings, uvg = [], []
    poly0 = oct_poly(seq[0][1], seq[0][2], rot)
    sp = poly_perim(poly0)
    for (z, hw, c, m) in seq:
        rings.append([(x, y, z) for (x, y) in oct_poly(hw, c, rot)])
        uvg.append([(sp[k] / u_tile, z / v_tile) for k in range(8)])
    mats = [s[3] for s in seq[1:]]
    add_loft(acc, rings, uvg, lambda j, k: mats[j], cap0=(bot_mat, False),
             cap1=(top_mat, top_smooth), smooth=False, u_wrap=sp[8] / u_tile, tag=tag)


def add_oct_belt(acc, zc, h, hw, c, proud, mat, rot=0.0, tag="belts"):
    """Octagonal ring prism (closed solid) around the tier at height zc."""
    z0, z1 = zc - h * 0.5, zc + h * 0.5
    seq = [(z0, hw + proud, c + 0.414 * proud, None),
           (z1, hw + proud, c + 0.414 * proud, mat)]
    add_oct_loft(acc, seq, top_mat=mat, bot_mat=mat, rot=rot, tag=tag)


def add_poly_ring(acc, poly_out, poly_in, z0, z1, mat_outer, mat_top, mat_inner,
                  mat_bottom, rot=0.0, u_tile=16.0, tag="parapets"):
    """Closed rectangular-section ring swept along a polygon (true closed torus)."""
    n = len(poly_out)
    verts = []
    for k in range(n):
        ox, oy = rot2(poly_out[k][0], poly_out[k][1], rot)
        ix, iy = rot2(poly_in[k][0], poly_in[k][1], rot)
        verts += [(ox, oy, z0), (ox, oy, z1), (ix, iy, z1), (ix, iy, z0)]
    per = poly_perim(poly_out)
    h = z1 - z0
    faces, mats, sm, uvs = [], [], [], []
    for k in range(n):
        k2 = (k + 1) % n
        a = 4 * k; b = 4 * k2
        u0 = per[k] / u_tile; u1 = per[k + 1] / u_tile
        for s, (i0, i1, mm) in enumerate(((0, 1, mat_outer), (1, 2, mat_top),
                                          (2, 3, mat_inner), (3, 0, mat_bottom))):
            faces.append((a + i0, a + i1, b + i1, b + i0))
            mats.append(mm); sm.append(False)
            v0 = (0.0, h, h, 0.0)[i0] / 8.0
            v1 = (0.0, h, h, 0.0)[i1] / 8.0
            uvs.append([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


# ----------------------------------------------------------------- profile rib family
FACES = [((0.0, -1.0), (1.0, 0.0)),    # 0 front (-Y blender / +Z glTF)
         ((1.0, 0.0), (0.0, 1.0)),     # 1 right (+X)
         ((0.0, 1.0), (-1.0, 0.0)),    # 2 back (+Y)
         ((-1.0, 0.0), (0.0, -1.0))]   # 3 left (-X)


def add_face_profile(acc, n, t, rot_rad, zs, plane_fn, xi_fn, sec_fn, mat_fn,
                     smooth=True, cap0=(M_STEEL, False), cap1=(M_TRIM, False),
                     u_tile=16.0, tag="ribs"):
    """Face-frame loft.
    plane_fn(z) -> distance of the wall plane along n at height z
    xi_fn(z)    -> tangent centre coordinate
    sec_fn(z)   -> list of (a, b): a along tangent, b along n relative to plane
    all points rotated by rot_rad about origin.
    """
    rings, uvg = [], []
    ncross = None
    for z in zs:
        d = plane_fn(z)
        xi = xi_fn(z)
        sec = sec_fn(z)
        ncross = len(sec)
        ring = []
        for (a, b) in sec:
            x = n[0] * (d + b) + t[0] * (xi + a)
            y = n[1] * (d + b) + t[1] * (xi + a)
            rx, ry = rot2(x, y, rot_rad)
            ring.append((rx, ry, z))
        rings.append(ring)
        uvg.append([(k / float(ncross), z / u_tile) for k in range(ncross)])
    add_loft(acc, rings, uvg, mat_fn, cap0=cap0, cap1=cap1, smooth=smooth,
             u_wrap=0.0, tag=tag)


def sec_neon_hex(w, nw, out, emb):
    """6-point rib section: wide at wall, narrow glowing front facet (index 2)."""
    chf = (w - nw) * 0.5
    w2 = w * 0.5
    return [(-w2, -emb), (-w2, out - chf), (-w2 + chf, out), (w2 - chf, out),
            (w2, out - chf), (w2, -emb)]


def sec_chamfer_quad(w, out, emb, ch):
    w2 = w * 0.5
    return [(-w2, -emb), (-w2 + ch, out), (w2 - ch, out), (w2, -emb)]


# ----------------------------------------------------------------- primitives
def add_vloft(acc, cx, cy, zs_rs, nside, mats, cap0=None, cap1=None, smooth=True,
              phase=0.5, u_tile=16.0, tag=None):
    """zs_rs = [(z, r), ...]; mats = list per strip or callable."""
    rings, uvg = [], []
    for (z, r) in zs_rs:
        rings.append([(cx + r * math.cos((k + phase) * TAU / nside),
                       cy + r * math.sin((k + phase) * TAU / nside), z) for k in range(nside)])
        uvg.append([(k / float(nside), z / u_tile) for k in range(nside)])
    add_loft(acc, rings, uvg, lambda j, k: (mats[j] if not callable(mats) else mats(j, k)),
             cap0=cap0, cap1=cap1, smooth=smooth, u_wrap=0.0, tag=tag)


def add_rod(acc, p0, p1, r, mat, nside=6, smooth=True, cap0_smooth=False,
            cap1_smooth=False, tag=None):
    ax = vnorm(vsub(p1, p0))
    ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.92 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(ax, ref))
    v = vcross(ax, u)
    L = math.sqrt(vdot(vsub(p1, p0), vsub(p1, p0)))
    rings, uvg = [], []
    for (p, tt) in ((p0, 0.0), (p1, L)):
        ring = []
        for i in range(nside):
            a = TAU * i / nside
            c, s = math.cos(a) * r, math.sin(a) * r
            ring.append((p[0] + u[0] * c + v[0] * s, p[1] + u[1] * c + v[1] * s,
                         p[2] + u[2] * c + v[2] * s))
        rings.append(ring)
        uvg.append([(i / float(nside), tt / 16.0) for i in range(nside)])
    add_loft(acc, rings, uvg, lambda j, k: mat, cap0=(mat, cap0_smooth),
             cap1=(mat, cap1_smooth), smooth=smooth, u_wrap=0.0, tag=tag)


def add_beam(acc, p0, p1, w, h, mat, tag=None):
    """Box beam between two points: w across (horizontal), h in the vertical-ish plane."""
    ax = vnorm(vsub(p1, p0))
    ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.92 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(ax, ref))
    v = vnorm(vcross(u, ax))
    hw, hh = w * 0.5, h * 0.5
    rings = []
    for p in (p0, p1):
        rings.append([(p[0] + u[0] * hw * sx + v[0] * hh * sy,
                       p[1] + u[1] * hw * sx + v[1] * hh * sy,
                       p[2] + u[2] * hw * sx + v[2] * hh * sy)
                      for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    L = math.sqrt(vdot(vsub(p1, p0), vsub(p1, p0)))
    uvg = [[(k / 4.0, 0.0) for k in range(4)], [(k / 4.0, L / 16.0) for k in range(4)]]
    add_loft(acc, rings, uvg, lambda j, k: mat, cap0=(mat, False), cap1=(mat, False),
             smooth=False, u_wrap=0.0, tag=tag)


def add_bbox(acc, x0, x1, y0, y1, z0, z1, mat, top_mat=None, bot_mat=None,
             su=32.0, sv=24.0, tag=None):
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
             (4, 5, 6, 7), (3, 2, 1, 0)]
    mats = [mat, mat, mat, mat, top_mat if top_mat is not None else mat,
            bot_mat if bot_mat is not None else mat]
    sm = [False] * 6
    uvs = [box_uv2(verts, f, su, sv) for f in faces]
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


def _earclip(poly):
    """Triangulate a simple 2D polygon (list of (x, y)); returns index triangles."""
    n = len(poly)
    idx = list(range(n))
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        d1 = cross(a, b, p); d2 = cross(b, c, p); d3 = cross(c, a, p)
        return (d1 >= 0 and d2 >= 0 and d3 >= 0)

    area2 = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area2 < 0:
        idx.reverse()
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        m = len(idx)
        ear = False
        for i in range(m):
            ia, ib, ic = idx[(i - 1) % m], idx[i], idx[(i + 1) % m]
            a, b, c = poly[ia], poly[ib], poly[ic]
            cr = cross(a, b, c)
            if cr <= 1e-12:
                continue
            ok = True
            for j in range(m):
                ij = idx[j]
                if ij in (ia, ib, ic):
                    continue
                if inside(poly[ij], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((ia, ib, ic))
                idx.pop(i)
                ear = True
                break
        if not ear:
            break
    if len(idx) == 3:
        a, b, c = poly[idx[0]], poly[idx[1]], poly[idx[2]]
        if abs(cross(a, b, c)) > 1e-12:
            tris.append((idx[0], idx[1], idx[2]))
    return tris


def add_prism_x(acc, prof, x0, x1, mat_edge, mat_cap, smooth=False, tag=None):
    """Extrude a closed (y, z) profile along X from x0 to x1 (ear-clipped caps)."""
    n = len(prof)
    rings = [[(x0, y, z) for (y, z) in prof], [(x1, y, z) for (y, z) in prof]]
    verts = [p for ring in rings for p in ring]
    faces, mats, sm, uvs = [], [], [], []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((k, k2, n + k2, n + k))
        mats.append(mat_edge(0, k) if callable(mat_edge) else mat_edge)
        sm.append(smooth)
        uvs.append([(k / float(n), x0 / 16.0), ((k + 1) / float(n), x0 / 16.0),
                    ((k + 1) / float(n), x1 / 16.0), (k / float(n), x1 / 16.0)])
    ctris = _earclip(prof)
    for (ia, ib, ic) in ctris:
        faces.append((ia, ib, ic)); mats.append(mat_cap); sm.append(False)
        uvs.append(box_uv2(verts, faces[-1]))
        faces.append((n + ia, n + ib, n + ic)); mats.append(mat_cap); sm.append(False)
        uvs.append(box_uv2(verts, faces[-1]))
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


def add_ring_band2(acc, cx, cy, prof, nseg, mats, uv_u=16.0, uv_v=8.0, smooth=True,
                   tag="rings"):
    """Sweep closed (r, z) profile around vertical axis at (cx, cy); mats per edge."""
    n = len(prof)
    rmean = sum(p[0] for p in prof) / n
    nrep = max(1, int(round(TAU * rmean / uv_u)))
    s = [0.0]
    for i in range(n):
        a = prof[i]; b = prof[(i + 1) % n]
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    rings, uvg = [], []
    for j in range(nseg):
        ang = TAU * j / nseg
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([(cx + p[0] * ca, cy + p[0] * sa, p[1]) for p in prof])
        uvg.append([(j / float(nseg) * nrep, s[k] / uv_v) for k in range(n)])
    rings.append(rings[0]); uvg.append(uvg[0])
    add_loft(acc, rings, uvg, lambda j, k: mats[k], cap0=None, cap1=None,
             smooth=smooth, u_wrap=0.0, tag=tag)


def add_beacon(acc, x, y, zbase, r, mat=M_RED, nside=8, squat=0.55, tag="beacons"):
    """Octagonal bipyramid: bottom apex zbase, equator zbase+r, top apex zbase+2r."""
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
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


def add_apex_cap(acc, ring_pts, apex, mat, smooth=True, tag=None):
    """Closed pyramidion: triangle fan from a closed ring to an apex + bottom cap."""
    n = len(ring_pts)
    verts = list(ring_pts) + [apex]
    faces, mats, sm, uvs = [], [], [], []
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n)); mats.append(mat); sm.append(smooth)
        uvs.append([(i / float(n), 0.0), ((i + 1) / float(n), 0.0), ((i + 0.5) / float(n), 1.0)])
    cap = tuple(range(n - 1, -1, -1))
    faces.append(cap); mats.append(mat); sm.append(False)
    uvs.append(box_uv2(verts, cap))
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


# =================================================================== TIER TABLE
NT = 8
T_TOP = [130.0, 248.0, 358.0, 460.0, 554.0, 640.0, 716.0, 780.0]
EH = [6.5, 6.5, 6.5, 6.5, 6.0, 6.0, 5.5, 5.0]
OV = [7.0, 6.8, 6.6, 6.4, 6.2, 6.0, 5.6, 5.2]
A = [T_TOP[k] - EH[k] for k in range(NT)]           # wall top / eave start
B = [-55.0] + [T_TOP[k - 1] - 1.2 for k in range(1, NT)]  # wall start (sunk in eave)
LO = [0.0] + [T_TOP[k - 1] for k in range(1, NT)]   # visible wall start
SLOPE = 0.035
SB = 8.5
ROT = [3.0 * k for k in range(NT)]
HW_B = [0.0] * NT
HW_A = [0.0] * NT
CC = [0.0] * NT
HW_B[0] = 120.0 + 55.0 * 0.068
HW_A[0] = 120.0 - SLOPE * A[0]
CC[0] = 36.0
for _k in range(1, NT):
    HW_B[_k] = HW_A[_k - 1] - SB
    HW_A[_k] = HW_B[_k] - SLOPE * (A[_k] - B[_k])
    CC[_k] = max(8.0, 0.30 * HW_B[_k])
H_VIS = [A[k] - LO[k] for k in range(NT)]
HE = [HW_A[k] + OV[k] - 1.3 for k in range(NT)]         # eave top flat half-width
CE = [CC[k] + 0.414 * OV[k] - 0.55 for k in range(NT)]  # eave top chamfer


def hw_of(k, z):
    if k == 0:
        if z <= 0.0:
            return 120.0 + 0.068 * (0.0 - z)
        return 120.0 - SLOPE * z
    return HW_B[k] - SLOPE * (z - B[k])


def rad(deg):
    return math.radians(deg)


# band recipes (fractions of visible wall height, bottom -> top)
PAT_A = [(0.050, M_STEEL), (0.030, M_DARK), (0.170, M_WIN), (0.035, M_HULL),
         (0.185, M_WIN), (0.040, M_DARK), (0.190, M_WIN), (0.040, M_STEEL),
         (0.160, M_WIN), (0.100, M_HULL)]
PAT_B = [(0.055, M_STEEL), (0.030, M_DARK), (0.155, M_WIN), (0.040, M_HULL),
         (0.175, M_WIN), (0.045, M_DARK), (0.175, M_WIN), (0.045, M_STEEL),
         (0.170, M_WIN), (0.110, M_HULL)]


def pat_of(k):
    return PAT_A if (k % 2 == 0) else PAT_B


def band_bounds(k):
    """[(frac0, frac1, mat)] for tier k."""
    out = []
    s = 0.0
    for f, m in pat_of(k):
        out.append((s, s + f, m))
        s += f
    return out


def band_mid_z(k, mat, which=0):
    """z of the centre of the `which`-th band with material mat."""
    lo = LO[k]; H = H_VIS[k]
    cnt = 0
    for (f0, f1, m) in band_bounds(k):
        if m == mat:
            if cnt == which:
                return lo + 0.5 * (f0 + f1) * H
            cnt += 1
    raise KeyError((k, mat, which))


def band_start_z(k, idx):
    lo = LO[k]; H = H_VIS[k]
    return lo + band_bounds(k)[idx][0] * H


# ----------------------------------------------------------------- core tier loft
def build_tier_core(acc, k):
    lo = LO[k]; hi = A[k]; H = H_VIS[k]
    seq = []
    if k == 0:
        seq.append((B[0], hw_of(0, B[0]), CC[0], None))
        seq.append((0.0, 120.0, CC[0], M_DARK))
    else:
        seq.append((B[k], HW_B[k], CC[k], None))
        seq.append((lo, hw_of(k, lo), CC[k], M_STEEL))
    z = lo
    bounds = band_bounds(k)
    for i, (f0, f1, m) in enumerate(bounds):
        z = hi if i == len(bounds) - 1 else lo + f1 * H
        seq.append((z, hw_of(k, z), CC[k], m))
    # eave: underside slope -> fascia -> top chamfer
    seq.append((A[k] + 0.75, HW_A[k] + 0.55 * OV[k], CC[k] + 0.414 * 0.55 * OV[k], M_DARK))
    seq.append((A[k] + 1.50, HW_A[k] + OV[k], CC[k] + 0.414 * OV[k], M_STEEL))
    seq.append((T_TOP[k] - 1.25, HW_A[k] + OV[k], CC[k] + 0.414 * OV[k], M_HULL))
    seq.append((T_TOP[k], HE[k], CE[k], M_TRIM))
    add_oct_loft(acc, seq, top_mat=M_DARK, bot_mat=M_DARK, rot=ROT[k], tag="core")


# ----------------------------------------------------------------- belts
def build_tier_belts(acc, k):
    lo = LO[k]; H = H_VIS[k]; hi = A[k]
    rot = ROT[k]
    # 1) trim sill under first window band top (hull/window boundary)
    b = band_bounds(k)
    z_sill1 = lo + b[3][0] * H            # hull band start (index 3)
    add_oct_belt(acc, z_sill1, 1.8, hw_of(k, z_sill1), CC[k], 0.80, M_TRIM, rot)
    # 2) cyan belt in the middle dark band (index 5)
    zd0 = lo + b[5][0] * H; zd1 = lo + b[5][1] * H
    zc = 0.5 * (zd0 + zd1)
    h_mid = max(2.0, min(3.3, 0.62 * (zd1 - zd0)))
    add_oct_belt(acc, zc, h_mid, hw_of(k, zc), CC[k], 0.50, M_CYAN, rot)
    # 3) trim sill under the last window band (index 8)
    z_sill2 = lo + b[8][0] * H
    add_oct_belt(acc, z_sill2, 1.8, hw_of(k, z_sill2), CC[k], 0.80, M_TRIM, rot)
    # 4) amber belt just below the eave
    z_amb = hi - 2.35
    add_oct_belt(acc, z_amb, 2.0, hw_of(k, z_amb), CC[k], 0.55, M_AMB, rot)


# ----------------------------------------------------------------- corner pillars
def corner_frame(ci):
    ang = math.radians(45.0 + 90.0 * ci)
    n = (math.cos(ang), math.sin(ang))
    t = (-n[1], n[0])
    return n, t


def chamfer_plane_d(k, z):
    return (2.0 * hw_of(k, z) - CC[k]) / math.sqrt(2.0)


def build_corner_pillar(acc, k, ci):
    n, t = corner_frame(ci)
    rot = rad(ROT[k])
    lo = LO[k]; H = H_VIS[k]; top = T_TOP[k] + 4.0
    z0 = (T_TOP[k - 1] - 3.0) if k > 0 else -2.0
    w = max(9.5, min(25.0, 0.56 * CC[k] * math.sqrt(2.0)))
    nw = max(1.8, min(2.6, 0.11 * w))
    out = 8.0
    emb = 4.0
    zs = [z0, lo + 0.10 * H, lo + 0.44 * H, lo + 0.76 * H, T_TOP[k] + 0.8, top]
    sm = [M_STEEL, M_WIN, M_HULL, M_WIN, M_STEEL]
    dtop = chamfer_plane_d(k, A[k])

    def plane_fn(z):
        return chamfer_plane_d(k, min(z, A[k]))

    def xi_fn(z):
        return 0.0

    def sec_fn(z):
        return sec_neon_hex(w, nw, out, emb)

    def mat_fn(j, kf):
        if kf == 2:
            return M_CYAN
        return sm[j]

    add_face_profile(acc, n, t, rot, zs, plane_fn, xi_fn, sec_fn, mat_fn,
                     smooth=True, cap0=(M_STEEL, False), cap1=(M_TRIM, False),
                     tag="pillars")
    # tip beacon on top tier corner pillars
    if k == NT - 1:
        bx, by = rot2(n[0] * (dtop + out * 0.35), n[1] * (dtop + out * 0.35), rot)
        add_beacon(acc, bx, by, top - 0.7, 1.9, M_RED)


# ----------------------------------------------------------------- face ribs
def build_rib(acc, k, f, side):
    n, t = FACES[f]
    rot = rad(ROT[k])
    lo = LO[k]; H = H_VIS[k]
    z0 = -2.0 if k == 0 else (T_TOP[k - 1] - 2.2)
    z1 = A[k] + 0.8
    Ltop = HW_A[k] - CC[k]
    w = max(3.6, min(6.6, 0.075 * Ltop))
    nw = max(1.4, min(2.2, 0.42 * w))
    out = 2.6
    emb = 1.0
    xi_frac = 0.50 * side
    neon = M_CYAN if f in (0, 2) else M_AMB
    zs = [z0, lo + 0.52 * H, z1]
    sm = [M_STEEL, M_HULL]

    def plane_fn(z):
        return hw_of(k, min(max(z, B[k]), A[k]))

    def xi_fn(z):
        d = plane_fn(z)
        return xi_frac * (d - CC[k])

    def sec_fn(z):
        return sec_neon_hex(w, nw, out, emb)

    def mat_fn(j, kf):
        if kf == 2:
            return neon
        return sm[j]

    add_face_profile(acc, n, t, rot, zs, plane_fn, xi_fn, sec_fn, mat_fn,
                     smooth=True, cap0=(M_STEEL, False), cap1=(M_TRIM, False), tag="ribs")


# ----------------------------------------------------------------- leaning buttresses
def build_buttress(acc, k, f, side):
    n, t = FACES[f]
    rot = rad(ROT[k])
    lo = LO[k]; H = H_VIS[k]
    z0 = -2.0 if k == 0 else (T_TOP[k - 1] - 2.6)
    z1 = A[k] + 1.6
    zs = [z0, lo + 0.5 * H, z1]
    sm = [M_STEEL, M_HULL]

    def plane_fn(z):
        return hw_of(k, min(max(z, B[k]), A[k]))

    def tt(z):
        return min(1.0, max(0.0, (z - lo) / H))

    def xi_fn(z):
        d = plane_fn(z)
        return side * (0.80 - 0.24 * tt(z)) * (d - CC[k])

    def wfn(z):
        return 7.0 - 2.6 * tt(z)

    def nwfn(z):
        return 1.15 - 0.25 * tt(z)

    def ofn(z):
        return 3.6 - 1.7 * tt(z)

    neon = M_AMB if f in (0, 2) else M_CYAN

    def sec_fn(z):
        return sec_neon_hex(wfn(z), nwfn(z), ofn(z), 2.4)

    def mat_fn(j, kf):
        if kf == 2:
            return neon
        return sm[j]

    add_face_profile(acc, n, t, rot, zs, plane_fn, xi_fn, sec_fn, mat_fn,
                     smooth=True, cap0=(M_STEEL, False), cap1=(M_TRIM, False), tag="buttresses")


# ----------------------------------------------------------------- parapets
def build_parapet(acc, k):
    ho = HE[k] - 0.25
    co = CE[k] - 0.10
    hi = ho - 1.55
    ci = max(1.0, co - 0.64)
    po = oct_poly(ho, co)
    pi = oct_poly(hi, ci)
    z0 = T_TOP[k] - 0.9
    z1 = T_TOP[k] + 2.6
    neon = M_CYAN if (k % 2 == 0) else M_AMB
    add_poly_ring(acc, po, pi, z0, z1, M_STEEL, neon, M_DARK, M_DARK, rot=rad(ROT[k]))


# ----------------------------------------------------------------- small solids for terraces / pods
def chamfer_rect(w, d, c):
    hw, hd = w * 0.5, d * 0.5
    c = min(c, hw * 0.45, hd * 0.45)
    return [(-(hw - c), -hd), (hw - c, -hd), (hw, -(hd - c)), (hw, hd - c),
            (hw - c, hd), (-(hw - c), hd), (-hw, hd - c), (-hw, -(hd - c))]


def face_pt(face, rot_deg, r, xi):
    n, t = FACES[face]
    x = n[0] * r + t[0] * xi
    y = n[1] * r + t[1] * xi
    return rot2(x, y, rad(rot_deg))


def face_map(face, rot_deg, r, xi, a, b):
    """local (a along tangent, b along outward normal) -> world xy for a face frame."""
    n, t = FACES[face]
    x = n[0] * (r + b) + t[0] * (xi + a)
    y = n[1] * (r + b) + t[1] * (xi + a)
    return rot2(x, y, rad(rot_deg))


def _scale_poly(poly, s):
    return [(a * s, b * s) for (a, b) in poly]


DEEP = 4.3   # every terrace item tapers to a point this far below the terrace top


def add_block(acc, face, rot_deg, r, xi, T, h, w, d_rad, mat=M_HULL, top_mat=M_TRIM, tag="equip"):
    poly = chamfer_rect(w, d_rad, 1.5)
    rings = []; uvg = []
    for (z, sc, u0) in ((T - DEEP, 0.035, 0.0), (T, 1.0, 0.5), (T + h, 1.0, 0.5)):
        rings.append([face_map(face, rot_deg, r, xi, a, b) + (z,) for (a, b) in _scale_poly(poly, sc)])
        uvg.append([(u0 + k * 4.0 / 8.0, z / 16.0) for k in range(8)])
    add_loft(acc, rings, uvg, lambda j, k: (M_DARK if j == 0 else mat),
             cap0=(M_DARK, False), cap1=(top_mat, False), smooth=False, u_wrap=4.0, tag=tag)


def add_vent(acc, face, rot_deg, r, xi, T, h, rad0, rad1, split_frac, nside=12, tag="equip"):
    cx, cy = face_pt(face, rot_deg, r, xi)
    zs = [(T - DEEP, 0.12), (T, rad0), (T + h * split_frac, rad0 * 0.95), (T + h, rad1)]
    add_vloft(acc, cx, cy, zs, nside, [M_DARK, M_STEEL, M_AMB], cap0=(M_DARK, False),
              cap1=(M_DARK, False), smooth=True, tag=tag)


def add_mast(acc, face, rot_deg, r, xi, T, h, rad_m, tag="equip"):
    cx, cy = face_pt(face, rot_deg, r, xi)
    zs = [(T - DEEP, 0.12), (T, rad_m * 1.9), (T + 2.4, rad_m * 1.25),
          (T + h - 6.0, rad_m), (T + h, rad_m * 0.72)]
    add_vloft(acc, cx, cy, zs, 8, [M_DARK, M_STEEL, M_STEEL, M_HULL], cap0=(M_DARK, False),
              cap1=(M_TRIM, False), smooth=True, tag=tag)
    lz = T + h - 7.0
    add_vloft(acc, cx, cy, [(lz - 0.95, rad_m * 2.1), (lz + 0.95, rad_m * 2.1)], 8, [M_AMB],
              cap0=(M_AMB, False), cap1=(M_AMB, False), smooth=True, tag=tag)
    add_beacon(acc, cx, cy, T + h - 0.8, 1.35, M_RED)


def add_helipad(acc, face, rot_deg, r, xi, T, R, tag="equip"):
    cx, cy = face_pt(face, rot_deg, r, xi)
    add_vloft(acc, cx, cy, [(T - DEEP, 0.12), (T, R), (T + 0.10, R), (T + 0.45, R - 0.55)], 12,
              [M_DARK, M_DARK, M_AMB], cap0=(M_DARK, False), cap1=(M_DARK, False), smooth=True, tag=tag)
    # H mark: three raised bars (tiny skirt at T-1.7, full at T+1.2)
    s = R / 5.3
    bars = [(-2.9 * s, -1.85 * s, -3.2 * s, 3.2 * s),
            (1.85 * s, 2.9 * s, -3.2 * s, 3.2 * s),
            (-1.85 * s, 1.85 * s, -0.62 * s, 0.62 * s)]
    for (a0, a1, b0, b1) in bars:
        poly = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        ac = 0.5 * (a0 + a1); bc = 0.5 * (b0 + b1)
        rings = []; uvg = []
        for (z, sc) in ((T - 1.7, 0.03), (T + 1.2, 1.0)):
            rings.append([face_map(face, rot_deg, r, xi, ac + (a - ac) * sc, bc + (b - bc) * sc) + (z,)
                          for (a, b) in poly])
            uvg.append([(k * 0.25, z / 16.0) for k in range(4)])
        add_loft(acc, rings, uvg, lambda j, k: M_TRIM, cap0=(M_TRIM, False),
                 cap1=(M_TRIM, False), smooth=False, u_wrap=1.0, tag=tag)


def add_dish(acc, face, rot_deg, r, xi, T, R, tag="equip"):
    cx, cy = face_pt(face, rot_deg, r, xi)
    add_vloft(acc, cx, cy, [(T - DEEP, 0.12), (T, R * 0.32), (T + 1.4, R * 0.32), (T + 3.4, R)], 12,
              [M_DARK, M_STEEL, M_TRIM], cap0=(M_DARK, False), cap1=(M_DARK, False),
              smooth=True, tag=tag)
    add_rod(acc, (cx, cy, T + 2.4), (cx, cy, T + 5.6), 0.28, M_STEEL, nside=6, smooth=True, tag=tag)
    add_beacon(acc, cx, cy, T + 5.0, 0.45, M_RED)


def cap_uv_rect(row, col):
    """UV sub-rect (u0, v0, du, dv) inside one lit atlas pane (Blender v-up)."""
    CELL = 128.0
    x0 = col * CELL + 22.0; x1 = col * CELL + 106.0
    y0 = row * CELL + 40.0; y1 = row * CELL + 98.0
    return (x0 / 1024.0, 1.0 - y1 / 1024.0, (x1 - x0) / 1024.0, (y1 - y0) / 1024.0)


POD_UV = [cap_uv_rect(4, 3), cap_uv_rect(1, 1), cap_uv_rect(0, 6), cap_uv_rect(4, 4)]


def add_hex_pod(acc, face, rot_deg, d_plane, xi, zc, Rp, r0, r1, mat_sleeve,
                mat_rim, mat_cap, cap_uv, tag="pods"):
    n, t = FACES[face]; rr = rad(rot_deg)
    hx = [(Rp * math.cos(TAU * i / 6.0), Rp * math.sin(TAU * i / 6.0)) for i in range(6)]
    rhos = [r0, r1 - 1.7, r1]
    rings = []
    for rho in rhos:
        ring = []
        for (a, b) in hx:
            x = n[0] * rho + t[0] * (xi + a)
            y = n[1] * rho + t[1] * (xi + a)
            rx, ry = rot2(x, y, rr)
            ring.append((rx, ry, zc + b))
        rings.append(ring)
    verts = [p for ring in rings for p in ring]
    faces, mats, sm, uvs = [], [], [], []
    for j in range(2):
        m = mat_sleeve if j == 0 else mat_rim
        for k in range(6):
            k2 = (k + 1) % 6
            faces.append((j * 6 + k, j * 6 + k2, (j + 1) * 6 + k2, (j + 1) * 6 + k))
            mats.append(m); sm.append(True)
            v0 = rhos[j] / 12.0; v1 = rhos[j + 1] / 12.0
            uvs.append([(k / 6.0, v0), ((k + 1) / 6.0, v0), ((k + 1) / 6.0, v1), (k / 6.0, v1)])
    faces.append(tuple(range(5, -1, -1))); mats.append(mat_sleeve); sm.append(True)
    uvs.append(box_uv2(verts, faces[-1]))
    cap_f = tuple(12 + k for k in range(6))
    faces.append(cap_f); mats.append(mat_cap); sm.append(False)
    u0, v0, du, dv = cap_uv
    uvs.append([(u0 + (hx[k][0] / (2 * Rp) + 0.5) * du, v0 + (hx[k][1] / (2 * Rp) + 0.5) * dv)
                for k in range(6)])
    acc.add(verts, faces, mats, sm, uvs, tag=tag)


# ----------------------------------------------------------------- terrace equipment tables
EQUIP = {
    0: [("blk", 0, -58, 17, 7.2, 6.0, M_HULL, M_TRIM), ("blk", 0, 58, 17, 7.2, 6.0, M_HULL, M_TRIM),
        ("blk", 1, -30, 14, 7.0, 5.2, M_STEEL, M_TRIM), ("blk", 1, 28, 11, 6.6, 7.0, M_HULL, M_TRIM),
        ("blk", 3, -28, 11, 6.6, 7.0, M_HULL, M_TRIM), ("blk", 3, 30, 14, 7.0, 5.2, M_STEEL, M_TRIM),
        ("blk", 2, -46, 15, 7.2, 6.0, M_HULL, M_TRIM), ("blk", 2, 46, 15, 7.2, 6.0, M_HULL, M_TRIM),
        ("vent", 2, 0, 1.9, 15.0, 0.5), ("vent", 1, 54, 1.5, 12.0, 0.5), ("vent", 3, -54, 1.5, 12.0, 0.5),
        ("mast", 1, -52, 1.25, 36.0), ("mast", 3, 52, 1.25, 40.0), ("mast", 2, 24, 1.35, 32.0)],
    1: [("heli", 0, 0, 0), ("heli", 2, 0, 0),
        ("blk", 1, -32, 13, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 1, 32, 13, 7.0, 6.0, M_HULL, M_TRIM),
        ("blk", 3, -32, 13, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 3, 32, 13, 7.0, 6.0, M_HULL, M_TRIM),
        ("vent", 1, 0, 1.7, 13.0, 0.5), ("vent", 3, 0, 1.7, 13.0, 0.5),
        ("mast", 0, -64, 1.1, 30.0), ("mast", 0, 64, 1.1, 30.0), ("mast", 2, 30, 1.25, 36.0),
        ("dish", 1, 56, 2.6)],
    2: [("blk", 0, -52, 14, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 0, 52, 14, 7.0, 6.0, M_HULL, M_TRIM),
        ("blk", 2, -52, 14, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 2, 52, 14, 7.0, 6.0, M_HULL, M_TRIM),
        ("blk", 1, -25, 12, 6.8, 5.5, M_STEEL, M_TRIM), ("blk", 1, 25, 12, 6.8, 5.5, M_STEEL, M_TRIM),
        ("blk", 3, -25, 12, 6.8, 5.5, M_STEEL, M_TRIM), ("blk", 3, 25, 12, 6.8, 5.5, M_STEEL, M_TRIM),
        ("vent", 0, 0, 1.6, 12.0, 0.5), ("vent", 2, 0, 1.6, 12.0, 0.5),
        ("mast", 1, 0, 1.2, 32.0), ("mast", 3, 0, 1.2, 28.0)],
    3: [("heli", 1, 0, 0), ("heli", 3, 0, 0),
        ("blk", 0, -42, 13, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 0, 42, 13, 7.0, 6.0, M_HULL, M_TRIM),
        ("blk", 2, -42, 13, 7.0, 6.0, M_HULL, M_TRIM), ("blk", 2, 42, 13, 7.0, 6.0, M_HULL, M_TRIM),
        ("blk", 1, -36, 11, 6.6, 5.5, M_STEEL, M_TRIM), ("blk", 1, 36, 11, 6.6, 5.5, M_STEEL, M_TRIM),
        ("blk", 3, -36, 11, 6.6, 5.5, M_STEEL, M_TRIM), ("blk", 3, 36, 11, 6.6, 5.5, M_STEEL, M_TRIM),
        ("vent", 0, 0, 1.5, 11.0, 0.5), ("mast", 2, 0, 1.2, 32.0),
        ("dish", 0, 20, 2.4), ("dish", 2, -20, 2.4)],
    4: [("blk", 0, -36, 12, 6.8, 6.0, M_HULL, M_TRIM), ("blk", 0, 36, 12, 6.8, 6.0, M_HULL, M_TRIM),
        ("blk", 2, -36, 12, 6.8, 6.0, M_HULL, M_TRIM), ("blk", 2, 36, 12, 6.8, 6.0, M_HULL, M_TRIM),
        ("blk", 1, -20, 12, 6.6, 5.5, M_STEEL, M_TRIM), ("blk", 1, 20, 12, 6.6, 5.5, M_STEEL, M_TRIM),
        ("blk", 3, -20, 12, 6.6, 5.5, M_STEEL, M_TRIM), ("blk", 3, 20, 12, 6.6, 5.5, M_STEEL, M_TRIM),
        ("vent", 0, 0, 1.5, 11.0, 0.5), ("vent", 2, 0, 1.5, 11.0, 0.5),
        ("mast", 1, 0, 1.15, 30.0), ("mast", 3, 0, 1.15, 26.0)],
    5: [("heli", 0, 0, 0), ("heli", 2, 0, 0),
        ("blk", 0, -28, 11, 6.6, 5.5, M_HULL, M_TRIM), ("blk", 0, 28, 11, 6.6, 5.5, M_HULL, M_TRIM),
        ("blk", 2, -28, 11, 6.6, 5.5, M_HULL, M_TRIM), ("blk", 2, 28, 11, 6.6, 5.5, M_HULL, M_TRIM),
        ("blk", 1, -16, 11, 6.4, 5.5, M_STEEL, M_TRIM), ("blk", 1, 16, 11, 6.4, 5.5, M_STEEL, M_TRIM),
        ("blk", 3, -16, 11, 6.4, 5.5, M_STEEL, M_TRIM), ("blk", 3, 16, 11, 6.4, 5.5, M_STEEL, M_TRIM),
        ("vent", 1, 0, 1.4, 10.0, 0.5), ("mast", 3, 0, 1.1, 28.0),
        ("dish", 3, -26, 2.2)],
    6: [("blk", 0, -21, 11, 6.4, 5.5, M_HULL, M_TRIM), ("blk", 0, 21, 11, 6.4, 5.5, M_HULL, M_TRIM),
        ("blk", 2, -21, 11, 6.4, 5.5, M_HULL, M_TRIM), ("blk", 2, 21, 11, 6.4, 5.5, M_HULL, M_TRIM),
        ("blk", 1, -12, 10, 6.2, 5.0, M_STEEL, M_TRIM), ("blk", 1, 12, 10, 6.2, 5.0, M_STEEL, M_TRIM),
        ("blk", 3, -12, 10, 6.2, 5.0, M_STEEL, M_TRIM), ("blk", 3, 12, 10, 6.2, 5.0, M_STEEL, M_TRIM),
        ("vent", 0, 0, 1.3, 9.0, 0.5), ("vent", 2, 0, 1.3, 9.0, 0.5),
        ("mast", 1, 0, 1.05, 26.0), ("mast", 3, 0, 1.05, 24.0)],
    7: [("blk", 0, -15, 9, 6.0, 5.0, M_HULL, M_TRIM), ("blk", 0, 15, 9, 6.0, 5.0, M_HULL, M_TRIM),
        ("blk", 2, -15, 9, 6.0, 5.0, M_HULL, M_TRIM), ("blk", 2, 15, 9, 6.0, 5.0, M_HULL, M_TRIM),
        ("vent", 0, 0, 1.3, 10.0, 0.5), ("mast", 2, 0, 1.1, 30.0),
        ("heli", 1, 0, 0), ("heli", 3, 0, 0)],
}


def terrace_dims(k):
    inner = HW_B[k + 1] if k < NT - 1 else 25.2
    return inner, HE[k], CE[k]


def build_terrace(acc, k):
    T = T_TOP[k]
    rot = ROT[k]
    inner, he, ce = terrace_dims(k)
    r_mid = 0.5 * (inner + he)
    Lface = he - ce
    gap = 0.5 * (he - inner)
    for it in EQUIP[k]:
        kind = it[0]
        if kind == "blk":
            _, face, xi, w, d, h, mat, topm = it
            assert abs(xi) + w * 0.5 <= Lface - 1.2, (k, it, Lface)
            assert r_mid + d * 0.5 <= he - 2.2 and r_mid - d * 0.5 >= inner + 1.2, (k, it)
            add_block(acc, face, rot, r_mid, xi, T, h, w, d, mat, topm)
        elif kind == "vent":
            _, face, xi, rad0, h, spf = it
            assert abs(xi) + rad0 * 2 <= Lface - 1.0, (k, it, Lface)
            add_vent(acc, face, rot, r_mid, xi, T, h, rad0, rad0 * 0.78, spf)
        elif kind == "mast":
            _, face, xi, radm, h = it
            assert abs(xi) + radm * 2.2 <= Lface - 0.8, (k, it, Lface)
            add_mast(acc, face, rot, r_mid, xi, T, h, radm)
        elif kind == "heli":
            _, face, xi, _ = it
            R = gap - 2.1
            rh = inner + 1.35 + R
            assert R >= 3.6
            add_helipad(acc, face, rot, rh, xi, T, R)
        elif kind == "dish":
            _, face, xi, Rd = it
            assert abs(xi) + Rd <= Lface - 1.2, (k, it, Lface)
            assert Rd <= gap - 2.2, (k, it, gap)
            add_dish(acc, face, rot, r_mid, xi, T, Rd)


# ----------------------------------------------------------------- pods
def _pod_at(acc, k, f, which):
    zp = band_mid_z(k, M_WIN, which)
    d = hw_of(k, zp)
    Rp = max(2.7, min(5.4, 0.048 * d))
    L = 2.0 * Rp + 2.5
    add_hex_pod(acc, f, ROT[k], d, 0.0, zp, Rp, d - 2.8, d + L,
                M_STEEL, M_HULL, M_WIN, POD_UV[(k + f) % 4])


def build_pods(acc):
    for k in range(NT):
        faces = (0, 1, 2, 3) if k > 0 else (1, 2, 3)
        for f in faces:
            _pod_at(acc, k, f, 1 + ((k + f) % 2))
    # second row on alternating faces of tiers 1..6 (other window band)
    for k in range(1, 7):
        for f in ((0, 2) if k % 2 == 0 else (1, 3)):
            _pod_at(acc, k, f, 3 - (1 + ((k + f) % 2)))


# =================================================================== GATE (+Z front = Blender -Y)
def build_gate(acc):
    # ---- monumental stair: extruded stepped profile (y, z), x in [-22, 22]
    y0 = -143.0
    RUN, RISE, NSTEP = 2.6, 1.5, 8
    prof = [(y0, -4.0)]
    for i in range(1, NSTEP + 1):
        ya = y0 + RUN * (i - 1)
        prof.append((ya, RISE * i))
        prof.append((ya + RUN, RISE * i))
    prof.append((-115.0, RISE * NSTEP))
    prof.append((-115.0, -4.0))
    npf = len(prof)

    def stair_mat(j, k):
        if k == npf - 1:
            return M_DARK
        if k == npf - 2:
            return M_DARK
        if k == npf - 3:
            return M_STEEL
        return M_DARK if (k % 2 == 0) else M_HULL

    add_prism_x(acc, prof, -22.0, 22.0, stair_mat, M_TRIM, smooth=False, tag="gate")
    # ---- cheek walls + amber light strips
    for sx in (-1.0, 1.0):
        x = sx * 22.8
        add_beam(acc, (x, -142.8, 1.6), (x, -121.6, 13.6), 3.4, 3.4, M_STEEL, tag="gate")
        add_beam(acc, (sx * 23.15, -142.8, 3.95), (sx * 23.15, -121.6, 15.95), 0.9, 1.4, M_AMB, tag="gate")
    # ---- lamp posts along the stair
    for sx in (-1.0, 1.0):
        for (yy, hh) in ((-137.0, 9.6), (-128.5, 11.4)):
            cx = sx * 24.6
            add_vloft(acc, cx, yy, [(-0.6, 1.25), (1.4, 1.0), (hh - 2.2, 0.8)], 8,
                      [M_STEEL, M_STEEL], cap0=(M_STEEL, False), cap1=(M_STEEL, False),
                      smooth=True, tag="gate")
            add_vloft(acc, cx, yy, [(hh - 2.4, 1.5), (hh, 1.5), (hh + 0.7, 0.9)], 8, [M_AMB, M_AMB],
                      cap0=(M_AMB, False), cap1=(M_TRIM, False), smooth=True, tag="gate")

    # ---- twin gate pylons (neon-front buttress pylons)
    n, t = FACES[0]
    zs = [-2.0, 10.0, 32.0, 40.0, 54.0, 66.0]
    sm = [M_STEEL, M_WIN, M_DARK, M_WIN, M_TRIM]

    def plane_fn(z):
        return hw_of(0, z)

    for sx in (-1.0, 1.0):
        xi = sx * 25.5

        def xi_fn(z, _xi=xi):
            return _xi

        def sec_fn(z):
            return sec_neon_hex(12.0, 2.6, 7.0, 4.0)

        def mat_fn(j, kf):
            if kf == 2:
                return M_AMB
            return sm[j]

        add_face_profile(acc, n, t, 0.0, zs, plane_fn, xi_fn, sec_fn, mat_fn,
                         smooth=True, cap0=(M_STEEL, False), cap1=(M_TRIM, False), tag="gate")
        # red beacon on pylon top
        yb = -(hw_of(0, 66.0) + 1.5)
        add_beacon(acc, xi, yb, 65.3, 1.6, M_RED)

    # ---- lintel stack (L1 neon bar, L2 main, L3 lit window panel, L4 cap)
    add_bbox(acc, -30.5, 30.5, -127.0, -113.0, 49.6, 52.4, M_AMB, tag="gate")
    add_bbox(acc, -32.4, 32.4, -126.0, -114.2, 50.4, 60.6, M_STEEL, top_mat=M_STEEL, tag="gate")
    add_bbox(acc, -28.0, 28.0, -127.8, -125.0, 53.4, 59.4, M_WIN, tag="gate")
    add_bbox(acc, -33.6, 33.6, -127.0, -115.4, 58.5, 64.0, M_TRIM, top_mat=M_TRIM, tag="gate")

    # ---- door core (window atlas panels following wall batter)
    dz0, dz1, dhw = 12.5, 48.5, 18.7
    rings, uvg = [], []
    u1 = (2.0 * dhw) / 32.0
    for z in (dz0, dz1):
        yw = -(120.0 - SLOPE * z)
        yf = yw - 1.2
        yb = yw + 2.0
        rings.append([(-dhw, yf, z), (dhw, yf, z), (dhw, yb, z), (-dhw, yb, z)])
        uvg.append([(0.0, z / 24.0), (u1, z / 24.0), (u1 + 0.25, z / 24.0), (u1 + 0.55, z / 24.0)])
    add_loft(acc, rings, uvg, lambda j, k: M_WIN, cap0=(M_WIN, False), cap1=(M_WIN, False),
             smooth=False, u_wrap=0.0, tag="gate")
    # ---- center mullion
    def sec_mul(z):
        return [(-0.9, -3.2), (0.9, -3.2), (0.9, 2.4), (-0.9, 2.4)]

    add_face_profile(acc, n, t, 0.0, [10.8, 48.0], plane_fn, lambda z: 0.0, sec_mul,
                     lambda j, k: M_DARK, smooth=False, cap0=(M_DARK, False),
                     cap1=(M_DARK, False), tag="gate")


# =================================================================== CROWN + OBELISK
def add_oct_loft_at(acc, cx, cy, seq, rot, top_mat, bot_mat, tag="crown"):
    rings, uvg = [], []
    poly0 = oct_poly(seq[0][1], seq[0][2], rot, cx, cy)
    sp = poly_perim(poly0)
    for (z, hw, c, m) in seq:
        rings.append([(x, y, z) for (x, y) in oct_poly(hw, c, rot, cx, cy)])
        uvg.append([(sp[k] / 32.0, z / 24.0) for k in range(8)])
    mats = [s[3] for s in seq[1:]]
    add_loft(acc, rings, uvg, lambda j, k: mats[j], cap0=(bot_mat, False),
             cap1=(top_mat, False), smooth=False, u_wrap=sp[8] / 32.0, tag=tag)


def build_crown(acc):
    rot = ROT[7]
    T = T_TOP[7]

    # ---- pedestal 1 (hw 25.0 -> 23.6 over 779 .. 791)
    zs = [779.0, 782.2, 784.4, 788.0, 789.6, 791.0]
    ms = [M_STEEL, M_DARK, M_WIN, M_HULL, M_TRIM]
    seq = []
    for i, z in enumerate(zs):
        tt = (z - zs[0]) / (zs[-1] - zs[0])
        seq.append((z, 25.0 - 1.4 * tt, 8.4 - 0.4 * tt, None if i == 0 else ms[i - 1]))
    add_oct_loft_at(acc, 0.0, 0.0, seq, rot, M_DARK, M_DARK)

    # ---- pedestal 2 (hw 17.6 -> 16.4 over 790 .. 800.5)
    zs = [790.0, 793.2, 797.6, 799.2, 800.5]
    ms = [M_STEEL, M_WIN, M_GLASS, M_TRIM]
    seq = []
    for i, z in enumerate(zs):
        tt = (z - zs[0]) / (zs[-1] - zs[0])
        seq.append((z, 17.6 - 1.2 * tt, 5.9 - 0.4 * tt, None if i == 0 else ms[i - 1]))
    add_oct_loft_at(acc, 0.0, 0.0, seq, rot, M_DARK, M_DARK)

    # ---- obelisk shaft (hw 10.8 @799.5 -> 7.0 @831)
    OB_Z0, OB_Z1, OB_H0, OB_H1, OB_C = 799.5, 831.0, 10.8, 7.0, 2.4
    OBS = (OB_H1 - OB_H0) / (OB_Z1 - OB_Z0)

    def hw_ob(z):
        return OB_H0 + OBS * (z - OB_Z0)

    zs = [799.5, 803.2, 809.4, 812.4, 825.8, 829.2, 831.0]
    ms = [M_STEEL, M_WIN, M_DARK, M_WIN, M_GLASS, M_TRIM]
    seq = [(z, hw_ob(z), OB_C, None if i == 0 else ms[i - 1]) for i, z in enumerate(zs)]
    add_oct_loft_at(acc, 0.0, 0.0, seq, rot, M_TRIM, M_DARK)

    # ---- 4 magenta neon channels on obelisk faces
    for f in range(4):
        n, t = FACES[f]
        add_face_profile(acc, n, t, rad(rot), [800.8, 829.0], hw_ob, lambda z: 0.0,
                         lambda z: sec_neon_hex(1.6, 0.75, 0.75, 0.6),
                         lambda j, k: (M_MAG if k == 2 else M_STEEL), smooth=True,
                         cap0=(M_STEEL, False), cap1=(M_STEEL, False), tag="crown")

    # ---- pyramidion (amber) + red tip beacon at exactly z = 840.0
    zr = 830.0
    hwr = hw_ob(zr)
    ring = [(x, y, zr) for (x, y) in oct_poly(hwr, OB_C, rot)]
    add_apex_cap(acc, ring, (0.0, 0.0, 837.3), M_AMB, smooth=False, tag="crown")
    add_beacon(acc, 0.0, 0.0, 836.6, 1.7, M_RED)

    # ---- corona rings around the obelisk
    add_ring_band2(acc, 0.0, 0.0, [(26.3, 806.2), (28.7, 806.2), (28.7, 808.8), (26.3, 808.8)],
                   48, [M_AMB, M_STEEL, M_AMB, M_DARK], smooth=True, tag="crown")
    add_ring_band2(acc, 0.0, 0.0, [(18.2, 809.7), (19.9, 809.7), (19.9, 811.7), (18.2, 811.7)],
                   24, [M_MAG, M_STEEL, M_MAG, M_DARK], smooth=True, tag="crown")
    for i in range(8):
        ang = math.radians(11.25 + 45.0 * i)
        ca, sa = math.cos(ang), math.sin(ang)
        add_beam(acc, (8.2 * ca, 8.2 * sa, 807.5), (26.7 * ca, 26.7 * sa, 807.5), 1.3, 1.6,
                 M_STEEL, tag="crown")
        ang2 = math.radians(33.75 + 45.0 * i)
        ca2, sa2 = math.cos(ang2), math.sin(ang2)
        add_beam(acc, (26.6 * ca2, 26.6 * sa2, 808.3), (19.6 * ca2, 19.6 * sa2, 810.6), 0.9, 0.9,
                 M_STEEL, tag="crown")
    for i in range(4):
        ang = math.radians(45.0 * i)
        add_beacon(acc, 27.5 * math.cos(ang), 27.5 * math.sin(ang), 808.2, 1.05, M_RED)
    # glass observation ring on the obelisk + 4 spokes
    add_ring_band2(acc, 0.0, 0.0, [(11.2, 815.3), (13.6, 815.3), (13.6, 817.7), (11.2, 817.7)],
                   32, [M_TRIM, M_GLASS, M_TRIM, M_STEEL], smooth=True, tag="crown")
    for i in range(4):
        ang = math.radians(ROT[7] + 90.0 * i)
        ca, sa = math.cos(ang), math.sin(ang)
        add_beam(acc, (7.6 * ca, 7.6 * sa, 816.5), (11.7 * ca, 11.7 * sa, 816.5), 1.0, 1.3,
                 M_STEEL, tag="crown")

    # ---- 4 corner spires on the top platform
    rr = rad(rot)
    for ci in range(4):
        ang = math.radians(45.0 + 90.0 * ci)
        cx, cy = rot2(33.5 * math.cos(ang), 33.5 * math.sin(ang), rr)
        zs = [778.0, 786.0, 792.8, 795.6, 804.8, 808.0, 811.0]
        ms = [M_STEEL, M_WIN, M_DARK, M_WIN, M_STEEL, M_TRIM]
        seq = []
        for i, z in enumerate(zs):
            tt = (z - zs[0]) / (zs[-1] - zs[0])
            seq.append((z, 3.5 - 1.5 * tt, 1.0 - 0.25 * tt, None if i == 0 else ms[i - 1]))
        add_oct_loft_at(acc, cx, cy, seq, rot, M_TRIM, M_DARK)
        add_beacon(acc, cx, cy, 810.4, 1.35, M_RED)




def build_portal(acc, k, f0, f1, half_w):
    """Secondary ceremonial portal on the +Z front face of tier k (between ribs/pods)."""
    n, t = FACES[0]
    rot = rad(ROT[k])
    lo = LO[k]; H = H_VIS[k]
    z0 = lo + f0 * H
    z1 = lo + f1 * H

    def plane_fn(z):
        return hw_of(k, z)

    for sx in (-1.0, 1.0):
        xi = sx * (half_w + 0.9)

        def xi_fn(z, _xi=xi):
            return _xi

        def sec_fn(z):
            return sec_neon_hex(2.6, 1.1, 1.8, 0.8)

        def mat_fn(j, kf):
            if kf == 2:
                return M_AMB
            return M_STEEL if j == 0 else M_HULL

        add_face_profile(acc, n, t, rot, [z0 - 0.5, 0.5 * (z0 + z1), z1 + 0.7], plane_fn, xi_fn,
                         sec_fn, mat_fn, smooth=True, cap0=(M_STEEL, False),
                         cap1=(M_TRIM, False), tag="gate")
    # amber lintel beam across the top
    zl = z1 - 1.0
    dl = hw_of(k, zl)
    p0 = rot2(n[0] * (dl + 1.4) + t[0] * (-(half_w + 1.6)), n[1] * (dl + 1.4) + t[1] * (-(half_w + 1.6)), rot) + (zl,)
    p1 = rot2(n[0] * (dl + 1.4) + t[0] * (half_w + 1.6), n[1] * (dl + 1.4) + t[1] * (half_w + 1.6), rot) + (zl,)
    add_beam(acc, p0, p1, 1.5, 1.5, M_AMB, tag="gate")
    # lit panel (window atlas)
    rings, uvg = [], []
    for z in (z0, z1 - 2.6):
        d = hw_of(k, z)
        pts = []
        for (a, b) in [(-half_w, 1.0), (half_w, 1.0), (half_w, -1.6), (-half_w, -1.6)]:
            x = n[0] * (d + b) + t[0] * a
            y = n[1] * (d + b) + t[1] * a
            rx, ry = rot2(x, y, rot)
            pts.append((rx, ry, z))
        rings.append(pts)
        uvg.append([(0.0, z / 24.0), ((2.0 * half_w) / 32.0, z / 24.0), (0.4, z / 24.0), (0.6, z / 24.0)])
    add_loft(acc, rings, uvg, lambda j, kk: M_WIN, cap0=(M_WIN, False), cap1=(M_WIN, False),
             smooth=False, u_wrap=0.0, tag="gate")


# =================================================================== scene / export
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


def make_object(acc, mats, name="pyramid_assembly"):
    me = bpy.data.meshes.new(name)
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
    nis, neg = recalc_and_verify(me, name)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    o.location = (0.0, 0.0, 0.0)
    print("OBJECT %-18s tris=%6d rawverts=%6d islands=%4d neg=%d" %
          (name, acc.tris(), len(acc.v), nis, neg))
    if neg:
        raise RuntimeError("negative islands in " + name)
    return o


def build_acc():
    acc = Acc("pyramid_assembly")
    for k in range(NT):
        build_tier_core(acc, k)
        build_tier_belts(acc, k)
        for ci in range(4):
            build_corner_pillar(acc, k, ci)
        for f in range(4):
            for side in (-1.0, 1.0):
                build_rib(acc, k, f, side)
                build_buttress(acc, k, f, side)
        build_parapet(acc, k)
        build_terrace(acc, k)
    build_pods(acc)
    build_gate(acc)
    build_portal(acc, 1, 0.275, 0.445, 11.0)
    build_portal(acc, 2, 0.53, 0.68, 10.0)
    build_crown(acc)
    return acc


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()
    acc = build_acc()
    print("TAG_TRIS:", " ".join("%s=%d" % (k, v) for k, v in sorted(acc.tags.items())))
    o = make_object(acc, mats)
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    path = GLB
    t_start = time.time() - 2.0
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True,
                                   export_yup=True, export_apply=True)
    size = os.path.getsize(path) if os.path.exists(path) else -1
    fresh = size > 0 and os.path.getmtime(path) >= t_start
    print("EXPORT", path, size, rc, "fresh", fresh)
    if not fresh or rc != {'FINISHED'}:
        raise SystemExit(1)
    print("BUILD_OK total_tris=%d rawverts=%d secs=%.1f" % (acc.tris(), len(acc.v), time.time() - t0))


if __name__ == "__main__":
    main()
