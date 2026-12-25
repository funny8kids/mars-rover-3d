# Rebuild crystal.glb (WP-M9).
#
# Shipped defects (evidence: audits/before_geo.json, REPORT.md §crystal):
#   * tools/blender/build_showcase.py::_shard returned before its termination loop, so all 7 quartz
#     prisms shipped with NO six-fold point: flat open hexagonal tops, 42 boundary edges, the apex
#     vertex dropped by the exporter, 7 separate open tubes.
#   * the 7 shards are the only geometry: no basal matrix, no small druse points, no cluster variation.
#
# This script imports the shipped GLB (keeping node names crystal / crystal.001, mesh name crystal,
# material rover_glass and its KHR_materials_transmission/ior intact), replaces the geometry with a
# watertight crystal cluster (flat-shaded hex prisms with six-facet terminations + faceted basal
# matrix + 3 medium + 10 small druse points), boolean-unions them (MANIFOLD solver) into ONE closed
# manifold shell, and fits the world bbox exactly to the input's (x/y footprint + height).
#
# Run (from repo root):
#   PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
#       --python .ultramath/smy28e0d8/m11/scripts/build_crystal.py -- public/assets/crystal.glb .ultramath/smy28e0d8/m11/out/crystal.glb
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m11_common import fresh, import_glb, export_glb, fit_params, fit_apply

TAU = math.tau

# World bbox of the shipped crystal.glb (measured by scripts/glb_inspect.py / audit_geo.py).
T_MIN = (-1.0674, -0.9369, 0.0)
T_MAX = (1.0416, 1.0826, 1.9251)


def shard_shell(h, r, tip, seed, twist, sides=6, rings=6, root_z=-0.20, zbase=0.22,
                tilt=0.0, lean=0.0, px=0.0, py=0.0):
    """One hexagonal quartz point: chipped root, wandering tapered prism, six-facet termination."""
    rng = random.Random(int(seed * 977) + 13)
    side_fac = [1.0 + rng.uniform(-0.075, 0.075) for _ in range(sides)]
    m = sum(side_fac) / sides
    side_fac = [f / m for f in side_fac]
    rows = []
    for i in range(rings + 1):
        t = i / rings
        # two wavelengths of growth bulge over a linear taper
        rad = r * (1.0 - 0.24 * t) * (1.0 + 0.055 * math.sin(t * 9.5 + seed)
                                      + 0.028 * math.sin(t * 24.0 + seed * 2.7))
        row = []
        for j in range(sides):
            a = twist * t + j * TAU / sides
            rr = rad * side_fac[j]
            row.append(Vector((rr * math.cos(a), rr * math.sin(a), t * h)))
        rows.append(row)
    root = Vector((r * 0.17 * math.cos(seed * 1.3), r * 0.17 * math.sin(seed * 1.3), root_z))
    apex = Vector((r * 0.13 * math.cos(seed * 1.7), r * 0.13 * math.sin(seed * 1.7), h + tip))
    M = (Matrix.Translation((px, py, zbase))
         @ Matrix.Rotation(math.radians(lean), 4, 'Z')
         @ Matrix.Rotation(math.radians(tilt), 4, 'Y'))
    verts = [M @ v for row in rows for v in row]
    verts.append(M @ root)
    verts.append(M @ apex)
    n = sides
    faces = []
    def vid(i, j):
        return i * n + (j % n)
    for i in range(rings):
        for j in range(n):
            faces.append((vid(i, j), vid(i, j + 1), vid(i + 1, j + 1), vid(i + 1, j)))
    ri = (rings + 1) * n
    ai = ri + 1
    for j in range(n):
        faces.append((vid(0, j + 1), vid(0, j), ri))
        faces.append((vid(rings, j), vid(rings, j + 1), ai))
    return [tuple(v) for v in verts], faces


