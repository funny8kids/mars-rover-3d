"""Cycles CPU preview renderer for selected nodes of a GLB.
Usage: RSB_PREVIEW_OUT=<dir> blender --background --python preview_sel.py -- <name> <abs.glb> <node|ALL> <view> [<view>...]
Each render is written as <dir>/<name>_<safeprefix>_<view>.png
"""
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ASSET, GLB, NODE = argv[0], os.path.abspath(argv[1]), argv[2]
VIEWS = argv[3:]
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or ".scratch/preview"
os.makedirs(OUTDIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

def subtree(root):
    out = [root]
    for c in root.children:
        out += subtree(c)
    return out

if NODE == "ALL":
    keep = [o for o in bpy.context.scene.objects]
    tag = "all"
    roots = [o for o in bpy.context.scene.objects if o.parent is None]
else:
    r = bpy.data.objects.get(NODE)
    if r is None:
        # fall back to prefix match (blender import renames dupes .001)
        cands = [o for o in bpy.data.objects if o.name == NODE or o.name.startswith(NODE + ".")]
        r = cands[0] if cands else None
    if r is None:
        raise SystemExit("NODE_NOT_FOUND " + NODE)
    keep = subtree(r)
    tag = NODE.replace(".", "_")
    roots = [r]
    # hide render for all others
    ks = set(keep)
    for o in bpy.context.scene.objects:
        if o not in ks:
            o.hide_render = True
            for ch in [o] + subtree(o):
                ch.hide_render = True
    for o in keep:
        o.hide_render = False

deps = bpy.context.evaluated_depsgraph_get()
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in keep:
    if o.type != 'MESH':
        continue
    for c in o.bound_box:
        w = (o.matrix_world @ Vector(c))
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))
if size <= 0: size = 1.0

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(os.environ.get('RSB_SAMPLES', '24'))
sc.cycles.device = 'CPU'
sc.render.resolution_x = int(os.environ.get('RSB_RESX', '700'))
sc.render.resolution_y = int(os.environ.get('RSB_RESY', '860'))
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'

world = bpy.data.worlds.new("w") if not sc.world else sc.world
sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
bg.inputs[1].default_value = 0.55

def light(name, loc, energy, size=2.0):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(2)
    o = bpy.data.objects.new(name, d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); return o

light("key", (4, -5, 6), 5.0)
light("rim", (-5, 4, 3), 1.6)
light("fill", (-2, -6, 1), 0.9)

cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start = max(0.001, size / 2000)
cam_d.clip_end = max(1000.0, size * 20)

SPAN = {"front": ((0, -1, 0.10), 0.0, 1.9, 60), "back": ((0, 1, 0.10), 0.0, 1.9, 60),
        "left": ((-1, 0, 0.06), 0.0, 1.9, 60), "right": ((1, 0, 0.06), 0.0, 1.9, 60),
        "threeq": ((-0.75, -0.9, 0.30), 0.0, 1.9, 60), "top": ((0, -0.2, 1.0), 0.0, 1.9, 60),
        "threeq2": ((0.75, -0.9, 0.30), 0.0, 1.9, 60),
        "low34": ((-0.8, -1, -0.15), 0.0, 1.9, 60), "low34b": ((0.8, -1, -0.15), 0.0, 1.9, 60),
        "back34": ((0.7, 0.9, 0.28), 0.0, 1.9, 60),
        "front34": ((0.55, -1, 0.22), 0.0, 1.55, 60),
        "close": ((0.5, -1, 0.25), 0.0, 1.25, 70),
        "close2": ((-0.5, -1, 0.25), 0.0, 1.25, 70),
        "side": ((1, 0, 0.10), 0.0, 1.9, 60)}
for v in VIEWS:
    d, fz, fd, lens = SPAN.get(v, ((0, -1, 0.2), 0.0, 1.9, 60))
    dirn = Vector(d).normalized()
    dist = size * fd
    focus = ctr + Vector((0, 0, size * fz))
    cam.location = focus + dirn * dist
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s_%s.png" % (ASSET, tag, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_DONE", ASSET, tag)
