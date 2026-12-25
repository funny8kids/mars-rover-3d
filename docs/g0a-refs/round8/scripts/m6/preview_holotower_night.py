# Night-city hero previews for mega_holotower.glb (m6, round 8).
# Run:
#   blender --background --python scripts/preview_holotower_night.py -- <glb> <outdir> [views...] [--samples N] [--scale F]
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
samples = 24
scale = 1.0
rest = []
i = 0
while i < len(argv):
    if argv[i] == "--samples":
        samples = int(argv[i + 1]); i += 2
    elif argv[i] == "--scale":
        scale = float(argv[i + 1]); i += 2
    else:
        rest.append(argv[i]); i += 1
GLB = os.path.abspath(rest[0]); OUTDIR = os.path.abspath(rest[1])
os.makedirs(OUTDIR, exist_ok=True)
views = rest[2:] or ["hero", "base", "ring", "crown", "ads"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = samples
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.016, 0.035, 1); bg.inputs[1].default_value = 0.6


def sun(name, loc, energy, color=(1, 1, 1), angle=3.0, target=(0, 0, 215)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.color = color; d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o


sun("moon_key", (-500, -700, 1100), 3.2, (0.62, 0.80, 1.0), 1.5)
sun("magenta_rim", (700, 500, 480), 1.6, (1.0, 0.25, 0.72), 4.0)
sun("cyan_fill", (300, -900, 260), 1.1, (0.25, 0.80, 1.0), 6.0)
sun("amber_under", (-600, 300, 110), 0.5, (1.0, 0.52, 0.2), 8.0)

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
# name: (camera pos, look-at, lens mm, res x, res y)
SHOTS = {
    "hero":  ((-280, -540, 230), (0, 0, 214), 38, 760, 1140),
    "front": ((60, -660, 190), (0, 0, 212), 32, 760, 1140),
    "base":  ((-135, -200, 36), (0, 0, 30), 26, 900, 900),
    "ring":  ((-155, -235, 272), (0, 0, 268), 30, 900, 700),
    "crown": ((-105, -135, 425), (-6, 0, 407), 34, 900, 800),
    "ads":   ((-125, 30, 152), (-31, 0, 146), 42, 760, 900),
    "top":   ((-330, -430, 520), (0, 0, 388), 34, 800, 800),
}
for v in views:
    pos, tgt, lens, rx, ry = SHOTS[v]
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    cam_d.clip_start = 0.5; cam_d.clip_end = 20000.0
    sc.render.resolution_x = int(rx * scale); sc.render.resolution_y = int(ry * scale)
    sc.render.filepath = os.path.join(OUTDIR, "holotower_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)
print("PREVIEW_DONE holotower")
