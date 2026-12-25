# WP-M11 rework: watch_deck (grandstand) — rebuild with same node names / TRS / materials.
# Run: blender --background --python scripts/rework_watch_deck.py -- <in.glb> <out.glb>
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rework_lib import (load_glb, export_glb, get_obj, box, cone, lathe, arc_loft, arc_tube,
                        write_bm, bake_bm_local, bvh_of, ray_z, shift_local, merge_bm, recalc)

argv = sys.argv[sys.argv.index("--") + 1:]
GLB_IN, GLB_OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
load_glb(GLB_IN)

DECK_TOP = 1.0
ARC = 1.5
BACK = math.pi
ARC_TIER = 1.92                      # extended 1.50 -> 1.92 so end-seat cheeks / armrests land on the tier
TIERS = [[2.50, 0.00, 5], [3.90, 0.22, 7], [5.30, 0.46, 9], [6.60, 0.70, 11]]
OUTER = [3.90, 5.30, 6.60, 7.60]
COL_R = 7.35
COL_R0, COL_R1 = 0.19, 0.13
TREAD_Z0 = DECK_TOP + 0.10           # 1.10


def at(u, r, z):
    return Vector((math.sin(u) * r, math.cos(u) * r, z))


def Rz(a):
    return Matrix.Rotation(a, 4, 'Z')


def Rx(a):
    return Matrix.Rotation(a, 4, 'X')


def xf(bm, M):
    bmesh.ops.transform(bm, matrix=M, verts=bm.verts)
    return bm


bvh_roof = bvh_of(get_obj('canopy_roof'))

# ── 1. tiers: closed sweep (adds the missing inner wall at r=2.30, z 0..1.10) ──────────────
prof = [(2.30, TREAD_Z0)]
for (r, rise, n), ro in zip(TIERS, OUTER):
    prof += [(r, TREAD_Z0 + rise), (ro, TREAD_Z0 + rise)]
prof += [(7.60, TREAD_Z0 + 0.06 - 0.10), (7.60, 0.002), (2.30, 0.002)]   # 2 mm above z=0: buried in the drum, no coplanar overlap with its base
# note: original last step before base is (7.60, DECK_TOP+0.06 = 1.06)
bm = arc_loft(prof, BACK - ARC_TIER / 2, ARC_TIER, 56, closed=True)
write_bm(get_obj('tiers'), bm, smooth_deg=44, uv_size=1.8, mat_names=['deck_cast'])

# ── 2. footrails: closed rectangular sweep (was 3-sided open shell) ───────────────────────
for (r, rise, n) in TIERS:
    z0 = TREAD_Z0 + rise
    prof = [(r - 0.10, z0 + 0.063), (r + 0.03, z0 + 0.063), (r + 0.03, z0 - 0.012), (r - 0.10, z0 - 0.012)]   # sunk 12 mm into the tread (no coplanar contact)
    bm = arc_loft(prof, BACK - (ARC_TIER - 0.02) / 2, ARC_TIER - 0.02, 32, closed=True)   # ends 3-4 cm short of the tier end caps (no coplanar flush faces)
    write_bm(get_obj('footrail_%g' % r), bm, smooth_deg=44, mat_names=['deck_steel'])

# ── 3. canopy gutter: closed triangular section ───────────────────────────────────────────
bm = arc_loft([(6.20, DECK_TOP + 3.44), (6.44, DECK_TOP + 3.30), (6.44, DECK_TOP + 3.46)],
              BACK - 0.86, 1.72, 28, closed=True)
write_bm(get_obj('canopy_gutter'), bm, smooth_deg=44, mat_names=['deck_roof'])

