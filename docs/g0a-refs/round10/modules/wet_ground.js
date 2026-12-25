import * as THREE from 'three';

// ─────────────────────────────────────────────────────────────────────────────
// wet_ground.js — RED STARBASE round 10 v2 ("Rain Night · Wet Ground 2.0")
//
// R9 contract superset. One camera-following sheet of rain-soaked ground, drawn
// in a single additive ShaderMaterial over a 48 × 48 quad grid (49 × 49 = 2 401
// vertices, 4 608 tris).  R10 keeps every R9 export / uniform / return key /
// state read / tune key and adds:
//
//   * neon columns 2.0  — 1.25× wider core + wider halo, +12 % energy, a narrow
//                         specular streak (core², pulsing nodes) and crisp
//                         "building window" segmentation along the mirror
//                         (uSegment blends smooth R9-style bands → windowed
//                         bands; uSpread widens/narrows the angular profile).
//   * puddles 2.0       — elongated basins (anisotropic mid octave), micro
//                         pools from the high-frequency octave, a damp
//                         shoreline fringe around every basin.
//   * ripples 2.0       — each drop now stamps a primary ring + a trailing inner
//                         ring; the mirror wobble is perturbed by the rings.
//   * raindrop landing sparkle — a fourth world-cell layer of brief 4-point star
//                         flashes at fresh impact points (uGlint trims it).
//   * show pulse        — setShow(level, phase[, program]) / state.show drives
//                         uShow / uShowPhase / uShowTint: the columns brighten,
//                         a wave travels outward across the reflection and the
//                         puddles pick up the show's tint.  uShow = 0 is the
//                         exact baseline (every show term is multiplied by it).
//
// Geometry (unchanged from R9)
//   * 48 × 48 cells in warped parameter space: x = sign(u) · |u|^1.7 · 110 m,
//     clustered around the camera (≈0.5 m step at the eye, ≈3.9 m at the rim).
//   * Every vertex sits at y = opts.groundAt(x, z) + 0.06 (optional, default 0;
//     throws / non-finite returns fall back to 0 per vertex).  Normals come
//     from the sampled height lattice.  Camera > 8 m from the grid centre
//     resamples the 2 401 heights in place — update() never allocates.
//   * Visible disc fades over r = 82 → 102 m (grid boundary is never closer
//     than 110 − 8 = 102 m, so the fade always lands on geometry).
//
// Fragment (world space, deterministic, no textures, strict GLSL ES 1.00)
//   ① puddle mask    — value-noise basins (elongated mid octave) + flatness
//                      bias, micro pools, damp shoreline ring.
//   ② rain rings     — three world-cell hash layers (1.4 / 2.15 / 3.3 m cells),
//                      each cell seeds one drop: primary ring + trailing inner
//                      ring + fresh-drop glint.
//   ②b landing sparkle — one world-cell hash layer (0.92 m, 0.31 s) of very
//                      brief 4-point star flashes at drop impact points.
//   ③ neon columns   — eight world anchors (spire / arcology / holotower /
//                      stadium / gate rune / banner / pyramid / dome) mirrored
//                      along the camera→anchor azimuth: narrow specular core +
//                      core halo + wide halo, windowed radial segments,
//                      Fresnel-weighted, puddles mirror / asphalt 10 % ghost.
//   ④ show pulse     — uShow / uShowPhase / uShowTint, zero at uShow = 0.
//                      Built for m5 night_show v2's call convention
//                      setShow(level, phase, program): level 0..1, phase =
//                      stage/4 in {0, .25, .5, .75} (any finite number wraps to
//                      [0,1)), program 0=A cyan / 1=B magenta /
//                      2=C white-hot (strings 'A'/'B'/'C' and [r,g,b]
//                      accepted too; omitted program keeps the current tint).
//   ⑤ wet asphalt    — low-frequency film + shoreline fringe + puddle sky glow.
//
// Visibility (env.state keys read: nightF, duskF, stormF, dayF — optional, 0)
//   level = max(nightF, duskF · 0.80) · (1 − 0.90 · dayF), hidden in daylight.
//   stormF: wet film ×(1 + 0.20·storm), reflections ×(1 − 0.30·storm), rings
//   ×(1 − 0.55·storm).  Camera === null keeps the last eye.
//
// Budget / contract
//   draws = 1, tris = 4 608 (≤ 5 000), 0 textures, 0 extra render targets.
//   additive, depthWrite=false, depthTest=true, fog=false, polygonOffset(-2,-2),
//   FrontSide (+Y winding), frustumCulled=false, renderOrder 2.
//   createWetGround(scene, opts) → { group, update, setPixelRatio, resize,
//     dispose, counts, tune, mesh, materials, uniforms, lights, setShow }.
//   tune = { wetness: 1, refl: 1, ripple: 1,                (R9 keys, clamp 0..4)
//            spread: 1, segment: 1, glint: 1, showGain: 1 } (R10 keys, see below)
//   setShow(level, phase, program?) — level 0..1, phase wrapped to [0,1),
//     program 0/1/2 or 'A'/'B'/'C' (or [r,g,b]) selects the show tint; omitted
//     program keeps the current one (default A cyan).  A finite state.show /
//     state.showPhase / state.showProgram on the state passed to update() overrides
//     for that frame only (non-sticky); m5 night_show calls setShow directly.
//   No Math.random, no Date: every pattern is a pure function of world position
//   and uTime; two builds with the same opts are bit-identical.
//
// Integration (main.js, coordinator):
//   import { createWetGround } from './fx/wet_ground.js';
//   wetGround = createWetGround(scene, { groundAt: surfaceAt, pixelRatio: renderer.getPixelRatio(),
//     tune: { wetness: 0.40, refl: 1.00, ripple: 0.50 } });
//   wetGround.update(dt, elapsed, camera, st);
//   wetGround.setShow(level, phase, program);   // after nightShow.update() (optional)
//   wetGround.setPixelRatio(renderer.getPixelRatio()); wetGround.resize(innerWidth, innerHeight);
//   wetGround.tune.wetness / .refl / .ripple / .spread / .segment / .glint / .showGain
// ─────────────────────────────────────────────────────────────────────────────

