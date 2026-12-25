# WP-M7 rework: gantry_service.glb — structural repair of the portal gantry (single merged mesh):
#  §7  replace the mis-anchored insulator strings / hanger rods / conductors with a coherent
#      crossarm + shed-string + clamp + sagging 3-phase conductor set (all anchored to the girders)
#  §11 remove 10 stray bird-guard rods that pierced switchgear/transformers; add real bird spikes
#      on the sign-frame top rails
#  §4  cable tray: 10 splice plates close the 150 mm gaps, 7 hanger brackets tie it to the deck beam
#  §5  radiator headers: 8 dangling copper pipes -> 24 proper tank-to-header pipes with collars
#  §3  pipe rack: 21 clamp rings were 0.55 m off their pipes (and wrong radius) -> rebuilt on-pipe;
#      7 saddle pedestals carry the shoe beams on the top flange; 18 web stiffeners lengthened to
#      weld to both flanges (were 25 mm short at each end)
#  §6  switchgear: base rails on the plinth (5 mm gap), cowl gasket, beacon ring spokes, flood bases
#  §10 access ladder: lower leg extensions + rungs + concrete pad (was hung 0.70 m above ground),
#      platform bracket welded to the bottom flange
#  §11 luminaires: 5 cross bars between the bottom flanges (4 of 5 luminaires hung in mid-air)
#  §5  HV bushings: base turrets + core rods through the first sheds (6 floating sheds)
# World bbox z max (12.57, crown datum read by carryOnPortal C20) and all 13 material names stay.
import bpy, sys, os, math
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blib
import bmesh

argv = sys.argv[sys.argv.index('--') + 1:]
IN = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
OUT = os.path.join(OUTDIR, 'gantry_service.glb')

blib.reset()
blib.import_glb(IN)
bpy.context.view_layer.update()
o = blib.obj_by_name('gantry_service')
assert o.location.length < 1e-6 and abs(o.scale.x - 1) < 1e-6

TOP = 7.4
DECK = 8.72
GX, GY = 5.6, 1.9

comps = blib.components(o)
def pick(pred, label, expect=None):
    s = [c for c in comps if pred(c)]
    print('PICK %-12s %d%s' % (label, len(s), '' if expect is None else ' (expect %d)' % expect))
    if expect is not None:
        assert len(s) == expect, (label, len(s), expect)
    return s

# ── 1. select components to delete ──────────────────────────────────────────────────────
# §7 insulator strings, hanger rods, grading rings and phase conductors
sec7 = pick(lambda c: c['mn'].z >= 5.50 and c['mx'].z <= 7.345 and c['ctr'].z < 7.2 and 0.9 <= abs(c['ctr'].y) <= 2.0 and abs(c['ctr'].x) < 6.3
            and c['mats'] <= {'porcelain', 'alu_bright', 'dark', 'struct'}
            and not (c['mats'] == {'struct'} and max(c['size'].x, c['size'].y) > 0.8 and c['size'].z < 0.15), 'sec7', 240)
# §9 pipe-rack clamp rings (0.55 m off the pipes)
rings = pick(lambda c: c['mats'] == {'dark'} and c['ctr'].y > 2.0 and 8.6 < c['ctr'].z < 8.8
             and 0.40 <= c['size'].y <= 0.50 and 0.40 <= c['size'].z <= 0.50 and c['size'].x < 0.1, 'rings', 21)
# §5 dangling copper radiator pipes
cop = pick(lambda c: c['mats'] == {'copper'} and 9.2 < c['ctr'].z < 10.8 and 0.5 < abs(c['ctr'].y) < 1.5
           and 1.5 < abs(c['ctr'].x) < 5.0 and abs(c['size'].y - 0.46) < 0.05, 'copper', 8)
# §12 stray bird-guard wires crossing the deck at shin height
wires = pick(lambda c: c['mats'] == {'alu_bright'} and abs(c['size'].y - 4.2) < 0.05 and c['size'].x < 0.05
             and abs(c['ctr'].z - 9.02) < 0.01, 'wires', 10)

del_polys = []
for c in sec7 + rings + cop + wires:
    del_polys.extend(c['polys'])
print('DELETE polys', len(del_polys))
blib.delete_polys(o, del_polys)

