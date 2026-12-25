# WP-M7 rework: overhead_crane.glb — reconnect detached end-truck parts (8 floating clusters)
# without changing the 12.49 x 4.00 x 5.13 m envelope, 7 material names or closed-shell topology.
# Run: PYTHONHASHSEED=0 RSB_OUT=<abs out dir> AppRun --background --python scripts/build_overhead_crane.py -- <in.glb>
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'overhead_crane.glb')

blib.reset()
blib.import_glb(IN)

def sgn(v):
    return 1.0 if v >= 0 else -1.0

stats = []
def comps_of(name):
    o = blib.obj_by_name(name)
    return o, blib.components(o)

# --- A. overhead_crane: et_xbeam (move down onto braces), hatch / ribs shifts ---
o, cs = comps_of('crane_overhead_crane')
n_xb = n_hatch = n_rib = n_buf = 0
for c in cs:
    s = c['size']; ctr = c['ctr']
    if abs(s.x - 0.98) < 0.02 and abs(s.y - 0.08) < 0.02 and abs(s.z - 0.10) < 0.02 and abs(abs(ctr.y) - 0.55) < 0.02 and abs(ctr.z - 0.55) < 0.02:
        xc = sgn(ctr.x) * 5.71
        def f(p, xc=xc):
            return Vector((xc + (p.x - xc) * (1.04 / 0.98), p.y, p.z - 0.98))
        blib.xform_verts(o, c['verts'], f); n_xb += 1
    elif abs(s.x - 0.24) < 0.01 and abs(s.y - 0.02) < 0.01 and abs(s.z - 0.40) < 0.01 and abs(abs(ctr.y) - 1.472) < 0.01:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.012, 0)); n_hatch += 1
    elif abs(s.x - 0.07) < 0.01 and abs(s.y - 0.03) < 0.01 and abs(s.z - 2.38) < 0.02 and abs(abs(ctr.y) - 1.474) < 0.01:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.008, 0)); n_rib += 1
    elif abs(s.x - 0.26) < 0.01 and abs(s.y - 0.03) < 0.01 and abs(s.z - 0.26) < 0.01 and abs(abs(ctr.y) - 1.475) < 0.01:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.010, 0)); n_buf += 1
print('CRANE_A xbeam=%d hatch=%d rib=%d bufplate=%d' % (n_xb, n_hatch, n_rib, n_buf))
assert (n_xb, n_hatch, n_rib, n_buf) == (4, 4, 12, 4), (n_xb, n_hatch, n_rib, n_buf)

# --- B. crane_steel: hatch bolts, end-plate bolts, rail splice bolts ---
o, cs = comps_of('crane_crane_steel')
n_hb = n_pb = n_sb = 0
for c in cs:
    s = c['size']; ctr = c['ctr']
    if abs(s.x - 0.028) < 0.006 and abs(s.y - 0.018) < 0.006 and abs(s.z - 0.028) < 0.006 and abs(abs(ctr.y) - 1.487) < 0.006:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.014, 0)); n_hb += 1
    elif abs(s.x - 0.036) < 0.006 and abs(s.y - 0.018) < 0.006 and abs(s.z - 0.036) < 0.006 and abs(abs(ctr.y) - 1.469) < 0.006:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.006, 0)); n_pb += 1
    elif abs(s.x - 0.02) < 0.006 and abs(s.y - 0.04) < 0.006 and abs(s.z - 0.04) < 0.006 and abs(abs(ctr.x) - 6.043) < 0.006:
        dx = -sgn(ctr.x) * 0.012 if abs(ctr.x) > 6.0 else sgn(ctr.x) * 0.012
        blib.translate_verts(o, c['verts'], (dx, 0, 0)); n_sb += 1
print('CRANE_B hb=%d pb=%d splice=%d' % (n_hb, n_pb, n_sb))
print('CRANE_B_COUNTS', n_hb, n_pb, n_sb)

# --- C. crane_rubber: buffers seated in their back plates ---
o, cs = comps_of('crane_crane_rubber')
n_buf = 0
for c in cs:
    s = c['size']; ctr = c['ctr']
    if abs(s.x - 0.17) < 0.01 and abs(s.y - 0.16) < 0.01 and abs(s.z - 0.17) < 0.01 and abs(abs(ctr.y) - 1.57) < 0.02 and abs(ctr.z + 0.40) < 0.01:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.015, 0)); n_buf += 1
print('CRANE_C buffers=%d' % n_buf)
assert n_buf == 4, n_buf

# --- D. crane_hazard: relief plates embedded 6 mm ---
o, cs = comps_of('crane_crane_hazard')
n_hz = 0
for c in cs:
    s = c['size']; ctr = c['ctr']
    if abs(s.x - 0.46) < 0.01 and abs(s.y - 0.02) < 0.01 and abs(s.z - 0.15) < 0.01 and abs(abs(ctr.y) - 1.468) < 0.01:
        blib.translate_verts(o, c['verts'], (0, -sgn(ctr.y) * 0.006, 0)); n_hz += 1
print('CRANE_D hazard=%d' % n_hz)
print('CRANE_D_COUNTS', n_hz)

# Normals: every edit is a pure vertex transform; the imported custom normals are kept,
# so only the relocated parts change shading.

blib.export_glb(OUT)
print('OVERHEAD_CRANE_DONE')
