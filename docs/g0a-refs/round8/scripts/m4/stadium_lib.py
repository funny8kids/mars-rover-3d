# stadium_lib.py — deterministic mesh builder + palette materials for mega_stadium.glb (WP m4 R8).
# Pure-python geometry accumulation (explicit verts / faces / per-loop UV / material / smooth),
# converted to Blender meshes with from_pydata. Outward winding is authored analytically;
# every closed solid is checked for positive volume before export.
import math
import bpy
from mathutils import Vector

TAU = math.tau

# ────────────────────────────── shared palette (rule 7) ──────────────────────────────
PALETTE = {
    "mega_dark":    dict(base=(0.015, 0.016, 0.022), metal=0.35, rough=0.55),
    "mega_steel":   dict(base=(0.075, 0.085, 0.11),  metal=0.85, rough=0.32),
    "mega_hull":    dict(base=(0.16, 0.17, 0.20),    metal=0.25, rough=0.68),
    "mega_glass":   dict(base=(0.01, 0.02, 0.045),   metal=0.10, rough=0.12),
    "mega_trim":    dict(base=(0.30, 0.32, 0.36),    metal=0.70, rough=0.40),
    "neon_cyan":    dict(emis=(0.05, 0.92, 1.0),  estr=5.0),
    "neon_magenta": dict(emis=(1.0, 0.08, 0.62),  estr=5.0),
    "neon_amber":   dict(emis=(1.0, 0.42, 0.05),  estr=4.5),
    "neon_red":     dict(emis=(1.0, 0.05, 0.03),  estr=6.0),
}
NEON_BASE = (0.012, 0.012, 0.014)
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_glass", "mega_trim", "mega_windows",
             "neon_cyan", "neon_magenta", "neon_amber", "neon_red"]
WINDOW_STRENGTH = 2.6

MATS = {}


def set_in(node, name, val):
    if name in node.inputs:
        node.inputs[name].default_value = val
        return True
    return False


def build_materials(win_png):
    """Create the 10 shared palette materials. Neon = near-black base + Principled Emission."""
    MATS.clear()
    for name, d in PALETTE.items():
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes.get("Principled BSDF")
        if "emis" in d:
            set_in(b, "Base Color", (*NEON_BASE, 1.0))
            set_in(b, "Metallic", 0.0)
            set_in(b, "Roughness", 0.45)
            set_in(b, "Emission Color", (*d["emis"], 1.0))
            set_in(b, "Emission Strength", d["estr"])
        else:
            set_in(b, "Base Color", (*d["base"], 1.0))
            set_in(b, "Metallic", d["metal"])
            set_in(b, "Roughness", d["rough"])
        m.use_backface_culling = True
        MATS[name] = m

    # mega_windows: near-black base + tiling emissive window map
    m = bpy.data.materials.new("mega_windows")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    set_in(b, "Base Color", (0.006, 0.007, 0.012, 1.0))
    set_in(b, "Metallic", 0.15)
    set_in(b, "Roughness", 0.38)
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(win_png, check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    tex.image = img
    tex.extension = 'REPEAT'
    tex.interpolation = 'Linear'
    tex.location = (b.location.x - 420, b.location.y + 120)
    nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
    set_in(b, "Emission Strength", WINDOW_STRENGTH)
    m.use_backface_culling = True
    MATS["mega_windows"] = m
    return MATS


# ────────────────────────────── mesh accumulator ──────────────────────────────
class MB:
    __slots__ = ("v", "f", "fm", "fs", "fuv")

    def __init__(self):
        self.v = []    # (x,y,z) local
        self.f = []    # tuples of vertex indices
        self.fm = []   # material name per face
        self.fs = []   # smooth flag per face
        self.fuv = []  # tuple of (u,v) per face corner

    def vert(self, x, y, z):
        self.v.append((float(x), float(y), float(z)))
        return len(self.v) - 1

    def face(self, idx, mat, smooth, uvs):
        assert len(idx) == len(uvs)
        assert mat in MATS, mat
        self.f.append(tuple(idx))
        self.fm.append(mat)
        self.fs.append(bool(smooth))
        self.fuv.append(tuple(uvs))

    def rotate_z(self, ang):
        c, s = math.cos(ang), math.sin(ang)
        self.v = [(c * x - s * y, s * x + c * y, z) for (x, y, z) in self.v]

    def translate(self, dx, dy, dz):
        self.v = [(x + dx, y + dy, z + dz) for (x, y, z) in self.v]

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def bbox(self):
        xs = [p[0] for p in self.v]; ys = [p[1] for p in self.v]; zs = [p[2] for p in self.v]
        return (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs))