const TAU = Math.PI * 2;

// Fixed grid allocation. Quality tiers do not change it: one draw, 4 608 tris.
const GRID = 48;                    // cells per side (48 × 48)
const SIDE = GRID + 1;              // vertices per side (49 × 49 = 2 401)
const TRIS = GRID * GRID * 2;       // 4 608
const DEFAULT_RADIUS = 110;         // m — half extent of the warped square
const DEFAULT_OFFSET = 0.06;        // m — lifted off the terrain to clear z-fights
const DEFAULT_WARP = 1.7;           // exponent clustering cells around the camera
const RESAMPLE_DIST = 8;            // m — camera shift that re-seats the grid
const FADE_START = 82;              // m — shader radial fade (must end ≤ radius − 8)
const FADE_END = 102;               // m
const DEFAULT_SEED = 0x9e3779b9;
const MAX_LIGHTS = 8;

// Show programme tints (linear RGB): A cyan, B magenta, C white-hot.
export const WET_GROUND_SHOW_TINTS = Object.freeze([
  Object.freeze([0.18, 0.80, 1.00]),
  Object.freeze([1.00, 0.22, 0.68]),
  Object.freeze([1.00, 0.88, 0.72]),
]);

// Default world anchors of the eight neon columns, in metres (x = east, z =
// south, the megacity.js convention) and linear RGB.  Unchanged from R9.
export const WET_GROUND_LIGHTS = Object.freeze([
  Object.freeze({ name: 'spire',     x: -300, z: -700, color: [0.08, 0.78, 1.00], strength: 1.12, width: 0.015 }),
  Object.freeze({ name: 'arco_a1',   x:  720, z: -320, color: [0.06, 0.66, 1.00], strength: 0.60, width: 0.018 }),
  Object.freeze({ name: 'holotower', x:  321, z:  459, color: [1.00, 0.12, 0.58], strength: 0.80, width: 0.016 }),
  Object.freeze({ name: 'stadium',   x: -537, z: -310, color: [1.00, 0.12, 0.58], strength: 0.68, width: 0.017 }),
  Object.freeze({ name: 'gate',      x:  170, z:  520, color: [1.00, 0.50, 0.09], strength: 0.86, width: 0.016 }),
  Object.freeze({ name: 'banner',    x: -520, z:  330, color: [1.00, 0.44, 0.08], strength: 0.62, width: 0.017 }),
  Object.freeze({ name: 'pyramid',   x: -111, z:  630, color: [0.88, 0.93, 1.00], strength: 0.72, width: 0.017 }),
  Object.freeze({ name: 'dome',      x:  253, z: -780, color: [0.64, 0.84, 1.00], strength: 0.64, width: 0.019 }),
]);

export const WET_GROUND_BUDGET = Object.freeze({
  grid: GRID, verts: SIDE * SIDE, tris: TRIS, draws: 1, lights: MAX_LIGHTS, rippleLayers: 3,
  sparkleLayers: 1, textures: 0, maxTris: 5000,
});

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function num(v, d) { return typeof v === 'number' && Number.isFinite(v) ? v : d; }
function wrap01(v) { const f = v - Math.floor(v); return f < 0 ? 0 : f > 1 ? 1 : f; }

