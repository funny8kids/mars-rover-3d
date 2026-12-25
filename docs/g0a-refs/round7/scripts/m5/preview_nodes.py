# Per-node close-up previews for mega_maglev.glb (same lighting recipe as
# .scratch/blender/preview_cycles.py, but frames each kit node on its own).
# Run: RSB_PREVIEW_OUT=$PWD/previews blender --background --python preview_nodes.py -- <glb>
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.device = "CPU"
sc.render.resolution_x = 840
sc.render.resolution_y = 620
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55

for i, (name, loc, energy) in enumerate((("key", (4, -5, 6), 5.0), ("rim", (-5, 4, 3), 1.6), ("fill", (-2, -6, 1), 0.9))):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

# name: (view dir, lens, dist factor, up-bias of focus)
VIEWS = {
    "maglev_span": [("a", (-0.55, -0.80, 0.22), 55, 1.35), ("b", (0.75, 0.55, -0.10), 60, 1.25)],
    "maglev_pylon": [("a", (-0.65, -0.72, 0.28), 55, 1.45), ("b", (0.72, -0.55, 0.12), 55, 1.45)],
    "maglev_station": [("a", (-0.60, -0.78, 0.26), 50, 1.40), ("b", (0.72, 0.55, 0.18), 50, 1.40)],
}

for ob in meshes:
    name = ob.name.split(".")[0]
    if name not in VIEWS:
        continue
    others = [o for o in meshes if o is not ob]
    for o in others:
        o.hide_render = True
    ob.hide_render = False
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for k in range(3):
            mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
    ctr = (mn + mx) / 2
    size = max((mx - mn)[k] for k in range(3))
    cam_d.clip_start = max(0.01, size / 2000)
    cam_d.clip_end = max(2000.0, size * 30)
    for (tag, d, lens, fd) in VIEWS[name]:
        dirn = Vector(d).normalized()
        dist = size * fd
        cam.location = ctr + dirn * dist
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = lens
        sc.render.filepath = os.path.join(OUTDIR, "mega_maglev_%s_%s.png" % (name.replace("maglev_", ""), tag))
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath)
print("NODE_PREVIEW_DONE")
