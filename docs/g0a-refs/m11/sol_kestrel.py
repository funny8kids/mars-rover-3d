"""KS-2 Kestrel (红隼) — hero time-trial / recon buggy for RED STARBASE 3A (m4 Rig Lab).

Why this vehicle looks like this
--------------------------------
m4 §3.1 puts the KS-2 in the roster as the 计时赛·侦察 machine: 42 m/s top, 17.6 m/s²
launch, yaw 1.72 rad/s, 180 kg, grip .78, exactly four module slots (tyre/susp/batt/
light) and *no* cargo, winch, cabin, arm or dock.  The silhouette has to say
"light, fast, one seat, nothing to carry": a single-seat open-wheel hill-climb buggy —
falcon-beak nose with a front splitter, exposed A-arm suspension with outboard
coilovers, four tyres wrapped by arch fenders, a roll hoop behind a bucket seat, a
heat-exchanger battery pack on the rear deck, twin boost nozzles and a swept V-tail
(the kestrel's tail) whose tips land on the 1.50 m height limit.

Numbers are the m4 §3.2 table, not invention
--------------------------------------------
  body envelope   1.55 (W) x 2.60 (L) x 1.50 (H)   -> KS2_shell bbox, asserted at build
  wheelbase       1.90  -> axles at Blender y = -0.95 / +0.95
  track           1.70  -> wheel centres at x = +/-0.85
  wheel radius    0.46  (= RIDE, physics.js:12)     -> tyre tops out at z = 0.460
  highest point   <= 1.70 (with whip antenna)      -> antenna tip 1.62
  wheels          4     -> wheelpivot_0..3, shared KS2_wheel mesh (instanced, as T-8)

Everything sits on the same datum as sol_truck.py: metres, Blender Z up, nose toward
Blender -Y (glTF +Z), origin on the grade at the centre of the wheelbase, x to the
vehicle's right.  Materials are the `sol_*` names rover.js:246 recolours by livery
(ivory->body, orange->accent, plus cell/alloy/graphite/tyre and the T-8 lamp set).

Run (from the repo root, output redirected so public/assets is never touched):
  PYTHONHASHSEED=0 RSB_OUT=$PWD/out \
      .scratch/blender/squashfs-root/AppRun --background --python <this file>
"""
import json
import os
from collections import defaultdict
from functools import lru_cache
from math import atan2, cos, pi, radians, sin, sqrt, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("RSB_OUT") or (HERE / "out"))
OUT.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ───────────────────────────── materials (glTF-safe Principled) ─────────────────────────────
def coat(label, rgb, rough=.32, metal=.16, lum=0):
    mat = bpy.data.materials.get('sol_' + label)
    if mat:
        return mat
    mat = bpy.data.materials.new('sol_' + label)
    if not mat.node_tree:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF').inputs
    bsdf['Base Color'].default_value = (*rgb, 1)
    bsdf['Metallic'].default_value = metal
    bsdf['Roughness'].default_value = rough
    if lum:
        bsdf['Emission Color'].default_value = (*rgb, 1)
        bsdf['Emission Strength'].default_value = lum
    return mat


# Index-0 livery of the Kestrel: bone-white pearl body, rust-orange falcon markings.
ivory = coat('ivory', (.700, .660, .580), .30, .25)
flank = coat('orange', (.520, .105, .020), .30, .20)
metal = coat('alloy', (.430, .468, .486), .34, .72)
ink = coat('graphite', (.034, .045, .061), .36, .31)
cell = coat('cell', (.018, .055, .062), .34, .30)
seal = coat('seal', (.006, .010, .014), .67, .025)
tyre = coat('tyre', (.033, .038, .044), .83, .01)
glass = coat('glass', (.013, .039, .066), .16, .38)
head = coat('lamp', (.830, .966, 1.0), .20, .04, 2.2)
cyan = coat('link', (.066, .784, 1.0), .23, .025, 1.28)
tail = coat('brake', (1.0, .012, .003), .24, .03, 1.1)
amber = coat('nav', (1.0, .198, .006), .19, .09, 1.2)
power = coat('boost', (.043, .760, 1.0), .17, .10, 1.4)
stripe = coat('stripe', (.873, .816, .662), .49, .10)

# ───────────────────────────── geometry kit (same contract as sol_truck.py) ─────────────────────────────
def finish(bm, bevel, segments=1):
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges) + list(bm.verts), offset=bevel,
                        segments=segments, profile=.5, clamp_overlap=True)
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


@lru_cache(None)
def primitive(size, bevel, sides=0, seg=1):
    bm = bmesh.new()
    if sides:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=size[0],
                              radius2=size[1], depth=size[2])
    else:
        bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=Vector(size), verts=list(bm.verts))
    return finish(bm, bevel, seg)


