"""Build the M-2 Mule heavy 6x6 cargo hauler (Rig Lab vehicle `m2`).

Coordinates: metres, Blender Z up, -Y is the nose (+Z after glTF export).
Wheelbase 3.20 m (axles y=-1.60, 0, +1.60), track 2.30 m (x=+-1.15),
body 2.20 x 5.40 x 2.10 m, roof antenna tip at 2.30 m, wheel radius 0.54 m
so the tyres sit exactly on z=0.

Run:
  PYTHONHASHSEED=0 RSB_OUT=$PWD/out \
    ../../../.scratch/blender/squashfs-root/AppRun --background --python build_sol_mule.py
  ... --python build_sol_mule.py -- --deployed    # working-pose variant

The static hull is one `M2_shell`; the crane is a real parent chain
(crane_turret -> crane_boom_pivot -> crane_jib_pivot -> crane_hook) and the
six wheels are one shared mesh hung from `wheelpivot_0..5`, matching the
runtime contract in src/vehicle/rover.js:204.
"""
from functools import lru_cache
from math import sin, cos, tau, radians
from collections import defaultdict
from pathlib import Path
import json
import os
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
POSE = "deployed" if "--deployed" in argv else "stowed"
HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get("RSB_OUT") or (HERE / "out"))
OUT.mkdir(parents=True, exist_ok=True)
FNAME = "sol_mule_deployed.glb" if POSE == "deployed" else "sol_mule.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'


# ────────────────────────────── materials ──────────────────────────────
def coat(label, rgb, rough=.32, metal=.16, lum=0):
    m = bpy.data.materials.new('sol_' + label)
    if not m.node_tree:
        m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF').inputs
    b['Base Color'].default_value = (*rgb, 1)
    b['Metallic'].default_value = metal
    b['Roughness'].default_value = rough
    if lum:
        b['Emission Color'].default_value = (*rgb, 1)
        b['Emission Strength'].default_value = lum
    return m


steel = coat('ivory', (.72, .70, .62), .32, .42)
flank = coat('orange', (.92, .22, .035), .34, .20)
metal = coat('alloy', (.43, .468, .486), .34, .72)
ink = coat('graphite', (.034, .045, .061), .36, .31)
bed = coat('cell', (.065, .093, .122), .48, .24)
seal = coat('seal', (.006, .010, .014), .67, .025)
tyre = coat('tyre', (.033, .038, .044), .83, .01)
glass = coat('glass', (.013, .039, .066), .16, .38)
lamp = coat('lamp', (.93, .96, 1.0), .20, .04, 2.2)
cyan = coat('link', (.066, .784, 1.0), .23, .025, 1.28)
brake = coat('brake', (1.0, .012, .003), .24, .03, 1.1)
amber = coat('nav', (1.0, .198, .006), .19, .09, 1.2)
burnt = coat('case', (.70, .245, .055), .46, .16)
stripe = coat('stripe', (.873, .816, .662), .49, .10)


# ────────────────────────────── batching kit ──────────────────────────────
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


def link(obj, xyz=(0, 0, 0)):
    scene.collection.objects.link(obj)
    obj.location = xyz
    return obj


class Parts:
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
                      mat, (Vector(a) + Vector(b)) * .5,
                      v.to_track_quat('Z', 'Y').to_matrix())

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

    def mesh(self, name):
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
        return geo

    def make(self, name, loc=(0, 0, 0)):
        return link(bpy.data.objects.new(name, self.mesh(name)), loc)


def cross(y, w, low, hi, wtop=None):
    t = wtop or w
    return [(-w, y, low), (w, y, low), (t, y, hi), (-t, y, hi)]


def rect(y, w, h):
    return [(-w, y, -h), (w, y, -h), (w, y, h), (-w, y, h)]


def mark(name, loc):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'PLAIN_AXES'
    o.empty_display_size = .18
    scene.collection.objects.link(o)
    o.location = loc
    return o


SIGNS = (-1, 1)
ZC = .54           # wheel centre height = tyre radius (tyres touch z=0)
WHEEL_X = 1.15     # track 2.30
AXLES = (-1.60, 0.0, 1.60)   # wheelbase 3.20

