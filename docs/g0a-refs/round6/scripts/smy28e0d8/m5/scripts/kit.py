"""WP-M3 shared geometry kit (headless Blender).

Builds hard-surface parts into a bmesh with material slots; finishes into a
Blender mesh object with angle-based sharp edges (smooth shading on curved
surfaces, crisp creases at > sharp_deg).  All coordinates are metres, Blender
Z-up inside a mesh.  Node transforms are set by the caller.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler, Quaternion

TAU = math.tau


def reset_object(obj):
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.rotation_mode = 'XYZ'
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)
    obj.location = (0.0, 0.0, 0.0)


def rot_matrix(rot):
    if isinstance(rot, Matrix):
        return rot.to_3x3()
    return Euler(rot, 'XYZ').to_matrix()


class MB:
    """One mesh builder -> one Blender object."""

    def __init__(self, name, mats=()):
        self.name = name
        self.bm = bmesh.new()
        self.mats = list(mats)

    # ------------------------------------------------------------ internals
    def mi(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _commit(self, bm2, mat, smooth=False, free=True):
        vmap = {}
        for v in bm2.verts:
            vmap[v] = self.bm.verts.new(v.co)
        mi = self.mi(mat)
        for f in bm2.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
            except ValueError:
                continue
            nf.material_index = mi
            nf.smooth = smooth
        if free:
            bm2.free()

    def _xf(self, bm2, center=(0, 0, 0), rot=(0, 0, 0), R=None):
        M = Matrix.Translation(Vector(center)) @ (R if R is not None else rot_matrix(rot)).to_4x4()
        bmesh.ops.transform(bm2, matrix=M, verts=list(bm2.verts))
        return bm2

    # ------------------------------------------------------------ primitives
    def box(self, mat, center, size, rot=(0, 0, 0), R=None, bevel=0.0, segs=1, smooth=False):
        bm2 = bmesh.new()
        bmesh.ops.create_cube(bm2, size=1.0)
        S = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        bmesh.ops.transform(bm2, matrix=S, verts=list(bm2.verts))
        self._xf(bm2, center, rot, R)
        if bevel > 1e-6:
            bmesh.ops.bevel(bm2, geom=list(bm2.edges), offset=bevel, segments=segs,
                            affect='EDGES', profile=0.5, clamp_overlap=True)
            smooth = True
        self._commit(bm2, mat, smooth)

    def obox(self, mat, center, axes, size, bevel=0.0, segs=1, smooth=False):
        """Box oriented by three orthonormal axes (u, v, n), extents size."""
        u, v, n = (Vector(a).normalized() for a in axes)
        R = Matrix((u, v, n)).transposed()
        self.box(mat, center, size, R=R, bevel=bevel, segs=segs, smooth=smooth)

    def cyl(self, mat, center, radius, depth, axis=(0, 0, 1), segs=16, radius2=None,
            bevel=0.0, bsegs=2, smooth=True, cap=True, rot0=0.0):
        bm2 = bmesh.new()
        bmesh.ops.create_cone(bm2, cap_ends=cap, cap_tris=False, segments=segs,
                              radius1=radius, radius2=radius if radius2 is None else radius2,
                              depth=depth)
        if rot0:
            bmesh.ops.rotate(bm2, verts=list(bm2.verts), cent=(0, 0, 0),
                             matrix=Matrix.Rotation(rot0, 3, 'Z'))
        ax = Vector(axis).normalized()
        q = Vector((0, 0, 1)).rotation_difference(ax)
        self._xf(bm2, center, R=q.to_matrix())
        if bevel > 1e-6:
            edges = [e for e in bm2.edges
                     if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.5]
            bmesh.ops.bevel(bm2, geom=edges, offset=bevel, segments=bsegs,
                            affect='EDGES', profile=0.5, clamp_overlap=True)
        self._commit(bm2, mat, smooth)

    def ngon(self, mat, center, radius, depth, sides=6, axis=(0, 0, 1), rot=(0, 0, 0),
             bevel=0.0, bsegs=1, smooth=False, radius2=None):
        self.cyl(mat, center, radius, depth, axis=axis, segs=sides, radius2=radius2,
                 bevel=bevel, bsegs=bsegs, smooth=smooth, rot0=0.0)
        # optional extra rotation around own axis is rarely needed; use center/axis

    def lathe(self, mat, profile, segs=32, center=(0, 0, 0), axis=(0, 0, 1),
              a0=0.0, arc=TAU, smooth=True, closed=False):
        """Revolve (radius, height) profile around axis (local Z) then move.
        Profile points with radius <= 1e-6 collapse to a single axis vertex
        (triangle fan, no degenerate sliver).  For closed solids / axis-capped
        solids the (r,h) polygon is oriented CCW first so normals face out."""
        profile = list(profile)
        axis_capped = (not closed) and len(profile) >= 2 and (
            profile[0][0] <= 1e-6 or profile[-1][0] <= 1e-6)
        if closed or axis_capped:
            area = 0.0
            npr = len(profile)
            for i in range(npr):
                r0, h0 = profile[i]
                r1, h1 = profile[(i + 1) % npr]
                area += r0 * h1 - r1 * h0
            if area < 0:
                profile = list(reversed(profile))
        bm2 = bmesh.new()
        full = abs(arc - TAU) < 1e-6
        n = segs
        stride = n if full else n + 1
        angs = [a0 + arc * i / n for i in range(stride)]
        rings = []
        for (r, h) in profile:
            if r <= 1e-6:
                rings.append([bm2.verts.new((0.0, 0.0, h))])
            else:
                rings.append([bm2.verts.new((r * math.cos(a), r * math.sin(a), h))
                              for a in angs])
        np = len(profile)
        rng = range(np) if closed else range(np - 1)
        for i in rng:
            ra, rb = rings[i], rings[(i + 1) % np]
            if len(ra) == 1 and len(rb) == 1:
                continue
            for j in range(n):
                j2 = (j + 1) % stride
                try:
                    if len(ra) == 1:
                        bm2.faces.new((ra[0], rb[j2], rb[j]))
                    elif len(rb) == 1:
                        bm2.faces.new((ra[j], ra[j2], rb[0]))
                    else:
                        bm2.faces.new((ra[j], ra[j2], rb[j2], rb[j]))
                except ValueError:
                    pass
        ax = Vector(axis).normalized()
        q = Vector((0, 0, 1)).rotation_difference(ax)
        self._xf(bm2, center, R=q.to_matrix())
        self._commit(bm2, mat, smooth)

    def ring(self, mat, center, R, r, axis=(0, 0, 1), maj=24, mino=8, arc=TAU, a0=0.0,
             smooth=True):
        """Torus: R major radius, r tube radius."""
        prof = [(R + r * math.cos(TAU * k / mino), r * math.sin(TAU * k / mino))
                for k in range(mino)]
        self.lathe(mat, prof, segs=maj, center=center, axis=axis, a0=a0, arc=arc,
                   smooth=smooth, closed=True)

    def rod(self, mat, p, q, radius, segs=10, radius2=None, bevel=0.0, smooth=True,
            cap=True):
        p, q = Vector(p), Vector(q)
        d = q - p
        L = d.length
        if L < 1e-9:
            return
        center = (p + q) * 0.5
        self.cyl(mat, center, radius, L, axis=d.normalized(), segs=segs,
                 radius2=radius2 if radius2 is not None else radius, bevel=bevel,
                 smooth=smooth, cap=cap)

    def beam(self, mat, p, q, w, h, up=(0, 0, 1), bevel=0.0, segs=1, smooth=False):
        p, q = Vector(p), Vector(q)
        d = q - p
        L = d.length
        if L < 1e-9:
            return
        z = d.normalized()
        upv = Vector(up)
        x = upv.cross(z)
        if x.length < 1e-6:
            x = Vector((0, 1, 0)).cross(z)
            if x.length < 1e-6:
                x = Vector((1, 0, 0))
        x.normalize()
        y = z.cross(x).normalized()
        R = Matrix((x, y, z)).transposed()
        self.box(mat, (p + q) * 0.5, (w, h, L), R=R, bevel=bevel, segs=segs, smooth=smooth)

    def slab(self, mat, p00, p10, p11, p01, thick, mat_back=None, bevel=0.0):
        """Solid plate from 4 outer-face corners (CCW seen from outside), thickness
        extruded inward (opposite the face normal)."""
        p00, p10, p11, p01 = map(Vector, (p00, p10, p11, p01))
        n = (p10 - p00).cross(p01 - p00)
        if n.length < 1e-12:
            return
        n.normalize()
        d = -n * thick
        outer = [p00, p10, p11, p01]
        inner = [p + d for p in outer]
        verts = outer + inner
        faces = [(0, 1, 2, 3),            # outer
                 (7, 6, 5, 4),            # inner
                 (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        bm2 = bmesh.new()
        vs = [bm2.verts.new(v) for v in verts]
        for f in faces:
            try:
                bm2.faces.new([vs[i] for i in f])
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(bm2, faces=list(bm2.faces))
        self._commit(bm2, mat, False)

    def polygon_prism(self, mat, pts, z0, z1, axis='Z', smooth=False):
        """Extrude a CCW 2D polygon between z0 and z1 (local Z axis)."""
        bm2 = bmesh.new()
        bot = [bm2.verts.new((x, y, z0)) for (x, y) in pts]
        top = [bm2.verts.new((x, y, z1)) for (x, y) in pts]
        n = len(pts)
        try:
            bm2.faces.new(list(reversed(bot)))
            bm2.faces.new(top)
        except ValueError:
            pass
        for i in range(n):
            j = (i + 1) % n
            try:
                bm2.faces.new((bot[i], bot[j], top[j], top[i]))
            except ValueError:
                pass
        bmesh.ops.recalc_face_normals(bm2, faces=list(bm2.faces))
        self._commit(bm2, mat, smooth)

    # ------------------------------------------------------------ whole-builder ops
    def apply_matrix(self, M):
        bmesh.ops.transform(self.bm, matrix=M.to_4x4() if len(M) == 3 else M,
                            verts=list(self.bm.verts))

    def finish(self, obj, sharp_deg=50.0, recalc=True, single_mat=False):
        bm = self.bm
        if recalc:
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        ang = math.radians(sharp_deg)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    a = e.calc_face_angle(0.0)
                except ValueError:
                    a = 0.0
                e.smooth = (a < ang)
            else:
                e.smooth = False
        me = bpy.data.meshes.new(self.name + "_mesh")
        mats_use = self.mats[:1] if single_mat else self.mats
        if single_mat:
            for f in bm.faces:
                f.material_index = 0
        # append material slots BEFORE bm.to_mesh: calling materials.clear() after
        # to_mesh resets every polygon's material_index to 0 (measured).
        for m in mats_use:
            mat = bpy.data.materials.get(m)
            if mat is None:
                raise RuntimeError("material missing: %s" % m)
            me.materials.append(mat)
        bm.to_mesh(me)
        bm.free()
        obj.data = me
        return obj


# ---------------------------------------------------------------- scene helpers
def get_or_die(name):
    o = bpy.data.objects.get(name)
    if o is None:
        raise RuntimeError("node missing in baseline GLB: %s" % name)
    return o


def to_b(X, Y, Z):
    """three.js/glTF (X, Y up, Z) -> Blender node location for raw Y-up GLBs
    (launch_tower, high_bay, lander, starship)."""
    return (X, -Z, Y)


def to_b_premap(X, Y, Z):
    """OLM only: location authored so src/world/assets.js alignLaunchFurniture's
    p.set(x, -z, y) remap lands the node at three.js (X, Y, Z)."""
    return (X, Y, Z)


def set_loc(obj, xyz):
    reset_object(obj)
    obj.location = xyz
