# PERF-BUDGET-R8 — RED STARBASE Round 8 「天穹围城」 (m15)

Budgets (Round 8 brief): per GLB **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / ≤12 mats (rule 7 ≤10) / ≤1024 px / ≤6 MB tex**; per frame **NEW always-resident tris ≤180 000 (hi total ≤500 000)**, **NEW draws ≤24 (total ≤85)**.

Refresh: `python3 .ultramath/smy2ic203/m15/out/collect_perf_r8.py` (deterministic; scans ../m*/out, ../m12/out/round8_plan.json; `--src public/assets` for integrated mode).

## 1. Per-GLB budget gate (measured, 8 / 8 present)

| asset | mem | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | node tris | bbox W×D×H m | budget |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| mega_rimwall | m1 | measured | 13784 | 25728 | 1018 | 10 | 1 | 1024 | 4.19 | 20 | rw_a:6740, rw_b:7044 | 478×48×238 | PASS |
| mega_skyring | m2 | measured | 4092 | 7244 | 272 | 9 | 1 | 512 | 1.05 | 17 | sr_pier:1800, sr_span:2292 | 136×78×141 | PASS |
| mega_pyramid | m3 | measured | 21130 | 29900 | 1074 | 10 | 1 | 1024 | 4.19 | 10 | pyramid_assembly:21130 | 261×275×895 | PASS |
| mega_stadium | m4 | measured | 23336 | 25618 | 968 | 9 | 1 | 1024 | 4.19 | 9 | stadium_assembly:23336 | 395×395×446 | PASS |
| mega_megablocks | m5 | measured | 20168 | 26398 | 1147 | 10 | 1 | 1024 | 4.19 | 60 | mb_a:1976, mb_b:3628, mb_c:3372, mb_d:3896, mb_e:3720, mb_f:3576 | 388×197×640 | PASS |
| mega_holotower | m6 | measured | 17914 | 27082 | 1319 | 12 | 2 | 1024 | 5.83 | 12 | holotower_assembly:17914 | 132×139×475 | PASS |
| mega_flagship | m7 | measured | 20416 | 20048 | 1160 | 11 | 2 | 1024 | 5.24 | 21 | escort_a:2492, mothership_a:17924 | 183×420×155 | PASS |
| mega_arch | m8 | measured | 13628 | 24320 | 857 | 11 | 1 | 512 | 1.05 | 11 | arch_assembly:13628 | 546×99×678 | PASS |

Kit / node triangle caps from the brief:

| asset | check | measured | limit | verdict |
|---|---|---:|---:|---|
| mega_rimwall | rimwall_a tris | 6740 | 7500 | PASS |
| mega_rimwall | rimwall_b tris | 7044 | 7500 | PASS |
| mega_rimwall | kit total tris | 13784 | 14000 | PASS |
| mega_skyring | kit total tris | 4092 | 5000 | PASS |
| mega_megablocks | megablock_a tris | 1976 | 4000 | PASS |
| mega_megablocks | megablock_b tris | 3628 | 4000 | PASS |
| mega_megablocks | megablock_c tris | 3372 | 4000 | PASS |
| mega_megablocks | megablock_d tris | 3896 | 4000 | PASS |
| mega_megablocks | megablock_e tris | 3720 | 4000 | PASS |
| mega_megablocks | megablock_f tris | 3576 | 4000 | PASS |
| mega_megablocks | kit total tris | 20168 | 23000 | PASS |
| mega_flagship | mothership_a tris | 17924 | 22000 | PASS |
| mega_flagship | kit total tris | 20416 | 25000 | PASS |
| mega_pyramid | kit total tris | 21130 | 25000 | PASS |
| mega_stadium | kit total tris | 23336 | 25000 | PASS |
| mega_holotower | kit total tris | 17914 | 25000 | PASS |
| mega_arch | kit total tris | 13628 | 25000 | PASS |

## 2. R8 scene assembly (resident triangles)

Plan source: `.ultramath/smy2ic203/m12/out/round8_plan.json`

