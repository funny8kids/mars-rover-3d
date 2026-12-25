#!/usr/bin/env python3
"""mega_megablocks.glb  —  WP m5 (RED STARBASE round 8): six cyber megablock towers.

Six independent kit nodes authored around their own origin (base centre at z=0,
Blender +Z up == glTF +Y, glTF +Z front == Blender -Y):

  megablock_a   300 m  setback slab         podium 112x78 + 3 stepped slab tiers
  megablock_b   360 m  twin linked towers   two shafts on one podium + 3 glazed skybridges
  megablock_c   420 m  cantilever stack     6 offset blocks around a dark core + braces + halo ring
  megablock_d   480 m  curved tower         32-gon rounded plan, 3 tapering arcs, spire
  megablock_e   560 m  portal tower         two legs + lintel (giant 32x204 m gate) + upper shaft
  megablock_f   640 m  chamfered skyscraper octagonal 4-tier tapering tower + crown

Shared R7 palette only (10 materials; mega_windows = embedded 1024 px tile, tile = 48 m).
All shells are closed thick solids (no sheets); UVs are continuous (window bands use
perimeter U so a whole smooth ring loft carries no UV seam).  Deterministic.

Run:
  PYTHONHASHSEED=0 python3 scripts/make_windows_tex.py
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
      --background --python scripts/build_mega_megablocks.py
"""
import json
import math
import os
import struct
import time
from pathlib import Path

import bmesh
import bpy

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
TEX = HERE / "tex"
OUT.mkdir(parents=True, exist_ok=True)
GLB = OUT / "mega_megablocks.glb"

TAU = 2.0 * math.pi