# ────────────────────────────── hull ──────────────────────────────
hull = Parts()
B, R, P, S, L = hull.box, hull.rod, hull.panel, hull.shell, hull.bar

# Ladder frame, skid, cross-members, three axle tubes + differentials.
B((0, 0, .78), (1.34, 4.96, .34), ink, .07, seg=2)
B((0, 0, .59), (1.74, 4.42, .085), seal, .03)
for y in (-2.08, -1.12, -.44, .44, 1.12, 2.08):
    B((0, y, .79), (1.96, .14, .17), ink, .02)
for y in AXLES:
    R((-.92, y, ZC), (.92, y, ZC), .112, ink, .018, 16)
    R((0, y - .18, ZC), (0, y + .18, ZC), .165, metal, .02, 12)
    B((0, y, .50), (.34, .40, .10), ink, .02)
    for s in SIGNS:
        B((s * .56, y, .62), (.16, .42, .08), metal, .018)
# Twin leaf packs and six external shocks + trailing links.
for s in SIGNS:
    B((s * .88, 0, .665), (.085, 1.36, .055), metal, .014)
    B((s * .88, 1.60, .665), (.085, 1.56, .055), metal, .014)
    for y in AXLES:
        B((s * .84, y, .875), (.14, .28, .10), metal, .02)
        R((s * .84, y + .22, .88), (s * 1.02, y + .06, .62), .042, flank, .008, 12)
        L((s * .86, y - .12, .83), (s * 1.05, y, .57), .055, .055, ink, .012)
# Under-bed equipment cases in the gaps between the three axles.
for s in SIGNS:
    for y in (-.80, .80):
        B((s * 1.005, y, .76), (.22, .40, .30), bed, .035)
        B((s * 1.12, y, .76), (.018, .30, .05), flank, .006)
        B((s * 1.115, y - .12, .84), (.02, .05, .08), metal, .008)
        B((s * 1.11, y + .13, .74), (.022, .022, .11), ink, .005)

# ── cab-over cab: lower tub, upper body, raked greenhouse ──
B((0, -1.69, .96), (1.80, 1.68, .34), ink, .06, seg=2)
B((0, -2.535, .98), (1.86, .09, .30), ink, .03)
S([cross(-2.56, .98, 1.10, 1.46, 1.00),
   cross(-2.40, 1.075, 1.08, 1.52, 1.095),
   cross(-1.60, 1.10, 1.06, 1.55, 1.10),
   cross(-.86, 1.075, 1.08, 1.55, 1.06)], steel, .012)
for s in SIGNS:
    B((s * 1.092, -1.68, 1.50), (.028, 1.44, .06), flank, .008)
    B((s * 1.103, -1.68, 1.20), (.016, 1.46, .04), ink, .006)
    for y in (-2.28, -1.60, -.94):
        B((s * 1.098, y, 1.29), (.02, .022, .40), seal, .004)
    B((s * 1.105, -1.42, 1.34), (.035, .16, .045), metal, .01)
    B((s * 1.115, -1.42, 1.34), (.016, .10, .02), ink, .004)
    # West-coast mirror: twin-arm stalk, rubber housing, rear-facing glass, amber marker.
    L((s * 1.02, -2.32, 1.61), (s * 1.19, -2.33, 1.66), .038, .032, ink, .006)
    L((s * 1.19, -2.33, 1.66), (s * 1.24, -2.34, 1.64), .030, .030, ink, .005)
    B((s * 1.255, -2.335, 1.63), (.08, .12, .28), ink, .022)
    B((s * 1.255, -2.268, 1.63), (.06, .012, .22), glass, .006)
    B((s * 1.26, -2.335, 1.485), (.05, .06, .035), amber, .008)
    B((s * 1.10, -1.64, .80), (.24, .62, .055), metal, .012)
    for y in (-1.90, -1.38):
        L((s * .96, y, .95), (s * 1.10, y, .80), .045, .045, ink, .008)
# Roof cap, ribs, roof lamp bar, beacons and twin whips.
S([cross(-2.10, .90, 2.00, 2.04, .885), cross(-.88, .90, 2.00, 2.035, .89)], steel, .012)
for x in (-.60, -.30, 0, .30, .60):
    B((x, -1.49, 2.055), (.045, .84, .014), metal, .005)
