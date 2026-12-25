"""Night-palette preview of mega_refinery.glb (m9).

Standard preview_cycles.py uses a warm neutral studio light (good for geometry);
this companion renders the same GLB under the Round-7 night mood: deep indigo
world, cold cyan moonlight, magenta fill, bloom via compositor Glare, so the
neon_cyan / neon_amber / neon_red / mega_windows emissives can be judged.

Run:
  PYTHONHASHSEED=0 RSB_PREVIEW_OUT=$PWD/previews \
    blender --background --python scripts/preview_night.py -- out/mega_refinery.glb [views...]
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
GLB = os.path.abspath(argv[0]) if argv else os.path.join(HERE, "..", "out", "mega_refinery.glb")
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(HERE, "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)
VIEWS = argv[1:] or ["front", "threeq", "aerial"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

deps = bpy.context.evaluated_depsgraph_get()
mn = Vector((1e9,) * 3)
mx = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i])
            mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 32
sc.cycles.device = "CPU"
sc.render.resolution_x = 960
sc.render.resolution_y = 600
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
sc.render.film_transparent = False

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.016, 0.019, 0.040, 1)
bg.inputs[1].default_value = 0.7


def sun(name, loc, energy, color, angle=6.0):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    return o


sun("moon_cool", (-0.55, -0.65, 1.0), 6.0, (0.55, 0.78, 1.0))
sun("fill_magenta", (0.9, 0.35, 0.35), 2.2, (1.0, 0.18, 0.62))
sun("rim_cyan", (0.15, 0.95, 0.55), 1.8, (0.2, 0.85, 1.0))
sun("warm_ground", (0.2, -0.3, -0.8), 0.9, (1.0, 0.45, 0.2))

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
cam_d.clip_end = 5000.0

# view: (direction from focus to camera, lens, distance factor, focus z offset in size units)
SPAN = {
    "front": ((0.0, -1.0, 0.16), 58, 1.75, 0.0),
    "threeq": ((-0.78, -0.9, 0.34), 55, 1.75, 0.0),
    "aerial": ((-0.55, -0.75, 0.85), 50, 1.85, -0.02),
    "east": ((0.85, -0.75, 0.26), 55, 1.7, 0.0),
    "low": ((-0.65, -1.0, -0.06), 40, 1.45, 0.03),
}

# (compositor Glare API changed in Blender 5.2; emissives are rendered directly)

for v in VIEWS:
    if v == "player":
        # ground-level 3 m eye view from the south, like the in-game crater camera
        cam.location = Vector((50.0, -455.0, 3.0))
        focus = Vector((0.0, 10.0, 92.0))
        cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = 24.0
    else:
        d, lens, fd, fz = SPAN.get(v, SPAN["front"])
        dirn = Vector(d).normalized()
        focus = ctr + Vector((0, 0, size * fz))
        cam.location = focus + dirn * (size * fd)
        cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "mega_refinery_night_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("NIGHT_PREVIEW_DONE", GLB)
