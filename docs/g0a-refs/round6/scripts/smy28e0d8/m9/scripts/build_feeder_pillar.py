# WP-M7 rework: feeder_pillar.glb — seat the door plates on the door skin (1 mm embedded, no
# coplanar contact), close the roof/body wedge gap with a sloped curb, clamp the sweep conduit to
# the deck with two saddles. The old `warn` plate (16 zero-area bevel tris) is rebuilt clean.
# Names / node transforms / materials / world bbox (z 0..1.055) / origin unchanged.
import bpy, sys, os, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib
import bmesh

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'feeder_pillar.glb')

blib.reset()
blib.import_glb(IN)
bpy.context.view_layer.update()

# 1) door-mounted plates: move 5 mm back so each plate embeds 1 mm into the door skin (was 4 mm gap)
for name in ('nameplate', 'warn', 'lamp'):
    o = blib.obj_by_name(name)
    blib.translate_verts(o, range(len(o.data.vertices)), (0, -0.005, 0))
    print('PILLAR seat', name)

# 1b) warn plate: rebuild as a clean thin beveled tile (old rbox 0.008 thick x bevel 0.004 collapsed
#     16 corner tris to zero area); local frame is identity rotation, node loc y 0.280 -> mesh y -0.005.
o = blib.obj_by_name('warn')
bm = blib.bm_empty(o)
newf = blib.add_box(bm, (0.104, 0.008, 0.104), (0.0, -0.005, 0.0), mat_index=0, smooth=False,
                    bevel=0.0025, bevel_seg=1)
blib.uv_fix(o, bm, newf, scale=0.55)
bm.to_mesh(o.data); bm.free(); o.data.update()
blib.clear_custom_normals(o)
print('PILLAR warn rebuilt')

# 2) sloped roof curb inside the roof/body wedge (roof falls 0.055 rad; body top flat at 0.88)
o = blib.obj_by_name('body')
bm = blib.bm_begin(o)
mi = blib.mat_slot(o, 'tap_iron')
newf = blib.add_box_w(o, bm, (0.68, 0.48, 0.036), (0.0, 0.0, 0.884), rot=(0.055, 0, 0), mat_index=mi, smooth=False)
blib.uv_fix(o, bm, newf, scale=0.5)
blib.bm_end(o, bm, autosmooth=40)
print('PILLAR roof curb added')

# 3) two conduit saddles under the sweep line, grounded on z=0 and clamped through the conduit
o = blib.obj_by_name('conduit')
bm = blib.bm_begin(o)
mi = blib.mat_slot(o, 'tap_soot')
newf = set()
for y in (-0.40, -0.86):
    newf |= blib.add_box_w(o, bm, (0.11, 0.075, 0.058), (0.0, y, 0.029), mat_index=mi, smooth=False, bevel=0.006, bevel_seg=1)
blib.uv_fix(o, bm, newf, scale=0.5)
blib.bm_end(o, bm, autosmooth=40)
print('PILLAR conduit saddles added')

blib.export_glb(OUT)
print('FEEDER_PILLAR_DONE')