| asset | node | n | tris/node | tris × n |
|---|---|---:|---:|---:|
| mega_airships | airship_a | 2 | 10464 | 20928 |
| mega_airships | airship_b | 2 | 6236 | 12472 |
| mega_arch | arch_assembly | 1 | 13628 | 13628 |
| mega_arcology_a | - | 2 | 14046 | 28092 |
| mega_arcology_b | - | 1 | 24724 | 24724 |
| mega_flagship | escort_a | 2 | 2492 | 4984 |
| mega_flagship | mothership_a | 2 | 17924 | 35848 |
| mega_gate | - | 1 | 17312 | 17312 |
| mega_holo_ads | billboard_a | 6 | 2080 | 12480 |
| mega_holo_ads | billboard_b | 4 | 1240 | 4960 |
| mega_holo_ads | billboard_c | 2 | 1668 | 3336 |
| mega_holo_ads | light_pylon | 12 | 3384 | 40608 |
| mega_holo_ads | neon_arch | 4 | 2128 | 8512 |
| mega_holotower | holotower_assembly | 1 | 17914 | 17914 |
| mega_maglev | maglev_pylon | 19 | 980 | 18620 |
| mega_maglev | maglev_span | 38 | 1260 | 47880 |
| mega_maglev | maglev_station | 2 | 3724 | 7448 |
| mega_megablocks | megablock_a | 2 | 1976 | 3952 |
| mega_megablocks | megablock_b | 2 | 3628 | 7256 |
| mega_megablocks | megablock_c | 2 | 3372 | 6744 |
| mega_megablocks | megablock_d | 2 | 3896 | 7792 |
| mega_megablocks | megablock_e | 1 | 3720 | 3720 |
| mega_megablocks | megablock_f | 1 | 3576 | 3576 |
| mega_pyramid | pyramid_assembly | 1 | 21130 | 21130 |
| mega_refinery | - | 1 | 23448 | 23448 |
| mega_rimwall | rimwall_a | 3 | 6740 | 20220 |
| mega_rimwall | rimwall_b | 3 | 7044 | 21132 |
| mega_skyline | - | 1 | 23296 | 23296 |
| mega_skyring | skyring_pier | 6 | 1800 | 10800 |
| mega_skyring | skyring_span | 12 | 2292 | 27504 |
| mega_spire | - | 1 | 19104 | 19104 |
| mega_stadium | stadium_assembly | 1 | 23336 | 23336 |
| **R8 new resident** | | | | **229536** |
| **R7 base resident** | | | | **304600** |
| **hi total resident** | | | | **534136** |

- NEW resident tris: **229536 / 180 000** → OVER (over by 49536)
- hi total resident tris: **534136 / 500 000** → OVER (over by 34136)
- skyline towers dropped by m12 (`droppedSkyline`): **8620 tris** removed from the R7 base.

### 2b. Brief-literal placement ceiling (measured GLB tris × brief counts, before m12 avoidance)

| asset | node | tris/node | brief n | tris × n |
|---|---|---:|---:|---:|
| mega_rimwall | rimwall_a | 6740 | 6 | 40440 |
| mega_rimwall | rimwall_b | 7044 | 6 | 42264 |
| mega_skyring | skyring_span | 2292 | 12 | 27504 |
| mega_skyring | skyring_pier | 1800 | 6 | 10800 |
| mega_pyramid | pyramid_assembly | 21130 | 1 | 21130 |
| mega_stadium | stadium_assembly | 23336 | 1 | 23336 |
| mega_holotower | holotower_assembly | 17914 | 1 | 17914 |
| mega_arch | arch_assembly | 13628 | 1 | 13628 |
| mega_flagship | mothership_a | 17924 | 2 | 35848 |
| mega_flagship | escort_a | 2492 | 2 | 4984 |
| mega_megablocks | megablock_a | 1976 | 2 | 3952 |
| mega_megablocks | megablock_b | 3628 | 2 | 7256 |
| mega_megablocks | megablock_c | 3372 | 2 | 6744 |
| mega_megablocks | megablock_d | 3896 | 2 | 7792 |
| mega_megablocks | megablock_e | 3720 | 1 | 3720 |
| mega_megablocks | megablock_f | 3576 | 1 | 3576 |
| **brief max new resident** | | | | **270888** |

| scenario | cut tris | new resident tris | vs 180 000 |
|---|---:|---:|---|
| S0 brief max (12 rimwall, 12 span, 6 pier, 2 mothership, 2 escort, 10 megablocks) | −0 | 270888 | OVER by 90888 |
| S1 m12 avoidance: 4 conflict rimwall segments dropped (8 instead of 12) | −27568 | 243320 | OVER by 63320 |
| S2 hi-fit A: S1 + 1 mothership (static dropped) + 0 escorts + 3 piers + 6 megablocks | −68748 | 202140 | OVER by 22140 |
| S3 hi-fit B: S1 + 1 mothership (static dropped) + 2 escorts + 3 piers + 6 megablocks | −63764 | 207124 | OVER by 27124 |

(rimwall segment average 6892 tris; megablocks second copies a–d = 12872 tris; hi total adds the measured R7 base 304600.)

### 2c. Hi-tier fit scenarios on the m12 plan (measured, actual instance counts)

