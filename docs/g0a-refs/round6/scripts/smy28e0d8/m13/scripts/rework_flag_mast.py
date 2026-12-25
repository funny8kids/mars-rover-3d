# WP-M11 rework: flag_mast — close the section/flange gaps, seat the finial, attach the crank
# grip and cleat horns, rebuild the two bevel-collapsed cylinders cleanly.
# Node names / TRS / materials unchanged.
# Run: blender --background --python scripts/rework_flag_mast.py -- <in.glb> <out.glb>
import bpy, bmesh, math, os, sys
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rework_lib import load_glb, export_glb, get_obj, cone, write_bm, shift_local

argv = sys.argv[sys.argv.index("--") + 1:]
GLB_IN, GLB_OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
load_glb(GLB_IN)

# ── 1. mast sections: extend ends so they pass through the flange collars (was 14 mm gaps
#       both sides of both flanges → flange rings floated between the tubes) ─────────────────
# section0: 0.30..2.62 (r .150->.140) -> top 2.66
r_top = 0.140 - 0.04 * (0.150 - 0.140) / (2.62 - 0.30)
bm = cone((0, 0, 0.30), (0, 0, 2.66), 0.150, r_top, verts=24, bevel=0.0)
write_bm(get_obj('section0'), bm, smooth_deg=46, mat_names=['mast_pale'])
# section1: 2.72..4.98 (r .140->.126) -> 2.60..5.03
s1 = (0.140 - 0.126) / (4.98 - 2.72)
r_b = 0.140 + (2.72 - 2.60) * s1
r_t = 0.126 - (5.03 - 4.98) * s1
bm = cone((0, 0, 2.60), (0, 0, 5.03), r_b, r_t, verts=24, bevel=0.0)
write_bm(get_obj('section1'), bm, smooth_deg=46, mat_names=['mast_pale'])
# section2: 5.08..7.00 (r .126->.106) -> 4.96..7.00
s2 = (0.126 - 0.106) / (7.00 - 5.08)
r_b2 = 0.126 + (5.08 - 4.96) * s2
bm = cone((0, 0, 4.96), (0, 0, 7.00), r_b2, 0.106, verts=24, bevel=0.0)
write_bm(get_obj('section2'), bm, smooth_deg=46, mat_names=['mast_pale'])

# ── 2. shoulder: down to 7.15 so it lands in both the truck and the sheave ────────────────
s_sh = (0.118 - 0.055) / (7.355 - 7.225)
r_sh = 0.118 + (7.225 - 7.15) * s_sh
bm = cone((0, 0, 7.15), (0, 0, 7.355), r_sh, 0.055, verts=20, bevel=0.010, segs=1)
write_bm(get_obj('shoulder'), bm, smooth_deg=46, mat_names=['mast_pale'])

# ── 3. spike: clean bevel (was 12-gon r 28 mm with an 8 mm bevel → 48 zero-area faces,
#       36 four-face edges) and 45 mm longer so the finial (z 7.61) actually sits on it ─────
bm = cone((0, 0, 7.34), (0, 0, 7.645), 0.028, 0.028, verts=14, bevel=0.004, segs=2)
write_bm(get_obj('spike'), bm, smooth_deg=46, mat_names=['mast_steel'])

# ── 4. crank grip: rebuild cleanly at the crank arm's outer end (it floated 18.9 mm away) ──
bm = cone((0.245, -0.1875, 0.5856), (0.245, -0.1025, 0.5856), 0.017, 0.017,
          verts=20, bevel=0.0025, segs=2)
write_bm(get_obj('crank_grip'), bm, smooth_deg=38, mat_names=['mast_dark'])

# ── 5. cleat horns: drop 29 mm onto the cleat base (was 11 mm above it, 3.5 mm off the pole) ─
for nm in ('cleat_horn-1', 'cleat_horn1'):
    shift_local(get_obj(nm), (0, 0, -0.029))

export_glb(GLB_OUT)
print("FLAG_MAST_REWORK_DONE")
