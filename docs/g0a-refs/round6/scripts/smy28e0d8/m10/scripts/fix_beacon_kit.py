"""WP-M8 fix for beacon_kit.glb (masthead obstruction light).
Input : public/assets/beacon_kit.glb   Output: out/beacon_kit.glb
Fixes:
  P0 MISSING PART: the optical barrel (lens body) was destroyed by the original boolean — the
     cutter was 12 overlapping 300 mm bars through the axis, which left `lens` as two bare
     rings (top cap + base, 952 tris) floating 174 mm apart.  Barrel rebuilt as a 48-gon
     Ø0.300 cylinder 0.185 tall with 12 real 6 mm fresnel grooves cut by 12 disjoint cutters.
  P1 hood struts floated 11 mm in air around the missing barrel: they now start at z=0.375
     inside the barrel shoulder, and gain 4 machined mounting bosses on the lens.
  P1 heat-sink fins floated 11 mm off the sink core: fins now embed 8 mm into the core (outer
     radius unchanged 0.133) and are rotated 22.5 deg so the conduit arm leaves between fins
     instead of skewering one.
  P1 144 zero-area triangles in hood_struts (bevel-sliver faces) dissolved.
Run: PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python \
     .ultramath/smy28e0d8/m10/scripts/fix_beacon_kit.py -- <in.glb> <out.glb>
"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rfix
from rfix import (rbox, cyl, cone, torus, ball, join, apply_mods, smooth_angle, place,
                  swap_into, clamp_deg, TILE, TAU)
from rsbkit import bool_op

inp, outp = rfix.args()
rfix.load(inp)

# ───────────────────────────── lens (barrel + caps) ─────────────────────────────
bar = cyl('lens_body', 0.150, 0.185, (0, 0, 0.310), verts=48, br=0.020, bsegs=2)
apply_mods(bar)
cuts = []
for i in range(12):
    a = TAU * i / 12
    c = rbox('cut', 0.026, 0.0105, 0.130,
             (0.157 * math.cos(a), 0.157 * math.sin(a), 0.310), None,
             bevel_r=0.0, segs=1, rot=(0, 0, a))
    apply_mods(c)
    cuts.append(c)
cutter = join(cuts, 'lens_cuts')
bool_op(bar, cutter, 'DIFFERENCE')
smooth_angle(bar, 40)
bar.name = 'lens_body'

top = cyl('lens_cap', 0.120, 0.018, (0, 0, 0.408), verts=40, br=0.006)
bot = cyl('lens_base', 0.126, 0.018, (0, 0, 0.216), verts=40, br=0.006)
parts = place([bar, top, bot], 'beacon_lens')
for p in parts:
    apply_mods(p)
lens = join(parts, 'lens')
swap_into(rfix.obj('lens'), lens, 'beacon_lens', clean=True)

# ───────────────────────────── hood struts + bosses ─────────────────────────────
parts = []
for i in range(4):
    a = TAU * i / 4 + TAU / 8
    x, y = 0.140 * math.cos(a), 0.140 * math.sin(a)
    parts.append(cyl('strut', 0.0095, 0.1025, (x, y, 0.42625), verts=10, br=0.003))
    parts.append(cyl('boss', 0.0155, 0.018, (x, y, 0.407), verts=10, br=0.0025, bsegs=1))
parts = place(parts, 'tap_iron', TILE['tap_iron'])
for p in parts:
    apply_mods(p)
    clamp_deg(p)
struts = join(parts, 'hood_struts')
swap_into(rfix.obj('hood_struts'), struts, 'tap_iron', clean=True)

# ───────────────────────────── sink: core + 8 embedded fins ─────────────────────────────
core = cyl('sink_core', 0.108, 0.150, (0, 0, 0.135), verts=40, br=0.010)
parts = [core]
for i in range(8):
    a = TAU * i / 8 + TAU / 16          # half-pitch offset: the feed arm leaves between fins
    parts.append(rbox('fin', 0.033, 0.048, 0.132,
                      (0.1165 * math.cos(a), 0.1165 * math.sin(a), 0.138), None,
                      bevel_r=0.005, segs=2, rot=(0, 0, a)))
parts = place(parts, 'tap_iron', TILE['tap_iron'])
for p in parts:
    apply_mods(p)
sink = join(parts, 'sink')
swap_into(rfix.obj('sink'), sink, 'tap_iron', clean=True)

rfix.export_glb(outp)
print("BEACON_FIX_DONE")
