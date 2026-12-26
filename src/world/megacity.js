// Megacity assembly — round 11 "Festival Finale · Skyline Balance + Fireworks" (WP m2) — megacity.js v6.
//
// createMegacity(scene, opts) loads the nineteen authored mega-structure GLBs (the 17 R7/R8
// pieces + the R9 show-hardware kit mega_show_arrays + the R10 sky-crown kit mega_sky_crown)
// through the existing
// asset registry (assets.js `loadModel`), places them in the standard ring plan around the playable
// crater rim (everything ground-based at r >= 300 m, no colliders, no shadow casters, fog on), and
// returns a driver whose update(dt, elapsed, camera, state) flies the airship fleet and the flagship
// squad.
//
//   import { createMegacity } from './world/megacity.js';
//   megacity = await createMegacity(scene);
//   // once per frame, after env.update() so env.state is fresh:
//   megacity.update(dt, elapsed, camera, env.state);
//
// Round 7 baseline (unchanged behaviour): spire / arcology_a ×2 (同朝向) / arcology_b / gate /
// refinery / skyline ring (with SKYLINE_DROP + SKYLINE_MOVE re-seating the dome and monolith),
// holo ads, maglev rings (tangent spans, ry = -θ - π/2, sx = 2R·tan(π/n)/120), airships.  The
// five shared neon_* materials merge on name + emission; everything static is baked and merged by
// material signature (one mesh per signature), kit repeats become InstancedMesh.
//
// Round 8 additions (this WP):
//   * new assets: mega_rimwall (2 chord nodes), mega_skyring (span + pier), mega_pyramid,
//     mega_stadium, mega_megablocks (6 nodes), mega_holotower, mega_flagship (mothership + escort),
//     mega_arch.  Each is loaded in its own try/catch: a missing GLB just lands in `missing`.
//   * auto avoidance (`computeRound8Layout`, exported and pure): the R7 placeholder table
//     (R7_OCCUPANCY: 9 giant circles + 20 kept skyline towers) plus the agreed nominal radii of the
//     new pieces.  A new piece that touches a kept `sky_tower_XX` DOES NOT get rejected — the tower
//     is skipped and recorded in `droppedSkyline`.  A new piece never sits on an R7 giant / another
//     R8 piece: monument candidates are tried in the WP order, and if every candidate is blocked by
//     an already-placed R8 piece the first R7-clean candidate is nudged by ±1° steps (<= maxNudge)
//     until it clears (`nudgedFrom` in the instance/plan records).
//   * ring geometry follows the WP formula: ring pieces are chord modules whose *ends* lie on the
//     stated ring radius R — centre at R·cos(π/n), ry = -θ - π/2 (local +X = CCW tangent, +Z to
//     pit), scale.x = 2R·sin(π/n)/L.  rimwall: R=440, 12 chords, L=228 → centres 425.007, sx
//     0.99895 (radial band [401,463]); skyring: R=264, 12 spans, L=136 → centres 255.004, sx
//     1.00483, y=96, + 6 piers (i=0,2..10) at the span centres, y=0..96.
//   * ads: billboard_c 455 -> 392, light_pylon outer ring 480 -> 492 (clears the rimwall).
//   * flagship: mothership_a orbits (150,380,-300) v=3.5 m/s, second mothership static (-260,430,120)
//     bob 2 m, escort_a ×2 follows (one on the orbit 14° behind, one alongside the static ship).
//   * all R8 static geometry is baked + merged into the same static batch (material signature);
//     only the flagship squad is InstancedMesh (dynamic matrices rewritten each frame).
//
// Round 9 additions (this WP — megacity.js v3; the R8 140-instance layout, droppedSkyline and
// auto-avoidance log are unchanged byte for byte):
//   * new asset `mega_show_arrays` (4-node kit: beam_pod / ring_emitter / holo_lens /
//     laser_mast) loaded in its own try/catch and recorded in `missing` like every other GLB.
//     27 show-hardware mounts are resolved by `computeShowMounts(plan, layout)` from a host-local
//     table measured on the R8 GLBs (ray cast): 4 beam_pod on the pyramid crown, 4 beam_pod on
//     the stadium tower tops + the halo ring_emitter, 2 beam_pod + holo_lens on the holotower
//     crown, 2 beam_pod + holo_lens on the arch, 1 laser_mast on each of the 6 kept rimwall
//     chords, 1 beam_pod on each of the 6 skyring piers.  A mount whose host GLB did not load or
//     whose kit node is missing is skipped (never floating).  Mounts are baked into the same
//     static batch; they live in `showMounts` — the `instances` table (140 R8 records) is NOT
//     touched.
//   * exported `materialGroups` — canonical material objects grouped by palette name:
//     { cyan, magenta, amber, white, red, windows, ads } (arrays: one canonical material per
//     signature, e.g. several mega_windows atlases).
//   * exported `anchors` — >= 30 { name, x, y, z, color, kind, host } show anchors: host tower
//     tops / hub / spire crown, billboard / neon-arch / light-pylon tops, and every installed
//     hardware muzzle (beam_pod lens), ring / emitter pod, holo_lens dish and laser_mast head.
//   * `stats.showArrays` — { ok, expected, placed, byNode, specByNode, missingNodes, tris };
//     `stats.anchors` = anchors.length.
//
// Round 10 additions (this WP — megacity.js v5; the R9 140-instance table, droppedSkyline,
// auto-avoidance log, layoutHash f886802a…, the 27 mega_show_arrays mounts and every world pose
// are unchanged):
//   * PERFORMANCE (the city keeps the same 140 instances and the same look):
//       - palette material signatures merge on name across GLBs (the five neon_* names already
//         did in R9; R10 also merges mega_dark / mega_steel / mega_hull / mega_trim / mega_glass /
//         mega_rust and drops `side` from the signature — mega_arch / mega_gate / mega_show_arrays
//         authored their copies DoubleSide, the canonical bucket material is upgraded to
//         DoubleSide when any source is, so nothing that was visible in R9 disappears).
//       - the 38 maglev spans + 19 maglev pylons (same node, static placement, palette materials
//         that already exist in the static batch) are baked into the static buckets instead of 15
//         separate InstancedMesh draws -> 0 extra draws.
//       - `cullChunk()`: every static chunk is filtered in world space against two provably
//         invisible classes: (a) triangles entirely below the crater floor (max y < CULL.floorY,
//         floor is >= -27.8 m everywhere around the ring) or downward-facing caps at ground level;
//         (b) sub-pixel triangles: projected area < CULL.pxArea px² at 1280x720 / FOV 55 for a
//         camera anywhere in the playable camera cylinder (r <= CULL.rPlay, 0 <= y <= CULL.yPlay).
//         Instanced ship nodes are culled with an analytic lower-bound distance over their whole
//         flight path. CULL is exported and `stats.cull` reports processed / dropped / kept tris.
//   * NEW ASSET `mega_sky_crown` (3-node kit: sky_fan / cloud_lens / holo_ribbon), loaded in its own
//     try/catch and recorded in `missing` like every other GLB. 14 show-crown mounts are resolved
//     by `computeCrownMounts(plan, layout)` from a host-local table: 4 sky_fan on the pyramid crown
//     (r 24, y 810), 2 sky_fan on the arch tower tops (x ±240, y 480.6) + 1 cloud_lens on the arch
//     crown (y 537.5, host scale 0.98), 1 cloud_lens on the stadium hub (y 323.3), 6 holo_ribbon on
//     the six kept rimwall chords (rimwall_a x -76 / y 184, rimwall_b x +80 / y 176.9, z 16). A
//     mount whose host or kit node is missing is skipped (never floating).
//   * `showMounts` is a SUPERSET: the R9 27 records first (unchanged), then the 14 crown records
//     with `crown: true` — they are NOT added to `instances` (still the 140 R8 records).
//   * `stats.crown = { asset, ok, expected, placed, byNode, specByNode, missingNodes, tris }`.
//   * `anchors` grows with one geometry-measured crown anchor per installed crown mount (local
//     bbox top of the mounted node, world-transformed through the mount record).
//   * new exports: `SKY_CROWN_ASSET`, `SKY_CROWN_NODE_NAMES`, `SKY_CROWN_MOUNT_TABLE`,
//     `SKY_CROWN_ANCHORS`, `computeCrownMounts(plan, layout)`, `CULL`.
//
// Round 11 additions (this WP — megacity.js v6; the 140-instance table, droppedSkyline,
// layoutHash f886802a…, the 27 R9 + 14 crown showMounts and every world pose are unchanged):
//   * NIGHT GLOW BUDGET (coordinator-authorised night-only emissive budget, day/dusk = 1):
//       - seven per-group multipliers for the seven emissive `materialGroups` buckets: windows
//         (16 mega_windows atlases), ads (4 mega_ads atlases), cyan / magenta / amber / white /
//         red (the five neon_* canonical materials). All other megacity palette materials are
//         non-emissive.
//       - `plan.nightGlow = { enabled, windows, ads, cyan, magenta, amber, white, red }`
//         (static budget, DEFAULT_PLAN all 1) + live `tune = { glow, glowWindows, ... }`
//         (default 1, clamp 0..4; `glow` is a 0..1 master) + `setNightGlow(partial)`.
//       - applied on each material's `emissive` COLOUR (uniform scalar -> neon hue preserved),
//         never on `emissiveIntensity` (night_show drives the neon_* intensities and neon_life
//         the mega_ads intensity; neither touches `emissive`), so the budget composes with both.
//       - night gate w = nightF * (1 - smoothstep(0.02, 0.25, duskF)): night 1, day 0, dusk
//         reference (dayT 0.7556, duskF ~0.72) exactly 0 -> day/dusk emissive stays bit-identical;
//         at the default multipliers (all 1) the factor is exactly 1 at every hour (R10 look).
//       - live state exposed as `nightGlow` ({ enabled, weight, nightF, duskF, stormF, groups,
//         scale, effective, materials, writes }), summary in `stats.glow`.
//   * PERFORMANCE HEADROOM (for the R11 fireworks / festival-kit budget):
//       - vertex-cluster LOD grid raised: CULL.lodPx 1.2 -> 2.4, lodCellMax 1.5 -> 2.2,
//         lodAllPx 2.4 -> 3.6, lodAllCellMax 1.8 -> 2.6. Worst-case vertex error at the camera
//         envelope: hardware <= 1.2 px, far static <= 1.8 px (both inside the R10 report's own
//         "<= 2.4 px" far-static bound); the photo tripod cameras all sit well inside the
//         envelope. With the R11 festival kit mounted: hi 536,969 -> 511,567 tris (<= 520k),
//         std 439,671 -> 419,078 tris (fx + fireworks still fit 470k).
//   * NEW ASSET `mega_festival_kit` (3-node kit: mortar_pod / lantern_rig / stage_sign), loaded
//     in its own try/catch and recorded in `missing` like every other GLB (entry #20 of
//     MEGACITY_ASSETS). 14 festival mounts are resolved by `computeFestivalMounts(plan, layout)`
//     from a host-local table: 6 mortar_pod on the free second tower cap of the six kept rimwall
//     chords (x +76 top 179.2 / x -80 top 178.9), 6 lantern_rig on every other light-pylon top
//     (mega_holo_ads light_pylon node-local top 52.0), 5 stage_sign on the three megablock
//     designs with a flat roof platform (megablock_a y 300, c 420, f 640). `plan.festivalKit =
//     { enabled, skip[] }` is the trim hook.
//     Records live in `festivalMounts` (NOT in `instances`, NOT in `showMounts` — that stays
//     the exact R10 41 = 27 + 14) and each installed mount adds one bbox-top anchor to `anchors`
//     (kind mortar / lantern / sign). `stats.festival` mirrors `stats.crown`.
//   * new exports: `GLOW_GROUPS`, `GLOW_TUNE_KEYS`, `GLOW_TUNE_DEFAULT`, `GLOW_DUSK`,
//     `NIGHT_GLOW_DEFAULT`, `glowClamp`, `nightGlowWeight`, `FESTIVAL_ASSET`,
//     `FESTIVAL_NODE_NAMES`, `FESTIVAL_ANCHORS`, `FESTIVAL_MOUNT_TABLE`, `computeFestivalMounts`.
//
// Determinism: no randomness, no Date/performance clocks; every angle/scale comes from the plan
// tables below, so the instance table and `layout` are reproducible byte for byte.
//
// Plan override: `opts.plan` may carry any top-level key of DEFAULT_PLAN (`landmarks`, `maglev`,
// `ads`, `skyline`, `airships`, the R8 keys `rimwall`, `skyring`, `pyramid`, `stadium`, `arch`,
// `holotower`, `megablocks`, `flagship`, the R9 keys `showArrays` / `skyCrown`, and the R11 keys
// `nightGlow` = { enabled, <group multipliers> } / `festivalKit` = { enabled, skip[] });
// arrays replace, objects shallow-merge.  A bare array is treated as `landmarks`;
// `{ instances: [...] }` accepts the R7 megacity_plan.json row shape.
//
// Quality tier: `opts.quality === 'std'` applies QUALITY_STD before opts.plan (R7 trims +
// rimwall/pier/megablock/flagship trims) to keep the resident triangle total under the R8 budget.
//
// Returned: { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan,
//             layout, dispose, materialGroups, anchors, showMounts, tune, nightGlow,
//             setNightGlow, festivalMounts, spark }.
//   assets          — keyed by GLB name: { ok, error, instances, tris, nodes, materials }
//   instances       — one record per placed piece: { name, asset, node?, kind, x, y, z, ry, scale,
//                     sx, sy, sz, ... }
//   missing         — failed GLBs ("mega_arch") and missing kit nodes ("mega_skyring#skyring_pier")
//   droppedSkyline  — every sky_tower_XX skipped: the 8 R7 ones + the R8 collision drops
//   layout          — the pure R8 collision resolution (monuments, rimwall, skyring, megablocks,
//                     droppedSkyline detail, skipped slots, occupancy)
//   stats           — { assets, instances, draws, tris, verts, drawsByGroup, byAsset, materials,
//                       airships, flagship, droppedSkyline, nodeFallbacks, anchors, showArrays }
//   materialGroups  — { cyan, magenta, amber, white, red, windows, ads }: canonical material arrays
//   anchors         — [{ name, x, y, z, color, kind, host }] show anchor points (>= 30)
//   showMounts      — world-space records of the installed mega_show_arrays (+ sky_crown) hardware
//   tune            — live R11 night glow knobs (mutable, read every frame; default 1 = R10 look)
//   nightGlow       — live R11 glow state (weight / per-group effective + applied factors)
//   setNightGlow    — write the glow knobs from an object ({ glowWindows: .8, windows: .8, ... })
//   festivalMounts  — world-space records of the installed mega_festival_kit mounts (R11)

import * as THREE from 'three';
import { loadModel } from './assets.js';

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;

// Round 7 integration audit (m16): the authored skyline ring runs through the footprints of the
// hero megastructures at eight tower azimuths, and its dome + monolith clip the arco / spire
// podiums. Rather than re-author the GLB, megacity.js drops those eight towers and re-seats the
// dome and monolith into the free north-western window (259°–318°) around the ring.
const SKYLINE_DROP = new Set([
  'sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04',
  'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17',
]);
const SKYLINE_MOVE = { sky_landmark_dome: 288 * DEG, sky_landmark_monolith: 304 * DEG };

export const MEGACITY_ASSETS = [
  // Round 7
  'mega_spire', 'mega_arcology_a', 'mega_arcology_b', 'mega_skyline', 'mega_maglev',
  'mega_holo_ads', 'mega_airships', 'mega_gate', 'mega_refinery',
  // Round 8
  'mega_rimwall', 'mega_skyring', 'mega_pyramid', 'mega_stadium', 'mega_megablocks',
  'mega_holotower', 'mega_flagship', 'mega_arch',
  // Round 9
  'mega_show_arrays',
  // Round 10
  'mega_sky_crown',
  // Round 11
  'mega_festival_kit',
];

// Heading for a model whose +Z face should look at the pit centre from (x, z) — the same
// convention the rest of the repo uses (rotation.y = atan2(-x, -z)).
export function faceCentre(x, z) { return Math.atan2(-x, -z); }

// ───────────────────────── Round 7 placeholder table (WP m12) ─────────────────────────
// Coordinates x = east, z = south; circles (x, z, r) in metres.  Used by the R8 auto avoidance:
// `giants` are hard occupancy (a new piece may never overlap one); `skyline` lists the 20
// skyline towers that survive SKYLINE_DROP (8 of the 28 authored ones, dropped by the R7 fix)
// and are soft: a new piece that touches one skips it and records it in `droppedSkyline`.
// Radii = max(WP placeholder-table value, measured R7 megacity_plan.json footprint):
//   giants   : arco_a1 rect 374x335 corner radius 251.1 (WP 210), arco_a2 251.1*0.72 = 180.8 (WP
//              150), monolith r 55.4 (WP 32); spire 95 / arco_b 215.3 / gate 101.8 / refinery
//              214.0 / antenna 53.8 are below the WP radii; the dome stays at the WP 172 (the
//              measured 177.5 would leave no arch azimuth on the r=600 ring — see REPORT).
//   skyline  : radius_m of each tower from the R7 plan (17.5/41.2/25.0/39.6/74.5/48.0/23.8/44.3/
//              63.2/83.0/17.0/73.1/45.7/39.6/45.2/20.5/76.1/36.4/59.5/66.9).
export const R7_OCCUPANCY = {
  giants: [
    { name: 'spire', x: -300, z: -700, r: 100 },
    { name: 'arco_a1', x: 720, z: -320, r: 251.1 },
    { name: 'arco_a2', x: 980, z: 240, r: 180.8 },
    { name: 'arco_b', x: -640, z: 520, r: 230 },
    { name: 'gate', x: 170, z: 520, r: 105 },
    { name: 'refinery', x: 520, z: 160, r: 215 },
    { name: 'dome', x: 253, z: -780, r: 172 },
    { name: 'monolith', x: 459, z: -680, r: 55.4 },
    { name: 'antenna', x: -410, z: 710, r: 55 },
  ],
  skyline: [
    { name: 'sky_tower_03', x: 537, z: -640, r: 55, az: 310 },
    { name: 'sky_tower_06', x: 0, z: -830, r: 45, az: 270 },
    { name: 'sky_tower_07', x: -141, z: -801, r: 40, az: 260 },
    { name: 'sky_tower_09', x: -539, z: -642, r: 55, az: 230 },
    { name: 'sky_tower_10', x: -633, z: -531, r: 74.5, az: 220 },
    { name: 'sky_tower_11', x: -697, z: -402, r: 48, az: 210 },
    { name: 'sky_tower_12', x: -783, z: -285, r: 45, az: 200 },
    { name: 'sky_tower_13', x: -795, z: -140, r: 45, az: 190 },
    { name: 'sky_tower_14', x: -819, z: 144, r: 63.2, az: 170 },
    { name: 'sky_tower_15', x: -754, z: 275, r: 83, az: 160 },
    { name: 'sky_tower_18', x: -537, z: 640, r: 45, az: 130 },
    { name: 'sky_tower_19', x: -284, z: 780, r: 73.1, az: 110 },
    { name: 'sky_tower_20', x: -143, z: 810, r: 50, az: 100 },
    { name: 'sky_tower_21', x: 0, z: 816, r: 45, az: 90 },
    { name: 'sky_tower_22', x: 142, z: 803, r: 45.2, az: 80 },
    { name: 'sky_tower_23', x: 285, z: 782, r: 45, az: 70 },
    { name: 'sky_tower_24', x: 523, z: 623, r: 76.1, az: 50 },
    { name: 'sky_tower_25', x: 638, z: 535, r: 45, az: 40 },
    { name: 'sky_tower_26', x: 706, z: 408, r: 59.5, az: 30 },
    { name: 'sky_tower_27', x: 776, z: 282, r: 66.9, az: 20 },
  ],
};

// Agreed nominal footprint radii of the R8 pieces (WP m12) — the "新件约定半径".
//   pyramid / stadium / holotower: circles at `ring`; arch: tangential 540×90 footprint at `ring`;
//   megablocks: circles (design half-diagonals from the 70–120 × 50–80 m WP envelope: a..f).
// Agreed nominal footprint radii of the R8 pieces (WP m12) — the "新件约定半径":
//   pyramid / stadium / holotower: circles at `ring`; arch: tangential 540×90 footprint at `ring`;
//   rimwall: 228×48 chords on the r=440 ring; skyring: r=264 ring, y=96; megablocks: circles whose
//   designRadii are the measured half-diagonals of megablock_a..f (67.0 / 62.7 / 62.6 / 54.9 /
//   68.6 / 69.6 m — the WP envelope is 70–120 × 50–80 m, half-diagonal 43–72).
export const R8_NOMINAL = {
  pyramid: { ring: 640, r: 180 },
  stadium: { ring: 620, r: 185 },
  arch: { ring: 600, halfSpan: 270, halfDepth: 45, r: 260 },
  holotower: { ring: 560, r: 80 },
  megablock: { r: 67, designRadii: [67, 63, 63, 55, 69, 70], band: [540, 650] },
  lightPylon: 13,
};