B((0, -1.94, 2.065), (1.46, .10, .035), ink, .012)
for x in (-.51, -.17, .17, .51):
    B((x, -1.95, 2.075), (.26, .085, .055), ink, .02)
    B((x, -2.00, 2.075), (.19, .018, .036), lamp, .008)
for s in SIGNS:
    R((s * .74, -1.94, 2.06), (s * .74, -1.94, 2.10), .038, amber, .008, 10)
# Antenna tips: the tallest point stays <= 2.30 m.
R((.72, -1.14, 2.03), (.72, -1.14, 2.282), .012, metal, .002, 6, .006)
B((.72, -1.14, 2.285), (.034, .034, .018), flank, .006)
R((-.78, -1.02, 2.03), (-.78, -1.02, 2.21), .010, ink, .002, 6, .005)
B((-.78, -1.02, 2.212), (.026, .026, .016), amber, .005)
# Beltline rim around the greenhouse base.
B((0, -2.42, 1.555), (1.99, .06, .05), ink, .012)
B((0, -.88, 1.555), (1.95, .06, .05), ink, .012)
for s in SIGNS:
    B((s * .985, -1.65, 1.555), (.045, 1.56, .05), ink, .012)
# Raked windscreen, centre divider, wipers, A/B/C pillars, side glass.
P([(-.965, -2.405, 1.585), (.965, -2.405, 1.585),
   (.875, -2.085, 2.005), (-.875, -2.085, 2.005)], (0, .035, .025), glass, .006)
L((0, -2.41, 1.58), (0, -2.09, 2.00), .055, .045, ink, .008)
for s in SIGNS:
    L((s * .985, -2.40, 1.57), (s * .895, -2.09, 2.02), .075, .06, steel, .012)
    L((s * .895, -2.09, 2.02), (s * .90, -.90, 2.02), .075, .055, steel, .012)
    P([(s * .997, -2.32, 1.585), (s * .997, -1.66, 1.585),
       (s * .93, -1.70, 1.99), (s * .93, -2.04, 1.99)], (-s * .032, 0, 0), glass, .005)
    P([(s * .99, -1.56, 1.585), (s * .99, -.96, 1.585),
       (s * .93, -.96, 1.99), (s * .93, -1.60, 1.99)], (-s * .032, 0, 0), glass, .005)
    L((s * .995, -1.61, 1.58), (s * .93, -1.65, 2.00), .075, .055, ink, .01)
    L((s * .985, -.90, 1.58), (s * .92, -.92, 2.00), .08, .06, steel, .01)
    L((s * .18, -2.41, 1.60), (s * .58, -2.33, 1.73), .022, .016, ink, .004)
# Rear cab wall + rear window.
B((0, -.86, 1.80), (1.84, .07, .44), steel, .02)
B((0, -.897, 1.86), (.86, .022, .26), glass, .01)
for s in SIGNS:
    B((s * .72, -.90, 1.80), (.07, .03, .42), ink, .012)

# ── nose: grille, headlights, bumper, winch, hooks ──
B((0, -2.583, 1.28), (1.24, .05, .40), seal, .02)
for i in range(5):
    B((0, -2.617, 1.14 + i * .07), (1.12, .022, .028), metal, .006)
B((0, -2.622, 1.42), (.26, .024, .085), flank, .012)
B((0, -2.622, 1.42), (.10, .020, .045), stripe, .006)
for s in SIGNS:
    B((s * .80, -2.575, 1.24), (.36, .065, .24), ink, .025)
    B((s * .80, -2.613, 1.24), (.29, .02, .17), lamp, .012)
    for dx in (-.09, .09):
        B((s * .80 + dx, -2.63, 1.24), (.02, .016, .21), metal, .004)
    B((s * .80, -2.63, 1.24), (.32, .016, .02), metal, .004)
    B((s * .985, -2.56, 1.42), (.06, .06, .07), amber, .015)
B((0, -2.625, .875), (2.02, .12, .22), steel, .035)
B((0, -2.625, .64), (2.14, .11, .22), ink, .04, seg=2)
B((0, -2.575, .50), (1.30, .20, .055), metal, .015)
for s in SIGNS:
    B((s * .20, -2.575, .64), (.05, .22, .20), metal, .015)
