#!/usr/bin/env python3
"""Build mega_maglev.glb  —  WP m5  (RED STARBASE round 7, elevated maglev ring kit).

Three independent nodes, each authored around its own origin (base centre,
Blender +Z up == glTF +Y), laid apart in the GLB for the kit:
  maglev_span     120 m straight guideway segment along X  (x -60..60, width 16.6, top 6.5)
  maglev_pylon    24 m Y-pylon, 8x8 pile cap from -10, Y arms carry 16 m wide span soffit at z=24
  maglev_station  90 m station along X, two-tier neon canopy, lit concourse (mega_windows),
                  closed-solid neon glyph name boards + totems (no mega_ads: Iron Rule 7 keeps
                  mega_ads in m6/m7), elevator tower to ground at local z=-24 (footing to -30)

Node local origins: span soffit plane z=0; pylon ground z=0 (footing to -10);
station soffit plane z=0 == ring elevation 24 m in the standard layout (so ground is z=-24,
footings reach z=-30 -> 6 m buried when the station sits at ring height).

All shells are closed thick solids (no open sheets), outward normals (verified by signed
volume), UVs box-projected (mega_windows 1 tile = 8 m, others 4 m).  Materials: 9 shared
palette names, no mega_ads (restricted to m6/m7 by Iron Rule 7).  Deterministic: fixed
seeds, no unordered iteration.

Run:
  PYTHONHASHSEED=0 python3 scripts/make_textures.py
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
      --background --python scripts/build_mega_maglev.py
"""
import json
import math
import os
import struct
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
TEX = HERE / "tex"
OUT.mkdir(parents=True, exist_ok=True)
GLB = OUT / "mega_maglev.glb"

# ------------------------------------------------------------------ palette
# (name, base rgb, metallic, roughness, emission rgb|None, strength)
MAT_DEFS = [
    ("mega_dark", (0.015, 0.016, 0.022), 0.35, 0.55, None, 0.0),
    ("mega_steel", (0.075, 0.085, 0.11), 0.85, 0.32, None, 0.0),
    ("mega_hull", (0.16, 0.17, 0.20), 0.25, 0.68, None, 0.0),
    ("mega_trim", (0.30, 0.32, 0.36), 0.70, 0.40, None, 0.0),
    ("mega_windows", None, 0.20, 0.35, "tex", 2.6),
    ("neon_cyan", (0.012, 0.03, 0.035), 0.20, 0.30, (0.05, 0.92, 1.0), 5.0),
    ("neon_magenta", (0.03, 0.012, 0.026), 0.20, 0.30, (1.0, 0.08, 0.62), 5.0),
    ("neon_amber", (0.03, 0.018, 0.012), 0.20, 0.30, (1.0, 0.42, 0.05), 4.5),
    ("neon_red", (0.03, 0.012, 0.012), 0.20, 0.30, (1.0, 0.05, 0.03), 6.0),
]
DARK, STEEL, HULL, TRIM, WIN, CYAN, MAG, AMB, RED = range(9)


def build_materials():
    mats = []
    for name, base, metal, rough, em, strength in MAT_DEFS:
        m = bpy.data.materials.new(name)
        if not m.node_tree:
            m.use_nodes = True
        m.use_backface_culling = True
        nt = m.node_tree
        b = nt.nodes.get("Principled BSDF").inputs
        b["Metallic"].default_value = metal
        b["Roughness"].default_value = rough
        if name == "mega_windows":
            b["Base Color"].default_value = (0.012, 0.013, 0.02, 1.0)
            im = bpy.data.images.load(str(TEX / "mega_windows_512.png"), check_existing=True)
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