export const DEFAULT_PLAN = {
  // Whole-GLB landmarks. ry omitted => faceCentre(x, z); ryOffset adds; ryFrom copies another entry.
  landmarks: [
    { name: 'spire', asset: 'mega_spire', x: -300, y: 0, z: -700, ry: 0, scale: 1 },
    { name: 'arcology_a_1', asset: 'mega_arcology_a', x: 720, y: 0, z: -320, scale: 1 },
    { name: 'arcology_a_2', asset: 'mega_arcology_a', x: 980, y: 0, z: 240, scale: 0.72, ryFrom: 'arcology_a_1' },
    { name: 'arcology_b', asset: 'mega_arcology_b', x: -640, y: 0, z: 520, ryOffset: Math.PI / 2, scale: 1 },
    { name: 'gate', asset: 'mega_gate', x: 170, y: 0, z: 520, scale: 1 },
    { name: 'refinery', asset: 'mega_refinery', x: 520, y: 0, z: 160, scale: 1 },
    { name: 'skyline', asset: 'mega_skyline', x: 0, y: 0, z: 0, ry: 0, scale: 1 },
  ],
  maglev: {
    spanLength: 120,           // maglev_span geometry is authored x ∈ [-60, 60]
    rings: [
      { radius: 340, y: 24, startAngle: 0, segments: 0, pylonEvery: 2, pylonScaleY: 1 },
      { radius: 372, y: 32, startAngle: 8 * DEG, segments: 0, pylonEvery: 2, pylonScaleY: 32 / 24 },
    ],
    // y: null => the ring deck height (24 m) minus the station node's measured deck height.
    stations: [
      { angle: 30 * DEG, radius: 340, y: null },
      { angle: 210 * DEG, radius: 340, y: null },
    ],
    stationDeckY: null,        // explicit local deck height override (m above node origin)
  },
  // holo-ad kit: azimuths in the xz-plane, r from the origin, facing the pit centre.
  // R8: billboard_c moves 455 -> 392 (inside the rimwall, r 401..463) and the light-pylon outer
  // ring 480 -> 492 (clears the rimwall's outer corners at r 463.2).
  ads: {
    billboard_a: { node: 'billboard_a', count: 6, radius: 315, startAngle: 0, step: 60 * DEG, scale: [1.00, 1.08, 0.94, 1.12, 1.04, 0.97] },
    billboard_b: { node: 'billboard_b', count: 4, radius: 400, startAngle: 30 * DEG, step: 90 * DEG, scale: [1.05, 0.92, 1.10, 0.98] },
    billboard_c: { node: 'billboard_c', count: 2, radius: 392, angles: [100 * DEG, 280 * DEG], scale: [1.00, 1.06] },
    neon_arch: { node: 'neon_arch', count: 4, radius: 300, startAngle: 45 * DEG, step: 90 * DEG, scale: [1.00, 1.08, 0.95, 1.05] },
    // 12 light pylons on the 300 / 492 m rings. R8 integration: three outer pylons that landed on
    // the new colossi moved — 105° (was 492 m) now sits inside at 300 m (clear of the pyramid),
    // 165° inside at 300 m (clear of the holotower), and the 225° outer pylon re-seated at 250°
    // (clear of the stadium at 210°). Explicit angles keep every other slot at its R7 pose.
    light_pylon: { node: 'light_pylon', count: 12,
      angles: [15, 45, 75, 105, 135, 165, 195, 250, 255, 285, 315, 345].map(d => d * DEG),
      radii: [300, 492, 300, 300, 492, 300, 300, 492, 300, 492, 492, 492],
      scale: [0.90, 1.10, 0.96, 1.14, 1.02, 0.92, 1.12, 0.98, 1.06, 0.90, 1.15, 1.00] },
  },
  // mega_skyline ring: towerStride 1 = every authored tower; 2 = every other sky_tower_XX
  // (the std quality preset, ~-10k tris; the 3 ring landmarks are never skipped).
  skyline: { towerStride: 1 },
  // Airship fleet. mode: 'orbit' (circle through the placement point, tangent heading),
  // 'pingpong' (straight A->B->A, 3–6 m/s) or 'static' (hover + bob). Bob 1–2 m at 0.1 Hz.
  airships: [
    { name: 'airship_a_1', node: 'airship_a', mode: 'orbit', x: 120, y: 250, z: -420, speed: 4.5, direction: 1, bob: 1.5, bobHz: 0.1, phase: 0, headingOffset: 0 },
    { name: 'airship_a_2', node: 'airship_a', mode: 'static', x: -430, y: 310, z: 180, bob: 1.2, bobHz: 0.1, phase: 1.1, headingOffset: 0 },
    { name: 'airship_b_1', node: 'airship_b', mode: 'pingpong', x: 430, y: 190, z: 320, tx: 250, ty: 196, tz: 600, speed: 5.0, bob: 1.2, bobHz: 0.1, phase: 0.7, headingOffset: 0 },
    { name: 'airship_b_2', node: 'airship_b', mode: 'orbit', x: -150, y: 280, z: 520, speed: 3.5, direction: -1, bob: 1.6, bobHz: 0.1, phase: 2.1, headingOffset: 0 },
  ],

  // ── Round 8 ────────────────────────────────────────────────────────────────────────────────
  // Ring-city wall: 12 chord modules whose ENDS lie on the r=440 ring; centre at R·cos(π/12).
  // radial band [401.0, 463.2]: clears billboard_b (out 405.7 at the joints), billboard_c (398),
  // the light-pylon ring at 492 (inner 479) and the maglev rings (outer 385).
  rimwall: {
    segments: 12, startAngle: 15 * DEG, step: 30 * DEG, radius: 440,
    length: 228, halfDepth: 24, nodes: ['rimwall_a', 'rimwall_b'], skip: [],
  },
  // Ring-pit halo viaduct: 12 spans (ends on r=264, y=96) + 6 piers at the span centres (y=0..96).
  skyring: {
    segments: 12, startAngle: 15 * DEG, step: 30 * DEG, radius: 264, y: 96,
    spanLength: 136, spanNode: 'skyring_span', pierNode: 'skyring_pier',
    pierIndices: [0, 2, 4, 6, 8, 10], pierY: 0,
  },
  // Mid-ring colossi: candidate lists in WP order; the first hard-clear candidate wins, else the
  // first R7-clean candidate nudged ±1° up to maxNudge (deg) until hard-clear.
  pyramid: { asset: 'mega_pyramid', node: 'pyramid_assembly', ring: 640, radius: 180, height: 840, candidates: [100, 200, 290], maxNudge: 12, y: 0, scale: 1 },
  stadium: { asset: 'mega_stadium', node: 'stadium_assembly', ring: 620, radius: 185, height: 400, candidates: [210, 290, 150, 60], maxNudge: 12, y: 0, scale: 1 },
  // R8 integration: scale 0.98 (measured arch hull 273×49.4 → 267.5×48.4) and 255° as an explicit
  // candidate so the arch clears both the stadium (210°) and the moved dome (288°) on the r=600 ring.
  arch: { asset: 'mega_arch', node: 'arch_assembly', ring: 600, halfSpan: 270, halfDepth: 45, radius: 260, height: 520, candidates: [160, 250, 255, 100, 320], maxNudge: 12, y: 0, scale: 0.98 },
  holotower: { asset: 'mega_holotower', node: 'holotower_assembly', ring: 560, radius: 80, height: 430, candidates: [55, 230, 160, 10, 345], maxNudge: 12, y: 0, scale: 1 },
  // Cyber megablocks: 12 candidate slots (azimuths, WP order), designs cycle a..f by placement
  // order. Each slot is tried at radius `radiusPreference` (within `band`) at its azimuth, then
  // ±1°..±maxShift; a slot that cannot be placed is skipped (`maxCount` 0 = as many as fit).
  // designRadii[a..f] = the measured half-diagonal (max horizontal radius) of megablock_a..f
  // (67.0 / 62.7 / 62.6 / 54.9 / 68.6 / 69.6 m; WP envelope 70–120 × 50–80).
  megablocks: {
    asset: 'mega_megablocks',
    nodes: ['megablock_a', 'megablock_b', 'megablock_c', 'megablock_d', 'megablock_e', 'megablock_f'],
    designRadii: [67, 63, 63, 55, 69, 70],
    radius: 67, band: [540, 650], margin: 3, maxShift: 60, maxCount: 0,
    slots: [340, 15, 110, 150, 185, 235, 285, 30, 205, 265, 75, 120],
    radiusPreference: [560, 580, 600, 620, 640, 650, 540, 550, 570, 590, 610, 630],
    skip: [],
  },
  // Flagship squad: 420 m mothership "Leviathan". ship #1 orbits (150, 380, -300) at 3.5 m/s
  // (orbit radius 335.41 m, CCW), ship #2 hovers at (-160, 470, 60) bobbing ±2 m @ 0.1 Hz.
  // R8 integration: the escorts moved off the hull — escort #1 now trails ship #1 by 46° (arc
  // 269 m > mothership half-length 210 + escort half-length 31) instead of 14° (82 m, inside the
  // hull), and ship #2 / escort #2 were re-seated clear of the holotower and megablock_d.
  flagship: {
    asset: 'mega_flagship',
    ships: [
      { name: 'mothership_a_1', node: 'mothership_a', mode: 'orbit', x: 150, y: 380, z: -300, speed: 3.5, direction: 1, bob: 1.5, bobHz: 0.1, phase: 0, headingOffset: 0 },
      { name: 'mothership_a_2', node: 'mothership_a', mode: 'static', x: -160, y: 470, z: 60, bob: 2, bobHz: 0.1, phase: 0.6, headingOffset: 0 },
    ],
    escorts: [
      { name: 'escort_a_1', node: 'escort_a', mode: 'orbit', x: -111.6032, y: 372, z: -316.2985, speed: 3.5, direction: 1, bob: 1.5, bobHz: 0.1, phase: 0.35, headingOffset: 0 },
      { name: 'escort_a_2', node: 'escort_a', mode: 'static', x: 90, y: 462, z: 170, bob: 2, bobHz: 0.1, phase: 1.7, headingOffset: 0 },
    ],
  },

  // Round 9 show hardware (mega_show_arrays): mounts are resolved from the host placements by
  // computeShowMounts(). `enabled: false` disables the kit; `skip` drops mounts by mount name,
  // host name or node name (e.g. 'beam_pod') — a ready-made quality trim hook.
  showArrays: { enabled: true, skip: [] },

  // Round 10 sky-crown light rig (mega_sky_crown): 14 mounts are resolved from the host placements
  // by computeCrownMounts(). `enabled: false` disables the kit; `skip` drops mounts by mount name,
  // host name or node name ('sky_fan' / 'cloud_lens' / 'holo_ribbon') — a quality trim hook.
  skyCrown: { enabled: true, skip: [] },

  // Round 11 night glow budget (coordinator-authorised): night-only emissive group multipliers
  // for the seven emissive materialGroups buckets. enabled:false disables the whole budget;
  // every multiplier is a scalar on the group's emissive colour (hue preserved), clamp 0..4.
  // Defaults (all 1) are the exact R10 look at every hour; day / dusk are always 1 regardless.
  nightGlow: { enabled: true, windows: 1, ads: 1, cyan: 1, magenta: 1, amber: 1, white: 1, red: 1 },

  // Round 11 festival kit (mega_festival_kit): 14 mounts are resolved from the host placements
  // by computeFestivalMounts(). enabled:false disables the kit; skip drops mounts by mount name,
  // host name or node name ('mortar_pod' / 'lantern_rig' / 'stage_sign') — a quality trim hook.
  festivalKit: { enabled: true, skip: [] },
};

// ───────────────────────── plan plumbing ─────────────────────────

function copySection(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    if (Array.isArray(v)) out[k] = v.map((e) => (e && typeof e === 'object' ? { ...e } : e));
    else if (v && typeof v === 'object') out[k] = { ...v };
    else out[k] = v;
  }
  return out;
}

function clonePlan(src) {
  const ads = {};
  for (const [k, v] of Object.entries(src.ads)) {
    const c = { ...v };
    if (Array.isArray(v.angles)) c.angles = v.angles.slice();
    if (Array.isArray(v.scale)) c.scale = v.scale.slice();
    if (Array.isArray(v.radii)) c.radii = v.radii.slice();
    ads[k] = c;
  }
  return {
    landmarks: src.landmarks.map((o) => ({ ...o })),
    maglev: { ...src.maglev, rings: src.maglev.rings.map((o) => ({ ...o })), stations: src.maglev.stations.map((o) => ({ ...o })) },
    ads,
    skyline: { ...src.skyline, ...(Array.isArray(src.skyline.dropNodes) ? { dropNodes: src.skyline.dropNodes.slice() } : {}) },
    airships: src.airships.map((o) => ({ ...o })),
    rimwall: copySection(src.rimwall),
    skyring: copySection(src.skyring),
    pyramid: copySection(src.pyramid),
    stadium: copySection(src.stadium),
    arch: copySection(src.arch),
    holotower: copySection(src.holotower),
    megablocks: copySection(src.megablocks),
    flagship: { ...src.flagship, ships: src.flagship.ships.map((o) => ({ ...o })), escorts: src.flagship.escorts.map((o) => ({ ...o })) },
    showArrays: { ...(src.showArrays || { enabled: true, skip: [] }), ...(Array.isArray(src.showArrays && src.showArrays.skip) ? { skip: src.showArrays.skip.slice() } : {}) },
    skyCrown: { ...(src.skyCrown || { enabled: true, skip: [] }), ...(Array.isArray(src.skyCrown && src.skyCrown.skip) ? { skip: src.skyCrown.skip.slice() } : {}) },
    nightGlow: { ...NIGHT_GLOW_DEFAULT, ...(src.nightGlow || {}) },
    festivalKit: { ...(src.festivalKit || { enabled: true, skip: [] }), ...(Array.isArray(src.festivalKit && src.festivalKit.skip) ? { skip: src.festivalKit.skip.slice() } : {}) },
  };
}

const stripMega = (s) => String(s || '').replace(/^mega_/, '');

function applyInstanceList(plan, list) {
  const used = new Set();
  for (const e of list) {
    if (!e || typeof e !== 'object') continue;
    const en = e.name != null ? String(e.name) : '';
    const ea = e.asset != null ? String(e.asset) : '';
    let hit = null;
    for (const lm of plan.landmarks) {
      if (used.has(lm)) continue;
      if (en && (en === lm.name || en === lm.asset || stripMega(en) === stripMega(lm.name) || stripMega(en) === stripMega(lm.asset))) { hit = lm; break; }
      if (!hit && ea && (ea === lm.asset || stripMega(ea) === stripMega(lm.asset))) hit = lm;
    }
    if (!hit) continue;
    used.add(hit);
    if (Number.isFinite(e.x)) hit.x = e.x;
    if (Number.isFinite(e.y)) hit.y = e.y;
    if (Number.isFinite(e.z)) hit.z = e.z;
    if (Number.isFinite(e.scale)) hit.scale = e.scale;
    if (Number.isFinite(e.s)) hit.scale = e.s;
    if (Number.isFinite(e.ry)) {
      // A row whose ry is just faceCentre(x,z) carries no heading decision: leave the default
      // resolution alone so a ryFrom landmark (arcology_a_2 "同朝向") keeps its copied heading
      // when the whole m16 megacity_plan.json is passed through. Any non-default ry is applied.
      const fc = faceCentre(hit.x || 0, hit.z || 0);
      let d = Math.abs(e.ry - fc) % (Math.PI * 2);
      if (d > Math.PI) d = Math.PI * 2 - d;
      // ryOffset is still added afterwards in the landmark loop, so store the base heading here.
      if (d > 1e-5) { hit.ry = e.ry - (Number.isFinite(hit.ryOffset) ? hit.ryOffset : 0); delete hit.ryFrom; }
    }
  }
}

const R8_OBJECT_KEYS = ['rimwall', 'skyring', 'pyramid', 'stadium', 'arch', 'holotower', 'megablocks', 'flagship'];
const R9_OBJECT_KEYS = ['showArrays', 'skyCrown'];
const R10_OBJECT_KEYS = ['nightGlow', 'festivalKit'];

function applyPlanOverride(plan, override) {
  if (!override || typeof override !== 'object') return plan;
  if (Array.isArray(override)) { plan.landmarks = override.map((o) => ({ ...o })); return plan; }
  if (Array.isArray(override.landmarks)) plan.landmarks = override.landmarks.map((o) => ({ ...o }));
  if (override.maglev && typeof override.maglev === 'object') {
    const mg = override.maglev;
    plan.maglev = { ...plan.maglev, ...mg };
    if (Array.isArray(mg.rings)) plan.maglev.rings = mg.rings.map((o) => ({ ...o }));
    else plan.maglev.rings = plan.maglev.rings.map((o) => ({ ...o }));
    if (Array.isArray(mg.stations)) plan.maglev.stations = mg.stations.map((o) => ({ ...o }));
    else plan.maglev.stations = plan.maglev.stations.map((o) => ({ ...o }));
  }
  if (override.ads && typeof override.ads === 'object') {
    for (const [k, v] of Object.entries(override.ads)) {
      if (!v || typeof v !== 'object') continue;
      const base = plan.ads[k] || { node: k };
      const merged = { ...base, ...v };
      if (Array.isArray(merged.angles)) merged.angles = merged.angles.slice();
      if (Array.isArray(merged.scale)) merged.scale = merged.scale.slice();
      if (Array.isArray(merged.radii)) merged.radii = merged.radii.slice();
      plan.ads[k] = merged;
    }
  }
  if (override.skyline && typeof override.skyline === 'object') {
    plan.skyline = { ...plan.skyline, ...override.skyline };
    if (Array.isArray(plan.skyline.dropNodes)) plan.skyline.dropNodes = plan.skyline.dropNodes.slice();
  }
  if (Array.isArray(override.airships)) plan.airships = override.airships.map((o) => ({ ...o }));
  for (const key of [...R8_OBJECT_KEYS, ...R9_OBJECT_KEYS, ...R10_OBJECT_KEYS]) {
    const v = override[key];
    if (!v || typeof v !== 'object') continue;
    if (key === 'flagship') {
      plan.flagship = { ...plan.flagship, ...v };
      if (Array.isArray(v.ships)) plan.flagship.ships = v.ships.map((o) => ({ ...o }));
      if (Array.isArray(v.escorts)) plan.flagship.escorts = v.escorts.map((o) => ({ ...o }));
      continue;
    }
    const merged = { ...plan[key], ...v };
    for (const [k2, v2] of Object.entries(v)) if (Array.isArray(v2)) merged[k2] = v2.slice();
    plan[key] = merged;
  }
  if (Array.isArray(override.instances)) applyInstanceList(plan, override.instances);
  return plan;
}

// Optional quality tier on top of the standard plan (opts.quality). Default (undefined / 'hi' /
// 'ultra') is the untouched standard plan; 'std' trims the repeat-heavy / least load-bearing
// pieces. R7 trims: every other non-hero skyline tower, 8 of 12 light pylons, 2 of 4 billboard_b,
// and the two airship_a ships only. R8 trims: half of the collision-kept rimwall chords, every
// other skyring pier, 5 of the 10 megablocks, and the second mothership + its escort.
const QUALITY_STD = {
  skyline: { towerStride: 2 },
  ads: {
    light_pylon: { count: 8, startAngle: 15 * DEG, step: 45 * DEG, radii: [300, 492] },
    billboard_b: { count: 2, startAngle: 30 * DEG, step: 180 * DEG },
  },
  airships: [DEFAULT_PLAN.airships[0], DEFAULT_PLAN.airships[1]],
  rimwall: { skip: [3, 5, 9] },              // of the 6 collision-kept chords keeps 4 / 8 / 10
  skyring: { pierIndices: [0, 4, 8] },
  megablocks: { maxCount: 5 },
  flagship: { ships: [DEFAULT_PLAN.flagship.ships[0]], escorts: [DEFAULT_PLAN.flagship.escorts[0]] },
};

// ───────────────────────── geometry batching ─────────────────────────

