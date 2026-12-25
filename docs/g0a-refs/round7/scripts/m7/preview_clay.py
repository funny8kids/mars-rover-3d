# Orthographic clay previews (form / silhouette check) for mega_airships.glb (m7).
# Usage: blender --background --python scripts/preview_clay.py -- <glb> <outdir> [node ...]
# All materials are replaced by a neutral grey diffuse so only the geometry reads;
# orthographic side / top / front / 3q views, 8 samples.
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(argv[1])
NODES = argv[2:] or ["airship_a", "airship_b", "flyer_a", "flyer_b"]
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]

clay = bpy.data.materials.new("clay")
clay.use_nodes = True
b = clay.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1)
b.inputs["Roughness"].default_value = 0.65
b.inputs["Metallic"].default_value = 0.0
for o in meshes:
    for i in range(len(o.data.materials)):
        o.data.materials[i] = clay

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 12
sc.cycles.device = "CPU"
sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.65, 0.68, 0.72, 1)
bg.inputs[1].default_value = 0.35


def sun(name, direction, energy, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(3)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    o.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()


sun("key", (0.5, 0.6, -0.65), 3.2)
sun("fill", (-0.6, 0.35, 0.15), 1.0, (0.85, 0.9, 1.0))
sun("low", (0.1, -0.3, 0.9), 0.7)

cam_d = bpy.data.cameras.new("cam")
cam_d.type = "ORTHO"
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


VIEWS = [("side", (-1.0, 0.0, 0.0), 1), ("top", (0.0, 0.0, 1.0), 0), ("front", (0.0, -1.0, 0.0), 0),
         ("3q", (-0.75, -0.85, 0.42), 1), ("under", (-0.45, -0.60, -0.80), 1)]

for node in NODES:
    objs = [o for o in meshes if o.name == node or o.name.startswith(node)]
    for o in meshes:
        o.hide_render = o not in objs
    mn, mx = bbox_of(objs)
    center = (mn + mx) * 0.5
    ext = mx - mn
    for vname, dirn, land in VIEWS:
        dirn = Vector(dirn).normalized()
        fwd = -dirn
        upw = Vector((0, 0, 1)) if abs(dirn.z) < 0.9 else Vector((0, 1, 0))
        right = fwd.cross(upw).normalized()
        up = right.cross(fwd).normalized()
        # ortho scale: project the 8 bbox corners
        xs, ys = [], []
        for cx in (mn.x, mx.x):
            for cy in (mn.y, mx.y):
                for cz in (mn.z, mx.z):
                    rel = Vector((cx, cy, cz)) - center
                    xs.append(rel.dot(right))
                    ys.append(rel.dot(up))
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        rx, ry = 900, 450
        aspect = rx / ry
        scale = max(w, h * aspect) * 1.12
        cx = (max(xs) + min(xs)) * 0.5
        cy = (max(ys) + min(ys)) * 0.5
        cam.location = center + right * cx + up * cy + dirn * 400.0
        cam.rotation_euler = fwd.to_track_quat("-Z", "Y").to_euler()
        cam_d.ortho_scale = scale
        sc.render.resolution_x = rx
        sc.render.resolution_y = ry
        sc.render.resolution_percentage = 100
        sc.render.filepath = os.path.join(OUTDIR, "clay_%s_%s.png" % (node, vname))
        bpy.ops.render.render(write_still=True)
        print("CLAY", node, vname, "scale=%.1f" % scale, flush=True)
print("CLAY_DONE")
