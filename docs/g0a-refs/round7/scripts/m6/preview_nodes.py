# Per-node preview renderer for mega_holo_ads.glb (m6).
# Renders each kit node alone (camera fitted to that node's bbox) from a 3/4 view,
# plus a night-lit close view of the billboard screens, so the coordinator can judge
# each prop without the kit layout occluding it.
# Usage: blender --background --python preview_nodes.py -- <glb> <outdir>
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUTDIR = os.path.abspath(argv[1]) if len(argv) > 1 else os.path.join(os.path.dirname(GLB), "..", "previews")
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 20
sc.cycles.device = 'CPU'
sc.render.resolution_x = 640
sc.render.resolution_y = 640
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.03, 0.035, 0.06, 1)
bg.inputs[1].default_value = 0.5


def sun(name, loc, energy):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.angle = math.radians(3)
    o = bpy.data.objects.new(name, d)
    o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)


sun("key", (4, -5, 6), 4.0)
sun("rim", (-5, 4, 3), 1.8)
sun("fill", (-2, -6, 1), 0.7)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
nodes = ['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon']


def bbox(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


for name in nodes:
    target = [o for o in meshes if o.name == name]
    if not target:
        print('MISSING', name)
        continue
    for o in meshes:
        o.hide_render = (o not in target)
    mn, mx = bbox(target)
    ctr = (mn + mx) * 0.5
    size = max((mx - mn)[i] for i in range(3))
    cam_d.clip_start = max(0.01, size / 2000)
    cam_d.clip_end = max(1000.0, size * 30)
    for view, d, fd, lens in (('threeq', (-0.8, -1.0, 0.34), 1.55, 55),
                              ('back', (0.75, 1.0, 0.30), 1.6, 55)):
        dirn = Vector(d).normalized()
        focus = ctr + Vector((0, 0, size * 0.02))
        cam.location = focus + dirn * (size * fd)
        cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        sc.render.filepath = os.path.join(OUTDIR, "node_%s_%s.png" % (name, view))
        bpy.ops.render.render(write_still=True)
        print("RENDERED_NODE", name, view, sc.render.filepath)
print("NODE_PREVIEW_DONE")
