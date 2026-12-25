# preview_stadium.py — night/hero Cycles previews for mega_stadium.glb (WP m4 R8).
# Run:
#   PYTHONHASHSEED=0 RSB_PREVIEW_OUT=<previews> <blender> --background --python scripts/preview_stadium.py -- \
#       <glb> [views...]
# Views: hero, player, close, top.  (deterministic; preview lights are NOT in the GLB)
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0]) if argv else ""
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "previews"))
os.makedirs(OUTDIR, exist_ok=True)
VIEWS = argv[1:] or ["hero", "player", "close"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 2
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'
sc.render.film_transparent = False

# world: deep indigo night
w = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.010, 0.016, 0.040, 1.0)
bg.inputs[1].default_value = 0.55

# dark ground disc (preview only, r=900)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1200.0, fill_type='NGON', location=(0, 0, -0.05))
gr = bpy.context.active_object
gm = bpy.data.materials.new("preview_ground")
gm.use_nodes = True
gb = gm.node_tree.nodes.get("Principled BSDF")
gb.inputs["Base Color"].default_value = (0.018, 0.020, 0.028, 1.0)
gb.inputs["Roughness"].default_value = 0.92
if "Specular IOR Level" in gb.inputs:
    gb.inputs["Specular IOR Level"].default_value = 0.05
gr.data.materials.append(gm)

def sun(name, rot_deg, energy, color, angle=3.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.angle = math.radians(angle)
    d.color = color
    o = bpy.data.objects.new(name, d)
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    sc.collection.objects.link(o)
    return o

# cold moonlight key from north-west, magenta rim from east, cyan fill from south
sun("moon_key", (58.0, 0.0, 38.0), 2.0, (0.72, 0.82, 1.0))
sun("rim_magenta", (66.0, 0.0, -115.0), 0.75, (1.0, 0.35, 0.75))
sun("fill_cyan", (72.0, 0.0, 185.0), 0.4, (0.35, 0.85, 1.0))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 5000.0

# view: (camera pos, target, lens mm, res_x, res_y, samples)
SPAN = {
    "hero":   ((470.0, -610.0, 285.0), (0.0, 0.0, 175.0), 30.0, 800, 520, 14),
    "hero2":  ((-430.0, -450.0, 200.0), (0.0, 0.0, 195.0), 30.0, 800, 520, 14),
    "player": ((0.0, -315.0, 3.0), (0.0, 0.0, 130.0), 22.0, 700, 420, 12),
    "player2": ((235.0, 255.0, 3.0), (0.0, 0.0, 125.0), 22.0, 700, 420, 12),
    "close":  ((-150.0, -215.0, 105.0), (-35.0, -35.0, 165.0), 30.0, 700, 460, 14),
    "top":    ((0.0, -300.0, 560.0), (0.0, 0.0, 80.0), 26.0, 700, 460, 10),
}
for v in VIEWS:
    pos, tgt, lens, rx, ry, spp = SPAN.get(v, SPAN["hero"])
    cam.location = Vector(pos)
    cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.resolution_x = rx
    sc.render.resolution_y = ry
    sc.cycles.samples = spp
    sc.render.filepath = os.path.join(OUTDIR, "mega_stadium_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)
print("STADIUM_PREVIEW_DONE", VIEWS, flush=True)
