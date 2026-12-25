# WP-M11 rework: teleport_pad — clean lathe poles, ground the glow pucks, un-bury the bolt rings,
# seat the hex floor into the bowl. Node names / TRS / materials unchanged.
# Run: blender --background --python scripts/rework_teleport_pad.py -- <in.glb> <out.glb>
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rework_lib import (load_glb, export_glb, get_obj, cone, lathe, write_bm, shift_local, merge_bm, recalc)

argv = sys.argv[sys.argv.index("--") + 1:]
GLB_IN, GLB_OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
load_glb(GLB_IN)

# ── 1. deck: single-vertex poles (the shipped lathe had a 0.1 mm ring at each pole →
#       32 boundary edges + 480 non-manifold edges after welding) ──────────────────────────
deck_prof = [(0.0, 0.0), (2.52, 0.0), (2.62, 0.10), (2.62, 0.26), (2.50, 0.36),
             (1.92, 0.36), (1.90, 0.30), (0.0, 0.30)]
bm = lathe(deck_prof, 56)
write_bm(get_obj('deck'), bm, smooth_deg=45, mat_names=['pad_white'])

# ── 2. bowl: same, plus keep its real closed thickness profile ─────────────────────────────
bowl_prof = [(0.0, 0.245), (0.62, 0.225), (1.24, 0.205), (1.66, 0.235), (1.76, 0.315),
             (1.72, 0.325), (1.60, 0.255), (1.20, 0.225), (0.60, 0.245), (0.0, 0.265)]
bm = lathe(bowl_prof, 48)
write_bm(get_obj('bowl'), bm, smooth_deg=45, mat_names=['rover_dark'])


def bowl_inner_z(r):
    pts = [(0.0, 0.265), (0.60, 0.245), (1.20, 0.225), (1.60, 0.255)]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r <= r1:
            t = (r - r0) / (r1 - r0)
            return z0 + (z1 - z0) * t
    return pts[-1][1]


# ── 3. hex floor: sink every cell into the bowl surface (outer 12 hovered 2.5 mm) ──────────
for i in range(19):
    o = get_obj('hex_%d' % i)
    x, y, z = o.matrix_world.translation
    r = math.hypot(x, y)
    zb = bowl_inner_z(r) - 0.008
    bottom = z - 0.0225                       # hex rod depth 0.045
    shift_local(o, (0, 0, zb - bottom))

# ── 4. toothglow: 16 floating pucks → light pillars with a base collar standing on the island ─
bm = bmesh.new()
for k in range(16):
    a = (k + 0.5) / 16 * math.tau
    x, y = math.cos(a) * 1.86, math.sin(a) * 1.86
    merge_bm(bm, cone((x, y, 0.292), (x, y, 0.43), 0.038, 0.030, verts=10, bevel=0.008, segs=1))
    merge_bm(bm, cone((x, y, 0.29), (x, y, 0.335), 0.060, 0.052, verts=12, bevel=0.008, segs=1))
write_bm(get_obj('toothglow'), bm, smooth_deg=40, mat_names=['light_cyan'])

# ── 5. bolt rings: deckbolt was 2 cm under the 0.36 deck face (invisible), rimglow floated 6 mm ─
shift_local(get_obj('deckbolt'), (0, 0, 0.038))      # 0.320..0.340 -> 0.358..0.378 on the 0.36 top
shift_local(get_obj('rimglow'), (0, 0, -0.009))      # 0.366..0.384 -> 0.357..0.375 seated in the rim

# ── 6. polish: deck underside lip gets a small chamfer ring? keep profile; outer rim already
#        carries its 45° chamfer (2.62,0.26)->(2.50,0.36). ─────────────────────────────────
export_glb(GLB_OUT)
print("TELEPORT_PAD_REWORK_DONE")