def matrix_shell(centers, seed=5.0):
    """Low faceted crystal outcrop the points grow out of. `centers` = [(d, angle)] of every root;
    radial bumps swallow each root centre by >= 0.08 m so no crystal can float."""
    rng = random.Random(int(seed * 1000) + 7)
    N = 18
    th = [i * TAU / N for i in range(N)]
    base_r = []
    for t in th:
        r = 0.955 + 0.030 * math.sin(3 * t + 0.7) + 0.022 * math.sin(5 * t + 2.1) \
            + 0.016 * math.sin(8 * t + 4.0) + rng.uniform(-0.012, 0.012)
        for (d, a) in centers:
            da = math.atan2(math.sin(t - a), math.cos(t - a))
            r += 0.16 * math.exp(-(da / 0.38) ** 2) * max(0.0, d - 0.72) / 0.30
        base_r.append(r)
    rings = [(1.000, 0.000, 0.0), (0.972, 0.085, 0.018), (0.835, 0.205, 0.038),
             (0.610, 0.300, 0.042), (0.300, 0.362, 0.028)]
    verts = []
    for (u, z, jit) in rings:
        for i, t in enumerate(th):
            rr = base_r[i] * u
            zz = z + (rng.uniform(-jit, jit) if jit else 0.0)
            verts.append((rr * math.cos(t), rr * math.sin(t), max(0.0, zz)))
    apex = (-0.02, 0.03, 0.405)
    bot = (0.0, 0.0, 0.0)
    verts.append(apex)
    verts.append(bot)
    ai = len(verts) - 2
    bi = len(verts) - 1
    faces = []
    def vid(r, i):
        return r * N + (i % N)
    for r in range(len(rings) - 1):
        for i in range(N):
            faces.append((vid(r, i), vid(r, i + 1), vid(r + 1, i + 1), vid(r + 1, i)))
    last = len(rings) - 1
    for i in range(N):
        faces.append((vid(last, i), vid(last, i + 1), ai))
        faces.append((bi, vid(0, i + 1), vid(0, i)))
    return verts, faces


def build():
    shells = []
    centers = []
    HS = 0.80
    MAJOR = [(1.72, 0.44, 0.52,  0.00,  0.00,  4,  20, 1.0),
             (1.24, 0.34, 0.40,  0.62, -0.26, 16, 300, 2.7),
             (0.92, 0.30, 0.32, -0.52,  0.44, 23, 118, 4.1),
             (0.62, 0.24, 0.24,  0.18,  0.66, 31,  62, 6.9),
             (0.46, 0.20, 0.19, -0.70, -0.40, 38, 210, 8.2),
             (0.30, 0.16, 0.14,  0.78,  0.46, 50, 145, 3.3),
             (0.22, 0.13, 0.11, -0.22, -0.82, 58,  12, 9.4)]
    for h, r, tip, x, y, tilt, lean, seed in MAJOR:
        shells.append(shard_shell(h * HS, r * 0.94, tip * HS, seed, 0.16 + 0.10 * math.sin(seed),
                                  rings=6, zbase=0.20, root_z=-0.175, tilt=tilt, lean=lean, px=x, py=y))
        centers.append((math.hypot(x, y), math.atan2(y, x)))
    MEDIUM = [(0.74, 0.19, 0.30,  0.64, -0.46, 28, 318, 11.3),
              (0.58, 0.17, 0.24, -0.66, -0.52, 34, 222, 12.9),
              (0.50, 0.15, 0.22, -0.46,  0.62, 30,  86, 14.2)]
    for h, r, tip, x, y, tilt, lean, seed in MEDIUM:
        shells.append(shard_shell(h * HS, r, tip * HS, seed, 0.18 + 0.1 * math.sin(seed),
                                  rings=5, zbase=0.17, root_z=-0.145, tilt=tilt, lean=lean, px=x, py=y))
        centers.append((math.hypot(x, y), math.atan2(y, x)))
    rng = random.Random(0xC7A1)
    for i in range(10):
        a = i * 2.39996 + rng.uniform(-0.25, 0.25)
        d = 0.46 + 0.32 * rng.random()
        h = 0.15 + 0.30 * rng.random() ** 1.25
        r = 0.050 + 0.060 * rng.random()
        tip = h * (0.36 + 0.12 * rng.random())
        tilt = 12 + 36 * rng.random()
        lean = math.degrees(a) + rng.uniform(-18, 18)
        shells.append(shard_shell(h, r, tip, 20.0 + i * 1.37, 0.20 + 0.1 * math.sin(i),
                                  rings=3, zbase=0.13, root_z=-0.105, tilt=tilt, lean=lean,
                                  px=d * math.cos(a), py=d * math.sin(a)))
        centers.append((d, a))
    shells.append(matrix_shell(centers, 5.0))
    return shells


def orient(verts, faces):
    vol = 0.0
    for f in faces:
        p0 = verts[f[0]]
        for k in range(1, len(f) - 1):
            p1 = verts[f[k]]
            p2 = verts[f[k + 1]]
            vol += (p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
                    + p0[1] * (p1[2] * p2[0] - p1[0] * p2[2])
                    + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0])) / 6.0
    if vol < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return verts, faces


