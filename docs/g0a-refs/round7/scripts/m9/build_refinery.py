"""Build mega_refinery.glb - RED STARBASE Round 7, m9 "refinery chimney forest".

Deterministic, headless Blender build from scratch (no external inputs except the
self-generated window emissive texture from scripts/make_windows_tex.py).

Layout piece: origin = plant base centre on the ground plane (Blender z=0 ->
glTF y=0), buried foundations reach z=-30 m.  Site footprint ~340 x 260 m.
Nodes (each an independent mesh object placed in site coordinates):
    stack_1, stack_2, stack_3, stack_4   chimney shafts 110/160/210/260 m
    cooling_a, cooling_b                 hyperbolic cooling towers 90 m
    furnace                              stepped furnace block 60x40x32 m
    pipe_rack_1, pipe_rack_2             120 m multi-deck pipe galleries
    refinery_base                        site slab (-30..0 m), roads, aux plant, pipe network

Run:
  PYTHONHASHSEED=0 blender --background --python scripts/build_refinery.py
  (wraps: scripts/build.sh)

Conventions: Blender Z-up, glTF export with export_yup=True; materials use the
shared Round-7 palette names only (10 of them); every part is a closed manifold
solid, outward oriented by signed volume, smooth shading on curved surfaces,
box-projected UVs.
"""
import json
import math
import os
import shutil
import struct
import subprocess
import sys
from math import atan2, cos, pi, radians, sin, sqrt, tau

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(os.path.join(HERE, "..", "out"))
TMP_DIR = os.path.abspath(os.path.join(HERE, "..", "tmp"))
TEX_PNG = os.path.join(TMP_DIR, "windows_tex.png")
GLB_PATH = os.path.join(OUT_DIR, "mega_refinery.glb")

# ---------------------------------------------------------------------------
# shared material palette (rule 7) -- names/values are the contract
# ---------------------------------------------------------------------------
PALETTE = {
    # name: (base rgb, metallic, roughness, emission rgb or None, emission strength)
    "mega_dark":    ((0.015, 0.016, 0.022), 0.35, 0.55, None, 0.0),
    "mega_steel":   ((0.075, 0.085, 0.110), 0.85, 0.32, None, 0.0),
    "mega_hull":    ((0.160, 0.170, 0.200), 0.25, 0.68, None, 0.0),
    "mega_rust":    ((0.210, 0.100, 0.055), 0.40, 0.80, None, 0.0),
    "mega_trim":    ((0.300, 0.320, 0.360), 0.70, 0.40, None, 0.0),
    "neon_cyan":    ((0.008, 0.010, 0.014), 0.00, 0.35, (0.05, 0.92, 1.00), 5.0),
    "neon_amber":   ((0.012, 0.008, 0.005), 0.00, 0.35, (1.00, 0.42, 0.05), 4.5),
    "neon_red":     ((0.012, 0.006, 0.005), 0.00, 0.35, (1.00, 0.05, 0.03), 6.0),
    "mega_windows": ((0.006, 0.007, 0.010), 0.15, 0.45, "TEX", 2.6),
}
MAT_ORDER = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_trim",
             "neon_cyan", "neon_amber", "neon_red", "mega_windows"]
UV_TILE = {"mega_windows": 16.0}
UV_TILE_DEFAULT = 8.0

# ---------------------------------------------------------------------------
# geometry accumulator
# ---------------------------------------------------------------------------


class Geo:
    """Collects closed shells (per-material sections) for one node object."""

    def __init__(self, name):
        self.name = name
        self.order = []
        self.secs = {}
        self.n_shells = 0

    def add(self, mat, verts, faces, smooth=False):
        self.add_shell(verts, [(mat, tuple(f), smooth) for f in faces])

    def add_shell(self, verts, faces):
        """faces: list of (mat, index_tuple, smooth_bool).  The whole list is
        one closed shell; it is oriented outward via its signed volume and
        then split into per-material sections."""
        vv = [(round(float(v[0]), 4), round(float(v[1]), 4), round(float(v[2]), 4)) for v in verts]
        # degenerate / zero-area guard
        for mat, f, sm in faces:
            if len(set(f)) != len(f):
                raise ValueError("repeated vertex in face")
            a = Vector(vv[f[0]])
            area = 0.0
            for i in range(1, len(f) - 1):
                area += (Vector(vv[f[i]]) - a).cross(Vector(vv[f[i + 1]]) - a).length * 0.5
            if area <= 1e-5:
                raise ValueError("degenerate face in %s (%s): area=%g" % (self.name, mat, area))
        vol = 0.0
        for mat, f, sm in faces:
            v0 = Vector(vv[f[0]])
            for i in range(1, len(f) - 1):
                vol += v0.dot(Vector(vv[f[i]]).cross(Vector(vv[f[i + 1]])))
        vol /= 6.0
        if abs(vol) <= 1e-4:
            raise ValueError("closed shell with ~zero volume in %s: %g" % (self.name, vol))
        flip = vol < 0.0
        by_mat = {}
        mat_order = []
        for mat, f, sm in faces:
            if mat not in by_mat:
                by_mat[mat] = []
                mat_order.append(mat)
            by_mat[mat].append((f, sm))
        for mat in mat_order:
            if mat not in self.secs:
                self.secs[mat] = {"v": [], "f": [], "s": []}
                self.order.append(mat)
            sec = self.secs[mat]
            off = len(sec["v"])
            sec["v"].extend(vv)
            for f, sm in by_mat[mat]:
                ff = f[::-1] if flip else f
                sec["f"].append(tuple(off + i for i in ff))
                sec["s"].append(bool(sm))
        self.n_shells += 1


# ---------------------------------------------------------------------------
# low-level closed-solid primitives
# ---------------------------------------------------------------------------
def ring_xy(cx, cy, z, r, n, phase=0.0):
    return [(cx + r * cos(phase + tau * k / n), cy + r * sin(phase + tau * k / n), z) for k in range(n)]


def box(g, mat, x0, x1, y0, y1, z0, z1, smooth=False):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    g.add(mat, v, f, smooth)


def obox(g, mat, c, ex, ey, ez):
    c = Vector(c)
    ex = Vector(ex)
    ey = Vector(ey)
    ez = Vector(ez)
    v = []
    for sz in (-1, 1):
        for sy in (-1, 1):
            for sx in (-1, 1):
                v.append(tuple(c + ex * sx + ey * sy + ez * sz))
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]
    g.add(mat, v, f)


