# NPC stand-in builder for RED STARBASE — 4 poses x 2 outfits x LOD0/LOD1.
#
# Deliberately NOT an EVA pressure suit: a colonist worker at 1.75 m — soft cap /
# hard hat, jacket with collar, cargo trousers, tool belt, boots, and a job pack
# (engineer roll-pack vs miner twin-canister rig).  Facing Blender +Y (exports to
# glTF -Z), metres, z up, origin on the ground under the feet.
#
# Run (cwd = this directory):
#   RSB_OUT="$PWD/out" PYTHONHASHSEED=0 ../../../.scratch/blender/squashfs-root/AppRun \
#       --background --python build_npc.py
import os, sys, math, bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'tools', 'blender')))
from rsbkit import (OUT, TAU, mat, rbox, ball, cyl, cone, torus, band, limb,
                    empty, parent, purge, export, bool_op, smooth_angle, crash_guard,
                    join, compact_materials)

POSES = ('stand', 'wave', 'carry', 'point')
OUTFITS = ('engineer', 'miner')
LODS = ('lod0', 'lod1')


def mats_for(outfit):
    if outfit == 'engineer':
        return {
            'cloth': mat('npc_eng_cloth', (0.84, 0.82, 0.76), rough=0.74, metal=0.0),
            'gear':  mat('npc_eng_gear',  (0.16, 0.24, 0.38), rough=0.56, metal=0.12),
            'skin':  mat('npc_eng_skin',  (0.67, 0.47, 0.35), rough=0.52, metal=0.0),
        }
    return {
        'cloth': mat('npc_min_cloth', (0.90, 0.33, 0.045), rough=0.70, metal=0.0),
        'gear':  mat('npc_min_gear',  (0.115, 0.115, 0.125), rough=0.66, metal=0.10),
        'skin':  mat('npc_min_skin',  (0.48, 0.31, 0.22), rough=0.52, metal=0.0),
    }


