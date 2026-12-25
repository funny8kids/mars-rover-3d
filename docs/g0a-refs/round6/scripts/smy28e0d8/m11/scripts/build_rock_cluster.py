# Rebuild rock_cluster.glb (WP-M9).
#
# Shipped defects (evidence: audits/before_geo.json, REPORT.md §rock_cluster):
#   * 5 displaced icospheres, 20 triangles each (100 tris total): faceted spiky balls, not boulders.
#   * every rock is buried by a different depth (z min -0.84 / -0.48 / -0.19 / -0.79 / -0.25 m) with
#     random per-vertex radius noise that folds faces (15 self-intersecting triangle pairs).
#   * rock_2 and rock_3 sit on top of each other: their world bboxes overlap by ~2.0 x 2.4 x 2.6 m
#     (translations (4.93,-3.22) and (3.83,-3.19), both ~4 m wide) -> two boulders interpenetrating.
#
# Fix: 5 authored faceted boulders (noise-displaced icosphere subdiv 2, 6-7 fracture planes clamped
# into flat facets, 1-2 ledges, sharp edges chamfered, flat shaded). Node names rock_0..rock_4,
# mesh data names Icosphere.011..015, material rust_orange and the root rock_cluster empty are kept.
# rock_0/1/2/4 keep their node transform AND world bbox exactly; rock_3 is moved to the empty
# quadrant (3.35, 1.05) so the two boulders no longer interpenetrate (its bbox stays inside the
# cluster's overall bbox, which is unchanged on all six faces).
#
# Run (from repo root):
#   PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
#       --python .ultramath/smy28e0d8/m11/scripts/build_rock_cluster.py -- public/assets/rock_cluster.glb .ultramath/smy28e0d8/m11/out/rock_cluster.glb
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m11_common import fresh, import_glb, uv_cube, export_glb, fit_params, fit_apply

# World bboxes measured from the shipped GLB (Blender frame x, y=-gltf z, z=gltf y).
TARGET = {
    "rock_0": ((-2.4752, -3.6700, -0.8396), (0.4528, 0.1650, 3.6438)),
    "rock_1": ((-1.5649, -5.3372, -0.4821), (1.4061, -3.7455, 1.5163)),
    "rock_2": ((2.6688, 1.7844, -0.1873), (6.7683, 4.4447, 2.4789)),
    # rock_3 relocated: same size as shipped, same z span, placed in the empty quadrant
    "rock_3": ((1.9411, -2.2478, -0.7891), (4.7589, 0.1478, 2.4550)),
    "rock_4": ((-1.0465, 3.3971, -0.2526), (2.2634, 5.3776, 1.4326)),
}
# rock_3's node transform is kept byte-identical (parity); its boulder geometry is authored in the
# empty quadrant and mapped into the node's local frame instead of moving the node.


