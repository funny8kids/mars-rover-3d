# PERF-BUDGET — RED STARBASE Round 7「霓虹余晖」巨城 (m16)

Scope: 9 new Blender GLBs (m1–m9), the m15 standard placement (98 instances), the 6 JS modules (m10–m15) and the
post-processing additions (m12). Budgets from the Round 7 brief: **≤25 000 tris / ≤30 000 verts / ≤3 072 KB / ≤12 mats
(brief rule 7: ≤10) / ≤1024 px / ≤6 MB tex per GLB**; per frame **≤80 new draw calls** and **≤320 k always-resident triangles**.

Refresh: `python3 .ultramath/smy2g33zh/m16/scripts/collect_perf.py && python3 .ultramath/smy2g33zh/m16/scripts/write_perf_budget.py`
(re-measures whatever exists in `../m*/out/`, deterministic, no timestamps).

## 1. Per-GLB budget gate (rules 5 / 7 / 8)

| limit | value | enforced by |
|---|---|---|
| triangles | ≤ 25 000 | `docs/GDD-refs/m14/art_budget_check.py` (prop_kit) + `out/verify_round7.py` |
| vertices | ≤ 30 000 | same |
| file size | ≤ 3 072 KB | same |
| materials | ≤ 12 (art_budget) / **≤ 10 (brief rule 7)** | `verify_round7.py` palette check |
| texture resolution / memory | ≤ 1024 px, ≤ 6 MB raw RGBA | art_budget |
| material names | ⊆ shared palette (13 names) | `verify_round7.py` |
| `mega_ads` | only `mega_holo_ads` (m6) and `mega_airships` (m7) | `verify_round7.py` |
| open sheets | none, except `mega_ads` / `mega_windows` (rule 8) | `verify_round7.py` boundary-edge audit (= `audit_double_sided.mjs` RSB_SHEET=0 rule) |

## 2. Scene assembly & per-asset allocation (m15 standard plan, 98 instances)

Instance counts from `out/megacity_plan.json` (aligned to `megacity.js` DEFAULT_PLAN): 7 giant placements (spire, arcology_a ×2,
arcology_b, gate, refinery, skyline ring), 38 maglev spans + 19 pylons + 2 stations, 28 holo-ad props, 4 airships.
The 25 k per-GLB ceiling is a *kit* ceiling; the frame budget depends on `tris_per_node × instances`. Allocation that fits 320 k:

| asset | node (plan instances) | tri allocation / node | scene tris | notes |
|---|---|---:|---:|---|
| mega_spire | whole GLB (×1) | 25000 | 25000 | single placement; tether segments thin |
| mega_arcology_a | whole GLB (×2, 2nd s=0.72) | 25000 | 50000 | same geometry reused twice |
| mega_arcology_b | whole GLB (×1) | 25000 | 25000 | single placement |
| mega_skyline | whole GLB ring (×1) | 25000 | 25000 | 33 nodes; merged into material batches by m15 |
| mega_gate | whole GLB (×1) | 25000 | 25000 | ring 64×16 segments is the bulk |
| mega_refinery | whole GLB (×1) | 25000 | 25000 | stacks / cooling towers / pipe racks |
| mega_maglev | maglev_span (×38) | 600 | 22800 | InstancedMesh per material of the node |
| mega_maglev | maglev_pylon (×19) | 400 | 7600 | InstancedMesh per material of the node |
| mega_maglev | maglev_station (×2) | 4800 | 9600 | baked into the static batch |
| mega_holo_ads | billboard_a (×6) | 2200 | 13200 | mega_ads screen is 2 tris; truss is the cost |
| mega_holo_ads | billboard_b (×4) | 1500 | 6000 |  |
| mega_holo_ads | billboard_c (×2) | 1800 | 3600 |  |
| mega_holo_ads | neon_arch (×4) | 1200 | 4800 |  |
| mega_holo_ads | light_pylon (×12) | 700 | 8400 |  |
| mega_airships | airship_a (×2) | 5000 | 10000 | InstancedMesh per material |
| mega_airships | airship_b (×2) | 3500 | 7000 | InstancedMesh per material |
| mega_airships | flyer_a / flyer_b (not placed by m15) | 1200 | 0 | only if instanced later: flyer_a ≤400 tris |
| **subtotal static** | | | **268000** | |
| neon_life (m13) | traffic ≤6 draws / anchors ≤2 / beams ≤3 | ≤30 000 | 30000 | spec ceiling |
| neon_weather (m14) | rain ≤2 draws + embers + fog cards | ≤6 000 | 6000 | spec ceiling |
| sky dome / planet / ring (m10) | inside the existing sky mesh | ≤4 000 | 4000 | 1–3 draws |
| **round-7 resident total** | | | **308000** | budget 320 000 → OK |

