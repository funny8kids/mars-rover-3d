#!/usr/bin/env python3
"""Build mega_skyring.glb — WP m2 (RED STARBASE round 8, ring-pit light-rail viaduct kit).

Two independent nodes, each authored around its own origin (base centre, Blender +Z up
== glTF +Y up), laid apart in the kit:

  skyring_span   136 m straight chord module along X (x -68..68, width 16.0 (y -8..8),
                 soffit y=0.00 (amber belly rings) .. top 9.10 (signal beacon)):
                 chamfered box girder + deck slab + twin track lanes (rails + sleepers)
                 + maintenance walkways (amber safety line, 2 equipment cabinets,
                 cable trough + junction boxes) + both-side barrier walls / acoustic
                 panels / top caps with posts every 6 m + continuous cyan/magenta neon
                 fascia strips + top neon band + central spine + 12 amber belly light
                 rings every 12 m + 2 under-slung 12-gon service pipes + 4 signal masts.
  skyring_pier   96 m pier (y 0..96): 20x20 pile cap buried to -45 (trim band, stepped
                 cap, plinth, collar, amber base strips, equipment cabin with window
                 band), tapered 16-gon mega column (r 6.80 -> 4.20, 0.20..87),
                 base flare + 3 steel hoops + gallery drum at 56 m + 4 raking
                 buttresses (footings + 2.4 m beams) + 8 tapered cyan/magenta neon slots
                 + top collar + Y saddle (stem, trim band, 2 arms, 2 seats, 2 bearing
                 pads whose top is y=96.00, 4 red beacons, cross tie, centre mast with
                 red beacon) + ladder with diamond rungs on the pit-facing (-Y) side
                 + 2 service pipes on +X.

Axis rule (ring pieces): local +X = tangent, +Y = up, glTF +Z = toward the pit centre;
in this Blender authoring file glTF +Z is Blender -Y, so the pit-facing side is -Y.

All shells are closed thick solids (no open sheets), outward normals (signed-volume
checked island by island), full UVs (box projection; mega_windows 1 tile = 8 m,
others 4 m).  Parts are separated by 0.16-0.24 m seams (Iron Rule 8: 错开) so no
coplanar z-fighting faces exist.  Materials: 9 shared palette names (no mega_ads).

Run:
  PYTHONHASHSEED=0 python3 scripts/make_textures.py
  PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
      --background --python scripts/build_mega_skyring.py
"""
import json
import math
import struct
from contextlib import contextmanager
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
TEX = HERE / "tex"
OUT.mkdir(parents=True, exist_ok=True)
GLB = OUT / "mega_skyring.glb"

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
        self.ledger = {}
        self._group = None

    # ---- per-group triangle ledger (before triangulation) ----
    def tri_count(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    @contextmanager
    def group(self, name):
        prev = self._group
        self._group = name
        t0 = self.tri_count()
        try:
            yield
        finally:
            self.ledger[name] = self.ledger.get(name, 0) + self.tri_count() - t0
            self._group = prev

    # ---- primitives -------------------------------------------------
    def _finish(self, faces, mat, smooth=False):
        for f in faces:
            f.material_index = mat
            f.smooth = smooth
        return faces

    def box(self, x0, x1, y0, y1, z0, z1, mat, smooth=False):
        c = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
        s = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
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

    def beam(self, p0, p1, w, h, mat, xhint=(1, 0, 0), smooth=False, roll=0.0):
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
        if roll:
            cr, sr_ = math.cos(roll), math.sin(roll)
            x, y = x * cr + y * sr_, y * cr - x * sr_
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
        # UV pass (box projection)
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
        tris = sum(len(f.verts) - 2 for f in bm.faces)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(self.name, me)
        ob.location = self.layout
        bpy.context.scene.collection.objects.link(ob)
        return dict(name=self.name, tris=tris, verts=len(me.vertices), shells=len(islands),
                    flipped=flipped, ledger=dict(self.ledger))


# ================================================================== SPAN
def build_span(nd):
    XL = 68.00  # girder runs the full 136 m; all other long parts stop 0.14-0.20 m short
    with nd.group("girder"):
        prof = [(-7.70, 2.30), (7.70, 2.30), (7.70, 1.40), (6.10, 0.16), (-6.10, 0.16), (-7.70, 1.40)]
        nd.prism_x(prof, -XL, XL, STEEL)
    with nd.group("deckslab"):
        nd.box(-67.86, 67.86, -7.00, 7.00, 2.50, 2.84, DARK)
    with nd.group("tracks"):
        for s in (1, -1):
            nd.sbox(-67.80, 67.80, 2.30, 6.20, 3.04, 3.28, s, DARK)          # lane floor
            nd.sbox(-67.70, 67.70, 2.78, 3.02, 3.48, 4.04, s, TRIM)          # inner rail
            nd.sbox(-67.70, 67.70, 5.48, 5.72, 3.48, 4.04, s, TRIM)          # outer rail
            nd.sbox(-67.60, 67.60, 5.92, 6.12, 3.48, 3.80, s,
                    CYAN if s < 0 else MAG)                                   # lane edge light strip
            for xc in range(-66, 67, 6):
                nd.sbox(xc - 0.22, xc + 0.22, 3.22, 5.28, 3.48, 3.64, s, DARK)  # sleeper
    with nd.group("walkways"):
        for s in (1, -1):
            nd.sbox(-67.80, 67.80, 6.40, 6.96, 3.04, 3.26, s, DARK)
        # pit-side safety line, split into 3 runs with 0.20 m gaps around the cabinets
        for (xa, xb) in ((-67.60, -23.15), (-20.85, 20.85), (23.15, 67.60)):
            nd.sbox(xa, xb, 6.72, 6.92, 3.46, 3.60, -1, AMB)
        for xc in (-22.0, 22.0):                                              # pit-side cabinets
            nd.box(xc - 0.95, xc + 0.95, -6.90, -6.46, 3.46, 4.60, HULL)
            nd.box(xc - 0.42, xc + 0.42, -6.80, -6.56, 4.80, 4.98, CYAN)
        nd.sbox(-67.60, 67.60, 6.50, 6.86, 3.46, 3.86, 1, STEEL)             # outer cable trough
        for xc in (-30.0, 30.0):
            nd.sbox(xc - 1.0, xc + 1.0, 6.52, 6.84, 4.06, 4.42, 1, TRIM)     # junction boxes
    with nd.group("barrier"):
        for s in (1, -1):
            nd.sbox(-67.82, 67.82, 7.44, 7.80, 2.50, 5.20, s, HULL)          # lower wall
            nd.sbox(-67.80, 67.80, 7.44, 7.80, 5.40, 7.80, s, DARK)          # acoustic panel
            nd.sbox(-67.90, 67.90, 7.24, 8.00, 8.00, 8.30, s, TRIM)          # top cap
            nd.sbox(-67.70, 67.70, 7.64, 8.00, 8.50, 8.78, s,
                    CYAN if s < 0 else MAG)                                   # top neon band
            for xc in range(-66, 67, 6):
                nd.sbox(xc - 0.16, xc + 0.16, 7.24, 8.00, 2.70, 7.60, s, STEEL)  # post every 6 m
    with nd.group("fascia_neon"):
        for s in (1, -1):
            low, high = (CYAN, MAG) if s < 0 else (MAG, CYAN)
            nd.sbox(-67.80, 67.80, 7.90, 8.00, 1.44, 1.76, s, low)
            nd.sbox(-67.80, 67.80, 7.90, 8.00, 1.86, 2.14, s, high)
    with nd.group("spine"):
        nd.box(-67.74, 67.74, -1.90, 1.90, 3.04, 5.20, HULL)
        nd.box(-67.80, 67.80, -1.58, 1.58, 5.40, 5.78, TRIM)
        nd.box(-67.84, 67.84, -0.32, 0.32, 5.98, 6.70, STEEL)
        for s in (1, -1):
            nd.sbox(-67.60, 67.60, 2.06, 2.22, 3.60, 3.96, s, AMB)
    with nd.group("belly_rings"):
        for xc in (-66, -54, -42, -30, -18, -6, 6, 18, 30, 42, 54, 66):
            nd.box(xc - 0.34, xc + 0.34, -5.60, 5.60, 0.00, 0.36, AMB)
    with nd.group("soffit_pipes"):
        for s in (1, -1):
            nd.cyl((-67.50, s * 7.05, 0.78), (67.50, s * 7.05, 0.78), 0.22, 0.22, 12, STEEL)
    with nd.group("catenary"):
        # 6 overhead-line gantries: twin masts on the spine + cross arm + 2 contact wires
        for xc in (-60.0, -36.0, -12.0, 12.0, 36.0, 60.0):
            for s in (1, -1):
                nd.sbox(xc - 0.12, xc + 0.12, 1.00, 1.24, 5.98, 8.36, s, STEEL)
            nd.box(xc - 0.26, xc + 0.26, -4.60, 4.60, 7.96, 8.16, STEEL)
        # contact wires, split into 7 runs with 0.20 m gaps either side of each gantry arm
        for s in (1, -1):
            for (xa, xb) in ((-67.50, -60.46), (-59.54, -36.46), (-35.54, -12.46), (-11.54, 11.54),
                             (12.46, 35.54), (36.46, 59.54), (60.46, 67.50)):
                nd.sbox(xa, xb, 4.16, 4.24, 7.74, 7.82, s, TRIM)
    with nd.group("masts"):
        for sx in (1, -1):
            for s in (1, -1):
                xc = sx * 36.0
                nd.sbox(xc - 0.10, xc + 0.10, 7.28, 7.44, 8.50, 8.74, s, STEEL)
                nd.sbox(xc - 0.16, xc + 0.16, 7.26, 7.46, 8.90, 9.10, s, RED)


# ================================================================== PIER
def build_pier(nd):
    SEG = 32                           # 32-gon round silhouette (Iron Rule 8: >= 32)
    ROT = math.radians(5.625)          # 32-gon flats face +-X / +-Y
    C11 = math.cos(ROT)
    Z0, Z1 = 2.60, 87.0
    R0, R1 = 6.80, 4.20

    def sr(z):
        return R0 + (R1 - R0) * (z - Z0) / (Z1 - Z0)

    def fr(z):
        return sr(z) * C11

    with nd.group("footing"):
        nd.box(-10.0, 10.0, -10.0, 10.0, -45.0, -26.0, HULL)            # 20x20 pile cap
        nd.box(-10.22, 10.22, -10.22, 10.22, -32.0, -30.0, TRIM)        # cap trim band
        nd.box(-7.6, 7.6, -7.6, 7.6, -25.8, -16.0, HULL)                # stepped cap
        nd.box(-6.9, 6.9, -6.9, 6.9, -15.8, 2.4, HULL)                  # plinth
        nd.box(-7.12, 7.12, -7.12, 7.12, -1.0, 0.8, TRIM)               # plinth collar
    with nd.group("base_amber"):
        for s in (1, -1):
            nd.sbox(-3.3, 3.3, 7.10, 7.24, 1.2, 1.9, s, AMB)
            nd.box(s * 7.10, s * 7.24, -3.3, 3.3, 1.2, 1.9, AMB)
    with nd.group("cabin"):
        nd.box(-2.4, 2.4, 7.10, 8.70, 2.6, 7.4, HULL)                   # equipment cabin (+Y)
        nd.box(-1.8, 1.8, 8.90, 8.98, 3.6, 5.6, WIN)                    # window band
        nd.box(-1.0, 1.0, 8.90, 9.02, 6.2, 6.6, CYAN)                   # indicator
        nd.box(-2.62, 2.62, 6.90, 8.86, 7.60, 7.98, TRIM)               # roof trim
    with nd.group("shaft"):
        nd.cyl((0, 0, Z0), (0, 0, Z1), R0, R1, SEG, HULL, smooth=True, rotz=ROT)
        nd.cyl((0, 0, 4.2), (0, 0, 7.8), 7.32, 7.12, SEG, STEEL, smooth=True, rotz=ROT)  # base flare
    with nd.group("hoops"):
        for (zc, hh, ex) in ((23.3, 2.6, 0.40), (47.3, 2.6, 0.40), (71.3, 2.6, 0.42)):
            r = fr(zc) + ex
            nd.cyl((0, 0, zc - hh / 2), (0, 0, zc + hh / 2), r, r, SEG, STEEL, smooth=True, rotz=ROT)
    with nd.group("gallery"):
        nd.cyl((0, 0, 55.3), (0, 0, 56.1), fr(55.7) + 1.30, fr(55.7) + 1.30, SEG, DARK, smooth=True, rotz=ROT)
        nd.cyl((0, 0, 56.3), (0, 0, 57.8), fr(56.0) + 0.95, fr(56.0) + 0.95, SEG, HULL, smooth=True, rotz=ROT)
        for sx in (1, -1):                                              # 4 amber gallery markers
            for sy in (1, -1):
                x0, x1 = sorted((sx * 4.10, sx * 4.60))
                y0, y1 = sorted((sy * 4.10, sy * 4.60))
                nd.box(x0, x1, y0, y1, 56.40, 56.80, AMB)
    with nd.group("neon_slots"):
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            tx, ty = (0, 1) if dx != 0 else (1, 0)
            a_col, b_col = (CYAN, MAG) if (dx > 0 or dy > 0) else (MAG, CYAN)
            # both channels stay inside one 32-gon facet (half-width 0.42 m at z=84)
            for off, w, col in ((-0.20, 0.36, a_col), (0.24, 0.28, b_col)):
                p0 = (dx * fr(8.0) + tx * off, dy * fr(8.0) + ty * off, 8.0)
                p1 = (dx * fr(84.0) + tx * off, dy * fr(84.0) + ty * off, 84.0)
                nd.beam(p0, p1, w, 0.36, col, xhint=(tx, ty, 0))
    with nd.group("buttresses"):
        for sx in (1, -1):
            for sy in (1, -1):
                x0, x1 = sorted((sx * 5.4, sx * 9.4))
                y0, y1 = sorted((sy * 5.4, sy * 9.4))
                nd.box(x0, x1, y0, y1, -12.0, 3.0, HULL)                 # footing block
                nd.beam((sx * 7.6, sy * 7.6, 2.4), (sx * 3.3, sy * 3.3, 44.0), 2.4, 2.4, HULL,
                        xhint=(-sy, sx, 0))                               # raking buttress
    with nd.group("pipes"):
        for ty in (1, -1):
            p0 = (fr(4.0) + 0.15, ty * 0.95, 4.0)
            p1 = (fr(44.0) + 0.15, ty * 0.95, 44.0)
            nd.cyl(p0, p1, 0.34, 0.34, 12, STEEL)
    with nd.group("ladder"):
        for sx in (1, -1):
            p0 = (sx * 0.42, -(fr(4.0) + 0.34), 4.0)
            p1 = (sx * 0.42, -(fr(44.0) + 0.34), 44.0)
            nd.beam(p0, p1, 0.16, 0.12, STEEL, xhint=(1, 0, 0))
        for zc in (8.0, 12.5, 17.0, 21.5, 26.0, 30.5, 35.0, 39.5):
            yc = -(fr(zc) + 0.34)
            nd.beam((-0.72, yc, zc), (0.72, yc, zc), 0.18, 0.18, STEEL,
                    xhint=(0, 1, 0), roll=math.radians(45.0))
    with nd.group("saddle"):
        nd.cyl((0, 0, 84.8), (0, 0, 87.8), fr(84.8) + 0.66, fr(87.0) + 0.56, SEG, STEEL, smooth=True, rotz=ROT)
        nd.box(-2.5, 2.5, -2.5, 2.5, 86.0, 92.4, HULL)                  # stem
        nd.box(-2.72, 2.72, -2.72, 2.72, 88.4, 89.6, TRIM)              # stem trim band
        for s in (1, -1):
            nd.box(s * 2.70, s * 2.86, -1.4, 1.4, 89.9, 90.4, AMB)
        nd.box(-1.0, 1.0, -3.4, 3.4, 91.6, 92.6, STEEL)                 # cross tie
        for s in (1, -1):
            nd.beam((0, s * 0.9, 91.2), (0, s * 4.9, 93.5), 4.6, 2.2, HULL, xhint=(1, 0, 0))
            nd.box(-2.7, 2.7, min(s * 3.0, s * 6.8), max(s * 3.0, s * 6.8), 93.4, 94.75, DARK)
            nd.box(-2.5, 2.5, min(s * 3.25, s * 6.55), max(s * 3.25, s * 6.55), 94.95, 96.00, STEEL)
            for sx in (1, -1):
                nd.box(sx * 1.55, sx * 2.15, min(s * 7.00, s * 7.20), max(s * 7.00, s * 7.20), 94.0, 94.4, RED)
        nd.box(-0.12, 0.12, -0.12, 0.12, 92.80, 95.30, STEEL)           # centre mast
        nd.box(-0.20, 0.20, -0.20, 0.20, 95.46, 95.90, RED)             # centre beacon


# ================================================================== main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    mats = build_materials()
    nodes = [
        (Node("skyring_span", (0.0, 0.0, 0.0)), build_span),
        (Node("skyring_pier", (0.0, 60.0, 0.0)), build_pier),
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
    mat_tris = {}
    for m in j["meshes"]:
        nt = nv = 0
        for p in m["primitives"]:
            pt = acc[p["indices"]]["count"] // 3
            nt += pt
            nv += acc[p["attributes"]["POSITION"]]["count"]
            mn = j["materials"][p["material"]]["name"]
            mat_tris[mn] = mat_tris.get(mn, 0) + pt
        per_node[m["name"]] = dict(tris=nt, verts=nv, prims=len(m["primitives"]))
        tris += nt
        verts += nv
    imgs = [(im.get("name"), im.get("mimeType")) for im in j.get("images", [])]
    report = dict(file=str(GLB), bytes=len(data), kb=round(len(data) / 1024.0, 1),
                  tris=tris, verts=verts, per_node=per_node, mat_tris=mat_tris,
                  materials=[m["name"] for m in j["materials"]],
                  images=imgs, ext=j.get("extensionsUsed"),
                  nodes=[(n["name"], n.get("translation")) for n in j["nodes"]],
                  shells=info)
    print("SKYRING_BUILD_REPORT " + json.dumps(report))
    (HERE / "build_report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