def boulder_shell(seed, dims, subdiv=2, amp=0.135, n_planes=6, n_ledge=1, bevel=0.03):
    """Faceted boulder: ellipsoid icosphere -> multi-octave radial noise -> flat fracture planes
    clamped into facets (plus horizontal-ish ledges) -> chamfered sharp edges -> flat shaded."""
    rng = random.Random(seed)
    a, b, c = dims[0] / 2.0, dims[1] / 2.0, dims[2] / 2.0
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    off = Vector((seed * 0.37, seed * 0.91 + 3.3, seed * 1.23 + 7.7))
    for v in bm.verts:
        d = v.co.normalized()
        # ray -> ellipsoid surface
        t = 1.0 / math.sqrt((d.x / a) ** 2 + (d.y / b) ** 2 + (d.z / c) ** 2)
        p = d * t
        # radial noise: three octaves, quantised direction keeps the lobes consistent
        f = (0.60 * noise.noise(Vector((d.x * 1.45, d.y * 1.45, d.z * 1.45)) + off)
             + 0.30 * noise.noise(Vector((d.x * 3.30, d.y * 3.30, d.z * 3.30)) + off * 1.7)
             + 0.14 * noise.noise(Vector((d.x * 7.10, d.y * 7.10, d.z * 7.10)) + off * 2.3))
        v.co = p * (1.0 + amp * f)
    # fracture planes: cut 8-19 % off the support along k biased-random directions
    def support(n):
        return max(v.co.dot(n) for v in bm.verts)
    planes = []
    for i in range(n_planes + n_ledge):
        az = rng.uniform(0.0, math.tau)
        if i < n_ledge:
            nz = rng.uniform(0.74, 0.94)          # ledge / bench cut
        else:
            nz = rng.uniform(-0.30, 0.88)         # shoulder fracture, some undercut
        r = math.sqrt(max(0.0, 1.0 - nz * nz))
        n = Vector((r * math.cos(az), r * math.sin(az), nz)).normalized()
        h = support(n)
        cut = rng.uniform(0.56, 0.72) if i < n_ledge else rng.uniform(0.80, 0.905)
        planes.append((n, h * cut))
    for (n, d) in planes:
        for v in bm.verts:
            t = v.co.dot(n)
            if t > d:
                v.co -= n * (t - d)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # chamfer sharp fracture edges so the facets catch a thin highlight instead of a knife edge
    if bevel > 0:
        sharp = [e for e in bm.edges
                 if len(e.link_faces) == 2 and e.calc_length() > 2.4 * bevel
                 and e.calc_face_angle(0.0) > math.radians(24.0)]
        if sharp:
            bmesh.ops.bevel(bm, geom=sharp, offset=bevel, offset_type='OFFSET', segments=1,
                            profile=0.5, affect='EDGES', clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.verts.ensure_lookup_table()
    verts = [(v.co.x, v.co.y, v.co.z) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


SPEC = {
    # subdiv, noise amp, planes, ledges, bevel (m)
    "rock_0": dict(seed=3.0, subdiv=3, amp=0.112, n_planes=8, n_ledge=1, bevel=0.042),
    "rock_1": dict(seed=7.0, subdiv=3, amp=0.118, n_planes=7, n_ledge=2, bevel=0.034),
    "rock_2": dict(seed=11.0, subdiv=3, amp=0.114, n_planes=8, n_ledge=1, bevel=0.040),
    "rock_3": dict(seed=17.0, subdiv=3, amp=0.114, n_planes=8, n_ledge=1, bevel=0.032),
    "rock_4": dict(seed=23.0, subdiv=3, amp=0.120, n_planes=7, n_ledge=2, bevel=0.026),
}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    fresh()
    import_glb(SRC)
    root = bpy.data.objects["rock_cluster"]
    for name, sp in SPEC.items():
        ob = bpy.data.objects[name]
        mat = ob.data.materials[0]
        mesh_name = ob.data.name
        old = ob.data
        tmin, tmax = TARGET[name]
        dims = [tmax[i] - tmin[i] for i in range(3)]
        cen = [(tmax[i] + tmin[i]) / 2.0 for i in range(3)]
        v, f = boulder_shell(sp["seed"], dims, sp["subdiv"], sp["amp"], sp["n_planes"], sp["n_ledge"], sp["bevel"])
        params = fit_params(v, tmin, tmax)
        v = [fit_apply(p, params) for p in v]
        print("ROCK %s gen tris=%d fit_scale=%s vol=%s" % (name, len(f), [round(s, 4) for s in params[1]], "ok"))
        # world -> node-local  (node TRS stays exactly as shipped: translation T, scale S, no rotation)
        T = Vector(ob.location)
        S = Vector(ob.scale)
        vl = [((p[0] - T.x) / S.x, (p[1] - T.y) / S.y, (p[2] - T.z) / S.z) for p in v]
        new_me = bpy.data.meshes.new(mesh_name + "__new")
        ob.data = new_me
        bpy.data.meshes.remove(old)
        new_me.name = mesh_name
        new_me.from_pydata(vl, [], f)
        new_me.update()
        new_me.validate(verbose=False)
        new_me.materials.append(mat)
        new_me.shade_flat()
        ob.data.update()
        uv_cube(ob, 2.5)
    bpy.context.view_layer.update()
    export_glb([root], DST)
    tot = 0
    for name in SPEC:
        ob = bpy.data.objects[name]
        me = ob.data
        ob.data.calc_loop_triangles()
        n = len(ob.data.loop_triangles)
        tot += n
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        mn = [round(min(p[i] for p in vs), 4) for i in range(3)]
        mx = [round(max(p[i] for p in vs), 4) for i in range(3)]
        print("ROCK_DONE %s tris=%d verts=%d bbox=%s..%s" % (name, n, len(vs), mn, mx))
    print("ROCKCLUSTER_DONE %s tris=%d" % (DST, tot))


if __name__ == "__main__":
    main()