# ────────────────────────────── primitives ──────────────────────────────
def lathe(mb, ox, oy, oz, prof, n, mats=None, *, utile=32.0, vtile=40.0, uoff=0.0, voff=0.0,
          rot=0.0, sx=1.0, sy=1.0, smooth=True, mat_fn=None, rib_cols=None, rib_rel=0.0,
          cap_top=True, cap_bot=True, top_mat=None, bot_mat=None):
    """Revolve the (r, z) profile around the local Z axis at (ox, oy, oz).

    prof     : [(r, z), ...] bottom -> top; r == 0 marks an apex ring.
    mats     : material per band (len(prof)-1), or None when mat_fn(k, j) is given.
    rib_cols : angular vertex indices pushed out by rib_rel (relative radius) -> raised ribs.
    One UV seam duplicate per ring keeps cylindrical UVs continuous while shared ring
    vertices keep the mesh a single closed manifold shell (caps use their own verts).
    """
    nb = len(prof)
    ribset = set(c % n for c in rib_cols) if rib_cols else None
    rows = []
    for k, (r, z) in enumerate(prof):
        pts = []
        for j in range(n):
            a = rot + TAU * j / n
            rr = r
            if ribset is not None and j in ribset and r > 0.0:
                rr = r * (1.0 + rib_rel)
            pts.append((ox + rr * sx * math.cos(a), oy + rr * sy * math.sin(a), oz + z))
        us = [uoff]
        acc = 0.0
        for j in range(1, n):
            acc += math.hypot(pts[j][0] - pts[j - 1][0], pts[j][1] - pts[j - 1][1])
            us.append(uoff + acc / utile)
        acc += math.hypot(pts[0][0] - pts[n - 1][0], pts[0][1] - pts[n - 1][1])
        us.append(uoff + acc / utile)
        rows.append((pts, us, voff + z / vtile, r, z))

    idx = []
    for k in range(nb):
        pts, us, v, r, z = rows[k]
        if r <= 1e-9:
            idx.append([mb.vert(ox, oy, oz + z)])
        else:
            idx.append([mb.vert(*pts[j]) for j in range(n)] + [mb.vert(*pts[0])])

    for k in range(nb - 1):
        pts0, us0, v0, r0, z0 = rows[k]
        pts1, us1, v1, r1, z1 = rows[k + 1]
        for j in range(n):
            mat = mat_fn(k, j) if mat_fn else mats[k]
            if r1 <= 1e-9:
                a, b, c = idx[k][j], idx[k][j + 1], idx[k + 1][0]
                um = 0.5 * (us0[j] + us0[j + 1])
                mb.face((a, b, c), mat, smooth, ((us0[j], v0), (us0[j + 1], v0), (um, v1)))
            elif r0 <= 1e-9:
                a, b, c = idx[k][0], idx[k + 1][j], idx[k + 1][j + 1]
                um = 0.5 * (us1[j] + us1[j + 1])
                mb.face((a, c, b), mat, smooth, ((um, v0), (us1[j + 1], v1), (us1[j], v1)))
            else:
                a, b, c, d = idx[k][j], idx[k][j + 1], idx[k + 1][j + 1], idx[k + 1][j]
                mb.face((a, b, c, d), mat, smooth,
                        ((us0[j], v0), (us0[j + 1], v0), (us1[j + 1], v1), (us1[j], v1)))

    cu, cv = uoff + 0.37, voff + 0.21
    if cap_bot and rows[0][3] > 1e-9:
        pts, us, v, r, z = rows[0]
        m = bot_mat or (mats[0] if (not mat_fn and mats) else "mega_dark")
        c = mb.vert(ox, oy, oz + z)
        ring = [mb.vert(*pts[j]) for j in range(n)]
        for j in range(n):
            j2 = (j + 1) % n
            p0, p1 = pts[j], pts[j2]
            mb.face((c, ring[j2], ring[j]), m, False,
                    ((cu, cv),
                     (cu + (p1[0] - ox) / utile, cv + (p1[1] - oy) / vtile),
                     (cu + (p0[0] - ox) / utile, cv + (p0[1] - oy) / vtile)))
    if cap_top and rows[-1][3] > 1e-9:
        pts, us, v, r, z = rows[-1]
        m = top_mat or (mats[-1] if (not mat_fn and mats) else "mega_dark")
        c = mb.vert(ox, oy, oz + z)
        ring = [mb.vert(*pts[j]) for j in range(n)]
        for j in range(n):
            j2 = (j + 1) % n
            p0, p1 = pts[j], pts[j2]
            mb.face((c, ring[j], ring[j2]), m, False,
                    ((cu, cv),
                     (cu + (p0[0] - ox) / utile, cv + (p0[1] - oy) / vtile),
                     (cu + (p1[0] - ox) / utile, cv + (p1[1] - oy) / vtile)))
    return rows[-1][4]  # top z


