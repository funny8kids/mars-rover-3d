"""Cycles preview renderer for the KS-2 Kestrel.

Same world / three-sun rig / Filmic view transform / 700x860 / 24 samples as
.scratch/blender/preview_cycles.py; the only changes are that the camera distance is
fitted to the *projected* bbox of the asset (preview_cycles' 1.9 x size clips a 2.87 m
car in a portrait frame: visible width there is 2.66 m) and a matte ground plane is
added so contact patches and shadows are inspectable.

Run:  RSB_PREVIEW_OUT=<dir> blender --background --python render_kestrel.py -- <glb> <views...>
"""
import os, sys, math
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
GLB = os.path.abspath(argv[0])
VIEWS = argv[1:] or ["threeq", "low34", "back"]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(os.path.dirname(GLB), "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type != 'MESH':
        continue
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(os.environ.get("RSB_SAMPLES", "24"))
sc.cycles.device = 'CPU'
sc.render.resolution_x = int(os.environ.get("RSB_W", "700"))
sc.render.resolution_y = int(os.environ.get("RSB_H", "860"))
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55


def sun(name, loc, energy):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o


sun("key", (4, -5, 6), 5.0)
sun("rim", (-5, 4, 3), 1.6)
sun("fill", (-2, -6, 1), 0.9)

# matte ground plane at z = 0 (the model's datum: wheel contact patches)
bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, 0))
ground = bpy.context.object
gm = bpy.data.materials.new("ground"); gm.use_nodes = True
gb = gm.node_tree.nodes.get("Principled BSDF").inputs
gb['Base Color'].default_value = (0.030, 0.028, 0.026, 1)
gb['Roughness'].default_value = 0.92
ground.data.materials.append(gm)
if os.environ.get("RSB_NOGROUND"):
    ground.hide_render = True

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = 0.05
cam_d.clip_end = 500.0

# view: (direction unit-ish, lens, fill fraction of the frame)
VIEWS_DEF = {
    "threeq": ((-0.78, -0.95, 0.36), 62, 0.95),
    "low34":  ((-0.85, -1.00, 0.02), 62, 0.95),
    "back":   ((0.55, 1.00, 0.30), 62, 0.95),
    "front":  ((0.0, -1.0, 0.14), 62, 0.95),
    "left":   ((-1.0, 0.0, 0.10), 62, 0.95),
    "top":    ((0.0, -0.22, 1.0), 62, 0.95),
    "detail": ((-0.55, -0.80, 0.42), 85, 0.55),
}
for v in VIEWS:
    d, lens, fill = VIEWS_DEF.get(v, VIEWS_DEF["threeq"])
    dirn = Vector(d).normalized()
    cam_d.lens = lens
    # project all bbox corners onto the camera plane and fit: iterate distance once
    up = Vector((0, 0, 1))
    right = dirn.cross(up).normalized()
    upv = right.cross(dirn).normalized()
    aspect = sc.render.resolution_x / sc.render.resolution_y
    sensor = 36.0
    # Blender auto sensor fit: 36 mm across the larger image dimension
    if aspect >= 1:
        tan_h, tan_v = sensor / 2 / lens, sensor / 2 / lens / aspect
    else:
        tan_h, tan_v = sensor / 2 / lens * aspect, sensor / 2 / lens
    corners = [Vector((x, y, z)) for x in (mn.x, mx.x) for y in (mn.y, mx.y) for z in (mn.z, mx.z)]
    rel = [c - ctr for c in corners]
    w_ext = max(abs(r.dot(right)) for r in rel)
    h_ext = max(abs(r.dot(upv)) for r in rel)
    d_ext = max(abs(r.dot(dirn)) for r in rel)
    dist = max(w_ext / (tan_h * fill), h_ext / (tan_v * fill)) + d_ext
    cam.location = ctr + dirn * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUTDIR, "kestrel_%s.png" % v)
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath, "dist=%.2f" % dist)
print("PREVIEW_DONE", "meshes", sum(1 for o in bpy.data.objects if o.type == 'MESH'))
