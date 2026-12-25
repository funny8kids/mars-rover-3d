# WP-M4 greenhouse: fixes from the input GLB (all in builder/world Blender Z-up frame):
#  1. gable ends above the eave (z 2.12..vault) were OPEN with 8 floating 'gable_sill' cubes:
#     add glazed gable infill (5 strips per end), 4 continuation mullions, an arc curb and
#     delete the floating cubes.
#  2. the two seedling racks were solid boxes that swallowed 8 trays + 48 sprouts: hollow the
#     box into a post-and-rail frame with shelves/trays/sprouts visible, plus a back panel.
#  3. the 7th ridge cap duplicated the 6th bay (coplanar z-fight over 1.0 m; the caps do sit
#     on the ridge beam, 20 mm embed): reshape the duplicate into a 0.30 m end flashing.
#  4. condensate trough hung 60 mm below the ribs with no hangers: raise 60 mm + 5 straps.
#  5. 4 drip lines floated above the beds: hang each from the grow-light bar (5 wires/bed).
#  6. bed legs stopped 10 mm under the beds; bed side rails floated 64 mm above the bed top:
#     lengthen legs 40 mm into the bed, drop rails onto the bed edge.
#  7. 2 'cross' bars floated 470 mm short of both beds: rebuild as bed-to-bed braces.
#  8. 14 rib feet were jammed into the gutters: move 100 mm inboard onto the ribs.
# usage: blender --background --python fix_greenhouse.py -- <in.glb> <out.glb>
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import glbtool as G
import gm_edit as E

argv = sys.argv[sys.argv.index("--") + 1:]
G.reset_import(argv[0])
SH = Vector((-0.4366, 0.1514, 0.0702))          # world = builder + SH
def W(p): return (p[0] + SH.x, p[1] + SH.y, p[2] + SH.z)

body = G.obj("greenhouse_body")
glass = G.obj("greenhouse_glass")

def bb(c):   # builder bbox of comp
    return (c['mn'] - SH, c['mx'] - SH)

def near(a, b, tol): return abs(a - b) <= tol

# ---- 1. delete floating gable_sill cubes (8)
cubes = E.find_comps(body, lambda c: all((bb(c)[1][i] - bb(c)[0][i]) < 0.13 for i in range(3))
                     and all((bb(c)[1][i] - bb(c)[0][i]) > 0.09 for i in range(3))
                     and 0.05 < c['area'] < 0.075
                     and abs(abs(bb(c)[0][0] + bb(c)[1][0]) * 0.5 - 4.24) < 0.12)
print("GABLE_SILL_CUBES", len(cubes))
E.delete_comps(body, cubes)

# ---- 2. hollow racks
racks = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 0.90) < 0.01
                     and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.74) < 0.01
                     and abs(bb(c)[1][2] - 1.60) < 0.01 and abs(bb(c)[0][2]) < 0.01)
print("RACK_BOXES", len(racks))
E.delete_comps(body, racks)
rack_parts = []
for ry in (-1.87, 1.87):
    rx = -3.55
    for sx in (-1, 1):
        for sy in (-1, 1):
            rack_parts.append(G.box((rx + sx*0.425, ry + sy*0.335, 0.80), (0.055, 0.055, 1.60)))
    for zz in (0.05, 1.58):
        for sy in (-1, 1):
            rack_parts.append(G.box((rx, ry + sy*0.335, zz), (0.80, 0.05, 0.05)))
        for sx in (-1, 1):
            rack_parts.append(G.box((rx + sx*0.425, ry, zz), (0.05, 0.60, 0.05)))
    rack_parts.append(G.box((rx - 0.425, ry, 0.81), (0.022, 0.67, 1.50)))       # back panel (-x)

# ---- 7. delete the 2 floating cross bars (0.80 x 0.06 x 0.06 at z 0.63..0.69)
crosses = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 0.80) < 0.01
                       and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.06) < 0.01
                       and abs((bb(c)[1][2]-bb(c)[0][2]) - 0.06) < 0.01
                       and abs(bb(c)[0][2] - 0.63) < 0.02)
print("CROSS_BARS", len(crosses))
E.delete_comps(body, crosses)
cross_parts = []
for sy in (-1, 1):
    cross_parts.append(G.box((0.0, sy*1.87, 0.66), (0.07, 1.04, 0.06)))

