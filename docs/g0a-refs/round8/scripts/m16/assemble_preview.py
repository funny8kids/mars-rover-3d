#!/usr/bin/env python3
"""RED STARBASE Round 8 — m16 composite preview renderer (Blender + Cycles CPU).

Imports every mega_*.glb referenced by the layout plan, places instances with the
glTF -> Blender mapping (x, -z, y), yaw ry about Blender +Z and scale (sx, sz, sy),
adds a thin ground slab (+-700 m), a deep-blue night World and cold moonlight, then
renders the six eye-height (3 m, vertical FOV 60 deg, 16:9) viewpoints with Cycles
CPU and writes the PNGs + a machine readable manifest.  No compositing / post.

Run (from the repo root or anywhere):
  .scratch/blender/squashfs-root/AppRun --background --python \
      .ultramath/smy2ic203/m16/scripts/assemble_preview.py -- [options]

Options:
  --mode r8|r7|both   r8 = m12 round8_plan.json (falls back to the R7 plan),
                      r7 = R7 baseline (9 GLBs / R7 plan).        default: both
  --plan PATH         explicit plan for the r8 mode
  --views LIST        comma separated view names (start,site_n,site_e,site_s,
                      site_w,hub) or 'all' / 'none'.              default: mode default
                      (r8: all six; r7: start,site_s)
  --samples N         Cycles samples (16-24).                    default: 20
  --res WxH           render resolution.                         default: 640x360
  --out DIR           preview directory.                         default: ../previews
  --manifest PATH     manifest json.                             default: ../audits/preview_manifest.json
  --glb-dir DIR[,DIR] extra GLB search directories (before member out/ dirs)
  --pitch DEG         upward camera pitch (0 = horizon centred). default: 6
  --exposure EV       view exposure (AgX).                       default: 0
  --dry-run           build the scene + print stats, render nothing
  --tag SUFFIX        override the output tag (r8 / r7)

Deterministic: fixed Cycles seed, no animated seed, no timestamps in PNGs.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

# --------------------------------------------------------------------------- paths
SCRIPT = Path(__file__).resolve()
OUT_DIR = SCRIPT.parents[1]              # .ultramath/<swarm>/m16
SWARM_DIR = SCRIPT.parents[2]            # .ultramath/<swarm>
REPO = Path(os.environ.get("RSB_REPO", str(SCRIPT.parents[4])))
R7_PLAN = REPO / "docs" / "g0a-refs" / "round7" / "out" / "megacity_plan.json"

R8_GLB_ASSETS = [
    "mega_rimwall", "mega_skyring", "mega_pyramid", "mega_stadium",
    "mega_megablocks", "mega_holotower", "mega_flagship", "mega_arch",
]
RENDER_VERSION = 3   # bump when lighting / world / camera setup changes
R7_GLB_ASSETS = [
    "mega_spire", "mega_arcology_a", "mega_arcology_b", "mega_gate",
    "mega_refinery", "mega_skyline", "mega_maglev", "mega_holo_ads", "mega_airships",
]

# Eye-height viewpoints (world: +X east, +Z south, glTF Y up; forward given as glTF xz).
DEFAULT_VIEWS = {
    "start":  {"name": "START",  "x": -22.0, "z": -33.6, "forward_xz": (-1.0, 0.0)},
    "site_n": {"name": "SITE_N", "x": 0.0,   "z": -175.0, "forward_xz": (0.0, -1.0)},
    "site_e": {"name": "SITE_E", "x": 175.0, "z": 0.0,    "forward_xz": (1.0, 0.0)},
    "site_s": {"name": "SITE_S", "x": 0.0,   "z": 175.0,  "forward_xz": (0.0, 1.0)},
    "site_w": {"name": "SITE_W", "x": -175.0, "z": 0.0,   "forward_xz": (-1.0, 0.0)},
    "hub":    {"name": "hub",    "x": 0.0,   "z": 0.0,    "forward_xz": (0.0, 1.0)},
}
EYE_HEIGHT = 3.0
VFOV_DEG = 60.0


# --------------------------------------------------------------------------- utils
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    try:
        return str(Path(path).resolve().relative_to(REPO))
    except Exception:
        return str(path)


def tri_count(mesh):
    return sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="assemble_preview.py")
    ap.add_argument("--mode", default="both", choices=["r8", "r7", "both"])
    ap.add_argument("--plan", default=None)
    ap.add_argument("--views", default=None)
    ap.add_argument("--samples", type=int, default=16)
    ap.add_argument("--res", default="640x360")
    ap.add_argument("--out", default=str(OUT_DIR / "previews"))
    ap.add_argument("--manifest", default=str(OUT_DIR / "audits" / "preview_manifest.json"))
    ap.add_argument("--glb-dir", default="")
    ap.add_argument("--pitch", type=float, default=6.0)
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--mesh-lights", default="none", choices=["neon", "none", "all"],
                    help="emissive mesh sampling: neon = all neon_* emit as lights, mega_windows camera-only; "
                         "none = camera-only emission (fastest, cleanest); all = every emissive material")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--resume", action="store_true",
                    help="skip views already recorded in the manifest for the same scene_key "
                         "(plan + GLB hashes + settings); stale records are re-rendered")
    ap.add_argument("--tag", default=None)
    return ap.parse_args(argv)


def find_r8_plan(explicit):
    if explicit:
        p = Path(explicit)
        return p if p.is_file() else None
    cands = [SWARM_DIR / "m12" / "out" / "round8_plan.json"]
    cands += sorted((REPO / ".ultramath").glob("*/m12/out/round8_plan.json"))
    for c in cands:
        if c.is_file():
            return c
    return None


def glb_search_dirs(extra):
    dirs = []
    env_dir = os.environ.get("RSB_ASSET_DIR")
    if env_dir:
        dirs.append(Path(env_dir))
    dirs.append(REPO / "public" / "assets")
    dirs += [Path(d) for d in extra]
    for d in sorted((REPO / ".ultramath").glob("*/m[1-8]/out")):
        dirs.append(d)
    return dirs


def find_glb(asset, dirs):
    for d in dirs:
        p = d / (asset + ".glb")
        if p.is_file():
            return p
    return None


def norm_scale(it):
    s = it.get("scale", 1.0)
    if isinstance(s, (list, tuple)):
        sx, sy, sz = (float(v) for v in s)
    else:
        v = 1.0 if s is None else float(s)
        sx = sy = sz = v
    for key, cur in (("sx", sx), ("sy", sy), ("sz", sz)):
        if it.get(key) is not None:
            if key == "sx":
                sx = float(it[key])
            elif key == "sy":
                sy = float(it[key])
            else:
                sz = float(it[key])
    return sx, sy, sz


def instance_matrix(it):
    """three.js Object3D matrix T*R*S in glTF space -> Blender world matrix.

    glTF (x, y_up, z) -> Blender (x, -z, y):
      translation (x, y, z) -> (x, -z, y)
      yaw ry about +Y_gltf     -> rotation ry about +Z_blender
      scale (sx, sy, sz)       -> (sx, sz, sy) on Blender (X, Y, Z)
    """
    x = float(it.get("x", 0.0))
    y = float(it.get("y", 0.0))
    z = float(it.get("z", 0.0))
    ry = float(it.get("ry", 0.0))
    sx, sy, sz = norm_scale(it)
    return (Matrix.Translation((x, -z, y))
            @ Matrix.Rotation(ry, 4, "Z")
            @ Matrix.Diagonal((sx, sz, sy, 1.0)))


def load_asset_meshes(asset, path):
    """Import one GLB once, capture its mesh objects, then remove the objects
    (mesh datablocks stay alive through our references)."""
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    new = [o for o in bpy.data.objects if o.name not in before]
    meshes = []
    for o in new:
        if o.type != "MESH":
            continue
        meshes.append({
            "orig": o.name,
            "mesh": o.data,
            "world": o.matrix_world.copy(),
            "parent_world": (o.parent.matrix_world.copy() if o.parent is not None
                             else Matrix.Identity(4)),
            "tris": tri_count(o.data),
        })
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    # drop any collections the importer may have created
    for c in list(bpy.data.collections):
        if c.users == 0 or (len(c.objects) == 0 and len(c.children) == 0):
            bpy.data.collections.remove(c)
    return meshes


# --------------------------------------------------------------------------- scene
def setup_render(sc, args):
    w, h = (int(v) for v in args.res.lower().split("x"))
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = int(args.samples)
    cy.use_adaptive_sampling = False
    cy.seed = 0
    cy.use_animated_seed = False
    cy.max_bounces = 3
    cy.diffuse_bounces = 2
    cy.glossy_bounces = 2
    cy.transmission_bounces = 2
    cy.transparent_max_bounces = 4
    cy.volume_bounces = 0
    cy.sample_clamp_indirect = 4.0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    try:
        cy.use_denoising = True
        cy.denoiser = "OPENIMAGEDENOISE"
        cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    except Exception as e:  # pragma: no cover
        print("WARN denoise:", e)
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 40
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        sc.view_settings.look = "None"
    sc.view_settings.exposure = float(args.exposure)
    sc.view_settings.gamma = 1.0
    sc.unit_settings.system = "METRIC"


def setup_world(sc):
    """Deep indigo-blue night sky with a slightly brighter blue horizon."""
    world = bpy.data.worlds.new("rsb_night_sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (600, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (380, 0)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.location = (120, 0)
    mapr = nt.nodes.new("ShaderNodeMapRange"); mapr.location = (-100, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-280, 0)
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-460, 0)
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], mapr.inputs["Value"])
    mapr.inputs["From Min"].default_value = -0.02
    mapr.inputs["From Max"].default_value = 0.55
    mapr.inputs["To Min"].default_value = 0.0
    mapr.inputs["To Max"].default_value = 1.0
    nt.links.new(mapr.outputs["Result"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (0.032, 0.062, 0.155, 1.0)      # horizon: lifted blue band
    els[1].position = 1.0
    els[1].color = (0.0035, 0.0055, 0.016, 1.0)    # zenith: near-black indigo
    mid = els.new(0.28)
    mid.color = (0.011, 0.021, 0.058, 1.0)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def add_sun(sc, name, to_light, energy, color, angle_deg=1.5):
    d = bpy.data.lights.new(name, "SUN")
    d.energy = energy
    d.color = color
    d.angle = math.radians(angle_deg)
    o = bpy.data.objects.new(name, d)
    v = -Vector(to_light).normalized()      # light travels along local -Z
    o.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
    return o


def setup_lights(sc):
    # cold moonlight from the north-west, high
    add_sun(sc, "moon_cold", (-0.42, 0.36, 0.83), 2.0, (0.58, 0.70, 1.0), angle_deg=2.0)
    # faint warm sodium bounce from the south-east, low
    add_sun(sc, "fill_warm", (0.72, -0.58, 0.28), 0.32, (1.0, 0.56, 0.32), angle_deg=4.0)
    # cyan rim from the north-east to separate silhouettes
    add_sun(sc, "rim_cyan", (0.35, 0.75, 0.42), 0.45, (0.35, 0.72, 1.0), angle_deg=3.0)


def make_box(name, cx, cy, sx, sy, z0, z1, mat):
    mesh = bpy.data.meshes.new(name)
    hx, hy = sx / 2.0, sy / 2.0
    v = [(cx - hx, cy - hy, z0), (cx + hx, cy - hy, z0), (cx + hx, cy + hy, z0), (cx - hx, cy + hy, z0),
         (cx - hx, cy - hy, z1), (cx + hx, cy - hy, z1), (cx + hx, cy + hy, z1), (cx - hx, cy + hy, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh.from_pydata(v, [], f)
    mesh.update()
    mesh.materials.append(mat)
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def make_ground_mat(name, rgb, rough, spec=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = 0.0
    for key in ("Specular IOR Level", "Specular"):
        if key in bs.inputs:
            bs.inputs[key].default_value = spec
            break
    return m


def setup_ground(sc):
    """Thin ground slab +-700 m (top exactly at z=0) + a dark outer apron so the
    far skyline ring (r 760-930 m) does not float over the void."""
    gmat = make_ground_mat("rsb_ground", (0.020, 0.024, 0.038), 0.62, spec=0.30)
    make_box("ground_slab_1400", 0.0, 0.0, 1400.0, 1400.0, -2.0, 0.0, gmat)
    amat = make_ground_mat("rsb_ground_apron", (0.010, 0.012, 0.020), 0.78, spec=0.20)
    make_box("ground_apron_2400", 0.0, 0.0, 2400.0, 2400.0, -3.0, -0.5, amat)


def setup_camera(sc):
    cam_d = bpy.data.cameras.new("rsb_cam")
    cam_d.sensor_fit = "VERTICAL"
    cam_d.angle = math.radians(VFOV_DEG)      # vertical FOV 60 deg
    cam_d.clip_start = 0.5
    cam_d.clip_end = 6000.0
    cam = bpy.data.objects.new("rsb_cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def resolve_viewpoints(plan):
    vps = {k: dict(v, forward_xz=tuple(v["forward_xz"]), eye_y=EYE_HEIGHT) for k, v in DEFAULT_VIEWS.items()}
    by_name = {v.get("name"): v for v in (plan.get("viewpoints") or []) if isinstance(v, dict)}
    for key, vp in vps.items():
        src = by_name.get(vp["name"])
        if not src:
            continue
        if src.get("x") is not None and src.get("z") is not None:
            vp["x"], vp["z"] = float(src["x"]), float(src["z"])
        if src.get("eye_y") is not None:
            vp["eye_y"] = float(src["eye_y"])
        fx = src.get("forward_xz")
        if fx and len(fx) == 2 and (abs(fx[0]) + abs(fx[1])) > 0:
            vp["forward_xz"] = (float(fx[0]), float(fx[1]))
    return vps


def set_camera(cam, vp, pitch_deg):
    eye = Vector((vp["x"], -vp["z"], vp.get("eye_y", EYE_HEIGHT)))
    fx, fz = vp["forward_xz"]
    p = math.radians(pitch_deg)
    fwd = Vector((fx, -fz, 0.0))
    if fwd.length < 1e-9:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    direction = Vector((fwd.x * math.cos(p), fwd.y * math.cos(p), math.sin(p)))
    cam.location = eye
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


# --------------------------------------------------------------------------- build
def build_scene(plan, plan_path, tag, args, glb_dirs, manifest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    setup_render(sc, args)
    setup_world(sc)
    setup_lights(sc)
    setup_ground(sc)
    cam = setup_camera(sc)

    insts = plan.get("instances") or []
    dropped = set(plan.get("droppedSkyline") or [])
    cache = {}
    missing = set()
    warnings = []
    asset_stats = {}
    placed = 0
    total_objs = 0
    total_tris = 0
    skipped_dropped = 0
    coll = sc.collection

    def stats_for(asset, path):
        st = asset_stats.get(asset)
        if st is None:
            st = {
                "glb": rel(path), "glb_sha256": sha256_file(path),
                "instances": 0, "objects": 0, "scene_tris": 0,
                "unique_meshes": 0, "unique_tris": 0,
            }
            asset_stats[asset] = st
        return st

    asset_names_in_scene = set()
    for idx, it in enumerate(insts):
        if not isinstance(it, dict):
            continue
        asset = it.get("asset") or ""
        node = it.get("node")
        if asset not in cache:
            path = find_glb(asset, glb_dirs)
            if path is None:
                cache[asset] = None
                missing.add(asset)
            else:
                meshes = load_asset_meshes(asset, path)
                cache[asset] = {"path": path, "meshes": meshes}
                st = stats_for(asset, path)
                st["unique_meshes"] = len(meshes)
                st["unique_tris"] = sum(m["tris"] for m in meshes)
                print("ASSET %-18s %-44s meshes=%d tris=%d" % (
                    asset, rel(path), len(meshes), st["unique_tris"]))
        rec = cache[asset]
        if rec is None:
            continue
        M = instance_matrix(it)
        nm = str(it.get("name") or "%s_%03d" % (asset, idx))

        if node:
            cand = None
            for m in rec["meshes"]:
                if m["orig"] == node:
                    cand = m
                    break
            if cand is None:
                for m in rec["meshes"]:
                    if m["orig"].split(".")[0] == node:
                        cand = m
                        break
            if cand is None:
                warnings.append("node %r not in %s" % (node, asset))
                continue
            obj = bpy.data.objects.new(nm, cand["mesh"])
            obj.matrix_world = M @ cand["parent_world"]
            coll.objects.link(obj)
            n_objs, inst_tris = 1, cand["tris"]
        else:
            n_objs, inst_tris = 0, 0
            for m in rec["meshes"]:
                base = m["orig"].split(".")[0]
                if base in dropped or m["orig"] in dropped:
                    skipped_dropped += 1
                    continue
                obj = bpy.data.objects.new("%s:%s" % (nm, base), m["mesh"])
                obj.matrix_world = M @ m["world"]
                coll.objects.link(obj)
                n_objs += 1
                inst_tris += m["tris"]
            if n_objs == 0:
                continue
        placed += 1
        total_objs += n_objs
        total_tris += inst_tris
        st = asset_stats[asset]
        st["instances"] += 1
        st["objects"] += n_objs
        st["scene_tris"] += inst_tris
        asset_names_in_scene.add(asset)

    # emission sampling policy (--mesh-lights):
    #   neon (default): neon_* strips emit as mesh lights, mega_windows / mega_ads stay
    #                   camera-only (the textured sheets are huge area emitters)
    #   none:           every emissive surface is camera-only (fastest, no fireflies)
    #   all:            every emissive surface sampled as a light
    n_mat = 0
    n_mesh_lights = 0
    for mat in bpy.data.materials:
        try:
            if not mat.use_nodes:
                continue
            bs = mat.node_tree.nodes.get("Principled BSDF")
            if bs is None:
                continue
            es = bs.inputs.get("Emission Strength")
            if es is None or es.default_value <= 0.0:
                continue
        except Exception:
            continue
        n_mat += 1
        base = mat.name.split(".")[0]
        try:
            if args.mesh_lights == "none":
                mat.cycles.emission_sampling = "NONE"
            elif args.mesh_lights == "neon":
                if base in ("mega_windows", "mega_ads"):
                    mat.cycles.emission_sampling = "NONE"
                else:
                    n_mesh_lights += 1
            else:
                n_mesh_lights += 1
        except Exception:
            pass

    vps = resolve_viewpoints(plan)
    summary = {
        "tag": tag,
        "plan": rel(plan_path),
        "plan_sha256": sha256_file(plan_path),
        "plan_round": plan.get("round"),
        "instances_in_plan": len(insts),
        "instances_placed": placed,
        "objects": total_objs,
        "scene_tris": total_tris,
        "unique_meshes": sum(s["unique_meshes"] for s in asset_stats.values()),
        "unique_tris": sum(s["unique_tris"] for s in asset_stats.values()),
        "dropped_skyline": sorted(dropped),
        "dropped_skyline_objects_skipped": skipped_dropped,
        "missing_assets": sorted(missing),
        "warnings": warnings,
        "emissive_materials": n_mat,
        "mesh_light_materials": n_mesh_lights,
        "mesh_lights_policy": args.mesh_lights,
        "assets": asset_stats,
        "assets_present": sorted(asset_names_in_scene),
        "views": {},
    }
    key_payload = {
        "plan_sha256": summary["plan_sha256"],
        "assets": {a: {"glb_sha256": s["glb_sha256"], "instances": s["instances"],
                       "objects": s["objects"]}
                   for a, s in sorted(asset_stats.items())},
        "dropped": summary["dropped_skyline"],
        "settings": {"samples": int(args.samples), "res": args.res,
                     "pitch": float(args.pitch), "exposure": float(args.exposure),
                     "mesh_lights": args.mesh_lights, "vfov_deg": VFOV_DEG,
                     "render_version": RENDER_VERSION},
    }
    summary["scene_key"] = hashlib.sha256(
        json.dumps(key_payload, sort_keys=True).encode()).hexdigest()
    try:
        import gc
        gc.collect()
    except Exception:
        pass
    print("SCENE tag=%s plan=%s instances=%d/%d objects=%d tris=%d missing=%s dropped=%d" % (
        tag, rel(plan_path), placed, len(insts), total_objs, total_tris,
        sorted(missing), skipped_dropped))
    return sc, cam, vps, summary


def strip_png_metadata(path):
    """Drop ancillary PNG chunks (Date / RenderTime tEXt, eXIf, ...) so the file
    bytes are reproducible run to run; keep IHDR / PLTE / tRNS / IDAT / IEND."""
    import struct
    data = Path(path).read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    keep = {b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"}
    out = bytearray(data[:8])
    i = 8
    while i + 8 <= len(data):
        n, t = struct.unpack(">I4s", data[i:i + 8])
        if t in keep:
            out += data[i:i + 12 + n]
        i += 12 + n
    if len(out) != len(data):
        Path(path).write_bytes(bytes(out))
    return True


def render_views(sc, cam, vps, view_keys, tag, args, summary, manifest, manifest_path):
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    mviews = manifest.setdefault("views", {})
    summary["exposure_ev"] = args.exposure

    def flush():
        mviews.clear()
        for mod in manifest.get("modes", {}).values():
            for rec in (mod.get("views") or {}).values():
                fn = str(rec.get("file", "")).split("/")[-1]
                if fn:
                    mviews[fn] = rec
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))

    for key in view_keys:
        vp = vps[key]
        set_camera(cam, vp, args.pitch)
        fn = "view_%s_%s.png" % (key, tag)
        fp = outdir / fn
        sc.render.filepath = str(fp)
        t0 = time.time()
        if not args.dry_run:
            bpy.ops.render.render(write_still=True)
            strip_png_metadata(fp)
        dt = time.time() - t0
        rec = {
            "view": vp["name"], "key": key, "file": rel(fp), "seconds": round(dt, 2),
            "x": vp["x"], "z": vp["z"], "eye_y": vp.get("eye_y", EYE_HEIGHT),
            "forward_xz": list(vp["forward_xz"]), "pitch_deg": args.pitch,
            "vfov_deg": VFOV_DEG, "samples": args.samples, "res": args.res,
            "exposure_ev": args.exposure, "mesh_lights": args.mesh_lights,
            "scene_tris": summary["scene_tris"], "instances": summary["instances_placed"],
            "assets": summary["assets_present"],
        }
        if not args.dry_run and fp.is_file():
            rec["sha256"] = sha256_file(fp)
            rec["bytes"] = fp.stat().st_size
        summary["views"][key] = rec
        mviews[fn] = rec
        flush()
        print("RENDERED %s %.1fs %s" % (fn, dt, rec.get("sha256", "")[:16]))


# --------------------------------------------------------------------------- main
def main():
    args = parse_args()
    extra_dirs = [d for d in args.glb_dir.split(",") if d.strip()]
    extra_dirs = [Path(d) if Path(d).is_absolute() else (REPO / d) for d in extra_dirs]
    glb_dirs = glb_search_dirs(extra_dirs)

    manifest_path = Path(args.manifest)
    manifest = {"generator": "m16/scripts/assemble_preview.py",
                "blender": bpy.app.version_string, "modes": {}}
    if manifest_path.is_file():
        try:
            old = json.loads(manifest_path.read_text())
            manifest["modes"] = old.get("modes", {})
        except Exception:
            pass

    modes = ["r8", "r7"] if args.mode == "both" else [args.mode]
    t_all = time.time()
    for mode in modes:
        if mode == "r8":
            plan_path = find_r8_plan(args.plan)
            fallback = False
            if plan_path is None:
                plan_path = R7_PLAN
                fallback = True
            tag = args.tag or "r8"
            default_views = ["start", "site_n", "site_e", "site_s", "site_w", "hub"]
        else:
            plan_path = R7_PLAN
            fallback = False
            tag = args.tag or "r7"
            default_views = ["start", "site_s"]
        if plan_path is None or not Path(plan_path).is_file():
            print("ERROR plan not found for mode", mode)
            sys.exit(1)
        plan_path = Path(plan_path)
        plan = json.loads(plan_path.read_text())

        if args.views is None:
            view_keys = default_views
        elif args.views.lower() in ("all", ""):
            view_keys = list(DEFAULT_VIEWS.keys())
        elif args.views.lower() == "none":
            view_keys = []
        else:
            view_keys = []
            alias = {"start": "start", "hub": "hub", "site_n": "site_n", "site_e": "site_e",
                     "site_s": "site_s", "site_w": "site_w"}
            for k in args.views.split(","):
                k2 = k.strip().lower().replace("-", "_")
                if k2 in alias:
                    view_keys.append(alias[k2])
                else:
                    print("WARN unknown view", k)

        t_build = time.time()
        sc, cam, vps, summary = build_scene(plan, plan_path, tag, args, glb_dirs, manifest)
        summary["plan_fallback_to_r7"] = fallback
        summary["seconds_build"] = round(time.time() - t_build, 2)
        summary["exposure_ev"] = args.exposure
        summary["mesh_lights_policy"] = args.mesh_lights
        summary["samples"] = args.samples
        summary["res"] = args.res
        summary["pitch_deg"] = args.pitch
        old_mode = manifest["modes"].get(tag) or {}
        todo = list(view_keys)
        if args.resume and old_mode.get("scene_key") == summary["scene_key"]:
            for k, v in (old_mode.get("views") or {}).items():
                fp = REPO / v.get("file", "")
                if k in view_keys and fp.is_file() and v.get("sha256") == sha256_file(fp):
                    summary["views"][k] = v
            todo = [k for k in view_keys if k not in summary["views"]]
            print("RESUME %s: keep %s, render %s" % (tag, sorted(summary["views"].keys()), todo))
        manifest["modes"][tag] = summary
        render_views(sc, cam, vps, todo, tag, args, summary, manifest, manifest_path)
        manifest["total_seconds"] = round(time.time() - t_all, 2)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))

    print("PREVIEW_DONE modes=%s total=%.1fs manifest=%s" % (modes, time.time() - t_all, rel(manifest_path)))


if __name__ == "__main__":
    main()
