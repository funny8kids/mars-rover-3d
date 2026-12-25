#!/usr/bin/env python3
"""mega_arcology_a.glb -- pure-python procedural geometry (no bpy import here).

`霓虹方舟阶梯巨构` for RED STARBASE round 7 (m2).
Every part is a closed manifold solid; `MB.emit` verifies edge-manifoldness,
positive area and outward orientation (signed volume) at build time.
Run `python3 arc_geo.py` for a dry run: stats + coplanar-overlap self-check
(port of visual_audit.py's coplanar detector) + terrace-fit assertions.
"""
import math, sys, time

MATS = ['mega_dark', 'mega_steel', 'mega_hull', 'mega_rust', 'mega_glass',
        'mega_trim', 'neon_cyan', 'neon_amber', 'neon_red', 'mega_windows']
MI = {n: i for i, n in enumerate(MATS)}

TAU = 2.0 * math.pi

# ----------------------------------------------------------------------------
# vector helpers (tuples)
# ----------------------------------------------------------------------------

def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(vdot(a, a))
def vnorm(a):
    L = vlen(a)
    if L < 1e-12: raise ValueError('zero vector')
    return (a[0] / L, a[1] / L, a[2] / L)


# ----------------------------------------------------------------------------
# mesh accumulator with manifold + outward-volume validation
# ----------------------------------------------------------------------------

def _newell(pts):
    nx = ny = nz = 0.0
    n = len(pts)
    for k in range(n):
        a = pts[k]; b = pts[(k + 1) % n]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return (nx * 0.5, ny * 0.5, nz * 0.5)   # area vector


def _signed_vol(verts, faces):
    vol = 0.0
    for f in faces:
        a = verts[f[0]]
        for i in range(1, len(f) - 1):
            b = verts[f[i]]; c = verts[f[i + 1]]
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                    + a[1] * (b[2] * c[0] - b[0] * c[2])
                    + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return vol / 6.0


class MB:
    def __init__(self):
        self.verts = []        # (x,y,z)
        self.faces = []        # list of vertex-index lists
        self.fmat = []         # material index per face
        self.fsmooth = []      # 'flat' | 'auto' | 'organic'
        self.ftag = []         # part tag (debug)
        self.ntris = 0
        self.parts = 0

    def emit(self, verts, faces, mat, smooth='flat', tag=''):
        assert mat in MI, mat
        mi = MI[mat]
        # 1. index + degenerate validation, consistent winding
        ecount = {}
        edir = {}
        for f in faces:
            if len(f) < 3:
                raise ValueError('%s: face with <3 verts' % tag)
            for vi in f:
                if vi < 0 or vi >= len(verts):
                    raise ValueError('%s: bad index %r' % (tag, vi))
            av = _newell([verts[i] for i in f])
            if vlen(av) < 2e-5:
                raise ValueError('%s: degenerate face area %.3g' % (tag, vlen(av)))
            n = len(f)
            for k in range(n):
                a = f[k]; b = f[(k + 1) % n]
                if a == b:
                    raise ValueError('%s: repeated vertex in face' % tag)
                key = (a, b) if a < b else (b, a)
                ecount[key] = ecount.get(key, 0) + 1
                edir[key] = edir.get(key, 0) + (1 if a < b else -1)
        for key, c in ecount.items():
            if c != 2 or edir[key] != 0:
                raise ValueError('%s: non-manifold/inconsistent edge %r count=%d dir=%d' % (tag, key, c, edir[key]))
        # 2. outward orientation via signed volume
        vol = _signed_vol(verts, faces)
        if vol < 0:
            faces = [list(reversed(f)) for f in faces]
            vol = -vol
        if vol < 1e-4:
            raise ValueError('%s: ~zero volume %.6g' % (tag, vol))
        base = len(self.verts)
        self.verts.extend((float(p[0]), float(p[1]), float(p[2])) for p in verts)
        for f in faces:
            self.faces.append([base + i for i in f])
            self.fmat.append(mi)
            self.fsmooth.append(smooth)
            self.ftag.append(tag)
            self.ntris += len(f) - 2
        self.parts += 1
        return vol


# ----------------------------------------------------------------------------
# closed-solid primitives (all return (verts, faces)); winding fixed by emit
# ----------------------------------------------------------------------------

def prism(bot, top):
    n = len(bot)
    verts = list(bot) + list(top)
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    for k in range(n):
        j = (k + 1) % n
        faces.append([k, j, n + j, n + k])
    return verts, faces


def ring_prism(ib, ob, it, ot):
    n = len(ib)
    verts = list(ib) + list(ob) + list(it) + list(ot)
    I0, O0, I1, O1 = 0, n, 2 * n, 3 * n
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([O0 + i, O0 + j, O1 + j, O1 + i])   # outer wall
        faces.append([I0 + j, I0 + i, I1 + i, I1 + j])   # inner wall
        faces.append([I1 + i, O1 + i, O1 + j, I1 + j])   # top annulus
        faces.append([I0 + i, I0 + j, O0 + j, O0 + i])   # bottom annulus
    return verts, faces


def circle_pts(cx, cy, z, r, nseg, phase=0.0):
    return [(cx + r * math.cos(phase + TAU * i / nseg),
             cy + r * math.sin(phase + TAU * i / nseg), z) for i in range(nseg)]


def circ_prism(cx, cy, z0, z1, r0, r1, nseg, phase=0.0):
    b = circle_pts(cx, cy, z0, r0, nseg, phase)
    t = circle_pts(cx, cy, z1, r1, nseg, phase)
    return b + t, ([list(reversed(range(nseg))), list(range(nseg, 2 * nseg))] +
                   [[i, (i + 1) % nseg, nseg + (i + 1) % nseg, nseg + i] for i in range(nseg)])


def circ_ring(cx, cy, z0, z1, ro0, ri0, ro1, ri1, nseg, phase=0.0):
    ib = circle_pts(cx, cy, z0, ri0, nseg, phase)
    ob = circle_pts(cx, cy, z0, ro0, nseg, phase)
    it = circle_pts(cx, cy, z1, ri1, nseg, phase)
    ot = circle_pts(cx, cy, z1, ro1, nseg, phase)
    return ring_prism(ib, ob, it, ot)


def cylinder(p0, p1, r0, r1, nseg, phase=0.0):
    ax = vsub(p1, p0)
    a = vnorm(ax)
    ref = (0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(a, ref)); w = vcross(a, u)
    b = []; t = []
    for i in range(nseg):
        ang = phase + TAU * i / nseg
        d = vadd(vmul(u, math.cos(ang)), vmul(w, math.sin(ang)))
        b.append(vadd(p0, vmul(d, r0)))
        t.append(vadd(p1, vmul(d, r1)))
    verts = b + t
    faces = [list(reversed(range(nseg))), list(range(nseg, 2 * nseg))]
    for i in range(nseg):
        j = (i + 1) % nseg
        faces.append([i, j, nseg + j, nseg + i])
    return verts, faces


def ellipsoid(cx, cy, cz, rx, ry, rz, nseg=8, nring=3):
    """Closed low-poly ellipsoid: 2 pole fans + (nring-2) quad rings."""
    verts = [(cx, cy, cz + rz)]
    rings = []
    for j in range(1, nring):
        th = math.pi * j / nring
        rz_ = math.sin(th); zz = math.cos(th)
        ring = []
        for i in range(nseg):
            ph = TAU * i / nseg
            ring.append(len(verts))
            verts.append((cx + rx * rz_ * math.cos(ph), cy + ry * rz_ * math.sin(ph), cz + rz * zz))
        rings.append(ring)
    bot = len(verts)
    verts.append((cx, cy, cz - rz))
    faces = []
    r0 = rings[0]
    for i in range(nseg):
        faces.append([0, r0[i], r0[(i + 1) % nseg]])
    for j in range(len(rings) - 1):
        A = rings[j]; B = rings[j + 1]
        for i in range(nseg):
            k = (i + 1) % nseg
            faces.append([A[i], B[i], B[k], A[k]])
    rl = rings[-1]
    for i in range(nseg):
        faces.append([bot, rl[(i + 1) % nseg], rl[i]])
    return verts, faces


def dome_closed(cx, cy, zbase, r, rz, nseg=16, nring=4):
    """Closed dome: flat n-gon base at zbase + upper hemisphere rings + pole."""
    verts = []
    rings = []
    for j in range(nring):
        th = (math.pi / 2.0) * j / nring
        rr = r * math.cos(th); zz = zbase + rz * math.sin(th)
        ring = []
        for i in range(nseg):
            ph = TAU * i / nseg
            ring.append(len(verts))
            verts.append((cx + rr * math.cos(ph), cy + rr * math.sin(ph), zz))
        rings.append(ring)
    top = len(verts)
    verts.append((cx, cy, zbase + rz))
    faces = [list(rings[0])]
    for j in range(nring - 1):
        A = rings[j]; B = rings[j + 1]
        for i in range(nseg):
            k = (i + 1) % nseg
            faces.append([A[i], B[i], B[k], A[k]])
    rl = rings[-1]
    for i in range(nseg):
        faces.append([top, rl[(i + 1) % nseg], rl[i]])
    return verts, faces


def extrude_profile(profile, origin, u, v, w, thick):
    """profile: list of (a,b) in the (u,v) plane; extruded along w by thick."""
    n = len(profile)
    front = [(origin[0] + u[0] * a + v[0] * b, origin[1] + u[1] * a + v[1] * b, u[2] * a + v[2] * b)
             for a, b in profile]
    back = [vadd(p, vmul(w, thick)) for p in front]
    return prism(front, back)


def beam(p0, p1, w, t, hint):
    d = vnorm(vsub(p1, p0))
    h = hint
    if abs(vdot(d, vnorm(h))) > 0.97:
        h = (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0)
    s = vnorm(vcross(d, h))
    u2 = vnorm(vcross(s, d))
    def rect(p):
        return [vadd(p, vadd(vmul(s, -w / 2), vmul(u2, -t / 2))),
                vadd(p, vadd(vmul(s, w / 2), vmul(u2, -t / 2))),
                vadd(p, vadd(vmul(s, w / 2), vmul(u2, t / 2))),
                vadd(p, vadd(vmul(s, -w / 2), vmul(u2, t / 2)))]
    return prism(rect(p0), rect(p1))


# ----------------------------------------------------------------------------
# polygon / tier helpers
# ----------------------------------------------------------------------------

