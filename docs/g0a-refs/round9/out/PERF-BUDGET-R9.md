# PERF-BUDGET-R9 — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 (m15)

Budgets (Round 9 brief): `mega_show_arrays.glb` **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / ≤12 mats (rule ≤10) / ≤1024 px / ≤6 MB tex**; node caps **beam_pod 6000, ring_emitter 5500, holo_lens 4500, laser_mast 5000**; FX budgets: `neon_weather` total **≤5 draws / ≤12k tris** (splash ≤2 draws), `wet_ground` **1 draw / ≤5000 tris**, `thunder_lightning` **≤2 draws / ≤4k tris**, `night_show` / `night_audio` **0 draws**, `post` **no new pass / ≤3 new samples**, `sky` fbm increment ≤1.

Refresh: `python3 .ultramath/smy2mscs2/m15/out/collect_perf_r9.py` (deterministic; reads `../m*/out`, `audits/verify_member.json`; `--src public/assets` for integrated mode).

## 1. Per-GLB budget gate — `mega_show_arrays` (m12)

| asset | mem | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | node tris | bbox W×D×H m | budget |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| mega_show_arrays | m12 | measured | 13692 | 18220 | 677 | 10 | 0 | 0 | 0.00 | 34 | beam_pod:2464, holo_lens:3444, laser_mast:4008, ring_emitter:3776 | 52.7×70.3×52.7 | PASS |

Node tri caps + brief bbox checks (verify_round9 `brief`): **PASS**

| node | tris | cap | verdict | bbox min → max (m) |
|---|---:|---:|---|---|
| beam_pod | 2464 | 6000 | PASS | [-6.95, -4.00, -6.50] → [6.95, 22.24, 8.01] |
| ring_emitter | 3776 | 5500 | PASS | [-26.35, -2.00, -26.35] → [26.35, 11.16, 26.35] |
| holo_lens | 3444 | 4500 | PASS | [-6.83, -2.00, -4.30] → [6.83, 26.47, 5.12] |
| laser_mast | 4008 | 5000 | PASS | [-3.00, -10.00, -3.00] → [3.00, 60.28, 3.00] |
| **kit total** | **13692** | **25000** | **PASS** | |

Materials: mega_dark, mega_steel, mega_hull, mega_trim, mega_glass, neon_cyan, neon_amber, neon_white, neon_red, neon_magenta
Emissive strengths: neon_cyan=5, neon_amber=4.5, neon_white=4, neon_red=6, neon_magenta=5
Closed shells: PASS (4/4 nodes; sheet forecast: mega_dark, mega_hull, mega_steel, mega_trim) · sha256 `4087d00670671c86`

## 2. Show-hardware placement (mega_show_arrays instances in megacity v3)

Source: brief nominal (WP m10 placement table). Totals: **beam_pod ×18, ring_emitter ×1, holo_lens ×2, laser_mast ×6 = 27 instances** (on top of the 140-instance R8 layout, which must stay bit-identical — checked by layoutHash in verify_round9 runtime probe).

| landmark | beam_pod | ring_emitter | holo_lens | laser_mast |
|---|---:|---:|---:|---:|---|
| pyramid top (y~840) | 4 | 0 | 0 | 0 |
| stadium 4 tower tops (y 401/366/326/281) | 4 | 0 | 0 | 0 |
| stadium light ring (y~325) | 0 | 1 | 0 | 0 |
| holo tower crown (y~410) | 2 | 0 | 1 | 0 |
| arch twin tower tops (y~508) | 2 | 0 | 0 | 0 |
| arch crown (y~627) | 0 | 0 | 1 | 0 |
| rimwall 6 tower tops | 0 | 0 | 0 | 6 |
| skyring 6 piers (y~97.5) | 6 | 0 | 0 | 0 |
| **total** | **18** | **1** | **2** | **6** |

Resident tris of the 27 show-array instances: **79064** measured (node tris × counts); worst case if every node sat at its cap: 152500.

**Headless assembly probe** (`out/megacity_probe.mjs`, 17 R7/R8 GLBs + m12 kit, Node three r169): assets 18/18 loaded, instances **140**, showArrays ok=True placed=27/27 byNode={"beam_pod": 18, "holo_lens": 2, "laser_mast": 6, "ring_emitter": 1} tris=**79064**, anchors **76**, materialGroups={"ads": 4, "amber": 2, "cyan": 2, "magenta": 2, "red": 2, "white": 2, "windows": 16}.
Same probe without the show kit: instances 140, draws **94** (static 38), tris **534136**, verts 768455, anchors 45. Delta from the show kit: **+79064 tris, +0 draws** (the 10 kit materials bake into existing static signatures). Note: R8 in-game documented 83 draws (static 27) because `assets.js unstub()` rewrites pane materials before the merge; the raw-loader probe reads 94 draws for both R8-only and R8+show, so the **delta (0)** is the comparable number.

