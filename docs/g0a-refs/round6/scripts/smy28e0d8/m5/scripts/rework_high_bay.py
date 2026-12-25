"""WP-M3 rework: high_bay.glb (integration high bay) rebuilt from baseline GLB.

P0 in baseline (legacy builder wrote Blender Z-up positions as if Y-up):
  walls became horizontal slabs (wall_n 40x30 at y=-15), half the pillars and
  the roof are underground, door / trusses / vents / lights scattered along z;
  walls have no opening frame (door 14x18 vs 12x20 hole, 2 m gap at the head),
  no plinth/cornice/panel ribs, trusses are plain boxes, tracks run 34 m
  through the wall instead of along it.

Rebuilt in true glTF Y-up (three.js) frame: building 40 x 30 x 30 on ground,
roof 42x32 slab at y 30..31.5, real roof trusses 31.5..33.5, rooftop vents,
corner pillars with plinth/capital, panelled walls with plinth/cornice/ribs,
framed 12x20 door opening with 14x20 sliding door hung on two overhead rails.
Node names / hierarchy / materials identical to baseline.

Run: PYTHONHASHSEED=0 blender --background --python scripts/rework_high_bay.py -- \
         audits/before/high_bay.glb out/high_bay.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import MB, reset_object, TAU, to_b

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = os.path.abspath(argv[0]) if len(argv) > 0 else os.path.join(HERE, '..', 'audits', 'before', 'high_bay.glb')
DST = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(HERE, '..', 'out', 'high_bay.glb')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
bpy.context.view_layer.update()
for o in bpy.data.objects:
    reset_object(o)

W, D, H = 40.0, 30.0, 30.0
WALL_T = 0.8
ROOF_Y = 30.0
LOC = {}

# ------------------------------------------------------------------ walls
def wall_slab(b, w, h, t, axis='z', outward=1, ribs=True, plinth=True, cornice=True,
              plinth_top=1.50, plinth_bot=-0.06, cornice_bot=-0.60, cornice_top=0.03,
              skin_top=0.10, skin_bot=0.80):
    """Panel wall centred on the origin. axis='z': w along x, t along z.
    axis='x': w along z, t along x. outward picks the ribbed face."""
    def B(cx, cy, cz, sx, sy, sz, mat, bevel=0.04, segs=1):
        if axis == 'x':
            cx, cz = cz, cx
            sx, sz = sz, sx
        b.box(mat, (cx, cy, cz), (sx, sy, sz), bevel=bevel, segs=segs)
    def C(cx, cy, cz, sx, sy, sz, mat, bevel=0.04, segs=1):
        if axis == 'x':
            cx, cz = cz, cx
            sx, sz = sz, sx
        if outward < 0:
            cz = -cz
        b.box(mat, (cx, cy, cz), (sx, sy, sz), bevel=bevel, segs=segs)
    # main skin: bottom clear of ground (inside plinth), top 0.1 below wall top
    if plinth:
        y_lo = -h / 2 + skin_bot
        y_hi = h / 2 - skin_top
        B(0, (y_lo + y_hi) / 2, 0, w, y_hi - y_lo, t, 'hb_wall', 0.05, 1)
    else:
        B(0, -skin_top, 0, w, h - 2 * skin_top, t, 'hb_wall', 0.05, 1)
    if plinth:
        pc = -h / 2 + (plinth_top + plinth_bot) / 2.0
        ph = plinth_top - plinth_bot
        B(0, pc, 0, w + 0.10, ph, t + 0.36, 'hb_frame', 0.06, 1)
        nb = max(2, int(w // 3.2))
        for i in range(nb):
            x = -w / 2 + 0.8 + i * (w - 1.6) / max(1, nb - 1)
            C(x, -h / 2 + plinth_top - 0.68, t / 2 + 0.20, 0.14, 0.14, 0.14, 'hb_detail', 0.0, 1)
    if cornice:
        cc = h / 2 + (cornice_top + cornice_bot) / 2.0
        ch = cornice_top - cornice_bot
        B(0, cc, 0, w + 0.14, ch, t + 0.34, 'hb_frame', 0.06, 1)
    if ribs:
        n = max(2, int(round(w / 2.6)))
        for i in range(n):
            x = -w / 2 + (i + 0.5) * w / n
            C(x, 0.15, t / 2 + 0.055, 0.11, h - 1.9, 0.15, 'hb_frame', 0.0, 1)
        for yy in (-h / 2 + 9.0, h / 2 - 7.0):
            C(0, yy, t / 2 + 0.045, w - 0.9, 0.11, 0.11, 'hb_frame', 0.0, 1)

def wall_window(b, cy, cz, w, h, axis='x', outward=1):
    """Clerestory window: frame + inset dark pane on the outer wall face.
    axis='x': wall thickness along x, window at local z=cz. axis='z': at local x=cz."""
    if axis == 'x':
        x0 = outward * (WALL_T / 2 + 0.04)
        b.box('hb_frame', (x0, cy, cz), (0.14, h, w), bevel=0.03, segs=1)
        b.box('hb_door', (x0 + outward * 0.085, cy, cz), (0.05, h - 0.28, w - 0.28),
              bevel=0.01, segs=1)
        for sy in (-1, 1):
            b.box('hb_frame', (x0 + outward * 0.05, cy + sy * (h / 2 - 0.04), cz),
                  (0.20, 0.12, w + 0.2), bevel=0.0, segs=1)
    else:
        z0 = outward * (WALL_T / 2 + 0.04)
        b.box('hb_frame', (cz, cy, z0), (w, h, 0.14), bevel=0.03, segs=1)
        b.box('hb_door', (cz, cy, z0 + outward * 0.085), (w - 0.28, h - 0.28, 0.05),
              bevel=0.01, segs=1)
        for sy in (-1, 1):
            b.box('hb_frame', (cz, cy + sy * (h / 2 - 0.04), z0 + outward * 0.05),
                  (w + 0.2, 0.12, 0.20), bevel=0.0, segs=1)

def build_wall_n():
    b = MB('wall_n', ['hb_wall'])
    wall_slab(b, W, H, WALL_T, axis='z', outward=-1,
              plinth_top=1.50, plinth_bot=-0.06, cornice_bot=-0.62, cornice_top=0.03,
              skin_top=0.10, skin_bot=0.80)
    for cz in (-9.0, 0.0, 9.0):
        wall_window(b, 7.0, cz, 5.6, 3.2, axis='z', outward=-1)
    return b

def build_wall_e():
    b = MB('wall_e', ['hb_wall'])
    wall_slab(b, D, H, WALL_T, axis='x', outward=1,
              plinth_top=1.52, plinth_bot=-0.08, cornice_bot=-0.60, cornice_top=0.05,
              skin_top=0.12, skin_bot=0.84)
    for cz in (-8.0, 0.0, 8.0):
        wall_window(b, 7.0, cz, 4.2, 3.2, axis='x', outward=1)
    return b

def build_wall_w():
    b = MB('wall_w', ['hb_wall'])
    wall_slab(b, D, H, WALL_T, axis='x', outward=-1,
              plinth_top=1.54, plinth_bot=-0.10, cornice_bot=-0.58, cornice_top=0.07,
              skin_top=0.14, skin_bot=0.88)
    for cz in (-8.0, 0.0, 8.0):
        wall_window(b, 7.0, cz, 4.2, 3.2, axis='x', outward=-1)
    return b

def build_wall_s_side(name, side):
    """side=-1: left piece x -22..-6, side=+1: right piece x 6..22."""
    b = MB(name, ['hb_wall'])
    w = 12.0
    wall_slab(b, w, H, WALL_T, axis='z', outward=1,
              plinth_top=1.56, plinth_bot=-0.12, cornice_bot=-0.56, cornice_top=0.09,
              skin_top=0.16, skin_bot=0.92)
    # door jamb frame on the opening edge (world x = side*8 -> local x = side*6)
    jx = -side * 5.80
    b.box('hb_frame', (jx, -15.0 + 10.185, 0.0), (0.56, 20.37, WALL_T + 0.5), bevel=0.05, segs=1)
    # jamb guard strip + bolts
    for yy in (1.4, 6.8, 12.2, 17.6):
        b.box('hb_detail', (jx, -15.0 + yy, 0.0), (0.70, 0.22, WALL_T + 0.62), bevel=0.0, segs=1)
    return b

def build_wall_s_top():
    b = MB('wall_s_top', ['hb_wall'])
    wall_slab(b, 16.3, 10.0, 0.70, axis='z', outward=1, plinth=False,
              cornice_bot=-0.54, cornice_top=0.11, skin_top=0.18)
    # header beam over the door opening (13.2 m wide, 0.62 tall)
    b.box('hb_frame', (0.0, -5.0 + 0.33, 0.0), (16.9, 0.70, WALL_T + 0.52), bevel=0.05, segs=1)
    for xx in (-5.6, 0.0, 5.6):
        b.box('hb_detail', (xx, -5.0 + 0.34, WALL_T / 2 + 0.34), (0.34, 0.5, 0.16), bevel=0.0, segs=1)
        b.box('hb_detail', (xx, -5.0 + 0.34, -WALL_T / 2 - 0.34), (0.34, 0.5, 0.16), bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ pillars
def build_pillar(name):
    b = MB(name, ['hb_frame'])
    # local y -15..15 (node at y=15)
    # base plinth
    b.box('hb_wall', (0, -15.0 + 0.875, 0), (2.15, 1.85, 2.15), bevel=0.10, segs=1)
    # shaft with chamfered corners (octagonal-ish): square box + 4 corner chamfer strips
    b.box('hb_frame', (0, 0.3, 0), (1.62, 27.8, 1.62), bevel=0.16, segs=2)
    # banding rings
    for yy in (-11.0, 0.0, 11.5):
        b.box('hb_frame', (0, yy, 0), (1.78, 0.42, 1.78), bevel=0.07, segs=1)
    # capital
    b.box('hb_frame', (0, 14.23, 0), (2.05, 1.48, 2.05), bevel=0.10, segs=1)
    b.box('hb_detail', (0, 14.97, 0), (1.5, 0.22, 1.5), bevel=0.05, segs=1)
    # anchor bolts on plinth
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.cyl('hb_detail', (sx * 0.80, -15.0 + 1.86, sz * 0.80), 0.10, 0.14,
                  axis=(0, 1, 0), segs=6, smooth=False)
    return b

# ------------------------------------------------------------------ roof
def build_roof():
    b = MB('roof', ['hb_roof'])
    # slab 42 x 32, 1.5 thick, local y +-0.75
    b.box('hb_roof', (0, 0, 0), (42.0, 1.5, 32.0), bevel=0.12, segs=2)
    # perimeter fascia frame
    for s in (-1, 1):
        b.box('hb_frame', (0, 0.80, s * 15.82), (42.2, 0.34, 0.42), bevel=0.05, segs=1)
        b.box('hb_frame', (s * 20.82, 0.80, 0), (0.42, 0.32, 32.2), bevel=0.05, segs=1)
    # standing-seam ribs along z every 4.2 m (thin, 4 cm proud)
    for i in range(9):
        x = -16.8 + i * 4.2
        b.box('hb_frame', (x, 0.785, 0), (0.12, 0.10, 30.4), bevel=0.0, segs=1)
    # two ridge ventilator curbs
    for s in (-1, 1):
        b.box('hb_frame', (0, 0.82, s * 6.0), (30.0, 0.22, 0.9), bevel=0.0, segs=1)
        for i in range(7):
            x = -13.0 + i * 4.333
            b.box('hb_wall', (x, 0.95, s * 6.0), (0.5, 0.10, 0.62), bevel=0.0, segs=1)
    # corner drains
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.cyl('hb_frame', (sx * 19.6, 0.86, sz * 14.6), 0.24, 0.26, axis=(0, 1, 0), segs=10,
                  bevel=0.03, bsegs=1)
    return b

# ------------------------------------------------------------------ trusses
def build_truss(name, idx):
    b = MB(name, ['hb_frame'])
    # local y 0..2.0 above roof top (node y=31.5); spans z -14.6..14.6
    span = 29.2
    # bottom & top chords
    b.box('hb_frame', (0, 0.22, 0), (0.26, 0.26, span), bevel=0.035, segs=1)
    b.box('hb_frame', (0, 1.80, 0), (0.26, 0.26, span), bevel=0.035, segs=1)
    # end bearing shoes bolted to roof
    for s in (-1, 1):
        b.box('hb_detail', (0, 0.145, s * 14.35), (0.62, 0.31, 0.70), bevel=0.04, segs=1)
        b.cyl('hb_frame', (0, 0.0, s * 14.35), 0.09, 0.3, axis=(0, 1, 0), segs=6, smooth=False)
    # web: verticals + diagonals (14 panels)
    n = 14
    zs = [-span / 2 + span * i / n for i in range(n + 1)]
    for i in range(1, n):
        z = zs[i]
        b.rod('hb_frame', (0, 0.32, z), (0, 1.70, z), 0.075, segs=6)
    for i in range(n):
        z0, z1 = zs[i], zs[i + 1]
        if i % 2 == 0:
            b.rod('hb_frame', (0, 0.34, z0 + 0.25), (0, 1.68, z1 - 0.25), 0.065, segs=6)
        else:
            b.rod('hb_frame', (0, 1.68, z0 + 0.25), (0, 0.34, z1 - 0.25), 0.065, segs=6)
    # gusset plates at chord joints
    for i in range(0, n + 1, 4):
        z = zs[i]
        b.box('hb_detail', (0, 1.80, max(-14.0, min(14.0, z))), (0.30, 0.42, 0.46),
              bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ vents
def build_vent(name, idx, louver_side):
    b = MB(name, ['hb_detail'])
    # local y -1..1 on roof top; body 3 x 2 x 3
    b.box('hb_frame', (0, -0.945, 0), (3.3, 0.16, 3.3), bevel=0.05, segs=1)  # skid
    b.box('hb_detail', (0, -0.07, 0), (3.0, 1.72, 3.0), bevel=0.10, segs=1)
    b.box('hb_frame', (0, 0.86, 0), (3.2, 0.16, 3.2), bevel=0.05, segs=1)   # top rim
    # fan cowl + hub
    b.cyl('hb_frame', (0, 1.02, 0), 0.95, 0.26, axis=(0, 1, 0), segs=16, bevel=0.04, bsegs=1)
    b.cyl('hb_door', (0, 1.15, 0), 0.78, 0.08, axis=(0, 1, 0), segs=16, bevel=0.02, bsegs=1)
    b.cyl('hb_frame', (0, 1.20, 0), 0.24, 0.14, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    for k in range(5):
        a = TAU * k / 5
        b.box('hb_frame', (0.42 * math.cos(a), 1.21, 0.42 * math.sin(a)), (0.62, 0.04, 0.16),
              rot=(0, -a, 0), bevel=0.0, segs=1)
    # louver slats on two side faces
    sides = [(0, 1.0, 0.0, 1.52), (0, -1.0, 0.0, 1.52)] if louver_side == 0 else \
            [(1.0, 0.0, 1.52, 0.0), (-1.0, 0.0, 1.52, 0.0)]
    for nx, ny, px, pz in sides:
        for k in range(5):
            y = -0.62 + k * 0.30
            if px:
                b.box('hb_door', (nx * 1.50, y, 0.0), (0.06, 0.14, 2.2), rot=(0, 0, 0),
                      bevel=0.0, segs=1)
            else:
                b.box('hb_door', (0.0, y, ny * 1.50), (2.2, 0.14, 0.06), rot=(0, 0, 0),
                      bevel=0.0, segs=1)
    return b

# ------------------------------------------------------------------ warning lights
def build_light(name):
    b = MB(name, ['hb_detail'])
    # local y -0.5..0.5 (node y=32 -> 31.5..32.5): base flange, stem, lens, cap
    b.cyl('hb_frame', (0, -0.44, 0), 0.46, 0.20, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('hb_frame', (0, -0.25, 0), 0.20, 0.22, axis=(0, 1, 0), segs=10, bevel=0.02, bsegs=1)
    b.cyl('hb_detail', (0, 0.02, 0), 0.30, 0.40, axis=(0, 1, 0), segs=10, bevel=0.05, bsegs=1)
    b.cyl('hb_frame', (0, 0.26, 0), 0.34, 0.12, axis=(0, 1, 0), segs=10, bevel=0.03, bsegs=1)
    b.cyl('hb_frame', (0, 0.36, 0), 0.10, 0.12, axis=(0, 1, 0), segs=8, bevel=0.02, bsegs=1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.cyl('hb_frame', (sx * 0.32, -0.40, sz * 0.32), 0.06, 0.10, axis=(0, 1, 0), segs=6, smooth=False)
    return b

# ------------------------------------------------------------------ door + tracks
def build_door():
    b = MB('door', ['hb_door'])
    # node at (0,10,15.62): local x +-8.5, y +-10 (world y 0..20), z +-0.16
    b.box('hb_door', (0, 0.05, 0), (17.0, 19.9, 0.32), bevel=0.05, segs=1)
    for y in (-8.4, -4.2, 0.0, 4.2, 8.4):
        b.box('hb_frame', (0, y, 0.20), (16.4, 0.30, 0.14), bevel=0.0, segs=1)
    for x in (-5.6, 0.0, 5.6):
        b.box('hb_frame', (x, 0.0, 0.18), (0.26, 19.2, 0.12), bevel=0.0, segs=1)
    b.box('hb_detail', (0, -8.95, 0.21), (16.3, 0.62, 0.08), bevel=0.0, segs=1)
    # top carriage beam just under the overhead rails
    b.box('hb_frame', (0, 9.55, 0.0), (15.4, 0.36, 0.44), bevel=0.04, segs=1)
    # hanger brackets up to both overhead rails (rails at world y 20.55 -> local 10.55)
    for x, zt in ((-6.6, 0.0), (-2.2, 0.0), (2.2, 0.70), (6.6, 0.70)):
        b.box('hb_frame', (x, 10.13, zt), (0.38, 0.96, 0.24), bevel=0.04, segs=1)
        b.cyl('hb_frame', (x, 10.60, zt), 0.20, 0.18, axis=(0, 0, 1), segs=12,
              bevel=0.03, bsegs=1)
        b.box('hb_detail', (x, 9.78, zt), (0.54, 0.14, 0.40), bevel=0.0, segs=1)
    for x in (-7.4, 7.4):
        b.box('hb_frame', (x, -9.92, 0.0), (0.5, 0.24, 0.5), bevel=0.04, segs=1)
    b.box('hb_frame', (-6.2, -1.6, 0.21), (0.5, 1.4, 0.08), bevel=0.0, segs=1)
    return b

def build_track(name, z_off, outer=False):
    xs = (-12.0, -7.2, 0.0, 7.2, 12.0) if outer else (-10.8, -3.6, 3.6, 10.8)
    b = MB(name, ['hb_frame'])
    # local origin at track centre (0, 18.75, z); rail runs along x -13.2..13.2
    b.box('hb_frame', (0, 0.0, 0), (26.4, 0.26, 0.30), bevel=0.04, segs=1)
    b.box('hb_frame', (0, -0.20, 0), (26.4, 0.16, 0.46), bevel=0.035, segs=1)
    b.box('hb_frame', (0, 0.20, 0), (26.4, 0.14, 0.44), bevel=0.035, segs=1)
    # end stops
    for s in (-1, 1):
        b.box('hb_detail', (s * 13.05, 0.0, 0), (0.34, 0.62, 0.54), bevel=0.05, segs=1)
    # wall brackets back to the wall face (south wall z=15.4; track z 15.62 / 16.32)
    z_to_wall = -(z_off - 15.42)
    if outer:
        # outer track has a stand-off cantilever bracket from the wall
        for x in xs:
            b.box('hb_frame', (x, 0.18, z_to_wall / 2), (0.26, 0.22, abs(z_to_wall) + 0.2),
                  bevel=0.03, segs=1)
            b.box('hb_frame', (x, -0.32, z_to_wall / 2), (0.24, 0.20, abs(z_to_wall) + 0.2),
                  bevel=0.03, segs=1)
            # wall plate
            b.box('hb_frame', (x, 0.0, z_to_wall), (0.70, 1.10, 0.30), bevel=0.04, segs=1)
            for sy in (-1, 1):
                b.cyl('hb_detail', (x, sy * 0.38, z_to_wall + 0.20), 0.07, 0.10,
                      axis=(0, 0, 1), segs=6, smooth=False)
    else:
        for x in xs:
            b.box('hb_frame', (x, 0.14, z_to_wall / 2), (0.26, 0.22, abs(z_to_wall) + 0.2),
                  bevel=0.03, segs=1)
            b.box('hb_frame', (x, -0.34, z_to_wall / 2), (0.24, 0.20, abs(z_to_wall) + 0.2),
                  bevel=0.03, segs=1)
            b.box('hb_frame', (x, 0.0, z_to_wall), (0.70, 1.10, 0.30), bevel=0.04, segs=1)
            for sy in (-1, 1):
                b.cyl('hb_detail', (x, sy * 0.38, z_to_wall + 0.20), 0.07, 0.10,
                      axis=(0, 0, 1), segs=6, smooth=False)
    return b

# ------------------------------------------------------------------ assemble
built = {}
built['wall_n'] = build_wall_n(); LOC['wall_n'] = to_b(0, 15, -15)
built['wall_e'] = build_wall_e(); LOC['wall_e'] = to_b(20, 15, 0)
built['wall_w'] = build_wall_w(); LOC['wall_w'] = to_b(-20, 15, 0)
built['wall_s_left'] = build_wall_s_side('wall_s_left', -1); LOC['wall_s_left'] = to_b(-14, 15, 15)
built['wall_s_right'] = build_wall_s_side('wall_s_right', 1); LOC['wall_s_right'] = to_b(14, 15, 15)
built['wall_s_top'] = build_wall_s_top(); LOC['wall_s_top'] = to_b(0, 25, 15)
for nm, (x, z) in (('pillar_20.0_15.0', (20, 15)), ('pillar_20.0_-15.0', (20, -15)),
                   ('pillar_-20.0_15.0', (-20, 15)), ('pillar_-20.0_-15.0', (-20, -15))):
    built[nm] = build_pillar(nm); LOC[nm] = to_b(x, 15, z)
built['roof'] = build_roof(); LOC['roof'] = to_b(0, 30.75, 0)
for i, x in enumerate((-16, -8, 0, 8, 16)):
    nm = 'truss_%d' % i
    built[nm] = build_truss(nm, i); LOC[nm] = to_b(x, 31.5, 0)
for i, x in enumerate((-40 / 3, 0, 40 / 3)):
    nm = 'vent_%d' % i
    built[nm] = build_vent(nm, i, 0 if i != 1 else 1); LOC[nm] = to_b(x, 32.5, 0)
for nm, (x, z) in (('light_20.0_15.0', (20, 15)), ('light_20.0_-15.0', (20, -15)),
                   ('light_-20.0_15.0', (-20, 15)), ('light_-20.0_-15.0', (-20, -15))):
    built[nm] = build_light(nm); LOC[nm] = to_b(x, 32.0, z)
built['door'] = build_door(); LOC['door'] = to_b(0, 10, 15.62)
built['track_1'] = build_track('track_1', 15.62, outer=False); LOC['track_1'] = to_b(0, 20.60, 15.62)
built['track_-1'] = build_track('track_-1', 16.32, outer=True); LOC['track_-1'] = to_b(0, 20.60, 16.32)

MY = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # three.js Y-up design -> Blender Z-up mesh
for name, b in built.items():
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise RuntimeError('missing baseline node %s' % name)
    reset_object(obj)
    obj.location = LOC[name]
    b.apply_matrix(MY)
    b.finish(obj, sharp_deg=50.0)

bpy.context.view_layer.update()
os.makedirs(os.path.dirname(DST), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True,
                          export_animations=False, export_extras=False,
                          export_cameras=False, export_lights=False)
print('REWORK_HIGH_BAY_DONE', DST, os.path.getsize(DST))