# ── 2. pure vertex transforms on surviving components ───────────────────────────────────
comps2 = blib.components(o)
def pick2(pred, label, expect=None):
    s = [c for c in comps2 if pred(c)]
    print('PICK2 %-11s %d%s' % (label, len(s), '' if expect is None else ' (expect %d)' % expect))
    if expect is not None:
        assert len(s) == expect, (label, len(s), expect)
    return s

# §3 web stiffeners: 0.94 tall, 25 mm short of each flange -> stretch to 1.04 (7.39..8.43)
stiff = pick2(lambda c: c['mats'] == {'struct'} and abs(c['size'].x - 0.09) < 0.01 and abs(c['size'].y - 0.40) < 0.01
              and abs(c['size'].z - 0.94) < 0.01 and abs(c['ctr'].y) > 1.8 and 7.8 < c['ctr'].z < 8.0, 'stiff', 18)
for c in stiff:
    blib.xform_verts(o, c['verts'], lambda p: Vector((p.x, p.y, 7.905 + (p.z - 7.91) * (1.04 / 0.94))))
print('TRANSFORM stiffeners')

# §11 sign side frames share y faces with the top/bottom frame bars (coplanar z-fight):
# inset their 60 mm y thickness to 54 mm (faces at 2.173/2.227 instead of 2.17/2.23)
frames = pick2(lambda c: c['mats'] == {'struct'} and abs(c['size'].x - 0.10) < 0.01 and abs(c['size'].y - 0.06) < 0.01
               and abs(c['size'].z - 1.34) < 0.01, 'sidefr', 4)
for c in frames:
    cy = c['ctr'].y
    blib.xform_verts(o, c['verts'], lambda p, cy=cy: Vector((p.x, cy + (p.y - cy) * (0.054 / 0.06), p.z)))
print('TRANSFORM sign side frames')

# ── 3. rebuild in one bmesh ─────────────────────────────────────────────────────────────
bm = blib.bm_begin(o)
def mi(name):
    return blib.mat_slot(o, name)
M = {n: mi(n) for n in ('struct', 'dark', 'alu_bright', 'porcelain', 'copper', 'concrete', 'orange', 'yellow')}

# --- §7 crossarm insulator strings + 3-phase sagging conductors ---
def add_torus_x(R, r, center, mat_index, maj=12, mino=6):
    # torus whose symmetry axis is X: reuse blib.add_torus (bmesh-space, identity object)
    return blib.add_torus(bm, R, r, center, axis='x', maj=maj, mino=mino, mat_index=mat_index, smooth=True)

for x0 in (-5.0, 0.0, 5.0):
    for sy in (-1.0, 1.0):
        # girder clamp plate on the bottom flange (7.305..7.415)
        blib.add_box(bm, (0.26, 0.25, 0.05), (x0, sy * 1.94, 7.325), mat_index=M['struct'], smooth=False)
        # hanger rod + top cap
        blib.add_cyl(bm, 0.045, 0.045, 0.36, (x0, sy * 1.94, 7.16), seg=8, mat_index=M['alu_bright'], smooth=True)
        blib.add_cyl(bm, 0.085, 0.085, 0.06, (x0, sy * 1.94, 6.985), seg=10, mat_index=M['alu_bright'], smooth=True)
        # core rod through the sheds
        blib.add_cyl(bm, 0.035, 0.035, 0.63, (x0, sy * 1.94, 6.705), seg=8, mat_index=M['struct'], smooth=True)
        # 7 sheds + 7 caps
        for d in range(7):
            z = 6.94 - d * 0.105
            blib.add_cyl(bm, 0.16, 0.16, 0.048, (x0, sy * 1.94, z), seg=14, mat_index=M['porcelain'], smooth=True)
            blib.add_cyl(bm, 0.082, 0.082, 0.070, (x0, sy * 1.94, z - 0.052), seg=8, mat_index=M['alu_bright'], smooth=True)
        # bottom clevis over the crossarm
        blib.add_box(bm, (0.14, 0.14, 0.20), (x0, sy * 1.94, 6.385), mat_index=M['struct'], smooth=False)
        # crossarm (y 1.045 .. 1.995) hung from the clevis, carrying the 3 phases
        blib.add_box(bm, (0.13, 0.95, 0.12), (x0, sy * 1.52, 6.42), mat_index=M['struct'], smooth=False)
        # phase clamps
        for ph in (-1, 0, 1):
            yc = sy * (1.38 + ph * 0.28)
            blib.add_box(bm, (0.15, 0.10, 0.175), (x0, yc, 6.395), mat_index=M['dark'], smooth=False)
            if sy == -1.0:
                pass