# ── 4. seats / backs / cheeks: correct orientation (Rz(-u)) + horizontal pan / reclined back ─
for (r, rise, n) in TIERS:
    for i in range(n):
        u = BACK + (i / (n - 1) - 0.5) * ARC
        # horizontal seat pan, 3.4 deg drainage tilt (was built as a vertical 0.42 m slab)
        c = at(u, r + 0.42, 1.434 + rise)
        bm = box((0, 0, 0), (0.60, 0.42, 0.055), bevel=0.022, segs=2)
        xf(bm, Matrix.Translation(c) @ Rz(-u) @ Rx(0.06))
        write_bm(get_obj('seat_%g_%d' % (r, i)), recalc(bm), smooth_deg=40, uv_size=0.024,
                 mat_names=['deck_weave'])
        # reclined backrest (was rolled 9 deg sideways about the radial axis and floating)
        c = at(u, r + 0.66, 1.68 + rise) + Vector((0, 0, -0.09))
        bm = box((0, 0, 0), (0.60, 0.050, 0.34), bevel=0.020, segs=2)
        xf(bm, Matrix.Translation(c) @ Rz(-u) @ Rx(-0.16))
        write_bm(get_obj('back_%g_%d' % (r, i)), recalc(bm), smooth_deg=40, uv_size=0.024,
                 mat_names=['deck_weave'])
        # cheeks: radial side panels (were rotated +u, i.e. up to 86 deg off at the arc ends)
        for s in (-1, 1):
            c = at(u, r + 0.42, 1.20 + rise) + Vector((math.cos(u) * s * 0.31, -math.sin(u) * s * 0.31, 0))
            bm = box((0, 0, 0), (0.045, 0.56, 0.46), bevel=0.016, segs=1)
            xf(bm, Matrix.Translation(c) @ Rz(-u))
            write_bm(get_obj('cheek_%g_%d_%s' % (r, i, s)), recalc(bm), smooth_deg=40,
                     mat_names=['deck_frame'])

# ── 5. dividers / armrests: real seat-boundary posts standing on the tread ───────────────
# The four top-row boundaries at BACK +- 0.225 / +- 0.675 coincide with the canopy columns:
# those divider nodes become clamp collars on the columns (a column is the divider there).
COLLAR_KS = {6.6: (1, 4, 7, 10)}


def col_new_u(old_u):
    s = old_u - BACK
    return BACK + (0.675 if abs(s) > 0.5 else 0.225) * (1 if s > 0 else -1)


# map collars first (need column positions)
col_pos = {}
col_top = {}
for nm in ('column_2.42159', 'column_2.90159', 'column_3.38159', 'column_3.86159'):
    old_u = float(nm.split('_')[1])
    nu = col_new_u(old_u)
    p = at(nu, COL_R, 0)
    ztop = ray_z(bvh_roof, p.x, p.y, up=True) + 0.045
    col_pos[old_u] = (nu, p.x, p.y)
    col_top[old_u] = ztop

for (r, rise, n) in TIERS:
    pitch = ARC / (n - 1)
    u0 = BACK - 0.5 * ARC
    for k in range(n + 1):
        u_k = u0 + (k - 0.5) * pitch
        nm = 'divider_%g_%d' % (r, k)
        if r == 6.6 and k in COLLAR_KS[6.6]:
            # clamp collar on the column at this boundary
            which = BACK - 0.225 if k == 4 else (BACK + 0.225 if k == 7 else (BACK - 0.675 if k == 1 else BACK + 0.675))
            old_u = min(col_pos, key=lambda ou: abs(col_pos[ou][0] - which))
            _, x, y = col_pos[old_u]
            ztop = col_top[old_u]
            zc = 2.36
            rc = COL_R0 + (COL_R1 - COL_R0) * (zc - 1.80) / (ztop - 1.80) + 0.036
            bm = cone((x, y, zc - 0.05), (x, y, zc + 0.05), rc, rc, verts=18, bevel=0.018, segs=2)
            write_bm(get_obj(nm), bm, smooth_deg=40, mat_names=['deck_steel'])
        else:
            c = at(u_k, r + 0.42, 1.39 + rise)   # z 1.06+rise .. 1.72+rise (sunk 4 cm into the tread)
            bm = box((0, 0, 0), (0.06, 0.56, 0.66), bevel=0.018, segs=1)
            xf(bm, Matrix.Translation(c) @ Rz(-u_k))
            write_bm(get_obj(nm), recalc(bm), smooth_deg=40, mat_names=['deck_steel'])