// Two materials merge only when every render-relevant authored value matches; texture maps are
// identified by uuid so each GLB's generated mega_windows / mega_ads atlas keeps its own draw.
// The five shared neon_* palette names are the exception: rule 7 fixes their name and emission,
// and the authors jittered the (near-black) base colour / metalness / roughness slightly between
// GLBs (measured: mega_skyline neon_cyan m0 r.45 vs mega_maglev m.2 r.30 vs mega_gate r.35). The
// emission carries the look, so neon_* merge on name + emissive colour/strength alone — one draw
// per neon colour for the whole city instead of one per (GLB, colour).
const NEON_PALETTE = new Set(['neon_cyan', 'neon_magenta', 'neon_amber', 'neon_white', 'neon_red']);
// R10: the six shared construction palette names merge on name across GLBs too (the measured
// variants differ only in `side`: mega_arch / mega_gate / mega_show_arrays authored DoubleSide
// copies, every other GLB FrontSide). `side` is therefore not part of the signature for any
// palette name; canonicalMaterial() upgrades the canonical bucket material to DoubleSide when
// any source is DoubleSide, so a face that was drawn in R9 is still drawn.
const PALETTE_SHARED = new Set(['mega_dark', 'mega_steel', 'mega_hull', 'mega_trim', 'mega_glass', 'mega_rust']);
function materialSignature(m) {
  if (!m) return 'null';
  const c = m.color, e = m.emissive;
  const em = e ? `${e.r.toFixed(3)},${e.g.toFixed(3)},${e.b.toFixed(3)}` : '';
  if (NEON_PALETTE.has(m.name)) {
    return `neon|${m.name}|e${em}|ei${(m.emissiveIntensity ?? 1).toFixed(3)}|o${(m.opacity ?? 1).toFixed(2)}|t${m.transparent ? 1 : 0}`;
  }
  let s = `${m.type || ''}|${m.name || ''}`;
  s += '|' + (c ? `${c.r.toFixed(3)},${c.g.toFixed(3)},${c.b.toFixed(3)}` : '');
  s += '|' + em;
  s += `|${(m.emissiveIntensity ?? 1).toFixed(3)}|${(m.metalness ?? 0).toFixed(3)}|${(m.roughness ?? 0).toFixed(3)}`;
  s += `|${(m.opacity ?? 1).toFixed(2)}|${m.transparent ? 1 : 0}|${m.vertexColors ? 1 : 0}`;
  if (!PALETTE_SHARED.has(m.name)) s += `|s${m.side ?? 0}`;
  for (const k of ['map', 'emissiveMap', 'normalMap', 'metalnessMap', 'roughnessMap', 'aoMap', 'alphaMap']) {
    if (m[k]) s += `|${k}:${m[k].uuid}`;
  }
  return s;
}
// One canonical material per signature. If a later source of the same signature is DoubleSide
// (mega_arch / mega_gate / mega_show_arrays) the canonical is upgraded so the union of visible
// faces is a superset of R9. FrontSide sources stay FrontSide when nothing is double-sided.
function canonicalMaterial(canonical, material) {
  const sig = materialSignature(material);
  let canon = canonical.get(sig);
  if (!canon) { canon = material; canonical.set(sig, canon); }
  if (material.side === THREE.DoubleSide && canon.side !== THREE.DoubleSide) canon.side = THREE.DoubleSide;
  return { sig, canon };
}

const _mA = new THREE.Matrix4();
const _mB = new THREE.Matrix4();
const _mInv = new THREE.Matrix4();
const _vA = new THREE.Vector3();
const _vB = new THREE.Vector3();
const _qA = new THREE.Quaternion();
const _pA = new THREE.Vector3();
const _sA = new THREE.Vector3();
const Y_AXIS = new THREE.Vector3(0, 1, 0);

function placementMatrix(p) {
  const sx = p.sx ?? p.scale ?? 1;
  const sy = p.sy ?? p.scale ?? 1;
  const sz = p.sz ?? p.scale ?? 1;
  _qA.setFromAxisAngle(Y_AXIS, p.ry || 0);
  _pA.set(p.x || 0, p.y || 0, p.z || 0);
  _sA.set(sx, sy, sz);
  return new THREE.Matrix4().compose(_pA, _qA, _sA);
}

// ───────────────────────── Round 10 screen-space cull + LOD ─────────────────────────
// Three geometry filters run at assembly time (world-space for the baked static batch, the
// analytic flight-path envelope for the instanced ships). None of them can remove a pixel that is
// visible from the normal gameplay camera envelope:
//   * floor      every placed chunk is world-space. The crater floor around the ring was sampled
//                with surfaceAt() over r 265..800 on all azimuths: its lowest point is -27.8 m, so
//                a triangle with max(y) < CULL.floorY (-30) is buried everywhere; a downward-facing
//                triangle whose highest vertex is below CULL.bottomY (1 m) is a plinth bottom cap.
//   * sub-pixel  projected triangle area at 1280x720 / vertical FOV CULL.fov (55 deg = the
//                gameplay FOV; the camera runs 55–60 and 55 gives the larger pixel footprint) for a
//                camera anywhere in the playable camera envelope: r <= CULL.rPlay (252 =
//                PLAYFIELD_R RIM.face 240 + 12 m chase offset) and 0 <= y <= CULL.yPlay (80 m; the
//                chase camera rides ~5–15 m and a standard photo tripod stays below 30 m). dmin is
//                the distance from the triangle centroid to that cylinder. A triangle smaller than
//                CULL.pxArea px² cannot cover a pixel; long slivers (max edge >= sliverEdgePx px)
//                survive unless area < tinyPxArea px² (a 3 m neon wire stays a line of pixels).
//   * ships      the instanced airship / flagship nodes are culled against an analytic lower bound
//                of the distance to that cylinder over their ENTIRE flight path (orbit radius,
//                ping-pong segment, static pose, bob amplitude), never the current pose.
//   * vertex-cluster LOD — the two authored show-hardware kits are dense lens / lattice detail
//                that is sub-pixel at their mount distance. A lens/emitter node is clustered on a
//                grid of CULL.lodPx px at the mount's closest camera distance (cap lodCellMax m);
//                every static asset chunk is clustered on a grid of CULL.lodAllPx px at the chunk's
//                closest vertex distance (cap lodAllCellMax m, 0 = off). Vertices snap to their
//                cell average; collapsed triangles are dropped. Worst-case position error is half
//                a cell = <= 1.2 px (hardware) / <= 2.4 px (far static chunks) at the envelope.
// `stats.cull` reports the bookkeeping: processed (triangles entering the sub-pixel cull, i.e.
// after LOD), kept, dropped = droppedGround + droppedSubpixel, lodProcessed / lodKept.
export const CULL = {
  rPlay: 252,
  yPlay: 80,
  fov: 55,
  h: 720,
  pxArea: 1.0,
  tinyPxArea: 0.15,
  sliverEdgePx: 2.0,
  floorY: -30,
  bottomY: 1.0,
  bottomNy: -0.25,
  lodPx: 2.4,           // R11: was 1.2 — show/festival hardware cluster grid (<= 1.2 px at the envelope)
  lodCellMax: 2.2,      // R11: was 1.5
  lodAllPx: 3.6,        // R11: was 2.4 — far static cluster grid (<= 1.8 px at the envelope)
  lodAllCellMax: 2.6,   // R11: was 1.8
};
const _CULL_MPX = 2 * Math.tan((CULL.fov * Math.PI / 180) / 2) / CULL.h;
function makeCullStats() { return { processed: 0, kept: 0, dropped: 0, droppedGround: 0, droppedSubpixel: 0, lodProcessed: 0, lodKept: 0 }; }

// static world chunks: distance from the triangle centroid to the playable camera cylinder.
const STATIC_CULL = {
  kind: 'static',
  ground: true,
  dmin(mx, my, mz) {
    const rr = Math.sqrt(mx * mx + mz * mz);
    const hx = rr > CULL.rPlay ? rr - CULL.rPlay : 0;
    const vy = my > CULL.yPlay ? my - CULL.yPlay : (my < 0 ? -my : 0);
    const d = Math.sqrt(hx * hx + vy * vy);
    return d < 1 ? 1 : d;
  },
};
// minimum horizontal distance of a ship origin to the world origin over its whole flight path
function shipPathRadius(s) {
  const x = s.x || 0, z = s.z || 0;
  if ((s.mode || 'orbit') === 'pingpong') {
    const tx = s.tx ?? x, tz = s.tz ?? z;
    const dx = tx - x, dz = tz - z, L2 = dx * dx + dz * dz;
    let f = L2 > 1e-12 ? -(x * dx + z * dz) / L2 : 0;
    f = Math.max(0, Math.min(1, f));
    return Math.hypot(x + dx * f, z + dz * f);
  }
  return Math.hypot(x, z);
}
function shipPathMinY(s) {
  const y = s.y || 0;
  const bob = Number.isFinite(s.bob) ? s.bob : 1.5;
  if ((s.mode || 'orbit') === 'pingpong') return Math.min(y, s.ty ?? y) - bob;
  return y - bob;
}
// node-local ship geometry: triangle rho (rotation-invariant horizontal offset) and lowest local y
// give a conservative minimum distance to the playable cylinder over every ship of the type.
function makeShipCullCtx(ships) {
  const env = ships.map((s) => ({ rBase: shipPathRadius(s), yMin: shipPathMinY(s) }));
  return {
    kind: 'ships',
    ground: false,
    dmin(mx, my, mz, ax, ay, az, bx, by, bz, cx, cy, cz) {
      const rho = Math.max(Math.hypot(ax, az), Math.hypot(bx, bz), Math.hypot(cx, cz));
      const ly = Math.min(ay, by, cy);
      let best = Infinity;
      for (let i = 0; i < env.length; i++) {
        const e = env[i];
        const rmin = Math.max(0, e.rBase - rho);
        const hx = rmin > CULL.rPlay ? rmin - CULL.rPlay : 0;
        const wy = e.yMin + ly;
        const vy = wy > CULL.yPlay ? wy - CULL.yPlay : (wy < 0 ? -wy : 0);
        const d = Math.sqrt(hx * hx + vy * vy);
        if (d < best) best = d;
      }
      return best < 1 ? 1 : best;
    },
  };
}

// World-space chunk filter. Returns the same chunk when nothing is dropped, a compacted chunk
// when some triangles are dropped, or null when the chunk is empty.
function cullChunk(chunk, ctx, stats, mult) {
  if (!ctx || !chunk || !stats) return chunk;
  const { pos, nrm, uv, idx, count, indexCount } = chunk;
  const nTri = indexCount / 3;
  if (!nTri) return chunk;
  const keep = new Uint8Array(nTri);
  let kept = 0;
  const mpx = _CULL_MPX;
  for (let t = 0; t < nTri; t++) {
    const i0 = idx[t * 3], i1 = idx[t * 3 + 1], i2 = idx[t * 3 + 2];
    const ax = pos[i0 * 3], ay = pos[i0 * 3 + 1], az = pos[i0 * 3 + 2];
    const bx = pos[i1 * 3], by = pos[i1 * 3 + 1], bz = pos[i1 * 3 + 2];
    const cx = pos[i2 * 3], cy = pos[i2 * 3 + 1], cz = pos[i2 * 3 + 2];
    const e1x = bx - ax, e1y = by - ay, e1z = bz - az;
    const e2x = cx - ax, e2y = cy - ay, e2z = cz - az;
    const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
    const len = Math.sqrt(nx * nx + ny * ny + nz * nz);
    let drop = 0;
    if (ctx.ground) {
      const maxY = Math.max(ay, by, cy);
      if (maxY < CULL.floorY) drop = 1;
      else if (maxY < CULL.bottomY && len > 1e-12 && ny / len < CULL.bottomNy) drop = 1;
    }
    if (!drop) {
      const mx = (ax + bx + cx) / 3, my = (ay + by + cy) / 3, mz = (az + bz + cz) / 3;
      const d = ctx.dmin(mx, my, mz, ax, ay, az, bx, by, bz, cx, cy, cz);
      const px = mpx * d;
      const pxArea = 0.5 * len / (px * px);
      if (pxArea < CULL.pxArea) {
        const e1 = Math.sqrt(e1x * e1x + e1y * e1y + e1z * e1z);
        const e2 = Math.sqrt(e2x * e2x + e2y * e2y + e2z * e2z);
        const e3x = cx - bx, e3y = cy - by, e3z = cz - bz;
        const e3 = Math.sqrt(e3x * e3x + e3y * e3y + e3z * e3z);
        const maxE = Math.max(e1, e2, e3);
        if (pxArea < CULL.tinyPxArea || maxE < CULL.sliverEdgePx * px) drop = 2;
      }
    }
    if (drop) {
      stats.processed += mult; stats.dropped += mult;
      if (drop === 1) stats.droppedGround += mult; else stats.droppedSubpixel += mult;
      continue;
    }
    keep[t] = 1; kept++;
  }
  stats.processed += kept * mult; stats.kept += kept * mult;
  if (kept === nTri) return chunk;
  if (kept === 0) return null;
  // compact: copy only the vertices referenced by kept triangles
  const remap = new Int32Array(count).fill(-1);
  const outPos = new Float32Array(kept * 9);
  const outNrm = new Float32Array(kept * 9);
  const outUv = new Float32Array(kept * 6);
  const outIdx = new Uint32Array(kept * 3);
  let vc = 0, io = 0;
  for (let t = 0; t < nTri; t++) {
    if (!keep[t]) continue;
    for (let k = 0; k < 3; k++) {
      const src = idx[t * 3 + k];
      let ni = remap[src];
      if (ni < 0) {
        ni = remap[src] = vc++;
        outPos[ni * 3] = pos[src * 3]; outPos[ni * 3 + 1] = pos[src * 3 + 1]; outPos[ni * 3 + 2] = pos[src * 3 + 2];
        outNrm[ni * 3] = nrm[src * 3]; outNrm[ni * 3 + 1] = nrm[src * 3 + 1]; outNrm[ni * 3 + 2] = nrm[src * 3 + 2];
        outUv[ni * 2] = uv[src * 2]; outUv[ni * 2 + 1] = uv[src * 2 + 1];
      }
      outIdx[io++] = ni;
    }
  }
  return {
    pos: outPos.slice(0, vc * 3), nrm: outNrm.slice(0, vc * 3), uv: outUv.slice(0, vc * 2),
    idx: outIdx, count: vc, indexCount: kept * 3,
  };
}

// Distance-aware vertex clustering (grid snap) for small show-hardware props. Vertices are
// bucketed into cells of `cell` metres, replaced by their average position / normal / uv, and
// triangles that collapse (two corners in one cell) are dropped. Position error <= ~cell/2, i.e.
// <= ~0.5 px at the mount's closest camera distance when cell = CULL.lodPx * dmin * m-per-px.
function clusterChunk(chunk, cell) {
  if (!chunk || !(cell > 1e-3)) return chunk;
  const { pos, nrm, uv, idx, count, indexCount } = chunk;
  const inv = 1 / cell;
  const map = new Map();
  const vmap = new Int32Array(count);
  const buckets = [];                 // { x,y,z, nx,ny,nz, u,v, n }
  for (let i = 0; i < count; i++) {
    const x = pos[i * 3], y = pos[i * 3 + 1], z = pos[i * 3 + 2];
    const key = `${Math.floor(x * inv)},${Math.floor(y * inv)},${Math.floor(z * inv)}`;
    let bi = map.get(key);
    if (bi === undefined) {
      bi = buckets.length; map.set(key, bi);
      buckets.push({ x: 0, y: 0, z: 0, nx: 0, ny: 0, nz: 0, u: 0, v: 0, n: 0, fx: 0, fy: 0, fz: 0 });
    }
    vmap[i] = bi;
    const b = buckets[bi];
    // Remember the first vertex normal of the cell: a cluster of two back-to-back faces (thin
    // plates) cancels to a zero sum, and a zero normal in a MeshStandardMaterial turns into
    // normalize(0) = NaN in the fragment shader. At 720p the bloom mip chain then spreads that
    // one NaN over the whole frame (the hub view went fully black before this fallback).
    if (b.n === 0) { b.fx = nrm[i * 3]; b.fy = nrm[i * 3 + 1]; b.fz = nrm[i * 3 + 2]; }
    b.x += x; b.y += y; b.z += z;
    b.nx += nrm[i * 3]; b.ny += nrm[i * 3 + 1]; b.nz += nrm[i * 3 + 2];
    b.u += uv[i * 2]; b.v += uv[i * 2 + 1];
    b.n++;
  }
  const nTri = indexCount / 3;
  const keep = new Uint8Array(nTri);
  let kept = 0;
  for (let t = 0; t < nTri; t++) {
    const a = vmap[idx[t * 3]], b = vmap[idx[t * 3 + 1]], c = vmap[idx[t * 3 + 2]];
    if (a === b || b === c || a === c) continue;
    keep[t] = 1; kept++;
  }
  if (kept === nTri) return chunk;
  if (kept === 0) return null;
  // compact the used buckets
  const bmap = new Int32Array(buckets.length).fill(-1);
  const outPos = new Float32Array(kept * 9);
  const outNrm = new Float32Array(kept * 9);
  const outUv = new Float32Array(kept * 6);
  const outIdx = new Uint32Array(kept * 3);
  let vc = 0, io = 0;
  for (let t = 0; t < nTri; t++) {
    if (!keep[t]) continue;
    for (let k = 0; k < 3; k++) {
      const bi = vmap[idx[t * 3 + k]];
      let ni = bmap[bi];
      if (ni < 0) {
        ni = bmap[bi] = vc++;
        const b = buckets[bi];
        const invN = 1 / b.n;
        outPos[ni * 3] = b.x * invN; outPos[ni * 3 + 1] = b.y * invN; outPos[ni * 3 + 2] = b.z * invN;
        const nl2 = b.nx * b.nx + b.ny * b.ny + b.nz * b.nz;
        let ux, uy, uz;
        if (nl2 > 1e-12) {
          const il = 1 / Math.sqrt(nl2);
          ux = b.nx * il; uy = b.ny * il; uz = b.nz * il;
        } else {
          // cancelled cluster: fall back to the cell's first normal, then to +Y (never zero)
          const fl2 = b.fx * b.fx + b.fy * b.fy + b.fz * b.fz;
          if (fl2 > 1e-12) { const il = 1 / Math.sqrt(fl2); ux = b.fx * il; uy = b.fy * il; uz = b.fz * il; }
          else { ux = 0; uy = 1; uz = 0; }
        }
        outNrm[ni * 3] = ux; outNrm[ni * 3 + 1] = uy; outNrm[ni * 3 + 2] = uz;
        outUv[ni * 2] = b.u * invN; outUv[ni * 2 + 1] = b.v * invN;
      }
      outIdx[io++] = ni;
    }
  }
  return {
    pos: outPos.slice(0, vc * 3), nrm: outNrm.slice(0, vc * 3), uv: outUv.slice(0, vc * 2),
    idx: outIdx, count: vc, indexCount: kept * 3,
  };
}

// Copy one (possibly grouped) geometry range into world space as flat typed arrays. The merge
// keeps only position / normal / uv — every palette material is MeshStandardMaterial and needs
// nothing else; a geometry without normals gets a throwaway clone to compute them, and a
// geometry without uvs samples (0,0) instead of tripping mergeGeometries.
function extractChunk(geo, matrix, rangeStart, rangeCount) {
  let g = geo;
  let temp = null;
  if (!g.getAttribute('normal')) {
    temp = g.clone();
    temp.computeVertexNormals();
    g = temp;
  }
  const pos = g.getAttribute('position');
  if (!pos || pos.count === 0) { if (temp) temp.dispose(); return null; }
  const n = pos.count;
  const nrm = g.getAttribute('normal');
  const uv = g.getAttribute('uv');
  const outPos = new Float32Array(n * 3);
  const outNrm = new Float32Array(n * 3);
  const outUv = new Float32Array(n * 2);
  const nm = new THREE.Matrix3().getNormalMatrix(matrix);
  for (let i = 0; i < n; i++) {
    _vA.fromBufferAttribute(pos, i).applyMatrix4(matrix);
    outPos[i * 3] = _vA.x; outPos[i * 3 + 1] = _vA.y; outPos[i * 3 + 2] = _vA.z;
    _vB.fromBufferAttribute(nrm, i).applyMatrix3(nm);
    // A zero-length normal would normalize to NaN in MeshStandardMaterial; never emit one.
    if (_vB.lengthSq() > 1e-20) _vB.normalize(); else _vB.set(0, 1, 0);
    outNrm[i * 3] = _vB.x; outNrm[i * 3 + 1] = _vB.y; outNrm[i * 3 + 2] = _vB.z;
    if (uv) { outUv[i * 2] = uv.getX(i); outUv[i * 2 + 1] = uv.getY(i); }
  }
  let idx, indexCount;
  if (g.index) {
    const src = g.index;
    const start = rangeStart ?? 0;
    const cnt = Math.max(0, Math.min(rangeCount ?? src.count, src.count - start));
    idx = new Uint32Array(cnt);
    for (let k = 0; k < cnt; k++) idx[k] = src.getX(start + k);
    indexCount = cnt;
  } else {
    const start = rangeStart ?? 0;
    const cnt = Math.max(0, Math.min(rangeCount ?? n, n - start));
    idx = new Uint32Array(cnt);
    for (let k = 0; k < cnt; k++) idx[k] = start + k;
    indexCount = cnt;
  }
  if (temp) temp.dispose();
  return { pos: outPos, nrm: outNrm, uv: outUv, idx, count: n, indexCount };
}