# ── pose skeleton ────────────────────────────────────────────────────────────
# Coordinates: front +Y, up +Z, character's right +X.
# lean: torso path y offsets at z [0.98, 1.095, 1.27, 1.42]; dz lowers the pelvis.
def pose_data(pose):
    if pose == 'stand':
        return dict(dz=0.0, lean=[0.005, 0.005, 0.010, 0.014],
                    head_yaw=0.10, head_pitch=-0.02, head_dy=0.012,
                    sh={'R': Vector((0.205, 0.015, 1.415)), 'L': Vector((-0.205, 0.015, 1.415))},
                    el={'R': Vector((0.252, 0.000, 1.152)), 'L': Vector((-0.252, 0.005, 1.148))},
                    wr={'R': Vector((0.238, 0.072, 0.902)), 'L': Vector((-0.238, 0.060, 0.900))},
                    hand={'R': ('relaxed', (0.02, 0.18, -0.98), (0.0, 1.0, 0.0)),
                          'L': ('relaxed', (-0.02, 0.18, -0.98), (0.0, 1.0, 0.0))},
                    hip={'R': Vector((0.085, 0.005, 0.895)), 'L': Vector((-0.085, 0.005, 0.895))},
                    kn={'R': Vector((0.118, 0.000, 0.505)), 'L': Vector((-0.118, 0.035, 0.505))},
                    an={'R': Vector((0.125, -0.010, 0.115)), 'L': Vector((-0.130, 0.025, 0.115))},
                    fyaw={'R': -0.12, 'L': 0.14}, prop='clipboard')
    if pose == 'wave':
        return dict(dz=0.0, lean=[0.005, 0.008, 0.014, 0.022],
                    head_yaw=-0.06, head_pitch=0.03, head_dy=0.018,
                    sh={'R': Vector((0.205, 0.022, 1.415)), 'L': Vector((-0.205, 0.022, 1.415))},
                    el={'R': Vector((0.362, 0.050, 1.625)), 'L': Vector((-0.345, -0.015, 1.205))},
                    wr={'R': Vector((0.335, 0.085, 1.862)), 'L': Vector((-0.190, 0.082, 1.045))},
                    hand={'R': ('open', (0.02, 0.14, 0.99), (0.0, 1.0, 0.0)),
                          'L': ('relaxed', (0.10, 0.30, -0.95), (0.0, 1.0, 0.0))},
                    hip={'R': Vector((0.085, 0.005, 0.895)), 'L': Vector((-0.085, 0.010, 0.895))},
                    kn={'R': Vector((0.118, 0.000, 0.505)), 'L': Vector((-0.125, 0.030, 0.505))},
                    an={'R': Vector((0.130, -0.015, 0.115)), 'L': Vector((-0.145, 0.035, 0.115))},
                    fyaw={'R': -0.14, 'L': 0.22}, prop=None)
    if pose == 'carry':
        return dict(dz=-0.035, lean=[0.004, -0.008, -0.026, -0.044],
                    head_yaw=0.0, head_pitch=-0.10, head_dy=-0.030,
                    sh={'R': Vector((0.205, -0.018, 1.380)), 'L': Vector((-0.205, -0.018, 1.380))},
                    el={'R': Vector((0.310, 0.075, 1.130)), 'L': Vector((-0.310, 0.075, 1.130))},
                    wr={'R': Vector((0.190, 0.268, 1.095)), 'L': Vector((-0.190, 0.268, 1.095))},
                    hand={'R': ('grip', (0.0, 0.98, 0.10), (-1.0, 0.0, 0.0)),
                          'L': ('grip', (0.0, 0.98, 0.10), (1.0, 0.0, 0.0))},
                    hip={'R': Vector((0.095, 0.000, 0.860)), 'L': Vector((-0.095, 0.000, 0.860))},
                    kn={'R': Vector((0.135, 0.070, 0.495)), 'L': Vector((-0.135, 0.070, 0.495))},
                    an={'R': Vector((0.140, 0.005, 0.115)), 'L': Vector((-0.140, 0.005, 0.115))},
                    fyaw={'R': -0.16, 'L': 0.16}, prop='crate')
    # point
    return dict(dz=-0.012, lean=[0.006, 0.020, 0.036, 0.050],
                head_yaw=-0.30, head_pitch=-0.04, head_dy=0.058,
                sh={'R': Vector((0.205, 0.045, 1.403)), 'L': Vector((-0.205, 0.036, 1.403))},
                el={'R': Vector((0.238, 0.305, 1.428)), 'L': Vector((-0.272, 0.020, 1.150))},
                wr={'R': Vector((0.226, 0.556, 1.408)), 'L': Vector((-0.252, 0.078, 0.905))},
                hand={'R': ('point', (0.03, 0.995, 0.02), (0.0, 0.0, -1.0)),
                      'L': ('relaxed', (0.02, 0.18, -0.98), (0.0, 1.0, 0.0))},
                hip={'R': Vector((0.085, -0.020, 0.883)), 'L': Vector((-0.085, 0.030, 0.883))},
                kn={'R': Vector((0.120, -0.045, 0.505)), 'L': Vector((-0.125, 0.135, 0.505))},
                an={'R': Vector((0.135, -0.090, 0.115)), 'L': Vector((-0.140, 0.140, 0.115))},
                fyaw={'R': -0.10, 'L': 0.16}, prop=None)


def hand_frame(D, N):
    d = Vector(D).normalized()
    n = Vector(N)
    n = n - d * n.dot(d)
    if n.length < 1e-5:
        n = Vector((0, 0, 1))
        n = n - d * n.dot(d)
    n.normalize()
    u = d.cross(n).normalized()
    v = u.cross(d).normalized()
    R = Matrix((u, d, v)).transposed()
    return R, R.to_euler()