def _tess_cap(pts2d):
    """Triangulate a simple 2D polygon -> list of index triples with CCW winding."""
    tris = tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in pts2d]])
    out = []
    for t in tris:
        a, b, c = int(t[0]), int(t[1]), int(t[2])
        pa, pb, pc = pts2d[a], pts2d[b], pts2d[c]
        nz = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
        if nz < 0:
            b, c = c, b
        elif abs(nz) < 1e-12:
            continue
        out.append((a, b, c))
    return out


def poly_area2(pts2d):
    s = 0.0
    for i in range(len(pts2d)):
        x1, y1 = pts2d[i]
        x2, y2 = pts2d[(i + 1) % len(pts2d)]
        s += x1 * y2 - x2 * y1
    return s * 0.5


def ensure_ccw(pts2d):
    pts2d = [(float(p[0]), float(p[1])) for p in pts2d]
    if poly_area2(pts2d) < 0:
        pts2d.reverse()
    return pts2d


def frustum(g, mat, p0, p1, z0, z1, smooth=False, mat_caps=None, smooth_caps=False):
    """Closed prism/frustum between two CCW 2D polygons at z0 and z1."""
    p0 = ensure_ccw(p0)
    p1 = ensure_ccw(p1)
    n = len(p0)
    if len(p1) != n:
        raise ValueError("frustum ring count mismatch")
    v = [(p[0], p[1], z0) for p in p0] + [(p[0], p[1], z1) for p in p1]
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mat, (k, k2, n + k2, n + k), smooth))
    mc = mat_caps or mat
    for (a, b, c) in _tess_cap(p0):
        faces.append((mc, (c, b, a), smooth_caps))  # bottom faces -Z
    for (a, b, c) in _tess_cap(p1):
        faces.append((mc, (n + a, n + b, n + c), smooth_caps))  # top faces +Z
    g.add_shell(v, faces)


def lathe(g, mat, cx, cy, rings, n=16, smooth=True, cap_bottom=True, cap_top=True,
          mat_top=None, mat_bands=None, phase=0.0):
    """Closed lathe solid.  rings = [(z, r), ...] bottom -> top (r > 0)."""
    nr = len(rings)
    v = []
    for (z, r) in rings:
        v.extend(ring_xy(cx, cy, z, r, n, phase))
    faces = []
    for i in range(nr - 1):
        m = mat_bands[i] if mat_bands else mat
        for k in range(n):
            k2 = (k + 1) % n
            faces.append((m, (i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k), smooth))
    if cap_bottom:
        faces.append((mat, tuple(reversed(range(n))), False))
    if cap_top:
        mt = mat_top or mat
        faces.append((mt, tuple((nr - 1) * n + k for k in range(n)), False))
    g.add_shell(v, faces)


def ring_band(g, mat, cx, cy, z0, z1, ri0, ro0, ri1, ro1, n=16, smooth_side=True,
              mat_top=None, mat_bottom=None, mat_inner=None, mat_outer=None, phase=0.0):
    """Closed annular band (4 surfaces: outer wall, top, inner wall, bottom)."""
    A = ring_xy(cx, cy, z0, ri0, n, phase)
    B = ring_xy(cx, cy, z0, ro0, n, phase)
    C = ring_xy(cx, cy, z1, ro1, n, phase)
    D = ring_xy(cx, cy, z1, ri1, n, phase)
    v = A + B + C + D
    off = lambda loop, k: loop * n + (k % n)
    faces = []
    mo = mat_outer or mat
    mt = mat_top or mat
    mi = mat_inner or mat
    mb = mat_bottom or mat
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mo, (off(1, k), off(1, k2), off(2, k2), off(2, k)), smooth_side))   # outer
        faces.append((mt, (off(2, k), off(2, k2), off(3, k2), off(3, k)), False))        # top
        faces.append((mi, (off(3, k), off(3, k2), off(0, k2), off(0, k)), smooth_side))   # inner
        faces.append((mb, (off(0, k), off(0, k2), off(1, k2), off(1, k)), False))        # bottom
    g.add_shell(v, faces)


def tube(g, mat, a, b, ra, rb=None, n=12, smooth=True):
    """Closed cylinder / frustum / cone between points a and b."""
    a = Vector(a)
    b = Vector(b)
    rb = ra if rb is None else rb
    d = b - a
    L = d.length
    if L < 1e-6:
        raise ValueError("zero-length tube")
    axis = d / L
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    v = []
    for k in range(n):
        th = tau * k / n
        off = u * (cos(th) * ra) + w * (sin(th) * ra)
        v.append(tuple(a + off))
    for k in range(n):
        th = tau * k / n
        off = u * (cos(th) * rb) + w * (sin(th) * rb)
        v.append(tuple(b + off))
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mat, (k, k2, n + k2, n + k), smooth))
    faces.append((mat, tuple(reversed(range(n))), False))
    faces.append((mat, tuple(n + k for k in range(n)), False))
    g.add_shell(v, faces)


def cone(g, mat, base, tip, r, n=10, smooth=True):
    base = Vector(base)
    tip = Vector(tip)
    d = tip - base
    L = d.length
    axis = d / L
    ref = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    w = axis.cross(u).normalized()
    v = []
    for k in range(n):
        th = tau * k / n
        v.append(tuple(base + u * (cos(th) * r) + w * (sin(th) * r)))
    v.append(tuple(tip))
    apex = n
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mat, (k, k2, apex), smooth))
    faces.append((mat, tuple(reversed(range(n))), False))
    g.add_shell(v, faces)


def arc_band(g, mat, cx, cy, z0, z1, ri, ro, a0, a1, n=5, smooth_side=True):
    """Closed solid arc band segment (rectangular cross-section swept over [a0,a1])."""
    def rp(r, z, ang):
        return (cx + r * cos(ang), cy + r * sin(ang), z)
    v = []
    angs = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
    A = [rp(ri, z0, a) for a in angs]
    B = [rp(ro, z0, a) for a in angs]
    C = [rp(ro, z1, a) for a in angs]
    D = [rp(ri, z1, a) for a in angs]
    v = A + B + C + D
    m = n + 1
    ix = lambda loop, k: loop * m + k
    faces = []
    for k in range(n):
        faces.append((mat, (ix(1, k), ix(1, k + 1), ix(2, k + 1), ix(2, k)), smooth_side))
        faces.append((mat, (ix(2, k), ix(2, k + 1), ix(3, k + 1), ix(3, k)), False))
        faces.append((mat, (ix(3, k), ix(3, k + 1), ix(0, k + 1), ix(0, k)), smooth_side))
        faces.append((mat, (ix(0, k), ix(0, k + 1), ix(1, k + 1), ix(1, k)), False))
    faces.append((mat, (ix(0, 0), ix(1, 0), ix(2, 0), ix(3, 0)), False))
    faces.append((mat, (ix(0, n), ix(3, n), ix(2, n), ix(1, n)), False))
    g.add_shell(v, faces)