// One mesh -> one or more { material, chunk } pairs (material arrays + draw groups are split).
function meshChunks(mesh, worldMatrix, out, cullCtx, cullStats, mult, lodCell) {
  const geo = mesh.geometry;
  if (!geo || !geo.getAttribute('position')) return;
  const mat = mesh.material;
  const push = (material, raw) => {
    if (!raw || raw.indexCount <= 0) return;
    let chunk = raw;
    let cell = lodCell;
    if (!(cell > 0) && CULL.lodAllPx > 0 && cullCtx && cullCtx.kind === 'static') {
      // per-chunk cell from the closest vertex distance to the playable cylinder
      let dminChunk = Infinity;
      const pos = chunk.pos, cnt = chunk.count;
      for (let i = 0; i < cnt; i++) {
        const d = cullCtx.dmin(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]);
        if (d < dminChunk) dminChunk = d;
      }
      if (Number.isFinite(dminChunk)) cell = Math.min(CULL.lodAllCellMax, CULL.lodAllPx * dminChunk * _CULL_MPX);
    }
    if (cell > 0 && cullStats) {
      cullStats.lodProcessed = (cullStats.lodProcessed || 0) + raw.indexCount / 3 * (mult ?? 1);
      chunk = clusterChunk(chunk, cell);
      if (chunk) cullStats.lodKept = (cullStats.lodKept || 0) + chunk.indexCount / 3 * (mult ?? 1);
    }
    chunk = cullCtx ? cullChunk(chunk, cullCtx, cullStats, mult ?? 1) : chunk;
    if (chunk && chunk.indexCount > 0) out.push({ material, chunk });
  };
  if (!Array.isArray(mat)) {
    if (!mat) return;
    push(mat, extractChunk(geo, worldMatrix, 0, null));
    return;
  }
  const groups = geo.groups && geo.groups.length ? geo.groups : [{ start: 0, count: Infinity, materialIndex: 0 }];
  for (const gr of groups) {
    const m = mat[gr.materialIndex] || mat[0];
    if (!m) continue;
    push(m, extractChunk(geo, worldMatrix, gr.start, gr.count));
  }
}

function bucketAdd(target, canonical, material, chunk) {
  const { sig, canon } = canonicalMaterial(canonical, material);
  let b = target.get(sig);
  if (!b) target.set(sig, b = { sig, material: canon, chunks: [], tris: 0 });
  b.chunks.push(chunk);
  const tris = chunk.indexCount / 3;
  b.tris += tris;
  return tris;
}

function buildBucketGeometry(bucket) {
  const chunks = bucket.chunks;
  let vTotal = 0, iTotal = 0;
  for (const c of chunks) { vTotal += c.count; iTotal += c.indexCount; }
  if (!vTotal || !iTotal) return null;
  const pos = new Float32Array(vTotal * 3);
  const nrm = new Float32Array(vTotal * 3);
  const uv = new Float32Array(vTotal * 2);
  const idx = new Uint32Array(iTotal);
  let vo = 0, io = 0;
  for (const c of chunks) {
    pos.set(c.pos, vo * 3);
    nrm.set(c.nrm, vo * 3);
    uv.set(c.uv, vo * 2);
    const src = c.idx;
    for (let k = 0; k < c.indexCount; k++) idx[io + k] = src[k] + vo;
    vo += c.count; io += c.indexCount;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

function findNode(root, name) {
  let hit = null;
  root.traverse((o) => { if (!hit && o.name === name) hit = o; });
  return hit;
}

function adPlacements(cfg) {
  const out = [];
  const scaleAt = (i) => (Array.isArray(cfg.scale) ? cfg.scale[i % cfg.scale.length] : (Number.isFinite(cfg.scale) ? cfg.scale : 1));
  if (Array.isArray(cfg.angles)) {
    cfg.angles.forEach((a, i) => out.push({ angle: a, radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300), scale: scaleAt(i) }));
    return out;
  }
  const count = Number.isFinite(cfg.count) ? Math.max(0, Math.round(cfg.count)) : 0;
  const step = Number.isFinite(cfg.step) ? cfg.step : (count ? TAU / count : 0);
  for (let i = 0; i < count; i++) {
    out.push({
      angle: (cfg.startAngle || 0) + i * step,
      radius: Array.isArray(cfg.radii) ? cfg.radii[i % cfg.radii.length] : (cfg.radius ?? 300),
      scale: scaleAt(i),
    });
  }
  return out;
}

// ───────────────────────── Round 8 auto avoidance (pure) ─────────────────────────

// Circle-vs-circle gap (negative = overlap).
function circleGap(ax, az, ar, bx, bz, br) {
  return Math.hypot(ax - bx, az - bz) - ar - br;
}

// Oriented rectangle → circle gap. The rectangle sits at (cx, cz) with its local +X along the CCW
// tangent at azimuth `az` (-sin az, cos az) and local +Z inward (-cos az, -sin az) — exactly the
// frame a placement with ry = -az - π/2 gives a module (hw along the tangent, hd along the inward
// radial). Exact Euclidean gap (negative = overlap depth).
function rectCircleGap(cx, cz, az, hw, hd, tx, tz, tr) {
  const ux = -Math.sin(az), uz = Math.cos(az);
  const vx = -Math.cos(az), vz = -Math.sin(az);
  const dx = tx - cx, dz = tz - cz;
  const lu = dx * ux + dz * uz, lv = dx * vx + dz * vz;
  const cu = Math.max(-hw, Math.min(hw, lu)), cv = Math.max(-hd, Math.min(hd, lv));
  return Math.hypot(lu - cu, lv - cv) - tr;
}

// Oriented rectangle ↔ oriented rectangle separation test (SAT). Returns > 0 when disjoint: the
// largest per-axis gap, a conservative lower bound of the true clearance; <= 0 when overlapping.
function rectRectGap(ax, az, aaz, ahw, ahd, bx, bz, baz, bhw, bhd) {
  const axes = (a) => [[-Math.sin(a), Math.cos(a)], [-Math.cos(a), -Math.sin(a)]];
  let maxGap = -Infinity;
  for (const n of [...axes(aaz), ...axes(baz)]) {
    const ua = -Math.sin(aaz), va = Math.cos(aaz), wa = -Math.cos(aaz), xa = -Math.sin(aaz);
    const p1 = Math.abs((ua * n[0] + va * n[1]) * ahw) + Math.abs((wa * n[0] + xa * n[1]) * ahd);
    const ub = -Math.sin(baz), vb = Math.cos(baz), wb = -Math.cos(baz), xb = -Math.sin(baz);
    const p2 = Math.abs((ub * n[0] + vb * n[1]) * bhw) + Math.abs((wb * n[0] + xb * n[1]) * bhd);
    const c1 = ax * n[0] + az * n[1], c2 = bx * n[0] + bz * n[1];
    const g = Math.abs(c1 - c2) - (p1 + p2);
    if (g > maxGap) maxGap = g;      // separated on ANY axis => disjoint (SAT)
  }
  return maxGap;                     // > 0 disjoint (conservative lower bound), <= 0 overlap
}

// shape: { kind:'circle', x, z, r } | { kind:'rect', x, z, az, hw, hd }
function shapeGap(a, b) {
  if (a.kind === 'circle') {
    if (b.kind === 'circle') return circleGap(a.x, a.z, a.r, b.x, b.z, b.r);
    return rectCircleGap(b.x, b.z, b.az, b.hw, b.hd, a.x, a.z, a.r);
  }
  if (b.kind === 'circle') return rectCircleGap(a.x, a.z, a.az, a.hw, a.hd, b.x, b.z, b.r);
  return rectRectGap(a.x, a.z, a.az, a.hw, a.hd, b.x, b.z, b.az, b.hw, b.hd);
}

// The R8 occupancy table exported with the plan (placeholder circles for m13/m15/m16).
export function r8Occupancy(plan) {
  const out = [];
  for (const g of R7_OCCUPANCY.giants) out.push({ kind: 'r7_giant', name: g.name, shape: { kind: 'circle', x: g.x, z: g.z, r: g.r }, top: null });
  for (const t of R7_OCCUPANCY.skyline) out.push({ kind: 'r7_skyline', name: t.name, shape: { kind: 'circle', x: t.x, z: t.z, r: t.r }, azDeg: t.az });
  // ad footprints: measured local half-extents of mega_holo_ads.glb (tangential × radial) —
  // billboard_a 81x9, billboard_b 36x12, billboard_c 120x12, neon_arch 72x10, light_pylon 26x26.
  const adRects = { billboard_a: { hw: 40.5, hd: 4.5 }, billboard_b: { hw: 18, hd: 6 }, billboard_c: { hw: 60, hd: 6 }, neon_arch: { hw: 36, hd: 5 } };
  for (const [key, cfg] of Object.entries(plan.ads)) {
    adPlacements(cfg).forEach((pl, i) => {
      const x = pl.radius * Math.cos(pl.angle), z = pl.radius * Math.sin(pl.angle);
      const shape = adRects[key]
        ? { kind: 'rect', x, z, az: pl.angle, hw: adRects[key].hw, hd: adRects[key].hd }
        : { kind: 'circle', x, z, r: 13 };
      out.push({ kind: 'r7_ad', name: `${key}_${String(i).padStart(2, '0')}`, shape, azDeg: +(pl.angle / DEG).toFixed(2), scale: pl.scale });
    });
  }
  for (const ring of plan.maglev.rings) {
    const n = Number(ring.segments) > 0 ? Math.round(ring.segments) : Math.max(6, Math.ceil(TAU * (Number(ring.radius) || 340) / (Number(plan.maglev.spanLength) || 120)));
    out.push({ kind: 'r7_maglev', name: `maglev_r${Math.round(ring.radius)}`, ring: numberOr(ring.radius, 340), y: numberOr(ring.y, 24), segments: n, shape: { kind: 'ring', r: numberOr(ring.radius, 340), halfWidth: 8 } });
  }
  return out;
}
function numberOr(v, d) { const x = Number(v); return Number.isFinite(x) ? x : d; }

// Compute every R8 placement from the (already overridden) plan. Deterministic, pure: depends
// only on `plan`. Returns:
//   monuments  — { pyramid, stadium, arch, holotower } instance records (or null)
//   rimwall    — placed chord records (dropped ones in rimwallDropped)
//   skyring    — span + pier records
//   megablocks — placed block records (skipped slots in megablocksSkipped)
//   flagship   — ship pose records (static initial pose)
//   droppedSkyline — [{ name, x, z, azDeg, r, by }] the skyline towers skipped by R8 pieces
//   occupancy  — every hard/soft circle used for the resolution (for the plan export)
export function computeRound8Layout(plan) {
  const giants = R7_OCCUPANCY.giants;
  const skylineKept = R7_OCCUPANCY.skyline.filter((t) => !SKYLINE_DROP.has(t.name));
  const radiusOf = (key) => (key === 'light_pylon' ? R8_NOMINAL.lightPylon : 13);
  // only the outer light-pylon ring (r=492) can ever reach the mid ring; keep all pylons, cheap.
  const pylons = adPlacements(plan.ads.light_pylon || {}).map((pl, i) => ({
    name: `light_pylon_${String(i).padStart(2, '0')}`,
    x: pl.radius * Math.cos(pl.angle), z: pl.radius * Math.sin(pl.angle), r: radiusOf('light_pylon'),
  }));

  const placed = [];                       // { name, shape } — hard R8 occupancy placed so far
  const droppedMap = new Map();            // skyline tower name -> record
  const log = { rimwall: [], monuments: [], megablocks: [], skipped: [] };
  const dropSky = (names, by, shapeOrPos) => {
    for (const n of names) {
      if (droppedMap.has(n)) continue;
      const t = R7_OCCUPANCY.skyline.find((e) => e.name === n);
      droppedMap.set(n, { name: n, x: t.x, z: t.z, azDeg: t.az, r: t.r, by });
    }
  };
  const skylineHits = (shape) => skylineKept.filter((t) => shapeGap(shape, { kind: 'circle', x: t.x, z: t.z, r: t.r }) < 0).map((t) => t.name);
  const hardGap = (shape, ignoreRimwall = false) => {
    let best = Infinity, who = null;
    for (const g of giants) {
      const d = shapeGap(shape, { kind: 'circle', x: g.x, z: g.z, r: g.r });
      if (d < best) { best = d; who = d < 0 ? g.name : null; }
    }
    for (const p of placed) {
      if (ignoreRimwall && p.rimwall) continue;   // rimwall chords meet at their 12-gon vertices
      const d = shapeGap(shape, p.shape);
      if (d < best) { best = d; who = d < 0 ? p.name : null; }
    }
    return { gap: best, who };
  };
  const r7Gap = (shape) => {
    let best = Infinity, who = null;
    for (const g of giants) {
      const d = shapeGap(shape, { kind: 'circle', x: g.x, z: g.z, r: g.r });
      if (d < best) { best = d; who = d < 0 ? g.name : null; }
    }
    return { gap: best, who };
  };

  // ── 1. mid-ring colossi (WP order: pyramid, stadium, arch, holotower) ─────────────────────
  const monuments = {};
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    const spec = plan[key];
    const makeShape = (azDeg) => {
      const az = azDeg * DEG;
      const x = spec.ring * Math.cos(az), z = spec.ring * Math.sin(az);
      if (key === 'arch') return { kind: 'rect', x, z, az, hw: spec.halfSpan, hd: spec.halfDepth };
      return { kind: 'circle', x, z, r: spec.radius };
    };
    const evalC = (azDeg) => {
      const shape = makeShape(azDeg);
      const h = hardGap(shape);
      const s = skylineHits(shape);
      return { azDeg, shape, gap: h.gap, who: h.who, r7: r7Gap(shape), sky: s };
    };
    const cands = spec.candidates.map(evalC);
    let pick = null, nudgedFrom = null, nudgeDeg = 0;
    const clear = cands.find((c) => c.who === null);
    if (clear) pick = clear;
    else {
      // no candidate is hard-clear: nudge the first R7-clean candidate (the ones blocked only by
      // already-placed R8 pieces) in ±1° steps.
      const base = cands.find((c) => c.r7.who === null);
      if (base) {
        const maxN = Math.max(0, Math.round(Number(spec.maxNudge) || 0));
        outer: for (let d = 1; d <= maxN; d++) {
          for (const sgn of [1, -1]) {
            const azDeg = base.azDeg + sgn * d;
            const c = evalC(azDeg);
            if (c.who === null) { pick = c; nudgedFrom = base.azDeg; nudgeDeg = sgn * d; break outer; }
          }
        }
      }
    }
    log.monuments.push({
      key, chosen: pick ? pick.azDeg : null, nudgedFrom, nudgeDeg,
      candidates: cands.map((c) => ({ azDeg: c.azDeg, gap: +c.gap.toFixed(2), hit: c.who, r7Gap: +c.r7.gap.toFixed(2), r7Hit: c.r7.who, skylineHits: c.sky })),
    });
    if (!pick) { log.skipped.push({ kind: 'monument', key, reason: 'no clear candidate' }); monuments[key] = null; continue; }
    const az = pick.azDeg * DEG;
    const x = spec.ring * Math.cos(az), z = spec.ring * Math.sin(az);
    monuments[key] = {
      name: key, asset: spec.asset, node: spec.node, kind: 'monument',
      x, y: spec.y ?? 0, z, ry: faceCentre(x, z), scale: spec.scale ?? 1,
      sx: spec.scale ?? 1, sy: spec.scale ?? 1, sz: spec.scale ?? 1,
      ring: spec.ring, azDeg: pick.azDeg, radius: spec.radius, height: spec.height ?? null,
      nudgedFrom, nudgeDeg,
    };
    placed.push({ name: key, shape: pick.shape, rimwall: false });
    dropSky(pick.sky, key, pick.shape);
  }

  // ── 2. ring-city wall (12 chords on r=440; conflicting chords are dropped) ────────────────
  const rw = plan.rimwall;
  const rwSteps = Math.max(3, Math.round(rw.segments));
  const rwPlaceR = rw.radius * Math.cos(rw.step / 2);
  const rwHalf = rw.radius * Math.sin(rw.step / 2);
  const rwSx = (2 * rw.radius * Math.sin(rw.step / 2)) / rw.length;
  const rimwall = [];
  const rimwallDropped = [];
  for (let k = 0; k < rwSteps; k++) {
    const azDeg = +(rw.startAngle / DEG + k * (rw.step / DEG)).toFixed(4);
    const az = azDeg * DEG;
    const x = rwPlaceR * Math.cos(az), z = rwPlaceR * Math.sin(az);
    const shape = { kind: 'rect', x, z, az, hw: rwHalf, hd: rw.halfDepth };
    const h = hardGap(shape, true);
    const sky = skylineHits(shape);
    const explicit = Array.isArray(rw.skip) && rw.skip.includes(k);
    if (h.who !== null || explicit || sky.length) {
      rimwallDropped.push({ index: k, azDeg, by: h.who || (explicit ? 'plan.skip' : sky.join(',')) });
      dropSky(sky, `rimwall_${k}`, shape);
      log.rimwall.push({ index: k, azDeg, dropped: true, by: h.who || (explicit ? 'plan.skip' : sky.join(',')) });
      continue;
    }
    const node = rw.nodes[k % rw.nodes.length];
    rimwall.push({
      name: `rimwall_${String(k).padStart(2, '0')}`, asset: 'mega_rimwall', node, kind: 'rimwall',
      index: k, azDeg, x, y: 0, z, ry: -az - Math.PI / 2, scale: 1, sx: rwSx, sy: 1, sz: 1,
      ring: rw.radius, placedRadius: +rwPlaceR.toFixed(4),
    });
    placed.push({ name: `rimwall_${k}`, shape, rimwall: true });
    log.rimwall.push({ index: k, azDeg, dropped: false, gap: +h.gap.toFixed(2), skylineHits: sky });
  }

  // ── 3. ring-pit halo viaduct (r=264, y=96; 12 spans + piers at the span centres) ──────────
  const sk = plan.skyring;
  const skSteps = Math.max(3, Math.round(sk.segments));
  const skPlaceR = sk.radius * Math.cos(sk.step / 2);
  const skSx = (2 * sk.radius * Math.sin(sk.step / 2)) / sk.spanLength;
  const skyring = [];
  const pierSet = new Set((sk.pierIndices || []).map((i) => Math.round(i)));
  for (let k = 0; k < skSteps; k++) {
    const azDeg = +(sk.startAngle / DEG + k * (sk.step / DEG)).toFixed(4);
    const az = azDeg * DEG;
    const x = skPlaceR * Math.cos(az), z = skPlaceR * Math.sin(az);
    const ry = -az - Math.PI / 2;
    skyring.push({
      name: `skyring_span_${String(k).padStart(2, '0')}`, asset: 'mega_skyring', node: sk.spanNode, kind: 'skyring',
      part: 'span', index: k, azDeg, x, y: sk.y, z, ry, scale: 1, sx: skSx, sy: 1, sz: 1,
      ring: sk.radius, placedRadius: +skPlaceR.toFixed(4),
    });
    if (pierSet.has(k)) {
      skyring.push({
        name: `skyring_pier_${String(k).padStart(2, '0')}`, asset: 'mega_skyring', node: sk.pierNode, kind: 'skyring',
        part: 'pier', index: k, azDeg, x, y: sk.pierY ?? 0, z, ry, scale: 1, sx: 1, sy: 1, sz: 1,
        ring: sk.radius, top: sk.y ?? 96,
      });
    }
  }

  // ── 4. cyber megablocks (12 candidate slots, each may shift ±maxShift deg within the band) ─
  const mb = plan.megablocks;
  const mbBand = Array.isArray(mb.band) && mb.band.length === 2 ? mb.band : R8_NOMINAL.megablock.band;
  const mbMargin = Number.isFinite(mb.margin) ? mb.margin : 4;
  const mbPref = Array.isArray(mb.radiusPreference) && mb.radiusPreference.length ? mb.radiusPreference : [560, 580, 600, 620, 640, 650, 540, 550, 570, 590, 610, 630];
  const mbMaxShift = Math.max(0, Math.round(Number(mb.maxShift) || 0));
  const mbMaxCount = Math.max(0, Math.round(Number(mb.maxCount) || 0));
  const mbSkip = new Set(Array.isArray(mb.skip) ? mb.skip.map(Number) : []);
  const designRadii = Array.isArray(mb.designRadii) && mb.designRadii.length === mb.nodes.length
    ? mb.designRadii.map(Number) : R8_NOMINAL.megablock.designRadii;
  const blocks = [];      // { slot, slotAzDeg, azDeg, r, x, z, node, designRadius, shape, minGap }
  const blocksSkipped = [];
  for (let si = 0; si < mb.slots.length; si++) {
    const slotAz = Number(mb.slots[si]);
    if (mbMaxCount > 0 && blocks.length >= mbMaxCount) { blocksSkipped.push({ slot: si, azDeg: slotAz, reason: 'maxCount' }); continue; }
    if (mbSkip.has(si)) { blocksSkipped.push({ slot: si, azDeg: slotAz, reason: 'plan.skip' }); continue; }
    const di = blocks.length % mb.nodes.length;
    const nodeName = mb.nodes[di];
    const mbR = Math.max(1, designRadii[di]);
    let got = null;
    let best = { gap: Infinity, who: null };
    search: for (let d = 0; d <= mbMaxShift; d++) {
      for (const sgn of (d === 0 ? [0] : [1, -1])) {
        const azDeg = slotAz + sgn * d;
        const az = azDeg * DEG;
        for (const r0 of mbPref) {
          const r = Number(r0);
          if (!(r >= mbBand[0] && r <= mbBand[1])) continue;
          const x = r * Math.cos(az), z = r * Math.sin(az);
          const shape = { kind: 'circle', x, z, r: mbR };
          // blockers: R7 giants, the outer light pylons, R8 monuments + kept rimwall, skyline
          // towers (never dropped for a block) and the already placed blocks — all with `margin`.
          let gap = Infinity, who = null;
          const chk = (d2, nm) => { if (d2 < gap) { gap = d2; who = nm; } };
          for (const g of giants) chk(circleGap(x, z, mbR, g.x, g.z, g.r), g.name);
          for (const p of pylons) chk(circleGap(x, z, mbR, p.x, p.z, p.r), p.name);
          for (const p of placed) chk(shapeGap(shape, p.shape), p.name);
          for (const t of skylineKept) chk(circleGap(x, z, mbR, t.x, t.z, t.r), t.name);
          for (const b of blocks) chk(circleGap(x, z, mbR, b.x, b.z, b.designRadius), b.node);
          if (gap >= mbMargin) { got = { azDeg, r, x, z, shape, gap, who }; break search; }
          if (gap > best.gap) best = { gap, who };
        }
      }
    }
    if (!got) { blocksSkipped.push({ slot: si, azDeg: slotAz, reason: 'no free position', nearest: Number.isFinite(best.gap) ? { gap: +best.gap.toFixed(2), who: best.who } : null }); continue; }
    blocks.push({
      slot: si, slotAzDeg: slotAz, azDeg: got.azDeg, shiftDeg: got.azDeg - slotAz,
      r: got.r, x: got.x, z: got.z, node: nodeName, designRadius: mbR, shape: got.shape, minGap: +got.gap.toFixed(2),
    });
  }
  const megablocks = blocks.map((b) => ({
    name: `megablock_${String(b.slot).padStart(2, '0')}_${b.node.replace('megablock_', '')}`,
    asset: mb.asset, node: b.node, kind: 'megablock',
    slot: b.slot, slotAzDeg: b.slotAzDeg, azDeg: b.azDeg, shiftDeg: b.shiftDeg, ringR: b.r,
    x: b.x, y: 0, z: b.z, ry: faceCentre(b.x, b.z), scale: 1, sx: 1, sy: 1, sz: 1,
    designRadius: b.designRadius, minGap: b.minGap,
  }));
  log.megablocks = { placed: megablocks.length, skipped: blocksSkipped, designRadii };

  // ── 5. flagship squad (pose records; the runtime matrices come from the shared shipPose) ──
  const flagship = [];
  for (const s of [...plan.flagship.ships, ...plan.flagship.escorts]) {
    flagship.push({
      name: s.name, asset: plan.flagship.asset, node: s.node, kind: 'flagship',
      x: s.x, y: s.y, z: s.z, ry: faceCentre(s.x || 0, s.z || 0), scale: 1, sx: 1, sy: 1, sz: 1,
      mode: s.mode || 'static', speed: s.speed ?? 0,
    });
  }

  const droppedSkyline = [...droppedMap.values()].sort((a, b) => (a.name < b.name ? -1 : 1));
  return {
    monuments, rimwall, rimwallDropped, skyring, megablocks, megablocksSkipped: blocksSkipped,
    flagship, droppedSkyline, log,
    occupancy: r8Occupancy(plan),
  };
}