def box(mb, cx, cy, cz, sx, sy, sz, mat_side, *, mat_top="mega_dark", mat_bot="mega_dark",
        utile=32.0, vtile=40.0, uoff=0.0, voff=0.0, rotz=0.0, smooth=False):
    """Flat-shaded box with box-projected UVs (24 unique verts / 12 tris)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    ca, sa = math.cos(rotz), math.sin(rotz)

    def W(x, y, z):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca, cz + z)

    faces = [
        # +X
        ([(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)],
         [(-hy, -hz), (hy, -hz), (hy, hz), (-hy, hz)], mat_side),
        # -X
        ([(-hx, hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz)],
         [(-hy, -hz), (hy, -hz), (hy, hz), (-hy, hz)], mat_side),
        # +Y
        ([(hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz)],
         [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)], mat_side),
        # -Y
        ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)],
         [(-hx, -hz), (hx, -hz), (hx, hz), (-hx, hz)], mat_side),
        # +Z
        ([(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)],
         [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], mat_top),
        # -Z
        ([(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)],
         [(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], mat_bot),
    ]
    for pts_local, pts_local_uv, mat in faces:
        ids = [mb.vert(*W(*p)) for p in pts_local]
        uvs = [(uoff + p[0] / utile, voff + p[1] / vtile) for p in pts_local_uv]
        mb.face(ids, mat, smooth, uvs)


def prism(mb, p0, p1, r0, r1, n, mat, *, utile=32.0, vtile=40.0, uoff=0.0, voff=0.0,
          smooth=True, cap0=True, cap1=True, phase=0.0, cap_mat=None):
    """Tapered n-gon rod between two arbitrary points (closed; smooth sides, flat caps)."""
    a0 = Vector(p0); a1 = Vector(p1)
    ax = a1 - a0
    L = ax.length
    if L < 1e-6:
        return
    ax = ax / L
    up = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    e1 = up.cross(ax).normalized()
    e2 = ax.cross(e1)

    def ring(center, r):
        return [center + e1 * (r * math.cos(phase + TAU * j / n)) + e2 * (r * math.sin(phase + TAU * j / n))
                for j in range(n)]

    rp0 = ring(a0, r0)
    rp1 = ring(a1, r1)
    wrap = TAU * max(r0, r1, 0.25) / utile
    v0 = voff
    v1 = voff + L / vtile
    i0 = [mb.vert(*p) for p in rp0] + [mb.vert(*rp0[0])]
    i1 = [mb.vert(*p) for p in rp1] + [mb.vert(*rp1[0])]
    for j in range(n):
        u0 = uoff + wrap * j / n
        u1 = uoff + wrap * (j + 1) / n
        mb.face((i0[j], i0[j + 1], i1[j + 1], i1[j]), mat, smooth,
                ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    cm = cap_mat or mat
    cu = uoff + 0.11
    if cap0:
        c = mb.vert(*a0)
        rr = [mb.vert(*p) for p in rp0]
        for j in range(n):
            j2 = (j + 1) % n
            mb.face((c, rr[j2], rr[j]), cm, False,
                    ((cu, 0.5), (cu + 0.5 * math.cos(TAU * j2 / n), 0.5 + 0.5 * math.sin(TAU * j2 / n)),
                     (cu + 0.5 * math.cos(TAU * j / n), 0.5 + 0.5 * math.sin(TAU * j / n))))
    if cap1:
        c = mb.vert(*a1)
        rr = [mb.vert(*p) for p in rp1]
        for j in range(n):
            j2 = (j + 1) % n
            mb.face((c, rr[j], rr[j2]), cm, False,
                    ((cu, 0.5), (cu + 0.5 * math.cos(TAU * j / n), 0.5 + 0.5 * math.sin(TAU * j / n)),
                     (cu + 0.5 * math.cos(TAU * j2 / n), 0.5 + 0.5 * math.sin(TAU * j2 / n))))


def octa(mb, cx, cy, cz, r, h, mat, *, uoff=0.0, voff=0.0):
    """Smooth octahedral beacon (6 verts / 8 tris)."""
    top = mb.vert(cx, cy, cz + h)
    bot = mb.vert(cx, cy, cz - h)
    eq = []
    for j in range(4):
        a = TAU * j / 4 + math.pi / 4
        eq.append(mb.vert(cx + r * math.cos(a), cy + r * math.sin(a), cz))
    for j in range(4):
        j2 = (j + 1) % 4
        mb.face((top, eq[j], eq[j2]), mat, True,
                ((uoff + 0.5, voff + 1.0), (uoff + j / 4, voff + 0.5), (uoff + (j + 1) / 4, voff + 0.5)))
        mb.face((bot, eq[j2], eq[j]), mat, True,
                ((uoff + 0.5, voff), (uoff + (j + 1) / 4, voff + 0.5), (uoff + j / 4, voff + 0.5)))


def ring_solid(mb, cx, cy, cz, rin, rout, h, n, mat_out, mat_in=None, mat_top=None, mat_bot=None,
               *, sx=1.0, sy=1.0, rot=0.0, utile=32.0, vtile=40.0, uoff=0.0, voff=0.0,
               mat_top_fn=None):
    """Closed elliptical annulus slab (halo ring): outer wall, inner wall, top, bottom."""
    mat_in = mat_in or mat_out
    mat_top = mat_top or mat_out
    mat_bot = mat_bot or mat_out
    cs = []
    for r in (rin, rout):
        ring = []
        for j in range(n + 1):
            a = rot + TAU * (j % n) / n
            ring.append((cx + r * sx * math.cos(a), cy + r * sy * math.sin(a)))
        cs.append(ring)

    def mkring(ring, z):
        return [mb.vert(x, y, cz + z) for (x, y) in ring]

    ib, ob = mkring(cs[0], 0.0), mkring(cs[1], 0.0)
    it, ot = mkring(cs[0], h), mkring(cs[1], h)
    us = [uoff]
    acc = 0.0
    for j in range(1, n + 1):
        acc += math.hypot(cs[1][j][0] - cs[1][j - 1][0], cs[1][j][1] - cs[1][j - 1][1])
        us.append(uoff + acc / utile)
    usi = [uoff + (u - uoff) * (rin / rout) for u in us]
    v0, v1 = voff, voff + h / vtile
    for j in range(n):
        # outer wall (+out)
        mb.face((ob[j], ob[j + 1], ot[j + 1], ot[j]), mat_out, True,
                ((us[j], v0), (us[j + 1], v0), (us[j + 1], v1), (us[j], v1)))
        # inner wall (-in): reversed
        mb.face((it[j], it[j + 1], ib[j + 1], ib[j]), mat_in, True,
                ((usi[j], v1), (usi[j + 1], v1), (usi[j + 1], v0), (usi[j], v0)))
        # top (+Z)
        tm = mat_top_fn(j) if mat_top_fn else mat_top
        mb.face((it[j], ot[j], ot[j + 1], it[j + 1]), tm, False,
                ((usi[j], 0.3), (us[j], 0.3), (us[j + 1], 0.3), (usi[j + 1], 0.3)))
        # bottom (-Z)
        mb.face((ib[j], ib[j + 1], ob[j + 1], ob[j]), mat_bot, False,
                ((usi[j], 0.7), (usi[j + 1], 0.7), (us[j + 1], 0.7), (us[j], 0.7)))


def _faces_volume(mb, f0):
    vol = 0.0
    v = mb.v
    for f in mb.f[f0:]:
        a = v[f[0]]
        for t in range(1, len(f) - 1):
            b = v[f[t]]; c = v[f[t + 1]]
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                    + a[1] * (b[2] * c[0] - b[0] * c[2])
                    + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
    return vol


def sweep_section(mb, rings_pts, edge_mats, *, utile=32.0, vtile=32.0, uoff=0.0, voff=0.0,
                  smooth=True, cap_mat="mega_steel", cap0=True, cap1=True):
    """Closed swept tube through `rings_pts` (list of station rings, each n 3D points).

    Sections share ring vertices between neighbouring stations (closed manifold); the
    shell's signed volume is checked and the winding auto-flipped if negative.
    edge_mats: material name per section edge (length n), or a single name.
    UV: u = accumulated station arc length / utile, v = section perimeter / vtile.
    """
    ns = len(rings_pts)
    n = len(rings_pts[0])
    f0 = len(mb.f)
    # station arc lengths
    slen = [0.0]
    for i in range(1, ns):
        a = rings_pts[i][0]; b = rings_pts[i - 1][0]
        d = sum((rings_pts[i][k][j] - rings_pts[i - 1][k][j]) ** 2 for k in range(n) for j in range(3)) ** 0.5 / math.sqrt(n)
        slen.append(slen[-1] + d)
    # section perimeter (use first ring)
    per = [0.0]
    r0 = rings_pts[0]
    for k in range(n):
        p = r0[k]; q = r0[(k + 1) % n]
        per.append(per[-1] + math.dist(p, q))
    # ring vertices (shared)
    ridx = []
    for i in range(ns):
        ridx.append([mb.vert(*p) for p in rings_pts[i]])
    emats = [edge_mats] * n if isinstance(edge_mats, str) else edge_mats
    for i in range(ns - 1):
        u0 = uoff + slen[i] / utile
        u1 = uoff + slen[i + 1] / utile
        for k in range(n):
            k2 = (k + 1) % n
            v0 = voff + per[k] / vtile
            v1 = voff + per[k + 1] / vtile
            mb.face((ridx[i][k], ridx[i][k2], ridx[i + 1][k2], ridx[i + 1][k]),
                    emats[k], smooth, ((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
    # caps (flat fans with own center vert)
    for which, ring in ((0, rings_pts[0]), (ns - 1, rings_pts[-1])):
        if (which == 0 and not cap0) or (which == ns - 1 and not cap1):
            continue
        cx = sum(p[0] for p in ring) / n
        cy = sum(p[1] for p in ring) / n
        cz = sum(p[2] for p in ring) / n
        c = mb.vert(cx, cy, cz)
        rr = [mb.vert(*p) for p in ring]
        for k in range(n):
            k2 = (k + 1) % n
            if which == 0:
                tri = (c, rr[k2], rr[k])
                uvs = ((uoff + 0.5, voff + 0.5),
                       (uoff + 0.5 + 0.4 * math.cos(TAU * k2 / n), voff + 0.5 + 0.4 * math.sin(TAU * k2 / n)),
                       (uoff + 0.5 + 0.4 * math.cos(TAU * k / n), voff + 0.5 + 0.4 * math.sin(TAU * k / n)))
            else:
                tri = (c, rr[k], rr[k2])
                uvs = ((uoff + 0.5, voff + 0.5),
                       (uoff + 0.5 + 0.4 * math.cos(TAU * k / n), voff + 0.5 + 0.4 * math.sin(TAU * k / n)),
                       (uoff + 0.5 + 0.4 * math.cos(TAU * k2 / n), voff + 0.5 + 0.4 * math.sin(TAU * k2 / n)))
            mb.face(tri, cap_mat, False, uvs)
    if _faces_volume(mb, f0) < 0.0:
        for fi in range(f0, len(mb.f)):
            mb.f[fi] = tuple(reversed(mb.f[fi]))
            mb.fuv[fi] = tuple(reversed(mb.fuv[fi]))
    return f0


# ────────────────────────────── volume check ──────────────────────────────
def signed_volumes(mb):
    """Per connected component (by shared vertex index) signed volume, to catch inversions."""
    nv = len(mb.v)
    parent = list(range(nv))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f in mb.f:
        r = find(f[0])
        for v in f[1:]:
            rv = find(v)
            if rv != r:
                parent[rv] = r
    key = {}
    kp = list(range(nv))
    for i, p in enumerate(mb.v):
        k = (round(p[0], 3), round(p[1], 3), round(p[2], 3))
        if k in key:
            kp[i] = key[k]
            ra, rb = find(i), find(kp[i])
            if ra != rb:
                parent[rb] = ra
        else:
            key[k] = i

    def root(i):
        return find(kp[i])

    comps = {}
    for fi, f in enumerate(mb.f):
        comps.setdefault(root(f[0]), []).append(fi)
    vols = []
    v = mb.v
    for r, fl in comps.items():
        vol = 0.0
        for fi in fl:
            f = mb.f[fi]
            a = v[f[0]]
            for t in range(1, len(f) - 1):
                b = v[f[t]]; c = v[f[t + 1]]
                vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                        + a[1] * (b[2] * c[0] - b[0] * c[2])
                        + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        vols.append((r, len(fl), vol))
    return vols


# ────────────────────────────── Blender object + export ──────────────────────────────
def to_object(name, mb, loc=(0.0, 0.0, 0.0), collection=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mb.v, [], [list(f) for f in mb.f])
    me.update()
    used = [m for m in MAT_ORDER if m in set(mb.fm)]
    for m in used:
        me.materials.append(MATS[m])
    lut = {m: i for i, m in enumerate(used)}
    nl = len(me.loops)
    assert nl == sum(len(f) for f in mb.f), (nl, sum(len(f) for f in mb.f))
    uvl = me.uv_layers.new(name="UVMap")
    flat_uv = []
    for uv in mb.fuv:
        for (u, v) in uv:
            flat_uv.extend((u, v))
    uvl.data.foreach_set("uv", flat_uv)
    me.polygons.foreach_set("material_index", [lut[m] for m in mb.fm])
    me.polygons.foreach_set("use_smooth", mb.fs)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def export_glb(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True,
        export_apply=False, export_materials='EXPORT', export_texcoords=True,
        export_normals=True, export_animations=False, export_cameras=False,
        export_lights=False, export_extras=False, export_image_format='AUTO',
    )
    return path


# ────────────────────────────── build-time self checks ──────────────────────────────
def _newell(vs):
    nx = ny = nz = 0.0
    m = len(vs)
    for i in range(m):
        a = vs[i]; b = vs[(i + 1) % m]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / L, ny / L, nz / L)


def _clip_area(t1, t2):
    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5

    def ccw(poly):
        return poly if area2(poly) >= 0 else list(reversed(poly))
    a = ccw(list(t1)); b = ccw(list(t2))
    out = a
    for i in range(len(b)):
        x1, y1 = b[i]; x2, y2 = b[(i + 1) % len(b)]
        inp = out; out = []
        if not inp:
            break
        ex, ey = x2 - x1, y2 - y1

        def side(p):
            return ex * (p[1] - y1) - ey * (p[0] - x1)
        prev = inp[-1]; sp = side(prev)
        for cur in inp:
            sc = side(cur)
            if sc >= 0:
                if sp < 0:
                    t = sp / (sp - sc)
                    out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
                out.append(cur)
            elif sp >= 0:
                t = sp / (sp - sc)
                out.append((prev[0] + t * (cur[0] - prev[0]), prev[1] + t * (cur[1] - prev[1])))
            prev = cur; sp = sc
    return abs(area2(out)) if len(out) >= 3 else 0.0


def check_coplanar(mb, size=470.0, max_report=20):
    """Exact copy of the visual_audit coplanar sweep (same buckets / tolerances / clip)."""
    copl_tol = max(0.0008, size * 0.0008)
    dnorm = max(1e-3, size * 0.0005)
    eps2 = max(1e-5, (size * 0.0005) ** 2)
    buckets = {}
    for fi, f in enumerate(mb.f):
        vs = [mb.v[i] for i in f]
        n = _newell(vs)
        d = n[0] * vs[0][0] + n[1] * vs[0][1] + n[2] * vs[0][2]
        key = (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / dnorm))
        buckets.setdefault(key, []).append((fi, vs, n, d))
    hits = []
    for key, items in buckets.items():
        if len(items) < 2 or len(items) > 3000:
            continue
        n = items[0][2]
        ax = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
        ux = n[1] * ax[2] - n[2] * ax[1]
        uy = n[2] * ax[0] - n[0] * ax[2]
        uz = n[0] * ax[1] - n[1] * ax[0]
        ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        ux, uy, uz = ux / ul, uy / ul, uz / ul
        vx = n[1] * uz - n[2] * uy
        vy = n[2] * ux - n[0] * uz
        vz = n[0] * uy - n[1] * ux
        proj = {}
        for (fi, vs, nn, d) in items:
            pts = [(p[0] * ux + p[1] * uy + p[2] * uz, p[0] * vx + p[1] * vy + p[2] * vz) for p in vs]
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
            proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts)
        arr = sorted(items, key=lambda it: proj[it[0]][0])
        for i in range(len(arr)):
            fi, vs, n1, d1 = arr[i]
            a = proj[fi]
            for j in range(i + 1, len(arr)):
                fj, ws, n2, d2 = arr[j]
                b = proj[fj]
                if b[0] >= a[2] - 1e-9:
                    break
                if b[1] >= a[3] or b[3] <= a[1]:
                    continue
                if abs(n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]) < 0.997:
                    continue
                dev = max(abs(n1[0] * p[0] + n1[1] * p[1] + n1[2] * p[2] - d1) for p in ws)
                if dev > copl_tol:
                    continue
                a_t = [(a[4][0], a[4][t], a[4][t + 1]) for t in range(1, len(a[4]) - 1)]
                b_t = [(b[4][0], b[4][t], b[4][t + 1]) for t in range(1, len(b[4]) - 1)]
                area = 0.0
                for t1 in a_t:
                    for t2 in b_t:
                        area += _clip_area(t1, t2)
                if area > eps2:
                    cx = sum(p[0] for p in vs) / len(vs)
                    cy = sum(p[1] for p in vs) / len(vs)
                    cz = sum(p[2] for p in vs) / len(vs)
                    def _bb(vs_):
                        return [round(min(p[k] for p in vs_), 1) for k in range(3)] + [round(max(p[k] for p in vs_), 1) for k in range(3)]
                    hits.append((round(area, 2), fi, fj, (mb.fm[fi], mb.fm[fj]),
                                 (round(cx, 1), round(cy, 1), round(cz, 1)), _bb(vs), _bb(ws)))
    hits.sort(reverse=True)
    return hits[:max_report]


def count_nonisecting_shells(mb):
    """Builder-side proof that no shell floats: each non-grounded shell must intersect another."""
    from mathutils.bvhtree import BVHTree
    nv = len(mb.v)
    parent = list(range(nv))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = {}
    kp = list(range(nv))
    for i, p in enumerate(mb.v):
        k = (round(p[0], 3), round(p[1], 3), round(p[2], 3))
        if k in key:
            kp[i] = key[k]
            ra, rb = find(i), find(kp[i])
            if ra != rb:
                parent[rb] = ra
        else:
            key[k] = i
    for f in mb.f:
        r = find(kp[f[0]])
        for v in f[1:]:
            rv = find(kp[v])
            if rv != r:
                parent[rv] = r
    comps = {}
    for fi, f in enumerate(mb.f):
        comps.setdefault(find(kp[f[0]]), []).append(fi)
    roots = list(comps.keys())
    trees = {}
    for r in roots:
        vs = []
        ps = []
        for fi in comps[r]:
            f = mb.f[fi]
            k0 = len(vs)
            vs.extend(mb.v[i] for i in f)
            for t in range(1, len(f) - 1):
                ps.append((k0, k0 + t, k0 + t + 1))
        trees[r] = BVHTree.FromPolygons(vs, ps)
    isolated = []
    for r in roots:
        pts = [mb.v[i] for fi in comps[r] for i in mb.f[fi]]
        minz = min(p[2] for p in pts)
        if minz <= 2.5:
            continue
        hit = False
        for r2 in roots:
            if r2 == r:
                continue
            if trees[r].overlap(trees[r2]):
                hit = True
                break
        if not hit:
            c = (round(sum(p[0] for p in pts) / len(pts), 1), round(sum(p[1] for p in pts) / len(pts), 1),
                 round(minz, 1))
            isolated.append((c, sorted(set(mb.fm[fi] for fi in comps[r]))))
    return isolated, len(roots)