NOTE: `../m10/audits/real_check.json` 记录的是**较早 GLB**（showArrays.tris=77656）的实测（R9 hi 92 draws / 611792 tris / 876453 verts）；当前 m12 GLB 的 show tris=79064，下面以当前 GLB 的实时 probe 为准（m10 重跑 `scripts/real_check.mjs` 即刷新；draws Δ 仍为 0）。

## 3. Draw-call & triangle model (R8 measured baseline → R9)

R8 measured hi baseline (docs/GDD/ROUND8.md): megacity **83 draws / 534 136 tris** (140 instances); with `neon_life` 4 + `sky_holo` 4 + `neon_weather` 3 + sky 1 → **≈95 draws / ~560k tris**; std preset: 119 instances / ~84 draws / ~437k tris.

| item | R8 baseline | R9 budget | R9 measured (runtime probe) | verdict |
|---|---|---|---|---|
| neon_weather v3 | 3 draws / 3 846 tris (hi) | ≤5 draws / ≤12k tris | hi: 4 draws / 5786 tris (max 4 / 7406); std: 1600 drops / 4164 tris; ultra: 2800 drops / 7406 tris | PASS |
| wet_ground (new) | — | 1 draw / ≤5 000 tris | 1 draw / 4608 tris (2401 verts, 48×48 grid, 8 reflection columns, r=110 m) | PASS |
| thunder_lightning (new) | — | ≤2 draws / ≤4k tris | max 2 draws / 384 tris (bolt 320 + glow 64; 5 ribbons max) | PASS |
| neon_life v3 | 4 draws / 2 768 tris | unchanged + show uniforms | 4 draws / 2768 tris | PASS |
| sky_holo v2 | 4 draws / 1 506 tris | unchanged | 4 draws / 1506 tris | PASS |
| night_show (new) | — | 0 draws / 0 tris | drives existing uniforms only (CPU) | PASS |
| night_audio (new) | — | 0 draws / 0 tris (WebAudio) | no AudioContext in Node → no-op | PASS |
| sky v3 / environment v3 | 1 draw / 0 | unchanged, fbm delta ≤1 | sky fbm 16→16 sites (delta 0) | PASS |
| post v3 | existing passes | no new pass, ≤3 new samples | 1 extra FINAL texture2D tap (rain lens), procedural | PASS |
| megacity v3 show arrays | — | new asset, ≤10 mats | 79064 tris (measured) + new draws = material signatures of the kit (≤10; merge/instance by material) | PASS |

### Totals (hi tier, show + thunder active)

- **megacity v3 body (hi, live probe on current GLB)**: **94 draws / 613200 tris / 877671 verts** (R8-only same probe 94 / 534136 → **+0 draws, 79064 tris**); show arrays = 27 mounts / 79064 tris.
- **FX hi**: neon_life 4 / 2 768 + sky_holo 4 / 1 506 + neon_weather 4 / 5786 (hi) + wet_ground 1 / 4608 + thunder 2 / 384 + sky 1 draw = **16 draws / 15052 tris** (+ sky dome).
- **hi total R9 ≈ 110 draws / ≈ 628252 tris** (R8 comparable same-probe ≈ 106 draws / ≈ 542256 tris → **+4 draws / 85996 tris**, +15.9% tris).
- **std tier (live probe, quality='std')**: body 84 draws / 510184 tris / 737275 verts / 123 instances / 65 anchors / 21 show mounts (59648 tris) + FX std (weather 1600 drops 4 draws 4164 tris, wet_ground 1/4608, thunder 2/384, life 4/2 768, holo 4/1 506, sky 1) → ≈ 100 draws / ≈ 523614 tris.

## 4. CPU model (per-frame work added)