# ── 6. canopy columns stand on the top tier (1.80) and reach the roof underside ───────────
for old_u in col_pos:
    nu, x, y = col_pos[old_u]
    ztop = col_top[old_u]
    bm = cone((x, y, 1.795), (x, y, ztop), COL_R0, COL_R1, verts=20, bevel=0.02, segs=2)
    write_bm(get_obj('column_%g' % old_u), bm, smooth_deg=46, mat_names=['deck_steel'])
    bm = box((0, 0, 0), (0.38, 0.38, 0.11), bevel=0.028, segs=2)
    xf(bm, Matrix.Translation((x, y, 1.845)) @ Rz(-nu))
    write_bm(get_obj('col_base_%g' % old_u), recalc(bm), smooth_deg=40, mat_names=['deck_frame'])

# ── 7. gussets: knee braces that actually touch both the column and the roof ──────────────
for o in list(bpy.data.objects):
    if o.type != 'MESH' or not o.name.startswith('gusset_'):
        continue
    parts = o.name.split('_')                    # gusset_<u>_<s>
    old_u = float(parts[1]); s = 1 if float(parts[2]) > 0 else -1
    nu, x, y = col_pos[old_u]
    ztop = col_top[old_u] + 0.035
    zbot = 4.10
    tang = Vector((math.cos(nu), -math.sin(nu), 0))
    c = Vector((x, y, (zbot + ztop) / 2)) + tang * (s * 0.125)
    bm = box((0, 0, 0), (0.05, 0.44, ztop - zbot), bevel=0.014, segs=1)
    xf(bm, Matrix.Translation(c) @ Rz(-nu))
    write_bm(o, recalc(bm), smooth_deg=40, mat_names=['deck_frame'])

# ── 8. fence rails: arc-limited to the 16 stanchions (was a full ring floating at the back) ─
for ry in (1.16, 0.66):
    bm = arc_tube(7.62, DECK_TOP + ry, 0.045, -1.25, 2.50, 63, 8, cap=True)
    write_bm(get_obj('rail_%g' % ry), bm, smooth_deg=40, mat_names=['deck_steel'])

# ── 9. house lamps: add mounting stem + collar up into the canopy roof ────────────────────
for i in range(6):
    o = get_obj('house_lamp%d' % i)
    x, y, z = o.matrix_world.translation
    top_local = ray_z(bvh_roof, x, y, up=True) - z + 0.05
    bm = bmesh.new()
    merge_bm(bm, cone((0, 0, -0.035), (0, 0, 0.035), 0.09, 0.09, verts=16, bevel=0.008, segs=1))
    merge_bm(bm, cone((0, 0, 0.03), (0, 0, 0.05), 0.105, 0.105, verts=16, bevel=0.006, segs=1))
    merge_bm(bm, cone((0, 0, 0.025), (0, 0, top_local), 0.032, 0.032, verts=12, bevel=0.0))
    bake_bm_local(o, bm, smooth_deg=40, mat_names=['light_deck_bollard'])

# ── 10. lanterns: align to the roof ridge (long axis X), post them down onto the roof ──────
for o in list(bpy.data.objects):
    if o.type != 'MESH' or not o.name.startswith('lantern'):
        continue
    x, y, z = o.matrix_world.translation
    if o.name.startswith('lantern_glass'):
        bm = box((x, y, z), (1.56, 0.30, 0.05), bevel=0.02, segs=1)
        write_bm(o, bm, smooth_deg=40, mat_names=['deck_glass'])
    else:
        bm = box((x, y, z), (1.70, 0.42, 0.10), bevel=0.03, segs=2)
        for px in (-0.62, 0.62):
            ztop = ray_z(bvh_roof, x + px, y, up=False) - 0.045      # inside the roof
            zbot = z - 0.05 + 0.02                                    # 2 cm into the lantern body
            merge_bm(bm, box(((x + px), y, (zbot + ztop) / 2), (0.07, 0.07, zbot - ztop),
                             bevel=0.01, segs=1))
        write_bm(o, bm, smooth_deg=40, mat_names=['deck_frame'])

