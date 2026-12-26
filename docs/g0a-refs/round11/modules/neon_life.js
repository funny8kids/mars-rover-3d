import * as THREE from 'three';

// Round 11 "Gala Finale · Skyline Balance + Fireworks Gala" — neon_life v5 (m10). Whole-file
// superset of the Round-10 v4 module (docs/g0a-refs/round10/modules/neon_life.js @ 4b640dec):
// every R10 export, method, field, uniform name, tune key, counts key, stats key, lane / anchor
// / mount layout and the R10 baseline look are preserved bit-for-bit at defaults (showResponse 0,
// showBalance all 1, burst 0, R10 LOD tiers 0 / 1 / 2). New uniforms are exactly 0 at rest.
//
// v5 adds four opt-in layers (all default-neutral; R11 contract superset):
//   • finer LOD ladder — export LOD_LEVELS with six rungs 0..5: R10 rungs 0 (hi/ultra) /
//     1 (std) / 2 (low) are unchanged; rung 3 eco = 30 % cars · 6 beams · pillar inner shell
//     only, rung 4 min = 22 % · 4 · inner, rung 5 micro = 15 % · 3 · inner. setLODLevel(level)
//     accepts any number 0..5 (fractional interpolates between adjacent rung car / beam
//     counts; rungs 3..5 use an exact car prefix clamped to the previous rung so cars are
//     monotone non-increasing) or 'eco'/'min'/'micro'; setLOD('eco'|'min'|'micro') works too.
//     From level 3 up the sky pillar's outer halo shell (640 tris) is dropped via drawRange.
//     setTrisBudget(maxTris) picks the finest rung whose drawn tris <= budget; opts.lodLevel /
//     opts.trisBudget apply it at construction. R10 setLOD(0/1/2), setQuality(tier) and the
//     density inference are untouched (R10 selftest passes unmodified).
//   • show balance — return key `showBalance` (default every field 1): per-program per-layer
//     multipliers A/B/C x traffic/beacon/beam/pillar, written as the separate uniform delta
//     uBal = mul - 1 (exact 0 at default, so R10 gains are unchanged). Mutate in place:
//     life.showBalance.B.pillar = 0.7.
//   • program response v5 — return object `response.level` (0..1, default 0; also
//     setShowResponse(v) / opts.showResponse): adds program-distinct spatial motion on top of
//     the R10 show — A travelling tide, B double-time strobe, C slow swell — through the new
//     uniform uResp (0 at rest -> exact R10 look).
//   • firework burst sync — setBurst(level, azimuth, phase), pulseBurst(strength, azimuth)
//     (one-shot 1.0 s deterministic attack/decay curve on clockT) or optional state.burst /
//     env.burst (+ burstPhase / burstAz) scalars: drives the new uniforms uBurst / uBurstPhase
//     / uBurstAz. Beacons sweep an azimuthal ring wave from the burst seat, traffic / beams /
//     pillar flash and mix 30 % toward warm white. Every term is an exact x1 / +0 at uBurst 0.
//     burstAuto (opts.burstAuto / setBurstAuto(true), default off): reads state.clock + state.nightF
//     and replays the R11 director timetable (export BURST_SCHEDULE, 120 s period, 8 s startAt,
//     28 s duration, A/B/C = cycle % 3) as burst envelopes — zero main.js wiring when enabled;
//     opts.burstSchedule = m5.NIGHT_SHOW_FIREWORKS or m4.FIREWORKS_PROGRAMS (or setBurstSchedule)
//     overrides the built-in mirror at construction / runtime.
// New return keys: setLODLevel, setTrisBudget, showBalance, response, setShowResponse, setBurst,
// pulseBurst, setBurstAuto, setBurstSchedule. New exports: LOD_LEVELS, BURST_SCHEDULE,
// BURST_AUTO_TIMING.
// New uniforms (18 floats, all 0 at rest):
//   traffic  uBurst uBurstPhase uBurstAz uResp uBal
//   beacons  uBurst uBurstPhase uBurstAz uResp uBal
//   beams    uBurst uBurstPhase uResp uBal        (+ uShowRate declared in BEAM_FS)
//   pillar   uBurst uBurstPhase uResp uBal
//
// Round 10 "Rain Night Gala" — neon_life v4 (m8). Whole-file superset of the Round-9 v3 module:
// every R9 export, method, field, uniform name, tune key, counts key, lane / anchor / mount
// layout and the R9 baseline look are preserved bit-for-bit at rest (no show, no pre-show, full
// LOD): every new uniform is exactly 0 at rest and every new shader term reduces to x1 / +0.
//
// v4 adds four things consumed by the Round-10 show 2.0 director (night_show v2) and the
// quality tiers:
//   • show 2.0 response — three rotating programs (A cyan tide / B magenta storm /
//     C white finale). m5 calls setShow(level, phase, program) with program 0/1/2
//     (strings 'A'/'B'/'C'/'cyan'/'magenta'/'white' accepted too); setProgram(program, pre),
//     state.program / state.pre in update() and opts.env.pre / opts.env.program are also read.
//     New scalar uniforms on all four materials (all 0 at rest):
//       uProgram   0/1/2 program palette selector (shader mix-chain: A cyan, B magenta/red,
//                  C white-hot/gold; C also gets a "hot" gain +25 % traffic/beacons/shafts,
//                  +35 % pillar)
//       uShowRate  rhythm delta (speed = 1 + uShowRate): A 0 (R9 pace), B +0.5 at full level
//                  (double-time storm), C -0.25 (slow swell); pre-show adds up to +0.35
//       uPre       0..1 pre-show anticipation ramp (3 s window): lifts beacons +10 %, traffic
//                  +10 %, shafts +16 %, pillar +15 %, previews the programme tint and sweeps
//   • pre-show anticipation: night_show v2's `state.pre` is the seconds remaining in its 3 s
//     pre-show window (0 outside). update() converts it (ramp = 1 - pre/3) when present in the
//     state argument, or reads the mirrored opts.env.pre / opts.env.program scalars (pass
//     `env` to createNeonLife — recommended one-token main.js wiring). Optional 4th argument
//     setShow(level, phase, program, pre01) accepts a 0..1 ramp or >1 seconds remaining.
//   • quality LOD for traffic + searchlights (drawRange only; geometry / counts untouched):
//     ultra|hi (lod 0) all cars + all beams · std (lod 1) 62 % cars + 12 beams · low (lod 2)
//     38 % cars + 8 beams. setQuality('std'|'hi'|'ultra'|'low') and new setLOD(level|tier);
//     the initial tier is opts.quality/tier/lod, else inferred from opts.density (<=0.60 std,
//     >=0.95 ultra) so main.js' std density 0.55 lands on LOD 1 without wiring.
//   • performance stats — new live `stats` object (stable key set, scalar writes only, zero
//     allocation): tier, lod, pixelRatio, draws, drawsActive, cars, carsDrawn, arcs, arcsDrawn,
//     beacons, beams, beamsDrawn, tris, trisDrawn, trafficTrisDrawn, beamTrisDrawn, frames,
//     program, pre, show, phase, rate. New return keys: stats, setLOD, setProgram (superset).
//
// Round 9 "Rain Neon · Sky Show" — neon_life v3 (m9). Whole-file superset of the Round-8 v2
// module: every R8 export, method, field, uniform name, lane / anchor / mount layout and the R8
// baseline look are preserved bit-for-bit while no show runs (tune all 1, setShow level 0).
//
// v3 adds the show-driven modulation consumed by fx/night_show.js:
//   • setShow(level, phase) — level clamped 0..1, phase wrapped to [0,1). With level 0 the whole
//     layer returns exactly to the R8 baseline (all show uniforms 0, uLevel formulas unchanged).
//   • tune — live per-layer intensity multipliers tune.beam / tune.pillar / tune.traffic /
//     tune.beacon (default 1, non-finite / negative -> 1), read every frame. e.g. life.tune.beam = 0.8.
//   Show gains at level L (live in the four existing shaders; new uniforms uShow on all four +
//   uShowPhase on the beacons; no new pass / draw call; update() stays allocation-free):
//     searchlights  brightness ×(1 + 0.9·L),  swing amplitude ×(1 + 0.8·L)
//     sky pillar    brightness ×(1 + 1.2·L) + 3 Hz pulse (2–4 Hz band, ±30 % · L)
//     traffic       brightness ×(1 + 0.35·L)
//     beacons       base ×(1 + 0.45·L) + synchronized azimuth wave L·(0.18 + 0.95·wave⁴)
//   Every uShow term multiplies to x*1.0 / +0.0 at L = 0, so level 0 is bit-identical to R8.
//
// Round 8 "Sky Vault" — neon_life v2 (m13). The living light layer over the besieged ring city,
// rebuilt around the Round-8 megastructure layout:
//
//   1. sky traffic  — 8 circular traffic lanes, 360–480 ribbon craft total (density driven).
//      The hero lane is the low rim halo at r=250 / y=62 (just inside the round-8 skyring at
//      r=264 / y=96, directly overhead when standing in the pit). Every lane is tested against
//      the megastructures (round-8 placement from m12's plan when handed in via opts.instances /
//      opts.plan, otherwise the conservative built-in round-7 measured footprints + round-8
//      layout envelopes): arcs whose path would pierce a structure are NOT set, and the lane
//      survives as 1..N arcs with soft fade-in/out ends. One draw call, zero CPU per car.
//   2. beacons      — 40–60 blinking additive points on the new crowns: rimwall buttress towers,
//      skyring piers, pyramid apex (840 m), stadium apex (400 m), arch crown + tower tips (520 m),
//      holotower (430 m), megablock roofs (300–640 m) and both motherships. one draw call.
//   3. searchlights — 16–20 additive cones standing on the same crowns (cyan / magenta / amber
//      alternating), swaying on the GPU. one draw call.
//   4. sky pillar   — a 1700 m breathing column of light wrapped around spire's tether from the
//      crown (−300, 912, −700) to (−300, 2612, −700): cyan-white at the base → violet at the top.
//      one draw call.
//   5. holo pulse   — the gentle emissive breathing on the mega_ads materials handed in by
//      megacity.js (unchanged from round 7).
//
// Interface is a superset of round 7: { group, update, setQuality, setPixelRatio, resize, dispose,
// counts, materials, holo } (+ anchors, lanes, layout, obstacles for audits/selftests).
// Deterministic (seeded mulberry32), allocation-free per frame, fades in with nightF / duskF.

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;

// ───────────────────────────── lane candidates (round-8 WP radii / altitudes) ─────────────

const LANE_CANDIDATES = [
  { id: 'rim-halo', R: 250, y: 62,  speed: 42, weight: 1.34, hero: 0.60,
    a: { tail: [1.00, 0.50, 0.15], head: [1.00, 0.94, 0.80] },
    b: { tail: [0.08, 0.70, 1.00], head: [0.86, 0.97, 1.00] } },
  { id: 'ring-292', R: 292, y: 140, speed: 54, weight: 1.00, hero: 0.10,
    a: { tail: [0.06, 0.68, 1.00], head: [0.84, 0.97, 1.00] },
    b: { tail: [1.00, 0.12, 0.58], head: [1.00, 0.84, 0.95] } },
  { id: 'ring-385', R: 385, y: 138, speed: 62, weight: 1.00, hero: 0.06,
    a: { tail: [1.00, 0.14, 0.60], head: [1.00, 0.85, 0.96] },
    b: { tail: [1.00, 0.48, 0.08], head: [1.00, 0.93, 0.76] } },
  { id: 'ring-495', R: 495, y: 215, speed: 72, weight: 0.92, hero: 0.04,
    a: { tail: [1.00, 0.46, 0.06], head: [1.00, 0.92, 0.74] },
    b: { tail: [0.16, 0.60, 1.00], head: [0.82, 0.95, 1.00] } },
  { id: 'ring-560', R: 560, y: 330, speed: 82, weight: 0.86, hero: 0.0,
    a: { tail: [0.20, 0.65, 1.00], head: [0.84, 0.96, 1.00] },
    b: { tail: [1.00, 0.16, 0.64], head: [1.00, 0.86, 0.97] } },
  { id: 'ring-690', R: 690, y: 470, speed: 92, weight: 0.78, hero: 0.0,
    a: { tail: [0.10, 0.78, 0.92], head: [0.82, 0.98, 1.00] },
    b: { tail: [1.00, 0.40, 0.08], head: [1.00, 0.92, 0.78] } },
  { id: 'ring-760', R: 760, y: 560, speed: 100, weight: 0.72, hero: 0.0,
    a: { tail: [0.42, 0.56, 1.00], head: [0.90, 0.94, 1.00] },
    b: { tail: [0.82, 0.36, 1.00], head: [0.97, 0.88, 1.00] } },
];

// Proven-clear inner corridor (r 250–470, above every r<=500 R7/R8 prop, below the mothership
// orbit at y≈380 and inside the skyring/rimwall envelope). First fallback (r=250, y=118) is the
// second tier of the hero halo under the skyway; the rest only fill in when a candidate is
// mostly blocked by megastructures, so the lane count always stays in the 7–8 range.
const FALLBACK_LANES = [
  { id: 'rim-halo-2', R: 250, y: 118, speed: 46, weight: 0.95, hero: 0.22,
    a: { tail: [0.10, 0.74, 1.00], head: [0.88, 0.98, 1.00] },
    b: { tail: [1.00, 0.38, 0.30], head: [1.00, 0.90, 0.84] } },
  { id: 'ring-292-2', R: 292, y: 208, speed: 58, weight: 0.85, hero: 0.06,
    a: { tail: [1.00, 0.30, 0.72], head: [1.00, 0.88, 0.98] },
    b: { tail: [0.62, 0.70, 1.00], head: [0.92, 0.96, 1.00] } },
  { id: 'ring-380-2', R: 380, y: 282, speed: 66, weight: 0.80, hero: 0.04,
    a: { tail: [1.00, 0.58, 0.12], head: [1.00, 0.95, 0.82] },
    b: { tail: [0.30, 0.80, 1.00], head: [0.88, 0.98, 1.00] } },
  { id: 'ring-470-2', R: 470, y: 425, speed: 74, weight: 0.72, hero: 0.0,
    a: { tail: [0.55, 0.50, 1.00], head: [0.93, 0.94, 1.00] },
    b: { tail: [1.00, 0.22, 0.52], head: [1.00, 0.86, 0.94] } },
];

// ───────────────────────────── megastructure footprints (for lane arcs) ─────────────────────
// Round-7 landmarks as measured in docs/g0a-refs/round7/out/megacity_plan.json (world metres).
// [cx, cz, hx, hz, top]
const R7_BOXES = [
  [520.0, 160.0, 170.0, 130.0, 267.8],      // refinery
  [170.0, 520.0, 95.6, 35.0, 254.5],        // gate
  [720.0, -320.0, 187.2, 167.3, 521.4],     // arcology_a_1
  [980.0, 240.0, 134.8, 120.5, 375.4],      // arcology_a_2 (scaled 0.72)
  [-640.0, 520.0, 196.0, 89.0, 121.9],      // arcology_b podium
];
// [cx, cz, r, top]
const R7_DISCS = [
  [-300.0, -700.0, 95.0, 2608.5],           // spire
  [-546.9, 444.3, 54.1, 520.0],             // arcology_b twin_a
  [-733.1, 595.7, 53.5, 460.0],             // arcology_b twin_b
  [253.4, -779.9, 177.5, 167.4],            // sky_landmark_dome re-seated at 288 deg
  [458.5, -679.8, 55.4, 428.2],             // sky_landmark_monolith re-seated at 304 deg
  [-410.0, 710.1, 53.8, 422.2],             // sky_landmark_antenna (120 deg)
];
// The 17 skyline towers still standing in round 8: round 7 dropped 00/01/02/04/05/08/16/17,
// m12's round-8 collision pass drops 11 (stadium 210), 20 and 21 (pyramid 100).
const R7_TOWERS = [
  [536.2, -640.9, 17.5, 418.0], [0.0, -830.3, 41.2, 364.5], [-139.2, -801.1, 25.0, 377.0],
  [-538.6, -641.9, 39.6, 366.2], [-634.9, -534.1, 74.5, 299.2], [-696.7, -402.3, 48.0, 314.5],
  [-783.3, -287.1, 23.7, 330.0], [-794.8, -140.1, 44.3, 277.1], [-792.0, 144.5, 63.2, 316.3],
  [-753.6, 278.9, 83.0, 259.2], [-536.7, 638.5, 17.0, 275.0], [-281.5, 782.8, 73.1, 219.2],
  [141.5, 802.6, 45.2, 244.5],
  [284.5, 782.7, 20.4, 233.0], [522.9, 624.1, 76.1, 184.2], [638.1, 535.4, 36.4, 204.5],
  [689.1, 407.6, 59.5, 227.9], [776.5, 277.7, 66.9, 139.2],
];