R((-.17, -2.592, .65), (.17, -2.592, .65), .085, seal, .012, 16)
R((.17, -2.592, .65), (.20, -2.592, .65), .105, flank, .012, 16)
R((-.20, -2.592, .65), (-.17, -2.592, .65), .105, flank, .012, 16)
R((-.21, -2.655, .565), (.21, -2.655, .565), .024, metal, .006, 10)
R((-.21, -2.655, .665), (.21, -2.655, .665), .024, metal, .006, 10)
for s in SIGNS:
    B((s * .86, -2.645, .585), (.10, .075, .13), flank, .02)
    R((s * .86, -2.655, .54), (s * .86, -2.655, .62), .030, metal, .006, 8)
    B((s * .62, -2.67, .64), (.16, .024, .075), lamp, .008)

# ── cargo bed: headboard, ribbed deck, drop-sides, tailgate, rear bumper ──
B((0, -.70, 1.42), (2.02, .08, .58), steel, .025)
for x in (-.72, -.24, .24, .72):
    B((x, -.748, 1.42), (.06, .025, .50), ink, .01)
B((0, -.70, 1.725), (2.04, .10, .05), metal, .012)
for s in SIGNS:
    B((s * .72, -.655, 1.725), (.16, .10, .085), ink, .015)
    B((s * .72, -.595, 1.725), (.11, .02, .05), lamp, .008)
B((0, .975, 1.075), (2.12, 3.17, .10), bed, .022)
for s in SIGNS:
    B((s * .94, .98, .985), (.10, 3.16, .10), ink, .02)
for i in range(18):
    y = -.47 + i * .175
    B((0, y, 1.133), (1.86, .055, .022), ink, .006)
for s in SIGNS:
    B((s * 1.06, .975, 1.13), (.085, 3.12, .12), steel, .02)
    B((s * 1.075, .975, 1.31), (.06, 3.14, .06), metal, .012)
    B((s * 1.108, .975, 1.195), (.012, 2.20, .045), flank, .004)
    for y in (-.48, .28, 1.02, 1.76, 2.46):
        B((s * 1.085, y, 1.215), (.08, .075, .30), ink, .012)
        B((s * 1.125, y, 1.215), (.012, .03, .03), metal, .005)
    for y in (-.20, .60, 1.40, 2.20):
        B((s * 1.105, y, 1.125), (.025, .12, .05), metal, .008)
    B((s * 1.105, -.36, 1.28), (.025, .10, .055), amber, .008)
    B((s * 1.105, 2.36, 1.28), (.025, .10, .055), amber, .008)
    # rear mud flaps
    B((s * WHEEL_X, 2.24, .36), (.40, .03, .44), seal, .01)
    B((s * WHEEL_X, 2.26, .18), (.36, .02, .06), flank, .004)
# Tailgate.
B((0, 2.555, 1.20), (2.09, .075, .30), steel, .025)
B((0, 2.555, 1.365), (2.10, .085, .045), metal, .012)
B((0, 2.595, 1.29), (1.96, .018, .055), flank, .006)
for x in (-.78, -.52, -.26, .26, .52, .78):
    B((x, 2.60, 1.17), (.05, .016, .16), ink, .004)
# Stencil "M2" built from stripe bars on the tailgate.
y_s = 2.606
B((-.17, y_s, 1.16), (.018, .014, .11), stripe, .003)
B((-.09, y_s, 1.16), (.018, .014, .11), stripe, .003)
B((-.16, y_s, 1.215), (.025, .014, .018), stripe, .003)
B((-.10, y_s, 1.215), (.025, .014, .018), stripe, .003)
B((-.13, y_s, 1.16), (.035, .014, .018), stripe, .003)
B((.03, y_s, 1.105), (.11, .014, .018), stripe, .003)
B((.07, y_s, 1.16), (.018, .014, .095), stripe, .003)
B((.03, y_s, 1.215), (.11, .014, .018), stripe, .003)
B((.03, y_s, 1.16), (.11, .014, .018), stripe, .003)
B((.03, y_s, 1.11), (.11, .014, .018), stripe, .003)
B((.13, y_s, 1.16), (.018, .014, .095), stripe, .003)
B((.17, y_s, 1.105), (.055, .014, .018), stripe, .003)
for s in SIGNS:
    B((s * .86, 2.60, 1.16), (.22, .045, .20), ink, .015)
    B((s * .86, 2.63, 1.185), (.16, .018, .09), brake, .008)
    B((s * .86, 2.63, 1.085), (.12, .018, .035), lamp, .005)
