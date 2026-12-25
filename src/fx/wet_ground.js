import * as THREE from 'three';

// ─────────────────────────────────────────────────────────────────────────────
// wet_ground.js — RED STARBASE round 9 ("Rain Night · Neon Reflections · Sky Show")
//
// One camera-following sheet of rain-soaked ground, drawn in a single additive
// ShaderMaterial over a 48 × 48 quad grid (49 × 49 = 2 401 vertices, 4 608 tris).
// It is the ground half of the round-9 rain night: the weather module owns the
// falling drops and their splash points, this module owns the water that has
// already landed — the film on the asphalt, the puddles, the rings the next
// drop stamps into them, and the neon columns mirrored down the street.
//
// Geometry
//   * A square grid of 48 × 48 cells in warped parameter space: x = sign(u) ·
//     |u|^1.7 · 110 m, clustered around the camera (≈0.5 m step at the eye,
//     ≈3.9 m at the rim) so the relief is sampled where the viewer can see it.
//   * Every vertex sits at y = opts.groundAt(x, z) + 0.06 (groundAt optional,
//     defaults to 0; a throw or a non-finite return falls back to 0 per vertex).
//     Normals are derived from the sampled height lattice itself (no extra
//     groundAt probes).  When the camera has moved more than 8 m from the grid
//     centre the 2 401 heights are resampled in place — update() never allocates.
//   * The visible disc fades out over r = 82 → 102 m.  Because the grid is
//     only re-centred past 8 m, its boundary is never closer than 110 − 8 =
//     102 m, so the fade always lands on geometry and the edge is never seen.
//
// Fragment (world space, deterministic, no textures, strict GLSL ES 1.00)
//   ① puddle mask    — three octaves of value noise on world xz (≈23 m / 6 m /
//                      1.7 m) biased toward flat ground (vNrm.y), split into a
//                      visible puddle body and a deeper mirror core.
//   ② rain rings     — three world-cell hash layers (1.4 / 2.15 / 3.3 m cells);
//                      each cell seeds a drop whose ring expands 0.10 → 0.50 m
//                      (etc.) over 0.40–0.72 s from uTime, with a fresh-drop
//                      glint at burst.  Rings always close inside their own
//                      cell, so there is no neighbour search and no clipped arc.
//   ③ neon columns   — eight world anchors (spire / arcology / holotower /
//                      stadium / gate rune / banner / pyramid / dome), each a
//                      light pillar whose mirror image stretches along the
//                      camera→anchor azimuth on the ground plane, as a vertical
//                      blurred band: narrow angular core + wide halo, broken
//                      into travelling segments along the radial distance and
//                      bent by a slow noise wobble.  Fresnel (Schlick-like,
//                      (1−N·V)^4) boosts the grazing far end; puddles are the
//                      strong mirror, wet asphalt keeps a faint 10 % ghost.
//   ④ wet asphalt    — low-frequency film noise catching the night (or dusk)
//                      sky colour + a puddle sky reflection, both fresnel
//                      weighted.  Deliberately restrained: the round-9 brief is
//                      a dark rain night, not a lit floor.
//
// Visibility
//   state (env.state) keys read: nightF, duskF, stormF, dayF (all optional,
//   default 0).  level = max(nightF, duskF · 0.80) · (1 − 0.90 · dayF), so the
//   layer is hidden in daylight.  stormF thins the rings (×1 − 0.55·storm — the
//   rain itself is halved in a dust storm), damps the reflections ×1 − 0.30
//   and fattens the wet film ×1 + 0.20.  Camera === null keeps the last eye.
//
// Budget / contract
//   draws = 1, tris = 4 608 (≤ 5 000), 0 textures, 0 extra render targets.
//   additive, depthWrite=false, depthTest=true, fog=false, polygonOffset(-2,-2),
//   FrontSide (+Y winding), frustumCulled=false, renderOrder 2.
//   createWetGround(scene, opts) → { group, update(dt, elapsed, camera, state),
//     setPixelRatio(pr), resize(w, h), dispose(), counts, tune, materials,
//     uniforms, mesh }.
//   tune = { wetness: 1, refl: 1, ripple: 1 } — live multipliers copied into
//   uWetness / uRefl / uRipple every update (clamped 0..4, non-finite → 1).
//   No Math.random, no Date: every pattern is a pure function of world position
//   and uTime; two builds with the same opts are bit-identical.
//
// Integration (main.js, coordinator):
//   import { createWetGround } from './fx/wet_ground.js';
//   wetGround = createWetGround(scene, { groundAt: surfaceAt, pixelRatio: renderer.getPixelRatio() });
//   wetGround.update(dt, elapsed, camera, st);      // next to neonWeather.update(...)
//   wetGround.setPixelRatio(renderer.getPixelRatio()); wetGround.resize(innerWidth, innerHeight);
//   wetGround.tune.wetness / .refl / .ripple         // live trims (m14 sweep)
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