def build_hand(tag, side, W, D, N, mode, MS, hand_key, lod, root, add):
    """Hand in a local frame: +Y = finger direction, +Z = palm normal."""
    R, Re = hand_frame(D, N)
    def lp(x, y, z):
        return W + R @ Vector((x, y, z))
    mh = MS[hand_key]
    thumb = -1.0 if side == 'R' else 1.0
    bevel = 0.016 if lod == 'lod0' else 0.010
    seg = 1
    add(rbox('hand_%s_palm_%s' % (side, tag), 0.082, 0.104, 0.030, lp(0, 0.040, 0),
             mh, bevel_r=bevel, segs=seg, rot=Re))
    if lod == 'lod0':
        add(rbox('hand_%s_thumb_%s' % (side, tag), 0.022, 0.056, 0.022,
                 lp(thumb * 0.050, 0.052, 0.004), mh, bevel_r=0.008, segs=1,
                 rot=Re))
    if lod == 'lod1':
        # keep the silhouette length of an open / pointing hand with one block
        if mode == 'open':
            add(rbox('hand_%s_fingers_%s' % (side, tag), 0.060, 0.076, 0.022,
                     lp(0, 0.126, 0.0), mh, bevel_r=0.007, segs=1, rot=Re))
        elif mode == 'point':
            add(rbox('hand_%s_index_%s' % (side, tag), 0.020, 0.100, 0.020,
                     lp(thumb * 0.030, 0.140, 0.002), mh, bevel_r=0.007, segs=1, rot=Re))
        return
    if mode == 'open':
        lx = (-0.032, -0.011, 0.011, 0.032)
        ll = (0.068, 0.080, 0.076, 0.060)
        for i, (x, L) in enumerate(zip(lx, ll)):
            add(rbox('hand_%s_fing%d_%s' % (side, i, tag), 0.018, L, 0.020,
                     lp(x, 0.086 + L * 0.5, 0.0), mh, bevel_r=0.007, segs=1, rot=Re))
    elif mode == 'point':
        # index finger extended along +Y on the thumb side, three curled
        add(rbox('hand_%s_index_%s' % (side, tag), 0.019, 0.104, 0.020,
                 lp(thumb * 0.030, 0.140, 0.002), mh, bevel_r=0.007, segs=1, rot=Re))
        for i, x in enumerate((thumb * -0.010, thumb * 0.010, thumb * 0.030)):
            add(rbox('hand_%s_curl%d_%s' % (side, i, tag), 0.019, 0.048, 0.024,
                     lp(-x, 0.100, -0.008), mh, bevel_r=0.006, segs=1, rot=Re))
    elif mode == 'grip':
        for i, x in enumerate((-0.030, -0.010, 0.010, 0.030)):
            add(rbox('hand_%s_grip%d_%s' % (side, i, tag), 0.019, 0.050, 0.022,
                     lp(x, 0.100, 0.006), mh, bevel_r=0.006, segs=1, rot=Re))
    else:  # relaxed
        for i, x in enumerate((-0.030, -0.010, 0.010, 0.030)):
            add(rbox('hand_%s_fing%d_%s' % (side, i, tag), 0.019, 0.050, 0.022,
                     lp(x, 0.106, -0.010), mh, bevel_r=0.006, segs=1, rot=Re))
            add(rbox('hand_%s_tip%d_%s' % (side, i, tag), 0.018, 0.036, 0.020,
                     lp(x, 0.132, -0.026), mh, bevel_r=0.006, segs=1, rot=Re))


def build_arm(tag, side, sh, el, wr, mode, D, N, MS, hand_key, lod, root, add):
    cloth, gear = MS['cloth'], MS['gear']
    lo = lod == 'lod0'
    vseg = 12 if lo else 6
    stp = 3 if lo else 2
    a1 = (el - sh).normalized()
    a2 = (wr - el).normalized()
    d1 = a1
    add(ball('sh_%s_%s' % (side, tag), 0.073, tuple(sh), cloth,
             segs=10 if lo else 6, rings=6 if lo else 4))
    mid = sh.lerp(el, 0.5)
    mid.y += 0.012 * (1 if lo else 0)
    add(limb('uarm_%s_%s' % (side, tag), [tuple(sh), tuple(mid), tuple(el)],
             [0.062, 0.059, 0.052], [0.060, 0.057, 0.050], cloth,
             steps=stp, verts=vseg))
    add(ball('el_%s_%s' % (side, tag), 0.052, tuple(el), cloth,
             segs=10 if lo else 6, rings=6 if lo else 4))
    mid2 = el.lerp(wr, 0.5)
    add(limb('farm_%s_%s' % (side, tag), [tuple(el), tuple(mid2), tuple(wr)],
             [0.051, 0.047, 0.039], [0.049, 0.045, 0.037], cloth,
             steps=stp, verts=vseg))
    if lo:
        add(torus('shseam_%s_%s' % (side, tag), tuple(sh + a1 * 0.035), tuple(a1),
                  tuple(Vector((0, 1, 0.2))), 0.066, 0.009, gear, maj=10, mino=4))
        add(torus('cuff_%s_%s' % (side, tag), tuple(wr - a2 * 0.012), tuple(a2),
                  tuple(Vector((0, 1, 0.2))), 0.040, 0.010, gear, maj=10, mino=4))
        add(rbox('armpatch_%s_%s' % (side, tag), 0.014, 0.062, 0.040,
                 tuple(sh.lerp(el, 0.42) + Vector((0.052 if side == 'R' else -0.052, 0.015, 0.0))),
                 gear, bevel_r=0.005, segs=1))
    W = wr + a2 * 0.006
    build_hand(tag, side, W, D, N, mode, MS, hand_key, lod, root, add)


