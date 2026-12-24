#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Self-test / regression for B7 (verify_world.py + golden.json).

Run from anywhere:
    python3 .ultramath/smy1jjz8j/m15/selftest.py
Exit code 0 = all checks pass.  It re-runs verify_world.py twice into a temp file in this
directory, checks byte-identical determinism against the committed golden.json, and asserts the
key numbers / expected findings.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "verify_world.py"
GOLDEN = HERE / "golden.json"
REPO = HERE.parents[2]


def fail(msg):
    print("FAIL:", msg)
    raise SystemExit(1)


def main():
    if not GOLDEN.exists():
        fail("golden.json missing; run verify_world.py first")
    tmp1 = HERE / ".selftest1.json"
    tmp2 = HERE / ".selftest2.json"
    try:
        for t in (tmp1, tmp2):
            rc = subprocess.call([sys.executable, str(SCRIPT), "--repo", str(REPO), "--out", str(t)])
            if rc != 0:
                fail(f"verify_world.py exited {rc}")
        b1 = tmp1.read_bytes()
        b2 = tmp2.read_bytes()
        if b1 != b2:
            fail("verify_world.py is not deterministic (two runs differ)")
        if b1 != GOLDEN.read_bytes():
            fail("golden.json differs from a fresh run (update golden.json or fix nondeterminism)")
    finally:
        for t in (tmp1, tmp2):
            if t.exists():
                t.unlink()

    g = json.loads(GOLDEN.read_text(encoding="utf-8"))

    def eq(name, got, want, tol=0.0):
        if isinstance(want, (int, float)) and not isinstance(want, bool):
            if abs(got - want) > tol:
                fail(f"{name}: got {got} want {want} (tol {tol})")
        elif got != want:
            fail(f"{name}: got {got!r} want {want!r}")

    # --- areas -------------------------------------------------------------
    A = g["areas"]
    eq("area analytic", A["analytic_face_km2"], 4.082814, 1e-5)
    eq("area skin", A["analytic_skin_radius_km2"], 4.071361, 1e-5)
    eq("old face", A["old_rim_face_240_km2"], 0.180956, 1e-5)
    eq("old skin", A["old_skin_238.4_km2"], 0.178551, 1e-5)
    eq("grid4m world", A["grid4m"]["world_km2"], 4.0833, 1e-3)
    eq("core", A["composition_analytic"]["core_r260_km2"], 0.212372, 1e-5)
    eq("petals", A["composition_analytic"]["six_petals_km2"], 0.912319, 1e-5)
    eq("wild", A["composition_analytic"]["wild_km2"], 2.958124, 1e-5)
    eq("grid biome raw rift", A["grid4m"]["biomes"]["rift"]["raw_260_1140"], 1.2891, 2e-3)
    eq("grid biome raw playa", A["grid4m"]["biomes"]["playa"]["raw_260_1140"], 1.2929, 2e-3)
    eq("grid biome net dune", A["grid4m"]["biomes"]["dune"]["net_260_1140"], 0.9855, 2e-3)
    eq("biome raw 380 analytic", A["composition_analytic"]["wild_biome_wedge_analytic_380_1140"], 1.209723, 1e-5)

    # --- roads -------------------------------------------------------------
    R = g["roads"]
    eq("road total m", R["total_m"], 21124.91, 0.5)
    eq("road A", R["length_m"]["A"], 10919.47, 0.5)
    eq("road B", R["length_m"]["B"], 4078.66, 0.5)
    eq("road C", R["length_m"]["C"], 5586.74, 0.5)
    eq("road D", R["length_m"]["D"], 540.04, 0.5)
    eq("paved A", R["paved_area_m2"]["A"], 196550.4, 5.0)
    eq("paved B", R["paved_area_m2"]["B"], 48943.9, 5.0)
    eq("paved C", R["paved_area_m2"]["C"], 44693.9, 5.0)
    eq("paved D", R["paved_area_m2"]["D"], 3240.3, 1.0)
    eq("57 segs, 66 items", (R["seg_count_excl_rings_loops"], R["items_total"]), (57, 66))
    eq("old network 2.48km", R["old_core_network_m"], 2478.83, 0.5)
    eq("new/old ratio", R["ratio_new_old"], 8.52, 0.01)

    # --- fog ---------------------------------------------------------------
    F = g["fog"]["cases"]
    eq("fog old day D50", F["old_day"]["d50_m"], 145.9, 0.1)
    eq("fog 3a day D50", F["3a_day"]["d50_m"], 815.5, 0.1)
    eq("fog 3a night D50", F["3a_night"]["d50_m"], 660.1, 0.1)
    eq("fog storm D50", F["storm"]["d50_m"], 25.9, 0.1)
    eq("fog 3a T500", F["3a_day"]["t500"], 0.654, 5e-4)
    eq("fog 3a T1100", F["3a_day"]["t1100"], 0.393, 5e-4)
    eq("fog old T500", F["old_day"]["t500"], 0.093, 5e-4)
    eq("fog old T1100", F["old_day"]["t1100"], 0.005, 5e-4)
    eq("fog 3a storm derived rho", g["fog"]["derived_storm_full_3a"]["rho"], 0.02705, 1e-5)

    # --- chunks ------------------------------------------------------------
    C = g["chunks"]
    eq("chunks 77", C["count"], 77)
    eq("excluded corners", C["excluded"], ["c00", "c08", "c80", "c88"])
    eq("core chunks 9", C["core_count"], 9)
    eq("N slice chunks", C["n_slice_chunks"], ["c31", "c32", "c41", "c42", "c51", "c52"])
    eq("N slice area", C["n_slice_area_km2"], 0.3932, 1e-4)
    eq("NE chunks 8", len(C["petal_chunks"]["NE"]), 8)
    eq("SE chunks 8", len(C["petal_chunks"]["SE"]), 8)
    eq("SW chunks 8", len(C["petal_chunks"]["SW"]), 8)
    eq("NW chunks 8", len(C["petal_chunks"]["NW"]), 8)
    eq("NE reported extra", C["petal_chunk_deltas"]["NE"]["reported_extra"], ["c54"])
    eq("SE reported extra", C["petal_chunk_deltas"]["SE"]["reported_extra"], ["c54"])
    eq("SW reported extra", C["petal_chunk_deltas"]["SW"]["reported_extra"], ["c34"])
    eq("NW reported extra", C["petal_chunk_deltas"]["NW"]["reported_extra"], ["c34"])
    eq("camera 330 max", C["camera_chunk_counts_8m_grid"]["within_330m"]["max"], 14)
    eq("camera 600 max", C["camera_chunk_counts_8m_grid"]["within_600m"]["max"], 32)
    eq("petal centre N 12/23", (C["camera_chunk_counts_petal_points"]["N_centre"]["within_330"],
                                C["camera_chunk_counts_petal_points"]["N_centre"]["within_600"]), (12, 23))
    eq("petal centre NE 10/26", (C["camera_chunk_counts_petal_points"]["NE_centre"]["within_330"],
                                 C["camera_chunk_counts_petal_points"]["NE_centre"]["within_600"]), (10, 26))

    # --- gates / rim -------------------------------------------------------
    G = g["gates"]
    eq("rim discs 284", G["rim_discs"], 284)
    eq("removed 44 / remain 240", (G["removed_total"], G["remaining"]), (44, 240))
    eq("gate half deg", G["gate_half_deg"], 6.536, 1e-3)
    for k in ("-90", "0", "90", "180"):
        eq(f"gate {k} removed", G["per_gate"][k]["removed"], 11)
        eq(f"gate {k} opening", G["per_gate"][k]["opening_m"], 57.28, 0.05)
        eq(f"gate {k} car centre opening", G["per_gate"][k]["car_centre_opening_m"], 54.08, 0.05)
    eq("rim sealed", G["sealed_before_gates"], True)
    eq("rim_veil old cols (m12 says 548)", G["rim_veil"]["old_face_cols_actual"], 549)
    eq("rim_veil new cols", G["rim_veil"]["new_face_cols"], 2605)

    # --- travel (corrected graph) -----------------------------------------
    T = g["travel"]
    eq("N hub 577.1", T["core_to_hub"]["N"]["dist_m"], 577.1, 0.6)
    eq("NE hub corrected 836.1", T["core_to_hub"]["NE"]["dist_m"], 836.1, 0.6)
    eq("SE hub corrected 836.1", T["core_to_hub"]["SE"]["dist_m"], 836.1, 0.6)
    eq("SW hub corrected 776.1", T["core_to_hub"]["SW"]["dist_m"], 776.1, 0.6)
    eq("NW hub corrected 776.1", T["core_to_hub"]["NW"]["dist_m"], 776.1, 0.6)
    eq("S hub 637.1", T["core_to_hub"]["S"]["dist_m"], 637.1, 0.6)
    eq("report delta NW", T["core_to_hub"]["NW"]["delta_m"], -198.9, 0.6)
    eq("C3 E corrected", T["core_to_c3"]["E"]["dist_m"], 1003.1, 0.6)
    eq("C3 W corrected", T["core_to_c3"]["W"]["dist_m"], 943.1, 0.6)
    eq("C3 N 1091.5", T["core_to_c3"]["N"]["dist_m"], 1091.5, 0.6)
    eq("C3 S 1151.5", T["core_to_c3"]["S"]["dist_m"], 1151.5, 0.6)
    eq("ring C1 lap", T["ring_laps"]["C1"]["time_s"], 68.7, 0.1)
    eq("ring C2 lap", T["ring_laps"]["C2"]["time_s"], 108.5, 0.1)
    eq("ring C3 lap", T["ring_laps"]["C3"]["time_s"], 274.2, 0.1)
    eq("true spawn N", T["spawn_proxy"]["N_true_spawn_m"], 588.7, 0.3)
    eq("true spawn within gate", T["spawn_proxy"]["within_gate"], True)
    eq("hub pair N-NE", T["hub_pairs"]["N<->NE"]["dist_m"], 825.9, 0.5)
    eq("hub pair NE-SW delta", T["hub_pairs"]["NE<->SW"]["delta_m"], -9.9, 0.5)

    # --- landmarks / hubs / anchors ---------------------------------------
    L = g["landmarks"]
    eq("20 landmarks", len(L["rows"]), 20)
    eq("roadField failures", [x["id"] for x in L["roadField_vs_table_failures"]],
       ["L04", "L05", "L10", "L11", "L16", "L17", "L18", "L19", "L20"])
    r04 = next(x for x in L["rows"] if x["id"] == "L04")
    eq("roadField L04 d", r04["roadField"]["d"], 297.807, 0.01)
    eq("roadField L04 cls", r04["roadField"]["cls"], "A")
    r01 = next(x for x in L["rows"] if x["id"] == "L01")
    eq("L01 pre layby", r01["audit_clearance"]["pre_layby_clearance_m"], -10.31, 0.02)
    eq("L01 post layby", r01["audit_clearance"]["post_layby_clearance_m"], 3.81, 0.02)
    r16 = next(x for x in L["rows"] if x["id"] == "L16")
    eq("L16 C3 clearance", r16["audit_clearance"]["clearance_to_C3_m"], 99.99, 0.1)
    eq("L16 trail-counted clearance", r16["audit_clearance"]["clearance_if_trail_counted_m"], -11.5, 0.01)
    eq("C3 30deg max", L["c3_30deg_max"], 364.3, 0.2)
    eq("C3 30deg min", L["c3_30deg_min"], 80.0, 0.2)
    H = g["hubs"]["hubs"]
    eq("6 hubs", len(H), 6)
    for h in H:
        eq(f"hub {h['id']} entry r46", h["entry_r_local"], 46.0, 0.1)
        eq(f"hub {h['id']} interior 536", h["interior_m2"], 536)
        eq(f"hub {h['id']} reactor r158", h["reactor_r_local"], 158.0, 0.1)
    AN = g["anchors"]
    eq("m5 anchors 131", AN["m5_anchor_total"], 131)
    eq("m12 capacity [118,130]", AN["m12_capacity_total"], [118, 130])
    eq("contracts 150/12/15", (AN["contracts"]["orders"], AN["contracts"]["families"],
                               AN["contracts"]["min_variants_per_family"]), (150, 12, 15))
    eq("density at m12 area", AN["density_at_m12_area"], 32.09, 0.05)
    eq("required at m12 area", AN["m5_required_anchors_at_m12_area"], 178.3, 0.1)

    # --- scale 2AA ---------------------------------------------------------
    S = g["scale_2aa"]
    eq("980 area 3.0172", S["scaled"]["area_km2"], 3.0172, 1e-4)
    eq("C2 cuts petals", S["scaled"]["C2_CUTS_PETALS"], True)
    eq("penetration 40", S["scaled"]["c2_penetration_m"], 40.0, 0.1)
    eq("all outer landmarks outside", S["scaled"]["all_outer_landmarks_outside"], True)
    eq("L16 outside by 100", S["scaled"]["outer_landmarks_outside_face"]["L16"], 100.0, 0.2)
    eq("face for 1.5 km2", S["p2aa"]["face_for_disc_km2_1p5"], 690.99, 0.05)
    eq("repaired C2 310 collar clear 6.6", S["repaired_3km2_variant"]["c2_collar_clear_m"], 6.6, 0.05)
    eq("repaired blade 120", S["repaired_3km2_variant"]["blade_in_len_m"], 120.0, 0.1)
    eq("repaired max r 945", S["repaired_3km2_variant"]["max_outer_r"], 945.0, 0.1)

    # --- slice G0-a --------------------------------------------------------
    SL = g["slice_g0a"]
    eq("pins all pass", SL["all_source_pins_pass"], True)
    eq("pads match m1", SL["pads_match_m1"], True)
    eq("ice run 334.6", SL["ice_run_straight_total_m"], 334.6, 0.1)
    for k, v in SL["distances"].items():
        eq(f"slice dist {k}", v["delta"], 0.0, 0.06)
    for b in ("hub", "motor", "science", "habitat"):
        eq(f"block {b} pad in block", SL["blocks"][b]["pad_in_block"], True)
        eq(f"block {b} pad inside zone", SL["blocks"][b]["pad_inside_zone"], True)
    eq("rim clear", SL["rim_check"]["clear_of_rim"], True)
    eq("rim clearance 141.4", SL["rim_check"]["clearance_to_rim_inner_m"], 141.4, 0.2)
    eq("N slice new roads", SL["g0a_n_slice"]["new_roads_m"], 1285.8, 0.5)
    eq("ice run crosses hub plaza", SL["ice_run_legs_vs_hub_plaza"][0]["crosses_hub_plaza_r22"], True)
    eq("ice run road route 493.3", SL["ice_run_road_route"]["ice_run_road_total_m"], 493.3, 0.3)
    eq("zones zero change", (SL["zones_zero_change"]["zones_count"],
                             SL["zones_zero_change"]["teleport_count"],
                             SL["zones_zero_change"]["draft_imports_zones"],
                             SL["zones_zero_change"]["draft_mutates_zones"]), (12, 7, False, False))
    eq("hub-watch overlap", SL["zone_circle_overlaps_ex_wild"][0]["a"], "hub")

    # --- source audit / findings ------------------------------------------
    SA = g["source_audit"]["summary"]
    eq("source claims total 81", SA["total"], 81)
    eq("source claims ok 80", SA["ok"], 80)
    eq("source mismatches 1 (height.SURFACE_DRAG)", [m["id"] for m in g["source_audit"]["mismatches"]],
       ["height.SURFACE_DRAG"])
    eq("summary fails expected", g["summary"]["assertions_fail"], ["source_claims_all_ok"])
    eq("findings count", g["summary"]["findings_total"], 16)
    eq("findings ids", [f["id"] for f in g["findings"]["items"]],
       ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08", "F09", "F10", "F11", "F12", "F13", "F14",
        "F15", "F16"])
    sev = g["summary"]["findings_by_severity"]
    eq("findings severity", (sev["high"], sev["medium"], sev["low"]), (3, 6, 7))
    eq("engine assertions", g["summary"]["assertions_total"], 61)
    NV = g["nav"]
    eq("guidance old len", NV["guidance"]["len_old"], 237169)
    eq("guidance world len 2287^2", NV["guidance"]["len_if_world_face"], 5230369)
    eq("guidance m12 claimed 2303^2", NV["guidance"]["len_for_claimed_2303sq"], 5303809)
    eq("radar blank 140", NV["radar"]["plate_extent_m"], 140.0)
    eq("3km2 radius", NV["disc_radii_for_area"]["3km2_radius_m"], 977.2, 0.1)
    eq("5km2 radius", NV["disc_radii_for_area"]["5km2_radius_m"], 1261.6, 0.1)

    # --- hashes pinned -----------------------------------------------------
    eq("GDD06 == m12 report hash",
       g["inputs"]["docs/GDD/06-world-map.md"], g["inputs"]["docs/GDD-refs/m12/report.md"])
    eq("GDD15 == m16 risk register hash",
       g["inputs"]["docs/GDD/15-risk-gates-redteam.md"],
       g["inputs"]["docs/GDD-refs/m16/RISK-REGISTER-3A.md"])

    nchk = 0  # counted below by re-walking is overkill; report engine assertion count dynamically
    print("SELFTEST PASS: %d engine assertions, all explicit selftest checks, deterministic golden.json" %
          g["summary"]["assertions_total"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
