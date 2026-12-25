# Deterministic Cycles preview batch renderer for WP-Q2 visual red-team.
# Renders 2-4 views per GLB into RSB_PREVIEW_OUT and records camera framing
# metrics (projected NDC bbox -> clipping detection) into RSB_DATA_DIR.
# Usage: blender --background --python render_batch.py -- <asset> [<asset> ...]
#   env RSB_REPO (repo root), RSB_PREVIEW_OUT, RSB_DATA_DIR
import bpy, math, sys, os, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = os.environ.get("RSB_REPO") or os.getcwd()
OUTDIR = os.environ.get("RSB_PREVIEW_OUT") or os.path.join(REPO, ".ultramath/smy28e0d8/m2/previews")
DATADIR = os.environ.get("RSB_DATA_DIR") or os.path.join(REPO, ".ultramath/smy28e0d8/m2/data")
os.makedirs(OUTDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

# Per-asset view sets (3 views typical, 4 for hero humanoids / hero rover)
VIEWSETS = {}
for a in ("astronaut", "optimus_bot"):
    VIEWSETS[a] = ["threeq", "front", "back", "helm"]
for a in ("crew_rover", "sol_rover", "sol_truck", "roadster", "rover", "sol_kite", "drone"):
    VIEWSETS[a] = ["threeq", "left", "back", "low34"]
for a in ("greenhouse", "hab_link", "habitat_dome", "production_tent", "hub_plaza",
          "sol_districts", "sol_outposts", "high_bay", "olm", "lander", "arch", "gate",
          "spaceport_gate", "watch_deck", "teleport_pad", "tank_farm", "lox_stand",
          "pipe_kit", "site_kit", "barrier_kit", "beacon_kit", "drum_crate"):
    VIEWSETS[a] = ["threeq", "top", "low34"]
for a in ("starship_stack", "launch_tower", "sol_tower", "flag_mast", "comm_dish",
          "telescope", "feeder_pillar", "reactor_tap", "lamp", "hazard_sign",
          "telemetry_board", "cryo_tank", "solar_array", "overhead_crane",
          "gantry_service", "portable_generator", "rim_rock", "rock_cluster",
          "crystal", "flag_cloth"):
    VIEWSETS[a] = ["threeq", "left", "front"]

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
    sc.render.resolution_percentage = 100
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


def render_asset(asset):
    glb = os.path.join(os.environ.get("RSB_ASSET_DIR") or os.path.join(REPO, "public", "assets"), asset + ".glb")
    if not os.path.exists(glb):
        glb = os.path.join(REPO, "public", "assets", asset + ".glb")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    setup_scene()
    sc = bpy.context.scene
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for o in meshes:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    ctr = (mn + mx) / 2
    size = max((mx - mn)[i] for i in range(3))
    if size <= 0:
        size = 1.0
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_start = max(0.001, size / 2000)
    cam_d.clip_end = max(1000.0, size * 20)

    # sample world verts for framing check (subsample big meshes)
    pts = []
    deps = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.data
        n = len(me.vertices)
        step = max(1, n // 4000)
        mw = o.matrix_world
        for i in range(0, n, step):
            pts.append(mw @ me.vertices[i].co)

    views = VIEWSETS.get(asset, ["threeq", "left", "front"])
    rec = {"asset": asset, "bbox_min": list(mn), "bbox_max": list(mx), "size": size,
           "views": {}}
    for v in views:
        d, fz, fd, lens = SPAN[v]
        dirn = Vector(d).normalized()
        dist = size * fd
        focus = ctr + Vector((0, 0, size * fz))
        cam.location = focus + dirn * dist
        cam.rotation_euler = (focus - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam_d.lens = lens
        bpy.context.view_layer.update()
        xs = []; ys = []; zs = []
        for p in pts:
            c = world_to_camera_view(sc, cam, p)
            xs.append(c.x); ys.append(c.y); zs.append(c.z)
        rec["views"][v] = {"ndc_x": [min(xs), max(xs)], "ndc_y": [min(ys), max(ys)],
                           "min_depth": min(zs),
                           "clip_border": bool(min(xs) < 0.005 or max(xs) > 0.995 or
                                               min(ys) < 0.005 or max(ys) > 0.995),
                           "coverage_box": (max(xs) - min(xs)) * (max(ys) - min(ys))}
        sc.render.filepath = os.path.join(OUTDIR, "%s_%s.png" % (asset, v))
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath, flush=True)
    with open(os.path.join(DATADIR, "frame_%s.json" % asset), "w") as f:
        json.dump(rec, f, indent=1)
    print("ASSET_DONE", asset, "views", len(views), flush=True)


for a in argv:
    try:
        render_asset(a)
    except Exception as e:
        print("ASSET_FAIL", a, repr(e), flush=True)
print("BATCH_DONE", len(argv))