B((0, 2.645, .74), (2.10, .10, .20), ink, .035)
for i in range(-4, 5):
    B((i * .21, 2.688, .74), (.085, .02, .15), flank if i % 2 == 0 else ink, .005,
      (0, .45, 0))
B((0, 2.655, .60), (.28, .06, .10), metal, .015)
R((-.07, 2.665, .60), (.07, 2.665, .60), .026, seal, .006, 8)
for s in SIGNS:
    B((s * .72, 2.665, .60), (.28, .05, .06), metal, .012)

# ── six wheel-arch flares (front, middle, rear) ──
def fender(y0):
    for s in SIGNS:
        rings = []
        n = 7
        for i in range(n + 1):
            a = radians(14) + radians(152) * i / n
            ca, sa = cos(a), sin(a)
            r0, r1 = .585, .655
            rings.append([
                Vector((s * .925, y0 + r0 * ca, ZC + r0 * sa)),
                Vector((s * 1.36, y0 + r0 * ca, ZC + r0 * sa)),
                Vector((s * 1.36, y0 + r1 * ca, ZC + r1 * sa)),
                Vector((s * .925, y0 + r1 * ca, ZC + r1 * sa)),
            ])
        S(rings, ink, .006)
        B((s * 1.20, y0, ZC + .655 + .012), (.16, .18, .026), flank, .008)

for y0 in AXLES:
    fender(y0)

hull_obj = hull.make('M2_shell')

# ────────────────────────────── wheels ──────────────────────────────
def wheel_mesh():
    w = Parts()
    wb, wr = w.box, w.rod
    # Carcass, sidewalls, beadlock ring, rim dish and hub.  Only the carcass
    # carries a bevel; the thin rings are 20-sided to keep six wheel instances
    # inside the 42k-tri M-2 LOD0 envelope.
    wr((-.175, 0, 0), (.175, 0, 0), .425, seal, .028, 20)
    wr((.145, 0, 0), (.198, 0, 0), .398, tyre, 0, 20)
    wr((.160, 0, 0), (.205, 0, 0), .335, flank, 0, 20)
    wr((.190, 0, 0), (.212, 0, 0), .315, metal, 0, 20)
    wr((.200, 0, 0), (.226, 0, 0), .278, ink, 0, 16)
    wr((.218, 0, 0), (.230, 0, 0), .246, seal, 0, 16)
    # 10 chunky chevron tread stations (two halves each) + 5 shoulder lugs.
    N = 10
    for i in range(N):
        a = tau * i / N
        turn = Matrix.Rotation(a, 3, 'X')
        for s in (-1, 1):
            wb(turn @ Vector((s * .092, 0, .497)), (.182, .094, .088), tyre, .011,
               turn @ Matrix.Rotation(.29 * s, 3, 'Z'))
        if i % 2 == 0:
            wb(turn @ Vector((.165, 0, .455)), (.075, .065, .075), tyre, .010,
               turn @ Matrix.Rotation(.12, 3, 'Z'))
    # Six cast spokes over the dark backing.
    for j in range(6):
        a = j * tau / 6
        turn = Matrix.Rotation(a, 3, 'X')
        wb(turn @ Vector((.213, 0, .155)), (.024, .085, .235), metal, .006, turn)
    # Hub and two bolt circles.
    wr((.205, 0, 0), (.242, 0, 0), .128, flank, .012, 18)
    wr((.238, 0, 0), (.256, 0, 0), .095, metal, 0, 12)
    wr((.252, 0, 0), (.266, 0, 0), .048, ink, 0, 8)
    for j in range(6):
        a = j * tau / 6
        wr((.252, -.066 * sin(a), .066 * cos(a)),
           (.262, -.066 * sin(a), .066 * cos(a)), .014, metal, 0, 6)
    for j in range(6):
        a = j * tau / 6 + tau / 12
        wr((.204, -.335 * sin(a), .335 * cos(a)),
           (.220, -.335 * sin(a), .335 * cos(a)), .013, ink, 0, 6)
    return w.mesh('M2_wheel')