def chamfer_poly(w, d, c, rot=0.0, cx=0.0, cy=0.0):
    """CCW chamfered rectangle (8 verts).  facet i = edge pts[i] -> pts[i+1].
    facet 7 = front (-Y), 3 = back (+Y), 1 = +X, 5 = -X, 0/2/4/6 chamfers."""
    hw, hd = w / 2.0, d / 2.0
    pts = [(hw - c, -hd), (hw, -hd + c), (hw, hd - c), (hw - c, hd),
           (-hw + c, hd), (-hw, hd - c), (-hw, -hd + c), (-hw + c, -hd)]
    cr, sr = math.cos(rot), math.sin(rot)
    return [(cx + x * cr - y * sr, cy + x * sr + y * cr) for x, y in pts]


def offset_poly(poly, dist):
    """Parallel offset of a convex CCW polygon (dist>0 = outward)."""
    n = len(poly)
    lines = []
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        ex, ey = dx / L, dy / L
        nx, ny = ey, -ex
        lines.append(((x1 + nx * dist, y1 + ny * dist), (ex, ey)))
    out = []
    for i in range(n):
        (p0, e0) = lines[(i - 1) % n]
        (p1, e1) = lines[i]
        den = e0[0] * e1[1] - e0[1] * e1[0]
        if abs(den) < 1e-9:
            raise ValueError('parallel adjacent edges in offset_poly')
        t = ((p1[0] - p0[0]) * e1[1] - (p1[1] - p0[1]) * e1[0]) / den
        out.append((p0[0] + e0[0] * t, p0[1] + e0[1] * t))
    return out


def poly_dist_inside(poly, pt):
    """min signed distance to edges (positive inside convex CCW polygon)."""
    n = len(poly); best = 1e18
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        d = (dx * (pt[1] - a[1]) - dy * (pt[0] - a[0])) / L
        if d < best: best = d
    return best


def ray_poly_dist(o, d, poly):
    """smallest t>0 where ray o + t*d hits polygon boundary (2D)."""
    n = len(poly); best = None
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = d[0] * ey - d[1] * ex
        if abs(den) < 1e-12:
            continue
        qx, qy = a[0] - o[0], a[1] - o[1]
        t = (qx * ey - qy * ex) / den
        s = (qx * d[1] - qy * d[0]) / den
        if t > 1e-6 and -1e-6 <= s <= 1.0 + 1e-6:
            if best is None or t < best:
                best = t
    return best


class Tier:
    def __init__(self, name, z0, z1, w, d, c, rot_deg=0.0, s=1.0, lean=(0.0, 0.0)):
        self.name = name; self.z0 = z0; self.z1 = z1
        self.rot = math.radians(rot_deg)
        self.B = chamfer_poly(w, d, c, self.rot)
        self.T = chamfer_poly(w * s, d * s, c * s, self.rot, lean[0], lean[1])
        self.w0, self.d0 = w, d

    def section2(self, z):
        t = (z - self.z0) / (self.z1 - self.z0)
        # extrapolation allowed: rings that sit slightly above the roof (parapets) follow the wall taper
        return [(b[0] + (tt[0] - b[0]) * t, b[1] + (tt[1] - b[1]) * t) for b, tt in zip(self.B, self.T)]

    def section3(self, z):
        return [(p[0], p[1], z) for p in self.section2(z)]


def facet_frame(t, i, z):
    S = t.section2(z)
    a = S[i]; b = S[(i + 1) % 8]
    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    e = (dx / L, dy / L)
    n = (e[1], -e[0])
    return (mx, my), e, n, L


def tframe(t, fi, z):
    """terrace frame: n points INWARD from the tier edge (positive rad = into the terrace)."""
    M, e, n, L = facet_frame(t, fi, z)
    return M, e, (-n[0], -n[1]), L


def corner_bisector(t, ci):
    n_prev = facet_frame(t, (ci - 1) % 8, t.z0)[2]
    n_cur = facet_frame(t, ci, t.z0)[2]
    bx, by = n_prev[0] + n_cur[0], n_prev[1] + n_cur[1]
    L = math.hypot(bx, by)
    b = (bx / L, by / L)
    l = (-b[1], b[0])
    return b, l


# ----------------------------------------------------------------------------
# builders (all take mb)
# ----------------------------------------------------------------------------

def add_tier_prism(mb, t, mat, tag=None):
    v, f = prism(t.section3(t.z0), t.section3(t.z1))
    mb.emit(v, f, mat, 'auto', tag or ('tier_' + t.name))


def add_tier_ring(mb, t, za, zb, d_in, d_out, mat, tag='ring'):
    pb = t.section2(za); pt = t.section2(zb)
    ib = [(x, y, za) for x, y in offset_poly(pb, -d_in)]
    ob = [(x, y, za) for x, y in offset_poly(pb, d_out)]
    it = [(x, y, zb) for x, y in offset_poly(pt, -d_in)]
    ot = [(x, y, zb) for x, y in offset_poly(pt, d_out)]
    v, f = ring_prism(ib, ob, it, ot)
    mb.emit(v, f, mat, 'auto', tag)


def add_facet_panel(mb, t, fi, za, zb, u0, u1, proud, embed, mat, tag='panel'):
    n = facet_frame(t, fi, za)[2]
    def loop(z):
        S = t.section2(z)
        a = S[fi]; b = S[(fi + 1) % 8]
        p0 = (a[0] + (b[0] - a[0]) * u0, a[1] + (b[1] - a[1]) * u0)
        p1 = (a[0] + (b[0] - a[0]) * u1, a[1] + (b[1] - a[1]) * u1)
        return [(p0[0] - n[0] * embed, p0[1] - n[1] * embed, z),
                (p0[0] + n[0] * proud, p0[1] + n[1] * proud, z),
                (p1[0] + n[0] * proud, p1[1] + n[1] * proud, z),
                (p1[0] - n[0] * embed, p1[1] - n[1] * embed, z)]
    v, f = prism(loop(za), loop(zb))
    mb.emit(v, f, mat, 'flat', tag)


def add_facet_panel_m(mb, t, fi, za, zb, u_center, width_m, proud, embed, mat, tag='panel'):
    """panel specified by width in metres along the facet (at mid height)."""
    zm = 0.5 * (za + zb)
    L = facet_frame(t, fi, zm)[3]
    half = 0.5 * width_m / L
    add_facet_panel(mb, t, fi, za, zb, u_center - half, u_center + half, proud, embed, mat, tag)


def add_corner_pilaster(mb, t, ci, za, zb, w, proud, embed, mat, tag='pilaster'):
    b, l = corner_bisector(t, ci)
    def loop(z):
        C = t.section2(z)[ci]
        pts = [(-embed, -w / 2), (proud, -w / 2), (proud, w / 2), (-embed, w / 2)]
        return [(C[0] + b[0] * bb + l[0] * ll, C[1] + b[1] * bb + l[1] * ll, z) for bb, ll in pts]
    v, f = prism(loop(za), loop(zb))
    mb.emit(v, f, mat, 'auto', tag)


def add_corner_blade(mb, t, ci, z_base, prof, thick, mat, tag='blade'):
    b, l = corner_bisector(t, ci)
    C = t.section2(z_base)[ci]
    origin = (C[0] - l[0] * thick / 2.0, C[1] - l[1] * thick / 2.0)
    u3 = (b[0], b[1], 0.0); v3 = (0.0, 0.0, 1.0); w3 = (l[0], l[1], 0.0)
    v, f = extrude_profile(prof, origin, u3, v3, w3, thick)
    mb.emit(v, f, mat, 'auto', tag)


def add_fprism(mb, M, e, n, pts, z0, z1, mat, smooth='flat', tag=''):
    bot = [(M[0] + e[0] * a + n[0] * b, M[1] + e[1] * a + n[1] * b, z0) for a, b in pts]
    top = [(M[0] + e[0] * a + n[0] * b, M[1] + e[1] * a + n[1] * b, z1) for a, b in pts]
    v, f = prism(bot, top)
    mb.emit(v, f, mat, smooth, tag)


def add_fbox(mb, M, e, n, lat0, lat1, rad0, rad1, z0, z1, mat, tag='fbox'):
    add_fprism(mb, M, e, n, [(lat0, rad0), (lat1, rad0), (lat1, rad1), (lat0, rad1)], z0, z1, mat, 'flat', tag)


def add_box(mb, x0, x1, y0, y1, z0, z1, mat, tag='box'):
    bot = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
    top = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    v, f = prism(bot, top)
    mb.emit(v, f, mat, 'flat', tag)


def add_cyl(mb, p0, p1, r0, r1, nseg, mat, smooth='auto', tag='cyl'):
    v, f = cylinder(p0, p1, r0, r1, nseg)
    mb.emit(v, f, mat, smooth, tag)


def add_circ_ring(mb, cx, cy, z0, z1, ro, ri, nseg, mat, tag='cring', ro1=None, ri1=None, phase=0.0):
    if ro1 is None: ro1 = ro
    if ri1 is None: ri1 = ri
    v, f = circ_ring(cx, cy, z0, z1, ro, ri, ro1, ri1, nseg, phase)
    mb.emit(v, f, mat, 'auto', tag)


def add_conf_ring(mb, cx, cy, z0, z1, r0_drum, r1_drum, out_off, in_off, nseg, phase, mat, tag='conf_ring'):
    ib = circle_pts(cx, cy, z0, r0_drum - in_off, nseg, phase)
    ob = circle_pts(cx, cy, z0, r0_drum + out_off, nseg, phase)
    it = circle_pts(cx, cy, z1, r1_drum - in_off, nseg, phase)
    ot = circle_pts(cx, cy, z1, r1_drum + out_off, nseg, phase)
    v, f = ring_prism(ib, ob, it, ot)
    mb.emit(v, f, mat, 'auto', tag)


def add_ellipsoid(mb, cx, cy, cz, rx, ry, rz, nseg, nring, mat, tag='ell'):
    v, f = ellipsoid(cx, cy, cz, rx, ry, rz, nseg, nring)
    mb.emit(v, f, mat, 'organic', tag)


def add_dome(mb, cx, cy, zbase, r, rz, nseg, nring, mat, tag='dome'):
    v, f = dome_closed(cx, cy, zbase, r, rz, nseg, nring)
    mb.emit(v, f, mat, 'auto', tag)


def add_beam(mb, p0, p1, w, t, hint, mat, tag='beam'):
    v, f = beam(p0, p1, w, t, hint)
    mb.emit(v, f, mat, 'flat', tag)


# ----------------------------------------------------------------------------
# scene definition
# ----------------------------------------------------------------------------