def sphere(g, mat, c, r, n=16, m=8, smooth=True):
    cx, cy, cz = c
    v = [(cx, cy, cz - r)]
    for i in range(1, m):
        phi = -pi / 2 + pi * i / m
        rr = r * cos(phi)
        zz = cz + r * sin(phi)
        for k in range(n):
            th = tau * k / n
            v.append((cx + rr * cos(th), cy + rr * sin(th), zz))
    v.append((cx, cy, cz + r))
    top = len(v) - 1

    def idx(i, k):
        return 1 + (i - 1) * n + (k % n)
    faces = []
    for k in range(n):
        faces.append((mat, (0, idx(1, k + 1), idx(1, k)), smooth))
    for i in range(1, m - 1):
        for k in range(n):
            faces.append((mat, (idx(i, k), idx(i, k + 1), idx(i + 1, k + 1), idx(i + 1, k)), smooth))
    for k in range(n):
        faces.append((mat, (top, idx(m - 1, k), idx(m - 1, k + 1)), smooth))
    g.add_shell(v, faces)


def extrude_poly(g, mat, pts2d, p_at, along):
    """Extrude a CCW 2D polygon along `along`; p_at(s, z, w) maps to 3D."""
    pts2d = ensure_ccw(pts2d)
    n = len(pts2d)
    v = [p_at(s, z, -1.0) for (s, z) in pts2d] + [p_at(s, z, 1.0) for (s, z) in pts2d]
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mat, (k, k2, n + k2, n + k), False))
    for (a, b, c) in _tess_cap(pts2d):
        faces.append((mat, (c, b, a), False))       # w=-1 cap faces -along
        faces.append((mat, (n + a, n + b, n + c), False))  # w=+1 cap faces +along
    g.add_shell(v, faces)


def rect_poly(cx, cy, wx, wy, ch=0.0):
    hx, hy = wx * 0.5, wy * 0.5
    if ch <= 1e-6:
        return [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]
    return [(cx - hx + ch, cy - hy), (cx + hx - ch, cy - hy), (cx + hx, cy - hy + ch),
            (cx + hx, cy + hy - ch), (cx + hx - ch, cy + hy), (cx - hx + ch, cy + hy),
            (cx - hx, cy + hy - ch), (cx - hx, cy - hy + ch)]


def poly_ring_band(g, mat, outer, inner, z0, z1, smooth_side=False, mat_top=None):
    """Closed band between two CCW polygons (same vertex count): walls + top + bottom rims."""
    outer = ensure_ccw(outer)
    inner = ensure_ccw(inner)
    n = len(outer)
    A = [(x, y, z0) for x, y in inner]
    B = [(x, y, z0) for x, y in outer]
    C = [(x, y, z1) for x, y in outer]
    D = [(x, y, z1) for x, y in inner]
    v = A + B + C + D
    ix = lambda loop, k: loop * n + (k % n)
    mt = mat_top or mat
    faces = []
    for k in range(n):
        k2 = (k + 1) % n
        faces.append((mat, (ix(1, k), ix(1, k2), ix(2, k2), ix(2, k)), smooth_side))
        faces.append((mt, (ix(2, k), ix(2, k2), ix(3, k2), ix(3, k)), False))
        faces.append((mat, (ix(3, k), ix(3, k2), ix(0, k2), ix(0, k)), smooth_side))
        faces.append((mat, (ix(0, k), ix(0, k2), ix(1, k2), ix(1, k)), False))
    g.add_shell(v, faces)


# ---------------------------------------------------------------------------
# site layout
# ---------------------------------------------------------------------------
STACKS = [
    dict(name="stack_1", pos=(-126.0, -72.0), H=110.0, R0=6.0, R1=3.6,
         plats=[34.0, 68.0, 102.0], torch=False, lad=radians(-82.0)),
    dict(name="stack_2", pos=(-138.0, 30.0), H=160.0, R0=6.8, R1=4.0,
         plats=[38.0, 76.0, 114.0, 152.0], torch=False, lad=radians(-102.0)),
    dict(name="stack_3", pos=(-88.0, 88.0), H=210.0, R0=7.6, R1=4.4,
         plats=[40.0, 80.0, 120.0, 160.0, 200.0], torch=True, lad=radians(-104.0)),
    dict(name="stack_4", pos=(-32.0, 98.0), H=260.0, R0=9.0, R1=5.0,
         plats=[40.0, 80.0, 120.0, 160.0, 200.0, 240.0], torch=True, lad=radians(-98.0)),
]
COOLINGS = [
    dict(name="cooling_a", pos=(58.0, 72.0)),
    dict(name="cooling_b", pos=(122.0, 16.0)),
]
FURNACE_POS = (-25.0, -55.0)
RACK_1 = dict(name="pipe_rack_1", origin=(-100.0, -92.0), axis="x", length=120.0)
RACK_2 = dict(name="pipe_rack_2", origin=(34.0, -86.0), axis="y", length=120.0)


