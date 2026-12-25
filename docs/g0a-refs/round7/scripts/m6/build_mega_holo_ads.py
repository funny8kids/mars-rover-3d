#!/usr/bin/env python3
"""build_mega_holo_ads.py - RED STARBASE round 7, m6: mega_holo_ads.glb.

Blender 5.2 builder (run with .scratch/blender/squashfs-root/AppRun --background --python).
Five independently-placeable kit nodes, each built at its own base origin (Blender z=0)
and then laid out in a compact 3-row grid (<=120 m in every axis, so the visual audit's
size-scaled tolerances stay tight):
    billboard_a  80x46 m truss frame + recessed concave mega_ads screen, 2 legs, braces, piles -20 m
    billboard_b  34x88 m double-sided vertical blade, neon_magenta edge tubes, spine mast, piles -16 m
    billboard_c  120x36 m curved mega screen, twin columns with neon_cyan tops, piles -17 m
    neon_arch    70x55 m elliptical portal arch, inner cyan/magenta light strips, banner, feet -15 m
    light_pylon  52 m mast, 4 glowing rings (D 26/20/14/9 m, cyan/amber alternating)

Geometry is pure bmesh (deterministic vertex order). All parts are closed solids with UVs.
"""
import bpy
import bmesh
import math
import os
import sys
import time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ads_layout import uv_rect  # noqa: E402

OUT = os.path.abspath(os.environ.get('RSB_OUT_DIR') or os.path.join(HERE, '..', 'out'))
ATLAS = os.path.abspath(os.environ.get('RSB_ADS_ATLAS') or os.path.join(OUT, 'mega_ads_atlas.png'))
GLB = os.path.join(OUT, 'mega_holo_ads.glb')
os.makedirs(OUT, exist_ok=True)

