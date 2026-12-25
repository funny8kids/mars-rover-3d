# Rebuild rim_rock.glb (WP-M9) — the six basalt clasts of the rim rampart / dune scatter kit.
#
# Shipped defects (evidence: audits/before_geo.json + REPORT.md §rim_rock):
#   tools/blender/build_rimrock.py::clast mutates its ring-station variable `u` INSIDE the per-direction
#   loop (`u *= 1.0 - amp*w`), so the inward "wobble" accumulates over the 112 directions instead of
#   being applied once per vertex: every inner ring spirals from its authored radius down to ~0 at the
#   far side of the circle. Measured on the shipped GLB: inner-ring radii 0.00..0.20 m (authored
#   0.18..0.90 * rho), 92-104 welded non-manifold edges, 122 welded degenerate triangles, 673
#   self-intersecting triangle pairs. The authored crown taper / fracture relief was evaluated on
#   the collapsed coordinates, so the rocks shipped as a flat plateau over a vertical wall.
#
# This script re-runs the authored construction correctly (same footprint discs, same 112-gon
# outline rho(theta), same per-archetype foot/shape/crest, same collision table in
# src/world/rim_rock.js: h, reachT, bulge_mm, gap_mm) and upgrades the clast:
#   * 8 inner rings with per-vertex (non-cumulative) inward wobble, floor-limited so rings cannot fold;
#   * crown profile + 3-octave relief + fracture planes (shoulder cuts + 1-2 low-rise benches);
#   * a grade ring + inward-tapered foot (weathered undercut) under the silhouette shoulder;
#   * closed manifold grid (0 boundary / 0 non-manifold / 0 degenerate / 0 self-intersection);
#   * UVs: cube projection at 3.2 m per repeat (same as shipped, measured), smooth-by-angle 44 deg.
#
# Run (from repo root):
#   PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background \
#       --python .ultramath/smy28e0d8/m11/scripts/build_rimrock.py -- public/assets/rim_rock.glb .ultramath/smy28e0d8/m11/out/rim_rock.glb
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m11_common import fresh, import_glb, uv_cube, export_glb

TAU = math.tau
N = 112
SINK = 0.18
TILE = 3.2

# The six archetypes exactly as authored in tools/blender/build_rimrock.py NODES (Blender frame:
# y is negative app z).  name, tall, cuts, seed, footprint discs (cx, cy, r), foot, shape, crest
NODES = [
    ("mega",   3.85, 7, 11, [(0.00, 0.00, 2.62), (1.62, -0.28, 1.78),
                             (-1.52, 0.72, 1.52), (0.30, 1.72, 1.32)], 0.30, 0.62, (0.18, -0.10)),
    ("block",  2.75, 6, 23, [(0.00, 0.00, 1.98), (1.18, -0.42, 1.30),
                             (-1.12, 0.62, 1.10)], 0.23, 0.45, (0.12, 0.08)),
    ("slab",   1.50, 5, 37, [(0.00, 0.00, 1.58), (0.92, 0.44, 1.02),
                             (-0.86, -0.48, 0.92)], 0.34, 0.30, (0.05, -0.05)),
    ("shard",  4.40, 8, 61, [(0.00, 0.00, 1.15), (0.98, 0.32, 0.80),
                             (-0.94, -0.28, 0.78)], 0.16, 0.85, (0.20, 0.12)),
    ("ledge",  1.15, 6, 83, [(0.00, 0.00, 1.75), (1.55, -0.35, 1.20),
                             (-1.45, 0.55, 1.15), (0.35, 1.60, 0.95)], 0.44, 0.25, (-0.10, 0.14)),
    ("cobble", 0.95, 5, 97, [(0.00, 0.00, 0.95), (0.58, -0.32, 0.62)], 0.11, 0.70, (0.16, -0.14)),
]
# src/world/rim_rock.js contract (read-only): h and footprint discs the collision is built from
JS_H = {"mega": 4.006, "block": 2.884, "slab": 1.557, "shard": 4.594, "ledge": 1.205, "cobble": 0.956}
JS_DISCS = {  # (cx, app-z, r) = (cx, -cy, r)
    "mega": [(0.0, -0.0, 2.62), (1.62, 0.28, 1.78), (-1.52, -0.72, 1.52), (0.3, -1.72, 1.32)],
    "block": [(0.0, -0.0, 1.98), (1.18, 0.42, 1.3), (-1.12, -0.62, 1.1)],
    "slab": [(0.0, -0.0, 1.58), (0.92, -0.44, 1.02), (-0.86, 0.48, 0.92)],
    "shard": [(0.0, -0.0, 1.15), (0.98, -0.32, 0.8), (-0.94, 0.28, 0.78)],
    "ledge": [(0.0, -0.0, 1.75), (1.55, 0.35, 1.2), (-1.45, -0.55, 1.15), (0.35, -1.6, 0.95)],
    "cobble": [(0.0, -0.0, 0.95), (0.58, 0.32, 0.62)],
}
BENCH = {"mega": 1, "block": 1, "slab": 2, "shard": 0, "ledge": 2, "cobble": 1}


