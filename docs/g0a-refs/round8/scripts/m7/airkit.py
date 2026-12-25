#!/usr/bin/env python3
"""airkit — small hard-surface modelling kit for m7's mega_airships.glb.

Everything is built as closed, outward-facing, UV-mapped solids inside one bmesh per
kit node, then exported as a single glTF mesh with up to 10 shared palette materials.
Designed to run inside Blender 5.x (bpy + bmesh only, deterministic).
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix

TAU = math.tau

# shared palette material slots (order = material_index in every mesh)
M_HULL, M_STEEL, M_TRIM, M_GLASS, M_WINDOWS, M_ADS, M_CYAN, M_MAGENTA, M_AMBER, M_RED, M_WHITE = range(11)

MAT_SPECS = [
    ("mega_hull",    dict(color=(0.16, 0.17, 0.20), rough=0.68, metal=0.25)),
    ("mega_steel",   dict(color=(0.075, 0.085, 0.11), rough=0.32, metal=0.85)),
    ("mega_trim",    dict(color=(0.30, 0.32, 0.36), rough=0.40, metal=0.70)),
    ("mega_glass",   dict(color=(0.01, 0.02, 0.045), rough=0.12, metal=0.10)),
    ("mega_windows", dict(color=(0.012, 0.014, 0.022), rough=0.35, metal=0.05,
                          emis_tex="tex_windows_512.png", estr=2.6)),
    ("mega_ads",     dict(color=(0.010, 0.010, 0.016), rough=0.30, metal=0.00,
                          emis_tex="tex_ads_1024.png", estr=3.5)),
    ("neon_cyan",    dict(color=(0.012, 0.020, 0.026), rough=0.40, metal=0.00,
                          emis=(0.05, 0.92, 1.0), estr=5.0)),
    ("neon_magenta", dict(color=(0.026, 0.010, 0.020), rough=0.40, metal=0.00,
                          emis=(1.0, 0.08, 0.62), estr=5.0)),
    ("neon_amber",   dict(color=(0.026, 0.014, 0.010), rough=0.40, metal=0.00,
                          emis=(1.0, 0.42, 0.05), estr=4.5)),
    ("neon_red",     dict(color=(0.026, 0.010, 0.010), rough=0.40, metal=0.00,
                          emis=(1.0, 0.05, 0.03), estr=6.0)),
    ("neon_white",   dict(color=(0.022, 0.024, 0.030), rough=0.40, metal=0.00,
                          emis=(0.85, 0.95, 1.0), estr=4.0)),
]

# mega_ads atlas: 2 cols x 4 rows of 512x256 cards, row 0 = top of the image
ADS_CARDS = {
    "RED_STARBASE": (0, 0), "HELIOS": (1, 0),
    "ARCO": (0, 1), "NIGHT_MARKET": (1, 1),
    "2077": (0, 2), "NIGHT_CITY_CN": (1, 2),
    "AFTERGLOW": (0, 3), "TENGU": (1, 3),
}


def ads_cell(name, pad=0.004):
    """Blender-space UV rect (u0, v0, u1, v1) for one 512x256 atlas card."""
    col, row = ADS_CARDS[name]
    u0 = col * 0.5 + pad
    u1 = (col + 1) * 0.5 - pad
    v0 = 1.0 - (row + 1) * 0.25 + pad * 0.5
    v1 = 1.0 - row * 0.25 - pad * 0.5
    return (u0, v0, u1, v1)


def make_materials(texdir):
    """Create (or fetch) the 10 palette materials, named exactly as the shared spec."""
    mats = []
    for name, spec in MAT_SPECS:
        m = bpy.data.materials.get(name)
        if m is None:
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            nt = m.node_tree
            b = nt.nodes.get("Principled BSDF")
            c = spec["color"]
            b.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1.0)
            b.inputs["Roughness"].default_value = spec["rough"]
            b.inputs["Metallic"].default_value = spec["metal"]
            if "emis" in spec:
                e = spec["emis"]
                b.inputs["Emission Color"].default_value = (e[0], e[1], e[2], 1.0)
                b.inputs["Emission Strength"].default_value = spec["estr"]
            if "emis_tex" in spec:
                node = nt.nodes.new("ShaderNodeTexImage")
                img = bpy.data.images.load(str(texdir / spec["emis_tex"]), check_existing=True)
                img.colorspace_settings.name = "sRGB"
                node.image = img
                node.interpolation = "Linear"
                node.location = (b.location.x - 420, b.location.y + 140)
                nt.links.new(node.outputs["Color"], b.inputs["Emission Color"])
                b.inputs["Emission Strength"].default_value = spec["estr"]
            m.use_backface_culling = True   # glTF doubleSided = false (all shells are closed)
        mats.append(m)
    return mats


# ---------------------------------------------------------------- maths helpers
def super_coords(th, rx, rz, expo):
    c, s = math.cos(th), math.sin(th)
    x = rx * math.copysign(abs(c) ** (2.0 / expo), c) if c != 0.0 else 0.0
    z = rz * math.copysign(abs(s) ** (2.0 / expo), s) if s != 0.0 else 0.0
    return x, z


def ring_y(y, rx, rz, seg, expo, zc=0.0, phase=0.0, xc=0.0):
    pts = []
    for i in range(seg):
        x, z = super_coords(phase + TAU * i / seg, rx, rz, expo)
        pts.append(Vector((xc + x, y, zc + z)))
    return pts


def box_uv(p, n, scale=4.0):
    ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
    if ax >= ay and ax >= az:
        return (p.y / scale + 0.5, p.z / scale + 0.5)
    if ay >= az:
        return (p.x / scale + 0.5, p.z / scale + 0.5)
    return (p.x / scale + 0.5, p.y / scale + 0.5)


class Profile:
    """Superelliptic hull of revolution around the Y axis, radius linearly interpolated
    between the same (y, r) stations the lofted skin is built from."""

    def __init__(self, pts, expo=2.0, rxs=1.0, rzs=1.0):
        self.pts = list(pts)
        self.expo = expo
        self.rxs = rxs
        self.rzs = rzs
        self.y0 = self.pts[0][0]
        self.y1 = self.pts[-1][0]

    def r(self, y):
        pts = self.pts
        if y <= pts[0][0]:
            return pts[0][1]
        if y >= pts[-1][0]:
            return pts[-1][1]
        for i in range(len(pts) - 1):
            y0, r0 = pts[i]
            y1, r1 = pts[i + 1]
            if y0 <= y <= y1:
                t = (y - y0) / (y1 - y0) if y1 > y0 else 0.0
                return r0 + (r1 - r0) * t
        return pts[-1][1]

    def sx(self, y, z):
        """half-width of the hull surface at station y, height z."""
        r = self.r(y)
        rz = r * self.rzs
        rx = r * self.rxs
        if rz <= 1e-9:
            return 0.0
        q = min(1.0, abs(z) / rz)
        return rx * max(0.0, 1.0 - q ** self.expo) ** (1.0 / self.expo)

    def pt(self, y, th_deg):
        r = self.r(y)
        x, z = super_coords(math.radians(th_deg), r * self.rxs, r * self.rzs, self.expo)
        return Vector((x, y, z))

    def normal(self, y, th_deg):
        p = self.pt(y, th_deg)
        p1 = self.pt(y, th_deg + 1.5)
        dy = 0.4
        if y + dy <= self.y1:
            p2 = self.pt(y + dy, th_deg)
            t2 = p2 - p
        else:
            p2 = self.pt(y - dy, th_deg)
            t2 = p - p2
        t1 = p1 - p
        n = t1.cross(t2)
        if n.length < 1e-9:
            n = Vector((p.x, 0.0, p.z))
        n.normalize()
        rad = Vector((p.x, 0.0, p.z))
        if rad.length > 1e-6 and n.dot(rad) < 0.0:
            n = -n
        return n


# ---------------------------------------------------------------- mesh builder
class MB:
    """One kit node = one bmesh with a UV layer, multiple material slots."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.ntris = 0

    def _face(self, verts, mat, smooth, uvs=None, out=None):
        f = self.bm.faces.new(verts)
        f.material_index = mat
        f.smooth = smooth
        if uvs is None:
            f.normal_update()
            n = f.normal
            uvs = [box_uv(l.vert.co, n) for l in f.loops]
        for l, uv in zip(f.loops, uvs):
            l[self.uv].uv = uv
        if out is not None:
            out.append(f)
        self.ntris += len(verts) - 2
        return f

    # ---- generic ring loft -------------------------------------------------
    def add_grid(self, rings, mat=M_STEEL, smooth=True, closed=False, cap0=True, cap1=True,
                 cap_mat0=None, cap_mat1=None, uv_fn=None, u_scale=1.0, v_scale=0.25,
                 mat_fn=None):
        bm = self.bm
        M = len(rings)
        N = len(rings[0])
        V = [[bm.verts.new(Vector(p)) for p in ring] for ring in rings]
        faces = []
        cum = [0.0]
        for m in range(1, M):
            c0 = Vector((0, 0, 0))
            c1 = Vector((0, 0, 0))
            for p in rings[m - 1]:
                c0 = c0 + Vector(p)
            for p in rings[m]:
                c1 = c1 + Vector(p)
            cum.append(cum[-1] + ((c1 - c0) / N).length)
        step = cum[-1] / max(1, M - 1)
        nb = M if closed else M - 1
        for m in range(nb):
            m2 = (m + 1) % M
            va = m * step * v_scale
            vb = (m + 1) * step * v_scale
            for n in range(N):
                n2 = (n + 1) % N
                fv = (V[m][n], V[m][n2], V[m2][n2], V[m2][n])
                if uv_fn is not None:
                    uvs = [uv_fn(m, n), uv_fn(m, n + 1), uv_fn(m2, n + 1), uv_fn(m2, n)]
                else:
                    u0 = n / N * u_scale
                    u1 = (n + 1) / N * u_scale
                    uvs = [(u0, va), (u1, va), (u1, vb), (u0, vb)]
                mm = mat_fn(m, n) if mat_fn is not None else mat
                faces.append(self._face(fv, mm, smooth, uvs))
        if not closed:
            if cap0:
                self._face(list(reversed(V[0])),
                            mat if cap_mat0 is None else cap_mat0, False, None, faces)
            if cap1:
                self._face(V[-1],
                           mat if cap_mat1 is None else cap_mat1, False, None, faces)
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces

    # ---- primitives ---------------------------------------------------------
    def box(self, center, size, mat=M_STEEL, rot=None, smooth=False):
        c = Vector(center)
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        pts = []
        for dz in (-1, 1):
            for dy in (-1, 1):
                for dx in (-1, 1):
                    p = Vector((dx * hx, dy * hy, dz * hz))
                    if rot is not None:
                        p = rot @ p
                    pts.append(c + p)
        V = [self.bm.verts.new(p) for p in pts]
        quads = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        faces = [self._face([V[i] for i in q], mat, smooth) for q in quads]
        bmesh.ops.recalc_face_normals(self.bm, faces=faces)
        return faces

    def box_between(self, p0, p1, w, h, mat=M_STEEL, up=(0, 0, 1), smooth=False):
        """Rectangular beam whose long axis runs p0 -> p1 (w across, h along `up`-ish)."""
        p0 = Vector(p0)
        p1 = Vector(p1)
        a = (p1 - p0)
        L = a.length
        a = a / L
        upv = Vector(up)
        side = a.cross(upv)
        if side.length < 1e-6:
            side = Vector((1, 0, 0))
        side.normalize()
        upv = side.cross(a).normalized()
        c = (p0 + p1) * 0.5
        rot = Matrix((side, a, upv)).transposed()
        return self.box(c, (w, L, h), mat, rot=rot, smooth=smooth)

    def tube(self, p0, p1, prof, mat=M_STEEL, seg=10, smooth=True, cap0=True, cap1=True,
             cap_mat0=None, cap_mat1=None):
        """Lofted circular tube along p0->p1; prof = [(t in 0..1, radius), ...]."""
        p0 = Vector(p0)
        p1 = Vector(p1)
        a = p1 - p0
        L = a.length
        a = a / L
        ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = a.cross(ref).normalized()
        v = a.cross(u).normalized()
        rings = []
        for t, r in prof:
            c = p0 + a * (L * t)
            rings.append([c + (u * math.cos(TAU * i / seg) + v * math.sin(TAU * i / seg)) * r
                          for i in range(seg)])
        return self.add_grid(rings, mat, smooth=smooth, cap0=cap0, cap1=cap1,
                             cap_mat0=cap_mat0, cap_mat1=cap_mat1)

    def ball(self, c, r, mat=M_GLASS, seg=8, rings=4, scale=(1.0, 1.0, 1.0), smooth=True):
        c = Vector(c)
        sx, sy, sz = scale
        bm = self.bm
        top = bm.verts.new(c + Vector((0, 0, r * sz)))
        bot = bm.verts.new(c - Vector((0, 0, r * sz)))
        grid = []
        for k in range(1, rings):
            th = math.pi * k / rings
            rad = r * math.sin(th)
            zz = r * math.cos(th) * sz
            grid.append([bm.verts.new(c + Vector((rad * math.cos(TAU * i / seg) * sx,
                                                  rad * math.sin(TAU * i / seg) * sy, zz)))
                         for i in range(seg)])
        faces = []
        for i in range(seg):
            self._face([top, grid[0][i], grid[0][(i + 1) % seg]], mat, smooth, None, faces)
        for k in range(len(grid) - 1):
            for i in range(seg):
                i2 = (i + 1) % seg
                self._face([grid[k][i], grid[k + 1][i], grid[k + 1][i2], grid[k][i2]],
                           mat, smooth, None, faces)
        for i in range(seg):
            self._face([bot, grid[-1][(i + 1) % seg], grid[-1][i]], mat, smooth, None, faces)
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces

    def ring_band(self, center, axis, R, halfw, out, inn, mat=M_TRIM, seg=16, smooth=True):
        """Circular belt wrapped around `axis`: 4-ring closed torus (R+out proud, R-inn buried)."""
        c = Vector(center)
        a = Vector(axis).normalized()
        ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
        u = a.cross(ref).normalized()
        v = a.cross(u).normalized()

        def ring(off, rad):
            return [c + a * off + (u * math.cos(TAU * i / seg) + v * math.sin(TAU * i / seg)) * rad
                    for i in range(seg)]
        rings = [ring(-halfw, R - inn), ring(-halfw, R + out), ring(halfw, R + out), ring(halfw, R - inn)]
        return self.add_grid(rings, mat, smooth=smooth, closed=True)

    # ---- hull-conforming parts ---------------------------------------------
    def hull_belt(self, prof, yc, halfw, out, inn, mat=M_STEEL, seg=24, smooth=True):
        def ring(y, dr):
            r = prof.r(y) + dr
            return ring_y(y, r * prof.rxs, r * prof.rzs, seg, prof.expo)
        rings = [ring(yc - halfw, -inn), ring(yc - halfw, out), ring(yc + halfw, out), ring(yc + halfw, -inn)]
        return self.add_grid(rings, mat, smooth=smooth, closed=True)

    def hull_side_strip(self, prof, side, th_deg, ys, z_half, embed, proud, mat,
                        uv_fn=None, smooth=False, mat_fn=None):
        """Solid strip hugging the flank: follows the hull's half-width at z0/z1 per station."""
        rings = []
        for y in ys:
            p = prof.pt(y, th_deg if side > 0 else 180.0 - th_deg)
            zc = p.z
            z0, z1 = zc - z_half, zc + z_half
            x0 = prof.sx(y, z0)
            x1 = prof.sx(y, z1)
            rings.append([Vector((side * (x0 - embed), y, z0)),
                          Vector((side * (x1 - embed), y, z1)),
                          Vector((side * (x1 + proud), y, z1)),
                          Vector((side * (x0 + proud), y, z0))])
        return self.add_grid(rings, mat, smooth=smooth, uv_fn=uv_fn, mat_fn=mat_fn)

    def hull_top_sweep(self, prof, ys, w_bot, w_top, lift_bot, lift_top, mat, seg=24, smooth=True):
        """Dorsal ridge / keel: trapezoid section riding on the hull's top (theta=90) at each y."""
        rings = []
        for y in ys:
            zt = prof.r(y) * prof.rzs
            rings.append([Vector((-w_bot, y, zt - lift_bot)),
                          Vector((w_bot, y, zt - lift_bot)),
                          Vector((w_top, y, zt + lift_top)),
                          Vector((-w_top, y, zt + lift_top))])
        return self.add_grid(rings, mat, smooth=smooth)

    def hull_fin(self, d, sections, mat=M_STEEL, smooth=True):
        """Swept fin in the plane spanned by the Y axis and radial direction d (XZ).
        sections = [(y, s_in, s_tip, th), ...]; s_in is buried inside the hull."""
        dv = Vector((d[0], 0.0, d[2])).normalized()
        n = dv.cross(Vector((0, 1, 0))).normalized()
        rings = []
        for (y, s_in, s_tip, th) in sections:
            s_mid = s_in + 0.56 * (s_tip - s_in)
            base = Vector((0.0, y, 0.0))
            rings.append([base + dv * s_in,
                          base + dv * s_mid + n * (th * 0.5),
                          base + dv * s_tip,
                          base + dv * s_mid - n * (th * 0.5)])
        return self.add_grid(rings, mat, smooth=smooth)

    def fin_strip(self, d, s_list, y_front, y_back, half_th, mat=M_CYAN):
        dv = Vector((d[0], 0.0, d[2])).normalized()
        n = dv.cross(Vector((0, 1, 0))).normalized()
        rings = []
        for s in s_list:
            base = dv * s
            rings.append([base + Vector((0, y_front, 0)) - n * half_th,
                          base + Vector((0, y_back, 0)) - n * half_th,
                          base + Vector((0, y_back, 0)) + n * half_th,
                          base + Vector((0, y_front, 0)) + n * half_th])
        return self.add_grid(rings, mat, smooth=False)

    def ads_panel(self, prof, side, y0, y1, z0, z1, cell, ny=9, nz=5, out=0.8, inn=0.35):
        DARK_UV = (0.020, 0.980)   # dark corner of atlas card 0 (near-black, emission ~0)
        """Curved flank screen following the hull surface; outer face carries the ad card UVs."""
        u0, v0, u1, v1 = cell
        ys = [y0 + (y1 - y0) * i / (ny - 1) for i in range(ny)]
        zs = [z0 + (z1 - z0) * j / (nz - 1) for j in range(nz)]
        bm = self.bm
        Vo = [[None] * nz for _ in range(ny)]
        Vi = [[None] * nz for _ in range(ny)]
        for i, y in enumerate(ys):
            for j, z in enumerate(zs):
                xh = prof.sx(y, z)
                Vo[i][j] = bm.verts.new(Vector((side * (xh + out), y, z)))
                Vi[i][j] = bm.verts.new(Vector((side * max(0.05, xh - inn), y, z)))
        faces = []

        def uv(y, z):
            tu = (y - y0) / (y1 - y0)
            tv = (z - z0) / (z1 - z0)
            if side < 0:
                tu = 1.0 - tu
            return (u0 + (u1 - u0) * tu, v0 + (v1 - v0) * tv)

        for i in range(ny - 1):
            for j in range(nz - 1):
                if side > 0:
                    quad = [Vo[i][j], Vo[i + 1][j], Vo[i + 1][j + 1], Vo[i][j + 1]]
                    uvs = [uv(ys[i], zs[j]), uv(ys[i + 1], zs[j]), uv(ys[i + 1], zs[j + 1]), uv(ys[i], zs[j + 1])]
                else:
                    quad = [Vo[i][j], Vo[i][j + 1], Vo[i + 1][j + 1], Vo[i + 1][j]]
                    uvs = [uv(ys[i], zs[j]), uv(ys[i], zs[j + 1]), uv(ys[i + 1], zs[j + 1]), uv(ys[i + 1], zs[j])]
                faces.append(self._face(quad, M_ADS, False, uvs))
                if side > 0:
                    iq = [Vi[i][j], Vi[i][j + 1], Vi[i + 1][j + 1], Vi[i + 1][j]]
                else:
                    iq = [Vi[i][j], Vi[i + 1][j], Vi[i + 1][j + 1], Vi[i][j + 1]]
                # inner face + rims stay in the mega_ads primitive (pinned to a dark texel) so the
                # screen panel is one closed single-material solid (no multi-material open sheet)
                self._face(iq, M_ADS, False, [DARK_UV] * len(iq), faces)

        def rim(b1, b2):
            for k in range(len(b1) - 1):
                self._face([b1[k], b1[k + 1], b2[k + 1], b2[k]], M_ADS, False, [DARK_UV] * 4, faces)
        rim([Vo[i][0] for i in range(ny)], [Vi[i][0] for i in range(ny)])
        rim([Vo[i][nz - 1] for i in range(ny)], [Vi[i][nz - 1] for i in range(ny)])
        rim([Vo[0][j] for j in range(nz)], [Vi[0][j] for j in range(nz)])
        rim([Vo[ny - 1][j] for j in range(nz)], [Vi[ny - 1][j] for j in range(nz)])
        bmesh.ops.recalc_face_normals(bm, faces=faces)
        return faces

    def window_strip(self, prof, side, th_deg, ys, z_half, embed, proud, period, crep=0.0):
        """Flank strip skinned with the tiling mega_windows texture (outer face only)."""
        n_s = len(ys)
        # cumulative y for u
        cum = [0.0]
        for i in range(1, n_s):
            cum.append(cum[-1] + abs(ys[i] - ys[i - 1]))

        def uv_fn(m, n):
            nn = n % 4
            if nn in (2, 3):
                return (cum[m] / period, crep if nn == 2 else 0.0)
            return (0.03 + 0.01 * (m % 5), 0.996)   # dark facade tile edge for rims
        return self.hull_side_strip(prof, side, th_deg, ys, z_half, embed, proud, M_WINDOWS,
                                    uv_fn=uv_fn, smooth=False)

    # ---- finish -------------------------------------------------------------
    def to_object(self, mats, location=(0, 0, 0)):
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in mats:
            me.materials.append(m)
        me.update()
        o = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(o)
        o.location = location
        return o
