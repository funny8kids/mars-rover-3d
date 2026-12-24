# Cycles preview renderer for the A3 signage assets (cycles CPU, 700x860, 24 samples).
# Same look as .scratch/blender/preview_cycles.py (Filmic / Medium High Contrast) but
# with the camera on the +Y side, because our signs face Blender +Y (the repo
# convention that exports to the app's -Z) and sun lamps must be on that side too.
#
# Usage:
#   PYTHONHASHSEED=0 AppRun --background --python render_signs.py -- \
#       <glb> <out-prefix> <floor0|1> <view:mode> [<view:mode> ...]
#   view in {face, threeq, rear, kit34, kitface}; mode in {day, night}
#   Output: <out-prefix>_<view>_<mode>.png
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
GLB, PREFIX, FLOOR = os.path.abspath(argv[0]), argv[1], argv[2] == "1"
SHOTS = [a.split(":") for a in argv[3:]]

os.makedirs(os.path.dirname(os.path.abspath(PREFIX)) or ".", exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

# report what came in
mats = [m for m in bpy.data.materials if m.use_nodes]
for m in mats:
    for n in m.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            print("IMPORTED_MAT", m.name, "emissionStrength=%.2f" % n.inputs["Emission Strength"].default_value,
                  "emissionLinked", n.inputs["Emission Color"].is_linked,
                  "baseLinked", n.inputs["Base Color"].is_linked,
                  "doubleSided", not m.use_backface_culling)


def set_emission(strength):
    """Scale ONLY the asset's sign_panel material (the studio floor is not the asset)."""
    n_set = 0
    for m in bpy.data.materials:
        if not m.use_nodes or m.name.startswith("_studio"):
            continue
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Emission Strength"].default_value = strength
                n_set += 1
    return n_set


# bounds of all imported meshes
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
ctr = (mn + mx) * 0.5
size = max((mx - mn)[i] for i in range(3))
print("BOUNDS", [round(v, 3) for v in mn], [round(v, 3) for v in mx], "size", round(size, 3))

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.device = "CPU"
sc.cycles.use_denoising = False
sc.render.resolution_x = 700
sc.render.resolution_y = 860
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 60.0
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = max(0.001, size / 2000.0)
cam_d.clip_end = max(1000.0, size * 20.0)
TAN_V = 18.0 / 60.0
TAN_H = TAN_V * 700.0 / 860.0   # 700x860: sensor fit AUTO maps 36 mm to the long side

SUNS = []


def clear_suns():
    for o in SUNS:
        bpy.data.objects.remove(o, do_unlink=True)
    SUNS.clear()


def sun(loc, energy, name, angle=2.0):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    SUNS.append(o)
    return o


# optional studio floor for the kit (not part of the GLB)
FLOOR_OBJ = None
if FLOOR:
    bpy.ops.mesh.primitive_plane_add(size=max(40.0, size * 5), location=(0, 0.5, 0.0))
    FLOOR_OBJ = bpy.context.object
    FLOOR_OBJ.name = "_studio_floor"
    fm = bpy.data.materials.new("_studio_floor")
    fm.use_nodes = True
    fb = fm.node_tree.nodes.get("Principled BSDF")
    fb.inputs["Base Color"].default_value = (0.055, 0.058, 0.064, 1)
    fb.inputs["Roughness"].default_value = 0.85
    fb.inputs["Emission Strength"].default_value = 0.0
    FLOOR_OBJ.data.materials.append(fm)

DIRS = {
    "face": (0.0, 1.0, 0.035),
    "threeq": (0.52, 0.82, 0.24),
    "rear": (0.50, -0.82, 0.22),
    "closeup": (-0.44, 0.86, 0.20),
    "detail": (-0.62, 0.74, 0.24),
    "kit34": (0.46, 0.85, 0.22),
    "kitface": (0.0, 1.0, 0.03),
}
# tight detail ROI on the left end of the fascia: code block, head of the label,
# corner cap + hex bolts, visor tab, bezel and gasket.
ROIS = {
    "closeup": ((-4.06, -0.25), (0.0, 0.62), (-0.98, 0.80)),
    "detail": ((-4.08, -2.55), (0.0, 0.62), (-0.98, 0.82)),
}


def render(view, mode):
    clear_emen = set_emission(1.92 if mode == "night" else 0.45)
    clear_suns()
    if mode == "day":
        bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
        bg.inputs[1].default_value = 0.55
        sun((4, 7, 6), 4.5, "key")
        sun((-6, 6, 2), 1.3, "fill")
        sun((3, -7, 5), 1.8, "rim")
    else:
        # night: emission is the subject; only a cold moon rim + faint fill so the frame reads
        bg.inputs[0].default_value = (0.012, 0.017, 0.028, 1)
        bg.inputs[1].default_value = 0.35
        sun((-5, -6, 6), 0.55, "moon_rim")
        sun((2, 7, 3), 0.14, "front_dust")

    d = Vector(DIRS.get(view, DIRS["face"])).normalized()
    up_world = Vector((0, 0, 1))
    right = d.cross(up_world)
    if right.length < 1e-6:
        right = Vector((1, 0, 0))
    right.normalize()
    up = right.cross(d).normalized()

    # project the bounding box (or a detail ROI) onto the camera plane
    if view in ROIS:
        (x0, x1), (y0, y1), (z0, z1) = ROIS[view]
        corners = [Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    else:
        corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    tgt = sum(corners, Vector((0, 0, 0))) / 8.0
    max_w = max(abs((c - tgt).dot(right)) for c in corners)
    max_h = max(abs((c - tgt).dot(up)) for c in corners)
    max_d = max(abs((c - tgt).dot(d)) for c in corners)
    dist = max(max_w / TAN_H, max_h / TAN_V) * 1.06 + max_d
    cam.location = tgt + d * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()

    sc.render.filepath = "%s_%s_%s.png" % (PREFIX, view, mode)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, "view", view, "mode", mode, "dist %.2f" % dist,
          "emission", 1.92 if mode == "night" else 0.45, "mats", clear_emen)


for view, mode in SHOTS:
    render(view, mode)
print("RENDER_SIGNS_DONE")