def rho_of(discs):
    def rho(th):
        ca, sa = math.cos(th), math.sin(th)
        best = 0.0
        for cx, cy, r in discs:
            across = cx * sa - cy * ca
            d2 = r * r - across * across
            if d2 > 0.0:
                best = max(best, cx * ca + cy * sa + math.sqrt(d2))
        return best
    return rho


def crown(t, tall, foot, shape):
    return tall * (foot + (1.0 - foot) * (1.0 - t * t) ** shape)


def make_clast(name, tall, cuts, seed, discs, foot, shape, crest):
    rng = random.Random(seed)
    rho = rho_of(discs)
    prof = [rho(i * TAU / N) for i in range(N)]
    h_target = JS_H[name]
    n_bench = BENCH[name]

    # fracture planes: shoulder cuts (steep rising planes that shave a shoulder) + low-rise benches
    planes = []
    for k in range(cuts + 1 + n_bench):
        psi = rng.uniform(0.0, TAU)
        s0 = rho(psi)
        if k < n_bench:
            zc = tall * rng.uniform(0.42, 0.66)
            rise = rng.uniform(0.22, 0.40)
        else:
            zc = tall * rng.uniform(0.30, 0.84)
            rise = (tall * 1.34 - zc) / max(s0, 0.5) * rng.uniform(0.90, 1.18)
        planes.append((math.cos(psi), math.sin(psi), s0, zc, rise))

    def top(x, y, pr):
        t = min(1.0, math.hypot(x - crest[0] * pr, y - crest[1] * pr) / pr)
        z = crown(t, tall, foot, shape)
        z += noise.noise(Vector((x * 0.55, y * 0.55, 3.10))) * tall * 0.17
        z += noise.noise(Vector((x * 1.90, y * 1.90, 7.70))) * tall * 0.07
        z += noise.noise(Vector((x * 4.60, y * 4.60, 2.30 + seed))) * tall * 0.024
        for (nx, ny, s0, zc, rise) in planes:
            z = min(z, zc + (s0 - (x * nx + y * ny)) * rise)
        return max(z, tall * 0.10 - SINK)

    # radial stations: the shared table + per-clast jitter, then per-vertex inward wobble performed
    # ONCE per vertex (the shipped bug multiplied `u` cumulatively inside the i loop).
    BASE = tuple(float(x) for x in os.environ.get(
        "M11_RIM_BASE", "0.14,0.28,0.42,0.55,0.67,0.78,0.875,0.95").split(","))
    jit = 0.030 if len(BASE) > 6 else 0.045
    gap = 0.038 if len(BASE) > 6 else 0.055
    sta = sorted(min(0.95, max(0.06, b + rng.uniform(-jit, jit))) for b in BASE) + [1.0]
    # keep station separation wide enough for the wobble amplitude below
    for j in range(1, len(sta)):
        if sta[j] - sta[j - 1] < gap:
            sta[j] = min(0.975, sta[j - 1] + gap)
    sta[-1] = 1.0
    lat = []
    for j, u in enumerate(sta):
        lim = min(u - (sta[j - 1] if j else 0.0),
                  (sta[j + 1] if j + 1 < len(sta) else 1.0) - u)
        amp = 0.0 if u >= 1.0 else min(0.085, 0.45 * lim / u)
        ring = []
        for i in range(N):
            th = i * TAU / N
            pr = prof[i]
            w = 0.5 + 0.5 * noise.noise(Vector((math.cos(th) * 2.4, math.sin(th) * 2.4,
                                                seed + u * 4.7)))
            uu = u * (1.0 - amp * w)          # <- per vertex, not accumulated
            x, y = uu * pr * math.cos(th), uu * pr * math.sin(th)
            ring.append((x, y, top(x, y, pr)))
        lat.append(ring)
    apex = (0.0, 0.0, top(0.0, 0.0, prof[0]))

    # skirt: silhouette shoulder -> waist ring (weathered belly, undulating) -> grade ring ->
    # base ring below grade. All inward of the shoulder, so the support function (collision) is
    # untouched; the wall reads as a broken basalt flank instead of an extruded cylinder.
    shoulder = lat[-1]
    waist = []
    foot = []
    base = []
    for i, (x, y, z) in enumerate(shoulder):
        th = i * TAU / N
        kw = 0.958 - 0.020 * math.cos(3.0 * th + seed * 0.7) + 0.011 * math.sin(5.0 * th + seed)
        kf = 0.925 + 0.016 * math.sin(2.0 * th + seed * 1.7) + 0.010 * math.cos(4.0 * th + seed * 0.3)
        zw = -SINK + 0.62 * (z + SINK)
        zf = -SINK + 0.18 * (z + SINK)
        waist.append((x * kw, y * kw, zw))
        foot.append((x * kf, y * kf, zf))
        base.append((x * (0.858 + 0.005 * math.sin(seed * 1.31)), y * (0.858 + 0.005 * math.sin(seed * 1.31)), -SINK))
    rings = lat + [waist, foot, base]

    verts = [p for ring in rings for p in ring]
    verts.append(apex)
    # bottom cap: shallow concave cone whose centre is offset per clast and lifted 40 mm above the
    # base plane. A flat cap at z=-0.18 shared by all six kit clasts was thousands of coplanar
    # overlap pairs (m16 geo_coplanar_overlap) and an identical (0,0,-0.18) centre vertex welded
    # the six shells into one component + a non-manifold edge. The cap is 0.18 m under grade.
    ao = seed * 1.7
    verts.append((0.10 * prof[0] * math.cos(ao), 0.10 * prof[0] * math.sin(ao), -SINK + 0.04))
    ai = len(verts) - 2
    bi = len(verts) - 1
    faces = []
    def vid(r, i):
        return r * N + (i % N)
    nband = len(rings) - 1
    for r in range(nband):
        for i in range(N):
            faces.append((vid(r + 1, i), vid(r + 1, i + 1), vid(r, i + 1), vid(r, i)))
    for i in range(N):
        # shared ring edges must be traversed opposite to the grid band that owns them, or the
        # fan is wound inside-out against its neighbour (m16 gate: winding consistency 94.4% -> 100%)
        faces.append((ai, vid(0, i), vid(0, i + 1)))                    # apex fan (outward normal)
        faces.append((bi, vid(nband, i + 1), vid(nband, i)))            # bottom cap fan (faces down)
    # outward winding self-check: signed volume must be positive
    vol = 0.0
    for f in faces:
        p0 = verts[f[0]]
        for kk in range(1, len(f) - 1):
            p1, p2 = verts[f[kk]], verts[f[kk + 1]]
            vol += (p0[0] * (p1[1] * p2[2] - p1[2] * p2[1])
                    + p0[1] * (p1[2] * p2[0] - p1[0] * p2[2])
                    + p0[2] * (p1[0] * p2[1] - p1[1] * p2[0])) / 6.0
    if vol < 0:
        faces = [tuple(reversed(f)) for f in faces]

    # pin the max height to the collision table's h (z scaled about the base plane -SINK)
    zmax = max(v[2] for v in verts)
    k = (h_target + SINK) / (zmax + SINK)
    verts = [(v[0], v[1], -SINK + (v[2] + SINK) * k) for v in verts]
    return verts, faces, k