PLINTH = Tier('plinth', -45.0, 7.0, 372.0, 332.0, 46.0, 0.0, 0.992)
T1 = Tier('t1', 0.0, 84.0, 340.0, 300.0, 38.0, 0.0, 0.965)
T2 = Tier('t2', 82.0, 170.0, 284.0, 248.0, 44.0, 8.0, 0.955, lean=(2.0, -2.0))
T3 = Tier('t3', 168.0, 264.0, 216.0, 188.0, 36.0, -7.0, 0.95, lean=(-2.0, 2.0))
T4 = Tier('t4', 262.0, 348.0, 164.0, 142.0, 30.0, 6.0, 0.94, lean=(1.0, 1.0))
T5 = Tier('t5', 346.0, 414.0, 108.0, 94.0, 24.0, 0.0, 0.86)
TIERS = [T1, T2, T3, T4, T5]


def build_plinth(mb):
    add_tier_prism(mb, PLINTH, 'mega_dark')
    add_tier_ring(mb, PLINTH, 4.6, 6.2, 1.0, 2.6, 'neon_cyan', 'plinth_neon')
    # stepped base skirt trim band (steel) around plinth below neon
    add_tier_ring(mb, PLINTH, -12.0, -8.8, 1.0, 1.4, 'mega_steel', 'plinth_band')
    # 8 base buttress blocks at tier1 corners, from plinth top up
    for ci in range(8):
        b, l = corner_bisector(T1, ci)
        C = T1.section2(8.0)[ci]
        prof = [(-2.0, 6.0), (7.0, 6.0), (4.6, 26.0), (2.2, 40.0), (-2.0, 40.0)]
        origin = (C[0] - l[0] * 3.5, C[1] - l[1] * 3.5)
        u3 = (b[0], b[1], 0.0); v3 = (0.0, 0.0, 1.0); w3 = (l[0], l[1], 0.0)
        v, f = extrude_profile(prof, origin, u3, v3, w3, 7.0)
        mb.emit(v, f, 'mega_steel', 'auto', 'base_buttress')


def build_tiers(mb):
    mats = ['mega_hull', 'mega_steel', 'mega_hull', 'mega_steel', 'mega_hull']
    for t, m in zip(TIERS, mats):
        add_tier_prism(mb, t, m)


# per-tier schedule: (za, zb, d_in, d_out, mat, tag)
RINGS = {
    't1': [
        (8.4, 11.4, 1.0, 2.6, 'neon_cyan', 't1_base_neon'),
        (20.0, 30.0, 1.0, 1.9, 'mega_windows', 't1_ribbon'),
        (67.4, 70.4, 1.0, 2.5, 'neon_amber', 't1_waist_neon'),
        (73.8, 76.0, 1.2, 10.6, 'neon_cyan', 't1_cornice_rim'),
        (76.6, 83.0, 2.0, 10.0, 'mega_steel', 't1_cornice'),
    ],
    't2': [
        (88.0, 91.0, 1.0, 2.4, 'neon_cyan', 't2_base_neon'),
        (98.0, 108.0, 1.0, 1.9, 'mega_windows', 't2_ribbon'),
        (143.4, 146.4, 1.0, 2.5, 'neon_amber', 't2_waist_neon'),
        (159.2, 161.4, 1.2, 9.1, 'neon_cyan', 't2_cornice_rim'),
        (162.0, 168.0, 2.0, 8.5, 'mega_steel', 't2_cornice'),
    ],
    't3': [
        (174.0, 177.0, 1.0, 2.4, 'neon_amber', 't3_base_neon'),
        (184.0, 194.0, 1.0, 1.9, 'mega_windows', 't3_ribbon_a'),
        (201.0, 211.0, 1.0, 1.9, 'mega_windows', 't3_ribbon_b'),
        (240.0, 243.0, 1.0, 2.5, 'neon_cyan', 't3_waist_neon'),
        (253.2, 255.4, 1.2, 8.6, 'neon_amber', 't3_cornice_rim'),
        (256.0, 262.0, 2.0, 8.0, 'mega_steel', 't3_cornice'),
    ],
    't4': [
        (268.0, 271.0, 1.0, 2.4, 'neon_cyan', 't4_base_neon'),
        (278.0, 287.0, 1.0, 1.9, 'mega_windows', 't4_ribbon'),
        (331.0, 334.0, 1.0, 2.5, 'neon_amber', 't4_waist_neon'),
        (338.2, 340.4, 1.2, 8.1, 'neon_cyan', 't4_cornice_rim'),
        (341.0, 347.0, 2.0, 7.5, 'mega_steel', 't4_cornice'),
    ],
    't5': [
        (352.0, 355.0, 1.0, 2.3, 'neon_amber', 't5_base_neon'),
        (362.0, 372.0, 1.0, 1.8, 'mega_windows', 't5_ribbon'),
        (398.6, 401.6, 1.0, 2.3, 'neon_cyan', 't5_waist_neon'),
        (405.2, 407.4, 1.2, 6.6, 'neon_amber', 't5_cornice_rim'),
        (408.0, 413.0, 1.8, 6.0, 'mega_steel', 't5_cornice'),
    ],
}

# vertical window strips: tier -> (za, zb, width_m, main_centers, chamfer_width, skip_facets)
STRIPS = {
    't1': (32.0, 66.0, 11.0, [0.12, 0.37, 0.63, 0.88], 17.0, {}),
    't2': (110.0, 142.0, 10.0, [0.12, 0.37, 0.63, 0.88], 15.0, {1: [0.08, 0.20, 0.80, 0.92]}),
    't3': (196.0, 238.0, 10.0, [0.12, 0.37, 0.63, 0.88], 15.0, {3: [0.12, 0.88]}),
    't4': (289.0, 330.0, 10.0, [0.14, 0.38, 0.62, 0.86], 14.0, {1: [0.09, 0.22, 0.78, 0.91]}),
    't5': (357.0, 397.0, 8.0, [0.28, 0.72], 11.5, {}),
}

# vertical neon accent lines: tier -> list of (facet, u, za, zb, mat)
VNEON = {
    't1': [(7, 0.50, 32.0, 66.0, 'neon_cyan'), (3, 0.50, 32.0, 66.0, 'neon_amber')],
    't2': [(7, 0.50, 110.0, 142.0, 'neon_amber'), (3, 0.50, 110.0, 142.0, 'neon_cyan')],
    't3': [(7, 0.50, 196.0, 238.0, 'neon_cyan'), (1, 0.50, 196.0, 238.0, 'neon_amber')],
    't4': [(7, 0.50, 289.0, 330.0, 'neon_amber'), (3, 0.50, 289.0, 330.0, 'neon_cyan')],
    't5': [(7, 0.50, 357.0, 397.0, 'neon_cyan'), (3, 0.50, 357.0, 397.0, 'neon_amber')],
}

PILASTERS = {
    't1': (5.5, 79.5, 8.0, 3.4, 1.6),
    't2': (86.0, 164.0, 7.6, 3.0, 1.6),
    't3': (172.0, 258.0, 7.2, 2.9, 1.6),
    't4': (266.0, 343.5, 6.8, 2.7, 1.5),
    't5': (350.0, 409.5, 6.0, 2.4, 1.4),
}


def build_bands(mb):
    tmap = {t.name: t for t in TIERS}
    for tn, ops in RINGS.items():
        t = tmap[tn]
        for (za, zb, di, do, mat, tag) in ops:
            add_tier_ring(mb, t, za, zb, di, do, mat, tag)


# secondary sky-lobby cantilever decks: (tier, ring za, zb, out, in, rim za, zb, rim out, rim in, ring mat, rim mat)
MID_DECKS = [
    ('t1', 40.0, 46.0, 5.2, 3.2, 37.9, 39.5, 5.6, 2.0, 'mega_hull', 'neon_cyan'),
    ('t2', 121.5, 127.5, 5.2, 3.2, 119.4, 121.0, 5.6, 2.0, 'mega_hull', 'neon_amber'),
    ('t3', 216.5, 222.5, 5.0, 3.2, 214.4, 216.0, 5.4, 2.0, 'mega_hull', 'neon_cyan'),
    ('t4', 314.5, 320.5, 5.0, 3.2, 312.4, 314.0, 5.4, 2.0, 'mega_hull', 'neon_amber'),
]


def build_mid_decks(mb):
    tmap = {t.name: t for t in TIERS}
    for (tn, za, zb, do, di, rza, rzb, rdo, rdi, mring, mrim) in MID_DECKS:
        t = tmap[tn]
        add_tier_ring(mb, t, rza, rzb, rdi, rdo, mrim, tn + '_deck_rim')
        add_tier_ring(mb, t, za, zb, di, do, mring, tn + '_deck')
        # support brackets under the deck at the 8 corners
        for ci in range(8):
            b, l = corner_bisector(t, ci)
            C = t.section2(rza)[ci]
            prof = [(-1.4, rza - 7.5), (do - 1.0, rza + 0.6), (-1.4, rza + 0.6)]
            origin = (C[0] - l[0] * 1.6, C[1] - l[1] * 1.6)
            u3 = (b[0], b[1], 0.0); v3 = (0.0, 0.0, 1.0); w3 = (l[0], l[1], 0.0)
            v, f = extrude_profile(prof, origin, u3, v3, w3, 3.2)
            mb.emit(v, f, 'mega_steel', 'auto', tn + '_deck_brk')


def build_strips_and_vneon(mb):
    tmap = {t.name: t for t in TIERS}
    for tn, (za, zb, wid, centers, cwid, overrides) in STRIPS.items():
        t = tmap[tn]
        for fi in range(8):
            if fi in overrides:
                cs = overrides[fi]
                wm = wid * 0.92
            elif fi in (0, 2, 4, 6):
                cs = [0.5]
                wm = cwid
            else:
                cs = centers
                wm = wid
            for u in cs:
                add_facet_panel_m(mb, t, fi, za, zb, u, wm, 1.0, 1.3, 'mega_windows', tn + '_win')
    for tn, lst in VNEON.items():
        t = tmap[tn]
        for (fi, u, za, zb, mat) in lst:
            add_facet_panel_m(mb, t, fi, za, zb, u, 2.2, 2.6, 1.5, mat, tn + '_vneon')


def build_pilasters(mb):
    tmap = {t.name: t for t in TIERS}
    for tn, (za, zb, w, proud, embed) in PILASTERS.items():
        t = tmap[tn]
        for ci in range(8):
            add_corner_pilaster(mb, t, ci, za, zb, w, proud, embed, 'mega_steel', tn + '_pilaster')


