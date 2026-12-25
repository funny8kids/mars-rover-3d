# Night "Neon Ark" preview for mega_arcology_a.glb (Cycles CPU).
# Usage:
#   RSB_PREVIEW_OUT=<dir> blender --background --python preview_arcology_night.py -- <glb> [views...]
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
VIEWS = argv[1:] or ["hero", "wide", "crown", "hangar", "helipad", "bridge"]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 32
sc.cycles.device = 'CPU'
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("night") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.015, 0.036, 1)
bg.inputs[1].default_value = 0.65


def sun(name, toward, energy, color, angle=4.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    o.location = Vector(toward) * 500.0
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(toward)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


sun("moon_key", (-0.50, -0.62, 0.72), 2.4, (0.55, 0.74, 1.0))
sun("magenta_rim", (0.78, 0.48, 0.30), 2.0, (1.0, 0.24, 0.64))
sun("cyan_fill", (0.25, -0.85, 0.12), 0.7, (0.16, 0.78, 1.0))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 1.0
cam_d.clip_end = 4000.0

# name: (target, cam position, lens, res_x, res_y)
SHOTS = {
    'hero':    ((0, 0, 240), (-400, -640, 130), 46, 760, 980),
    'wide':    ((0, 0, 240), (30, -850, 150), 48, 760, 980),
    'crown':   ((0, -8, 452), (120, -250, 462), 52, 900, 700),
    'hangar':  ((20, -136, 180), (-118, -348, 228), 52, 920, 680),
    'helipad': ((10, 100, 270), (72, 332, 335), 52, 920, 680),
    'bridge':  ((126, -14, 236), (262, -152, 290), 56, 920, 680),
    'terrace': ((0, -80, 100), (-95, -235, 150), 45, 920, 680),
}

for v in VIEWS:
    tgt, pos, lens, rx, ry = SHOTS[v]
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    cam_d.lens = lens
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUTDIR, "mega_arcology_a_night_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("NIGHT_PREVIEW_DONE")