// Default world anchors of the eight neon columns, in metres (x = east, z =
// south, the megacity.js convention) and linear RGB.  They sit on the round-8
// megastructure layout so a reflection always points at the thing it mirrors:
//   spire / ascension halo  (-300, -700)   cyan     strongest: 1 080 m hologram + 1 700 m pillar
//   arcology A1             ( 720, -320)   cyan
//   holotower               ( 321,  459)   magenta  r 560 @ 55°
//   stadium                 (-537, -310)   magenta  r 620 @ 210°
//   gate rune               ( 170,  520)   amber    halo over the gate
//   banner / arcology B     (-520,  330)   amber    150 × 380 m banner hologram
//   pyramid                 (-111,  630)   white    r 640 @ 100°
//   dome                    ( 253, -780)   white-violet
// The list is fixed data: overriding opts.lights replaces it (1..8 entries,
// padded with zero-strength slots; positions are world xz anchors, not angles).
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
  textures: 0, maxTris: 5000,
});

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function num(v, d) { return typeof v === 'number' && Number.isFinite(v) ? v : d; }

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
float rippleLayer(vec2 p, float t, float cell, float rMin, float rMax, float cycle, float seed){
  vec2 q = p / cell;
  vec2 id = floor(q);
  vec2 f = fract(q) - 0.5;
  float h = hash12(id + vec2(seed, seed * 1.73 + 4.1));
  vec2 c = (vec2(fract(h * 13.37), fract(h * 7.91)) - 0.5) * 0.14;
  float d = length(f - c) * cell;
  float ph = fract(t / cycle + h);
  float rad = mix(rMin, rMax, ph);
  float wid = mix(0.055, 0.022, ph);
  float ring = 1.0 - smoothstep(0.0, wid, abs(d - rad));
  ring *= (1.0 - ph) * (1.0 - ph);
  ring *= smoothstep(0.0, 0.04, ph);
  float glint = exp(-d * d * 420.0) * (1.0 - smoothstep(0.0, 0.09, ph));
  return ring + glint * 0.55;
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

  vec2 p = P.xz + uSeed * 37.0;

  // ① puddle mask — broad basins + mid breakup + fine shoreline, biased to flat ground
  float f1 = vnoise(p * 0.043 + vec2(11.3, 4.7));
  float f2 = vnoise(p * 0.155 + vec2(3.1, 27.4));
  float f3 = vnoise(p * 0.58 + vec2(17.9, 8.2));
  float pond = f1 * 0.56 + f2 * 0.30 + f3 * 0.14;
  float flatness = smoothstep(0.84, 0.992, up);
  float puddle = smoothstep(0.455, 0.625, pond) * mix(0.30, 1.0, flatness);
  float deep = smoothstep(0.53, 0.78, pond) * flatness;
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
  vec3 rippleCol = vec3(0.46, 0.74, 1.00) * (rip * ripLvl * (0.30 + 0.70 * puddle) * 0.30);

  // ③ neon columns mirrored along the camera → anchor azimuth
  vec2 dir = rel / max(r, 0.0001);
  float wob = (vnoise(p * 1.7 + vec2(3.7, t * 0.85)) - 0.5) * 0.020;
  float radial = smoothstep(1.2, 10.0, r);
  vec3 refl = vec3(0.0);
  for (int i = 0; i < 8; i++) {
    vec4 A = uLightA[i];
    vec2 toL = A.xy - uCamPos.xz;
    vec2 ldir = toL / max(length(toL), 1.0);
    float front = smoothstep(0.02, 0.40, dot(dir, ldir));
    float th = dir.x * ldir.y - dir.y * ldir.x + wob;
    float x = th / max(A.w, 0.004);
    float x2 = x * x;
    float core = exp(-x2);
    float halo = exp(-x2 * 0.16);
    float seg = 0.68 + 0.20 * sin(r * 0.19 - t * 0.8 + float(i) * 1.7)
                     + 0.12 * sin(r * 0.43 - t * 1.5 + float(i) * 2.6 + th * 26.0);
    refl += uLightC[i] * (A.z * front * seg * (core + 0.30 * halo));
  }
  float mirror = (0.10 + 0.90 * puddle) * (0.75 + 0.25 * deep);
  vec3 neon = refl * (mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.50);

  // ④ wet asphalt film + puddle sky glow
  float duskMix = clamp(uDusk * (1.0 - uNight), 0.0, 1.0);
  vec3 skyC = mix(uSkyCol, uDuskCol, duskMix);
  float sheen = (0.30 + 0.70 * filmN) * (0.55 + 0.45 * flatness) * (0.35 + 0.65 * fres);
  vec3 base = skyC * (sheen * wetLvl * (1.0 - 0.55 * clamp(uDay, 0.0, 1.0)) * 0.11);
  float dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65) * (0.30 + 0.70 * fres);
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
  const tune = {
    wetness: clamp(num(o.tune?.wetness, 1), 0, 4),
    refl: clamp(num(o.tune?.refl, 1), 0, 4),
    ripple: clamp(num(o.tune?.ripple, 1), 0, 4),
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
    resamples: 0,
    pixelRatio,
    level: 0,
    refl: 0,
    ripple: 0,
    wet: 0,
    visible: false,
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

    // R9 visibility: night / dusk only, hidden in daylight, storm trims as above.
    const level = clamp01(Math.max(night, dusk * 0.80) * (1 - 0.90 * day));
    const wet = clamp(num(tune.wetness, 1), 0, 4);
    const refl = clamp(num(tune.refl, 1), 0, 4);
    const ripple = clamp(num(tune.ripple, 1), 0, 4);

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

    const on = level > 0.004;
    mesh.visible = on;
    counts.level = level;
    counts.wet = level * (1 + 0.20 * storm) * wet;
    counts.refl = level * (1 - 0.30 * storm) * refl;
    counts.ripple = level * (1 - 0.55 * storm) * ripple;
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