// ───────────────────────── Round 9 show hardware (mega_show_arrays) ─────────────────────────

// The R9 `mega_show_arrays` kit carries four show-hardware nodes, every one authored origin
// bottom-centre, +Y up, +Z front (m12):
//   beam_pod      ~14×22×14  plinth 12×12×3 sunk to y=-4 + slew base + Y yoke + 10×11×12 head
//                            (Ø7.5 lens on +Z tilted up 30°, red beacon on top)
//   ring_emitter  Ø40×6      torus main radius 18, tube 3 + armour blocks + 4 emitter pods
//   holo_lens     Ø16×26     8×8×6 base + truss mast to 22 m + Ø14 dish tilted up 20°
//   laser_mast    60 m       6×6×2 plinth sunk to y=-10 + octagonal lattice mast to 56 m + head
//
// The mounts below are expressed in their HOST's local frame (the host GLB's own coordinates, as
// measured on public/assets/mega_*.glb with downward ray casts — numbers in the comments) and
// resolved to world space through the host instance record from computeRound8Layout(), so a plan
// override that moves or rotates a landmark carries its show hardware along.  beam_pod and
// laser_mast reach 4 m / 10 m below their node origin (the authored plinth "埋深"), so a mount
// placed at the measured support level is buried 3.4–4.6 m (beam_pod, scale 0.85–0.90) or 9.5–10.5 m
// (laser_mast, scale 0.95–1.05) — always >= 1 m, never floating.  ring_emitter and holo_lens are
// bottom-origin bodies: they are placed 1.5 m under their pad.  Scales stay in the WP 0.85–1.15
// band.  The stadium halo ring is the one deliberate exception: the WP puts 灯环 at y≈325, which
// is the height of the stadium roof hub apex (323.3) — the 18 m ring radius sits 35–40 m above
// the dome (284 at r=18), so it reads as the stadium crown halo, not a pad-mounted unit.
export const SHOW_ASSET = 'mega_show_arrays';
export const SHOW_NODE_NAMES = ['beam_pod', 'ring_emitter', 'holo_lens', 'laser_mast'];

function showSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color, extra) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: false, ...(extra || {}) };
}
function showRepeatSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: true };
}

// Landmark beacon anchors that are not show hardware: host-local points measured on the R8 GLBs
// (ray cast tops): pyramid apex 840.0; stadium hub apex 323.3 and towers 401.2 / 366.2 / 326.2 /
// 281.2 at the measured axes; holotower crown 430.0; arch crown 627.6 and twin tower tips 510.3
// at x=±240; rimwall_a second tower top 179.2 at (+76, 16) and rimwall_b 178.9 at (-80, 16).
export const HOST_ANCHORS = {
  pyramid: [{ tag: 'apex', lx: 0, ly: 840.0, lz: 0, color: 'white', kind: 'tower' }],
  stadium: [
    { tag: 'hub', lx: 0, ly: 323.3, lz: 0, color: 'amber', kind: 'hub' },
    { tag: 'tower_0', lx: 118.4, ly: 401.2, lz: -124.9, color: 'white', kind: 'tower' },
    { tag: 'tower_1', lx: -118.4, ly: 366.2, lz: 124.9, color: 'white', kind: 'tower' },
    { tag: 'tower_2', lx: -124.9, ly: 326.2, lz: -118.4, color: 'white', kind: 'tower' },
    { tag: 'tower_3', lx: 124.9, ly: 281.2, lz: 118.4, color: 'white', kind: 'tower' },
  ],
  holotower: [{ tag: 'crown', lx: 0, ly: 430.0, lz: 0, color: 'cyan', kind: 'tower' }],
  arch: [
    { tag: 'crown', lx: 0, ly: 627.6, lz: 0, color: 'white', kind: 'tower' },
    { tag: 'tower_e', lx: 240.0, ly: 510.3, lz: 0, color: 'magenta', kind: 'tower' },
    { tag: 'tower_w', lx: -240.0, ly: 510.3, lz: 0, color: 'magenta', kind: 'tower' },
  ],
  rimwall_a: [{ tag: 'tower_b', lx: 76.0, ly: 179.2, lz: 16.0, color: 'red', kind: 'tower' }],
  rimwall_b: [{ tag: 'tower_b', lx: -80.0, ly: 178.9, lz: 16.0, color: 'red', kind: 'tower' }],
};

// Anchors on the installed show hardware, in mount-local coordinates (scaled by the mount),
// measured on the delivered mega_show_arrays.glb (m12): beam_pod lens (neon_white disc) centre
// (0, 17.4, 5.8) on the +Z face tilted up 30°; ring_emitter body y -2..11.2 (centre 4.6), four
// outer emitter pods at az 0/90/180/270 on radius ~24.5, y≈7; holo_lens dish centre ~(0, 19.5,
// 1.2) above its y=-2..6 base; laser_mast head lens (0, 58.3, 2.3) on the 60 m mast.
export const SHOW_ANCHORS = {
  beam_pod: { color: 'cyan', kind: 'muzzle', offset: [0, 17.4, 5.8] },
  ring_emitter: { color: 'magenta', kind: 'ring', offset: [0, 4.6, 0], ring: { radius: 24.5, y: 7.0, count: 4, phaseDeg: 0 } },
  holo_lens: { color: 'white', kind: 'lens', offset: [0, 19.5, 1.2] },
  laser_mast: { color: 'magenta', kind: 'muzzle', offset: [0, 58.3, 2.3] },
};

// Node-local top height of each mega_holo_ads node (measured from mega_holo_ads.glb): used for
// billboard / neon-arch / light-pylon crown anchors.
export const AD_ANCHOR_TOPS = {
  billboard_a: { top: 65.0, color: 'cyan', kind: 'billboard' },
  billboard_b: { top: 99.2, color: 'magenta', kind: 'billboard' },
  billboard_c: { top: 71.2, color: 'amber', kind: 'billboard' },
  neon_arch: { top: 56.5, color: 'magenta', kind: 'arch' },
  light_pylon: { top: 52.0, color: 'amber', kind: 'pylon' },
};

export const SHOW_MOUNT_TABLE = (() => {
  const rows = [];
  // ── pyramid: 4 × beam_pod around the summit battlement ring.  The crown is a stepped ziggurat
  //    (ray cast): apex 840, ledge 817.7 (r 12–13.5), ledge 800.5 (r 15–18), merlon ring 811.7 at
  //    r≈19.5, terrace 791 (r 21–25.5), outer merlon ring 808.8–809.4 (r 27–28.5), roof 780.
  //    r=23.5 spans both merlon rings with the 10.2 m plinth (scale 0.85): origin 810.0 ⇒ plinth
  //    806.6..809.2, i.e. 2.2–5.1 m inside the 808.8–811.7 merlon tops.
  for (let i = 0; i < 4; i++) {
    const az = 45 + i * 90;
    const scale = [0.85, 0.88, 0.85, 0.90][i];
    rows.push(showSpec('pyramid', 'beam_pod', 23.5 * Math.cos(az * DEG), 810.0, 23.5 * Math.sin(az * DEG),
      90 - az, scale, `beam_${i}`, 'cyan'));
  }
  // ── stadium: one beam_pod on each of the 4 tower tops + the halo ring_emitter on the hub.
  //    Tower axes and ray-cast tips: (118.4,-124.9) 401.2; (-118.4,124.9) 366.2;
  //    (-124.9,-118.4) 326.2; (124.9,118.4) 281.2.  Each tower carries a shoulder platform 21 m
  //    below its tip (ray: 380 / 345 / 305 / 260 over r 2–4 m) that the plinth sinks into.
  const stadiumTowers = [
    [118.4, -124.9, 380.2, 0.85], [-118.4, 124.9, 345.2, 0.88],
    [-124.9, -118.4, 305.2, 0.85], [124.9, 118.4, 260.2, 0.90],
  ];
  stadiumTowers.forEach(([lx, lz, ly, scale], i) => {
    rows.push(showSpec('stadium', 'beam_pod', lx, ly, lz, 90 - Math.atan2(lz, lx) / DEG, scale, `beam_${i}`, 'cyan'));
  });
  //    Halo light ring around the roof hub: hub apex 323.3; the ring_emitter body spans y -2..11.2
  //    locally (centre 4.6), so node origin 320.4 puts the ring centre at 325.0 — the WP's
  //    灯环 y≈325 — as a crown halo around the hub (see REPORT: the dome at the ring radius is
  //    only 281–287, so this is the one intentionally non-seated mount).
  rows.push(showSpec('stadium', 'ring_emitter', 0, 320.4, 0, 0, 1.0, 'ring', 'magenta'));
  // ── holotower: 2 × beam_pod on the ±Z crown arms + holo_lens on the central cap.
  //    Ray cast: ±Z arms 401–403 over |x|≤10, z 6..21; central cap 423.5–425.5 (r≤6, spike 430).
  //    Arms: origin 401.4 ⇒ plinth 398.0..400.6 (1.8 m under the 399.8 min footprint surface).
  rows.push(showSpec('holotower', 'beam_pod', 0, 401.4, 15.0, 0, 0.85, 'beam_0', 'cyan'));
  rows.push(showSpec('holotower', 'beam_pod', 0, 401.4, -15.0, 180, 0.85, 'beam_1', 'cyan'));
  //    holo_lens base spans local y -2..6: origin 422.0 puts the base bottom at 420.2, 3.3 m
  //    under the 423.5 min cap surface, and the dish (26.5 * 0.9) at ~446 above the 430 crown.
  rows.push(showSpec('holotower', 'holo_lens', 0, 422.0, 0, 0, 0.9, 'lens', 'white'));
  // ── arch: 2 × beam_pod on the twin tower tops + holo_lens on the crown pad.
  //    Ray cast: tower pads 5.2×5.2 flat at y=480.6 at x=±240 (spire continues to 510.3);
  //    crown pad at 539.0 (spire continues to 627.6); holo_lens base bottom at 537.5 - 2*0.9 =
  //    535.7, 3.3 m under the pad.
  rows.push(showSpec('arch', 'beam_pod', 240, 480.6, 0, 90, 0.9, 'beam_e', 'cyan'));
  rows.push(showSpec('arch', 'beam_pod', -240, 480.6, 0, -90, 0.9, 'beam_w', 'cyan'));
  rows.push(showSpec('arch', 'holo_lens', 0, 537.5, 0, 0, 0.9, 'lens', 'white'));
  // ── rimwall: one laser_mast on the tallest tower of each kept chord — local x=-76 on
  //    rimwall_a (ray top 186.2) and local x=+80 on rimwall_b (top 178.9), z=16.  The 6×6 plinth
  //    reaches 10 m below the origin, so origin = crown − 2 m buries the whole plinth inside the
  //    tower and the mast rises 58 m above the crown.
  rows.push(showRepeatSpec('rimwall_a', 'laser_mast', -76.0, 184.0, 16.0, 0, 1.0, 'mast', 'magenta'));
  rows.push(showRepeatSpec('rimwall_b', 'laser_mast', 80.0, 176.9, 16.0, 0, 1.0, 'mast', 'magenta'));
  // ── skyring: one beam_pod on each pier top (cap 96.0 over r≤4.5, 88 at r=4, 58 at r=5).
  //    Origin 94.0 ⇒ plinth 90.6..93.2: 5.4 m under the 96 cap top, 1.1 m into the r=4 ring.
  //    yaw 180 = pod +Z faces local −Z = radially outward (the ring viaduct's local +Z is inward).
  rows.push(showRepeatSpec('skyring_pier', 'beam_pod', 0, 94.0, 0, 180, 0.9, 'beam', 'cyan'));
  return rows;
})();

// Repeat-host scale variation: keeps repeated mounts inside 0.85–1.15 without any randomness.
const SHOW_REPEAT_MULT = [0.95, 1.0, 1.05];

// Resolve SHOW_MOUNT_TABLE against the R8 layout → world-space mount records.  Pure and
// deterministic (depends on plan + layout only); hosts that are absent from the layout (a
// skipped monument, a dropped rimwall chord, fewer piers) simply produce no mount.
//   returns [{ name, asset, node, kind:'show', host, hostNode, x, y, z, ry, scale, sx, sy, sz,
//              lx, ly, lz, lry, color }]
export function computeShowMounts(plan, layout) {
  const L = layout || computeRound8Layout(plan || DEFAULT_PLAN);
  const cfg = (plan && plan.showArrays) || {};
  if (cfg.enabled === false) return [];
  const skip = new Set(Array.isArray(cfg.skip) ? cfg.skip.map(String) : []);
  const singles = new Map();
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    if (L.monuments[key]) singles.set(key, L.monuments[key]);
  }
  const repeats = new Map();                 // node name -> [rec] in layout order
  for (const rec of L.rimwall) {
    if (!repeats.has(rec.node)) repeats.set(rec.node, []);
    repeats.get(rec.node).push(rec);
  }
  for (const rec of L.skyring) {
    if (rec.part !== 'pier') continue;
    if (!repeats.has(rec.node)) repeats.set(rec.node, []);
    repeats.get(rec.node).push(rec);
  }
  const out = [];
  for (const spec of SHOW_MOUNT_TABLE) {
    const picks = [];
    if (spec.repeat) {
      const list = repeats.get(spec.host) || [];
      list.forEach((rec, idx) => picks.push({ rec, name: `show_${rec.name}_${spec.tag}`, mult: SHOW_REPEAT_MULT[idx % SHOW_REPEAT_MULT.length] }));
    } else {
      const rec = singles.get(spec.host);
      if (rec) picks.push({ rec, name: `show_${spec.host}_${spec.tag}`, mult: 1 });
    }
    for (const p of picks) {
      if (skip.has(p.name) || skip.has(spec.host) || skip.has(spec.node)) continue;
      const h = p.rec;
      const hsx = h.sx ?? h.scale ?? 1, hsy = h.sy ?? h.scale ?? 1, hsz = h.sz ?? h.scale ?? 1;
      const hry = h.ry || 0, hc = Math.cos(hry), hs = Math.sin(hry);
      const scale = Math.round(spec.scale * p.mult * 1e4) / 1e4;
      const x = (h.x || 0) + hsx * spec.lx * hc + hsz * spec.lz * hs;
      const y = (h.y || 0) + hsy * spec.ly;
      const z = (h.z || 0) - hsx * spec.lx * hs + hsz * spec.lz * hc;
      out.push({
        name: p.name, asset: SHOW_ASSET, node: spec.node, kind: 'show',
        host: h.name, hostNode: h.node || null,
        x, y, z, ry: hry + spec.lry, scale, sx: hsx * scale, sy: hsy * scale, sz: hsz * scale,
        lx: spec.lx, ly: spec.ly, lz: spec.lz, lry: spec.lry, color: spec.color,
      });
    }
  }
  return out;
}


// ───────────────────────── Round 10 sky-crown light rig (mega_sky_crown) ─────────────────────────

