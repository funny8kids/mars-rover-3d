#!/usr/bin/env python3
"""budget_model.py — RED STARBASE m13 (B1) performance & Ā-scale budget model.

Turns the static audit (audit.json) and the repository's own measured anchors
into a deterministic, checkable budget model: terrain vertex/triangle curves,
the World Kernel 128/256/512 m chunk/LOD scheme, draw/frame-time/VRAM/memory/
load budgets, collision-query cost, the m14 per-tier reconciliation and the
G0-a minimal tech change set + WP-09 spike plan.

Usage (cwd = this directory):
    python3 budget_model.py [--out budget-golden.json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_audit():
    p = HERE / "audit.json"
    if not p.exists():
        raise SystemExit("audit.json missing — run audit_src.py first")
    return json.loads(p.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- terrain
TERRAIN_CFG = {"size": 570, "seg": 364, "core": 98, "step": 15 / 14}
BYTES_PER_VERT = 56          # position3 normal3 uv2 color3 aDeck aRock aLamp
BYTES_PER_TRI_U32 = 12
BYTES_PER_TRI_U16 = 6


def ground_coord(i, seg=TERRAIN_CFG["seg"], core=TERRAIN_CFG["core"], step=TERRAIN_CFG["step"]):
    n = i - seg / 2
    return (n + (1 if n > 0 else -1 if n < 0 else 0) * max(0, abs(n) - core)) * step


def terrain_current():
    seg = TERRAIN_CFG["seg"]
    xs = [ground_coord(i) for i in range(seg + 1)]
    verts = (seg + 1) ** 2
    quads_total = seg * seg
    kept = 0
    regrade_verts = 0
    for iy in range(seg + 1):
        z = xs[iy]
        for ix in range(seg + 1):
            x = xs[ix]
            if x * x + z * z <= 140 * 140:
                regrade_verts += 1
    for iy in range(seg):
        z = xs[iy]
        for ix in range(seg):
            x = xs[ix]
            if x * x + z * z <= 282 * 282:
                kept += 1
    tris = kept * 2
    gpu = verts * BYTES_PER_VERT + tris * BYTES_PER_TRI_U32
    return {
        "verts": verts, "tris": tris, "quads_total": quads_total, "quads_kept": kept,
        "regrade_verts_r140": regrade_verts,
        "height_evaluations_boot": verts + regrade_verts,
        "cell_inner_m": round(TERRAIN_CFG["step"], 6),
        "cell_outer_m": round(TERRAIN_CFG["step"] * 2, 6),
        "inner_cells_per_side": TERRAIN_CFG["core"],
        "outer_cells_per_side": (seg - 2 * TERRAIN_CFG["core"]) // 2,
        "gpu_bytes_56_12": gpu, "gpu_mb": round(gpu / 1e6, 2),
        "cpu_surface_bytes": verts * 4,
    }


def uniform_terrain(area_km2, step=TERRAIN_CFG["step"]):
    side = math.sqrt(area_km2 * 1e6)
    cells = side / step
    verts = (cells + 1) ** 2
    tris = 2 * cells * cells
    gpu32 = verts * BYTES_PER_VERT + tris * BYTES_PER_TRI_U32
    gpu16 = verts * BYTES_PER_VERT + tris * BYTES_PER_TRI_U16
    return {
        "area_km2": area_km2, "side_m": round(side, 2), "radius_m": round(math.sqrt(area_km2 * 1e6 / math.pi), 2),
        "verts": int(round(verts)), "tris": int(round(tris)),
        "gpu_bytes_u32": int(round(gpu32)), "gpu_mb_u32": round(gpu32 / 1e6, 1),
        "gpu_bytes_u16": int(round(gpu16)), "gpu_mb_u16": round(gpu16 / 1e6, 1),
    }


# --------------------------------------------------------------------------- World Kernel
KERNEL = {
    "chunk_m": {0: 128, 1: 256, 2: 512},
    "cells": {0: 120, 1: 120, 2: 60},
    "rings_m": {0: 192, 1: 448, 2: 1400},
    "skirt_m": 6,
    "max_resident_chunks": 64,
    "max_resident_verts": 500_000,
    "design_visible_tris": 1_000_000,
    "gate_visible_tris": 1_600_000,
    "hard_visible_tris": 2_000_000,
    "worker_pool": "clamp(hardwareConcurrency-1, 1, 4)",
    "upload_per_frame": 1,
    "upload_budget_ms": 2.0,
    "build_budget_ms_per_frame": 4.0,
    "save_v3_envelope": "{v, ts, seed, clock, player, pulse, weather, contracts, frontier, mail, garage, stats}",
}


def lod_defs():
    out = []
    for lod in (0, 1, 2):
        s = KERNEL["chunk_m"][lod]
        cells = KERNEL["cells"][lod]
        cell = s / cells
        verts = (cells + 1) ** 2
        tris = cells * cells * 2
        out.append({
            "lod": lod, "chunk_m": s, "cells_per_side": cells,
            "cell_m": round(cell, 6),
            "verts_per_chunk": verts, "tris_per_chunk": tris,
            "ring_m": KERNEL["rings_m"][lod],
            "height_bytes_per_chunk": verts * 4,
            "gpu_bytes_u16_per_chunk": verts * BYTES_PER_VERT + tris * BYTES_PER_TRI_U16,
            "gpu_bytes_u32_per_chunk": verts * BYTES_PER_VERT + tris * BYTES_PER_TRI_U32,
        })
    return out


LODS = lod_defs()
V = [x["verts_per_chunk"] for x in LODS]
T = [x["tris_per_chunk"] for x in LODS]
S = [x["chunk_m"] for x in LODS]


def world_chunks(R, lod):
    """Chunks at `lod` whose AABB intersects the world disc of radius R."""
    s = S[lod]
    lim = int(math.ceil(R / s)) + 1
    out = []
    for ix in range(-lim, lim + 1):
        for iz in range(-lim, lim + 1):
            x0, z0 = ix * s, iz * s
            dx = 0 if x0 <= 0 <= x0 + s else min(abs(x0), abs(x0 + s))
            dz = 0 if z0 <= 0 <= z0 + s else min(abs(z0), abs(z0 + s))
            if dx * dx + dz * dz <= R * R:
                out.append((ix, iz))
    return out


def quadtree(px, pz, R):
    """Center-distance quadtree: LOD2 chunk splits if its centre is within
    R1; its LOD1 children split if centre within R0.  Returns per-LOD id lists."""
    res = {0: [], 1: [], 2: []}
    for ix, iz in world_chunks(R, 2):
        cx, cz = ix * 512 + 256, iz * 512 + 256
        if math.hypot(cx - px, cz - pz) <= KERNEL["rings_m"][1]:
            for jx, jz in ((ix * 2, iz * 2), (ix * 2 + 1, iz * 2),
                           (ix * 2, iz * 2 + 1), (ix * 2 + 1, iz * 2 + 1)):
                cx1, cz1 = jx * 256 + 128, jz * 256 + 128
                if math.hypot(cx1 - px, cz1 - pz) <= KERNEL["rings_m"][0]:
                    for kx, kz in ((jx * 2, jz * 2), (jx * 2 + 1, jz * 2),
                                   (jx * 2, jz * 2 + 1), (jx * 2 + 1, jz * 2 + 1)):
                        res[0].append((kx, kz))
                else:
                    res[1].append((jx, jz))
        elif math.hypot(cx - px, cz - pz) <= KERNEL["rings_m"][2]:
            res[2].append((ix, iz))
    return res


def kernel_stats(px, pz, R, sample_step=64):
    counts, verts, tris, draws = [], [], [], []
    configs = Counter()
    max_rec = None
    origin = None
    n = 0
    lim = int(R // sample_step) * sample_step
    positions = [(x, z) for x in range(-lim, lim + 1, sample_step)
                 for z in range(-lim, lim + 1, sample_step) if x * x + z * z <= R * R]
    if (0, 0) not in positions:
        positions.append((0, 0))
    for x, z in positions:
        n += 1
        r = quadtree(x, z, R)
        c = [len(r[0]), len(r[1]), len(r[2])]
        vv = sum(c[l] * V[l] for l in range(3))
        tt = sum(c[l] * T[l] for l in range(3))
        cc = sum(c)
        counts.append(cc); verts.append(vv); tris.append(tt); draws.append(cc)
        configs[tuple(c)] += 1
        if max_rec is None or (cc, vv, tt) > (max_rec["chunks"], max_rec["verts"], max_rec["tris"]):
            max_rec = {"pos": [x, z], "chunks": cc, "lod_counts": c, "verts": vv, "tris": tt}
        if x == 0 and z == 0:
            origin = {"pos": [0, 0], "chunks": cc, "lod_counts": c, "verts": vv, "tris": tt}

    def q(vals, p):
        s = sorted(vals)
        return s[min(len(s) - 1, int(len(s) * p))]

    return {
        "area_km2": round(math.pi * R * R / 1e6, 3), "radius_m": round(R, 1),
        "samples": n, "sample_step_m": sample_step,
        "chunks": {"p50": q(counts, .5), "p90": q(counts, .9), "p95": q(counts, .95), "max": max(counts), "mean": round(statistics.mean(counts), 2)},
        "verts": {"p50": q(verts, .5), "p90": q(verts, .9), "p95": q(verts, .95), "max": max(verts), "mean": round(statistics.mean(verts), 1)},
        "tris": {"p50": q(tris, .5), "p90": q(tris, .9), "p95": q(tris, .95), "max": max(tris), "mean": round(statistics.mean(tris), 1)},
        "draws_terrain": {"p50": q(counts, .5), "max": max(counts)},
        "origin": origin,
        "worst": max_rec,
        "top_configs": [{"lod_counts": list(k), "chunks": sum(k), "samples": v}
                        for k, v in configs.most_common(6)],
    }


def nominal_claim():
    lod_counts = [9, 12, 14]
    verts = sum(lod_counts[l] * V[l] for l in range(3))
    tris = sum(lod_counts[l] * T[l] for l in range(3))
    return {"lod_counts": lod_counts, "chunks": sum(lod_counts), "verts": verts, "tris": tris,
            "draws_terrain": sum(lod_counts),
            "source": "docs/GDD/06-world-map.md:340,385-391 quotes '~360k verts / ~700k tris / ~35 draw / ≤64 chunk' from m13 §3.2"}


def height_bytes_worst(sim):
    """Height field bytes for the worst resident configuration."""
    c = sim["worst"]["lod_counts"]
    return c[0] * LODS[0]["height_bytes_per_chunk"] + c[1] * LODS[1]["height_bytes_per_chunk"] + c[2] * LODS[2]["height_bytes_per_chunk"]


# --------------------------------------------------------------------------- draw / frame
def calib_numbers(audit):
    c = audit["render"]["shadow"]["calibration"]
    t_armed = 1000.0 / c["armed_fps"]
    t_budget = 1000.0 / c["budgeted_fps"]
    t_off = 1000.0 / c["shadow_off_fps"]
    s1 = (t_armed - t_budget) * 1000 / (c["armed_draws"] - c["budgeted_draws"])   # µs per draw
    s2 = (t_budget - t_off) * 1000 / (c["budgeted_draws"] - c["shadow_off_draws"])
    # least squares fit t_ms = a + b * draws
    xs = [c["armed_draws"], c["budgeted_draws"], c["shadow_off_draws"]]
    ys = [t_armed, t_budget, t_off]
    mx, my = sum(xs) / 3, sum(ys) / 3
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    a = my - b * mx
    return {
        "armed": {"draws": c["armed_draws"], "fps": c["armed_fps"], "frame_ms": round(t_armed, 2)},
        "budgeted": {"draws": c["budgeted_draws"], "fps": c["budgeted_fps"], "frame_ms": round(t_budget, 2),
                     "shadow_draws": c.get("budgeted_shadow_draws")},
        "shadow_off": {"draws": c["shadow_off_draws"], "fps": c["shadow_off_fps"], "frame_ms": round(t_off, 2)},
        "us_per_draw": [round(s1, 2), round(s2, 2)],
        "us_per_draw_plan": 5.0,
        "linear_fit": {"a_ms": round(a, 3), "b_ms_per_draw": round(b, 6),
                       "b_us_per_draw": round(b * 1000, 2),
                       "r2": round(1 - sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) /
                                   sum((y - my) ** 2 for y in ys), 4)},
        "casters_intent": c.get("casters_intent"),
        "armed_shadow_draws": c.get("armed_shadow_draws"),
    }


def draw_extrapolation(calib, audit):
    area0 = math.pi * 240 ** 2 / 1e6
    base_draws = calib["budgeted"]["draws"]
    armed = calib["armed"]["draws"]
    density = base_draws / area0
    density_armed = armed / area0
    c = calib["us_per_draw_plan"] / 1000.0  # ms per draw
    rows = []
    for area in (1.5, 3.0, 4.083, 5.0):
        d = density * area
        d_armed = density_armed * area
        rows.append({
            "area_km2": area,
            "linear_draws_budgeted": int(round(d)),
            "linear_draws_armed": int(round(d_armed)),
            "submit_ms_budgeted_at_5us": round(d * c, 1),
            "submit_ms_armed_at_5us": round(d_armed * c, 1),
            "implied_fps_if_only_submit": round(1000.0 / (d * c), 1),
        })
    return {
        "baseline_area_km2": round(area0, 6),
        "baseline_draws_budgeted_hi": base_draws,
        "draws_per_km2": round(density, 1),
        "draws_per_km2_armed": round(density_armed, 1),
        "rows": rows,
        "m16_quote": "27.7k–46.2k draw for 3–5 km² at the same density (docs/GDD/15-risk-gates-redteam.md:394)",
    }


def draw_bottom_up():
    cats = [
        ("terrain_chunks", 27, 48, "4.083 km² 模拟：LOD0 4–16 + LOD1 0–14 + LOD2 8–21（p50 27 / max 48 块）"),
        ("static_props_chunk_x_atlas", 45, 63, "LOD0/LOD1 块 × ≤3 张图集材质"),
        ("instanced_sets", 12, 20, "灯/护栏/招牌/碎石/植被 InstancedMesh"),
        ("sky_storm_rim_horizon", 5, 5, "天空穹顶、风暴墙、边环幕、地平线层"),
        ("player_plus_second_vehicle", 20, 24, "每辆合并后 ~10–12 draw"),
        ("traffic_patrol_npc", 10, 20, "车流 2 实例 + 4 巡检机×2 + NPC 2–4"),
        ("interactive_beacons_gates", 15, 25, "信标、光束、门、标记"),
        ("particles_points", 11, 11, "11 个 CPU 点池（std 7,930 点）"),
        ("transparent_decals", 15, 25, "玻璃 + 贴花，需排序"),
    ]
    lo = sum(x[1] for x in cats)
    hi = sum(x[2] for x in cats)
    return {
        "rows": [{"category": n, "beauty_draw_min": a, "beauty_draw_max": b, "note": note} for n, a, b, note in cats],
        "beauty_subtotal_min": lo, "beauty_subtotal_max": hi,
        "beauty_busy_peak": int(round(hi * 1.3)),
        "shadow_pass_draw_max": 200,
        "post_passes": 6,
        "total_design_point": 600,
        "total_hard_cap": 1200,
        "verdict": "设计点 ≤600（最忙 beauty ≤330 + shadow ≤200 + post 6 + 余量）；硬上限 1,200 = 5 µs/draw 下 6.0 ms 提交",
    }


def frame_budget(calib):
    c = calib["us_per_draw_plan"] / 1000.0
    rows_design = [
        ("draw_submit_600", 600 * c),
        ("physics_120hz_spatial_hash", 0.5),
        ("sim_pulse_weather_contracts", 1.0),
        ("presentation_js_particles_rover_ui4hz", 1.5),
        ("gpu_beauty_shadow_post", 8.0),
        ("headroom", 2.5),
    ]
    total = sum(v for _, v in rows_design)
    return {
        "target_fps": 60, "frame_ms": round(1000 / 60, 2),
        "design_rows_ms": [{"item": k, "ms": round(v, 2)} for k, v in rows_design],
        "design_total_ms": round(total, 2),
        "hard_cap_submit_ms_1200": round(1200 * c, 2),
        "hard_cap_note": "1,200 draw 是绝对上限：6.0 ms 提交只留下约 10.7 ms 给物理+sim+JS+GPU；任何机位超过 1,200 必须在发布前降档/降质",
        "auto_degrade": {"window_ms": 8000, "fps_below": 30, "levels": 2, "render_cap": 0.72,
                         "src": "src/main.js:2728-2743"},
    }


def vram_model(audit):
    px = {"std": 1_600_000, "hi": 3_000_000, "ultra": 4_500_000}
    shadow = {"std": 1024, "hi": 2048, "ultra": 4096}
    rt = {}
    for tier in px:
        p = px[tier]
        s = shadow[tier]
        comp = {
            "composer_2x_rgba16f": 2 * p * 8,
            "composer_2x_depth24": 2 * p * 4,
            "depthAO_half": 0.25 * p * 8,
            "bloom_half_mips": 0.333 * p * 8,
            "shadow_map": s * s * 4,
            "env_cube_128_half_float": 128 * 128 * 6 * 8,
            "pmrem_estimate": 2 * 1024 * 1024,
        }
        total = sum(comp.values())
        rt[tier] = {"pixels": p, "shadow_map": s,
                    "components_mb": {k: round(v / 1e6, 2) for k, v in comp.items()},
                    "total_mb": round(total / 1e6, 1)}
    tex_loaded = audit["assets"]["root_loaded"]
    img_dims = []
    for r in audit["assets"]["full_root"]:
        if r.get("loaded"):
            img_dims.extend(r.get("image_dims", []))
    bc7 = sum(max(1, w) * max(1, h) for w, h in img_dims) * 4 / 3 * 1.0  # 8 bpp BC7 = 1 B/px, x4/3 mips
    bc5 = sum(max(1, w) * max(1, h) for w, h in img_dims) * 4 / 3 * 0.5  # 4 bpp
    return {
        "current_loaded_textures": {
            "images": tex_loaded["images"], "raw_rgba_mb": tex_loaded["raw_rgba_mb"],
            "with_mips_mb": tex_loaded["with_mips_mb"],
            "bc7_ktx2_mb_estimate": round(bc7 / 1e6, 1), "bc7_ratio_vs_raw": round(bc7 / max(1, tex_loaded["raw_rgba_bytes"]), 3),
            "bc5_ktx2_mb_estimate": round(bc5 / 1e6, 1),
        },
        "render_targets": rt,
        "geometry_loaded_mb": round(tex_loaded["geo_bytes"] / 1e6, 1),
        "m14_target_1_0_mb": {"textures": 161, "geometry": 120, "render_targets": 120, "total_vram": 1200, "rss": 2200,
                               "source": "docs/GDD-refs/m14/budgets_3a.json memory_budget_mb"},
        "reconciliation": "m14 1.0 hi textures=161 MB (KTX2), geometry=120 MB, RT=120 MB → ~401 MB used vs 1,200 MB VRAM budget; current 1.4 hi ≈ tex 257 + geo 80 + RT ~106 = 443 MB (measured/estimated).",
    }


def memory_budget():
    return {
        "js_heap_60s_mb_max": 400,
        "g2_4_process_memory_max_mb": 2000,
        "m14_design_rss_mb": 2200,
        "vram_mb_max": 1200,
        "conflict": "G2-4 硬门写内存 ≤2 GB（docs/GDD/GATES.md:41）；m14 budgets_3a.json 的 memory_budget_mb.hi.rss=2200。裁决：G2-4 的 2,000 MB 进程 RSS 为硬门，m14 的 2,200 只是设计上限，不得用来过门。",
    }


def load_model(audit, terrain):
    boot = audit["startup"]["boot"]
    return {
        "current": {
            "boot_stages": len(boot["stages"]),
            "await_raf_calls": boot["await_raf_count"],
            "cold_boot_ms_swiftshader": 10042, "warm_boot_ms": 1204,
            "src": "docs/VERIFICATION.md:176 (SwiftShader software raster; not a GPU number)",
            "glb_loaded_files": audit["assets"]["root_loaded"]["files"],
            "glb_loaded_mb": audit["assets"]["root_loaded"]["bytes_mb"],
            "terrain_height_evaluations": terrain["height_evaluations_boot"],
            "terrain_survey_verts": terrain["verts"], "terrain_regrade_verts": terrain["regrade_verts_r140"],
            "first_payload_gzip_kb": 169,
        },
        "kernel_target": {
            "first_playable_lod0_3x3_chunks": 9,
            "first_playable_lod0_3x3_verts": 9 * V[0],
            "first_playable_lod0_3x3_tris": 9 * T[0],
            "first_playable_ratio_vs_current": round(9 * V[0] / terrain["verts"], 3),
            "cold_start_s_max": 10, "warm_start_s_max": 3,
            "worker_chunk_build_ms_target": 400,
            "upload_per_frame_max": 1, "upload_budget_ms": 2.0,
            "build_budget_ms_per_frame": 4.0,
            "note": "首帧只等 LOD0 3×3（131,769 顶点 ≈ 今天 133,225）→ 启动时间不随世界面积增长",
        },
    }


def collision_model(audit, calib):
    walls = audit["physics"]["collider_discs_log"]
    n0 = (walls["min"] + walls["max"]) / 2.0
    area0 = math.pi * 240 ** 2 / 1e6
    dens = n0 / area0
    rows = []
    for area in (1.5, 3.0, 4.083, 5.0):
        N = dens * area
        rows.append({
            "area_km2": area, "discs_linear": int(round(N)),
            "naive_tests_per_frame_60fps": int(round(N * (2 * 4 + 1))),
            "naive_tests_per_frame_20fps": int(round(N * (6 * 4 + 1))),
            "naive_ms_20fps_lo_hi": [round(N * 25 * 5e-6, 2), round(N * 25 * 15e-6, 2)],
        })
    dens_per_m2 = dens / 1e6
    cells = {}
    for cell in (16, 24, 32):
        cand = dens_per_m2 * (3 * cell) ** 2
        cells[str(cell)] = {
            "expected_3x3_candidates_all_discs": round(cand, 1),
            "expected_3x3_candidates_solid_70pct": round(cand * 0.7, 1),
            "cells_per_disc_density": round(dens_per_m2 * cell * cell, 2),
        }
    return {
        "current_discs": {"min": walls["min"], "max": walls["max"], "mean": n0, "records": walls["n_records"]},
        "current_density_per_km2": round(dens, 1),
        "passes_per_substep": {"platform": 1, "collision": 3},
        "substeps_at_60fps": 2, "substeps_at_20fps": 6, "max_substeps": 8, "substep_hz": 120,
        "rows": rows,
        "spatial_hash_grid": cells,
        "m12_claim": "32 m cell, 3×3 query, 10–30 discs/query (docs/GDD/06-world-map.md:378,390)",
        "verdict": "32 m × 3×3 在 4 km² 期望约 24.7–35.3 枚候选（3,832 枚/km²，70–100% 实心）；24 m 为 13.9–19.9；16 m 为 6.2–8.8。保留 m12 的 32 m，预算 p99 ≤48 枚并在 WP-09 实测；p99 超线则把 CELL 改 24 m（单一常量）。",
    }


# --------------------------------------------------------------------------- G0-a change set
G0A_CHANGES = [
    {"id": "S-01", "file": "src/slice/firstNightData.js", "kind": "new", "anchor": "docs/GDD-refs/m1/draft-firstNightData.js",
     "change": "SLICE / LOADOUTS / ICE_RUN / RESCUE / PULSE / NUDGES / K1_PREVIEW / BEATS / SCORE + m8 CANON_SCRIPTS（中英双语）", "pd": 0.5},
    {"id": "S-02", "file": "src/world/storm.js", "kind": "modify", "anchor": "arm(lead=100):95; eta():350; advance():226",
     "change": "arm(lead, heading) + impactIn()；heading=null 时与原版逐帧等价", "pd": 0.25},
    {"id": "S-03", "file": "src/slice/pulse.js", "kind": "new", "anchor": "纯模块：不 import three/DOM",
     "change": "SlicePulse 5 量表 + snapshot() 0..1 + 事件回调；4 Hz 累加器；7 条单测", "pd": 1.0},
    {"id": "S-04", "file": "src/slice/delivery.js", "kind": "new", "anchor": "复用 deliveries.packageStep（src/deliveries.js:30）",
     "change": "冰芯 4 站：hold 1.4 s / 半径 11 m / 限时 210 s / 撞击扣完好度", "pd": 1.0},
    {"id": "S-05", "file": "src/slice/drone.js", "kind": "new", "anchor": "src/world/patrol.js:44 / src/frontier.js:39-88",
     "change": "K–01 无人机状态 + ping 4 s 冷/8 s 锁；修复后跟随 ≤8 m", "pd": 1.0},
    {"id": "S-06", "file": "src/slice/rescue.js", "kind": "new", "anchor": "src/frontier.js:43,49-88",
     "change": "救援 FSM idle/search/repaired/escort2/home/lost；34 m 锁，8.5 m/1.2 s 修复", "pd": 1.0},
    {"id": "S-07", "file": "src/slice/firstNight.js", "kind": "new", "anchor": "节拍时刻来自 m1 draft-firstNightData",
     "change": "导演 FSM + 6 条兜底路径 + 评分 85.3/63.3/68.7/31.5 + 遥测（≤400 行）", "pd": 1.5},
    {"id": "S-08", "file": "src/slice/sliceUi.js + slice.css + index.html", "kind": "new+modify", "anchor": "#brief (index.html); UI.setTop (src/ui.js:146); 4 Hz (src/main.js:2669)",
     "change": "#pulse-hud 并入 #brief + #forecast 条；≤5% HUD 预算；0 新 draw call", "pd": 1.0},
    {"id": "S-09", "file": "src/slice/sliceUi.js", "kind": "modify", "anchor": "队列 ≤3、SIX-102 翻页、K1 预演卡",
     "change": "电台队列 ≤3 + SIX-102 翻页 + K1 预演卡（只记遥测）", "pd": 0.5},
    {"id": "S-10", "file": "src/ui/shell.js + src/slice/*", "kind": "modify", "anchor": "shell.open / 切片入口卡；?slice=night01",
     "change": "赛道页入口卡、暂停、报告页（不加第 12 个主菜单按钮）", "pd": 0.5},
    {"id": "S-11", "file": "src/main.js", "kind": "modify", "anchor": "imports:1-47; boot():303; update(dt):2090; beginTrial():609; updatePatrol():690; storeRun():524; restoreRun():536; weatherLabel():1192; updateNav():1447; __RSB:2891",
     "change": "7 个切片挂钩：startSlice()、update(dt) 内 step、救援呼叫钩子、存档隔离守卫、天气/预报标签、__RSB.slice（dev-only）；main.js 净增 ≤20 行", "pd": 1.0},
    {"id": "S-12", "file": "src/main.js", "kind": "modify", "anchor": "onGridComplete():1136; fieldService():766; storeRun():524",
     "change": "切片守卫：campaignActive=false、不弹「全区复电」toast、4 个战役存档键进入前后逐字节相等", "pd": 0.5},
    {"id": "S-13", "file": "src/slice/firstNight.js", "kind": "new", "anchor": "localStorage 键 rsb.slice.night01.v1",
     "change": "只存 best/重开；损坏 JSON 回退；不写 rsb.sol.v2", "pd": 0.25},
    {"id": "S-14", "file": "src/slice/firstNightData.js + src/i18n.js", "kind": "modify", "anchor": "所有字符串 [zh,en]",
     "change": "中英文案校对，EN ≤2 行", "pd": 0.25},
    {"id": "S-15", "file": "tools/sol/slice.mjs", "kind": "new", "anchor": "CDP 固定步进，~260 行；__RSB.slice dev 钩子",
     "change": "A1–A17 自动 15 分钟运行、exit 0、8 张关键帧、<90 s 墙钟", "pd": 1.5},
    {"id": "S-16", "file": "tools/sol/slice.mjs + src/slice/firstNight.js", "kind": "new", "anchor": "__RSB.slice() + 遥测导出",
     "change": "盲测遥测 JSON + 协议（阈值预注册）", "pd": 0.5},
    {"id": "S-17", "file": "tools/sol/slice.mjs / perf harness", "kind": "modify", "anchor": "cdp-frame-cost / sol/perf 方法",
     "change": "1080p hi/std 性能：std ≥55 fps、hi ≥60 fps、p95 ≤25 ms、draw +≤2、DOM +<40、内存 +≤5%", "pd": 0.25},
]
G0A_PD = round(sum(x["pd"] for x in G0A_CHANGES), 2)
G0A_NOT_CHANGED = [
    "src/fx/post.js（6-pass 链不动）", "src/fx/particles.js", "src/world/terrain.js",
    "src/world/props.js", "src/world/sky.js", "src/world/environment.js", "src/vehicle/physics.js",
    "src/camera/chase.js", "src/ui/garage.js", "渲染器选项（main.js:51）",
]

# --------------------------------------------------------------------------- WP-09 plan
WP09 = {
    "id": "WP-09", "name": "3 km² 流式/渲染 spike", "scale": "XL", "person_days": 25,
    "source": "docs/GDD/15-risk-gates-redteam.md:718（15–25 pd，DoD：能/不能/代价；RTX 3060 1080p hi 60 fps、冷启 ≤10 s、内存 ≤2 GB）",
    "hypothesis": "Three.js r169 WebGL2 + Electron 45 配 m13 World Kernel 能否承载 3 km²（R=977 m）多城区世界：RTX 3060 级 GPU 1080p hi ≥60 fps、冷启 ≤10 s、进程内存 ≤2 GB、busy draw ≤1,200（设计 ≤600）、visible tris ≤1.6 M、p99 ≤22 ms、热启 ≤3 s。",
    "scope_in": [
        "一次性 bench 地图：3 km²（R=977 m），3 级 LOD chunk 地形（128/256/512 m），6 个占位城区，240 栋实例化建筑，环线 + 2 条大道，24 辆实例化车流，40 个 NPC 替身，2 次沙暴过境",
        "最小 kernel：ChunkManager + terrainChunks + terrainWorker + chunk 图集合批 + InstancedMesh 注册表 + SolidIndex/FloorIndex 空间哈希",
        "benchmark 工具：12 个固定机位 × 3 档（std/hi/ultra）× 3 台机器；钉太阳；固定 buffer；冷/热启；60 s 驾驶 p99；60 min soak",
    ],
    "scope_out": ["CSM / 4K 阴影", "KTX2/meshopt 管线（只做可选 stub）", "存档 v3 envelope", "玩法/内容/音频", "超出 1D 跟随模型的车流 AI"],
    "phases": [
        {"id": "P0", "name": "bench 工具 + 同机重录 1.4 基线", "pd": 2, "dep": "WP-08", "dod": "cdp-kernel-bench.mjs 跑 12 机位 × 3 档；1.4 基线日志归档"},
        {"id": "P1", "name": "ChunkManager + 3 级地形 chunk + Worker + ChunkMap surfaceAt + 6 m 裙边", "pd": 5, "dep": "P0", "dod": "首帧只等 9 块 LOD0（131,769 verts）；≤64 chunk / ≤500k verts；__RSB.ground 8 个接缝点 ≤0.02 m"},
        {"id": "P2", "name": "chunk 级图集合批 + 240 栋建筑/道具 InstancedMesh 注册表", "pd": 4, "dep": "P1", "dod": "12 机位最忙 draw ≤600 设计 / ≤1,200 硬上限；visible tris ≤1.6 M"},
        {"id": "P3", "name": "SolidIndex / FloorIndex 空间哈希 + physics/chase/nearSolids/gapFrom 接线", "pd": 2, "dep": "P1", "dod": "20k 随机查询 == 暴力扫描；offline-world --selfcheck 0 差异；物理 ≤0.5 ms；tour PASS"},
        {"id": "P4", "name": "bench 地图内容密度（6 城区、240 楼、24 车流、40 NPC）走 chunk manifest", "pd": 4, "dep": "P1,P2", "dod": "3 km² 可达；每 chunk manifest 确定性；车流/NPC ≤ 6 draw"},
        {"id": "P5", "name": "测量：冷/热启、60 s 驾驶 p99、60 min soak、RSS/heap/VRAM、draw/tris/verts", "pd": 3, "dep": "P2,P3,P4", "dod": "3 机 × 12 机位 × 3 档读数表归档 tools/logs/kernel-bench-*.log"},
        {"id": "P6", "name": "分析、成本/收益、引擎路线决策报告", "pd": 2, "dep": "P5", "dod": "pass/fail 矩阵 + 路线 A/B/C 建议；预算常数冻结给 G2"},
    ],
    "buffer_pd": 3,
    "person_days_sum": 2 + 5 + 4 + 2 + 4 + 3 + 2 + 3,
    "team": "2 名引擎程序 × 3 周（30 容量人日覆盖 25 pd 含缓冲）+ 0.5 QA 跑 P5",
    "thresholds_hard": {
        "rtx3060_1080p_hi_fps_min": 60, "cold_start_s_max": 10, "process_memory_gb_max": 2.0,
        "soak_minutes": 60, "busy_draw_max": 1200, "busy_draw_design": 600,
        "visible_tris_gate": 1_600_000, "visible_tris_absolute_ceiling": 2_000_000,
        "resident_chunks_max": 64, "resident_verts_max": 500_000,
        "p99_frame_ms_max": 22, "single_frame_over_50ms": 0, "hot_start_s_max": 3,
        "ground_seam_error_m_max": 0.02, "worker_chunk_build_ms_max": 400,
    },
    "decision_matrix": [
        {"route": "A-green", "condition": "全部硬阈值通过", "action": "保留 Three.js/WebGL2 + World Kernel；G2 可进入 P3A 3 km²（或按范围选择 2AA 1.5 km²）；冻结预算常数"},
        {"route": "A-yellow", "condition": "合批完成后 1–2 项指标超线 ≤1.2×", "action": "缩世界：2.5 km² 或密度 −30%，或采用 2AA 3 城区 ≤1.5 km²（m16 §7）；P5 重跑一次"},
        {"route": "B-red", "condition": "核心指标（fps 或 draw）超线 >1.2× 且 draw ≤1,200 已达成", "action": "评估 Three r169 WebGPURenderer 移植（25–40 pd + 视觉重验；21 处 ShaderMaterial + 9 处 onBeforeCompile 需改 TSL）"},
        {"route": "C-red", "condition": "核心指标超线 >1.2× 且瓶颈在 GPU 填充/逻辑，WebGPU 收益不足", "action": "只有立项 2–3 年全量 3A 制作才换引擎（4–8 人月）；否则停在 2AA ≤1.5 km²"},
    ],
    "deliverables": ["tools/cdp-kernel-bench.mjs", "spike 分支 src/world/kernel/*（不合并进 main）", "tools/logs/kernel-bench-<date>.log", "docs/kernel-spike.md（决策报告，3 机 × 12 机位 × 3 档表）", "更新 budgets_3a.json 的 draw/tri 常数"],
    "risks": [
        "接缝裂缝 / surfaceAt 不一致 → 6 m 裙边 + __RSB.ground 8 点 ≤0.02 m 闸门",
        "Worker 卡顿 / 帧尖刺 → 每帧 ≤1 上传、≤2 ms 上传、≤4 ms 构建预算、优先级 d²−k·dot(v,dir)",
        "图集 UV 重写破坏材质观感 → 保留 noMerge/透明白名单；12 机位 A/B 对照",
        "benchmark 噪声（太阳漂移使 shadow draw 1,213→437）→ 钉太阳 el=18°、同 buffer、同机位、3 轮交错",
        "参考机不可用 → P0 之前预订 3 台机器；每条日志带 GPU 字符串 + 频率",
    ],
}


# --------------------------------------------------------------------------- gates
def gates_block(calib, audit, kernel_sims):
    return {
        "slice_g0a": {
            "source": "docs/GDD/GATES.md G0 + SLICE-PLAN.md §8.1 + 16-slice-15min.md S-17",
            "busy_draw_max": 1400, "visible_tris_max": 1_600_000,
            "fps_std_irisxe_min": 55, "fps_hi_rtx3060_min": 60, "p99_ms_max": 50,
            "draw_increment_max": 2, "dom_nodes_increment_max": 40, "memory_increment_pct_max": 5,
            "baseline_1_4_hi_draws_budgeted": calib["budgeted"]["draws"],
            "baseline_1_4_hi_fps": calib["budgeted"]["fps"],
        },
        "world_kernel_1_0": {
            "source": "docs/GDD/15-risk-gates-redteam.md:832 + 06-world-map.md:385-393 + 12-art-pipeline.md",
            "busy_draw_design": 600, "busy_draw_hard": 1200,
            "visible_tris_design": 1_000_000, "visible_tris_gate": 1_600_000,
            "visible_tris_absolute_ceiling": 2_000_000,
            "resident_chunks_max": 64, "resident_verts_max": 500_000,
            "p99_frame_ms_max": 22, "no_frame_over_50ms": True,
            "hot_start_s_max": 3, "cold_start_s_max": 10,
            "process_memory_mb_max": 2000, "js_heap_mb_max": 400, "vram_mb_max": 1200,
            "dist_mb_max": 600, "unique_material_names_max": 80, "texture_pages_max": 40,
            "kernel_sim_hard_caps_pass": all(
                s["chunks"]["max"] <= 64 and s["verts"]["max"] <= 500_000 and s["tris"]["max"] <= 1_600_000
                for s in kernel_sims.values()),
            "kernel_sim_design_tris_pass": all(s["tris"]["max"] <= 1_000_000 for s in kernel_sims.values()),
        },
        "m14_per_tier": {
            "std": {"total_draws": 1100, "shadow_draws": 250, "tris_m": 1.0, "fps_min": 50},
            "hi": {"total_draws": 1900, "shadow_draws": 450, "tris_m": 2.0, "fps_min": 60},
            "ultra": {"total_draws": 2600, "shadow_draws": 650, "tris_m": 3.2, "fps_min": 60},
            "source": "docs/GDD-refs/m14/budgets_3a.json per_frame_budget",
            "conflict": "m14 hi=1,900 draw 超出 m13 硬上限 1,200 达 1.58×；按 4.2–5.9 µs/draw 单提交就要 8.0–11.2 ms（标定机上约 50–52 fps）。",
            "ruling": "硬门保持 1,200 总 draw（hi，1080p）与 1.6 M 可见三角；m14 的 1,900/2.0 M 作为「ultra/美术愿望上限」，只有 G2 的 12 机位 benchmark 在目标硬件上证明 ≥60 fps 才允许；std 1,100 ≤1,200 直接接受。",
        },
        "wp09_to_g2": "G2-4 硬门（docs/GDD/GATES.md:41）：3 km² 原型 RTX 3060 级 1080p hi ≥60 fps、冷启 ≤10 s、内存 ≤2 GB、60 min soak；m13 追加 draw ≤1,200、tris ≤1.6 M、p99 ≤22 ms、热启 ≤3 s。",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "budget-golden.json"))
    ap.add_argument("--check", action="store_true", help="compare with existing budget-golden.json")
    a = ap.parse_args()
    audit = load_audit()
    audit_sha = hashlib.sha256((HERE / "audit.json").read_bytes()).hexdigest()

    terrain = terrain_current()
    calib = calib_numbers(audit)

    areas = [
        {"label": "1.4.0 disc (r=240)", "area_km2": round(math.pi * 240 ** 2 / 1e6, 6), "radius_m": 240},
        {"label": "2AA 3 districts", "area_km2": 1.5, "radius_m": round(math.sqrt(1.5e6 / math.pi), 1)},
        {"label": "WP-09 spike", "area_km2": 3.0, "radius_m": round(math.sqrt(3.0e6 / math.pi), 1)},
        {"label": "2AA scaled (m16)", "area_km2": 3.02, "radius_m": round(math.sqrt(3.02e6 / math.pi), 1)},
        {"label": "m12 3A world", "area_km2": 4.083, "radius_m": 1140.0},
        {"label": "3–5 km² upper", "area_km2": 5.0, "radius_m": round(math.sqrt(5.0e6 / math.pi), 1)},
    ]

    uniform = []
    cur_area = round(math.pi * 240 ** 2 / 1e6, 6)
    for x in areas:
        u = uniform_terrain(x["area_km2"])
        u["label"] = x["label"]
        u["ratio_verts_vs_current"] = round(u["verts"] / terrain["verts"], 2)
        uniform.append(u)

    sim_radii = {"1.5": 691.0, "3.0": 977.2, "3.02": 980.4, "4.083": 1140.0, "5.0": 1261.6}
    sims = {}
    for k, R in sim_radii.items():
        s = kernel_stats(0, 0, R)
        s["height_bytes_at_worst"] = height_bytes_worst(s)
        s["gpu_bytes_u16_at_worst"] = (
            s["worst"]["lod_counts"][0] * LODS[0]["gpu_bytes_u16_per_chunk"] +
            s["worst"]["lod_counts"][1] * LODS[1]["gpu_bytes_u16_per_chunk"] +
            s["worst"]["lod_counts"][2] * LODS[2]["gpu_bytes_u16_per_chunk"])
        s["gpu_mb_u16_at_worst"] = round(s["gpu_bytes_u16_at_worst"] / 1e6, 2)
        s["caps_pass"] = (s["chunks"]["max"] <= 64 and s["verts"]["max"] <= 500_000
                          and s["tris"]["max"] <= 1_600_000)
        sims[k] = s

    nominal = nominal_claim()
    s4083 = sims["4.083"]
    nominal["reconciliation"] = {
        "sim_4p083_chunks_p50": s4083["chunks"]["p50"], "sim_4p083_chunks_max": s4083["chunks"]["max"],
        "sim_4p083_verts_p50": s4083["verts"]["p50"], "sim_4p083_verts_max": s4083["verts"]["max"],
        "sim_4p083_tris_p50": s4083["tris"]["p50"], "sim_4p083_tris_max": s4083["tris"]["max"],
        "sim_4p083_origin_lod_counts": s4083["origin"]["lod_counts"],
        "verdict": (
            "m12's '~360k verts / ~700k tris / ~35 draw' sits inside the simulated envelope "
            f"(p50 {s4083['chunks']['p50']} chunks / {s4083['verts']['p50']} verts / {s4083['tris']['p50']} tris → "
            f"max {s4083['chunks']['max']} chunks / {s4083['verts']['max']} verts / {s4083['tris']['max']} tris at 4.083 km²; "
            "origin (256 m grid corner) is the worst legal spot: 16 LOD0 + 12 LOD1 + 20 LOD2). "
            "Hard caps ≤64 chunks / ≤500k verts / gate ≤1.6M tris (absolute 2.0M) hold at every radius up to 5 km² "
            "when the LOD2 1400 m ring is enforced. Nominal '9/12/14' is a mid-envelope estimate, not the worst case; "
            "the 9 LOD0 figure holds only away from 256 m chunk corners."),
    }

    first_frame = {
        "lod0_3x3_chunks": 9, "lod0_3x3_verts": 9 * V[0], "lod0_3x3_tris": 9 * T[0],
        "current_terrain_verts": terrain["verts"],
        "ratio_vs_current": round(9 * V[0] / terrain["verts"], 4),
        "note": "docs/GDD/06-world-map.md:345 — first playable waits only for LOD0 3×3 = 131,769 verts (same order as today 133,225)",
    }

    model = {
        "meta": {
            "tool": "budget_model.py", "audit_sha256": audit_sha,
            "deterministic": True, "no_node": True,
            "repo_version": audit["versions"]["package"]["version"],
            "three_revision": audit["versions"]["three_revision"],
        },
        "constants": {
            "terrain": {"size": 570, "seg": 364, "core": 98, "step": 15 / 14,
                        "bytes_per_vertex": BYTES_PER_VERT, "bytes_per_tri_u32": BYTES_PER_TRI_U32,
                        "bytes_per_tri_u16": BYTES_PER_TRI_U16},
            "quality_tiers": audit["render"]["quality_tiers"],
            "kernel": KERNEL,
        },
        "baseline": {
            "area_km2_current": cur_area,
            "terrain": terrain,
            "census": audit["logs"]["census"]["stats"],
            "census_rows": audit["logs"]["census"]["rows"],
            "calibration": calib,
            "assets": {
                "root_loaded": audit["assets"]["root_loaded"],
                "root_unloaded": audit["assets"]["root_unloaded"],
                "kenney": audit["assets"]["kenney"],
                "m14_cross_check": audit["assets"]["m14_cross_check"],
                "top_tris": audit["assets"]["top_tris"],
                "top_raw_rgba": audit["assets"]["top_raw_rgba"],
            },
            "physics": audit["physics"],
        },
        "scale_curves": {
            "areas": areas,
            "uniform_terrain": uniform,
            "draw_extrapolation": draw_extrapolation(calib, audit),
            "collision_extrapolation": collision_model(audit, calib),
        },
        "kernel": {
            "lods": LODS,
            "rules": {
                "quadtree": "LOD2 512 m chunk splits into 4 LOD1 when centre-to-player ≤ 448 m; a LOD1 chunk splits into 4 LOD0 when centre-to-player ≤ 192 m; only chunks whose AABB intersects the world disc exist",
                "cell_m": {"lod0": LODS[0]["cell_m"], "lod1": LODS[1]["cell_m"], "lod2": LODS[2]["cell_m"]},
                "cell_note": ("m12 quotes 1.0714/2.1429/8.5714 m cells from the legacy 15/14 step. Exact 128/256/512 m chunks "
                              "that tile the 256 m content chunks require 128/120=1.066667, 256/120=2.133333, 512/60=8.533333 m: "
                              "0.44% finer than legacy, so physics fidelity does not regress. Keep 120/120/60 cells so the vertex "
                              "counts cited in GDD (14,641 / 14,641 / 3,721) stay exact."),
                "surface_at": "surfaceAt reads resident chunk surface Float32Array (O(1)); fallback heightAt when not resident; wheels always inside LOD0",
                "skirt_m": 6, "prefetch_lead_m": 150, "warp_clear_queue": True,
                "state_machine": "unloaded→queued→building(worker)→ready→resident≤1 upload/frame→evicted (LRU / outside desired+1 ring)",
            },
            "simulation": sims,
            "nominal_claim": nominal,
            "first_frame": first_frame,
            "height_bytes_per_chunk": {str(l["lod"]): l["height_bytes_per_chunk"] for l in LODS},
        },
        "budget": {
            "draw_bottom_up": draw_bottom_up(),
            "frame_time_60fps": frame_budget(calib),
            "vram": vram_model(audit),
            "memory": memory_budget(),
            "load": load_model(audit, terrain),
            "gates": gates_block(calib, audit, sims),
            "capabilities": {
                "shader_material_sites": audit["render"]["shaders"]["new_shader_material_count"],
                "shader_material_files": audit["render"]["shaders"]["new_shader_material_files"],
                "onbeforecompile_sites": audit["render"]["shaders"]["onbeforecompile_count"],
                "onbeforecompile_files": audit["render"]["shaders"]["onbeforecompile_files"],
                "files_with_either": len(audit["render"]["shaders"]["files_with_either"]),
                "webgpu_note": "three.js manual: ShaderMaterial/RawShaderMaterial/onBeforeCompile are not supported by WebGPURenderer; porting to node materials/TSL required (verified at threejs.org/manual/pages/webgpurenderer).",
            },
        },
        "g0a_change_set": {"items": G0A_CHANGES, "person_days_total": G0A_PD, "not_changed": G0A_NOT_CHANGED},
        "wp09_plan": WP09,
    }

    txt = json.dumps(model, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if a.check:
        cur = Path(a.out).read_text(encoding="utf-8") if Path(a.out).exists() else ""
        if cur != txt:
            print("BUDGET_CHECK FAIL: budget-golden.json differs from fresh model")
            return 1
        print("BUDGET_CHECK OK: budget-golden.json reproduced byte-for-byte")
        return 0
    Path(a.out).write_text(txt, encoding="utf-8")

    print("terrain current:", terrain["verts"], "verts", terrain["tris"], "tris",
          "regrade", terrain["regrade_verts_r140"], "gpu_mb", terrain["gpu_mb"])
    print("calib us/draw:", calib["us_per_draw"], "fit b_us:", calib["linear_fit"]["b_us_per_draw"], "r2", calib["linear_fit"]["r2"])
    for k, s in sims.items():
        print(f"kernel {k} km2: chunks p50 {s['chunks']['p50']} max {s['chunks']['max']} | "
              f"verts p50 {s['verts']['p50']} max {s['verts']['max']} | tris p50 {s['tris']['p50']} max {s['tris']['max']} | caps {s['caps_pass']}")
    print("nominal:", nominal["chunks"], nominal["verts"], nominal["tris"])
    print("gpu mb worst 4.083:", s4083["gpu_mb_u16_at_worst"], "height MB:", round(s4083["height_bytes_at_worst"] / 1e6, 2))
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
