# m8 — extra cinematic previews for mega_arch.glb (day studio look = preview_cycles.py; --night = dark blue world).
# Usage: RSB_PREVIEW_OUT=$OUT/previews blender --background --python scripts/preview_extra.py -- <glb> [--night] [view ...]
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
rest = argv[1:]
NIGHT = "--night" in rest
rest = [a for a in rest if a != "--night"]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
RES = os.environ.get("RSB_PREVIEW_RES", "640x360")
SPP = int(os.environ.get("RSB_PREVIEW_SPP", "16"))
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.device = 'CPU'
rx, ry = [int(v) for v in RES.split("x")]
sc.render.resolution_x = rx; sc.render.resolution_y = ry
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")


def light(name, loc, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2); d.color = color
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


if NIGHT:
    bg.inputs[0].default_value = (0.006, 0.010, 0.026, 1); bg.inputs[1].default_value = 0.30
    light("moon", (-5, -4, 8), 0.55, (0.62, 0.74, 1.0))
    light("fill", (4, -6, 2), 0.12, (0.5, 0.6, 1.0))
else:
    bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
    light("key", (4, -5, 6), 5.0); light("rim", (-5, 4, 3), 1.6); light("fill", (-2, -6, 1), 0.9)

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.5; cam_d.clip_end = 8000.0

# name: (location, target, lens_mm)
VIEWS = {
    "hub":       ((0, -640, 14), (0, 0, 275), 26),
    "hero34":    ((-430, -470, 30), (0, 0, 250), 26),
    "hero_l":    ((-470, -360, 160), (-40, 0, 290), 26),
    "top":       ((30, -430, 640), (0, 0, 340), 28),
    "tower":     ((400, -300, 320), (238, 0, 425), 34),
    "tower_base": ((330, -190, 40), (238, 0, 70), 30),
    "liner":     ((70, -240, 375), (0, 0, 408), 30),
    "crown":     ((135, -270, 585), (0, 0, 532), 28),
    "corridor":  ((150, -170, 245), (20, 0, 215), 30),
    "base":      ((120, -160, 45), (105, 0, 18), 28),
}
for v in (rest or list(VIEWS)):
    loc, tgt, lens = VIEWS[v]
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    suffix = "_night" if NIGHT else ""
    sc.render.filepath = os.path.join(OUTDIR, "mega_arch_%s%s.png" % (v, suffix))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
