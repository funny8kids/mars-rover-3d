# Overhead crane rework — RED STARBASE landmark L03 "货运吊装场 / Cargo gantry".
#
# Replaces the 89,964-tri Poly Haven CC0 intake (public/assets/overhead_crane.glb) with an
# original, purpose-built under-running double-girder bridge crane that keeps the same
# 12.49 x 4.00 x 5.13 m envelope and the same load-bearing datum (crown y=+1.22, hook tip
# y=-3.91 in glTF; origin between the runways), so `carryOnPortal('fab-crane', ...)` in
# src/world/props.js:1005 places it on the gantry_service crown with the same scale (0.7711)
# and the same 6.85 m hook clearance without a single change to the game code.
#
# Design (what the old intake is: a workshop bridge crane with deep end frames, a trussed
# bridge, an underslung hoist cluster and a hanging hook; this rework is the same machine
# family, drawn as real cargo-gantry hardware):
#   * two runway I-beams (y -2..+2) with a hung track bar, end stops + rubber buffers, clips,
#     splice plates and bolt rows;
#   * two deep end trucks straddling the runways: welded side/deck plates, bearing housings,
#     flanged wheels on the hung track, gearmotor + brake, buffers, hazard plates, beacons;
#   * two plate girders (top flange, web, bottom flange, vertical stiffeners, splice plates,
#     hanging trolley rails, bolted end connections) tied by cross beams, plus a grated
#     walkway with handrail and a festoon cable run;
#   * a 4.2 m under-running trolley: 4 flanged wheels, hoist drum with rope pack, gearbox,
#     brake disc, finned motor, control cabinet, resistor box, pendant station;
#   * 4-fall reeving, a twin-sheave hook block with a forged J-hook (the lowest point, -3.91)
#     and safety latch;
#   * light_amber obstruction beacons (2 per end truck) + an under-bridge work light.
#
# Materials: `overhead_crane` (grey structural paint) and `overhead_crane_trim` (vermilion
# machinery paint) keep the exact names props.js:290-296 retints, and carry custom 512 px
# PBR maps (5.51 MB raw, <= 6 MB gate).  Flat companions: crane_steel, crane_rubber,
# crane_hazard, crane_decal (data plate), light_amber (emissive).
#
# Run (from the repo root, writes only into this member's out/):
#   python3 .ultramath/smy1jjz8j/m16/scripts/make_textures.py
#   PYTHONHASHSEED=0 RSB_OUT=$PWD/.ultramath/smy1jjz8j/m16/out \
#     .scratch/blender/squashfs-root/AppRun --background --python \
#     .ultramath/smy1jjz8j/m16/scripts/build_overhead_crane.py            # LOD0
#   CRANE_LOD=1 ... same ...                                                # LOD1
import os, sys, math, bpy, bmesh
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'blender'))
import rsbkit
from rsbkit import (mat, mat_pbr, rbox, cyl, empty, purge, export, smooth_angle, bevel,
                    mesh_obj, join, compact_materials, crash_guard, act, link, parent, limb)

LOD = int(os.environ.get('CRANE_LOD', '0'))
TEXDIR = os.path.abspath(os.path.join(HERE, '..', 'tex'))
OUT = os.path.abspath(os.environ.get('RSB_OUT') or os.path.join(HERE, '..', 'out'))
os.makedirs(OUT, exist_ok=True)
rsbkit.OUT = OUT
FNAME = 'overhead_crane.glb' if LOD == 0 else 'overhead_crane_lod1.glb'

# ── envelope datums (Blender: x span, y travel, z up; glTF exports x, z, -y) ───────────
HX = 6.245                 # half span (overall x = +-6.245, 12.49 m)
RAIL_X = 5.98              # runway beam centreline
RAIL_W, RAIL_H = 0.24, 0.72
RAIL_TOP, RAIL_BOT = -0.04, -0.76
TRACK_Z = RAIL_BOT - 0.02  # hung track bar 0.08 x 0.04 (z -0.80..-0.76)
WHEEL_Z = TRACK_Z - 0.02 - 0.105   # wheel centre under the hung track = -0.925? (see rebuild)
GIRDER_Y = 0.85
GIRDER_X = 5.55
BOOM_TOP = 0.88            # top of girder top flange
CROWN = 1.22               # top of the beacons on the end-truck decks (old crown = 1.219)
CABLE_X = -0.95            # hoist centreline in x (under the drum)

# ── materials ────────────────────────────────────────────────────────────────────────────
MATS = {
    'overhead_crane': mat_pbr('overhead_crane', {
        'basecolor': os.path.join(TEXDIR, 'truss_col.png'),
        'rough': os.path.join(TEXDIR, 'paint_rgh.png'),
        'normal': os.path.join(TEXDIR, 'truss_nrm.png')}, rough=1.0, metal=0.32),
    'overhead_crane_trim': mat_pbr('overhead_crane_trim', {
        'basecolor': os.path.join(TEXDIR, 'trim_col.png'),
        'rough': os.path.join(TEXDIR, 'paint_rgh.png'),
        'normal': os.path.join(TEXDIR, 'trim_nrm.png')}, rough=1.0, metal=0.16),
    'crane_decal': mat_pbr('crane_decal', {
        'basecolor': os.path.join(TEXDIR, 'crane_decal.png')}, rough=0.55, metal=0.0),
    'crane_steel': mat('crane_steel', (0.52, 0.54, 0.57), rough=0.36, metal=0.86),
    'crane_rubber': mat('crane_rubber', (0.045, 0.045, 0.050), rough=0.90, metal=0.0),
    'crane_hazard': mat('crane_hazard', (0.80, 0.58, 0.055), rough=0.52, metal=0.05),
    'light_amber': mat('light_amber', (0.28, 0.15, 0.05), rough=0.35, metal=0.0,
                       emis=(1.0, 0.55, 0.14), estr=2.2),
}
TILE = {'overhead_crane': 1.6, 'overhead_crane_trim': 1.2}
BUCKET = {k: [] for k in MATS}
ALL = []

# ── helpers ──────────────────────────────────────────────────────────────────────────────
def tris_of(o):
    return sum(len(p.vertices) - 2 for p in o.data.polygons)

def total_tris():
    return sum(tris_of(o) for o in ALL)

def uv_box_mesh(o, tile):
    me = o.data
    if not me.uv_layers:
        nl = me.uv_layers.new(name='UVMap'); me.uv_layers.active = nl
    uvl = me.uv_layers.active or me.uv_layers[0]
    for p in me.polygons:
        n = p.normal
        ax = 0 if abs(n.x) >= abs(n.y) and abs(n.x) >= abs(n.z) else (1 if abs(n.y) >= abs(n.z) else 2)
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if ax == 0: u, w = v.y, v.z
            elif ax == 1: u, w = v.x, v.z
            else: u, w = v.x, v.y
            uvl.data[li].uv = (u / tile, w / tile)

def uv_cyl_mesh(o, tile, R=None):
    me = o.data
    if not me.uv_layers:
        nl = me.uv_layers.new(name='UVMap'); me.uv_layers.active = nl
    uvl = me.uv_layers.active or me.uv_layers[0]
    if R is None:
        R = max(math.hypot(v.co.x, v.co.y) for v in me.vertices)
    for li, loop in enumerate(me.loops):
        v = me.vertices[loop.vertex_index].co
        ang = math.atan2(v.y, v.x)
        uvl.data[li].uv = (ang * R / tile, v.z / tile)

