# Night-mode hero / detail previews for mega_arcology_b.glb (Cycles CPU, deterministic).
# Run: PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews <blender> --background --python scripts/preview_night.py
import bpy, math, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.abspath(os.path.join(HERE, "..", "out", "mega_arcology_b.glb"))
OUT = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath(os.path.join(HERE, "..", "previews"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.device = 'CPU'
sc.render.resolution_x = 800
sc.render.resolution_y = 1000
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("night")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.010, 0.014, 0.032, 1.0)
bg.inputs[1].default_value = 1.0


def sun(name, d, energy, color, angle=3.0):
    li = bpy.data.lights.new(name, 'SUN')
    li.energy = energy
    li.color = color
    li.angle = math.radians(angle)
    o = bpy.data.objects.new(name, li)
    o.location = (0, 0, 0)
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(d)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


sun("moon", (0.45, 0.55, 0.8), 1.6, (0.62, 0.78, 1.0))
sun("mag_fill", (-0.8, -0.35, 0.35), 0.9, (1.0, 0.22, 0.68))
sun("cyan_rim", (0.3, -0.85, 0.45), 0.6, (0.25, 0.85, 1.0))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 6000.0

VIEWS = [
    # name, camera pos (Blender), look-at, lens
    ("night_hero", (85.0, -390.0, 26.0), (-10.0, 0.0, 205.0), 26.0),
    ("night_side", (-330.0, -210.0, 120.0), (-20.0, 0.0, 230.0), 30.0),
    ("night_pods", (-28.0, 58.0, 132.0), (-88.0, 22.0, 132.0), 34.0),
    ("night_crown", (-38.0, -120.0, 470.0), (-120.0, 0.0, 478.0), 40.0),
    ("night_hub", (46.0, -62.0, 284.0), (0.0, 0.0, 297.0), 38.0),
]
for name, pos, tgt, lens in VIEWS:
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUT, "mega_arcology_b_%s.png" % name)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_NIGHT_DONE")