def build_leg(tag, side, hip, kn, an, fyaw, MS, lod, root, add):
    cloth, gear = MS['cloth'], MS['gear']
    lo = lod == 'lod0'
    vseg = 12 if lo else 6
    stp = 3 if lo else 2
    add(limb('thigh_%s_%s' % (side, tag), [tuple(hip), tuple(hip.lerp(kn, 0.5)), tuple(kn)],
             [0.086, 0.082, 0.068], [0.092, 0.087, 0.072], gear, steps=stp, verts=vseg))
    add(ball('knee_%s_%s' % (side, tag), 0.067, tuple(kn), gear,
             segs=10 if lo else 6, rings=6 if lo else 4))
    add(limb('shin_%s_%s' % (side, tag), [tuple(kn), tuple(kn.lerp(an, 0.5)), tuple(an)],
             [0.066, 0.060, 0.049], [0.070, 0.062, 0.050], gear, steps=stp, verts=vseg))
    a2 = (an - kn).normalized()
    if lo:
        add(band('kneepad_%s_%s' % (side, tag), tuple(kn), tuple(a2), (1, 0, 0),
                 0.077, 0.118, 0.015, cloth, arc=1.75, center_dir=(0, 1, 0.10), nseg=20))
        # cargo pocket on the outer thigh
        sx = 1.0 if side == 'R' else -1.0
        pt = hip.lerp(kn, 0.55)
        add(rbox('cargopkt_%s_%s' % (side, tag), 0.030, 0.100, 0.118,
                 (pt.x + sx * 0.082, pt.y + 0.008, pt.z), cloth, bevel_r=0.010, segs=1))
        add(rbox('cargoflap_%s_%s' % (side, tag), 0.035, 0.105, 0.028,
                 (pt.x + sx * 0.083, pt.y + 0.008, pt.z + 0.055), gear,
                 bevel_r=0.008, segs=1))
    # boot: sole, upper, toe cap, collar — yawed about the ankle
    cz, sz = math.cos(fyaw), math.sin(fyaw)
    def bo(dx, dy, dz):
        return (an.x + dx * cz - dy * sz, an.y + dx * sz + dy * cz, an.z + dz)
    add(rbox('sole_%s_%s' % (side, tag), 0.105, 0.262, 0.042, bo(0, 0.045, -0.094),
             gear, bevel_r=0.016, segs=1, rot=(0, 0, fyaw)))
    add(rbox('boot_%s_%s' % (side, tag), 0.100, 0.215, 0.090, bo(0, 0.028, -0.030),
             gear, bevel_r=0.032, segs=2 if lo else 1, rot=(0, 0, fyaw)))
    add(rbox('toecap_%s_%s' % (side, tag), 0.102, 0.075, 0.062, bo(0, 0.132, -0.052),
             gear, bevel_r=0.024, segs=1, rot=(0, 0, fyaw)))
    add(rbox('bootcuff_%s_%s' % (side, tag), 0.108, 0.125, 0.048, bo(0, 0.010, 0.006),
             cloth, bevel_r=0.020, segs=1, rot=(0, 0, fyaw)))
    if lo:
        for k in range(2):
            add(rbox('lace%d_%s_%s' % (k, side, tag), 0.055, 0.012, 0.010,
                     bo(0, 0.070 + k * 0.028, -0.020 + k * 0.018), cloth,
                     bevel_r=0.003, segs=1, rot=(0, 0, fyaw)))


