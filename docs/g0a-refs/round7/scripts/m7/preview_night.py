# Night-city preview renders for mega_airships.glb (m7).
# Usage: blender --background --python scripts/preview_night.py -- <glb> <outdir> [node ...]
# Renders each kit node in isolation (hero / side / under views) under cold moonlight +
# cyan/magenta rim lights so the neon strips, engine glows and ads screens read.
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(argv[1]) if len(argv) > 1 else os.getcwd()
NODES = argv[2:] or ["airship_a", "airship_b", "flyer_a", "flyer_b"]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("IMPORTED", [o.name for o in meshes])

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 28
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
sc.view_settings.exposure = 0.6

world = bpy.data.worlds.new("night")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.012, 0.016, 0.034, 1.0)
bg.inputs[1].default_value = 1.0


def sun(name, direction, color, energy, angle=4.0):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    dv = Vector(direction).normalized()          # direction the light travels
    o.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
    return o


# cold moon key from upper front-left, magenta rim from behind-right, cyan kicker below-left
sun("moon", (0.45, 0.55, -0.70), (0.62, 0.80, 1.00), 2.2)
sun("magenta_rim", (-0.65, -0.55, -0.25), (1.00, 0.22, 0.62), 1.1)
sun("cyan_fill", (0.30, -0.20, 0.90), (0.25, 0.80, 1.00), 0.45)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.1
cam_d.clip_end = 20000.0


def bbox_of(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def fit_camera(center, corners, dirn, lens, aspect, margin=0.86):
    dirn = Vector(dirn).normalized()
    fwd = -dirn
    upw = Vector((0, 0, 1))
    right = fwd.cross(upw)
    if right.length < 1e-6:
        right = Vector((1, 0, 0))
    right.normalize()
    up = right.cross(fwd).normalized()
    # sensor 36 mm on the larger dimension
    if aspect >= 1.0:
        th = (18.0 / lens) * margin
        tv = th / aspect
    else:
        tv = (18.0 / lens) * margin
        th = tv * aspect
    d = 0.0
    for c in corners:
        rel = c - center
        r = rel.dot(right)
        u = rel.dot(up)
        q = rel.dot(fwd)
        d = max(d, abs(r) / th - q, abs(u) / tv - q)
    d *= 1.06
    cam.location = center + dirn * d
    cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = lens
    return d


VIEWS = {
    "hero": (-0.88, -0.92, 0.34),
    "side": (-1.0, -0.06, 0.10),
    "under": (-0.55, -0.62, -0.62),
    "rear": (0.62, 0.95, 0.28),
    "top": (-0.25, -0.35, 1.0),
}

JOBS = {
    "airship_a": [("hero", (1024, 576), 50), ("side", (1024, 512), 55), ("under", (1024, 576), 50)],
    "airship_b": [("hero", (1024, 576), 50), ("side", (1024, 512), 55), ("under", (1024, 576), 50)],
    "flyer_a": [("hero", (960, 540), 55), ("side", (960, 480), 60), ("under", (960, 540), 55)],
    "flyer_b": [("hero", (960, 540), 55), ("side", (960, 480), 60), ("under", (960, 540), 55)],
    "fleet": [("hero", (1280, 640), 55)],
}

for node in NODES:
    if node == "fleet":
        objs = meshes
        tag = "fleet"
    else:
        objs = [o for o in meshes if o.name == node]
        if not objs:
            # glTF importer may suffix the object name
            objs = [o for o in meshes if o.name.startswith(node)]
        tag = node
    for o in meshes:
        o.hide_render = o not in objs
    mn, mx = bbox_of(objs)
    center = (mn + mx) * 0.5
    corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    for vname, (rx, ry), lens in JOBS.get(node, [("hero", (960, 540), 55)]):
        sc.render.resolution_x = rx
        sc.render.resolution_y = ry
        sc.render.resolution_percentage = 100
        d = fit_camera(center, corners, VIEWS[vname], lens, rx / ry)
        sc.render.filepath = os.path.join(OUTDIR, "night_%s_%s.png" % (tag, vname))
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath, "dist=%.1f" % d, flush=True)

print("NIGHT_PREVIEW_DONE", NODES)