# ---------------------------------------------------------------------------
# stacks
# ---------------------------------------------------------------------------
def build_stack(g, cfg):
    cx, cy = cfg["pos"]
    H, R0, R1 = cfg["H"], cfg["R0"], cfg["R1"]
    th = cfg["lad"]

    def R(z):
        return R0 + (R1 - R0) * (z / H)

    # foundation pad (buried into site slab), plinth and tapered shaft
    lathe(g, "mega_steel", cx, cy, [(-0.85, R0 + 4.8), (0.35, R0 + 4.4)], n=20, smooth=True)
    lathe(g, "mega_dark", cx, cy, [(-1.35, R0 + 2.1), (0.9, R0 + 1.75), (3.0, R0 + 1.25)], n=20, smooth=True)
    shaft = [(-1.8, R(-1.8)), (H * 0.34, R(H * 0.34)), (H * 0.68, R(H * 0.68)), (H - 0.4, R(H - 0.4))]
    lathe(g, "mega_hull", cx, cy, shaft, n=20, smooth=True)

    # structural collars (dark / rust) and glowing amber hazard band near the top
    for zc, hh, ext, mat in [(H * 0.33, 2.4, 0.55, "mega_dark"), (H * 0.66, 2.1, 0.45, "mega_rust")]:
        ring_band(g, mat, cx, cy, zc, zc + hh, R(zc) - 0.7, R(zc) + ext,
                  R(zc + hh) - 0.7, R(zc + hh) + ext, n=16)
    za, zb = H - 15.6, H - 13.4
    ring_band(g, "neon_amber", cx, cy, za, zb, R(za) - 0.85, R(za) + 0.42,
              R(zb) - 0.85, R(zb) + 0.42, n=16)
    # glowing base collar on the plinth (amber ring at yard level)
    ring_band(g, "neon_amber", cx, cy, 1.7, 2.7, R0 + 0.9, R0 + 1.95, R0 + 0.9, R0 + 1.95, n=16)

    # maintenance platforms + railing bands
    for zp in cfg["plats"]:
        r = R(zp)
        ring_band(g, "mega_steel", cx, cy, zp - 0.25, zp + 0.25, r - 0.9, r + 3.3,
                  r - 0.9, r + 3.3, n=16)
        ring_band(g, "mega_trim", cx, cy, zp - 0.75, zp + 1.30, r + 2.55, r + 2.85,
                  r + 2.55, r + 2.85, n=16)

    # caged ladder following the cone slope
    er = Vector((cos(th), sin(th), 0.0))
    et = Vector((-sin(th), cos(th), 0.0))
    pa = Vector((cx, cy, 0.9)) + er * (R(0.9) + 0.12)
    pb = Vector((cx, cy, H - 2.0)) + er * (R(H - 2.0) + 0.12)
    d = pb - pa
    obox(g, "mega_steel", (pa + pb) * 0.5, er * 0.36, et * 0.75, d.normalized() * (d.length * 0.5))
    nh = 6
    for i in range(nh):
        zc = H * (0.14 + 0.74 * i / (nh - 1))
        rr = R(zc)
        arc_band(g, "mega_steel", cx, cy, zc - 0.45, zc + 0.45, rr + 0.25, rr + 1.2,
                 th - 0.62, th + 0.62, n=5)

    # side riser pipe bundles + brackets
    for dth, pr, pmat in [(1.05, 0.46, "mega_rust"), (1.32, 0.36, "mega_trim"), (-0.95, 0.40, "mega_steel")]:
        pth = th + dth
        e = Vector((cos(pth), sin(pth), 0.0))
        z0p, z1p = 0.8, H * 0.86
        a = Vector((cx, cy, z0p)) + e * (R(z0p) + 0.18)
        b = Vector((cx, cy, z1p)) + e * (R(z1p) + 0.18)
        tube(g, pmat, a, b, pr, pr * 0.9, n=12)
        tang = Vector((-e.y, e.x, 0.0))
        for zb_ in (H * 0.24, H * 0.58):
            rr = R(zb_)
            c = Vector((cx, cy, zb_)) + e * (rr + 0.18)
            obox(g, "mega_steel", c, e * 0.62, tang * 0.22, Vector((0, 0, 0.24)))

    if cfg["torch"]:
        # flared crown collar + amber torch ring + flames + core flame
        ring_band(g, "mega_dark", cx, cy, H - 2.2, H + 1.6, R1 - 0.6, R1 + 0.9,
                  R1 - 0.4, R1 + 1.9, n=16)
        ring_band(g, "neon_amber", cx, cy, H + 1.15, H + 2.85, R1 + 1.25, R1 + 1.95,
                  R1 + 1.25, R1 + 1.95, n=16)
        for i in range(6):
            ang = tau * i / 6 + 0.3
            bx, by = cx + (R1 + 1.6) * cos(ang), cy + (R1 + 1.6) * sin(ang)
            cone(g, "neon_amber", (bx, by, H + 2.2), (bx, by, H + 4.7), 0.5, n=8)
        tube(g, "neon_amber", (cx, cy, H - 2.0), (cx, cy, H + 5.0), 1.5, 0.5, n=12)
        # beacon mast standing on the crown rim
        ang = 0.7
        mx, my = cx + (R1 + 1.0) * cos(ang), cy + (R1 + 1.0) * sin(ang)
        tube(g, "mega_steel", (mx, my, H + 0.8), (mx, my, H + 6.6), 0.32, 0.24, n=12)
        tube(g, "neon_red", (mx, my, H + 6.3), (mx, my, H + 7.8), 0.62, n=12)
    else:
        tube(g, "mega_steel", (cx, cy, H - 1.5), (cx, cy, H + 6.0), 0.42, 0.28, n=12)
        tube(g, "neon_red", (cx, cy, H + 5.7), (cx, cy, H + 7.3), 0.7, n=12)