def build_head(tag, yaw, pitch, HC, outfit, MS, lod, root, add):
    skin, cloth, gear = MS['skin'], MS['cloth'], MS['gear']
    lo = lod == 'lod0'
    Rz = Matrix.Rotation(yaw, 3, 'Z')
    Rx = Matrix.Rotation(pitch, 3, 'X')
    Rh = Rz @ Rx
    Re = Rh.to_euler()
    def hp(x, y, z):
        return HC + Rh @ Vector((x, y, z))
    add(ball('skull_%s' % tag, 0.102, tuple(HC), skin,
             segs=16 if lo else 6, rings=9 if lo else 4, scale=(0.92, 1.0, 1.08)))
    add(rbox('jaw_%s' % tag, 0.125, 0.115, 0.085, tuple(hp(0, 0.022, -0.068)),
             skin, bevel_r=0.034, segs=2 if lo else 1, rot=Re))
    add(ball('nose_%s' % tag, 0.022, tuple(hp(0, 0.100, -0.012)), skin,
             segs=10 if lo else 6, rings=5 if lo else 3, scale=(0.85, 1.15, 0.95)))
    if lo:
        for s in (-1, 1):
            add(ball('ear_%d_%s' % (s, tag), 0.021, tuple(hp(s * 0.094, 0.0, -0.004)),
                     skin, segs=8, rings=5, scale=(0.55, 1.0, 1.25)))
            add(ball('eye_%d_%s' % (s, tag), 0.011, tuple(hp(s * 0.036, 0.096, 0.010)),
                     gear, segs=7, rings=4, scale=(1.0, 0.55, 1.0)))
            add(rbox('brow_%d_%s' % (s, tag), 0.036, 0.012, 0.009,
                     tuple(hp(s * 0.036, 0.092, 0.033)), gear, bevel_r=0.003, segs=1, rot=Re))
        add(rbox('mouth_%s' % tag, 0.046, 0.012, 0.009, tuple(hp(0, 0.094, -0.050)),
                 gear, bevel_r=0.003, segs=1, rot=Re))
    # neck
    add(cyl('neck_%s' % tag, 0.050, 0.105, (0, 0.012, 1.487 + (HC.z - 1.61)), skin,
            verts=16 if lo else 8, br=0.0))
    if outfit == 'engineer':
        # peaked cap
        add(cyl('cap_crown_%s' % tag, 0.108, 0.082, tuple(hp(0, -0.002, 0.108)), cloth,
                rot=Re, verts=16 if lo else 10, br=0.020 if lo else 0.0, bsegs=1))
        add(rbox('cap_brim_%s' % tag, 0.175, 0.100, 0.018, tuple(hp(0, 0.112, 0.058)),
                 cloth, bevel_r=0.020, segs=1, rot=Re))
        if lo:
            add(band('cap_band_%s' % tag, tuple(hp(0, 0, 0.070)),
                     tuple(Rh @ Vector((0, 0, 1))), tuple(Rh @ Vector((1, 0, 0))),
                     0.105, 0.032, 0.008, gear, arc=TAU, nseg=16))
            add(rbox('cap_badge_%s' % tag, 0.034, 0.013, 0.032,
                     tuple(hp(0, 0.104, 0.104)), gear, bevel_r=0.006, segs=1, rot=Re))
    else:
        # hard hat: dome + full brim + crest + lamp
        add(ball('hat_dome_%s' % tag, 0.114, tuple(hp(0, -0.002, 0.078)), cloth,
                 segs=14 if lo else 6, rings=7 if lo else 4, scale=(1.05, 1.05, 0.66)))
        add(cyl('hat_brim_%s' % tag, 0.146, 0.016, tuple(hp(0, 0.004, 0.050)), cloth,
                rot=Re, verts=14 if lo else 10, br=0.004 if lo else 0.0, bsegs=1))
        add(rbox('hat_crest_%s' % tag, 0.030, 0.185, 0.026, tuple(hp(0, -0.004, 0.146)),
                 cloth, bevel_r=0.010, segs=1, rot=Re))
        if lo:
            ld = Rh @ Vector((0, 1, 0))
            add(cyl('hat_lamp_%s' % tag, 0.023, 0.040, tuple(hp(0, 0.113, 0.108)), gear,
                    rot=ld.to_track_quat('Z', 'Y').to_euler(), verts=10, br=0.0))