> m15 **bakes all static content into one mesh per material signature** (`mega_static:*`). Frustum culling therefore does
> not drop individual towers/spans from the static batch: the per-frame vertex load is the resident triangle count above
> (the GPU clips off-screen primitives after vertex shading). That is why the resident ≤320 k line is the one to watch.

### Draw-call model — m15 `megacity.js` (actual strategy)

| source | draws | how |
|---|---:|---|
| static batch (landmarks ×7 + 28 holo-ad props + 2 stations) | = #distinct material signatures (≈ 13 palette + 1 per windowed GLB for `mega_windows` + 1 per `mega_ads` GLB → **≈ 16–22**) | one merged `Mesh` per signature (`materialSignature()` in megacity.js) |
| maglev_span ×38 | = #materials of the span node (≈ 3–6) | `InstancedMesh` per material of the node |
| maglev_pylon ×19 | = #materials of the pylon node (≈ 2–4) | `InstancedMesh` |
| airship_a ×2 + airship_b ×2 | = #materials of airship_a + #materials of airship_b (≈ 5–10) | `InstancedMesh` per type, matrices rewritten in update() |
| **megacity total** | **≈ 26–42** | budget 80 → headroom ≈ 38–54 for m13 (≤12) + m14 (≤6) + sky (≤3) |

If the integrator ever loses the static merge (e.g. clones each piece), the cloned count in §3 is the fallback number —
it is 3–6× larger. `stats.draws` / `stats.drawsByGroup` from `createMegacity()` report the live number at runtime.

## 3. Measured snapshot (auto-generated — re-run collect_perf.py to refresh)

### Measured GLB inventory (9 / 9 present)

| asset | member | status | tris | verts | KB | mats | img | maxRes px | texMB | prims | bbox W×D×H m | budget |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| mega_spire | m1 | measured | 19104 | 27330 | 1107 | 9 | 1 | 1024 | 4.2 | 49 | 190×190×2648 | PASS |
| mega_arcology_a | m2 | measured | 14046 | 24218 | 1074 | 10 | 1 | 1024 | 4.2 | 10 | 374×335×566 | PASS |
| mega_arcology_b | m3 | measured | 24724 | 24480 | 940 | 10 | 1 | 1024 | 4.2 | 51 | 392×178×560 | PASS |
| mega_skyline | m4 | measured | 23296 | 26079 | 1065 | 10 | 1 | 1024 | 4.2 | 228 | 1850×1724×473 | PASS |
| mega_maglev | m5 | measured | 5964 | 11694 | 425 | 9 | 1 | 512 | 1.1 | 23 | 120×116×54 | PASS |
| mega_holo_ads | m6 | measured | 10500 | 14973 | 735 | 10 | 1 | 1024 | 4.2 | 46 | 120×95×119 | PASS |
| mega_airships | m7 | measured | 18312 | 18142 | 1098 | 10 | 2 | 1024 | 5.2 | 37 | 220×172×78 | PASS |
| mega_gate | m8 | measured | 17312 | 23444 | 866 | 10 | 1 | 512 | 1.1 | 36 | 191×70×285 | PASS |
| mega_refinery | m9 | measured | 23448 | 28963 | 1144 | 9 | 1 | 512 | 1.1 | 63 | 340×260×298 | PASS |

### Scene assembly — m15 standard plan (98 instances)

| asset | node | n | prims/node | tris/node | tris × n | draws if cloned |
|---|---|---:|---:|---:|---:|---:|
| mega_airships | airship_a | 2 | 10 | 10464 | 20928 | 20 |
| mega_airships | airship_b | 2 | 10 | 6236 | 12472 | 20 |
| mega_arcology_a | None | 2 | 10 | 14046 | 28092 | 20 |
| mega_arcology_b | None | 1 | 51 | 24724 | 24724 | 51 |
| mega_gate | None | 1 | 36 | 17312 | 17312 | 36 |
| mega_holo_ads | billboard_a | 6 | 10 | 2080 | 12480 | 60 |
| mega_holo_ads | billboard_b | 4 | 10 | 1240 | 4960 | 40 |
| mega_holo_ads | billboard_c | 2 | 9 | 1668 | 3336 | 18 |
| mega_holo_ads | light_pylon | 12 | 8 | 3384 | 40608 | 96 |
| mega_holo_ads | neon_arch | 4 | 9 | 2128 | 8512 | 36 |
| mega_maglev | maglev_pylon | 19 | 8 | 980 | 18620 | 152 |
| mega_maglev | maglev_span | 38 | 7 | 1260 | 47880 | 266 |
| mega_maglev | maglev_station | 2 | 8 | 3724 | 7448 | 16 |
| mega_refinery | None | 1 | 63 | 23448 | 23448 | 63 |
| mega_skyline | None | 1 | 228 | 23296 | 23296 | 228 |
| mega_spire | None | 1 | 49 | 19104 | 19104 | 49 |

