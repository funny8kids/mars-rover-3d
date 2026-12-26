// src/fx/fireworks.js — Round 11 "Finale" procedural GPU fireworks (WP m4).
//
// A self-contained night-show finale layer: three deterministic programmes (A cyan tide, B
// magenta storm, C white-hot finale) baked into ONE BufferGeometry / ONE ShaderMaterial / ONE
// additive draw (0 textures), driven entirely by uniforms — update() and setShow() allocate
// nothing.  Built for the ground-level photo / chase cameras of RED STARBASE: the burst ring is
// tuned to the six standard viewpoints (see FIREWORKS_SITES + the CPU visibility table in
// REPORT.md), so every programme puts visible shells inside the 0–17° sky band of the frame.
//
// Contract (WP m4):
//   import { createFireworks } from './fx/fireworks.js';
//   const fireworks = createFireworks(scene, { pixelRatio: renderer.getPixelRatio(),
//                                              anchors: megacity?.anchors });
//   // frame loop, with the other night layers (night_show v3 drives setShow each frame):
//   fireworks.update(dt, elapsed, camera, env.state);
//   nightShow → fireworks.setShow(level, phase, program, pre[, showT])
//   returns { group, update(dt, elapsed, camera, state), setShow(level, phase, program, pre),
//             setPixelRatio, resize, dispose, counts, tune }
//             (+ materials, uniforms, sites, programs, schedule, events, poses, probe)
//
// Renderer:
//   * ONE mesh, ONE ShaderMaterial, additive blending, depthWrite:false, depthTest:true (so city
//     geometry still occludes a shell that is really behind it), DoubleSide, fog:false,
//     toneMapped:false, renderOrder 7.  counts.draws = 1, counts.tris = 6,504 (<= 8,000 cap).
//   * Every burst is a small set of quads:
//       - rocket      1 streak quad (rises from a low launch pad / the ground under the burst,
//                     decelerating to the burst apex; born `rise` seconds before detonation)
//       - core flash  1 camera-facing billboard quad (fast white-hot pop, then fades)
//       - sparks      N streak quads on a ballistic path with linear drag + gravity:
//                       p(t) = O + dir·v0·(1 − e^{−kt})/k − ĝ·(t − (1 − e^{−kt})/k)/k
//                     the quad is built in view space from the analytic head position at age
//                     and at age − trailDt, so the streak follows the curved trajectory and
//                     never degenerates (minimum dash length = 2.4 × width).
//   * Patterns (all deterministic from integer hashes, no RNG):
//       peony (50 sparks, sphere shell) · ring (44, tilted planar ring) · willow (38, low drag +
//       heavy gravity droop) · chrys (30 thick fronds) · double (34 outer + 18 inner shell) ·
//       crackle (46 short flicker embers).  All recipes live in PATTERN_RECIPE.
//   * Programmes are selected in the vertex shader (`uProgram`); a vertex of another programme
//     or outside its [birth, birth+life] window is clipped.  All 3 programmes share the same
//     single draw, so the triangle budget is the sum over every programme: 6,504 tris.
//
// Gating (same convention as show_beams.js):
//   gate  = clamp01(nightF + 0.55·duskF) · (1 − stormDim·stormF) · tune.intensity   → uLevel
//   show  = setShow level 0..1 (or state.show fallback)                            → uShow
//   mesh.visible = group.visible = (gate > 0.004 && show > 0.002)  → daylight (nightF=duskF=0)
//   hides the layer (0 draw); the fragment also applies nightGuard = mix(.62, 1, nightF) and a
//   storm flicker like show_beams.
//
// Show clock:
//   Burst detonation times are relative to the start of the 28 s show (FIREWORKS_SCHEDULE).
//   setShow(level, phase, program, pre, showT?): when a finite 5th argument is given it is used
//   verbatim as the show clock (night_show v3's tt) — exact frame sync.  Otherwise the clock
//   starts at 0 on the first update() that sees show > 0 and advances with elapsed.
//   `setShow` is tolerant: it also accepts ('B') / (0..2) / ('A'|'B'|'C') / {level, phase,
//   program, pre, t}; nothing throws.
//
// Determinism: no RNG, no wall-clock reads, no DOM; integer hash only; the geometry is a pure
// function of (opts.anchors, opts.burstSites).  Zero per-frame allocation in update()/setShow().

import * as THREE from 'three';

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;

export const FIREWORKS_BUDGET = Object.freeze({
  maxDraws: 2,
  maxTris: 8000,
  maxSites: 24,
  maxEvents: 96,
  maxSparksPerBurst: 64,
});

// Live tuning defaults (the `tune` object returned by createFireworks; all clamped in update()).
//   intensity  master gain on the night gate (0..4)          — 1 = neutral
//   gain       additive brightness multiplier (0..4)         — 1 = neutral
//   size       particle size multiplier (0.25..3)            — 1 = neutral
//   trail      streak / trail length multiplier (0.25..3)    — 1 = neutral
//   stormDim   stormF attenuation of the gate (0..1)         — 0.45 = storm keeps 55 %
//   halo       core-flash radius & brightness (0..3)         — 1 = neutral
export const FIREWORKS_DEFAULTS = Object.freeze({
  intensity: 1,
  gain: 1,
  size: 1,
  trail: 1,
  stormDim: 0.45,
  halo: 1,
});

// Linear HDR palettes per programme (index 0..4).  Colours are authored slightly above 1.0 so
// the additive shells clear the night bloom threshold (0.45) and read as light, not paint.
export const FIREWORKS_PALETTE = Object.freeze({
  A: Object.freeze({
    cyan: Object.freeze([0.30, 0.94, 1.18]),
    aqua: Object.freeze([0.22, 1.05, 0.78]),
    ice: Object.freeze([0.84, 0.97, 1.14]),
    amber: Object.freeze([1.10, 0.78, 0.34]),
    blue: Object.freeze([0.32, 0.56, 1.16]),
  }),
  B: Object.freeze({
    magenta: Object.freeze([1.16, 0.28, 0.92]),
    pink: Object.freeze([1.20, 0.54, 0.80]),
    red: Object.freeze([1.24, 0.22, 0.24]),
    violet: Object.freeze([0.74, 0.32, 1.18]),
    rose: Object.freeze([1.10, 0.84, 0.94]),
  }),
  C: Object.freeze({
    white: Object.freeze([1.14, 1.12, 1.08]),
    gold: Object.freeze([1.20, 0.84, 0.34]),
    silver: Object.freeze([0.92, 1.00, 1.16]),
    cyan: Object.freeze([0.50, 0.96, 1.16]),
    magenta: Object.freeze([1.10, 0.42, 0.86]),
  }),
});