TAU = math.tau
PALETTE = ['mega_dark', 'mega_steel', 'mega_hull', 'mega_trim', 'mega_glass',
           'neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'mega_ads']
PID = {n: i for i, n in enumerate(PALETTE)}

# unit-cube face table: corners (ix,iy,iz) CCW seen from outside + uv axes
CUBE_FACES = [
    (((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), (1, 2)),      # +X
    (((-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)), (1, 2)),  # -X
    (((1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)), (0, 2)),      # +Y
    (((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)), (0, 2)),  # -Y
    (((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), (0, 1)),      # +Z
    (((-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)), (0, 1)),  # -Z
]


# ════════════════════════════════════════════════════════════════════════ kit
class Kit:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uvl = self.bm.loops.layers.uv.new('UVMap')

    def _f(self, verts, mat, uvs, smooth=False):
        f = self.bm.faces.new(verts)
        f.material_index = PID[mat]
        f.smooth = smooth
        for l, uv in zip(f.loops, uvs):
            l[self.uvl].uv = (uv[0], uv[1])
        return f

    # ---- flat-shaded box (8 shared verts, 6 quads) ----
    def box(self, mat, cx, cy, cz, sx, sy, sz, us=8.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        vs = {}
        for ix in (-1, 1):
            for iy in (-1, 1):
                for iz in (-1, 1):
                    vs[(ix, iy, iz)] = self.bm.verts.new((cx + ix * hx, cy + iy * hy, cz + iz * hz))
        for corners, (ua, va) in CUBE_FACES:
            uvs = []
            for c in corners:
                p = (cx + c[0] * hx, cy + c[1] * hy, cz + c[2] * hz)
                uvs.append((p[ua] / us, p[va] / us))
            self._f([vs[c] for c in corners], mat, uvs, smooth=False)

    def boxc(self, mat, c, s, us=8.0):
        self.box(mat, c[0], c[1], c[2], s[0], s[1], s[2], us)

    # ---- oriented box: ax, az orthonormal; ay = az x ax (right handed) ----
    def obox(self, mat, c, ax, az, sx, sy, sz, us=8.0):
        c = Vector(c)
        ax = Vector(ax).normalized()
        az = Vector(az).normalized()
        ay = az.cross(ax).normalized()
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        vs = {}
        for ix in (-1, 1):
            for iy in (-1, 1):
                for iz in (-1, 1):
                    vs[(ix, iy, iz)] = self.bm.verts.new(c + ax * (ix * hx) + ay * (iy * hy) + az * (iz * hz))
        for corners, (ua, va) in CUBE_FACES:
            uvs = []
            for cc in corners:
                loc = (cc[0] * hx, cc[1] * hy, cc[2] * hz)
                uvs.append((loc[ua] / us, loc[va] / us))
            self._f([vs[cc] for cc in corners], mat, uvs, smooth=False)

    # ---- beam between two points (cross-section w along ax, h along ay) ----
    def beam(self, mat, p1, p2, w, h, us=8.0, ref=(0, 0, 1)):
        p1 = Vector(p1)
        p2 = Vector(p2)
        d = p2 - p1
        L = d.length
        az = d / L
        r = Vector(ref)
        if abs(az.dot(r)) > 0.95:
            r = Vector((1, 0, 0)) if abs(az.x) < 0.9 else Vector((0, 1, 0))
        ax = r.cross(az).normalized()
        self.obox(mat, (p1 + p2) * 0.5, ax, az, w, h, L, us)

    # ---- closed cylinder / tapered cylinder between two points ----
    def cyl(self, mat, p0, p1, r0, r1=None, segs=16, smooth=True, us=4.0):
        if r1 is None:
            r1 = r0
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        L = d.length
        az = d / L
        ref = Vector((0, 0, 1)) if abs(az.z) < 0.9 else Vector((1, 0, 0))
        ax = ref.cross(az).normalized()
        ay = az.cross(ax)
        ring0 = []
        ring1 = []
        for i in range(segs):
            t = TAU * i / segs
            dv = ax * math.cos(t) + ay * math.sin(t)
            ring0.append(self.bm.verts.new(p0 + dv * r0))
            ring1.append(self.bm.verts.new(p1 + dv * r1))
        for i in range(segs):
            j = (i + 1) % segs
            self._f([ring0[i], ring0[j], ring1[j], ring1[i]], mat,
                    [(i / segs, 0.0), ((i + 1) / segs, 0.0), ((i + 1) / segs, L / us), (i / segs, L / us)],
                    smooth=smooth)

        def cap(ring, origin):
            uvs = []
            for v in ring:
                rel = v.co - origin
                uvs.append((rel.dot(ax) / us, rel.dot(ay) / us))
            return uvs

        self._f(list(reversed(ring0)), mat, list(reversed(cap(ring0, p0))), smooth=False)
        self._f(ring1, mat, cap(ring1, p1), smooth=False)

    # ---- torus around an axis ('Z' horizontal ring, 'Y' ring facing +-Y) ----
    def torus(self, mat, c, R, r, maj=48, mino=6, axis='Z', us=6.0):
        c = Vector(c)
        if axis == 'Z':
            u, v, w = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
        elif axis == 'Y':
            u, v, w = Vector((1, 0, 0)), Vector((0, 0, -1)), Vector((0, 1, 0))
        else:
            u, v, w = Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))
        grid = []
        for i in range(maj):
            th = TAU * i / maj
            cdir = u * math.cos(th) + v * math.sin(th)
            ring = []
            for j in range(mino):
                ph = TAU * j / mino
                ring.append(self.bm.verts.new(c + cdir * (R + r * math.cos(ph)) + w * (r * math.sin(ph))))
            grid.append(ring)
        for i in range(maj):
            i2 = (i + 1) % maj
            for j in range(mino):
                j2 = (j + 1) % mino
                self._f([grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]], mat,
                        [(i / maj * TAU, j / mino), ((i + 1) / maj * TAU, j / mino),
                         ((i + 1) / maj * TAU, (j + 1) / mino), (i / maj * TAU, (j + 1) / mino)],
                        smooth=True)

    # ---- closed UV sphere ----
    def sphere(self, mat, c, r, segs=12, rings=6):
        c = Vector(c)
        top = self.bm.verts.new(c + Vector((0, 0, r)))
        bot = self.bm.verts.new(c + Vector((0, 0, -r)))
        rows = []
        for k in range(1, rings):
            phi = math.pi * k / rings
            rr = r * math.sin(phi)
            zz = r * math.cos(phi)
            rows.append([self.bm.verts.new(c + Vector((rr * math.cos(TAU * i / segs),
                                                       rr * math.sin(TAU * i / segs), zz)))
                         for i in range(segs)])
        for i in range(segs):
            j = (i + 1) % segs
            self._f([top, rows[0][i], rows[0][j]], mat,
                    [(i / segs, 1.0), (i / segs, 1.0 - 1.0 / rings), ((i + 1) / segs, 1.0 - 1.0 / rings)], smooth=True)
            self._f([bot, rows[-1][j], rows[-1][i]], mat,
                    [(i / segs, 0.0), ((i + 1) / segs, 1.0 / rings), (i / segs, 1.0 / rings)], smooth=True)
        for k in range(len(rows) - 1):
            for i in range(segs):
                j = (i + 1) % segs
                v0 = 1.0 - (k + 1) / rings
                v1 = 1.0 - (k + 2) / rings
                self._f([rows[k][i], rows[k + 1][i], rows[k + 1][j], rows[k][j]], mat,
                        [(i / segs, v0), (i / segs, v1), ((i + 1) / segs, v1), ((i + 1) / segs, v0)], smooth=True)

    # ---- lofted round mast along z: stations [(z, r)] bottom -> top ----
    def loft(self, mat, stations, cx=0.0, cy=0.0, segs=20, smooth=True, us=6.0):
        rings = []
        for (z, r) in stations:
            rings.append([self.bm.verts.new((cx + r * math.cos(TAU * i / segs),
                                             cy + r * math.sin(TAU * i / segs), z)) for i in range(segs)])
        for k in range(len(rings) - 1):
            for i in range(segs):
                j = (i + 1) % segs
                self._f([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]], mat,
                        [(i / segs * 4, stations[k][0] / us), ((i + 1) / segs * 4, stations[k][0] / us),
                         ((i + 1) / segs * 4, stations[k + 1][0] / us), (i / segs * 4, stations[k + 1][0] / us)],
                        smooth=smooth)
        for ring, zc, flip in ((rings[0], stations[0][0], True), (rings[-1], stations[-1][0], False)):
            uvs = [((v.co.x - cx) / us, (v.co.y - cy) / us) for v in ring]
            if flip:
                self._f(list(reversed(ring)), mat, list(reversed(uvs)), smooth=False)
            else:
                self._f(ring, mat, uvs, smooth=False)

    # ---- flat annulus prism around the Y axis (closed) ----
    def annulus_y(self, mat, c, r_in, r_out, thick, segs=36, us=6.0):
        cx, cy, cz = c
        y0, y1 = cy - thick * 0.5, cy + thick * 0.5
        fi, fo, bi, bo = [], [], [], []
        for i in range(segs):
            t = TAU * i / segs
            ct, st = math.cos(t), math.sin(t)
            fi.append(self.bm.verts.new((cx + r_in * ct, y0, cz - r_in * st)))
            fo.append(self.bm.verts.new((cx + r_out * ct, y0, cz - r_out * st)))
            bi.append(self.bm.verts.new((cx + r_in * ct, y1, cz - r_in * st)))
            bo.append(self.bm.verts.new((cx + r_out * ct, y1, cz - r_out * st)))
        for i in range(segs):
            j = (i + 1) % segs
            u0, u1 = i / segs, (i + 1) / segs
            self._f([fo[i], fo[j], bo[j], bo[i]], mat,
                    [(u0, 0), (u1, 0), (u1, thick / us), (u0, thick / us)], smooth=True)
            self._f([bi[i], bi[j], fi[j], fi[i]], mat,
                    [(u0, 0), (u1, 0), (u1, thick / us), (u0, thick / us)], smooth=True)
            self._f([fi[i], fi[j], fo[j], fo[i]], mat,
                    [(r_in / us, u0), (r_out / us, u0), (r_out / us, u1), (r_in / us, u1)],
                    smooth=False)
            self._f([bo[i], bo[j], bi[j], bi[i]], mat,
                    [(r_out / us, u0), (r_out / us, u1), (r_in / us, u1), (r_in / us, u0)], smooth=False)

    # ---- closed mega_ads box: +-Y faces sample the sub-rect (back mirrored), other faces dark ----
    DARK = (0.01, 0.99)

    def ad_box(self, cx, cy, cz, sx, sy, sz, rect, us=8.0, back_ads=True):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, z0 = cx - hx, cz - hz
        u0, v0, u1, v1 = rect
        vs = {}
        for ix in (-1, 1):
            for iy in (-1, 1):
                for iz in (-1, 1):
                    vs[(ix, iy, iz)] = self.bm.verts.new((cx + ix * hx, cy + iy * hy, cz + iz * hz))
        for fi, (corners, (ua, va)) in enumerate(CUBE_FACES):
            fv = [vs[c] for c in corners]
            if fi in (2, 3):
                uvs = []
                for c in corners:
                    px = cx + c[0] * hx
                    pz = cz + c[2] * hz
                    tu = (px - x0) / sx
                    if fi == 2:  # +Y back: viewer's right is -X
                        uu = u1 - tu * (u1 - u0)
                    else:        # -Y front: viewer's right is +X
                        uu = u0 + tu * (u1 - u0)
                    uvs.append((uu, v0 + (pz - z0) / sz * (v1 - v0)))
                self._f(fv, 'mega_ads', uvs, smooth=False)
            else:
                self._f(fv, 'mega_ads', [self.DARK] * 4, smooth=False)

    # closed mega_ads panel: brand artwork on the -Y face, dark texel on the other five faces
    def ad_panel(self, cx, cy, cz, sx, sy, sz, rect):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        x0, z0 = cx - hx, cz - hz
        u0, v0, u1, v1 = rect
        vs = {}
        for ix in (-1, 1):
            for iy in (-1, 1):
                for iz in (-1, 1):
                    vs[(ix, iy, iz)] = self.bm.verts.new((cx + ix * hx, cy + iy * hy, cz + iz * hz))
        for fi, (corners, (ua, va)) in enumerate(CUBE_FACES):
            fv = [vs[c] for c in corners]
            if fi == 3:  # -Y front
                uvs = []
                for c in corners:
                    px = cx + c[0] * hx
                    pz = cz + c[2] * hz
                    uvs.append((u0 + (px - x0) / sx * (u1 - u0), v0 + (pz - z0) / sz * (v1 - v0)))
                self._f(fv, 'mega_ads', uvs, smooth=False)
            else:
                self._f(fv, 'mega_ads', [self.DARK] * 4, smooth=False)

    # ---- curved screen slab facing -Y: closed solid, all mega_ads ----
    # front face samples the quadrant sub-rect; back + rim faces sample a dark texel (0.01, 0.99)
    def screen_slab(self, x0, x1, z0, z1, y_edge, sag, thick, nx, rect, nz=2, us=8.0):
        xc = (x0 + x1) * 0.5
        xh = (x1 - x0) * 0.5

        def yf(x):
            t = (x - xc) / xh
            return y_edge + sag * (1.0 - t * t)

        xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
        zs = [z0 + (z1 - z0) * k / nz for k in range(nz + 1)]
        F = [[self.bm.verts.new((xs[i], yf(xs[i]), zs[k])) for k in range(nz + 1)] for i in range(nx + 1)]
        B = [[self.bm.verts.new((xs[i], yf(xs[i]) + thick, zs[k])) for k in range(nz + 1)] for i in range(nx + 1)]
        u0, v0, u1, v1 = rect
        for i in range(nx):
            uu0 = u0 + (xs[i] - x0) / (x1 - x0) * (u1 - u0)
            uu1 = u0 + (xs[i + 1] - x0) / (x1 - x0) * (u1 - u0)
            for k in range(nz):
                vv0 = v0 + (zs[k] - z0) / (z1 - z0) * (v1 - v0)
                vv1 = v0 + (zs[k + 1] - z0) / (z1 - z0) * (v1 - v0)
                # front (-Y): x right, z up
                self._f([F[i][k], F[i + 1][k], F[i + 1][k + 1], F[i][k + 1]], 'mega_ads',
                        [(uu0, vv0), (uu1, vv0), (uu1, vv1), (uu0, vv1)], smooth=False)
                # back (+Y): dark texel
                self._f([B[i][k], B[i][k + 1], B[i + 1][k + 1], B[i + 1][k]], 'mega_ads',
                        [self.DARK] * 4, smooth=False)
        # top / bottom rims
        for i in range(nx):
            self._f([F[i][nz], F[i + 1][nz], B[i + 1][nz], B[i][nz]], 'mega_ads', [self.DARK] * 4, smooth=False)
            self._f([F[i + 1][0], F[i][0], B[i][0], B[i + 1][0]], 'mega_ads', [self.DARK] * 4, smooth=False)
        # left / right rims
        for k in range(nz):
            self._f([F[0][k], F[0][k + 1], B[0][k + 1], B[0][k]], 'mega_ads', [self.DARK] * 4, smooth=False)
            self._f([F[nx][k], B[nx][k], B[nx][k + 1], F[nx][k + 1]], 'mega_ads', [self.DARK] * 4, smooth=False)

    # ---- extruded arch ring (single closed shell, one material) ----
    def arch_body(self, mat, stations, y0, y1, us=8.0):
        n = len(stations)
        Of, Ob, If, Ib = [], [], [], []
        for (ox, oz, ix, iz) in stations:
            Of.append(self.bm.verts.new((ox, y0, oz)))
            Ob.append(self.bm.verts.new((ox, y1, oz)))
            If.append(self.bm.verts.new((ix, y0, iz)))
            Ib.append(self.bm.verts.new((ix, y1, iz)))
        for i in range(n - 1):
            j = i + 1
            self._f([Of[i], Of[j], If[j], If[i]], mat,
                    [((Of[i].co.x) / us, Of[i].co.z / us), (Of[j].co.x / us, Of[j].co.z / us),
                     (If[j].co.x / us, If[j].co.z / us), (If[i].co.x / us, If[i].co.z / us)], smooth=False)
            self._f([Ob[i], Ib[i], Ib[j], Ob[j]], mat,
                    [(Ob[i].co.x / us, Ob[i].co.z / us), (Ib[i].co.x / us, Ib[i].co.z / us),
                     (Ib[j].co.x / us, Ib[j].co.z / us), (Ob[j].co.x / us, Ob[j].co.z / us)], smooth=False)
            self._f([Of[i], Ob[i], Ob[j], Of[j]], mat,
                    [(i * 0.25, 0), (i * 0.25, (y1 - y0) / us), ((i + 1) * 0.25, (y1 - y0) / us), ((i + 1) * 0.25, 0)],
                    smooth=True)
            self._f([If[i], If[j], Ib[j], Ib[i]], mat,
                    [(i * 0.25, 0), ((i + 1) * 0.25, 0), ((i + 1) * 0.25, (y1 - y0) / us), (i * 0.25, (y1 - y0) / us)],
                    smooth=True)
        self._f([Of[0], If[0], Ib[0], Ob[0]], mat,
                [(Of[0].co.x / us, y0 / us), (If[0].co.x / us, y0 / us),
                 (If[0].co.x / us, y1 / us), (Of[0].co.x / us, y1 / us)], smooth=False)
        self._f([Of[-1], Ob[-1], Ib[-1], If[-1]], mat,
                [(Of[-1].co.x / us, y0 / us), (Of[-1].co.x / us, y1 / us),
                 (If[-1].co.x / us, y1 / us), (If[-1].co.x / us, y0 / us)], smooth=False)


