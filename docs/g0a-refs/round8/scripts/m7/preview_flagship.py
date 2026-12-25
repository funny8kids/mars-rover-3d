# Night-city preview renders for mega_flagship.glb (m7, Round 8).
# Usage: blender --background --python scripts/preview_flagship.py -- <glb> <outdir> [job ...]
# Renders mothership / escort / fleet / closeups under cold moonlight + cyan/magenta rim
# light so the neon strips, engine flames, ad screens and window decks read.
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(argv[1]) if len(argv) > 1 else os.getcwd()
JOBSEL = argv[2:] or ["mothership", "escort", "fleet", "closeups"]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("IMPORTED", [o.name for o in meshes])

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 20
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
sc.view_settings.exposure = 0.55

world = bpy.data.worlds.new("night")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.010, 0.014, 0.032, 1.0)
bg.inputs[1].default_value = 1.0


def sun(name, direction, color, energy, angle=4.0):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    dv = Vector(direction).normalized()
    o.rotation_euler = dv.to_track_quat("-Z", "Y").to_euler()
    return o


sun("moon", (0.45, 0.55, -0.70), (0.62, 0.80, 1.00), 2.4)
sun("magenta_rim", (-0.65, -0.55, -0.25), (1.00, 0.22, 0.62), 1.2)
sun("cyan_fill", (0.30, -0.20, 0.90), (0.25, 0.80, 1.00), 0.5)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.5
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


def fit_camera(center, corners, dirn, lens, aspect, margin=0.88):
    dirn = Vector(dirn).normalized()
    fwd = -dirn
    upw = Vector((0, 0, 1))
    right = fwd.cross(upw)
    if right.length < 1e-6:
        right = Vector((1, 0, 0))
    right.normalize()
    up = right.cross(fwd).normalized()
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
    "bow": (-0.55, -1.0, 0.16),
}

PLAN = {
    "mothership": [("hero", (1024, 576), 50), ("side", (1100, 470), 55),
                   ("under", (980, 552), 50), ("rear", (980, 552), 55)],
    "escort": [("hero", (900, 520), 55), ("side", (960, 440), 62)],
    "fleet": [("hero", (1152, 600), 52)],
}


def set_objs(objs):
    for o in meshes:
        o.hide_render = o not in objs


for job in JOBSEL:
    if job in ("mothership", "escort"):
        pre = "mothership_a" if job == "mothership" else "escort_a"
        objs = [o for o in meshes if o.name.startswith(pre)]
        set_objs(objs)
        mn, mx = bbox_of(objs)
        center = (mn + mx) * 0.5
        corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y)
                   for z in (mn.z, mx.z)]
        for vname, (rx, ry), lens in PLAN[job]:
            sc.render.resolution_x = rx
            sc.render.resolution_y = ry
            sc.render.resolution_percentage = 100
            d = fit_camera(center, corners, VIEWS[vname], lens, rx / ry)
            sc.render.filepath = os.path.join(OUTDIR, "night_%s_%s.png" % (job, vname))
            bpy.ops.render.render(write_still=True)
            print("RENDERED", sc.render.filepath, "dist=%.1f" % d, flush=True)
    elif job == "fleet":
        set_objs(meshes)
        mn, mx = bbox_of(meshes)
        center = (mn + mx) * 0.5
        corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y)
                   for z in (mn.z, mx.z)]
        for vname, (rx, ry), lens in PLAN["fleet"]:
            sc.render.resolution_x = rx
            sc.render.resolution_y = ry
            sc.render.resolution_percentage = 100
            d = fit_camera(center, corners, VIEWS[vname], lens, rx / ry)
            sc.render.filepath = os.path.join(OUTDIR, "night_%s_%s.png" % (job, vname))
            bpy.ops.render.render(write_still=True)
            print("RENDERED", sc.render.filepath, "dist=%.1f" % d, flush=True)
    elif job == "closeups":
        # note: Blender import of glTF (x,y,z)->(x,-z,y): ship nose = Blender -Y, up = +Z
        set_objs([o for o in meshes if o.name.startswith("mothership_a")])
        shots = [
            # name, focus point, dir, lens, res
            ("bridge", (-20.0, -96.0, 56.0), (-0.55, -0.80, 0.28), 55, (900, 576)),
            ("ads", (46.0, -88.0, 17.0), (-0.72, -0.55, 0.06), 62, (900, 540)),
            ("engines", (30.0, 190.0, 22.0), (0.55, 0.80, 0.16), 55, (900, 576)),
            ("hangar", (0.0, -150.0, -36.0), (-0.45, -0.85, -0.20), 55, (900, 556)),
            ("keel", (6.0, 30.0, -58.0), (-0.50, -0.35, -0.80), 55, (900, 540)),
            ("fins", (0.0, 185.0, 0.0), (0.50, 0.65, 0.42), 45, (900, 576)),
            ("escort_hero", None, None, 0, None),
        ]
        for name, focus, dirn, lens, res in shots[:-1]:
            sc.render.resolution_x = res[0]
            sc.render.resolution_y = res[1]
            sc.render.resolution_percentage = 100
            f = Vector(focus)
            dv = Vector(dirn).normalized()
            cam_d.lens = lens
            cam.location = f + dv * 105.0
            cam.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(OUTDIR, "night_close_%s.png" % name)
            bpy.ops.render.render(write_still=True)
            print("RENDERED", sc.render.filepath, flush=True)
        # escort closeup
        eobjs = [o for o in meshes if o.name.startswith("escort_a")]
        set_objs(eobjs)
        mn, mx = bbox_of(eobjs)
        center = (mn + mx) * 0.5
        corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y)
                   for z in (mn.z, mx.z)]
        sc.render.resolution_x = 900
        sc.render.resolution_y = 520
        d = fit_camera(center, corners, (-0.80, -0.85, 0.32), 55, 900 / 520)
        sc.render.filepath = os.path.join(OUTDIR, "night_close_escort_hero.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath, "dist=%.1f" % d, flush=True)

print("FLAGSHIP_PREVIEW_DONE", JOBSEL)