// Burst sites: world-space ring positions tuned for the six standard viewpoints
// (az = atan2(z, x) in degrees, r in metres, y = burst altitude in metres).  The azimuth windows
// are the gaps in the megacity ring wall (rimwall chords sit at az 90–180° / 240–330°, r 401–463,
// top ≈ 188 m) and clear of the 81–120 m billboard screens, and the 372–385 m "front" sites sit
// inside the rimwall band in front of it (dark backdrop, never occluded).  Projections for every
// site × view are tabulated in REPORT.md §3.
export const FIREWORKS_SITES = Object.freeze([
  // site_e view (az 0°)
  Object.freeze({ name: 'E1', az: 18, r: 440, y: 58 }),
  Object.freeze({ name: 'E2', az: 342, r: 440, y: 56 }),
  Object.freeze({ name: 'E3', az: 12, r: 425, y: 64 }),
  Object.freeze({ name: 'E4', az: 348, r: 425, y: 46 }),
  // hub + site_s views (az 90°)
  Object.freeze({ name: 'HS1', az: 78, r: 440, y: 60 }),
  Object.freeze({ name: 'HS2', az: 88, r: 435, y: 48 }),
  Object.freeze({ name: 'HS3', az: 70, r: 450, y: 70 }),
  Object.freeze({ name: 'HS4', az: 83, r: 448, y: 74 }),
  Object.freeze({ name: 'HF1', az: 102, r: 372, y: 60 }),
  Object.freeze({ name: 'HF2', az: 98, r: 376, y: 48 }),
  // start + site_w views (az 180°)
  Object.freeze({ name: 'SW1', az: 195, r: 440, y: 58 }),
  Object.freeze({ name: 'SW2', az: 188, r: 445, y: 62 }),
  Object.freeze({ name: 'SW3', az: 204, r: 430, y: 48 }),
  Object.freeze({ name: 'SWF1', az: 165, r: 372, y: 52 }),
  Object.freeze({ name: 'SWF2', az: 170, r: 376, y: 46 }),
  // site_n view (az 270°) — in front of the rimwall chords at 255°/285°
  Object.freeze({ name: 'SN1', az: 270, r: 380, y: 50 }),
  Object.freeze({ name: 'SN2', az: 260, r: 385, y: 54 }),
  Object.freeze({ name: 'SN3', az: 280, r: 378, y: 54 }),
  Object.freeze({ name: 'SN4', az: 268, r: 372, y: 44 }),
]);

const SITE_NAMES = FIREWORKS_SITES.map((s) => s.name);

// Pattern recipes (all numbers metres / seconds).  n = spark count, speed = initial radial speed
// (m/s), drag = linear drag k (1/s), grav = gravity (m/s²), life = spark lifetime (s),
// trail = streak tail age offset (s), width = streak half-width (m), flicker = twinkle amount.
export const FIREWORKS_PATTERNS = Object.freeze({
  peony: Object.freeze({ n: 50, speed: 46, speedJit: 0.16, drag: 2.05, grav: 9.5, life: 1.95, lifeJit: 0.16, trail: 0.115, width: 1.05, flicker: 0.0, inten: 1.0, shape: 'sphere' }),
  ring: Object.freeze({ n: 44, speed: 42, speedJit: 0.07, drag: 2.00, grav: 8.0, life: 1.75, lifeJit: 0.10, trail: 0.125, width: 1.00, flicker: 0.0, inten: 1.0, shape: 'ring' }),
  willow: Object.freeze({ n: 38, speed: 38, speedJit: 0.10, drag: 1.35, grav: 13.5, life: 3.05, lifeJit: 0.14, trail: 0.270, width: 1.20, flicker: 0.25, inten: 1.05, shape: 'sphere' }),
  chrys: Object.freeze({ n: 30, speed: 50, speedJit: 0.08, drag: 1.75, grav: 10.5, life: 2.45, lifeJit: 0.12, trail: 0.230, width: 1.70, flicker: 0.10, inten: 1.10, shape: 'sphere' }),
  double: Object.freeze({ n: 34, n2: 18, speed: 46, speedJit: 0.08, drag: 2.05, grav: 9.2, life: 2.05, lifeJit: 0.12, trail: 0.120, width: 1.05, flicker: 0.0, inten: 1.0, shape: 'double' }),
  crackle: Object.freeze({ n: 46, speed: 46, speedJit: 0.22, drag: 2.60, grav: 4.5, life: 1.30, lifeJit: 0.22, trail: 0.050, width: 0.90, flicker: 0.75, inten: 1.05, shape: 'sphere' }),
});

const ROCKET = Object.freeze({ drag: 2.4, width: 1.15, trail: 0.17, inten: 1.35, climb: 62, minClimb: 24 });
const CORE = Object.freeze({ radius: 11, life: 0.55, inten: 2.1 });

// Programme schedules.  `t` = shell detonation time in seconds from show start (the night show
// is 28 s; stage boundaries A: 0/5.6/12.6/19.6 s, B: 0/3.92/10.64/17.92 s, C: 0/7.84/14.56/22.4 s).
// Each burst: { t, site, pat, c, c2, s } — site name from FIREWORKS_SITES, pattern from
// FIREWORKS_PATTERNS, c / c2 palette indices (main / secondary), s size multiplier.
// Counts: A 20 bursts (cyan tide, climax from 19.6 s), B 33 bursts (magenta storm, double-time
// 0.85–0.9 s cadence, climax from 17.92 s), C 16 bursts (white-hot finale, slow 2–2.4 s swells,
// climax from 22.4 s).  Every programme guarantees a fresh hub-visible shell at t = 6.0 s (the
// qa11 show_hub probe frame) and a fresh climax shell at t = 23.0 s (the m13 show / fireworks
// frame) — see the CPU visibility table in REPORT.md and selftest section 13.
function freezeBursts(list) {
  return Object.freeze(list.map((b) => Object.freeze(b)));
}