| system | per-frame work | cost class | evidence |
|---|---|---|---|
| night_show (m5) | O(materials) walk over `megacity.materials` groups, zero allocation, 1.5 s release decay | negligible (≤ ~30 material writes during a show, 0 when idle) | selftest 240 s + zero-alloc assertions |
| wet_ground (m2) | uniforms only; 48×48 vertex re-sample **only when camera moves >8 m** | event-driven | counts.resamples / selftest |
| thunder_lightning (m3) | O(1) scheduler per frame; bolt ribbon buffers rewritten only on a strike (≤5 ribbons / 330 verts) | negligible | counts.maxRibbons 5, maxVerts 330 |
| night_audio (m4) | AudioParam writes only; no node creation in update | negligible | counts.nodes 0 in Node stub; selftest 120 frames |
| post v3 (m8) | +1 procedural texture2D tap inside FINAL (rain lens), no new pass/render target | 1 fill-rate sample | m8 REPORT (≤3 new samples) |
| sky v3 (m6) | fbm sites unchanged 16→16 (delta 0), same 1 draw | none | m6 selftest fbmSites |
| megacity v3 (m10) | +27 show-array instances merged/instanced; update O(mounts) uniforms | small | m10 selftest |

No browser fps measurement is taken here; m13/m16 Chrome runs record fps in their JSON (`base_manifest.json`, `QA-REPORT.md`) — see ATMOS-SCORECARD.md §tuning/QA.

## 5. VRAM (added GPU memory)

| item | estimate | notes |
|---|---:|---|
| mega_show_arrays.glb bytes | 677 KB (0.66 MB) | geometry + indices + UV + embedded images |
| mega_show_arrays textures (RGBA incl. mips) | 0.00 MB | Σ px×4 B × 4/3 (maxRes 0 px) |
| **show arrays added** | **≈ 0.66 MB** | GLB bytes + textures |
| wet_ground buffers | <0.1 MB | 49×49 grid (2 401 verts / 4 608 tris) + uniforms |
| thunder ribbons + glow | <0.05 MB | 330 verts max + 64-tri glow quad |
| neon_weather splashes | <0.1 MB | instanced ring quads ≤900 (ultra) |
| post rain lens | 0 | procedural in FINAL, no new render target/pass |
| night_audio | 0 GPU / ~1.1 MB CPU | 2 s rain + 4 s thunder noise buffers generated once = 1,152,000 B (m4 selftest) |

## 6. Status vs budgets

| gate | value | budget | verdict |
|---|---:|---|---|
| mega_show_arrays per-GLB budget | 13692 tris / 18220 verts / 677 KB / 10 mats / 0 px | ≤25000 / ≤30000 / ≤3072 / ≤12 (≤10) / ≤1024 | PASS |
| node caps | beam_pod 2464/6000, ring_emitter 3776/5500, holo_lens 3444/4500, laser_mast 4008/5000 | per-node caps | PASS |
| closed shells | 4/4 nodes | all closed | PASS |
| weather draws / tris | 4 / 5786 (max 7406) | ≤5 / ≤12000 | PASS |
| wet_ground draws / tris | 1 / 4608 | 1 / ≤5000 | PASS |
| thunder draws / tris | 2 / 384 | ≤2 / ≤4000 | PASS |
| show arrays resident tris / draws | 79064 tris / +0 draws | kit ≤25 000; 27 instances; see risks | INFO |
| megacity v3 hi measured (live probe) | 94 draws / 613200 tris / 877671 verts / 140 instances / 76 anchors | R8-only same probe 94 draws / 534136 tris → Δ +0 draws / 79064 tris | PASS (140 unchanged, +0 draws) |
| megacity v3 std measured (live probe) | 84 draws / 510184 tris / 123 instances / 65 anchors / 21 show mounts | 21 mounts expected | PASS |

## 7. Risks / notes

- **Show-array resident tris = 79064 on top of 534 136 (hi R8 body)** → megacity hi = 613200 tris (+14.8%), with FX hi total ≈ 628252 tris (R8 comparable ≈ 542256, 85996, +15.9%); draws: show kit **+0** (10 materials bake into the existing static batch), hi total ≈ 110 draws. Levers to stay near R8: `plan.showArrays.skip=['beam_pod']` −44 352 tris, or `quality:'std'` (21 mounts / 59648 tris).
- **Show-array draws**: new draws depend on how m10 merges the kit (one draw per material signature if merged/instanced → ≤10; if left as 27 separate scenes → up to +27). Verify megacity `stats.draws` delta.
- **Rain splash/additive overdraw**: `wet_ground` (1 full-grid additive layer) + weather splashes are fill-rate bound on SwiftShader; watch `fps` in m13/m16 stats at night with storm.
- **post FINAL rain lens** adds 1 texture tap + procedural hash math per pixel; keep uRainLensW=0 for the std/low tier if fps drops.
- **FOG_NIGHT 0.00105** gives 1100 m opacity 73.7% (brief parenthetical says ≤72%; the 0.00105–0.00125 range reaches 72% only up to rho=0.001026) — m7 exposes `tune.fogScale` (0.976 reaches 72%); m14 tuning decides.

