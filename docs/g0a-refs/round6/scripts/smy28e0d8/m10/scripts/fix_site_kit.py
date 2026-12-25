"""WP-M8 fix for site_kit.glb (7 ground-furniture items cloned by name at runtime).
Input : public/assets/site_kit.glb   Output: out/site_kit.glb
Fixes:
  P0 cone  : traffic-cone body and tip were built upside-down (r1/r2 swapped: Ø0.065 base,
             Ø0.25 top with a 60 mm nub on the wide end).  Body now tapers 0.125 -> 0.030,
             tip continues 0.032 -> 0.022 for 3 mm into the body, retro bands rebuilt as
             tapered sleeves hugging the cone.
  P0 stake : delineator upright was inverted too (Ø0.060 at the base, Ø0.110 at the top) so
             the top retro band sat buried inside the post and the lower band floated 4 mm
             around it.  Upright now tapers 0.055 -> 0.030 (matching the 0.030 top cap), both
             bands are tapered sleeves 3.5 mm proud and the body is sunk 7 mm into its base.
  P0 mast  : the top mounting flange + 4 bolts floated 10 mm above the upper tube.
             Upper tube extended into the flange (world z 1.50 -> 1.52).
  P0 mast_tall: 4 top bolts floated 9.5 mm above the receiving flange (shanks now 52 mm,
             embedded 16.5 mm, tops unchanged at z=5.858); 4 base stiffener fins stood 90 mm
             out from the tube (orphan fins on the plate) — now welded from r=0.070 into the
             tube to r=0.225; the cable conduit floated 15.8 mm off the mast, its 4 clips
             were vertical eye-loops poking sideways instead of clamp bands, and it skewered
             the ladder hoops — conduit moved to r=0.130 (clears the Ø0.35 hoops by 6 mm),
             runs from the base plate (z=0.02) to a weatherhead (5.55), 4 horizontal clamp
             bands + 4 stand-off brackets tie it to the mast.
  P1 flood : rear heat-sink fin bank: 3 of 4 fins were buried inside the housing and the 4th
             floated 1.1 mm off the back — rebuilt as 5 real fins standing 4 mm into the back
             face, 30 mm proud, aligned with the -16 deg housing tilt.
  P1 544 zero-area triangles (bevel slivers) removed across cone_bands/cover/flood/cradle.
Run: PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
     .ultramath/smy28e0d8/m10/scripts/fix_site_kit.py -- <in.glb> <out.glb>
"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import rfix
from rfix import (rbox, cyl, cone, torus, join, apply_mods, smooth_angle, place,
                  swap_into, clamp_deg, edit_world_verts, TILE, TAU)

inp, outp = rfix.args()
rfix.load(inp)

# ───────────────────────────── cone ─────────────────────────────
# body: r(z) = 0.125 at z=0.03 -> 0.030 at z=0.39; sunk 6 mm into the base cone
br1 = 0.125 + (0.030 - 0.024) * (0.095 / 0.36)
base = cone('cone_base', 0.16, 0.145, 0.030, (0, 0, 0.015), verts=24, br=0.008)
skirt = rbox('cone_skirt', 0.30, 0.30, 0.014, (0, 0, 0.007), bevel_r=0.006, segs=2)
body = cone('cone_body', br1, 0.030, 0.366, (0, 0, 0.207), verts=28, br=0.010)
o = join(place([base, skirt, body], 'haz_orange', TILE['haz_orange']), 'cone_body')
swap_into(rfix.obj('cone_body'), o, 'haz_orange', clean=True)

def cone_r(z):
    return 0.125 - (z - 0.03) * (0.095 / 0.36)

band1 = cone('cone_band', cone_r(0.122) + 0.0038, cone_r(0.148) + 0.0038, 0.026,
             (0, 0, 0.135), verts=28, br=0.002)
collar = cone('cone_collar', cone_r(0.1875) + 0.006, cone_r(0.2425) + 0.006, 0.055,
              (0, 0, 0.215), verts=28, br=0.002)
o = join(place([band1, collar], 'haz_band', TILE['haz_band']), 'cone_bands')
swap_into(rfix.obj('cone_bands'), o, 'haz_band', clean=True)

tip = cone('cone_tip', 0.032, 0.022, 0.031, (0, 0, 0.4025), verts=20, br=0.005)
place([tip], 'dark_poly', TILE['dark_poly'])
swap_into(rfix.obj('cone_tip'), tip, 'dark_poly', clean=True)

# ───────────────────────────── hazard delineator (stake) ─────────────────────────────
sbase = rbox('stake_base', 0.21, 0.21, 0.035, (0, 0, 0.0175), bevel_r=0.014, segs=2)
sbody = cone('stake_body_c', 0.055, 0.030, 0.837, (0, 0, 0.4465), verts=20, br=0.010)
o = join(place([sbase, sbody], 'haz_orange', TILE['haz_orange']), 'stake_body')
swap_into(rfix.obj('stake_body'), o, 'haz_orange', clean=True)

def stake_r(z):
    return 0.055 - (z - 0.028) * (0.025 / 0.837)

sb = [cone('band', stake_r(0.3925) + 0.0035, stake_r(0.4475) + 0.0035, 0.055,
           (0, 0, 0.42), verts=20, br=0.002),
      cone('band', stake_r(0.5825) + 0.0035, stake_r(0.6375) + 0.0035, 0.055,
           (0, 0, 0.61), verts=20, br=0.002)]
o = join(place(sb, 'haz_band', TILE['haz_band']), 'stake_bands')
swap_into(rfix.obj('stake_bands'), o, 'haz_band', clean=True)

# ───────────────────────────── stub mast: extend upper tube into flange ─────────────────────────────
mast = rfix.obj('mast.001')
n = edit_world_verts(mast, lambda w: w + Vector((0, 0, 0.02)) if (w.z > 1.49 and w.z < 1.505) else None)
print("MAST_STRETCH_VERTS", n)

# ───────────────────────────── tall mast body ─────────────────────────────
plate = cyl('mt_plate', 0.28, 0.026, (0, 0, 0.013), verts=32, br=0.006)
stiff = [rbox('mt_stiff', 0.155, 0.30, 0.16,
              (0.1475 * math.cos(TAU * i / 4), 0.1475 * math.sin(TAU * i / 4), 0.10),
              bevel_r=0.006, segs=1, rot=(0, 0, TAU * i / 4)) for i in range(4)]
lower = cyl('mt_lower', 0.085, 2.90, (0, 0, 1.47), verts=26, br=0.008)
joint = cyl('mt_joint', 0.105, 0.22, (0, 0, 2.98), verts=26, br=0.008)
jb = [cyl('mt_jbolt', 0.016, 0.03, (0.112 * math.cos(TAU * i / 6), 0.112 * math.sin(TAU * i / 6), 2.98),
          verts=10, rot=(0, math.radians(90), 0)) for i in range(6)]
upper = cyl('mt_upper', 0.068, 2.72, (0, 0, 4.44), verts=24, br=0.006)
top = cyl('mt_cap', 0.105, 0.045, (0, 0, 5.80), verts=26, br=0.008)
tb = [cyl('mt_tbolt', 0.015, 0.052, (0.078 * math.cos(TAU * i / 4 + TAU / 8),
                                     0.078 * math.sin(TAU * i / 4 + TAU / 8), 5.832), verts=10)
      for i in range(4)]
parts = [plate] + stiff + [lower, joint, upper, top] + jb + tb
o = join(place(parts, 'tap_iron', TILE['tap_iron']), 'mast_tall')
swap_into(rfix.obj('mast_tall.001'), o, 'tap_iron', clean=True)

# ───────────────────────────── tall mast conduit + clips + brackets ─────────────────────────────
CX, CY = -0.120, 0.050
CR = math.hypot(CX, CY)            # 0.130: outer skin 0.158 < hoop inner 0.164
ua = (CX / CR, CY / CR)
ang = math.atan2(ua[1], ua[0])
conduit = cyl('mt_conduit', 0.028, 5.53, (CX, CY, 0.02 + 5.53 / 2), verts=14, br=0.004)
gland = cyl('mt_gland', 0.034, 0.045, (CX, CY, 5.530), verts=14, br=0.004)
parts = [conduit, gland]
for z in (1.15, 2.40, 3.65, 4.90):
    parts.append(torus('mt_clip', (CX, CY, z), (0, 0, 1), (1, 0, 0), 0.032, 0.008,
                       maj=16, mino=6))
    rm = 0.085 if z < 2.87 else 0.068
    r_in = rm - 0.012
    r_out = 0.116
    rc = (r_in + r_out) / 2
    parts.append(rbox('mt_bracket', r_out - r_in, 0.032, 0.024,
                      (ua[0] * rc, ua[1] * rc, z), bevel_r=0.004, segs=1, rot=(0, 0, ang)))
o = join(place(parts, 'dark_poly', TILE['dark_poly']), 'mast_conduit')
swap_into(rfix.obj('mast_conduit'), o, 'dark_poly', clean=True)

# ───────────────────────────── pad floodlight body + real rear fin bank ─────────────────────────────
stem = cyl('flood_stem', 0.045, 0.16, (0, 0, 0.08), verts=18, br=0.004)
yoke = [cyl('yoke_arm', 0.018, 0.10, (s * 0.115, 0, 0.20), verts=12) for s in (-1, 1)]
pivot = cyl('yoke_pivot', 0.024, 0.26, (0, 0, 0.245), verts=14, br=0.004,
            rot=(0, math.radians(90), 0))
tilt = math.radians(-16)
body = rbox('flood_body', 0.30, 0.13, 0.20, (0, 0, 0.245), bevel_r=0.018, segs=2,
            rot=(tilt, 0, 0))
# rear fins: local (x, y=-0.081, 0) relative to body centre, same -16 deg tilt
cy_, sy_ = math.cos(tilt), math.sin(tilt)
fins = []
for xi in (-0.10, -0.05, 0.0, 0.05, 0.10):
    ly, lz = -0.081, 0.0
    wy = cy_ * ly - sy_ * lz
    wz = sy_ * ly + cy_ * lz
    fins.append(rbox('fin', 0.012, 0.040, 0.150, (xi, wy, 0.245 + wz), bevel_r=0.004, segs=1,
                     rot=(tilt, 0, 0)))
parts = [stem] + yoke + [pivot, body] + fins
o = join(place(parts, 'tap_iron', TILE['tap_iron']), 'flood')
swap_into(rfix.obj('flood.001'), o, 'tap_iron', clean=True)

# ───────────────────────────── degenerate-sliver cleanup on untouched meshes ─────────────────────────────
for nm in ('cover.001', 'flood_frame', 'flood_lens', 'cradle_guide'):
    o = rfix.obj(nm)
    before = sum(len(p.vertices) - 2 for p in o.data.polygons)
    clamp_deg(o)
    after = sum(len(p.vertices) - 2 for p in o.data.polygons)
    print("CLEAN", nm, before, '->', after)

rfix.export_glb(outp)
print("SITE_FIX_DONE")