export const FIREWORKS_PROGRAMS = Object.freeze([
  Object.freeze({
    index: 0, id: 'A', key: 'cyan', name: 'Cyan Tide',
    rocketColor: Object.freeze([1.02, 0.86, 0.62]),
    palette: Object.freeze([
      FIREWORKS_PALETTE.A.cyan, FIREWORKS_PALETTE.A.aqua, FIREWORKS_PALETTE.A.ice,
      FIREWORKS_PALETTE.A.amber, FIREWORKS_PALETTE.A.blue,
    ]),
    bursts: freezeBursts([
      { t: 1.25, site: 'HS2', pat: 'peony', c: 0, c2: 2, s: 1.00 },
      { t: 2.85, site: 'SW3', pat: 'peony', c: 2, c2: 1, s: 0.95 },
      { t: 4.45, site: 'E4', pat: 'ring', c: 1, c2: 0, s: 1.00 },
      { t: 5.70, site: 'HF2', pat: 'peony', c: 0, c2: 2, s: 1.05 },
      { t: 8.05, site: 'SN4', pat: 'peony', c: 2, c2: 1, s: 1.00 },
      { t: 9.95, site: 'HS1', pat: 'double', c: 0, c2: 2, s: 1.05 },
      { t: 11.75, site: 'SW1', pat: 'ring', c: 1, c2: 0, s: 1.00 },
      { t: 13.55, site: 'E3', pat: 'peony', c: 0, c2: 2, s: 1.00 },
      { t: 15.25, site: 'SWF2', pat: 'peony', c: 3, c2: 0, s: 0.95 },
      { t: 16.95, site: 'HS3', pat: 'chrys', c: 2, c2: 0, s: 1.00 },
      { t: 18.55, site: 'SN2', pat: 'ring', c: 0, c2: 1, s: 1.00 },
      { t: 19.95, site: 'HS2', pat: 'peony', c: 0, c2: 2, s: 1.25 },
      { t: 21.20, site: 'SW1', pat: 'peony', c: 2, c2: 1, s: 1.15 },
      { t: 22.05, site: 'E3', pat: 'ring', c: 0, c2: 2, s: 1.15 },
      { t: 22.55, site: 'HS1', pat: 'double', c: 0, c2: 2, s: 1.25 },
      { t: 22.80, site: 'SW2', pat: 'ring', c: 1, c2: 0, s: 1.15 },
      { t: 23.60, site: 'SW3', pat: 'peony', c: 1, c2: 0, s: 1.15 },
      { t: 24.70, site: 'E1', pat: 'peony', c: 0, c2: 1, s: 1.15 },
      { t: 25.85, site: 'SN1', pat: 'peony', c: 1, c2: 0, s: 1.20 },
      { t: 26.95, site: 'HS4', pat: 'chrys', c: 0, c2: 2, s: 1.30 },
    ]),
  }),
  Object.freeze({
    index: 1, id: 'B', key: 'magenta', name: 'Magenta Storm',
    rocketColor: Object.freeze([1.12, 0.72, 0.60]),
    palette: Object.freeze([
      FIREWORKS_PALETTE.B.magenta, FIREWORKS_PALETTE.B.pink, FIREWORKS_PALETTE.B.red,
      FIREWORKS_PALETTE.B.violet, FIREWORKS_PALETTE.B.rose,
    ]),
    bursts: freezeBursts([
      { t: 0.90, site: 'HS3', pat: 'peony', c: 0, c2: 1, s: 1.00 },
      { t: 1.75, site: 'SW1', pat: 'peony', c: 2, c2: 0, s: 0.95 },
      { t: 2.60, site: 'E1', pat: 'ring', c: 1, c2: 0, s: 1.00 },
      { t: 3.45, site: 'HF1', pat: 'peony', c: 0, c2: 4, s: 1.00 },
      { t: 4.30, site: 'SN3', pat: 'peony', c: 4, c2: 0, s: 0.95 },
      { t: 5.15, site: 'HS2', pat: 'peony', c: 2, c2: 0, s: 1.05 },
      { t: 5.80, site: 'HS1', pat: 'ring', c: 0, c2: 1, s: 1.05 },
      { t: 6.55, site: 'SWF1', pat: 'ring', c: 0, c2: 1, s: 1.00 },
      { t: 7.15, site: 'E3', pat: 'crackle', c: 4, c2: 1, s: 1.00 },
      { t: 7.90, site: 'SW2', pat: 'peony', c: 0, c2: 2, s: 1.00 },
      { t: 8.75, site: 'SN1', pat: 'double', c: 0, c2: 4, s: 1.05 },
      { t: 9.65, site: 'HS1', pat: 'peony', c: 1, c2: 0, s: 1.00 },
      { t: 10.55, site: 'E4', pat: 'peony', c: 2, c2: 1, s: 1.00 },
      { t: 11.45, site: 'SW3', pat: 'ring', c: 0, c2: 2, s: 1.00 },
      { t: 12.35, site: 'HF2', pat: 'peony', c: 1, c2: 4, s: 1.00 },
      { t: 13.25, site: 'SN4', pat: 'crackle', c: 2, c2: 0, s: 1.00 },
      { t: 14.15, site: 'HS2', pat: 'peony', c: 0, c2: 1, s: 1.05 },
      { t: 15.05, site: 'SW1', pat: 'double', c: 0, c2: 2, s: 1.05 },
      { t: 15.95, site: 'E2', pat: 'peony', c: 1, c2: 0, s: 1.00 },
      { t: 16.85, site: 'SWF2', pat: 'ring', c: 0, c2: 4, s: 1.00 },
      { t: 17.95, site: 'HS1', pat: 'peony', c: 0, c2: 2, s: 1.25 },
      { t: 19.00, site: 'SN2', pat: 'peony', c: 2, c2: 0, s: 1.15 },
      { t: 20.05, site: 'E3', pat: 'double', c: 0, c2: 4, s: 1.20 },
      { t: 21.05, site: 'HF1', pat: 'crackle', c: 1, c2: 0, s: 1.15 },
      { t: 22.05, site: 'SW2', pat: 'peony', c: 0, c2: 2, s: 1.25 },
      { t: 22.30, site: 'E4', pat: 'ring', c: 1, c2: 0, s: 1.15 },
      { t: 22.65, site: 'HS2', pat: 'double', c: 0, c2: 4, s: 1.25 },
      { t: 22.82, site: 'SW3', pat: 'ring', c: 0, c2: 2, s: 1.15 },
      { t: 23.65, site: 'HF1', pat: 'peony', c: 1, c2: 0, s: 1.20 },
      { t: 24.65, site: 'SN3', pat: 'crackle', c: 0, c2: 2, s: 1.20 },
      { t: 25.60, site: 'E1', pat: 'peony', c: 0, c2: 1, s: 1.25 },
      { t: 26.50, site: 'SW1', pat: 'peony', c: 1, c2: 4, s: 1.30 },
      { t: 27.15, site: 'HS4', pat: 'chrys', c: 0, c2: 2, s: 1.35 },
    ]),
  }),
  Object.freeze({
    index: 2, id: 'C', key: 'white', name: '白热终章',
    rocketColor: Object.freeze([1.14, 1.00, 0.82]),
    palette: Object.freeze([
      FIREWORKS_PALETTE.C.white, FIREWORKS_PALETTE.C.gold, FIREWORKS_PALETTE.C.silver,
      FIREWORKS_PALETTE.C.cyan, FIREWORKS_PALETTE.C.magenta,
    ]),
    bursts: freezeBursts([
      { t: 1.60, site: 'HS1', pat: 'chrys', c: 0, c2: 1, s: 1.00 },
      { t: 4.00, site: 'SW1', pat: 'willow', c: 1, c2: 0, s: 1.05 },
      { t: 5.70, site: 'HF1', pat: 'double', c: 2, c2: 0, s: 1.10 },
      { t: 8.90, site: 'HS2', pat: 'chrys', c: 0, c2: 1, s: 1.00 },
      { t: 11.40, site: 'SN2', pat: 'willow', c: 1, c2: 0, s: 1.05 },
      { t: 13.80, site: 'SW3', pat: 'chrys', c: 0, c2: 2, s: 1.05 },
      { t: 16.20, site: 'HS3', pat: 'double', c: 0, c2: 3, s: 1.10 },
      { t: 18.60, site: 'E3', pat: 'willow', c: 1, c2: 0, s: 1.10 },
      { t: 20.60, site: 'SWF1', pat: 'chrys', c: 2, c2: 0, s: 1.15 },
      { t: 22.45, site: 'HS1', pat: 'double', c: 0, c2: 1, s: 1.25 },
      { t: 22.72, site: 'HS2', pat: 'chrys', c: 0, c2: 1, s: 1.25 },
      { t: 22.84, site: 'SW1', pat: 'chrys', c: 0, c2: 2, s: 1.25 },
      { t: 22.95, site: 'E1', pat: 'chrys', c: 0, c2: 2, s: 1.25 },
      { t: 24.60, site: 'SN3', pat: 'willow', c: 1, c2: 0, s: 1.25 },
      { t: 25.95, site: 'SW2', pat: 'double', c: 0, c2: 3, s: 1.30 },
      { t: 27.00, site: 'HF1', pat: 'chrys', c: 0, c2: 1, s: 1.35 },
    ]),
  }),
]);

