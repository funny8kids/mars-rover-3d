# Re-render preview views whose framing clipped the asset or left it tiny, using an
# iterative auto-fit camera (centres the projected bbox and scales distance to ~82% frame).
# Reads data/frame_<asset>.json to pick the views; updates the same PNGs + frame json.
# Usage: blender --background --python render_fit.py -- <asset>:<view> [...]
import bpy, math, sys, os, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
M2 = os.environ.get("RSB_M2") or os.getcwd()
REPO = os.path.abspath(os.path.join(M2, "..", "..", ".."))
OUTDIR = os.path.join(M2, "previews")
DATADIR = os.path.join(M2, "data")

SPAN = {"front": ((0, -1, 0.10), 0.0, 1.9, 60), "back": ((0, 1, 0.10), 0.0, 1.9, 60),
        "left": ((-1, 0, 0.06), 0.0, 1.9, 60), "right": ((1, 0, 0.06), 0.0, 1.9, 60),
        "threeq": ((-0.75, -0.9, 0.30), 0.0, 1.9, 60), "top": ((0, -0.2, 1.0), 0.0, 1.9, 60),
        "helm": ((0, -1, 0.30), 0.30, 1.35, 85), "low34": ((-0.8, -1, -0.15), 0.0, 1.9, 60)}


def setup_scene():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 20
    sc.cycles.device = 'CPU'
    sc.cycles.seed = 0
    sc.cycles.use_animated_seed = False
    sc.cycles.use_denoising = False
    sc.render.resolution_x = 700
    sc.render.resolution_y = 860
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.look = 'Medium High Contrast'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(os.environ.get("RSB_THREADS", "1"))
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.10, 0.085, 0.075, 1)
    bg.inputs[1].default_value = 0.55
    for name, loc, energy in (("key", (4, -5, 6), 5.0), ("rim", (-5, 4, 3), 1.6), ("fill", (-2, -6, 1), 0.9)):
        d = bpy.data.lights.new(name, 'SUN')
        d.energy = energy
        d.angle = math.radians(2)
        o = bpy.data.objects.new(name, d)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.collection.objects.link(o)


specs = {}
for s in argv:
    a, v = s.split(":")
    specs.setdefault(a, []).append(v)

for asset, views in specs.items():
    glb = os.path.join(REPO, "public", "assets", asset + ".glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    setup_scene()
    sc = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    ctr = (mn + mx) / 2
    size = max((mx - mn)[i] for i in range(3)) or 1.0
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    pts = []
    for o in meshes:
        me = o.data
        n = len(me.vertices)
        step = max(1, n // 5000)
        mw = o.matrix_world
        for i in range(0, n, step):
            pts.append(mw @ me.vertices[i].co)
    fp = os.path.join(DATADIR, "frame_%s.json" % asset)
    rec = json.load(open(fp)) if os.path.exists(fp) else {"asset": asset, "views": {}}
    for v in views:
        d, fz, fd, lens = SPAN[v]
        dirn = Vector(d).normalized()
        dist = size * fd
        focus = ctr + Vector((0, 0, size * fz))
        cam_d.lens = lens
        for it in range(3):
            cam.location = focus + dirn * dist
            cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
            cam_d.clip_start = max(0.001, (dist + size) / 4000)
            cam_d.clip_end = max(1000.0, (dist + size) * 20)
            bpy.context.view_layer.update()
            xs = []; ys = []
            for p in pts:
                c = world_to_camera_view(sc, cam, p)
                xs.append(c.x); ys.append(c.y)
            ex = max(xs) - min(xs); ey = max(ys) - min(ys)
            cx = (max(xs) + min(xs)) / 2 - 0.5
            cy = (max(ys) + min(ys)) / 2 - 0.5
            fov = cam_d.angle
            vspan = 2 * dist * math.tan(fov / 2)
            hspan = vspan * (sc.render.resolution_x / sc.render.resolution_y)
            rot = cam.matrix_world.to_3x3()
            right = rot @ Vector((1, 0, 0)); up = rot @ Vector((0, 1, 0))
            focus = focus + right * (cx * hspan) + up * (cy * vspan)
            target = 0.84
            scale = max(ex, ey) / target
            if scale <= 0:
                break
            dist = max(size * 0.2, dist * scale)
        cam.location = focus + dirn * dist
        cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        xs = []; ys = []
        for p in pts:
            c = world_to_camera_view(sc, cam, p)
            xs.append(c.x); ys.append(c.y)
        rec["views"][v] = {"ndc_x": [min(xs), max(xs)], "ndc_y": [min(ys), max(ys)],
                           "clip_border": bool(min(xs) < 0.01 or max(xs) > 0.99 or min(ys) < 0.01 or max(ys) > 0.99),
                           "coverage_box": (max(xs) - min(xs)) * (max(ys) - min(ys)), "refit": True}
        sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (asset, v))
        bpy.ops.render.render(write_still=True)
        print("REFIT", asset, v, "ndc", round(min(xs), 3), round(max(xs), 3), round(min(ys), 3), round(max(ys), 3), flush=True)
    rec["asset"] = asset
    with open(fp, "w") as f:
        json.dump(rec, f, indent=1)
print("FIT_DONE", len(argv))
