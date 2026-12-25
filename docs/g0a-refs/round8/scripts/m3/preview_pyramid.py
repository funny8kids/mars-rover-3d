# Night-mode hero / detail previews for mega_pyramid.glb (Cycles CPU, deterministic).
# Run: PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews <blender> --background --python scripts/preview_pyramid.py [views...]
import bpy, math, os, sys, time
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.abspath(os.path.join(HERE, "..", "out", "mega_pyramid.glb"))
OUT = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath(os.path.join(HERE, "..", "previews"))
os.makedirs(OUT, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMP = int(os.environ.get("RSB_SAMPLES", "18"))
RESX = int(os.environ.get("RSB_RESX", "560"))
RESY = int(os.environ.get("RSB_RESY", "760"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = SAMP
sc.cycles.device = 'CPU'
sc.render.resolution_x = RESX
sc.render.resolution_y = RESY
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("night")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.016, 0.024, 0.052, 1.0)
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


sun("moon", (0.45, 0.55, 0.8), 2.8, (0.62, 0.78, 1.0))
sun("mag_fill", (-0.8, -0.35, 0.35), 1.3, (1.0, 0.22, 0.68))
sun("cyan_rim", (0.3, -0.85, 0.45), 0.9, (0.25, 0.85, 1.0))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 1.0
cam_d.clip_end = 9000.0

VIEWS = [
    # name, camera pos (Blender), look-at, lens
    ("night_hero", (-330.0, -640.0, 55.0), (0.0, 0.0, 330.0), 26.0),
    ("night_front", (0.0, -760.0, 28.0), (0.0, 0.0, 320.0), 24.0),
    ("night_gate", (46.0, -248.0, 4.0), (0.0, -118.0, 34.0), 22.0),
    ("night_crown", (-210.0, -270.0, 705.0), (0.0, 0.0, 790.0), 42.0),
    ("night_terrace", (-268.0, -330.0, 286.0), (-6.0, 0.0, 305.0), 38.0),
    ("night_side", (420.0, -420.0, 150.0), (0.0, 0.0, 360.0), 30.0),
]
want = argv or [v[0] for v in VIEWS]
for name, pos, tgt, lens in VIEWS:
    if name not in want:
        continue
    cam.location = pos
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUT, "mega_pyramid_%s.png" % name)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, "%.1fs" % (time.time() - t0))
print("PREVIEW_NIGHT_DONE")