# ---------------------------------------------------------------------------
# cooling towers
# ---------------------------------------------------------------------------
def build_cooling(g, cfg):
    cx, cy = cfg["pos"]
    N = 44
    H = 90.0
    A = 13.0 / (54.0 ** 2)

    def ro(z):
        if z < 0.0:
            return 34.0 - z * 0.35
        return 21.0 + A * (z - 54.0) ** 2

    # pad
    lathe(g, "mega_steel", cx, cy, [(-0.85, 37.6), (0.35, 37.2)], n=32, smooth=True)

    zs_out = [-1.25, 0.0, 5.0, 16.0, 30.0, 43.0, 54.0, 64.0, 76.0, 90.0]
    zs_in = [-1.25, 20.0, 42.0, 54.0, 72.0, 90.0]
    t = 1.5
    no, ni = len(zs_out), len(zs_in)
    v = []
    for z in zs_out:
        v.extend(ring_xy(cx, cy, z, ro(z), N))
    for z in zs_in:
        v.extend(ring_xy(cx, cy, z, ro(z) - t, N))
    io = lambda i, k: i * N + (k % N)
    ii = lambda i, k: no * N + i * N + (k % N)
    faces = []
    for i in range(no - 1):
        for k in range(N):
            k2 = (k + 1) % N
            faces.append(("mega_hull", (io(i, k), io(i, k2), io(i + 1, k2), io(i + 1, k)), True))
    for i in range(ni - 1):
        m = "neon_cyan" if i == ni - 2 else "mega_dark"
        for k in range(N):
            k2 = (k + 1) % N
            faces.append((m, (ii(i + 1, k), ii(i + 1, k2), ii(i, k2), ii(i, k)), True))
    for k in range(N):
        k2 = (k + 1) % N
        faces.append(("neon_cyan", (io(no - 1, k), io(no - 1, k2), ii(ni - 1, k2), ii(ni - 1, k)), False))
        faces.append(("mega_dark", (io(0, k), ii(0, k), ii(0, k2), io(0, k2)), False))
    g.add_shell(v, faces)

    # glowing top lip ring (protrudes from the outer rim)
    r_top = ro(90.0)
    ring_band(g, "neon_cyan", cx, cy, 88.6, 90.5, r_top - 0.7, r_top + 0.55,
              r_top - 0.7, r_top + 0.55, n=N)
    # amber base collar ring at yard level
    ring_band(g, "neon_amber", cx, cy, 2.0, 3.2, 32.2, 33.3, 32.2, 33.3, n=N)

    # vertical ribs (12) swept along the hyperboloid
    zs_rib = [-0.35, 20.0, 40.0, 54.0, 70.0, 91.0]
    for k in range(12):
        ang = radians(15.0) + tau * k / 12
        e = Vector((cos(ang), sin(ang), 0.0))
        tg = Vector((-sin(ang), cos(ang), 0.0))
        rv = []
        for z in zs_rib:
            rr = ro(z)
            base = Vector((cx, cy, z))
            rv.append(tuple(base + e * (rr - 0.35) - tg * 0.55))
            rv.append(tuple(base + e * (rr - 0.35) + tg * 0.55))
            rv.append(tuple(base + e * (rr + 0.80) + tg * 0.55))
            rv.append(tuple(base + e * (rr + 0.80) - tg * 0.55))
        faces = []
        for i in range(len(zs_rib) - 1):
            a0 = i * 4
            b0 = (i + 1) * 4
            for c in range(4):
                c2 = (c + 1) % 4
                faces.append(("mega_steel", (a0 + c, a0 + c2, b0 + c2, b0 + c), False))
        faces.append(("mega_steel", (3, 2, 1, 0), False))
        top = (len(zs_rib) - 1) * 4
        faces.append(("mega_steel", (top, top + 1, top + 2, top + 3), False))
        g.add_shell(rv, faces)

    # horizontal ring beams (2)
    for z0b, z1b in [(36.5, 39.0), (67.5, 69.8)]:
        zc = (z0b + z1b) * 0.5
        rr = ro(zc)
        ring_band(g, "mega_steel", cx, cy, z0b, z1b, rr - 0.6, rr + 0.55,
                  rr - 0.6, rr + 0.55, n=28)

    # inclined base struts
    for k in range(16):
        ang = tau * (k + 0.5) / 16
        e = Vector((cos(ang), sin(ang), 0.0))
        tg = Vector((-sin(ang), cos(ang), 0.0))
        p0 = Vector((cx, cy, 0.25)) + e * 35.3
        p1 = Vector((cx, cy, 7.4)) + e * (ro(7.4) - 0.35)
        d = p1 - p0
        L = d.length
        ez = (p1 - p0).normalized() * (L * 0.5 + 0.35)
        obox(g, "mega_steel", (p0 + p1) * 0.5, e * 0.42, tg * 0.36, ez)


# ---------------------------------------------------------------------------
# furnace
# ---------------------------------------------------------------------------
def build_furnace(g, cfg):
    fx, fy = cfg["pos"]
    hx, hy = 30.0, 20.0

    # pad + main chamfered block + plinth skirt (staggered bottoms: 0.5 m apart min)
    p_pad = rect_poly(fx, fy, 68.0, 48.0, 4.0)
    frustum(g, "mega_steel", p_pad, p_pad, -0.85, 0.35)
    p_main = rect_poly(fx, fy, 60.0, 40.0, 3.0)
    frustum(g, "mega_hull", p_main, p_main, -2.1, 22.0)
    frustum(g, "mega_dark", rect_poly(fx, fy, 62.0, 42.0, 3.2), rect_poly(fx, fy, 60.5, 40.5, 3.05), -1.35, 5.2)

    # stepped upper blocks
    frustum(g, "mega_dark", rect_poly(fx, fy, 50.0, 30.0, 2.6), rect_poly(fx, fy, 44.0, 25.0, 2.4), 20.4, 30.2)
    frustum(g, "mega_hull", rect_poly(fx, fy, 32.0, 18.0, 2.2), rect_poly(fx, fy, 25.0, 13.0, 2.0), 28.6, 34.2)
    box(g, "mega_steel", fx - 7.0, fx + 7.0, fy - 4.0, fy + 4.0, 32.6, 36.6)

    # roof vents on step 2 (start below step-3 bottom 28.6)
    tube(g, "mega_rust", (fx - 12.0, fy + 2.0, 27.8), (fx - 12.0, fy + 2.0, 35.8), 1.15, 0.95, n=12)
    tube(g, "mega_steel", (fx + 12.0, fy - 3.0, 27.8), (fx + 12.0, fy - 3.0, 35.2), 0.95, 0.80, n=12)

    # pilasters on the four main walls (10 long + 6 short)
    for sx in (-26.0, -13.0, 0.0, 13.0, 26.0):
        for sy in (-1.0, 1.0):
            yc = fy + sy * hy
            box(g, "mega_steel", fx + sx - 0.85, fx + sx + 0.85, yc - 1.1, yc + 1.1, -0.3, 22.4)
    for sx, sys_ in ((-1.0, (-12.0, 0.0, 12.0)), (1.0, (0.0, 12.0))):
        xc = fx + sx * hx
        for sy in sys_:
            box(g, "mega_steel", xc - 1.1, xc + 1.1, fy + sy - 0.85, fy + sy + 0.85, -0.3, 22.4)

    # glowing amber window slits (two rows, split by pilasters)
    for z0, z1 in [(8.0, 9.1), (15.6, 16.5)]:
        for sy in (-1.0, 1.0):
            yc = fy + sy * hy
            y0, y1 = sorted((yc - sy * 0.6, yc + sy * 0.55))
            box(g, "neon_amber", fx - 23.5, fx + 23.5, y0, y1, z0, z1)
        for sx in (-1.0, 1.0):
            xc = fx + sx * hx
            x0, x1 = sorted((xc - sx * 0.6, xc + sx * 0.55))
            box(g, "neon_amber", x0, x1, fy - 12.0, fy + 12.0, z0, z1)

    # furnace door portal on the front (-Y) wall: depth ladder yw-0.55(seam) / -0.95(panel) /
    # -1.35(horiz bars) / -1.8(vert bars) / -2.2(jambs) / -2.7(lintel)
    yw = fy - hy
    box(g, "neon_amber", fx - 7.8, fx + 7.8, yw - 0.95, yw + 0.7, 1.8, 12.6)
    for sx in (-1.0, 1.0):
        x0, x1 = sorted((fx + sx * 8.7 - 0.7, fx + sx * 8.7 + 0.7))
        box(g, "mega_steel", x0, x1, yw - 2.2, yw + 0.9, -0.2, 13.8)
    box(g, "mega_steel", fx - 9.8, fx + 9.8, yw - 2.7, yw + 0.5, 13.0, 14.8)
    for bx in (-6.25, -3.75, -1.25, 1.25, 3.75, 6.25):
        box(g, "mega_dark", fx + bx - 0.225, fx + bx + 0.225, yw - 1.8, yw - 0.5, 2.2, 12.2)
    for bz in (5.2, 9.2):
        box(g, "mega_dark", fx - 9.0, fx + 9.0, yw - 1.35, yw + 0.35, bz - 0.25, bz + 0.25)

    # control annex on the east side with mega_windows lit bands
    box(g, "mega_dark", 3.3, 20.4, -66.5, -46.0, -1.75, 10.0)
    box(g, "mega_steel", 2.3, 21.4, -67.0, -45.0, 9.6, 10.7)
    box(g, "mega_windows", 6.0, 18.0, -67.1, -66.0, 4.0, 8.0)
    box(g, "mega_windows", 19.9, 21.0, -64.0, -52.0, 4.0, 8.0)
    tube(g, "mega_steel", (18.5, -60.0, 9.0), (18.5, -60.0, 21.0), 0.28, 0.2, n=12)
    tube(g, "neon_red", (18.5, -60.0, 20.4), (18.5, -60.0, 21.8), 0.55, n=12)

    # pipe manifold on the north wall
    for zp, pr, pm in [(2.2, 0.42, "mega_rust"), (3.2, 0.36, "mega_trim"), (4.2, 0.42, "mega_steel")]:
        tube(g, pm, (fx - 22.0, fy + hy + 0.25, zp), (fx + 22.0, fy + hy + 0.25, zp), pr, n=12)