// Round-8 kit envelope (conservative; used when no m12 plan is handed in). Every ring piece
// follows the ring axial rule: local +X tangent, +Z toward the pit centre => ry = atan2(-x,-z).
const MEGABLOCK_TOPS = { megablock_a: 300, megablock_b: 360, megablock_c: 420, megablock_d: 480, megablock_e: 560, megablock_f: 640 };
// measured on mega_megablocks.glb (m5): local half extents x/z and roof seats
const MEGABLOCK_FOOT = { megablock_a: [58, 41], megablock_b: [57, 34], megablock_c: [54, 39], megablock_d: [54, 41], megablock_e: [60, 41], megablock_f: [61, 42] };
const MEGABLOCK_CROWN = {           // local seats: flat roof for a/c/d/e/f, crown spire for b (−28, 360)
  megablock_a: [[0, 303.0, 0]],
  megablock_b: [[-28.0, 361.5, 0]],
  megablock_c: [[0, 423.0, 0]],
  megablock_d: [[0, 483.0, 0]],
  megablock_e: [[0, 563.0, 0]],
  megablock_f: [[0, 643.0, 0]],
};
// >>> R8 SNAPSHOT (synced from m12 round8_plan.json by scripts/sync_snapshot.py)
// source sha256: 28e16a58f7849b87271fd60454eee86941b6c0c6a5e8387081a42e09b6b2752f
// rimwall kept 6/12 (dropped 6); skyring 12 spans + 6 piers at placedRadius 255.0044;
// colossi 4; megablocks 10; motherships 2. Regenerate: python3 scripts/sync_snapshot.py
const DEFAULT_MEGABLOCKS = [
  ['megablock_a', 315.0, 580.0], ['megablock_b', 43.0, 640.0], ['megablock_c', 122.0, 650.0], ['megablock_d', 145.0, 540.0], ['megablock_e', 185.0, 560.0],
  ['megablock_f', 289.0, 570.0], ['megablock_a', 301.0, 640.0], ['megablock_b', 52.0, 540.0], ['megablock_c', 175.0, 650.0], ['megablock_d', 59.0, 650.0],
];
const DEFAULT_RIMWALL = [[3, 105.0, 'rimwall_b'], [4, 135.0, 'rimwall_a'], [5, 165.0, 'rimwall_b'], [8, 255.0, 'rimwall_a'], [9, 285.0, 'rimwall_b'], [10, 315.0, 'rimwall_a']];
const DEFAULT_SKYRING_PIERS = [0, 2, 4, 6, 8, 10];
const DEFAULT_MONUMENTS = [
  ['pyramid', 'mega_pyramid', 'pyramid_assembly', 640.0, 100.0],
  ['stadium', 'mega_stadium', 'stadium_assembly', 620.0, 210.0],
  ['arch', 'mega_arch', 'arch_assembly', 600.0, 254.0],
  ['holotower', 'mega_holotower', 'holotower_assembly', 560.0, 160.0],
];
const RIMWALL_PLACE_R = 425.0074;   // m12 placedRadius = 440*cos15deg
const SKYRING_PLACE_R = 255.0044;   // m12 placedRadius = 264*cos15deg
const DEFAULT_RIMWALL_SX = 0.9989507003956941;   // 2*440*sin15deg / 228
const DEFAULT_SKYRING_SX = 1.0048268809862568;   // 2*264*sin15deg / 136
// <<< R8 SNAPSHOT
// Anchor seats measured on the delivered round-8 GLBs (scripts/glb_probe.py + glb_anchor_scan.py;
// local node space: +X tangent, +Z toward the pit centre, +Y up). They sit 1–3 m above the
// authored tops so the depth-tested glow sprites never sink into the shells.
const RIMWALL_TOWERS = {                       // 3 buttress towers per segment; the two outer ones carry beacons
  rimwall_a: [[-76.0, 189.0, 15.5], [76.0, 182.4, 15.5]],   // top 188.0 / 181.4
  rimwall_b: [[-78.0, 183.0, 15.5], [78.0, 183.0, 15.5]],   // top 182.0 / 182.0
  default: [[-77.0, 186.0, 15.5], [77.0, 186.0, 15.5]],
};
const SKYRING_PIER_CAP = [0, 97.6, -9.4];      // outer edge of the 20 m pier cap (top y=96, span half-width 8)
const PYRAMID_APEX = [0, 841.0, 0];            // obelisk tip at 840
const PYRAMID_CORNERS = [[51.0, 713.5, 0], [0, 713.5, 51.0], [-51.0, 713.5, 0], [0, 713.5, -51.0]]; // corner tier tops 712.1 @ r50.3
const STADIUM_DOME_TOP = [0, 325.0, 0];        // lantern apex at 323.3
const STADIUM_TOWERS = [[172, 283.7, 43.5], [172, 368.7, 133.4], [172, 328.7, 223.5], [172, 403.7, 313.5]]; // r, y, az deg
const ARCH_CROWN = [0, 629.0, 0];              // crown spike at 627.6 (m8 05:51 GLB)
const ARCH_TOWERS = [[-240.0, 512.0, 0], [240.0, 512.0, 0]];  // twin tower tips at 510.3
const HOLO_APEX = [0, 431.5, 0];
const HOLO_MASTS = [[8.5, 428.6, 8.5], [-8.5, 428.6, 8.5], [-8.5, 428.6, -8.5], [8.5, 428.6, -8.5]]; // 4 masts at az 45+90k, r 12, top 427.2
const HOLO_RINGS = [[-69.0, 271.0, 0], [69.0, 271.0, 0]];     // widest emitter ring (r≈70 at y≈270)
const FLAGSHIP_BEACONS = [[0, 79.0, -190], [0, 54.5, 0], [0, 76.5, 110]]; // stern fin 77.6, dorsal 53, fore fin 75.2

// ───────────────────────────── shaders (GLSL ES 1.00) ─────────────────────────────

const TRAFFIC_VS = /* glsl */`
uniform float uTime;
uniform vec3 uCam;
attribute vec4 aRing;   // R, altitude, signed speed (m/s), phase 0..1
attribute vec4 aArc;    // arc start angle, arc span, fade fraction (0 = full ring), spare
attribute vec4 aBody;   // length, width, bob phase, hero boost
attribute vec2 aCorner; // t: 0 tail .. 1 head ; side: -1 .. +1
attribute vec3 aTail;
attribute vec3 aHead;
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
varying float vAz;      // R11 v5: azimuth of the ribbon seat (radians, same frame as beacons)
void main() {
  float R = aRing.x;
  float span = aArc.y;
  float arcLen = max(span * R, 1.0);
  float u = fract(aRing.w + aRing.z * uTime / arcLen);
  float dir = aRing.z < 0.0 ? -1.0 : 1.0;
  float ang = aArc.x + u * span - dir * (1.0 - aCorner.x) * aBody.x / R;
  float bob = 0.7 * sin(uTime * 0.23 + aBody.z * 6.2831853);
  vec3 p = vec3(R * cos(ang), aRing.y + bob, R * sin(ang));
  vec3 axis = dir * vec3(-sin(ang), 0.0, cos(ang));
  vec3 view = normalize(uCam - p + vec3(0.0, 1e-5, 0.0));
  vec3 side = normalize(cross(axis, view) + vec3(1e-5, 0.0, 0.0));
  vec3 wp = p + side * (aCorner.y * aBody.y * 0.5);
  vC = aCorner;
  vCol = mix(aTail, aHead, smoothstep(0.0, 0.88, aCorner.x));
  float f = aArc.z;
  float e = smoothstep(0.0, f, u) * (1.0 - smoothstep(1.0 - f, 1.0, u));
  vFade = f > 0.0 ? e : 1.0;
  vHero = aBody.w;
  vAz = ang;              // R11 v5
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;

const TRAFFIC_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — traffic brightness x(1 + 0.35*uShow)
uniform float uProgram;  // R10: show 2.0 program 0=A cyan tide / 1=B magenta storm / 2=C white
uniform float uShowRate; // R10: rhythm delta (speed = 1 + uShowRate; 0 = R9 baseline)
uniform float uPre;      // R10: 0..1 pre-show ramp (0 = R9 baseline)
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1 (expanding ring front)
uniform float uBurstAz;  // R11 v5: burst azimuth (radians)
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for traffic (0 at rest)
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
varying float vAz;       // R11 v5
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float t = vC.x;
  float s = vC.y;
  float across = 1.0 - s * s;
  float along = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.86, 1.0, t)) * (0.16 + 0.84 * pow(t, 2.6));
  float a = across * across * along * vFade * (1.0 + vHero);
  float gain = 1.0 + 0.35 * uShow;
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= 1.0 + 0.10 * uPre + 0.25 * hot * uShow;
  float beat = 1.0 + 0.22 * uShow * sin(uTime * 6.2831853 * (1.0 + uShowRate) + t * 9.0);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  float lum = max(vCol.r, max(vCol.g, vCol.b));
  vec3 col = mix(vCol, progTint(uProgram) * (0.72 + 0.40 * lum), 0.58 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(vAz * 2.0 - uTime * 1.6 * (1.0 + uShowRate) + t * 4.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vAz * 3.0 + t * 6.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vAz * 2.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.40 * (strobe - 0.5) + wC * 0.35 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vAz - uBurstAz - uBurstPhase * 6.2831853);
  gain *= 1.0 + uBurst * (0.15 + 0.50 * pow(burstWave, 6.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 1.35 * gain * beat), 1.0);
}`;

const BEACON_VS = /* glsl */`
uniform float uTime;
uniform float uFocal;
uniform float uPR;
uniform float uShow;       // R9: 0..1 show level — beacon boost + synchronized wave
uniform float uShowPhase;  // R9: 0..1 show phase — shifts the travelling azimuth wave
uniform float uProgram;    // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uShowRate;   // R10: rhythm delta (wave speed = 1 + uShowRate)
uniform float uPre;        // R10: 0..1 pre-show ramp
uniform float uBurst;      // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1 (expanding ring front)
uniform float uBurstAz;    // R11 v5: burst azimuth (radians)
uniform float uResp;       // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;        // R11 v5: show balance delta for beacons (0 at rest)
attribute vec3 aColor;
attribute float aPhase;
attribute float aSize;
varying vec3 vCol;
varying float vBlink;
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * mv;
  float d = max(1.0, -mv.z);
  gl_PointSize = clamp(aSize * uFocal / d, 1.5 * uPR, 22.0 * uPR);
  float w = 0.5 + 0.5 * sin(uTime * (1.15 + fract(aPhase) * 1.9) + aPhase * 17.0);
  float w2 = 0.5 + 0.5 * sin(uTime * (0.43 + fract(aPhase * 3.7) * 0.5) + aPhase * 29.0);
  float base = 0.12 + 0.80 * pow(w, 6.0) + 0.08 * w2;
  // R9 show: a bright pulse sweeps twice around the ring (azimuth from the beacon's world seat)
  // while every beacon also lifts by a flat 45 %; the +1e-5 keeps atan() defined at (0, 0).
  float az = atan(position.z, position.x + 1e-5);
  float wave = 0.5 + 0.5 * sin(az * 2.0 - uTime * 2.4 * (1.0 + uShowRate) + uShowPhase * 6.2831853);
  vBlink = base * (1.0 + 0.45 * uShow) + uShow * (0.18 + 0.95 * pow(wave, 4.0));
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  float preWave = 0.5 + 0.5 * sin(az - uTime * 1.6 * (1.0 + uShowRate) + uShowPhase * 6.2831853);
  vBlink = vBlink * (1.0 + 0.10 * uPre + 0.25 * hot * uShow) + uPre * 0.22 * pow(preWave, 6.0);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vCol = mix(aColor, progTint(uProgram), 0.55 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(az * 2.0 - uTime * 1.6 * (1.0 + uShowRate));
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + az * 3.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - az);
  vBlink *= 1.0 + uResp * uShow * (wA * 0.35 * (tide - 0.5) + wB * 0.55 * (strobe - 0.5) + wC * 0.35 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(az - uBurstAz - uBurstPhase * 6.2831853);
  vBlink *= 1.0 + uBurst * (0.30 + 0.85 * pow(burstWave, 6.0));
  vBlink *= 1.0 + uBal;
  vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);
}`;

const BEACON_FS = /* glsl */`
precision highp float;
uniform float uLevel;
varying vec3 vCol;
varying float vBlink;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r2 = dot(p, p);
  if (r2 > 1.0) discard;
  float g = pow(1.0 - r2, 2.6);
  float halo = 0.22 * pow(1.0 - r2, 1.1);
  gl_FragColor = vec4(vCol * ((g + halo) * vBlink * uLevel * 2.3), 1.0);
}`;

const BEAM_VS = /* glsl */`
uniform float uTime;
uniform float uShow;     // R9: 0..1 show level — swing amplitude x(1 + 0.8*uShow)
uniform float uShowRate; // R10: rhythm delta (swing speed = 1 + uShowRate; 0 = R9 baseline)
attribute vec3 aOrigin;
attribute vec3 aAxis;
attribute vec3 aLocal;   // x,z radial (unit), y fraction 0..1
attribute vec3 aColor;
attribute float aPhase;
attribute float aLen;
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
void main() {
  float sw = uTime * 0.16 * (1.0 + uShowRate) + aPhase;
  float swing = 0.44 * (1.0 + 0.8 * uShow);
  vec3 dir = normalize(aAxis + vec3(sin(sw) * swing, 0.0, cos(sw * 0.83 + 1.3) * swing));
  vec3 right = normalize(cross(dir, vec3(0.0, 0.0, 1.0)) + vec3(1e-4, 0.0, 0.0));
  vec3 fwd = cross(right, dir);
  float frac = aLocal.y;
  float rad = aLen * 0.085 * (0.10 + 0.90 * frac);
  vec3 wp = aOrigin + dir * (frac * aLen) + right * (aLocal.x * rad) + fwd * (aLocal.z * rad);
  vec3 nrm = normalize(right * aLocal.x + fwd * aLocal.z + vec3(1e-5, 0.0, 0.0));
  vec3 view = normalize(cameraPosition - wp + vec3(0.0, 1e-5, 0.0));
  vRim = abs(dot(nrm, view));
  vFrac = frac;
  vCol = aColor;
  vPhase = aPhase;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;

const BEAM_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — searchlight brightness x(1 + 0.9*uShow)
uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uPre;      // R10: 0..1 pre-show ramp
uniform float uShowRate; // R11 v5: rhythm delta (response speed = 1 + uShowRate)
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for beams (0 at rest)
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float along = pow(1.0 - vFrac, 1.65) * (0.74 + 0.26 * sin(uTime * 0.9 + vPhase * 21.0 + vFrac * 6.0));
  float a = along * (0.20 + 0.80 * vRim);
  float gain = 1.0 + 0.9 * uShow;
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.16 * uPre) * (1.0 + 0.25 * hot * uShow);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vec3 col = mix(vCol, progTint(uProgram), 0.60 * amt);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(vPhase * 21.0 - uTime * 1.6 * (1.0 + uShowRate) + vFrac * 5.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vPhase * 17.0 + vFrac * 4.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vFrac * 7.0 + vPhase * 6.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.45 * (strobe - 0.5) + wC * 0.40 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vPhase * 6.2831853 - uBurstPhase * 6.2831853);
  gain *= 1.0 + uBurst * (0.20 + 0.45 * pow(burstWave, 4.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 0.62 * gain), 1.0);
}`;

