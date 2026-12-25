#!/usr/bin/env python3
"""write_perf_budget.py — compose out/PERF-BUDGET.md from the static budget model +
audits/perf_measured.json / .md (produced by scripts/collect_perf.py)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.dirname(HERE)
OUT = os.path.join(HOME, "out", "PERF-BUDGET.md")

def main():
    pm = json.load(open(os.path.join(HOME, "audits", "perf_measured.json"), encoding="utf8"))
    mmd = open(os.path.join(HOME, "audits", "perf_measured.md"), encoding="utf8").read().strip()
    s = pm["summary"]
    L = []; A = L.append
    A("# PERF-BUDGET — RED STARBASE Round 7「霓虹余晖」巨城 (m16)")
    A("")
    A("Scope: 9 new Blender GLBs (m1–m9), the m15 standard placement (98 instances), the 6 JS modules (m10–m15) and the")
    A("post-processing additions (m12). Budgets from the Round 7 brief: **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / ≤12 mats")
    A("(brief rule 7: ≤10) / ≤1024 px / ≤6 MB tex per GLB**; per frame **≤80 new draw calls** and **≤320 k always-resident triangles**.")
    A("")
    A("Refresh: `python3 .ultramath/smy2g33zh/m16/scripts/collect_perf.py && python3 .ultramath/smy2g33zh/m16/scripts/write_perf_budget.py`")
    A("(re-measures whatever exists in `../m*/out/`, deterministic, no timestamps).")
    A("")
    A("## 1. Per-GLB budget gate (rules 5 / 7 / 8)")
    A("")
    A("| limit | value | enforced by |")
    A("|---|---|---|")
    A("| triangles | ≤ 25 000 | `docs/GDD-refs/m14/art_budget_check.py` (prop_kit) + `out/verify_round7.py` |")
    A("| vertices | ≤ 30 000 | same |")
    A("| file size | ≤ 3 072 KB | same |")
    A("| materials | ≤ 12 (art_budget) / **≤ 10 (brief rule 7)** | `verify_round7.py` palette check |")
    A("| texture resolution / memory | ≤ 1024 px, ≤ 6 MB raw RGBA | art_budget |")
    A("| material names | ⊆ shared palette (13 names) | `verify_round7.py` |")
    A("| `mega_ads` | only `mega_holo_ads` (m6) and `mega_airships` (m7) | `verify_round7.py` |")
    A("| open sheets | none, except `mega_ads` / `mega_windows` (rule 8) | `verify_round7.py` boundary-edge audit (= `audit_double_sided.mjs` RSB_SHEET=0 rule) |")
    A("")
    A("## 2. Scene assembly & per-asset allocation (m15 standard plan, 98 instances)")
    A("")
    A("Instance counts from `out/megacity_plan.json` (aligned to `megacity.js` DEFAULT_PLAN): 7 giant placements (spire, arcology_a ×2,")
    A("arcology_b, gate, refinery, skyline ring), 38 maglev spans + 19 pylons + 2 stations, 28 holo-ad props, 4 airships.")
    A("The 25 k per-GLB ceiling is a *kit* ceiling; the frame budget depends on `tris_per_node × instances`. Allocation that fits 320 k:")
    A("")
    A("| asset | node (plan instances) | tri allocation / node | scene tris | notes |")
    A("|---|---|---:|---:|---|")
    alloc = [
        ("mega_spire", "whole GLB (×1)", 25000, 25000, "single placement; tether segments thin"),
        ("mega_arcology_a", "whole GLB (×2, 2nd s=0.72)", 25000, 50000, "same geometry reused twice"),
        ("mega_arcology_b", "whole GLB (×1)", 25000, 25000, "single placement"),
        ("mega_skyline", "whole GLB ring (×1)", 25000, 25000, "33 nodes; merged into material batches by m15"),
        ("mega_gate", "whole GLB (×1)", 25000, 25000, "ring 64×16 segments is the bulk"),
        ("mega_refinery", "whole GLB (×1)", 25000, 25000, "stacks / cooling towers / pipe racks"),
        ("mega_maglev", "maglev_span (×38)", 600, 22800, "InstancedMesh per material of the node"),
        ("mega_maglev", "maglev_pylon (×19)", 400, 7600, "InstancedMesh per material of the node"),
        ("mega_maglev", "maglev_station (×2)", 4800, 9600, "baked into the static batch"),
        ("mega_holo_ads", "billboard_a (×6)", 2200, 13200, "mega_ads screen is 2 tris; truss is the cost"),
        ("mega_holo_ads", "billboard_b (×4)", 1500, 6000, ""),
        ("mega_holo_ads", "billboard_c (×2)", 1800, 3600, ""),
        ("mega_holo_ads", "neon_arch (×4)", 1200, 4800, ""),
        ("mega_holo_ads", "light_pylon (×12)", 700, 8400, ""),
        ("mega_airships", "airship_a (×2)", 5000, 10000, "InstancedMesh per material"),
        ("mega_airships", "airship_b (×2)", 3500, 7000, "InstancedMesh per material"),
        ("mega_airships", "flyer_a / flyer_b (not placed by m15)", 1200, 0, "only if instanced later: flyer_a ≤400 tris"),
    ]
    tot = sum(a[3] for a in alloc)
    for a in alloc: A("| %s | %s | %d | %d | %s |" % a)
    A("| **subtotal static** | | | **%d** | |" % tot)
    A("| neon_life (m13) | traffic ≤6 draws / anchors ≤2 / beams ≤3 | ≤30 000 | 30000 | spec ceiling |")
    A("| neon_weather (m14) | rain ≤2 draws + embers + fog cards | ≤6 000 | 6000 | spec ceiling |")
    A("| sky dome / planet / ring (m10) | inside the existing sky mesh | ≤4 000 | 4000 | 1–3 draws |")
    A("| **round-7 resident total** | | | **%d** | budget 320 000 → %s |" % (tot + 40000, "OK" if tot + 40000 <= 320000 else "OVER"))
    A("")
    A("> m15 **bakes all static content into one mesh per material signature** (`mega_static:*`). Frustum culling therefore does")
    A("> not drop individual towers/spans from the static batch: the per-frame vertex load is the resident triangle count above")
    A("> (the GPU clips off-screen primitives after vertex shading). That is why the resident ≤320 k line is the one to watch.")
    A("")
    A("### Draw-call model — m15 `megacity.js` (actual strategy)")
    A("")
    A("| source | draws | how |")
    A("|---|---:|---|")
    A("| static batch (landmarks ×7 + 28 holo-ad props + 2 stations) | = #distinct material signatures (≈ 13 palette + 1 per windowed GLB for `mega_windows` + 1 per `mega_ads` GLB → **≈ 16–22**) | one merged `Mesh` per signature (`materialSignature()` in megacity.js) |")
    A("| maglev_span ×38 | = #materials of the span node (≈ 3–6) | `InstancedMesh` per material of the node |")
    A("| maglev_pylon ×19 | = #materials of the pylon node (≈ 2–4) | `InstancedMesh` |")
    A("| airship_a ×2 + airship_b ×2 | = #materials of airship_a + #materials of airship_b (≈ 5–10) | `InstancedMesh` per type, matrices rewritten in update() |")
    A("| **megacity total** | **≈ 26–42** | budget 80 → headroom ≈ 38–54 for m13 (≤12) + m14 (≤6) + sky (≤3) |")
    A("")
    A("If the integrator ever loses the static merge (e.g. clones each piece), the cloned count in §3 is the fallback number —")
    A("it is 3–6× larger. `stats.draws` / `stats.drawsByGroup` from `createMegacity()` report the live number at runtime.")
    A("")
    A("## 3. Measured snapshot (auto-generated — re-run collect_perf.py to refresh)")
    A("")
    A(mmd)
    A("")
    A("**Status vs budgets:** measured %d/9 · resident tris **%d** / 320 000 → **%s** · m15 draw model **%d** / 80 → **%s** · cloned fallback **%d**." % (
        s["measured_assets"], s["resident_tris_all_loaded"], "OK" if s["tris_ok_resident"] else "OVER",
        s["draws_m15_total"], "OK" if s["draws_ok"] else "OVER", s["draws_if_all_cloned"]))
    if s["pending_assets"]:
        A("Pending GLBs (not yet in `../m*/out/`): %s — measured numbers only cover what exists." % ", ".join(s["pending_assets"]))
    A("")
    # measured over-allocation among repeated kit nodes
    reps = [r for r in pm["scene_rows"] if r.get("tris") and r["instances"] > 1]
    reps.sort(key=lambda r: -r["tris_scene"])
    if reps:
        A("### Measured kit repeats vs the §2 allocation (the levers if resident tris must come down)")
        A("")
        A("| asset | node | tris/node | n | scene tris | §2 alloc/node → scene | excess |")
        A("|---|---|---:|---:|---:|---:|---:|")
        ALLOC_NODE = {("mega_maglev", "maglev_span"): 600, ("mega_maglev", "maglev_pylon"): 400,
                      ("mega_maglev", "maglev_station"): 4800, ("mega_holo_ads", "billboard_a"): 2200,
                      ("mega_holo_ads", "billboard_b"): 1500, ("mega_holo_ads", "billboard_c"): 1800,
                      ("mega_holo_ads", "neon_arch"): 1200, ("mega_holo_ads", "light_pylon"): 700,
                      ("mega_airships", "airship_a"): 5000, ("mega_airships", "airship_b"): 3500}
        exc_tot = 0
        for r in reps:
            al = ALLOC_NODE.get((r["asset"], r["node"]))
            if al is None: continue
            al_scene = al * r["instances"]; exc = r["tris_scene"] - al_scene
            exc_tot += max(0, exc)
            if exc > 0:
                A("| %s | %s | %d | %d | %d | %d → %d | +%d |" % (r["asset"], r["node"], r["tris"], r["instances"],
                                                                  r["tris_scene"], al, al_scene, exc))
        A("")
        res = s["resident_tris_all_loaded"]
        if s["pending_assets"]:
            proj = res + 50000 * 0 + 25000 * 2 if "mega_arcology_a" in s["pending_assets"] else res + 25000
            A("Kit repeats are **+%d tris** over the §2 allocation. Projection with the pending GLB(s) (%s) at the 25 k cap: resident ≈ **%d**." % (
                exc_tot, ", ".join(s["pending_assets"]), proj)); res = proj
        if res > 320000:
            over = res - 320000
            A("**Resident %d vs 320 000: OVER by %d tris (%.1f%%).** Single-lever fixes (any one clears it; measured nodes):" % (
                res, over, 100.0 * over / 320000))
            A("")
            cands = []
            for r in reps:
                need_per_node = r["tris"] - -(-over // r["instances"])   # ceil(over / n)
                drop_n = -(-over // r["tris"])
                if need_per_node >= 0.55 * r["tris"] and drop_n <= 2:
                    cands.append((r["asset"], r["node"], r["tris"], r["instances"], need_per_node, drop_n))
            if cands:
                for a_, n_, t_, n_i, tgt, drop_n in cands[:6]:
                    A("- `%s.%s`: %d tris/node × %d → trim to **≤ %d** tris/node, or drop %d instance%s" % (
                        a_, n_, t_, n_i, tgt, drop_n, "s" if drop_n > 1 else ""))
                A("")
            A("Simplest path: createMegacity(scene,{quality:'std'}) — m15 `QUALITY_STD` trims skyline non-hero towers, "
              "4 light pylons, 2 billboard_b and airship_b; measured estimate below (§6).")
        else:
            A("Kit repeats are **+%d tris** over the §2 allocation, but the measured resident total **%d** is under the 320 000 budget by %d." % (
                exc_tot, res, 320000 - res))
        A("")
    A("## 4. VRAM estimate (GPU, 1920×1080)")
    A("")
    A("| item | estimate | notes |")
    A("|---|---:|---|")
    A("| GLB bytes (measured) | %.1f MB | geometry + indices + UV + embedded images |" % s["vram_glb_mb"])
    A("| textures uncompressed RGBA + mips (measured) | %.1f MB | 1024² RGBA = 4 MB → 5.33 MB with mips |" % s["vram_tex_mb"])
    A("| ceiling if all 9 GLBs ship one 1024² texture | 48 MB | 9 × 5.33 MB; m5/m6/m7/m8/m9 at least one each |")
    A("| post: anamorphic bright + ping-pong blur @ half-res RGBA16F | 12.4 MB | 960×540×8 B × 3 targets |")
    A("| post: radial CA / scanline / grain | 0 MB | folded into the existing final pass (uCyberCA, procedural) |")
    A("| neon_weather | < 1 MB | instanced drops + points, no textures |")
    A("| neon_life | < 2 MB | instanced / points buffers (≤320 cars, anchors, ≤10 cones) |")
    A("| **Round-7 GPU memory** | **≈ %.0f MB measured / ≤ 78 MB worst case** | existing scene unchanged |" % (s["vram_glb_mb"] + s["vram_tex_mb"] + 14.0))
    A("")
    A("CPU side: 9 GLB parses at boot (≤ 27 MB), `Promise.all` with per-asset try/catch in m15 — a missing/corrupt file lands in")
    A("`missing[]` instead of throwing; `loadModel` results are merged once at creation (static batch build ≈ few ms for ≤250 k tris).")
    A("")
    A("## 5. Post-processing cost (m12)")
    A("")
    A("| pass | resolution | passes | relative fill |")
    A("|---|---|---:|---|")
    A("| anamorphic threshold + downsample | 1/2 (960×540) | 1 | 0.25× |")
    A("| horizontal blur ping-pong | 1/2 | 4 (std) / 6 (hi) / 8 (ultra) | 1.0–2.0× fullscreen equivalent |")
    A("| composite streak into final | full | 0 extra | folded into final |")
    A("| teal-magenta split grade + radial CA + scanline/noise | full | folded | +~10 ALU in final shader |")
    A("| **added fill** | | | **≈ 1.3–2.3 fullscreen equivalents/frame → ~0.4–0.9 ms on a mid-range GPU at 1080p** |")
    A("")
    A("Night bloom multiplier suggestion for `src/main.js` (main overwrites the bloom params every frame, so m12 cannot set it):")
    A("`bloom.strength = QUALITIES[q].bloomStrength * (1 + 0.30 * uNight)` → std 0.40→0.52, hi 0.48→0.62, ultra 0.55→0.72 at full night.")
    A("Keep `bloom.threshold` / `bloom.radius` unchanged; do **not** touch `toneMappingExposure`.")
    A("")
    A("## 6. std / hi / ultra degradation advice")
    A("")
    A("| lever | std | hi | ultra | where |")
    A("|---|---|---|---|---|")
    A("| neon_life density (m13 — **not delivered**, abandoned) | – | – | – | would have been ≤12 draws / ≤30k tris |")
    A("| neon_weather density | 0.55 (rain ≈ 900, embers ≈ 180) | 0.80 (≈ 1500 / 320) | 1.00 (2400 / 520) | `createNeonWeather(scene,{density})` m14 |")
    A("| anamorphic taps | 4 | 6 | 8 | m12 uniform |")
    A("| uCyberCA (night radial split) | 0.0008 | 0.0014 | 0.0020 | m12, 0 by day |")
    A("| bloom night multiplier (main.js suggestion) | ×1.15 | ×1.25 | ×1.35 | main.js |")
    A("| quality tier | **m15 `opts.quality='std'`** (implemented: `QUALITY_STD` in megacity.js): skyline towerStride 2 on non-hero towers, light_pylon 8/12, billboard_b 2/4, airships airship_a only (drops airship_b's 10 draws) | default plan | default plan | `createMegacity(scene,{quality})` |")
    A("| airships | keep 4 while ≤2 material draws each (instanced) | 4 | 4 | m15 plan |")
    A("| light_pylon | 12 (cheap: merged static) | 12 | 12 | — |")
    A("| billboard_a/b/c, neon_arch | all (carry the 2077 look) | all | all | — |")
    A("| maglev spans / pylons | all 38 / 19 (instanced, ~5–10 draws) | all | all | never cut: it is the ring silhouette |")
    A("| flyers | 0 | 0–12 | 0–24 | only if m15 adds them; flyer_a ≤400 tris, 1 instanced draw |")
    A("| shadow casters | 0 | 0 | 0 | m15 sets castShadow=false; emissive neon needs no shadow map |")
    A("")
    # std tier estimate from the measured scene rows
    try:
        plan = json.load(open(os.path.join(HOME, "out", "megacity_plan.json"), encoding="utf8"))
        rows = {(r["asset"], r["node"]): r for r in pm["scene_rows"] if r.get("tris")}
        tw = [s_ for s_ in plan["silhouettes"] if s_["id"].startswith("sky_tower_")]
        nonhero = [s_ for s_ in tw if not s_["hero"]]
        sky = rows.get(("mega_skyline", None), {})
        avg = (sky.get("tris", 0) / max(1, len(tw))) if sky else 0
        skip = (len(nonhero) + 1) // 2
        save = []
        save.append(("skyline non-hero towerStride 2 (%d of %d towers)" % (skip, len(tw)), int(skip * avg)))
        if ("mega_holo_ads", "light_pylon") in rows:
            r_ = rows[("mega_holo_ads", "light_pylon")]; save.append(("light_pylon 12 -> 8", 4 * r_["tris"]))
        if ("mega_holo_ads", "billboard_b") in rows:
            r_ = rows[("mega_holo_ads", "billboard_b")]; save.append(("billboard_b 4 -> 2", 2 * r_["tris"]))
        if ("mega_airships", "airship_b") in rows:
            r_ = rows[("mega_airships", "airship_b")]; save.append(("drop airship_b x2", r_["tris_scene"]))
        tot_save = sum(v for _, v in save)
        std_tris = s["resident_tris_all_loaded"] - tot_save
        A("**std tier estimate** (m15 `QUALITY_STD`, measured): resident %d − %d = **%d tris** (%s 320 000) · draws %d − 10 = **%d**; "
          "savings: %s. hi = ultra = default plan." % (
              s["resident_tris_all_loaded"], tot_save, std_tris, "under" if std_tris <= 320000 else "STILL OVER",
              s["draws_m15_total"], s["draws_m15_total"] - 10, "; ".join("%s −%d" % (k, v) for k, v in save)))
        A("")
    except Exception as e:  # noqa: BLE001
        A("(std tier estimate unavailable: %s)" % e)
    A("Cut order if std drops below 60 fps: skyline non-hero towers → anamorphic taps 4→2 → neon_weather embers →")
    A("neon_life density 0.55→0.4. Never cut the six giants, skyline landmarks or maglev rings: they are the requested 宏大 silhouette.")
    A("")
    A("## 7. Risks / open items")
    A("")
    A("- **Resident tris, not draws, is the binding constraint.** m15's bake+merge keeps static draws at ≈ 16–22 and instanced kits at ≈ 10–20; the frame cost is then dominated by resident tris. Kits with repeated nodes (maglev span ×38, light_pylon ×12, billboard_a ×6) can pass the 25 k per-GLB gate while blowing the 320 k scene budget — the §2 allocation is the real cap and §3 shows the measured per-node tris.")
    A("- **Static merge defeats per-node culling**: the merged `mega_static:*` meshes span the whole ring, so all resident static tris are vertex-processed every frame. If the measured resident total exceeds 320 k, reduce node tris (skyline non-hero towers first).")
    A("- **Textures**: every `mega_windows` GLB generates its own 1024² atlas (4 MB → 5.33 MB with mips); 6–7 windowed GLBs ≈ 32–37 MB GPU. Acceptable on desktop; std could downscale `mega_windows` maps to 512² at load.")
    A("- **Draws if merge is bypassed**: cloned fallback in §3. Keep `group.userData.rsbNoMerge = true` (m15 sets it) so the game's own static merge does not re-merge the baked batches.")
    A("- **m15 megacity.js**: the maglev chord formula now uses `2*R*tan(pi/n)` (fixed, verified at megacity.js:587); the ry tangent fix (FIX-6: `ry=-th-pi/2`, currently still `th+pi/2`) and the light_pylon k=4/10 push-out (FIX-7) are documented in `megacity_plan.json` fixes and were still unpatched in the 04:03 source.")
    A("- **neon_life.js (m13)**: direction abandoned — no module delivered. Draws stay at 55 (+neon_weather ≤6 → ≤61/80), tris stay at the resident figure above; the city will lack the traffic light-trails / searchlight cones / anchor beacons unless the coordinator writes them.")
    A("- **Post**: radial CA must stay ≤ 0.002 at night; bloom strength is overwritten by main.js each frame, so the night boost belongs there (one line, §5).")
    A("")
    A("STATUS: %s" % ("MEASURED %d/9" % s["measured_assets"] if s["measured_assets"] < 9 else "COMPLETE"))
    A("")
    with open(OUT, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", OUT, "(%d bytes)" % os.path.getsize(OUT))

if __name__ == "__main__":
    main()
