# WP-R5 launch_tower.glb — visible-coplanar cleanup (headless Blender, deterministic).
#
# Reads .scratch/latest/launch_tower.glb and writes out/launch_tower.glb.
# Every edit is a declarative geometry operation on world-space coordinates:
#
#  P1 platform_*  : deck top face is re-tiled so it no longer overlaps the 9 raised
#                   deck ribs (ribs become open-bottom collars welded onto the tiled
#                   deck top; top bevel strips next to the ribs are re-emitted as
#                   ngons with matching knot subdivision).  Exact same silhouette:
#                   deck top z=+0.18, rib tops z=+0.23, bevel b=0.06.
#  P2 platform_*  : buried corbel (bracket) top face sunk from +0.15 to +0.05
#                   (13 cm below the deck top, still hidden inside the 0.36 slab).
#  P3 brace_*     : the 0.82x0.82 clamp-seat plate at each bar end is thickened so
#                   both of its x faces sit 13.0 cm from the bar's x faces
#                   (was 3 cm outside / 11 cm inside -> 13 cm outside / 13 cm inside).
#  P4 brace_*_4_* : level-4 lower clamp seat top face (buried in platform_40 slab)
#                   lowered from 40.1285 to 39.97 (0.21 below deck top).
#  P5 brace_*_17_*: level-17 clamp seat outer y face pushed 13 cm outward
#                   (1.6676 -> 1.5376) to clear the column top-cap face at 1.675.
#  P6 arm_beam_*  : the 6 stiffener rings are resized to stand 15 cm proud of their
#                   beam segment (y/z); the ring that sat buried in segment 1 is
#                   moved to 7.90..8.22 along the arm; the buried end plate is
#                   shrunk to stay 16+ cm inside segment 4; the 4 carriage rollers
#                   are raised 13 cm so their top facet clears the bogie-box top.
#  P7 beam_*      : column top shortened 16 cm (hidden inside the 1.15x1.15 top cap,
#                   which stays at 146.02); the 5 octagonal splice collars are
#                   scaled radially x1.179 so their facets stand 14 cm proud of the
#                   octagonal column shaft (was 5.7 cm).
#  P8 cross_*     : the 4 column clamp sleeves grow in y (0.575 -> 0.74 half-extent)
#                   to clear platform_60's corbel faces (2.80/1.70) by 18-19 cm.
#  P9 cross_4     : the deep cross beam's top is lowered 20 cm (60.23 -> 60.03); it
#                   was exactly coincident with platform_60's rib tops (z-fight) and
#                   now sits 15 cm under the deck top, hidden in the slab.
#  P10 rail_*     : the 5 railing post bottom faces are lifted 3 mm (100.200 ->
#                   100.203) so they are no longer exactly coplanar with the base
#                   plate bottom faces (gate z-fight pairs).
#
# Run: PYTHONHASHSEED=0 blender --background --python fix_launch_tower.py -- <src.glb> <dst.glb>
import bpy, bmesh, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0])
DST = os.path.abspath(argv[1])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()

STATS = []


def log(msg):
    STATS.append(msg)
    print("FIX", msg)


def open_bm(name):
    o = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.normal_update()
    return o, bm


def close_bm(o, bm, name):
    # drop any vertex that lost all faces (e.g. deleted rib boxes)
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context='VERTS')
        log("%s: removed %d loose verts" % (name, len(loose)))
    bm.transform(o.matrix_world.inverted())
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def islands(bm, tol=4):
    """position-welded face islands -> list of (faces, bbox_min, bbox_max)."""
    key = {}
    vid = {}
    for v in bm.verts:
        k = (round(v.co.x, tol), round(v.co.y, tol), round(v.co.z, tol))
        vid[v] = key.setdefault(k, len(key))
    vf = {}
    for f in bm.faces:
        for v in f.verts:
            vf.setdefault(vid[v], []).append(f)
    seen = set()
    out = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack = [f]
        seen.add(f.index)
        fl = []
        while stack:
            cur = stack.pop()
            fl.append(cur)
            for v in cur.verts:
                for nf in vf[vid[v]]:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        xs = [v.co.x for ff in fl for v in ff.verts]
        ys = [v.co.y for ff in fl for v in ff.verts]
        zs = [v.co.z for ff in fl for v in ff.verts]
        out.append((fl, (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))))
    return out