# ════════════════════════════════════════════════════════════════════ node 1
def build_billboard_a():
    """80 x 46 m deep truss frame, concave mega_ads screen, 2 legs, braces, piles to -20."""
    K = Kit('billboard_a')
    # ---- outer frame ring: 80 x 46, chords depth y -2.2..1.8 (4.0 m), stiles recessed 0.2 ----
    K.box('mega_steel', 0, -0.2, 52.8, 80.0, 4.0, 2.4)        # top chord  z 51.6..54
    K.box('mega_steel', 0, -0.2, 9.2, 80.0, 4.0, 2.4)         # bottom chord z 8..10.4
    K.box('mega_steel', -38.65, -0.2, 31.0, 2.1, 3.6, 42.0)   # left stile x -39.7..-37.6, y -2.0..1.6, z 10..52
    K.box('mega_steel', 38.65, -0.2, 31.0, 2.1, 3.6, 42.0)
    # corner armour gussets (x 36.75..40.45, y -2.75..2.15, z 51.0..54.6 / 7.4..11.0)
    for sx in (-1, 1):
        K.box('mega_trim', sx * 38.6, -0.3, 52.8, 3.7, 4.9, 3.6)
        K.box('mega_trim', sx * 38.6, -0.3, 9.2, 3.7, 4.9, 3.6)
    # ---- rear truss frame ----
    K.box('mega_steel', 0, 3.2, 52.9, 77.0, 0.9, 1.0)         # y 2.75..3.65, z 52.4..53.4
    K.box('mega_steel', 0, 3.2, 9.1, 77.0, 0.9, 1.0)
    K.box('mega_steel', -38.7, 3.2, 31.0, 1.0, 0.6, 44.0)     # x 38.2..39.2, y 2.9..3.5, z 9..53
    K.box('mega_steel', 38.7, 3.2, 31.0, 1.0, 0.6, 44.0)
    for x in (-30, -18, -6, 6, 18, 30):
        K.box('mega_steel', x, 2.45, 52.9, 0.6, 1.7, 0.6)     # struts y 1.6..3.3
        K.box('mega_steel', x, 2.45, 9.1, 0.6, 1.7, 0.6)
    for z in (16, 31, 46):
        K.box('mega_steel', -39.4, 2.35, z, 1.6, 1.9, 0.6)    # side struts y 1.4..3.3
        K.box('mega_steel', 39.4, 2.35, z, 1.6, 1.9, 0.6)
    for i in range(4):
        xa = -36 + i * 18
        K.beam('mega_steel', (xa, 1.5, 53.0), (xa + 18, 3.3, 52.6), 0.45, 0.45)
        K.beam('mega_steel', (xa, 1.5, 9.2), (xa + 18, 3.3, 8.8), 0.45, 0.45)
    # ---- concave mega_ads screen (opening x +-37.6, z 10.4..51.6) ----
    K.screen_slab(-37.6, 37.6, 10.4, 51.6, y_edge=-1.55, sag=1.9, thick=0.5, nx=14,
                  rect=uv_rect('billboard_a'), nz=2)
    # dark gasket frame (vertical y -2.40..-0.80, horizontal y -2.55..-0.95)
    K.box('mega_dark', -37.875, -1.60, 31.0, 1.05, 1.6, 43.2)   # x -38.4..-37.35
    K.box('mega_dark', 37.875, -1.60, 31.0, 1.05, 1.6, 43.2)
    K.box('mega_dark', 0, -1.75, 51.75, 77.2, 1.6, 0.8)         # z 51.35..52.15
    K.box('mega_dark', 0, -1.75, 10.25, 77.2, 1.6, 0.8)         # z 9.85..10.65
    # ---- neon outline: cyan sides+bottom, magenta top ----
    K.box('neon_cyan', -39.9, -2.37, 31.0, 0.8, 0.38, 41.0)     # x 39.5..40.3, y -2.56..-2.18
    K.box('neon_cyan', 39.9, -2.37, 31.0, 0.8, 0.38, 41.0)
    K.box('neon_cyan', 0, -2.35, 9.2, 72.0, 0.55, 0.5)          # y -2.625..-2.075, z 8.95..9.45
    K.box('neon_magenta', 0, -2.35, 53.35, 72.0, 0.55, 0.5)     # z 53.1..53.6
    for z in (20.0, 31.0, 42.0):
        K.box('neon_magenta', -39.0, -2.15, z, 1.0, 0.6, 2.4)   # y -2.45..-1.85
        K.box('neon_magenta', 39.0, -2.15, z, 1.0, 0.6, 2.4)
    # holo emitter pods + cyan lenses on the top chord front
    for x in (-30, -18, -6, 6, 18, 30):
        K.box('mega_trim', x, -2.425, 52.45, 2.6, 0.75, 1.2)    # y -2.8..-2.05, z 51.85..53.05
        K.box('neon_cyan', x, -2.875, 52.45, 1.8, 0.45, 0.42)   # y -3.1..-2.65, z 52.24..52.66
    # ---- crown truss on top of the top chord (z 54+) ----
    K.box('mega_steel', 0, 0.05, 54.3, 62.0, 3.0, 1.4)          # y -1.45..1.55, z 53.6..55.0
    for x in (-28, -14, 0, 14, 28):
        K.box('mega_steel', x, 0.1, 57.25, 1.1, 1.0, 5.5)       # y -0.4..0.6, z 54.5..60.0
    K.box('mega_steel', 0, 0.1, 60.3, 60.0, 1.6, 1.0)           # y -0.7..0.9, z 59.8..60.8
    for i in range(4):
        xa = -28 + i * 14
        K.beam('mega_steel', (xa, 0.0, 55.4), (xa + 14, 0.0, 59.4), 0.5, 0.5, ref=(0, 1, 0))
        K.beam('mega_steel', (xa, 0.22, 59.4), (xa + 14, 0.22, 55.4), 0.5, 0.5, ref=(0, 1, 0))
    K.box('neon_cyan', 0, -0.95, 60.3, 58.0, 0.8, 0.5)          # y -1.35..-0.55, z 60.05..60.55
    K.box('neon_amber', -26.0, 0.1, 61.05, 0.6, 0.6, 0.6)
    K.box('neon_amber', 26.0, 0.1, 61.05, 0.6, 0.6, 0.6)
    for sx in (-32, 32):
        K.cyl('mega_steel', (sx, 0.1, 53.5), (sx, 0.1, 63.6), 0.42, 0.22, segs=12)
        K.cyl('neon_white', (sx, 0.1, 63.4), (sx, 0.1, 65.0), 0.26, 0.12, segs=12)
    # ---- legs, foundations (piles to -20), braces ----
    for sx in (-26, 26):
        K.box('mega_dark', sx, 0.9, -10.5, 5.2, 5.2, 19.0)      # pile z -20..-1.0
        K.box('mega_hull', sx, 0.9, 0.15, 6.8, 6.8, 3.3)        # plinth z -1.5..1.8
        K.box('mega_trim', sx, 0.9, 1.9, 7.2, 7.2, 0.9)         # z 1.45..2.35
        K.box('neon_amber', sx, -2.55, 0.15, 4.6, 0.4, 0.35)    # y -2.75..-2.35, z -0.025..0.325
        K.box('mega_steel', sx, 0.9, 5.6, 3.4, 3.4, 8.6)        # leg z 1.3..9.9
        K.box('mega_trim', sx, 0.9, 4.0, 3.9, 3.9, 0.8)         # z 3.6..4.4
        K.box('mega_trim', sx, 0.9, 7.4, 3.9, 3.9, 0.8)         # z 7.0..7.8
        K.box('mega_hull', sx * 1.10385, 0.9, 2.2, 2.4, 1.4, 2.4)  # fin x 27.5..29.9, z 1.0..3.4
        K.beam('mega_steel', (sx, 0.82, 5.0), (sx * 1.46, 0.82, 10.0), 0.8, 0.8)
        K.beam('mega_steel', (sx, 0.98, 5.0), (sx * 0.58, 0.98, 10.0), 0.8, 0.8)
        K.beam('mega_steel', (sx, 0.9, 3.0), (sx, 3.2, 9.0), 0.6, 0.6, ref=(1, 0, 0))
    # service ladder on the left leg outer side (cylinders, 8 seg)
    for yy in (0.35, 1.45):
        K.cyl('mega_trim', (-27.72, yy, 1.5), (-27.72, yy, 9.8), 0.08, 0.08, segs=8)
    for k in range(9):
        z = 2.2 + k * 0.82
        K.cyl('mega_trim', (-27.76, 0.35, z), (-27.76, 1.45, z), 0.05, 0.05, segs=8)
    # control cabin hung under the bottom chord (with glass window)
    K.box('mega_hull', 0, 0.9, 6.9, 7.0, 3.0, 4.2)              # z 4.8..9.0, y -0.6..2.4
    K.box('mega_glass', 0, -0.70, 7.2, 5.4, 0.36, 1.8)          # y -0.88..-0.52, z 6.3..8.1
    K.box('mega_trim', 0, -0.86, 8.40, 5.8, 0.34, 0.34)         # y -1.03..-0.69, z 8.23..8.57
    K.box('neon_cyan', 0, -0.78, 6.00, 5.8, 0.34, 0.24)         # y -0.95..-0.61, z 5.88..6.12
    # conduit pipes on the right leg front
    for x in (26.75, 27.3):
        K.cyl('mega_trim', (x, -0.86, 1.4), (x, -0.86, 9.6), 0.16, 0.16, segs=12)
    for z in (3.0, 6.2, 8.8):
        K.box('mega_dark', 27.02, -0.86, z, 1.1, 0.5, 0.32)
    return K, (-19.5, 42.0, 0.0)