// Deterministic PRNG (mulberry32) — used only once at build time to derive the
// per-instance world-noise offset from opts.seed.  No runtime randomness.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function programIndex(program, fallback) {
  if (typeof program === 'string') {
    const c = program.toUpperCase();
    if (c === 'A' || c === 'CYAN' || c === '0') return 0;
    if (c === 'B' || c === 'MAGENTA' || c === '1') return 1;
    if (c === 'C' || c === 'WHITE' || c === '2') return 2;
    return fallback;
  }
  if (typeof program === 'number' && Number.isFinite(program)) {
    return ((Math.floor(program) % 3) + 3) % 3;
  }
  if (Array.isArray(program) && program.length >= 3) {
    // explicit colour array: nearest of the three programme tints
    const r = num(program[0], 0), g = num(program[1], 0), b = num(program[2], 0);
    let best = 0, bestD = 1e9;
    for (let i = 0; i < 3; i++) {
      const t = WET_GROUND_SHOW_TINTS[i];
      const d = (r - t[0]) * (r - t[0]) + (g - t[1]) * (g - t[1]) + (b - t[2]) * (b - t[2]);
      if (d < bestD) { bestD = d; best = i; }
    }
    return best;
  }
  return fallback;
}

// ── shaders (GLSL ES 1.00 only — three compiles them on WebGL2 through its
//    ES1 wrapper; verified with glslangValidator -S vert/frag) ────────────────

const WET_VERT = `
varying vec3 vWorld;
varying vec3 vNrm;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vNrm = mat3(modelMatrix) * normal;
  gl_Position = projectionMatrix * viewMatrix * wp;
}`;