# ---------------------------------------------------------------------------
# pipe racks
# ---------------------------------------------------------------------------
def build_pipe_rack(g, cfg):
    ox, oy = cfg["origin"]
    L = cfg["length"]
    H = 16.5
    hw = 3.7
    leg = 0.65
    topb = 0.8
    if cfg["axis"] == "x":
        along = Vector((1.0, 0.0, 0.0))
        lat = Vector((0.0, 1.0, 0.0))
    else:
        along = Vector((0.0, 1.0, 0.0))
        lat = Vector((-1.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0))
    origin = Vector((ox, oy, 0.0))

    # pad
    if cfg["axis"] == "x":
        box(g, "mega_steel", ox - 1.6, ox + L + 1.6, oy - hw - 1.5, oy + hw + 1.5, -0.9, 0.35)
    else:
        box(g, "mega_steel", ox - hw - 1.5, ox + hw + 1.5, oy - 1.6, oy + L + 1.6, -0.9, 0.35)

    # portal bents every 12 m (legs start at -0.45, inside the pad)
    outline = [(-hw, -0.45), (-hw, H), (hw, H), (hw, -0.45),
               (hw - leg, -0.45), (hw - leg, H - topb), (-(hw - leg), H - topb), (-(hw - leg), -0.45)]
    nb = 11
    for i in range(nb):
        t = i * 12.0

        def p_at(s, z, w, t=t):
            p = origin + along * (t + w * 0.35) + lat * s
            return (p.x, p.y, z)
        extrude_poly(g, "mega_dark", outline, p_at, along)

    # shelf beams at two levels: 1.5 m thick along the rack, 8.1 m wide (0.35 m corbel past
    # the legs) so no face lies within the coplanar tolerance of the bent caps or leg faces
    for i in range(nb):
        t = i * 12.0
        for zc in (10.2, 13.9):
            c = origin + along * t + up * zc
            obox(g, "mega_steel", c, lat * 4.05, along * 0.75, up * 0.26)

    # pipe bundles: 4 + 4 + 3 pipes over three decks
    decks = [
        (10.46, [(-2.35, 0.52, "mega_rust"), (-0.85, 0.72, "mega_steel"),
                 (0.75, 0.45, "mega_trim"), (2.25, 0.60, "mega_hull")]),
        (14.16, [(-2.30, 0.55, "mega_steel"), (-0.80, 0.48, "mega_trim"),
                 (0.85, 0.75, "mega_rust"), (2.30, 0.52, "mega_hull")]),
        (16.50, [(-1.90, 0.62, "mega_hull"), (0.0, 0.50, "mega_steel"), (1.85, 0.58, "mega_rust")]),
    ]
    for zdeck, pipes in decks:
        for s, r, pm in pipes:
            a = origin + along * (-0.9) + lat * s + up * (zdeck + r - 0.06)
            b = origin + along * (L + 0.9) + lat * s + up * (zdeck + r - 0.06)
            tube(g, pm, a, b, r, n=12)

    # longitudinal diagonal bracing in 5 bays
    for bay in (0, 2, 4, 6, 8):
        t0 = bay * 12.0
        for s, sgn in ((3.36, 1.0), (-3.36, -1.0)):
            p0 = origin + along * t0 + lat * s + up * (1.2 if sgn > 0 else 9.6)
            p1 = origin + along * (t0 + 12.0) + lat * s + up * (9.6 if sgn > 0 else 1.2)
            d = p1 - p0
            Lb = d.length
            ez = d.normalized() * (Lb * 0.5 + 0.25)
            ex = lat * 0.13
            ey = ez.cross(ex).normalized() * 0.20
            obox(g, "mega_steel", (p0 + p1) * 0.5, ex, ey, ez)