# ── 11. bollard collars were buried 5 mm under the deck plate: raise onto the surface ──────
for i in range(9):
    shift_local(get_obj('bollard_collar%d' % i), (0, 0, 0.05))

# ── 12. tripod: pads onto the plate, legs land on the pads ───────────────────────────────
for i in range(3):
    shift_local(get_obj('tripod_pad%d' % i), (0, 0, 0.0725))
u_cam = 1.02
c_cam = at(u_cam, 6.60, 0)
for i in range(3):
    a = u_cam + i / 3 * math.tau
    foot = Vector((c_cam.x + math.sin(a) * 0.34, c_cam.y + math.cos(a) * 0.34, 1.078))
    top = Vector((c_cam.x, c_cam.y, 2.47))
    bm = cone(foot, top, 0.036, 0.026, verts=10, bevel=0.0)
    write_bm(get_obj('tripod_leg%d' % i), bm, smooth_deg=38, mat_names=['deck_black'])

# ── 13. broadcast camera: correct yaw (Rz(-u)) so the lens aims along the radial ───────────
d = Vector((math.sin(u_cam), math.cos(u_cam), 0))
c2 = Vector((c_cam.x, c_cam.y, 0))
bm = box((0, 0, 0), (0.16, 0.20, 0.11), bevel=0.024, segs=2)
xf(bm, Matrix.Translation((c_cam.x, c_cam.y, 2.50)) @ Rz(-u_cam))
write_bm(get_obj('cam_head'), recalc(bm), smooth_deg=40, mat_names=['deck_frame'])
bm = box((0, 0, 0), (0.26, 0.22, 0.24), bevel=0.032, segs=2)
xf(bm, Matrix.Translation(c2 - d * 0.02 + Vector((0, 0, 2.66))) @ Rz(-u_cam) @ Rx(0.12))
write_bm(get_obj('cam_body'), recalc(bm), smooth_deg=40, mat_names=['deck_black'])
bm = cone(c2 + d * 0.05 + Vector((0, 0, 2.66)), c2 + d * 0.28 + Vector((0, 0, 2.66)),
          0.075, 0.075, verts=18, bevel=0.012, segs=2)
write_bm(get_obj('cam_lens'), bm, smooth_deg=40, mat_names=['deck_black'])
bm = cone(c2 + d * 0.27 + Vector((0, 0, 2.66)), c2 + d * 0.30 + Vector((0, 0, 2.66)),
          0.062, 0.062, verts=18, bevel=0.0)
write_bm(get_obj('cam_glass'), bm, smooth_deg=40, mat_names=['deck_glass'])
bm = box((0, 0, 0), (0.20, 0.05, 0.19), bevel=0.014, segs=1)
xf(bm, Matrix.Translation(c2 + d * 0.32 + Vector((0, 0, 2.66))) @ Rz(-u_cam))
write_bm(get_obj('cam_matte'), recalc(bm), smooth_deg=40, mat_names=['deck_black'])
bm = box((0, 0, 0), (0.11, 0.08, 0.07), bevel=0.016, segs=1)
xf(bm, Matrix.Translation(c2 - d * 0.06 + Vector((0, 0, 2.80))) @ Rz(-u_cam))
write_bm(get_obj('cam_finder'), recalc(bm), smooth_deg=40, mat_names=['deck_black'])

# ── 14. scuppers: correct radial/tangential yaw ───────────────────────────────────────────
for nm in ('scupper2.59159', 'scupper3.69159'):
    u = float(nm[7:])
    bm = box((0, 0, 0), (0.42, 0.16, 0.10), bevel=0.02, segs=1)
    xf(bm, Matrix.Translation(at(u, 7.98, DECK_TOP - 0.02)) @ Rz(-u))
    write_bm(get_obj(nm), recalc(bm), smooth_deg=40, mat_names=['deck_frame'])

export_glb(GLB_OUT)
print("WATCH_DECK_REWORK_DONE")
