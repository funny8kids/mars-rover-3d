#!/usr/bin/env python3
"""mule_contract.py — M-2 Mule (A8) geometry / crane / slot contract verification.

Pure Python 3, deterministic, no Blender/node needed.  Reads:
  ../../../docs/GDD-refs/m4/riglab-data.json      (m4 RigSpec + slotCaps + dims)
  audit/sol_mule_after.json                       (GLB audit + node world transforms)
  out/sol_mule_build.json / sol_mule_deployed_build.json
Writes golden/m2_mule_contract.json and exits non-zero on any failed assertion.
Run (cwd = this directory):  python3 mule_contract.py
"""
import json, math, hashlib, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
GOLD = HERE / "golden"
GOLD.mkdir(exist_ok=True)

rig = json.load(open(REPO / "docs/GDD-refs/m4/riglab-data.json"))
m2 = rig["vehicles"]["m2"]
after = json.load(open(HERE / "audit/sol_mule_after.json"))
main = after["files"]["sol_mule"]
dep = after["files"]["sol_mule_deployed"]
lod1 = after["files"]["sol_mule_lod1"]
build = json.load(open(HERE / "out/sol_mule_build.json"))
build_dep = json.load(open(HERE / "out/sol_mule_deployed_build.json"))

fails = []


def check(name, cond, detail=None):
    if not cond:
        fails.append({"check": name, "detail": detail})
    return bool(cond)


# ---- 1. m4 golden spec -----------------------------------------------------
want_spec = {"topSpeed": 25, "accel": 12.2, "boostAccel": 11.0, "yawRate": 1.02,
             "slideRate": 0.55, "gripFactor": 0.95, "bodyR": 1.48, "spineHalf": 1.6,
             "mass": 430, "cdA": 3.1, "springK": 42, "springC": 8.5, "curbMass": 430}
spec_ok = all(m2["spec"].get(k) == v for k, v in want_spec.items())
check("m4_spec_values", spec_ok, {k: m2["spec"].get(k) for k in want_spec})
check("m4_model", m2["model"] == "sol_mule", m2["model"])
check("m4_dims", m2["dims"] == [2.2, 5.4, 2.1], m2["dims"])
check("m4_wheelbase", m2["wheelbase"] == 3.2, m2["wheelbase"])
check("m4_track", m2["track"] == 2.3, m2["track"])
check("m4_wheels", m2["wheels"] == 6, m2["wheels"])
check("m4_cargoBase", m2["cargoBase"] == 420, m2["cargoBase"])
slot_caps = m2["slotCaps"]
slot_points = sum(slot_caps.values())
check("m4_slot_points_9", slot_points == 9, slot_points)
check("m4_cargo_slots_3", slot_caps["cargo"] == 3, slot_caps)

# ---- 2. geometry / orientation from the GLB audit -------------------------
bb = main["bbox_gltf"]
dims = bb["dims"]  # glTF: [x=width incl hubs, y=up, z=length]
geom = {
    "bbox_gltf": bb,
    "body_width_design_m": 2.20,
    "overall_width_with_hubs_m": dims[0],
    "length_m": dims[2],
    "height_m": dims[1],
    "ground_min_y_m": bb["min"][1],
    "nose_at_gltf_z": "max (+z) = hp_front",
    "tail_at_gltf_z": bb["min"][2],
    "wheel_radius_m": 0.54,
    "wheelbase_m": 3.20,
    "track_m": 2.30,
}
check("length_le_5.40", dims[2] <= 5.4005, dims[2])
check("height_le_2.30_incl_antenna", dims[1] <= 2.3005, dims[1])
check("wheels_touch_ground", abs(bb["min"][1]) <= 0.005, bb["min"][1])
check("body_width_2.20", dims[0] >= 2.19, dims[0])