# ---------------------------------------------------------------------------
# site base + auxiliaries + ground pipe network
# ---------------------------------------------------------------------------
def build_base(g):
    # --- site slab 340 x 260 x 30 m, top at z=0, chamfered corners
    slab = rect_poly(0.0, 0.0, 340.0, 260.0, 26.0)
    frustum(g, "mega_dark", slab, slab, -30.0, 0.0)

    # perimeter bund wall
    poly_ring_band(g, "mega_steel", rect_poly(0.0, 0.0, 338.0, 258.0, 26.0),
                   rect_poly(0.0, 0.0, 335.4, 255.4, 25.0), -0.8, 1.3)

    # roads (raised slabs; staggered bottoms/tops so no two overlap in parallel planes)
    box(g, "mega_steel", -150.0, 150.0, -117.0, -107.0, -1.2, 0.32)
    box(g, "mega_steel", 8.0, 18.0, -120.0, 114.0, -2.4, 0.75)
    box(g, "mega_steel", -152.0, -58.0, -104.0, -98.2, -1.9, 0.31)

    # --- auxiliary plant pads (in base node)
    box(g, "mega_steel", 123.0, 141.0, -97.0, -79.0, -1.0, 0.36)    # tank A pad
    box(g, "mega_steel", 101.0, 117.0, -99.0, -85.0, -1.0, 0.36)    # tank B pad
    box(g, "mega_steel", 74.0, 94.0, -96.0, -76.0, -1.0, 0.36)      # sphere pad
    box(g, "mega_steel", 81.5, 108.5, -70.5, -53.5, -1.0, 0.36)     # control pad
    box(g, "mega_steel", -90.5, -74.5, -62.5, -50.5, -1.0, 0.36)    # ESP1 pad
    box(g, "mega_steel", -92.5, -76.5, -82.5, -70.5, -1.0, 0.36)    # ESP2 pad

    # --- vertical storage tanks
    for (tx, ty, tr, th) in [(132.0, -88.0, 8.2, 13.5), (109.0, -92.0, 7.2, 12.0)]:
        lathe(g, "mega_hull", tx, ty,
              [(-0.45, tr), (th, tr), (th + 2.4, tr * 0.62), (th + 3.5, tr * 0.18)],
              n=16, smooth=True, mat_top="mega_steel")
        tube(g, "mega_rust", (tx + tr * 0.35, ty, th + 0.8), (tx + tr * 0.35, ty, th + 4.6), 0.42, n=12)
    # --- spherical tank
    sphere(g, "mega_hull", (84.0, -86.0, 8.6), 8.6, n=16, m=8)
    for k in range(6):
        ang = tau * k / 6 + 0.25
        lx = 84.0 + 6.4 * cos(ang)
        ly = -86.0 + 6.4 * sin(ang)
        box(g, "mega_steel", lx - 0.35, lx + 0.35, ly - 0.35, ly + 0.35, -0.4, 3.6)

    # --- control building
    box(g, "mega_dark", 83.0, 107.0, -69.0, -55.0, -0.4, 8.0)
    box(g, "mega_steel", 81.8, 108.2, -70.2, -53.8, 7.5, 8.5)
    box(g, "mega_windows", 86.0, 102.0, -69.7, -68.4, 2.0, 6.0)
    box(g, "mega_windows", 82.3, 83.6, -67.0, -57.0, 2.0, 6.0)
    tube(g, "mega_steel", (105.0, -57.0, 7.0), (105.0, -57.0, 16.5), 0.24, 0.16, n=12)
    tube(g, "neon_red", (105.0, -57.0, 16.2), (105.0, -57.0, 17.4), 0.45, n=12)

    # --- electrostatic precipitators next to furnace / stack_1
    for (ex, ey) in [(-82.0, -56.0), (-84.0, -76.0)]:
        frustum(g, "mega_hull", rect_poly(ex, ey, 14.6, 10.4, 1.0), rect_poly(ex, ey, 12.0, 8.6, 0.9), 7.5, 22.0)
        frustum(g, "mega_dark", rect_poly(ex, ey, 2.6, 2.2, 0.2), rect_poly(ex, ey, 14.0, 10.0, 1.0), 3.6, 8.6)
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                lx, ly = ex + sx * 6.0, ey + sy * 4.0
                box(g, "mega_steel", lx - 0.4, lx + 0.4, ly - 0.4, ly + 0.4, -0.4, 8.2)
        box(g, "mega_rust", ex - 2.2, ex + 2.2, ey - 2.0, ey + 2.0, 20.5, 24.0)

    # --- ducts (base node; they enter structure nodes - see REPORT)
    tube(g, "mega_steel", (-77.0, -56.0, 16.0), (-53.0, -56.0, 16.0), 1.8, 1.8, n=12)   # ESP1 -> furnace
    tube(g, "mega_rust", (-89.5, -75.0, 14.0), (-122.0, -72.0, 14.0), 1.6, 1.6, n=12)   # ESP2 -> stack_1
    tube(g, "mega_steel", (-82.0, -59.5, 11.5), (-84.0, -72.5, 11.5), 1.25, 1.25, n=12)  # ESP1 -> ESP2
    tube(g, "mega_steel", (-82.0, -56.0, 23.0), (-82.0, -56.0, 27.0), 1.4, 1.2, n=12)    # ESP1 vent stack
    tube(g, "mega_steel", (-84.0, -76.0, 23.0), (-84.0, -76.0, 26.5), 1.3, 1.1, n=12)    # ESP2 vent stack

    # --- ground pipe network (all in base node, grounded on slab / stools)
    def gpipe(a, b, r, mat, stools=0):
        a = Vector(a)
        b = Vector(b)
        tube(g, mat, a, b, r, r, n=12)
        d = b - a
        for i in range(stools):
            f = (i + 0.5) / stools
            p = a + d * f
            box(g, "mega_steel", p.x - 0.32, p.x + 0.32, p.y - 0.32, p.y + 0.32, -2.7, p.z - r + 0.35)

    # furnace front (south wall) -> rack_1
    gpipe((-42.0, -74.5, 3.2), (-42.0, -90.5, 3.2), 0.45, "mega_rust", stools=1)
    gpipe((-46.5, -74.5, 4.4), (-46.5, -90.5, 4.4), 0.40, "mega_trim", stools=1)
    # furnace -> rack_2 (passes through the rack bent legs at y = -38)
    gpipe((3.0, -38.0, 3.0), (35.4, -38.0, 3.0), 0.45, "mega_rust", stools=1)
    gpipe((3.0, -38.0, 4.2), (35.4, -38.0, 4.2), 0.40, "mega_trim", stools=2)
    # rack_2 -> cooling_a feed
    gpipe((30.6, 22.0, 2.4), (43.0, 40.8, 2.4), 0.50, "mega_hull", stools=1)
    # long east-west pipeline along the north edge + link from stack_4
    gpipe((-20.0, 112.0, 2.6), (150.0, 112.0, 2.6), 0.55, "mega_rust", stools=5)
    gpipe((-29.0, 101.5, 6.2), (-20.5, 111.5, 2.75), 0.50, "mega_rust", stools=0)
    # stack_2 <-> stack_3 <-> stack_4 tie-ins
    a2 = Vector((-138.0, 30.0, 9.5))
    b3 = Vector((-88.0, 88.0, 9.5))
    d23 = (b3 - a2).normalized()
    gpipe(a2 + d23 * 5.5, b3 - d23 * 6.0, 0.95, "mega_hull", stools=3)
    a3 = Vector((-88.0, 88.0, 11.5))
    b4 = Vector((-32.0, 98.0, 11.5))
    d34 = (b4 - a3).normalized()
    gpipe(a3 + d34 * 6.2, b4 - d34 * 6.8, 0.85, "mega_rust", stools=2)
    # stack_1 -> stack_2 straight west pipeline
    gpipe((-126.0, -72.0, 7.5), (-138.0, 30.0, 7.5), 0.85, "mega_steel", stools=5)
    # stack_4 -> cooling_a feed
    gpipe((-24.0, 96.5, 9.0), (28.3, 81.5, 9.0), 0.80, "mega_trim", stools=3)
    # ESP1 -> rack_1 overhead trunk + support column
    gpipe((-80.0, -56.0, 19.0), (-80.0, -91.2, 17.2), 1.0, "mega_dark", stools=0)
    box(g, "mega_steel", -80.5, -79.5, -90.5, -89.5, -1.35, 16.55)