# ------------------------------------------------------------------ node builder
class Node:
    def __init__(self, name, layout):
        self.name = name
        self.layout = Vector(layout)
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")

    # ---- primitives -------------------------------------------------
    def _finish(self, faces, mat, smooth=False):
        for f in faces:
            f.material_index = mat
            f.smooth = smooth
        return faces

    def box(self, x0, x1, y0, y1, z0, z1, mat, smooth=False):
        c = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
        s = (x1 - x0, y1 - y0, z1 - z0)
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = r["verts"]
        M = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        fs = set()
        for v in verts:
            for f in v.link_faces:
                fs.add(f)
        return self._finish(fs, mat, smooth)

    def sbox(self, x0, x1, y0, y1, z0, z1, s, mat, smooth=False):
        """box mirrored in Y when s = -1 (bounds given for the +Y side)."""
        if s < 0:
            y0, y1 = -y1, -y0
        return self.box(x0, x1, y0, y1, z0, z1, mat, smooth)

    def prism_x(self, profile, x0, x1, mat, smooth=False):
        bm = self.bm
        v0 = [bm.verts.new((x0, y, z)) for (y, z) in profile]
        v1 = [bm.verts.new((x1, y, z)) for (y, z) in profile]
        faces = [bm.faces.new(list(reversed(v0))), bm.faces.new(v1)]
        n = len(profile)
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((v0[i], v0[j], v1[j], v1[i])))
        return self._finish(faces, mat, smooth)

    def cyl(self, p0, p1, r0, r1, seg, mat, smooth=True, rotz=0.0):
        bm = self.bm
        a = Vector(p0)
        b = Vector(p1)
        d = b - a
        L = d.length
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                    radius1=r0, radius2=r1, depth=L)
        verts = res["verts"]
        q = d.to_track_quat("Z", "Y")
        M = Matrix.Translation((a + b) * 0.5) @ q.to_matrix().to_4x4() @ Matrix.Rotation(rotz, 4, "Z")
        bmesh.ops.transform(bm, matrix=M, verts=verts)
        fs = set()
        for v in verts:
            for f in v.link_faces:
                fs.add(f)
        for f in fs:
            f.material_index = mat
            f.smooth = bool(smooth and len(f.verts) == 4)
        return fs

    def beam(self, p0, p1, w, h, mat, xhint=(1, 0, 0), smooth=False):
        a = Vector(p0)
        b = Vector(p1)
        d = b - a
        L = d.length
        z = d / L
        xh = Vector(xhint)
        x = xh - z * xh.dot(z)
        if x.length < 1e-6:
            xh = Vector((0, 0, 1))
            x = xh - z * xh.dot(z)
        x.normalize()
        y = z.cross(x)
        R = Matrix(((x.x, y.x, z.x, 0.0), (x.y, y.y, z.y, 0.0), (x.z, y.z, z.z, 0.0), (0.0, 0.0, 0.0, 1.0)))
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = r["verts"]
        M = Matrix.Translation((a + b) * 0.5) @ R @ Matrix.Diagonal((w, h, L, 1.0))
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)
        fs = set()
        for v in verts:
            for f in v.link_faces:
                fs.add(f)
        return self._finish(fs, mat, smooth)

    # ---- finalise: normals, UVs, mesh ---------------------------------
    def finalize(self):
        bm = self.bm
        bm.faces.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.verts.ensure_lookup_table()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        # island check: signed volume, flip negative islands
        visited = set()
        islands = []
        for f in bm.faces:
            if f.index in visited:
                continue
            stack = [f]
            visited.add(f.index)
            isl = []
            while stack:
                cur = stack.pop()
                isl.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf.index not in visited:
                            visited.add(nf.index)
                            stack.append(nf)
            islands.append(isl)
        flipped = 0
        for isl in islands:
            vol = 0.0
            for f in isl:
                vs = [v.co for v in f.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if vol < 0:
                bmesh.ops.reverse_faces(bm, faces=isl)
                flipped += 1
        bm.normal_update()
        # UV pass
        for f in bm.faces:
            mi = f.material_index
            n = f.normal
            ax = max(range(3), key=lambda k: abs(n[k]))
            for l in f.loops:
                p = l.vert.co
                if mi == WIN:
                    if ax == 2:
                        u, v = p.x / 8.0, p.y / 8.0
                    elif ax == 0:
                        u, v = p.y / 8.0, (p.z + 1.0) / 8.0
                    else:
                        u, v = p.x / 8.0, (p.z + 1.0) / 8.0
                else:
                    if ax == 0:
                        u, v = p.y / 4.0, p.z / 4.0
                    elif ax == 1:
                        u, v = p.x / 4.0, p.z / 4.0
                    else:
                        u, v = p.x / 4.0, p.y / 4.0
                l[self.uv].uv = (u, v)
        # stats
        tris = sum(len(f.verts) - 2 for f in bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.layout
        bpy.context.scene.collection.objects.link(ob)
        return dict(name=self.name, tris=tris, verts_ngon=len(me.vertices), shells=len(islands), flipped=flipped)


# ================================================================== SPAN
def build_span(nd):
    # main box girder (chamfered soffit): x +-59.92, y +-8.0, z 0..2.2
    prof = [(-8.0, 2.2), (8.0, 2.2), (8.0, 1.15), (6.2, 0.0), (-6.2, 0.0), (-8.0, 1.15)]
    nd.prism_x(prof, -59.92, 59.92, STEEL)
    # soffit stiffeners (transverse every 12 m, longitudinal pair x +-59.54)
    for xc in (-40, 0, 40):
        nd.box(xc - 0.14, xc + 0.14, -5.6, 5.6, -0.32, 0.10, DARK)
    for s in (1, -1):
        nd.sbox(-59.54, 59.54, 2.35, 2.85, -0.46, 0.20, s, DARK)
        # under-slung service pipes (12-gon, r=0.24, embed 0.18 into soffit)
        nd.cyl((-59.2, s * 4.7, -0.06), (59.2, s * 4.7, -0.06), 0.24, 0.24, 12, STEEL)
    # twin U track beams + walkway + parapet, per side
    for s in (1, -1):
        nd.sbox(-59.82, 59.82, 2.14, 5.72, 2.00, 2.66, s, DARK)          # track floor
        nd.sbox(-59.72, 59.72, 2.26, 2.66, 2.24, 4.86, s, STEEL)         # inner wall
        nd.sbox(-59.72, 59.72, 5.20, 5.60, 2.24, 4.86, s, STEEL)         # outer wall
        nd.sbox(-59.58, 59.58, 2.16, 2.76, 4.68, 5.02, s, TRIM)          # inner cap
        nd.sbox(-59.58, 59.58, 5.10, 5.70, 4.68, 5.02, s, TRIM)          # outer cap
        nd.sbox(-59.50, 59.50, 3.72, 4.12, 2.56, 3.78, s, TRIM)          # guide rail
        nd.sbox(-59.44, 59.44, 5.00, 5.32, 3.30, 3.62, s, CYAN if s > 0 else MAG)  # channel glow
        nd.sbox(-59.64, 59.64, 5.44, 7.52, 2.10, 2.46, s, DARK)          # walkway slab
        nd.sbox(-59.54, 59.54, 5.76, 6.00, 2.36, 2.62, s, AMB)           # safety line
        nd.sbox(-59.84, 59.84, 7.36, 7.80, 1.92, 4.60, s, HULL)          # lower parapet
        nd.sbox(-59.68, 59.68, 7.46, 7.72, 4.48, 6.26, s, DARK)          # acoustic panel
        nd.sbox(-60.00, 60.00, 7.24, 8.02, 6.12, 6.42, s, TRIM)          # top cap
        nd.sbox(-59.74, 59.74, 7.94, 8.10, 6.00, 6.50, s, CYAN if s > 0 else MAG)  # top neon band
        for xc in range(-57, 58, 6):
            nd.sbox(xc - 0.15, xc + 0.15, 7.16, 8.08, 2.02, 5.92, s, STEEL)   # posts every 6 m
        nd.sbox(-59.50, 59.50, 7.92, 8.10, 1.30, 1.50, s, CYAN)          # bottom fascia neon (low)
        nd.sbox(-59.50, 59.50, 7.92, 8.10, 1.62, 1.82, s, MAG)           # bottom fascia neon (high)
        for xc in (-30, 30):
            nd.sbox(xc - 0.18, xc + 0.18, 6.10, 7.10, 2.28, 2.56, s, DARK)   # expansion joints
    # central spine + guide rail + amber side strips
    nd.box(-59.76, 59.76, -2.05, 2.05, 2.04, 4.95, HULL)
    nd.box(-59.60, 59.60, -1.93, 1.93, 4.72, 5.14, STEEL)
    nd.box(-59.46, 59.46, -0.36, 0.36, 5.02, 6.02, TRIM)
    for s in (1, -1):
        nd.sbox(-59.48, 59.48, 1.92, 2.24, 3.40, 3.72, s, AMB)
    nd.box(-0.18, 0.18, -1.75, 1.75, 4.94, 5.26, DARK)                     # spine expansion joint
    # +Y cable trough with lids
    nd.box(-59.40, 59.40, 6.60, 7.24, 2.36, 3.02, STEEL)
    nd.box(-1.1, 1.1, 6.70, 7.14, 2.92, 3.14, TRIM)                        # trough lid
    # -Y conduit + junction boxes + indicator lamps
    nd.box(-59.48, 59.48, -7.30, -6.78, 2.36, 2.92, DARK)
    for xc in (-24, 24):
        nd.box(xc - 0.8, xc + 0.8, -7.42, -6.50, 2.24, 3.30, STEEL)
        nd.box(xc - 0.34, xc + 0.34, -7.12, -6.86, 3.20, 3.42, AMB)
    # -Y equipment cabinets + cyan indicators
    for xc in (-42, 42):
        nd.box(xc - 0.9, xc + 0.9, -6.67, -6.11, 2.32, 3.62, HULL)
        nd.box(xc - 0.5, xc + 0.5, -6.55, -6.25, 3.52, 3.74, CYAN)


# ================================================================== PYLON
def build_pylon(nd):
    rot = math.radians(22.5)
    # pile cap, step, trim band, plinth collar
    nd.box(-4.0, 4.0, -4.0, 4.0, -10.0, -0.90, HULL)
    nd.box(-3.2, 3.2, -3.2, 3.2, -1.06, 0.35, HULL)
    nd.box(-4.12, 4.12, -4.12, 4.12, -1.70, -1.14, TRIM)
    nd.box(-2.90, 2.90, -2.90, 2.90, -0.20, 0.52, STEEL)
    nd.box(1.60, 2.80, -2.78, -1.80, 0.20, 1.85, HULL)                    # equipment cabinet
    nd.box(1.90, 2.50, -2.55, -2.05, 1.75, 1.97, CYAN)                    # cabinet indicator
    # octagonal tapering shaft (flats face +-X / +-Y)
    nd.cyl((0, 0, 0.30), (0, 0, 14.60), 2.98, 2.18, 8, HULL, smooth=True, rotz=rot)
    nd.cyl((0, 0, 5.80), (0, 0, 6.50), 2.80, 2.80, 8, STEEL, smooth=True, rotz=rot)   # lower collar
    nd.cyl((0, 0, 13.30), (0, 0, 14.20), 2.38, 2.38, 8, STEEL, smooth=True, rotz=rot)  # upper collar
    nd.box(-1.75, 1.75, -1.75, 1.75, 14.35, 16.10, HULL)                    # junction block
    # maintenance platform + octagonal post railing
    nd.box(-3.85, 3.85, -3.85, 3.85, 13.12, 13.46, DARK)
    for (px, py) in ((3.70, 3.70), (-3.70, 3.70), (3.70, -3.70), (-3.70, -3.70),
                     (0.0, 3.70), (0.0, -3.70), (3.70, 0.0), (-3.70, 0.0)):
        nd.cyl((px, py, 13.38), (px, py, 14.48), 0.10, 0.10, 6, STEEL, smooth=True, rotz=math.radians(45.0))
    for s in (1, -1):
        nd.sbox(-3.90, 3.90, 3.62, 3.78, 14.22, 14.40, s, STEEL)          # rails along X
    nd.box(3.62, 3.78, -3.90, 3.90, 14.12, 14.30, STEEL)                   # rails along Y (10 cm lower)
    nd.box(-3.78, -3.62, -3.90, 3.90, 14.12, 14.30, STEEL)
    # tapered neon strips on +-X shaft faces
    for s in (1, -1):
        nd.beam((s * 2.711, 0.0, 1.00), (s * 2.081, 0.0, 13.35), 0.46, 0.24,
                CYAN if s > 0 else MAG, xhint=(0, 1, 0))
    # corner gussets cap -> shaft
    for sx in (1, -1):
        for sy in (1, -1):
            nd.beam((sx * 2.95, sy * 2.95, -0.05), (sx * 1.75, sy * 1.75, 2.90), 0.42, 0.42, STEEL)
    # ladder on +Y face with cage
    for sx in (1, -1):
        nd.box(sx * 0.24, sx * 0.36, 2.62, 2.76, 0.20, 6.40, STEEL)
    for zc in (1.00, 2.20, 3.40, 4.60, 5.80):
        nd.box(-0.46, 0.46, 2.70, 2.90, zc - 0.05, zc + 0.05, STEEL)
    for zc in (1.60, 4.00):
        nd.box(-0.56, 0.56, 2.72, 3.02, zc - 0.05, zc + 0.05, STEEL)
    for sx in (1, -1):
        nd.box(sx * 0.46, sx * 0.58, 2.88, 3.12, 1.35, 4.25, STEEL)
    nd.box(-0.55, 0.55, 2.15, 2.80, 6.16, 6.78, STEEL)                      # top bracket
    # pipes on -X side + brackets + valve box
    for sy in (1, -1):
        nd.cyl((-2.72, sy * 0.62, -0.30), (-2.72, sy * 0.62, 13.20), 0.26, 0.26, 12, STEEL)
    for zc in (3.0, 10.5):
        nd.box(-2.95, -1.95, -1.10, 1.10, zc - 0.18, zc + 0.18, STEEL)
    nd.box(-3.25, -2.35, -1.00, 1.00, 0.85, 1.75, STEEL)
    # amber marker strips around plinth
    for s in (1, -1):
        nd.sbox(-1.40, 1.40, 2.80, 3.04, 0.08, 0.28, s, AMB)
    for sx in (1, -1):
        nd.box(sx * 2.80, sx * 3.04, -1.40, 1.40, 0.08, 0.28, AMB)
    # Y arms (asymmetric X half-widths so the two arms never share a plane) + pads
    for s in (1, -1):
        w = 2.40 if s > 0 else 2.60
        nd.beam((0.0, s * 0.55, 14.80), (0.0, s * 4.85, 23.15), w, 1.75, HULL)
        xstrip = 1.21 if s > 0 else 1.31
        for sx in (1, -1):
            nd.beam((sx * xstrip, s * 0.85, 15.15), (sx * xstrip, s * 4.65, 22.95), 0.20, 0.55,
                    CYAN if s > 0 else MAG, xhint=(1, 0, 0))
        nd.sbox(-1.60, 1.60, 3.45, 6.25, 22.75, 24.00, s, STEEL)          # bearing pad (top z=24)
        nd.sbox(-1.70, 1.70, 3.35, 6.40, 22.45, 22.85, s, DARK)           # seat under pad
        nd.sbox(-1.25, 1.25, 6.15, 6.42, 22.95, 23.25, s, AMB)            # amber strip
        for cx in (-0.78, 0.78):
            nd.sbox(cx - 0.26, cx + 0.26, 6.14, 6.44, 23.42, 23.78, s, RED)  # red beacons
    nd.box(-1.05, 1.05, -2.60, 2.60, 17.10, 18.55, STEEL)                  # cross tie


# ================================================================== NEON SIGNAGE
def neon_bars(nd, s, face_y, bars):
    """Glowing closed-solid bar boxes on a vertical parent face at y = face_y.
    s=+1 -> +Y side, s=-1 -> -Y side.  bars: (x0, x1, z0, z1, color, layer).
    layer 0 sits 0.08 inside / 0.16 proud of the face, layer 1 0.16 inside / 0.08 proud:
    every parallel plane differs by >= 0.08 m, so two crossing layers never z-fight."""
    for (x0, x1, z0, z1, col, layer) in bars:
        if layer == 0:
            o1, o2 = -0.08, 0.16
        else:
            o1, o2 = -0.16, 0.08
        ya = face_y + s * o1
        yb = face_y + s * o2
        nd.box(x0, x1, min(ya, yb), max(ya, yb), z0, z1, col)


def sign_glyph_bars(accent_a, accent_b):
    """15 non-overlapping bars forming a 5-glyph pseudo-script name board + underline + dots."""
    bars = []
    for i, xc in enumerate((-8.6, -4.3, 0.0, 4.3, 8.6)):
        lx0, lx1 = xc - 1.35, xc - 1.05          # left vertical
        hx0, hx1 = xc - 0.91, xc + 1.35          # horizontal span right of the vertical
        if i == 0:      # C-shape, cyan
            bars += [(lx0, lx1, 10.30, 12.20, CYAN, 0), (hx0, hx1, 11.90, 12.20, CYAN, 0),
                     (hx0, hx1, 10.30, 10.60, CYAN, 0)]
        elif i == 1:    # T-shape, cyan
            bars += [(xc - 1.35, xc + 1.35, 11.90, 12.20, CYAN, 0),
                     (xc - 0.15, xc + 0.15, 10.30, 11.76, CYAN, 0)]
        elif i == 2:    # F-shape, cyan
            bars += [(lx0, lx1, 10.30, 12.20, CYAN, 0), (hx0, hx1, 11.90, 12.20, CYAN, 0),
                     (hx0, hx1, 11.10, 11.40, CYAN, 0)]
        elif i == 3:    # accent glyph
            bars += [(lx0, lx1, 10.30, 12.20, accent_a, 0), (hx0, hx1, 11.10, 11.40, accent_a, 0)]
        else:           # accent bars
            bars += [(hx0, hx1, 11.90, 12.20, accent_b, 0), (hx0, hx1, 10.30, 10.60, accent_b, 0)]
    bars += [(-10.2, 2.6, 9.88, 10.10, CYAN, 0),
             (4.8, 5.4, 9.88, 10.10, AMB, 0), (6.2, 6.8, 9.88, 10.10, AMB, 0)]
    return bars


# ================================================================== STATION
def build_station(nd):
    # ---- deck girder (wider platforms) + ribs
    prof = [(-10.2, 2.2), (10.2, 2.2), (10.2, 1.15), (7.2, 0.0), (-7.2, 0.0), (-10.2, 1.15)]
    nd.prism_x(prof, -44.80, 44.80, STEEL)
    for xc in range(-42, 43, 6):
        nd.box(xc - 0.16, xc + 0.16, -6.6, 6.6, -0.32, 0.10, DARK)
    for s in (1, -1):
        nd.sbox(-44.50, 44.50, 2.35, 2.85, -0.46, 0.20, s, DARK)
    # ---- tracks (same cross-section as span)
    for s in (1, -1):
        nd.sbox(-44.70, 44.70, 2.14, 5.72, 2.00, 2.66, s, DARK)
        nd.sbox(-44.58, 44.58, 2.26, 2.66, 2.24, 4.86, s, STEEL)
        nd.sbox(-44.58, 44.58, 5.20, 5.60, 2.24, 4.86, s, STEEL)
        nd.sbox(-44.50, 44.50, 2.16, 2.76, 4.68, 5.02, s, STEEL)
        nd.sbox(-44.50, 44.50, 5.10, 5.70, 4.68, 5.02, s, STEEL)
        nd.sbox(-44.40, 44.40, 3.72, 4.12, 2.56, 3.78, s, STEEL)
        nd.sbox(-44.30, 44.30, 5.00, 5.32, 3.30, 3.62, s, CYAN if s > 0 else MAG)
    # ---- spine
    nd.box(-44.66, 44.66, -2.05, 2.05, 2.04, 4.95, HULL)
    nd.box(-44.56, 44.56, -1.93, 1.93, 4.72, 5.14, STEEL)
    nd.box(-44.44, 44.44, -0.36, 0.36, 5.02, 6.02, STEEL)
    for s in (1, -1):
        nd.sbox(-44.36, 44.36, 1.92, 2.24, 3.40, 3.72, s, AMB)
    # ---- platforms
    for s in (1, -1):
        nd.sbox(-44.90, 44.90, 5.50, 10.42, 4.30, 4.90, s, HULL)             # slab
        nd.sbox(-44.72, 44.72, 5.62, 5.86, 4.82, 5.10, s, AMB)              # edge nosing
        nd.sbox(-44.60, 44.60, 6.30, 6.52, 4.80, 4.98, s, STEEL)             # tactile strip
        nd.sbox(-45.00, 45.00, 10.00, 10.56, 3.72, 4.80, s, DARK)           # fascia
        nd.sbox(-44.66, 44.66, 10.10, 10.34, 4.16, 4.42, s, CYAN if s > 0 else MAG)  # under-glow
        for xc in range(-42, 43, 6):
            nd.sbox(xc - 0.17, xc + 0.17, 5.40, 10.08, 2.12, 4.42, s, STEEL)   # brackets
    # ---- lower canopy
    nd.box(-43.5, 43.5, -11.3, 11.3, 8.40, 8.96, DARK)
    for s in (1, -1):
        nd.sbox(-43.60, 43.60, 11.02, 11.44, 8.28, 9.08, s, HULL)           # side rim
        nd.sbox(-43.40, 43.40, 11.34, 11.62, 8.46, 8.82, s, CYAN if s > 0 else MAG)  # edge neon
        for xc in (-40, -24, -8, 8, 24, 40):
            nd.sbox(xc - 0.25, xc + 0.25, 9.55, 10.05, 4.80, 8.72, s, STEEL)   # columns
            nd.sbox(xc - 0.55, xc + 0.55, 9.25, 10.35, 8.06, 8.50, s, STEEL)    # capitals
        for xc in (-35, -21, -7, 7, 21, 35):
            nd.sbox(xc - 0.85, xc + 0.85, 7.55, 8.25, 8.28, 8.52, s, AMB)      # downlights
    for sx in (1, -1):
        nd.box(sx * 43.38, sx * 43.78, -11.14, 11.14, 8.20, 9.16, HULL)       # end rims
    for xc in range(-42, 43, 6):
        nd.box(xc - 0.15, xc + 0.15, -6.9, 6.9, 8.04, 8.48, STEEL)           # ceiling ribs over tracks
    # ---- concourse core + window bands + mullions/transoms
    nd.box(-30.2, 30.2, -8.2, 8.2, 8.18, 12.80, HULL)
    for s in (1, -1):
        nd.sbox(-29.6, 29.6, 8.08, 8.48, 9.35, 12.55, s, WIN)                # side window band
        for xc in (-29.6, -22.2, -14.8, -7.4, 0.0, 7.4, 14.8, 22.2, 29.6):
            nd.sbox(xc - 0.30, xc + 0.30, 8.38, 8.74, 9.10, 12.90, s, STEEL)   # mullions
        nd.sbox(-29.45, 29.45, 8.30, 8.62, 10.80, 11.10, s, STEEL)           # transom
    for sx in (1, -1):
        nd.box(sx * 30.10, sx * 30.44, -7.85, 7.85, 9.35, 12.55, WIN)        # end window band
    # ---- concourse roof + neon
    nd.box(-32.0, 32.0, -9.6, 9.6, 12.72, 13.24, DARK)
    for s in (1, -1):
        nd.sbox(-31.8, 31.8, 9.50, 9.80, 12.84, 13.12, s, CYAN if s > 0 else MAG)
    # ---- upper gable roof (chevron prism) + skylight + ridge/eave neon
    chev = [(-5.5, 13.16), (0.0, 15.06), (5.5, 13.16), (5.5, 13.50), (0.0, 15.40), (-5.5, 13.50)]
    nd.prism_x(chev, -24.0, 24.0, HULL)
    nd.box(-22.5, 22.5, -1.05, 1.05, 15.12, 15.92, WIN)
    nd.box(-23.2, 23.2, -0.24, 0.24, 15.84, 16.10, CYAN)
    for s in (1, -1):
        nd.sbox(-24.2, 24.2, 5.40, 5.68, 13.04, 13.40, s, CYAN if s > 0 else MAG)
    # roof equipment + lamps + corner antenna masts
    for xc in (-27.5, 27.5):
        for yc in (-7.0, 7.0):
            nd.box(xc - 1.2, xc + 1.2, yc - 0.8, yc + 0.8, 13.16, 14.00, STEEL)
            nd.box(xc - 0.3, xc + 0.3, yc - 0.25, yc + 0.25, 13.90, 14.12, AMB)
    for xc in (-30.6, 30.6):
        for yc in (-8.6, 8.6):
            nd.box(xc - 0.10, xc + 0.10, yc - 0.10, yc + 0.10, 13.10, 15.70, STEEL)
            nd.box(xc - 0.18, xc + 0.18, yc - 0.18, yc + 0.18, 15.58, 15.94, RED)
    # ---- station name boards: dark fascia frame + closed-solid neon glyph script (no mega_ads)
    for s in (1, -1):
        nd.sbox(-12.4, 12.4, 10.44, 11.19, 8.72, 9.46, s, DARK)            # support base
        nd.sbox(-11.8, 11.8, 10.62, 11.06, 9.36, 13.12, s, DARK)           # board frame
        nd.sbox(-12.0, 12.0, 10.50, 11.18, 13.02, 13.28, s, CYAN if s > 0 else MAG)   # top neon trim
        bars = sign_glyph_bars(MAG if s > 0 else AMB, AMB if s > 0 else MAG)
        neon_bars(nd, s, s * 11.06, bars)
    # ---- platform info totems (4): dark totem + double-layer "日"-glyph neon displays
    for s in (1, -1):
        for xc in (-16.5, 16.5):
            nd.sbox(xc - 0.42, xc + 0.42, 8.72, 9.20, 4.78, 7.44, s, DARK)     # totem body
            outer = [(xc - 0.30, xc - 0.06, 5.10, 7.24, CYAN, 0),
                     (xc + 0.06, xc + 0.30, 5.10, 7.24, CYAN, 0),
                     (xc - 0.38, xc + 0.38, 6.86, 7.08, AMB, 1),
                     (xc - 0.38, xc + 0.38, 6.10, 6.32, MAG, 1),
                     (xc - 0.38, xc + 0.38, 5.36, 5.58, AMB, 1)]
            inner = [(xc - 0.24, xc - 0.04, 5.10, 7.24, MAG, 0),
                     (xc - 0.32, xc + 0.32, 6.30, 6.52, AMB, 1),
                     (xc - 0.32, xc + 0.32, 5.40, 5.62, AMB, 1)]
            neon_bars(nd, s, s * 9.20, outer)
            neon_bars(nd, s, s * 8.72, inner)
            nd.sbox(xc - 0.50, xc + 0.50, 8.62, 9.30, 7.34, 7.56, s, AMB)     # cap
    # ---- main elevator tower (+Y side, x=0, y 10.3..16.7): local z=-24 is ground
    nd.box(-4.3, 4.3, 9.2, 17.8, -30.0, -23.4, HULL)
    nd.box(-4.42, 4.42, 9.08, 17.92, -24.55, -23.95, STEEL)
    nd.box(-3.2, 3.2, 10.3, 16.7, -23.7, 12.60, HULL)
    for zc in (-20.0, -14.0, -8.0, -2.0, 4.0, 9.4):
        nd.box(-3.35, 3.35, 10.15, 16.85, zc - 0.17, zc + 0.17, STEEL)
    for sx in (1, -1):
        nd.box(sx * 3.12, sx * 3.44, 10.55, 11.00, -23.2, 12.30, CYAN)
        nd.box(sx * 3.10, sx * 3.46, 11.60, 15.20, -7.4, 11.80, WIN)
    for sx in (1, -1):
        if sx > 0:
            nd.box(1.85, 2.30, 16.62, 16.96, -23.2, 12.30, MAG)
        else:
            nd.box(-2.30, -1.85, 16.62, 16.96, -23.2, 12.30, MAG)
    nd.box(-1.55, 1.55, 16.60, 16.98, -7.4, 11.80, WIN)
    nd.box(-1.55, 1.55, 10.02, 10.40, -7.4, 3.60, WIN)
    nd.box(-1.55, 1.55, 10.02, 10.40, 8.00, 11.80, WIN)
    nd.box(-1.45, 1.45, 10.06, 10.58, 4.74, 7.84, DARK)                     # lobby portal
    nd.box(-3.75, 3.75, 9.75, 17.25, 12.44, 13.42, STEEL)                   # crown cap
    nd.box(-4.00, 4.00, 9.50, 17.50, 13.24, 13.66, DARK)                    # cornice
    nd.box(-2.30, 2.30, 11.2, 15.8, 13.50, 16.20, DARK)                     # lantern room
    for sx in (1, -1):
        nd.box(sx * 2.14, sx * 2.42, 11.75, 15.25, 13.90, 15.85, WIN)
    nd.box(-1.85, 1.85, 11.06, 11.36, 13.90, 15.85, WIN)
    nd.box(-1.85, 1.85, 15.64, 15.94, 13.90, 15.85, WIN)
    nd.box(-2.55, 2.55, 11.0, 16.0, 16.04, 16.36, CYAN)                     # lantern neon band
    nd.box(-2.85, 2.85, 10.70, 16.30, 16.28, 16.82, STEEL)                  # roof cap
    nd.box(-0.14, 0.14, 13.36, 13.64, 16.66, 19.30, STEEL)                  # mast
    nd.box(-0.75, 0.75, 13.44, 13.56, 17.80, 17.98, STEEL)
    nd.box(-0.75, 0.75, 13.44, 13.56, 18.60, 18.78, STEEL)
    nd.box(-0.24, 0.24, 13.26, 13.74, 19.18, 19.56, RED)                    # beacon
    # ---- secondary stair tower (-Y side, x -35.2..-30.8, y -14.6..-10.2)
    nd.box(-36.0, -30.0, -15.4, -9.4, -30.0, -23.4, HULL)
    nd.box(-36.12, -29.88, -15.52, -9.28, -24.55, -23.95, STEEL)
    nd.box(-35.2, -30.8, -14.6, -10.2, -23.7, 11.80, HULL)
    for zc in (-20.0, -13.5, -7.0, -0.5, 6.0, 10.8):
        nd.box(-35.35, -30.65, -14.75, -10.05, zc - 0.17, zc + 0.17, STEEL)
    nd.box(-35.44, -35.12, -13.90, -13.45, -23.2, 11.50, CYAN)
    nd.box(-30.88, -30.56, -13.90, -13.45, -23.2, 11.50, CYAN)
    nd.box(-35.10, -34.60, -14.92, -14.50, -23.2, 11.50, MAG)
    nd.box(-34.20, -31.30, -14.96, -14.46, -6.0, 11.30, WIN)
    nd.box(-35.75, -30.25, -15.15, -9.65, 11.64, 12.40, STEEL)
    nd.box(-36.05, -29.95, -15.45, -9.35, 12.24, 12.60, DARK)
    nd.box(-33.09, -32.91, -12.49, -12.31, 12.46, 14.70, STEEL)
    nd.box(-33.20, -32.80, -12.60, -12.20, 14.58, 14.94, RED)


# ================================================================== main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    mats = build_materials()
    nodes = [
        (Node("maglev_span", (0.0, 0.0, 0.0)), build_span),
        (Node("maglev_pylon", (0.0, 30.0, 0.0)), build_pylon),
        (Node("maglev_station", (0.0, -64.0, 0.0)), build_station),
    ]
    info = []
    for nd, fn in nodes:
        fn(nd)
        st = nd.finalize()
        me = bpy.data.objects[nd.name].data
        for m in mats:
            me.materials.append(m)
        info.append(st)
    # export
    bpy.ops.export_scene.gltf(filepath=str(GLB), export_format="GLB", export_yup=True,
                              export_animations=False, export_apply=False,
                              export_texcoords=True, export_normals=True,
                              export_tangents=False, export_materials="EXPORT",
                              export_cameras=False, export_lights=False, export_extras=False)
    data = GLB.read_bytes()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    acc = j["accessors"]
    tris = verts = 0
    per_node = {}
    for m in j["meshes"]:
        nt = nv = 0
        for p in m["primitives"]:
            nt += acc[p["indices"]]["count"] // 3
            nv += acc[p["attributes"]["POSITION"]]["count"]
        per_node[m["name"]] = dict(tris=nt, verts=nv, prims=len(m["primitives"]))
        tris += nt
        verts += nv
    imgs = [(im.get("name"), im.get("mimeType")) for im in j.get("images", [])]
    report = dict(file=str(GLB), bytes=len(data), kb=round(len(data) / 1024.0, 1),
                  tris=tris, verts=verts, per_node=per_node,
                  materials=[m["name"] for m in j["materials"]],
                  images=imgs, ext=j.get("extensionsUsed"),
                  nodes=[(n["name"], n.get("translation")) for n in j["nodes"]],
                  shells=info)
    print("MAGLEV_BUILD_REPORT " + json.dumps(report))
    (HERE / "build_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