// Burst detonation times (s from show start) — exported so night_show v3 / night_audio v3 can
// schedule `showCue('burst', program)` on the exact same grid the shells detonate on.
export const FIREWORKS_SCHEDULE = Object.freeze({
  A: Object.freeze(FIREWORKS_PROGRAMS[0].bursts.map((b) => b.t)),
  B: Object.freeze(FIREWORKS_PROGRAMS[1].bursts.map((b) => b.t)),
  C: Object.freeze(FIREWORKS_PROGRAMS[2].bursts.map((b) => b.t)),
});

export const FIREWORKS_PROGRAM_KEYS = Object.freeze(['A', 'B', 'C']);

// ── small math helpers (allocation-free) ──────────────────────────────────────────────────────
function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

// Integer hash → [0,1): deterministic across engines (no Math.sin / RNG).
function hash01(i) {
  let x = Math.imul((i + 1) | 0, 0x9E3779B1) >>> 0;
  x ^= x >>> 16;
  x = Math.imul(x, 0x85EBCA6B) >>> 0;
  x ^= x >>> 13;
  x = Math.imul(x, 0xC2B2AE35) >>> 0;
  x ^= x >>> 16;
  return (x >>> 0) / 4294967296;
}

function mix3(a, b, t, out) {
  out[0] = a[0] + (b[0] - a[0]) * t;
  out[1] = a[1] + (b[1] - a[1]) * t;
  out[2] = a[2] + (b[2] - a[2]) * t;
  return out;
}

// ── input normalisation ───────────────────────────────────────────────────────────────────────
function resolveSites(opts) {
  const src = Array.isArray(opts.burstSites) && opts.burstSites.length ? opts.burstSites : FIREWORKS_SITES;
  const out = [];
  for (let i = 0; i < src.length && out.length < FIREWORKS_BUDGET.maxSites; i++) {
    const s = src[i];
    if (!s || typeof s !== 'object') continue;
    let x, y, z, az, r;
    if (Number.isFinite(s.x) && Number.isFinite(s.z)) {
      x = s.x; z = s.z;
      y = Number.isFinite(s.y) ? s.y : 55;
      r = Math.sqrt(x * x + z * z);
      az = Math.atan2(z, x);
    } else {
      const azDeg = Number.isFinite(s.az) ? s.az : (Number.isFinite(s.azDeg) ? s.azDeg : NaN);
      if (!Number.isFinite(azDeg)) continue;
      r = Number.isFinite(s.r) ? s.r : 440;
      y = Number.isFinite(s.y) ? s.y : 55;
      az = azDeg * DEG;
      x = r * Math.cos(az);
      z = r * Math.sin(az);
    }
    out.push({ name: typeof s.name === 'string' ? s.name : `site_${i}`, x, y, z, az, r });
  }
  if (!out.length) {
    for (let i = 0; i < FIREWORKS_SITES.length; i++) {
      const s = FIREWORKS_SITES[i];
      const az = s.az * DEG;
      out.push({ name: s.name, x: s.r * Math.cos(az), y: s.y, z: s.r * Math.sin(az), az, r: s.r });
    }
  }
  return out;
}

// Launch pads: low megacity anchors (billboard / arch / pylon / mortar pods ... y <= 140 m).
// Anchors never move a burst — they only relocate the rocket's launch point to a real pad when
// one sits within 16° in azimuth of the burst site and the rocket still has >= 24 m to climb.
const PAD_MAX_Y = 140;
const PAD_MAX_AZ = 16 * DEG;

function resolvePads(opts) {
  let list = null;
  if (Array.isArray(opts.anchors)) list = opts.anchors;
  else if (opts.megacity && Array.isArray(opts.megacity.anchors)) list = opts.megacity.anchors;
  if (!list) return null;
  const pads = [];
  for (let i = 0; i < list.length; i++) {
    const a = list[i];
    if (!a || !Number.isFinite(a.x) || !Number.isFinite(a.y) || !Number.isFinite(a.z)) continue;
    if (a.y > PAD_MAX_Y) continue;
    pads.push({ x: a.x, y: a.y, z: a.z, az: Math.atan2(a.z, a.x) });
  }
  return pads.length ? pads : null;
}

function padForSite(site, pads) {
  if (!pads) return null;
  let best = -1;
  let bestD = PAD_MAX_AZ;
  for (let i = 0; i < pads.length; i++) {
    let d = pads[i].az - site.az;
    d -= TAU * Math.round(d / TAU);
    if (d < 0) d = -d;
    if (d < bestD - 1e-9) { bestD = d; best = i; }
  }
  if (best < 0) return null;
  const p = pads[best];
  const ly = Math.min(p.y, Math.max(0, site.y - ROCKET.minClimb));
  return { x: p.x, y: ly, z: p.z };
}

// ── direction generators (build-time only; deterministic) ─────────────────────────────────────
const GOLDEN_ANGLE = 2.399963229728653;

function sphereDirs(out, n, offset, seed, jitter) {
  for (let i = 0; i < n; i++) {
    const k = offset + i;
    const y = 1 - (2 * (k + 0.5)) / n;
    const rad = Math.sqrt(Math.max(0, 1 - y * y));
    const phi = k * GOLDEN_ANGLE + seed * 1.6180339 + (jitter ? (hash01(seed * 97 + k * 7) - 0.5) * 0.35 : 0);
    let dy = y;
    if (jitter) dy = y + (hash01(seed * 53 + k * 11) - 0.5) * 0.16;
    const dx = Math.cos(phi) * rad;
    const dz = Math.sin(phi) * rad;
    const il = 1 / Math.max(1e-6, Math.sqrt(dx * dx + dy * dy + dz * dz));
    out.push([dx * il, dy * il, dz * il]);
  }
}

function ringDirs(out, n, seed) {
  // Tilted planar ring: plane normal n̂ at polar angle θ ∈ [0.35π, 0.60π] → visible ellipse.
  const t1 = hash01(seed * 7 + 1);
  const t2 = hash01(seed * 7 + 2);
  const theta = 0.55 + 0.95 * t1;
  const psi = TAU * t2;
  const nx = Math.sin(theta) * Math.cos(psi);
  const ny = Math.cos(theta);
  const nz = Math.sin(theta) * Math.sin(psi);
  // e1 = normalize(cross(n, up)) with a fallback when n ∥ up
  let e1x, e1y, e1z;
  if (Math.abs(ny) < 0.9) {
    e1x = nz; e1y = 0; e1z = -nx;
  } else {
    e1x = 0; e1y = -nz; e1z = ny;
  }
  const il = 1 / Math.max(1e-6, Math.sqrt(e1x * e1x + e1y * e1y + e1z * e1z));
  e1x *= il; e1y *= il; e1z *= il;
  // e2 = n × e1
  const e2x = ny * e1z - nz * e1y;
  const e2y = nz * e1x - nx * e1z;
  const e2z = nx * e1y - ny * e1x;
  const a0 = TAU * hash01(seed * 13 + 5);
  for (let i = 0; i < n; i++) {
    const a = a0 + (TAU * i) / n;
    const ca = Math.cos(a), sa = Math.sin(a);
    // small deterministic thickness so the ring is a band, not a hairline
    const j = (hash01(seed * 131 + i * 17) - 0.5) * 0.10;
    let dx = e1x * ca + e2x * sa + nx * j;
    let dy = e1y * ca + e2y * sa + ny * j;
    let dz = e1z * ca + e2z * sa + nz * j;
    const l = 1 / Math.max(1e-6, Math.sqrt(dx * dx + dy * dy + dz * dz));
    out.push([dx * l, dy * l, dz * l]);
  }
}

