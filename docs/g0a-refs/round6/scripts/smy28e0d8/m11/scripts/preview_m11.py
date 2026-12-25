# m11 preview renderer (crystal / rock_cluster / rim_rock kit).
# Cycles CPU only (EEVEE unavailable headless). Same lighting/tonemap as .scratch/blender/preview_cycles.py.
#   PYTHONHASHSEED=0 RSB_PREVIEW_OUT=<abs dir> AppRun --background --python scripts/preview_m11.py -- <asset> <abs.glb> <views...>
# Env:
#   RSB_PREVIEW_OUT  output dir (required)
#   RSB_TAG          filename prefix (default <asset>; pass "before"/"after" via <asset>_<tag>)
#   RSB_GROUND=0     omit the z=0 grade plane (default 1: plane at grade so seating/embedding is visible)
#   RSB_SPREAD=1     lay rim_rock kit children out in a 3x2 grid about grade (they all sit on the node origin)
import bpy, math, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ASSET = argv[0]
GLB = os.path.abspath(argv[1])
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.abspath("previews")
os.makedirs(OUTDIR, exist_ok=True)
TAG = os.environ.get("RSB_TAG") or ASSET
GROUND = os.environ.get("RSB_GROUND", "1") != "0"
SPREAD = os.environ.get("RSB_SPREAD", "0") != "0"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
if SPREAD:
    # 3 columns x 2 rows, 0.9 m clear gaps; deterministic order by object name.
    meshes.sort(key=lambda o: o.name)
    def local_bb(o):
        ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (min(v.x for v in ws), max(v.x for v in ws), min(v.y for v in ws), max(v.y for v in ws),
                min(v.z for v in ws), max(v.z for v in ws))
    cols = 3
    colw = [0.0] * cols
    rowh = [0.0, 0.0]
    for i, o in enumerate(meshes):
        x0, x1, y0, y1, z0, z1 = local_bb(o)
        c = i % cols
        colw[c] = max(colw[c], x1 - x0)
        rowh[i // cols] = max(rowh[i // cols], y1 - y0)
    xoff = [0.0]
    for c in range(cols):
        xoff.append(xoff[-1] + colw[c] + 0.9)
    yoff = [0.0, rowh[0] + 1.2]
    for i, o in enumerate(meshes):
        x0, x1, y0, y1, z0, z1 = local_bb(o)
        c = i % cols
        r = i // cols
        o.location.x += xoff[c] - x0
        o.location.y += yoff[r] - y0
    bpy.context.view_layer.update()

bpy.context.view_layer.update()
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in meshes:
    for c in o.bound_box:
        w = (o.matrix_world @ Vector(c))
        for i in range(3):
            mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])

if GROUND:
    size = max((mx - mn)[i] for i in range(3))
    bpy.ops.mesh.primitive_plane_add(size=size * 6.0, location=((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, 0.0))
    g = bpy.context.active_object
    g.name = "_grade_plane"
    gm = bpy.data.materials.new("_grade")
    gm.use_nodes = True
    bsdf = gm.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.085, 0.065, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    g.data.materials.append(gm)

ctr = (mn + mx) / 2
size = max((mx - mn)[i] for i in range(3))

sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = int(os.environ.get("RSB_SAMPLES", "24"))
sc.cycles.device = 'CPU'
res = os.environ.get("RSB_RES", "")
if "x" in res:
    sc.render.resolution_x, sc.render.resolution_y = [int(v) for v in res.split("x")]
elif SPREAD:
    sc.render.resolution_x, sc.render.resolution_y = 1400, 760
else:
    sc.render.resolution_x, sc.render.resolution_y = 700, 860
sc.render.resolution_percentage = 100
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

VIEWS = argv[2:] or ["front", "threeq"]
# name: (direction, focus offset as a fraction of size, distance fraction, lens)
SPAN = {"front": ((0, -1, 0.10), 0.0, 1.9, 60), "back": ((0, 1, 0.10), 0.0, 1.9, 60),
        "left": ((-1, 0, 0.06), 0.0, 1.9, 60), "right": ((1, 0, 0.06), 0.0, 1.9, 60),
        "threeq": ((-0.75, -0.9, 0.30), 0.0, 1.9, 60), "top": ((0, -0.2, 1.0), 0.0, 2.1, 60),
        "low34": ((-0.8, -1, -0.12), 0.0, 1.9, 60), "back34": ((0.75, 0.9, 0.30), 0.0, 1.9, 60),
        "high": ((-0.55, -0.6, 0.85), 0.0, 1.9, 60),
        "kit3q": ((-0.55, -0.85, 0.42), 0.0, 1.55, 60),
        "kittop": ((0.0, -0.25, 1.0), 0.0, 1.5, 60),
        "kitlow": ((-0.8, -1.0, 0.02), 0.0, 1.5, 60)}
for v in VIEWS:
    d, fz, fd, lens = SPAN.get(v, ((0, -1, 0.2), 0.0, 1.9, 60))
    dirn = Vector(d).normalized()
    dist = size * fd
    focus = ctr + Vector((0, 0, size * fz))
    cam.location = focus + dirn * dist
    cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam_d.lens = lens
    sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (TAG, v))
    bpy.ops.render.render(write_still=True)
    print("RENDERED", sc.render.filepath)
print("PREVIEW_DONE", TAG, "meshes", len(meshes),
      "tris", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes))