def build_blades(mb):
    # profile points are (radial along bisector, absolute z)
    # t3
    for ci in range(8):
        add_corner_blade(mb, T3, ci, 259.0,
                         [(-1.5, 259.0), (6.2, 259.0), (8.6, 264.5), (4.0, 275.0), (-1.5, 275.0)],
                         3.0, 'mega_steel', 't3_blade')
        add_corner_blade(mb, T4, ci, 344.4,
                         [(-1.4, 344.4), (5.6, 344.4), (7.8, 349.2), (3.4, 360.0), (-1.4, 360.0)],
                         2.8, 'mega_steel', 't4_blade')
        add_corner_blade(mb, T5, ci, 410.6,
                         [(-1.2, 410.6), (4.4, 410.6), (6.3, 415.0), (2.8, 426.0), (-1.2, 426.0)],
                         2.4, 'mega_steel', 't5_blade')
        add_corner_beacon(mb, T5, ci, 410.6, -0.6, 1.4, 0.6, 422.8, 426.8, 'neon_red', 't5_blade_beacon')


def add_corner_beacon(mb, t, ci, zc, b0, b1, hw, z0, z1, mat, tag):
    b, l = corner_bisector(t, ci)
    C = t.section2(zc)[ci]
    pts = [(b0, -hw), (b1, -hw), (b1, hw), (b0, hw)]
    bot = [(C[0] + b[0] * bb + l[0] * ll, C[1] + b[1] * bb + l[1] * ll, z0) for bb, ll in pts]
    top = [(C[0] + b[0] * bb + l[0] * ll, C[1] + b[1] * bb + l[1] * ll, z1) for bb, ll in pts]
    v, f = prism(bot, top)
    mb.emit(v, f, mat, 'flat', tag)


def build_buttresses(mb):
    """6 raking buttresses on tier1 (2 per main face front/back, 1 per side)."""
    for fi, lats in [(7, [-52.0, 52.0]), (3, [-52.0, 52.0]), (1, [-30.0, 30.0]), (5, [-30.0, 30.0])]:
        M, e, n, L = facet_frame(T1, fi, 10.0)
        # wall direction at top z=64
        Mt, et, nt, Lt = facet_frame(T1, fi, 64.0)
        for lat in lats:
            # base point: on plinth (z=4 -> inside plinth top 7), 11m outside wall
            px = M[0] + e[0] * lat + n[0] * 11.0
            py = M[1] + e[1] * lat + n[1] * 11.0
            p0 = (px, py, 4.0)
            # top: 2.2m inside wall plane at z=66
            qx = Mt[0] + et[0] * lat - nt[0] * 2.2
            qy = Mt[1] + et[1] * lat - nt[1] * 2.2
            p1 = (qx, qy, 66.0)
            add_beam(mb, p0, p1, 6.0, 4.2, (n[0], n[1], 0.0), 'mega_steel', 't1_buttress')
            # foot block on plinth
            cxm = M[0] + e[0] * lat + n[0] * 10.5
            cym = M[1] + e[1] * lat + n[1] * 10.5
            add_fbox(mb, (cxm, cym), e, n, -4.6, 4.6, -3.6, 3.8, 4.0, 8.6, 'mega_dark', 'buttress_foot')


def build_pipe_shafts(mb):
    # embeds: duct 2.6 / rib 1.1 / clamp 0.4 ; prouds: 3.4 / 4.2 / 5.2 (all >= 0.6 apart)
    # ---- tier2 facet 1 duct ----
    add_facet_panel(mb, T2, 1, 92.0, 159.0, 0.44, 0.56, 3.4, 2.6, 'mega_rust', 't2_duct')
    for u in (0.462, 0.538):
        add_facet_panel_m(mb, T2, 1, 94.0, 157.0, u, 1.8, 4.2, 1.1, 'mega_steel', 't2_duct_rib')
    for (za, zb) in [(112.0, 114.4), (130.0, 132.4), (150.0, 152.4)]:
        add_facet_panel(mb, T2, 1, za, zb, 0.432, 0.568, 5.2, 0.4, 'mega_steel', 't2_duct_clamp')
    # ---- tier3 facet 3 duct ----
    add_facet_panel(mb, T3, 3, 226.0, 257.0, 0.44, 0.56, 3.4, 2.6, 'mega_rust', 't3_duct')
    for u in (0.462, 0.538):
        add_facet_panel_m(mb, T3, 3, 228.0, 252.4, u, 1.8, 4.2, 1.1, 'mega_steel', 't3_duct_rib')
    for (za, zb) in [(232.0, 234.4), (246.0, 248.4)]:
        add_facet_panel(mb, T3, 3, za, zb, 0.432, 0.568, 5.2, 0.4, 'mega_steel', 't3_duct_clamp')
    # ---- tier4 facet 1 duct ----
    add_facet_panel(mb, T4, 1, 290.0, 343.0, 0.42, 0.58, 3.2, 2.6, 'mega_rust', 't4_duct')
    for u in (0.45, 0.55):
        add_facet_panel_m(mb, T4, 1, 292.0, 337.4, u, 1.7, 4.0, 1.1, 'mega_steel', 't4_duct_rib')
    for (za, zb) in [(300.0, 302.4), (323.0, 325.4)]:
        add_facet_panel(mb, T4, 1, za, zb, 0.412, 0.588, 4.9, 0.4, 'mega_steel', 't4_duct_clamp')

    # ---- terraced cylindrical pipe clusters ----
    def pipe_cluster(wall_tier, fi, z_lo, z_hi, radii, spacing, clamp_zs, tag):
        Mw, ew, nw, Lw = facet_frame(wall_tier, fi, z_lo + 3.0)
        cx = Mw[0] + nw[0] * 2.6
        cy = Mw[1] + nw[1] * 2.6
        k = len(radii)
        for i, r in enumerate(radii):
            off = (i - (k - 1) / 2.0) * spacing
            px = cx + ew[0] * off; py = cy + ew[1] * off
            v, f = cylinder((px, py, z_lo + 0.3 * i), (px, py, z_hi + 0.35 * i), r, r * 0.94, 14, 0.21 + 0.37 * i)
            mb.emit(v, f, 'mega_rust', 'auto', tag + '_pipe')
        for zc in clamp_zs:
            Mt, et, nt, Lt = facet_frame(wall_tier, fi, zc)
            p_wall = (Mt[0] - nt[0] * 1.4, Mt[1] - nt[1] * 1.4, zc)   # inside wall
            p_pipe = (cx, cy, zc)
            add_beam(mb, p_wall, p_pipe, 2.2, 2.0, (0.0, 0.0, 1.0), 'mega_steel', tag + '_clamp')

    # T1 terrace cluster against T2 facet 4 (NW chamfer)
    pipe_cluster(T2, 4, 83.2, 152.0, [2.2, 1.9, 1.9], 4.2, [96.0, 118.0, 140.0], 't1_pipes')
    # T3 terrace cluster against T4 facet 5
    pipe_cluster(T4, 5, 263.2, 326.0, [1.9, 1.7], 3.4, [282.0, 304.0], 't3_pipes')


# ---------- terrace helpers ----------

def terrace_pt(M, e, n, lat, rad):
    return (M[0] + e[0] * lat + n[0] * rad, M[1] + e[1] * lat + n[1] * rad)


def terrace_depth(U, fz, M, e, n, lat):
    """distance from lower-tier edge inward to the upper tier wall (n = inward)."""
    p = terrace_pt(M, e, n, lat, 0.0)
    zu = min(max(fz, U.z0), U.z1)
    d = ray_poly_dist(p, (n[0], n[1]), U.section2(zu))
    if d is None:
        raise AssertionError('terrace_depth: ray missed upper tier wall')
    return d


def terr_check(L, U, fz, fi, lat, depth, rad0, rad1, tag, margin_out=1.3, margin_in=1.2):
    """assert every item corner sits inside the lower roof and clear of the upper wall."""
    M, e, n, Lf = tframe(L, fi, fz)
    for (a, b) in [(lat - depth / 2, rad0), (lat + depth / 2, rad0),
                   (lat + depth / 2, rad1), (lat - depth / 2, rad1)]:
        p = terrace_pt(M, e, n, a, b)
        dd = poly_dist_inside(L.T, p)
        assert dd >= margin_in, '%s: outside lower roof by %.2f (lat %.1f rad %.1f fi %d)' % (tag, dd, a, b, fi)
    zu = min(max(fz, U.z0), U.z1)
    Us = U.section2(zu)
    for a in (lat - depth / 2, lat + depth / 2):
        p = terrace_pt(M, e, n, a, rad1)
        du = poly_dist_inside(Us, p)
        assert du <= -margin_out, '%s: hits upper wall (clear %.2f) at lat %.1f rad %.1f fi %d' % (tag, du, a, rad1, fi)
    return M, e, n, Lf


def titem(mb, L, U, fz, fi, lat, depth, rad0, rad_depth, z0, z1, mat, tag):
    M, e, n, Lf = terr_check(L, U, fz, fi, lat, depth, rad0, rad0 + rad_depth, tag)
    add_fbox(mb, M, e, n, lat - depth / 2, lat + depth / 2, rad0, rad0 + rad_depth, z0, z1, mat, tag)


def ttree(mb, M, e, n, lat, rad, z_host_top, big=1.0, tag='tree'):
    x, y = terrace_pt(M, e, n, lat, rad)
    zb = z_host_top - 1.3
    zt = zb + 4.6 * big
    add_cyl(mb, (x, y, zb), (x, y, zt), 0.55 * big, 0.38 * big, 8, 'mega_rust', 'auto', tag + '_trunk')
    cz = zt + 1.9 * big
    add_ellipsoid(mb, x, y, cz, 2.8 * big, 2.8 * big, 2.4 * big, 8, 3, 'mega_dark', tag + '_canopy')


def tbush(mb, M, e, n, lat, rad, z_host_top, big=1.0, tag='bush'):
    x, y = terrace_pt(M, e, n, lat, rad)
    rz = 1.55 * big
    cz = z_host_top + rz - 0.85 * big
    add_ellipsoid(mb, x, y, cz, 2.0 * big, 2.0 * big, rz, 8, 3, 'mega_dark', tag)


def tplanter(mb, L, U, fz, fi, lat, rad0, rad_depth, depth, top=2.2, mat='mega_dark', tag='planter'):
    M, e, n, Lf = terr_check(L, U, fz, fi, lat, depth, rad0, rad0 + rad_depth, tag)
    z0 = fz - 1.0
    z1 = fz + top
    add_fbox(mb, M, e, n, lat - depth / 2, lat + depth / 2, rad0, rad0 + rad_depth, z0, z1, mat, tag)
    # glowing cyan strip embedded in planter top
    add_fbox(mb, M, e, n, lat - depth / 2 + 1.2, lat + depth / 2 - 1.2,
             rad0 + rad_depth * 0.42, rad0 + rad_depth * 0.42 + 1.1, z1 - 0.60, z1 + 0.78, 'neon_cyan', tag + '_glow')
    return M, e, n, z1