function buildDirections(recipe, n, n2, seed) {
  const out = [];
  if (recipe.shape === 'ring') {
    ringDirs(out, n, seed);
    return out;
  }
  if (recipe.shape === 'double') {
    sphereDirs(out, n, 0, seed, false);
    sphereDirs(out, n2, 0, seed + 11, false);
    return out;
  }
  const jitter = recipe.shape === 'crackle' ? true : false;
  sphereDirs(out, n, 0, seed, jitter);
  return out;
}

// ── geometry build (allocation at create only) ────────────────────────────────────────────────
const QUAD_CORNERS = [-1, -1, 1, -1, 1, 1, -1, 1];

function buildGeometry(opts) {
  const sites = resolveSites(opts);
  const pads = resolvePads(opts);
  const siteIndex = {};
  for (let i = 0; i < sites.length; i++) siteIndex[sites[i].name] = i;
  // site lookup by name must also work for override tables that kept FIREWORKS_SITES names
  const pos = [], dir = [], tim = [], phy = [], look = [], col = [], cor = [], index = [];
  const events = [];
  const triples = [];                 // per-program Float64Array [rocketBirth, burstT, endT]
  for (let p = 0; p < 3; p++) triples.push([]);
  const byProgBursts = [0, 0, 0];
  const byProgSparks = [0, 0, 0];
  const byProgTris = [0, 0, 0];
  let vcount = 0;
  let quadCount = 0;
  let sparkCount = 0;
  let seedCounter = 3;
  const cc = [0, 0, 0];

  function pushQuad(kind, ox, oy, oz, dx, dy, dz, birth, life, speed, drag, grav, prog,
    width, trailDt, flicker, seed, inten, r, g, b) {
    const base = vcount;
    for (let k = 0; k < 4; k++) {
      pos.push(ox, oy, oz);
      dir.push(dx, dy, dz);
      tim.push(birth, life, speed, drag);
      phy.push(grav, prog, kind, width);
      look.push(trailDt, flicker, seed, inten);
      col.push(r, g, b);
      cor.push(QUAD_CORNERS[k * 2], QUAD_CORNERS[k * 2 + 1]);
    }
    index.push(base, base + 1, base + 2, base, base + 2, base + 3);
    vcount += 4;
    quadCount += 1;
    return 1;
  }

  for (let pi = 0; pi < FIREWORKS_PROGRAMS.length; pi++) {
    const P = FIREWORKS_PROGRAMS[pi];
    const pal = P.palette;
    for (let bi = 0; bi < P.bursts.length; bi++) {
      const ev = P.bursts[bi];
      let si = siteIndex[ev.site];
      if (si === undefined) si = bi % sites.length;
      const site = sites[si];
      const recipe = FIREWORKS_PATTERNS[ev.pat] || FIREWORKS_PATTERNS.peony;
      const scale = Number.isFinite(ev.s) ? ev.s : 1;
      const c1 = pal[((ev.c | 0) % pal.length + pal.length) % pal.length];
      const c2 = pal[((ev.c2 === undefined ? (ev.c | 0) + 1 : ev.c2) % pal.length + pal.length) % pal.length];
      const seedE = seedCounter++;
      // ── rocket (streak from launch pad / ground to the burst centre) ──────────────────────
      const pad = padForSite(site, pads);
      const lx = pad ? pad.x : site.x;
      const ly = pad ? pad.y : 0;
      const lz = pad ? pad.z : site.z;
      let rx = site.x - lx, ry = site.y - ly, rz = site.z - lz;
      let rdist = Math.sqrt(rx * rx + ry * ry + rz * rz);
      if (rdist < 1) { rx = 0; ry = 1; rz = 0; rdist = 1; }
      rx /= rdist; ry /= rdist; rz /= rdist;
      let rise = clamp(rdist / ROCKET.climb + 0.22, 0.55, 1.80);
      if (rise > ev.t - 0.02) rise = Math.max(0.30, ev.t - 0.02);
      const rk = ROCKET.drag;
      const rv0 = rdist * rk / Math.max(1e-4, 1 - Math.exp(-rk * rise));
      pushQuad(0, lx, ly, lz, rx, ry, rz, ev.t - rise, rise, rv0, rk, 0, pi,
        ROCKET.width * scale, ROCKET.trail, 0, hash01(seedE * 31 + 7), ROCKET.inten,
        P.rocketColor[0], P.rocketColor[1], P.rocketColor[2]);
      // ── core flash (camera-facing billboard at the burst centre) ──────────────────────────
      mix3(c1, [1, 0.97, 0.92], 0.55, cc);
      pushQuad(1, site.x, site.y, site.z, 0, 1, 0, ev.t, CORE.life, 0, 1, 0, pi,
        CORE.radius * scale, 0, 0, hash01(seedE * 17 + 3), CORE.inten,
        cc[0], cc[1], cc[2]);
      // ── sparks ────────────────────────────────────────────────────────────────────────────
      const n2 = recipe.n2 || 0;
      const nTot = recipe.n + n2;
      const dirs = buildDirections(recipe, recipe.n, n2, seedE);
      let maxLife = CORE.life;
      for (let i = 0; i < nTot; i++) {
        const isInner = recipe.shape === 'double' && i >= recipe.n;
        const di = dirs[i] || [0, 1, 0];
        const h1 = hash01(seedE * 131 + i * 17 + 5);
        const h2 = hash01(seedE * 733 + i * 29 + 11);
        const h3 = hash01(seedE * 977 + i * 13 + 3);
        const speedK = (isInner ? 0.54 : 1.0) * (1 + recipe.speedJit * (h1 * 2 - 1)) * scale;
        const speed = recipe.speed * speedK;
        const life = recipe.life * (1 + recipe.lifeJit * (h2 * 2 - 1));
        if (life > maxLife) maxLife = life;
        if (isInner) { cc[0] = c2[0]; cc[1] = c2[1]; cc[2] = c2[2]; }
        else if (h3 < 0.22) mix3(c1, c2, 0.85, cc);
        else mix3(c1, [1, 1, 1], h3 * 0.10, cc);
        const bright = 0.82 + 0.42 * hash01(seedE * 53 + i * 7 + 1);
        pushQuad(0, site.x, site.y, site.z, di[0], di[1], di[2], ev.t, life, speed,
          recipe.drag, recipe.grav, pi, recipe.width * scale * (isInner ? 0.8 : 1),
          recipe.trail, recipe.flicker, hash01(seedE * 19 + i * 3 + 2), bright * recipe.inten,
          cc[0], cc[1], cc[2]);
        sparkCount++;
      }
      byProgSparks[pi] += nTot;
      byProgBursts[pi] += 1;
      // [rocket birth, burst time, end of visible life] — update() scans this for telemetry
      triples[pi].push(ev.t - rise, ev.t, ev.t + maxLife + 0.05);
      events.push({
        program: pi, id: P.id, index: bi, t: ev.t, site: site.name, pattern: ev.pat,
        color: ev.c | 0, color2: ev.c2 === undefined ? (ev.c | 0) + 1 : ev.c2 | 0, scale,
        sparks: nTot, rise: +rise.toFixed(3), launch: pad ? 'pad' : 'ground',
        x: +site.x.toFixed(2), y: +site.y.toFixed(2), z: +site.z.toFixed(2),
        launchX: +lx.toFixed(2), launchY: +ly.toFixed(2), launchZ: +lz.toFixed(2),
        triples: [ev.t - rise, ev.t, ev.t + maxLife + 0.05],
      });
    }
  }
  for (let p = 0; p < 3; p++) {
    byProgTris[p] = Math.round((byProgSparks[p] + byProgBursts[p] * 2) * 2);
    triples[p] = new Float64Array(triples[p]);
  }
  const tris = index.length / 3;
  return {
    sites, pads, pos, dir, tim, phy, look, col, cor, index,
    vcount, quadCount, sparkCount, tris, events, triples,
    byProgBursts, byProgSparks, byProgTris,
  };
}