const WET_FRAG = `
uniform float uTime;
uniform float uLevel;
uniform float uNight;
uniform float uDusk;
uniform float uStorm;
uniform float uDay;
uniform float uWetness;
uniform float uRefl;
uniform float uRipple;
uniform float uGain;
uniform float uSpread;
uniform float uSegment;
uniform float uGlint;
uniform float uShow;
uniform float uShowPhase;
uniform vec3 uShowTint;
uniform vec3 uCamPos;
uniform vec2 uSeed;
uniform vec3 uSkyCol;
uniform vec3 uDuskCol;
uniform vec4 uLightA[8];   // xy = world anchor (x, z), z = strength, w = angular half-width (rad)
uniform vec3 uLightC[8];   // linear RGB colour per column
varying vec3 vWorld;
varying vec3 vNrm;

float hash12(vec2 p){
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float vnoise(vec2 p){
  vec2 i = floor(p);
  vec2 f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  float a = hash12(i);
  float b = hash12(i + vec2(1.0, 0.0));
  float c = hash12(i + vec2(0.0, 1.0));
  float d = hash12(i + vec2(1.0, 1.0));
  return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}
// One world-cell layer of rain rings.  The origin jitters around the cell
// centre and the radius stays below 0.42 * cell, so a ring always closes well
// inside its own cell — no 3x3 neighbour search, no arc cut at the cell wall.
// R10: primary ring + trailing inner ring + fresh-drop impact glint.
float rippleLayer(vec2 p, float t, float cell, float rMin, float rMax, float cycle, float seed){
  vec2 q = p / cell;
  vec2 id = floor(q);
  vec2 f = fract(q) - 0.5;
  float h = hash12(id + vec2(seed, seed * 1.73 + 4.1));
  vec2 c = (vec2(fract(h * 13.37), fract(h * 7.91)) - 0.5) * 0.14;
  float d = length(f - c) * cell;
  float ph = fract(t / cycle + h);
  float rad = mix(rMin, rMax, ph);
  float wid = mix(0.050, 0.020, ph);
  float ring = 1.0 - smoothstep(0.0, wid, abs(d - rad));
  ring *= (1.0 - ph) * (1.0 - ph);
  ring *= smoothstep(0.0, 0.04, ph);
  float rad2 = rad * 0.58;
  float ring2 = 1.0 - smoothstep(0.0, wid * 0.72, abs(d - rad2));
  ring2 *= (1.0 - ph) * (1.0 - ph) * (1.0 - ph);
  ring2 *= smoothstep(0.05, 0.12, ph);
  float glint = exp(-d * d * 330.0) * (1.0 - smoothstep(0.0, 0.095, ph));
  return ring + 0.42 * ring2 + glint * 0.62;
}
// R10 raindrop landing sparkle: one jittered point per 0.92 m cell that flashes
// for the first ~50 ms of its 0.31 s cycle with a small 4-point star.
float sparkleLayer(vec2 p, float t, float cell, float cycle, float seed){
  vec2 q = p / cell;
  vec2 id = floor(q);
  vec2 f = fract(q) - 0.5;
  float h = hash12(id + vec2(seed, seed * 2.17 + 9.3));
  vec2 c = (vec2(fract(h * 17.13), fract(h * 9.37)) - 0.5) * 0.46;
  vec2 d2 = (f - c) * cell;
  float d = length(d2);
  float ph = fract(t / cycle + h * 11.7);
  float q1 = 1.0 - ph;
  float q2 = q1 * q1;
  float flash = q2 * q2 * q1 * smoothstep(0.0, 0.055, ph);
  float glow = exp(-d * d * 520.0);
  float lx = 1.0 - smoothstep(0.0, 0.024, abs(d2.y));
  float lz = 1.0 - smoothstep(0.0, 0.024, abs(d2.x));
  return glow * (0.55 + 0.85 * (lx + lz)) * flash;
}

void main(){
  vec3 P = vWorld;
  vec2 rel = P.xz - uCamPos.xz;
  float r = length(rel);
  float edge = 1.0 - smoothstep(82.0, 102.0, r);   // FADE_START / FADE_END (keep in sync with the JS constants)
  if (edge < 0.002) discard;

  vec3 toCam = uCamPos - P;
  float camDist = max(length(toCam), 0.001);
  vec3 V = toCam / camDist;
  vec3 N = normalize(vNrm);
  if (N.y < 0.0) N = -N;
  float up = clamp(N.y, 0.0, 1.0);
  float ndv = clamp(dot(N, V), 0.0, 1.0);
  float graze = 1.0 - ndv;
  float g2 = graze * graze;
  float fres = g2 * g2;                          // (1 - N·V)^4
  float fresR = 0.04 + 0.96 * fres;

  float storm = clamp(uStorm, 0.0, 1.0);
  float lvl = clamp(uLevel, 0.0, 1.0);
  float wetLvl = lvl * (1.0 + 0.20 * storm) * uWetness;
  float reflLvl = lvl * (1.0 - 0.30 * storm) * uRefl;
  float ripLvl = lvl * (1.0 - 0.55 * storm) * uRipple;
  float spreadW = clamp(uSpread, 0.2, 3.0);
  float segAmt = clamp(uSegment, 0.0, 2.0);
  float glintAmt = clamp(uGlint, 0.0, 3.0);

  vec2 p = P.xz + uSeed * 37.0;

  // ① puddle mask — elongated basins + micro pools + damp shoreline, flat-ground biased
  float f1 = vnoise(p * 0.043 + vec2(11.3, 4.7));
  float f2 = vnoise(vec2(p.x * 0.185, p.y * 0.118) + vec2(3.1, 27.4));
  float f3 = vnoise(p * 0.58 + vec2(17.9, 8.2));
  float pond = f1 * 0.56 + f2 * 0.30 + f3 * 0.14;
  float flatness = smoothstep(0.84, 0.992, up);
  float basin = smoothstep(0.455, 0.625, pond) * mix(0.30, 1.0, flatness);
  float micro = smoothstep(0.685, 0.800, f3) * flatness * 0.62;
  float puddle = max(basin, micro);
  float deep = max(smoothstep(0.53, 0.78, pond), smoothstep(0.77, 0.88, f3) * 0.55) * flatness;
  float damp = smoothstep(0.375, 0.455, pond) * (1.0 - smoothstep(0.455, 0.575, pond));
  float filmN = vnoise(p * 0.62 + vec2(5.2, 9.1)) * 0.62
              + vnoise(p * 1.85 + vec2(1.7, 6.4)) * 0.38;

  float t = uTime;

  // ② rain rings (fade out past 16–44 m where a 2–5 cm ring is sub-pixel)
  float rip = 0.0;
  float ripFade = (1.0 - smoothstep(16.0, 44.0, r)) * smoothstep(0.4, 1.8, r);
  if (ripFade > 0.003) {
    rip = rippleLayer(p, t, 1.40, 0.10, 0.50, 0.40, 3.10) * 0.85
        + rippleLayer(p, t, 2.15, 0.14, 0.68, 0.54, 17.70) * 0.95
        + rippleLayer(p, t, 3.30, 0.18, 0.75, 0.72, 41.30) * 0.80;
    rip *= ripFade;
  }
  // ②b raindrop landing sparkle (near field 1–26 m)
  float sparkFade = (1.0 - smoothstep(9.0, 26.0, r)) * smoothstep(0.3, 1.0, r);
  float spark = 0.0;
  if (sparkFade > 0.003) spark = sparkleLayer(p, t, 0.92, 0.31, 71.3) * sparkFade;
  vec3 rippleCol = vec3(0.46, 0.74, 1.00) * (rip * ripLvl * (0.30 + 0.70 * puddle) * 0.33);
  rippleCol += vec3(0.74, 0.88, 1.00) * (spark * ripLvl * glintAmt * (0.30 + 0.70 * puddle) * 0.70);

  // ③ neon columns mirrored along the camera → anchor azimuth
  vec2 dir = rel / max(r, 0.0001);
  float wob = (vnoise(p * 1.7 + vec2(3.7, t * 0.85)) - 0.5) * 0.020 + rip * 0.008;
  float radial = smoothstep(1.2, 10.0, r);
  vec3 refl = vec3(0.0);
  for (int i = 0; i < 8; i++) {
    vec4 A = uLightA[i];
    vec2 toL = A.xy - uCamPos.xz;
    vec2 ldir = toL / max(length(toL), 1.0);
    float front = smoothstep(0.02, 0.40, dot(dir, ldir));
    float th = dir.x * ldir.y - dir.y * ldir.x + wob;
    float x = th / max(A.w * 1.25 * spreadW, 0.004);
    float x2 = x * x;
    float core = exp(-x2);
    float halo = exp(-x2 * 0.11);
    float spec = core * core;
    float fi = float(i);
    float s1 = sin(r * 0.19 - t * 0.8 + fi * 1.7);
    float s2 = sin(r * 0.43 - t * 1.5 + fi * 2.6 + th * 26.0);
    float s3 = sin(r * 0.58 - t * 1.15 + fi * 2.1 + th * 5.0);
    float s4 = sin(r * 1.31 - t * 0.7 + fi * 2.7);
    float slow = 0.68 + 0.20 * s1 + 0.12 * s2;
    float win = smoothstep(-0.50, 0.30, s3 + 0.42 * s4);
    float seg = slow * (1.0 - 0.45 * min(segAmt, 1.0)) + 0.55 * segAmt * win;
    float sp = max(0.0, s3);
    float sparkN = sp * sp * sp;
    float prof = 0.50 * spec * (0.55 + 0.85 * sparkN) + 0.82 * core + 0.40 * halo;
    refl += uLightC[i] * (A.z * front * seg * prof);
  }
  float mirror = (0.10 + 0.90 * puddle) * (0.75 + 0.25 * deep);
  vec3 neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.56);

  // ④ show pulse (v2) — every term carries uShow, so uShow = 0 is the baseline
  float sh = clamp(uShow, 0.0, 1.0);
  float sph = clamp(uShowPhase, 0.0, 1.0);
  float waveD = fract(sph - r * 0.010) - 0.5;
  float sWave = exp(-waveD * waveD * 49.0);
  float sBeat = 0.5 + 0.5 * sin(sph * 12.5663706);
  float sBoost = 0.28 + 0.26 * sBeat + 0.55 * sWave;
  neon *= 1.0 + sh * sBoost;
  neon += uShowTint * (sh * (0.18 + 0.62 * sWave) * mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.16);

  // ⑤ wet asphalt film + puddle sky glow (+ damp shoreline fringe)
  float duskMix = clamp(uDusk * (1.0 - uNight), 0.0, 1.0);
  vec3 skyC = mix(uSkyCol, uDuskCol, duskMix);
  float sheen = (0.30 + 0.70 * filmN) * (0.55 + 0.45 * flatness) * (0.35 + 0.65 * fres);
  vec3 base = skyC * (sheen * wetLvl * (1.0 - 0.55 * clamp(uDay, 0.0, 1.0)) * (0.11 + 0.035 * damp));
  float dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65 + damp * 0.12) * (0.30 + 0.70 * fres);
  vec3 skyRefl = skyC * (dome * wetLvl * 0.42);

  vec3 col = (neon + rippleCol + base + skyRefl) * (edge * uGain);
  gl_FragColor = vec4(col, 1.0);
}`;

