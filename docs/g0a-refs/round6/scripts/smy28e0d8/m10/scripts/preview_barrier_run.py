"""Render the barrier_kit the way props.js assembles it: 3 posts every 2.16 m with the
2 bays between them (posts at y=-2.16,0,+2.16; bays at y=-1.08,+1.08). Cycles CPU preview.
Usage: RSB_PREVIEW_OUT=<dir> blender --background --python preview_barrier_run.py -- <tag> <abs.glb> [views...]
"""
import bpy, math, sys, os
from mathutils import Vector
import copy

argv = sys.argv[sys.argv.index("--") + 1:]
TAG, GLB = argv[0], os.path.abspath(argv[1])
VIEWS = argv[2:] or ["threeq", "side"]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or "."
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

root = bpy.data.objects['barrier_kit']
post = bpy.data.objects['post']
bay = bpy.data.objects['bay']

def dup(empty, dy):
    new = bpy.data.objects.new(empty.name + "_inst", None)
    bpy.context.scene.collection.objects.link(new)
    new.empty_display_size = 0.1
    for c in empty.children:
        cc = c.copy(); cc.data = c.data; cc.parent = new; cc.hide_render = False
        bpy.context.scene.collection.objects.link(cc)
    new.location = (0, dy, 0)
    return new

# hide authored originals' children, keep one bay at y=-1.08 and posts at -2.16, 0, +2.16
for c in list(post.children) + list(bay.children):
    c.hide_render = True
p0 = dup(post, -2.16); p1 = dup(post, 0.0); p2 = dup(post, 2.16)
b1 = dup(bay, -1.08); b2 = dup(bay, 1.08)

keep = []
for inst in (p0, p1, p2, b1, b2):
    keep += [c for c in inst.children if c.type == 'MESH']
mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
for o in keep:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'CPU'
sc.render.resolution_x = 700; sc.render.resolution_y = 860
sc.view_settings.view_transform = 'Filmic'; sc.view_settings.look = 'Medium High Contrast'
world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1); bg.inputs[1].default_value = 0.55
for name, loc, en in (("key", (4, -5, 6), 5.0), ("rim", (-5, 4, 3), 1.6), ("fill", (-2, -6, 1), 0.9)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = en; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o)
cam_d = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam); sc.camera = cam
cam_d.clip_start = 0.001; cam_d.clip_end = 1000.0
SPAN = {"threeq": ((-0.75, -0.9, 0.30), 1.75, 60), "side": ((1.0, -0.15, 0.18), 1.7, 60),
        "low34": ((-1.0, -0.45, 0.10), 1.6, 60), "front": ((0.05, -1.0, 0.12), 1.9, 60), "end": ((0.2, -1.0, 0.15), 1.5, 60)}
for v in VIEWS:
    d, fd, lens = SPAN.get(v, ((0, -1, 0.2), 1.9, 60))
    dirn = Vector(d).normalized()
    cam.location = ctr + dirn * size * fd
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "barrier_kit_run_%s_%s.png" % (TAG, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("RUN_PREVIEW_DONE", TAG)