# ════════════════════════════════════════════════════════════════════ node 2
def build_billboard_b():
    """34 x 88 m vertical blade flag (z 8..96), front mega_ads, spine mast behind, magenta side tubes."""
    K = Kit('billboard_b')
    # ---- blade frame ring: 34 wide, z 8..96, chords y +-0.7, stiles recessed to +-0.55 ----
    K.box('mega_steel', 0, 0, 95.1, 34.0, 1.4, 1.8)        # top    z 94.2..96
    K.box('mega_steel', 0, 0, 8.9, 34.0, 1.4, 1.8)         # bottom z 8..9.8
    K.box('mega_steel', -15.95, 0, 52.0, 1.5, 1.1, 86.0)   # left   x -16.7..-15.2, z 9..95
    K.box('mega_steel', 15.95, 0, 52.0, 1.5, 1.1, 86.0)
    # ---- screen cabinet: front mega_ads (x +-15.4, z 9.6..94.4, y +-0.45), dark sides/back ----
    K.box('mega_dark', 0, 0, 52.0, 30.8, 0.86, 84.8)       # closed dark cabinet body
    K.ad_panel(0, -0.4, 52.0, 29.8, 0.4, 84.0, uv_rect('billboard_b'))   # closed mega_ads panel
    # dark gasket bars: vertical x 15.05..16.7, y +-0.82, z 9.3..94.7 ; top/bottom y +-0.98
    for sx in (-15.8, 15.8):
        K.box('mega_dark', sx, 0, 52.0, 1.5, 1.64, 85.4)
    K.box('mega_dark', 0, 0, 93.925, 33.2, 1.96, 1.25)
    K.box('mega_dark', 0, 0, 10.075, 33.2, 1.96, 1.25)
    # trim seams on the stiles (proud y +-0.95)
    for z in (30.0, 52.0, 74.0):
        for sx in (-16.325, 16.325):
            K.box('mega_trim', sx, 0, z, 1.75, 1.9, 0.9)
    # ---- central spine mast (x +-1.3, y 0.65..2.85, z -13..97) ----
    K.box('mega_steel', 0, 1.75, 42.0, 2.6, 2.2, 110.0)
    for z in (10.0, 38.0, 66.0, 94.0):
        K.box('mega_trim', 0, 1.95, z, 3.0, 2.2, 0.8)       # y 0.85..3.05
    for z in (12.0, 28.0, 44.0, 60.0, 76.0, 90.0):
        K.box('mega_steel', 0, 0.95, z, 6.0, 1.5, 1.0)      # bracket arms y 0.2..1.7
    for sx in (-1, 1):
        K.beam('mega_steel', (sx * 1.0, 1.75, 72.0), (sx * 12.0, 0.15, 33.0), 0.36, 0.36, ref=(0, 1, 0))
        K.beam('mega_steel', (sx * 1.0, 1.75, 24.0), (sx * 12.0, 0.15, 70.0), 0.36, 0.36, ref=(0, 1, 0))
    # ---- mast foundation: pile z -14..-2, plinth -2.2..1.9, trim, hazard ----
    K.box('mega_dark', 0, 2.4, -8.0, 5.0, 4.6, 12.0)
    K.box('mega_hull', 0, 2.6, -0.15, 6.6, 5.8, 4.1)
    K.box('mega_trim', 0, 2.6, 1.9, 7.0, 6.2, 0.9)
    K.box('neon_amber', 0, -0.4, 0.1, 4.8, 0.44, 0.35)
    # equipment cabinet + glass door at mast base (front y 0.25..1.65)
    K.box('mega_hull', 0, 0.95, 3.0, 1.8, 1.4, 3.0)
    K.box('mega_glass', 0, 0.235, 3.3, 1.2, 0.37, 1.8)      # y 0.05..0.42
    # ---- side neon_magenta tubes (r 0.35 at x +-17.5, z 10.5..93.5) + clips ----
    for sx in (-17.5, 17.5):
        K.cyl('neon_magenta', (sx, 0, 10.5), (sx, 0, 93.5), 0.35, 0.35, segs=12)
        for z in (14.0, 30.0, 46.0, 62.0, 78.0, 90.0):
            K.box('mega_dark', sx * 0.98857, 0, z, 0.9, 0.8, 1.2)   # x 16.85..17.75
    # horizontal accent bars on blade top / bottom (front + back), y +-0.8
    K.box('neon_magenta', 0, -0.8, 95.1, 20.0, 0.6, 0.42)
    K.box('neon_magenta', 0, 0.8, 95.1, 20.0, 0.6, 0.42)
    K.box('neon_cyan', 0, -0.8, 8.9, 20.0, 0.6, 0.42)
    K.box('neon_cyan', 0, 0.8, 8.9, 20.0, 0.6, 0.42)
    # bottom emitter beam + cyan underglow
    K.box('mega_hull', 0, 0, 7.375, 30.0, 1.9, 1.75)        # z 6.5..8.25
    K.box('neon_cyan', 0, 0, 6.41, 22.0, 0.42, 0.42)        # z 6.2..6.62
    # ---- crown: cap, posts, beacons, centre mast + white orb ----
    K.box('mega_steel', 0, 0, 96.4, 20.0, 2.6, 1.6)         # z 95.6..97.2
    K.box('mega_steel', -8.0, 0, 97.6, 0.9, 0.9, 2.4)       # z 96.4..98.8
    K.box('mega_steel', 8.0, 0, 97.6, 0.9, 0.9, 2.4)
    K.box('neon_amber', -8.0, 0, 98.95, 0.5, 0.5, 0.5)      # z 98.7..99.2
    K.box('neon_amber', 8.0, 0, 98.95, 0.5, 0.5, 0.5)
    K.cyl('mega_steel', (0, 0, 96.5), (0, 0, 98.3), 0.32, 0.2, segs=12)
    K.sphere('neon_white', (0, 0, 98.3), 0.44, segs=12, rings=6)
    # cable tray on mast back + twin conduits
    K.box('mega_dark', 0, 2.95, 40.0, 1.0, 0.5, 54.0)       # y 2.7..3.2
    for cx in (-0.9, 0.9):
        K.cyl('mega_trim', (cx, 2.92, 2.2), (cx, 2.92, 94.5), 0.12, 0.12, segs=12)
    # structural back ribs on the dark cabinet back (y 0.32..1.0)
    for x in (-12.0, -7.0, 7.0, 12.0):
        K.box('mega_steel', x, 0.66, 52.0, 0.8, 0.68, 84.0)
    # holo projector prongs along the top / bottom gasket fronts
    for x in (-12.0, -6.0, 0.0, 6.0, 12.0):
        K.box('mega_trim', x, -1.15, 93.925, 1.4, 0.6, 0.7)   # y -1.45..-0.85
        K.box('mega_trim', x, -1.15, 10.075, 1.4, 0.6, 0.7)
    return K, (42.0, 42.0, 0.0)