// The R10 `mega_sky_crown` kit (m12) carries three show-crown nodes, every one authored origin
// bottom-centre, +Y up, +Z front:
//   sky_fan      Ø48–64 m truss ring + 8 up-tilted (25–40°) beam barrels, white-cyan / cyan lens
//   cloud_lens   120–150 m lattice tower on a base + Ø24–32 m dish on top
//   holo_ribbon  90–120 m twin-mast light-ribbon rig (cyan / magenta segments)
// The 14 mounts below are expressed in their HOST's local frame (same frames as the R9
// SHOW_MOUNT_TABLE: measured host crowns from mega_*.glb) and resolved to world space through the
// host record from computeRound8Layout(), so moving/rotating a host in opts.plan carries its
// crown along.  They never touch the 140-record `instances` table: they live in `showMounts`
// with `crown: true`.
export const SKY_CROWN_ASSET = 'mega_sky_crown';
export const SKY_CROWN_NODE_NAMES = ['sky_fan', 'cloud_lens', 'holo_ribbon'];
// Crown anchor metadata: one anchor per installed mount at the measured local bbox top of the
// mounted node (world-transformed through the mount record), colour/kind per node.
export const SKY_CROWN_ANCHORS = {
  sky_fan: { color: 'cyan', kind: 'fan' },
  cloud_lens: { color: 'white', kind: 'lens' },
  holo_ribbon: { color: 'magenta', kind: 'ribbon' },
};
function crownSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: false };
}
function crownRepeatSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: true };
}
export const SKY_CROWN_MOUNT_TABLE = (() => {
  const rows = [];
  // ── pyramid: 4 × sky_fan around the summit ring at r=24, y=810 (same crown ledge as the R9
  //    beam pods at r=23.5; the 4 fans sit on the diagonal azimuths, +Z facing radially outward).
  for (let i = 0; i < 4; i++) {
    const az = 45 + i * 90;
    rows.push(crownSpec('pyramid', 'sky_fan', 24 * Math.cos(az * DEG), 810.0, 24 * Math.sin(az * DEG),
      90 - az, [0.95, 1.0, 0.95, 1.05][i], `fan_${i}`, 'cyan'));
  }
  // ── arch: 2 × sky_fan on the twin tower tops (x ±240, y 480.6, +Z facing ±X outward) and
  //    1 × cloud_lens on the crown pad — host-local y 537.5, host scale 0.98 -> world 526.75.
  rows.push(crownSpec('arch', 'sky_fan', 240, 480.6, 0, 90, 0.95, 'fan_e', 'cyan'));
  rows.push(crownSpec('arch', 'sky_fan', -240, 480.6, 0, -90, 1.0, 'fan_w', 'cyan'));
  rows.push(crownSpec('arch', 'cloud_lens', 0, 537.5, 0, 0, 1.0, 'lens', 'white'));
  // ── stadium: 1 × cloud_lens on the roof hub apex (y 323.3).
  rows.push(crownSpec('stadium', 'cloud_lens', 0, 323.3, 0, 0, 0.95, 'lens', 'white'));
  // ── rimwall: 1 × holo_ribbon on the tall tower of each kept chord — rimwall_a local
  //    (-76, 184, 16), rimwall_b local (+80, 176.9, 16), identical to the R9 laser_mast seat.
  rows.push(crownRepeatSpec('rimwall_a', 'holo_ribbon', -76.0, 184.0, 16.0, 0, 1.0, 'ribbon', 'magenta'));
  rows.push(crownRepeatSpec('rimwall_b', 'holo_ribbon', 80.0, 176.9, 16.0, 0, 1.0, 'ribbon', 'magenta'));
  return rows;
})();

// Resolve SKY_CROWN_MOUNT_TABLE against the R8 layout -> world-space crown mount records.
// Pure and deterministic (depends on plan + layout only). Same record shape as computeShowMounts
// plus `crown: true`: the 14 records are the R10 superset appended to `showMounts`.
export function computeCrownMounts(plan, layout) {
  const L = layout || computeRound8Layout(plan || DEFAULT_PLAN);
  const cfg = (plan && plan.skyCrown) || {};
  if (cfg.enabled === false) return [];
  const skip = new Set(Array.isArray(cfg.skip) ? cfg.skip.map(String) : []);
  const singles = new Map();
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    if (L.monuments[key]) singles.set(key, L.monuments[key]);
  }
  const repeats = new Map();
  for (const rec of L.rimwall) {
    if (!repeats.has(rec.node)) repeats.set(rec.node, []);
    repeats.get(rec.node).push(rec);
  }
  const out = [];
  for (const spec of SKY_CROWN_MOUNT_TABLE) {
    const picks = [];
    if (spec.repeat) {
      const list = repeats.get(spec.host) || [];
      list.forEach((rec, idx) => picks.push({ rec, name: `crown_${rec.name}_${spec.tag}`, mult: SHOW_REPEAT_MULT[idx % SHOW_REPEAT_MULT.length] }));
    } else {
      const rec = singles.get(spec.host);
      if (rec) picks.push({ rec, name: `crown_${spec.host}_${spec.tag}`, mult: 1 });
    }
    for (const p of picks) {
      if (skip.has(p.name) || skip.has(spec.host) || skip.has(spec.node)) continue;
      const h = p.rec;
      const hsx = h.sx ?? h.scale ?? 1, hsy = h.sy ?? h.scale ?? 1, hsz = h.sz ?? h.scale ?? 1;
      const hry = h.ry || 0, hc = Math.cos(hry), hs = Math.sin(hry);
      const scale = Math.round(spec.scale * p.mult * 1e4) / 1e4;
      const x = (h.x || 0) + hsx * spec.lx * hc + hsz * spec.lz * hs;
      const y = (h.y || 0) + hsy * spec.ly;
      const z = (h.z || 0) - hsx * spec.lx * hs + hsz * spec.lz * hc;
      out.push({
        name: p.name, asset: SKY_CROWN_ASSET, node: spec.node, kind: 'show', crown: true,
        host: h.name, hostNode: h.node || null,
        x, y, z, ry: hry + spec.lry, scale, sx: hsx * scale, sy: hsy * scale, sz: hsz * scale,
        lx: spec.lx, ly: spec.ly, lz: spec.lz, lry: spec.lry, color: spec.color,
      });
    }
  }
  return out;
}


// ───────────────────────── Round 11 night glow budget ─────────────────────────
// R10 m14 ablation: 83 % of the night top band is megacity skyline (windows / ads / neon_*) +
// fog + bloom, so a night-only emissive budget on the city is the direct T/B lever. Every
// emissive material in the megacity belongs to one of the seven `materialGroups` buckets
// (mega_windows atlases, mega_ads atlases, neon_cyan / magenta / amber / white / red); the six
// construction palette materials (mega_dark / steel / hull / trim / glass / rust) have
// emissive = 0.
//
// The budget scales each group's `material.emissive` COLOUR uniformly (r, g, b x k) and never
// `emissiveIntensity`: night_show drives the neon_* `emissiveIntensity` every show frame and
// neon_life drives the mega_ads `emissiveIntensity` holo pulse, while neither touches
// `emissive` — multiplying the colour composes with both and keeps the chromaticity (hue) of
// every group exactly intact. k = 1 - w * (1 - planMul * tuneMul).
//
// Night gate: w = nightF * (1 - smoothstep(GLOW_DUSK.lo, GLOW_DUSK.hi, duskF)). Day has
// nightF = 0 -> w = 0; the dusk reference (dayT 0.7556: nightF ~0.50, duskF ~0.72) has
// duskF >= hi -> w = 0 exactly; only clear night (dayT 0.02: nightF = 1, duskF = 0) gets
// w = 1. When w = 0 the factor is exactly 1 -> emissive = base * 1 === base (IEEE-754), so day
// and dusk stay bit-identical and the default multipliers (1) are a no-op at every hour.
export const GLOW_GROUPS = Object.freeze(['windows', 'ads', 'cyan', 'magenta', 'amber', 'white', 'red']);
export const GLOW_TUNE_KEYS = Object.freeze({
  windows: 'glowWindows', ads: 'glowAds', cyan: 'glowCyan', magenta: 'glowMagenta',
  amber: 'glowAmber', white: 'glowWhite', red: 'glowRed',
});
export const NIGHT_GLOW_DEFAULT = Object.freeze({
  enabled: true, windows: 1, ads: 1, cyan: 1, magenta: 1, amber: 1, white: 1, red: 1,
});
export const GLOW_DUSK = Object.freeze({ lo: 0.02, hi: 0.25 });
export const GLOW_TUNE_DEFAULT = Object.freeze({
  glow: 1, glowWindows: 1, glowAds: 1, glowCyan: 1, glowMagenta: 1, glowAmber: 1, glowWhite: 1, glowRed: 1,
});
// Multiplier clamp: 0 = group off, 1 = authored R10 look, up to 4 = boost. Non-finite -> 1.
export function glowClamp(v) {
  const x = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(x) ? (x < 0 ? 0 : x > 4 ? 4 : x) : 1;
}
function glowClamp01(v) {
  const x = typeof v === 'number' ? v : Number(v);
  return Number.isFinite(x) ? (x < 0 ? 0 : x > 1 ? 1 : x) : 1;
}
// Night gate weight in [0, 1] from env.state nightF / duskF (pure; exported for the selftest).
export function nightGlowWeight(nightF, duskF) {
  let nf = Number(nightF), df = Number(duskF);
  if (!Number.isFinite(nf) || nf <= 0) return 0;
  if (nf > 1) nf = 1;
  if (!Number.isFinite(df)) df = 0;
  let t = (df - GLOW_DUSK.lo) / (GLOW_DUSK.hi - GLOW_DUSK.lo);
  t = t <= 0 ? 0 : t >= 1 ? 1 : t;
  return nf * (1 - t * t * (3 - 2 * t));
}


