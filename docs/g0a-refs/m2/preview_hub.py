# preview_hub.py — interior camera renders for the A1 hub shell.
# Same render contract as the repo's .scratch/blender/preview_cycles.py (Cycles CPU,
# 24 samples, 700x860, Filmic / Medium High Contrast, background 0.10/0.55) but with
# camera stations *inside* the 18x12 room (eye height 1.62 m) and interior area fills,
# because the stock script frames a model from outside and this asset is an enterable room.
#
# Run: PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews \
#        <repo>/.scratch/blender/squashfs-root/AppRun --background --python preview_hub.py -- \
#        $PWD/out/hub_shell_v1.glb hub_shell_v1 console lounge window door
import bpy, math, sys, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
ASSET = argv[1] if len(argv) > 1 else "hub_shell_v1"
VIEWS = argv[2:] or ["console", "lounge"]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(HERE, "previews")
os.makedirs(OUTDIR, exist_ok=True)

# view: (eye position, look-at target, lens mm)  — all in the room frame the GLB is authored in
STATION = {
    "console": ((-0.55, 5.05, 1.68), (0.15, -4.10, 1.72), 20.0),
    "lounge":  ((1.30, -2.10, 1.62), (-6.90, 1.30, 1.15), 20.0),
    "window":  ((1.60, 0.60, 1.62), (-5.35, 5.90, 1.90), 21.0),
    "door":    ((0.00, 9.20, 1.62), (0.00, -3.60, 1.45), 24.0),
    "wide":    ((-0.30, 4.60, 2.60), (-0.30, -4.20, 1.10), 17.0),
    "storage": ((2.60, -1.20, 1.62), (-8.30, -3.90, 1.15), 21.0),
    "plant":   ((-1.90, 2.30, 1.55), (-5.90, 5.60, 1.35), 22.0),
    # exterior street stations: the facade faces +Y in Blender (= -Z in the app)
    "street":  ((6.60, 13.20, 2.70), (0.60, 6.40, 2.25), 26.0),
    "frontale": ((0.00, 24.00, 2.80), (0.00, 6.30, 2.40), 21.0),
    # sign close-ups used as the atlas-legibility proof (header lightbox + exterior lightbox)
    "close_header": ((0.00, 9.40, 3.56), (0.00, 6.478, 3.56), 22.0),
    "close_lightbox": ((5.70, 9.20, 2.14), (5.70, 6.331, 2.14), 22.0),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.device = 'CPU'
sc.render.resolution_x = 700
sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.view_settings.exposure = float(os.environ.get("RSB_EXPOSURE", "1.30"))

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55


def area(name, loc, rot, sx, sy, energy, color=(1.0, 0.93, 0.82)):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy = energy; d.shape = 'RECTANGLE'; d.size = sx; d.size_y = sy; d.color = color
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = rot
    sc.collection.objects.link(o)
    try:
        o.visible_camera = False
    except Exception:
        pass
    return o


# interior fills: 2 ceiling planes below the coffer beams (z=3.82) + 4 wall washers that
# graze the upper walls and break the beam shadows, all neutral-warm so the amber accents
# in the model stay the only saturated thing in frame.
area("fill_a", (0.0, -2.2, 3.82), (0, 0, 0), 9.0, 4.4, 190, (1.0, 0.96, 0.90))
area("fill_b", (0.0, 2.6, 3.82), (0, 0, 0), 9.0, 4.4, 190, (1.0, 0.96, 0.90))
area("wash_back", (0.0, -5.15, 2.75), (math.radians(-90), 0, 0), 8.0, 1.8, 150, (1.0, 0.96, 0.90))
area("wash_front", (0.0, 5.15, 2.75), (math.radians(90), 0, 0), 8.0, 1.8, 150, (1.0, 0.96, 0.90))
area("wash_l", (-8.15, 0.0, 2.75), (0, math.radians(90), 0), 5.0, 1.8, 110, (1.0, 0.96, 0.90))
area("wash_r", (8.15, 0.0, 2.75), (0, math.radians(-90), 0), 5.0, 1.8, 110, (1.0, 0.96, 0.90))
# two upward bounces so the ceiling slab (which no downward fill can reach) and the desk
# fronts are lit the way a real room's floor bounce lights them
area("bounce_up", (0.0, -1.0, 1.05), (math.pi, 0, 0), 7.0, 3.4, 130, (1.0, 0.95, 0.88))
area("bounce_desk", (0.0, -1.6, 1.45), (math.radians(-90), 0, 0), 4.5, 1.4, 110, (1.0, 0.95, 0.88))
area("bounce_up2", (0.0, 2.4, 1.05), (math.pi, 0, 0), 7.0, 3.0, 110, (1.0, 0.95, 0.88))
# dusk key + cool sky fill on the street side (+Y), so exterior stations and the doorway
# see the facade the way the 6.1 "入口门头与暖窗" AC asks for
d_dusk = bpy.data.lights.new("dusk_key", 'AREA'); d_dusk.energy = 2600; d_dusk.shape = 'RECTANGLE'
d_dusk.size = 7.0; d_dusk.size_y = 4.0; d_dusk.color = (1.0, 0.88, 0.74)
o_dusk = bpy.data.objects.new("dusk_key", d_dusk); o_dusk.location = (7.0, 14.0, 8.0)
o_dusk.rotation_euler = (Vector((0.0, 6.3, 2.2)) - Vector((7.0, 14.0, 8.0))).to_track_quat('-Z', 'Y').to_euler()
sc.collection.objects.link(o_dusk)
try:
    o_dusk.visible_camera = False
except Exception:
    pass
area("dusk_fill", (-9.0, 11.0, 4.0), (math.radians(55), 0, math.radians(-35)), 6.0, 4.0, 900, (0.72, 0.82, 1.0))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.05
cam_d.clip_end = 200.0

for v in VIEWS:
    eye, tgt, lens = STATION[sys.argv and v or v]
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(tgt) - Vector(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (ASSET, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_HUB_DONE", ASSET, len(VIEWS))