def build_torso(tag, P, MS, outfit, lod, root, add):
    cloth, gear, skin = MS['cloth'], MS['gear'], MS['skin']
    lo = lod == 'lod0'
    dz = P['dz']
    lean = P['lean']
    def z(v):
        return v + dz
    # hips (trouser seat)
    add(rbox('hips_%s' % tag, 0.335, 0.230, 0.205, (0, 0.005, z(0.950)), gear,
             bevel_r=0.070, segs=2 if lo else 1))
    # jacket body loft
    zs = [0.985, 1.095, 1.270, 1.420]
    pts = [(0, lean[i], z(zs[i])) for i in range(4)]
    add(limb('jacket_%s' % tag, pts, [0.168, 0.180, 0.201, 0.186],
             [0.116, 0.124, 0.139, 0.123], cloth, steps=3 if lo else 2,
             verts=18 if lo else 8, mod=None))
    # collar
    add(limb('collar_%s' % tag, [(0, lean[3] + 0.004, z(1.424)),
                                 (0, lean[3] + 0.006, z(1.476))],
             [0.100, 0.086], [0.086, 0.074], cloth, steps=2 if lo else 1,
             verts=16 if lo else 8))
    # belt band (slightly proud of jacket/hips)
    add(limb('belt_%s' % tag, [(0, 0.005, z(1.030)), (0, 0.005, z(1.078))],
             [0.186, 0.188], [0.130, 0.132], gear, steps=1, verts=20 if lo else 10))
    if lo:
        add(rbox('buckle_%s' % tag, 0.054, 0.022, 0.044, (0, 0.132, z(1.054)),
                 gear, bevel_r=0.009, segs=1))
        # chest placket + buttons
        add(rbox('placket_%s' % tag, 0.032, 0.016, 0.315,
                 (0, 0.136, z(1.235)), cloth, bevel_r=0.006, segs=1, rot=(-0.115, 0, 0)))
        for k in range(3):
            t = k / 2.0
            zz = 1.115 + t * 0.230
            yy = 0.128 + t * 0.021
            add(rbox('btn%d_%s' % (k, tag), 0.016, 0.010, 0.016,
                     (0, yy + 0.010, z(zz)), gear, bevel_r=0.004, segs=1))
        # chest pockets (follow the loft's front radius)
        for s in (-1, 1):
            add(rbox('pocket_%d_%s' % (s, tag), 0.066, 0.024, 0.076,
                     (s * 0.082, lean[2] + 0.130, z(1.285)), cloth,
                     bevel_r=0.010, segs=1))
            add(rbox('pflap_%d_%s' % (s, tag), 0.072, 0.028, 0.024,
                     (s * 0.082, lean[2] + 0.131, z(1.325)), gear,
                     bevel_r=0.008, segs=1))
        # belt pouches (sides) + a back pouch
        for s in (-1, 1):
            add(rbox('pouch_%d_%s' % (s, tag), 0.070, 0.105, 0.105,
                     (s * 0.168, 0.060, z(1.000)), gear, bevel_r=0.022, segs=1))
            add(rbox('pflapb_%d_%s' % (s, tag), 0.074, 0.109, 0.030,
                     (s * 0.168, 0.060, z(1.045)), cloth, bevel_r=0.010, segs=1))
        # shoulder patches
        for s in (-1, 1):
            add(rbox('shoulder_%d_%s' % (s, tag), 0.095, 0.125, 0.030,
                     (s * 0.155, lean[3] + 0.005, z(1.432)), cloth,
                     bevel_r=0.016, segs=1))
            add(rbox('sbadge_%d_%s' % (s, tag), 0.062, 0.088, 0.012,
                     (s * 0.155, lean[3] + 0.005, z(1.450)), gear,
                     bevel_r=0.006, segs=1))
    # outfit-specific back pack
    yb = lean[2] - 0.130
    if outfit == 'engineer':
        add(rbox('pack_%s' % tag, 0.270, 0.118, 0.300, (0, yb, z(1.285)), gear,
                 bevel_r=0.042, segs=2 if lo else 1))
        add(rbox('packflap_%s' % tag, 0.282, 0.130, 0.080, (0, yb, z(1.420)), cloth,
                 bevel_r=0.030, segs=1))
        if lo:
            for s in (-1, 1):
                add(rbox('strap_%d_%s' % (s, tag), 0.036, 0.014, 0.250,
                         (s * 0.078, yb - 0.062, z(1.290)), cloth, bevel_r=0.007, segs=1))
            add(cyl('bedroll_%s' % tag, 0.046, 0.300, (0, yb - 0.005, z(1.468)),
                    cloth, rot=(0, math.radians(90), 0), verts=16, br=0.012, bsegs=1))
            for s in (-1, 1):
                add(torus('rollring_%d_%s' % (s, tag), (s * 0.090, yb - 0.005, z(1.468)),
                          (1, 0, 0), (0, 1, 0), 0.048, 0.008, gear, maj=10, mino=4))
            # chest radio + antenna on the left side
            add(rbox('radio_%s' % tag, 0.046, 0.030, 0.076, (-0.108, lean[2] + 0.132, z(1.372)),
                     gear, bevel_r=0.010, segs=1))
            add(cyl('antenna_%s' % tag, 0.006, 0.105, (-0.125, lean[2] + 0.130, z(1.452)),
                    gear, rot=(-0.10, 0.0, 0.0), verts=8, br=0.0))
    else:
        # miner: twin canister rig on a frame
        add(rbox('packframe_%s' % tag, 0.245, 0.095, 0.345, (0, yb + 0.010, z(1.270)), gear,
                 bevel_r=0.030, segs=1))
        for s in (-1, 1):
            add(cyl('canister_%d_%s' % (s, tag), 0.054, 0.350,
                    (s * 0.068, yb - 0.045, z(1.275)), cloth,
                    verts=14 if lo else 8, br=0.012 if lo else 0.0, bsegs=1))
            add(cyl('can_cap_%d_%s' % (s, tag), 0.028, 0.036,
                    (s * 0.068, yb - 0.045, z(1.465)), gear,
                    verts=10 if lo else 6, br=0.0, bsegs=1))
            if lo:
                for zz in (1.170, 1.380):
                    add(torus('canband_%d_%s' % (s, tag),
                              (s * 0.068, yb - 0.045, z(zz)), (0, 0, 1), (1, 0, 0),
                              0.056, 0.008, gear, maj=8, mino=3))
        if lo:
            add(rbox('packhandle_%s' % tag, 0.160, 0.030, 0.028, (0, yb - 0.045, z(1.450)),
                     gear, bevel_r=0.010, segs=1))
        # miner's shoulder mantle / dust poncho
        add(limb('mantle_%s' % tag, [(0, lean[2] - 0.002, z(1.255)),
                                     (0, lean[2] + 0.006, z(1.365)),
                                     (0, lean[3] + 0.004, z(1.438))],
                 [0.238, 0.252, 0.186], [0.170, 0.180, 0.132], cloth,
                 steps=2 if lo else 1, verts=14 if lo else 10))
        if lo:
            add(limb('mantle_trim_%s' % tag, [(0, lean[2] - 0.002, z(1.250)),
                                              (0, lean[2] - 0.002, z(1.268))],
                     [0.242, 0.240], [0.174, 0.172], gear, steps=1, verts=14))
            # small shoulder lamp/tool clip on the right strap
            add(rbox('clip_%s' % tag, 0.030, 0.022, 0.065, (0.150, lean[2] + 0.095, z(1.345)),
                     gear, bevel_r=0.008, segs=1))
    # prop: clipboard (stand) / crate (carry)
    if P['prop'] == 'clipboard':
        # held in the right hand: palm at wrist R, fingers down, board hangs along the hand
        wr = P['wr']['R']
        mode, D, N = P['hand']['R']
        R, Re = hand_frame(D, N)
        pos = wr + R @ Vector((0.0, 0.150, 0.020))
        add(rbox('clipboard_%s' % tag, 0.140, 0.190, 0.016, tuple(pos), gear,
                 bevel_r=0.008, segs=1, rot=Re))
        add(rbox('clipboard_page_%s' % tag, 0.118, 0.150, 0.006,
                 tuple(pos + R @ Vector((0, 0.005, 0.012))), cloth,
                 bevel_r=0.004, segs=1, rot=Re))
    elif P['prop'] == 'crate':
        cy = 0.305
        cz = 1.090
        add(rbox('crate_%s' % tag, 0.340, 0.240, 0.250, (0, cy, cz), gear,
                 bevel_r=0.028, segs=1))
        add(rbox('crate_lid_%s' % tag, 0.350, 0.250, 0.042, (0, cy, cz + 0.118), cloth,
                 bevel_r=0.016, segs=1))
        if lo:
            for s in (-1, 1):
                add(rbox('crate_strap_%d_%s' % (s, tag), 0.030, 0.262, 0.262,
                         (s * 0.102, cy, cz), cloth, bevel_r=0.008, segs=1))
                add(rbox('crate_handle_%d_%s' % (s, tag), 0.030, 0.090, 0.030,
                         (s * 0.183, cy, cz + 0.020), gear, bevel_r=0.010, segs=1))
            add(rbox('crate_label_%s' % tag, 0.085, 0.012, 0.052,
                     (0.0, cy + 0.123, cz - 0.025), cloth, bevel_r=0.006, segs=1))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    add(rbox('crate_corner_%d_%d_%s' % (sx, sy, tag), 0.036, 0.036, 0.252,
                             (sx * 0.158, cy + sy * 0.108, cz), gear,
                             bevel_r=0.010, segs=1))