# ════════════════════════════════════════════════════════════════════ node 3
def build_billboard_c():
    """120 x 36 m curved mega screen (z 14..50), twin columns with neon_cyan tops, piles -17.5."""
    K = Kit('billboard_c')
    # ---- frame ring: x +-60, z 14..50, chords depth y -1.9..1.5, stiles recessed to -1.7..1.3 ----
    K.box('mega_steel', 0, -0.2, 48.9, 120.0, 3.4, 2.2)      # top z 47.8..50
    K.box('mega_steel', 0, -0.2, 15.1, 120.0, 3.4, 2.2)      # bottom z 14..16.2
    K.box('mega_steel', -58.75, -0.2, 32.0, 1.9, 3.0, 35.0)  # x -59.7..-57.8, y -1.7..1.3, z 14.5..49.5
    K.box('mega_steel', 58.75, -0.2, 32.0, 1.9, 3.0, 35.0)
    # corner gussets: x 56.9..59.75, y -2.55..2.05
    for sx in (-1, 1):
        K.box('mega_trim', sx * 58.025, -0.25, 48.85, 2.85, 4.6, 3.2)   # x 56.6..59.45, z 47.25..50.45
        K.box('mega_trim', sx * 58.025, -0.25, 15.15, 2.85, 4.6, 3.2)   # z 13.55..16.75
    # ---- curved screen (opening x +-57.8, z 16.2..47.8) ----
    K.screen_slab(-57.8, 57.8, 16.2, 47.8, y_edge=-1.35, sag=1.5, thick=0.45, nx=16,
                  rect=uv_rect('billboard_c'), nz=2)
    # gaskets: vertical y -2.25..-0.75, horizontal y -2.10..-0.60
    K.box('mega_dark', -57.925, -1.5, 32.0, 0.95, 1.5, 33.4)   # x 57.45..58.4, z 15.3..48.7
    K.box('mega_dark', 57.925, -1.5, 32.0, 0.95, 1.5, 33.4)
    K.box('mega_dark', 0, -1.35, 47.975, 118.2, 1.5, 1.05)     # z 47.45..48.5
    K.box('mega_dark', 0, -1.35, 16.025, 118.2, 1.5, 1.05)     # z 15.5..16.55
    for sx in (-44, 44):
        # columns: lower x +-1.8, y 0.6..3.8, z -16..20 ; upper x +-1.4, y 0.9..3.5, z 19..66
        K.box('mega_steel', sx, 2.2, 2.0, 3.6, 3.2, 36.0)
        K.box('mega_steel', sx, 2.2, 42.5, 2.8, 2.6, 47.0)
        for (cz, cw, cd) in ((2.0, 4.2, 3.8), (12.5, 4.0, 3.6), (51.3, 3.3, 3.1), (60.0, 3.3, 3.1), (65.6, 3.3, 3.1)):
            K.box('mega_trim', sx, 2.2, cz, cw, cd, 0.9)
        # neon_cyan bars wrapping the top section of each column
        K.box('neon_cyan', sx, 0.68, 57.5, 0.5, 0.7, 14.0)            # front y 0.33..1.03
        K.box('neon_cyan', sx, 3.72, 57.5, 0.5, 0.7, 14.0)            # back  y 3.37..4.07
        K.box('neon_cyan', sx - 1.55, 2.2, 57.5, 0.7, 0.5, 14.0)      # x inner
        K.box('neon_cyan', sx + 1.55, 2.2, 57.5, 0.7, 0.5, 14.0)      # x outer
        # spire + white tip
        K.cyl('mega_steel', (sx, 2.2, 65.0), (sx, 2.2, 70.0), 0.3, 0.12, segs=12)
        K.cyl('neon_white', (sx, 2.2, 69.8), (sx, 2.2, 71.2), 0.2, 0.08, segs=12)
        # foundation: pile z -17.5..-4.0, plinth -4.5..1.5, trim, hazard
        K.box('mega_dark', sx, 2.0, -10.75, 5.4, 5.0, 13.5)
        K.box('mega_hull', sx, 2.0, -1.5, 7.4, 7.0, 6.0)
        K.box('mega_trim', sx, 2.0, 1.6, 7.8, 7.4, 0.9)
        K.box('neon_amber', sx, -1.72, 1.6, 4.8, 0.42, 0.35)
        # control booth with glass window on the column front
        K.box('mega_hull', sx, -0.575, 8.0, 6.0, 2.65, 4.6)          # y -1.9..0.75, z 5.7..10.3
        K.box('mega_glass', sx, -2.0, 8.4, 4.6, 0.5, 1.9)            # y -2.25..-1.75, z 7.45..9.35
        K.box('neon_cyan', sx, -2.0, 6.05, 4.6, 0.5, 0.24)           # y -2.25..-1.75, z 5.93..6.17
        # A-frame braces column -> bottom chord
        K.beam('mega_steel', (sx, 0.72, 4.0), (sx * 1.284, 0.72, 15.0), 0.9, 0.9)
        K.beam('mega_steel', (sx, 0.88, 4.0), (sx * 0.705, 0.88, 15.0), 0.9, 0.9)
    # hidden tie beams between the columns behind the screen
    for z in (22.0, 44.0):
        K.box('mega_steel', 0, 2.3, z, 86.0, 0.9, 0.9)
    # ---- top crown truss over the top chord (z 50+) ----
    K.box('mega_steel', 0, -0.2, 50.5, 104.0, 3.0, 1.6)            # y -1.7..1.3, z 49.7..51.3
    posts = [-54, -42, -30, -18, -6, 6, 18, 30, 42, 54]
    for x in posts:
        K.box('mega_steel', x, 0.15, 52.65, 0.9, 1.2, 3.5)         # y -0.45..0.75, z 50.9..54.4
    K.box('mega_steel', 0, 0.05, 54.5, 102.0, 1.8, 1.2)            # y -0.85..0.95, z 53.9..55.1
    for i in range(len(posts) - 1):
        xa, xb = posts[i], posts[i + 1]
        K.beam('mega_steel', (xa, 0.02, 51.6), (xb, 0.02, 54.1), 0.4, 0.4, ref=(0, 1, 0))
        K.beam('mega_steel', (xa, 0.24, 54.1), (xb, 0.24, 51.6), 0.4, 0.4, ref=(0, 1, 0))
    K.box('neon_cyan', 0, -1.075, 54.5, 96.0, 0.85, 0.5)           # y -1.5..-0.65, z 54.25..54.75
    for x in (-40.0, 0.0, 40.0):
        K.box('neon_amber', x, 0.1, 55.3, 0.62, 0.62, 0.62)        # z 54.99..55.61
    # bottom cyan accent under the screen
    K.box('neon_cyan', 0, -2.1, 15.1, 88.0, 0.7, 0.5)              # y -2.45..-1.75, z 14.85..15.35
    # roof antenna masts on the crown rail
    for x in (-28.0, 28.0):
        K.cyl('mega_steel', (x, 0.05, 54.8), (x, 0.05, 58.6), 0.16, 0.1, segs=12)
        K.cyl('neon_white', (x, 0.05, 58.4), (x, 0.05, 59.3), 0.12, 0.06, segs=12)
    # louver vent boxes on the bottom chord front, outside the cyan strip
    for x in (-54.0, -48.0, 48.0, 54.0):
        K.box('mega_trim', x, -2.05, 15.1, 3.0, 0.6, 0.5)           # y -2.35..-1.75, z 14.85..15.35
    return K, (0.0, 76.0, 0.0)

