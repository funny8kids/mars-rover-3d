# m8 — extra close-up previews for mega_gate.glb (same look as .scratch/blender/preview_cycles.py).
# Usage: RSB_PREVIEW_OUT=$OUT/previews blender --background --python scripts/preview_extra.py -- <glb> [view ...]
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
sc.render.resolution_x = 700; sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
def light(name, loc, energy):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
light("key", (4, -5, 6), 5.0); light("rim", (-5, 4, 3), 1.6); light("fill", (-2, -6, 1), 0.9)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.1; cam_d.clip_end = 5000.0
# name: (location, target, lens_mm)
VIEWS = {
    "hero_low":   ((55, -330, 18),  (0, 0, 108), 30),
    "ring_close": ((12, -178, 108), (0, 0, 100), 34),
    "pylon_close": ((152, -140, 158), (81, 0, 162), 32),
    "base_close": ((46, -98, 34), (0, 0, 11), 28),
    "beam_close": ((30, -95, 232), (30, 0, 216), 30),
}
for v in (argv[1:] or list(VIEWS)):
    loc, tgt, lens = VIEWS[v]
    cam.location = Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "mega_gate_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