// ───────────────────────── Round 11 festival kit (mega_festival_kit) ─────────────────────────
// The R11 `mega_festival_kit` (m12) carries three festival nodes, every one authored origin
// bottom-centre, +Y up, +Z front (the same authoring convention as mega_sky_crown):
//   mortar_pod   fireworks mortar battery (tube array on a plinth)
//   lantern_rig  lantern / light-string rack
//   stage_sign   festival light sign
// The mounts below are expressed in their HOST's local frame (the same measured host frames as
// SHOW_MOUNT_TABLE / SKY_CROWN_MOUNT_TABLE: host GLB local coordinates) and resolved to world
// space through the host record, so moving / rotating a host in opts.plan carries its festival
// kit along. Festival mounts never touch the 140-record `instances` table and are NOT appended
// to `showMounts` (that stays the exact R10 41 = 27 + 14): they live in `festivalMounts`, and
// each installed mount adds one anchor to `anchors` with kind mortar / lantern / sign — kinds
// that show_beams does not pool, so its 20-beam R10 choreography is unchanged.
export const FESTIVAL_ASSET = 'mega_festival_kit';
export const FESTIVAL_NODE_NAMES = ['mortar_pod', 'lantern_rig', 'stage_sign'];
export const FESTIVAL_ANCHORS = {
  mortar_pod: { color: 'amber', kind: 'mortar' },
  lantern_rig: { color: 'amber', kind: 'lantern' },
  stage_sign: { color: 'magenta', kind: 'sign' },
};
function festSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color, extra) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: false, ...(extra || {}) };
}
function festRepeatSpec(host, node, lx, ly, lz, lryDeg, scale, tag, color, extra) {
  return { host, node, lx, ly, lz, lry: lryDeg * DEG, scale, tag, color, repeat: true, ...(extra || {}) };
}
export const FESTIVAL_MOUNT_TABLE = (() => {
  const rows = [];
  // ── mortar_pod × 6: the FREE second tower of every kept rimwall chord — host-local x +76 on
  //    rimwall_a (top 179.2) and x -80 on rimwall_b (top 178.9), z 16 (the R9 laser_mast and the
  //    R10 holo_ribbon sit on the OTHER tower at -76 / +80). A ring of launchers at y ≈ 179.
  rows.push(festRepeatSpec('rimwall_a', 'mortar_pod', 76.0, 179.2, 16.0, 0, 1.0, 'mortar', 'amber'));
  rows.push(festRepeatSpec('rimwall_b', 'mortar_pod', -80.0, 178.9, 16.0, 0, 1.0, 'mortar', 'amber'));
  // ── lantern_rig × 6: every other light-pylon top (measured mega_holo_ads.glb light_pylon
  //    node-local bbox y max = 52.0; the pylon node origin is its base centre) — lantern strings
  //    around the 300 / 492 m ad ring.
  rows.push(festRepeatSpec('light_pylon', 'lantern_rig', 0.0, 52.0, 0.0, 0, 1.0, 'lantern', 'amber', { indices: [0, 2, 4, 6, 8, 10] }));
  // ── stage_sign × 5: on the three megablock designs that carry a real flat roof platform
  //    (measured mega_megablocks.glb node-local tops: megablock_a 33×18 m at y 300,
  //    megablock_c 31×14 m at y 420, megablock_f 41×33 m at y 640; b/d/e end in a 2 m spire).
  //    The 19.8 m wide × 10.4 m tall sign seats its twin pylons (x ±5) well inside all three.
  rows.push(festRepeatSpec('megablock_a', 'stage_sign', 0.0, 300.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  rows.push(festRepeatSpec('megablock_c', 'stage_sign', 0.0, 420.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  rows.push(festRepeatSpec('megablock_f', 'stage_sign', 0.0, 640.0, 0.0, 0, 1.0, 'sign', 'magenta'));
  return rows;
})();

// Resolve FESTIVAL_MOUNT_TABLE against the plan + R8 layout -> world-space festival mount
// records. Pure and deterministic (plan + layout only). Hosts: the four monuments, the plan
// landmarks (gate / spire / …; resolved with the same ryFrom / ry / faceCentre + ryOffset rule
// as the landmark loop), rimwall chords & skyring & megablock design repeats by node, and the
// holo-ad placements by node (light_pylon …). Missing hosts simply produce no mount.
export function computeFestivalMounts(plan, layout) {
  const P = plan || DEFAULT_PLAN;
  const L = layout || computeRound8Layout(P);
  const cfg = P.festivalKit || {};
  if (cfg.enabled === false) return [];
  const skip = new Set(Array.isArray(cfg.skip) ? cfg.skip.map(String) : []);
  const singles = new Map();
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    if (L.monuments[key]) singles.set(key, L.monuments[key]);
  }
  const resolvedRy = new Map();
  for (const spec of (P.landmarks || [])) {
    let ry = 0;
    if (spec.ryFrom && resolvedRy.has(spec.ryFrom)) ry = resolvedRy.get(spec.ryFrom);
    else if (Number.isFinite(spec.ry)) ry = spec.ry;
    else ry = faceCentre(spec.x || 0, spec.z || 0);
    if (Number.isFinite(spec.ryOffset)) ry += spec.ryOffset;
    resolvedRy.set(spec.name, ry);
    const s = spec.scale ?? 1;
    singles.set(spec.name, {
      name: spec.name, asset: spec.asset, node: spec.asset || spec.name, kind: 'landmark',
      x: spec.x || 0, y: spec.y || 0, z: spec.z || 0, ry, scale: s, sx: s, sy: s, sz: s,
    });
  }
  const repeats = new Map();
  const addRep = (node, rec) => { if (!repeats.has(node)) repeats.set(node, []); repeats.get(node).push(rec); };
  for (const rec of L.rimwall) addRep(rec.node, rec);
  for (const rec of L.skyring) addRep(rec.node, rec);
  for (const rec of L.megablocks) addRep(rec.node, rec);
  for (const [key, acfg] of Object.entries(P.ads || {})) {
    if (!acfg || typeof acfg !== 'object') continue;
    const nodeName = acfg.node || key;
    adPlacements(acfg).forEach((pl, i) => {
      const x = pl.radius * Math.cos(pl.angle), z = pl.radius * Math.sin(pl.angle);
      addRep(nodeName, {
        name: `${key}_${String(i).padStart(2, '0')}`, asset: 'mega_holo_ads', node: nodeName, kind: 'ad',
        x, y: acfg.y || 0, z, ry: faceCentre(x, z) + (acfg.ryOffset || 0), scale: pl.scale,
        sx: pl.scale, sy: pl.scale, sz: pl.scale,
      });
    });
  }
  const out = [];
  for (const spec of FESTIVAL_MOUNT_TABLE) {
    const picks = [];
    if (spec.repeat) {
      const list = repeats.get(spec.host) || [];
      const use = Array.isArray(spec.indices) ? spec.indices : null;
      list.forEach((rec, idx) => {
        if (use && use.indexOf(idx) < 0) return;
        picks.push({ rec, name: `festival_${rec.name}_${spec.tag}`, mult: 1 });
      });
    } else {
      const rec = singles.get(spec.host);
      if (rec) picks.push({ rec, name: `festival_${spec.host}_${spec.tag}`, mult: 1 });
    }
    for (const p of picks) {
      if (skip.has(p.name) || skip.has(spec.host) || skip.has(spec.node)) continue;
      const h = p.rec;
      const hsx = h.sx ?? h.scale ?? 1, hsy = h.sy ?? h.scale ?? 1, hsz = h.sz ?? h.scale ?? 1;
      const hry = h.ry || 0, hc = Math.cos(hry), hs = Math.sin(hry);
      const scale = Math.round(spec.scale * p.mult * 1e4) / 1e4;
      const x = (h.x || 0) + hsx * spec.lx * hc + hsz * spec.lz * hs;
      const y = (h.y || 0) + hsy * spec.ly;
      const z = (h.z || 0) - hsx * spec.lx * hs + hsz * spec.lz * hc;
      out.push({
        name: p.name, asset: FESTIVAL_ASSET, node: spec.node, kind: 'festival', festival: true,
        host: h.name, hostNode: h.node || null,
        x, y, z, ry: hry + spec.lry, scale, sx: hsx * scale, sy: hsy * scale, sz: hsz * scale,
        lx: spec.lx, ly: spec.ly, lz: spec.lz, lry: spec.lry, color: spec.color,
      });
    }
  }
  return out;
}

// ───────────────────────── main ─────────────────────────

export async function createMegacity(scene, opts = {}) {
  const loader = typeof opts.loader === 'function' ? opts.loader : loadModel;
  let plan = clonePlan(DEFAULT_PLAN);
  if (opts.quality === 'std') plan = applyPlanOverride(plan, QUALITY_STD);
  plan = applyPlanOverride(plan, opts.plan);
  // Round 11 live night-glow knobs (defaults all 1 = R10 look). opts.tune may carry any subset
  // under the tune names (glowWindows …) or the group names (windows …).
  const tune = { ...GLOW_TUNE_DEFAULT };
  if (opts.tune && typeof opts.tune === 'object') {
    for (let g = 0; g < GLOW_GROUPS.length; g++) {
      const key = GLOW_TUNE_KEYS[GLOW_GROUPS[g]];
      if (opts.tune[key] !== undefined) tune[key] = glowClamp(opts.tune[key]);
      else if (opts.tune[GLOW_GROUPS[g]] !== undefined) tune[key] = glowClamp(opts.tune[GLOW_GROUPS[g]]);
    }
    if (opts.tune.glow !== undefined) tune.glow = glowClamp01(opts.tune.glow);
  }
  const group = new THREE.Group();
  group.name = 'Megacity ring';
  group.userData.rsbNoMerge = true;

  const missing = [];
  const nodeFallbacks = [];
  const assets = {};
  const models = {};
  for (const name of MEGACITY_ASSETS) assets[name] = { name, ok: false, error: null, instances: 0, tris: 0, nodes: [], materials: 0 };

  // Per-asset try/catch: one 404 or malformed GLB never takes the rest of the skyline down.
  await Promise.all(MEGACITY_ASSETS.map(async (name) => {
    try {
      const root = await loader(name);
      if (!root || !root.isObject3D) throw new Error('loader returned no Object3D');
      models[name] = root;
      assets[name].ok = true;
    } catch (err) {
      assets[name].error = String((err && err.message) || err || 'load failed');
    }
  }));
  for (const name of MEGACITY_ASSETS) if (!assets[name].ok) missing.push(name);

  // ── Round 8 auto avoidance: pure resolution on the plan tables (before anything is baked) ──
  const layout = computeRound8Layout(plan);
  const skylineDropAll = new Set(SKYLINE_DROP);
  for (const d of layout.droppedSkyline) skylineDropAll.add(d.name);
  if (Array.isArray(plan.skyline.dropNodes)) for (const n of plan.skyline.dropNodes) skylineDropAll.add(n);
  const droppedSkyline = [...skylineDropAll].sort();

  const instances = [];
  const presentHosts = new Set();     // hosts whose geometry really made it into the scene
  const trisByAsset = {};
  const matsByAsset = {};
  const canonical = new Map();          // material signature -> shared material instance
  const staticBatch = new Map();        // material signature -> { material, chunks, tris }
  const cullStats = makeCullStats();    // R10: processed / kept / dropped triangle bookkeeping
  const noteTris = (asset, tris) => { trisByAsset[asset] = (trisByAsset[asset] || 0) + tris; };
  const noteMat = (asset, mat) => {
    let set = matsByAsset[asset];
    if (!set) matsByAsset[asset] = set = new Set();
    set.add(mat.name || mat.type || 'material');
  };

  // Whole model root at `placement`: every mesh becomes static-batch geometry. `skip(o)` is an
  // optional predicate on top-level nodes (the skyline tower stride / drops).
  function addRootStatic(root, placement, asset, skip) {
    root.updateMatrixWorld(true);
    _mInv.copy(root.matrixWorld).invert();
    const walk = (o) => {
      if (skip && skip(o)) return;
      if (o.isMesh) {
        _mA.multiplyMatrices(_mInv, o.matrixWorld);
        _mB.multiplyMatrices(placement, _mA);
        const list = [];
        meshChunks(o, _mB, list, STATIC_CULL, cullStats, 1);
        for (const e of list) { noteTris(asset, bucketAdd(staticBatch, canonical, e.material, e.chunk)); noteMat(asset, e.material); }
        return;
      }
      for (let i = 0; i < o.children.length; i++) walk(o.children[i]);
    };
    walk(root);
  }

  // One kit node at `placement`: geometry is taken relative to the node's own origin, so the
  // packing position the kit author gave the node is irrelevant.
  function addNodeStatic(node, placement, asset, lodCell = 0) {
    node.updateWorldMatrix(true, true);
    _mInv.copy(node.matrixWorld).invert();
    node.traverse((o) => {
      if (!o.isMesh) return;
      _mA.multiplyMatrices(_mInv, o.matrixWorld);
      _mB.multiplyMatrices(placement, _mA);
      const list = [];
      meshChunks(o, _mB, list, STATIC_CULL, cullStats, 1, lodCell);
      for (const e of list) { noteTris(asset, bucketAdd(staticBatch, canonical, e.material, e.chunk)); noteMat(asset, e.material); }
    });
  }

  // Kit node by name (missing node => recorded, piece skipped) or whole GLB fallback for the
  // single-assembly R8 landmarks (if the expected node name is absent the root is used and the
  // fallback is recorded in stats.nodeFallbacks).
  function addKitPiece(asset, nodeName, rec) {
    const model = models[asset];
    if (!model) return false;
    const node = findNode(model, nodeName);
    if (!node) { missing.push(`${asset}#${nodeName}`); return false; }
    addNodeStatic(node, placementMatrix(rec), asset);
    return true;
  }
  function addAssembly(asset, nodeName, rec) {
    const model = models[asset];
    if (!model) return false;
    const node = nodeName ? findNode(model, nodeName) : null;
    if (node) addNodeStatic(node, placementMatrix(rec), asset);
    else { addRootStatic(model, placementMatrix(rec), asset, null); nodeFallbacks.push(`${asset}#${nodeName}`); }
    return true;
  }

  function nodeBuckets(node, cullCtx, mult) {
    const buckets = new Map();
    node.updateWorldMatrix(true, true);
    _mInv.copy(node.matrixWorld).invert();
    node.traverse((o) => {
      if (!o.isMesh) return;
      _mA.multiplyMatrices(_mInv, o.matrixWorld);
      const list = [];
      meshChunks(o, _mA, list, cullCtx || null, cullStats, mult ?? 1);
      for (const e of list) bucketAdd(buckets, canonical, e.material, e.chunk);
    });
    return buckets;
  }

  // One InstancedMesh per material of the node; `transforms` are placement matrices that the
  // caller keeps for animated types (airships / flagship rewrite them every frame).
  function buildInstanced(buckets, transforms, typeName, asset, dynamic) {
    const meshes = [];
    if (!transforms.length) return meshes;
    for (const b of buckets.values()) {
      const geometry = buildBucketGeometry(b);
      if (!geometry) continue;
      const im = new THREE.InstancedMesh(geometry, b.material, transforms.length);
      for (let i = 0; i < transforms.length; i++) im.setMatrixAt(i, transforms[i]);
      im.count = transforms.length;
      im.instanceMatrix.setUsage(dynamic ? THREE.DynamicDrawUsage : THREE.StaticDrawUsage);
      im.instanceMatrix.needsUpdate = true;
      im.castShadow = false;
      im.receiveShadow = false;
      im.matrixAutoUpdate = false;
      im.name = `${typeName}:${b.material.name || 'mat'}#${meshes.length}`;
      im.userData.megacity = { asset, node: typeName, material: b.material.name || '' };
      if (dynamic) im.frustumCulled = false;
      else if (typeof im.computeBoundingSphere === 'function') im.computeBoundingSphere();
      meshes.push(im);
      noteTris(asset, b.tris * transforms.length);
      noteMat(asset, b.material);
    }
    return meshes;
  }

  // ── 1. landmarks (whole-GLB assets) ────────────────────────────────────────────────────────
  const resolvedRy = new Map();
  for (const spec of plan.landmarks) {
    const model = models[spec.asset];
    if (!model) continue;
    let ry = 0;
    if (spec.ryFrom && resolvedRy.has(spec.ryFrom)) ry = resolvedRy.get(spec.ryFrom);
    else if (Number.isFinite(spec.ry)) ry = spec.ry;
    else ry = faceCentre(spec.x || 0, spec.z || 0);
    if (Number.isFinite(spec.ryOffset)) ry += spec.ryOffset;
    resolvedRy.set(spec.name, ry);
    const rec = {
      name: spec.name, asset: spec.asset, kind: 'landmark',
      x: spec.x || 0, y: spec.y || 0, z: spec.z || 0, ry, scale: spec.scale ?? 1,
      sx: spec.scale ?? 1, sy: spec.scale ?? 1, sz: spec.scale ?? 1,
    };
    let skip = null;
    if (spec.asset === 'mega_skyline') {
      // Re-seat the dome / monolith around the origin, keeping each node's authored radial facing:
      // azimuth grows from +X toward +Z, which is the opposite sense to three.js rotation.y.
      model.updateMatrixWorld(true);
      for (const child of model.children) {
        const a1 = SKYLINE_MOVE[child.name];
        if (a1 === undefined) continue;
        const x0 = child.position.x, z0 = child.position.z;
        const r = Math.hypot(x0, z0);
        const d = a1 - Math.atan2(z0, x0);
        child.position.x = r * Math.cos(a1);
        child.position.z = r * Math.sin(a1);
        child.rotation.y = (child.rotation.y || 0) - d;
      }
      const stride = Math.max(1, Math.round(Number(plan.skyline && plan.skyline.towerStride) || 1));
      const extraDrop = (plan.skyline && plan.skyline.dropNodes) || null;
      skip = (o) => {
        if (o.parent !== model) return false;
        const name = o.name || '';
        if (skylineDropAll.has(name)) return true;
        if (Array.isArray(extraDrop) && extraDrop.includes(name)) return true;
        if (stride > 1) {
          const m = /^sky_tower_(\d+)$/.exec(name);
          return !!m && (parseInt(m[1], 10) % stride) !== 0;
        }
        return false;
      };
    }
    addRootStatic(model, placementMatrix(rec), spec.asset, skip);
    instances.push(rec);
    presentHosts.add(rec.name);
  }

  // ── 2. holo ads & neon arches (static kit pieces, baked into the static batch) ────────────
  const adsModel = models.mega_holo_ads || null;
  if (adsModel) {
    for (const [key, cfg] of Object.entries(plan.ads)) {
      const nodeName = cfg.node || key;
      const node = findNode(adsModel, nodeName);
      if (!node) { missing.push(`mega_holo_ads#${nodeName}`); continue; }
      const list = adPlacements(cfg);
      list.forEach((pl, i) => {
        const x = pl.radius * Math.cos(pl.angle);
        const z = pl.radius * Math.sin(pl.angle);
        const rec = {
          name: `${key}_${String(i).padStart(2, '0')}`, asset: 'mega_holo_ads', node: nodeName, kind: 'ad',
          x, y: cfg.y || 0, z, ry: faceCentre(x, z) + (cfg.ryOffset || 0), scale: pl.scale,
          sx: pl.scale, sy: pl.scale, sz: pl.scale,
        };
        addNodeStatic(node, placementMatrix(rec), 'mega_holo_ads');
        instances.push(rec);
        presentHosts.add(rec.name);
      });
    }
  }

  // ── 3. maglev viaducts ────────────────────────────────────────────────────────────────────
  const maglevGroup = new THREE.Group();
  maglevGroup.name = 'Maglev viaducts';
  maglevGroup.userData.rsbNoMerge = true;
  const mgModel = models.mega_maglev || null;
  if (mgModel) {
    const spanNode = findNode(mgModel, 'maglev_span');
    const pylonNode = findNode(mgModel, 'maglev_pylon');
    const stationNode = findNode(mgModel, 'maglev_station');
    if (!spanNode) missing.push('mega_maglev#maglev_span');
    if (!pylonNode) missing.push('mega_maglev#maglev_pylon');
    if (!stationNode) missing.push('mega_maglev#maglev_station');

    const spanLen = Number(plan.maglev.spanLength) > 0 ? Number(plan.maglev.spanLength) : 120;
    const spanRecs = [];
    const pylonRecs = [];
    plan.maglev.rings.forEach((ring, ri) => {
      const R = Number.isFinite(Number(ring.radius)) ? Number(ring.radius) : 340;
      const y = Number.isFinite(Number(ring.y)) ? Number(ring.y) : 24;
      const n = Number(ring.segments) > 0 ? Math.round(ring.segments) : Math.max(6, Math.ceil(TAU * R / spanLen));
      const start = Number(ring.startAngle) || 0;
      // Straight spans tangent to the circle: the half-length that makes two neighbours meet is
      // R·tan(π/n) (circumscribed polygon side), so spanLen·sx = 2R·tan(π/n) closes the ring exactly.
      // (2R·sin(π/n) is the chord of the *centres* polygon and would leave ~1.7 m gaps per joint.)
      const chord = 2 * R * Math.tan(Math.PI / n);
      const sx = chord / spanLen;
      const every = Math.max(1, Math.round(ring.pylonEvery ?? 2));
      const pylonScaleY = Number.isFinite(ring.pylonScaleY) ? ring.pylonScaleY : y / 24;
      for (let i = 0; i < n; i++) {
        const th = start + i * TAU / n;
        const x = R * Math.cos(th);
        const z = R * Math.sin(th);
        // A span's local +X must lie along the circle tangent (-sin th, 0, cos th). three.js maps
        // local +X to (cos ry, 0, -sin ry), which only equals the tangent when ry = -th - pi/2;
        // the earlier `th + pi/2` produced a pinwheel that alternated radial and tangent around
        // the ring (m16 audit: dot 0 / -1 at 45°/135°). The pylon shares the span heading.
        const ry = -th - Math.PI / 2;
        if (spanNode) {
          const rec = { name: 'maglev_span', asset: 'mega_maglev', node: 'maglev_span', kind: 'maglev', ring: ri, x, y, z, ry, scale: 1, sx, sy: 1, sz: 1 };
          spanRecs.push(rec);
        }
        if (pylonNode && i % every === 0) {
          const rec = { name: 'maglev_pylon', asset: 'mega_maglev', node: 'maglev_pylon', kind: 'maglev', ring: ri, x, y: 0, z, ry, scale: 1, sx: 1, sy: pylonScaleY, sz: 1 };
          pylonRecs.push(rec);
        }
      }
    });
    // R10: the 38 spans and 19 pylons are static repeats whose palette materials already exist in
    // the shared static buckets — baking them there costs 0 extra draws instead of 15
    // InstancedMesh draws (the recs / instances table are unchanged). The maglevGroup stays in
    // the scene graph for the contract (it only carries the two station records' geometry, which
    // already live in the static batch).
    if (spanNode) {
      for (const rec of spanRecs) { addNodeStatic(spanNode, placementMatrix(rec), 'mega_maglev'); instances.push(rec); }
    }
    if (pylonNode) {
      for (const rec of pylonRecs) { addNodeStatic(pylonNode, placementMatrix(rec), 'mega_maglev'); instances.push(rec); }
    }
    if (stationNode) {
      // The station's track deck must sit at the ring deck height. Its own tower hangs to
      // y = -24 (origin = deck) unless a child literally named platform/deck/track_bed says
      // otherwise; `plan.maglev.stationDeckY` overrides the measurement.
      let deckLocal = Number.isFinite(plan.maglev.stationDeckY) ? plan.maglev.stationDeckY : null;
      if (deckLocal === null) {
        stationNode.updateWorldMatrix(true, true);
        _mInv.copy(stationNode.matrixWorld).invert();
        const re = /(platform[_-]?deck|track[_-]?bed|rail[_-]?bed|station[_-]?deck|deck)/i;
        stationNode.traverse((o) => {
          if (deckLocal !== null || !o.isMesh || !re.test(o.name || '')) return;
          let bb = o.geometry.boundingBox;
          if (!bb) { o.geometry.computeBoundingBox(); bb = o.geometry.boundingBox; }
          if (!bb) return;
          _mA.multiplyMatrices(_mInv, o.matrixWorld);
          const e = _mA.elements;
          let top = -Infinity;
          for (let k = 0; k < 8; k++) {
            const cx = (k & 1) ? bb.max.x : bb.min.x;
            const cy = (k & 2) ? bb.max.y : bb.min.y;
            const cz = (k & 4) ? bb.max.z : bb.min.z;
            const wy = e[1] * cx + e[5] * cy + e[9] * cz + e[13];
            if (wy > top) top = wy;
          }
          if (Number.isFinite(top)) deckLocal = top;
        });
        if (deckLocal === null) deckLocal = 0;
      }
      for (const st of plan.maglev.stations) {
        const R = Number(st.radius) || 340;
        const ring = plan.maglev.rings.find((r) => Math.abs((Number(r.radius) || 340) - R) < 1) || plan.maglev.rings[0];
        const deckY = ring && Number.isFinite(Number(ring.y)) ? Number(ring.y) : 24;
        const x = R * Math.cos(st.angle);
        const z = R * Math.sin(st.angle);
        const rec = {
          name: 'maglev_station', asset: 'mega_maglev', node: 'maglev_station', kind: 'maglev',
          x, y: Number.isFinite(st.y) ? st.y : deckY - deckLocal, z, ry: -st.angle - Math.PI / 2, scale: 1,
          sx: 1, sy: 1, sz: 1,
        };
        addNodeStatic(stationNode, placementMatrix(rec), 'mega_maglev');
        instances.push(rec);
      }
    }
  }

  // ── 3b. Round 8 static pieces (baked into the same static batch, merged by signature) ─────
  // `presentHosts` (declared above) = pieces that really made it into the scene; R9/R10/R11
  // mounts and anchors only attach to hosts in this set, so a missing host never leaves hardware
  // floating.
  // rimwall (chord modules whose ends sit on the r=440 ring; conflicts dropped by the layout)
  for (const rec of layout.rimwall) { if (addKitPiece('mega_rimwall', rec.node, rec)) { instances.push(rec); presentHosts.add(rec.name); } }
  // skyring (12 spans at y=96 + 6 piers at the span centres)
  for (const rec of layout.skyring) { if (addKitPiece('mega_skyring', rec.node, rec)) { instances.push(rec); presentHosts.add(rec.name); } }
  // mid-ring colossi (whole-GLB single assemblies, node origin = layout centre)
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    const rec = layout.monuments[key];
    if (!rec) continue;
    if (addAssembly(rec.asset, rec.node, rec)) { instances.push(rec); presentHosts.add(rec.name); }
  }
  // cyber megablocks (6-node kit, design picked per slot by clearance)
  for (const rec of layout.megablocks) { if (addKitPiece('mega_megablocks', rec.node, rec)) { instances.push(rec); presentHosts.add(rec.name); } }

  // R10 distance-aware LOD cell for a mounted show-hardware node: CULL.lodPx pixels (at 720p /
  // FOV 55) at the mount's closest possible camera distance, capped at CULL.lodCellMax metres.
  // Mounts inside / right above the playable cylinder (dmin = 1 m) get a sub-millimetre cell,
  // i.e. no clustering at all; far crown mounts get 0.2-1.0 m.
  function mountLodCell(rec) {
    const rr = Math.hypot(rec.x, rec.z);
    const hx = Math.max(0, rr - CULL.rPlay);
    const vy = Math.max(0, rec.y - CULL.yPlay, -rec.y);
    const d = Math.max(1, Math.hypot(hx, vy));
    return Math.min(CULL.lodCellMax, CULL.lodPx * d * _CULL_MPX);
  }

  // ── 3c. Round 9 show hardware (mega_show_arrays, baked into the same static batch) ───────
  // Deterministic mount list from the plan + R8 layout (never touches `instances`); each mount
  // is emitted only when its host is present and the kit node exists.
  const showModel = models[SHOW_ASSET] || null;
  const showSpecs = computeShowMounts(plan, layout);
  const showMounts = [];
  const showNodeMissing = new Set();
  if (showModel) {
    for (const rec of showSpecs) {
      if (!presentHosts.has(rec.host)) continue;
      const node = findNode(showModel, rec.node);
      if (!node) {
        if (!showNodeMissing.has(rec.node)) { showNodeMissing.add(rec.node); missing.push(`${SHOW_ASSET}#${rec.node}`); }
        continue;
      }
      addNodeStatic(node, placementMatrix(rec), SHOW_ASSET, mountLodCell(rec));
      showMounts.push(rec);
    }
  }

  // ── 3c-bis. Round 10 sky-crown light rig (mega_sky_crown, same static batch) ──────────────
  // 14 mounts (4 pyramid sky_fan, 2 arch sky_fan + 1 arch cloud_lens, 1 stadium cloud_lens,
  // 6 rimwall holo_ribbon). Same host-presence + kit-node rules as the R9 show arrays; the
  // records are appended to `showMounts` with `crown: true` (never to `instances`).
  const crownModel = models[SKY_CROWN_ASSET] || null;
  const crownSpecs = computeCrownMounts(plan, layout);
  const crownMounts = [];
  const crownNodeMissing = new Set();
  const crownTops = new Map();       // mount name -> node-local bbox top (m)
  // Node-local top of the mounted node (measured on the actual GLB geometry) for the crown anchor.
  function nodeLocalTop(node) {
    node.updateWorldMatrix(true, true);
    _mInv.copy(node.matrixWorld).invert();
    let top = -Infinity;
    node.traverse((o) => {
      if (!o.isMesh) return;
      let bb = o.geometry.boundingBox;
      if (!bb) { o.geometry.computeBoundingBox(); bb = o.geometry.boundingBox; }
      if (!bb) return;
      _mA.multiplyMatrices(_mInv, o.matrixWorld);
      const e = _mA.elements;
      for (let k = 0; k < 8; k++) {
        const cx = (k & 1) ? bb.max.x : bb.min.x;
        const cy = (k & 2) ? bb.max.y : bb.min.y;
        const cz = (k & 4) ? bb.max.z : bb.min.z;
        const wy = e[1] * cx + e[5] * cy + e[9] * cz + e[13];
        if (wy > top) top = wy;
      }
    });
    return Number.isFinite(top) ? top : 0;
  }
  if (crownModel) {
    for (const rec of crownSpecs) {
      if (!presentHosts.has(rec.host)) continue;
      const node = findNode(crownModel, rec.node);
      if (!node) {
        if (!crownNodeMissing.has(rec.node)) { crownNodeMissing.add(rec.node); missing.push(`${SKY_CROWN_ASSET}#${rec.node}`); }
        continue;
      }
      crownTops.set(rec.name, nodeLocalTop(node));
      addNodeStatic(node, placementMatrix(rec), SKY_CROWN_ASSET, mountLodCell(rec));
      crownMounts.push(rec);
    }
  }
  // R10 `showMounts` superset: R9 27 records first (byte-identical), then the 14 crown records.
  const allMounts = showMounts.concat(crownMounts);

  // ── 3c-ter. Round 11 festival kit (mega_festival_kit, same static batch) ────────────────────
  // mortar_pod / lantern_rig / stage_sign mounts resolved by computeFestivalMounts(plan, layout);
  // same host-presence + kit-node rules as show/crown. Records go to `festivalMounts` (never to
  // `instances` / `showMounts`); each installed mount adds one bbox-top anchor below.
  const festModel = models[FESTIVAL_ASSET] || null;
  const festSpecs = computeFestivalMounts(plan, layout);
  const festivalMounts = [];
  const festNodeMissing = new Set();
  const festTops = new Map();       // mount name -> node-local bbox top (m)
  if (festModel) {
    for (const rec of festSpecs) {
      if (!presentHosts.has(rec.host)) continue;
      const node = findNode(festModel, rec.node);
      if (!node) {
        if (!festNodeMissing.has(rec.node)) { festNodeMissing.add(rec.node); missing.push(`${FESTIVAL_ASSET}#${rec.node}`); }
        continue;
      }
      festTops.set(rec.name, nodeLocalTop(node));
      addNodeStatic(node, placementMatrix(rec), FESTIVAL_ASSET, mountLodCell(rec));
      festivalMounts.push(rec);
    }
  }

  // ── 3d. show anchors: { name, x, y, z, color } for night_show / neon_life ─────────────────
  const anchors = [];
  const anchorSeen = new Set();
  const pushAnchor = (name, x, y, z, color, kind, host) => {
    if (anchorSeen.has(name)) return;
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) return;
    anchorSeen.add(name);
    anchors.push({ name, x, y, z, color: color || 'white', kind: kind || 'point', host: host || null });
  };
  const localToWorld = (rec, lx, ly, lz) => {
    const sx = rec.sx ?? rec.scale ?? 1, sy = rec.sy ?? rec.scale ?? 1, sz = rec.sz ?? rec.scale ?? 1;
    const ry = rec.ry || 0, c = Math.cos(ry), s = Math.sin(ry);
    return [(rec.x || 0) + sx * lx * c + sz * lz * s, (rec.y || 0) + sy * ly, (rec.z || 0) - sx * lx * s + sz * lz * c];
  };
  for (const key of ['pyramid', 'stadium', 'arch', 'holotower']) {
    if (!presentHosts.has(key)) continue;
    const host = layout.monuments[key];
    for (const a of HOST_ANCHORS[key]) {
      const p = localToWorld(host, a.lx, a.ly, a.lz);
      pushAnchor(`anchor_${key}_${a.tag}`, p[0], p[1], p[2], a.color, a.kind, key);
    }
  }
  for (const rec of layout.rimwall) {
    if (!presentHosts.has(rec.name)) continue;
    for (const a of (HOST_ANCHORS[rec.node] || [])) {
      const p = localToWorld(rec, a.lx, a.ly, a.lz);
      pushAnchor(`anchor_${rec.name}_${a.tag}`, p[0], p[1], p[2], a.color, a.kind, rec.name);
    }
  }
  for (const rec of instances) {
    if (rec.kind === 'landmark' && rec.asset === 'mega_spire') {
      const p = localToWorld(rec, 0, 900.0, 0);
      pushAnchor('anchor_spire_crown', p[0], p[1], p[2], 'white', 'tower', rec.name);
    } else if (rec.kind === 'ad') {
      const ad = AD_ANCHOR_TOPS[rec.node];
      if (!ad) continue;
      const p = localToWorld(rec, 0, ad.top, 0);
      pushAnchor(`anchor_${rec.name}_top`, p[0], p[1], p[2], ad.color, ad.kind, rec.name);
    }
  }
  for (const m of allMounts) {
    const sp = SHOW_ANCHORS[m.node];
    if (!sp) continue;
    const p = localToWorld(m, sp.offset[0], sp.offset[1], sp.offset[2]);
    pushAnchor(`${m.name}_${sp.kind}`, p[0], p[1], p[2], sp.color, sp.kind, m.host);
    if (sp.ring) {
      const R = sp.ring;
      for (let k = 0; k < R.count; k++) {
        const a = (R.phaseDeg + k * 360 / R.count) * DEG;
        const q = localToWorld(m, R.radius * Math.cos(a), R.y, R.radius * Math.sin(a));
        pushAnchor(`${m.name}_pod_${k}`, q[0], q[1], q[2], sp.color, 'emitter', m.host);
      }
    }
  }
  // R10 crown anchors: one per installed mega_sky_crown mount, at the measured local bbox top of
  // the mounted node (world-transformed through the mount record).
  for (const m of crownMounts) {
    const meta = SKY_CROWN_ANCHORS[m.node];
    if (!meta) continue;
    const p = localToWorld(m, 0, crownTops.get(m.name) || 0, 0);
    pushAnchor(`${m.name}_${meta.kind}`, p[0], p[1], p[2], meta.color, meta.kind, m.host);
  }
  // R11 festival anchors: one per installed festival mount at the mounted node's local bbox top.
  for (const m of festivalMounts) {
    const meta = FESTIVAL_ANCHORS[m.node];
    if (!meta) continue;
    const p = localToWorld(m, 0, festTops.get(m.name) || 0, 0);
    pushAnchor(`${m.name}_${meta.kind}`, p[0], p[1], p[2], meta.color, meta.kind, m.host);
  }

  // ── 4. airships + flagship squad (InstancedMesh per type; update() rewrites the matrices) ──
  const airGroup = new THREE.Group();
  airGroup.name = 'Airship fleet';
  airGroup.userData.rsbNoMerge = true;
  const flagGroup = new THREE.Group();
  flagGroup.name = 'Flagship squad';
  flagGroup.userData.rsbNoMerge = true;
  const fleet = [];

  function airshipMatrix(s, t, out) {
    const mode = s.mode || 'orbit';
    let x = s.x || 0, y = s.y || 0, z = s.z || 0;
    let ry = faceCentre(x, z);
    const bob = Number.isFinite(s.bob) ? s.bob : 1.5;
    const hz = Number.isFinite(s.bobHz) ? s.bobHz : 0.1;
    const lift = bob * Math.sin(TAU * hz * t + (s.phase || 0));
    if (mode === 'orbit') {
      const r = Math.hypot(x, z) || 1;
      const th0 = Math.atan2(z, x);
      const dir = s.direction ?? 1;
      const th = th0 + dir * ((Number.isFinite(s.speed) ? s.speed : 4) / r) * t;
      x = r * Math.cos(th); z = r * Math.sin(th); y = (s.y || 0) + lift;
      // model +Z is the nose; tangent of the circle at th (scaled by orbit direction)
      ry = Math.atan2(-Math.sin(th) * dir, Math.cos(th) * dir);
    } else if (mode === 'pingpong') {
      const tx = s.tx ?? x, tz = s.tz ?? z, ty = s.ty ?? y;
      const dx = tx - x, dz = tz - z, dy = ty - y;
      const L = Math.hypot(dx, dz) || 1;
      const period = 2 * L;
      const u = (Number.isFinite(s.speed) ? s.speed : 4) * t;
      const m = ((u % period) + period) % period;
      const outbound = m < L;
      const f = (outbound ? m : period - m) / L;
      x += dx * f; z += dz * f; y += dy * f + lift;
      const sgn = outbound ? 1 : -1;
      ry = Math.atan2(dx * sgn, dz * sgn);
    } else {
      y = (s.y || 0) + lift;
    }
    ry += s.headingOffset || 0;
    _pA.set(x, y, z);
    _qA.setFromAxisAngle(Y_AXIS, ry);
    _sA.set(1, 1, 1);
    out.compose(_pA, _qA, _sA);
    return out;
  }

  const shipSpecs = [];
  for (const s of plan.airships) shipSpecs.push({ spec: s, asset: 'mega_airships', group: airGroup });
  for (const s of [...plan.flagship.ships, ...plan.flagship.escorts]) shipSpecs.push({ spec: s, asset: plan.flagship.asset, group: flagGroup });
  const shipsByType = new Map();
  for (const { spec, asset, group: grp } of shipSpecs) {
    const k = `${asset}|${spec.node || ''}`;
    if (!shipsByType.has(k)) shipsByType.set(k, { asset, group: grp, nodeName: spec.node || '', ships: [] });
    shipsByType.get(k).ships.push(spec);
  }
  for (const entry of shipsByType.values()) {
    const model = models[entry.asset];
    if (!model) continue;
    const node = findNode(model, entry.nodeName);
    if (!node) { missing.push(`${entry.asset}#${entry.nodeName}`); continue; }
    const transforms = entry.ships.map((s) => airshipMatrix(s, 0, new THREE.Matrix4()));
    const shipCull = makeShipCullCtx(entry.ships);   // R10: lower-bound distance over the whole flight path
    const meshes = buildInstanced(nodeBuckets(node, shipCull, transforms.length), transforms, entry.nodeName, entry.asset, true);
    for (const im of meshes) entry.group.add(im);
    fleet.push({ asset: entry.asset, node: entry.nodeName, ships: entry.ships, transforms, meshes });
    for (const s of entry.ships) {
      // heading at t=0 (orbit tangent / ping-pong direction / facing centre for static) — read
      // back from the same pose the instance matrix starts with, so the instance table agrees
      // with what the first frame draws.
      const m0 = airshipMatrix(s, 0, new THREE.Matrix4());
      const e0 = m0.elements;
      const ry0 = Math.atan2(e0[8], e0[10]);
      instances.push({
        name: s.name || entry.nodeName, asset: entry.asset, node: entry.nodeName,
        kind: entry.asset === 'mega_flagship' ? 'flagship' : 'airship',
        x: s.x || 0, y: s.y || 0, z: s.z || 0, ry: ry0, scale: 1, sx: 1, sy: 1, sz: 1,
        mode: s.mode || 'orbit',
      });
    }
  }

  // ── 5. bake the static batch ──────────────────────────────────────────────────────────────
  const staticGroup = new THREE.Group();
  staticGroup.name = 'Megacity static';
  staticGroup.userData.rsbNoMerge = true;
  staticGroup.matrixAutoUpdate = false;
  for (const b of staticBatch.values()) {
    const geometry = buildBucketGeometry(b);
    if (!geometry) continue;
    const mesh = new THREE.Mesh(geometry, b.material);
    mesh.name = `mega_static:${b.material.name || 'mat'}`;
    mesh.castShadow = false;
    mesh.receiveShadow = false;
    mesh.matrixAutoUpdate = false;
    mesh.userData.megacity = { material: b.material.name || '', tris: Math.round(b.tris) };
    staticGroup.add(mesh);
  }

  group.add(staticGroup, maglevGroup, airGroup, flagGroup);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── 6. driver ─────────────────────────────────────────────────────────────────────────────
  let clock = 0;
  function update(dt, elapsed, camera, state) { // eslint-disable-line no-unused-vars
    const step = Number.isFinite(dt) ? dt : 0;
    clock += step;
    const t = Number.isFinite(elapsed) ? elapsed : clock;
    for (let fi = 0; fi < fleet.length; fi++) {
      const entry = fleet[fi];
      const ships = entry.ships, tr = entry.transforms, meshes = entry.meshes;
      for (let i = 0; i < ships.length; i++) {
        airshipMatrix(ships[i], t, tr[i]);
        for (let m = 0; m < meshes.length; m++) meshes[m].setMatrixAt(i, tr[i]);
      }
      for (let m = 0; m < meshes.length; m++) meshes[m].instanceMatrix.needsUpdate = true;
    }
    // Round 11 night glow budget: writes the per-group emissive colour scalars only when the
    // factor moved (zero allocation; no-op at day/dusk and at the default multipliers).
    applyNightGlow(state);
  }

  // ── 7. stats ──────────────────────────────────────────────────────────────────────────────
  const materialSet = new Map();
  let draws = 0, tris = 0, verts = 0;
  const drawsByGroup = { static: 0, maglev: 0, airships: 0, flagship: 0 };
  group.traverse((o) => {
    if (!o.isMesh) return;
    draws++;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) if (m) materialSet.set(m.uuid, m);
    const g = o.geometry;
    const posAttr = g.getAttribute('position');
    const t = g.index ? g.index.count / 3 : (posAttr ? posAttr.count / 3 : 0);
    const v = posAttr ? posAttr.count : 0;
    const mult = o.isInstancedMesh ? o.count : 1;
    tris += t * mult; verts += v * mult;
    let p = o;
    while (p && p.parent !== group) p = p.parent;
    if (p === maglevGroup) drawsByGroup.maglev++;
    else if (p === airGroup) drawsByGroup.airships++;
    else if (p === flagGroup) drawsByGroup.flagship++;
    else drawsByGroup.static++;
  });
  const materials = [...materialSet.values()];
  // canonical materials grouped by palette name (m5 night_show / m9 neon_life drive them by group)
  const materialGroups = { cyan: [], magenta: [], amber: [], white: [], red: [], windows: [], ads: [] };
  const MATERIAL_GROUP_OF = {
    neon_cyan: 'cyan', neon_magenta: 'magenta', neon_amber: 'amber', neon_white: 'white', neon_red: 'red',
    mega_windows: 'windows', mega_ads: 'ads',
  };
  for (const m of materials) {
    const g = m && m.name !== undefined ? MATERIAL_GROUP_OF[m.name] : undefined;
    if (g) materialGroups[g].push(m);
  }

  // ── Round 11 night glow budget table (build-time allocation only) ───────────────────────────
  // Flat per-material records over the seven emissive groups; base emissive RGB captured once.
  const glowGroupMats = GLOW_GROUPS.map((g) => materialGroups[g] || []);
  const glowMat = [];
  const glowMatGroup = [];
  for (let g = 0; g < GLOW_GROUPS.length; g++) {
    const arr = glowGroupMats[g];
    for (let i = 0; i < arr.length; i++) {
      const m = arr[i];
      if (!m || !m.emissive) continue;
      glowMat.push(m); glowMatGroup.push(g);
    }
  }
  const glowMatCount = glowMat.length;
  const glowMatBase = new Float64Array(glowMatCount * 3);
  for (let i = 0; i < glowMatCount; i++) {
    const e = glowMat[i].emissive;
    glowMatBase[i * 3] = e.r; glowMatBase[i * 3 + 1] = e.g; glowMatBase[i * 3 + 2] = e.b;
  }
  const glowPlanMul = GLOW_GROUPS.map((g) => {
    const v = plan.nightGlow ? plan.nightGlow[g] : undefined;
    return v === undefined ? 1 : glowClamp(v);
  });
  let glowEnabled = !(plan.nightGlow && plan.nightGlow.enabled === false);
  const glowLastK = new Float64Array(GLOW_GROUPS.length).fill(1);
  const glowState = {
    enabled: glowEnabled, weight: 0, nightF: 0, duskF: 0, stormF: 0,
    groups: {}, scale: {}, effective: {}, materials: glowMatCount, writes: 0,
  };
  for (let g = 0; g < GLOW_GROUPS.length; g++) {
    glowState.groups[GLOW_GROUPS[g]] = glowGroupMats[g].length;
    glowState.scale[GLOW_GROUPS[g]] = 1;
    glowState.effective[GLOW_GROUPS[g]] = glowPlanMul[g];
  }
  function applyNightGlow(state) {
    let nf = 0, df = 0, sf = 0;
    if (state && typeof state === 'object') {
      if (typeof state.nightF === 'number' && Number.isFinite(state.nightF)) nf = state.nightF;
      if (typeof state.duskF === 'number' && Number.isFinite(state.duskF)) df = state.duskF;
      if (typeof state.stormF === 'number' && Number.isFinite(state.stormF)) sf = state.stormF;
    }
    nf = nf < 0 ? 0 : nf > 1 ? 1 : nf; df = df < 0 ? 0 : df > 1 ? 1 : df;
    const master = glowClamp01(tune.glow);
    const w = glowEnabled ? nightGlowWeight(nf, df) * master : 0;
    glowState.nightF = nf; glowState.duskF = df; glowState.stormF = sf;
    glowState.weight = w; glowState.enabled = glowEnabled;
    let writes = 0;
    for (let g = 0; g < GLOW_GROUPS.length; g++) {
      const eff = glowEnabled ? glowPlanMul[g] * glowClamp(tune[GLOW_TUNE_KEYS[GLOW_GROUPS[g]]]) : 1;
      glowState.effective[GLOW_GROUPS[g]] = eff;
      const k = 1 - w * (1 - eff);
      glowState.scale[GLOW_GROUPS[g]] = k;
      if (k === glowLastK[g]) continue;
      glowLastK[g] = k;
      for (let i = 0; i < glowMatCount; i++) {
        if (glowMatGroup[i] !== g) continue;
        const e = glowMat[i].emissive;
        e.r = glowMatBase[i * 3] * k;
        e.g = glowMatBase[i * 3 + 1] * k;
        e.b = glowMatBase[i * 3 + 2] * k;
        writes++;
      }
    }
    glowState.writes += writes;
    return w;
  }
  function restoreGlow() {
    for (let i = 0; i < glowMatCount; i++) {
      const e = glowMat[i].emissive;
      e.r = glowMatBase[i * 3]; e.g = glowMatBase[i * 3 + 1]; e.b = glowMatBase[i * 3 + 2];
    }
    glowLastK.fill(1);
  }
  // Write the glow knobs from an object: tune names (glowWindows …), group names (windows …),
  // and the 0..1 master `glow` / `enabled`. Returns the live nightGlow state.
  function setNightGlow(partial) {
    if (partial && typeof partial === 'object') {
      if (partial.enabled !== undefined) glowEnabled = !!partial.enabled;
      if (partial.glow !== undefined) tune.glow = glowClamp01(partial.glow);
      for (let g = 0; g < GLOW_GROUPS.length; g++) {
        const key = GLOW_TUNE_KEYS[GLOW_GROUPS[g]];
        if (partial[key] !== undefined) tune[key] = glowClamp(partial[key]);
        else if (partial[GLOW_GROUPS[g]] !== undefined) tune[key] = glowClamp(partial[GLOW_GROUPS[g]]);
      }
    }
    return glowState;
  }
  for (const name of MEGACITY_ASSETS) {
    const a = assets[name];
    a.instances = instances.reduce((n, r) => n + (r.asset === name ? 1 : 0), 0);
    a.tris = Math.round(trisByAsset[name] || 0);
    a.materials = matsByAsset[name] ? matsByAsset[name].size : 0;
  }
  // show hardware is not part of the 140-record `instances` table: count its mounts on the asset.
  assets[SHOW_ASSET].instances = showMounts.length;
  assets[SKY_CROWN_ASSET].instances = crownMounts.length;
  assets[FESTIVAL_ASSET].instances = festivalMounts.length;
  // kit nodes that actually made it in
  const nodeReport = {
    mega_maglev: ['maglev_span', 'maglev_pylon', 'maglev_station'],
    mega_holo_ads: ['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon'],
    mega_airships: ['airship_a', 'airship_b'],
    mega_rimwall: ['rimwall_a', 'rimwall_b'],
    mega_skyring: ['skyring_span', 'skyring_pier'],
    mega_pyramid: ['pyramid_assembly'],
    mega_stadium: ['stadium_assembly'],
    mega_megablocks: ['megablock_a', 'megablock_b', 'megablock_c', 'megablock_d', 'megablock_e', 'megablock_f'],
    mega_holotower: ['holotower_assembly'],
    mega_flagship: ['mothership_a', 'escort_a'],
    mega_arch: ['arch_assembly'],
    mega_show_arrays: SHOW_NODE_NAMES,
    mega_sky_crown: SKY_CROWN_NODE_NAMES,
    mega_festival_kit: FESTIVAL_NODE_NAMES,
  };
  for (const [assetName, nodes] of Object.entries(nodeReport)) {
    if (!assets[assetName].ok) continue;
    assets[assetName].nodes = nodes.filter((n) => !missing.includes(`${assetName}#${n}`) && !nodeFallbacks.includes(`${assetName}#${n}`));
  }

  const countFleet = (asset) => fleet.filter((e) => e.asset === asset).reduce((n, e) => n + e.ships.length, 0);
  const stats = {
    assets: { loaded: MEGACITY_ASSETS.filter((n) => assets[n].ok).length, missing: missing.length, total: MEGACITY_ASSETS.length },
    instances: instances.length,
    draws,
    tris: Math.round(tris),
    verts: Math.round(verts),
    drawsByGroup,
    materials: materials.length,
    materialNames: materials.map((m) => m.name || m.type || 'material'),
    airships: countFleet('mega_airships'),
    flagship: countFleet('mega_flagship'),
    droppedSkyline: droppedSkyline.length,
    nodeFallbacks: nodeFallbacks.slice(),
    byAsset: Object.fromEntries(MEGACITY_ASSETS.map((n) => [n, { ok: assets[n].ok, instances: assets[n].instances, tris: assets[n].tris }])),
    anchors: anchors.length,
    showArrays: {
      asset: SHOW_ASSET,
      ok: !!showModel,
      expected: showSpecs.length,
      placed: showMounts.length,
      byNode: Object.fromEntries(SHOW_NODE_NAMES.map((n) => [n, showMounts.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      specByNode: Object.fromEntries(SHOW_NODE_NAMES.map((n) => [n, showSpecs.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      missingNodes: [...showNodeMissing],
      tris: Math.round(trisByAsset[SHOW_ASSET] || 0),
    },
    crown: {
      asset: SKY_CROWN_ASSET,
      ok: !!crownModel,
      expected: crownSpecs.length,
      placed: crownMounts.length,
      byNode: Object.fromEntries(SKY_CROWN_NODE_NAMES.map((n) => [n, crownMounts.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      specByNode: Object.fromEntries(SKY_CROWN_NODE_NAMES.map((n) => [n, crownSpecs.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      missingNodes: [...crownNodeMissing],
      tris: Math.round(trisByAsset[SKY_CROWN_ASSET] || 0),
    },
    festival: {
      asset: FESTIVAL_ASSET,
      ok: !!festModel,
      expected: festSpecs.length,
      placed: festivalMounts.length,
      byNode: Object.fromEntries(FESTIVAL_NODE_NAMES.map((n) => [n, festivalMounts.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      specByNode: Object.fromEntries(FESTIVAL_NODE_NAMES.map((n) => [n, festSpecs.reduce((c, m) => c + (m.node === n ? 1 : 0), 0)])),
      missingNodes: [...festNodeMissing],
      tris: Math.round(trisByAsset[FESTIVAL_ASSET] || 0),
    },
    glow: {
      enabled: glowEnabled,
      materials: glowMatCount,
      groups: Object.fromEntries(GLOW_GROUPS.map((g, i) => [g, glowGroupMats[i].length])),
      plan: Object.fromEntries(GLOW_GROUPS.map((g, i) => [g, glowPlanMul[i]])),
      tuneKeys: Object.keys(GLOW_TUNE_DEFAULT).length,
    },
    cull: { ...cullStats },
  };

  function dispose() {
    restoreGlow();     // R11: put the canonical emissives back to their authored colours
    group.traverse((o) => { if (o.isMesh && o.geometry) o.geometry.dispose(); });
    if (group.parent) group.parent.remove(group);
  }

  return {
    group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose,
    materialGroups, anchors, showMounts: allMounts,
    tune, nightGlow: glowState, setNightGlow, festivalMounts,
  };
}