def thvac(mb, L, U, fz, fi, lat, rad0, depth, rad_depth, tall=5.4, tag='hvac'):
    M, e, n, Lf = tframe(L, fi, fz)
    # clamp depth to the terrace at both ends of the unit
    dmin = min(terrace_depth(U, fz, M, e, n, lat - depth / 2), terrace_depth(U, fz, M, e, n, lat + depth / 2))
    rd = min(rad_depth, dmin - rad0 - 1.5)
    assert rd >= 3.6, '%s: hvac depth %.2f (dmin %.2f) lat %.1f fi %d' % (tag, rd, dmin, lat, fi)
    terr_check(L, U, fz, fi, lat, depth, rad0, rad0 + rd, tag)
    x, y = terrace_pt(M, e, n, lat, rad0 + rd / 2.0)
    z0 = fz - 1.0
    z1 = fz + tall - 1.0
    add_fbox(mb, M, e, n, lat - depth / 2, lat + depth / 2, rad0, rad0 + rd, z0, z1, 'mega_steel', tag + '_box')
    add_cyl(mb, (x, y, z1 - 0.9), (x, y, z1 + 1.1), 2.5, 2.3, 12, 'mega_dark', 'auto', tag + '_fan')
    add_fbox(mb, M, e, n, lat - depth / 2 + 1.6, lat + depth / 2 - 1.6,
             rad0 + rd - 0.7, rad0 + rd + 0.9, z1 - 2.4, z1 - 1.3, 'neon_amber', tag + '_lamp')


def ttank(mb, L, U, fz, fi, lat, r, h, tag, lamp_mat='neon_amber'):
    M, e, n, Lf = tframe(L, fi, fz)
    dmin = min(terrace_depth(U, fz, M, e, n, lat - r), terrace_depth(U, fz, M, e, n, lat + r))
    rad = min(r + 3.6, dmin - r - 1.6)
    assert rad >= r + 1.2, '%s: tank rad %.2f dmin %.2f' % (tag, rad, dmin)
    terr_check(L, U, fz, fi, lat, 2 * r, rad - r * 0.85, rad + r * 0.85, tag, margin_out=1.1)
    tx, ty = terrace_pt(M, e, n, lat, rad)
    add_cyl(mb, (tx, ty, fz - 1.0), (tx, ty, fz + h - 1.0), r, r, 14, 'mega_rust', 'auto', tag + '_tank')
    add_cyl(mb, (tx, ty, fz + h - 2.0), (tx, ty, fz + h + 0.8), r * 0.42, r * 0.35, 10, 'mega_dark', 'auto', tag + '_cap')
    add_fbox(mb, M, e, n, lat - 1.5, lat + 1.5, rad + r - 0.8, rad + r + 0.9, fz + h * 0.5, fz + h * 0.5 + 1.3, lamp_mat, tag + '_lamp')
    return M, e, n


# ---------- terraces ----------

def build_t1_terrace(mb):
    fz = 84.0
    add_tier_ring(mb, T1, 81.4, 86.6, 1.0, 1.3, 'mega_steel', 't1_parapet')
    # front garden: two planters flanking the main axis
    for side, lat in [('L', -42.0), ('R', 42.0)]:
        M, e, n, ztop = tplanter(mb, T1, T2, fz, 7, lat, 4.2, 5.2, 26.0, 2.2, 'mega_dark', 't1_planter_' + side)
        ttree(mb, M, e, n, lat - 7.5, 7.0, ztop, 1.0, 't1_tree')
        ttree(mb, M, e, n, lat + 7.5, 7.0, ztop, 0.92, 't1_tree')
        tbush(mb, M, e, n, lat - 11.0, 6.0, ztop, 0.8, 't1_bush')
        tbush(mb, M, e, n, lat, 5.8, ztop, 0.72, 't1_bush')
        tbush(mb, M, e, n, lat + 11.0, 6.0, ztop, 0.85, 't1_bush')
    # front walkway glow strip
    titem(mb, T1, T2, fz, 7, 0.0, 50.0, 11.8, 1.1, fz - 0.8, fz + 0.8, 'neon_cyan', 't1_walkway')
    # back garden: two planters
    for side, lat in [('L', -42.0), ('R', 42.0)]:
        M, e, n, ztop = tplanter(mb, T1, T2, fz, 3, lat, 4.2, 4.8, 20.0, 2.0, 'mega_dark', 't1_planter_b' + side)
        ttree(mb, M, e, n, lat - 5.0, 6.6, ztop, 0.95, 't1_tree_b')
        ttree(mb, M, e, n, lat + 5.0, 6.6, ztop, 0.9, 't1_tree_b')
        tbush(mb, M, e, n, lat - 8.6, 5.7, ztop, 0.75, 't1_bush_b')
        tbush(mb, M, e, n, lat + 8.6, 5.7, ztop, 0.8, 't1_bush_b')
    # HVAC units on the four side positions
    for fi, lats in [(1, [-18.0, 42.0]), (5, [-18.0, 42.0])]:
        for lat in lats:
            thvac(mb, T1, T2, fz, fi, lat, 4.4, 11.0, 7.0, 5.4, 't1_hvac')


def build_t2_terrace(mb):
    fz = 170.0
    add_tier_ring(mb, T2, 167.4, 172.6, 1.0, 1.3, 'mega_steel', 't2_parapet')
    # ===== cantilevered hangar deck on front facet 7 (outward frame) =====
    M, e, n, Lf = facet_frame(T2, 7, fz)
    deck_pts = [(-26.0, -9.0), (26.0, -9.0), (26.0, 32.0), (18.0, 40.0), (-18.0, 40.0), (-26.0, 32.0)]
    dz0, dz1 = 166.2, 170.8
    add_fprism(mb, M, e, n, deck_pts, dz0, dz1, 'mega_steel', 'flat', 't2_hangar_deck')
    # deck front neon edge + landing lights
    add_fbox(mb, M, e, n, -17.0, 17.0, 38.6, 41.0, dz1 - 0.9, dz1 + 0.8, 'neon_cyan', 't2_hangar_edge')
    for lat in (-21.5, -15.0, 15.0, 21.5):
        add_fbox(mb, M, e, n, lat - 0.7, lat + 0.7, 35.2, 36.7, dz1 - 0.8, dz1 + 0.7, 'neon_amber', 't2_deck_light')
    # hangar shed
    shed_pts = [(-18.0, 6.0), (18.0, 6.0), (18.0, 28.0), (14.0, 36.0), (-14.0, 36.0), (-18.0, 28.0)]
    add_fprism(mb, M, e, n, shed_pts, 169.4, 184.5, 'mega_hull', 'flat', 't2_hangar_shed')
    # tapered overhanging roof slab z 182.6 .. 185.6
    rb2 = offset_poly(shed_pts, 1.5)
    rt2 = offset_poly(shed_pts, 0.7)
    rb = [(M[0] + e[0] * a + n[0] * b, M[1] + e[1] * a + n[1] * b, 182.6) for a, b in rb2]
    rt = [(M[0] + e[0] * a + n[0] * b, M[1] + e[1] * a + n[1] * b, 185.6) for a, b in rt2]
    v, f = prism(rb, rt)
    mb.emit(v, f, 'mega_steel', 'flat', 't2_hangar_roof')
    # roof neon edge strips
    for sgn in (-1.0, 1.0):
        a0, a1 = sorted((sgn * 16.4, sgn * 18.2))
        add_fbox(mb, M, e, n, a0, a1, 10.0, 26.0, 184.9, 186.4, 'neon_amber', 't2_roof_neon')
    # door (mega_windows) + amber jambs/lintel
    add_fbox(mb, M, e, n, -11.0, 11.0, 35.0, 37.0, 169.9, 179.6, 'mega_windows', 't2_hangar_door')
    for sgn in (-1.0, 1.0):
        a0, a1 = sorted((sgn * 10.4, sgn * 12.6))
        add_fbox(mb, M, e, n, a0, a1, 34.4, 37.6, 169.2, 181.8, 'neon_amber', 't2_door_jamb')
    add_fbox(mb, M, e, n, -13.6, 13.6, 33.8, 38.2, 178.6, 181.2, 'neon_amber', 't2_door_lintel')
    # control cab on roof + cap + mast + beacon
    add_fbox(mb, M, e, n, -13.0, -5.0, 12.0, 18.0, 184.6, 192.4, 'mega_glass', 't2_cab')
    add_fbox(mb, M, e, n, -14.2, -3.8, 10.8, 19.2, 191.6, 193.0, 'mega_trim', 't2_cab_cap')
    cabx, caby = terrace_pt(M, e, n, -9.0, 15.0)
    add_cyl(mb, (cabx, caby, 192.2), (cabx, caby, 202.6), 0.4, 0.22, 8, 'mega_steel', 'auto', 't2_cab_mast')
    add_box(mb, cabx - 0.8, cabx + 0.8, caby - 0.8, caby + 0.8, 201.8, 204.2, 'neon_red', 't2_cab_beacon')
    # exhaust stacks on hangar roof
    for (lx, rx, rr) in [(8.0, 10.0, 1.25), (11.0, 22.0, 1.05)]:
        sx, sy = terrace_pt(M, e, n, lx, rx)
        add_cyl(mb, (sx, sy, 184.4), (sx, sy, 190.2), rr, rr * 0.86, 12, 'mega_rust', 'auto', 't2_stack')
    # diagonal support struts + deck ribs
    for lat in (-19.0, 19.0):
        Mw, ew, nw, _ = facet_frame(T2, 7, 140.0)
        p0 = (Mw[0] + ew[0] * lat - nw[0] * 1.5, Mw[1] + ew[1] * lat - nw[1] * 1.5, 138.0)
        px, py = terrace_pt(M, e, n, lat, 25.0)
        add_beam(mb, p0, (px, py, 167.6), 3.4, 2.6, (n[0], n[1], 0.0), 'mega_steel', 't2_hangar_strut')
        add_fbox(mb, M, e, n, lat - 2.2, lat + 2.2, 22.0, 28.0, 165.0, 167.4, 'mega_steel', 't2_deck_rib')

    # ===== front planters flanking the hangar (inward) =====
    for side, lat in [('L', -56.0), ('R', 56.0)]:
        Mf, ef, nf, ztop = tplanter(mb, T2, T3, fz, 7, lat, 4.2, 4.6, 18.0, 2.0, 'mega_dark', 't2_planter_' + side)
        ttree(mb, Mf, ef, nf, lat - 5.0, 6.7, ztop, 0.92, 't2_tree')
        ttree(mb, Mf, ef, nf, lat + 5.0, 6.7, ztop, 0.88, 't2_tree')
        tbush(mb, Mf, ef, nf, lat - 8.2, 5.8, ztop, 0.76, 't2_bush')
        tbush(mb, Mf, ef, nf, lat + 8.2, 5.8, ztop, 0.8, 't2_bush')
    # ===== back garden planters =====
    for side, lat, dep in [('A', -38.0, 24.0), ('B', 66.0, 15.0)]:
        Mb, eb, nb, ztop = tplanter(mb, T2, T3, fz, 3, lat, 4.2, 4.5, dep, 2.0, 'mega_dark', 't2_planter_b' + side)
        ttree(mb, Mb, eb, nb, lat - dep * 0.24, 6.6, ztop, 0.92, 't2_tree_b')
        ttree(mb, Mb, eb, nb, lat + dep * 0.24, 6.6, ztop, 0.86, 't2_tree_b')
        tbush(mb, Mb, eb, nb, lat, 5.7, ztop, 0.72, 't2_bush_b')
        tbush(mb, Mb, eb, nb, lat - dep * 0.36, 5.7, ztop, 0.68, 't2_bush_b')
        tbush(mb, Mb, eb, nb, lat + dep * 0.36, 5.7, ztop, 0.7, 't2_bush_b')
    # ===== side HVAC (facet 5) & storage tanks (facet 1) =====
    thvac(mb, T2, T3, fz, 5, -34.0, 4.4, 11.0, 7.2, 5.4, 't2_hvac_a')
    thvac(mb, T2, T3, fz, 5, -4.0, 4.4, 10.0, 7.2, 5.2, 't2_hvac_b')
    ttank(mb, T2, T3, fz, 1, 0.0, 4.0, 11.5, 't2_tank_a', 'neon_amber')
    ttank(mb, T2, T3, fz, 1, 44.0, 3.4, 10.0, 't2_tank_b', 'neon_cyan')