wheel_geo = wheel_mesh()
for i in range(6):
    side = -1 if i % 2 == 0 else 1
    row = i // 2 - 1
    piv = link(bpy.data.objects.new(f'wheelpivot_{i}', None),
               (side * WHEEL_X, row * 1.60, ZC))
    tread = link(bpy.data.objects.new(f'M2_tread_{i}', wheel_geo))
    tread.parent = piv
    if side < 0:
        tread.rotation_euler.z = 3.141592653589793

# ────────────────────────────── cargo pods (3) ──────────────────────────────
def pod_mesh():
    p = Parts()
    pb, pr = p.box, p.rod
    pb((0, 0, 0), (.96, .68, .46), burnt, .04, seg=2)
    pb((0, 0, .235), (.98, .70, .055), ink, .016)
    for x in (-.30, 0, .30):
        pb((x, 0, .275), (.075, .60, .03), metal, .008)
    for s in SIGNS:
        for sy in (-.30, .30):
            pb((s * .455, sy, 0), (.07, .07, .47), metal, .012)
            pb((s * .46, sy, .20), (.09, .09, .08), flank, .01)
        pb((s * .487, 0, -.12), (.012, .50, .08), flank, .003)
        pb((s * .49, 0, .06), (.024, .20, .06), metal, .008)
        for sy in (-.345, .345):
            pb((s * .20, sy, .11), (.11, .03, .13), ink, .01)
            pb((s * .20, sy * 1.04, .11), (.07, .018, .055), metal, .005)
    pb((0, -.345, .172), (.34, .018, .10), stripe, .004)
    for x in (-.24, .24):
        pb((x, 0, -.245), (.78, .06, .05), ink, .012)
    pr((.36, .20, .28), (.36, .20, .34), .035, metal, .008, 10)
    return p.mesh('M2_cargo_pod')


pod_geo = pod_mesh()
for i, yc in enumerate((.64, 1.42, 2.20)):
    o = link(bpy.data.objects.new(f'cargo_pod_{i}', pod_geo), (0, yc, 1.395))

# ────────────────────────────── knuckle-boom crane ──────────────────────────────
# Angles are in the Y-Z plane: boom elevation theta1, jib knuckle phi (relative).
if POSE == "deployed":
    THETA1, PHI, CABLE = radians(36.0), radians(-58.0), .55
else:
    # Stowed travel pose: boom level, jib folded back 170 deg (tip 10 deg above
    # horizontal so the hook block clears the 1.70 m cargo-pod lids) and the
    # whole crane stays below the 2.30 m antenna envelope.
    THETA1, PHI, CABLE = radians(0.0), radians(170.0), .02
L1, L2 = 2.00, 1.30

e_tur = mark('crane_turret', (0, -.28, 1.30))
e_boom = mark('crane_boom_pivot', (0, 0, 0))
e_boom.parent = e_tur
e_boom.location = (0, .26, .42)
e_boom.rotation_euler = (THETA1, 0, 0)
e_jib = mark('crane_jib_pivot', (0, 0, 0))
e_jib.parent = e_boom
e_jib.location = (0, L1, .22)
e_jib.rotation_euler = (PHI, 0, 0)
e_hook = mark('crane_hook', (0, 0, 0))
e_hook.parent = e_jib
e_hook.location = (0, L2, 0)
e_hook.rotation_euler = (-(THETA1 + PHI), 0, 0)

# Fixed pedestal + slew ring on the deck.
peds = Parts()
pb, pr = peds.box, peds.rod
pb((0, -.28, 1.145), (.86, .78, .06), metal, .015)
for sx in (-.34, .34):
    for sy in (-.60, .04):
        pr((sx, sy, 1.16), (sx, sy, 1.19), .022, ink, .004, 8)
pr((0, -.28, 1.18), (0, -.28, 1.28), .34, ink, .02, 24)
pr((0, -.28, 1.275), (0, -.28, 1.315), .30, flank, .012, 24)
peds.make('M2_crane_pedestal')