def _bm_geo(bm):
    """Index a finished bmesh into (verts, faces) with outward normals."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.verts.index_update()
    verts = [v.co.copy() for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


def torus_geo(center, axis, R, r, maj=20, mino=6):
    a = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < .9 else Vector((1, 0, 0))
    u = ref.cross(a).normalized()
    v = a.cross(u).normalized()
    c = Vector(center)
    bm = bmesh.new()
    grid = []
    for i in range(maj):
        ang = tau * i / maj
        dirn = u * cos(ang) + v * sin(ang)
        ctr = c + dirn * R
        grid.append([bm.verts.new(ctr + dirn * (r * cos(tau * j / mino)) + a * (r * sin(tau * j / mino)))
                     for j in range(mino)])
    for i in range(maj):
        for j in range(mino):
            bm.faces.new((grid[i][j], grid[(i + 1) % maj][j],
                          grid[(i + 1) % maj][(j + 1) % mino], grid[i][(j + 1) % mino]))
    return _bm_geo(bm)


def lathe_x_geo(profile, seg=32, closed=False, center=(0, 0, 0)):
    """Revolve (x, r) profile points around the X axis. `closed` loops the profile
    (tyre section / rim barrel) instead of capping both ends."""
    c = Vector(center)
    bm = bmesh.new()
    rings = []
    for x, r in profile:
        rings.append([bm.verts.new(c + Vector((x, r * cos(tau * k / seg), r * sin(tau * k / seg))))
                      for k in range(seg)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for k in range(seg):
            bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return _bm_geo(bm)


def helix_geo(a, b, R, turns, tube_r, sides=5, per_turn=8):
    a, b = Vector(a), Vector(b)
    axis = b - a
    d = axis.normalized()
    ref = Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))
    u = ref.cross(d).normalized()
    v = d.cross(u).normalized()
    n = int(turns * per_turn)
    bm = bmesh.new()
    rings = []
    for i in range(n + 1):
        t = i / n
        ang = t * turns * tau
        dirn = u * cos(ang) + v * sin(ang)
        c = a + axis * t + dirn * R
        rings.append([bm.verts.new(c + dirn * (tube_r * cos(tau * j / sides)) + d * (tube_r * sin(tau * j / sides)))
                      for j in range(sides)])
    for i in range(n):
        for j in range(sides):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % sides],
                          rings[i + 1][(j + 1) % sides], rings[i + 1][j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return _bm_geo(bm)


def link(obj, xyz=(0, 0, 0)):
    scene.collection.objects.link(obj)
    obj.location = xyz
    return obj


class Parts:
    """Accumulates primitives per material into ONE mesh (one draw per material slot)."""

    def __init__(self):
        self.sections = defaultdict(lambda: ([], []))

    def geometry(self, shape, mat, loc=(0, 0, 0), rot=None):
        points, faces = self.sections[mat]
        vertices, polygons = shape
        n = len(points)
        if isinstance(rot, tuple):
            rot = Euler(rot).to_matrix()
        offset = Vector(loc)
        points.extend(offset + (rot @ v if rot is not None else v) for v in vertices)
        faces.extend(tuple(n + i for i in f) for f in polygons)

    def box(self, pos, dims, mat, bevel=.007, rot=None, seg=1):
        self.geometry(primitive(dims, bevel, seg=seg), mat, pos, rot)

    def bar(self, a, b, width, height, mat, bevel=.004):
        v = Vector(b) - Vector(a)
        self.box((Vector(a) + Vector(b)) * .5, (width, height, v.length), mat,
                 bevel, v.to_track_quat('Z', 'Y').to_matrix())

    def rod(self, a, b, r, mat, bevel=.002, sides=20, r2=None):
        v = Vector(b) - Vector(a)
        self.geometry(primitive((r, r2 or r, v.length), bevel, sides),
                      mat, (Vector(a) + Vector(b)) * .5, v.to_track_quat('Z', 'Y').to_matrix())

    def shell(self, rings, mat, bevel=.005):
        bm = bmesh.new()
        loops = [[bm.verts.new(Vector(p)) for p in row] for row in rings]
        bm.faces.new(loops[0])
        bm.faces.new(loops[-1][::-1])
        for a, b in zip(loops, loops[1:]):
            for i in range(len(a)):
                bm.faces.new([a[i - 1], a[i], b[i], b[i - 1]])
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        self.geometry(finish(bm, bevel), mat)

    def panel(self, pts, delta, mat, bevel=.004):
        self.shell([pts, [Vector(p) + Vector(delta) for p in pts]], mat, bevel)

    def make(self, name):
        geo = bpy.data.meshes.new(name)
        verts, faces, slots = [], [], []
        for i, (mat, (points, polys)) in enumerate(self.sections.items()):
            geo.materials.append(mat)
            off = len(verts)
            verts.extend(points)
            faces.extend(tuple(off + j for j in face) for face in polys)
            slots.extend([i] * len(polys))
        geo.from_pydata(verts, [], faces)
        geo.polygons.foreach_set('material_index', slots)
        geo.update()
        obj = link(bpy.data.objects.new(name, geo))
        for p in geo.polygons:
            p.use_smooth = True
        return obj


signs = (-1, 1)

# ───────────────────────────── m4 §3.2 hard numbers ─────────────────────────────
WHEEL_R = 0.46                 # RIDE, physics.js:12
TRACK = 1.70                   # wheel centres x = +/-0.85
WHEELBASE = 1.90               # axles y = -0.95 / +0.95
XA = TRACK / 2.0               # 0.85
YA_F, YA_R = -WHEELBASE / 2.0, WHEELBASE / 2.0
HALF_W, HALF_L, TOP_Z = 0.775, 1.30, 1.50     # 1.55 x 2.60 x 1.50

hull = Parts()     # KS2_shell — painted body envelope 1.55 x 2.60 x 1.50
chassis = Parts()  # KS2_chassis — suspension, fenders, antenna, hardware
wheel = Parts()    # KS2_wheel — one shared mesh, instanced 4x on the wheel pivots


def oct_sect(y, w, z0, z1, ch):
    """Octagonal cross-section in the x-z plane at station y (chamfers all four corners)."""
    return [(-w + ch, y, z0), (w - ch, y, z0), (w, y, z0 + ch), (w, y, z1 - ch),
            (w - ch, y, z1), (-w + ch, y, z1), (-w, y, z1 - ch), (-w, y, z0 + ch)]


def hw(y):
    """Half-width of the painted body at station y (nose loft / coaming / deck loft).
    Wishbone roots and brackets are clamped to this so nothing floats off the flank."""
    if y <= NOSE[-1][0]:
        ys = [p[0] for p in NOSE]; ws = [p[1] for p in NOSE]
    elif y < 0.44:
        return 0.4525
    else:
        ys = [p[0] for p in DECK]; ws = [p[1] for p in DECK]
    if y <= ys[0]:
        return ws[0]
    if y >= ys[-1]:
        return ws[-1]
    for i in range(len(ys) - 1):
        if ys[i] <= y <= ys[i + 1]:
            t = (y - ys[i]) / (ys[i + 1] - ys[i])
            return ws[i] + t * (ws[i + 1] - ws[i])
    return ws[-1]


def pod_sect(sx, y, xo, z0, z1, xi=0.455):
    """Six-point pod section: inboard wall at xi, chamfered outer box."""
    return [(sx * xi, y, z0 + .012), (sx * (xo - .045), y, z0), (sx * xo, y, z0 + .050),
            (sx * xo, y, z1 - .060), (sx * (xo - .055), y, z1), (sx * xi, y, z1)]


# ═════════════════════════════ 1. NOSE  ═════════════════════════════
NOSE = [(-1.300, 0.085, 0.270, 0.330, 0.020),
        (-1.240, 0.165, 0.215, 0.410, 0.032),
        (-1.080, 0.255, 0.170, 0.505, 0.046),
        (-0.870, 0.315, 0.145, 0.600, 0.056),
        (-0.640, 0.355, 0.140, 0.665, 0.058)]
hull.shell([oct_sect(*s) for s in NOSE], ivory, .008)

# front splitter + endplates + strakes
hull.box((0, -1.120, 0.078), (0.880, 0.360, 0.024), ink, .010)
for s in signs:
    hull.box((s * .445, -1.160, 0.100), (0.014, 0.280, 0.085), flank, .006)
    hull.box((s * .180, -1.170, 0.062), (0.014, 0.240, 0.050), ink, .004)
    # canards on the nose flank
    hull.box((s * .335, -0.990, 0.462), (0.120, 0.170, 0.014), flank, .005, (0, s * .20, 0))
    hull.box((s * .300, -0.900, 0.400), (0.070, 0.130, 0.012), flank, .004, (0, s * .30, 0))

# nose light bar + bezels + DRL blades on the flank
hull.box((0, -1.246, 0.362), (0.200, 0.016, 0.028), head, .004)
for s in signs:
    hull.box((s * .108, -1.244, 0.362), (0.022, 0.022, 0.044), seal, .005)
    hull.box((s * .245, -1.100, 0.418), (0.020, 0.115, 0.046), head, .004, (0, s * .15, -s * .40))

# cream number panel on the nose top + race number "2" (7-segment bars, no texture)
ALPHA = 0.427
PC = Vector((0.0, -0.980, 0.556))
hull.box(PC, (0.270, 0.212, 0.012), stripe, .006, (ALPHA, 0, 0))
CA, SA = cos(ALPHA), sin(ALPHA)


def digit_bar(u, v, du, dv, mat=hull, t=0.006):
    n = 0.008
    pos = (PC.x + u, PC.y + v * CA - n * SA, PC.z + v * SA + n * CA)
    mat.box(pos, (du, dv, t), ink, .002, (ALPHA, 0, 0))


for (u, v, du, dv) in ((0, .075, .110, .022), (.048, .037, .022, .086), (0, 0, .110, .022),
                       (-.048, -.037, .022, .086), (0, -.075, .110, .022)):
    digit_bar(u, v, du, dv)

# centre cream stripe over the cowl
hull.box((0, -0.755, 0.6375), (0.100, 0.215, 0.010), stripe, .004, (0.349, 0, 0))

# ═════════════════════════════ 2. TUB / COCKPIT  ═════════════════════════════
hull.box((0, -0.200, 0.125), (0.840, 2.120, 0.045), ink, .018)          # floor pan
hull.box((0, 0.050, 0.195), (0.460, 1.500, 0.105), cell, .022)          # battery spine
hull.box((0, -0.300, 0.098), (0.580, 1.300, 0.020), metal, .008)        # skid plate
for s in signs:
    hull.box((s * .435, -0.050, 0.230), (0.050, 1.300, 0.200), ink, .015)   # sill beam

hull.box((0, -0.560, 0.585), (0.700, 0.160, 0.145), ivory, .022)        # scuttle / dash
hull.box((0, -0.530, 0.664), (0.200, 0.050, 0.012), ink, .004)          # dash pod
hull.box((0, -0.532, 0.673), (0.150, 0.014, 0.006), cyan, .002)         # dash display
for s in signs:
    hull.box((s * .395, -0.200, 0.600), (0.115, 0.660, 0.140), ivory, .030, seg=2)  # coaming
    hull.rod((s * .395, -0.530, 0.665), (s * .395, 0.130, 0.665), 0.018, ivory, 0, 8)  # rolled rail
for s in signs:                                                          # cockpit edge pads
    hull.box((s * .352, -0.200, 0.676), (0.048, 0.500, 0.022), ink, .008)
hull.box((0, 0.160, 0.560), (0.780, 0.070, 0.360), ivory, .018)         # rear bulkhead
# headrest fairing hump
HUMP = [(0.190, 0.210, 0.600, 0.930, 0.060), (0.280, 0.180, 0.600, 0.955, 0.055),
        (0.380, 0.130, 0.600, 0.920, 0.045), (0.460, 0.060, 0.600, 0.850, 0.030)]
hull.shell([oct_sect(*s) for s in HUMP], ivory, .010)
hull.box((0, 0.182, 0.800), (0.240, 0.050, 0.170), ink, .018, (-0.15, 0, 0))   # head pad

# roll hoop + braces
for s in signs:
    hull.rod((s * .295, 0.215, 0.700), (s * .295, 0.215, 1.140), 0.021, metal, .003, 12)
    hull.rod((s * .270, 0.220, 1.120), (s * .200, 0.500, 0.800), 0.013, metal, 0, 10)
    hull.box((s * .295, 0.215, 0.700), (0.075, 0.075, 0.050), metal, .012)     # hoop foot
hull.rod((-.295, 0.215, 1.140), (.295, 0.215, 1.140), 0.021, metal, .003, 12)
for s in signs:   # corner gussets
    hull.box((s * .255, 0.215, 1.118), (0.090, 0.045, 0.045), flank, .012, (0, 0, s * .78))

# windscreen — curved glass wedge on the scuttle
WB = [(-.340 + .170 * i, -0.500 + 0.105 * (i - 2) ** 2 / 4.0, 0.645) for i in range(5)]
WT = [(-.300 + .150 * i, -0.468 + 0.105 * (i - 2) ** 2 / 4.0, 0.790) for i in range(5)]
WBack = [(p[0], p[1] + 0.010, p[2] - 0.008) for p in WB]
hull.shell([WB, WT, WBack], glass, .003)

# seat, harness, steering wheel, pedals
hull.box((0, -0.150, 0.200), (0.600, 0.620, 0.060), ink, .015)                 # floor pad
hull.box((0, -0.160, 0.255), (0.380, 0.440, 0.070), ink, .025, seg=2)          # cushion
hull.box((0, 0.118, 0.530), (0.380, 0.070, 0.520), ink, .022, (-0.30, 0, 0))   # backrest
for s in signs:
    hull.box((s * .200, -0.160, 0.300), (0.050, 0.400, 0.090), flank, .020)              # bolster
    hull.box((s * .200, 0.128, 0.520), (0.050, 0.090, 0.440), flank, .020, (-0.30, 0, 0))
    hull.bar((s * .090, 0.120, 0.790), (s * .090, -0.120, 0.300), 0.048, 0.010, flank, .004)
hull.rod((-.300, 0.155, 0.700), (.300, 0.155, 0.700), 0.014, metal, 0, 8)     # harness bar

SWC = Vector((0, -0.305, 0.715))
SWD = Vector((0, 0.86, 0.51)).normalized()          # steering-wheel axis (toward driver)
SWU = Vector((1, 0, 0))
SWV = SWD.cross(SWU)                                # down / forward in the wheel plane
hull.geometry(torus_geo(SWC, SWD, 0.125, 0.013, 18, 6), seal)
for ang in (0.0, pi, -pi / 2):
    dirn = SWU * cos(ang) + SWV * sin(ang)
    hull.rod(SWC + dirn * .035, SWC + dirn * .118, 0.010, metal, 0, 8)
hull.rod(SWC - SWD * .025, SWC + SWD * .028, 0.045, metal, .004, 14)     # hub
hull.box(SWC + SWD * .031, (0.070, 0.044, 0.010), cyan, .004, (1.036, 0, 0))   # hub display
hull.rod((0, -0.520, 0.600), SWC - SWD * .030, 0.016, ink, 0, 10)            # column
for i, x in enumerate((-.085, 0.0, .085)):                                     # pedals
    hull.box((x, -0.590, 0.315), (0.062, 0.018, 0.100), metal, .006, (0.35, 0, 0))
    hull.rod((x, -0.600, 0.345), (x, -0.612, 0.520), 0.008, ink, 0, 6)          # pedal stem
hull.box((0, -0.606, 0.528), (0.300, 0.045, 0.040), ink, .008)                 # pedal bracket

# wing mirrors
for s in signs:
    hull.rod((s * .420, -0.420, 0.665), (s * .520, -0.442, 0.752), 0.008, ink, 0, 8)
    hull.box((s * .530, -0.445, 0.770), (0.075, 0.110, 0.062), flank, .018, (0, 0, -s * .18))
    hull.box((s * .530, -0.388, 0.770), (0.058, 0.008, 0.046), glass, .004, (0, 0, -s * .18))

# ═════════════════════════════ 3. SIDE PODS  ═════════════════════════════
POD = [(-0.44, 0.520, 0.205, 0.435),
       (-0.30, 0.640, 0.160, 0.520),
       (-0.05, 0.773, 0.135, 0.585),
       (0.22, 0.773, 0.135, 0.580),
       (0.38, 0.660, 0.150, 0.505),
       (0.44, 0.560, 0.175, 0.445)]


def pod_top(y):
    ys = [p[0] for p in POD]; zs = [p[3] for p in POD]
    for i in range(len(ys) - 1):
        if ys[i] <= y <= ys[i + 1]:
            t = (y - ys[i]) / (ys[i + 1] - ys[i])
            return zs[i] + t * (zs[i + 1] - zs[i])
    return zs[-1]


for s in signs:
    hull.shell([pod_sect(s, *st) for st in POD], ivory, .010)
    # bridge from cockpit shoulder to the pod
    hull.box((s * .335, 0.300, 0.585), (0.250, 0.300, 0.110), ivory, .022)
    # intake mouth at the pod leading face
    hull.box((s * .520, -0.447, 0.315), (0.110, 0.022, 0.170), seal, .008)
    hull.box((s * .520, -0.456, 0.315), (0.085, 0.018, 0.140), ink, .006)
    # battery bay on the flat pod crown: cell plate + cooling fins + bolts
    hull.box((s * .630, 0.065, 0.583), (0.210, 0.250, 0.014), cell, .008)
    for i in range(4):
        hull.box((s * .630, -0.025 + .058 * i, 0.592), (0.150, 0.014, 0.008), ink, .003)
    for y in (-0.02, 0.06, 0.14):
        hull.rod((s * .742, y, pod_top(y) - .006), (s * .742, y, pod_top(y) + .008), 0.008, metal, .001, 6)
    # exit louvres stepping down the pod tail
    for i in range(5):
        y = 0.198 + .030 * i
        hull.box((s * .628, y, pod_top(y) + .004), (0.165, 0.022, 0.010), ink, .004, (0.42, 0, 0))
    # livery: accent band, cream pinstripe, cyan state strip
    hull.box((s * .770, 0.020, 0.500), (0.010, 0.620, 0.045), flank, .004)
    hull.box((s * .770, 0.020, 0.445), (0.008, 0.560, 0.010), stripe, .002)
    hull.box((s * .7705, 0.100, 0.385), (0.008, 0.200, 0.016), cyan, .002)
    # leading-edge fence on the pod intake lip
    hull.box((s * .512, -0.452, 0.320), (0.012, 0.030, 0.205), flank, .004)
    # pod under-floor strake + dark sill skirt along the lower outer edge
    hull.box((s * .720, 0.200, 0.142), (0.110, 0.300, 0.012), flank, .004)
    hull.box((s * .768, 0.060, 0.168), (0.014, 0.500, 0.055), ink, .005)

# ═════════════════════════════ 4. REAR DECK + TAIL  ═════════════════════════════
DECK = [(0.44, 0.600, 0.150, 0.560, 0.050),
        (0.60, 0.620, 0.135, 0.640, 0.055),
        (0.86, 0.600, 0.160, 0.660, 0.055),
        (1.08, 0.520, 0.210, 0.610, 0.050),
        (1.24, 0.430, 0.270, 0.540, 0.045)]
hull.shell([oct_sect(*s) for s in DECK], ivory, .008)

# heat-exchanger battery pack on the deck
hull.box((0, 0.800, 0.705), (0.620, 0.460, 0.100), cell, .022, seg=2)
for i in range(7):
    hull.box((0, 0.610 + .063 * i, 0.742), (0.640, 0.018, 0.055), ink, .004)
for s in signs:
    hull.box((s * .240, 0.800, 0.752), (0.045, 0.480, 0.012), metal, .004)
    hull.box((s * .240, 0.800, 0.756), (0.022, 0.060, 0.010), seal, .003)

for s in signs:                                                     # pack lid hinges
    hull.box((s * .262, 1.036, 0.700), (0.055, 0.030, 0.022), ink, .006)

# twin boost nozzles emerging from the tail face + clamp bands
for s in signs:
    nz = (s * .160, 0.390)
    chassis.rod((nz[0], 1.060, nz[1]), (nz[0], 1.290, nz[1]), 0.055, metal, 0, 16, r2=0.078)
    chassis.geometry(torus_geo((nz[0], 1.250, nz[1]), (0, 1, 0), 0.074, 0.008, 16, 5), ink)
    chassis.geometry(torus_geo((nz[0], 1.294, nz[1]), (0, 1, 0), 0.075, 0.008, 16, 5), seal)
    chassis.rod((nz[0], 1.287, nz[1]), (nz[0], 1.298, nz[1]), 0.066, power, 0, 16)
    chassis.box((nz[0], 1.100, nz[1] + 0.060), (0.046, 0.150, 0.014), ink, .006, (0.20, 0, 0))

# centre tail vent between the nozzles
hull.box((0, 1.246, 0.400), (0.100, 0.016, 0.115), ink, .006)
for k in range(4):
    hull.box((0, 1.254, 0.356 + .028 * k), (0.092, 0.010, 0.012), seal, .003)

# ducktail lip carrying the full-width brake blade (defines the 1.30 m tail plane)
hull.box((0, 1.262, 0.524), (0.600, 0.076, 0.016), ink, .006)
hull.box((0, 1.294, 0.526), (0.560, 0.012, 0.024), tail, .004)
for s in signs:
    hull.box((s * .300, 1.243, 0.420), (0.018, 0.012, 0.090), tail, .004)
    hull.box((s * .180, 1.293, 0.524), (0.040, 0.010, 0.020), tail, .003)

# diffuser ramp + fences + side walls
hull.shell([[(-.500, 0.860, 0.125), (.500, 0.860, 0.125), (.500, 0.860, 0.155), (-.500, 0.860, 0.155)],
            [(-.500, 1.080, 0.205), (.500, 1.080, 0.205), (.500, 1.080, 0.235), (-.500, 1.080, 0.235)],
            [(-.500, 1.300, 0.300), (.500, 1.300, 0.300), (.500, 1.300, 0.330), (-.500, 1.300, 0.330)]],
           ink, .006)
for x in (0.0, .14, -.14, .28, -.28):
    hull.box((x, 1.110, 0.190), (0.014, 0.380, 0.160), ink, .004)
for s in signs:
    hull.box((s * .500, 1.080, 0.215), (0.016, 0.440, 0.190), ink, .012)

# swept V-tail — the Kestrel's signature; tips sit exactly on the 1.50 m limit
FIN = [(0.360, 0.660, 0.600), (0.360, 1.200, 0.500), (0.500, 1.190, 1.470), (0.500, 1.000, 1.500)]
# cream band on the outer face (x(z) = 0.394 + 0.14 * (z - 0.5) on that plane)
BAND = [(0.467, 1.050, 1.000), (0.467, 1.185, 1.000), (0.484, 1.185, 1.120), (0.484, 1.050, 1.120)]
for s in signs:
    hull.panel([(s * x, y, z) for x, y, z in FIN], (s * 0.034, 0, 0), flank, .008)
    hull.panel([(s * x, y, z) for x, y, z in BAND], (s * 0.006, 0, 0), stripe, .003)
    hull.box((s * .420, 1.000, 0.605), (0.060, 0.320, 0.050), ink, .012)   # fin root fairing

# whip antenna — the 1.62 m top point (limit 1.70)
chassis.box((-0.320, 1.030, 0.640), (0.050, 0.070, 0.045), ink, .010)
chassis.rod((-0.320, 1.030, 0.640), (-0.372, 1.130, 1.620), 0.007, ink, 0, 6)
chassis.geometry(torus_geo((-0.372, 1.130, 1.620), (0, 0.15, 1), 0.012, 0.005, 8, 4), ink)

# ═════════════════════════════ 5. SUSPENSION  ═════════════════════════════
for s in signs:
    for front, ya in ((True, YA_F), (False, YA_R)):
        # upright + hub carrier
        chassis.box((s * .705, ya, 0.455), (0.045, 0.110, 0.300), metal, .015)
        chassis.box((s * .712, ya, 0.455), (0.050, 0.070, 0.090), ink, .012)
        # caliper
        chassis.box((s * .700, ya - 0.115, 0.520), (0.050, 0.085, 0.135), flank, .014, (0.5, 0, 0))
        # wishbones: inner roots clamped to the real body half-width at each station
        arms = []
        for sy in (-1, 1):
            yl, yu = ya + sy * .160, ya + sy * .140
            xl, xu = min(0.360, hw(yl) - .025), min(0.360, hw(yu) - .025)
            chassis.rod((s * xl, yl, 0.205), (s * .672, ya, 0.318), 0.016, metal, 0, 8)
            chassis.rod((s * xu, yu, 0.505), (s * .672, ya, 0.600), 0.013, metal, 0, 8)
            chassis.box((s * (xl + .012), yl, 0.205), (0.062, 0.078, 0.050), ink, .012)
            chassis.box((s * (xu + .012), yu, 0.505), (0.062, 0.078, 0.050), ink, .012)
            arms.append((xl, xu))
        # outboard coilover: damper + shaft + 6-turn coil spring, mounts on the lower arm
        lo = Vector((s * .615, ya, 0.305))
        if front:
            hi = Vector((s * .300, ya, 0.530))
            chassis.box((s * .270, ya, 0.535), (0.075, 0.100, 0.050), ink, .010)   # tower bracket
        else:
            hi = Vector((s * .500, ya, 0.610))
        chassis.rod(lo, lo.lerp(hi, 0.62), 0.017, ink, 0, 10)
        chassis.rod(lo.lerp(hi, 0.55), hi, 0.008, metal, 0, 8)
        chassis.geometry(helix_geo(lo.lerp(hi, .12), lo.lerp(hi, .88), 0.030, 6, 0.0075, 5, 8), metal)
        if front:
            # steering tie rod from the nose flank to the upright
            chassis.rod((s * .320, -0.800, 0.285), (s * .685, -0.905, 0.390), 0.009, metal, 0, 8)
        else:
            # pushrod to the deck shoulder + half shaft with CV boots
            chassis.rod((s * .615, 0.950, 0.312), (s * .405, 0.900, 0.600), 0.011, metal, 0, 8)
            chassis.rod((s * .300, 0.950, 0.420), (s * .672, 0.950, 0.440), 0.018, ink, 0, 10)
            chassis.rod((s * .400, 0.950, 0.425), (s * .470, 0.950, 0.428), 0.032, seal, 0, 10)
            chassis.rod((s * .590, 0.950, 0.436), (s * .660, 0.950, 0.440), 0.032, seal, 0, 10)

# ═════════════════════════════ 6. FENDERS  ═════════════════════════════
for s in signs:
    for front, ya in ((True, YA_F), (False, YA_R)):
        xin, xout = s * 0.700, s * 1.000
        rings = []
        for i in range(9):
            a = radians(25 + (155 - 25) * i / 8.0)
            ca, sa = cos(a), sin(a)
            r_in, r_out = 0.495, 0.525
            rings.append([(xin, ya + r_in * ca, WHEEL_R + r_in * sa),
                          (xout, ya + r_in * ca, WHEEL_R + r_in * sa),
                          (xout, ya + r_out * ca, WHEEL_R + r_out * sa),
                          (xin, ya + r_out * ca, WHEEL_R + r_out * sa)])
        chassis.shell(rings, ivory, .006)
        # fender stays: from the upright top (y +-0.045) out to the fender crown (r = 0.506)
        for sy in (-1, 1):
            chassis.rod((s * .704, ya + sy * .045, 0.595), (s * .714, ya + sy * .200, 0.925),
                        0.009, metal, 0, 6)
        # accent leading-edge tab, laid on the arch at a = 28 deg (radial = (0, cos a, sin a))
        a = radians(28)
        ta = a - pi / 2
        chassis.box((s * .850, ya + 0.525 * cos(a), WHEEL_R + 0.525 * sin(a) + .004),
                    (0.290, 0.075, 0.012), flank, .004, (ta, 0, 0))
        if front:   # amber side marker on the leading tab
            chassis.box((s * .870, ya + 0.525 * cos(a) + .022, WHEEL_R + 0.525 * sin(a) + .016),
                        (0.070, 0.026, 0.010), amber, .003, (ta, 0, 0))
        # 3 rivets on the outer lip
        for k in range(3):
            ak = radians(60 + 30 * k)
            chassis.rod((s * .995, ya + .512 * cos(ak), WHEEL_R + .512 * sin(ak)),
                        (s * 1.004, ya + .512 * cos(ak), WHEEL_R + .512 * sin(ak)), 0.008, metal, .001, 6)

# ═════════════════════════════ 7. WHEEL (one shared mesh, instanced 4x) ═════════════════════════════
HW = 0.125                                  # half tyre width -> 0.25 m section
TYRE = [(-HW, 0.380), (-HW, 0.424), (-0.112, 0.442), (-0.086, 0.450),
        (0.086, 0.450), (0.112, 0.442), (HW, 0.424), (HW, 0.380)]
wheel.geometry(lathe_x_geo(TYRE, 40, closed=True), tyre)
# tread blocks: two staggered rows, 20 per row, tops exactly at R = 0.460
NBLK = 20
for i in range(NBLK):
    a = tau * i / NBLK
    for s in (-1, 1):
        ab = a + (0.5 if s > 0 else 0.0) * tau / NBLK
        turn = Matrix.Rotation(ab, 3, 'X')
        wheel.box(turn @ Vector((s * .052, 0, 0.4473)), (.084, .070, .022), tyre, .006,
                  turn @ Matrix.Rotation(s * .22, 3, 'Z'))
        wheel.box(turn @ Vector((s * .096, 0, 0.430)), (.046, .062, .026), tyre, .006,
                  turn @ Matrix.Rotation(s * .45, 3, 'X'))
# sidewall bead rings
for s in (-1, 1):
    wheel.geometry(torus_geo((s * 0.1265, 0, 0), (1, 0, 0), 0.398, 0.006, 32, 5), seal)
# rim barrel + lip
wheel.geometry(lathe_x_geo([(-0.100, 0.300), (-0.100, 0.335), (-0.086, 0.346),
                            (0.086, 0.346), (0.100, 0.335), (0.100, 0.300)], 32, closed=True), metal)
# 10 spokes, dished outboard
for k in range(10):
    a = tau * k / 10
    turn = Matrix.Rotation(a, 3, 'X')
    wheel.box(turn @ Vector((0.088, 0, 0.200)), (0.028, 0.046, 0.240), metal, .008,
              turn)
# hub, centre nut, brake disc + hat
wheel.geometry(lathe_x_geo([(-0.040, 0.030), (-0.040, 0.090), (0.060, 0.090),
                            (0.132, 0.070), (0.132, 0.030)], 24, closed=False), metal)
wheel.geometry(torus_geo((0.132, 0, 0), (1, 0, 0), 0.050, 0.007, 20, 5), ink)
wheel.rod((0.130, 0, 0), (0.158, 0, 0), 0.036, metal, .004, 6)
wheel.geometry(lathe_x_geo([(-0.012, 0.100), (-0.012, 0.248), (0.012, 0.248), (0.012, 0.100)],
                           32, closed=True), ink)
wheel.geometry(lathe_x_geo([(0.012, 0.060), (0.012, 0.104), (0.090, 0.104), (0.090, 0.060)],
                           20, closed=True), metal)

# ───────────────────────────── assemble ─────────────────────────────
shell_obj = hull.make('KS2_shell')
chassis_obj = chassis.make('KS2_chassis')
wheel_mesh = wheel.make('KS2_wheel').data
bpy.data.objects.remove(bpy.data.objects['KS2_wheel'], do_unlink=True)

for i in range(4):
    s = -1 if i % 2 == 0 else 1
    ya = YA_F if i < 2 else YA_R
    pivot = link(bpy.data.objects.new(f'wheelpivot_{i}', None), (s * XA, ya, WHEEL_R))
    node = link(bpy.data.objects.new(f'KS2_tread_{i}', wheel_mesh))
    node.parent = pivot
    if s < 0:
        node.rotation_euler.z = pi

# ───────────────────────────── hardpoints (m4 §8.3, glTF Y-up -> Blender y = -z) ─────────────────────────────
# glTF (x, y, z) -> Blender (x, -z, y)
HARDPOINTS = {
    'hp_roof': (0.0, 1.55, -0.39),
    'hp_front': (0.0, 0.55, 1.35),
    'hp_rear': (0.0, 0.90, -1.35),
    'hp_bed': (0.0, 1.40, -0.78),
    'hp_sideL': (0.815, 0.95, -0.39),
    'hp_sideR': (-0.815, 0.95, -0.39),
    'hp_dock': (0.0, 1.56, -0.65),
    # KS-2 slot-specific mounts (the only 4 slots it owns: tyre/susp/batt/light)
    'hp_batt': (0.0, 0.770, -0.80),          # top of the deck heat-exchanger pack
    'hp_light': (0.0, 1.190, -0.215),        # light bar on top of the roll hoop
    'hp_susp_0': (-0.4575, 0.4175, 0.95),    # coilover mid-points
    'hp_susp_1': (0.4575, 0.4175, 0.95),
    'hp_susp_2': (-0.5575, 0.4575, -0.95),
    'hp_susp_3': (0.5575, 0.4575, -0.95),
}
for name, (gx, gy, gz) in HARDPOINTS.items():
    link(bpy.data.objects.new(name, None), (gx, -gz, gy))

scene.view_layers[0].update()

# ───────────────────────────── self-measurement + assertions ─────────────────────────────
def mesh_stats(obj):
    me = obj.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    verts = len(me.vertices)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return dict(tris=tris, verts=verts, emin=[min(xs), min(ys), min(zs)],
                emax=[max(xs), max(ys), max(zs)])


def bbox_of(obj):
    me = obj.data
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


smin, smax = bbox_of(shell_obj)
dims = [smax[i] - smin[i] for i in range(3)]
# nominal body envelope: width (x), length (y), height (z) -> 1.55 x 2.60 x 1.50
assert abs(dims[0] - 2 * HALF_W) < 0.004, ("shell width", dims[0])
assert abs(smin[1] + HALF_L) < 0.003 and abs(smax[1] - HALF_L) < 0.003, ("shell length", smin[1], smax[1])
assert abs(smax[2] - TOP_Z) < 0.004, ("shell top", smax[2])

def mat_tris(obj):
    me = obj.data
    out = {}
    for p in me.polygons:
        nm = me.materials[p.material_index].name if me.materials else '?'
        out[nm] = out.get(nm, 0) + (len(p.vertices) - 2)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


_ms = {o.name: mesh_stats(o) for o in (shell_obj, chassis_obj)}
stats = {
    'meshes': _ms,
    'mat_tris': {'KS2_shell': mat_tris(shell_obj), 'KS2_chassis': mat_tris(chassis_obj),
                 'KS2_wheel': mat_tris(bpy.data.objects['KS2_tread_0'])},
    'prim_slots': {o.name: len(o.data.materials) for o in (shell_obj, chassis_obj)},
    'wheel': mesh_stats(bpy.data.objects['KS2_tread_0']),
    'shell_bbox_min': smin, 'shell_bbox_max': smax, 'shell_dims_xyz': dims,
    'materials': sorted(m.name for m in bpy.data.materials),
}
w = stats['wheel']
stats['tris_unique_meshes'] = stats['meshes']['KS2_shell']['tris'] + stats['meshes']['KS2_chassis']['tris'] + w['tris']
stats['tris_in_scene_instanced'] = stats['meshes']['KS2_shell']['tris'] + stats['meshes']['KS2_chassis']['tris'] + 4 * w['tris']
stats['verts_unique_meshes'] = stats['meshes']['KS2_shell']['verts'] + stats['meshes']['KS2_chassis']['verts'] + w['verts']

path = OUT / 'sol_kestrel.glb'
bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True,
                          export_animations=False, export_texcoords=False)
stats['glb_bytes'] = path.stat().st_size
(OUT / 'kestrel_build_stats.json').write_text(json.dumps(stats, indent=1))
print('KS2_BUILD', json.dumps(stats))
print('KS-2', path, path.stat().st_size, 'bytes')