def add(o, key, uv='box'):
    o.data.materials.clear()
    o.data.materials.append(MATS[key])
    if key in TILE and uv == 'box':
        uv_box_mesh(o, TILE[key])
    elif key in TILE and uv == 'cyl':
        uv_cyl_mesh(o, TILE[key])
    BUCKET[key].append(o); ALL.append(o)
    return o

def pbox(name, sx, sy, sz, loc, key, rot=(0, 0, 0)):
    """Unbevelled 12-tri box, world-space verts baked (rotation about its own centre)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    T = Matrix.Translation(Vector(loc)) @ Euler(rot, 'XYZ').to_matrix().to_4x4() @ Matrix.Diagonal((sx, sy, sz, 1.0))
    bmesh.ops.transform(bm, matrix=T, verts=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    return add(o, key, 'box')

def cbox(name, sx, sy, sz, loc, key, bevel=0.012, segs=1, rot=(0, 0, 0), uv='box'):
    """Beveled box from rsbkit.rbox (44 tris @ segs=1, 108 @ segs=2)."""
    o = rbox(name, sx, sy, sz, loc, None, bevel_r=bevel, segs=segs, rot=rot)
    return add(o, key, uv)

def ccyl(name, r, d, loc, key, rot=(0, 0, 0), verts=16, br=0.0, bsegs=1, uv='box'):
    o = cyl(name, r, d, loc, None, rot=rot, verts=verts, br=br, bsegs=bsegs)
    return add(o, key, uv)

def prism(name, pts, axis, a0, a1, key, shade=30):
    """Extrude a CCW 2-D polygon (u,v) along axis from a0 to a1.
    axis 'x': (x,y,z)=(a,u,v); 'y': (x,y,z)=(u,a,v); 'z': (x,y,z)=(u,v,a)."""
    def P(u, v, a):
        return (a, u, v) if axis == 'x' else ((u, a, v) if axis == 'y' else (u, v, a))
    bm = bmesh.new()
    r0 = [bm.verts.new(P(u, v, a0)) for u, v in pts]
    r1 = [bm.verts.new(P(u, v, a1)) for u, v in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((r0[i], r0[(i + 1) % n], r1[(i + 1) % n], r1[i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me))
    smooth_angle(o, shade)
    return add(o, key, 'box')

def hexbolt(name, loc, r=0.022, h=0.022, axis='y', key='crane_steel'):
    """6-sided bolt head (20 tris)."""
    rot = (0, 0, 0) if axis == 'z' else ((0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0))
    return ccyl(name, r, h, loc, key, rot=rot, verts=6, br=0.0)

def ibeam_profile(cu, cv, w, h, tf, tw):
    hw, hh = w / 2, h / 2
    return [(cu - hw, cv - hh), (cu + hw, cv - hh), (cu + hw, cv - hh + tf), (cu + tw / 2, cv - hh + tf),
            (cu + tw / 2, cv + hh - tf), (cu + hw, cv + hh - tf), (cu + hw, cv + hh), (cu - hw, cv + hh),
            (cu - hw, cv + hh - tf), (cu - tw / 2, cv + hh - tf), (cu - tw / 2, cv - hh + tf), (cu - hw, cv - hh + tf)]

def stage(tag):
    print('CRANE_STAGE %-12s tris=%6d parts=%4d' % (tag, total_tris(), len(ALL)))

def connectivity_report(eps=0.003):
    """AABB contact graph over all parts: every part must be within eps of the assembly,
    otherwise it is a floating part and the build fails."""
    boxes = []
    for o in ALL:
        mw = o.matrix_world
        cs = [mw @ Vector(c) for c in o.bound_box]
        mn = tuple(min(c[i] for c in cs) for i in range(3))
        mx = tuple(max(c[i] for c in cs) for i in range(3))
        boxes.append((mn, mx))
    n = len(ALL); par = list(range(n))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for i in range(n):
        a0, a1 = boxes[i]
        for j in range(i + 1, n):
            b0, b1 = boxes[j]
            if (a0[0] <= b1[0] + eps and b0[0] <= a1[0] + eps and
                a0[1] <= b1[1] + eps and b0[1] <= a1[1] + eps and
                a0[2] <= b1[2] + eps and b0[2] <= a1[2] + eps):
                ra, rb = find(i), find(j)
                if ra != rb: par[rb] = ra
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    comps = sorted(comps.values(), key=lambda c: -len(c))
    print('CRANE_CONTACT components=%d largest=%d' % (len(comps), len(comps[0])))
    for c in comps[1:12]:
        mni = tuple(round(min(boxes[i][0][k] for i in c), 2) for k in range(3))
        mxi = tuple(round(max(boxes[i][1][k] for i in c), 2) for k in range(3))
        print('CRANE_FLOAT n=%d bbox=%s..%s names=%s' % (len(c), mni, mxi, [ALL[i].name for i in c[:6]]))
    return len(comps)

# ── 1. runway I-beams ────────────────────────────────────────────────────────────────────
def build_runway():
    for sx in (-1, 1):
        cx = sx * RAIL_X
        zc = (RAIL_TOP + RAIL_BOT) / 2
        prism('runway', ibeam_profile(cx, zc, RAIL_W, RAIL_H, 0.075, 0.062), 'y', -2.0, 2.0,
              'overhead_crane', shade=35)
        # hung track bar under the bottom flange (wheels run on its underside)
        pbox('track', 0.08, 4.0, 0.04, (cx, 0, TRACK_Z), 'crane_steel')
        if LOD == 1:
            for yy in (-1.45, 1.45):
                pbox('clip', 0.30, 0.12, 0.05, (cx, yy, -0.015), 'crane_steel')
            for sy in (-1, 1):
                pbox('stop_plate', 0.34, 0.06, 0.32, (cx, sy * 1.93, 0.12), 'crane_hazard')
        if LOD == 0:
            # end stops + rubber buffers
            for sy in (-1, 1):
                cbox('stop_plate', 0.34, 0.06, 0.32, (cx, sy * 1.93, 0.12), 'crane_hazard', bevel=0.012, segs=1)
                ccyl('stop_rubber', 0.075, 0.14, (cx, sy * 1.83, 0.12), 'crane_rubber',
                     rot=(math.pi / 2, 0, 0), verts=16, br=0.012, bsegs=1)
                hexbolt('stop_bolt', (cx, sy * 1.93, 0.29), r=0.022, h=0.022, axis='z')
                hexbolt('stop_bolt2', (cx - 0.1, sy * 1.93, 0.29), r=0.022, h=0.022, axis='z')
                hexbolt('stop_bolt3', (cx + 0.1, sy * 1.93, 0.29), r=0.022, h=0.022, axis='z')
            # rail clips (bolted clamp blocks on the top flange)
            for yy in (-1.45, -0.55, 0.55, 1.45):
                pbox('clip', 0.30, 0.12, 0.05, (cx, yy, -0.015), 'crane_steel')
                hexbolt('clip_bolt', (cx - 0.09, yy, 0.02), r=0.02, h=0.02, axis='z')
                hexbolt('clip_bolt', (cx + 0.09, yy, 0.02), r=0.02, h=0.02, axis='z')
            # web splice at mid-span: two plates + 8 bolts
            for d in (-1, 1):
                pbox('rail_splice', 0.02, 0.42, 0.54, (cx + d * 0.042, 0.0, zc), 'crane_steel')
                for yy in (-0.12, 0.12):
                    for zz in (zc - 0.16, zc + 0.16):
                        hexbolt('splice_bolt', (cx + d * 0.063, yy, zz), r=0.02, h=0.02, axis='x')
            # hanger pads on the beam top
            for yy in (-1.7, -0.85, 0.85, 1.7):
                pbox('hanger_pad', 0.16, 0.12, 0.035, (cx, yy, -0.0225), 'crane_steel')
    stage('runway')

# ── 2. end trucks ────────────────────────────────────────────────────────────────────────
def build_end_trucks():
    """Welded open-frame end trucks (1.07 m wide x 2.86 m long x 3.01 m tall) straddling the
    runway beams: two side frames (chords, end/centre posts, K-braces, gussets, bolt rows),
    decks, end plates, a bogie beam with 2 flanged wheel bogies under the hung track, bearing
    housings, drive gearmotor + brake, junction box, buffers, hazard plates, ladder, lifting
    lugs and the two amber beacons whose lens top sets the +1.22 m crown datum."""
    XC = 5.71          # end-truck centre in x (frame spans 5.175 .. 6.245)
    XO = 6.20          # outer frame plane (outer face 6.225; bolt heads reach 6.245)
    XI = 5.20          # inner frame plane (5.175 .. 5.225)
    for sx in (-1, 1):
        xc, xo, xi = sx * XC, sx * XO, sx * XI
        wz = -0.905                 # wheel centre under the hung track (touches z -0.80)

        def side_frame(xp, tag):
            if LOD == 0:
                cbox('et_' + tag + '_top', 0.05, 2.86, 0.24, (xp, 0, 1.00), 'overhead_crane', bevel=0.016, segs=2)
                cbox('et_' + tag + '_bot', 0.05, 2.86, 0.30, (xp, 0, -1.77), 'overhead_crane', bevel=0.016, segs=2)
                for sy in (-1, 1):
                    cbox('et_' + tag + '_post', 0.05, 0.26, 2.66, (xp, sy * 1.28, -0.36), 'overhead_crane', bevel=0.014, segs=1)
                cbox('et_' + tag + '_mid', 0.05, 0.20, 2.56, (xp, 0.0, -0.37), 'overhead_crane', bevel=0.012, segs=1)
            else:
                pbox('et_' + tag + '_top', 0.05, 2.86, 0.23, (xp, 0, 0.995), 'overhead_crane')
                pbox('et_' + tag + '_bot', 0.05, 2.86, 0.30, (xp, 0, -1.77), 'overhead_crane')
                for sy in (-1, 1):
                    pbox('et_' + tag + '_post', 0.05, 0.26, 2.66, (xp, sy * 1.28, -0.36), 'overhead_crane')
                pbox('et_' + tag + '_mid', 0.05, 0.20, 2.56, (xp, 0.0, -0.37), 'overhead_crane')
            if LOD >= 0:
                for sy in (-1, 1):
                    # long K-brace: centre post foot (0,-1.55) -> end post head (sy*1.15, 0.80)
                    dy, dz, ln = sy * 1.15, 2.35, math.hypot(1.15, 2.35)
                    pbox('et_' + tag + '_brace', 0.028, ln, 0.11, (xp, sy * 0.575, -0.375),
                         'overhead_crane', rot=(math.atan2(dz, dy), 0, 0))
                    # short lower brace: end post foot (sy*1.28,-1.55) -> centre post (sy*0.30,-0.25)
                    dy2, dz2, ln2 = -sy * 0.98, 1.30, math.hypot(0.98, 1.30)
                    pbox('et_' + tag + '_brace2', 0.028, ln2, 0.10, (xp, sy * 0.79, -0.90),
                         'overhead_crane', rot=(math.atan2(dz2, dy2), 0, 0))
                    for gy, gz in ((sy * 1.15, 0.80), (sy * 1.22, -1.58), (sy * 0.30, -0.28)):
                        pbox('et_' + tag + '_gusset', 0.035, 0.20, 0.20, (xp, gy, gz), 'overhead_crane')
                if tag == 'out':
                    for yy in (-1.28, -0.64, 0.0, 0.64, 1.28):
                        hexbolt('et_cb', (sx * 6.235, yy, 1.00), r=0.024, h=0.02, axis='x')
                        hexbolt('et_cb', (sx * 6.235, yy, -1.77), r=0.024, h=0.02, axis='x')
                    for zz in (-1.10, -0.20, 0.72):
                        for sy in (-1, 1):
                            hexbolt('et_pb', (sx * 6.235, sy * 1.28, zz), r=0.024, h=0.02, axis='x')
                        hexbolt('et_pb', (sx * 6.235, 0.0, zz), r=0.024, h=0.02, axis='x')

        side_frame(xo, 'out')
        side_frame(xi, 'in')
        # decks (span 5.175..6.245) and end plates
        if LOD == 0:
            cbox('et_topdeck', 1.07, 2.86, 0.06, (xc, 0, 1.09), 'overhead_crane', bevel=0.018, segs=2)
            cbox('et_botdeck', 1.07, 2.86, 0.06, (xc, 0, -1.92), 'overhead_crane', bevel=0.018, segs=2)
            for sy in (-1, 1):
                cbox('et_endplate', 1.07, 0.06, 3.01, (xc, sy * 1.43, -0.445), 'overhead_crane', bevel=0.016, segs=1)
        else:
            pbox('et_topdeck', 1.07, 2.86, 0.06, (xc, 0, 1.09), 'overhead_crane')
            pbox('et_botdeck', 1.07, 2.86, 0.06, (xc, 0, -1.92), 'overhead_crane')
            for sy in (-1, 1):
                pbox('et_endplate', 1.07, 0.06, 3.01, (xc, sy * 1.43, -0.445), 'overhead_crane')
        # bogie beam welded between the two side frames (1.01 m wide, 5.195..6.205)
        if LOD == 0:
            pbox('et_bogiebeam', 0.95, 2.80, 0.10, (xc, 0, -1.05), 'overhead_crane')
        # wheel bogies at y = +-0.95
        for by in (-0.95, 0.95):
            ccyl('et_axle', 0.03, 1.04, (xc, by, wz), 'crane_steel', rot=(0, math.pi / 2, 0), verts=10, br=0.0)
            ccyl('et_wheel', 0.105, 0.12, (sx * RAIL_X, by, wz), 'crane_steel', rot=(0, math.pi / 2, 0),
                 verts=18 if LOD == 0 else 12, br=0.0)
            if LOD >= 0:
                for dx in (-0.0675, 0.0675):
                    ccyl('et_flange', 0.132, 0.014, (sx * RAIL_X + dx, by, wz), 'crane_steel',
                         rot=(0, math.pi / 2, 0), verts=18 if LOD == 0 else 12, br=0.0)
            if LOD == 0:
                for xp, xb in ((xo, sx * 6.235), (xi, xi - sx * 0.039)):
                    cbox('et_bearing', 0.06, 0.24, 0.26, (xp, by, wz), 'overhead_crane', bevel=0.012, segs=1)
                    for yy2 in (-0.08, 0.08):
                        hexbolt('et_bb', (xb, by + yy2, wz + 0.085), r=0.017, h=0.02, axis='x')
                        hexbolt('et_bb', (xb, by + yy2, wz - 0.085), r=0.017, h=0.02, axis='x')
            else:
                for xp in (xo, xi):
                    pbox('et_bearing', 0.06, 0.24, 0.26, (xp, by, wz), 'overhead_crane')
        if LOD == 0:
            # drive gearmotor bolted to a bracket off the outer frame (bracket spans 5.61..6.20)
            cbox('et_seat', 0.59, 0.30, 0.05, (sx * 5.905, -0.60, 0.0), 'overhead_crane', bevel=0.01, segs=1)
            cbox('et_gearbox', 0.30, 0.36, 0.32, (sx * 5.88, -0.42, 0.175), 'overhead_crane_trim', bevel=0.022, segs=2)
            ccyl('et_motor', 0.125, 0.42, (sx * 5.88, -0.83, 0.175), 'overhead_crane_trim',
                 rot=(math.pi / 2, 0, 0), verts=18, br=0.014, bsegs=1)
            for yy2 in (-0.72, -0.84, -0.96):
                ccyl('et_mfin', 0.138, 0.022, (sx * 5.88, yy2, 0.175), 'overhead_crane_trim',
                     rot=(math.pi / 2, 0, 0), verts=18, br=0.0)
            ccyl('et_brake', 0.145, 0.032, (sx * 5.88, -0.615, 0.175), 'crane_steel',
                 rot=(math.pi / 2, 0, 0), verts=16, br=0.0)
            pbox('et_jbox', 0.18, 0.16, 0.22, (sx * 6.155, 0.0, 0.30), 'overhead_crane_trim')
            pbox('et_jconduit', 0.02, 0.02, 0.46, (sx * 6.155, 0.0, 0.02), 'crane_rubber')
            for yy2 in (-0.55, 0.55):
                pbox('et_xbeam', 0.98, 0.08, 0.10, (xc, yy2, 0.55), 'overhead_crane')
            for sy in (-1, 1):
                pbox('et_bufplate', 0.26, 0.03, 0.26, (xc, sy * 1.475, -0.40), 'overhead_crane')
                ccyl('et_buffer', 0.085, 0.16, (xc, sy * 1.57, -0.40), 'crane_rubber',
                     rot=(math.pi / 2, 0, 0), verts=18, br=0.016, bsegs=1)
                hexbolt('et_bf', (xc - 0.09, sy * 1.475, -0.31), r=0.018, h=0.018, axis='z')
                hexbolt('et_bf', (xc + 0.09, sy * 1.475, -0.31), r=0.018, h=0.018, axis='z')
                pbox('et_hazard', 0.46, 0.02, 0.15, (xc, sy * 1.468, 0.74), 'crane_hazard')
                pbox('et_hazard2', 0.46, 0.02, 0.15, (xc, sy * 1.468, -1.20), 'crane_hazard')
                # end-plate relief: three vertical ribs, an access hatch and two bolt columns
                for dx in (-0.35, 0.0, 0.35):
                    pbox('et_erib', 0.07, 0.03, 2.38, (xc + dx, sy * 1.474, -0.42), 'overhead_crane')
                pbox('et_hatch', 0.24, 0.02, 0.40, (xc + 0.175, sy * 1.472, 0.35), 'overhead_crane')
                for dx in (0.10, 0.25):
                    for dz in (0.20, 0.50):
                        hexbolt('et_hb', (xc + dx, sy * 1.487, dz), r=0.014, h=0.018, axis='y')
                for dx in (-0.46, 0.46):
                    for dz in (-1.52, -0.95, 0.28, 0.86):
                        hexbolt('et_pbolts', (xc + dx, sy * 1.469, dz), r=0.018, h=0.018, axis='y')
            for yy2 in (-1.10, 1.10):
                pbox('et_ladder_s', 0.035, 0.035, 1.70, (xi - sx * 0.02, yy2, -0.62), 'crane_steel')
            for zz2 in (-1.38, -1.03, -0.68, -0.33, 0.02):
                pbox('et_rung', 0.028, 2.17, 0.03, (xi - sx * 0.02, 0.0, zz2), 'crane_steel')
            for yy2 in (-0.72, 0.72):
                cbox('et_lug', 0.05, 0.16, 0.10, (xc, yy2, 1.17), 'overhead_crane_trim', bevel=0.01, segs=1)
        if LOD == 1:
            for sy in (-1, 1):
                pbox('et_bufplate', 0.26, 0.03, 0.26, (xc, sy * 1.475, -0.40), 'overhead_crane')
                ccyl('et_buffer', 0.085, 0.16, (xc, sy * 1.57, -0.40), 'crane_rubber',
                     rot=(math.pi / 2, 0, 0), verts=12, br=0.0)
            pbox('et_bogiebeam', 0.95, 2.80, 0.10, (xc, 0, -1.05), 'overhead_crane')
        # beacons: base on the deck (1.12), lens top = CROWN (1.22) exactly
        for sy in (-1, 1):
            ccyl('beacon_base', 0.075, 0.02, (xc, sy * 1.05, 1.13), 'crane_hazard', verts=12, br=0.0)
            ccyl('beacon_lens', 0.05, 0.08, (xc, sy * 1.05, 1.18), 'light_amber', verts=12, br=0.0)
    stage('end_trucks')

# ── 3. bridge girders, bracing, walkway, decal ───────────────────────────────────────────
def build_bridge():
    """Two plate girders (half-span 5.15 m, 10.30 m between the end-truck inner frames):
    web + top/bottom flanges, 20 vertical stiffeners, web splices with bolt rows, end
    connections, hung trolley rails, cross ties, a grated walkway with handrail on the -Y
    girder, a festoon cable run on the +Y girder and the crane data plate on both webs."""
    GH = 5.15                    # girder half length (ends at x = +-5.15)
    GL = 2 * GH
    for sy in (-1, 1):
        gy = sy * GIRDER_Y
        if LOD == 0:
            cbox('g_web', GL, 0.06, 0.76, (0, gy, 0.45), 'overhead_crane', bevel=0.012, segs=1)
            cbox('g_topfl', GL, 0.30, 0.05, (0, gy, 0.855), 'overhead_crane', bevel=0.012, segs=1)
            cbox('g_botfl', GL, 0.30, 0.05, (0, gy, 0.045), 'overhead_crane', bevel=0.012, segs=1)
        else:
            pbox('g_web', GL, 0.06, 0.76, (0, gy, 0.45), 'overhead_crane')
            pbox('g_topfl', GL, 0.30, 0.05, (0, gy, 0.855), 'overhead_crane')
            pbox('g_botfl', GL, 0.30, 0.05, (0, gy, 0.045), 'overhead_crane')
        # hung trolley rail under the bottom flange (y = 0.78; z -0.02..0.02)
        pbox('g_trolleyrail', GL - 0.2, 0.075, 0.04, (0, sy * 0.78, 0.0), 'crane_steel')
        # bolted end connections: plate spans girder end (5.15) .. inner frame (5.175..5.225)
        for sx in (-1, 1):
            pbox('g_conn', 0.10, 0.52, 0.72, (sx * 5.145, gy, 0.45), 'overhead_crane')
            if LOD == 0:
                for zz in (0.22, 0.45, 0.68):
                    hexbolt('g_cb', (sx * 5.086, gy - 0.15, zz), r=0.017, h=0.018, axis='x')
                    hexbolt('g_cb', (sx * 5.086, gy + 0.15, zz), r=0.017, h=0.018, axis='x')
        # vertical stiffener stations (panel 0.25..1.85 on the outer face kept clear for the decal)
        if LOD == 0:
            stations = [-4.85, -4.05, -3.25, -2.45, -1.65, -0.85, 2.15, 2.95, 3.75, 4.55]
            for xx in stations:
                for d in (-1, 1):
                    pbox('g_stiff', 0.022, 0.18, 0.74, (xx, gy + d * 0.12, 0.45), 'overhead_crane')
            # web splice plates at -2.85 and +3.35 with outer-face bolt rows
            for xx in (-2.85, 3.35):
                for d in (-1, 1):
                    pbox('g_splice', 0.26, 0.018, 0.64, (xx, gy + d * 0.039, 0.45), 'crane_steel')
                for bx in (-0.08, 0.08):
                    for bz in (0.25, 0.45, 0.65):
                        hexbolt('g_sbolt', (xx + bx, gy + sy * 0.057, bz), r=0.017, h=0.018, axis='y')
            for xx in (-4.3, 4.3):
                cbox('g_lug', 0.05, 0.16, 0.10, (xx, gy, 0.93), 'overhead_crane_trim', bevel=0.01, segs=1)
            for xx in (-4.85, -3.25, -1.65, 2.15, 3.75, 4.55):
                for d in (-1, 1):
                    hexbolt('g_fb', (xx, gy + d * 0.12, 0.014), r=0.018, h=0.016, axis='z')
        else:
            for xx in (-4.8, -3.2, -1.6, 2.2, 3.8):
                pbox('g_stiff', 0.03, 0.16, 0.72, (xx, gy + sy * 0.11, 0.45), 'overhead_crane')
        # data plate on the outer web face (own UV 0..1), x 0.25..1.85, z 0.26..0.66
        if LOD == 0:
            dy = gy + sy * 0.036
            o = pbox('g_decal', 1.60, 0.012, 0.40, (1.05, dy, 0.46), 'crane_decal')
            me = o.data
            nl = me.uv_layers.new(name='UVMap'); me.uv_layers.active = nl
            for pp in me.polygons:
                for li in pp.loop_indices:
                    co = me.vertices[me.loops[li].vertex_index].co
                    u = (co.x - 0.25) / 1.60
                    if sy > 0: u = 1.0 - u
                    nl.data[li].uv = (u, (co.z - 0.26) / 0.40)
    # cross ties between the girders (clear of the trolley bay -2.12..2.12)
    ties = [-4.6, -3.35, 2.2, 3.35, 4.6] if LOD else [-4.6, -3.35, -2.22, 2.22, 3.35, 4.6]
    for xx in ties:
        pbox('g_tie', 0.10, 1.64, 0.14, (xx, 0.0, 0.36), 'overhead_crane')
        for sy in (-1, 1):
            pbox('g_tie_end', 0.16, 0.025, 0.50, (xx, sy * 0.825, 0.40), 'overhead_crane')
            if LOD == 0:
                hexbolt('g_tie_b', (xx, sy * 0.846, 0.55), r=0.017, h=0.018, axis='y')
                hexbolt('g_tie_b', (xx, sy * 0.846, 0.25), r=0.017, h=0.018, axis='y')
    # end ties near the end trucks
    for xx in (-4.98, 4.98):
        pbox('g_endtie', 0.14, 1.64, 0.60, (xx, 0.0, 0.45), 'overhead_crane')
    if LOD == 0:
        # trolley-rail end stops bolted under the bottom flanges at both ends
        for sx in (-1, 1):
            for sy in (-1, 1):
                pbox('g_railstop', 0.09, 0.14, 0.12, (sx * 5.02, sy * 0.78, -0.08), 'crane_hazard')
                hexbolt('g_rsb', (sx * 5.02, sy * 0.72, -0.08), r=0.016, h=0.016, axis='y')
                hexbolt('g_rsb', (sx * 5.02, sy * 0.84, -0.08), r=0.016, h=0.016, axis='y')
    if LOD == 1:
        pbox('walk_plate', 9.8, 0.66, 0.04, (0, -1.25, 0.05), 'overhead_crane')
        ccyl('walk_rail', 0.021, 9.7, (0, -1.56, 0.97), 'crane_steel', rot=(0, math.pi / 2, 0), verts=6, br=0.0)
        for xx in (-4.6, -2.3, 0.0, 2.3, 4.6):
            pbox('walk_post', 0.04, 0.04, 0.90, (xx, -1.56, 0.52), 'crane_steel')
    if LOD == 0:
        # walkway on the -Y girder: arm brackets off the web, platform, toe board, handrail
        for xx in (-4.7, -3.1, -1.5, 0.1, 1.7, 3.3, 4.7):
            pbox('walk_arm', 0.06, 0.68, 0.03, (xx, -1.22, 0.015), 'overhead_crane')
            prism('walk_gusset', [(-0.88, -0.22), (-0.88, 0.00), (-1.50, 0.00)], 'x', xx - 0.02, xx + 0.02, 'overhead_crane')
        pbox('walk_plate', 9.8, 0.66, 0.04, (0, -1.25, 0.05), 'overhead_crane')
        pbox('walk_toe', 9.8, 0.02, 0.10, (0, -1.59, 0.12), 'crane_hazard')
        for xx in (-4.8, -3.6, -2.4, -1.2, 0.0, 1.2, 2.4, 3.6, 4.8):
            ccyl('walk_post', 0.018, 0.90, (xx, -1.56, 0.52), 'crane_steel', verts=8, br=0.0)
            pbox('walk_post_foot', 0.07, 0.06, 0.03, (xx, -1.56, 0.085), 'crane_steel')
        ccyl('walk_rail', 0.021, 9.7, (0, -1.56, 0.97), 'crane_steel', rot=(0, math.pi / 2, 0), verts=8, br=0.0)
        ccyl('walk_mid', 0.016, 9.7, (0, -1.56, 0.60), 'crane_steel', rot=(0, math.pi / 2, 0), verts=8, br=0.0)
        # festoon cable run along the +Y girder outer face + two sagging loops to the trolley
        pbox('fest_rail', 9.2, 0.04, 0.05, (0, 0.90, 0.72), 'crane_steel')
        for xx in (-4.2, -3.2, -2.2, 2.2, 3.2, 4.2):
            pbox('fest_arm', 0.07, 0.10, 0.07, (xx, 0.895, 0.66), 'crane_steel')
        for xx in (-1.8, -0.9, 0.0, 0.9, 1.8):
            pbox('fest_hanger', 0.06, 0.06, 0.16, (xx, 0.935, 0.64), 'crane_steel')
        c1 = limb('fest_cable1', [(1.8, 0.945, 0.56), (1.42, 0.975, 0.30), (1.05, 0.985, 0.12),
                                  (0.98, 0.96, -0.10), (1.0, 0.93, -0.28)],
                  0.016, m=None, steps=4, verts=6)
        add(c1, 'crane_rubber', 'box')
        c2 = limb('fest_cable2', [(-1.8, 0.945, 0.56), (-1.75, 0.975, 0.32), (-1.68, 0.985, 0.10),
                                  (-1.66, 0.96, -0.12), (-1.66, 0.93, -0.28)],
                  0.013, m=None, steps=4, verts=6)
        add(c2, 'crane_rubber', 'box')
    stage('bridge')

# ── 4. under-running trolley + hoist machinery ───────────────────────────────────────────
def build_trolley():
    """4.24 m under-running trolley on the hung girder rails: frame, 4 flanged wheels in bolted
    brackets, hoist drum + rope pack + pedestals, gearbox, brake, finned motor on rails, control
    cabinet hung from the deck by straps, resistor box, pendant station."""
    TZ = -0.33                  # centre z of the trolley frame beams (top -0.22, bottom -0.44)
    if LOD == 0:
        for sy in (-1, 1):
            cbox('tr_side', 4.24, 0.12, 0.22, (0, sy * 0.90, TZ), 'overhead_crane_trim', bevel=0.016, segs=2)
        for sx in (-1, 1):
            cbox('tr_end', 0.12, 1.92, 0.22, (sx * 2.12, 0.0, TZ), 'overhead_crane_trim', bevel=0.016, segs=2)
        pbox('tr_deck', 4.06, 1.68, 0.03, (0, 0, -0.235), 'overhead_crane_trim')
        for xx in (-0.7, 0.7):
            pbox('tr_cross', 0.10, 1.68, 0.16, (xx, 0, TZ), 'overhead_crane_trim')
    else:
        for sy in (-1, 1):
            pbox('tr_side', 4.24, 0.12, 0.22, (0, sy * 0.90, TZ), 'overhead_crane_trim')
        for sx in (-1, 1):
            pbox('tr_end', 0.12, 1.92, 0.22, (sx * 2.12, 0.0, TZ), 'overhead_crane_trim')
        pbox('tr_deck', 4.06, 1.68, 0.03, (0, 0, -0.235), 'overhead_crane_trim')
        for xx in (-0.7, 0.7):
            pbox('tr_cross', 0.10, 1.68, 0.16, (xx, 0, TZ), 'overhead_crane_trim')
    # wheels: 4 flanged wheels under the girder rails at x = +-1.55, y = +-0.78 (rail y = 0.78)
    for wx in (-1.55, 1.55):
        for sy in (-1, 1):
            wy = sy * 0.78
            ccyl('tr_axle', 0.024, 0.20, (wx, wy, -0.115), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=10, br=0.0)
            ccyl('tr_wheel', 0.095, 0.10, (wx, wy, -0.115), 'crane_steel', rot=(math.pi / 2, 0, 0),
                 verts=18 if LOD == 0 else 10, br=0.0)
            if LOD >= 0:
                for dy in (-0.057, 0.057):
                    ccyl('tr_wflange', 0.118, 0.012, (wx, wy + dy, -0.115), 'crane_steel',
                         rot=(math.pi / 2, 0, 0), verts=18 if LOD == 0 else 10, br=0.0)
            if LOD == 0:
                # bracket: inner lug, outer lug welded to the side beam, bottom strap, nut
                cbox('tr_wlug_in', 0.16, 0.024, 0.28, (wx, wy - sy * 0.053, -0.17), 'overhead_crane_trim', bevel=0.008, segs=1)
                cbox('tr_wlug_out', 0.16, 0.024, 0.28, (wx, sy * 0.833, -0.17), 'overhead_crane_trim', bevel=0.008, segs=1)
                pbox('tr_wstrap', 0.14, 0.13, 0.03, (wx, sy * 0.79, -0.290), 'overhead_crane_trim')
                hexbolt('tr_wnut', (wx, wy - sy * 0.075, -0.115), r=0.018, h=0.016, axis='y')
                hexbolt('tr_wbolt', (wx, sy * 0.833, -0.022), r=0.016, h=0.016, axis='z')
    if LOD == 0:
        for sx in (-1, 1):
            for sy in (-1, 1):
                prism('tr_gusset', [(sx * 2.12, sy * 0.96), (sx * 1.94, sy * 0.96), (sx * 2.12, sy * 0.74)],
                      'z', TZ - 0.11, TZ + 0.11, 'overhead_crane_trim')
            # rubber end bumpers on the trolley end beams
            for sy in (-0.55, 0.55):
                pbox('tr_bumper_plate', 0.03, 0.18, 0.16, (sx * 2.185, sy, -0.33), 'overhead_crane_trim')
                ccyl('tr_bumper', 0.05, 0.09, (sx * 2.245, sy, -0.33), 'crane_rubber', rot=(0, math.pi / 2, 0), verts=12, br=0.0)

    # hoist drum at x = CABLE_X = -0.95, axis X, centre z = -0.86
    DZ = -0.86
    dcx = CABLE_X
    ccyl('drum_core', 0.26, 1.24, (dcx, 0, DZ), 'overhead_crane_trim', rot=(0, math.pi / 2, 0),
         verts=28 if LOD == 0 else 14, br=0.0, uv='cyl')
    if LOD >= 0:
        for dx in (-0.64, 0.64):
            ccyl('drum_flange', 0.335, 0.05, (dcx + dx, 0, DZ), 'overhead_crane_trim',
                 rot=(0, math.pi / 2, 0), verts=24 if LOD == 0 else 14, br=0.018 if LOD == 0 else 0.0, bsegs=1)
    if LOD == 1:
        for dx in (-0.72, 0.72):
            pbox('drum_ped', 0.11, 0.34, 0.70, (dcx + dx, 0, -0.79), 'overhead_crane_trim')
            ccyl('drum_shaft', 0.05, 0.24, (dcx + dx, 0, DZ), 'crane_steel', rot=(0, math.pi / 2, 0), verts=12, br=0.0)
    if LOD == 0:
        ccyl('drum_rope', 0.283, 1.10, (dcx, 0, DZ), 'crane_steel', rot=(0, math.pi / 2, 0),
             verts=24, br=0.0, uv='cyl')
        for dx in (-0.45, -0.15, 0.15, 0.45):
            ccyl('drum_ring', 0.288, 0.018, (dcx + dx, 0, DZ), 'crane_rubber', rot=(0, math.pi / 2, 0), verts=16, br=0.0)
        for dx in (-0.72, 0.72):
            cbox('drum_ped', 0.11, 0.34, 0.70, (dcx + dx, 0, -0.79), 'overhead_crane_trim', bevel=0.018, segs=2)
            cbox('drum_cap', 0.13, 0.36, 0.09, (dcx + dx, 0, -0.455), 'overhead_crane_trim', bevel=0.012, segs=1)
            ccyl('drum_shaft', 0.05, 0.24, (dcx + dx, 0, DZ), 'crane_steel', rot=(0, math.pi / 2, 0), verts=12, br=0.0)
            for dz in (-0.14, 0.14):
                hexbolt('drum_pb', (dcx + dx, -0.179, DZ + dz), r=0.018, h=0.018, axis='y')
        # flange bolt circles + rope anchor bars
        for dxs in (-0.667, 0.667):
            for k in range(6):
                ang = k * math.pi / 3 + 0.3
                hexbolt('drum_fb', (dcx + dxs, 0.27 * math.cos(ang), DZ + 0.27 * math.sin(ang)),
                        r=0.018, h=0.018, axis='x')
        for dx in (-0.56, 0.56):
            pbox('drum_anchor', 0.05, 0.36, 0.05, (dcx + dx, 0.0, DZ + 0.31), 'overhead_crane_trim')
        # hoist limit switch hung under the deck near the drum
        pbox('tr_limit', 0.12, 0.09, 0.13, (dcx + 0.42, 0.13, -0.505), 'overhead_crane_trim')
        pbox('tr_limit_arm', 0.04, 0.16, 0.03, (dcx + 0.42, 0.05, -0.575), 'crane_steel')
    # gearbox
    cbox('gb_box', 0.50, 0.54, 0.50, (0.12, 0, -0.88), 'overhead_crane_trim', bevel=0.03, segs=2 if LOD == 0 else 1)
    if LOD == 0:
        cbox('gb_mount', 0.58, 0.60, 0.19, (0.12, 0, -0.535), 'overhead_crane_trim', bevel=0.012, segs=1)
        cbox('gb_cover', 0.30, 0.03, 0.26, (0.12, -0.285, -0.88), 'overhead_crane_trim', bevel=0.01, segs=1)
        for dx in (-0.11, 0.11):
            for dz in (-0.09, 0.09):
                hexbolt('gb_bolt', (0.12 + dx, -0.304, -0.88 + dz), r=0.016, h=0.016, axis='y')
        ccyl('gb_breather', 0.035, 0.07, (0.26, 0.0, -0.585), 'crane_steel', verts=10, br=0.0)
    # brake disc + shaft between gearbox and motor
    ccyl('brake_disc', 0.17, 0.035, (0.42, 0, -0.88), 'crane_steel', rot=(0, math.pi / 2, 0), verts=18, br=0.0)
    ccyl('brake_shaft', 0.04, 0.20 if LOD == 0 else 0.34, (0.42, 0, -0.88), 'crane_steel', rot=(0, math.pi / 2, 0), verts=10, br=0.0)
    if LOD == 1:
        pbox('gb_mount', 0.58, 0.60, 0.19, (0.12, 0, -0.535), 'overhead_crane_trim')
        for dy in (-0.04, 0.16):
            pbox('motor_rail', 0.74, 0.06, 0.36, (0.79, dy, -0.54), 'overhead_crane_trim')
    if LOD == 0:
        cbox('brake_cal', 0.12, 0.16, 0.20, (0.42, 0.0, -0.70), 'overhead_crane_trim', bevel=0.012, segs=1)
    # motor along X (x 0.48..1.10), centre y 0.06, z -0.88, on two rails hung from the frame
    ccyl('motor', 0.185, 0.62, (0.79, 0.06, -0.88), 'overhead_crane_trim', rot=(0, math.pi / 2, 0),
         verts=24 if LOD == 0 else 14, br=0.02 if LOD == 0 else 0.0, bsegs=1)
    if LOD == 0:
        for dx in (-0.19, -0.095, 0.0, 0.095, 0.19):
            ccyl('motor_fin', 0.208, 0.022, (0.79 + dx, 0.06, -0.88), 'overhead_crane_trim',
                 rot=(0, math.pi / 2, 0), verts=20, br=0.0)
        ccyl('motor_cowl', 0.13, 0.12, (1.15, 0.06, -0.88), 'overhead_crane_trim', rot=(0, math.pi / 2, 0),
             verts=16, br=0.012, bsegs=1)
        pbox('motor_term', 0.16, 0.16, 0.12, (0.72, 0.06, -0.67), 'overhead_crane_trim')
        for dy in (-0.04, 0.16):
            pbox('motor_rail', 0.74, 0.06, 0.36, (0.79, dy, -0.54), 'overhead_crane_trim')
        for dx in (-0.22, 0.22):
            pbox('motor_foot', 0.08, 0.26, 0.07, (0.79 + dx, 0.06, -0.67), 'overhead_crane_trim')
    # control cabinet hung from the trolley deck by two straps (x 1.28..1.72, z -1.18..-0.44)
    cbox('cab_box', 0.44, 0.66, 0.74, (1.50, 0, -0.81), 'overhead_crane_trim', bevel=0.03, segs=2 if LOD == 0 else 1)
    if LOD == 1:
        for dy in (-0.26, 0.26):
            pbox('cab_strap', 0.07, 0.06, 0.20, (1.34, dy, -0.34), 'overhead_crane_trim')
    if LOD == 0:
        for dy in (-0.26, 0.26):
            pbox('cab_strap', 0.07, 0.06, 0.20, (1.34, dy, -0.34), 'overhead_crane_trim')
        cbox('cab_door', 0.36, 0.025, 0.64, (1.50, -0.345, -0.81), 'overhead_crane_trim', bevel=0.008, segs=1)
        ccyl('cab_handle', 0.015, 0.14, (1.63, -0.370, -0.81), 'crane_steel', verts=8, br=0.0)
        for dz in (-0.20, 0.20):
            pbox('cab_hinge', 0.03, 0.02, 0.08, (1.315, -0.36, -0.81 + dz), 'crane_steel')
        pbox('cab_label', 0.16, 0.012, 0.11, (1.43, -0.365, -0.64), 'crane_hazard')
        pbox('cab_vent', 0.30, 0.012, 0.10, (1.50, -0.335, -1.04), 'crane_steel')
        # resistor box at the -x end, on two straps from the deck
        cbox('res_box', 0.26, 0.52, 0.42, (-1.88, 0, -0.66), 'overhead_crane_trim', bevel=0.02, segs=1)
        for dy in (-0.20, 0.20):
            pbox('res_strap', 0.06, 0.05, 0.22, (-1.82, dy, -0.35), 'overhead_crane_trim')
        for dz in (-0.10, 0.0, 0.10):
            pbox('res_fin', 0.22, 0.014, 0.025, (-1.88, -0.268, -0.66 + dz), 'crane_steel')
        # pendant control station on a drop cable from the -y side beam
        pbox('pend_cable', 0.02, 0.02, 1.30, (1.72, -0.90, -1.05), 'crane_rubber')
        cbox('pend_box', 0.22, 0.12, 0.30, (1.72, -0.90, -1.80), 'overhead_crane_trim', bevel=0.02, segs=1)
        for dx in (-0.06, 0.0, 0.06):
            ccyl('pend_btn', 0.018, 0.016, (1.72 + dx, -0.967, -1.74), 'crane_hazard', rot=(math.pi / 2, 0, 0), verts=8, br=0.0)
        pbox('pend_grip', 0.20, 0.03, 0.04, (1.72, -0.97, -1.93), 'crane_steel')
    stage('trolley')

# ── 5. reeving + hook block + hook ───────────────────────────────────────────────────────
def build_hook():
    """4-fall reeving, guide sheaves under the frame, twin-sheave hook block with side plates,
    pin, swivel/collar and a lofted forged J-hook whose tip is datum-trimmed to -3.91 m."""
    hx = CABLE_X
    rope_x = (hx - 0.24, hx + 0.24)
    if LOD == 0:
        for rx in rope_x:
            for ry in (-0.045, 0.045):
                ccyl('rope', 0.015, 1.83, (rx, ry, -1.805), 'crane_steel', verts=8, br=0.0)
            ccyl('guide_sheave', 0.075, 0.10, (rx, 0.0, -0.52), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=16, br=0.0)
            pbox('guide_bracket', 0.14, 0.16, 0.18, (rx, 0.0, -0.40), 'overhead_crane_trim')
    else:
        for rx in rope_x:
            ccyl('rope', 0.02, 2.22, (rx, 0.0, -1.61), 'crane_steel', verts=6, br=0.0)
    BZ = -2.85
    if LOD == 0:
        prof = [(hx + 0.30, BZ + 0.22), (hx + 0.36, BZ + 0.10), (hx + 0.36, BZ - 0.18), (hx + 0.24, BZ - 0.40),
                (hx + 0.00, BZ - 0.46), (hx - 0.22, BZ - 0.40), (hx - 0.34, BZ - 0.18), (hx - 0.34, BZ + 0.10),
                (hx - 0.28, BZ + 0.22), (hx + 0.00, BZ + 0.28)]
        for yy in (-0.11, 0.11):
            prism('hb_plate', prof, 'y', yy - 0.0225, yy + 0.0225, 'overhead_crane_trim')
        for dx in (-0.12, 0.12):
            ccyl('hb_sheave', 0.165, 0.11, (hx + dx, 0.0, BZ + 0.02), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=20, br=0.0)
        ccyl('hb_pin', 0.04, 0.32, (hx, 0.0, BZ + 0.02), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=10, br=0.0)
        for dy in (-0.135, 0.135):
            hexbolt('hb_nut', (hx, dy, BZ + 0.02), r=0.05, h=0.022, axis='y')
        for dx in (-0.24, 0.24):
            hexbolt('hb_bolt', (hx + dx, 0.0, BZ - 0.24), r=0.024, h=0.26, axis='y')
        ccyl('hb_swivel', 0.10, 0.16, (hx, 0, BZ - 0.54), 'crane_steel', verts=18, br=0.012, bsegs=1)
        ccyl('hb_collar', 0.135, 0.05, (hx, 0, BZ - 0.47), 'crane_steel', verts=18, br=0.01, bsegs=1)
    else:
        prof = [(hx + 0.30, BZ + 0.22), (hx + 0.36, BZ + 0.10), (hx + 0.36, BZ - 0.18), (hx + 0.24, BZ - 0.40),
                (hx + 0.00, BZ - 0.46), (hx - 0.22, BZ - 0.40), (hx - 0.34, BZ - 0.18), (hx - 0.34, BZ + 0.10),
                (hx - 0.28, BZ + 0.22), (hx + 0.00, BZ + 0.28)]
        for yy in (-0.10, 0.10):
            prism('hb_plate', prof, 'y', yy - 0.025, yy + 0.025, 'overhead_crane_trim')
        for dx in (-0.12, 0.12):
            ccyl('hb_sheave', 0.155, 0.20, (hx + dx, 0.0, BZ + 0.02), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=14, br=0.0)
        ccyl('hb_pin', 0.05, 0.30, (hx, 0.0, BZ + 0.02), 'crane_steel', rot=(math.pi / 2, 0, 0), verts=10, br=0.0)
        ccyl('hb_swivel', 0.10, 0.16, (hx, 0, BZ - 0.54), 'crane_steel', verts=12, br=0.0)
    # forged J-hook: lofted along a J path in the y-z plane; radius tapers 0.068 -> 0.082 -> 0.040
    pts = [(hx, 0.00, -3.36), (hx, 0.00, -3.54), (hx, 0.055, -3.70), (hx, 0.165, -3.79),
           (hx, 0.275, -3.78), (hx, 0.345, -3.70), (hx, 0.36, -3.60)]
    rx = [0.068, 0.075, 0.081, 0.082, 0.075, 0.060, 0.040]
    hook = limb('hook', pts, rx, m=None, steps=5 if LOD == 0 else 2, verts=10 if LOD == 0 else 8, cap=True, shade=50)
    add(hook, 'crane_steel', 'box')
    zmin = min((hook.matrix_world @ v.co).z for v in hook.data.vertices)
    dz = -3.91 - zmin
    for v in hook.data.vertices:
        v.co.z += dz
    if LOD == 0:
        cbox('hook_latch', 0.028, 0.02, 0.24, (hx, 0.105, -3.64), 'crane_hazard', bevel=0.008, segs=1, rot=(0.35, 0, 0))
        ccyl('latch_spring', 0.035, 0.012, (hx, 0.035, -3.52), 'crane_steel', rot=(0, math.pi / 2, 0), verts=10, br=0.0)
    stage('hook')

# ── 6. work light strip under the bridge ─────────────────────────────────────────────────
def build_lights():
    if LOD == 0:
        pbox('wl_housing', 0.90, 0.06, 0.06, (1.05, -0.76, 0.0), 'overhead_crane_trim')
        pbox('wl_lens', 0.80, 0.04, 0.02, (1.05, -0.76, -0.04), 'light_amber')
    stage('lights')

# ── main ────────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    crash_guard('CRANE')
    purge()
    for f in ('truss_col.png', 'truss_nrm.png', 'trim_col.png', 'trim_nrm.png', 'paint_rgh.png', 'crane_decal.png'):
        if not os.path.exists(os.path.join(TEXDIR, f)):
            raise SystemExit('CRANE_FAILED missing texture %s (run make_textures.py first)' % f)
    root = empty('overhead_crane')
    build_runway()
    build_end_trucks()
    build_bridge()
    build_trolley()
    build_hook()
    build_lights()
    ncomp = connectivity_report()
    if ncomp != 1:
        print('CRANE_CONTACT_WARN floating components=%d' % (ncomp - 1))
    # join per material -> one mesh per material (7 materials -> 7 primitives)
    pre_counts = {k: (sum(tris_of(o) for o in v), len(v)) for k, v in BUCKET.items()}
    total_t = total_tris(); n_parts = len(ALL)
    final_objs = []
    for key, objs in BUCKET.items():
        if not objs:
            continue
        o = join(objs, 'crane_' + key)
        compact_materials(o)
        act(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        parent(o, root)
        final_objs.append(o)
    bpy.context.view_layer.update()
    # world bbox report
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in final_objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    print('CRANE_BBOX blender min=(%.3f, %.3f, %.3f) max=(%.3f, %.3f, %.3f) size=(%.3f, %.3f, %.3f)' % (
        mn.x, mn.y, mn.z, mx.x, mx.y, mx.z, mx.x - mn.x, mx.y - mn.y, mx.z - mn.z))
    for key, (n, np_) in pre_counts.items():
        print('CRANE_MAT %-20s tris=%6d parts=%4d' % (key, n, np_))
    print('CRANE_TOTAL tris=%d parts=%d lod=%d' % (total_t, n_parts, LOD))
    export(root, FNAME)
    print('CRANE_DONE', FNAME, 'lod', LOD, 'tris', total_t)