# ===================================================================== platforms
RIB_Y = [(-6.88, -6.72), (-5.18, -5.02), (-3.48, -3.32), (-1.78, -1.62), (-0.08, 0.08),
         (1.62, 1.78), (3.32, 3.48), (5.02, 5.18), (6.72, 6.88)]
PLATFORMS = ['platform_20', 'platform_40', 'platform_60', 'platform_80', 'platform_100', 'platform_120']


def fix_platform(name):
    o, bm = open_bm(name)
    z0 = round(o.matrix_world.translation.z, 3)
    ZD = z0 + 0.18          # deck top
    ZR = z0 + 0.23          # rib top
    # ---- classify faces to delete
    del_faces = []
    n_rib = 0
    n_top = 0
    n_bev = 0
    sm_top = sm_rib = sm_bev = False
    for f in bm.faces:
        vs = [v.co for v in f.verts]
        xs = [p.x for p in vs]; ys = [p.y for p in vs]; zs = [p.z for p in vs]
        # rib box quads: |x| <= 10.5, y inside a rib band, z in [0.16,0.24]
        if max(abs(x) for x in xs) <= 10.5 + 1e-4 and min(zs) >= z0 + 0.16 - 1e-4 and max(zs) <= z0 + 0.24 + 1e-4:
            if any(min(ys) >= ya - 1e-4 and max(ys) <= yb + 1e-4 for ya, yb in RIB_Y):
                del_faces.append(f); n_rib += 1; sm_rib = f.smooth
                continue
        # slab top face (2 tris at z0+0.18, +z)
        if f.normal.z > 0.99 and all(abs(z - ZD) < 1e-4 for z in zs):
            del_faces.append(f); n_top += 1; sm_top = f.smooth
            continue
        # top bevel strips next to y=+-7.94: n=(0,+-0.7071,0.7071), all z >= z0+0.12, |y| >= 7.93
        if abs(f.normal.z - 0.70711) < 0.01 and all(z >= z0 + 0.11 for z in zs) and all(abs(y) >= 7.93 for y in ys) \
                and (min(ys) > 7.0 or max(ys) < -7.0):
            del_faces.append(f); n_bev += 1; sm_bev = f.smooth
            continue
    assert (n_rib, n_top, n_bev) == (108, 2, 4), (name, n_rib, n_top, n_bev)
    bmesh.ops.delete(bm, geom=del_faces, context='FACES')

    # ---- vertex cache (reuse existing welded verts by rounded coordinate)
    cache = {}
    for v in bm.verts:
        cache[(round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5))] = v

    def V(x, y, z):
        k = (round(x, 5), round(y, 5), round(z, 5))
        v = cache.get(k)
        if v is None:
            v = bm.verts.new((x, y, z))
            cache[k] = v
        return v

    def add_face(pts, mat, outward, smooth=False):
        vs = [V(*p) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = mat
        f.smooth = smooth
        bm.normal_update()
        if f.normal.dot(Vector(outward)) < 0:
            f.normal_flip()
            bm.normal_update()
        return f

    X0, X1 = -10.94, 10.94      # deck top outer rect (bevel inner edge)
    XI0, XI1 = -10.5, 10.5      # rib span
    Y0, Y1 = -7.94, 7.94
    mat_deck, mat_rib = 0, 1

    # deck top bands: two full-height side strips (ngons) + 10 inner bands (quads)
    knots = [Y0]
    for ya, yb in RIB_Y:
        knots += [ya, yb]
    knots += [Y1]
    # left strip (x in [X0, XI0]) with inner edge subdivided at all knots
    pts = [(X0, Y0, ZD), (XI0, Y0, ZD)] + [(XI0, y, ZD) for y in knots[1:-1]] + \
          [(XI0, Y1, ZD), (X0, Y1, ZD)]
    add_face(pts, mat_deck, (0, 0, 1), smooth=sm_top)
    pts = [(XI1, Y0, ZD), (X1, Y0, ZD), (X1, Y1, ZD), (XI1, Y1, ZD)] + \
          [(XI1, y, ZD) for y in reversed(knots[1:-1])]
    add_face(pts, mat_deck, (0, 0, 1), smooth=sm_top)
    # inner bands: y from knots[0]..knots[1] then each gap between ribs
    bands = [(knots[0], knots[1])]
    for i in range(len(RIB_Y) - 1):
        bands.append((RIB_Y[i][1], RIB_Y[i + 1][0]))
    bands.append((RIB_Y[-1][1], knots[-1]))
    assert len(bands) == 10
    for ya, yb in bands:
        add_face([(XI0, ya, ZD), (XI1, ya, ZD), (XI1, yb, ZD), (XI0, yb, ZD)], mat_deck, (0, 0, 1), smooth=sm_top)

    # top bevel strips along y = +-7.94, inner edge split at x = +-10.5 (outer edge single)
    ZB = z0 + 0.12
    for sy, oy in ((-1.0, -8.0), (1.0, 8.0)):
        yi = sy * 7.94
        pts = [(X0, yi, ZD), (XI0, yi, ZD), (XI1, yi, ZD), (X1, yi, ZD), (X1, oy, ZB), (X0, oy, ZB)]
        add_face(pts, mat_deck, (0, sy * 0.7071, 0.7071), smooth=sm_bev)

    # ribs: open-bottom collars (4 walls + top), welded onto the deck top hole edge
    for ya, yb in RIB_Y:
        add_face([(XI0, ya, ZR), (XI1, ya, ZR), (XI1, yb, ZR), (XI0, yb, ZR)], mat_rib, (0, 0, 1), smooth=sm_rib)
        add_face([(XI0, ya, ZD), (XI1, ya, ZD), (XI1, ya, ZR), (XI0, ya, ZR)], mat_rib, (0, -1, 0), smooth=sm_rib)
        add_face([(XI0, yb, ZD), (XI0, yb, ZR), (XI1, yb, ZR), (XI1, yb, ZD)], mat_rib, (0, 1, 0), smooth=sm_rib)
        add_face([(XI0, ya, ZD), (XI0, ya, ZR), (XI0, yb, ZR), (XI0, yb, ZD)], mat_rib, (-1, 0, 0), smooth=sm_rib)
        add_face([(XI1, ya, ZD), (XI1, yb, ZD), (XI1, yb, ZR), (XI1, ya, ZR)], mat_rib, (1, 0, 0), smooth=sm_rib)

    # ---- P2: corbel top face 0.15 -> 0.05 (4 brackets, buried 13 cm under deck top)
    n_corb = 0
    for v in bm.verts:
        c = v.co
        if abs(c.z - (z0 + 0.15)) < 1e-4 and 6.0 <= abs(c.x) <= 7.5 and 1.65 <= abs(c.y) <= 2.85:
            c.z = z0 + 0.05
            n_corb += 1
    assert n_corb == 48, (name, n_corb)
    close_bm(o, bm, name)
    log("%s: ribs rebuilt (9), deck top re-tiled, corbel tops sunk (%d verts) smooth(top/rib/bev)=%s/%s/%s" % (
        name, n_corb, sm_top, sm_rib, sm_bev))


for p in PLATFORMS:
    fix_platform(p)


# ======================================================================= braces
def fix_brace(name, sink_top=None, push_y=None):
    o, bm = open_bm(name)
    plate_verts = set()
    bar_x = [1e9, -1e9]
    for f in bm.faces:
        if f.material_index == 1:
            for v in f.verts:
                plate_verts.add(v)
        else:
            for v in f.verts:
                bar_x[0] = min(bar_x[0], v.co.x)
                bar_x[1] = max(bar_x[1], v.co.x)
    pxs = [v.co.x for v in plate_verts]
    pmin, pmax = min(pxs), max(pxs)
    xbar0, xbar1 = bar_x
    left_type = pmin < xbar0 - 1e-3
    right_type = pmax > xbar1 + 1e-3
    assert left_type != right_type, (name, pmin, pmax, xbar0, xbar1)
    n = 0
    for v in plate_verts:
        x = v.co.x
        if left_type:
            v.co.x = (xbar0 - 0.13) if abs(x - pmin) < 1e-3 else (xbar0 + 0.13)
        else:
            v.co.x = (xbar1 + 0.13) if abs(x - pmax) < 1e-3 else (xbar1 - 0.13)
        n += 1
    assert n >= 16, (name, n)   # 2 plates (unwelded 6-quad soup: 24 verts each, welded: 8)
    if sink_top is not None:
        cand = [v for v in plate_verts if abs(v.co.z - sink_top) < 0.03]
        assert len(cand) >= 4, (name, len(cand), sorted(set(round(v.co.z, 4) for v in plate_verts)))
        for v in cand:
            v.co.z = sink_top - 0.16
    if push_y is not None:
        m = 0
        for v in plate_verts:
            if 1.60 < abs(v.co.y) < 1.72:
                v.co.y = math.copysign(1.5376, v.co.y)
                m += 1
        assert m >= 8, (name, m)
    close_bm(o, bm, name)
    log("%s: seat plates thickened to 0.26 (outer %.2f/%.2f)%s%s" % (
        name, pmin, pmax, "" if sink_top is None else " top sunk to %.3f" % (sink_top - 0.16),
        "" if push_y is None else " y face -> 1.5376"))


br_count = 0
for side in ('left', 'right'):
    for lvl in range(18):
        for k in (0, 1):
            nm = "brace_%s_%d_%d" % (side, lvl, k)
            sink = 40.1285 if lvl == 4 else None
            push = True if lvl == 17 else None
            fix_brace(nm, sink_top=sink, push_y=push)
            br_count += 1
assert br_count == 72

# ==================================================================== arm_beam
def fix_arm_beam(name, sgn):
    o, bm = open_bm(name)
    isl = islands(bm)
    beams = []       # 44-face m0 boxes that are beam segments (u extent > 5)
    collars = []     # 12-face m1 boxes
    rollers = []     # 116-face m1 cylinders
    endplate = []
    for fl, mn, mx in isl:
        nf = len(fl)
        mats = set(f.material_index for f in fl)
        u0, u1 = sorted((sgn * mn[0], sgn * mx[0]))
        if nf == 44 and mats == {0} and (u1 - u0) > 5.0:
            beams.append((u0, u1, mn[1], mx[1], mn[2], mx[2]))
        elif nf == 12 and mats == {1}:
            collars.append((u0, u1, mn[1], mx[1], mn[2], mx[2], fl))
        elif nf == 116 and mats == {1}:
            rollers.append(fl)
        elif nf == 44 and mats == {0} and 0.25 < (u1 - u0) < 0.4 and abs(mn[1] + mx[1]) < 1e-6:
            endplate.append((u0, u1, mn[1], mx[1], mn[2], mx[2], fl))
    assert len(beams) == 4 and len(collars) ==6 and len(rollers) == 4 and len(endplate) == 1, \
        (name, len(beams), len(collars), len(rollers), len(endplate))
    beams.sort()
    # ---- collars: pick host segment by x containment of collar centre
    PAD = 0.15
    for (u0, u1, y0, y1, z0, z1, fl) in collars:
        uc = 0.5 * (u0 + u1)
        host = None
        for b in beams:
            if b[0] <= uc <= b[1]:
                host = b
        assert host is not None, (name, u0, u1)
        by0, by1, bz0, bz1 = host[2], host[3], host[4], host[5]
        zc = 0.5 * (z0 + z1)
        # new half extents
        ny = 0.5 * (by1 - by0) + PAD
        nz = 0.5 * (bz1 - bz0) + PAD
        oy = 0.5 * abs(y1 - y0)
        oz = 0.5 * abs(z1 - z0)
        # the buried ring (u 8.04..8.36) is shifted 0.14 back along the arm
        ushift = 0.0
        if abs(u0 - 8.04) < 1e-3:
            ushift = -0.14
        for v in {v for f in fl for v in f.verts}:
            v.co.y = v.co.y * (ny / oy)
            v.co.z = zc + (v.co.z - zc) * (nz / oz)
            v.co.x = sgn * (sgn * v.co.x + ushift)
    # ---- end plate: shrink to 16+ cm inside segment 4
    (u0, u1, y0, y1, z0, z1, fl) = endplate[0]
    host = beams[-1]
    bz0, bz1 = host[4], host[5]
    zc = 0.5 * (z0 + z1)
    ty = 0.36
    tz = 0.45
    for v in {v for f in fl for v in f.verts}:
        v.co.y = v.co.y * (ty / (0.5 * abs(y1 - y0)))
        v.co.z = zc + (v.co.z - zc) * (tz / (0.5 * abs(z1 - z0)))
    # ---- rollers: raise 13 cm
    for fl in rollers:
        for v in {v for f in fl for v in f.verts}:
            v.co.z += 0.13
    close_bm(o, bm, name)
    log("%s: 6 stiffener rings grown to +%.2f proud; buried ring shifted; end plate shrunk; 4 rollers +0.13" % (name, PAD))


fix_arm_beam('arm_beam_0', 1.0)
fix_arm_beam('arm_beam_1', -1.0)

# ========================================================================= beams
def fix_beam(name):
    o, bm = open_bm(name)
    isl = islands(bm)
    column = None
    collars = []
    for fl, mn, mx in isl:
        nf = len(fl)
        mats = set(f.material_index for f in fl)
        if nf == 92 and mats == {0}:
            column = (fl, mn, mx)
        elif nf == 28 and mats == {1}:
            collars.append((fl, mn, mx))
    assert column is not None and len(collars) == 5, (name, len(collars))
    fl, cmn, cmx = column
    cx, cy = 0.5 * (cmn[0] + cmx[0]), 0.5 * (cmn[1] + cmx[1])
    # column top: shorten 16 cm (hidden inside the top cap which ends at 146.02)
    n = 0
    for v in {v for f in fl for v in f.verts}:
        if v.co.z > 145.9:
            v.co.z -= 0.16
            n += 1
    assert n >= 12, (name, n)
    # collars: radial scale 1.179 about column centre (apothem 0.4619 -> 0.5447)
    F = 1.179
    m = 0
    for cfl, mn, mx in collars:
        ccx, ccy = 0.5 * (mn[0] + mx[0]), 0.5 * (mn[1] + mx[1])
        for v in {v for f in cfl for v in f.verts}:
            v.co.x = ccx + (v.co.x - ccx) * F
            v.co.y = ccy + (v.co.y - ccy) * F
            m += 1
    close_bm(o, bm, name)
    log("%s: column top -0.16 (%d verts), 5 octagonal collars x%.3f (apothem 0.462->0.545)" % (name, n, F))


for side in ('left', 'right'):
    for sx in (2.25, -2.25):
        for sy in (2.25, -2.25):
            fix_beam("beam_%s_%s_%s" % (side, sx, sy))

# ========================================================================= cross
def fix_cross(name):
    o, bm = open_bm(name)
    isl = islands(bm)
    beam = None
    clamps = []
    for fl, mn, mx in isl:
        nf = len(fl)
        mats = set(f.material_index for f in fl)
        if nf == 44 and mats == {1}:
            beam = (fl, mn, mx)
        elif nf == 12 and mats == {0} and 0.9 < (mx[0] - mn[0]) < 1.4 and 0.9 < (mx[1] - mn[1]) < 1.4:
            clamps.append((fl, mn, mx))
    assert beam is not None and len(clamps) == 4, (name, len(clamps) if beam else -1)
    # clamps: only cross_4 shares a height with platform_60 (corbel faces at y=1.70/2.80):
    # grow its 4 clamp sleeves in y (0.575 -> 0.76 half extent => faces at 1.49/3.01;
    # clear of the column faces 1.845/2.655, corbel faces 1.70/2.80 and rib walls 1.62/1.78).
    NG = 0.76 / 0.575
    if name == 'cross_4':
        for cfl, mn, mx in clamps:
            cy = 0.5 * (mn[1] + mx[1])
            for v in {v for f in cfl for v in f.verts}:
                v.co.y = cy + (v.co.y - cy) * NG
    else:
        NG = 1.0
    if name == 'cross_4':
        # lower the deep beam top 20 cm (was exactly flush with platform_60 rib tops)
        n = 0
        for v in {v for f in beam[0] for v in f.verts}:
            if v.co.z > 60.16:
                v.co.z -= 0.20
                n += 1
        assert 4 <= n <= 24, n
    close_bm(o, bm, name)
    log("%s: 4 clamp sleeves y x%.3f%s" % (name, NG, " ; beam top -0.20" if name == 'cross_4' else ""))


for i in range(12):
    fix_cross("cross_%d" % i)

# ========================================================================= rails
for z in (20, 40, 60, 80, 100, 120):
    for s in (-1, 1):
        name = "rail_%d_%d" % (z, s)
        o, bm = open_bm(name)
        zmin = min(v.co.z for v in bm.verts)
        targets = set()
        for f in bm.faces:
            if f.material_index == 0:
                for v in f.verts:
                    if abs(v.co.z - zmin) < 1e-5:
                        targets.add(v)
        # 5 post boxes -> 5 bottom quads (welded 4 verts each = 20, unwelded soup: 60)
        assert len(targets) in (20, 60), (name, len(targets))
        for v in targets:
            v.co.z += 0.003
        close_bm(o, bm, name)
log("rails: 12 objects x 5 railing-post bottoms lifted 3 mm")

# ========================================================================= write
# export
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True)
print("FIX_DONE", DST, os.path.getsize(DST))
