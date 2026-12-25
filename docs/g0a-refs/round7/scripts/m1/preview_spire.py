# Night-city hero previews for mega_spire.glb (m1). Run:
#   blender --background --python scripts/preview_spire.py -- <glb> <outdir> [views...]
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
GLB = os.path.abspath(argv[0]); OUTDIR = os.path.abspath(argv[1])
os.makedirs(OUTDIR, exist_ok=True)
views = argv[2:] or ["hero", "full", "base", "crown", "climber", "street"]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 32
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.016, 0.035, 1); bg.inputs[1].default_value = 0.6

def sun(name, loc, energy, color=(1, 1, 1), angle=3.0):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.color = color; d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 420)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o

sun("moon_key", (-500, -700, 1200), 3.2, (0.62, 0.80, 1.0), 1.5)
sun("magenta_rim", (700, 500, 500), 1.6, (1.0, 0.25, 0.72), 4.0)
sun("cyan_fill", (300, -900, 250), 1.1, (0.25, 0.80, 1.0), 6.0)
sun("amber_under", (-600, 300, 120), 0.5, (1.0, 0.52, 0.2), 8.0)

cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
# name: (camera pos, look-at, lens mm, res x, res y)
SHOTS = {
    "hero":    ((-560, -950, 250), (0, 0, 432), 46, 760, 1140),
    "full":    ((-1300, -2500, 700), (0, 0, 1120), 62, 720, 1200),
    "base":    ((-400, -520, 108), (0, 0, 84), 38, 900, 900),
    "crown":   ((-310, -370, 730), (0, 0, 810), 36, 900, 800),
    "climber": ((-58, -110, 1638), (0, 0, 1651), 48, 800, 800),
    "street":  ((-60, -620, 14), (0, 0, 330), 30, 760, 1140),
}
for v in views:
    pos, tgt, lens, rx, ry = SHOTS[v]
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    cam_d.clip_start = 1.0; cam_d.clip_end = 20000.0
    sc.render.resolution_x = rx; sc.render.resolution_y = ry
    sc.render.filepath = os.path.join(OUTDIR, "spire_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)
