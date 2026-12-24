# A4 · fit_t8.py — place cargo_pod.glb + winch_module.glb on the shipped T-8 (sol_truck.glb)
# at the m4 hardpoints hp_bed / hp_front, prove zero interpenetration with a BVH triangle
# overlap test, and export the assembled preview GLB (out/a4_fit_t8.glb).
#
# m4 §8.3 hardpoints are glTF coords (Y up, +Z nose):
#   hp_bed   T-8 (0, 1.06, -1.49)  -> Blender (0, +1.49, 1.06) + 15 mm rib-relief shim
#   hp_front T-8 (0, 0.62, +2.50)  -> Blender (0, -2.50, 0.62)
# The T-8's default `field_case` occupies hp_bed (src/vehicle/rover.js:213-232 reveals it via
# setCargo); fitting a cargo module displaces that case, so it is removed from the fit scene.
#
# Run: PYTHONHASHSEED=0 RSB_OUT="$PWD/out" <blender> --background --python fit_t8.py
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "blender"))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from rsbkit import empty, export, purge, crash_guard

OUT = os.environ.get("RSB_OUT") or os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
T8 = os.path.join(REPO, "public", "assets", "sol_truck.glb")

HP_BED_GLTF = (0.0, 1.06, -1.49)
HP_FRONT_GLTF = (0.0, 0.62, 2.50)
RIB_TOP_Z = 1.070           # sol_truck.py: bed 1.034 + seal .017 + rib .013
BED_SHIM = 0.015            # 5 mm clearance above the moulded bed ribs
HP_BED_BL = (HP_BED_GLTF[0], -HP_BED_GLTF[2], HP_BED_GLTF[1] + BED_SHIM)   # (0, 1.49, 1.075)
HP_FRONT_BL = (HP_FRONT_GLTF[0], -HP_FRONT_GLTF[2], HP_FRONT_GLTF[1])      # (0, -2.50, 0.62)


def world_bvh(objs):
    verts, polys = [], []
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        base = len(verts)
        verts.extend([mw @ v.co for v in o.data.vertices])
        for p in o.data.polygons:
            polys.append(tuple(base + i for i in p.vertices))
    return BVHTree.FromPolygons(verts, polys)


def world_bounds(objs):
    mn = Vector((1e9,) * 3)
    mx = Vector((-1e9,) * 3)
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        for v in o.data.vertices:
            w = mw @ v.co
            for i in range(3):
                mn[i] = min(mn[i], w[i])
                mx[i] = max(mx[i], w[i])
    return mn, mx


def min_clearance(module_objs, obstacle_tree):
    best = (1e9, None)
    for o in module_objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        # sample every vertex + every other vertex for speed on the dense truck side is
        # avoided: we test every module vertex (the module is the sparse side, ~5k verts)
        for v in o.data.vertices:
            w = mw @ v.co
            loc, nor, idx, dist = obstacle_tree.find_nearest(w)
            if dist is not None and dist < best[0]:
                best = (dist, tuple(round(c, 4) for c in w))
    return best


def tri_total(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
               for o in objs if o.type == 'MESH')


def tri_audit_unique(objs):
    """m14 glb_art_audit convention: every unique mesh datablock counted once (instanced
    wheel treads referenced by 4 nodes count once)."""
    seen, n = set(), 0
    for o in objs:
        if o.type == 'MESH' and o.data.name not in seen:
            seen.add(o.data.name)
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n


