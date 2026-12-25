"""WP-M8 fix for barrier_kit.glb (post + bay).
Input : public/assets/barrier_kit.glb   Output: out/barrier_kit.glb
Fixes:
  P0 bay rail assembly floated 10 mm above the kerb (lower standoff foot at z=0.31 vs kerb top 0.30)
  P1 reflectors floated 2 mm off the post tube; saddle plates only coplanar-touched the tube
  P1 ribs crossed through each other at the post axis (coplanar overlap, hidden blocks)
  P1 kerb/chamfer: the 'chamfer' was a box pasted on the kerb corner with an intersection seam
  P1 assembly-level: bay kerb (2.24 m) ran 40 mm past the post centre, swallowed the post base
     plate/ribs and left the post tube poking 5 mm out of the beveled kerb end; the sealant
     'joint' bars sat inside the post tube.  Kerb is now 1.84 m (butts the Ø0.33 post footing
     pad at 5 mm), sealant bars sit on the kerb top near the ends, and the chamfer is a steel
     edge-protector angle bolted proud of a chamfered kerb facet.
  P2 cylindrical box ribs replaced with tapered welded gusset plates; upper standoffs reach
     down into the lower rail; saddle plates and reflectors embed into their host.
Run: PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
     .ultramath/smy28e0d8/m10/scripts/fix_barrier_kit.py -- <in.glb> <out.glb>
"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rfix
from rfix import rbox, cyl, prism, bevel_smooth, place, swap_into, material, TILE, TAU

inp, outp = rfix.args()
rfix.load(inp)

POST_TOP = 1.14
KERB_HALF = 0.92          # kerb y half-length (was 1.12)

def retex(o, matname, tile):
    return place([o], matname, tile)

# ───────────────────────────── post ─────────────────────────────
# P2: tapered welded gusset plates (was: 0.135 m box ribs that crossed the axis).
def gusset(name, k):
    # profile in (radial, z): foot on base plate (z=0.040), heel inside the tube (r=0.040),
    # vertical weld against the tube face (r=0.045) up to z=0.215, hypotenuse to the toe.
    poly = [(0.040, 0.040), (0.125, 0.040), (0.045, 0.215)]
    o = prism(name, poly, -0.008, 0.008)
    bevel_smooth(o, 0.0035, 1, 40)
    ang = {0: math.pi / 2, 1: 0.0, 2: -math.pi / 2, 3: math.pi}[k]
    o.rotation_euler = (0, 0, ang)
    o.location = (0, 0, 0.0)
    return o

for k in range(4):
    o = gusset('rib%d' % k, k)
    place([o], 'bar_soot', TILE['bar_soot'])
    swap_into(rfix.obj('rib%d' % k), o, 'bar_soot')

# P1: reflectors embedded 2 mm into the upper tube (outer face unchanged at |x|=0.062).
for nm, sx in (('reflector', -1), ('reflector.001', 1)):
    o = rbox(nm, 0.020, 0.062, 0.046, (sx * 0.052, 0, 0.80), None, bevel_r=0.005, segs=1)
    # flat emissive material: no texture, no UV (same as input)
    place([o], 'light_bar_reflector')
    swap_into(rfix.obj(nm), o, 'light_bar_reflector')

# P1: saddle plates 26 mm thick (inner face at y=0.037 embeds 8 mm into the 90 mm tube;
# outer face stays at 0.063 so the saddle bolts still pass through them).
for z in (0.62, 0.98):
    for sgn, tag in ((1, '1'), (-1, '-1')):
        nm = 'saddle_%.2f_%s' % (z, tag)
        o = rbox(nm, 0.128, 0.026, 0.17, (0, sgn * 0.050, z), None, bevel_r=0.007, segs=1)
        place([o], 'bar_soot', TILE['bar_soot'])
        swap_into(rfix.obj(nm), o, 'bar_soot')

# ───────────────────────────── bay ─────────────────────────────
# P1: kerb with an integrated 45-degree chamfer facet at the lane corner.
# Profile (x, z), CCW seen from -Y; the facet runs from (0.075, 0.300) to (0.170, 0.217).
KERB_POLY = [(-0.17, -0.14), (0.17, -0.14), (0.17, 0.217), (0.075, 0.300), (-0.17, 0.300)]
o = prism('kerb', KERB_POLY, -KERB_HALF, KERB_HALF)
bevel_smooth(o, 0.016, 2, 40)
place([o], 'bar_cast', TILE['bar_cast'])
swap_into(rfix.obj('kerb'), o, 'bar_cast')

# 'chamfer' becomes a real steel edge-protector strip seated on the chamfer facet
# (dark steel = existing bar_soot material; material set of the asset is unchanged).
A = (0.075, 0.300); B = (0.170, 0.217)
fx, fz = B[0] - A[0], B[1] - A[1]
flen = math.hypot(fx, fz)
nx, nz = -fz / flen, fx / flen          # outward normal (+x, +z)
Mx, Mz = (A[0] + B[0]) / 2, (A[1] + B[1]) / 2
T_STRIP, EMBED = 0.012, 0.002
cx, cz = Mx + nx * (T_STRIP / 2 - EMBED), Mz + nz * (T_STRIP / 2 - EMBED)
theta = math.atan2(-nz, nx)             # rotate local x onto the facet normal
o = rbox('chamfer', T_STRIP, 2 * KERB_HALF - 0.04, 0.130, (cx, 0, cz), None,
         bevel_r=0.004, segs=1, rot=(0, theta, 0))
place([o], 'bar_soot', TILE['bar_soot'])
swap_into(rfix.obj('chamfer'), o, 'bar_soot')

# P1: sealant joint bars move from inside the post tube to the kerb top near each end.
for nm, sy in (('joint1', 1), ('joint-1', -1)):
    o = rbox(nm, 0.27, 0.024, 0.026, (0, sy * 0.875, 0.288), None, bevel_r=0.006, segs=1)
    place([o], 'bar_soot', TILE['bar_soot'])
    swap_into(rfix.obj(nm), o, 'bar_soot')

# P0: lower standoffs now reach from inside the kerb (z=0.29) up into the lower rail (0.61).
for nm, sy in (('standoff', -1), ('standoff.001', 1)):
    o = rbox(nm, 0.048, 0.040, 0.32, (0, sy * 0.62, 0.45), None, bevel_r=0.010, segs=1)
    place([o], 'bar_soot', TILE['bar_soot'])
    swap_into(rfix.obj(nm), o, 'bar_soot')
# P2: upper standoffs drop to z=0.635 so both foot corners pass through the round lower rail.
for nm, sy in (('standoff.002', -1), ('standoff.003', 1)):
    o = rbox(nm, 0.048, 0.040, 0.335, (0, sy * 0.62, 0.8025), None, bevel_r=0.010, segs=1)
    place([o], 'bar_soot', TILE['bar_soot'])
    swap_into(rfix.obj(nm), o, 'bar_soot')

rfix.export_glb(outp)
print("BARRIER_FIX_DONE")