// ── public factory ──────────────────────────────────────────────────────────

export function createWetGround(scene, opts = {}) {
  const o = (opts && typeof opts === 'object') ? opts : {};
  const radius = clamp(num(o.radius, DEFAULT_RADIUS), 40, 200);
  const offset = num(o.offset, DEFAULT_OFFSET);
  const warp = clamp(num(o.warp, DEFAULT_WARP), 1.0, 2.6);
  const foundation = (typeof o.groundAt === 'function') ? o.groundAt : null;
  const seed = (num(o.seed, DEFAULT_SEED) >>> 0);

  // Deterministic per-instance noiseprint (offset only; world anchors stay fixed).
  const rnd = mulberry32(seed);
  const seedU = [rnd() * 2 - 1, rnd() * 2 - 1];

  // Normalise the light list to exactly MAX_LIGHTS uniform slots.
  let srcLights = WET_GROUND_LIGHTS;
  if (Array.isArray(o.lights) && o.lights.length > 0) srcLights = o.lights;
  const lightSlots = [];
  for (let i = 0; i < MAX_LIGHTS; i++) {
    const L = srcLights[i];
    if (!L) { lightSlots.push({ name: '', x: 0, z: -1, color: [0, 0, 0], strength: 0, width: 0.016 }); continue; }
    const c = Array.isArray(L.color) ? L.color : [L.color?.r ?? 0, L.color?.g ?? 0, L.color?.b ?? 0];
    lightSlots.push({
      name: String(L.name || `light_${i}`),
      x: num(L.x, 0),
      z: num(L.z, -1),
      color: [clamp01(num(c[0], 0)), clamp01(num(c[1], 0)), clamp01(num(c[2], 0))],
      strength: clamp(num(L.strength, 0.7), 0, 4),
      width: clamp(num(L.width, 0.016), 0.006, 0.08),
    });
  }
  const activeLights = lightSlots.reduce((n, L) => n + (L.strength > 0.0005 ? 1 : 0), 0);

  const uLightA = lightSlots.map(L => new THREE.Vector4(L.x, L.z, L.strength, L.width));
  const uLightC = lightSlots.map(L => new THREE.Color(L.color[0], L.color[1], L.color[2]));

  const uniforms = {
    uTime: { value: 0 },
    uLevel: { value: 0 },
    uNight: { value: 0 },
    uDusk: { value: 0 },
    uStorm: { value: 0 },
    uDay: { value: 0 },
    uWetness: { value: 1 },
    uRefl: { value: 1 },
    uRipple: { value: 1 },
    uGain: { value: clamp(num(o.gain, 1), 0, 4) },
    uSpread: { value: 1 },
    uSegment: { value: 1 },
    uGlint: { value: 1 },
    uShow: { value: 0 },
    uShowPhase: { value: 0 },
    uShowTint: { value: new THREE.Color(WET_GROUND_SHOW_TINTS[0][0], WET_GROUND_SHOW_TINTS[0][1], WET_GROUND_SHOW_TINTS[0][2]) },
    uCamPos: { value: new THREE.Vector3(0, 8, 0) },
    uSeed: { value: new THREE.Vector2(seedU[0], seedU[1]) },
    // Night sky film / dusk rose sky film (linear RGB, kept dim on purpose).
    uSkyCol: { value: new THREE.Color(0.060, 0.120, 0.300) },
    uDuskCol: { value: new THREE.Color(0.320, 0.095, 0.130) },
    uLightA: { value: uLightA },
    uLightC: { value: uLightC },
  };

  // ── geometry: warped 48 × 48 quad grid, world-space vertices ──────────────
  const count = SIDE * SIDE;
  const cellX = new Float32Array(SIDE);       // local offsets from grid centre
  for (let i = 0; i < SIDE; i++) {
    const u = (i / GRID) * 2 - 1;
    cellX[i] = Math.sign(u) * Math.pow(Math.abs(u), warp) * radius;
  }
  const positions = new Float32Array(count * 3);
  const normals = new Float32Array(count * 3);
  const heights = new Float32Array(count);
  const indices = new Uint16Array(GRID * GRID * 6);
  {
    let o6 = 0;
    for (let j = 0; j < GRID; j++) {
      for (let i = 0; i < GRID; i++) {
        const a = j * SIDE + i;
        const b = a + 1;
        const d = a + SIDE;
        const c = d + 1;
        // +Y winding: (a, d, c) and (a, c, b) (checked in selftest for all 4 608 tris)
        indices[o6++] = a; indices[o6++] = d; indices[o6++] = c;
        indices[o6++] = a; indices[o6++] = c; indices[o6++] = b;
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  const posAttr = new THREE.BufferAttribute(positions, 3);
  const nrmAttr = new THREE.BufferAttribute(normals, 3);
  posAttr.setUsage(THREE.DynamicDrawUsage);
  nrmAttr.setUsage(THREE.DynamicDrawUsage);
  geometry.setAttribute('position', posAttr);
  geometry.setAttribute('normal', nrmAttr);
  geometry.setIndex(new THREE.BufferAttribute(indices, 1));
  geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), radius * 1.5);

  let gridCx = 0;
  let gridCz = 0;
  let resamples = 0;

  function sampleGround(x, z) {
    if (!foundation) return 0;
    let h;
    try { h = foundation(x, z); } catch (e) { return 0; }
    return (typeof h === 'number' && Number.isFinite(h)) ? h : 0;
  }

  // Re-seat the grid around (cx, cz): one groundAt probe per vertex, normals
  // from the sampled lattice.  Writes into the existing typed arrays only.
  function resample(cx, cz) {
    for (let j = 0; j < SIDE; j++) {
      const z = cz + cellX[j];
      for (let i = 0; i < SIDE; i++) {
        const x = cx + cellX[i];
        const k = j * SIDE + i;
        const h = sampleGround(x, z) + offset;
        heights[k] = h;
        const p3 = k * 3;
        positions[p3] = x;
        positions[p3 + 1] = h;
        positions[p3 + 2] = z;
      }
    }
    for (let j = 0; j < SIDE; j++) {
      const j0 = j > 0 ? j - 1 : j;
      const j1 = j < GRID ? j + 1 : j;
      const dz = cellX[j1] - cellX[j0];
      for (let i = 0; i < SIDE; i++) {
        const i0 = i > 0 ? i - 1 : i;
        const i1 = i < GRID ? i + 1 : i;
        const dx = cellX[i1] - cellX[i0];
        const k = j * SIDE + i;
        const hx = heights[j * SIDE + i1] - heights[j * SIDE + i0];
        const hz = heights[j1 * SIDE + i] - heights[j0 * SIDE + i];
        // cross(tangentZ, tangentX) with tangentX=(dx,hx,0), tangentZ=(0,hz,dz)
        let nx = -dz * hx;
        let ny = dz * dx;
        let nz = -hz * dx;
        const inv = 1 / (Math.sqrt(nx * nx + ny * ny + nz * nz) || 1);
        const n3 = k * 3;
        normals[n3] = nx * inv;
        normals[n3 + 1] = ny * inv;
        normals[n3 + 2] = nz * inv;
      }
    }
    posAttr.needsUpdate = true;
    nrmAttr.needsUpdate = true;
    geometry.boundingSphere.center.set(cx, 0, cz);
    gridCx = cx;
    gridCz = cz;
    resamples++;
  }
  resample(0, 0);

  const material = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: WET_VERT,
    fragmentShader: WET_FRAG,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
    side: THREE.FrontSide,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });
  material.name = 'wet-ground';

  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'wet-ground-mesh';
  mesh.frustumCulled = false;
  mesh.matrixAutoUpdate = false;
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  mesh.renderOrder = Number.isFinite(o.renderOrder) ? o.renderOrder : 2;
  mesh.visible = false;

  const group = new THREE.Group();
  group.name = 'wet-ground';
  group.userData.rsbNoMerge = true;
  group.matrixAutoUpdate = false;
  group.add(mesh);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // Public live tuning trims: copied into uniforms every update().
  // R9 keys: wetness / refl / ripple (default 1, clamp 0..4).
  // R10 keys: spread (0.4..2.5 angular width), segment (0..2 windowed bands),
  //           glint (0..3 sparkle + specular), showGain (0..3 show pulse).
  const tune = {
    wetness: clamp(num(o.tune?.wetness, 1), 0, 4),
    refl: clamp(num(o.tune?.refl, 1), 0, 4),
    ripple: clamp(num(o.tune?.ripple, 1), 0, 4),
    spread: clamp(num(o.tune?.spread, 1), 0.4, 2.5),
    segment: clamp(num(o.tune?.segment, 1), 0, 2),
    glint: clamp(num(o.tune?.glint, 1), 0, 3),
    showGain: clamp(num(o.tune?.showGain, 1), 0, 3),
  };

  const camPos = new THREE.Vector3(0, 8, 0);
  let timeAcc = 0;
  let pixelRatio = (typeof o.pixelRatio === 'number' && Number.isFinite(o.pixelRatio) && o.pixelRatio > 0.01)
    ? o.pixelRatio
    : ((typeof window !== 'undefined' && Number.isFinite(window.devicePixelRatio) && window.devicePixelRatio > 0)
      ? window.devicePixelRatio : 1);
  let viewW = (typeof window !== 'undefined' && window.innerWidth > 0) ? window.innerWidth : 1280;
  let viewH = (typeof window !== 'undefined' && window.innerHeight > 0) ? window.innerHeight : 720;
  let disposed = false;

  // ── show state (v2) ────────────────────────────────────────────────────────
  // showLevel / showPhase / showProg are the setShow() source of truth; the
  // effective values written to uniforms are recomputed in update() so that a
  // finite state.show / state.showPhase / state.showProgram mirror overrides
  // for that frame only (non-sticky) while setShow() write-through still lands
  // immediately between updates.
  let showLevel = 0;        // 0..1 requested level (setShow)
  let showPhase = 0;        // wrapped 0..1
  let showProg = 0;         // 0 = A cyan, 1 = B magenta, 2 = C white-hot
  let effLevel = 0, effPhase = 0, effProg = 0;

  function applyShowUniforms() {
    const g = clamp(num(tune.showGain, 1), 0, 3);
    const eff = clamp01(effLevel * g);
    const t = WET_GROUND_SHOW_TINTS[effProg];
    uniforms.uShow.value = eff;
    uniforms.uShowPhase.value = effPhase;
    uniforms.uShowTint.value.setRGB(t[0], t[1], t[2]);
    counts.show = eff;
    counts.showPhase = effPhase;
  }

  // setShow(level, phase?, program?) — level 0..1, phase wrapped 0..1, program
  // optional (0/1/2 or 'A'/'B'/'C' or [r,g,b]; omitted keeps the current tint).
  function setShow(level, phase, program) {
    if (disposed) return;
    const lv = clamp01(num(level, 0));
    showLevel = lv;
    if (lv <= 0) showPhase = 0;
    else if (typeof phase === 'number' && Number.isFinite(phase)) showPhase = wrap01(phase);
    if (program !== undefined && program !== null) showProg = programIndex(program, showProg);
    effLevel = showLevel; effPhase = showPhase; effProg = showProg;
    applyShowUniforms();
  }

  const counts = {
    grid: GRID,
    verts: count,
    tris: TRIS,
    draws: 1,
    activeDraws: 0,
    maxDraws: 1,
    maxTris: TRIS,
    radius,
    lights: activeLights,
    ripples: 3,
    sparkles: 1,
    resamples: 0,
    pixelRatio,
    level: 0,
    refl: 0,
    ripple: 0,
    wet: 0,
    visible: false,
    spread: 1,
    segment: 1,
    glint: 1,
    show: 0,
    showPhase: 0,
  };

  function setPixelRatio(pr) {
    if (typeof pr === 'number' && Number.isFinite(pr) && pr > 0.01) {
      pixelRatio = pr;
      counts.pixelRatio = pixelRatio;
    }
    return pixelRatio;
  }

  function resize(w, h) {
    if (typeof w === 'number' && Number.isFinite(w) && w > 0) viewW = w;
    if (typeof h === 'number' && Number.isFinite(h) && h > 0) viewH = h;
    return { width: viewW, height: viewH };
  }

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const dtc = Number.isFinite(dt) ? clamp(dt, 0, 0.25) : 0;
    let t;
    if (Number.isFinite(elapsed)) { t = elapsed; timeAcc = elapsed; }
    else { timeAcc += dtc; t = timeAcc; }

    // Camera is optional: with null the last eye — and the last grid seat — is kept.
    if (camera && camera.position) {
      const cx = camera.position.x;
      const cy = camera.position.y;
      const cz = camera.position.z;
      if (Number.isFinite(cx) && Number.isFinite(cy) && Number.isFinite(cz)) {
        camPos.set(cx, cy, cz);
        const dx = cx - gridCx;
        const dz = cz - gridCz;
        if (dx * dx + dz * dz > RESAMPLE_DIST * RESAMPLE_DIST) {
          resample(cx, cz);
        }
      }
    }

    let night = 0, dusk = 0, storm = 0, day = 0;
    if (state) {
      night = clamp01(num(state.nightF, 0));
      dusk = clamp01(num(state.duskF, 0));
      storm = clamp01(num(state.stormF, 0));
      day = clamp01(num(state.dayF, 0));
    }

    // v2 show mirror: finite state.show / state.showPhase / state.showProgram
    // overrides the setShow() values for this frame only (non-sticky).
    effLevel = showLevel; effPhase = showPhase; effProg = showProg;
    if (state) {
      const stShow = num(state.show, NaN);
      if (Number.isFinite(stShow)) {
        effLevel = clamp01(stShow);
        if (Number.isFinite(state.showPhase)) effPhase = wrap01(state.showPhase);
        if (state.showProgram !== undefined && state.showProgram !== null) {
          effProg = programIndex(state.showProgram, effProg);
        }
      }
    }

    // R9 visibility: night / dusk only, hidden in daylight, storm trims as above.
    const level = clamp01(Math.max(night, dusk * 0.80) * (1 - 0.90 * day));
    const wet = clamp(num(tune.wetness, 1), 0, 4);
    const refl = clamp(num(tune.refl, 1), 0, 4);
    const ripple = clamp(num(tune.ripple, 1), 0, 4);
    const spread = clamp(num(tune.spread, 1), 0.4, 2.5);
    const segment = clamp(num(tune.segment, 1), 0, 2);
    const glint = clamp(num(tune.glint, 1), 0, 3);

    uniforms.uTime.value = t;
    uniforms.uCamPos.value.copy(camPos);
    uniforms.uLevel.value = level;
    uniforms.uNight.value = night;
    uniforms.uDusk.value = dusk;
    uniforms.uStorm.value = storm;
    uniforms.uDay.value = day;
    uniforms.uWetness.value = wet;
    uniforms.uRefl.value = refl;
    uniforms.uRipple.value = ripple;
    uniforms.uSpread.value = spread;
    uniforms.uSegment.value = segment;
    uniforms.uGlint.value = glint;
    applyShowUniforms();

    const on = level > 0.004;
    mesh.visible = on;
    counts.level = level;
    counts.wet = level * (1 + 0.20 * storm) * wet;
    counts.refl = level * (1 - 0.30 * storm) * refl;
    counts.ripple = level * (1 - 0.55 * storm) * ripple;
    counts.spread = spread;
    counts.segment = segment;
    counts.glint = glint;
    counts.activeDraws = on ? 1 : 0;
    counts.resamples = resamples;
    counts.pixelRatio = pixelRatio;
    counts.visible = on;
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (group.parent) group.parent.remove(group);
    group.remove(mesh);
    geometry.dispose();
    material.dispose();
    if (typeof group.clear === 'function') group.clear();
    counts.activeDraws = 0;
    counts.visible = false;
    mesh.visible = false;
  }

  return {
    group,
    update,
    setShow,
    setPixelRatio,
    resize,
    dispose,
    counts,
    tune,
    mesh,
    materials: { wet: material },
    uniforms,
    lights: lightSlots,
  };
}

export default createWetGround;