# ---- 3. wheel pivots + slot anchors + crane chain -------------------------
tr = main["node_world_translation"]
piv = {k: v for k, v in tr.items() if k.startswith("wheelpivot_")}
want_piv = {"wheelpivot_%d" % i: [round(-1.15 if i % 2 == 0 else 1.15, 4), 0.54,
                                  round(-(i // 2 - 1) * 1.60, 4)] for i in range(6)}
check("wheelpivots_6_exact", piv == want_piv, piv)
slots = sorted(k for k in tr if k.startswith("hp_slot_"))
anchors = sorted(k for k in tr if k.startswith("hp_") and not k.startswith("hp_slot_"))
check("slot_anchors_9", len(slots) == 9, slots)
want_slots = {"hp_slot_tyre", "hp_slot_susp", "hp_slot_batt", "hp_slot_light", "hp_slot_winch",
              "hp_slot_cargo0", "hp_slot_cargo1", "hp_slot_cargo2", "hp_slot_cabin"}
check("slot_anchor_names", set(slots) == want_slots, slots)
want_anchors = {"hp_roof", "hp_front", "hp_rear", "hp_bed", "hp_sideL", "hp_sideR", "hp_dock"}
check("hp_anchor_names_7", set(anchors) == want_anchors, anchors)
par = main["parent"]
chain = (par.get("crane_boom_pivot") == "crane_turret" and
         par.get("crane_jib_pivot") == "crane_boom_pivot" and
         par.get("crane_hook") == "crane_jib_pivot" and
         par.get("M2_crane_turret") == "crane_turret" and
         par.get("M2_crane_boom") == "crane_boom_pivot" and
         par.get("M2_crane_jib") == "crane_jib_pivot" and
         par.get("M2_crane_hook") == "crane_hook")
check("crane_parent_chain", chain, {k: par.get(k) for k in
      ("crane_boom_pivot", "crane_jib_pivot", "crane_hook", "M2_crane_turret")})
check("materials_sol_prefix", all(m.startswith("sol_") for m in main["mat_names"]), main["mat_names"])
check("materials_le_16", main["materials"] <= 16, main["materials"])
check("images_zero_flat_pbr", main["images"] == 0, main["images"])

# ---- 4. crane forward kinematics vs exported node translations ------------
L1, L2 = 2.0, 1.30
P1_Y, P1_Z = -0.02, 1.72          # blender boom pivot (y,z); glTF (0, z, -y)
JIB_OFF_Z = 0.22

def fk(theta1_deg, phi_deg, cable):
    t1, ph = math.radians(theta1_deg), math.radians(phi_deg)
    t2 = t1 + ph
    # jib pivot in blender (y,z) = P1 + Rx(t1)*(0,L1,0.22)
    p2y = P1_Y + L1 * math.cos(t1) - JIB_OFF_Z * math.sin(t1)
    p2z = P1_Z + L1 * math.sin(t1) + JIB_OFF_Z * math.cos(t1)
    p3y = p2y + L2 * math.cos(t2)
    p3z = p2z + L2 * math.sin(t2)
    return {
        "theta1_deg": theta1_deg, "phi_deg": phi_deg, "theta2_deg": round(t1 * 180 / math.pi + phi_deg, 3),
        "jib_pivot_gltf": [0.0, round(p2z, 4), round(-p2y, 4)],
        "hook_gltf": [0.0, round(p3z, 4), round(-p3y, 4)],
        "hook_blender_yz": [round(p3y, 4), round(p3z, 4)],
        "hook_bottom_z_m": round(p3z - (cable + 0.36), 4),
        "cable_m": cable,
    }

def residual(a, b):
    return max(abs(a[i] - b[i]) for i in range(3))

st = fk(0.0, 170.0, 0.02)      # stowed travel pose (as built into sol_mule.glb)
dp = fk(36.0, -58.0, 0.55)     # deployed working pose (sol_mule_deployed.glb)
res_st_jib = residual(st["jib_pivot_gltf"], tr["crane_jib_pivot"])
res_st_hook = residual(st["hook_gltf"], tr["crane_hook"])
trd = dep["node_world_translation"]
res_dp_jib = residual(dp["jib_pivot_gltf"], trd["crane_jib_pivot"])
res_dp_hook = residual(dp["hook_gltf"], trd["crane_hook"])
check("fk_stowed_jib_parity", res_st_jib < 1e-3, res_st_jib)
check("fk_stowed_hook_parity", res_st_hook < 1e-3, res_st_hook)
check("fk_deployed_jib_parity", res_dp_jib < 1e-3, res_dp_jib)
check("fk_deployed_hook_parity", res_dp_hook < 1e-3, res_dp_hook)

# clearance: stowed hook block must clear the 1.735 m cargo-pod top (incl. valve)
pod_top = 1.395 + 0.34
st_clear = round(st["hook_bottom_z_m"] - pod_top, 4)
check("stowed_hook_clears_cargo", st_clear > 0.0, st_clear)
check("deployed_hook_clears_ground", dp["hook_bottom_z_m"] > 0.30, dp["hook_bottom_z_m"])
# deployed bbox vs stowed envelope
dep_bb = dep["bbox_gltf"]
check("deployed_reach_beyond_tail", dep_bb["min"][2] < bb["min"][2], (dep_bb["min"][2], bb["min"][2]))
check("deployed_work_height_gt_stowed", dep_bb["dims"][1] > dims[1], dep_bb["dims"][1])

# Operating envelope sweep: boom 12..48 deg, jib knuckle -58..0 deg, cable 0.55 m.
# Configurations with theta1 < 12 and phi < -25 would put the hook block into the
# ground (e.g. theta1=0, phi=-85 -> bottom -0.265 m), so the runtime controller
# must enforce the lower bounds below (recorded as forbidden_kinematics).
sweep = []
for t1 in (12.0, 24.0, 36.0, 48.0):
    for ph in (-58.0, -25.0, 0.0):
        r = fk(t1, ph, 0.55)
        sweep.append({"theta1_deg": t1, "phi_deg": ph,
                      "hook_y_rear_m": round(-r["hook_gltf"][2], 4), "hook_height_m": r["hook_gltf"][1],
                      "hook_bottom_z_m": r["hook_bottom_z_m"]})
best_reach = max(sweep, key=lambda r: r["hook_y_rear_m"])
max_height = max(sweep, key=lambda r: r["hook_height_m"])
env_min_clear = min(r["hook_bottom_z_m"] for r in sweep)
check("sweep_ground_clear", env_min_clear > 0.30, env_min_clear)
forbidden = []
for t1, ph in ((0.0, -85.0), (0.0, -58.0)):
    r = fk(t1, ph, 0.55)
    forbidden.append({"theta1_deg": t1, "phi_deg": ph, "hook_bottom_z_m": r["hook_bottom_z_m"]})

# ---- 5. loaded centre of mass + equal-stiffness 3-axle reactions ----------
curb = m2["spec"]["curbMass"]                    # 430 kg
cargo_each = m2["cargoBase"] / slot_caps["cargo"]  # 420/3 = 140 kg
cargo_y = [0.64, 1.42, 2.20]                     # blender +y = rearward (pod centres)
total = curb + m2["cargoBase"]
com_y = (curb * 0.0 + cargo_each * sum(cargo_y)) / total
k = m2["spec"]["springK"]                        # 42
axles = [-1.60, 0.0, 1.60]
sum_y2 = sum(y * y for y in axles)
reactions = []
for y in axles:
    f = total / 3.0 + (total * com_y / sum_y2) * y
    reactions.append({"axle_y_m": y, "load_kgf": round(f, 2),
                      "share_pct": round(100 * f / total, 2), "per_wheel_kgf": round(f / 2, 2)})
check("axle_loads_positive_no_tip", all(r["load_kgf"] > 0 for r in reactions), reactions)
check("axle_loads_sum", abs(sum(r["load_kgf"] for r in reactions) - total) < 0.05,
      sum(r["load_kgf"] for r in reactions))
# CG height (curb lumped at 0.75 m, cargo pods at 1.395 m) -> static rollover angle
cg_z = (curb * 0.75 + m2["cargoBase"] * 1.395) / total
roll_deg = math.degrees(math.atan((m2["track"] / 2.0) / cg_z))

# ---- 6. budget numbers -----------------------------------------------------
budget = {
    "m14_vehicle": after["m4_contract"]["budget_vehicle"],
    "lod0": {"tris_mesh_defs": main["tris_mesh_defs_sum"], "tris_instanced": main["tris_instanced"],
             "verts_mesh_defs": main["verts_mesh_defs"], "verts_instanced": main["verts_instanced"],
             "bytes": main["bytes"], "kb": main["kb"], "materials": main["materials"],
             "images": main["images"], "img_mb_raw": main["img_mb_raw"],
             "pass_repo_gate": main["budget"]["ok"],
             "within_45k_instanced": main["budget"]["instanced_within_45k"],
             "within_42k_m14_target": main["budget"]["instanced_within_42k_target"]},
    "lod1": {"tris_mesh_defs": lod1["tris_mesh_defs_sum"], "tris_instanced": lod1["tris_instanced"],
             "bytes": lod1["bytes"], "kb": lod1["kb"], "materials": lod1["materials"],
             "pass_repo_gate": lod1["budget"]["ok"]},
    "deployed_pose": {"tris_mesh_defs": dep["tris_mesh_defs_sum"], "tris_instanced": dep["tris_instanced"],
                      "bytes": dep["bytes"], "kb": dep["kb"], "pass_repo_gate": dep["budget"]["ok"]},
}
check("lod0_budget_pass", budget["lod0"]["pass_repo_gate"] and budget["lod0"]["within_45k_instanced"]
      and budget["lod0"]["within_42k_m14_target"], budget["lod0"])
check("lod1_budget_pass", budget["lod1"]["pass_repo_gate"] and budget["lod1"]["tris_instanced"] <= 12600,
      budget["lod1"])
check("deployed_budget_pass", budget["deployed_pose"]["pass_repo_gate"], budget["deployed_pose"])

def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

golden = {
    "schema": "rsb.m2.mule.contract.v1",
    "vehicle": {"id": "m2", "code": m2["code"], "en": m2["en"], "zh": m2["zh"], "model": m2["model"]},
    "spec": m2["spec"], "dims_m": m2["dims"], "wheelbase_m": m2["wheelbase"],
    "track_m": m2["track"], "wheels": m2["wheels"], "cargoBase_kg": m2["cargoBase"],
    "slotCaps": slot_caps, "slotPoints": slot_points,
    "geometry": geom,
    "slots": {k: tr[k] for k in slots},
    "hardpoint_anchors": {k: tr[k] for k in anchors},
    "wheelpivots_gltf": piv,
    "crane": {"L1_m": L1, "L2_m": L2, "jib_offset_z_m": JIB_OFF_Z,
              "stowed": st, "deployed": dp,
              "fk_residual_max_m": {"stowed_jib": res_st_jib, "stowed_hook": res_st_hook,
                                    "deployed_jib": res_dp_jib, "deployed_hook": res_dp_hook},
              "stowed_hook_clearance_over_pod_top_m": st_clear,
              "pod_top_m": pod_top,
              "sweep_operating_envelope": {"theta1_deg": [12, 48], "phi_deg": [-58, 0], "cable_m": 0.55,
                                           "rows": sweep, "min_hook_bottom_z_m": env_min_clear,
                                           "best_reach": best_reach, "max_hook_height": max_height},
              "forbidden_kinematics_ground_strike": forbidden},
    "load_case": {
        "curbMass_kg": curb, "cargoBase_kg": m2["cargoBase"], "total_kg": total,
        "cargo_pods": [{"slot": "cargo%d" % i, "kg": cargo_each, "y_m": y} for i, y in enumerate(cargo_y)],
        "cg_y_blender_m": round(com_y, 4), "cg_z_m": round(cg_z, 4),
        "axle_reactions_equal_spring_k": reactions, "springK": k,
        "static_rollover_angle_deg": round(roll_deg, 2),
        "assumptions": "curb mass at y=0,z=0.75 m; 420 kg cargo split equally over the 3 pod centres; "
                       "linear equal-rate springs (springK=42) -> static reactions only",
    },
    "budget": budget,
    "files": {nm: {"path": "out/" + nm + ".glb", "sha256": sha256(HERE / "out" / (nm + ".glb")),
                   "bytes": (HERE / "out" / (nm + ".glb")).stat().st_size}
              for nm in ("sol_mule", "sol_mule_lod1", "sol_mule_deployed")},
    "checks_failed": fails,
    "checks_passed": not fails,
}
(GOLD / "m2_mule_contract.json").write_text(json.dumps(golden, ensure_ascii=False, indent=1))
print("CHECKS", "PASS" if not fails else "FAIL", "fails=%d" % len(fails))
if fails:
    print(json.dumps(fails, ensure_ascii=False, indent=1)); sys.exit(1)
print("stowed", st)
print("deployed", dp)
print("loads", reactions, "cg_y", round(com_y, 3), "roll_deg", round(roll_deg, 1))
print("budget", json.dumps(budget, ensure_ascii=False))
print("wrote", GOLD / "m2_mule_contract.json")