def build_t3_terrace(mb):
    fz = 264.0
    add_tier_ring(mb, T3, 261.4, 266.6, 1.0, 1.3, 'mega_steel', 't3_parapet')
    # ===== helipad platform on back facet 3 (outward frame) =====
    M, e, n, Lf = facet_frame(T3, 3, fz)
    plat_pts = [(-20.0, -8.0), (20.0, -8.0), (20.0, 23.0), (13.0, 30.0), (-13.0, 30.0), (-20.0, 23.0)]
    add_fprism(mb, M, e, n, plat_pts, 261.6, 265.6, 'mega_steel', 'flat', 't3_helipad_plat')
    pcx, pcy = terrace_pt(M, e, n, 0.0, 11.0)
    v, f = circ_prism(pcx, pcy, 264.9, 266.9, 15.5, 15.5, 32, 0.13)
    mb.emit(v, f, 'mega_dark', 'auto', 't3_pad')
    add_circ_ring(mb, pcx, pcy, 266.0, 267.6, 14.9, 13.7, 32, 'neon_amber', 't3_pad_ring', phase=0.13)
    for sgn in (-1.0, 1.0):
        add_fbox(mb, M, e, n, sgn * 3.0 - 0.8, sgn * 3.0 + 0.8, 6.5, 15.5, 266.1, 267.9, 'neon_cyan', 't3_pad_H')
    add_fbox(mb, M, e, n, -4.4, 4.4, 10.2, 11.8, 265.5, 268.5, 'neon_cyan', 't3_pad_H2')
    for k in range(8):
        ang = 0.13 + TAU * (k + 0.5) / 8.0
        lx = pcx + 12.6 * math.cos(ang); ly = pcy + 12.6 * math.sin(ang)
        add_box(mb, lx - 0.65, lx + 0.65, ly - 0.65, ly + 0.65, 265.8, 267.5, 'neon_red', 't3_pad_light')
    for lat in (-13.0, 13.0):
        Mw, ew, nw, _ = facet_frame(T3, 3, 240.0)
        p0 = (Mw[0] + ew[0] * lat - nw[0] * 1.5, Mw[1] + ew[1] * lat - nw[1] * 1.5, 237.5)
        px, py = terrace_pt(M, e, n, lat, 21.0)
        add_beam(mb, p0, (px, py, 262.8), 3.2, 2.6, (n[0], n[1], 0.0), 'mega_steel', 't3_pad_strut')

    # ===== greenhouse dome on front facet 7 (right, lat +52) =====
    M7, e7, n7, L7 = tframe(T3, 7, fz)
    gr = 7.4
    lat_g = 52.0
    dmin_g = min(terrace_depth(T4, fz, M7, e7, n7, lat_g + dx) for dx in (-gr - 1.0, 0.0, gr + 1.0))
    g_rad = min(10.5, dmin_g - 1.3 - (gr + 0.6))
    assert g_rad >= gr + 1.2, 't3 greenhouse g_rad %.2f dmin %.2f' % (g_rad, dmin_g)
    # verify circle clears the upper wall and lower roof
    for k in range(16):
        a = TAU * k / 16
        p = terrace_pt(M7, e7, n7, lat_g + (gr + 0.8) * math.cos(a), g_rad + (gr + 0.8) * math.sin(a))
        assert poly_dist_inside(T4.section2(fz), p) <= -1.2, 'greenhouse hits T4 wall'
        assert poly_dist_inside(T3.T, p) >= 1.0, 'greenhouse outside T3 roof'
    gx, gy = terrace_pt(M7, e7, n7, lat_g, g_rad)
    v, f = circ_prism(gx, gy, 262.6, 265.4, gr + 0.5, gr + 0.3, 20, 0.2)
    mb.emit(v, f, 'mega_steel', 'auto', 't3_green_base')
    add_dome(mb, gx, gy, 264.7, gr - 0.4, 8.0, 20, 4, 'mega_glass', 't3_green_dome')
    add_circ_ring(mb, gx, gy, 263.6, 264.8, gr + 1.8, gr - 0.8, 20, 'neon_cyan', 't3_green_ring', phase=0.2)

    # ===== front-left garden planter =====
    M2, e2, n2, ztop = tplanter(mb, T3, T4, fz, 7, -48.0, 4.0, 4.4, 16.0, 1.9, 'mega_dark', 't3_planter')
    ttree(mb, M2, e2, n2, -52.4, 6.2, ztop, 0.86, 't3_tree')
    ttree(mb, M2, e2, n2, -43.6, 6.2, ztop, 0.8, 't3_tree')
    tbush(mb, M2, e2, n2, -55.0, 5.4, ztop, 0.66, 't3_bush')
    tbush(mb, M2, e2, n2, -48.0, 5.4, ztop, 0.62, 't3_bush')
    tbush(mb, M2, e2, n2, -41.0, 5.4, ztop, 0.68, 't3_bush')
    # front walkway glow strip between planter and greenhouse
    titem(mb, T3, T4, fz, 7, 6.0, 24.0, 8.3, 1.1, fz - 0.8, fz + 0.8, 'neon_cyan', 't3_walkway')
    # ===== back planters either side of the helipad platform =====
    for side, lat, dep in [('A', 44.0, 15.0), ('B', -48.0, 15.0)]:
        Mb, eb, nb, ztop = tplanter(mb, T3, T4, fz, 3, lat, 4.0, 4.4, dep, 1.9, 'mega_dark', 't3_planter_b' + side)
        ttree(mb, Mb, eb, nb, lat - 3.6, 6.1, ztop, 0.8, 't3_tree_b')
        ttree(mb, Mb, eb, nb, lat + 3.6, 6.1, ztop, 0.78, 't3_tree_b')
        tbush(mb, Mb, eb, nb, lat - 6.0, 5.3, ztop, 0.64, 't3_bush_b')
        tbush(mb, Mb, eb, nb, lat, 5.3, ztop, 0.62, 't3_bush_b')
        tbush(mb, Mb, eb, nb, lat + 6.0, 5.3, ztop, 0.66, 't3_bush_b')
    # HVAC on facet 1 only (facet 5 hosts the pipe riser)
    thvac(mb, T3, T4, fz, 1, 6.0, 4.2, 10.0, 6.2, 5.0, 't3_hvac')


def build_t4_terrace(mb):
    fz = 348.0
    add_tier_ring(mb, T4, 345.4, 350.6, 1.0, 1.3, 'mega_steel', 't4_parapet')
    # front planters x2 with trees
    for side, lat in [('L', -30.0), ('R', 30.0)]:
        M, e, n, ztop = tplanter(mb, T4, T5, fz, 7, lat, 4.0, 4.4, 15.0, 1.8, 'mega_dark', 't4_planter_' + side)
        ttree(mb, M, e, n, lat - 3.6, 6.2, ztop, 0.82, 't4_tree')
        ttree(mb, M, e, n, lat + 3.6, 6.2, ztop, 0.8, 't4_tree')
        tbush(mb, M, e, n, lat - 6.2, 5.5, ztop, 0.66, 't4_bush')
        tbush(mb, M, e, n, lat, 5.4, ztop, 0.62, 't4_bush')
        tbush(mb, M, e, n, lat + 6.2, 5.5, ztop, 0.68, 't4_bush')
    # water tanks on back facet 3
    ttank(mb, T4, T5, fz, 3, -24.0, 3.6, 9.8, 't4_tank_a', 'neon_cyan')
    ttank(mb, T4, T5, fz, 3, 24.0, 3.6, 9.8, 't4_tank_b', 'neon_amber')
    # HVAC on sides
    thvac(mb, T4, T5, fz, 1, 0.0, 4.0, 10.0, 6.2, 4.8, 't4_hvac_a')
    thvac(mb, T4, T5, fz, 5, 0.0, 4.0, 10.0, 6.2, 4.8, 't4_hvac_b')