turret = Parts()
tb, tr = turret.box, turret.rod
tr((0, 0, 0), (0, 0, .06), .30, ink, .015, 24)
tb((0, -.04, .30), (.56, .66, .44), steel, .04, seg=2)
for s in SIGNS:
    tb((s * .292, -.04, .30), (.03, .54, .30), flank, .015)
    tb((s * .17, .22, .44), (.05, .34, .34), metal, .015)
tb((0, -.04, .53), (.60, .70, .045), metal, .012)
tb((0, -.34, .30), (.46, .20, .32), ink, .025)
tr((-.34, -.04, .26), (-.23, -.04, .26), .095, ink, .015, 16)
tr((.26, .10, .28), (.26, .28, .28), .10, seal, .015, 16)
tr((-.21, .26, .42), (.21, .26, .42), .055, ink, .01, 12)
for j in range(8):
    a = j * tau / 8
    tr((.27 * cos(a), .27 * sin(a), .06), (.27 * cos(a), .27 * sin(a), .085),
       .014, metal, 0, 6)
# Hydraulic ram matching this pose (body + rod from turret clevis to boom underside).
R1 = Matrix.Rotation(THETA1, 3, 'X')
P_world = Vector((0, -.02, 1.72)) + R1 @ Vector((0, .95, -.19))
A_local = Vector((0, .18, .16))
P_local = P_world - Vector((0, -.28, 1.30))
mid = A_local.lerp(P_local, .55)
tr(A_local, mid, .055, metal, .014, 14)
tr(mid, P_local, .034, metal, .006, 10)
tr((-.12, .18, .16), (.12, .18, .16), .045, ink, .008, 10)

boom = Parts()
bs, bb, br = boom.shell, boom.box, boom.rod
bs([rect(0, .16, .17), rect(.50, .155, .16), rect(1.35, .13, .135), rect(2.0, .10, .105)],
   steel, .012)
for s in SIGNS:
    bb((s * .158, .52, .01), (.022, .86, .22), flank, .01)
    bb((s * .18, .16, 0), (.038, .30, .28), metal, .012)
    bb((s * .13, 1.97, .11), (.04, .28, .26), metal, .012)
    bb((s * .105, 1.06, .0), (.03, .22, .18), ink, .008)
br((-.22, 0, 0), (.22, 0, 0), .06, ink, .012, 14)
br((-.18, 2.0, .22), (.18, 2.0, .22), .045, ink, .008, 12)
bb((0, .55, .162), (.24, .34, .022), flank, .006)

jib = Parts()
js, jb, jr = jib.shell, jib.box, jib.rod
js([rect(0, .125, .13), rect(.55, .115, .12), rect(.95, .10, .105)], steel, .010)
js([rect(.92, .135, .14), rect(1.00, .135, .14)], flank, .010)
js([rect(1.0, .075, .08), rect(1.30, .062, .068)], metal, .008)
for s in SIGNS:
    jb((s * .09, 1.18, 0), (.038, .24, .25), metal, .012)
    jb((s * .108, .45, .095), (.022, .50, .028), flank, .006)
jr((-.17, 0, 0), (.17, 0, 0), .05, ink, .01, 12)
jr((-.12, 1.25, 0), (.12, 1.25, 0), .105, metal, .012, 16)
jr((-.145, 1.25, 0), (.145, 1.25, 0), .038, ink, .006, 10)

hook = Parts()
hb, hr = hook.box, hook.rod
hr((0, 0, 0), (0, 0, -CABLE), .017, ink, .002, 8)
hb((0, 0, -CABLE - .08), (.15, .11, .16), flank, .025)
hb((0, 0, -CABLE - .005), (.06, .08, .06), metal, .012)
hr((0, -.02, -CABLE - .16), (0, -.06, -CABLE - .30), .026, metal, .006, 10)
hr((0, -.06, -CABLE - .30), (0, 0, -CABLE - .36), .026, metal, .006, 10)
hr((0, 0, -CABLE - .36), (0, .06, -CABLE - .32), .026, metal, .006, 10)
hr((0, .06, -CABLE - .32), (0, .06, -CABLE - .23), .026, metal, .006, 10)
hb((0, .035, -CABLE - .275), (.02, .075, .018), ink, .004)