**m15 draw model (from megacity.js source):** static material batches **19** [mega_ads@mega_holo_ads, mega_dark, mega_glass, mega_hull, mega_rust, mega_steel, mega_trim, mega_windows@mega_arcology_a, mega_windows@mega_arcology_b, mega_windows@mega_gate, mega_windows@mega_maglev, mega_windows@mega_refinery, mega_windows@mega_skyline, mega_windows@mega_spire, neon_amber, neon_cyan, neon_magenta, neon_red, neon_white] + instanced kit draws [airship_a:10, airship_b:10, maglev_pylon:8, maglev_span:7] = **54 draws** (budget 80 → OK). If everything were cloned without merging: 1171 draws.

**Triangles (measured assets only):** resident **313220** / 320 000 → OK · visible estimate (skyline ×0.30, other ×0.5) **151951**.

**Dynamic modules (spec ceilings):** neon_life ≤12 draws / ≤30k tris; neon_weather ≤6 draws / ≤6k tris; sky dome 1 draw; post adds ~8–14 fullscreen quads; no new shadow casters (m15 sets castShadow=false on every megacity mesh).

**VRAM (measured only):** GLB bytes **8.66 MB** · textures uncompressed RGBA incl. mips **39.12 MB**.

**Status vs budgets:** measured 9/9 · resident tris **313220** / 320 000 → **OK** · m15 draw model **54** / 80 → **OK** · cloned fallback **1171**.

### Measured kit repeats vs the §2 allocation (the levers if resident tris must come down)

| asset | node | tris/node | n | scene tris | §2 alloc/node → scene | excess |
|---|---|---:|---:|---:|---:|---:|
| mega_maglev | maglev_span | 1260 | 38 | 47880 | 600 → 22800 | +25080 |
| mega_holo_ads | light_pylon | 3384 | 12 | 40608 | 700 → 8400 | +32208 |
| mega_airships | airship_a | 10464 | 2 | 20928 | 5000 → 10000 | +10928 |
| mega_maglev | maglev_pylon | 980 | 19 | 18620 | 400 → 7600 | +11020 |
| mega_airships | airship_b | 6236 | 2 | 12472 | 3500 → 7000 | +5472 |
| mega_holo_ads | neon_arch | 2128 | 4 | 8512 | 1200 → 4800 | +3712 |

Kit repeats are **+88420 tris** over the §2 allocation, but the measured resident total **313220** is under the 320 000 budget by 6780.

## 4. VRAM estimate (GPU, 1920×1080)

| item | estimate | notes |
|---|---:|---|
| GLB bytes (measured) | 8.7 MB | geometry + indices + UV + embedded images |
| textures uncompressed RGBA + mips (measured) | 39.1 MB | 1024² RGBA = 4 MB → 5.33 MB with mips |
| ceiling if all 9 GLBs ship one 1024² texture | 48 MB | 9 × 5.33 MB; m5/m6/m7/m8/m9 at least one each |
| post: anamorphic bright + ping-pong blur @ half-res RGBA16F | 12.4 MB | 960×540×8 B × 3 targets |
| post: radial CA / scanline / grain | 0 MB | folded into the existing final pass (uCyberCA, procedural) |
| neon_weather | < 1 MB | instanced drops + points, no textures |
| neon_life | < 2 MB | instanced / points buffers (≤320 cars, anchors, ≤10 cones) |
| **Round-7 GPU memory** | **≈ 62 MB measured / ≤ 78 MB worst case** | existing scene unchanged |

CPU side: 9 GLB parses at boot (≤ 27 MB), `Promise.all` with per-asset try/catch in m15 — a missing/corrupt file lands in
`missing[]` instead of throwing; `loadModel` results are merged once at creation (static batch build ≈ few ms for ≤250 k tris).

## 5. Post-processing cost (m12)

| pass | resolution | passes | relative fill |
|---|---|---:|---|
| anamorphic threshold + downsample | 1/2 (960×540) | 1 | 0.25× |
| horizontal blur ping-pong | 1/2 | 4 (std) / 6 (hi) / 8 (ultra) | 1.0–2.0× fullscreen equivalent |
| composite streak into final | full | 0 extra | folded into final |
| teal-magenta split grade + radial CA + scanline/noise | full | folded | +~10 ALU in final shader |
| **added fill** | | | **≈ 1.3–2.3 fullscreen equivalents/frame → ~0.4–0.9 ms on a mid-range GPU at 1080p** |