def part_connectivity(objs, tol=0.0):
    """Union-find over world AABBs of the individual parts (pre-merge QA)."""
    boxes = []
    for o in objs:
        if o.type != 'MESH':
            continue
        lo = [1e9, 1e9, 1e9]; hi = [-1e9, -1e9, -1e9]
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for k in range(3):
                lo[k] = min(lo[k], w[k]); hi[k] = max(hi[k], w[k])
        boxes.append((o.name, lo, hi))
    n = len(boxes); par = list(range(n))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for i in range(n):
        for j in range(i + 1, n):
            if all(boxes[i][1][k] - tol <= boxes[j][2][k] and boxes[j][1][k] - tol <= boxes[i][2][k]
                   for k in range(3)):
                ra, rb = find(i), find(j)
                if ra != rb:
                    par[ra] = rb
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(boxes[i][0])
    cl = sorted(comps.values(), key=len, reverse=True)
    return len(cl), [c[:3] for c in cl[1:]], n


def merge_by_material(kids, tag):
    groups = {}
    for o in kids:
        if o.type != 'MESH' or not o.data.materials:
            continue
        key = o.data.materials[0].name
        groups.setdefault(key, []).append(o)
    out = []
    for key in sorted(groups):
        objs = sorted(groups[key], key=lambda o: o.name)
        short = key.rsplit('_', 1)[-1]
        # Blender 5.2's join applies the active object's rotation a second time on
        # the incoming meshes (measured: an active antenna tilted -0.10 rad displaced
        # the trousers by 28 mm in z).  Always join into an un-rotated object; if a
        # group has none, bake the first one's transform to identity first.
        keep = None
        for o in objs:
            if max(abs(r) for r in o.rotation_euler) < 1e-7:
                keep = o
                break
        if keep is None:
            keep = objs[0]
            bpy.ops.object.select_all(action='DESELECT')
            keep.select_set(True)
            bpy.context.view_layer.objects.active = keep
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        ordered = [keep] + [o for o in objs if o is not keep]
        j = join(ordered, name='npc_%s_%s' % (tag, short))
        compact_materials(j)
        out.append(j)
    return out