o_tur = turret.make('M2_crane_turret')
o_tur.parent = e_tur
o_boom = boom.make('M2_crane_boom')
o_boom.parent = e_boom
o_jib = jib.make('M2_crane_jib')
o_jib.parent = e_jib
o_hook = hook.make('M2_crane_hook')
o_hook.parent = e_hook

# ────────────────────────────── hardpoints (9 slots + 7 §8.3 anchors) ──────────────────────────────
HP = {
    'hp_roof': (0, -1.30, 2.11), 'hp_front': (0, -2.70, .55), 'hp_rear': (0, 2.70, .90),
    'hp_bed': (0, 1.62, 1.13), 'hp_sideL': (-1.14, .81, .95), 'hp_sideR': (1.14, .81, .95),
    'hp_dock': (0, 1.35, 2.16),
    'hp_slot_tyre': (WHEEL_X, -1.60, ZC), 'hp_slot_susp': (.88, .80, .68),
    'hp_slot_batt': (0, 0, .78), 'hp_slot_light': (0, -1.30, 2.11),
    'hp_slot_winch': (0, -2.64, .64),
    'hp_slot_cargo0': (0, .64, 1.13), 'hp_slot_cargo1': (0, 1.42, 1.13),
    'hp_slot_cargo2': (0, 2.20, 1.13), 'hp_slot_cabin': (0, -1.68, 1.30),
}
for n, loc in HP.items():
    mark(n, loc)

scene.view_layers[0].update()

# ────────────────────────────── stats + export ──────────────────────────────
mesh_objs = [o for o in scene.objects if o.type == 'MESH']
uniq_meshes = {o.data.name: o.data for o in mesh_objs}
tris_inst = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
tris_uniq = sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in uniq_meshes.values())
verts_inst = sum(len(o.data.vertices) for o in mesh_objs)
verts_uniq = sum(len(m.vertices) for m in uniq_meshes.values())
mn = Vector((1e9,) * 3)
mx = Vector((-1e9,) * 3)
for o in mesh_objs:
    mw = o.matrix_world
    for v in o.data.vertices:
        w = mw @ v.co
        for i in range(3):
            mn[i] = min(mn[i], w[i])
            mx[i] = max(mx[i], w[i])
mats = sorted({m.name for o in mesh_objs for m in o.data.materials if m})
dest = OUT / FNAME
bpy.ops.export_scene.gltf(filepath=str(dest), export_format='GLB', export_yup=True,
                          export_animations=False, export_texcoords=False)
size = dest.stat().st_size
info = {
    'file': str(dest), 'pose': POSE, 'bytes': size,
    'tris_mesh_defs': tris_uniq, 'tris_instanced': tris_inst,
    'verts_mesh_defs': verts_uniq, 'verts_instanced': verts_inst,
    'mesh_objects': len(mesh_objs), 'unique_meshes': len(uniq_meshes),
    'materials': mats, 'bbox_blender': {'min': [round(v, 4) for v in mn],
                                        'max': [round(v, 4) for v in mx],
                                        'dims': [round(mx[i] - mn[i], 4) for i in range(3)]},
    'nodes': sorted(o.name for o in scene.objects),
    'pose_params': {'theta1_deg': round(THETA1 * 180 / 3.141592653589793, 3),
                    'phi_deg': round(PHI * 180 / 3.141592653589793, 3),
                    'cable_m': CABLE, 'L1_m': L1, 'L2_m': L2},
    'wheelpivots': {f'wheelpivot_{i}': [round(v, 4) for v in
                                        ((1.15 if i % 2 else -1.15), (i // 2 - 1) * 1.60, ZC)]
                    for i in range(6)},
    'hardpoints': HP,
}
(OUT / (dest.stem + '_build.json')).write_text(json.dumps(info, indent=1))
print('MULE_BUILD', POSE, dest, size)
print('MULE_STATS tris_mesh_defs=%d tris_instanced=%d verts_defs=%d verts_inst=%d mats=%d bbox=%s'
      % (tris_uniq, tris_inst, verts_uniq, verts_inst, len(mats),
         info['bbox_blender']['dims']))
print('MULE_BBOX', info['bbox_blender'])
print('MULE_NODES', len(scene.objects))