def count_tris(faces):
    return sum(len(f) - 2 for f in faces)


def try_union(objs, solver='MANIFOLD'):
    """Boolean-union every shell object into one watertight crystal cluster."""
    base = objs[0]
    bpy.context.view_layer.update()
    for o in objs[1:]:
        md = base.modifiers.new("u", 'BOOLEAN')
        md.operation = 'UNION'
        md.solver = solver
        md.object = o
        bpy.context.view_layer.objects.active = base
        bpy.ops.object.modifier_apply(modifier=md.name)
        bpy.data.objects.remove(o, do_unlink=True)
    # fold sub-0.1 mm grazing slivers away, then triangulate what is left
    bm = bmesh.new()
    bm.from_mesh(base.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=8e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=6e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    # collapse the sub-2 mm edges the solver leaves where a crystal grazes the matrix surface;
    # every authored edge is >= 5 mm, so this only folds boolean fragments away.
    thresh = float(os.environ.get('M11_SHORT', '2.5e-3'))
    for _ in range(4):
        short = [e for e in bm.edges if e.calc_length() < thresh]
        if not short:
            break
        bmesh.ops.collapse(bm, edges=short, uvs=False)
        bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.dissolve_degenerate(bm, dist=5e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bm.to_mesh(base.data)
    bm.free()
    base.data.update()
    return base


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    union = os.environ.get("M11_UNION", "1") != "0"
    fresh()
    import_glb(SRC)
    root = bpy.data.objects["crystal"]
    ob = bpy.data.objects["crystal.001"]
    mat = ob.data.materials[0]
    mesh_name = ob.data.name
    old = ob.data

    shells = [orient(*sf) for sf in build()]
    allv = [v for sv, sf in shells for v in sv]
    params = fit_params(allv, T_MIN, T_MAX)
    shells = [([fit_apply(v, params) for v in sv], sf) for sv, sf in shells]
    print("CRYSTAL_SHELLS n=%d raw_tris=%d fit_scale=%s" % (
        len(shells), sum(count_tris(sf) for _, sf in shells), [round(x, 4) for x in params[1]]))

    if union:
        tmp = []
        for si, (sv, sf) in enumerate(shells):
            tme = bpy.data.meshes.new("_sh%d" % si)
            tme.from_pydata(sv, [], sf)
            tme.update()
            tme.validate(verbose=False)
            tme.shade_flat()
            tob = bpy.data.objects.new("_sh%d" % si, tme)
            bpy.context.collection.objects.link(tob)
            tmp.append(tob)
        bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.meshes.remove(old)
        base = try_union(tmp)
        base.name = "crystal.001"
        base.data.name = mesh_name
        base.parent = root
        base.matrix_local = Matrix.Identity(4)
        base.data.materials.clear()
        base.data.materials.append(mat)
        base.data.shade_flat()
        ob = base
    else:
        new_me = bpy.data.meshes.new(mesh_name + "__new")
        ob.data = new_me
        bpy.data.meshes.remove(old)
        new_me.name = mesh_name
        new_me.materials.append(mat)
        verts = [v for sv, sf in shells for v in sv]
        faces = []
        base_i = 0
        for sv, sf in shells:
            faces.extend(tuple(base_i + i for i in f) for f in sf)
            base_i += len(sv)
        new_me.from_pydata(verts, [], faces)
        new_me.update()
        new_me.validate(verbose=False)
        new_me.shade_flat()
        ob.data.update()

    export_glb([root], DST)
    bpy.context.view_layer.update()
    me = ob.data
    me.calc_loop_triangles()
    ars = sorted(((me.vertices[t.vertices[1]].co - me.vertices[t.vertices[0]].co).cross(
        me.vertices[t.vertices[2]].co - me.vertices[t.vertices[0]].co).length * 0.5) for t in me.loop_triangles)
    vs = [ob.matrix_world @ v.co for v in me.vertices]
    mn = [round(min(v[i] for v in vs), 4) for i in range(3)]
    mx = [round(max(v[i] for v in vs), 4) for i in range(3)]
    print("CRYSTAL_DONE %s tris=%d verts=%d amin=%.3e tiny<1e-6=%d bbox=%s..%s" % (
        DST, len(me.loop_triangles), len(me.vertices), ars[0], sum(1 for a in ars if a < 1e-6), mn, mx))


if __name__ == "__main__":
    main()