Night bloom multiplier suggestion for `src/main.js` (main overwrites the bloom params every frame, so m12 cannot set it):
`bloom.strength = QUALITIES[q].bloomStrength * (1 + 0.30 * uNight)` → std 0.40→0.52, hi 0.48→0.62, ultra 0.55→0.72 at full night.
Keep `bloom.threshold` / `bloom.radius` unchanged; do **not** touch `toneMappingExposure`.

## 6. std / hi / ultra degradation advice

| lever | std | hi | ultra | where |
|---|---|---|---|---|
| neon_life density (m13 — **not delivered**, abandoned) | – | – | – | would have been ≤12 draws / ≤30k tris |
| neon_weather density | 0.55 (rain ≈ 900, embers ≈ 180) | 0.80 (≈ 1500 / 320) | 1.00 (2400 / 520) | `createNeonWeather(scene,{density})` m14 |
| anamorphic taps | 4 | 6 | 8 | m12 uniform |
| uCyberCA (night radial split) | 0.0008 | 0.0014 | 0.0020 | m12, 0 by day |
| bloom night multiplier (main.js suggestion) | ×1.15 | ×1.25 | ×1.35 | main.js |
| quality tier | **m15 `opts.quality='std'`** (implemented: `QUALITY_STD` in megacity.js): skyline towerStride 2 on non-hero towers, light_pylon 8/12, billboard_b 2/4, airships airship_a only (drops airship_b's 10 draws) | default plan | default plan | `createMegacity(scene,{quality})` |
| airships | keep 4 while ≤2 material draws each (instanced) | 4 | 4 | m15 plan |
| light_pylon | 12 (cheap: merged static) | 12 | 12 | — |
| billboard_a/b/c, neon_arch | all (carry the 2077 look) | all | all | — |
| maglev spans / pylons | all 38 / 19 (instanced, ~5–10 draws) | all | all | never cut: it is the ring silhouette |
| flyers | 0 | 0–12 | 0–24 | only if m15 adds them; flyer_a ≤400 tris, 1 instanced draw |
| shadow casters | 0 | 0 | 0 | m15 sets castShadow=false; emissive neon needs no shadow map |

**std tier estimate** (m15 `QUALITY_STD`, measured): resident 313220 − 35144 = **278076 tris** (under 320 000) · draws 54 − 10 = **44**; savings: skyline non-hero towerStride 2 (8 of 28 towers) −6656; light_pylon 12 -> 8 −13536; billboard_b 4 -> 2 −2480; drop airship_b x2 −12472. hi = ultra = default plan.

Cut order if std drops below 60 fps: skyline non-hero towers → anamorphic taps 4→2 → neon_weather embers →
neon_life density 0.55→0.4. Never cut the six giants, skyline landmarks or maglev rings: they are the requested 宏大 silhouette.

## 7. Risks / open items

- **Resident tris, not draws, is the binding constraint.** m15's bake+merge keeps static draws at ≈ 16–22 and instanced kits at ≈ 10–20; the frame cost is then dominated by resident tris. Kits with repeated nodes (maglev span ×38, light_pylon ×12, billboard_a ×6) can pass the 25 k per-GLB gate while blowing the 320 k scene budget — the §2 allocation is the real cap and §3 shows the measured per-node tris.
- **Static merge defeats per-node culling**: the merged `mega_static:*` meshes span the whole ring, so all resident static tris are vertex-processed every frame. If the measured resident total exceeds 320 k, reduce node tris (skyline non-hero towers first).
- **Textures**: every `mega_windows` GLB generates its own 1024² atlas (4 MB → 5.33 MB with mips); 6–7 windowed GLBs ≈ 32–37 MB GPU. Acceptable on desktop; std could downscale `mega_windows` maps to 512² at load.
- **Draws if merge is bypassed**: cloned fallback in §3. Keep `group.userData.rsbNoMerge = true` (m15 sets it) so the game's own static merge does not re-merge the baked batches.
- **m15 megacity.js**: the maglev chord formula now uses `2*R*tan(pi/n)` (fixed, verified at megacity.js:587); the ry tangent fix (FIX-6: `ry=-th-pi/2`, currently still `th+pi/2`) and the light_pylon k=4/10 push-out (FIX-7) are documented in `megacity_plan.json` fixes and were still unpatched in the 04:03 source.
- **neon_life.js (m13)**: direction abandoned — no module delivered. Draws stay at 55 (+neon_weather ≤6 → ≤61/80), tris stay at the resident figure above; the city will lack the traffic light-trails / searchlight cones / anchor beacons unless the coordinator writes them.
- **Post**: radial CA must stay ≤ 0.002 at night; bloom strength is overwritten by main.js each frame, so the night boost belongs there (one line, §5).

STATUS: COMPLETE