const PILLAR_VS = /* glsl */`
attribute vec3 aLocal;   // x = cos, y = fraction 0..1, z = sin
attribute float aShell;  // 0 inner column, 1 outer halo
varying float vFrac;
varying float vRim;
varying float vShell;
void main() {
  float f = aLocal.y;
  float rad = 10.5 * (1.0 - 0.52 * f);
  rad *= (aShell > 0.5) ? 2.35 : 1.0;
  vec3 p = vec3(aLocal.x * rad, 912.0 + f * 1700.0, aLocal.z * rad);
  vec3 nrm = normalize(vec3(aLocal.x, 0.10, aLocal.z));
  vec3 view = normalize(cameraPosition - p + vec3(0.0, 1e-4, 0.0));
  vRim = abs(dot(nrm, view));
  vFrac = f;
  vShell = aShell;
  gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.0);
}`;

const PILLAR_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — pillar brightness x(1 + 1.2*uShow) + 3 Hz pulse
uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uShowRate; // R10: rhythm delta (pulse speed = 1 + uShowRate)
uniform float uPre;      // R10: 0..1 pre-show ramp
uniform float uBurst;    // R11 v5: firework burst energy 0..1 (0 at rest)
uniform float uBurstPhase; // R11 v5: burst progress 0..1
uniform float uResp;     // R11 v5: program response blend 0..1 (0 at rest)
uniform float uBal;      // R11 v5: show balance delta for pillar (0 at rest)
varying float vFrac;
varying float vRim;
varying float vShell;
vec3 progTint0(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
vec3 progTint1(float p) {
  vec3 c = mix(vec3(0.48, 0.97, 1.00), vec3(1.00, 0.28, 0.34), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.62, 0.26), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float core = pow(vRim, mix(1.8, 1.05, vShell));
  float breath = 0.72 + 0.28 * sin(uTime * 0.85);
  float wave = 0.80 + 0.20 * sin(uTime * 1.7 - vFrac * 26.0);
  float topFade = mix(1.0, 0.40, smoothstep(0.0, 1.0, vFrac));
  float shellA = mix(1.0, 0.24, vShell);
  float a = core * breath * wave * topFade * shellA;
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vec3 c0 = mix(vec3(0.55, 0.93, 1.0), progTint0(uProgram), 0.85 * amt);
  vec3 c1 = mix(vec3(0.74, 0.36, 1.0), progTint1(uProgram), 0.85 * amt);
  vec3 col = mix(c0, c1, smoothstep(0.0, 1.0, vFrac));
  col += mix(vec3(0.55, 0.90, 1.0), progTint0(uProgram), 0.50 * amt) * pow(1.0 - vFrac, 6.0) * 0.85;
  float pulse = 0.5 + 0.5 * sin(uTime * 18.8495559);   // 3 Hz show pulse (2-4 Hz band)
  float pulseR = 0.5 + 0.5 * sin(uTime * 18.8495559 * (1.0 + uShowRate));
  pulse = mix(pulse, pulseR, clamp(abs(uShowRate) * 4.0, 0.0, 1.0));
  float gain = (1.0 + 1.2 * uShow) * (1.0 + 0.6 * uShow * (pulse - 0.5));
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.15 * uPre) * (1.0 + 0.35 * hot * uShow);
  // R11 v5 (every factor below is an exact x1 / +0 no-op at uResp / uBurst / uBal == 0):
  float wA = clamp(1.0 - uProgram, 0.0, 1.0);
  float wB = clamp(1.0 - abs(uProgram - 1.0), 0.0, 1.0);
  float wC = hot;
  float tide = 0.5 + 0.5 * sin(uTime * 1.6 * (1.0 + uShowRate) - vFrac * 9.0);
  float strobe = 0.5 + 0.5 * sin(uTime * 12.566371 * (1.0 + uShowRate) + vFrac * 12.0);
  float swell = 0.5 + 0.5 * sin(uTime * 1.5707963 * (1.0 + uShowRate) - vFrac * 14.0);
  gain *= 1.0 + uResp * uShow * (wA * 0.30 * (tide - 0.5) + wB * 0.40 * (strobe - 0.5) + wC * 0.45 * (swell - 0.5));
  float burstWave = 0.5 + 0.5 * cos(vFrac * 18.0 - uBurstPhase * 12.566371);
  gain *= 1.0 + uBurst * (0.25 + 0.40 * pow(burstWave, 4.0));
  gain *= 1.0 + uBal;
  col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);
  gl_FragColor = vec4(col * (a * uLevel * 1.20 * gain), 1.0);
}`;

// ───────────────────────────── small helpers ─────────────────────────────

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function clampNum(v, a, b) { return v < a ? a : v > b ? b : v; }

// The ring axial rule: local +X tangent, +Z toward the pit centre.
function ringYaw(x, z) { return Math.atan2(-x, -z); }

function boxObstacle(cx, cz, ry, hx, hz, y0, y1, name) {
  return { kind: 'box', cx, cz, ry, cos: Math.cos(ry), sin: Math.sin(ry), hx, hz, y0, y1, name };
}
function discObstacle(cx, cz, r, y0, y1, name) {
  return { kind: 'disc', cx, cz, r, y0, y1, name };
}
function pointInObstacle(ob, x, z) {
  if (ob.kind === 'disc') {
    const dx = x - ob.cx, dz = z - ob.cz;
    return dx * dx + dz * dz <= ob.r * ob.r;
  }
  const dx = x - ob.cx, dz = z - ob.cz;
  const lx = dx * ob.cos - dz * ob.sin;
  const lz = dx * ob.sin + dz * ob.cos;
  return (lx >= -ob.hx && lx <= ob.hx && lz >= -ob.hz && lz <= ob.hz);
}

// Split `total` integer items over `weights` (largest-remainder), min `minEach` each when possible.
function allocate(total, weights, minEach = 0) {
  const n = weights.length;
  const out = new Array(n).fill(0);
  if (!n) return out;
  let rest = total;
  if (minEach > 0) {
    for (let i = 0; i < n; i++) { out[i] = Math.min(minEach, Math.max(0, rest)); rest -= out[i]; }
    if (rest <= 0) return out;
  }
  const sum = weights.reduce((a, b) => a + b, 0) || 1;
  const raw = weights.map((w, i) => rest * w / sum + out[i]);
  let used = 0;
  for (let i = 0; i < n; i++) { out[i] = Math.floor(raw[i]); used += out[i]; }
  const frac = raw.map((v, i) => ({ i, f: v - Math.floor(v) })).sort((p, q) => q.f - p.f || p.i - q.i);
  for (let k = 0; used < total && k < frac.length; k++, used++) out[frac[k].i]++;
  if (used < total) out[0] += total - used;
  return out;
}

// ───────────────────────────── round-8 default layout (snapshot of the spec placement) ─────
// Every instance: { asset, node, x, y, z, ry, sx, sy, sz }. When m12's round-8 plan is handed in
// (opts.instances / opts.plan), it completely replaces this snapshot.

function buildDefaultInstances() {
  const list = [];
  const push = (o) => { list.push({ sx: 1, sy: 1, sz: 1, ...o }); };
  const at = (R, az) => ({ x: R * Math.cos(az * DEG), z: R * Math.sin(az * DEG) });
  // rimwall: the 6 kept chords at r=425.007 (ends on the r=440 ring), az per m12's collision pass
  for (const [k, azDeg, node] of DEFAULT_RIMWALL) {
    const p = at(RIMWALL_PLACE_R, azDeg);
    push({ name: `rimwall_${String(k).padStart(2, '0')}`, asset: 'mega_rimwall', node, x: p.x, y: 0, z: p.z, ry: ringYaw(p.x, p.z), sx: DEFAULT_RIMWALL_SX, kind: 'rimwall' });
  }
  // skyring: 12 spans at r=255.004 y=96 + 6 piers at the span centres (az 15+60k)
  for (let k = 0; k < 12; k++) {
    const p = at(SKYRING_PLACE_R, 15 + 30 * k);
    push({ name: `skyring_span_${String(k).padStart(2, '0')}`, asset: 'mega_skyring', node: 'skyring_span', x: p.x, y: 96, z: p.z, ry: ringYaw(p.x, p.z), sx: DEFAULT_SKYRING_SX, kind: 'skyring_span' });
  }
  for (const k of DEFAULT_SKYRING_PIERS) {
    const p = at(SKYRING_PLACE_R, 15 + 30 * k);
    push({ name: `skyring_pier_${String(k).padStart(2, '0')}`, asset: 'mega_skyring', node: 'skyring_pier', x: p.x, y: 0, z: p.z, ry: ringYaw(p.x, p.z), kind: 'skyring_pier' });
  }
  // mid-ring colossi (m12 chosen azimuths)
  for (const [name, asset, node, ring, azDeg] of DEFAULT_MONUMENTS) {
    const p = at(ring, azDeg);
    push({ name, asset, node, x: p.x, y: 0, z: p.z, ry: ringYaw(p.x, p.z), kind: name });
  }
  // megablocks (10 placed slots, node assignment by clearance)
  DEFAULT_MEGABLOCKS.forEach(([node, azDeg, R], i) => {
    const p = at(R, azDeg);
    push({ name: `megablock_${String(i).padStart(2, '0')}_${node.slice(-1)}`, asset: 'mega_megablocks', node, x: p.x, y: 0, z: p.z, ry: ringYaw(p.x, p.z), kind: 'megablock' });
  });
  // flagship squad: ship #1 orbits (150, 380, -300) at 3.5 m/s CCW; ship #2 hovers at (-260, 430, 120)
  {
    const o = at(335.4102, -63.43495); // through (150, -300)
    push({ name: 'mothership_a_1', asset: 'mega_flagship', node: 'mothership_a', x: o.x, y: 380, z: o.z, ry: ringYaw(o.x, o.z), kind: 'flagship', orbit: true, mode: 'orbit', speed: 3.5, direction: 1 });
    const s = { x: -260, z: 120 };
    push({ name: 'mothership_a_2', asset: 'mega_flagship', node: 'mothership_a', x: s.x, y: 430, z: s.z, ry: ringYaw(s.x, s.z), kind: 'flagship', mode: 'static', bob: 2, bobHz: 0.1, phase: 0.6 });
  }
  return list;
}

const DEFAULT_INSTANCES = buildDefaultInstances();

// ───────────────────────────── layout resolution ─────────────────────────────

function normInstances(src) {
  const raw = Array.isArray(src) ? src
    : (src && Array.isArray(src.instances)) ? src.instances
      : (src && src.plan && Array.isArray(src.plan.instances)) ? src.plan.instances
        : null;
  if (!raw || !raw.length) return null;
  const out = [];
  for (const r of raw) {
    if (!r || typeof r !== 'object') continue;
    const asset = String(r.asset || '');
    const node = r.node === undefined || r.node === null ? '' : String(r.node);
    const x = Number(r.x), y = Number(r.y), z = Number(r.z);
    if (!Number.isFinite(x) || !Number.isFinite(z)) continue;
    let sx = Number(r.sx), sy = Number(r.sy), sz = Number(r.sz);
    const sc = r.scale;
    if (Number.isFinite(sx) && Number.isFinite(sy) && Number.isFinite(sz)) { /* per-axis given */ }
    else if (!Number.isFinite(sx)) {
      sx = Array.isArray(sc) ? Number(sc[0] ?? 1) : (Number.isFinite(Number(sc)) ? Number(sc) : 1);
      sy = Array.isArray(sc) ? Number(sc[1] ?? 1) : (Number.isFinite(Number(sc)) ? Number(sc) : 1);
      sz = Array.isArray(sc) ? Number(sc[2] ?? 1) : (Number.isFinite(Number(sc)) ? Number(sc) : 1);
    }
    const ry = Number.isFinite(Number(r.ry)) ? Number(r.ry) : ringYaw(x, z);
    out.push({
      name: r.name ? String(r.name) : '', asset, node, x, y: Number.isFinite(y) ? y : 0, z, ry,
      sx: Number.isFinite(sx) && sx ? sx : 1, sy: Number.isFinite(sy) && sy ? sy : 1, sz: Number.isFinite(sz) && sz ? sz : 1,
      kind: r.kind ? String(r.kind) : '', mode: r.mode ? String(r.mode) : '',
      orbit: r.orbit === true || r.mode === 'orbit',
      speed: Number.isFinite(Number(r.speed)) ? Number(r.speed) : undefined,
      direction: Number.isFinite(Number(r.direction)) ? Number(r.direction) : undefined,
      bob: Number.isFinite(Number(r.bob)) ? Number(r.bob) : undefined,
      bobHz: Number.isFinite(Number(r.bobHz)) ? Number(r.bobHz) : undefined,
      phase: Number.isFinite(Number(r.phase)) ? Number(r.phase) : undefined,
    });
  }
  return out.length ? out : null;
}

function findInstancesInScene(scene) {
  let found = null;
  const visit = (o) => {
    if (found || !o) return;
    const d = o.userData;
    if (d) {
      if (Array.isArray(d.megacityInstances)) { found = d.megacityInstances; return; }
      if (Array.isArray(d.r8Instances)) { found = d.r8Instances; return; }
      if (d.megacityPlan && Array.isArray(d.megacityPlan.instances)) { found = d.megacityPlan.instances; return; }
    }
    const ch = o.children;
    if (ch) for (let i = 0; i < ch.length; i++) visit(ch[i]);
  };
  try {
    if (scene && typeof scene.traverse === 'function') scene.traverse(visit); else visit(scene);
  } catch (e) { /* ignore */ }
  return found;
}

function resolveInstances(opts, scene) {
  const direct = normInstances(opts.instances) || normInstances(opts.plan) || normInstances(opts.megacity)
    || normInstances(opts.megacity && opts.megacity.plan);
  if (direct) return { instances: direct, source: 'plan' };
  const fromScene = normInstances(findInstancesInScene(scene));
  if (fromScene) return { instances: fromScene, source: 'scene' };
  return { instances: DEFAULT_INSTANCES, source: 'default' };
}

// Build the obstacle list: round-7 measured footprints + round-8 envelopes, the latter refined
// per instance when a real plan is available.
// Footprint of one instance. Round-8 kit pieces get OBB / disc tests; round-7 giants are already
// modelled by the measured R7_BOXES / R7_DISCS / R7_TOWERS tables; ads, maglev and airships never
// reach a lane (every lane altitude is above the ad crowns or clear of their rings).
function addInstanceObstacle(obs, it) {
  const { x, y, z, ry } = it;
  const ax = Math.abs(it.sx), ay = Math.abs(it.sy), az_ = Math.abs(it.sz);
  switch (it.asset) {
    case 'mega_rimwall':
      obs.push(boxObstacle(x, z, ry, 119 * ax, 27 * az_, Math.min(0, y), y + 190 * ay, 'rimwall'));
      break;
    case 'mega_skyring':
      if (it.node.indexOf('pier') >= 0) obs.push(boxObstacle(x, z, ry, 11 * ax, 11 * az_, y, y + 98 * ay, 'skyring_pier'));
      else obs.push(boxObstacle(x, z, ry, 69 * ax, 9 * az_, y, y + 10 * ay, 'skyring_span'));
      break;
    case 'mega_pyramid':
      obs.push(boxObstacle(x, z, ry, 123 * ax, 123 * az_, y, y + 843 * ay, 'pyramid'));
      break;
    case 'mega_stadium':
      obs.push(discObstacle(x, z, 198 * Math.max(ax, az_), y, y + 403 * ay, 'stadium'));
      break;
    case 'mega_arch':
      obs.push(boxObstacle(x, z, ry, 274 * ax, 50 * az_, y, y + 630 * ay, 'arch'));
      break;
    case 'mega_holotower':
      obs.push(boxObstacle(x, z, ry, 52 * ax, 52 * az_, y, y + 62 * ay, 'holo_base'));
      obs.push(discObstacle(x, z, 24 * ax, y, y + 434 * ay, 'holo_shaft'));
      obs.push(discObstacle(x, z, 70 * ax, y + 255 * ay, y + 405 * ay, 'holo_rings'));
      break;
    case 'mega_megablocks': {
      const foot = MEGABLOCK_FOOT[it.node] || [58, 40];
      const top = MEGABLOCK_TOPS[it.node] || 420;
      obs.push(boxObstacle(x, z, ry, (foot[0] + 3) * ax, (foot[1] + 3) * az_, y, y + (top + 2) * ay, 'megablock'));
      break;
    }
    case 'mega_flagship':
      if (it.node.indexOf('mothership') >= 0 && !isOrbiting(it)) {
        obs.push(boxObstacle(x, z, ry, 56 * ax, 212 * az_, y - 56 * ay, y + 56 * ay, 'flagship_static'));
      }
      break;
    default:
      break;
  }
}

function buildObstacles(instances, fromPlan, extraObstacles) {
  const obs = [];
  for (const b of R7_BOXES) obs.push(boxObstacle(b[0], b[1], 0, b[2], b[3], 0, b[4], 'r7_box'));
  for (const d of R7_DISCS) obs.push(discObstacle(d[0], d[1], d[2], 0, d[3], 'r7_disc'));
  for (const t of R7_TOWERS) obs.push(discObstacle(t[0], t[1], t[2], 0, t[3], 'r7_tower'));
  // Round-8 pieces: from the handed-in plan when present, otherwise from the built-in snapshot
  // (identical instances => identical obstacles => identical lane arcs).
  const inst = fromPlan ? instances : DEFAULT_INSTANCES;
  for (const it of inst) addInstanceObstacle(obs, it);
  if (Array.isArray(extraObstacles)) {
    for (const o of extraObstacles) {
      if (!o || !Number.isFinite(Number(o.x)) || !Number.isFinite(Number(o.z))) continue;
      const cx = Number(o.x), cz = Number(o.z);
      const y0 = Number.isFinite(Number(o.y0)) ? Number(o.y0) : 0;
      const y1 = Number.isFinite(Number(o.y1)) ? Number(o.y1) : (Number.isFinite(Number(o.top)) ? Number(o.top) : 1000);
      if (Number.isFinite(Number(o.r))) obs.push(discObstacle(cx, cz, Number(o.r), y0, y1, 'extra'));
      else if (Number.isFinite(Number(o.hx)) && Number.isFinite(Number(o.hz))) {
        obs.push(boxObstacle(cx, cz, Number.isFinite(Number(o.ry)) ? Number(o.ry) : 0, Number(o.hx), Number(o.hz), y0, y1, 'extra'));
      }
    }
  }
  return obs;
}

// Rotate a local (lx, lz) offset into world XZ around (x, z) by yaw ry (three.js Y rotation).
function localXZ(x, z, ry, lx, lz) {
  const c = Math.cos(ry), s = Math.sin(ry);
  return { x: x + lx * c + lz * s, z: z - lx * s + lz * c };
}

function isOrbiting(it) {
  const tag = `${it.name || ''} ${it.kind || ''} ${it.mode || ''}`.toLowerCase();
  if (tag.indexOf('orbit') >= 0) return true;
  if (tag.indexOf('static') >= 0 || tag.indexOf('bob') >= 0) return false;
  const r = Math.hypot(it.x, it.z);
  return Math.abs(r - 335) < 25 && Math.abs(it.y - 380) < 30;
}

// ───────────────────────────── lane arcs (obstacle avoidance) ─────────────────────────────

const ARC_SAMPLES = 720;          // 0.5 degree resolution
const ARC_MAX = 14;               // more blocked slivers than this => drop the lane
const ARC_MIN_FREE = 0.36;        // free fraction below this => drop the lane
const ARC_MIN_SPAN = 9 * DEG;     // discard free slivers shorter than this

function solveLaneArcs(R, y, halfWidth, obstacles) {
  const N = ARC_SAMPLES;
  const blocked = new Uint8Array(N);
  let any = false;
  for (let oi = 0; oi < obstacles.length; oi++) {
    const ob = obstacles[oi];
    if (y < ob.y0 - 1.5 || y > ob.y1 + 1.5) continue;
    for (let j = 0; j < N; j++) {
      if (blocked[j]) continue;
      const a = (j + 0.5) / N * TAU;
      if (pointInObstacle(ob, R * Math.cos(a), R * Math.sin(a))) { blocked[j] = 1; any = true; }
    }
  }
  if (!any) {
    return { full: true, arcs: [{ a0: 0, span: TAU, fade: 0, full: true }], freeFrac: 1, blockedFrac: 0, blockedRuns: 0 };
  }
  // Dilate the blocked samples circularly by the ribbon half-width + 5 m so every arc stops
  // short of the structure (and wraps around sample 0 correctly).
  const pad = Math.min(N >> 1, Math.ceil((Math.asin(Math.min(1, (halfWidth + 5) / R)) / TAU) * N) + 2);
  const dil = new Uint8Array(N);
  let nBlocked = 0;
  for (let j = 0; j < N; j++) {
    if (!blocked[j]) continue;
    for (let k = -pad; k <= pad; k++) dil[((j + k) % N + N) % N] = 1;
  }
  for (let j = 0; j < N; j++) nBlocked += dil[j];
  if (nBlocked >= N) return { full: false, arcs: [], freeFrac: 0, blockedFrac: 1, blockedRuns: 1 };
  // start scanning at a dilated-blocked -> free boundary: the first free sample after a blocked one
  let start = -1;
  for (let j = 0; j < N; j++) if (dil[j] && !dil[(j + 1) % N]) { start = (j + 1) % N; break; }
  if (start < 0) return { full: false, arcs: [], freeFrac: 0, blockedFrac: 1, blockedRuns: 1 };
  const arcs = [];
  let runStart = -1;
  for (let t = 0; t < N; t++) {
    const j = (start + t) % N;
    const free = dil[j] === 0;
    if (free && runStart < 0) runStart = t;
    if (runStart >= 0 && (!free || t === N - 1)) {
      const endT = free ? t + 1 : t;              // exclusive, in scan coordinates
      const span = ((endT - runStart) / N) * TAU;
      const a0 = (((start + runStart) % N) / N) * TAU;   // boundary just before the first free sample
      if (span >= ARC_MIN_SPAN) arcs.push({ a0, span, fade: 0, full: false });
      runStart = -1;
    }
  }
  let freeSpan = 0;
  for (const a of arcs) freeSpan += a.span;
  for (const a of arcs) {
    const len = a.span * R;
    a.fade = clampNum(45 / Math.max(len, 1), 0.02, 0.16);
  }
  const freeFrac = freeSpan / TAU;
  return { full: false, arcs, freeFrac, blockedFrac: 1 - freeFrac, blockedRuns: Math.max(1, arcs.length) };
}

// ───────────────────────────── anchors & searchlight mounts from the layout ─────────────
// Each anchor: { x, y, z, col:[r,g,b], size, kind, tag }
// Each mount:  { x, y, z, len, kind }

const RED = [1.0, 0.07, 0.04];
const CYAN = [0.05, 0.92, 1.0];
const MAGENTA = [1.0, 0.08, 0.62];
const AMBER = [1.0, 0.42, 0.05];
const WHITE = [0.85, 0.95, 1.0];
const BEACON_CYCLE = [RED, CYAN, MAGENTA, AMBER, WHITE];

// localToWorld: local coords in metres; y is scaled by inst.sy and offset by inst.y.
function localToWorld(inst, lx, ly, lz) {
  const p = localXZ(inst.x, inst.z, inst.ry, lx * inst.sx, lz * inst.sz);
  return { x: p.x, y: inst.y + ly * inst.sy, z: p.z };
}

function buildLayout(instances) {
  const rimwalls = [], piers = [], spans = [], pyramids = [], stadiums = [], arches = [], holotowers = [], megablocks = [], flagships = [];
  for (const it of instances) {
    const a = it.asset;
    const node = it.node || '';
    if (a === 'mega_rimwall' || a === 'rimwall') rimwalls.push(it);
    else if (a === 'mega_skyring' || a === 'skyring') { if (node.indexOf('pier') >= 0) piers.push(it); else spans.push(it); }
    else if (a === 'mega_pyramid') pyramids.push(it);
    else if (a === 'mega_stadium') stadiums.push(it);
    else if (a === 'mega_arch') arches.push(it);
    else if (a === 'mega_holotower') holotowers.push(it);
    else if (a === 'mega_megablocks') megablocks.push(it);
    else if (a === 'mega_flagship') { if (node.indexOf('mothership') >= 0) flagships.push(it); }
  }
  const byAz = (p, q) => Math.atan2(p.z, p.x) - Math.atan2(q.z, q.x);
  rimwalls.sort(byAz); piers.sort(byAz); megablocks.sort(byAz); spans.sort(byAz);
  pyramids.sort(byAz); stadiums.sort(byAz); arches.sort(byAz); holotowers.sort(byAz);

  const anchors = [];
  const mounts = [];
  const addAnchor = (x, y, z, col, size, kind, tag, prio = 3) => { anchors.push({ x, y, z, col, size, kind, tag, prio }); };

  // rimwall buttress towers: the two outer towers of each segment (measured local seats per node)
  rimwalls.forEach((it, i) => {
    const seats = RIMWALL_TOWERS[it.node] || RIMWALL_TOWERS.default;
    seats.forEach((seat, k) => {
      const p = localToWorld(it, seat[0], seat[1], seat[2]);
      addAnchor(p.x, p.y, p.z, RED, 7.0, 'rimwall_tower', `rimwall_tower_${i}_${k}`, 4);
    });
  });
  // skyring piers: beacon on the outer cap edge of the pier (cap top y=96, span covers |z|<8)
  piers.forEach((it, i) => {
    const p = localToWorld(it, SKYRING_PIER_CAP[0], SKYRING_PIER_CAP[1], SKYRING_PIER_CAP[2]);
    addAnchor(p.x, p.y, p.z, CYAN, 6.5, 'skyring_pier', `skyring_pier_${i}`, 4);
  });
  // pyramid: apex obelisk + 4 corner fires on the 748 m tier rim (corners at local az 0/90/180/270)
  pyramids.forEach((it) => {
    const a = localToWorld(it, PYRAMID_APEX[0], PYRAMID_APEX[1], PYRAMID_APEX[2]);
    addAnchor(a.x, a.y, a.z, AMBER, 10.0, 'pyramid', 'pyramid_apex', 5);
    PYRAMID_CORNERS.forEach((c, k) => {
      const p = localToWorld(it, c[0], c[1], c[2]);
      addAnchor(p.x, p.y, p.z, k % 2 ? CYAN : MAGENTA, 7.5, 'pyramid_corner', `pyramid_corner_${k}`, 2);
    });
  });
  // stadium: dome lantern apex + 4 support-tower tips (measured az / r / heights)
  stadiums.forEach((it) => {
    const a = localToWorld(it, STADIUM_DOME_TOP[0], STADIUM_DOME_TOP[1], STADIUM_DOME_TOP[2]);
    addAnchor(a.x, a.y, a.z, CYAN, 9.5, 'stadium', 'stadium_dome', 5);
    STADIUM_TOWERS.forEach((tw, k) => {
      const az = tw[2] * DEG;
      const p = localToWorld(it, Math.cos(az) * tw[0], tw[1], Math.sin(az) * tw[0]);
      addAnchor(p.x, p.y, p.z, k % 2 ? MAGENTA : AMBER, 7.0, 'stadium_tower', `stadium_tower_${k}`, 2);
    });
  });
  // arch: crown spike + twin tower tips
  arches.forEach((it) => {
    const c = localToWorld(it, ARCH_CROWN[0], ARCH_CROWN[1], ARCH_CROWN[2]);
    addAnchor(c.x, c.y, c.z, MAGENTA, 10.0, 'arch_crown', 'arch_crown', 5);
    ARCH_TOWERS.forEach((seat, k) => {
      const p = localToWorld(it, seat[0], seat[1], seat[2]);
      addAnchor(p.x, p.y, p.z, RED, 7.5, 'arch_tower', `arch_tower_${k}`, 4);
    });
  });
  // holotower: apex + 4 crown masts + 2 emitters on the widest slot ring
  holotowers.forEach((it) => {
    const a = localToWorld(it, HOLO_APEX[0], HOLO_APEX[1], HOLO_APEX[2]);
    addAnchor(a.x, a.y, a.z, WHITE, 10.0, 'holotower', 'holotower_apex', 5);
    HOLO_MASTS.forEach((m, k) => {
      const p = localToWorld(it, m[0], m[1], m[2]);
      addAnchor(p.x, p.y, p.z, k % 2 ? CYAN : RED, 6.5, 'holotower_mast', `holotower_mast_${k}`, 1);
    });
    HOLO_RINGS.forEach((m, k) => {
      const p = localToWorld(it, m[0], m[1], m[2]);
      addAnchor(p.x, p.y, p.z, k ? CYAN : MAGENTA, 7.0, 'holotower_ring', `holotower_ring_${k}`, 3);
    });
  });
  // megablocks: one roof beacon each (heights from the node ledger; re-measured when the GLB lands)
  megablocks.forEach((it, i) => {
    const seats = MEGABLOCK_CROWN[it.node] || [[0, (MEGABLOCK_TOPS[it.node] || 420) + 3, 0]];
    seats.forEach((seat, k) => {
      const p = localToWorld(it, seat[0], seat[1], seat[2]);
      addAnchor(p.x, p.y, p.z, BEACON_CYCLE[(i + k) % 4], 8.0, 'megablock', `megablock_${it.node}_${i}_${k}`, 4);
    });
  });
  // flagship: static hull gets 3 seats (measured fins + dorsal ridge); the orbiting one is tracked
  // dynamically by update() using the same local seats.
  let staticShip = null, orbitShip = null;
  for (const it of flagships) {
    if (isOrbiting(it)) { if (!orbitShip) orbitShip = it; }
    else if (!staticShip) staticShip = it;
  }
  if (staticShip) {
    for (let k = 0; k < 3; k++) {
      const p = localToWorld(staticShip, FLAGSHIP_BEACONS[k][0], FLAGSHIP_BEACONS[k][1], FLAGSHIP_BEACONS[k][2]);
      addAnchor(p.x, p.y, p.z, k === 1 ? WHITE : RED, 8.5, 'flagship', `flagship_${k}`, 5);
    }
  }

  // ── searchlight mounts ──────────────────────────────────────────────────────────────────
  // target 18 (16–20 allowed). Priority: rimwall towers (8) -> skyring piers (4) -> pyramid (2)
  // -> arch towers (2) -> holotower (1) -> stadium (1) -> tallest megablocks (pool).
  rimwalls.forEach((it, i) => {
    if (i % 3 === 2) return;
    const seats = RIMWALL_TOWERS[it.node] || RIMWALL_TOWERS.default;
    const seat = seats[i % 2];
    const p = localToWorld(it, seat[0], seat[1] + 1.5, seat[2]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 880, kind: 'rimwall' });
  });
  const pierPick = new Set([0, 2, 3, 5]);
  piers.forEach((it, i) => {
    if (!pierPick.has(i)) return;
    const p = localToWorld(it, SKYRING_PIER_CAP[0], SKYRING_PIER_CAP[1] + 1.5, SKYRING_PIER_CAP[2]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 780, kind: 'skyring' });
  });
  for (const it of pyramids) {
    const p = localToWorld(it, PYRAMID_APEX[0], PYRAMID_APEX[1], PYRAMID_APEX[2]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 1180, kind: 'pyramid' });
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 1040, kind: 'pyramid' });
  }
  for (const it of arches) {
    for (const seat of ARCH_TOWERS) {
      const p = localToWorld(it, seat[0], seat[1] + 2, seat[2]);
      mounts.push({ x: p.x, y: p.y, z: p.z, len: 1020, kind: 'arch' });
    }
  }
  for (const it of holotowers) {
    const p = localToWorld(it, HOLO_APEX[0], HOLO_APEX[1], HOLO_APEX[2]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 960, kind: 'holotower' });
  }
  for (const it of stadiums) {
    const tw = STADIUM_TOWERS[3];   // tallest support tower (401 m)
    const az = tw[2] * DEG;
    const p = localToWorld(it, Math.cos(az) * tw[0], tw[1] + 1, Math.sin(az) * tw[0]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 900, kind: 'stadium' });
  }
  const mbByTop = megablocks.slice().sort((p, q) => (MEGABLOCK_TOPS[q.node] || 420) - (MEGABLOCK_TOPS[p.node] || 420) || byAz(p, q));
  for (const it of mbByTop.slice(0, 4)) {
    const seat = (MEGABLOCK_CROWN[it.node] || [[0, (MEGABLOCK_TOPS[it.node] || 420) + 3, 0]]).slice(-1)[0];
    const p = localToWorld(it, seat[0], seat[1] + 1.5, seat[2]);
    mounts.push({ x: p.x, y: p.y, z: p.z, len: 860, kind: 'megablock' });
  }

  return { anchors, mounts, rimwalls, piers, spans, pyramids, stadiums, arches, holotowers, megablocks, flagships, staticShip, orbitShip };
}

// ───────────────────────────── show 2.0 programs (R10) ─────────────────────────────
// Three programs rotate on the night_show v2 director (120 s cycle, 28 s show, 3 s pre):
//   A cyan tide            — cyan palette, R9 rhythm (rate 1.0)
//   B magenta storm        — magenta/red palette, double-time (rate 1.5)
//   C white finale         — white-hot/gold palette, slow swell (rate 0.75) + hot gain
// The shaders derive the same palette from the scalar uniform uProgram (0/1/2) with a mix
// chain; the tables here are the single source for tools/audits (v4 selftest parses the shader
// constants back and compares them to this table). Frozen: never mutated at runtime.
export const SHOW_PROGRAMS = Object.freeze([
  Object.freeze({ id: 'A', key: 'cyan_tide', label: 'Cyan Tide', primary: Object.freeze([0.10, 0.86, 1.00]), secondary: Object.freeze([0.48, 0.97, 1.00]), rate: 1.00 }),
  Object.freeze({ id: 'B', key: 'magenta_storm', label: 'Magenta Storm', primary: Object.freeze([1.00, 0.16, 0.72]), secondary: Object.freeze([1.00, 0.28, 0.34]), rate: 1.50 }),
  Object.freeze({ id: 'C', key: 'white_finale', label: 'White Finale', primary: Object.freeze([1.00, 0.93, 0.80]), secondary: Object.freeze([1.00, 0.62, 0.26]), rate: 0.75 }),
]);

// ───────────────────────────── R11 v5 graded LOD ladder ─────────────────────────────
// Six rungs 0..5 (superset of the R10 three-tier LOD). Rungs 0 / 1 / 2 are the R10 ultra-hi /
// std / low budgets verbatim; rungs 3 / 4 / 5 add eco / min / micro and drop the sky-pillar
// outer halo shell (one shell = PSLICE * PSEG * 2 = 640 tris; drawRange keeps the inner column).
// beams 999 means "all beams". Frozen: never mutated at runtime.
export const LOD_LEVELS = Object.freeze([
  Object.freeze({ level: 0, tier: 'hi', carFrac: 1.00, beams: 999, pillarShells: 2 }),
  Object.freeze({ level: 1, tier: 'std', carFrac: 0.62, beams: 12, pillarShells: 2 }),
  Object.freeze({ level: 2, tier: 'low', carFrac: 0.38, beams: 8, pillarShells: 2 }),
  Object.freeze({ level: 3, tier: 'eco', carFrac: 0.30, beams: 6, pillarShells: 1 }),
  Object.freeze({ level: 4, tier: 'min', carFrac: 0.22, beams: 4, pillarShells: 1 }),
  Object.freeze({ level: 5, tier: 'micro', carFrac: 0.15, beams: 3, pillarShells: 1 }),
]);

// ───────────────────────────── R11 v5 firework burst schedule ─────────────────────────────
// Mirror of the delivered Round-11 night_show v3 NIGHT_SHOW_FIREWORKS timetable (m5): show-local
// burst times (s from show start) + shell power per program A/B/C. Only read when burstAuto is
// enabled (opts.burstAuto / setBurstAuto(true)); default off -> exact R10 behaviour.
// The audit script cross-checks these arrays against .ultramath/smy3piz6g/m5/out/night_show.js.
const BURST_SCHED = [
  { times: [1.25, 2.85, 4.45, 5.70, 8.05, 9.95, 11.75, 13.55, 15.25, 16.95, 18.55, 19.95, 21.20, 22.05, 22.55, 22.80, 23.60, 24.70, 25.85, 26.95],
    power: [1.00, 0.95, 1.00, 1.05, 1.00, 1.05, 1.00, 1.00, 0.95, 1.00, 1.00, 1.25, 1.15, 1.15, 1.25, 1.15, 1.15, 1.15, 1.20, 1.30] },
  { times: [0.90, 1.75, 2.60, 3.45, 4.30, 5.15, 5.80, 6.55, 7.15, 7.90, 8.75, 9.65, 10.55, 11.45, 12.35, 13.25, 14.15, 15.05, 15.95, 16.85, 17.95, 19.00, 20.05, 21.05, 22.05, 22.30, 22.65, 22.82, 23.65, 24.65, 25.60, 26.50, 27.15],
    power: [1.00, 0.95, 1.00, 1.00, 0.95, 1.05, 1.05, 1.00, 1.00, 1.00, 1.05, 1.00, 1.00, 1.00, 1.00, 1.00, 1.05, 1.05, 1.00, 1.00, 1.25, 1.15, 1.20, 1.15, 1.25, 1.15, 1.25, 1.15, 1.20, 1.20, 1.25, 1.30, 1.35] },
  { times: [1.60, 4.00, 5.70, 8.90, 11.40, 13.80, 16.20, 18.6, 20.60, 22.45, 22.72, 22.84, 22.95, 24.60, 25.95, 27.00],
    power: [1.00, 1.05, 1.1, 1.00, 1.05, 1.05, 1.1, 1.1, 1.15, 1.25, 1.25, 1.25, 1.25, 1.25, 1.30, 1.35] },
];
export const BURST_SCHEDULE = Object.freeze(BURST_SCHED.map((p) => Object.freeze({
  times: Object.freeze(p.times.slice()),
  power: Object.freeze(p.power.slice()),
})));
export const BURST_AUTO_TIMING = Object.freeze({ period: 120, duration: 28, startAt: 8, nightMin: 0.3, attack: 0.06, life: 1.0, powerScale: 0.75, azStep: 2.399963229728653 });
// Optional override: createNeonLife({ burstSchedule: m5.NIGHT_SHOW_FIREWORKS }) accepts any
// 3-entry array of { bursts | times, power } so the caller can pass the director's own table
// instead of the built-in mirror. Normalised once at construction.
function resolveBurstSchedule(src) {
  if (!Array.isArray(src) || src.length < 3) return BURST_SCHED;
  const out = [];
  for (let p = 0; p < 3; p++) {
    const e = src[p] && typeof src[p] === 'object' ? src[p] : {};
    const tt = [], ww = [];
    if (Array.isArray(e.bursts) && e.bursts.length && typeof e.bursts[0] === 'object') {
      // m4 FIREWORKS_PROGRAMS shape: bursts = [{ t, s, ... }]
      for (let i = 0; i < e.bursts.length; i++) {
        const b = e.bursts[i] || {};
        const a = Number(b.t);
        const s = b.s !== undefined ? Number(b.s) : (Array.isArray(e.power) ? Number(e.power[i]) : 1);
        if (Number.isFinite(a)) { tt.push(a); ww.push(Number.isFinite(s) ? s : 1); }
      }
    } else {
      // m5 NIGHT_SHOW_FIREWORKS shape: bursts = [t...], power = [s...]; or { times, power }
      const t = Array.isArray(e.bursts) ? e.bursts : (Array.isArray(e.times) ? e.times : null);
      const w = Array.isArray(e.power) ? e.power : null;
      if (t && w) {
        for (let i = 0; i < t.length; i++) {
          const a = Number(t[i]);
          const s = Number(w[i]);
          if (Number.isFinite(a)) { tt.push(a); ww.push(Number.isFinite(s) ? s : 1); }
        }
      }
    }
    if (!tt.length) { for (let i = 0; i < BURST_SCHED[p].times.length; i++) { tt.push(BURST_SCHED[p].times[i]); ww.push(BURST_SCHED[p].power[i]); } }
    out.push({ times: tt, power: ww });
  }
  return out;
}

// Parse a program selector: 0/1/2 (clamped), 'A'/'B'/'C', 'cyan'/'magenta'/'white', the table
// keys ('cyan_tide' / 'magenta_storm' / 'white_finale') or an object carrying .program /
// .index / .id / .key. Returns -1 for anything unrecognised so callers keep their last program.
function parseShowProgram(p) {
  if (typeof p === 'number') {
    if (!Number.isFinite(p)) return -1;
    const v = Math.floor(p);
    if (v < 0) return -1;
    return v > 2 ? 2 : v;
  }
  if (typeof p === 'string') {
    const s = p.trim().toLowerCase();
    if (!s) return -1;
    if (s === '0' || s === 'a') return 0;
    if (s === '1' || s === 'b') return 1;
    if (s === '2' || s === 'c') return 2;
    if (s.indexOf('cyan') >= 0 || s.indexOf('tide') >= 0) return 0;
    if (s.indexOf('magenta') >= 0 || s.indexOf('storm') >= 0) return 1;
    if (s.indexOf('white') >= 0 || s.indexOf('finale') >= 0) return 2;
    return -1;
  }
  if (p && typeof p === 'object') {
    if (p.program !== undefined) return parseShowProgram(p.program);
    if (p.index !== undefined) return parseShowProgram(p.index);
    if (p.id !== undefined) return parseShowProgram(p.id);
    if (p.key !== undefined) return parseShowProgram(p.key);
  }
  return -1;
}

// night_show v2 telemetry: `pre` = seconds remaining in the 3 s pre-show window (0 = off).
function preSecondsToRamp(s) {
  if (typeof s !== 'number' || !Number.isFinite(s) || s <= 0) return 0;
  return clamp01(1 - s / 3);
}

// setShow 4th argument / setProgram pre: 0..1 ramp, or > 1 read as seconds remaining; -1 = absent.
function preArgToRamp(p) {
  if (p === true) return 1;
  if (p === false) return 0;
  if (p === undefined || p === null) return -1;
  const v = Number(p);
  if (!Number.isFinite(v)) return -1;
  if (v <= 0) return 0;
  if (v > 1) return clamp01(1 - v / 3);
  return clamp01(v);
}

// ───────────────────────────── main factory ─────────────────────────────

// Shader sources exported for the audit scripts (selftest G: attribute/uniform/varying wiring).
export const SHADERS = {
  TRAFFIC_VS, TRAFFIC_FS, BEACON_VS, BEACON_FS, BEAM_VS, BEAM_FS, PILLAR_VS, PILLAR_FS,
};

export function createNeonLife(scene, opts = {}) {
  const seed = (opts.seed ?? 0x7E0A11) >>> 0;
  const rnd = mulberry32(seed);
  const density = Number.isFinite(Number(opts.density)) ? Number(opts.density) : 0.8;
  const targetCars = clampNum(Math.round(480 * density), 120, 480);
  const beamTarget = clampNum(Math.round(opts.beams ?? 18), 16, 20);

  const res = resolveInstances(opts, scene);
  const instances = res.instances;
  const fromPlan = res.source !== 'default';
  const obstacles = buildObstacles(instances, fromPlan, opts.obstacles);
  const layout = buildLayout(instances);

  const group = new THREE.Group();
  group.name = 'neon-life';
  group.userData.rsbNoMerge = true;
  group.userData.round = 8;

  // ── 1. lane arcs: candidate rings, obstacle-clipped ─────────────────────────────────────
  const laneDefs = [];
  const droppedLanes = [];
  const usedFallback = [];
  const candidates = Array.isArray(opts.lanes) && opts.lanes.length
    ? opts.lanes.map((L) => ({
      hero: 0.1, weight: 1, ...L,
      a: L.a || { tail: [0.1, 0.7, 1.0], head: [0.85, 0.97, 1.0] },
      b: L.b || { tail: [1.0, 0.3, 0.6], head: [1.0, 0.88, 0.96] },
    }))
    : LANE_CANDIDATES;
  const tryLane = (L) => {
    const solved = solveLaneArcs(L.R, L.y, 2.2 + (L.hero || 0) * 1.1, obstacles);
    const ok = solved.arcs.length >= 1 && solved.freeFrac >= ARC_MIN_FREE && solved.arcs.length <= ARC_MAX;
    return { L, solved, ok };
  };
  for (const L of candidates) {
    const r = tryLane(L);
    if (r.ok) laneDefs.push({ L, solved: r.solved });
    else droppedLanes.push({ id: L.id, R: L.R, y: L.y, freeFrac: +r.solved.freeFrac.toFixed(3), arcs: r.solved.arcs.length });
  }
  const LANE_TARGET = 8;
  let fi = 0;
  while (laneDefs.length < LANE_TARGET && fi < FALLBACK_LANES.length) {
    const L = FALLBACK_LANES[fi++];
    const r = tryLane(L);
    if (r.ok) { laneDefs.push({ L, solved: r.solved }); usedFallback.push(L.id); }
    else droppedLanes.push({ id: L.id, R: L.R, y: L.y, freeFrac: +r.solved.freeFrac.toFixed(3), arcs: r.solved.arcs.length, fallback: true });
  }

  // allocate cars: per lane by weight, then per arc by arc length
  const laneWeights = laneDefs.map((d) => d.L.weight);
  const carsPerLane = allocate(targetCars, laneWeights, Math.min(8, Math.floor(targetCars / Math.max(1, laneDefs.length))));

  const arcList = [];       // flat: { laneIndex, R, y, a0, span, fade, hero, speed, cars }
  const laneInfo = [];
  laneDefs.forEach((d, li) => {
    const L = d.L;
    const arcs = d.solved.arcs;
    const arcWeights = arcs.map((a) => a.span * L.R);
    const nArc = arcs.length;
    const total = carsPerLane[li];
    const minE = Math.min(3, Math.max(1, Math.floor(total / Math.max(1, nArc))));
    const per = allocate(total, arcWeights, minE);
    let sum = per.reduce((a, b) => a + b, 0);
    for (let k = per.length - 1; sum > total && k >= 0; k--) {
      const cut = Math.min(per[k], sum - total); per[k] -= cut; sum -= cut;
    }
    for (let k = 0; k < nArc; k++) {
      arcList.push({ laneIndex: li, laneId: L.id, R: L.R, y: L.y, a0: arcs[k].a0, span: arcs[k].span, fade: arcs[k].fade, hero: L.hero || 0, speed: L.speed, cars: per[k] });
    }
    laneInfo.push({
      id: L.id, R: L.R, y: L.y, speed: L.speed, hero: L.hero || 0, cars: total,
      arcs: nArc, freeFrac: +d.solved.freeFrac.toFixed(3), full: !!d.solved.full,
      fallback: usedFallback.indexOf(L.id) >= 0,
      arcData: arcs.map((a) => ({ a0: a.a0, span: a.span, fade: a.fade })),
    });
  });

  // traffic buffers
  let nCars = 0;
  for (const a of arcList) nCars += a.cars;
  const vCar = nCars * 4, iCar = nCars * 6;
  const ringAttr = new Float32Array(vCar * 4);
  const arcAttr = new Float32Array(vCar * 4);
  const bodyAttr = new Float32Array(vCar * 4);
  const cornerAttr = new Float32Array(vCar * 2);
  const tailAttr = new Float32Array(vCar * 3);
  const headAttr = new Float32Array(vCar * 3);
  const idx = new Uint32Array(iCar);
  {
    let v = 0, ii = 0;
    for (const arc of arcList) {
      const L = laneDefs[arc.laneIndex].L;
      const isHeroRing = arc.R === 250;
      for (let c = 0; c < arc.cars; c++) {
        const phase = rnd();
        const twoWay = rnd() < 0.5;
        const dir = twoWay ? 1 : -1;
        const heavy = c === 0;
        const hero = arc.hero;
        const baseLen = (isHeroRing ? 13 : 8) + rnd() * (isHeroRing ? 20 : 15);
        const baseWid = (isHeroRing ? 2.1 : 1.45) + rnd() * (isHeroRing ? 1.7 : 1.15);
        const len = heavy ? baseLen * 1.55 : baseLen;
        const wid = heavy ? baseWid * 1.32 : baseWid;
        const bobPh = rnd();
        const signedSpeed = arc.speed * dir * (0.86 + rnd() * 0.28);
        const yOff = dir > 0 ? 1.5 : -1.5;
        const col = dir > 0 ? L.a : L.b;
        for (let k = 0; k < 4; k++) {
          const t = (k === 1 || k === 3) ? 1 : 0;
          const side = (k >= 2) ? 1 : -1;
          ringAttr.set([arc.R, arc.y + yOff + (heavy ? 4.5 : 0), signedSpeed, phase], v * 4);
          arcAttr.set([arc.a0, arc.span, arc.fade, 0], v * 4);
          bodyAttr.set([len, wid, bobPh, hero], v * 4);
          cornerAttr.set([t, side], v * 2);
          tailAttr.set(col.tail, v * 3);
          headAttr.set(col.head, v * 3);
          v++;
        }
        const b = v - 4;
        idx.set([b, b + 1, b + 2, b + 2, b + 1, b + 3], ii);
        ii += 6;
      }
    }
  }
  const trafficGeo = new THREE.BufferGeometry();
  trafficGeo.setAttribute('aRing', new THREE.BufferAttribute(ringAttr, 4));
  trafficGeo.setAttribute('aArc', new THREE.BufferAttribute(arcAttr, 4));
  trafficGeo.setAttribute('aBody', new THREE.BufferAttribute(bodyAttr, 4));
  trafficGeo.setAttribute('aCorner', new THREE.BufferAttribute(cornerAttr, 2));
  trafficGeo.setAttribute('aTail', new THREE.BufferAttribute(tailAttr, 3));
  trafficGeo.setAttribute('aHead', new THREE.BufferAttribute(headAttr, 3));
  trafficGeo.setIndex(new THREE.BufferAttribute(idx, 1));
  // `position` is never read by the shader but three's bounding-sphere logic wants it.
  trafficGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(vCar * 3), 3));
  trafficGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 240, 0), 1000);
  const trafficMat = new THREE.ShaderMaterial({
    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 }, uBurstAz: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },
    vertexShader: TRAFFIC_VS, fragmentShader: TRAFFIC_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
  });
  const traffic = new THREE.Mesh(trafficGeo, trafficMat);
  traffic.name = 'neon-traffic';
  traffic.frustumCulled = false;
  traffic.matrixAutoUpdate = false;
  group.add(traffic);

  // ── 2. beacons (one draw) ───────────────────────────────────────────────────────────────
  // opts.anchors (R7-compatible [[x,y,z],...]) overrides the layout-derived anchor list.
  let anchors;
  let customAnchors = false;
  if (Array.isArray(opts.anchors) && opts.anchors.length >= 12) {
    customAnchors = true;
    anchors = opts.anchors.map((a, i) => ({
      x: Number(a[0]), y: Number(a[1]), z: Number(a[2]),
      col: BEACON_CYCLE[i % BEACON_CYCLE.length], size: 5.5 + (i % 3) * 1.6, kind: 'custom', tag: `custom_${i}`, prio: 9,
    })).filter((a) => Number.isFinite(a.x) && Number.isFinite(a.y) && Number.isFinite(a.z));
  } else {
    anchors = layout.anchors.map((a) => ({ ...a }));
  }

  // dynamic beacons: the orbiting mothership (r≈335, y≈380) + the static hull's 2 m bob.
  const dynamic = [];
  const orbitShip = layout.orbitShip;
  let orbitDyn = null;
  if (orbitShip && opts.trackOrbit !== false && !customAnchors) {
    const r0 = Math.hypot(orbitShip.x, orbitShip.z);
    if (r0 > 50) {
      const ang0 = Math.atan2(orbitShip.z, orbitShip.x);
      const spd = Number.isFinite(orbitShip.speed) ? orbitShip.speed : 3.5;
      const dir = Number.isFinite(orbitShip.direction) ? orbitShip.direction : 1;
      const omega = dir * spd / r0;
      orbitDyn = { kind: 'orbit', ang0, omega, r: r0, y: orbitShip.y, offs: [-190, 0, 110], dys: [79, 54.5, 76.5], cols: [RED, WHITE, RED], size: 8.5 };
      dynamic.push(orbitDyn);
    }
  }
  // 40–60 beacons: trim static anchors (lowest priority first) so static + dynamic <= 60.
  const BEACON_MAX = 60;
  const cap = Math.max(24, BEACON_MAX - (orbitDyn ? orbitDyn.offs.length : 0));
  if (anchors.length > cap) {
    const order = anchors.map((_, i) => i).sort((i, j) => (anchors[j].prio || 1) - (anchors[i].prio || 1) || i - j);
    const keep = new Set(order.slice(0, cap));
    anchors = anchors.filter((_, i) => keep.has(i));
  }
  if (layout.staticShip) {
    const fidx = [];
    for (let i = 0; i < anchors.length; i++) if (anchors[i].kind === 'flagship') fidx.push(i);
    if (fidx.length) {
      // m12's static mothership bobs ±2 m @ 0.1 Hz (phase 0.6 in DEFAULT_PLAN; instance rows
      // omit the bob fields, so fall back to the same values for plan parity)
      dynamic.push({
        kind: 'bob', indices: fidx,
        bob: Number.isFinite(layout.staticShip.bob) ? layout.staticShip.bob : 2,
        hz: Number.isFinite(layout.staticShip.bobHz) ? layout.staticShip.bobHz : 0.1,
        phase: Number.isFinite(layout.staticShip.phase) ? layout.staticShip.phase : 0.6,
        baseY: fidx.map((i) => anchors[i].y),
      });
    }
  }
  if (anchors.length + (orbitDyn ? orbitDyn.offs.length : 0) > BEACON_MAX) {
    anchors = anchors.slice(0, BEACON_MAX - (orbitDyn ? orbitDyn.offs.length : 0));
  }

  const nDyn = dynamic.reduce((n, d) => n + (d.kind === 'orbit' ? d.offs.length : 0), 0);
  const nB = anchors.length + nDyn;
  const bPos = new Float32Array(nB * 3), bCol = new Float32Array(nB * 3);
  const bPhase = new Float32Array(nB), bSize = new Float32Array(nB);
  for (let i = 0; i < anchors.length; i++) {
    const a = anchors[i];
    bPos.set([a.x, a.y, a.z], i * 3);
    bCol.set(a.col, i * 3);
    bPhase[i] = (i * 0.6180339) % 1;
    bSize[i] = a.size;
  }
  let dynBase = anchors.length;
  for (const d of dynamic) {
    d.base = dynBase;
    if (d.kind === 'orbit') {
      for (let k = 0; k < d.offs.length; k++) {
        const i = dynBase + k;
        bCol.set(d.cols[k], i * 3);
        bPhase[i] = (i * 0.6180339) % 1;
        bSize[i] = d.size;
        bPos.set([0, -1000, 0], i * 3);
      }
      dynBase += d.offs.length;
    }
  }
  const beaconGeo = new THREE.BufferGeometry();
  beaconGeo.setAttribute('position', new THREE.BufferAttribute(bPos, 3));
  beaconGeo.setAttribute('aColor', new THREE.BufferAttribute(bCol, 3));
  beaconGeo.setAttribute('aPhase', new THREE.BufferAttribute(bPhase, 1));
  beaconGeo.setAttribute('aSize', new THREE.BufferAttribute(bSize, 1));
  beaconGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 400, 0), 1500);
  const beaconMat = new THREE.ShaderMaterial({
    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 }, uBurstAz: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },
    vertexShader: BEACON_VS, fragmentShader: BEACON_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
  });
  const beacons = new THREE.Points(beaconGeo, beaconMat);
  beacons.name = 'neon-beacons';
  beacons.frustumCulled = false;
  beacons.matrixAutoUpdate = false;
  group.add(beacons);

  // ── 3. searchlight shafts (one draw) ────────────────────────────────────────────────────
  const SEG = 20;
  let mounts;
  if (Array.isArray(opts.anchors) && opts.anchors.length >= 12) {
    // custom anchor mode (round-7 compatible): spread beams over the supplied anchors
    const step = Math.max(1, Math.floor(anchors.length / beamTarget));
    mounts = [];
    for (let i = 0; i < anchors.length && mounts.length < beamTarget; i += step) {
      const a = anchors[i];
      mounts.push({ x: a.x, y: a.y, z: a.z, len: 720 + (i % 3) * 80, kind: 'custom' });
    }
  } else {
    mounts = layout.mounts.slice(0, beamTarget);
  }
  const BEAM_PALETTE = [[0.55, 0.92, 1.0], [1.0, 0.35, 0.82], [1.0, 0.62, 0.22]];
  const nBeams = mounts.length;
  const bvCount = nBeams * (SEG + 1) * 2;
  const bOrigin = new Float32Array(bvCount * 3), bAxis = new Float32Array(bvCount * 3);
  const bLocal = new Float32Array(bvCount * 3), bBeamCol = new Float32Array(bvCount * 3);
  const bBeamPhase = new Float32Array(bvCount), bLen = new Float32Array(bvCount);
  const bIdx = new Uint16Array(nBeams * SEG * 6);
  {
    let v = 0, ii = 0;
    for (let bi = 0; bi < nBeams; bi++) {
      const spec = mounts[bi];
      const phase = (bi * 0.37 + 0.11) % 1;
      const col = BEAM_PALETTE[bi % 3];
      const r = Math.hypot(spec.x, spec.z);
      const lean = spec.kind === 'rimwall' || spec.kind === 'skyring' ? 0.16 : 0.08;
      const ax = (r > 1 ? -spec.x / r * lean : 0) + 0.16 * Math.sin(bi * 2.1);
      const az = (r > 1 ? -spec.z / r * lean : 0) + 0.16 * Math.cos(bi * 1.7);
      for (let s = 0; s <= SEG; s++) {
        const th = (s / SEG) * TAU;
        const cx = Math.cos(th), cz = Math.sin(th);
        for (let rr = 0; rr < 2; rr++) {
          const frac = rr === 0 ? 0.015 : 1.0;
          bOrigin.set([spec.x, spec.y, spec.z], v * 3);
          bAxis.set([ax, 1.0, az], v * 3);
          bLocal.set([cx, frac, cz], v * 3);
          bBeamCol.set(col, v * 3);
          bBeamPhase[v] = phase;
          bLen[v] = spec.len;
          v++;
        }
        if (s < SEG) {
          const base = bi * (SEG + 1) * 2 + s * 2;
          bIdx.set([base, base + 1, base + 2, base + 2, base + 1, base + 3], ii);
          ii += 6;
        }
      }
    }
  }
  const beamGeo = new THREE.BufferGeometry();
  beamGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(bvCount * 3), 3));
  beamGeo.setAttribute('aOrigin', new THREE.BufferAttribute(bOrigin, 3));
  beamGeo.setAttribute('aAxis', new THREE.BufferAttribute(bAxis, 3));
  beamGeo.setAttribute('aLocal', new THREE.BufferAttribute(bLocal, 3));
  beamGeo.setAttribute('aColor', new THREE.BufferAttribute(bBeamCol, 3));
  beamGeo.setAttribute('aPhase', new THREE.BufferAttribute(bBeamPhase, 1));
  beamGeo.setAttribute('aLen', new THREE.BufferAttribute(bLen, 1));
  beamGeo.setIndex(new THREE.BufferAttribute(bIdx, 1));
  beamGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 420, 0), 1700);
  const beamMat = new THREE.ShaderMaterial({
    name: 'NeonSearchlights',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },
    vertexShader: BEAM_VS, fragmentShader: BEAM_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
    side: THREE.DoubleSide,
  });
  const beams = new THREE.Mesh(beamGeo, beamMat);
  beams.name = 'neon-searchlights';
  beams.frustumCulled = false;
  beams.matrixAutoUpdate = false;
  group.add(beams);

  // ── 4. sky pillar: spire crown (−300, 912, −700) -> +1700 m (one draw) ─────────────────
  const PSEG = 40, PSLICE = 8;
  const pillarGeo = (() => {
    const shells = 2;
    const vCount = shells * (PSLICE + 1) * (PSEG + 1);
    const pos = new Float32Array(vCount * 3);
    const aLocal = new Float32Array(vCount * 3);
    const aShell = new Float32Array(vCount);
    const ind = new Uint16Array(shells * PSLICE * PSEG * 6);
    let v = 0, ii = 0;
    for (let sh = 0; sh < shells; sh++) {
      const shBase = v;
      for (let s = 0; s <= PSLICE; s++) {
        const f = s / PSLICE;
        for (let i = 0; i <= PSEG; i++) {
          const th = (i / PSEG) * TAU;
          aLocal.set([Math.cos(th), f, Math.sin(th)], v * 3);
          aShell[v] = sh;
          v++;
        }
      }
      for (let s = 0; s < PSLICE; s++) {
        for (let i = 0; i < PSEG; i++) {
          const a = shBase + s * (PSEG + 1) + i;
          const b = a + (PSEG + 1);
          ind.set([a, b, a + 1, a + 1, b, b + 1], ii);
          ii += 6;
        }
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aLocal', new THREE.BufferAttribute(aLocal, 3));
    g.setAttribute('aShell', new THREE.BufferAttribute(aShell, 1));
    g.setIndex(new THREE.BufferAttribute(ind, 1));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 850, 0), 900);
    return g;
  })();
  const pillarMat = new THREE.ShaderMaterial({
    name: 'NeonSkyPillar',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      // R11 v5 (all 0 at rest -> exact R10 baseline)
      uBurst: { value: 0 }, uBurstPhase: { value: 0 },
      uResp: { value: 0 }, uBal: { value: 0 },
    },
    vertexShader: PILLAR_VS, fragmentShader: PILLAR_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
    side: THREE.DoubleSide,
  });
  const pillar = new THREE.Mesh(pillarGeo, pillarMat);
  pillar.name = 'neon-sky-pillar';
  pillar.position.set(-300, 0, -700);   // shader geometry is local to the spire axis
  pillar.updateMatrix();
  pillar.matrixAutoUpdate = false;
  pillar.frustumCulled = false;
  group.add(pillar);

  scene.add(group);

  // ── 5. holo pulse targets (materials owned by megacity) ─────────────────────────────────
  const holo = [];
  const billSource = Array.isArray(opts.billboards) ? opts.billboards : [];
  for (let i = 0; i < billSource.length; i++) {
    const m = billSource[i];
    if (!m || typeof m.emissiveIntensity !== 'number') continue;
    if (holo.some((h) => h.mat === m)) continue;
    holo.push({ mat: m, base: m.emissiveIntensity, phase: (i * 1.37) % 6.283 });
    if (holo.length >= 8) break;
  }

  let pixelRatio = opts.pixelRatio ?? ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  let viewH = opts.height ?? ((typeof window !== 'undefined' && window.innerHeight) || 900);
  let clockT = 0, lastElapsed = 0;

  // ── R9 show state + R10 show 2.0 state + tune knobs ─────────────────────────────────────
  // R9 contract: setShow(level, phase): level clamped 0..1; phase wrapped to [0,1) and held
  // when omitted; level 0 clears the wave phase and every show uniform -> exact R8 baseline.
  // R10 superset: setShow(level, phase, program, pre) — program 0=A cyan / 1=B magenta /
  // 2=C white (also 'A'/'B'/'C'/'cyan'/'magenta'/'white'); pre = 0..1 anticipation ramp
  // (> 1 read as seconds remaining in the 3 s pre-show window); object forms accepted too.
  // `opts.env` (optional): night_show v2 mirrors env.pre (seconds) / env.program on it.
  let showLevel = 0, showPhase = 0;
  let showProgram = 0, showPre = 0;
  const envRef = opts.env && typeof opts.env === 'object' ? opts.env : null;
  const tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 };

  // tune values are read live every frame; null / undefined / non-finite / negative -> 1.
  function tuneOf(v) { return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 1; }

  // ── R11 v5 show rebalance state (all neutral by default = exact R10 behaviour) ──────────
  // showBalance: per-program per-layer multiplier (default 1 -> uBal = mul - 1 = 0 exact).
  // Mutate in place: life.showBalance.B.pillar = 0.7 (clamped to 0..4; junk -> 1).
  const SHOW_IDS = ['A', 'B', 'C'];
  const showBalance = {
    A: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
    B: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
    C: { traffic: 1, beacon: 1, beam: 1, pillar: 1 },
  };
  function balanceOf(group, layer) {
    const v = group ? group[layer] : undefined;
    return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? Math.min(4, v) : 1;
  }
  // response.level: 0..1 v5 program-response blend (0 = R10 look, 1 = full tide / strobe / swell).
  const response = { level: clamp01(Number(opts.showResponse) || 0) };
  function setShowResponse(v) {
    const n = Number(v);
    if (Number.isFinite(n)) response.level = clamp01(n);
    return response.level;
  }
  // Firework burst sync: direct channel (setBurst) + one-shot deterministic envelope
  // (pulseBurst -> 1.0 s attack / decay curve driven by clockT). Both exactly 0 until driven.
  const BURST_DUR = 1.0, BURST_ATTACK = 0.06;
  let burstDirect = 0, burstDirectAz = 0, burstDirectPhase = 0;
  let burstT0 = -1e9, burstAmp = 0, burstPulseAz = 0;
  let burstEnv = 0, burstPhaseNow = 0, burstAzNow = 0, lastBurst = 0;
  function setBurst(level, azimuth, phase) {
    const v = Number(level);
    burstDirect = Number.isFinite(v) ? clamp01(v) : 0;
    if (azimuth !== undefined) { const a = Number(azimuth); if (Number.isFinite(a)) burstDirectAz = a; }
    if (phase !== undefined) { const p = Number(phase); if (Number.isFinite(p)) burstDirectPhase = clamp01(p); }
    return burstDirect;
  }
  function pulseBurst(strength, azimuth) {
    const s = strength === undefined ? 1 : Number(strength);
    burstAmp = Number.isFinite(s) ? clamp01(s) : 1;
    const a = Number(azimuth);
    burstPulseAz = Number.isFinite(a) ? a : 0;
    burstT0 = clockT;
    return burstAmp;
  }
  // burstAuto: replay the R11 director burst timetable from state.clock + state.nightF when on.
  let burstAuto = opts.burstAuto === true || opts.burstAuto === 1;
  let burstSched = resolveBurstSchedule(opts.burstSchedule);
  function setBurstAuto(on) { burstAuto = !!on; return burstAuto; }
  // Runtime override: pass m5 NIGHT_SHOW_FIREWORKS or m4 FIREWORKS_PROGRAMS (or {times,power}[]).
  function setBurstSchedule(sched) {
    burstSched = resolveBurstSchedule(sched);
    return burstSched.length;
  }

  function setShow(level, phase, program, pre) {
    let lv = level, ph = phase, pg = program, pr = pre;
    if (lv && typeof lv === 'object') {                 // setShow({ level, phase, program, pre })
      const o = lv;
      lv = o.level !== undefined ? o.level : o.show;
      if (ph === undefined) ph = o.phase;
      if (pg === undefined) pg = o.program;
      if (pr === undefined) pr = o.pre;
    }
    if (ph && typeof ph === 'object') {                 // setShow(level, { phase, program, pre })
      const o = ph;
      if (pg === undefined) pg = o.program !== undefined ? o.program : o.index;
      if (pr === undefined) pr = o.pre;
      ph = o.phase;
    }
    if (pg && typeof pg === 'object') {                 // setShow(level, phase, { program, pre })
      const o = pg;
      if (pr === undefined) pr = o.pre;
      pg = o.program !== undefined ? o.program : (o.index !== undefined ? o.index : (o.id !== undefined ? o.id : o.key));
    }
    const l = Number(lv);
    showLevel = Number.isFinite(l) ? clamp01(l) : 0;
    const pp = parseShowProgram(pg);
    if (pp >= 0) showProgram = pp;
    const pq = preArgToRamp(pr);
    if (showLevel === 0) {
      showPhase = 0;
      showPre = pq > 0 ? pq : 0;
      return;
    }
    showPre = pq > 0 ? pq : 0;
    if (ph !== undefined) {
      const p = Number(ph);
      if (Number.isFinite(p)) showPhase = p - Math.floor(p);
    }
  }

  // R10: change program / pre-show anticipation without touching the show level.
  function setProgram(program, pre) {
    const pp = parseShowProgram(program);
    if (pp >= 0) showProgram = pp;
    const pq = preArgToRamp(pre);
    if (pq >= 0) showPre = pq;
    return showProgram;
  }

  // Read-only show state snapshot for QA / dev probes (allocates only when called).
  // R11 v5: + burst (last effective firework burst energy 0..1; 0 at rest).
  function getShow() { return { level: showLevel, phase: showPhase, program: showProgram, pre: showPre, burst: lastBurst }; }

  const pillarTris = 2 * PSLICE * PSEG * 2;
  const trafficTris = nCars * 2;
  const beamTris = nBeams * SEG * 2;
  const totalTris = trafficTris + beamTris + pillarTris;

  const counts = {
    lanes: laneDefs.length, arcs: arcList.length, cars: nCars, beacons: nB, beams: nBeams, pillars: 1,
    draws: 4, tris: totalTris,
    trafficTris, beamTris, pillarTris,
    candidates: candidates.length, droppedLanes, fallbackLanes: usedFallback,
    laneInfo, planSource: res.source, obstacles: obstacles.length,
    anchors: anchors.length, dynamicBeacons: nB - anchors.length,
  };

  // ── R10 quality LOD (traffic / searchlights) + live performance stats ─────────────────────
  // Tier -> budget (drawRange only: geometry, index buffers, counts and the full-LOD look are
  // untouched; beacons stay 1 draw / <= 60 points at every tier):
  //   ultra / hi (lod 0): all cars, all beams
  //   std        (lod 1): 62 % of the cars (whole arcs from the outer rings dropped), 12 beams
  //   low        (lod 2): 38 % of the cars, 8 beams
  const LOD_TIERS = { ultra: 0, hi: 0, std: 1, low: 2 };
  const LOD_FRAC = [1, 0.62, 0.38];
  const LOD_BEAMS = [999, 12, 8];
  // cumulative cars per arc (arcList order == buffer order) -> cut whole arcs from the tail
  const arcCumCars = new Int32Array(arcList.length);
  {
    let acc = 0;
    for (let i = 0; i < arcList.length; i++) { acc += arcList[i].cars; arcCumCars[i] = acc; }
  }
  function trafficCut(carsTarget) {
    if (carsTarget >= nCars) return nCars;
    if (carsTarget <= 0) return 0;
    let keep = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= carsTarget) keep = arcCumCars[i]; else break;
    }
    return keep > 0 ? keep : carsTarget;   // target below the first arc: partial first arc
  }
  let lodLevel = 0;
  let lodTier = 'hi';
  let carsDrawn = nCars, beamsDrawn = nBeams;
  let lodPillarShells = 2;     // R11 v5: pillar halo shell count at the current fine rung
  // R11 v5: drawn car count per ladder rung (computed once). Rungs 0/1/2 = R10 trafficCut
  // (whole-arc tail cut); rungs 3..5 = exact car prefix clamped to the previous rung so the
  // ladder is monotone non-increasing at every density.
  const lodRungCars = new Int32Array(6);
  lodRungCars[0] = nCars;
  lodRungCars[1] = trafficCut(Math.max(1, Math.round(nCars * LOD_LEVELS[1].carFrac)));
  lodRungCars[2] = trafficCut(Math.max(1, Math.round(nCars * LOD_LEVELS[2].carFrac)));
  for (let lv = 3; lv <= 5; lv++) {
    lodRungCars[lv] = Math.min(lodRungCars[lv - 1], Math.max(1, Math.min(nCars, Math.round(nCars * LOD_LEVELS[lv].carFrac))));
  }
  // Live performance stats. One stable object; update() / applyLOD() only write scalars.
  const stats = {
    tier: 'hi', lod: 0, pixelRatio,
    draws: 4, drawsActive: 4,
    cars: nCars, carsDrawn: nCars, arcs: arcList.length, arcsDrawn: arcList.length,
    beams: nBeams, beamsDrawn: nBeams, beacons: nB,
    tris: totalTris, trisDrawn: totalTris,
    trafficTrisDrawn: trafficTris, beamTrisDrawn: beamTris,
    frames: 0, program: 0, pre: 0, show: 0, phase: 0, rate: 1,
  };
  function applyLOD(level, tier) {
    let l = Number(level);
    if (!Number.isFinite(l)) l = 0;
    lodLevel = l <= 0 ? 0 : l < 1.5 ? 1 : 2;
    if (lodPillarShells !== 2) { lodPillarShells = 2; pillarGeo.setDrawRange(0, Infinity); }
    if (typeof tier === 'string' && tier) lodTier = tier;
    else lodTier = lodLevel === 0 ? 'hi' : lodLevel === 1 ? 'std' : 'low';
    const cars = lodLevel === 0 ? nCars : trafficCut(Math.max(1, Math.round(nCars * LOD_FRAC[lodLevel])));
    const beamsN = lodLevel === 0 ? nBeams : Math.min(nBeams, LOD_BEAMS[lodLevel]);
    let arcsD = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= cars) arcsD = i + 1; else break;
    }
    if (cars > 0 && arcsD === 0) arcsD = 1;   // partial first arc
    carsDrawn = cars; beamsDrawn = beamsN;
    trafficGeo.setDrawRange(0, cars * 6);
    beamGeo.setDrawRange(0, beamsN * SEG * 6);
    stats.tier = lodTier; stats.lod = lodLevel;
    stats.carsDrawn = cars; stats.arcsDrawn = arcsD;
    stats.beamsDrawn = beamsN;
    stats.trafficTrisDrawn = cars * 2;
    stats.beamTrisDrawn = beamsN * SEG * 2;
    stats.trisDrawn = cars * 2 + beamsN * SEG * 2 + pillarTris;
    return lodLevel;
  }
  // Initial tier: explicit opts.quality / opts.tier / opts.lod wins; otherwise infer from the
  // density main.js already passes per tier (std 0.55, hi 0.8, ultra 1.0).
  {
    let initLod = -1, initTier = null;
    const qOpt = opts.quality !== undefined ? opts.quality : opts.tier;
    if (typeof qOpt === 'string') {
      const s = qOpt.toLowerCase();
      if (s === 'std' || s === 'standard') { initLod = 1; initTier = 'std'; }
      else if (s === 'low' || s === 'potato') { initLod = 2; initTier = 'low'; }
      else if (s === 'hi' || s === 'high') { initLod = 0; initTier = 'hi'; }
      else if (s === 'ultra') { initLod = 0; initTier = 'ultra'; }
    } else if (typeof qOpt === 'number' && Number.isFinite(qOpt)) {
      initLod = qOpt <= 0 ? 0 : qOpt < 1.5 ? 1 : 2;
    }
    if (initLod < 0 && opts.lod !== undefined) {
      const lv = Number(opts.lod);
      if (Number.isFinite(lv)) initLod = lv <= 0 ? 0 : lv < 1.5 ? 1 : 2;
    }
    if (initLod < 0) {
      if (density <= 0.60) { initLod = 1; initTier = 'std'; }
      else if (density >= 0.95) { initLod = 0; initTier = 'ultra'; }
      else { initLod = 0; initTier = 'hi'; }
    }
    if (!initTier) initTier = initLod === 0 ? 'hi' : initLod === 1 ? 'std' : 'low';
    applyLOD(initLod, initTier);
  }

  // ── R11 v5 graded LOD (opt-in; R10 tiers 0/1/2 + tier strings stay byte-identical) ───────
  // Rung 0/1/2 go through the legacy applyLOD above (exact R10 arc cut + tris formula); rungs
  // 3..5 and fractional levels interpolate cars / beams continuously (exact car prefix, no
  // arc-boundary snap) and drop the pillar halo shell from rung 3 up (drawRange 640 tris saved).
  const PILLAR_SHELL_TRIS = PSLICE * PSEG * 2;   // one pillar shell = 640 tris
  function lodOf(v) {
    if (typeof v === 'number' && Number.isFinite(v)) return v < 0 ? 0 : v > 5 ? 5 : v;
    if (typeof v === 'string') {
      const s = v.toLowerCase();
      if (s === 'eco') return 3;
      if (s === 'min' || s === 'minimum') return 4;
      if (s === 'micro') return 5;
      if (s === 'std' || s === 'standard') return 1;
      if (s === 'low' || s === 'potato') return 2;
      if (s === 'hi' || s === 'high' || s === 'ultra') return 0;
    }
    return -1;
  }
  function lodRungAt(level) {
    const lv = level < 0 ? 0 : level > 5 ? 5 : level;
    const i0 = Math.floor(lv), f = lv - i0;
    const r0 = LOD_LEVELS[i0], r1 = LOD_LEVELS[f > 0 ? Math.min(5, i0 + 1) : i0];
    const b0 = r0.beams >= 999 ? nBeams : Math.min(nBeams, r0.beams);
    const b1 = r1.beams >= 999 ? nBeams : Math.min(nBeams, r1.beams);
    return {
      frac: r0.carFrac + (r1.carFrac - r0.carFrac) * f,
      beams: Math.max(1, Math.min(nBeams, Math.round(b0 + (b1 - b0) * f))),
      shells: lv < 3 ? 2 : 1,
      tier: r0.tier,
    };
  }
  function applyLODFine(level, tier) {
    let lv = Number(level);
    if (!Number.isFinite(lv)) lv = 0;
    lv = lv < 0 ? 0 : lv > 5 ? 5 : lv;
    if (Number.isInteger(lv) && lv <= 2) {
      return applyLOD(lv, typeof tier === 'string' && tier ? tier : null);   // exact R10 rung
    }
    const q = lodRungAt(lv);
    lodLevel = lv;
    lodTier = typeof tier === 'string' && tier ? tier : q.tier;
    const i0f = Math.floor(lv), ff = lv - i0f;
    const cLo = lodRungCars[i0f], cHi = lodRungCars[Math.min(5, i0f + 1)];
    const cars = ff === 0 ? cLo : Math.max(1, Math.min(nCars, Math.round(cLo + (cHi - cLo) * ff)));
    const beamsN = q.beams;
    let arcsD = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= cars) arcsD = i + 1; else break;
    }
    if (cars > 0 && arcsD === 0) arcsD = 1;
    carsDrawn = cars; beamsDrawn = beamsN;
    trafficGeo.setDrawRange(0, cars * 6);
    beamGeo.setDrawRange(0, beamsN * SEG * 6);
    if (q.shells !== lodPillarShells) {
      lodPillarShells = q.shells;
      if (q.shells >= 2) pillarGeo.setDrawRange(0, Infinity);
      else pillarGeo.setDrawRange(0, q.shells * PSLICE * PSEG * 6);
    }
    stats.tier = lodTier; stats.lod = lodLevel;
    stats.carsDrawn = cars; stats.arcsDrawn = arcsD;
    stats.beamsDrawn = beamsN;
    stats.trafficTrisDrawn = cars * 2;
    stats.beamTrisDrawn = beamsN * SEG * 2;
    stats.trisDrawn = cars * 2 + beamsN * SEG * 2 + q.shells * PILLAR_SHELL_TRIS;
    return lodLevel;
  }
  function trisAtLevel(lv) {
    // deterministic trisDrawn for rung lv without touching state (used by setTrisBudget)
    if (Number.isInteger(lv) && lv <= 2) {
      if (lv <= 0) return nCars * 2 + nBeams * SEG * 2 + pillarTris;
      const cars = trafficCut(Math.max(1, Math.round(nCars * LOD_FRAC[lv])));
      const beamsN = Math.min(nBeams, LOD_BEAMS[lv]);
      return cars * 2 + beamsN * SEG * 2 + pillarTris;
    }
    const q = lodRungAt(lv);
    const i0f = Math.floor(lv), ff = lv - i0f;
    const cLo = lodRungCars[i0f], cHi = lodRungCars[Math.min(5, i0f + 1)];
    const cars = ff === 0 ? cLo : Math.max(1, Math.min(nCars, Math.round(cLo + (cHi - cLo) * ff)));
    return cars * 2 + q.beams * SEG * 2 + q.shells * PILLAR_SHELL_TRIS;
  }
  function setLODLevel(level) {
    const lv = lodOf(level);
    if (lv < 0) return lodLevel;
    applyLODFine(lv, null);
    return lodLevel;
  }
  function setTrisBudget(maxTris) {
    const b = Number(maxTris);
    if (!Number.isFinite(b) || b <= 0) return stats.trisDrawn;
    let chosen = 5;
    for (let lv = 0; lv <= 5; lv++) {
      if (trisAtLevel(lv) <= b) { chosen = lv; break; }
    }
    applyLODFine(chosen, null);
    return stats.trisDrawn;
  }
  // New optional construction options: opts.lodLevel (number 0..5 | 'eco' | 'min' | 'micro')
  // and opts.trisBudget (drawn-triangle ceiling). Absent -> R10 density / quality inference.
  if (opts.lodLevel !== undefined) {
    const lv = lodOf(opts.lodLevel);
    if (lv >= 0) applyLODFine(lv, null);
  } else if (opts.trisBudget !== undefined) {
    setTrisBudget(opts.trisBudget);
  }

  function update(dt, elapsed, camera, state) {
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;
    lastElapsed = clockT;
    const hasCam = camera && camera.position && Number.isFinite(camera.position.x);
    if (hasCam) {
      trafficMat.uniforms.uCam.value.copy(camera.position);
      const pm = camera.projectionMatrix && camera.projectionMatrix.elements;
      if (pm) {
        const f = pm[5];
        if (Number.isFinite(f) && f > 0) beaconMat.uniforms.uFocal.value = f * 0.5 * viewH;
      }
    }
    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    // R10 show 2.0 feeds (all optional): state.program / state.pre (night_show v2 telemetry,
    // pre = seconds remaining in its 3 s pre-show window) or an opts.env handle whose scalars
    // env.pre / env.program are mirrored by night_show v2. Absent -> state from setShow stands.
    if (state && typeof state === 'object') {
      const sl = state.level;
      if (typeof sl === 'number' && Number.isFinite(sl)) showLevel = clamp01(sl);
      const sp = state.program;
      if (sp !== undefined && sp !== null) { const pv = parseShowProgram(sp); if (pv >= 0) showProgram = pv; }
      if (typeof state.pre === 'number' && Number.isFinite(state.pre)) showPre = preSecondsToRamp(state.pre);
      else if (state.pre === true) showPre = 1;
      else if (state.pre === false) showPre = 0;
    }
    if (envRef) {
      const eq = envRef.pre;
      if (typeof eq === 'number' && Number.isFinite(eq)) showPre = preSecondsToRamp(eq);
      const eg = envRef.program;
      if (eg !== undefined && eg !== null) { const pv = parseShowProgram(eg); if (pv >= 0) showProgram = pv; }
    }
    const lvl = clamp01(nf + 0.55 * df);
    const stormDim = 1 - 0.35 * sf;
    // R9 tune knobs: live multipliers read every frame; default 1 is a bit-exact no-op, so a
    // fresh module renders the R8 baseline. Mutate fields in place: life.tune.beam = 0.8.
    const tBeam = tuneOf(tune.beam);
    const tPillar = tuneOf(tune.pillar);
    const tTraffic = tuneOf(tune.traffic);
    const tBeacon = tuneOf(tune.beacon);
    // R10 show 2.0: programme rhythm delta + palette index + anticipation ramp. All three new
    // uniforms are exactly 0 at rest (showLevel 0, showPre 0) -> bit-identical R9 baseline.
    const rateDelta = showLevel * (SHOW_PROGRAMS[showProgram].rate - 1) + showPre * 0.35 * (1 - showLevel);
    const progU = showLevel > 0 || showPre > 0 ? showProgram : 0;
    // R11 v5: firework burst envelope (one-shot pulseBurst curve + direct setBurst + optional
    // state.burst / env.burst feeds). Deterministic function of clockT; exactly 0 undriven.
    let bEnv = 0, bPhase = 0, bAz = 0;
    const bAge = clockT - burstT0;
    if (bAge >= 0 && bAge < BURST_DUR) {
      const atk = bAge < BURST_ATTACK ? bAge / BURST_ATTACK : 1;
      const dec = 1 - (bAge - BURST_ATTACK) / (BURST_DUR - BURST_ATTACK);
      bEnv = burstAmp * atk * dec * dec;
      bPhase = clamp01(bAge / BURST_DUR);
      bAz = burstPulseAz;
    }
    if (burstDirect > bEnv) { bEnv = burstDirect; bPhase = burstDirectPhase; bAz = burstDirectAz; }
    if (state && typeof state === 'object') {
      const sb = state.burst;
      if (typeof sb === 'number' && Number.isFinite(sb) && sb > 0) {
        const v = clamp01(sb);
        if (v >= bEnv) {
          bEnv = v;
          if (typeof state.burstPhase === 'number' && Number.isFinite(state.burstPhase)) bPhase = clamp01(state.burstPhase);
          if (typeof state.burstAz === 'number' && Number.isFinite(state.burstAz)) bAz = state.burstAz;
        }
      }
    }
    if (envRef) {
      const eb = envRef.burst;
      if (typeof eb === 'number' && Number.isFinite(eb) && eb > 0) {
        const v = clamp01(eb);
        if (v >= bEnv) {
          bEnv = v;
          if (typeof envRef.burstPhase === 'number' && Number.isFinite(envRef.burstPhase)) bPhase = clamp01(envRef.burstPhase);
          if (typeof envRef.burstAz === 'number' && Number.isFinite(envRef.burstAz)) bAz = envRef.burstAz;
        }
      }
    }
    // burstAuto (opt-in): scheduled R11 bursts derived from state.clock + state.nightF using the
    // director timetable mirror (period 120, startAt 8, duration 28, program = cycle % 3).
    if (burstAuto && state && Number.isFinite(state.clock) && Number.isFinite(state.nightF) && state.nightF > BURST_AUTO_TIMING.nightMin) {
      const clk = state.clock;
      const cyc = Math.floor((clk - BURST_AUTO_TIMING.startAt) / BURST_AUTO_TIMING.period);
      const tt = clk - (BURST_AUTO_TIMING.startAt + cyc * BURST_AUTO_TIMING.period);
      if (tt >= 0 && tt < BURST_AUTO_TIMING.duration) {
        const pi2 = cyc <= 0 ? 0 : ((cyc % 3) + 3) % 3;
        const S = burstSched[pi2];
        for (let i = 0; i < S.times.length; i++) {
          const age = tt - S.times[i];
          if (age >= 0 && age < BURST_AUTO_TIMING.life) {
            const atk2 = age < BURST_AUTO_TIMING.attack ? age / BURST_AUTO_TIMING.attack : 1;
            const dec2 = 1 - (age - BURST_AUTO_TIMING.attack) / (BURST_AUTO_TIMING.life - BURST_AUTO_TIMING.attack);
            const amp2 = Math.min(1, S.power[i] * BURST_AUTO_TIMING.powerScale);
            const e2 = amp2 * atk2 * dec2 * dec2;
            if (e2 > bEnv) {
              bEnv = e2;
              bPhase = age / BURST_AUTO_TIMING.life;
              bAz = (i * BURST_AUTO_TIMING.azStep) % 6.283185307179586;
            }
          }
        }
      }
    }
    burstEnv = bEnv; burstPhaseNow = bPhase; burstAzNow = bAz; lastBurst = bEnv;
    // R11 v5: program response blend + show balance deltas (0 exact at defaults).
    const respU = clamp01(Number(response.level) || 0);
    const balGate = progU > 0 || showPre > 0;
    const balGroup = showBalance[SHOW_IDS[showProgram]];
    const balTraffic = balGate ? balanceOf(balGroup, 'traffic') - 1 : 0;
    const balBeacon = balGate ? balanceOf(balGroup, 'beacon') - 1 : 0;
    const balBeam = balGate ? balanceOf(balGroup, 'beam') - 1 : 0;
    const balPillar = balGate ? balanceOf(balGroup, 'pillar') - 1 : 0;
    trafficMat.uniforms.uBurst.value = bEnv;
    trafficMat.uniforms.uBurstPhase.value = bPhase;
    trafficMat.uniforms.uBurstAz.value = bAz;
    trafficMat.uniforms.uResp.value = respU;
    trafficMat.uniforms.uBal.value = balTraffic;
    beaconMat.uniforms.uBurst.value = bEnv;
    beaconMat.uniforms.uBurstPhase.value = bPhase;
    beaconMat.uniforms.uBurstAz.value = bAz;
    beaconMat.uniforms.uResp.value = respU;
    beaconMat.uniforms.uBal.value = balBeacon;
    beamMat.uniforms.uBurst.value = bEnv;
    beamMat.uniforms.uBurstPhase.value = bPhase;
    beamMat.uniforms.uResp.value = respU;
    beamMat.uniforms.uBal.value = balBeam;
    pillarMat.uniforms.uBurst.value = bEnv;
    pillarMat.uniforms.uBurstPhase.value = bPhase;
    pillarMat.uniforms.uResp.value = respU;
    pillarMat.uniforms.uBal.value = balPillar;
    trafficMat.uniforms.uTime.value = clockT;
    trafficMat.uniforms.uLevel.value = (0.07 + 0.93 * lvl) * tTraffic;
    trafficMat.uniforms.uShow.value = showLevel;
    trafficMat.uniforms.uProgram.value = progU;
    trafficMat.uniforms.uShowRate.value = rateDelta;
    trafficMat.uniforms.uPre.value = showPre;
    beaconMat.uniforms.uTime.value = clockT;
    beaconMat.uniforms.uLevel.value = (0.12 + 0.88 * lvl) * (1 - 0.2 * sf) * tBeacon;
    beaconMat.uniforms.uPR.value = pixelRatio;
    beaconMat.uniforms.uShow.value = showLevel;
    beaconMat.uniforms.uShowPhase.value = showPhase;
    beaconMat.uniforms.uProgram.value = progU;
    beaconMat.uniforms.uShowRate.value = rateDelta;
    beaconMat.uniforms.uPre.value = showPre;
    beamMat.uniforms.uTime.value = clockT;
    beamMat.uniforms.uLevel.value = lvl * stormDim * tBeam;
    beamMat.uniforms.uShow.value = showLevel;
    beamMat.uniforms.uProgram.value = progU;
    beamMat.uniforms.uShowRate.value = rateDelta;
    beamMat.uniforms.uPre.value = showPre;
    pillarMat.uniforms.uTime.value = clockT;
    pillarMat.uniforms.uLevel.value = (0.06 + 0.94 * lvl) * stormDim * tPillar;
    pillarMat.uniforms.uShow.value = showLevel;
    pillarMat.uniforms.uProgram.value = progU;
    pillarMat.uniforms.uShowRate.value = rateDelta;
    pillarMat.uniforms.uPre.value = showPre;
    traffic.visible = true;
    beacons.visible = true;
    beams.visible = lvl > 0.04;
    pillar.visible = lvl > 0.03;
    // R10 live performance stats (zero allocation: scalar writes on one stable object).
    stats.frames++;
    stats.drawsActive = 2 + (beams.visible ? 1 : 0) + (pillar.visible ? 1 : 0);
    stats.pixelRatio = pixelRatio;
    stats.program = progU;
    stats.pre = showPre;
    stats.show = showLevel;
    stats.phase = showPhase;
    stats.rate = 1 + rateDelta;
    if (dynamic.length) {
      const posAttr = beaconGeo.getAttribute('position');
      for (let di = 0; di < dynamic.length; di++) {
        const d = dynamic[di];
        if (d.kind === 'orbit') {
          const ang = d.ang0 + d.omega * clockT;
          const cx = d.r * Math.cos(ang), cz = d.r * Math.sin(ang);
          const sgn = d.omega >= 0 ? 1 : -1;
          const tx = -Math.sin(ang) * sgn, tz = Math.cos(ang) * sgn;
          for (let k = 0; k < d.offs.length; k++) {
            const i = d.base + k;
            const o = d.offs[k];
            posAttr.setXYZ(i, cx + tx * o, d.y + d.dys[k], cz + tz * o);
          }
        } else {
          const lift = d.bob * Math.sin(TAU * d.hz * clockT + d.phase);
          for (let k = 0; k < d.indices.length; k++) posAttr.setY(d.indices[k], d.baseY[k] + lift);
        }
      }
      posAttr.needsUpdate = true;
    }
    for (let i = 0; i < holo.length; i++) {
      const h = holo[i];
      const w = Math.sin(clockT * 1.7 + h.phase);
      const flick = Math.sin(clockT * 0.37 + h.phase * 2.3) > 0.985 ? 0.55 : 1.0;
      h.mat.emissiveIntensity = h.base * (0.88 + 0.12 * w) * flick;
    }
  }

  function setQuality(q) {
    // density / lanes are baked at construction; numeric quality scales the point sprite size.
    // R10: tier strings also switch the traffic / searchlight LOD (R9 'std' pixel clamp kept).
    if (typeof q === 'number' && Number.isFinite(q)) pixelRatio = Math.max(0.5, Math.min(3, q));
    else if (typeof q === 'string') {
      const s = q.toLowerCase();
      if (s === 'std' || s === 'standard') {
        pixelRatio = Math.max(0.5, Math.min(pixelRatio, 1));
        applyLOD(LOD_TIERS.std, 'std');
      } else if (s === 'hi' || s === 'high') {
        applyLOD(LOD_TIERS.hi, 'hi');
      } else if (s === 'ultra') {
        applyLOD(LOD_TIERS.ultra, 'ultra');
      } else if (s === 'low' || s === 'potato') {
        applyLOD(LOD_TIERS.low, 'low');
      }
    }
  }

  // R10: explicit LOD control (0/'hi'/'ultra' full · 1/'std' 62 % cars + 12 beams · 2/'low'
  // 38 % + 8 beams). Returns the applied numeric LOD level.
  function setLOD(level) {
    if (typeof level === 'number' && Number.isFinite(level)) {
      applyLOD(level, null);
    } else if (typeof level === 'string') {
      const s = level.toLowerCase();
      if (s === 'hi' || s === 'high') applyLOD(LOD_TIERS.hi, 'hi');
      else if (s === 'ultra') applyLOD(LOD_TIERS.ultra, 'ultra');
      else if (s === 'std' || s === 'standard') applyLOD(LOD_TIERS.std, 'std');
      else if (s === 'low' || s === 'potato') applyLOD(LOD_TIERS.low, 'low');
      // R11 v5: new finer rung names (old names above stay R10-exact)
      else if (s === 'eco') applyLODFine(3, 'eco');
      else if (s === 'min' || s === 'minimum') applyLODFine(4, 'min');
      else if (s === 'micro') applyLODFine(5, 'micro');
    }
    return lodLevel;
  }

  function setPixelRatio(pr) {
    if (Number.isFinite(pr) && pr > 0) pixelRatio = pr;
  }

  function resize(w, h) {
    if (Number.isFinite(h) && h > 0) viewH = h;
  }

  function dispose() {
    scene.remove(group);
    trafficGeo.dispose(); trafficMat.dispose();
    beaconGeo.dispose(); beaconMat.dispose();
    beamGeo.dispose(); beamMat.dispose();
    pillarGeo.dispose(); pillarMat.dispose();
    for (let i = 0; i < holo.length; i++) holo[i].mat.emissiveIntensity = holo[i].base;
  }

  return {
    group, update, setQuality, setPixelRatio, resize, dispose, counts,
    materials: [trafficMat, beaconMat, beamMat, pillarMat], holo,
    anchors, lanes: laneInfo, layout, obstacles, planSource: res.source,
    // R9 additions (non-breaking): show control + live tune knobs + show-state probe.
    setShow, tune, show: getShow,
    // R10 additions (non-breaking): show 2.0 program/pre control, quality LOD + live stats.
    setProgram, setLOD, stats,
    // R11 additions (non-breaking): graded LOD ladder + budget, show balance, response, burst.
    setLODLevel, setTrisBudget, showBalance, response, setShowResponse, setBurst, pulseBurst,
    setBurstAuto, setBurstSchedule,
  };
}

export default createNeonLife;