# ---- 3. ridge caps: lower 6, reshape the duplicate 7th into an end flashing
caps = E.find_comps(body, lambda c: abs((bb(c)[1][2]-bb(c)[0][2]) - 0.055) < 0.01
                    and abs(bb(c)[0][2] - 3.91) < 0.01
                    and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.30) < 0.01)
print("RIDGE_CAPS", len(caps))
for c in caps:
    mn, mx = bb(c)
    if mx[0] > 4.45:      # the duplicate 7th cap spanning 3.17..4.53 -> end flashing 4.20..4.50
        x0, x1 = mn[0], mx[0]
        def remap(w, x0=x0, x1=x1):
            b = w - SH
            nx = 4.20 + (b.x - x0) / (x1 - x0) * 0.30
            return Vector((nx, b.y, b.z)) + SH
        E.move_verts(body, c['vids'], axis_map=remap)

# ---- 4. condensate trough: raise 60 mm and add 5 hanger straps
tr = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 7.40) < 0.02
                  and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.11) < 0.02
                  and abs(bb(c)[0][2] - 3.55) < 0.02)
print("TROUGH", len(tr))
for c in tr:
    E.move_verts(body, c['vids'], delta_world=Vector((0, 0, 0.06)))
hanger_parts = [G.box((x, 0.295, 3.73), (0.05, 0.19, 0.14)) for x in (-2.8, -1.4, 0.0, 1.4, 2.8)]

# ---- 5. drip line hangers (4 beds x 5 wires from the grow-light bar)
BEDY = (-2.72, -1.02, 1.02, 2.72)
drip_hangers = []
for by in BEDY:
    for x in (-3.0, -1.5, 0.0, 1.5, 3.0):
        vs, fs = G.tube([(x, by, 1.30), (x, by, 2.50)], 0.012, nseg=6)
        drip_hangers.append((vs, fs))

# ---- 6. bed legs: lengthen to 0.66; bed rails: drop onto the bed edge
legs = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 0.06) < 0.006
                    and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.06) < 0.006
                    and abs((bb(c)[1][2]-bb(c)[0][2]) - 0.62) < 0.006
                    and abs(bb(c)[0][2]) < 0.005)
print("BED_LEGS", len(legs))
for c in legs:
    mn, mx = bb(c)
    pv = Vector((0, 0, mn.z + SH.z))
    E.move_verts(body, c['vids'], scale_world=(1, 1, 0.66/0.62), pivot_world=pv)
rails = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 7.20) < 0.02
                     and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.052) < 0.01
                     and abs(bb(c)[0][2] - 0.99) < 0.02)
print("BED_RAILS", len(rails))
for c in rails:
    E.move_verts(body, c['vids'], delta_world=Vector((0, 0, -0.068)))

# ---- 9. trolley handle + screen float off the harvest trolley
tr_scr = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 0.02) < 0.006
                      and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.26) < 0.02
                      and abs((bb(c)[1][2]-bb(c)[0][2]) - 0.16) < 0.02
                      and abs(bb(c)[0][0] - 1.77) < 0.02)
print("TROLLEY_SCREEN", len(tr_scr))
for c in tr_scr:
    E.move_verts(body, c['vids'], delta_world=Vector((0.06, 0, 0)))

# ---- 8. rib feet 100 mm inboard (clamp the ribs, clear the gutters)
feet = E.find_comps(body, lambda c: abs((bb(c)[1][0]-bb(c)[0][0]) - 0.11) < 0.01
                    and abs((bb(c)[1][1]-bb(c)[0][1]) - 0.11) < 0.01
                    and abs((bb(c)[1][2]-bb(c)[0][2]) - 0.34) < 0.01
                    and abs(bb(c)[1][2] - 1.03) < 0.02)
print("RIB_FEET", len(feet))
for c in feet:
    mn, mx = bb(c)
    yc = 0.5 * (mn.y + mx.y)
    E.move_verts(body, c['vids'], delta_world=Vector((0, (-0.10 if yc > 0 else 0.10), 0)))