def build_t5_terrace(mb):
    fz = 414.0
    add_tier_ring(mb, T5, 411.4, 416.6, 1.0, 1.4, 'mega_steel', 't5_parapet')
    R_DRUM = 31.0
    def chk(M, e, n, lat, depth, rad0, rad1, tag):
        for a in (lat - depth / 2, lat + depth / 2):
            for b in (rad0, rad1):
                p = terrace_pt(M, e, n, a, b)
                assert poly_dist_inside(T5.T, p) >= 1.2, tag + ' outside T5 roof'
                assert math.hypot(p[0], p[1]) >= R_DRUM + 1.5, '%s vs crown drum %.2f' % (tag, math.hypot(p[0], p[1]))
    for fi in (7, 3):
        M, e, n, Lf = tframe(T5, fi, fz)
        chk(M, e, n, 0.0, 12.0, 2.6, 6.2, 't5_planter')
        ztop = 415.6
        add_fbox(mb, M, e, n, -6.0, 6.0, 2.6, 6.2, 413.0, ztop, 'mega_dark', 't5_planter')
        add_fbox(mb, M, e, n, -4.8, 4.8, 3.95, 5.05, ztop - 0.75, ztop + 0.65, 'neon_cyan', 't5_planter_glow')
        ttree(mb, M, e, n, 0.0, 4.5, ztop, 0.62, 't5_tree')
        tbush(mb, M, e, n, -4.2, 4.3, ztop, 0.6, 't5_bush')
        tbush(mb, M, e, n, 4.2, 4.3, ztop, 0.62, 't5_bush')
    for fi in (1, 5):
        M, e, n, Lf = tframe(T5, fi, fz)
        chk(M, e, n, 0.0, 9.0, 2.6, 6.0, 't5_hvac')
        x, y = terrace_pt(M, e, n, 0.0, 4.3)
        add_fbox(mb, M, e, n, -4.5, 4.5, 2.6, 6.0, 413.0, 416.8, 'mega_steel', 't5_hvac_box')
        add_cyl(mb, (x, y, 415.9), (x, y, 417.9), 2.5, 2.3, 12, 'mega_dark', 'auto', 't5_hvac_fan')
        add_fbox(mb, M, e, n, -2.9, 2.9, 5.3, 6.9, 414.4, 415.5, 'neon_amber', 't5_hvac_lamp')


def build_crown(mb):
    # ---- drum: 32-gon tapered tower r 32 -> 26, z 410 -> 434 ----
    NS = 32
    PH = math.pi / NS            # phase so facet centres sit at 11.25 deg offsets
    def r_drum(z):
        return 32.0 + (26.0 - 32.0) * (z - 410.0) / 24.0
    v, f = circ_prism(0.0, 0.0, 410.0, 434.0, 32.0, 26.0, NS, PH)
    mb.emit(v, f, 'mega_dark', 'auto', 'crown_drum')
    # ---- mega_windows ring on drum z 414..426 ----
    add_conf_ring(mb, 0.0, 0.0, 414.0, 426.0, r_drum(414.0), r_drum(426.0), 1.1, 1.6, NS, PH, 'mega_windows', 'crown_windows')
    # ---- lower amber ring z 414.8..417.6 (outer +2.0) ----
    add_conf_ring(mb, 0.0, 0.0, 414.8, 417.6, r_drum(414.8), r_drum(417.6), 2.0, 0.8, NS, PH, 'neon_amber', 'crown_ring_lo')
    # ---- upper cyan ring z 429.0..432.4 (outer +1.8) ----
    add_conf_ring(mb, 0.0, 0.0, 429.0, 432.4, r_drum(429.0), r_drum(432.4), 1.8, 1.0, NS, PH, 'neon_cyan', 'crown_ring_hi')
    # ---- 16 vertical ribs ----
    for k in range(16):
        theta = PH + TAU * (k + 0.5) / 16.0
        z0, z1 = 411.6, 433.0
        c, s = math.cos(theta), math.sin(theta)
        tx, ty = -s, c
        def rloop(z):
            rr = r_drum(z)
            out = []
            for (dr, dt) in [(-1.0, -0.95), (2.8, -0.95), (2.8, 0.95), (-1.0, 0.95)]:
                out.append(((rr + dr) * c + tx * dt, (rr + dr) * s + ty * dt, z))
            return out
        v, f = prism(rloop(z0), rloop(z1))
        mb.emit(v, f, 'mega_steel', 'auto', 'crown_rib')
    # ---- 8 crown blades: radial-vertical fins z 427..451 ----
    for k in range(8):
        theta = TAU * (k + 0.5) / 8.0
        prof = [(22.0, 427.0), (33.0, 427.0), (38.0, 435.0), (33.0, 451.0), (22.0, 445.0)]
        c, s = math.cos(theta), math.sin(theta)
        # tangential extrusion centred at angle theta
        tx, ty = -s, c
        thick = 2.6
        def P(a, z):
            return (a * c, a * s, z)
        front = [P(a, z) for a, z in prof]
        # shift +/- thick/2 along tangent
        f_lo = [(p[0] - tx * thick / 2, p[1] - ty * thick / 2, p[2]) for p in front]
        f_hi = [(p[0] + tx * thick / 2, p[1] + ty * thick / 2, p[2]) for p in front]
        vb, fb = prism(f_lo, f_hi)
        mb.emit(vb, fb, 'mega_steel', 'auto', 'crown_blade')

    # ---- holo frame (front -Y) ----
    for sgn in (-1.0, 1.0):
        x0, x1 = sorted((sgn * 20.0, sgn * 24.0))
        add_box(mb, x0, x1, -34.0, -30.0, 413.0, 453.8, 'mega_steel', 'holo_pylon')
        # cyan neon trim on pylon front: y -35.4..-33.2 (proud 1.4, embed 0.8), x 20.6..23.4
        nx0, nx1 = sorted((sgn * 20.6, sgn * 23.4))
        add_box(mb, nx0, nx1, -35.4, -33.2, 414.2, 452.6, 'neon_cyan', 'holo_neon')
    # top bar & bottom bar: y -32.5..-28.5
    add_box(mb, -26.0, 26.0, -32.5, -28.5, 448.0, 453.0, 'mega_steel', 'holo_bar_top')
    add_box(mb, -26.0, 26.0, -32.5, -28.5, 419.0, 423.0, 'mega_steel', 'holo_bar_bot')
    # screen: x -19..19, y -31.0..-27.6, z 421.6..449.4
    add_box(mb, -19.0, 19.0, -31.0, -27.6, 421.6, 449.4, 'mega_windows', 'holo_screen')
    # top bar cyan strip: x -19.5..19.5, y -33.5..-31.9, z 449.8..452.0
    add_box(mb, -19.5, 19.5, -33.5, -31.9, 449.8, 452.0, 'neon_cyan', 'holo_top_neon')

    # ---- crown corner beacons on drum top ----
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        bx = 22.0 * math.cos(ang); by = 22.0 * math.sin(ang)
        add_box(mb, bx - 0.9, bx + 0.9, by - 0.9, by + 0.9, 433.0, 436.6, 'neon_red', 'crown_beacon')

    # ---- two antenna masts ----
    # mast A: (10, 4), z 429 -> 500 (66 m above crown), r 2.0 -> 0.55
    v, f = cylinder((10.0, 4.0, 429.0), (10.0, 4.0, 500.0), 2.0, 0.55, 12, 0.23)
    mb.emit(v, f, 'mega_steel', 'auto', 'mast_a')
    for (z, ln) in [(464.0, 12.0), (482.0, 9.0), (495.0, 6.0)]:
        add_box(mb, 10.0 - ln / 2, 10.0 + ln / 2, 4.0 - 1.0, 4.0 + 1.0, z - 1.0, z + 1.0, 'mega_steel', 'mast_a_arm')
    for (z, ln) in [(464.0, 12.0), (482.0, 9.0)]:
        for sgn in (-1.0, 1.0):
            ex = 10.0 + sgn * (ln / 2)
            add_box(mb, ex - 0.9, ex + 0.9, 4.0 - 1.6, 4.0 + 1.6, z - 2.0, z + 2.0, 'neon_red', 'mast_a_beacon')
    add_box(mb, 10.0 - 1.4, 10.0 + 1.4, 4.0 - 1.4, 4.0 + 1.4, 498.6, 501.4, 'neon_red', 'mast_a_top')
    # mast B: (-11, -3), z 428 -> 520 (86 m above crown), r 2.1 -> 0.5
    v, f = cylinder((-11.0, -3.0, 428.0), (-11.0, -3.0, 520.0), 2.1, 0.5, 12, 0.61)
    mb.emit(v, f, 'mega_steel', 'auto', 'mast_b')
    for (z, ln) in [(470.0, 13.0), (491.0, 10.0), (508.0, 6.5)]:
        add_box(mb, -11.0 - ln / 2, -11.0 + ln / 2, -3.0 - 1.0, -3.0 + 1.0, z - 1.0, z + 1.0, 'mega_steel', 'mast_b_arm')
    for (z, ln) in [(470.0, 13.0), (491.0, 10.0)]:
        for sgn in (-1.0, 1.0):
            ex = -11.0 + sgn * (ln / 2)
            add_box(mb, ex - 0.9, ex + 0.9, -3.0 - 1.6, -3.0 + 1.6, z - 2.0, z + 2.0, 'neon_red', 'mast_b_beacon')
    add_box(mb, -11.0 - 1.4, -11.0 + 1.4, -3.0 - 1.4, -3.0 + 1.4, 518.6, 521.4, 'neon_red', 'mast_b_top')
    # mast struts: from drum top region to mast
    for (mx, my, zt, sgn) in [(10.0, 4.0, 452.0, 1.0), (10.0, 4.0, 452.0, -1.0),
                              (-11.0, -3.0, 456.0, 1.0), (-11.0, -3.0, 456.0, -1.0)]:
        if mx > 0:
            p0 = (24.0, 4.0 + sgn * 9.0, 431.4)
        else:
            p0 = (-22.0, -3.0 - sgn * 9.0, 430.6)
        p1 = (mx, my, zt)
        add_beam(mb, p0, p1, 0.9, 0.9, (0.0, 0.0, 1.0), 'mega_steel', 'mast_strut')


