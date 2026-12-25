# Per-node close-up previews for mega_skyring.glb (WP m2).
# Same Cycles recipe as .scratch/blender/preview_cycles.py, but frames each kit node
# on its own and adds night variants that let the neon / mega_windows emission read.
# Run: RSB_PREVIEW_OUT=$OUT/previews ../../../.scratch/blender/squashfs-root/AppRun \
#          --background --python scripts/preview_nodes.py -- <glb> [node:view ...]
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
WANT = set(argv[1:])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.environ.get("RSB_PV_SPP", "12"))
sc.cycles.device = "CPU"
_res = os.environ.get("RSB_PV_RES", "640x480").split("x")
sc.render.resolution_x = int(_res[0])
sc.render.resolution_y = int(_res[1])
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")

LIGHTS = []
for i, (name, loc, energy) in enumerate((("key", (4, -5, 6), 5.0), ("rim", (-5, 4, 3), 1.6), ("fill", (-2, -6, 1), 0.9))):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    LIGHTS.append(o)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

# name: (view dir (from focus to camera), lens, dist factor of size, focus z bias (fraction of size), night)
VIEWS = {
    "skyring_span": [
        ("pit", (-0.30, -0.85, -0.25), 45, 1.68, 0.02, 0),
        ("top", (-0.62, -0.62, 0.48), 50, 1.52, 0.00, 0),
        ("end", (0.95, -0.42, 0.20), 55, 1.62, 0.00, 0),
        ("night", (-0.40, -0.82, 0.24), 50, 1.52, 0.00, 1),
    ],
    "skyring_pier": [
        ("a", (-0.50, -0.82, 0.10), 45, 2.02, 0.00, 0),
        ("b", (-0.35, -0.80, -0.42), 40, 1.78, -0.03, 0),
        ("top", (-0.55, -0.72, 0.28), 55, 0.74, 0.42, 0),
        ("base", (-0.62, -0.70, 0.26), 50, 0.88, -0.27, 0),
        ("night", (-0.50, -0.82, 0.10), 45, 2.02, 0.00, 1),
    ],
}


def set_mode(night):
    if night:
        bg.inputs[0].default_value = (0.008, 0.011, 0.024, 1)
        bg.inputs[1].default_value = 0.30
        LIGHTS[0].data.energy = 0.45
        LIGHTS[0].data.color = (0.55, 0.70, 1.0)
        LIGHTS[1].data.energy = 0.25
        LIGHTS[2].data.energy = 0.12
    else:
        bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
        bg.inputs[1].default_value = 0.55
        LIGHTS[0].data.energy = 5.0
        LIGHTS[0].data.color = (1.0, 1.0, 1.0)
        LIGHTS[1].data.energy = 1.6
        LIGHTS[2].data.energy = 0.9


for ob in meshes:
    name = ob.name.split(".")[0]
    if name not in VIEWS:
        continue
    if WANT and not any(w.startswith(name + ":") for w in WANT):
        continue
    for o in meshes:
        o.hide_render = (o is not ob)
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for c in ob.bound_box:
        w = ob.matrix_world @ Vector(c)
        for k in range(3):
            mn[k] = min(mn[k], w[k])
            mx[k] = max(mx[k], w[k])
    ctr = (mn + mx) / 2
    size = max((mx - mn)[k] for k in range(3))
    cam_d.clip_start = max(0.01, size / 2000)
    cam_d.clip_end = max(2000.0, size * 30)
    for (tag, d, lens, fd, fz, night) in VIEWS[name]:
        if WANT and (name + ":" + tag) not in WANT:
            continue
        set_mode(night)
        dirn = Vector(d).normalized()
        focus = ctr + Vector((0, 0, size * fz))
        cam.location = focus + dirn * (size * fd)
        cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = lens
        sc.render.filepath = os.path.join(OUTDIR, "mega_skyring_%s_%s.png" % (name.replace("skyring_", ""), tag))
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath)
print("NODE_PREVIEW_DONE")