# ====================================================================== new geometry
# ---- 9 (cont). trolley handle uprights (handle bar sits 80 mm off the body with no brackets)
for sy in (-1, 1):
    vs, fs = G.tube([(1.72, sy*0.28, 0.72), (1.865, sy*0.28, 0.985)], 0.019, nseg=7)
    rack_parts.append((vs, fs))

# everything in these lists is authored in builder coords -> shift into world
new_body = [([W(p) for p in v], f, "alu_bright")
            for (v, f) in rack_parts + cross_parts + hanger_parts + drip_hangers]

# gable infill: glazing strips (glass_pane) + mullions + arc curb (alu_bright)
def arc_z(y):
    q = 1.0 - (y / 3.9) ** 2
    return 3.8 * math.sqrt(max(q, 0.0))

def arc_n(y):
    z = arc_z(y)
    ny = y / (3.9 ** 2); nz = z / (3.8 ** 2)
    l = math.hypot(ny, nz)
    return ny / l, nz / l

GABLE_X = 4.24
Z_EAVE = 2.10
Y_EDGE = 3.9 * math.sqrt(1.0 - (2.12 / 3.8) ** 2)     # 3.236
MULL = (-2.07, -0.69, 0.69, 2.07)
Y_STRIPS = [-Y_EDGE, -2.07, -0.69, 0.69, 2.07, Y_EDGE]
new_glass = []
for s in (-1, 1):
    xg = s * GABLE_X
    # --- glazing strips: 2 sub-quads each, slab thickness 0.028 along x (4 mm gap at mullions)
    for y0, y1 in zip(Y_STRIPS[:-1], Y_STRIPS[1:]):
        ya, yb = y0 + 0.004, y1 - 0.004
        ym = 0.5 * (ya + yb)
        ys = [ya, ym, yb]
        xa, xb = xg - 0.014, xg + 0.014
        vs = []
        for x in (xa, xb):
            for y in ys:
                vs.append(W((x, y, Z_EAVE)))
            for y in ys:
                vs.append(W((x, y, arc_z(y) + 0.030)))
        # 0..2 x0 bottom, 3..5 x0 top, 6..8 x1 bottom, 9..11 x1 top
        fs = []
        for k in range(2):
            fs.append((0+k, 1+k, 4+k, 3+k))        # x0 face
            fs.append((6+k, 9+k, 10+k, 7+k))       # x1 face
            fs.append((3+k, 4+k, 10+k, 9+k))       # top
            fs.append((0+k, 6+k, 7+k, 1+k))        # bottom
        fs.append((0, 3, 9, 6))                    # end y0
        fs.append((2, 8, 11, 5))                   # end y1
        vs, fs = G._orient(vs, fs)
        new_glass.append((vs, fs))
    # --- continuation mullions from the eave up to the arc
    for y in MULL:
        ztop = arc_z(y) + 0.05
        h = ztop - 2.115
        vs, fs = G.box(W((xg, y, 2.115 + h / 2)), (0.085, 0.075, h))
        new_body.append((vs, fs, "alu_bright"))
    # --- arc curb (rectangular section swept along the gable arc)
    npts = 14
    curb = []
    prof_v = []
    for k in range(npts + 1):
        y = -Y_EDGE + 2 * Y_EDGE * k / npts
        z = arc_z(y) + 0.02
        ny, nz = arc_n(y)
        for (dx, dn) in ((-0.05, -0.05), (0.05, -0.05), (0.05, 0.05), (-0.05, 0.05)):
            prof_v.append((xg + dx, y + ny * dn, z + nz * dn))
    vs = [W(p) for p in prof_v]
    fs = []
    for k in range(npts):
        a = k * 4; b = (k + 1) * 4
        for j in range(4):
            j2 = (j + 1) % 4
            fs.append((a + j, a + j2, b + j2, b + j))
    fs.append((0, 1, 2, 3))
    fs.append((npts*4 + 3, npts*4 + 2, npts*4 + 1, npts*4))
    vs, fs = G._orient(vs, fs)
    new_body.append((vs, fs, "alu_bright"))

G.add_geom(body, new_body, smooth_angle=None)
G.add_geom(glass, [(v, f, "glass_pane") for (v, f) in new_glass], smooth_angle=None)

G.export_glb(argv[1])
print("GREENHOUSE_FIXED", argv[1])