# ════════════════════════════════════════════════════════════════════ node 4
def build_neon_arch():
    """70 x 55 m arch portal: piers +-35..+-25.5, crown z 20..55, depth +-4, feet to -15."""
    K = Kit('neon_arch')
    OX, IX = 35.0, 25.5
    ZC = 20.0
    # ---- arch ring stations: left leg up, arc left->right, right leg down ----
    stations = []
    leg_zs = [-15.0 + 35.0 * k / 8 for k in range(9)]           # -15 .. 20
    for z in leg_zs:
        stations.append((-OX, z, -IX, z))
    NARC = 28
    for k in range(1, NARC + 1):
        phi = math.pi * (1.0 - k / NARC)
        stations.append((OX * math.cos(phi), ZC + OX * math.sin(phi),
                         IX * math.cos(phi), ZC + IX * math.sin(phi)))
    for z in reversed(leg_zs[:-1]):
        stations.append((OX, z, IX, z))
    K.arch_body('mega_hull', stations, -4.0, 4.0)
    # ---- inner-edge neon strips (cyan / magenta alternating) ----
    strips = []
    # left leg: inner face x=-25.5, inward +X
    zb = [-14.3 + 33.6 * k / 6 for k in range(7)]               # -14.3 .. 19.3
    for k in range(6):
        zmid = (zb[k] + zb[k + 1]) * 0.5
        strips.append(('leg', -IX + 0.075, zmid, (1.0, 0.0, 0.0), (zb[k + 1] - zb[k]) * 0.86))
    # arc: 20 segments
    NS = 20
    for s in range(NS):
        p0 = math.pi * (1.0 - s / NS)
        p1 = math.pi * (1.0 - (s + 1) / NS)
        I0 = (IX * math.cos(p0), ZC + IX * math.sin(p0))
        I1 = (IX * math.cos(p1), ZC + IX * math.sin(p1))
        dx, dz = I1[0] - I0[0], I1[1] - I0[1]
        ln = math.hypot(dx, dz)
        tx, tz = dx / ln, dz / ln
        inx, inz = tz, -tx
        mx, mz = (I0[0] + I1[0]) * 0.5 + inx * 0.075, (I0[1] + I1[1]) * 0.5 + inz * 0.075
        strips.append(('arc', mx, mz, (inx, 0.0, inz), ln * 0.86))
    # right leg: inner face x=+25.5, inward -X
    for k in range(6):
        zmid = (zb[5 - k] + zb[6 - k]) * 0.5
        strips.append(('leg', IX - 0.075, zmid, (-1.0, 0.0, 0.0), (zb[6 - k] - zb[5 - k]) * 0.86))
    for idx, (kind, mx, mz, ax, length) in enumerate(strips):
        mat = 'neon_cyan' if idx % 2 == 0 else 'neon_magenta'
        K.obox(mat, (mx, 0.0, mz), ax, (0.0, 1.0, 0.0), 0.55, length, 1.8)
    # ---- keystone ribs on front & back faces along the arc ----
    for k in (1, 2, 3, 4, 5, 6, 7):
        phi = math.pi * k / 8.0
        Ox, Oz = OX * math.cos(phi), ZC + OX * math.sin(phi)
        Ix_, Iz_ = IX * math.cos(phi), ZC + IX * math.sin(phi)
        rx, rz = Ox - Ix_, Oz - Iz_
        rl = math.hypot(rx, rz)
        rx, rz = rx / rl, rz / rl
        mx, mz = (Ox + Ix_) * 0.5, (Oz + Iz_) * 0.5
        for sy in (-3.875, 3.875):
            K.obox('mega_trim', (mx, sy, mz), (rx, 0.0, rz), (0.0, 1.0, 0.0), rl - 0.25, 1.2, 1.35)
    # ---- leg trim bands ----
    for sx in (-1, 1):
        for z, mat in ((-8.0, 'mega_dark'), (-2.5, 'mega_trim'), (3.5, 'mega_dark'),
                       (9.5, 'mega_trim'), (15.5, 'mega_dark')):
            K.box(mat, sx * 30.25, 0.0, z, 10.5, 8.7, 0.9)
    # ---- glass display insets on the leg fronts ----
    for sx in (-1, 1):
        for z in (6.5, 12.5):
            K.box('mega_glass', sx * 30.25, -4.12, z, 3.2, 0.5, 3.4)
    # ---- holo banner hanging in the crown opening (aspect 6.19) ----
    K.ad_box(0, 0, 39.5, 26.0, 0.9, 4.2, uv_rect('neon_arch'))
    for sx in (-9.0, 9.0):
        K.box('mega_steel', sx, 0.0, 42.9, 0.8, 1.2, 3.4)       # z 41.2..44.6
    # ---- medallions on crown front & back ----
    for sy in (-1, 1):
        yy = sy * 4.2
        K.cyl('mega_dark', (0, sy * 3.5, 50.2), (0, sy * 4.75, 50.2), 3.0, 3.0, segs=32)
        K.annulus_y('neon_amber', (0, yy * 1.012, 50.2), 2.45, 3.55, 1.4, segs=36)
    # ---- warning beacons on the outer extrados ----
    for ax in (-20.0, -10.0, 10.0, 20.0):
        oz = ZC + math.sqrt(OX * OX - ax * ax)
        K.box('neon_amber', ax, 0.0, oz + 0.2, 1.0, 1.6, 1.4)
    # vertical trim pilasters on the leg fronts (y -4.5..-3.82)
    for px in (-33.55, -26.95, 26.95, 33.55):
        K.box('mega_trim', px, -4.16, 10.85, 0.7, 0.68, 16.5)          # z 2.6..19.1
    # crown crest + amber cap
    K.box('mega_trim', 0, 0.0, 55.55, 3.0, 5.0, 1.3)                   # z 54.9..56.2
    K.box('neon_amber', 0, 0.0, 56.25, 2.2, 4.2, 0.5)                  # z 56.0..56.5
    # ---- foot plinths + trims + hazard strips ----
    for sx in (-1, 1):
        K.box('mega_hull', sx * 30.25, 0.0, 0.2, 11.2, 9.2, 3.4)       # z -1.5..1.9
        K.box('mega_trim', sx * 30.25, 0.0, 2.0, 11.6, 9.6, 0.8)       # z 1.6..2.4
        K.box('neon_amber', sx * 30.25, -4.72, 0.2, 7.2, 0.35, 0.45)
    return K, (-23.9, 0.0, 0.0)


