#!/usr/bin/env python3
"""Procedural geometry for mega_rimwall.glb (m1 / R8).

Two straight-chord plateau-city wall modules:
  rimwall_a  (3 buttress towers)
  rimwall_b  (2 buttress towers + 26 m light-waterfall slot)

Design coordinates: (x, d, z) = (tangent, inward depth toward pit, up).
glTF output: X=tangent, Y=up, Z=+inward (Blender y=-d, z=up; export Y-up).
Every emitted piece is a closed manifold single-material solid; MB.emit()
checks edge-manifoldness, positive area and outward signed volume.

Run `python3 rimwall_geo.py` for a dry run (no bpy needed): counts, bbox,
degenerate faces and the visual_audit-equivalent coplanar self-check.
"""
import math

TAU = 2.0 * math.pi
OFFSET_B = 240.0          # node offset of rimwall_b in the GLB (to be zeroed by coordinator)
# 12-gon ring fit used by m12: polygon vertices on r=440, so chord centres sit at
# R_CHORD = 440*cos(15 deg) = 425.007. End faces are mitred on the radial bisectors
# x = (R_CHORD - d) * tan(15 deg), giving a flush ring when placed at sx=0.99895.
R_CHORD = 440.0 * math.cos(math.radians(15.0))
TAN15 = math.tan(math.radians(15.0))
GLOBAL_SIZE = 478.0       # expected visual_audit size: bbox x [-118.85, 358.85] => 477.7

MATS = ['mega_dark', 'mega_steel', 'mega_hull', 'mega_rust', 'mega_trim',
        'mega_windows', 'neon_cyan', 'neon_magenta', 'neon_amber', 'neon_red']
MI = {n: i for i, n in enumerate(MATS)}