# ------------------------------------------------------------------ palette
# (name, base rgb, metallic, roughness, emission rgb|None, strength)
MAT_DEFS = [
    ("mega_dark", (0.015, 0.016, 0.022), 0.35, 0.55, None, 0.0),
    ("mega_steel", (0.075, 0.085, 0.11), 0.85, 0.32, None, 0.0),
    ("mega_hull", (0.16, 0.17, 0.20), 0.25, 0.68, None, 0.0),
    ("mega_glass", (0.01, 0.02, 0.045), 0.10, 0.12, None, 0.0),
    ("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40, None, 0.0),
    ("mega_windows", None, 0.20, 0.35, "tex", 2.6),
    ("neon_cyan", (0.012, 0.03, 0.035), 0.20, 0.30, (0.05, 0.92, 1.0), 5.0),
    ("neon_magenta", (0.03, 0.012, 0.026), 0.20, 0.30, (1.0, 0.08, 0.62), 5.0),
    ("neon_amber", (0.03, 0.018, 0.012), 0.20, 0.30, (1.0, 0.42, 0.05), 4.5),
    ("neon_red", (0.03, 0.012, 0.012), 0.20, 0.30, (1.0, 0.05, 0.03), 6.0),
]
M_DARK, M_STEEL, M_HULL, M_GLASS, M_TRIM, M_WIN, M_CYAN, M_MAG, M_AMB, M_RED = range(10)
MAT_NAMES = [m[0] for m in MAT_DEFS]
WIN_TILE = 48.0     # metres per mega_windows tile (8 bays x 16 floors = 6 m x 3 m)
PLAIN_TILE = 16.0


def build_materials():
    mats = []
    for name, base, metal, rough, em, strength in MAT_DEFS:
        m = bpy.data.materials.new(name)
        if not m.node_tree:
            m.use_nodes = True
        m.use_backface_culling = True          # closed solids -> doubleSided:false
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF").inputs
        b["Metallic"].default_value = metal
        b["Roughness"].default_value = rough
        if name == "mega_windows":
            b["Base Color"].default_value = (0.012, 0.013, 0.020, 1.0)
            im = bpy.data.images.load(str(TEX / "mega_windows_1024.png"), check_existing=True)
            im.colorspace_settings.name = "sRGB"
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = im
            nt.links.new(t.outputs["Color"], b["Emission Color"])
            b["Emission Strength"].default_value = strength
        else:
            b["Base Color"].default_value = (*base, 1.0)
            if em is not None:
                b["Emission Color"].default_value = (*em, 1.0)
                b["Emission Strength"].default_value = strength
        mats.append(m)
    return mats


# ------------------------------------------------------------------ accumulator
class Acc:
    """Accumulates disjoint closed solids (each its own vertices) into one mesh."""

    def __init__(self, name):
        self.name = name
        self.v = []
        self.f = []
        self.m = []
        self.s = []
        self.uv = []

    def add(self, verts, faces, mats, smooth, uvs):
        assert len(faces) == len(mats) == len(smooth) == len(uvs)
        base = len(self.v)
        self.v.extend(verts)
        for i, fc in enumerate(faces):
            self.f.append(tuple(base + k for k in fc))
            self.m.append(int(mats[i]))
            self.s.append(bool(smooth[i]))
            self.uv.append(uvs[i])

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def area_stats(self):
        """Polygon area per material; vertical-wall vs total split (facade coverage)."""
        by_mat = [0.0] * len(MAT_DEFS)
        vert_by_mat = [0.0] * len(MAT_DEFS)
        for fi, fc in enumerate(self.f):
            pts = [self.v[i] for i in fc]
            nx = ny = nz = 0.0
            for i in range(len(pts)):
                a = pts[i]
                b = pts[(i + 1) % len(pts)]
                nx += (a[1] - b[1]) * (a[2] + b[2])
                ny += (a[2] - b[2]) * (a[0] + b[0])
                nz += (a[0] - b[0]) * (a[1] + b[1])
            ln = math.sqrt(nx * nx + ny * ny + nz * nz)
            area = 0.5 * ln
            by_mat[self.m[fi]] += area
            if abs(nz) < 0.55 * ln:
                vert_by_mat[self.m[fi]] += area
        return by_mat, vert_by_mat


# ------------------------------------------------------------------ vector helpers
def face_normal(pts):
    nx = ny = nz = 0.0
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    l = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return (nx / l, ny / l, nz / l)


def uv_planar(p):
    """Position-only UV (continuous -> never splits smooth-shaded vertices)."""
    return ((p[0] * 0.8 + p[1] * 0.6) / PLAIN_TILE, p[2] / PLAIN_TILE)


# ------------------------------------------------------------------ plans
def rect(w, d, c=0.0, cx=0.0, cy=0.0):
    hw, hd = w * 0.5, d * 0.5
    if c <= 1e-9:
        return [(cx - hw, cy - hd), (cx + hw, cy - hd), (cx + hw, cy + hd), (cx - hw, cy + hd)]
    return [(cx - (hw - c), cy - hd), (cx + (hw - c), cy - hd), (cx + hw, cy - (hd - c)),
            (cx + hw, cy + (hd - c)), (cx + (hw - c), cy + hd), (cx - (hw - c), cy + hd),
            (cx - hw, cy + (hd - c)), (cx - hw, cy - (hd - c))]


def ellipse(rx, ry, n=32, cx=0.0, cy=0.0, phase=0.0):
    return [(cx + rx * math.cos(phase + TAU * k / n), cy + ry * math.sin(phase + TAU * k / n))
            for k in range(n)]


def _resample_closed(dense, n):
    m = len(dense)
    seg = []
    total = 0.0
    for i in range(m):
        a = dense[i]
        b = dense[(i + 1) % m]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        seg.append(L)
        total += L
    out = []
    step = total / n
    idx = 0
    cum = 0.0
    for k in range(n):
        target = k * step
        while idx < m - 1 and cum + seg[idx] < target:
            cum += seg[idx]
            idx += 1
        L = seg[idx] if seg[idx] > 1e-12 else 1.0
        t = (target - cum) / L
        a = dense[idx]
        b = dense[(idx + 1) % m]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def _rrect_dense(w, d, r, cx=0.0, cy=0.0):
    hw, hd = w * 0.5 - r, d * 0.5 - r
    pts = []
    arcs = [((hw, -hd), -90.0, 0.0), ((hw, hd), 0.0, 90.0), ((-hw, hd), 90.0, 180.0),
            ((-hw, -hd), 180.0, 270.0)]
    for ai, ((ox, oy), a0, a1) in enumerate(arcs):
        for s in range(17):
            a = math.radians(a0 + (a1 - a0) * s / 16.0)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
        (nox, noy), na0, na1 = arcs[(ai + 1) % 4]
        p_end = (cx + ox + r * math.cos(math.radians(a1)), cy + oy + r * math.sin(math.radians(a1)))
        p_nxt = (cx + nox + r * math.cos(math.radians(na0)), cy + noy + r * math.sin(math.radians(na0)))
        for s in range(1, 8):
            t = s / 8.0
            pts.append((p_end[0] + (p_nxt[0] - p_end[0]) * t, p_end[1] + (p_nxt[1] - p_end[1]) * t))
    return pts


def rrect(w, d, r, n=32, cx=0.0, cy=0.0):
    return _resample_closed(_rrect_dense(w, d, r, cx, cy), n)


def mk_rect_plan(w, d, c, cx=0.0, cy=0.0):
    return lambda p: rect(w + 2 * p, d + 2 * p, c + p, cx, cy)


def mk_rrect_plan(w, d, r, n=32, cx=0.0, cy=0.0):
    return lambda p: rrect(w + 2 * p, d + 2 * p, r + p, n, cx, cy)


# ------------------------------------------------------------------ primitives
def add_box(acc, x0, x1, y0, y1, z0, z1, mat):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mats = [mat] * 6
    sm = [False] * 6
    uvs = []
    for fc in faces:
        pts = [v[i] for i in fc]
        if mat == M_WIN:
            n = face_normal(pts)
            ax = max(range(3), key=lambda k: abs(n[k]))
            if ax == 0:
                uvs.append([(q[1] / WIN_TILE, q[2] / WIN_TILE) for q in pts])
            elif ax == 1:
                uvs.append([(q[0] / WIN_TILE, q[2] / WIN_TILE) for q in pts])
            else:
                uvs.append([(q[0] / WIN_TILE, q[1] / WIN_TILE) for q in pts])
        else:
            uvs.append([uv_planar(q) for q in pts])
    acc.add(v, faces, mats, sm, uvs)


def panel_y(acc, x0, x1, yface, z0, z1, mat, proud=1.3, embed=0.3, side=-1):
    """Closed panel on a face normal to Y.  side=-1: front (-Y) face, side=+1: back face."""
    if side < 0:
        add_box(acc, x0, x1, yface - proud, yface + embed, z0, z1, mat)
    else:
        add_box(acc, x0, x1, yface - embed, yface + proud, z0, z1, mat)


def panel_x(acc, y0, y1, xface, z0, z1, mat, proud=1.3, embed=0.3, side=1):
    if side > 0:
        add_box(acc, xface - embed, xface + proud, y0, y1, z0, z1, mat)
    else:
        add_box(acc, xface - proud, xface + embed, y0, y1, z0, z1, mat)


def emit_loft(acc, layers, cap_bot=None, cap_top=None, center=(0.0, 0.0)):
    """Emit one closed ring loft.

    layers: list of (poly, z, mat_below, smooth_below); entry 0's mat is unused.
    Successive layers at equal z produce horizontal shelf strips (ledges / soffits).
    """
    ls = layers
    L = len(ls)
    n = len(ls[0][0])
    cx, cy = center
    verts = []
    for (poly, z, m, s) in ls:
        assert len(poly) == n, "layer polygon vertex count mismatch"
        verts.extend((p[0], p[1], z) for p in poly)
    per = []
    for (poly, z, m, s) in ls:
        sa = [0.0]
        for k in range(n):
            a = poly[k]
            b = poly[(k + 1) % n]
            sa.append(sa[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        per.append(sa)
    faces = []
    mats = []
    sm = []
    uvs = []
    for j in range(L - 1):
        pa, za, _, _ = ls[j]
        pb, zb, mat, smooth = ls[j + 1]
        if abs(zb - za) < 1e-9 and pa == pb:
            raise RuntimeError("zero-height strip in loft at z=%.3f (layer %d)" % (za, j))
        if mat is None:
            mat = M_DARK
        mat = int(mat)
        shelf = abs(zb - za) < 1e-9
        for k in range(n):
            k2 = (k + 1) % n
            i0 = j * n + k
            i1 = j * n + k2
            i2 = (j + 1) * n + k2
            i3 = (j + 1) * n + k
            faces.append((i0, i1, i2, i3))
            mats.append(mat)
            sm.append(bool(smooth))
            if mat == M_WIN:
                uvs.append([(per[j][k] / WIN_TILE, za / WIN_TILE),
                            (per[j][k + 1] / WIN_TILE, za / WIN_TILE),
                            (per[j + 1][k + 1] / WIN_TILE, zb / WIN_TILE),
                            (per[j + 1][k] / WIN_TILE, zb / WIN_TILE)])
            elif shelf:
                uvs.append([(per[j][k] / PLAIN_TILE, math.hypot(verts[i0][0] - cx, verts[i0][1] - cy) / PLAIN_TILE),
                            (per[j][k + 1] / PLAIN_TILE, math.hypot(verts[i1][0] - cx, verts[i1][1] - cy) / PLAIN_TILE),
                            (per[j + 1][k + 1] / PLAIN_TILE, math.hypot(verts[i2][0] - cx, verts[i2][1] - cy) / PLAIN_TILE),
                            (per[j + 1][k] / PLAIN_TILE, math.hypot(verts[i3][0] - cx, verts[i3][1] - cy) / PLAIN_TILE)])
            else:
                uvs.append([uv_planar(verts[i]) for i in (i0, i1, i2, i3)])
    if cap_bot is not None:
        cm, cs = cap_bot
        fc = tuple(range(n - 1, -1, -1))
        faces.append(fc)
        mats.append(int(cm))
        sm.append(bool(cs))
        tile = WIN_TILE if int(cm) == M_WIN else PLAIN_TILE
        uvs.append([(verts[i][0] / tile, verts[i][1] / tile) for i in fc])
    if cap_top is not None:
        cm, cs = cap_top
        base = (L - 1) * n
        fc = tuple(base + k for k in range(n))
        faces.append(fc)
        mats.append(int(cm))
        sm.append(bool(cs))
        tile = WIN_TILE if int(cm) == M_WIN else PLAIN_TILE
        uvs.append([(verts[i][0] / tile, verts[i][1] / tile) for i in fc])
    acc.add(verts, faces, mats, sm, uvs)


def add_cyl(acc, cx, cy, z0, z1, r0, r1, n, mat, cap_bot=True, cap_top=True, phase=0.5):
    layers = [(ellipse(r0, r0, n, cx, cy, phase), z0, None, True),
              (ellipse(r1, r1, n, cx, cy, phase), z1, mat, True)]
    emit_loft(acc, layers,
              cap_bot=(mat, False) if cap_bot else None,
              cap_top=(mat, False) if cap_top else None,
              center=(cx, cy))


def add_rod(acc, p0, p1, r0, r1, n, mat, cap_bot=True, cap_top=True):
    ax = [p1[i] - p0[i] for i in range(3)]
    L = math.sqrt(sum(a * a for a in ax))
    ax = [a / L for a in ax]
    ref = (0.0, 0.0, 1.0) if abs(ax[2]) < 0.92 else (1.0, 0.0, 0.0)
    u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
    ul = math.sqrt(sum(a * a for a in u))
    u = [a / ul for a in u]
    v = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]
    verts = []
    for (p, r) in ((p0, r0), (p1, r1)):
        for k in range(n):
            a = TAU * k / n
            c, s = math.cos(a) * r, math.sin(a) * r
            verts.append((p[0] + u[0] * c + v[0] * s, p[1] + u[1] * c + v[1] * s,
                          p[2] + u[2] * c + v[2] * s))
    faces = []
    mats = []
    sm = []
    uvs = []
    for k in range(n):
        k2 = (k + 1) % n
        fc = (k, k2, n + k2, n + k)
        faces.append(fc)
        mats.append(mat)
        sm.append(True)
        uvs.append([uv_planar(verts[i]) for i in fc])
    if cap_bot:
        fc = tuple(range(n - 1, -1, -1))
        faces.append(fc)
        mats.append(mat)
        sm.append(False)
        uvs.append([uv_planar(verts[i]) for i in fc])
    if cap_top:
        fc = tuple(n + k for k in range(n))
        faces.append(fc)
        mats.append(mat)
        sm.append(False)
        uvs.append([uv_planar(verts[i]) for i in fc])
    acc.add(verts, faces, mats, sm, uvs)


def add_beacon(acc, x, y, z0, r, h, nside=4, mat=M_RED):
    """Smooth bipyramid: bottom apex at z0, equator at z0+0.45h (radius r), top apex z0+h."""
    zc = z0 + 0.45 * h
    verts = [(x + r * math.cos(TAU * (i + 0.5) / nside), y + r * math.sin(TAU * (i + 0.5) / nside), zc)
             for i in range(nside)]
    top = len(verts)
    verts.append((x, y, z0 + h))
    bot = len(verts)
    verts.append((x, y, z0))
    faces = []
    mats = []
    sm = []
    uvs = []
    for i in range(nside):
        j = (i + 1) % nside
        faces.append((i, j, top))
        mats.append(mat)
        sm.append(True)
        uvs.append([uv_planar(verts[k]) for k in (i, j, top)])
        faces.append((j, i, bot))
        mats.append(mat)
        sm.append(True)
        uvs.append([uv_planar(verts[k]) for k in (j, i, bot)])
    acc.add(verts, faces, mats, sm, uvs)


def add_halo_ring(acc, cx, cy, zc, R, wr, hz, nseg, mat):
    """Closed square-section torus (glowing crown halo)."""
    prof = [(R - wr, zc - hz), (R + wr, zc - hz), (R + wr, zc + hz), (R - wr, zc + hz)]
    m = len(prof)
    verts = []
    for j in range(nseg):
        a = TAU * j / nseg
        ca, sa = math.cos(a), math.sin(a)
        for (r, z) in prof:
            verts.append((cx + r * ca, cy + r * sa, z))
    faces = []
    mats = []
    sm = []
    uvs = []
    for j in range(nseg):
        j2 = (j + 1) % nseg
        for k in range(m):
            k2 = (k + 1) % m
            fc = (j * m + k, j * m + k2, j2 * m + k2, j2 * m + k)
            faces.append(fc)
            mats.append(mat)
            sm.append(True)
            uvs.append([uv_planar(verts[i]) for i in fc])
    acc.add(verts, faces, mats, sm, uvs)


# ------------------------------------------------------------------ loft stack helpers
def push(layers, plan, z, mat, proud=0.0, smooth=True):
    layers.append((plan(proud), float(z), mat, smooth))


def push_ring(layers, plan, z0, z1, mat, proud=0.55, back_mat=M_DARK):
    """Proud neon belt between z0 and z1 (a layer at z0 with proud 0 must already be present)."""
    layers.append((plan(proud), float(z0), mat, True))
    layers.append((plan(proud), float(z1), mat, True))
    layers.append((plan(0.0), float(z1), back_mat, True))


def band_fill(z0, z1, base, top, bw, bg, min_band=5.0):
    """Window-band schedule filling [z0+base, z1-top] with [bw win, bg recessed gap] cycles.

    Returns [(zb, ze, gap_after), ...].  The final band stretches to z1-top so the facade
    is window-dominated (>= 70 % of the wall) while a dark plant floor + parapet sits on top.
    """
    out = []
    z = z0 + base
    zend = z1 - top
    while zend - z >= bw + bg + min_band - 1e-9:
        out.append([z, z + bw])
        z += bw + bg
    if zend - z >= min_band - 1e-9:
        out.append([z, zend])
    res = []
    for i, (zb, ze) in enumerate(out):
        g = (out[i + 1][0] - ze) if i + 1 < len(out) else 0.0
        res.append((zb, ze, g))
    return res


def add_tower(layers, plan, z0, z1, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9,
              top_trim=2.0, min_band=5.0, step=False, step_mat=M_DARK, base_mat=M_DARK):
    """Append a banded tower section to a ring-loft layer list (current top layer at z0).

    Returns the dark plant-floor span (z_dark0, z_dark1) at the top of the section, or None.
    """
    core = plan(0.0)
    band = plan(proud)
    if step:
        layers.append((core, float(z0), step_mat, True))
    layers.append((core, float(z0 + base), base_mat, True))
    z_cur = z0 + base
    for (zb, ze, g) in band_fill(z0, z1, base, top, bw, bg, min_band):
        layers.append((band, zb, M_TRIM, True))      # soffit out
        layers.append((band, ze, M_WIN, True))       # window band
        layers.append((core, ze, M_TRIM, True))      # sill back
        z_cur = ze
        if g > 1e-9:
            layers.append((core, ze + g, M_DARK, True))
            z_cur = ze + g
    dark = None
    if z1 - z_cur > 1e-9:
        if top_trim > 0.0 and (z1 - z_cur) >= top_trim + 1.0:
            layers.append((core, z1 - top_trim, M_DARK, True))
            layers.append((core, z1, M_TRIM, True))
            dark = (z_cur, z1 - top_trim)
        elif top_trim > 0.0:
            layers.append((core, z1, M_TRIM, True))
        else:
            layers.append((core, z1, M_DARK, True))
    return dark


def corner_fins(acc, w, d, c, cx, cy, z0, z1, proud=0.9, mat=M_STEEL, size=2.6):
    """Four corner blades centred on the chamfer faces of a chamfered-rect plan.

    The blade box straddles the diagonal chamfer plane (inner corner inside the band solid,
    outer corner protruding size/sqrt(2) diagonally), so it is always embedded and never
    coplanar with an axis-aligned wall.
    """
    hw, hd = w * 0.5, d * 0.5
    mx = hw + (proud - c) * 0.5
    my = hd + (proud - c) * 0.5
    for sx in (1, -1):
        for sy in (1, -1):
            x = cx + sx * mx
            y = cy + sy * my
            add_box(acc, x - size / 2, x + size / 2, y - size / 2, y + size / 2, z0 + 0.7, z1 - 0.7, mat)


def crown_lantern(acc, cx, cy, z0, gw, gd, gh, collar_mat, cw, cd, post=1.6):
    """Glass lantern box + 4 corner posts + proud glowing collar (collar top = z0+gh+1.0)."""
    add_box(acc, cx - gw / 2, cx + gw / 2, cy - gd / 2, cy + gd / 2, z0 - 0.4, z0 + gh, M_GLASS)
    zc = z0 + gh
    for sx in (1, -1):
        for sy in (1, -1):
            px = cx + sx * gw / 2
            py = cy + sy * gd / 2
            add_box(acc, px - post / 2, px + post / 2, py - post / 2, py + post / 2,
                    z0 + 0.4, zc - 0.7, M_STEEL)
    add_box(acc, cx - cw / 2, cx + cw / 2, cy - cd / 2, cy + cd / 2, zc - 1.5, zc + 1.0, collar_mat)


def louver_bank(acc, yface, dark, xs, w=10.0, mat=M_HULL, proud=1.4, embed=0.4):
    """Louver boxes on the dark plant floor (front face y = yface)."""
    if not dark:
        return
    z0, z1 = dark
    if z1 - z0 < 3.0:
        return
    za, zb = z0 + 0.5, z1 - 0.5
    for xc in xs:
        panel_y(acc, xc - w / 2, xc + w / 2, yface, za, zb, mat, proud=proud, embed=embed, side=-1)



def portal(acc, yface, hx, htop, frame_mat, recess_proud=0.9, frame_proud=1.7):
    """Commercial entrance: dark recess + glowing lintel + two jambs (closed; no shared verts)."""
    panel_y(acc, -hx, hx, yface, 0.8, htop, M_DARK, proud=recess_proud, embed=0.9, side=-1)
    panel_y(acc, -(hx + 1.5), hx + 1.5, yface, htop, htop + 1.2, frame_mat,
            proud=frame_proud, embed=0.3, side=-1)
    for sx in (1, -1):
        x_out = sx * (hx + 1.5 - 0.35)
        x_in = x_out - sx * 1.3
        panel_y(acc, min(x_in, x_out), max(x_in, x_out), yface, 1.4, htop - 0.25, frame_mat,
                proud=frame_proud, embed=0.3, side=-1)


# ================================================================== A — setback slab, 300 m
def build_a(acc):
    L = []
    P1 = mk_rect_plan(112.0, 78.0, 3.0)
    push(L, P1, 0.0, None)
    push(L, P1, 3.0, M_DARK)
    push_ring(L, P1, 3.0, 4.4, M_AMB, 0.55)
    push(L, P1, 18.0, M_WIN)
    push(L, P1, 20.0, M_TRIM)
    P2 = mk_rect_plan(100.0, 68.0, 2.8)
    push(L, P2, 20.0, M_TRIM)
    push(L, P2, 21.4, M_DARK)
    push_ring(L, P2, 21.4, 22.8, M_MAG, 0.55)
    push(L, P2, 36.0, M_WIN)
    push(L, P2, 38.0, M_TRIM)
    P3 = mk_rect_plan(88.0, 56.0, 2.5)
    push(L, P3, 38.0, M_TRIM)
    d1 = add_tower(L, P3, 38.0, 157.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    P4 = mk_rect_plan(76.0, 50.0, 2.2)
    push(L, P4, 157.0, M_DARK)
    d2 = add_tower(L, P4, 157.0, 224.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    P5 = mk_rect_plan(64.0, 42.0, 2.0)
    push(L, P5, 224.0, M_DARK)
    d3 = add_tower(L, P5, 224.0, 272.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    P6 = mk_rect_plan(54.0, 34.0, 1.8)
    push(L, P6, 272.0, M_DARK)
    push(L, P6, 276.0, M_STEEL)
    push(L, P6, 279.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    corner_fins(acc, 88.0, 56.0, 2.5, 0.0, 0.0, 38.0, 157.0, 0.9, M_STEEL, 2.0)
    corner_fins(acc, 76.0, 50.0, 2.2, 0.0, 0.0, 157.0, 224.0, 0.9, M_STEEL, 1.9)
    corner_fins(acc, 64.0, 42.0, 2.0, 0.0, 0.0, 224.0, 272.0, 0.9, M_STEEL, 1.8)

    # vertical neon strips on the band faces
    panel_y(acc, -31.0, -29.4, -28.9, 42.0, 146.0, M_CYAN, proud=1.7, embed=0.35, side=-1)
    panel_x(acc, -18.0, -16.4, 44.9, 42.0, 146.0, M_MAG, proud=1.7, embed=0.35, side=1)
    panel_y(acc, 26.0, 27.5, -25.9, 161.0, 213.0, M_MAG, proud=1.7, embed=0.35, side=-1)
    panel_x(acc, 12.0, 13.6, -38.9, 161.0, 213.0, M_CYAN, proud=1.7, embed=0.35, side=-1)
    panel_y(acc, -9.0, -7.5, -21.9, 228.0, 261.0, M_CYAN, proud=1.7, embed=0.35, side=-1)

    # louver banks on the dark plant floors
    louver_bank(acc, -27.0, d1, (-28.0, 0.0, 28.0), 10.0)
    louver_bank(acc, -25.0, d2, (-20.0, 20.0), 9.0)
    louver_bank(acc, -21.0, d3, (-14.0, 14.0), 8.0)

    # terrace plant boxes
    add_box(acc, -42.9, -39.1, -8.0, 8.0, 157.0, 160.5, M_HULL)
    add_box(acc, 39.1, 42.9, -8.0, 8.0, 157.0, 160.5, M_HULL)
    add_box(acc, -36.9, -33.1, -6.0, 6.0, 224.0, 227.4, M_HULL)
    add_box(acc, 33.1, 36.9, -6.0, 6.0, 224.0, 227.4, M_HULL)

    # crown
    crown_lantern(acc, 0.0, 0.0, 279.0, 34.0, 20.0, 11.0, M_CYAN, 40.0, 26.0)
    add_box(acc, -24.0, 24.0, -15.0, 15.0, 291.0, 292.8, M_TRIM)
    add_box(acc, -15.0, 15.0, -9.0, 9.0, 292.8, 295.2, M_HULL)
    add_box(acc, -6.0, 6.0, -5.0, 5.0, 295.2, 297.2, M_STEEL)
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = sx * 24.0, sy * 13.5
            add_box(acc, px - 1.6, px + 1.6, py - 1.6, py + 1.6, 278.5, 288.0, M_STEEL)
            add_box(acc, px - 1.9, px + 1.9, py - 1.9, py + 1.9, 288.0, 289.2, M_AMB)
    for sx in (1, -1):
        add_cyl(acc, sx * 16.0, 0.0, 278.5, 294.8, 0.9, 0.45, 6, M_STEEL)
        add_beacon(acc, sx * 16.0, 0.0, 294.6, 0.95, 2.4)
    add_cyl(acc, 0.0, 0.0, 296.8, 298.6, 1.5, 0.85, 8, M_STEEL)
    add_beacon(acc, 0.0, 0.0, 298.35, 1.5, 1.65)

    # podium signs + portal (front face y = -39, sides x = +-56)
    panel_y(acc, -34.0, 34.0, -39.0, 9.6, 11.2, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-30.0, -23.5), (-21.5, -12.0), (-10.0, -3.0), (3.0, 12.5), (14.5, 22.0), (24.0, 30.5)):
        panel_y(acc, x0, x1, -39.0, 12.2, 15.8, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -39.0, 10.0, 7.4, M_CYAN)
    for sx in (1, -1):
        panel_x(acc, -22.0, 22.0, sx * 56.0, 9.6, 11.2, M_AMB, proud=1.2, embed=0.3, side=sx)
        for (y0, y1) in ((-18.0, -8.0), (-4.0, 8.0), (12.0, 20.0)):
            panel_x(acc, y0, y1, sx * 56.0, 12.4, 15.6, M_MAG if sx > 0 else M_CYAN, proud=1.35, embed=0.3, side=sx)


# ================================================================== B — twin linked towers, 360 m
def _twin_tower(acc, cx, top_shaft, top_plinth, collar_mat, spire_top):
    plan = mk_rect_plan(42.0, 54.0, 2.2, cx, 0.0)
    L = []
    push(L, plan, 35.6, None)
    dark = add_tower(L, plan, 35.6, top_shaft, base=2.0, top=5.0, bw=15.0, bg=3.0, proud=0.85)
    P2 = mk_rect_plan(38.0, 46.0, 2.0, cx, 0.0)
    push(L, P2, top_shaft, M_TRIM)
    push(L, P2, top_shaft + 3.0, M_STEEL)
    push(L, P2, top_plinth, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False), center=(cx, 0.0))

    corner_fins(acc, 42.0, 54.0, 2.2, cx, 0.0, 35.6, top_shaft, 0.85, M_STEEL, 2.0)
    yb = 27.0 + 0.85
    panel_y(acc, cx - 5.0, cx - 3.5, -yb, 38.5, top_shaft - 10.0,
            M_CYAN if cx < 0 else M_MAG, proud=1.7, embed=0.35, side=-1)
    panel_y(acc, cx + 2.0, cx + 3.5, yb, 38.5, top_shaft - 10.0,
            M_MAG if cx < 0 else M_CYAN, proud=1.7, embed=0.35, side=1)
    ox = cx + (21.85 if cx > 0 else -21.85)
    panel_x(acc, -2.0, -0.4, ox, 38.5, top_shaft - 10.0, M_AMB, proud=1.7, embed=0.35,
            side=(1 if cx > 0 else -1))
    louver_bank(acc, -27.0, dark, (cx - 9.0, cx + 9.0), 6.0)

    crown_lantern(acc, cx, 0.0, top_plinth, 22.0, 30.0, 12.0, collar_mat, 26.0, 34.0)
    zc = top_plinth + 12.0
    add_box(acc, cx - 19.0, cx + 19.0, -21.0, 21.0, zc + 1.0, zc + 3.4, M_TRIM)
    add_box(acc, cx - 11.0, cx + 11.0, -13.0, 13.0, zc + 3.4, zc + 6.0, M_HULL)
    add_box(acc, cx - 5.0, cx + 5.0, -5.0, 5.0, zc + 6.0, zc + 8.0, M_STEEL)
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = cx + sx * 15.0, sy * 11.0
            add_box(acc, px - 1.3, px + 1.3, py - 1.3, py + 1.3, top_plinth - 0.5, top_plinth + 6.5, M_STEEL)
            add_box(acc, px - 1.55, px + 1.55, py - 1.55, py + 1.55, top_plinth + 6.5, top_plinth + 7.5, M_AMB)
    add_cyl(acc, cx, 0.0, zc + 7.4, spire_top - 5.2, 1.9, 0.9, 8, M_STEEL)
    add_beacon(acc, cx, 0.0, spire_top - 5.6, 1.8, 5.6)
    for sx in (1, -1):
        add_cyl(acc, cx + sx * 16.0, 0.0, zc + 2.6, zc + 13.0, 0.8, 0.4, 6, M_STEEL)
        add_beacon(acc, cx + sx * 16.0, 0.0, zc + 12.8, 0.85, 2.0)


def build_b(acc):
    L = []
    P1 = mk_rect_plan(110.0, 64.0, 3.0)
    push(L, P1, 0.0, None)
    push(L, P1, 3.0, M_DARK)
    push_ring(L, P1, 3.0, 4.4, M_AMB, 0.55)
    push(L, P1, 18.0, M_WIN)
    push(L, P1, 20.0, M_TRIM)
    P2 = mk_rect_plan(100.0, 58.0, 2.8)
    push(L, P2, 20.0, M_TRIM)
    push(L, P2, 21.4, M_DARK)
    push_ring(L, P2, 21.4, 22.8, M_MAG, 0.55)
    push(L, P2, 36.0, M_WIN)
    push(L, P2, 38.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    _twin_tower(acc, -27.0, 318.0, 324.0, M_CYAN, 360.0)
    _twin_tower(acc, 27.0, 300.0, 306.0, M_MAG, 342.0)

    for zb in (100.0, 176.0, 250.0):
        add_box(acc, -10.0, 10.0, -13.0, 13.0, zb, zb + 2.4, M_STEEL)
        add_box(acc, -9.6, 9.6, -12.6, 12.6, zb + 2.4, zb + 11.6, M_WIN)
        add_box(acc, -10.0, 10.0, -13.0, 13.0, zb + 11.6, zb + 14.0, M_DARK)
        add_box(acc, -8.0, 8.0, -9.0, 9.0, zb - 0.8, zb + 0.2, M_CYAN)
        add_box(acc, -6.0, 6.0, -8.0, 8.0, zb + 13.8, zb + 15.4, M_HULL)

    panel_y(acc, -36.0, 36.0, -32.0, 9.6, 11.2, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-33.0, -26.0), (-24.0, -15.0), (-13.0, -4.0), (4.5, 13.5), (15.5, 24.0), (26.0, 33.0)):
        panel_y(acc, x0, x1, -32.0, 12.2, 15.8, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -32.0, 9.0, 7.4, M_CYAN)
    for sx in (1, -1):
        panel_x(acc, -18.0, 18.0, sx * 55.0, 9.6, 11.2, M_AMB, proud=1.2, embed=0.3, side=sx)
        for (y0, y1) in ((-14.0, -4.0), (0.0, 10.0), (14.0, 20.0)):
            panel_x(acc, y0, y1, sx * 55.0, 12.4, 15.6, M_MAG if sx > 0 else M_CYAN, proud=1.35, embed=0.3, side=sx)
    add_box(acc, -53.9, -51.2, -9.0, 9.0, 20.0, 23.4, M_HULL)
    add_box(acc, 51.2, 53.9, -9.0, 9.0, 20.0, 23.4, M_HULL)


# ================================================================== C — cantilever stack, 420 m
def build_c(acc):
    L = []
    P1 = mk_rect_plan(104.0, 74.0, 3.0)
    push(L, P1, 0.0, None)
    push(L, P1, 4.0, M_DARK)
    push_ring(L, P1, 4.0, 5.4, M_AMB, 0.55)
    push(L, P1, 18.0, M_WIN)
    push(L, P1, 20.0, M_TRIM)
    P2 = mk_rect_plan(94.0, 66.0, 2.8)
    push(L, P2, 20.0, M_TRIM)
    push(L, P2, 22.6, M_DARK)
    push_ring(L, P2, 22.6, 24.0, M_MAG, 0.55)
    push(L, P2, 37.0, M_WIN)
    push(L, P2, 42.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    # (z0, z1, cx, hw, plan)
    blocks = [
        (41.6, 90.0, -10.0, 36.0, mk_rect_plan(72.0, 52.0, 2.4, -10.0, 0.0)),
        (95.0, 164.0, 10.0, 36.0, mk_rect_plan(72.0, 52.0, 2.4, 10.0, 0.0)),
        (169.0, 217.0, -8.0, 36.0, mk_rect_plan(72.0, 52.0, 2.4, -8.0, 0.0)),
        (222.0, 291.0, 8.0, 36.0, mk_rect_plan(72.0, 52.0, 2.4, 8.0, 0.0)),
        (296.0, 344.0, -5.0, 36.0, mk_rect_plan(72.0, 52.0, 2.4, -5.0, 0.0)),
        (349.0, 397.0, 4.0, 30.0, mk_rect_plan(60.0, 46.0, 2.2, 4.0, 0.0)),
    ]
    # short dark service cores inside the five 5 m transfer gaps (embedded 0.6 into both blocks)
    Pcore = mk_rect_plan(46.0, 36.0, 2.0)
    for (g0, g1) in ((90.0, 95.0), (164.0, 169.0), (217.0, 222.0), (291.0, 296.0), (344.0, 349.0)):
        CL = []
        push(CL, Pcore, g0 - 0.6, None)
        push(CL, Pcore, g0 + 0.9, M_DARK)
        push(CL, Pcore, g0 + 2.0, M_TRIM)
        push(CL, Pcore, g0 + 3.1, M_AMB)
        push(CL, Pcore, g1 + 0.6, M_DARK)
        emit_loft(acc, CL, cap_bot=(M_DARK, False), cap_top=(M_DARK, False))

    for bi, (z0, z1, cx, hw, plan) in enumerate(blocks):
        BL = []
        push(BL, plan, z0, None)
        push(BL, plan, z0 + 1.2, M_AMB)                     # glowing under-belt
        add_tower(BL, plan, z0 + 1.2, z1, base=0.8, top=2.0, bw=15.0, bg=3.0, proud=0.85, top_trim=2.0)
        emit_loft(acc, BL, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False), center=(cx, 0.0))
        face = cx + (hw + 0.85 if cx > 0 else -(hw + 0.85))
        panel_x(acc, -8.2, -6.6, face, z0 + 4.0, z1 - 4.0, M_CYAN if bi % 2 == 0 else M_MAG,
                proud=1.65, embed=0.35, side=(1 if cx > 0 else -1))
        if bi in (1, 3):
            panel_y(acc, cx - 12.0, cx + 12.0, -26.85, z0 + 26.0, z0 + 27.6, M_AMB,
                    proud=1.55, embed=0.3, side=-1)
    corner_fins(acc, 72.0, 52.0, 2.4, 10.0, 0.0, 95.0, 164.0, 0.85, M_STEEL, 2.2)
    corner_fins(acc, 72.0, 52.0, 2.4, 8.0, 0.0, 222.0, 291.0, 0.85, M_STEEL, 2.2)

    # diagonal braces under the five cantilever overhangs (both faces)
    braces = [
        ((20.0, 76.0), (42.0, 98.0), 14.0),
        ((-16.0, 150.0), (-40.0, 172.0), 14.0),
        ((18.0, 204.0), (40.0, 225.0), 14.0),
        ((-18.0, 278.0), (-37.0, 299.0), 14.0),
        ((18.0, 330.0), (30.0, 352.0), 13.0),
    ]
    for (p0, p1, yy) in braces:
        for sy in (1, -1):
            add_rod(acc, (p0[0], sy * yy, p0[1]), (p1[0], sy * yy, p1[1]), 1.15, 1.15, 6, M_STEEL)

    # plant boxes on the exposed overhang ledges of the transfer gaps
    for (x0, x1, y0, y1, z0, z1) in [
            (-42.5, -36.0, -17.0, 17.0, 90.0, 93.8),
            (32.5, 42.5, -15.0, 1.0, 164.0, 167.6),
            (-42.0, -32.5, -12.0, 10.0, 217.0, 220.4),
            (34.0, 42.5, -8.0, 12.0, 291.0, 294.4),
            (-39.5, -29.5, -10.0, 10.0, 344.0, 347.6)]:
        add_box(acc, x0, x1, y0, y1, z0, z1, M_HULL)

    # crown: deck, halo ring, lantern, pylons, spire to 420
    add_box(acc, 4.0 - 32.0, 4.0 + 32.0, -25.0, 25.0, 396.5, 400.5, M_TRIM)
    crown_lantern(acc, 4.0, 0.0, 400.5, 26.0, 18.0, 10.5, M_CYAN, 30.0, 22.0)
    zc = 400.5 + 10.5
    add_box(acc, 4.0 - 20.0, 4.0 + 20.0, -15.0, 15.0, zc + 1.0, zc + 3.0, M_TRIM)
    add_box(acc, 4.0 - 10.0, 4.0 + 10.0, -7.0, 7.0, zc + 3.0, zc + 5.0, M_HULL)
    add_box(acc, 4.0 - 4.0, 4.0 + 4.0, -4.0, 4.0, zc + 5.0, zc + 6.4, M_STEEL)
    add_halo_ring(acc, 4.0, 0.0, 406.0, 27.0, 0.9, 1.0, 24, M_CYAN)
    for sx in (1, -1):
        xa, xb = sorted((4.0 + sx * 12.0, 4.0 + sx * 26.9))
        add_box(acc, xa, xb, -0.7, 0.7, 405.3, 406.7, M_STEEL)
        ya, yb = sorted((sx * 8.5, sx * 26.6))
        add_box(acc, 4.0 - 0.7, 4.0 + 0.7, ya, yb, 405.3, 406.7, M_STEEL)
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = 4.0 + sx * 22.0, sy * 16.0
            add_box(acc, px - 1.5, px + 1.5, py - 1.5, py + 1.5, 400.0, 410.0, M_STEEL)
            add_box(acc, px - 1.8, px + 1.8, py - 1.8, py + 1.8, 410.0, 411.2, M_AMB)
    add_cyl(acc, 4.0, 0.0, zc + 5.6, zc + 7.2, 1.6, 1.0, 8, M_STEEL)
    add_beacon(acc, 4.0, 0.0, 417.6, 1.8, 2.4)
    for sx in (1, -1):
        add_cyl(acc, 4.0 + sx * 15.0, 0.0, 413.0, 417.0, 0.7, 0.35, 6, M_STEEL)
        add_beacon(acc, 4.0 + sx * 15.0, 0.0, 416.8, 0.95, 1.8)

    # podium signs + portal (front face y = -37, sides x = +-52)
    panel_y(acc, -38.0, 38.0, -37.0, 10.4, 12.0, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-34.0, -26.0), (-24.0, -13.5), (-11.5, -2.0), (2.0, 11.5), (13.5, 22.0), (24.0, 34.0)):
        panel_y(acc, x0, x1, -37.0, 13.2, 16.8, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -37.0, 11.0, 8.4, M_CYAN)
    for sx in (1, -1):
        panel_x(acc, -20.0, 20.0, sx * 52.0, 10.4, 12.0, M_AMB, proud=1.2, embed=0.3, side=sx)
        for (y0, y1) in ((-16.0, -6.0), (-2.0, 10.0), (14.0, 20.0)):
            panel_x(acc, y0, y1, sx * 52.0, 13.4, 16.6, M_CYAN if sx > 0 else M_MAG, proud=1.35, embed=0.3, side=sx)


# ================================================================== D — curved tower, 480 m
def build_d(acc):
    L = []
    P0 = mk_rrect_plan(104.0, 78.0, 28.0, 32)
    push(L, P0, 0.0, None)
    push(L, P0, 6.0, M_DARK)
    push_ring(L, P0, 6.0, 7.4, M_AMB, 0.55)
    push(L, P0, 26.4, M_WIN)
    push(L, P0, 29.4, M_TRIM)
    push(L, P0, 41.4, M_WIN)
    push(L, P0, 44.0, M_TRIM)

    PA = mk_rrect_plan(76.0, 56.0, 24.0, 32)
    push(L, PA, 44.0, M_TRIM)
    d1 = add_tower(L, PA, 44.0, 200.0, base=2.0, top=9.0, bw=44.0, bg=4.0, proud=0.9, min_band=6.0, top_trim=0.0)
    PB = mk_rrect_plan(68.0, 50.0, 22.0, 32)
    push(L, PB, 200.0, M_DARK)
    d2 = add_tower(L, PB, 200.0, 330.0, base=2.0, top=9.0, bw=44.0, bg=4.0, proud=0.9, min_band=6.0, top_trim=0.0)
    PC = mk_rrect_plan(58.0, 44.0, 20.0, 32)
    push(L, PC, 330.0, M_DARK)
    d3 = add_tower(L, PC, 330.0, 428.0, base=2.0, top=9.0, bw=44.0, bg=4.0, proud=0.9, min_band=6.0, top_trim=0.0)
    PD = mk_rrect_plan(44.0, 34.0, 14.0, 32)
    push(L, PD, 428.0, M_DARK)
    push(L, PD, 432.0, M_STEEL)
    push(L, PD, 436.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    secs = [(76.0, 56.0, 44.0, 200.0, M_CYAN, M_MAG, d1), (68.0, 50.0, 200.0, 330.0, M_MAG, M_CYAN, d2),
            (58.0, 44.0, 330.0, 428.0, M_CYAN, M_MAG, d3)]
    for (w, d, z0, z1, col_f, col_b, dark) in secs:
        hw, hd = w * 0.5, d * 0.5
        yb = hd + 0.9
        xb = hw + 0.9
        for sy in (1, -1):
            ya, ybb = sorted((sy * (yb - 1.4), sy * (yb + 1.25)))
            add_box(acc, -1.5, 1.5, ya, ybb, z0 + 2.5, z1 - 3.0, M_STEEL)
        panel_y(acc, -0.75, 0.75, -(yb + 1.25), z0 + 10.0, z1 - 9.0, col_f, proud=1.15, embed=0.45, side=-1)
        panel_y(acc, -0.75, 0.75, yb + 1.25, z0 + 26.0, z1 - 9.0, col_b, proud=1.15, embed=0.45, side=1)
        # louver boxes on the dark plant floor (front face of the core)
        if dark:
            za, zb = dark[0] + 0.6, dark[1] - 0.4
            panel_y(acc, -4.5, 4.5, -hd, za, zb, M_HULL, proud=1.4, embed=0.4, side=-1)

    for (z, x0, x1) in ((200.0, 34.9, 37.0), (330.0, 30.2, 32.9), (428.0, 23.2, 27.9)):
        add_box(acc, -x1, -x0, -3.5, 3.5, z, z + 3.4, M_HULL)
        add_box(acc, x0, x1, -3.5, 3.5, z, z + 3.4, M_HULL)
    for sx in (1, -1):
        for sy in (1, -1):
            add_box(acc, sx * 36.0, sx * 45.8, sy * 12.0, sy * 16.0, 44.0, 47.4, M_HULL)
    for sy in (1, -1):
        add_box(acc, -12.0, 12.0, sy * 30.3, sy * 37.9, 44.0, 47.4, M_HULL)

    def drum(plan, z0, z1, mat, n=12):
        emit_loft(acc, [(plan(0.0), z0, None, True), (plan(0.0), z1, mat, True)],
                  cap_bot=(mat, False), cap_top=(mat, False))
    drum(mk_rrect_plan(28.0, 20.0, 7.0, 8), 435.6, 448.0, M_GLASS)
    drum(mk_rrect_plan(32.0, 24.0, 8.0, 8), 446.0, 449.5, M_CYAN)
    drum(mk_rrect_plan(42.0, 32.0, 9.0, 8), 449.5, 452.0, M_TRIM)
    drum(mk_rrect_plan(26.0, 18.0, 6.0, 8), 452.0, 454.8, M_HULL)
    add_cyl(acc, 0.0, 0.0, 454.0, 457.2, 4.2, 3.0, 8, M_STEEL)
    for sx in (1, -1):
        add_cyl(acc, sx * 18.0, 0.0, 450.5, 468.6, 0.75, 0.4, 6, M_STEEL)
        add_beacon(acc, sx * 18.0, 0.0, 468.4, 0.85, 1.9)
    add_cyl(acc, 0.0, 0.0, 456.8, 476.2, 2.4, 0.9, 8, M_STEEL)
    add_beacon(acc, 0.0, 0.0, 475.6, 2.2, 4.4)

    panel_y(acc, -22.0, 22.0, -39.0, 10.5, 12.1, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-20.0, -11.0), (-8.5, 0.0), (3.0, 12.5), (15.0, 20.0)):
        panel_y(acc, x0, x1, -39.0, 13.3, 16.7, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -39.0, 8.0, 8.2, M_CYAN)
    for sx in (1, -1):
        panel_x(acc, -7.0, 7.0, sx * 52.0, 10.5, 12.1, M_AMB, proud=1.2, embed=0.3, side=sx)
        panel_x(acc, -6.0, 0.0, sx * 52.0, 13.4, 16.6, M_MAG if sx > 0 else M_CYAN, proud=1.35, embed=0.3, side=sx)
        panel_x(acc, 2.0, 7.0, sx * 52.0, 13.4, 16.6, M_CYAN if sx > 0 else M_MAG, proud=1.35, embed=0.3, side=sx)


# ================================================================== E — portal tower, 560 m
def build_e(acc):
    L = []
    P1 = mk_rect_plan(116.0, 78.0, 3.2)
    push(L, P1, 0.0, None)
    push(L, P1, 4.0, M_DARK)
    push_ring(L, P1, 4.0, 5.4, M_AMB, 0.55)
    push(L, P1, 22.4, M_WIN)
    push(L, P1, 25.4, M_TRIM)
    P2 = mk_rect_plan(108.0, 70.0, 3.0)
    push(L, P2, 25.4, M_TRIM)
    push(L, P2, 28.4, M_DARK)
    push_ring(L, P2, 28.4, 29.8, M_MAG, 0.55)
    push(L, P2, 42.8, M_WIN)
    push(L, P2, 46.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    # two legs 30x64 centred at x = +-31 (inner faces at +-16), z 44..252
    for sx in (1, -1):
        cx = sx * 31.0
        PL = mk_rect_plan(30.0, 64.0, 2.5, cx, 0.0)
        LL = []
        push(LL, PL, 43.6, None)
        dark = add_tower(LL, PL, 43.6, 252.0, base=2.0, top=9.0, bw=24.0, bg=3.0, proud=0.85)
        emit_loft(acc, LL, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False), center=(cx, 0.0))
        corner_fins(acc, 30.0, 64.0, 2.5, cx, 0.0, 43.6, 252.0, 0.85, M_STEEL, 2.2)
        panel_y(acc, cx + sx * 10.0 - 0.75, cx + sx * 10.0 + 0.75, -32.85, 46.0, 240.0,
                M_CYAN if sx < 0 else M_MAG, proud=1.7, embed=0.35, side=-1)
        panel_x(acc, -2.0, 2.0, sx * 15.15, 48.0, 250.0, M_AMB, proud=1.7, embed=0.35, side=-sx)
        louver_bank(acc, -32.0, dark, (cx - 7.0, cx + 7.0), 7.0)

    # lintel + upper shaft + crown plinth in one ring loft
    T = []
    PLT = mk_rect_plan(94.4, 66.4, 3.1)
    push(T, PLT, 250.0, None)
    dt = add_tower(T, PLT, 250.0, 302.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    PU1 = mk_rect_plan(84.0, 58.0, 2.8)
    push(T, PU1, 302.0, M_DARK)
    d1 = add_tower(T, PU1, 302.0, 470.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    PU2 = mk_rect_plan(68.0, 48.0, 2.4)
    push(T, PU2, 470.0, M_DARK)
    d2 = add_tower(T, PU2, 470.0, 524.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    PU3 = mk_rect_plan(54.0, 38.0, 2.2)
    push(T, PU3, 524.0, M_TRIM)
    push(T, PU3, 527.0, M_STEEL)
    push(T, PU3, 530.0, M_TRIM)
    emit_loft(acc, T, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    panel_y(acc, -30.0, 30.0, -34.1, 250.8, 253.0, M_AMB, proud=1.6, embed=0.3, side=-1)
    for (w, d, z0, z1, cf, cb) in ((84.0, 58.0, 302.0, 470.0, M_CYAN, M_MAG),
                                   (68.0, 48.0, 470.0, 524.0, M_MAG, M_CYAN)):
        corner_fins(acc, w, d, 2.8, 0.0, 0.0, z0, z1, 0.9, M_STEEL, 2.4)
        yb = d * 0.5 + 0.9
        panel_y(acc, -1.1, 0.9, -yb, z0 + 8.0, z1 - 11.0, cf, proud=1.7, embed=0.35, side=-1)
        panel_y(acc, -0.9, 1.1, yb, z0 + 8.0, z1 - 11.0, cb, proud=1.7, embed=0.35, side=1)
    louver_bank(acc, -33.2, dt, (-20.0, 0.0, 20.0), 10.0)
    louver_bank(acc, -29.0, d1, (-24.0, 0.0, 24.0), 10.0)
    louver_bank(acc, -24.0, d2, (-16.0, 16.0), 9.0)

    for zb in (132.0, 190.0):
        add_box(acc, -18.0, 18.0, -18.0, 18.0, zb, zb + 2.4, M_STEEL)
        add_box(acc, -17.6, 17.6, -17.6, 17.6, zb + 2.4, zb + 11.6, M_WIN)
        add_box(acc, -18.0, 18.0, -18.0, 18.0, zb + 11.6, zb + 14.0, M_DARK)
        add_box(acc, -17.5, 17.5, -13.0, 13.0, zb - 1.2, zb + 0.2, M_CYAN)
        add_box(acc, -5.0, 5.0, -6.0, 6.0, zb + 13.8, zb + 15.2, M_HULL)

    crown_lantern(acc, 0.0, 0.0, 530.0, 28.0, 20.0, 11.0, M_CYAN, 32.0, 24.0)
    zc = 530.0 + 11.0
    add_box(acc, -22.0, 22.0, -16.0, 16.0, zc + 1.0, zc + 4.0, M_TRIM)
    add_box(acc, -13.0, 13.0, -9.0, 9.0, zc + 4.0, zc + 7.0, M_HULL)
    add_box(acc, -5.0, 5.0, -5.0, 5.0, zc + 7.0, zc + 9.4, M_STEEL)
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = sx * 17.5, sy * 12.0
            add_cyl(acc, px, py, zc + 2.5, 552.0, 0.8, 0.4, 6, M_STEEL)
            add_beacon(acc, px, py, 551.8, 0.9, 2.2)
    add_cyl(acc, 0.0, 0.0, zc + 8.0, 555.4, 1.9, 0.85, 8, M_STEEL)
    add_beacon(acc, 0.0, 0.0, 555.0, 1.6, 5.0)

    for (z, sx0, sx1, fy0, fy1) in ((302.0, 43.1, 46.1, -32.1, -30.1), (470.0, 35.1, 40.9, -27.9, -25.1),
                                    (524.0, 28.1, 32.9, -22.9, -20.1)):
        add_box(acc, -sx1, -sx0, -6.0, 6.0, z, z + 3.4, M_HULL)
        add_box(acc, sx0, sx1, -6.0, 6.0, z, z + 3.4, M_HULL)
        add_box(acc, -11.0, 11.0, fy0, fy1, z, z + 3.2, M_HULL)
        add_box(acc, -11.0, 11.0, -fy1, -fy0, z, z + 3.2, M_HULL)

    panel_y(acc, -40.0, 40.0, -39.0, 10.4, 12.0, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-36.0, -29.0), (-27.0, -17.0), (-15.0, -5.5), (5.5, 15.0), (17.0, 27.0), (29.0, 36.0)):
        panel_y(acc, x0, x1, -39.0, 13.2, 16.8, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -39.0, 12.0, 9.0, M_AMB)
    for sx in (1, -1):
        panel_x(acc, -22.0, 22.0, sx * 58.0, 10.4, 12.0, M_AMB, proud=1.2, embed=0.3, side=sx)
        for (y0, y1) in ((-18.0, -8.0), (-4.0, 8.0), (12.0, 22.0)):
            panel_x(acc, y0, y1, sx * 58.0, 13.4, 16.6, M_MAG if sx > 0 else M_CYAN, proud=1.35, embed=0.3, side=sx)
    for sx in (1, -1):
        add_box(acc, sx * 47.1, sx * 52.9, -10.0, 10.0, 46.0, 49.4, M_HULL)
    for sy in (1, -1):
        add_box(acc, -14.0, 14.0, sy * 33.1, sy * 34.9, 46.0, 49.0, M_HULL)


# ================================================================== F — chamfered skyscraper, 640 m
def build_f(acc):
    L = []
    P1 = mk_rect_plan(118.0, 80.0, 4.0)
    push(L, P1, 0.0, None)
    push(L, P1, 5.0, M_DARK)
    push_ring(L, P1, 5.0, 6.4, M_AMB, 0.55)
    push(L, P1, 24.6, M_WIN)
    push(L, P1, 28.0, M_TRIM)
    P2 = mk_rect_plan(108.0, 76.0, 4.0)
    push(L, P2, 28.0, M_TRIM)
    push(L, P2, 30.6, M_DARK)
    push_ring(L, P2, 30.6, 32.0, M_MAG, 0.55)
    push(L, P2, 48.6, M_WIN)
    push(L, P2, 52.0, M_TRIM)
    S1 = mk_rect_plan(88.0, 72.0, 22.0)
    push(L, S1, 52.0, M_TRIM)
    d1 = add_tower(L, S1, 52.0, 250.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    S2 = mk_rect_plan(78.0, 64.0, 19.5)
    push(L, S2, 250.0, M_DARK)
    d2 = add_tower(L, S2, 250.0, 410.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    S3 = mk_rect_plan(64.0, 54.0, 16.0)
    push(L, S3, 410.0, M_DARK)
    d3 = add_tower(L, S3, 410.0, 540.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    S4 = mk_rect_plan(48.0, 42.0, 12.0)
    push(L, S4, 540.0, M_DARK)
    d4 = add_tower(L, S4, 540.0, 606.0, base=2.0, top=9.0, bw=15.0, bg=3.0, proud=0.9)
    S5 = mk_rect_plan(38.0, 34.0, 10.0)
    push(L, S5, 606.0, M_DARK)
    push(L, S5, 610.0, M_STEEL)
    push(L, S5, 614.0, M_TRIM)
    emit_loft(acc, L, cap_bot=(M_DARK, False), cap_top=(M_TRIM, False))

    tiers = [(88.0, 72.0, 52.0, 250.0, M_CYAN, M_MAG, d1), (78.0, 64.0, 250.0, 410.0, M_MAG, M_CYAN, d2),
             (64.0, 54.0, 410.0, 540.0, M_CYAN, M_MAG, d3), (48.0, 42.0, 540.0, 606.0, M_MAG, M_CYAN, d4)]
    for (w, d, z0, z1, cf, cb, dark) in tiers:
        corner_fins(acc, w, d, 22.0 if z0 == 52.0 else (19.5 if z0 == 250.0 else (16.0 if z0 == 410.0 else 12.0)), 0.0, 0.0, z0, z1, 0.9, M_STEEL, 2.2)
        yb = d * 0.5 + 0.9
        panel_y(acc, -1.15, 1.15, -yb, z0 + 8.0, z1 - 11.0, cf, proud=1.7, embed=0.35, side=-1)
        panel_y(acc, -1.15, 1.15, yb, z0 + 8.0, z1 - 11.0, cb, proud=1.7, embed=0.35, side=1)
        louver_bank(acc, -d * 0.5, dark, (-w * 0.22, 0.0, w * 0.22), 10.0)

    for (z, sx0, sx1, fy0, fy1) in ((250.0, 40.1, 42.9, -34.9, -33.1), (410.0, 33.1, 37.9, -30.9, -28.1),
                                    (540.0, 25.1, 30.9, -25.9, -22.1), (606.0, 20.1, 22.9, -19.9, -18.1)):
        add_box(acc, -sx1, -sx0, -6.0, 6.0, z, z + 3.6, M_HULL)
        add_box(acc, sx0, sx1, -6.0, 6.0, z, z + 3.6, M_HULL)
        add_box(acc, -11.0, 11.0, fy0, fy1, z, z + 3.2, M_HULL)
        add_box(acc, -11.0, 11.0, -fy1, -fy0, z, z + 3.2, M_HULL)

    crown_lantern(acc, 0.0, 0.0, 614.0, 24.0, 20.0, 10.5, M_AMB, 28.0, 24.0)
    zc = 614.0 + 10.5
    add_box(acc, -22.0, 22.0, -18.0, 18.0, zc + 1.0, zc + 4.0, M_TRIM)
    add_box(acc, -15.0, 15.0, -12.0, 12.0, zc + 4.0, zc + 7.0, M_HULL)
    add_box(acc, -5.0, 5.0, -5.0, 5.0, zc + 7.0, zc + 9.0, M_STEEL)
    for sx in (1, -1):
        for sy in (1, -1):
            px, py = sx * 19.0, sy * 15.0
            add_box(acc, px - 1.3, px + 1.3, py - 1.3, py + 1.3, zc + 2.9, 634.0, M_STEEL)
            add_box(acc, px - 1.6, px + 1.6, py - 1.6, py + 1.6, 634.0, 635.2, M_AMB)
    for sx in (1, -1):
        add_cyl(acc, sx * 11.0, 0.0, zc + 5.0, 636.4, 0.8, 0.4, 6, M_STEEL)
        add_beacon(acc, sx * 11.0, 0.0, 636.2, 0.9, 2.2)
    add_cyl(acc, 0.0, 0.0, zc + 8.2, 636.4, 2.0, 1.0, 8, M_STEEL)
    add_beacon(acc, 0.0, 0.0, 635.4, 2.3, 4.6)

    panel_y(acc, -42.0, 42.0, -40.0, 11.0, 12.6, M_AMB, proud=1.2, embed=0.3, side=-1)
    for (x0, x1) in ((-38.0, -30.0), (-28.0, -18.0), (-16.0, -5.0), (5.0, 16.0), (18.0, 28.0), (30.0, 38.0)):
        panel_y(acc, x0, x1, -40.0, 13.8, 17.4, M_MAG, proud=1.35, embed=0.3, side=-1)
    portal(acc, -40.0, 13.0, 9.6, M_CYAN)
    for sx in (1, -1):
        panel_x(acc, -22.0, 22.0, sx * 59.0, 11.0, 12.6, M_AMB, proud=1.2, embed=0.3, side=sx)
        for (y0, y1) in ((-18.0, -9.0), (-5.0, 7.0), (11.0, 20.0)):
            panel_x(acc, y0, y1, sx * 59.0, 13.8, 17.0, M_MAG if sx > 0 else M_CYAN, proud=1.35, embed=0.3, side=sx)
    for sx in (1, -1):
        for sy in (1, -1):
            add_box(acc, sx * 45.1, sx * 52.9, sy * 6.0, sy * 20.0, 52.0, 56.0, M_HULL)


# ================================================================== mesh / export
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


def make_object(acc, mats, loc):
    me = bpy.data.meshes.new(acc.name)
    me.from_pydata(acc.v, [], acc.f)
    me.update()
    for m in mats:
        me.materials.append(m)
    uvl = me.uv_layers.new(name="UVMap")
    for pi, p in enumerate(me.polygons):
        p.material_index = acc.m[pi]
        p.use_smooth = acc.s[pi]
        uv = acc.uv[pi]
        for k, li in enumerate(p.loop_indices):
            uvl.data[li].uv = uv[k]
    nis, neg = recalc_and_verify(me, acc.name)
    o = bpy.data.objects.new(acc.name, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    print("OBJECT %-12s tris=%5d rawverts=%5d islands=%4d neg=%d" % (acc.name, acc.tris(), len(acc.v), nis, neg))
    if neg:
        raise RuntimeError("negative islands in " + acc.name)
    return o


BUILDERS = [
    ("megablock_a", build_a, (-135.0, -58.0, 0.0), 300.0),
    ("megablock_b", build_b, (0.0, -58.0, 0.0), 360.0),
    ("megablock_c", build_c, (135.0, -58.0, 0.0), 420.0),
    ("megablock_d", build_d, (-135.0, 58.0, 0.0), 480.0),
    ("megablock_e", build_e, (0.0, 58.0, 0.0), 560.0),
    ("megablock_f", build_f, (135.0, 58.0, 0.0), 640.0),
]


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    mats = build_materials()

    accs = []
    for name, fn, loc, H in BUILDERS:
        acc = Acc(name)
        fn(acc)
        zmax = max(v[2] for v in acc.v)
        zmin = min(v[2] for v in acc.v)
        if abs(zmax - H) > 1e-6:
            raise RuntimeError("%s height %.3f != %.1f" % (name, zmax, H))
        if abs(zmin) > 1e-9:
            raise RuntimeError("%s base z %.3f != 0" % (name, zmin))
        make_object(acc, mats, loc)
        accs.append((name, acc, H))

    path = str(GLB)
    rc = bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True,
                                   export_animations=False, export_apply=True,
                                   export_texcoords=True, export_normals=True,
                                   export_tangents=False, export_materials="EXPORT",
                                   export_cameras=False, export_lights=False, export_extras=False)
    if rc != {"FINISHED"}:
        raise RuntimeError("export failed: %r" % (rc,))

    data = Path(path).read_bytes()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    acc_j = j["accessors"]
    per_node = {}
    tris_tot = verts_tot = 0
    for m in j["meshes"]:
        nt = nv = 0
        mn = [1e9, 1e9, 1e9]
        mx = [-1e9, -1e9, -1e9]
        for p in m["primitives"]:
            nt += acc_j[p["indices"]]["count"] // 3
            nv += acc_j[p["attributes"]["POSITION"]]["count"]
            pa = acc_j[p["attributes"]["POSITION"]]
            for k in range(3):
                mn[k] = min(mn[k], pa["min"][k])
                mx[k] = max(mx[k], pa["max"][k])
        per_node[m["name"]] = dict(tris=nt, verts=nv, prims=len(m["primitives"]),
                                   bbox_min=[round(x, 2) for x in mn], bbox_max=[round(x, 2) for x in mx])
        tris_tot += nt
        verts_tot += nv

    coverage = {}
    for name, acc, H in accs:
        by_mat, vby = acc.area_stats()
        vtot = sum(vby)
        coverage[name] = dict(
            win_frac=round(vby[M_WIN] / vtot, 4) if vtot else 0.0,
            win_area=round(vby[M_WIN], 1),
            vert_area=round(vtot, 1),
            mat_area={MAT_NAMES[i]: round(by_mat[i], 1) for i in range(len(MAT_NAMES)) if by_mat[i] > 0},
        )

    report = dict(
        file=str(GLB), bytes=len(data), kb=round(len(data) / 1024.0, 1),
        tris=tris_tot, verts=verts_tot, per_node=per_node, facade=coverage,
        materials=[m["name"] for m in j["materials"]],
        images=[(im.get("name"), im.get("mimeType")) for im in j.get("images", [])],
        ext=j.get("extensionsUsed"),
        nodes=[(n["name"], [round(v, 2) for v in n.get("translation", [0, 0, 0])]) for n in j["nodes"]],
        secs=round(time.time() - t0, 1),
    )
    print("MEGABLOCKS_BUILD_REPORT " + json.dumps(report))
    (HERE / "build_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