# ════════════════════════════════════════════════════════════════════ node 5
def build_light_pylon():
    """52 m light mast with 4 rings D 26/20/14/9 (cyan/amber alternating), pile -12."""
    K = Kit('light_pylon')
    # ---- base: pile, plinth drum (32 seg), trim ring, amber band ----
    K.box('mega_dark', 0, 0, -5.25, 6.0, 6.0, 11.5)                 # z -11..0.5
    K.cyl('mega_hull', (0, 0, -0.6), (0, 0, 2.2), 4.2, 4.2, segs=32)
    K.cyl('mega_trim', (0, 0, 1.8), (0, 0, 2.7), 4.55, 4.55, segs=32)
    K.cyl('neon_amber', (0, 0, 0.55), (0, 0, 0.95), 4.32, 4.32, segs=32)
    # glass door panel on the plinth front + trim frame
    K.box('mega_glass', 0, -4.2, 0.95, 2.4, 0.8, 2.1)
    # buttress fins (4)
    for k in range(4):
        ang = math.pi * 0.25 + k * math.pi * 0.5
        cx, cy = math.cos(ang) * 3.9, math.sin(ang) * 3.9
        ax = Vector((math.cos(ang), math.sin(ang), 0))
        K.obox('mega_trim', (cx, cy, 1.1), ax, (0, 0, 1), 2.8, 0.75, 2.6)
    # ---- tapered mast, 20 seg, z 2.0..49.4 ----
    stations = [(2.0, 2.60), (8.0, 2.46), (14.0, 2.22), (20.0, 1.94), (26.0, 1.62),
                (32.0, 1.32), (38.0, 1.04), (44.0, 0.82), (49.4, 0.64)]
    K.loft('mega_steel', stations, segs=16)

    def rmat(z):
        for k in range(len(stations) - 1):
            z0, r0 = stations[k]
            z1, r1 = stations[k + 1]
            if z <= z1:
                t = (z - z0) / (z1 - z0)
                return r0 + (r1 - r0) * max(0.0, min(1.0, t))
        return stations[-1][1]

    # trim collars (16 seg) + white glowing bands
    for z in (6.0, 14.0, 24.5, 34.0, 42.0, 47.5):
        r = rmat(z) + 0.20
        K.cyl('mega_trim', (0, 0, z - 0.45), (0, 0, z + 0.45), r, r, segs=12)
    for z in (19.5, 29.0, 39.0):
        r = rmat(z) + 0.16
        K.cyl('neon_white', (0, 0, z - 0.18), (0, 0, z + 0.18), r, r, segs=12)
    # ---- 4 rings: (z, R, colour) ----
    rings = [(14.0, 12.58, 'neon_cyan'), (24.5, 9.58, 'neon_amber'),
             (34.0, 6.58, 'neon_cyan'), (42.0, 4.08, 'neon_amber')]
    RING_R = 0.42
    for (z, R, col) in rings:
        K.torus(col, (0, 0, z), R, RING_R, maj=36, mino=6, axis='Z')
        rm = rmat(z)
        # 4 radial spokes at 0/90/180/270
        for k in range(4):
            ang = k * math.pi * 0.5
            ca, sa = math.cos(ang), math.sin(ang)
            r_in = rm - 0.25
            r_out = R - 0.05
            rc = (r_in + r_out) * 0.5
            ax = Vector((ca, sa, 0.0))
            K.obox('mega_trim', (rc * ca, rc * sa, z), ax, (0, 0, 1), r_out - r_in, 0.5, 0.45)
        # 4 suspension hangers from ring up to the mast
        dz = {14.0: 6.0, 24.5: 5.0, 34.0: 4.0, 42.0: 3.6}[z]
        rm2 = rmat(z + dz) + 0.05
        for k in range(4):
            ang = math.pi * 0.25 + k * math.pi * 0.5
            ca, sa = math.cos(ang), math.sin(ang)
            p1 = (ca * (R - 0.15), sa * (R - 0.15), z + 0.3)
            p2 = (ca * rm2, sa * rm2, z + dz)
            K.beam('mega_trim', p1, p2, 0.22, 0.22)
    # ---- apex: tip + white orb (top = 52.0) ----
    K.cyl('neon_white', (0, 0, 49.2), (0, 0, 50.7), 0.24, 0.16, segs=8)
    K.sphere('neon_white', (0, 0, 51.2), 0.8, segs=12, rings=6)
    return K, (46.8, 0.0, 0.0)