# ---------------------------------------------------------------------------
# small vector helpers (tuples)
# ---------------------------------------------------------------------------
def vadd(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def vsub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def vmul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def vdot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def vlen(a): return math.sqrt(vdot(a, a))
def vnorm(a):
    L = vlen(a)
    if L < 1e-12:
        raise ValueError('zero vector')
    return (a[0] / L, a[1] / L, a[2] / L)


def newell_area_vec(pts):
    nx = ny = nz = 0.0
    n = len(pts)
    for k in range(n):
        a = pts[k]; b = pts[(k + 1) % n]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return (nx * 0.5, ny * 0.5, nz * 0.5)


def signed_vol(verts, faces):
    vol = 0.0
    for f in faces:
        a = verts[f[0]]
        for i in range(1, len(f) - 1):
            b = verts[f[i]]; c = verts[f[i + 1]]
            vol += (a[0] * (b[1] * c[2] - b[2] * c[1])
                    + a[1] * (b[2] * c[0] - b[0] * c[2])
                    + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return vol / 6.0


# ---------------------------------------------------------------------------
# mesh accumulator, stores Blender coords (x, -d, z)
# ---------------------------------------------------------------------------
class MB:
    def __init__(self, name):
        self.name = name
        self.verts = []       # Blender coords
        self.faces = []       # vertex index lists
        self.fmat = []        # material index per face
        self.fsmooth = []     # bool per face
        self.ftag = []        # tag string per face
        self.ntris = 0
        self.parts = 0
        self.part_bounds = []

    def emit(self, verts_design, faces, mat, smooth=False, tag=''):
        assert mat in MI, mat
        mi = MI[mat]
        # design (x,d,z) -> Blender (x,-d,z)
        verts = [(float(p[0]), float(-p[1]), float(p[2])) for p in verts_design]
        # validate face areas and build edge table
        for f in faces:
            if len(f) < 3:
                raise ValueError('%s: face<3 verts' % tag)
            for vi in f:
                if vi < 0 or vi >= len(verts):
                    raise ValueError('%s: bad index' % tag)
            av = newell_area_vec([verts[i] for i in f])
            if vlen(av) < 5e-3:
                raise ValueError('%s: degenerate face area %.4g' % (tag, vlen(av)))
        ecount = {}; edir = {}
        for f in faces:
            n = len(f)
            for k in range(n):
                a = f[k]; b = f[(k + 1) % n]
                if a == b:
                    raise ValueError('%s: repeated vertex' % tag)
                key = (a, b) if a < b else (b, a)
                ecount[key] = ecount.get(key, 0) + 1
                edir[key] = edir.get(key, 0) + (1 if a < b else -1)
        for key, cnt in ecount.items():
            if cnt != 2 or edir[key] != 0:
                raise ValueError('%s: non-manifold/inconsistent edge %r cnt=%d dir=%d' % (tag, key, cnt, edir[key]))
        vol = signed_vol(verts, faces)
        if vol < 0:
            faces = [list(reversed(f)) for f in faces]
            vol = -vol
        if vol < 1e-2:
            raise ValueError('%s: ~zero volume %.5g' % (tag, vol))
        if isinstance(smooth, (list, tuple)):
            sm = list(smooth)
            assert len(sm) == len(faces), '%s: smooth list length' % tag
        else:
            sm = [bool(smooth)] * len(faces)
        base = len(self.verts)
        self.verts.extend(verts)
        for f, sf in zip(faces, sm):
            self.faces.append([base + i for i in f])
            self.fmat.append(mi)
            self.fsmooth.append(sf)
            self.ftag.append(tag)
            self.ntris += len(f) - 2
        self.parts += 1
        xs = [p[0] for p in verts]; ds = [-p[1] for p in verts]; zs = [p[2] for p in verts]
        self.part_bounds.append((tag, min(xs), max(xs), min(ds), max(ds), min(zs), max(zs)))
        return vol

    def stats(self):
        xs = [p[0] for p in self.verts]
        ys = [p[1] for p in self.verts]
        zs = [p[2] for p in self.verts]
        return dict(nverts=len(self.verts), ntris=self.ntris, parts=self.parts,
                    xmin=min(xs), xmax=max(xs), dmin=-max(ys), dmax=-min(ys),
                    zmin=min(zs), zmax=max(zs))


# ---------------------------------------------------------------------------
# primitives: all return (verts_design, faces[, smooth_flags])
# ---------------------------------------------------------------------------
def prism3(poly_a, poly_b):
    """Closed prism between two same-count 3D polygons (design coords)."""
    n = len(poly_a)
    verts = list(poly_a) + list(poly_b)
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    return verts, faces


def plan_trap(hx_b, hx_f, d0, d1, c, cx=0.0):
    """Chamfered trapezoid plan in (x,d): back width 2*hx_b at d0, front 2*hx_f at d1.
    Chamfer c at all four corners. Returns 8 (x,d) points, CCW."""
    assert d1 > d0 and hx_b > c and hx_f > c
    pts = [(-hx_b + c, d0), (hx_b - c, d0), (hx_b, d0 + c), (hx_f, d1 - c),
           (hx_f - c, d1), (-hx_f + c, d1), (-hx_f, d1 - c), (-hx_b, d0 + c)]
    return [(cx + x, y) for x, y in pts]


def plan_rect(hx, d0, d1, c, cx=0.0):
    return plan_trap(hx, hx, d0, d1, c, cx)


def mitre_hx(d):
    """Half-width of the 12-gon radial-bisector seam at local inward depth d."""
    return (R_CHORD - d) * TAN15


def plan_mitre(d0, d1, c, inset=0.0, cx=0.0):
    """Chamfered plan whose slanted end faces are parallel to the 12-gon radial
    bisectors, pulled inward by `inset` metres (staggered per class to avoid
    coplanar end faces while keeping the ring seams tight)."""
    hx_b = mitre_hx(d0 + c) - inset
    hx_f = mitre_hx(d1 - c) - inset
    return plan_trap(hx_b, hx_f, d0, d1, c, cx)


def plan_offset(poly, dist):
    """Parallel offset of a convex CCW polygon in (x,d); dist>0 = outward."""
    n = len(poly)
    lines = []
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-9:
            raise ValueError('zero edge in offset')
        ex, ey = dx / L, dy / L
        nx, ny = ey, -ex          # outward for CCW in (x,d)
        lines.append(((x1 + nx * dist, y1 + ny * dist), (ex, ey)))
    out = []
    for i in range(n):
        (p0, e0) = lines[(i - 1) % n]
        (p1, e1) = lines[i]
        den = e0[0] * e1[1] - e0[1] * e1[0]
        if abs(den) < 1e-9:
            raise ValueError('parallel adjacent edges')
        t = ((p1[0] - p0[0]) * e1[1] - (p1[1] - p0[1]) * e1[0]) / den
        out.append((p0[0] + e0[0] * t, p0[1] + e0[1] * t))
    return out


def prism_plan(plan, z0, z1):
    return prism3([(x, d, z0) for x, d in plan], [(x, d, z1) for x, d in plan])


def prism_plans(pb, pt, z0, z1):
    return prism3([(x, d, z0) for x, d in pb], [(x, d, z1) for x, d in pt])


def box_xdz(x0, x1, d0, d1, z0, z1):
    plan = [(x0, d0), (x1, d0), (x1, d1), (x0, d1)]
    return prism_plan(plan, z0, z1)


def extrude_x(profile_dz, x0, x1):
    """Profile [(d,z)...] extruded along X from x0 to x1."""
    a = [(x0, d, z) for d, z in profile_dz]
    b = [(x1, d, z) for d, z in profile_dz]
    return prism3(a, b)


def extrude_d(profile_xz, d0, d1):
    """Profile [(x,z)...] extruded along D from d0 to d1."""
    a = [(x, d0, z) for x, z in profile_xz]
    b = [(x, d1, z) for x, z in profile_xz]
    return prism3(a, b)


def ring_prism(outer, inner, z0, z1):
    """Closed ring solid between two same-count convex plans."""
    n = len(outer)
    assert len(inner) == n
    verts = ([(x, d, z0) for x, d in outer] + [(x, d, z1) for x, d in outer] +
             [(x, d, z0) for x, d in inner] + [(x, d, z1) for x, d in inner])
    Ob, Ot, Ib, It = 0, n, 2 * n, 3 * n
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([Ob + i, Ob + j, Ot + j, Ot + i])   # outer wall
        faces.append([Ib + j, Ib + i, It + i, It + j])   # inner wall
        faces.append([Ot + i, Ot + j, It + j, It + i])   # top annulus
        faces.append([Ob + i, Ib + i, Ib + j, Ob + j])   # bottom annulus
    return verts, faces


def cyl(p0, p1, r0, r1, nseg, phase=0.0):
    """Closed cylinder/cone between two 3D points (design coords).
    Returns verts, faces, smooth_flags (sides smooth, caps flat)."""
    ax = vsub(p1, p0)
    a = vnorm(ax)
    ref = (0.0, 1.0, 0.0) if abs(a[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = vnorm(vcross(a, ref))
    v = vcross(a, u)
    b = []; t = []
    for i in range(nseg):
        ang = phase + TAU * i / nseg
        dirv = vadd(vmul(u, math.cos(ang)), vmul(v, math.sin(ang)))
        b.append(vadd(p0, vmul(dirv, r0)))
        t.append(vadd(p1, vmul(dirv, r1)))
    verts = b + t
    faces = [list(reversed(range(nseg))), list(range(nseg, 2 * nseg))]
    for i in range(nseg):
        j = (i + 1) % nseg
        faces.append([i, j, nseg + j, nseg + i])
    sm = [False, False] + [True] * nseg
    return verts, faces, sm


def cyl_z(x, d, z0, z1, r0, r1, nseg, phase=0.0):
    return cyl((x, d, z0), (x, d, z1), r0, r1, nseg, phase)


# ---------------------------------------------------------------------------
# tier definitions
# ---------------------------------------------------------------------------
PLINTH = dict(name='plinth', z0=-50.0, z1=5.0, hx_b=114.0, hx_f=111.0, d0=-24.0, d1=23.0,
              c=5.5, mat='mega_dark')
T1 = dict(name='t1', z0=4.0, z1=48.0, hx_b=112.5, hx_f=108.0, d0=-21.0, d1=16.5,
          c=5.0, mat='mega_hull')
T2 = dict(name='t2', z0=46.4, z1=86.5, hx_b=110.5, hx_f=104.0, d0=-20.2, d1=9.5,
          c=4.7, mat='mega_steel')
T3 = dict(name='t3', z0=84.9, z1=120.5, hx_b=108.5, hx_f=101.0, d0=-19.4, d1=3.2,
          c=4.3, mat='mega_hull')
T4 = dict(name='t4', z0=118.9, z1=150.0, hx_b=106.5, hx_f=98.0, d0=-18.6, d1=-3.0,
          c=4.0, mat='mega_steel')
TIERS = [T1, T2, T3, T4]

# front window bands per tier: (z0, z1)
WIN_BANDS = {
    't1': [(11.5, 19.0), (26.5, 38.5)],
    't2': [(54.0, 62.0), (68.0, 78.0)],
    't3': [(92.0, 100.0), (105.5, 114.5)],
    't4': [(126.5, 134.5), (138.5, 144.5)],
}
# cornice neon belt colours: (main, ends, parapet cap)
TIER_NEON = {
    't1': ('neon_cyan', 'neon_amber', 'neon_cyan'),
    't2': ('neon_magenta', 'neon_cyan', 'neon_magenta'),
    't3': ('neon_amber', 'neon_magenta', 'neon_amber'),
    't4': ('neon_cyan', 'neon_magenta', 'neon_cyan'),
}
CATWALKS = {'t1': 22.4, 't3': 102.6}


# Staggered mitre insets per class (metres inside the exact radial-bisector plane).
# Bodies/slabs/parapet rings use distinct planes so no two overlapping end faces in
# the same module are coplanar; the 12-gon rings still close with tight seam grooves.
INSETS = {
    'plinth': dict(body=1.20),
    't1': dict(body=0.00, slab=-0.60, ro=1.60),
    't2': dict(body=0.60, slab=0.00, ro=2.20),
    't3': dict(body=1.20, slab=0.60, ro=2.80),
    't4': dict(body=1.80, slab=1.20, ro=3.40),
}


def tier_plan(t):
    return plan_mitre(t['d0'], t['d1'], t['c'], inset=INSETS[t['name']]['body'])


def slab_plan(t):
    return plan_mitre(t['d0'] - 1.0, t['d1'] + 1.5, t['c'] + 0.4,
                      inset=INSETS[t['name']]['slab'])


def slab_front(t):
    return t['d1'] + 1.5


def flat_front_half(t):
    """Half-width of the flat front edge of the mitred cornice slab."""
    c_s = t['c'] + 0.4
    d1_s = t['d1'] + 1.5
    return mitre_hx(d1_s - c_s) - INSETS[t['name']]['slab'] - c_s


def flat_back_half(t):
    """Half-width of the flat back (outer) edge of the tier body."""
    return mitre_hx(t['d0'] + t['c']) - INSETS[t['name']]['body'] - t['c']


def ring_plans(t):
    """Explicit mitred parapet ring / neon cap plans (outer/inner x2)."""
    ro = INSETS[t['name']]['ro']
    d0, d1, c = t['d0'], t['d1'], t['c']
    outer = plan_mitre(d0 - 0.5, d1 + 1.0, c + 0.7, inset=ro)
    inner = plan_mitre(d0 + 0.7, d1 - 0.2, c + 0.5, inset=ro + 1.2)
    cap_o = plan_mitre(d0 - 1.0, d1 + 1.5, c + 0.4, inset=ro - 0.5)
    cap_i = plan_mitre(d0 + 1.2, d1 - 0.7, c, inset=ro + 1.7)
    return outer, inner, cap_o, cap_i


# ---------------------------------------------------------------------------
# generic architectural pieces
# ---------------------------------------------------------------------------
def add_terrace_ring(mb, t, wall_mat='mega_steel', cap_mat='neon_cyan'):
    """Continuous octagonal parapet + overhanging neon cap around tier t's cornice slab."""
    outer, inner, cap_o, cap_i = ring_plans(t)
    zf = t['z1'] + 0.6
    v, f = ring_prism(outer, inner, zf - 0.8, zf + 2.2)
    mb.emit(v, f, wall_mat, False, t['name'] + '_parapet')
    v, f = ring_prism(cap_o, cap_i, zf + 1.7, zf + 3.3)
    mb.emit(v, f, cap_mat, False, t['name'] + '_cap')
    return outer, inner, zf


def add_cornice(mb, t):
    v, f = prism_plan(slab_plan(t), t['z1'] - 3.0, t['z1'] + 0.6)
    mb.emit(v, f, 'mega_trim', False, t['name'] + '_cornice')


def add_cornice_belt(mb, t):
    main_c, end_c, _ = TIER_NEON[t['name']]
    fx = flat_front_half(t)
    xcap = fx - 0.6
    xmain = xcap - 24.0
    df = slab_front(t)
    d0, d1 = df + 0.15, df + 1.15
    z0, z1 = t['z1'] - 1.7, t['z1'] + 0.4
    # main centre segment + two end segments (1.8 m gaps)
    v, f = box_xdz(-xmain, xmain, d0, d1, z0, z1)
    mb.emit(v, f, main_c, False, t['name'] + '_belt_main')
    for s in (-1.0, 1.0):
        a, b = sorted((s * (xmain + 1.8), s * xcap))
        v, f = box_xdz(a, b, d0, d1, z0, z1)
        mb.emit(v, f, end_c, False, t['name'] + '_belt_end')


def x_segments(xhalf, slot=None, gap=1.0):
    """Return [(-xhalf,xhalf)] or split around a central slot half-width."""
    if slot is None:
        return [(-xhalf, xhalf)]
    a = -xhalf; b = -slot - gap
    c = slot + gap; e = xhalf
    out = []
    if b - a > 2.0:
        out.append((a, b))
    if e - c > 2.0:
        out.append((c, e))
    return out


def add_window_bands(mb, t, slot=None, include_sills=True):
    d = t['d1']
    fx = flat_front_half(t) - 1.4
    for bi, (wz0, wz1) in enumerate(WIN_BANDS[t['name']]):
        for si, (a, b) in enumerate(x_segments(fx, slot)):
            v, f = box_xdz(a, b, d - 0.20, d + 0.78, wz0, wz1)
            mb.emit(v, f, 'mega_windows', False, '%s_win_%d_%d' % (t['name'], bi, si))
            if include_sills:
                # sill below / header above touch the band in z (no overlap); front 1.48, back embed 0.90
                v, f = box_xdz(a - 0.8, b + 0.8, d - 0.90, d + 1.48, wz0 - 1.5, wz0)
                mb.emit(v, f, 'mega_steel', False, '%s_sill_%d_%d' % (t['name'], bi, si))
                v, f = box_xdz(a - 0.8, b + 0.8, d - 0.90, d + 1.48, wz1, wz1 + 1.5)
                mb.emit(v, f, 'mega_trim', False, '%s_head_%d_%d' % (t['name'], bi, si))


def add_pilasters(mb, t, xs, mat='mega_steel'):
    d = t['d1']
    for xi in xs:
        v, f = box_xdz(xi - 1.3, xi + 1.3, d - 1.65, d + 2.2, t['z0'] + 2.4, t['z1'] - 0.4)
        mb.emit(v, f, mat, False, '%s_pil_%d' % (t['name'], int(round(xi))))


def add_ribs(mb, t, xs, mat):
    d = t['d1']
    prof = [(d - 2.35, t['z0'] + 0.6), (d + 3.0, t['z0'] + 2.0),
            (d + 1.0, t['z1'] - 1.0), (d - 2.35, t['z1'] - 1.0)]
    for xi in xs:
        v, f = extrude_x(prof, xi - 1.3, xi + 1.3)
        mb.emit(v, f, mat, False, '%s_rib_%d' % (t['name'], int(round(xi))))


def add_catwalk(mb, t, zc, slot, neon):
    d = t['d1']
    fx = flat_front_half(t) - 3.0
    for si, (a, b) in enumerate(x_segments(fx, slot)):
        # slab
        v, f = box_xdz(a, b, d - 0.45, d + 3.0, zc - 0.65, zc + 0.65)
        mb.emit(v, f, 'mega_steel', False, '%s_cat_%d' % (t['name'], si))
        # solid rail
        v, f = box_xdz(a + 0.6, b - 0.6, d + 2.15, d + 3.65, zc + 0.25, zc + 2.3)
        mb.emit(v, f, 'mega_hull', False, '%s_catrail_%d' % (t['name'], si))
        # neon strip on rail front
        v, f = box_xdz(a + 1.5, b - 1.5, d + 3.55, d + 4.35, zc + 0.85, zc + 3.10)
        mb.emit(v, f, neon, False, '%s_catneon_%d' % (t['name'], si))


def add_seam_fins(mb, t, colors):
    """Vertical fin + neon strip at both inner front corners of the tier (slash seams)."""
    d = t['d1']
    xf = flat_front_half(t) - 4.9
    for si, s in enumerate((-1.0, 1.0)):
        xc = s * xf
        v, f = box_xdz(xc - 1.6, xc + 1.6, d - 2.95, d + 2.5, t['z0'] + 0.8, t['z1'] - 2.0)
        mb.emit(v, f, 'mega_steel', False, '%s_seam_%d' % (t['name'], si))
        if t['name'] in CATWALKS:
            zc = CATWALKS[t['name']]
            spans = [(t['z0'] + 5.0, zc - 1.5), (zc + 3.0, t['z1'] - 4.5)]
        else:
            spans = [(t['z0'] + 5.0, t['z1'] - 4.5)]
        for ki, (nz0, nz1) in enumerate(spans):
            v, f = box_xdz(xc - 0.65, xc + 0.65, d + 2.3, d + 3.15, nz0, nz1)
            mb.emit(v, f, colors[si], False, '%s_seamneon_%d_%d' % (t['name'], si, ki))


def add_outer_details(mb, t, seed, pipe=False):
    d0 = t['d0']
    # vertical ribs: protrusion grows on upper tiers to clear the tier-below cornice
    prot_rib = 1.6 if t['name'] == 't1' else 2.4
    prot_belt = 2.3 if t['name'] == 't1' else 3.1
    rib_mat = 'mega_steel' if t['mat'] == 'mega_hull' else 'mega_hull'
    for xi in (-84.0 + seed * 2.0, -28.0, 28.0, 84.0 - seed * 2.0):
        v, f = box_xdz(xi - 1.5, xi + 1.5, d0 - prot_rib, d0 + 1.60, t['z0'] + 1.0, t['z1'] - 1.0)
        mb.emit(v, f, rib_mat, False, '%s_oreb_%d' % (t['name'], int(xi)))
    # outer horizontal window band
    hbw = flat_back_half(t) - 3.0
    zc = 0.5 * (t['z0'] + t['z1'])
    wz0, wz1 = zc - 4.6, zc + 4.6
    v, f = box_xdz(-hbw, hbw, d0 - 0.76, d0 + 0.90, wz0, wz1)
    mb.emit(v, f, 'mega_windows', False, t['name'] + '_owin')
    # outer neon belt near top (2.3 m proud -> clear of ribs at 1.6 m)
    neon_c = TIER_NEON[t['name']][0] if t['name'] in ('t1', 't3') else TIER_NEON[t['name']][1]
    v, f = box_xdz(-hbw + 8.0, hbw - 8.0, d0 - prot_belt, d0 + 0.40, t['z1'] - 7.4, t['z1'] - 5.6)
    mb.emit(v, f, neon_c, False, t['name'] + '_oneon')
    if pipe:
        R = flat_back_half(t) - 22.0
        for s in (-1.0, 1.0):
            xc = s * R
            v, f, sm = cyl_z(xc, d0 - 0.6, t['z0'] + 2.0, t['z1'] - 3.6, 1.05, 0.95, 10, 0.2)
            mb.emit(v, f, 'mega_rust', sm, '%s_pipe_%d' % (t['name'], int(s)))
            v, f, sm = cyl_z(xc, d0 - 0.6, t['z1'] - 8.5, t['z1'] - 7.5, 1.60, 1.60, 10, 0.2)
            mb.emit(v, f, 'mega_trim', sm, '%s_pipecollar_%d' % (t['name'], int(s)))


# ---------------------------------------------------------------------------
# buttress tower
# ---------------------------------------------------------------------------
def tower_sections(x_t, top_z, sec1_h=60.0, w0=29.0):
    """Return list of (z0,z1,pb,pt,mat) frustum sections + top info."""
    # (z0, z1, wb, wt, d0b, d0t, d1b, d1t, c_b, c_t)
    secs = [
        (-12.0, sec1_h, w0, 26.0, 7.0, 7.8, 20.8, 21.6, 3.4, 3.0),
        (sec1_h - 3.0, sec1_h + 56.0, 23.5, 19.5, 8.4, 9.2, 21.6, 20.8, 3.0, 2.6),
        (sec1_h + 53.0, sec1_h + 95.0, 18.2, 13.8, 9.6, 10.8, 20.6, 19.3, 2.6, 2.2),
        (sec1_h + 92.0, top_z - 14.0, 15.0, 11.0, 11.2, 12.6, 19.6, 18.5, 2.2, 1.8),
    ]
    out = []
    for (z0, z1, wb, wt, d0b, d0t, d1b, d1t, cb, ct) in secs:
        pb = plan_rect(wb * 0.5, d0b, d1b, cb, x_t)
        pt = plan_rect(wt * 0.5, d0t, d1t, ct, x_t)
        out.append((z0, z1, pb, pt))
    return out


def d_front_at(sec, z):
    z0, z1, pb, pt = sec
    d1b = max(d for x, d in pb) if False else None
    # front d is the max d of the plan at bottom/top
    def dmax(poly):
        return max(d for x, d in poly)
    t = (z - z0) / (z1 - z0)
    return dmax(pb) + (dmax(pt) - dmax(pb)) * t


def add_tower(mb, x_t, top_z, slot_color, accent_color, tagp, w0=29.0, portal=True):
    secs = tower_sections(x_t, top_z, sec1_h=60.0, w0=w0)
    mats = ['mega_hull', 'mega_steel', 'mega_hull', 'mega_steel']
    for si, (z0, z1, pb, pt) in enumerate(secs):
        v, f = prism_plans(pb, pt, z0, z1)
        mb.emit(v, f, mats[si], False, '%s_sec%d' % (tagp, si))
    # collar slabs at upper section joints (thick octagon collars)
    for si, zc in enumerate((secs[1][1], secs[2][1], secs[3][1])):
        z0, z1, pb, pt = secs[min(si + 1, 3)]
        hx = max(abs(x - x_t) for x, d in pt)
        d0t = min(d for x, d in pt); d1t = max(d for x, d in pt)
        # expand plan using pt dims
        c = 2.2 if si < 2 else 1.8
        pl = plan_rect(hx + 1.5, d0t - 1.0, d1t + 1.6, c + 0.5, x_t)
        v, f = prism_plan(pl, zc - 1.1, zc + 1.1)
        mb.emit(v, f, 'mega_trim', False, '%s_collar%d' % (tagp, si))
        # amber marker on collar front
        xa = x_t + (-5.5 if si % 2 == 0 else 5.5)
        df = d1t + 1.6
        if si == 2:
            lz0, lz1 = zc + 0.25, zc + 1.55
        else:
            lz0, lz1 = zc - 0.6, zc + 0.6
        v, f = box_xdz(xa - 1.2, xa + 1.2, df - 0.55, df + 0.50, lz0, lz1)
        mb.emit(v, f, 'neon_amber', False, '%s_collarlamp%d' % (tagp, si))
    # vertical neon slot down the front centre, per section
    slot_ranges = [(15.8, secs[0][1] - 4.0), (secs[1][0] + 4.0, secs[1][1] - 4.0),
                   (secs[2][0] + 4.0, secs[2][1] - 4.0), (secs[3][0] + 4.0, secs[3][1] - 3.0)]
    for si, (z0, z1) in enumerate(slot_ranges):
        if z1 - z0 < 2.5:
            continue
        sec = secs[si]
        zc0 = max(z0, sec[0] + 0.5); zc1 = min(z1, sec[1] - 0.5)
        dfm = d_front_at(sec, 0.5 * (zc0 + zc1))
        v, f = box_xdz(x_t - 1.15, x_t + 1.15, dfm - 0.6, dfm + 1.35, zc0, zc1)
        mb.emit(v, f, slot_color, False, '%s_slot%d' % (tagp, si))
    # window bands on section fronts, left/right of the slot (gap 0.8 m)
    win_specs = [(0, 14.0, 25.0), (0, 33.0, 46.0), (1, 66.0, 80.0), (1, 93.0, 106.0),
                 (2, 120.0, 131.0), (3, secs[3][0] + 8.0, secs[3][1] - 3.0)]
    for wi, (si, z0, z1) in enumerate(win_specs):
        if si > 3 or z1 - z0 < 3.0:
            continue
        sec = secs[si]
        z0c = max(z0, sec[0] + 1.0); z1c = min(z1, sec[1] - 1.5)
        if z1c - z0c < 2.0:
            continue
        zc = 0.5 * (z0c + z1c)
        dfm = d_front_at(sec, zc)
        # width at mid height
        wb = 2 * max(abs(x - x_t) for x, d in sec[2]); wt = 2 * max(abs(x - x_t) for x, d in sec[3])
        hw = 0.5 * (wb + (wt - wb) * (zc - sec[0]) / (sec[1] - sec[0])) - 3.6
        hw = max(2.3, hw)
        for s in (-1.0, 1.0):
            a = x_t + s * 1.9; b = x_t + s * hw
            a, b = sorted((a, b))
            v, f = box_xdz(a, b, dfm - 0.6, dfm + 0.74, z0c, z1c)
            mb.emit(v, f, 'mega_windows', False, '%s_twin%d_%d' % (tagp, wi, int(s)))
    # crown cap
    zt_body = secs[3][1]
    hx_top = 11.0 * 0.5
    ptop = secs[3][3]
    hxt = max(abs(x - x_t) for x, d in ptop)
    d0t = min(d for x, d in ptop); d1t = max(d for x, d in ptop)
    cap = plan_rect(hxt + 2.6, d0t - 1.8, d1t + 2.6, 2.8, x_t)
    v, f = prism_plan(cap, zt_body - 0.4, zt_body + 2.2)
    mb.emit(v, f, 'mega_trim', False, tagp + '_cap')
    # beacon pedestal + red beacon + mast + red collar
    xc = x_t; dc = 0.5 * (d0t + d1t)
    v, f = box_xdz(xc - 4.4, xc + 4.4, dc - 3.2, dc + 3.2, zt_body + 1.4, zt_body + 4.0)
    mb.emit(v, f, 'mega_steel', False, tagp + '_ped')
    v, f, sm = cyl_z(xc, dc, zt_body + 3.2, zt_body + 6.8, 2.7, 2.25, 12, 0.18)
    mb.emit(v, f, 'neon_red', sm, tagp + '_beacon')
    v, f, sm = cyl_z(xc, dc, zt_body + 6.0, top_z, 0.95, 0.34, 8, 0.2)
    mb.emit(v, f, 'mega_steel', sm, tagp + '_mast')
    v, f, sm = cyl_z(xc, dc, top_z - 5.4, top_z - 3.1, 1.55, 1.55, 10, 0.1)
    mb.emit(v, f, 'neon_red', sm, tagp + '_collar')
    # base flared wing buttresses on both sides
    for s in (-1.0, 1.0):
        xi = x_t + s * 11.5
        xo = x_t + s * 19.0
        xtop = x_t + s * 14.0
        prof = [(min(xi, xtop), 49.0), (min(xo, xtop), 7.0), (max(xo, x_t + s * 11.5), 7.0),
                (max(x_t + s * 11.5, xtop), 49.0)]
        # ensure valid CCW-ish 4-gon: inner-bottom, outer-bottom, top-outer, inner-top
        prof = [(x_t + s * 11.5, 7.0), (x_t + s * 19.0, 7.0), (x_t + s * 14.2, 49.0),
                (x_t + s * 11.5, 49.0)]
        v, f = extrude_d(prof, 13.0, 22.2)
        mb.emit(v, f, 'mega_steel', False, '%s_wing%d' % (tagp, int(s)))
    if portal:
        # portal at tower front: door core + flanking jambs + lintel resting on jambs
        dfp = 21.0
        v, f = box_xdz(x_t - 2.7, x_t + 2.7, dfp - 0.65, dfp + 0.62, 0.0, 12.2)
        mb.emit(v, f, 'mega_dark', False, tagp + '_door')
        for s in (-1.0, 1.0):
            a, b = sorted((x_t + s * 2.9, x_t + s * 4.1))
            v, f = box_xdz(a, b, dfp - 0.6, dfp + 1.32, 0.0, 12.2)
            mb.emit(v, f, 'mega_steel', False, '%s_jamb%d' % (tagp, int(s)))
        v, f = box_xdz(x_t - 4.4, x_t + 4.4, dfp - 0.6, dfp + 1.55, 12.2, 14.8)
        mb.emit(v, f, 'mega_trim', False, tagp + '_lintel')
        v, f = box_xdz(x_t - 3.6, x_t + 3.6, dfp + 1.15, dfp + 2.20, 12.7, 14.3)
        mb.emit(v, f, accent_color, False, tagp + '_lintelneon')
    return secs


# ---------------------------------------------------------------------------
# terrace props
# ---------------------------------------------------------------------------
def add_terrace_props(mb, floor_z, d_center, xs, max_h, seed, prop_mat='mega_hull'):
    """Small deterministic roof/terrace equipment seated on the terrace floor."""
    for idx, xi in enumerate(xs):
        kind = (idx * 2 + seed) % 6
        dc = d_center
        if kind == 0:      # mech penthouse + amber lamp
            w, dep, h = 5.4, 2.6, min(max_h, 4.0)
            v, f = box_xdz(xi - w / 2, xi + w / 2, dc - dep / 2, dc + dep / 2, floor_z - 0.9, floor_z + h)
            mb.emit(v, f, prop_mat, False, 'prop_mech_%d_%d' % (seed, idx))
            v, f = box_xdz(xi - 1.5, xi + 1.5, dc + dep / 2 - 0.1, dc + dep / 2 + 0.7,
                           floor_z + h - 1.5, floor_z + h - 0.4)
            mb.emit(v, f, 'neon_amber', False, 'prop_mechlamp_%d_%d' % (seed, idx))
        elif kind == 1:    # vent stack (10-gon rust cylinder + trim cap)
            h = max_h
            v, f, sm = cyl_z(xi, dc, floor_z - 0.9, floor_z + h, 1.05, 0.86, 10, 0.17)
            mb.emit(v, f, 'mega_rust', sm, 'prop_vent_%d_%d' % (seed, idx))
            v, f, sm = cyl_z(xi, dc, floor_z + h - 0.45, floor_z + h + 0.25, 1.32, 1.32, 10, 0.17)
            mb.emit(v, f, 'mega_trim', sm, 'prop_ventcap_%d_%d' % (seed, idx))
        elif kind == 2:    # glowing skylight strip
            w, dep, h = 5.0, 1.8, 1.15
            v, f = box_xdz(xi - w / 2, xi + w / 2, dc - dep / 2, dc + dep / 2, floor_z - 0.9, floor_z + h)
            mb.emit(v, f, 'mega_windows', False, 'prop_sky_%d_%d' % (seed, idx))
        elif kind == 3:    # transformer box + twin dark fans + amber marker
            w, dep, h = 3.8, 2.2, min(max_h - 1.2, 2.4)
            v, f = box_xdz(xi - w / 2, xi + w / 2, dc - dep / 2, dc + dep / 2, floor_z - 0.9, floor_z + h)
            mb.emit(v, f, 'mega_steel', False, 'prop_xfmr_%d_%d' % (seed, idx))
            for s in (-0.9, 0.9):
                v, f, sm = cyl_z(xi + s, dc, floor_z + h - 0.25, floor_z + h + 0.35, 0.62, 0.62, 8, 0.3)
                mb.emit(v, f, 'mega_dark', sm, 'prop_fan_%d_%d_%d' % (seed, idx, int(s * 10)))
            v, f = box_xdz(xi - 0.8, xi + 0.8, dc + dep / 2 - 0.1, dc + dep / 2 + 0.62,
                           floor_z + h - 1.25, floor_z + h - 0.45)
            mb.emit(v, f, 'neon_amber', False, 'prop_xfmrlamp_%d_%d' % (seed, idx))
        elif kind == 4:    # marker post + glowing head
            v, f = box_xdz(xi - 0.7, xi + 0.7, dc - 0.7, dc + 0.7, floor_z - 0.9, floor_z + max_h - 1.0)
            mb.emit(v, f, 'mega_steel', False, 'prop_post_%d_%d' % (seed, idx))
            col = 'neon_cyan' if (idx + seed) % 2 == 0 else 'neon_amber'
            v, f = box_xdz(xi - 0.95, xi + 0.95, dc - 0.95, dc + 0.95,
                           floor_z + max_h - 1.4, floor_z + max_h + 0.35)
            mb.emit(v, f, col, False, 'prop_postlamp_%d_%d' % (seed, idx))
        else:              # horizontal pipe manifold seated on saddles
            v, f, sm = cyl((xi - 3.2, dc, floor_z + 0.55), (xi + 3.2, dc, floor_z + 0.55), 0.62, 0.62, 8, 0.2)
            mb.emit(v, f, 'mega_rust', sm, 'prop_pipe_%d_%d' % (seed, idx))
            v, f = box_xdz(xi - 2.4, xi + 2.4, dc - 0.85, dc + 0.85, floor_z - 0.9, floor_z + 0.95)
            mb.emit(v, f, 'mega_dark', False, 'prop_pipesad_%d_%d' % (seed, idx))
            v, f = box_xdz(xi - 0.55, xi + 0.55, dc - 0.60, dc + 0.60, floor_z + 0.95, floor_z + 1.75)
            mb.emit(v, f, 'mega_trim', False, 'prop_pipeval_%d_%d' % (seed, idx))


# ---------------------------------------------------------------------------
# roof platform and equipment (shared by both modules, shifted by seed)
# ---------------------------------------------------------------------------
def add_roof_platform(mb, seed, accent_main, accent_alt):
    zf = 150.6
    # elevated deck: 192 x 9.5 m, top at 160.0 (~9.4 m above roof slab)
    v, f = box_xdz(-96.0, 96.0, -17.5, -8.0, 157.2, 160.0)
    mb.emit(v, f, 'mega_steel', False, 'deck')
    for i, xi in enumerate((-88.0, -66.0, -44.0, -22.0, 0.0, 22.0, 44.0, 66.0, 88.0)):
        v, f = box_xdz(xi - 1.4, xi + 1.4, -16.3, -9.2, 149.2, 157.8)
        mb.emit(v, f, 'mega_hull', False, 'deckpier%d' % i)
    # front neon fascia (protrudes 1.4 m beyond deck edge)
    v, f = box_xdz(-94.0, 94.0, -8.3, -6.6, 158.2, 159.7)
    mb.emit(v, f, accent_main, False, 'deckfascia')
    # front railing wall + cap
    v, f = box_xdz(-95.0, 95.0, -8.7, -7.3, 159.4, 161.8)
    mb.emit(v, f, 'mega_steel', False, 'deckrail')
    v, f = box_xdz(-95.7, 95.7, -9.2, -6.8, 161.3, 162.7)
    mb.emit(v, f, accent_alt, False, 'deckrailcap')
    # back railing + cap
    v, f = box_xdz(-95.0, 95.0, -18.4, -17.0, 159.4, 161.6)
    mb.emit(v, f, 'mega_steel', False, 'deckrailb')
    v, f = box_xdz(-95.7, 95.7, -18.9, -16.5, 161.1, 162.3)
    mb.emit(v, f, accent_alt, False, 'deckrailbcap')
    # two equipment towers on the deck
    for i, xt in enumerate((-55.0 + seed * 3.0, 55.0 - seed * 3.0)):
        xc = xt; dc = -12.8
        v, f = box_xdz(xc - 5.25, xc + 5.25, dc - 2.6, dc + 2.6, 159.2, 172.5)
        mb.emit(v, f, 'mega_hull' if i == 0 else 'mega_steel', False, 'eqtower%d' % i)
        v, f = box_xdz(xc - 6.1, xc + 6.1, dc - 3.4, dc + 3.4, 172.0, 173.8)
        mb.emit(v, f, 'mega_trim', False, 'eqcap%d' % i)
        # front window band (front +d face = dc+2.6)
        v, f = box_xdz(xc - 3.8, xc + 3.8, dc + 2.0, dc + 3.35, 164.0, 170.0)
        mb.emit(v, f, 'mega_windows', False, 'eqwin%d' % i)
        # vertical neon slot
        v, f = box_xdz(xc - 1.3, xc + 1.3, dc + 1.9, dc + 4.05, 160.5, 171.4)
        mb.emit(v, f, accent_main if i == 0 else accent_alt, False, 'eqslot%d' % i)
        # mast + red beacon + amber crown lamp
        v, f, sm = cyl_z(xc, dc, 172.8, 180.4, 0.66, 0.34, 8, 0.15)
        mb.emit(v, f, 'mega_steel', sm, 'eqmast%d' % i)
        v, f = box_xdz(xc - 0.9, xc + 0.9, dc - 0.9, dc + 0.9, 179.4, 181.4)
        mb.emit(v, f, 'neon_red', False, 'eqbeacon%d' % i)
        v, f = box_xdz(xc - 2.0, xc + 2.0, dc + 3.0, dc + 3.95, 172.9, 174.2)
        mb.emit(v, f, 'neon_amber', False, 'eqcrown%d' % i)
    # four slender light masts on the deck
    for i, xm in enumerate((-88.0, -30.0, 30.0, 88.0)):
        dm = -15.0
        v, f, sm = cyl_z(xm, dm, 159.2, 175.8, 0.82, 0.44, 8, 0.1)
        mb.emit(v, f, 'mega_steel', sm, 'mast%d' % i)
        lamp = accent_main if i in (0, 3) else 'neon_amber'
        v, f = box_xdz(xm - 1.15, xm + 1.15, dm - 1.15, dm + 1.15, 174.7, 177.3)
        mb.emit(v, f, lamp, False, 'mastlamp%d' % i)
        v, f = box_xdz(xm - 0.65, xm + 0.65, dm - 0.65, dm + 0.65, 176.9, 178.3)
        mb.emit(v, f, 'neon_red', False, 'masttip%d' % i)
    # roof front walkway lamps (on roof floor, front of deck)
    for i, xl in enumerate((-72.0, -36.0, 0.0, 36.0, 72.0)):
        dl = -5.7
        v, f = box_xdz(xl - 0.55, xl + 0.55, dl - 0.55, dl + 0.55, zf - 0.9, zf + 2.7)
        mb.emit(v, f, 'mega_steel', False, 'rooflamp_post%d' % i)
        v, f = box_xdz(xl - 0.95, xl + 0.95, dl - 0.95, dl + 0.95, zf + 2.2, zf + 3.5)
        mb.emit(v, f, 'neon_amber' if i % 2 == 0 else accent_main, False, 'rooflamp%d' % i)
    # two big rust vent stacks on the roof ends (front strip, clear of deck)
    for i, xv in enumerate((-92.0, 92.0)):
        dv = -5.4
        v, f, sm = cyl_z(xv, dv, zf - 0.9, zf + 7.4, 1.8, 1.5, 10, 0.2)
        mb.emit(v, f, 'mega_rust', sm, 'roofvent%d' % i)
        v, f, sm = cyl_z(xv, dv, zf + 6.9, zf + 7.9, 2.1, 2.1, 10, 0.2)
        mb.emit(v, f, 'mega_trim', sm, 'roofventcap%d' % i)


# ---------------------------------------------------------------------------
# module assembly
# ---------------------------------------------------------------------------
def variant_params(variant):
    if variant == 'a':
        return dict(seed=0, towers=[(-76.0, 188.0, 'neon_cyan', 'neon_cyan'),
                                    (76.0, 181.0, 'neon_magenta', 'neon_cyan'),
                                    (0.0, 188.0, 'neon_magenta', 'neon_amber')],
                    slot=None, waterfall=False,
                    accent_main='neon_cyan', accent_alt='neon_magenta')
    else:
        return dict(seed=1, towers=[(-78.0, 182.0, 'neon_magenta', 'neon_cyan'),
                                    (78.0, 182.0, 'neon_cyan', 'neon_amber')],
                    slot=17.5, waterfall=True,
                    accent_main='neon_magenta', accent_alt='neon_cyan')


def tier_xs_pilasters(t, variant):
    towers = variant_params(variant)['towers']
    slot = variant_params(variant)['slot']
    half = flat_front_half(t) - 7.5
    out = []
    for xi in (-96, -84, -72, -60, -48, -36, -24, -12, 0, 12, 24, 36, 48, 60, 72, 84, 96):
        if abs(xi) > half:
            continue
        if slot is not None and abs(xi) < slot + 2.0:
            continue
        if any(abs(xi - tx[0]) < 16.0 for tx in towers):
            continue
        out.append(float(xi))
    return out


def tier_xs_ribs(t, variant):
    towers = variant_params(variant)['towers']
    slot = variant_params(variant)['slot']
    half = flat_front_half(t) - 2.3
    out = []
    for xi in (-90, -78, -66, -54, -42, -30, -18, -6, 6, 18, 30, 42, 54, 66, 78, 90):
        if abs(xi) > half:
            continue
        if slot is not None and abs(xi) < slot + 4.5:
            continue
        if any(abs(xi - tx[0]) < 17.0 for tx in towers):
            continue
        out.append(float(xi))
    return out


def add_tier_details(mb, t, variant, vp):
    name = t['name']
    slot = vp['slot']
    seed = vp['seed']
    # cornice, belt, parapet ring
    add_cornice(mb, t)
    add_cornice_belt(mb, t)
    add_terrace_ring(mb, t, 'mega_steel', TIER_NEON[name][2])
    # window bands + sills
    add_window_bands(mb, t, slot=slot)
    # pilasters / ribs
    px = tier_xs_pilasters(t, variant)
    add_pilasters(mb, t, px, 'mega_steel')
    rx = tier_xs_ribs(t, variant)
    rib_mat = 'mega_steel' if t['mat'] == 'mega_hull' else 'mega_hull'
    add_ribs(mb, t, rx, rib_mat)
    # catwalk on t1 and t3
    if name in CATWALKS:
        neon = TIER_NEON[name][0] if name == 't1' else TIER_NEON[name][1]
        add_catwalk(mb, t, CATWALKS[name], slot, neon)
    # end seam fins
    if name == 't1':
        cols = ('neon_cyan', 'neon_magenta')
    elif name == 't2':
        cols = ('neon_magenta', 'neon_amber')
    elif name == 't3':
        cols = ('neon_amber', 'neon_cyan')
    else:
        cols = ('neon_cyan', 'neon_magenta')
    if seed == 1:
        cols = (cols[1], cols[0])
    add_seam_fins(mb, t, cols)
    # outer face detail
    add_outer_details(mb, t, seed, pipe=(name == 't1'))


def add_base(mb, variant, vp):
    # buried plinth + ground bastion
    v, f = prism_plan(tier_plan(PLINTH), PLINTH['z0'], PLINTH['z1'])
    mb.emit(v, f, PLINTH['mat'], False, 'plinth')
    # front base parapet in segments, clear of tower wings / portals (and waterfall slot)
    pfx = PLINTH['hx_f'] - PLINTH['c'] - 0.0
    gaps = [(tx[0] - 16.2, tx[0] + 16.2) for tx in vp['towers']]
    if vp['waterfall']:
        gaps.append((-17.8, 17.8))
    gaps.sort()
    merged = []
    for a, b in gaps:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    segs = []
    cur = -pfx
    for a, b in merged:
        a = max(a, -pfx); b = min(b, pfx)
        if a - cur > 2.0:
            segs.append((cur, a))
        cur = max(cur, b)
    if pfx - cur > 2.0:
        segs.append((cur, pfx))
    for si, (a, b) in enumerate(segs):
        v, f = box_xdz(a, b, 21.25, 22.45, 4.6, 6.5)
        mb.emit(v, f, 'mega_steel', False, 'base_parapet%d' % si)
        v, f = box_xdz(a, b, 20.75, 22.95, 6.5, 7.7)
        mb.emit(v, f, 'neon_amber', False, 'base_cap%d' % si)
    # ground-level neon on the plinth front (center cyan, side amber)
    d0, d1 = 22.2, 23.75
    z0, z1 = 1.8, 4.2
    v, f = box_xdz(-58.0, 58.0, d0, d1, z0, z1)
    mb.emit(v, f, 'neon_cyan', False, 'base_glow_c')
    for s in (-1.0, 1.0):
        a, b = sorted((s * 61.0, s * 97.0))
        v, f = box_xdz(a, b, d0, d1, z0, z1)
        mb.emit(v, f, 'neon_amber', False, 'base_glow_%d' % int(s))
    # one lower dark steel belt band around plinth front
    v, f = box_xdz(-100.0, 100.0, 22.0, 23.55, -1.6, 1.0)
    mb.emit(v, f, 'mega_steel', False, 'base_belt_lo')



def add_waterfall(mb, vp, top_z=184.0):
    """rimwall_b signature 26 m wide light-waterfall slot, stepping back with the tiers."""
    slot = 13.0          # inner clear half-width of cascade blades
    jamb_o = 17.2
    slot_clear = vp['slot']  # 17.5 (bands split around this)
    spill_z = []
    for ti, t in enumerate(TIERS):
        d = t['d1']
        zvis0 = max(t['z0'] + 2.0, (PLINTH['z1'] + 1.5) if ti == 0 else TIERS[ti - 1]['z1'] + 2.0)
        zvis1 = t['z1'] - 2.2
        # dark recessed backdrop
        v, f = box_xdz(-slot, slot, d - 0.6, d + 0.65, zvis0 - 0.8, zvis1 + 0.8)
        mb.emit(v, f, 'mega_dark', False, 'wf_back%d' % ti)
        # side jambs 3.0 m proud of wall
        for s in (-1.0, 1.0):
            a, b = sorted((s * 13.2, s * jamb_o))
            v, f = box_xdz(a, b, d - 0.6, d + 3.0, zvis0 - 0.8, zvis1 + 0.8)
            mb.emit(v, f, 'mega_steel', False, 'wf_jamb%d_%d' % (ti, int(s)))
        # cascading cyan bars: 5 bars with varied heights and depths
        bars = [(-10.2, 3.4, 0.8, 6.0, 8.0, 1.45),
                (-5.4, 4.6, 3.5, 4.0, 5.0, 1.80),
                (0.0, 5.2, 0.0, 1.0, 1.2, 2.20),
                (5.4, 4.6, 2.5, 5.5, 6.5, 1.80),
                (10.2, 3.4, 4.5, 12.0, 10.0, 1.45)]
        for bi, (xc, bw, bot_off, top_off, top_extra, proud) in enumerate(bars):
            z0 = zvis0 + bot_off
            z1 = zvis1 - top_off
            if z1 - z0 < 4.0:
                continue
            v, f = box_xdz(xc - bw / 2, xc + bw / 2, d + 0.35, d + proud, z0, z1)
            mb.emit(v, f, 'neon_cyan', False, 'wf_bar%d_%d' % (ti, bi))
        # amber nodes on the outer bars
        for s in (-1.0, 1.0):
            zc = 0.5 * (zvis0 + zvis1) + (4.5 if s > 0 else -2.5)
            v, f = box_xdz(s * 10.2 - 1.1, s * 10.2 + 1.1, d + 1.30, d + 2.05, zc - 1.3, zc + 1.3)
            mb.emit(v, f, 'neon_amber', False, 'wf_node%d_%d' % (ti, int(s)))
        # spillway at the top of this tier's slot (over the cornice / parapet)
        zt = t['z1']
        df_slab = d + 1.5
        # trough body across the slot
        v, f = box_xdz(-15.2, 15.2, d + 2.2, d + 4.0, zt - 0.8, zt + 1.1)
        mb.emit(v, f, 'mega_steel', False, 'wf_trough%d' % ti)
        # luminous cyan spill lip (front 0.72 m proud of trough)
        v, f = box_xdz(-14.3, 14.3, d + 3.4, d + 4.72, zt + 0.15, zt + 1.55)
        mb.emit(v, f, 'neon_cyan', False, 'wf_lip%d' % ti)
        # amber outlet blocks on trough top
        for xc in (-9.0, 0.0, 9.0):
            v, f = box_xdz(xc - 1.5, xc + 1.5, d + 2.7, d + 3.75, zt + 1.05, zt + 2.05)
            mb.emit(v, f, 'neon_amber', False, 'wf_out%d_%d' % (ti, int(xc)))
        spill_z.append((zt, d))
    # roof spillway chimney / crown above T4
    d4 = T4['d1']            # -3.0
    zf = 150.6
    # base block (on roof slab, straddling where the slot rises)
    v, f = box_xdz(-11.2, 11.2, d4 - 5.0, d4 + 5.2, 148.6, 159.0)
    mb.emit(v, f, 'mega_steel', False, 'wf_crown_base')
    v, f = box_xdz(-8.0, 8.0, d4 - 3.2, d4 + 4.0, 158.8, 168.8)
    mb.emit(v, f, 'mega_hull', False, 'wf_crown_mid')
    # window band on crown mid front
    v, f = box_xdz(-5.2, 5.2, d4 + 3.4, d4 + 4.75, 160.5, 167.4)
    mb.emit(v, f, 'mega_windows', False, 'wf_crown_win')
    # glowing core
    v, f = box_xdz(-4.2, 4.2, d4 - 1.0, d4 + 5.3, 168.2, 176.4)
    mb.emit(v, f, 'neon_cyan', False, 'wf_crown_core')
    # amber band
    v, f = box_xdz(-5.0, 5.0, d4 - 1.4, d4 + 5.95, 171.8, 173.5)
    mb.emit(v, f, 'neon_amber', False, 'wf_crown_band')
    # cap
    v, f = box_xdz(-6.2, 6.2, d4 - 2.2, d4 + 6.5, 176.0, 178.2)
    mb.emit(v, f, 'mega_trim', False, 'wf_crown_cap')
    # beacon + mast
    v, f = box_xdz(-2.6, 2.6, d4 + 1.0, d4 + 4.2, 177.0, 180.0)
    mb.emit(v, f, 'neon_red', False, 'wf_crown_beacon')
    v, f, sm = cyl_z(0.0, d4 + 2.6, 177.5, top_z, 0.85, 0.32, 8, 0.2)
    mb.emit(v, f, 'mega_steel', sm, 'wf_crown_mast')
    v, f, sm = cyl_z(0.0, d4 + 2.6, top_z - 3.6, top_z - 1.5, 1.4, 1.4, 10, 0.1)
    mb.emit(v, f, 'neon_red', sm, 'wf_crown_collar')


def build_module(variant):
    vp = variant_params(variant)
    mb = MB('rimwall_' + variant)
    seed = vp['seed']
    # 1. base / plinth
    add_base(mb, variant, vp)
    # 2. main tiers + all facade systems
    for t in TIERS:
        v, f = prism_plan(tier_plan(t), t['z0'], t['z1'])
        mb.emit(v, f, t['mat'], False, t['name'] + '_body')
        add_tier_details(mb, t, variant, vp)
    # 3. buttress towers
    for ti, (xt, topz, scol, acol) in enumerate(vp['towers']):
        add_tower(mb, xt, topz, scol, acol, 'tw%d_%d' % (seed, ti),
                  w0=29.0 if ti == len(vp['towers']) // 2 else 28.0, portal=True)
    # 4. terrace props
    # T1 terrace: floor 48.6, wall T2 d1=9.5, parapet inner ~16.3 -> center 12.9
    if variant == 'a':
        xs_t1 = [-56.0, -45.0, -34.0, -25.0, 25.0, 34.0, 45.0, 56.0]
        xs_t2 = [-54.0, -42.0, -30.0, 30.0, 42.0, 54.0]
        xs_t3 = [-54.0, -42.0, -30.0, 30.0, 42.0, 54.0]
    else:
        xs_t1 = [-56.0, -45.0, -34.0, -26.0, 26.0, 34.0, 45.0, 56.0]
        xs_t2 = [-54.0, -42.0, -30.0, 30.0, 42.0, 54.0]
        xs_t3 = [-54.0, -42.0, -30.0, 30.0, 42.0, 54.0]
    add_terrace_props(mb, 48.6, 12.9, xs_t1, 4.9, seed + 0, 'mega_hull')
    add_terrace_props(mb, 87.1, 6.3, xs_t2, 4.0, seed + 3, 'mega_steel')
    add_terrace_props(mb, 121.1, 0.0, xs_t3, 3.0, seed + 5, 'mega_hull')
    # 5. light waterfall for variant b
    if vp['waterfall']:
        add_waterfall(mb, vp, top_z=184.0)
    # 6. roof platform, equipment, masts
    add_roof_platform(mb, seed, vp['accent_main'], vp['accent_alt'])
    return mb, vp


def build_all():
    a, vpa = build_module('a')
    b, vpb = build_module('b')
    return a, b


# ---------------------------------------------------------------------------
# dry-run diagnostics: degenerate check + coplanar-overlap self-check
# ---------------------------------------------------------------------------
def transformed_verts_for_audit(mb, node_offset_x=0.0):
    # MB.verts are Blender coords (x, -d, z). Node offset in glTF X == Blender X.
    return [(p[0] + node_offset_x, p[1], p[2]) for p in mb.verts]


def coplanar_selfcheck(mb_a, mb_b, size=GLOBAL_SIZE, verbose=True, max_report=30):
    """Port of visual_audit.py's coplanar overlap detector for both nodes together."""
    verts = transformed_verts_for_audit(mb_a, 0.0) + transformed_verts_for_audit(mb_b, OFFSET_B)
    faces = []
    for mb, off in ((mb_a, 0), (mb_b, len(mb_a.verts))):
        for f, tag in zip(mb.faces, mb.ftag):
            faces.append(([off + i for i in f], tag))
    buckets = {}
    all_polys = []
    dbk = max(1e-3, size * 0.0005)
    for fi, (f, tag) in enumerate(faces):
        vs = [verts[i] for i in f]
        av = newell_area_vec(vs)
        L = vlen(av)
        if L < 1e-12:
            continue
        n = (av[0] / L, av[1] / L, av[2] / L)
        d = vdot(n, vs[0])
        key = (round(n[0] * 50), round(n[1] * 50), round(n[2] * 50), round(d / dbk))
        buckets.setdefault(key, []).append((fi, vs, n, tag))
        all_polys.append((fi, vs, n, tag))
    copl_tol = max(0.0008, size * 0.0008)
    eps2 = max(1e-5, (size * 0.0005) ** 2)

    def tris2(pts2):
        return [(pts2[0], pts2[i], pts2[i + 1]) for i in range(1, len(pts2) - 1)]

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
                        tt = sp / (sp - sc)
                        out.append((prev[0] + tt * (cur[0] - prev[0]), prev[1] + tt * (cur[1] - prev[1])))
                    out.append(cur)
                elif sp >= 0:
                    tt = sp / (sp - sc)
                    out.append((prev[0] + tt * (cur[0] - prev[0]), prev[1] + tt * (cur[1] - prev[1])))
                prev = cur; sp = sc
        return abs(area2(out)) if len(out) >= 3 else 0.0

    recs = []
    for key, items in buckets.items():
        if len(items) < 2 or len(items) > 4000:
            continue
        n = items[0][2]
        ax = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
        u = vnorm(vcross(n, ax))
        vv = vnorm(vcross(n, u))
        proj = {}
        for (fi, vs, nn, tag) in items:
            pts2 = [(vdot(p, u), vdot(p, vv)) for p in vs]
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
                    if dd > dev:
                        dev = dd
                if dev > copl_tol:
                    continue
                area = 0.0
                for t1 in tris2(ab[4]):
                    ax0 = min(p[0] for p in t1); ax1 = max(p[0] for p in t1)
                    ay0 = min(p[1] for p in t1); ay1 = max(p[1] for p in t1)
                    for t2 in tris2(bb[4]):
                        if max(p[0] for p in t2) <= ax0 or min(p[0] for p in t2) >= ax1:
                            continue
                        if max(p[1] for p in t2) <= ay0 or min(p[1] for p in t2) >= ay1:
                            continue
                        area += clip_area(t1, t2)
                if area > eps2:
                    ctr = [sum(p[k] for p in arr[ii][1]) / len(arr[ii][1]) for k in range(3)]
                    recs.append(dict(a=arr[ii][3], b=arr[jj][3], area=round(area, 4),
                                     dev=round(dev, 4), pt=[round(c, 2) for c in ctr],
                                     n=[round(x, 3) for x in n1]))
    recs.sort(key=lambda r: -r['area'])
    if verbose:
        print('COPLANAR pairs=%d area_total=%.3f  (tol=%.3f eps2=%.5f)' % (
            len(recs), sum(r['area'] for r in recs), copl_tol, eps2))
        for r in recs[:max_report]:
            print('  COPL', r)
    return recs


def check_degenerate(mb_a, mb_b, size=GLOBAL_SIZE):
    thr = max(1e-9, size * size * 1e-9)
    bad = []
    for mb, off in ((mb_a, 0.0), (mb_b, OFFSET_B)):
        for f, tag in zip(mb.faces, mb.ftag):
            vs = [(mb.verts[i][0] + off, mb.verts[i][1], mb.verts[i][2]) for i in f]
            av = newell_area_vec(vs)
            ar = vlen(av) * 0.5
            if ar <= thr:
                bad.append((tag, round(ar, 7)))
    return bad, thr


def report():
    t0 = __import__('time').time()
    a, vpa = build_module('a')
    b, vpb = build_module('b')
    for mb in (a, b):
        st = mb.stats()
        print('MODULE %-10s parts=%4d tris=%5d verts(design/pre-export)=%5d  x=[%.1f,%.1f] d=[%.1f,%.1f] z=[%.1f,%.1f]' % (
            mb.name, st['parts'], st['ntris'], st['nverts'], st['xmin'], st['xmax'], st['dmin'], st['dmax'], st['zmin'], st['zmax']))
    print('TOTAL tris=%d  (budgets: each<=7500, sum<=14000)' % (a.ntris + b.ntris))
    bad, thr = check_degenerate(a, b)
    print('DEGENERATE faces=%d (thr=%.6f m2)' % (len(bad), thr))
    for x in bad[:20]:
        print('  DEG', x)
    recs = coplanar_selfcheck(a, b, verbose=True)
    # node b translation check
    print('NODE rimwall_a offset x=0.0 ; rimwall_b offset x=%.1f (modular kit spread)' % OFFSET_B)
    print('DRY_DONE %.2fs' % (__import__('time').time() - t0))
    return a, b


if __name__ == '__main__':
    report()