| trim lever | tris saved |
|---|---:|
| drop 1 mothership (static ship, keep orbiting) | 17924 |
| drop escorts ×2 | 4984 |
| megablocks 10 -> 6 (one per node) | 12872 |
| skyring_pier 6 -> 3 | 5400 |
| drop 1 rimwall chord (rimwall_a) | 6740 |
| drop 1 megablock node (megablock_a) | 1976 |

| scenario | cut | new resident | vs 180 000 | hi total | vs 500 000 |
|---|---:|---:|---|---:|---|
| current plan | −0 | 229536 | OVER 49536 | 534136 | OVER 34136 |
| F1: drop static mothership + escorts + megablocks→6 + piers→3 | −41180 | 188356 | OVER 8356 | 492956 | PASS |
| F2: F1 + 1 extra megablock node | −43156 | 186380 | OVER 6380 | 490980 | PASS |
| F3: F1 + 1 rimwall chord | −47920 | 181616 | OVER 1616 | 486216 | PASS |
| F4: F1 + 1 rimwall chord + 1 megablock node | −49896 | 179640 | PASS | 484240 | PASS |

No-trim alternative: keep the full hi plan and cut **49536 tris (−21.6%)** from the measured GLBs themselves (e.g. rimwall −1.5k/segment × 6, stadium −5k, flagship −4k, megablocks −5k).

## 3. Draw-call model

- R7 measured baseline: **54 draws** (19 static material batches + 35 instanced kit draws).
- R7 static material signatures recomputed from the R7 GLBs: **19**
- R8 GLB material signatures (union): 21 — **new signatures vs R7: 10** [mega_ads@mega_flagship, mega_ads@mega_holotower, mega_windows@mega_arch, mega_windows@mega_flagship, mega_windows@mega_holotower, mega_windows@mega_megablocks, mega_windows@mega_pyramid, mega_windows@mega_rimwall, mega_windows@mega_skyring, mega_windows@mega_stadium]
- signatures shared with R7 (no new draw): mega_dark, mega_glass, mega_hull, mega_rust, mega_steel, mega_trim, neon_amber, neon_cyan, neon_magenta, neon_red, neon_white

**Option A — every R8 instance baked into the m12 static batch** (texture materials keyed per asset, same signature rule as R7 `materialSignature()`):

| item | draws |
|---|---:|
| R7 static batches | 19 |
| new R8 signatures | 10 |
| R7 instanced kits (airship_a/b, maglev span/pylon) | 35 |
| **hi total** | **64 / 85** → OK |
| **new draws** | **10 / 24** → OK |

Under the static merge the new draws depend on *new material signatures*, not instance counts: per-asset texture materials (`mega_windows@<asset>`, `mega_ads@<asset>`) are the cost. Instancing a kit (per-material InstancedMesh) instead costs the node's material count per kit type and drops the per-asset signature, so either strategy stays far under 24 new draws as long as the coordinator keeps one merged mesh per signature.

## 4. std tier trim levers (measured tris saved)

| lever | tris saved | note |
|---|---:|---|
| megablocks 10 -> 6 (one per a..f) | 12872 | drops the 4 extra smallest slots |
| escort_a 2 -> 0 | 4984 | mothership keeps its own escorts visually in hi |
| skyring_pier 6 -> 3 | 5400 | alternate piers removed, spans stay |
| skyline towerStride 2 (non-hero, 14 towers) | 9124 | R7 QUALITY_STD lever |

std estimate if all levers applied: 501756 tris (hi total 534136 → −32380). Draws are unchanged by count cuts under the static merge; dropping a whole asset/kit type is the only draw-saving cut.

## 5. VRAM (measured GLBs only)

| item | estimate | notes |
|---|---:|---|
| R8 GLB bytes | 7.63 MB | 8 GLBs geometry + indices + UV + embedded images |
| R8 textures uncompressed RGBA incl. mips | 39.91 MB | Σ px×4 B × 4/3 |
| R7 existing GLB bytes (reference) | 8.26 MB | unchanged |
| R7 existing textures incl. mips (reference) | 39.12 MB | unchanged |
| **R8 added GPU memory** | **≈ 47.5 MB** | GLB bytes + textures |

## 6. Status vs budgets

| gate | value | budget | verdict |
|---|---:|---|---|
| R8 GLBs present & within per-GLB budget | 8/8, 0 fail | 8/8, 0 fail | PASS |
| NEW resident tris | 229536 | ≤180000 | FAIL/OVER |
| hi total resident tris | 534136 | ≤500000 | FAIL/OVER |
| NEW draws (static-merge model) | 10 | ≤24 | PASS |
| hi total draws (static-merge model) | 64 | ≤85 | PASS |

Node-cap / brief checks: see §1 (kit caps) and `out/verify_round8.py` (brief bbox checks).