def build_npc(pose, outfit, lod):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P = pose_data(pose)
    MS = mats_for(outfit)
    tag = '%s_%s_%s' % (pose, outfit, lod)
    root = empty('npc_%s' % tag)
    kids = []
    def add(o):
        parent(o, root)
        kids.append(o)
        return o
    build_torso(tag, P, MS, outfit, lod, root, add)
    # head centre follows the top of the torso lean + dz
    hc = Vector((0.0, P['lean'][3] + P['head_dy'], 1.610 + P['dz']))
    build_head(tag, P['head_yaw'], P['head_pitch'], hc, outfit, MS, lod, root, add)
    for side in ('R', 'L'):
        mode, D, N = P['hand'][side]
        hand_key = 'skin' if outfit == 'engineer' else 'gear'
        build_arm(tag, side, P['sh'][side], P['el'][side], P['wr'][side], mode, D, N,
                  MS, hand_key, lod, root, add)
        build_leg(tag, side, P['hip'][side], P['kn'][side], P['an'][side],
                  P['fyaw'][side], MS, lod, root, add)
    # pre-merge attachment audit: every part's world AABB must touch the figure
    clusters, strays, nparts = part_connectivity(kids, tol=0.0)
    print('NPC_CONNECT %s parts=%d clusters=%d stray=%s' % (tag, nparts, clusters, strays))
    # merge by material: 3 meshes in the GLB -> at most 3 draw calls per asset
    # (1 InstancedMesh per material when a pose/outfit is repeated).
    merge_by_material(kids, tag)
    return root, tag


def stats(root):
    tris = verts = 0
    mats = set()
    for o in root.children_recursive:
        if o.type != 'MESH':
            continue
        me = o.data
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        verts += len(me.vertices)
        for m in me.materials:
            if m:
                mats.add(m.name)
    return tris, verts, sorted(mats)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    only = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1]
    combos = [(p, o, l) for p in POSES for o in OUTFITS for l in LODS]
    if only:
        want = set(only.split(','))
        combos = [c for c in combos if ':'.join(c) in want or c[0] in want or c[1] in want or c[2] in want]
    for pose, outfit, lod in combos:
        root, tag = build_npc(pose, outfit, lod)
        tris, verts, mats = stats(root)
        print('NPC_STATS %s tris=%d verts=%d mats=%d %s' % (tag, tris, verts, len(mats), ','.join(mats)))
        export(root, 'npc_%s.glb' % tag)
    print('NPC_ALL_DONE', len(combos))


if __name__ == '__main__':
    crash_guard('NPC')
    main()
