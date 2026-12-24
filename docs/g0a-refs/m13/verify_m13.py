#!/usr/bin/env python3
"""verify_m13.py — regression + self-test for the m13 (B1) technical package.

Runs the two generators in --check mode, asserts the golden numbers, checks
every file:line anchor used by REPORT.md, verifies the repo working tree was
not modified, and runs negative tests proving the assertions can fail.

Usage (cwd = this directory):
    python3 verify_m13.py            # writes verify-output.txt, rc=0 on success
"""
from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys

sys.dont_write_bytecode = True
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = []


def emit(line=""):
    OUT.append(line)
    print(line)


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def import_budget_model():
    spec = importlib.util.spec_from_file_location("budget_model", HERE / "budget_model.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# --------------------------------------------------------------------------- invariants
def check_audit(a):
    s = a["src"]
    assert s["js_files"] == 65, s["js_files"]
    assert s["js_lines"] == 23566, s["js_lines"]
    assert s["css_files"] == 3 and s["css_lines"] == 719, (s["css_files"], s["css_lines"])
    assert s["cycles"] == []
    orph = {o["path"]: o["lines"] for o in s["orphans"]}
    assert orph == {"src/ui/tutorial.js": 353, "src/fx/staging.js": 322,
                    "src/fx/plume.js": 216, "src/ui/radar.js": 168}, orph
    assert s["orphan_lines_total"] == 1059

    v = a["versions"]
    assert v["three_revision"] == "169"
    assert v["lock_exact"] == {"electron": "45.2.1", "playwright-core": "1.66.0",
                               "rcedit": "5.0.2", "three": "0.169.0", "vite": "5.4.21"}, v["lock_exact"]
    assert v["package"]["version"] == "1.4.0"
    assert v["vendor_csm_js"] is True and v["vendor_webgpu_build"] == []
    assert v["electron_release"]["chromium"].startswith("156.")

    st = a["startup"]
    r = st["renderer"]
    assert r["line"] == 51 and r["antialias"] is False and r["preserveDrawingBuffer"] is True
    assert r["powerPreference"] == "high-performance"
    assert [x["file"] for x in r["all_renderer_constructors"]] == ["src/main.js", "src/ui/garage.js"]
    lp = st["loop"]
    assert lp["tick_line"] == 2692 and lp["update_line"] == 2090
    assert lp["tick_render_line"] == 2745 and lp["photo_render_line"] == 2697
    assert lp["set_animation_loop_line"] == 2867
    assert lp["update_body_lines"] == 599
    assert lp["degrade"]["lines"] == {"renderCap": 2733, "ssao_off": 2739, "threshold": 2730, "window": 2728}
    assert st["boot"]["line"] == 303 and len(st["boot"]["stages"]) == 19
    assert st["boot"]["stages"][0] == {"name": "sky", "line": 305, "call": "createSky(scene)"}
    assert st["boot"]["stages"][-1]["name"] == "drone"
    assert st["index_html"]["module_entry"] == "/src/main.js"
    assert len(st["main_imports"]["internal"]) == 46 and st["main_imports"]["external"] == ["three"]

    rd = a["render"]
    q = rd["quality_tiers"]
    assert q["std"]["shadow"] == 1024 and q["hi"]["shadow"] == 2048 and q["ultra"]["shadow"] == 4096
    assert q["std"]["maxPixels"] == 1600000.0 and q["hi"]["maxPixels"] == 3000000.0
    assert [p["pass"] for p in rd["post"]["passes"]] == [
        "RenderPass", "DepthAOpass", "UnrealBloomPass", "ShaderPass(FINAL)", "OutputPass", "FXAAShader"]
    c = rd["shadow"]["calibration"]
    assert (c["armed_fps"], c["armed_draws"], c["armed_shadow_draws"]) == (47.1, 2265, 1234)
    assert (c["budgeted_fps"], c["budgeted_draws"], c["budgeted_shadow_draws"]) == (53.4, 1673, 517)
    assert (c["shadow_off_fps"], c["shadow_off_draws"]) == (62.6, 1202)
    assert c["casters_intent"] == 1506
    assert rd["shadow"]["budget_params"] == {"big": 4.0, "tall": 3.5, "near": 35.0, "far": 45.0, "step": 2.5}
    assert rd["shadow"]["shadow_cam_line"] == 45 and rd["shadow"]["ortho_half_extent_m"] == 60
    assert rd["lod"]["three_lod_sites"] == [{"file": "src/world/terrain.js", "line": 1524}]
    assert rd["merge"]["global_merge"] == {"file": "src/world/props.js", "line": 3462}
    sh = rd["shaders"]
    assert sh["new_shader_material_count"] == 21 and len(sh["new_shader_material_files"]) == 15
    assert sh["onbeforecompile_count"] == 9 and len(sh["onbeforecompile_files"]) == 7
    assert len(sh["files_with_either"]) == 20
    assert rd["terrain"]["plane_line"] == 844 and rd["terrain"]["clip_line"] == 856
    assert rd["post"]["render_target_line"] == 138

    ph = a["physics"]
    assert ph["lines"]["platform_at"] == 23 and ph["lines"]["update"] == 67
    assert ph["lines"]["substep_h"] == 70 and ph["lines"]["substep_while"] == 72
    assert ph["lines"]["collision_loop"] == 249
    assert ph["collider_discs_log"]["min"] == 692 and ph["collider_discs_log"]["max"] == 695
    assert ph["camera_clearance"]["clearance_line"] == 40 and ph["camera_clearance"]["loop_line"] == 45

    sv = a["save"]
    keys = [k["key"] for k in sv["keys"]]
    assert len(keys) == 14, len(keys)
    for k in ["rsb.sol.v2", "rsb.contracts.v2", "rsb.frontier.v1", "rsb.landmarks.v1",
              "rsb.nightshift.v1", "rsb.hangar", "rsb.mail", "rsb.settings", "rsb.passport",
              "rsb.cargo.", "rsb.lap.", "rsb.lap.t8.", "rsb_lang", "rsb_muted"]:
        assert k in keys, k
    assert sv["store_run_line"] == 524 and sv["restore_run_line"] == 536
    assert sv["version_checks"][0]["line"] == 24
    assert len(sv["m15_registry_keys"]) == 15 and sv["m15_registry_keys"][-1] == "rsb.telemetry.v1 (new)"

    au = a["audio"]
    assert au["lines"]["master"] == 79 and au["lines"]["master_chain"] == 81
    assert au["lines"]["analyser"] == 91 and au["lines"]["cue"] == 503
    assert au["node_ctor_counts"]["createGain"] == 15
    assert au["node_ctor_counts"]["createOscillator"] == 9
    assert au["node_ctor_counts"]["createPanner"] == 3
    assert au["node_ctor_counts"]["createDynamicsCompressor"] == 2
    assert au["cue_count"] == 6
    assert au["ogg_files"]["count"] == 19 and au["ogg_files"]["bytes"] == 2434003

    asr = a["assets"]
    L = asr["root_loaded"]
    assert (L["files"], L["tris"], L["verts"], L["images"], L["raw_rgba_mb"], L["with_mips_mb"], L["material_names"]) == (
        41, 933679, 1261367, 209, 192.6, 256.81, 198), L
    assert L["bytes"] == 81812412 and L["bytes_mb"] == 81.81
    U = asr["root_unloaded"]
    assert (U["files"], U["tris"]) == (10, 156640)
    assert asr["kenney"]["files"] == 91 and asr["kenney"]["tris"] == 13306
    assert asr["root_all"]["files"] == 51 and asr["root_all"]["tris"] == 1090319
    x = asr["m14_cross_check"]
    assert x["loaded_set_equal"] is True and x["m14_loaded_tris"] == 933679
    assert x["m14_root_tris"] == 1090319 and x["audit_root_bytes"] == 86793208
    assert asr["top_tris"][0] == {"name": "overhead_crane", "tris": 89964, "bytes": 7328244}

    lg = a["logs"]["census"]
    assert lg["rows"] == 428 and lg["files"] == 18
    stt = lg["stats"]
    assert (stt["draws"]["p50"], stt["draws"]["p90"], stt["draws"]["max"]) == (226, 866, 1304)
    assert (stt["tris"]["p50"], stt["tris"]["p90"], stt["tris"]["max"]) == (395952, 1075331, 1523458)
    assert stt["meshes"]["min"] == 1716 and stt["meshes"]["max"] == 1743
    assert stt["parts_values"] == [7930] and stt["pools_values"] == [11]
    assert stt["prog"]["max"] == 69 and stt["tex"]["max"] == 259

    for k, h in a["gdd_claims"].items():
        for pat, hits in h["hits"].items():
            assert len(hits) > 0, (k, pat)
    assert len(a["doc_drift"]) >= 1


def check_budget(b, a):
    bm = import_budget_model()
    base = b["baseline"]
    t = base["terrain"]
    assert (t["verts"], t["tris"], t["quads_kept"], t["regrade_verts_r140"]) == (133225, 228802, 114401, 45921)
    assert t["height_evaluations_boot"] == 179146
    assert t["gpu_mb"] == 10.21
    assert base["area_km2_current"] == 0.180956
    assert base["census_rows"] == 428
    cal = base["calibration"]
    assert cal["us_per_draw"] == [4.23, 5.84], cal["us_per_draw"]
    assert cal["linear_fit"]["b_us_per_draw"] == 4.92 and cal["linear_fit"]["r2"] == 0.9914
    assert cal["armed"]["frame_ms"] == 21.23 and cal["budgeted"]["frame_ms"] == 18.73
    assert cal["shadow_off"]["frame_ms"] == 15.97

    u4 = bm.uniform_terrain(4.0)
    assert (u4["verts"], u4["tris"], u4["gpu_mb_u32"]) == (3488179, 6968889, 279.0), u4
    assert bm.uniform_terrain(4.083)["verts"] == 3560520
    assert bm.uniform_terrain(5.0)["gpu_mb_u32"] == 348.7

    dx = b["scale_curves"]["draw_extrapolation"]
    assert dx["draws_per_km2"] == 9245.4 and dx["draws_per_km2_armed"] == 12516.9
    rows = {r["area_km2"]: r for r in dx["rows"]}
    assert rows[3.0]["linear_draws_budgeted"] == 27736
    assert rows[5.0]["linear_draws_budgeted"] == 46227
    assert rows[4.083]["submit_ms_budgeted_at_5us"] == 188.7

    col = b["scale_curves"]["collision_extrapolation"]
    assert col["current_density_per_km2"] == 3832.4
    assert {r["area_km2"]: r["discs_linear"] for r in col["rows"]} == {1.5: 5749, 3.0: 11497, 4.083: 15648, 5.0: 19162}
    assert col["spatial_hash_grid"]["32"]["expected_3x3_candidates_all_discs"] == 35.3

    k = b["kernel"]
    assert [x["lod"] for x in k["lods"]] == [0, 1, 2]
    assert [(x["chunk_m"], x["cells_per_side"], x["verts_per_chunk"], x["tris_per_chunk"]) for x in k["lods"]] == [
        (128, 120, 14641, 28800), (256, 120, 14641, 28800), (512, 60, 3721, 7200)]
    assert k["lods"][0]["cell_m"] == 1.066667 and k["lods"][1]["cell_m"] == 2.133333 and k["lods"][2]["cell_m"] == 8.533333
    sims = k["simulation"]
    expect = {
        "1.5": (24, 36, 242184, 439716, 475200, 864000),
        "3.0": (24, 40, 242184, 454600, 475200, 892800),
        "3.02": (24, 40, 242184, 454600, 475200, 892800),
        "4.083": (27, 48, 253347, 484368, 496800, 950400),
        "5.0": (29, 48, 264510, 484368, 518400, 950400),
    }
    for key, exp in expect.items():
        s = sims[key]
        got = (s["chunks"]["p50"], s["chunks"]["max"], s["verts"]["p50"], s["verts"]["max"],
               s["tris"]["p50"], s["tris"]["max"])
        assert got == exp, (key, got, exp)
        assert s["caps_pass"] is True, key
    assert sims["4.083"]["origin"]["lod_counts"] == [16, 12, 20]
    assert sims["4.083"]["origin"]["chunks"] == 48
    assert sims["4.083"]["worst"]["verts"] <= 500_000
    assert k["nominal_claim"]["chunks"] == 35 and k["nominal_claim"]["verts"] == 359555 and k["nominal_claim"]["tris"] == 705600
    assert k["first_frame"]["lod0_3x3_verts"] == 131769 and k["first_frame"]["ratio_vs_current"] == 0.9891
    assert k["height_bytes_per_chunk"] == {"0": 58564, "1": 58564, "2": 14884}

    bud = b["budget"]
    db = bud["draw_bottom_up"]
    assert db["beauty_busy_peak"] == 313 and db["total_design_point"] == 600 and db["total_hard_cap"] == 1200
    ft = bud["frame_time_60fps"]
    assert ft["frame_ms"] == 16.67 and ft["design_total_ms"] == 16.5 and ft["hard_cap_submit_ms_1200"] == 6.0
    vr = bud["vram"]
    assert vr["current_loaded_textures"]["raw_rgba_mb"] == 192.6
    assert vr["current_loaded_textures"]["with_mips_mb"] == 256.81
    assert vr["current_loaded_textures"]["bc7_ktx2_mb_estimate"] == 64.2
    assert vr["render_targets"]["std"]["total_mb"] == 52.9
    assert vr["render_targets"]["hi"]["total_mb"] == 105.7
    assert vr["render_targets"]["ultra"]["total_mb"] == 199.0
    mem = bud["memory"]
    assert mem["g2_4_process_memory_max_mb"] == 2000 and mem["m14_design_rss_mb"] == 2200
    assert "裁决" in mem["conflict"]
    ld = bud["load"]
    assert ld["kernel_target"]["first_playable_lod0_3x3_verts"] == 131769
    assert ld["current"]["first_payload_gzip_kb"] == 169
    g = bud["gates"]
    wk = g["world_kernel_1_0"]
    assert (wk["busy_draw_design"], wk["busy_draw_hard"], wk["resident_chunks_max"], wk["resident_verts_max"]) == (600, 1200, 64, 500000)
    assert (wk["visible_tris_design"], wk["visible_tris_gate"], wk["visible_tris_absolute_ceiling"]) == (1000000, 1600000, 2000000)
    assert (wk["p99_frame_ms_max"], wk["hot_start_s_max"], wk["cold_start_s_max"]) == (22, 3, 10)
    assert wk["kernel_sim_hard_caps_pass"] is True and wk["kernel_sim_design_tris_pass"] is True
    assert g["m14_per_tier"]["hi"]["total_draws"] == 1900
    assert "1.58" in g["m14_per_tier"]["conflict"]
    assert bud["capabilities"]["shader_material_sites"] == 21 and bud["capabilities"]["onbeforecompile_sites"] == 9
    assert bud["capabilities"]["files_with_either"] == 20

    g0 = b["g0a_change_set"]
    assert g0["person_days_total"] == 12.5 and len(g0["items"]) == 17
    assert [x["id"] for x in g0["items"]] == [f"S-{i:02d}" for i in range(1, 18)]
    assert "src/fx/post.js（6-pass 链不动）" in g0["not_changed"]
    wp = b["wp09_plan"]
    assert wp["person_days_sum"] == 25 and wp["buffer_pd"] == 3
    assert sum(p["pd"] for p in wp["phases"]) + wp["buffer_pd"] == 25
    assert wp["thresholds_hard"]["rtx3060_1080p_hi_fps_min"] == 60
    assert wp["thresholds_hard"]["cold_start_s_max"] == 10 and wp["thresholds_hard"]["process_memory_gb_max"] == 2.0
    assert len(wp["decision_matrix"]) == 4

    assert b["meta"]["audit_sha256"] == __import__("hashlib").sha256((HERE / "audit.json").read_bytes()).hexdigest()


ANCHORS = [
    ("src/main.js", 51, "new THREE.WebGLRenderer"),
    ("src/main.js", 303, "async function boot()"),
    ("src/main.js", 524, "function storeRun()"),
    ("src/main.js", 536, "function restoreRun(save)"),
    ("src/main.js", 609, "function beginTrial(index)"),
    ("src/main.js", 690, "function updatePatrol(dt)"),
    ("src/main.js", 995, "function updateGrid(dt, st)"),
    ("src/main.js", 1136, "function onGridComplete()"),
    ("src/main.js", 1192, "function weatherLabel(st)"),
    ("src/main.js", 1447, "function updateNav(dt, st)"),
    ("src/main.js", 1739, "function outwardBearing") if False else ("src/main.js", 1725, "function gapFrom"),
    ("src/main.js", 1828, "nearSolids"),
    ("src/main.js", 2090, "function update(dt)"),
    ("src/main.js", 2669, "Math.floor(elapsed * 4)"),
    ("src/main.js", 2692, "function tick()"),
    ("src/main.js", 2728, "now - degradeChecked > 8000"),
    ("src/main.js", 2745, "post.composer.render()"),
    ("src/main.js", 2867, "renderer.setAnimationLoop(tick)"),
    ("src/main.js", 2891, "window.__RSB"),
    ("src/config.js", 20, "export const QUALITIES"),
    ("src/config.js", 77, "export const TERRAIN"),
    ("src/world/terrain.js", 844, "PlaneGeometry(size, size, seg, seg)"),
    ("src/world/terrain.js", 856, "282*282"),
    ("src/world/terrain.js", 1524, "new THREE.LOD()"),
    ("src/world/height.js", 724, "export function surfaceAt"),
    ("src/world/props.js", 3462, "mergeInto(G, true)"),
    ("src/world/merge.js", 14, "export function mergeInto"),
    ("src/world/environment.js", 45, "left: -60"),
    ("src/world/shadow_budget.js", 44, "export function createShadowBudget"),
    ("src/world/storm.js", 95, "arm(lead = 100)"),
    ("src/world/storm.js", 185, "outlook(focus)"),
    ("src/world/storm.js", 226, "advance(dt, roverPos)"),
    ("src/world/storm.js", 350, "eta(x, z)"),
    ("src/world/assets.js", 304, "export function loadModel(name)"),
    ("src/fx/post.js", 134, "export function createPost"),
    ("src/fx/post.js", 140, "RenderPass(scene, camera)"),
    ("src/fx/post.js", 154, "DepthAOpass"),
    ("src/fx/post.js", 166, "UnrealBloomPass"),
    ("src/fx/post.js", 172, "OutputPass"),
    ("src/fx/post.js", 174, "FXAAShader"),
    ("src/vehicle/physics.js", 23, "export function platformAt"),
    ("src/vehicle/physics.js", 67, "update(dt, inp, colliders, wind, surfGrip, surfDrag)"),
    ("src/vehicle/physics.js", 70, "const h = 1 / 120"),
    ("src/vehicle/physics.js", 72, "n < 8"),
    ("src/vehicle/physics.js", 249, "for (const c of colliders)"),
    ("src/vehicle/physics.js", 247, "for (let pass = 0; pass < 3; pass++)"),
    ("src/camera/chase.js", 40, "clearance(vehicle, bx, bz, length)"),
    ("src/camera/chase.js", 45, "for (const c of this.cols)"),
    ("src/ui/garage.js", 23, "new THREE.WebGLRenderer"),
    ("src/expedition.js", 24, "data.version!==2"),
    ("src/audio/audio.js", 79, "this.master = ctx.createGain()"),
    ("src/audio/audio.js", 81, "this.master.connect(comp)"),
    ("src/audio/audio.js", 91, "this.analyser = ctx.createAnalyser()"),
    ("src/audio/audio.js", 503, "cue(name = 0)"),
    ("src/deliveries.js", 30, "export function packageStep"),
    ("src/frontier.js", 39, "export function newPatrol"),
    ("src/frontier.js", 49, "export function stepPatrol"),
    ("src/world/frontierPlan.js", 8, "export const LANDMARKS") if False else ("src/world/props.js", 109, "const HERO = ["),
]


def check_anchors():
    bad = []
    n = 0
    for f, ln, tok in ANCHORS:
        lines = (ROOT / f).read_text(encoding="utf-8", errors="ignore").splitlines()
        n += 1
        if not (1 <= ln <= len(lines)) or tok not in lines[ln - 1]:
            bad.append((f, ln, tok, lines[ln - 1][:80] if 1 <= ln <= len(lines) else None))
    assert not bad, bad
    return n


def check_repo_clean():
    try:
        r = subprocess.run(["git", "status", "--porcelain", "--", "src", "public", "tools",
                            "index.html", "package.json", "package-lock.json", "README.md"],
                           cwd=ROOT, capture_output=True, text=True, timeout=20)
    except Exception as e:  # git missing
        return "skipped (git unavailable: %s)" % e
    assert r.returncode == 0, r.stderr
    dirty = [x for x in r.stdout.splitlines() if x.strip()]
    assert not dirty, dirty
    return "git status clean for src/public/tools/index.html/package*.json/README.md"


# --------------------------------------------------------------------------- main
def main():
    # pre-check: REPORT.md must match the current JSONs (printed, not embedded in
    # verify-output.txt, so the report can embed the verify output without a cycle)
    r0 = subprocess.run([sys.executable, str(HERE / "build_report.py"), "--check"],
                        cwd=HERE, capture_output=True, text=True, timeout=120)
    print(f"[precheck] {r0.stdout.strip()}")
    assert r0.returncode == 0, r0.stdout + r0.stderr
    emit("== m13 (B1) verification ==")
    for script in ("audit_src.py", "budget_model.py"):
        r = subprocess.run([sys.executable, str(HERE / script), "--check"],
                           cwd=HERE, capture_output=True, text=True, timeout=120)
        emit(f"$ python3 {script} --check -> rc={r.returncode}: {r.stdout.strip()}")
        assert r.returncode == 0, r.stdout + r.stderr

    a = load("audit.json")
    b = load("budget-golden.json")
    check_audit(a)
    emit("PASS audit invariants (src graph / startup / render / physics / save / audio / assets / logs / docs)")
    check_budget(b, a)
    emit("PASS budget invariants (terrain / kernel simulation / draw / frame / vram / memory / load / gates / G0-a / WP-09)")
    n = check_anchors()
    emit(f"PASS file:line anchors ({n}/{n})")
    msg = check_repo_clean()
    emit(f"PASS repo unchanged ({msg})")

    # negative tests — prove the checks are not vacuous
    neg = []
    m = copy.deepcopy(a)
    m["src"]["js_lines"] += 1
    try:
        check_audit(m)
    except AssertionError:
        neg.append("audit.js_lines")
    m = copy.deepcopy(a)
    m["assets"]["root_loaded"]["tris"] = 933680
    try:
        check_audit(m)
    except AssertionError:
        neg.append("audit.assets.tris")
    m = copy.deepcopy(b)
    m["kernel"]["simulation"]["4.083"]["verts"]["max"] += 1
    try:
        check_budget(m, a)
    except AssertionError:
        neg.append("budget.kernel.max_verts")
    m = copy.deepcopy(b)
    m["baseline"]["calibration"]["linear_fit"]["b_us_per_draw"] = 5.0
    try:
        check_budget(m, a)
    except AssertionError:
        neg.append("budget.calib.slope")
    m = copy.deepcopy(b)
    m["budget"]["gates"]["world_kernel_1_0"]["busy_draw_hard"] = 1900
    try:
        check_budget(m, a)
    except AssertionError:
        neg.append("budget.gates.draw_hard")
    # anchor negative test
    bad_anchor = [("src/main.js", 2692, "function update(dt) {")]
    ok = False
    for f, ln, tok in bad_anchor:
        lines = (ROOT / f).read_text(encoding="utf-8", errors="ignore").splitlines()
        if tok not in lines[ln - 1]:
            ok = True
    assert ok, "anchor negative test did not fail"
    neg.append("anchor.move")
    assert len(neg) == 6, neg
    emit("PASS negative tests: 6/6 mutations rejected (" + ", ".join(neg) + ")")

    emit("RESULT: ALL PASS")
    (HERE / "verify-output.txt").write_text("\n".join(OUT) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