# ---------------------------------------------------------------------------
# Blender object assembly / materials / export
# ---------------------------------------------------------------------------
def make_material(name, tex_path):
    base, metal, rough, emis, strength = PALETTE[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"].inputs
    b["Base Color"].default_value = (*base, 1.0)
    b["Metallic"].default_value = metal
    b["Roughness"].default_value = rough
    if emis == "TEX":
        img = bpy.data.images.load(tex_path)
        img.colorspace_settings.name = "sRGB"
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = img
        node.location = (-420, 120)
        nt.links.new(node.outputs["Color"], b["Emission Color"])
        b["Emission Strength"].default_value = strength
    elif emis is not None:
        b["Emission Color"].default_value = (*emis, 1.0)
        b["Emission Strength"].default_value = strength
    return m


def make_object(g, mats):
    me = bpy.data.meshes.new(g.name)
    verts = []
    faces = []
    mat_idx = []
    smooth = []
    for mi, mname in enumerate(g.order):
        sec = g.secs[mname]
        off = len(verts)
        verts.extend(sec["v"])
        for f, s in zip(sec["f"], sec["s"]):
            faces.append(tuple(off + i for i in f))
            mat_idx.append(g.order.index(mname))
            smooth.append(s)
    me.from_pydata(verts, [], faces)
    me.update()
    for mname in g.order:
        me.materials.append(mats[mname])
    if len(me.polygons) != len(faces):
        raise RuntimeError("polygon count mismatch in %s" % g.name)
    me.polygons.foreach_set("material_index", mat_idx)
    me.polygons.foreach_set("use_smooth", smooth)
    me.update()
    # box-projected UVs (world == object space, objects sit at the origin)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        mname = g.order[poly.material_index]
        tile = UV_TILE.get(mname, UV_TILE_DEFAULT)
        n = poly.normal
        ax = 0 if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z) else (1 if abs(n.y) >= abs(n.z) else 2)
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                u, v = co.y, co.z
            elif ax == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv.data[li].uv = (u / tile, v / tile)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(g.name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def glb_stats(path):
    data = open(path, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j["accessors"]
    tris = verts = 0
    per_node = {}
    meshes = j["meshes"]
    node_mesh = {}
    for nd in j.get("nodes", []):
        if "mesh" in nd:
            node_mesh[nd["name"]] = nd["mesh"]
    for ni, nd in enumerate(j.get("nodes", [])):
        if "mesh" not in nd:
            continue
        m = meshes[nd["mesh"]]
        t = vv = 0
        for p in m["primitives"]:
            pos = p["attributes"]["POSITION"]
            vv += acc[pos]["count"]
            t += acc[p["indices"]]["count"] // 3 if "indices" in p else acc[pos]["count"] // 3
        per_node[nd["name"]] = dict(tris=t, verts=vv)
        tris += t
        verts += vv
    return dict(bytes=len(data), kb=len(data) / 1024.0, tris=tris, verts=verts,
                mats=[m.get("name") for m in j.get("materials", [])],
                images=[(im.get("name"), im.get("mimeType")) for im in j.get("images", [])],
                per_node=per_node, ext=j.get("extensionsUsed", []))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)

    # texture (system python3 has PIL; blender's python does not)
    if not os.path.exists(TEX_PNG):
        py = shutil.which("python3") or "/opt/math/bin/python3"
        subprocess.run([py, os.path.join(HERE, "make_windows_tex.py"), TEX_PNG], check=True)

    mats = {name: make_material(name, TEX_PNG) for name in MAT_ORDER}

    # ---- build nodes
    geos = []
    for cfg in STACKS:
        g = Geo(cfg["name"])
        build_stack(g, cfg)
        geos.append(g)
    for cfg in COOLINGS:
        g = Geo(cfg["name"])
        build_cooling(g, cfg)
        geos.append(g)
    g = Geo("furnace")
    build_furnace(g, dict(pos=FURNACE_POS))
    geos.append(g)
    for cfg in (RACK_1, RACK_2):
        g = Geo(cfg["name"])
        build_pipe_rack(g, cfg)
        geos.append(g)
    g = Geo("refinery_base")
    build_base(g)
    geos.append(g)

    objs = [make_object(g, mats) for g in geos]
    scene.view_layers[0].update()

    # ---- export
    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format="GLB", export_yup=True,
                              export_animations=False, export_texcoords=True,
                              export_normals=True, export_materials="EXPORT",
                              export_cameras=False, export_lights=False,
                              export_apply=False, export_tangents=False,
                              export_extras=False)
    st = glb_stats(GLB_PATH)
    st["nodes"] = [o.name for o in objs]
    st["shells"] = {g.name: g.n_shells for g in geos}
    with open(os.path.join(OUT_DIR, "mega_refinery_build.json"), "w") as f:
        json.dump(st, f, indent=1)
    print("REFINERY_BUILD file=%s bytes=%d kb=%.1f tris=%d verts=%d mats=%d" %
          (GLB_PATH, st["bytes"], st["kb"], st["tris"], st["verts"], len(st["mats"])))
    for n, d in st["per_node"].items():
        print("  NODE %-14s tris=%6d verts=%6d" % (n, d["tris"], d["verts"]))
    print("REFINERY_MATS", st["mats"])
    print("REFINERY_EXT", st["ext"])


if __name__ == "__main__":
    main()
