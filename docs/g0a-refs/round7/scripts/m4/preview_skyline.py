# preview_skyline.py — headless Cycles previews for mega_skyline.glb (WP m4).
# Run: PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews \
#        <repo>/.scratch/blender/squashfs-root/AppRun --background --python scripts/preview_skyline.py -- \
#        $PWD/out/mega_skyline.glb ring_threeq ring_top player_dome player_antenna row
# Views: ring_threeq, ring_top, player_dome (origin eye 3 m -> az 0 dome), player_mono (az 120),
#        player_antenna (az 240), row (tower row close-up), dome_close, monolith_close.
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath(os.path.join(HERE, "..", "previews"))
ASSET = os.path.splitext(os.path.basename(GLB))[0]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

# dark night ground plane (preview only, not in the GLB)
bpy.ops.mesh.primitive_plane_add(size=6000.0, location=(0, 0, 0))
gp = bpy.context.object
gp.name = "preview_ground"
gm = bpy.data.materials.new("preview_ground")
gm.use_nodes = True
gb = gm.node_tree.nodes.get("Principled BSDF")
gb.inputs["Base Color"].default_value = (0.006, 0.007, 0.012, 1)
gb.inputs["Roughness"].default_value = 0.75
gb.inputs["Metallic"].default_value = 0.05
gp.data.materials.append(gm)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(os.environ.get("RSB_SAMPLES", "24"))
sc.cycles.device = 'CPU'
sc.cycles.use_denoising = False
sc.render.resolution_x = 900
sc.render.resolution_y = 1100
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.016, 0.036, 1)
bg.inputs[1].default_value = 0.55


def light(name, loc, energy, color=(1, 1, 1), angle=2.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
    return o


light("key", (4, -5, 6), 3.2, (0.80, 0.90, 1.0))      # cold moon key
light("rim", (-5, 4, 3), 1.4, (1.0, 0.45, 0.72))     # magenta rim
light("fill", (-2, -6, 1), 0.8, (0.55, 0.85, 1.0))   # cyan fill

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 20000.0


def polar(az_deg, r, z):
    a = math.radians(az_deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


# view: (camera position, look-at target, lens mm)  — Blender coords (z up)
VIEWS = {
    "ring_threeq": (polar(35, 2500 * math.cos(math.radians(24)), 120 + 2500 * math.sin(math.radians(24))),
                    Vector((0, 0, 110)), 40),
    "ring_top": (Vector((0, 0, 2950)), Vector((0.01, 0, 0)), 30),
    "ring_back": (polar(215, 2500 * math.cos(math.radians(22)), 120 + 2500 * math.sin(math.radians(22))),
                  Vector((0, 0, 110)), 40),
    "player_dome": (Vector((0, 2, 3.0)), Vector((820, 0, 190)), 26),
    "player_mono": (Vector((0, 2, 3.0)), polar(120, 820, 175), 26),
    "player_antenna": (Vector((0, 2, 3.0)), polar(240, 820, 190), 26),
    "row": (polar(196, 470, 85), polar(205, 820, 165), 32),
    "dome_close": (polar(-28, 430, 95), Vector((790, -60, 60)), 32),
    "monolith_close": (polar(100, 470, 110), polar(120, 820, 190), 32),
}

LANDSCAPE = {"ring_threeq", "ring_top", "ring_back"}
for v in argv[1:]:
    pos, tgt, lens = VIEWS[v]
    cam.location = pos
    cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    if v in LANDSCAPE:
        sc.render.resolution_x = 1280
        sc.render.resolution_y = 760
    else:
        sc.render.resolution_x = 900
        sc.render.resolution_y = 1100
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (ASSET, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, flush=True)
print("PREVIEW_DONE", ASSET)