def verify_clast(name, verts, discs):
    """Same C3 proof as tools/blender/build_rimrock.py: support over 240 directions vs disc union."""
    NS = 240
    pts = [(v[0], v[1]) for v in verts]
    bulge = gap = 0.0
    for i in range(NS):
        a = i * TAU / NS
        ca, sa = math.cos(a), math.sin(a)
        p = max(x * ca + y * sa for x, y in pts)
        u = max(cx * ca + cy * sa + r for cx, cy, r in discs)
        bulge = max(bulge, u - p)
        gap = max(gap, p - u)
    reach = max(math.hypot(cx, cy) + r for cx, cy, r in discs)
    return round(bulge * 1000), round(gap * 1000), round(reach, 3)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    fresh()
    import_glb(SRC)
    root = bpy.data.objects["rim_rock_kit"]
    report = {}
    for (name, tall, cuts, seed, discs, foot, shape, crest) in NODES:
        # the JS contract and the builder table must agree before anything is built
        jd = JS_DISCS[name]
        assert len(jd) == len(discs)
        for (cx, cy, r), (jx, jz, jr) in zip(discs, jd):
            assert abs(cx - jx) < 1e-9 and abs(-cy - jz) < 1e-9 and abs(r - jr) < 1e-9, name
        ob = bpy.data.objects[name]
        mat = ob.data.materials[0]
        mesh_name = ob.data.name
        old = ob.data
        verts, faces, k = make_clast(name, tall, cuts, seed, discs, foot, shape, crest)
        new_me = bpy.data.meshes.new(mesh_name + "__new")
        ob.data = new_me
        bpy.data.meshes.remove(old)
        new_me.name = mesh_name
        new_me.from_pydata(verts, [], faces)
        new_me.update()
        new_me.validate(verbose=False)
        new_me.materials.append(mat)
        ob.data.update()
        # smooth-by-angle 44 deg (same operator the shipped builder called via rsbkit.mesh_obj)
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.shade_auto_smooth(angle=math.radians(44.0))
        uv_cube(ob, TILE)
        b_mm, g_mm, reach = verify_clast(name, verts, discs)
        h = max(v[2] for v in verts)
        report[name] = (h, b_mm, g_mm, reach, k, len(verts), len(faces))
        print("RIMROCK %-6s h=%.4f (rec %.3f) bulge=%dmm gap=%dmm reachT=%.3f zscale=%.5f verts=%d faces=%d" % (
            name, h, JS_H[name], b_mm, g_mm, reach, k, len(verts), len(faces)))
    bpy.context.view_layer.update()
    export_glb([root], DST)
    print("RIMROCK_DONE %s" % DST)


if __name__ == "__main__":
    main()