// ── shaders (ESSL 1.00; three r169 ShaderMaterial) ────────────────────────────────────────────
const VS = /* glsl */`
attribute vec3 aDir;
attribute vec4 aTime;
attribute vec4 aPhys;
attribute vec4 aLook;
attribute vec3 aColor;
attribute vec2 aCorner;
uniform float uTime;
uniform float uShowT;
uniform float uProgram;
uniform float uShow;
uniform float uSize;
uniform float uTrail;
uniform float uHalo;
varying vec2 vCorner;
varying vec3 vColor;
varying float vFade;
varying float vSeed;
varying float vFlick;
varying float vKind;

vec3 fwPos(vec3 o, vec3 dir, float speed, float drag, float g, float t) {
  float k = max(drag, 0.02);
  float e = exp(-k * t);
  float a = (1.0 - e) / k;
  float b = (t - a) / k;
  return o + dir * (speed * a) - vec3(0.0, g * b, 0.0);
}

void main() {
  float age = uShowT - aTime.x;
  float life = max(aTime.y, 0.001);
  float kind = aPhys.z;
  if (abs(aPhys.y - uProgram) > 0.5 || age < 0.0 || age > life) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
    vCorner = vec2(0.0);
    vColor = vec3(0.0);
    vFade = 0.0;
    vSeed = 0.0;
    vFlick = 0.0;
    vKind = 0.0;
    return;
  }
  float width = aPhys.w * uSize;
  float seed = aLook.z;
  vColor = aColor;
  vSeed = seed;
  vFlick = aLook.y;
  vKind = kind;
  float u = clamp(age / life, 0.0, 1.0);
  float fadeIn = smoothstep(0.0, 0.025, age);
  if (kind > 0.5) {
    // camera-facing billboard: core flash
    vec4 cv = modelViewMatrix * vec4(position, 1.0);
    float grow = 0.30 + 1.7 * (1.0 - (1.0 - u) * (1.0 - u));
    cv.xy += aCorner * (width * uHalo * grow);
    gl_Position = projectionMatrix * cv;
    vCorner = aCorner;
    float k = 1.0 - u;
    vFade = fadeIn * k * k * aLook.w * uShow;
  } else {
    // ballistic spark streak: head at age, tail at age - trailDt, built in view space
    float drag = max(aTime.w, 0.02);
    float g = aPhys.x;
    float speed = aTime.z;
    vec3 headW = fwPos(position, aDir, speed, drag, g, age);
    float ageTail = max(age - aLook.x * uTrail, 0.0);
    vec3 tailW = fwPos(position, aDir, speed, drag, g, ageTail);
    float e = exp(-drag * age);
    vec3 velW = aDir * (speed * e) - vec3(0.0, g * (1.0 - e) / drag, 0.0);
    float vlen = length(velW);
    float minL = width * 2.4;
    vec3 seg = headW - tailW;
    if (length(seg) < minL && vlen > 0.0001) tailW = headW - (velW / vlen) * minL;
    vec4 hv = modelViewMatrix * vec4(headW, 1.0);
    vec4 tv = modelViewMatrix * vec4(tailW, 1.0);
    vec2 dxy = hv.xy - tv.xy;
    float dl = length(dxy);
    vec2 perp = dl > 0.00001 ? vec2(-dxy.y, dxy.x) / dl : vec2(1.0, 0.0);
    float along = aCorner.y * 0.5 + 0.5;
    vec3 vp = mix(tv.xyz, hv.xyz, along);
    float wdt = width * (0.45 + 0.75 * along);
    vp.xy += perp * (aCorner.x * wdt);
    gl_Position = projectionMatrix * vec4(vp, 1.0);
    vCorner = aCorner;
    float outK = 1.0 - smoothstep(0.45, 1.0, u);
    float tw = 1.0 - aLook.y * smoothstep(0.30, 1.0, u) * (0.5 + 0.5 * sin(uTime * (27.0 + 41.0 * seed) + seed * 93.0));
    vFade = fadeIn * outK * tw * aLook.w * uShow;
  }
}`;

const FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uNight;
uniform float uStorm;
uniform float uGain;
varying vec2 vCorner;
varying vec3 vColor;
varying float vFade;
varying float vSeed;
varying float vFlick;
varying float vKind;
void main() {
  vec3 col = vColor;
  float a = 0.0;
  if (vKind > 0.5) {
    float r = length(vCorner);
    float core = clamp(1.0 - r, 0.0, 1.0);
    float glow = pow(core, 2.4);
    float halo = pow(core, 1.1) * 0.30;
    a = glow + halo;
    col = mix(col, vec3(1.0, 0.96, 0.90), glow * 0.72);
  } else {
    float side = abs(vCorner.x);
    float along = vCorner.y * 0.5 + 0.5;
    float across = clamp(1.0 - side, 0.0, 1.0);
    float body = across * across * (3.0 - 2.0 * across);
    float head = smoothstep(0.0, 0.22, along);
    float tail = mix(0.10, 1.0, pow(along, 1.35));
    a = body * head * tail;
    col = mix(col, vec3(1.0, 0.97, 0.93), across * across * 0.30 * along);
  }
  float twinkle = 1.0 - vFlick * (0.5 + 0.5 * sin(uTime * (23.0 + 37.0 * vSeed) + vSeed * 77.0));
  float flick = 1.0 - uStorm * (0.14 + 0.14 * sin(uTime * 11.0 + vSeed * 37.0));
  float nightGuard = mix(0.62, 1.0, clamp(uNight, 0.0, 1.0));
  a *= vFade * twinkle * flick * nightGuard * uLevel * uGain;
  if (a < 0.0015) discard;
  gl_FragColor = vec4(col, a);
}`;

// ── factory ───────────────────────────────────────────────────────────────────────────────────
function parseProgramArg(v) {
  if (typeof v === 'number' && Number.isFinite(v)) {
    const n = Math.floor(v);
    return ((n % 3) + 3) % 3;
  }
  if (typeof v === 'string') {
    const s = v.trim();
    if (s === 'A' || s === 'a' || s === 'cyan' || s === '0') return 0;
    if (s === 'B' || s === 'b' || s === 'magenta' || s === '1') return 1;
    if (s === 'C' || s === 'c' || s === 'white' || s === '2') return 2;
  }
  return -1;
}

function parsePhaseArg(p) {
  if (!Number.isFinite(p)) return NaN;
  let p0;
  if (p >= 1 && p <= 3 && p === Math.floor(p)) p0 = p * 0.25;
  else p0 = p - Math.floor(p);
  if (!(p0 >= 0 && p0 < 1)) p0 = 0;
  return p0;
}

export function createFireworks(scene, opts = {}) {
  opts = opts || {};
  const geo = buildGeometry(opts);
  const {
    sites, pos, dir, tim, phy, look, col, cor, index, vcount, quadCount, sparkCount, tris,
    events, triples, byProgBursts, byProgSparks, byProgTris,
  } = geo;

  let pixelRatio = Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0 ? opts.pixelRatio
    : ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  pixelRatio = clamp(pixelRatio, 0.25, 4);
  let viewW = Number.isFinite(opts.width) && opts.width > 0 ? opts.width : 1280;
  let viewH = Number.isFinite(opts.height) && opts.height > 0 ? opts.height : 720;

  // ── geometry ──────────────────────────────────────────────────────────────────────────────
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geometry.setAttribute('aDir', new THREE.Float32BufferAttribute(dir, 3));
  geometry.setAttribute('aTime', new THREE.Float32BufferAttribute(tim, 4));
  geometry.setAttribute('aPhys', new THREE.Float32BufferAttribute(phy, 4));
  geometry.setAttribute('aLook', new THREE.Float32BufferAttribute(look, 4));
  geometry.setAttribute('aColor', new THREE.Float32BufferAttribute(col, 3));
  geometry.setAttribute('aCorner', new THREE.Float32BufferAttribute(cor, 2));
  geometry.setIndex(vcount > 65535
    ? new THREE.Uint32BufferAttribute(index, 1)
    : new THREE.Uint16BufferAttribute(index, 1));
  geometry.computeBoundingSphere();

  // ── tune + material ───────────────────────────────────────────────────────────────────────
  const tune = {
    intensity: FIREWORKS_DEFAULTS.intensity,
    gain: FIREWORKS_DEFAULTS.gain,
    size: FIREWORKS_DEFAULTS.size,
    trail: FIREWORKS_DEFAULTS.trail,
    stormDim: FIREWORKS_DEFAULTS.stormDim,
    halo: FIREWORKS_DEFAULTS.halo,
  };
  if (opts.tune && typeof opts.tune === 'object') {
    if (Number.isFinite(opts.tune.intensity)) tune.intensity = clamp(opts.tune.intensity, 0, 4);
    if (Number.isFinite(opts.tune.gain)) tune.gain = clamp(opts.tune.gain, 0, 4);
    if (Number.isFinite(opts.tune.size)) tune.size = clamp(opts.tune.size, 0.25, 3);
    if (Number.isFinite(opts.tune.trail)) tune.trail = clamp(opts.tune.trail, 0.25, 3);
    if (Number.isFinite(opts.tune.stormDim)) tune.stormDim = clamp01(opts.tune.stormDim);
    if (Number.isFinite(opts.tune.halo)) tune.halo = clamp(opts.tune.halo, 0, 3);
  }

  const material = new THREE.ShaderMaterial({
    name: 'Fireworks',
    vertexShader: VS,
    fragmentShader: FS,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    fog: false,
    toneMapped: false,
    uniforms: {
      uTime: { value: 0 },
      uShowT: { value: 0 },
      uProgram: { value: 0 },
      uShow: { value: 0 },
      uLevel: { value: 0 },
      uNight: { value: 0 },
      uStorm: { value: 0 },
      uSize: { value: tune.size },
      uTrail: { value: tune.trail },
      uGain: { value: tune.gain },
      uHalo: { value: tune.halo },
    },
  });
  const U = material.uniforms;

  const group = new THREE.Group();
  group.name = 'fireworks';
  group.userData.rsbNoMerge = true;
  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'fireworks-mesh';
  mesh.frustumCulled = false;          // one draw for the whole sky; culling never pays
  mesh.renderOrder = 7;
  mesh.matrixAutoUpdate = false;
  mesh.userData.rsbNoMerge = true;
  mesh.visible = false;
  group.add(mesh);
  group.visible = false;
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── counts (fixed key set, every value finite) ────────────────────────────────────────────
  const counts = {
    bursts: events.length,
    burstsA: byProgBursts[0],
    burstsB: byProgBursts[1],
    burstsC: byProgBursts[2],
    sparks: sparkCount,
    quads: quadCount,
    draws: 1,
    activeDraws: 0,
    tris,
    maxTris: tris,
    maxDraws: 1,
    verts: vcount,
    sites: sites.length,
    programs: 3,
    activeBursts: 0,
    burstsFired: 0,
    level: 0,
    show: 0,
    showPhase: 0,
    showT: 0,
    program: 0,
    updates: 0,
    framesVisible: 0,
  };

  const poses = events.map((e) => Object.freeze({ ...e }));

  // ── state (scalars only; update()/setShow() never allocate) ───────────────────────────────
  let clockT = 0;
  let disposed = false;
  let showSet = false;                 // a real setShow() call happened (state.show fallback off)
  let showLevel = 0;
  let showPhase = 0;
  let showProgram = 0;
  let showPre = 0;
  let showTArg = NaN;                  // optional exact show clock from setShow(..., showT)
  let clockStarted = false;
  let showStart = 0;
  let showT = 0;
  let program = 0;
  let gateNow = 0;

  // Persistent state snapshot for directors / QA probes (updated in place, never allocated in
  // the frame loop).  `active` is the continuous burst-brightness envelope score (0 when hidden)
  // so a peak-seeking capture lands on the brightest shell; `bursts`/`fired` are counts.
  const stateView = {
    active: 0, level: 0, phase: 0, program: 0, t: 0, cycle: 0, pre: 0,
    burst: 0, bursts: 0, fired: 0, gate: 0, key: 'A',
  };

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;

    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;

    // Until setShow() is called, follow night_show telemetry on state when present.
    let sl = showLevel;
    let sp = showPhase;
    let spg = showProgram;
    if (!showSet && state) {
      if (Number.isFinite(state.show)) {
        sl = clamp01(state.show);
        if (sl <= 0) sp = 0;
        else if (Number.isFinite(state.showPhase)) sp = parsePhaseArg(state.showPhase);
        if (Number.isFinite(state.program)) {
          const pg = parseProgramArg(state.program);
          if (pg >= 0) spg = pg;
        }
      }
    }

    const ti = Number.isFinite(tune.intensity) ? clamp(tune.intensity, 0, 4) : 1;
    const sd = Number.isFinite(tune.stormDim) ? clamp01(tune.stormDim) : FIREWORKS_DEFAULTS.stormDim;
    const gn = Number.isFinite(tune.gain) ? clamp(tune.gain, 0, 4) : 1;
    const sz = Number.isFinite(tune.size) ? clamp(tune.size, 0.25, 3) : 1;
    const tr = Number.isFinite(tune.trail) ? clamp(tune.trail, 0.25, 3) : 1;
    const hl = Number.isFinite(tune.halo) ? clamp(tune.halo, 0, 3) : 1;

    const g = clamp01(nf + 0.55 * df) * (1 - sd * sf) * ti;
    const lvl = g < 0 ? 0 : g > 4 ? 4 : g;
    gateNow = lvl;
    program = spg;

    // show clock: exact 5th arg when given, else elapsed since the show onset
    if (sl > 0.002) {
      if (!clockStarted) { clockStarted = true; showStart = clockT; }
      showT = Number.isFinite(showTArg) ? showTArg : Math.max(0, clockT - showStart);
      if (showT < 0) showT = 0;
    } else {
      clockStarted = false;
      showT = 0;
    }

    U.uTime.value = clockT;
    U.uShowT.value = showT;
    U.uProgram.value = program;
    U.uShow.value = sl;
    U.uLevel.value = lvl;
    U.uNight.value = nf;
    U.uStorm.value = sf;
    U.uSize.value = sz;
    U.uTrail.value = tr;
    U.uGain.value = gn;
    U.uHalo.value = hl;

    const on = lvl > 0.004 && sl > 0.002;
    mesh.visible = on;
    group.visible = on;
    counts.level = lvl;
    counts.show = sl;
    counts.showPhase = sp;
    counts.showT = showT;
    counts.program = program;
    counts.activeDraws = on ? 1 : 0;
    if (on) counts.framesVisible += 1;
    counts.updates += 1;

    // telemetry: shells in flight (rocket or bursting) + continuous burst-brightness envelope
    const arr = triples[program] || triples[0];
    const nEv = (arr.length / 3) | 0;
    let act = 0;
    let fired = 0;
    let score = 0;
    if (on) {
      for (let i = 0; i < nEv; i++) {
        const rb = arr[i * 3];
        const bt = arr[i * 3 + 1];
        const et = arr[i * 3 + 2];
        if (showT >= rb && showT <= et) act += 1;
        if (showT >= bt) {
          fired += 1;
          const a = showT - bt;
          if (a < 2.4) score += a < 0.22 ? a / 0.22 : Math.exp(-(a - 0.22) / 0.55);
        } else if (showT >= rb) {
          score += 0.10;
        }
      }
    }
    counts.activeBursts = act;
    counts.burstsFired = fired;
    stateView.active = score;
    stateView.level = sl;
    stateView.phase = sp;
    stateView.program = program;
    stateView.t = showT;
    stateView.pre = showPre;
    stateView.burst = score;
    stateView.bursts = act;
    stateView.fired = fired;
    stateView.gate = lvl;
    stateView.key = FIREWORKS_PROGRAM_KEYS[program] || 'A';
  }

  // setShow(level, phase, program, pre[, showT]) — tolerant parser; never throws; zero alloc.
  function setShow(level, phase, programArg, pre, showTIn) {
    if (disposed) return;
    showSet = true;
    let lv = NaN, ph = NaN, pg = -1, pr = NaN, st = NaN;
    if (level && typeof level === 'object' && !Array.isArray(level)) {
      const o = level;
      lv = o.level; ph = o.phase; pg = parseProgramArg(o.program); pr = o.pre;
      st = Number.isFinite(o.t) ? o.t : o.showT;
    } else if (typeof level === 'string' && !Number.isFinite(phase)) {
      // setShow('B') / setShow('A', ...) — program-only shorthand (level untouched)
      pg = parseProgramArg(level);
      if (Number.isFinite(phase)) ph = phase;
      if (programArg !== undefined && typeof programArg !== 'object') pr = Number(pre);
    } else {
      lv = level; ph = phase; pg = parseProgramArg(programArg); pr = pre;
      st = showTIn;
      if (pg < 0 && Number.isFinite(programArg) && typeof programArg === 'string') pg = parseProgramArg(programArg);
    }
    if (Number.isFinite(lv)) {
      showLevel = clamp01(lv);
      if (showLevel <= 0) { showPhase = 0; clockStarted = false; showT = 0; showTArg = NaN; }
    }
    if (Number.isFinite(ph)) {
      const p0 = parsePhaseArg(ph);
      if (p0 === p0) showPhase = p0;
    }
    if (pg >= 0) showProgram = pg;
    if (Number.isFinite(pr)) showPre = pr;
    showTArg = Number.isFinite(st) ? st : NaN;
    if (Number.isFinite(st)) showT = st;
    if (showLevel <= 0) showPhase = 0;
    counts.show = showLevel;
    counts.showPhase = showPhase;
    counts.program = showProgram;
    counts.showT = showLevel > 0 ? showT : 0;
    stateView.level = showLevel;
    stateView.phase = showPhase;
    stateView.program = showProgram;
    stateView.pre = showPre;
    stateView.t = showLevel > 0 ? showT : 0;
    stateView.key = FIREWORKS_PROGRAM_KEYS[showProgram] || 'A';
    if (showLevel <= 0) { stateView.active = 0; stateView.burst = 0; stateView.bursts = 0; }
  }

  function setPixelRatio(pr) {
    if (Number.isFinite(pr) && pr > 0) pixelRatio = clamp(pr, 0.25, 4);
  }

  function resize(w, h) {
    if (Number.isFinite(w) && w > 0) viewW = w;
    if (Number.isFinite(h) && h > 0) viewH = h;
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (scene && typeof scene.remove === 'function') scene.remove(group);
    mesh.visible = false;
    group.visible = false;
    group.remove(mesh);
    geometry.dispose();
    material.dispose();
    counts.activeDraws = 0;
    counts.activeBursts = 0;
    counts.level = 0;
    counts.show = 0;
    counts.showPhase = 0;
    counts.showT = 0;
  }

  // Audit snapshot (allocates; never called from the frame loop).
  function probe() {
    return {
      counts: {
        bursts: counts.bursts, burstsA: counts.burstsA, burstsB: counts.burstsB, burstsC: counts.burstsC,
        sparks: counts.sparks, quads: counts.quads, draws: counts.draws, activeDraws: counts.activeDraws,
        tris: counts.tris, verts: counts.verts, sites: counts.sites, level: counts.level,
        show: counts.show, showPhase: counts.showPhase, showT: counts.showT, program: counts.program,
        activeBursts: counts.activeBursts, burstsFired: counts.burstsFired, updates: counts.updates,
      },
      uniforms: {
        uTime: U.uTime.value, uShowT: U.uShowT.value, uProgram: U.uProgram.value,
        uShow: U.uShow.value, uLevel: U.uLevel.value, uNight: U.uNight.value, uStorm: U.uStorm.value,
        uSize: U.uSize.value, uTrail: U.uTrail.value, uGain: U.uGain.value, uHalo: U.uHalo.value,
        uShow_show: U.uShow.value, uGate: gateNow,
      },
      tune: { intensity: tune.intensity, gain: tune.gain, size: tune.size, trail: tune.trail,
        stormDim: tune.stormDim, halo: tune.halo },
      schedule: FIREWORKS_SCHEDULE,
      pixelRatio, viewW, viewH, disposed,
      showLevel, showPhase, showProgram, showPre, showT, program,
      sites: sites.map((s) => ({ name: s.name, x: +s.x.toFixed(1), y: +s.y.toFixed(1), z: +s.z.toFixed(1) })),
      poses,
    };
  }

  return {
    group, update, setShow, setPixelRatio, resize, dispose, counts, tune,
    get state() { return stateView; },
    get program() { return program; },
    get programKey() { return FIREWORKS_PROGRAM_KEYS[program] || 'A'; },
    materials: [material], uniforms: [U], sites, programs: FIREWORKS_PROGRAMS,
    schedule: FIREWORKS_SCHEDULE, events: poses, poses, probe,
  };
}

export default createFireworks;