if __name__ == "__main__":
    crash_guard("FIT_T8")
    purge()
    bpy.ops.import_scene.gltf(filepath=T8)
    truck_meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    field_case = bpy.data.objects.get("field_case")
    fc_tris = tri_total([field_case]) if field_case is not None else 0
    hull = bpy.data.objects.get("T8_shell")
    wheels = [o for o in truck_meshes if o.name.startswith("T8_tread")]
    t8_audit_with_case = tri_audit_unique([hull, field_case] + wheels) if field_case is not None else None
    if field_case is not None:
        fc = field_case.data
        bpy.data.objects.remove(field_case, do_unlink=True)
        if fc.users == 0:
            bpy.data.meshes.remove(fc)
    obstacles = [hull] + wheels
    print("FIT_T8_TRUCK runtime_tris", tri_total(obstacles),
          "audit_unique_tris", t8_audit_with_case,
          "field_case_tris", fc_tris, "hull", hull.name,
          "wheels", [w.name for w in wheels], "per_obj",
          {o.name: tri_total([o]) for o in obstacles})

    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "cargo_pod.glb"))
    cargo = bpy.data.objects.get("cargo_pod")
    cargo.location = HP_BED_BL
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "winch_module.glb"))
    winch = bpy.data.objects.get("winch_module")
    winch.location = HP_FRONT_BL
    bpy.context.view_layer.update()

    def desc(root):
        return [o for o in root.children_recursive if o.type == 'MESH']

    cargo_parts, winch_parts = desc(cargo), desc(winch)
    bpy.context.view_layer.update()

    t8_tree = world_bvh(obstacles)
    cargo_tree = world_bvh(cargo_parts)
    winch_tree = world_bvh(winch_parts)
    ov_c = t8_tree.overlap(cargo_tree)
    ov_w = t8_tree.overlap(winch_tree)
    ov_cw = cargo_tree.overlap(winch_tree)
    clear_c = min_clearance(cargo_parts, t8_tree)
    clear_w = min_clearance(winch_parts, t8_tree)
    cmin, cmax = world_bounds(cargo_parts)
    wmin, wmax = world_bounds(winch_parts)
    hmin, hmax = world_bounds(obstacles)

    cargo_tris = tri_total(cargo_parts)
    winch_tris = tri_total(winch_parts)
    t8_audit = t8_audit_with_case if t8_audit_with_case is not None else 0
    t8_unique_no_case = t8_audit - fc_tris
    report = {
        "asset": "a4_fit_t8",
        "truck": "public/assets/sol_truck.glb",
        "hardpoints_m4": {"hp_bed_gltf": HP_BED_GLTF, "hp_front_gltf": HP_FRONT_GLTF},
        "placement_blender": {"cargo_pod": [round(v, 4) for v in HP_BED_BL],
                              "winch_module": [round(v, 4) for v in HP_FRONT_BL]},
        "bed_shim_m": BED_SHIM,
        "bed_rib_top_z": RIB_TOP_Z,
        "field_case_displaced": fc_tris > 0,
        "tris": {
            "truck_audit_unique_with_field_case": t8_audit,
            "field_case_displaced": fc_tris,
            "truck_audit_unique_without_field_case": t8_unique_no_case,
            "cargo_pod": cargo_tris,
            "winch_module": winch_tris,
            "assembled_audit_unique": t8_unique_no_case + cargo_tris + winch_tris,
            "truck_runtime_with_wheel_instances": tri_total(obstacles),
            "assembled_runtime_with_wheel_instances": tri_total(obstacles) + cargo_tris + winch_tris,
            "m14_vehicle_cap_tris": 45000,
            "assembled_audit_pass_45k": (t8_unique_no_case + cargo_tris + winch_tris) <= 45000,
        },
        "bounds_world_m": {
            "truck": [[round(v, 4) for v in hmin], [round(v, 4) for v in hmax]],
            "cargo_pod": [[round(v, 4) for v in cmin], [round(v, 4) for v in cmax]],
            "winch_module": [[round(v, 4) for v in wmin], [round(v, 4) for v in wmax]],
        },
        "bvh_overlap_pairs": {
            "truck_vs_cargo_pod": len(ov_c), "truck_vs_winch_module": len(ov_w),
            "cargo_pod_vs_winch_module": len(ov_cw),
        },
        "min_vertex_clearance_m": {
            "cargo_pod_to_truck": round(clear_c[0], 5),
            "cargo_pod_nearest_point": clear_c[1],
            "winch_module_to_truck": round(clear_w[0], 5),
            "winch_module_nearest_point": clear_w[1],
        },
        "assemble_pass": (len(ov_c) == 0 and len(ov_w) == 0 and len(ov_cw) == 0),
    }
    with open(os.path.join(OUT, "fit_check.json"), "w") as f:
        json.dump(report, f, indent=1)
    print("FIT_OVERLAP", len(ov_c), len(ov_w), len(ov_cw))
    print("FIT_CLEARANCE", round(clear_c[0], 5), round(clear_w[0], 5))
    print("FIT_BOUNDS_CARGO", [round(v, 3) for v in cmin], [round(v, 3) for v in cmax])
    print("FIT_BOUNDS_WINCH", [round(v, 3) for v in wmin], [round(v, 3) for v in wmax])

    # export assembled preview: root empty + all top-level objects parented under it
    root = empty("a4_fit_t8")
    for o in list(bpy.data.objects):
        if o is root or o.parent is not None:
            continue
        o.parent = root
        o.matrix_parent_inverse = root.matrix_world.inverted()
    bpy.context.view_layer.update()
    export(root, "a4_fit_t8.glb")
    print("FIT_T8_ASSEMBLED_TRIS", report["tris"]["assembled_audit_unique"],
          "runtime", report["tris"]["assembled_runtime_with_wheel_instances"],
          "pass45k", report["tris"]["assembled_audit_pass_45k"])
    print("FIT_T8_DONE")