# sagging phase conductors (-5 .. 5, 2 spans x 10 segments each)
for sy in (-1.0, 1.0):
    for ph in (-1, 0, 1):
        yc = sy * (1.38 + ph * 0.28)
        def zc(x):
            return 6.36 - 0.20 * math.sin(math.pi * (x + 5.0) / 5.0) ** 2
        pts = [(x * 0.5, yc, zc(x * 0.5)) for x in range(-10, 11)]
        blib.add_tube(bm, pts, 0.045, seg=6, mat_index=M['alu_bright'], smooth=True)
print('BUILT sec7')

# --- §11 sign supports, arms, lamp brackets, bird spikes ---
for sy in (-1.0, 1.0):
    for sx in (-1.0, 1.0):
        x = sx * 1.83
        # bracket seat on the top flange + web up to the post foot (z 8.8)
        blib.add_box(bm, (0.30, 0.42, 0.06), (x, sy * 1.90, 8.50), mat_index=M['struct'], smooth=False, bevel=0.006, bevel_seg=1)
        blib.add_box(bm, (0.12, 0.26, 0.32), (x, sy * 1.90, 8.66), mat_index=M['struct'], smooth=False, bevel=0.006, bevel_seg=1)
        for gx in (-0.085, 0.085):
            blib.add_box(bm, (0.04, 0.24, 0.26), (x + gx, sy * 1.90, 8.62), mat_index=M['struct'], smooth=False)
        # arms from the post face (y 2.05) into the sign side frame (y 2.17..2.23)
        for z in (9.05, 9.85):
            blib.add_box(bm, (0.12, 0.18, 0.10), (x, sy * 2.10, z), mat_index=M['struct'], smooth=False)
    # lamp bracket blocks under the two sign lamps (washer cyl starts at 10.11)
    for sx in (-1.0, 1.0):
        blib.add_box(bm, (0.10, 0.12, 0.11), (sx * 1.3, sy * 2.20, 10.075), mat_index=M['struct'], smooth=False)
    # bird spikes along the sign top frame (z 10.11), 13 per side
    for i in range(13):
        x = -1.62 + i * 0.27
        blib.add_cyl(bm, 0.018, 0.002, 0.12, (x, sy * 2.20, 10.16), seg=5, mat_index=M['struct'], smooth=False)
print('BUILT signs')

# --- §4 cable tray splices + hangers ---
for i in range(10):
    xj = -5.4 + i * 1.2
    blib.add_box(bm, (0.22, 0.724, 0.056), (xj, -2.55, 8.30), mat_index=M['alu_bright'], smooth=False)
    blib.add_box(bm, (0.22, 0.058, 0.246), (xj, -2.90, 8.42), mat_index=M['alu_bright'], smooth=False)
    blib.add_box(bm, (0.22, 0.058, 0.246), (xj, -2.20, 8.42), mat_index=M['alu_bright'], smooth=False)
for i in range(7):
    xh = -5.4 + i * 1.8
    blib.add_box(bm, (0.10, 0.94, 0.075), (xh, -2.455, 8.575), mat_index=M['struct'], smooth=False)
    blib.add_box(bm, (0.09, 0.11, 0.40), (xh, -2.90, 8.36), mat_index=M['struct'], smooth=False)
print('BUILT tray')

# --- §6 switchgear base rails, cowl gasket, beacon ring spokes, flood bases ---
for y in (-0.44, 0.44):
    blib.add_box(bm, (2.20, 0.08, 0.05), (0, y, 8.9175), mat_index=M['dark'], smooth=False)