# ════════════════════════════════════════════════════════════════════ build
def make_materials():
    img = None
    if os.path.exists(ATLAS):
        img = bpy.data.images.load(ATLAS, check_existing=True)
        img.name = 'mega_ads_atlas'
    else:
        print('ATLAS_MISSING', ATLAS)

    def mk(name, base, metal, rough, emis=None, estr=0.0, tex=None):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = True
        nt = m.node_tree
        b = nt.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value = (base[0], base[1], base[2], 1.0)
        b.inputs['Metallic'].default_value = metal
        b.inputs['Roughness'].default_value = rough
        b.inputs['Emission Strength'].default_value = 0.0
        if emis is not None:
            b.inputs['Emission Color'].default_value = (emis[0], emis[1], emis[2], 1.0)
            b.inputs['Emission Strength'].default_value = estr
        if tex is not None:
            n = nt.nodes.new('ShaderNodeTexImage')
            n.image = tex
            n.location = (-460, -160)
            nt.links.new(n.outputs['Color'], b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = estr
        return m

    mats = {}
    mats['mega_dark'] = mk('mega_dark', (0.015, 0.016, 0.022), 0.35, 0.55)
    mats['mega_steel'] = mk('mega_steel', (0.075, 0.085, 0.11), 0.85, 0.32)
    mats['mega_hull'] = mk('mega_hull', (0.16, 0.17, 0.20), 0.25, 0.68)
    mats['mega_trim'] = mk('mega_trim', (0.30, 0.32, 0.36), 0.70, 0.40)
    mats['mega_glass'] = mk('mega_glass', (0.01, 0.02, 0.045), 0.10, 0.12)
    mats['neon_cyan'] = mk('neon_cyan', (0.010, 0.012, 0.016), 0.0, 0.4, emis=(0.05, 0.92, 1.0), estr=5.0)
    mats['neon_magenta'] = mk('neon_magenta', (0.010, 0.012, 0.016), 0.0, 0.4, emis=(1.0, 0.08, 0.62), estr=5.0)
    mats['neon_amber'] = mk('neon_amber', (0.010, 0.012, 0.016), 0.0, 0.4, emis=(1.0, 0.42, 0.05), estr=4.5)
    mats['neon_white'] = mk('neon_white', (0.010, 0.012, 0.016), 0.0, 0.4, emis=(0.85, 0.95, 1.0), estr=4.0)
    mats['mega_ads'] = mk('mega_ads', (0.010, 0.011, 0.016), 0.05, 0.35, estr=3.5, tex=img)
    return mats


def finish(K, mats, loc):
    bm = K.bm
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(K.name)
    bm.to_mesh(me)
    bm.free()
    for n in PALETTE:
        me.materials.append(mats[n])
    ob = bpy.data.objects.new(K.name, me)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    print('NODE %-12s tris=%5d verts_bl=%5d loc=%s' % (K.name, tris, len(me.vertices), loc))
    return ob


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = make_materials()
    builders = [build_billboard_a, build_billboard_b, build_billboard_c, build_neon_arch, build_light_pylon]
    objs = []
    for bfn in builders:
        K, loc = bfn()
        objs.append(finish(K, mats, loc))
    # export selection
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.context.view_layer.update()
    tstart = time.time() - 2.0
    rc = bpy.ops.export_scene.gltf(
        filepath=GLB, export_format='GLB', use_selection=True, export_yup=True,
        export_apply=True, export_texcoords=True, export_normals=True,
        export_materials='EXPORT', export_image_format='AUTO',
        export_animations=False, export_cameras=False, export_lights=False,
        export_extras=False)
    size = os.path.getsize(GLB) if os.path.exists(GLB) else -1
    fresh = os.path.exists(GLB) and os.path.getmtime(GLB) >= tstart
    print('EXPORT rc=%s file=%s bytes=%d fresh=%s elapsed=%.1fs' % (rc, GLB, size, fresh, time.time() - t0))
    if rc != {'FINISHED'} or size <= 0 or not fresh:
        print('MEGA_HOLO_ADS_EXPORT_FAILED')
        sys.exit(1)
    print('MEGA_HOLO_ADS_OK', GLB, size)


if __name__ == '__main__':
    main()