def build_bridge(mb, t, fi, z_mid, tag):
    """Broken elevated bridge stub: embedded deck + 3 staggered broken slabs + truss
    side walls + underside beams + rebar stubs + amber hazard strip."""
    half_w = 10.0
    dz0, dz1 = z_mid - 3.25, z_mid + 3.25
    M, e, n, L = facet_frame(t, fi, z_mid)
    # main deck convex hexagon
    deck = [(-half_w, -3.0), (half_w, -3.0), (half_w, 18.0), (8.5, 22.0), (-9.0, 22.0), (-half_w, 18.0)]
    add_fprism(mb, M, e, n, deck, dz0, dz1, 'mega_hull', 'flat', tag + '_deck')
    # 3 broken finger slabs (z shifted +0.6)
    fingers = [(-9.0, -4.0, 16.0, 30.0), (-2.4, 2.4, 16.0, 24.5), (4.0, 9.0, 16.0, 27.5)]
    for (a0, a1, r0, r1) in fingers:
        add_fbox(mb, M, e, n, a0, a1, r0, r1, dz0 + 0.6, dz1 + 0.6, 'mega_hull', tag + '_finger')
    # truss side walls rad 0.8..17, z dz1-1.6 .. dz1+3.2, lat half_w-2.4..half_w-0.8
    for sgn in (-1.0, 1.0):
        a0, a1 = sorted((sgn * 7.0, sgn * 8.4))
        add_fbox(mb, M, e, n, a0, a1, 0.8, 17.0, dz1 - 1.6, dz1 + 3.2, 'mega_steel', tag + '_truss')
    # underside beams lat +-6..8, rad -2..20, z dz0-1.7 .. dz0+0.6
    for sgn in (-1.0, 1.0):
        a0, a1 = sorted((sgn * 6.0, sgn * 8.0))
        add_fbox(mb, M, e, n, a0, a1, -2.0, 20.0, dz0 - 1.7, dz0 + 0.6, 'mega_steel', tag + '_under')
    # rebar / beam stubs sticking out of fingers
    stubs = [(-7.2, -6.4, 24.0, 36.0, 168.2), (-5.9, -5.1, 26.0, 33.5, 169.4),
             (-0.9, -0.1, 20.0, 32.0, 168.4), (5.4, 6.2, 23.0, 35.0, 169.0)]
    for (a0, a1, r0, r1, zz) in stubs:
        lz0 = dz0 + (zz - 166.2)
        add_fbox(mb, M, e, n, a0, a1, r0, r1, lz0, lz0 + 1.0, 'mega_dark', tag + '_rebar')
    # amber hazard strip on deck top near wall: lat -8..8, rad 3.0..4.8, z dz1-0.8 .. dz1+1.4
    add_fbox(mb, M, e, n, -6.0, 6.0, 3.0, 4.8, dz1 - 0.8, dz1 + 1.4, 'neon_amber', tag + '_hazard')
    # amber chevron at broken end of main deck? small strip rad 16.4..17.8 lat -7..7
    add_fbox(mb, M, e, n, -7.0, 7.0, 15.2, 16.6, dz1 - 0.8, dz1 + 1.2, 'neon_amber', tag + '_hazard2')


def build_extra_tech(mb):
    """A few crown/corner tech details: comm dishes on tier4 & tier2 roof edges."""
    # 2 small dish antennas on T4 top terrace (back corners): pole + tilted dish (cone-ish)
    for fi, lat in [(3, -47.0), (3, 47.0)]:
        M, e, n, _ = tframe(T4, 3, 348.0)
        dmax = terrace_depth(T5, 348.0, M, e, n, lat)
        rad = min(6.0, dmax - 3.2)
        if rad < 2.4:
            continue
        dx, dy = terrace_pt(M, e, n, lat, rad)
        add_cyl(mb, (dx, dy, 347.0), (dx, dy, 354.2), 0.45, 0.35, 8, 'mega_steel', 'auto', 'dish_pole')
        # dish: short wide cylinder tilted? use circ_prism vertical disc: r 2.4 -> 2.0, z 353.4..355.0
        v, f = circ_prism(dx, dy, 353.2, 354.9, 2.2, 2.6, 12, 0.4)
        mb.emit(v, f, 'mega_hull', 'auto', 'dish')
        add_box(mb, dx - 0.5, dx + 0.5, dy - 0.5, dy + 0.5, 354.0, 356.0, 'neon_red', 'dish_tip')


def build_all():
    mb = MB()
    build_plinth(mb)
    build_tiers(mb)
    build_bands(mb)
    build_mid_decks(mb)
    build_strips_and_vneon(mb)
    build_pilasters(mb)
    build_blades(mb)
    build_buttresses(mb)
    build_pipe_shafts(mb)
    build_t1_terrace(mb)
    build_t2_terrace(mb)
    build_t3_terrace(mb)
    build_t4_terrace(mb)
    build_t5_terrace(mb)
    build_crown(mb)
    build_bridge(mb, T2, 5, 146.0, 'bridge_a')
    build_bridge(mb, T3, 1, 236.0, 'bridge_b')
    build_extra_tech(mb)
    return mb


# ----------------------------------------------------------------------------
# dry-run checks
# ----------------------------------------------------------------------------

def bbox(mb):
    xs = [p[0] for p in mb.verts]; ys = [p[1] for p in mb.verts]; zs = [p[2] for p in mb.verts]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def check_tier_fit(mb):
    """upper tier bottom section must be strictly inside lower tier top section."""
    pairs = [(T1, T2), (T2, T3), (T3, T4), (T4, T5)]
    for L, U in pairs:
        S = U.section2(L.z1)          # upper tier at lower top height
        worst = 1e9
        for p in S:
            worst = min(worst, poly_dist_inside(L.T, p))
        print('FIT %s top -> %s bottom: min margin %.2f m' % (L.name, U.name, worst))
        assert worst >= 3.0, 'tier fit margin too small %.2f' % worst
    # crown drum vs T5 top
    S5 = T5.section2(414.0)
    worst = 1e9
    for k in range(32):
        a = TAU * k / 32
        p = (31.0 * math.cos(a), 31.0 * math.sin(a))
        worst = min(worst, poly_dist_inside(S5, p))
    print('FIT t5 top -> crown drum: min margin %.2f m' % worst)
    assert worst >= 3.0


def coplanar_selfcheck(mb, copl_tol=None, eps2=None, verbose=True):
    """Port of visual_audit.py's coplanar-overlap detector (same bucket key,
    plane test and exact 2D clip area)."""
    verts = mb.verts
    (x0, x1), (y0, y1), (z0, z1) = bbox(mb)
    size = max(x1 - x0, y1 - y0, z1 - z0)
    if copl_tol is None: copl_tol = max(0.0008, size * 0.0008)
    if eps2 is None: eps2 = max(1e-5, (size * 0.0005) ** 2)
    print('COP_CHECK size=%.2f copl_tol=%.3f eps2=%.4f' % (size, copl_tol, eps2))
    buckets = {}
    for fi, f in enumerate(mb.faces):
        pts = [verts[i] for i in f]
        av = _newell(pts)
        L = vlen(av)
        if L < 1e-12:
            continue
        n = (av[0] / L, av[1] / L, av[2] / L)
        d = vdot(n, pts[0])
        key = (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / max(1e-3, size * 0.0005)))
        buckets.setdefault(key, []).append((fi, pts, n))

    def area2(poly):
        s = 0.0
        for i in range(len(poly)):
            x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
            s += x1 * y2 - x2 * y1
        return s * 0.5

    def ccw(poly):
        return poly if area2(poly) >= 0 else list(reversed(poly))

    def clip_area(t1, t2):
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

    pairs = 0
    total_area = 0.0
    recs = []
    for key, items in buckets.items():
        if len(items) < 2:
            continue
        n = items[0][2]
        ax = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
        u = vnorm(vcross(n, ax))
        v = vnorm(vcross(n, u))
        proj = {}
        for (fi, pts, nn) in items:
            pts2 = [(vdot(p, u), vdot(p, v)) for p in pts]
            xs = [q[0] for q in pts2]; ys = [q[1] for q in pts2]
            proj[fi] = (min(xs), min(ys), max(xs), max(ys), pts2)
        arr = sorted(items, key=lambda it: proj[it[0]][0])
        for ii in range(len(arr)):
            fi = arr[ii][0]
            ab = proj[fi]
            for jj in range(ii + 1, len(arr)):
                fj = arr[jj][0]
                bb = proj[fj]
                if bb[0] >= ab[2] - 1e-9:
                    break
                if bb[1] >= ab[3] or bb[3] <= ab[1]:
                    continue
                n1 = arr[ii][2]; n2 = arr[jj][2]
                if abs(vdot(n1, n2)) < 0.997:
                    continue
                p0 = arr[ii][1][0]
                dev = 0.0
                for p in arr[jj][1]:
                    dd = abs(vdot(n1, vsub(p, p0)))
                    if dd > dev: dev = dd
                if dev > copl_tol:
                    continue
                t1s = [(ab[4][0], ab[4][i], ab[4][i + 1]) for i in range(1, len(ab[4]) - 1)]
                t2s = [(bb[4][0], bb[4][i], bb[4][i + 1]) for i in range(1, len(bb[4]) - 1)]
                area = 0.0
                for t1 in t1s:
                    ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                    ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                    for t2 in t2s:
                        if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                            continue
                        if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                            continue
                        area += clip_area(t1, t2)
                if area > eps2:
                    pairs += 1
                    total_area += area
                    ctr = [sum(p[k] for p in arr[ii][1]) / len(arr[ii][1]) for k in range(3)]
                    recs.append((area, mb.ftag[fi], mb.ftag[fj], mb.fmat[fi], [round(x, 2) for x in ctr],
                                 [round(x, 2) for x in n1]))
    recs.sort(reverse=True)
    print('COP_PAIRS %d area=%.3f' % (pairs, total_area))
    if verbose:
        for r in recs[:30]:
            print('  COP area=%.3f  %s(%s) vs %s(%s) @ %s n=%s' % (r[0], r[1], MATS[r[3]], r[2], MATS[r[3]], r[4], r[5]))
    return pairs, recs


def report(mb):
    (x0, x1), (y0, y1), (z0, z1) = bbox(mb)
    print('PARTS %d  TRIS %d  VERTS(blender) %d' % (mb.parts, mb.ntris, len(mb.verts)))
    print('BBOX x[%.2f, %.2f] y[%.2f, %.2f] z[%.2f, %.2f]  size=%.2f' % (
        x0, x1, y0, y1, z0, z1, max(x1 - x0, y1 - y0, z1 - z0)))
    per = {}
    for fi, f in enumerate(mb.faces):
        m = MATS[mb.fmat[fi]]
        per[m] = per.get(m, 0) + len(f) - 2
    for m in MATS:
        print('  MAT %-12s tris=%6d' % (m, per.get(m, 0)))


def main():
    t0 = time.time()
    check_tier_fit(MB())
    mb = build_all()
    report(mb)
    # additional fit assertions on terraces happen inside titem()
    pairs, recs = coplanar_selfcheck(mb)
    print('DRY_DONE %.1fs cop_pairs=%d' % (time.time() - t0, pairs))
    if '--strict' in sys.argv and pairs:
        sys.exit(1)


if __name__ == '__main__':
    main()