blib.add_box(bm, (2.28, 1.04, 0.03), (0, 0, 10.9675), mat_index=M['dark'], smooth=False)
for ang in (0, 0.5 * math.pi, math.pi, 1.5 * math.pi):
    cx, cy = 0.135 * math.cos(ang), 0.135 * math.sin(ang)
    if abs(math.cos(ang)) > 0.5:
        blib.add_box(bm, (0.17, 0.028, 0.028), (cx, cy, 12.20), mat_index=M['dark'], smooth=False)
    else:
        blib.add_box(bm, (0.028, 0.17, 0.028), (cx, cy, 12.20), mat_index=M['dark'], smooth=False)
for sx in (-1.0, 1.0):
    blib.add_box(bm, (0.17, 0.17, 0.05), (sx * 5.9, 0, 8.83), mat_index=M['struct'], smooth=False)
print('BUILT switchgear/floods')

# --- §11 luminaire cross bars (bottom flange to bottom flange) ---
for x in (-4.8, -2.4, 0.0, 2.4, 4.8):
    blib.add_box(bm, (0.07, 3.94, 0.07), (x, 0, 7.33), mat_index=M['struct'], smooth=False)
print('BUILT luminaire bars')

# --- §5 HV bushing turrets + core rods ---
for sx in (-1.0, 1.0):
    cx = sx * 3.3
    for i in range(3):
        bx = cx - 0.8 + i * 0.8
        blib.add_cyl(bm, 0.14, 0.11, 0.08, (bx, 0, 10.975), seg=12, mat_index=M['struct'], smooth=True)
        blib.add_cyl(bm, 0.045, 0.045, 0.24, (bx, 0, 11.04), seg=8, mat_index=M['porcelain'], smooth=True)
print('BUILT HV turrets')

# --- §5 copper pipes: tank wall (y 0.85) <-> vertical header (y 1.32, r 0.075) ---
for sx in (-1.0, 1.0):
    cx = sx * 3.3
    for s2 in (-1.0, 1.0):
        for i in range(3):
            x = cx - 0.7 + i * 0.7 + 0.0875   # between two radiator fins, overlapping the header
            for z in (9.30, 10.35):
                blib.add_run(bm, (x, s2 * 0.82, z), (x, s2 * 1.34, z), 0.045, seg=6, mat_index=M['copper'], smooth=True)
                blib.add_cyl(bm, 0.085, 0.085, 0.05, (x, s2 * 0.868, z), rot=(math.pi / 2, 0, 0), seg=10,
                             mat_index=M['copper'], smooth=True)
print('BUILT copper pipes')

# --- §9 pipe-rack rings (matched to each pipe) + saddle pedestals ---
for i in range(7):
    x = -5.4 + i * 1.8
    for rp, yp in ((0.16, 1.60), (0.13, 2.10), (0.09, 2.53)):
        blib.add_torus(bm, rp + 0.035, 0.035, (x, yp, 8.70), axis='x', maj=12, mino=6, mat_index=M['dark'], smooth=True)
    blib.add_box(bm, (0.14, 1.62, 0.17), (x, 1.85, 8.595), mat_index=M['struct'], smooth=False)
print('BUILT pipe rack')

# --- §10 ladder feet + platform bracket ---
lx, ly = -GX - 0.05, -GY - 0.62   # -5.65, -2.52 (stands on the 2.30x2.30 concrete footing, top 0.46)
for y in (ly, ly - 0.28, ly + 0.28):
    if y == ly:
        blib.add_box(bm, (0.066, 0.066, 0.32), (lx, y, 0.56), mat_index=M['alu_bright'], smooth=False)
    else:
        blib.add_box(bm, (0.056, 0.056, 0.36), (lx, y, 0.59), mat_index=M['alu_bright'], smooth=False)
blib.add_run(bm, (lx, ly - 0.28, 0.58), (lx, ly + 0.28, 0.58), 0.028, seg=6, mat_index=M['alu_bright'], smooth=True)
blib.add_box(bm, (0.42, 0.76, 0.06), (-5.75, -1.90, 7.30), mat_index=M['struct'], smooth=False)
print('BUILT ladder')

blib.bm_end(o, bm)
# gantry normals: source builder shaded from per-face smooth flags only; drop the baked custom
# normals so the exporter recomputes the same flag-driven normals for old + new faces alike.
blib.clear_custom_normals(o)
blib.canon_polys(o)
me = o.data
print('TRIS_NOW', sum(len(p.vertices) - 2 for p in me.polygons))
blib.export_glb(OUT)
print('GANTRY_DONE')
