import * as THREE from 'three';

// ─────────────────────────────────────────────────────────────────────────────
// thunder_lightning.js — RED STARBASE round 11 (visible lightning, v3)
//
// Deterministic thunderstorm lightning rig. Three meshes at most, zero textures,
// zero allocations inside update():
//
//   • bolt  — ONE merged additive ribbon mesh carrying 3–5 camera-facing jagged
//             lightning ribbons (R9 far channel shape kept for the far kind).
//             Rebuilt from a seeded PRNG at every CG strike. Placement bands:
//               far   (R9)   r 900–1500 m, top y 840–900, bottom y 250–330
//               near  (v3)   r 130–220 m from the eye, foot just under the
//                            terrain (default -20), top frameTop + 2.5–4.0°.
//             R10 placed the near band at r 500–900 m: the real-device bolt
//             audit showed that band lands behind the rimwall (r 418–464 m,
//             top y 188 m) from start/hub/chase and behind the outpost stations
//             (r 188.5 m, 7.7–29.5 m tall) from the four site views, so the R10
//             bolt shot (peak flash 0.787) was ~1 luma over the night frame.
//             v3 keeps the near channel INSIDE the rimwall and inside the
//             megacity ring from every standard photo/chase camera (corridor
//             audit, audits/visibility_audit.json):
//               start/hub/chase_start/chase_hub  ~98 % visible in-frame
//               site_n/site_s/site_e/site_w      76–100 % visible in-frame
//             Site views look outward past an outpost station that fills the
//             centre of the sky band; the v3 bearing rule places the channel on
//             the open side of the station (+/-26–28 deg, side derived from the
//             camera lateral offset from the origin radial line).
//             opts.placement='r10' (or legacy:true) restores the R10 500–900 m
//             band + 340–420 m sheet bit-for-bit (selftest legacy checks).
//
//   • sheet — near-field cloud flash (sheet lightning), ONE draw, static
//             vertex grid whose vertex shader maps (u,v) to a cylindrical band
//             of radius 190–240 m (R10: 340–420 m) around cameraPosition at a
//             fixed elevation band derived from the live camera pitch + fov:
//               centre  = pitch + 0.36·vfov   (photo: +9.3°)
//               half    = 0.105·vfov         (photo: ±5.8° → 3.5°..15.1°)
//             v3 radius sits in front of the rimwall from every standard view
//             (in-frame visibility 99–100 % centre / 39–93 % site views with the
//             real outpost-station silhouettes included; R10: 0–72 %).
//             The fragment shader draws a procedural cloud field (2-octave value
//             noise + veins), gated by uPulse (0..1) and a fast return-stroke
//             core flare uHit (new, 0 in timing='r10'). Timing is per kind:
//               near : main 0 s τ48ms · rebound 46 ms · second stroke 175 ms
//                      (synced to the R9 0.18 s second flash) · 330 ms · 450 ms
//               sheet: 4-stroke cloud flicker 0 / 90 / 210 / 400 ms
//               far  : 3 soft strokes 0 / 160 / 360 ms
//             All envelopes are closed-form and die before the 0.72 s window.
//
//   • glow  — R9 fallback low-sky canopy glow (64 tris, 1 draw). Only drawn
//             when opts.sky.mat.uniforms.uFlash is absent; when sky v3/v4 is
//             wired, thunder writes uFlash instead and this mesh stays hidden.
//
// Flash: R9 double stroke — main flash 0.12 s (τ 0.05 s, 12 ms attack), then a
// second stroke 0.18 s later (amplitude 0.78, τ 0.09 s); total ≈0.72 s; always
// clamped to [0, 1]. Bit-identical to R9/R10 (drives sky uFlash / env.flash /
// post lightning glare / audio). v3 only refines the *visual* strength of the
// channel: uBoost = tune.nearGain (default 1.15) for near CG, uHalo multiplies
// the ribbon halo, sheet uAmp = sheetBrightness × kindAmp × tune.sheetGain.
//
// Schedule (deterministic, PRNG seeded, no RNG or wall-clock calls; unchanged):
//   clear night: 12–26 s between strikes; storm (stormF > 0.4): 4–9 s.
//   Only while nightF > 0.25; output gated by smoothstep(0.25, 0.45, nightF).
//   clear: 32 % sheet-only · 46 % near CG + sheet · 22 % far CG + sheet
//   storm: 18 % sheet-only · 62 % near CG + sheet · 20 % far CG + sheet
//   trigger(strength, kind?) fires immediately; kind defaults to 'near'.
//
// Contract (R9/R10 strict superset):
//   createThunder(scene, opts) -> { group, update(dt, elapsed, camera, state),
//     setPixelRatio, resize, dispose, counts, flash, trigger, materials, uniforms,
//     config, tune }
//   `scene`, `camera`, `state`, `opts.env` and `opts.sky` are all optional.
//   update() reads state.nightF / state.duskF / state.stormF / state.dayF.
//
// Budgets (hard): draws ≤ 3 (bolt + sheet + fallback glow; 2 with sky wired),
//   tris ≤ 1,664 (bolt ≤ 320 + sheet 1,280 + glow 64), 0 textures.
//   v3 keeps the R10 buffers untouched (no extra draws/tris).
// ─────────────────────────────────────────────────────────────────────────────

const TAU = Math.PI * 2;
const DEFAULT_SEED = 0x52A3D19E;

// Fixed GPU allocations (independent of runtime).
const MAX_RIBBONS = 5;
const MAX_SEG = 32;
const MAX_PTS = MAX_SEG + 1;
const MAX_VERTS = MAX_RIBBONS * MAX_PTS * 2;   // 330
const MAX_TRIS = MAX_RIBBONS * MAX_SEG * 2;    // 320

// Fallback low-sky canopy glow: inward cylinder band r=1700 m, y=100..1000 m.
const GLOW_RADIUS = 1700;
const GLOW_HEIGHT = 900;
const GLOW_Y = 550;
const GLOW_RADIAL = 32;
const GLOW_TRIS = GLOW_RADIAL * 2;             // 64

// Near-field cloud flash: static (u,v) grid mapped to a cylindrical band in the
// vertex shader. 64 azimuth × 10 elevation cells = 1,280 tris / 715 verts.
const SHEET_AZ = 64;
const SHEET_EL = 10;
const SHEET_VERTS = (SHEET_AZ + 1) * (SHEET_EL + 1);   // 715
const SHEET_TRIS = SHEET_AZ * SHEET_EL * 2;            // 1,280

// Strike envelope — double stroke (R9, unchanged).
const T_SECOND = 0.18;
const MAIN_TIME = 0.12;
const MAIN_TAU = MAIN_TIME / 2.4;              // 0.05 s
const SEC_AMP = 0.78;
const SEC_TAU = 0.09;
const ATTACK = 0.012;
const STRIKE_END = 0.72;

// Sheet flicker envelope — four strokes inside the same 0.72 s active window.
// Main stroke + two rebounds + a late glow, each exponential with a 12 ms attack.
const SHEET_ATTACK = 0.012;
const SHEET_S0_AT = 0.00, SHEET_S0_AMP = 1.00, SHEET_S0_TAU = 0.055;
const SHEET_S1_AT = 0.09, SHEET_S1_AMP = 0.62, SHEET_S1_TAU = 0.040;
const SHEET_S2_AT = 0.20, SHEET_S2_AMP = 0.88, SHEET_S2_TAU = 0.050;
const SHEET_S3_AT = 0.38, SHEET_S3_AMP = 0.50, SHEET_S3_TAU = 0.065;

// Sky placement — far band (R9 exact, metres).
const R_MIN = 900, R_SPAN = 600;               // 900–1500 m from the camera
const TOP_MIN = 840, TOP_SPAN = 60;            // 840–900 m
const BOT_MIN = 250, BOT_SPAN = 80;            // 250–330 m
const AZ_SPREAD = 0.60;                        // default ±34°; refined from camera projection
const AZ_SPREAD_MIN = 0.25, AZ_SPREAD_MAX = 0.75;
const SEG_MAIN = 32, SEG_FORK = 16, SEG_SUB = 8;

// Near band (v2): r 500–900 m, bottom near the terrain, top above the frame top.
const NEAR_R_MIN = 500, NEAR_R_SPAN = 400;     // 500–900 m (near-weighted: 500 + 400·u³)
const NEAR_DRIFT = 0.07;                       // horizontal drift fraction of r
const NEAR_TOP_MARGIN = 0.10;                  // top elevation = frameTop + 6–12°
const NEAR_TOP_MARGIN_SPAN = 0.10;
const NEAR_TOP_MIN_ELEV = 0.34;                // rad, ~19.5° floor for the bolt top
const NEAR_TOP_MAX_ELEV = 0.86;                // rad, ~49°
const NEAR_TOP_MAX_Y = 640;                    // m cap
const NEAR_SPAN_MIN = 180;                     // m minimum channel length
const NEAR_WIDTH_MUL = 1.15;                   // slightly bolder than the far ribbon
const DEFAULT_GROUND_Y = -17;                  // terrain mean at r 500–900 m (heightAt audit)

// Sheet placement (v2).
const SHEET_R_MIN = 340, SHEET_R_SPAN = 80;    // 340–420 m (in front of the rimwall/ring)
const SHEET_AZ_MIN = 0.30, SHEET_AZ_SPAN = 0.06;   // half-width 17.2°–20.6°
const SHEET_ELEV_BIAS = 0.36;                  // centre elevation = pitch + 0.36·vfov
const SHEET_ELEV_HALF = 0.105;                 // half-height = 0.105·vfov
const SHEET_ELEV_MIN_LO = 0.012;               // rad above the horizon
const SHEET_ELEV_TOP_GAP = 0.03;               // keep the band 3 %·vfov under the frame top
const SHEET_ELEV_MIN_SPAN = 0.10;              // rad minimum visible band height
const SHEET_BEARING_JITTER = 0.05;             // rad
const SHEET_AMP_SHEET = 1.00;                  // per-kind brightness scale
const SHEET_AMP_NEAR = 0.88;
const SHEET_AMP_FAR = 0.62;
// Default frame guess (photo orbit): pitch −10.5°, vfov 55.05°.
const DEFAULT_FRAME_PITCH = -0.183;
const DEFAULT_FRAME_VFOV = 0.9608;

// ── v3 near-field band (inside the rimwall 418–464 m and skyring-ringed basin) ──
const V3_NEAR_R_MIN = 130, V3_NEAR_R_SPAN = 90;    // 130–220 m from the eye
const V3_NEAR_GROUND_Y = -20;                      // terrain datum at r 130–220 (heightAt audit)
const V3_NEAR_BOT_UNDER = 0.5, V3_NEAR_BOT_SPAN = 2.5;   // foot 0.5–3.0 m under the surface
const V3_NEAR_TOP_MARGIN = 0.020, V3_NEAR_TOP_MARGIN_SPAN = 0.020;  // frameTop + 1.15–2.3°
const V3_NEAR_MIN_SPAN = 20;                       // m minimum channel length
const V3_NEAR_REACH_FRAC = 0.16;                   // fork lateral reach cap = 0.16·r
const V3_SHEET_R_MIN = 190, V3_SHEET_R_SPAN = 50;  // sheet band 190–240 m
const V3_AZ_SPREAD_FRAC = 0.55;                    // centre views: ±0.55·half-hfov
const V3_CENTER_SHEET_AZ = 0.30;                   // centre sheet centre spread (rad)
const V3_SITE_RADIAL = 100;                        // camera radial > 100 m + looking outward
const V3_SITE_OUT_DOT = 0.5;                       //   → outpost-station "site" view
const V3_SITE_AZ = 0.457, V3_SITE_AZ_SPAN = 0.035; // 26.2–28.2° open-side bolt aim (rad)
const V3_SITE_SHEET_AZ = 0.36, V3_SITE_SHEET_AZ_SPAN = 0.10;  // 20.6–26.4° sheet centre
// v3 per-kind sheet amplitudes (× sheetBrightness × tune.sheetGain)
const V3_AMP_SHEET = 1.00;
const V3_AMP_NEAR = 0.94;
const V3_AMP_FAR = 0.60;
// v3 sheet flicker tables: [at seconds, amplitude, tau seconds]; attack = tune.sheetAttack.
// Near: main return stroke + 46 ms rebound + second stroke at 175 ms (synced with the R9
// 0.18 s second flash) + 330 ms + 450 ms tail; dies before the 0.72 s window.
const SHEET_V3_NEAR = [[0.000, 1.00, 0.048], [0.046, 0.42, 0.030], [0.175, 0.92, 0.050],
  [0.330, 0.40, 0.060], [0.450, 0.18, 0.042]];
const SHEET_V3_SHEET = [[0.000, 1.00, 0.055], [0.090, 0.60, 0.040], [0.210, 0.86, 0.050],
  [0.400, 0.45, 0.055]];
const SHEET_V3_FAR = [[0.000, 1.00, 0.065], [0.160, 0.62, 0.060], [0.360, 0.34, 0.060]];
// v3 fast core-flare envelope (uHit): main 0 s τ35 ms, echo 60 ms, second stroke 176 ms τ45 ms.
const HIT_ECHO_AT = 0.060, HIT_SECOND_AT = 0.176;
const HIT_MAIN_TAU = 0.035, HIT_ECHO_TAU = 0.030, HIT_SECOND_TAU = 0.045;
const V3_HIT_SHEET = 0.65, V3_HIT_NEAR = 1.00, V3_HIT_FAR = 0.35;
const DEFAULT_FRAME_HALF_H = Math.atan((16 / 9) * Math.tan(DEFAULT_FRAME_VFOV / 2));

// Strike kinds.
const KIND_SHEET = 0;
const KIND_NEAR = 1;
const KIND_FAR = 2;

// Schedule.
const CLEAR_MIN = 12, CLEAR_SPAN = 14;         // 12–26 s
const STORM_MIN = 4, STORM_SPAN = 5;           // 4–9 s
const STORM_THRESH = 0.4;
const NIGHT_MIN = 0.25;
const NIGHT_FULL = 0.45;

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function num(v, d) { return typeof v === 'number' && Number.isFinite(v) ? v : d; }
function sstep(a, b, x) {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
}

// Deterministic PRNG (mulberry32). Three independent streams: schedule, strike
// geometry and strike kind, so a state change that re-draws an interval never
// shifts the shape/kind of the next strike.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function parseKind(kind, sheetOn, nearOn) {
  if (typeof kind === 'string') {
    if (kind === 'sheet') return KIND_SHEET;
    if (kind === 'near') return nearOn ? KIND_NEAR : KIND_FAR;
    if (kind === 'far') return KIND_FAR;
  } else if (typeof kind === 'number' && Number.isFinite(kind)) {
    const k = Math.round(kind);
    if (k === KIND_SHEET && sheetOn) return KIND_SHEET;
    if (k === KIND_NEAR && nearOn) return KIND_NEAR;
    if (k === KIND_FAR) return KIND_FAR;
  }
  return nearOn ? KIND_NEAR : KIND_FAR;
}

// ── shaders (GLSL ES 1.00 only: float literals carry a dot, no int/float
//    mixing, no arrays, no loops; three compiles them through its ES1 path) ──

const BOLT_VS = /* glsl */`
attribute vec3 aTangent;
attribute float aSide;
attribute vec4 aParam;
uniform float uFlash;
uniform float uTime;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  vec3 wp = position;
  vec3 toCam = cameraPosition - wp;
  vec3 side = cross(aTangent, toCam);
  float sl = length(side);
  side = sl > 0.0001 ? side / sl : vec3(1.0, 0.0, 0.0);
  float along = aParam.y;
  float taper = mix(0.62, 1.12, smoothstep(0.0, 0.10, along)) * (1.0 - 0.58 * smoothstep(0.72, 1.0, along));
  float wob = 1.0 + 0.10 * sin(uTime * 73.0 + along * 41.0 + aParam.w * 7.0);
  float w = aParam.x * taper * wob;
  wp += side * (aSide * w);
  vAcross = aSide;
  vAlong = along;
  vBright = aParam.z;
  vKind = aParam.w;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}
`;

const BOLT_FS = /* glsl */`
precision highp float;
uniform float uFlash;
uniform float uBoost;
uniform float uHalo;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  if (uFlash <= 0.002) discard;
  float ax = abs(vAcross);
  float core = exp(-ax * ax * 30.0);
  float halo = exp(-ax * ax * 4.5);
  float ends = smoothstep(0.0, 0.035, vAlong) * (1.0 - smoothstep(0.90, 1.0, vAlong));
  vec3 violet = vec3(0.46, 0.22, 1.0);
  vec3 cyan = vec3(0.62, 0.88, 1.0);
  vec3 white = vec3(1.0, 1.0, 1.0);
  vec3 col = mix(violet, cyan, clamp(core * 1.15 + (1.0 - vKind) * 0.20, 0.0, 1.0));
  col = mix(col, white, core * core * 0.75);
  float amp = (core * 1.45 + halo * 0.42 * uHalo) * vBright * ends * uFlash * uBoost;
  gl_FragColor = vec4(col * amp, 1.0);
}
`;

// Sheet lightning: the vertex shader owns the whole placement. position.xy is
// the (u,v) grid coordinate; the band is rebuilt every frame from cameraPosition
// so it always faces the eye and keeps its angular size. Zero CPU writes.
const SHEET_VS = /* glsl */`
uniform float uBearing;
uniform float uAzHalf;
uniform float uElevLo;
uniform float uElevHi;
uniform float uRadius;
varying vec2 vSheet;
varying vec3 vWorld;
void main(){
  vSheet = position.xy;
  float az = uBearing + (position.x * 2.0 - 1.0) * uAzHalf;
  float el = mix(uElevLo, uElevHi, position.y);
  float ce = cos(el);
  vec3 dir = vec3(cos(az) * ce, sin(el), sin(az) * ce);
  vec3 wp = cameraPosition + dir * uRadius;
  vWorld = wp;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}
`;

const SHEET_FS = /* glsl */`
precision highp float;
uniform float uPulse;
uniform float uTime;
uniform float uAmp;
uniform float uSeed;
uniform float uHit;
varying vec2 vSheet;
varying vec3 vWorld;

float hash21(vec2 p){
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float vnoise(vec2 p){
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float fbm2(vec2 p){
  return vnoise(p) * 0.62 + vnoise(p * 2.13 + vec2(7.7, 3.1)) * 0.38;
}
void main(){
  if (uPulse <= 0.002) discard;
  vec2 q = vSheet * 2.0 - 1.0;
  float rad = sqrt(q.x * q.x + q.y * q.y * 1.25);
  float mask = 1.0 - smoothstep(0.50, 1.0, rad);
  mask = mask * mask * (3.0 - 2.0 * mask);
  float edge = smoothstep(0.0, 0.08, vSheet.x) * (1.0 - smoothstep(0.92, 1.0, vSheet.x))
             * smoothstep(0.0, 0.10, vSheet.y) * (1.0 - smoothstep(0.90, 1.0, vSheet.y));
  vec2 p = vec2(vSheet.x * 4.6 + uSeed * 3.1 + uTime * 0.085,
                vSheet.y * 2.4 - uSeed * 1.7 - uTime * 0.040);
  float warp = fbm2(p * 1.35 + vec2(3.7, uTime * 0.05));
  float n = fbm2(p + vec2(warp * 0.9, warp * 0.35));
  float vein = smoothstep(0.52, 0.88, n);
  float vein2 = smoothstep(0.44, 0.80, fbm2(p * 2.1 + vec2(11.3, 5.9)));
  float core = exp(-(q.x * q.x * 1.4 + q.y * q.y * 2.2));
  float body = 0.26 + 0.74 * n * n;
  float a = mask * edge * (body * 0.55 + vein * 0.70 + vein2 * 0.22) * (0.52 + 0.48 * core);
  vec3 col = mix(vec3(0.40, 0.52, 0.94), vec3(0.80, 0.90, 1.0), clamp(vein * 0.9 + core * 0.35, 0.0, 1.0));
  col = mix(col, vec3(0.70, 0.56, 1.0), (1.0 - mask) * 0.30 + 0.10 * (1.0 - n));
  float flare = core * core * uHit * uAmp * 0.36;
  gl_FragColor = vec4(col * (a * uPulse * uAmp * 0.55 + flare), 1.0);
}
`;

const GLOW_VS = /* glsl */`
varying vec3 vWorld;
varying float vH;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vH = clamp((position.y - 100.0) / 900.0, 0.0, 1.0);
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const GLOW_FS = /* glsl */`
precision highp float;
uniform float uFlash;
uniform vec2 uAz;
varying vec3 vWorld;
varying float vH;
void main(){
  if (uFlash <= 0.002) discard;
  vec3 d = vWorld - cameraPosition;
  vec2 dir = normalize(d.xz + vec2(0.0001, 0.0));
  float azF = 0.30 + 0.70 * smoothstep(-0.4, 0.95, dot(dir, uAz));
  float band = smoothstep(0.0, 0.10, vH) * (1.0 - smoothstep(0.22, 0.92, vH));
  vec3 col = mix(vec3(0.32, 0.36, 0.85), vec3(0.74, 0.88, 1.0), band);
  float a = band * azF * uFlash * 0.62;
  gl_FragColor = vec4(col * a, 1.0);
}
`;

// ── public factory ──────────────────────────────────────────────────────────

export function createThunder(scene, opts = {}) {
  const seed = (num(opts.seed, DEFAULT_SEED) >>> 0);
  const schedRand = mulberry32((seed ^ 0xA5A5A5A5) >>> 0);
  const strikeRand = mulberry32((seed ^ 0x5A5A5A5A) >>> 0);
  const kindRand = mulberry32((seed ^ 0xC3C3C3C3) >>> 0);
  const widthScale = clamp(num(opts.widthScale, 1), 0.25, 2.5);
  const brightScale = clamp(num(opts.brightness, 1), 0.25, 2.5);
  const sheetBright = clamp(num(opts.sheetBrightness, 1), 0.25, 2.5);
  const auto = opts.auto !== false;
  const glowEnabled = opts.glow !== false;
  const sheetEnabled = opts.sheet !== false;
  const nearEnabled = opts.nearBolts !== false;
  const groundFn = (typeof opts.groundAt === 'function') ? opts.groundAt : null;
  const groundYOpt = (typeof opts.groundY === 'number' && Number.isFinite(opts.groundY)) ? opts.groundY : null;

  // v3 modes (defaults: v3 placement + v3 sheet timing; `legacy:true` = R10 exact).
  const legacyOpt = opts.legacy === true || opts.legacy === 'r10' || opts.mode === 'r10';
  const placementR10 = opts.placement === 'r10' || legacyOpt;
  const timingR10 = opts.timing === 'r10' || legacyOpt;
  // near / sheet bands (numeric pair overrides allowed for probes and tuning).
  let nearBandMin = placementR10 ? NEAR_R_MIN : V3_NEAR_R_MIN;
  let nearBandMax = placementR10 ? NEAR_R_MIN + NEAR_R_SPAN : V3_NEAR_R_MIN + V3_NEAR_R_SPAN;
  if (Array.isArray(opts.nearBand) && opts.nearBand.length === 2
    && Number.isFinite(opts.nearBand[0]) && Number.isFinite(opts.nearBand[1])
    && opts.nearBand[0] >= 4 && opts.nearBand[1] > opts.nearBand[0]) {
    nearBandMin = opts.nearBand[0];
    nearBandMax = opts.nearBand[1];
  }
  let sheetBandMin = placementR10 ? SHEET_R_MIN : V3_SHEET_R_MIN;
  let sheetBandMax = placementR10 ? SHEET_R_MIN + SHEET_R_SPAN : V3_SHEET_R_MIN + V3_SHEET_R_SPAN;
  if (Array.isArray(opts.sheetBand) && opts.sheetBand.length === 2
    && Number.isFinite(opts.sheetBand[0]) && Number.isFinite(opts.sheetBand[1])
    && opts.sheetBand[0] >= 4 && opts.sheetBand[1] > opts.sheetBand[0]) {
    sheetBandMin = opts.sheetBand[0];
    sheetBandMax = opts.sheetBand[1];
  }
  // Live-adjustable v3 tune knobs (plain object, clamped every update; NaN falls back).
  const tune = {
    nearGain: timingR10 ? 1 : 1.15,
    sheetGain: timingR10 ? 1 : 1.05,
    sheetAttack: timingR10 ? SHEET_ATTACK : 0.010,
    aimSpread: placementR10 ? 1 : V3_AZ_SPREAD_FRAC,
    siteAz: V3_SITE_AZ,
    boltHalo: 1,
  };
  if (opts.tune && typeof opts.tune === 'object') {
    if (typeof opts.tune.nearGain === 'number' && Number.isFinite(opts.tune.nearGain)) tune.nearGain = opts.tune.nearGain;
    if (typeof opts.tune.sheetGain === 'number' && Number.isFinite(opts.tune.sheetGain)) tune.sheetGain = opts.tune.sheetGain;
    if (typeof opts.tune.sheetAttack === 'number' && Number.isFinite(opts.tune.sheetAttack)) tune.sheetAttack = opts.tune.sheetAttack;
    if (typeof opts.tune.aimSpread === 'number' && Number.isFinite(opts.tune.aimSpread)) tune.aimSpread = opts.tune.aimSpread;
    if (typeof opts.tune.siteAz === 'number' && Number.isFinite(opts.tune.siteAz)) tune.siteAz = opts.tune.siteAz;
    if (typeof opts.tune.boltHalo === 'number' && Number.isFinite(opts.tune.boltHalo)) tune.boltHalo = opts.tune.boltHalo;
  }

  const group = new THREE.Group();
  group.name = 'thunder-lightning';
  group.userData.rsbNoMerge = true;
  group.matrixAutoUpdate = false;

  // ── bolt: one merged ribbon mesh ──────────────────────────────────────────
  const posArr = new Float32Array(MAX_VERTS * 3);
  const tanArr = new Float32Array(MAX_VERTS * 3);
  const sideArr = new Float32Array(MAX_VERTS);
  const parArr = new Float32Array(MAX_VERTS * 4);
  const idxArr = new Uint16Array(MAX_TRIS * 3);

  const boltGeom = new THREE.BufferGeometry();
  const posAttr = new THREE.BufferAttribute(posArr, 3);
  const tanAttr = new THREE.BufferAttribute(tanArr, 3);
  const sideAttr = new THREE.BufferAttribute(sideArr, 1);
  const parAttr = new THREE.BufferAttribute(parArr, 4);
  const idxAttr = new THREE.BufferAttribute(idxArr, 1);
  posAttr.setUsage(THREE.DynamicDrawUsage);
  tanAttr.setUsage(THREE.DynamicDrawUsage);
  sideAttr.setUsage(THREE.DynamicDrawUsage);
  parAttr.setUsage(THREE.DynamicDrawUsage);
  idxAttr.setUsage(THREE.DynamicDrawUsage);
  boltGeom.setAttribute('position', posAttr);
  boltGeom.setAttribute('aTangent', tanAttr);
  boltGeom.setAttribute('aSide', sideAttr);
  boltGeom.setAttribute('aParam', parAttr);
  boltGeom.setIndex(idxAttr);
  boltGeom.setDrawRange(0, 0);

  const boltUniforms = {
    uFlash: { value: 0 },
    uTime: { value: 0 },
    uBoost: { value: 1 },
    uHalo: { value: 1 },
  };
  const boltMat = new THREE.ShaderMaterial({
    uniforms: boltUniforms,
    vertexShader: BOLT_VS,
    fragmentShader: BOLT_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
    side: THREE.DoubleSide,
  });
  const boltMesh = new THREE.Mesh(boltGeom, boltMat);
  boltMesh.name = 'thunder-bolt';
  boltMesh.frustumCulled = false;
  boltMesh.castShadow = false;
  boltMesh.receiveShadow = false;
  boltMesh.matrixAutoUpdate = false;
  boltMesh.visible = false;
  boltMesh.renderOrder = 20;

  // ── sheet: near-field cloud flash (1 draw, static grid, shader-placed) ────
  let sheetGeom = null;
  let sheetMat = null;
  let sheetMesh = null;
  let sheetUniforms = null;
  if (sheetEnabled) {
    const sPos = new Float32Array(SHEET_VERTS * 3);
    const sIdx = new Uint16Array(SHEET_TRIS * 3);
    let sp = 0;
    for (let j = 0; j <= SHEET_EL; j++) {
      for (let i = 0; i <= SHEET_AZ; i++) {
        sPos[sp++] = i / SHEET_AZ;
        sPos[sp++] = j / SHEET_EL;
        sPos[sp++] = 0;
      }
    }
    let si = 0;
    for (let j = 0; j < SHEET_EL; j++) {
      for (let i = 0; i < SHEET_AZ; i++) {
        const a = j * (SHEET_AZ + 1) + i;
        const b = a + 1;
        const c = a + SHEET_AZ + 1;
        const d = c + 1;
        sIdx[si++] = a; sIdx[si++] = c; sIdx[si++] = b;
        sIdx[si++] = b; sIdx[si++] = c; sIdx[si++] = d;
      }
    }
    sheetGeom = new THREE.BufferGeometry();
    sheetGeom.setAttribute('position', new THREE.BufferAttribute(sPos, 3));
    sheetGeom.setIndex(new THREE.BufferAttribute(sIdx, 1));
    sheetUniforms = {
      uPulse: { value: 0 },
      uTime: { value: 0 },
      uBearing: { value: 0 },
      uAzHalf: { value: SHEET_AZ_MIN },
      uElevLo: { value: 0.06 },
      uElevHi: { value: 0.26 },
      uRadius: { value: sheetBandMin },
      uAmp: { value: 1 },
      uSeed: { value: 0 },
      uHit: { value: 0 },
    };
    sheetMat = new THREE.ShaderMaterial({
      uniforms: sheetUniforms,
      vertexShader: SHEET_VS,
      fragmentShader: SHEET_FS,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      fog: false,
      side: THREE.DoubleSide,
    });
    sheetMesh = new THREE.Mesh(sheetGeom, sheetMat);
    sheetMesh.name = 'thunder-sheet';
    sheetMesh.frustumCulled = false;
    sheetMesh.castShadow = false;
    sheetMesh.receiveShadow = false;
    sheetMesh.matrixAutoUpdate = false;
    sheetMesh.visible = false;
    sheetMesh.renderOrder = 18;
  }

  // ── fallback low-sky canopy glow (1 draw, hidden when sky uFlash exists) ──
  let glowGeom = null;
  let glowMat = null;
  let glowMesh = null;
  let glowUniforms = null;
  if (glowEnabled) {
    glowGeom = new THREE.CylinderGeometry(GLOW_RADIUS, GLOW_RADIUS, GLOW_HEIGHT, GLOW_RADIAL, 1, true);
    glowGeom.translate(0, GLOW_Y, 0);
    glowUniforms = {
      uFlash: { value: 0 },
      uAz: { value: new THREE.Vector2(0, 1) },
    };
    glowMat = new THREE.ShaderMaterial({
      uniforms: glowUniforms,
      vertexShader: GLOW_VS,
      fragmentShader: GLOW_FS,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      fog: false,
      side: THREE.BackSide,
    });
    glowMesh = new THREE.Mesh(glowGeom, glowMat);
    glowMesh.name = 'thunder-glow';
    glowMesh.frustumCulled = false;
    glowMesh.castShadow = false;
    glowMesh.receiveShadow = false;
    glowMesh.visible = false;
    glowMesh.renderOrder = 19;
  }

  group.add(boltMesh);
  if (sheetMesh) group.add(sheetMesh);
  if (glowMesh) group.add(glowMesh);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── state ─────────────────────────────────────────────────────────────────
  const env = opts.env || null;
  let skyFlash = null;
  if (opts.sky && opts.sky.mat && opts.sky.mat.uniforms && opts.sky.mat.uniforms.uFlash) {
    skyFlash = opts.sky.mat.uniforms.uFlash;
  }

  const camPos = new THREE.Vector3(0, 20, 0);
  const _fwd = new THREE.Vector3(0, 0, -1);
  let fwdX = 0;
  let fwdZ = -1;
  let azSpread = AZ_SPREAD;
  let framePitch = DEFAULT_FRAME_PITCH;
  let frameVfov = DEFAULT_FRAME_VFOV;
  let frameHalfH = DEFAULT_FRAME_HALF_H;

  let timeAcc = 0;
  let lastT = 0;
  let pixelRatio = (typeof opts.pixelRatio === 'number' && Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0.1)
    ? opts.pixelRatio
    : ((typeof window !== 'undefined' && Number.isFinite(window.devicePixelRatio) && window.devicePixelRatio > 0)
      ? window.devicePixelRatio : 1);
  let viewW = (typeof window !== 'undefined' && window.innerWidth > 0) ? window.innerWidth : 1280;
  let viewH = (typeof window !== 'undefined' && window.innerHeight > 0) ? window.innerHeight : 720;

  let disposed = false;
  let active = false;
  let strikeT = 0;
  let strikeAmp = 1;
  let gateOpen = false;
  let mode = 0;                 // 0 clear night cadence, 1 storm cadence
  let nextAt = 0;
  let lastKind = KIND_NEAR;

  // Scratch buffers for the polyline builder (never reallocated).
  const scratchA = new Float32Array(MAX_PTS * 3);
  const scratchB = new Float32Array(MAX_PTS * 3);
  const scratchC = new Float32Array(MAX_PTS * 3);

  // Running strike build outputs (avoid object churn).
  let vCount = 0;
  let iCount = 0;
  let segTotal = 0;
  let ribbonCount = 0;
  let floorY = 250;

  const counts = {
    // R9 keys (all present, all finite numbers)
    ribbons: 0,
    maxRibbons: MAX_RIBBONS,
    verts: 0,
    maxVerts: MAX_VERTS,
    boltTris: 0,
    maxBoltTris: MAX_TRIS,
    glowTris: glowEnabled ? GLOW_TRIS : 0,
    tris: 0,
    maxTris: MAX_TRIS + (sheetEnabled ? SHEET_TRIS : 0) + (glowEnabled ? GLOW_TRIS : 0),
    draws: 1 + (sheetEnabled ? 1 : 0) + (glowEnabled ? 1 : 0),
    activeDraws: 0,
    maxDraws: 1 + (sheetEnabled ? 1 : 0) + (glowEnabled ? 1 : 0),
    strikes: 0,
    flash: 0,
    nightF: 0,
    stormF: 0,
    schedule: 0,
    nextIn: 0,
    skyFlash: 0,
    glow: glowEnabled ? 1 : 0,
    lastRadius: 0,
    lastTopY: 0,
    lastBottomY: 0,
    lastAzimuth: 0,
    // v2 keys
    sheetTris: sheetEnabled ? SHEET_TRIS : 0,
    maxSheetTris: sheetEnabled ? SHEET_TRIS : 0,
    sheetVerts: sheetEnabled ? SHEET_VERTS : 0,
    sheetOn: 0,
    sheetPulse: 0,
    sheetRadius: 0,
    sheetAzimuth: 0,
    sheetElevLo: 0,
    sheetElevHi: 0,
    sheetKindAmp: 0,
    lastKind: KIND_NEAR,
    boltRadius: 0,
    boltTopY: 0,
    boltBottomY: 0,
    boltAzimuth: 0,
    sheetStrikes: 0,
    nearStrikes: 0,
    farStrikes: 0,
    framePitch: 0,
    frameVfov: 0,
    // v3 keys
    placementR10: placementR10 ? 1 : 0,
    timingR10: timingR10 ? 1 : 0,
    nearBandMin,
    nearBandMax,
    sheetBandMin,
    sheetBandMax,
    nearGroundY: V3_NEAR_GROUND_Y,
    nearAzOffset: 0,
    nearSiteSide: 0,
    nearTopElev: 0,
    nearBottomElev: 0,
    nearMainInFrame: 0,
    sheetAzOffset: 0,
    nearGainNow: timingR10 ? 1 : 1.15,
    sheetGainNow: timingR10 ? 1 : 1.05,
    sheetAttackNow: timingR10 ? SHEET_ATTACK : 0.010,
    aimSpreadNow: placementR10 ? 1 : V3_AZ_SPREAD_FRAC,
    siteAzNow: V3_SITE_AZ,
    boltHaloNow: 1,
  };

  // ── build helpers (closure scope: no per-call allocations) ────────────────

  // Midpoint-displacement polyline into `out` (n is a power of two, n+1 points).
  function genPolyline(out, n, ax, ay, az, bx, by, bz, amp) {
    out[0] = ax; out[1] = ay; out[2] = az;
    const e = n * 3;
    out[e] = bx; out[e + 1] = by; out[e + 2] = bz;
    const ux = bx - ax;
    const uz = bz - az;
    let ul = Math.sqrt(ux * ux + uz * uz);
    if (ul < 0.001) ul = 1;
    const perpX = -uz / ul;
    const perpZ = ux / ul;
    let step = n;
    let a = amp;
    while (step > 1) {
      const half = step >> 1;
      for (let i = half; i < n; i += step) {
        const l = (i - half) * 3;
        const r = (i + half) * 3;
        const m = i * 3;
        const d1 = (strikeRand() * 2 - 1) * a;
        const d2 = (strikeRand() * 2 - 1) * a * 0.28;
        out[m] = (out[l] + out[r]) * 0.5 + perpX * d1;
        out[m + 1] = (out[l + 1] + out[r + 1]) * 0.5 + d2;
        out[m + 2] = (out[l + 2] + out[r + 2]) * 0.5 + perpZ * d1;
      }
      step = half;
      a *= 0.56;
    }
  }

  // Emit one ribbon (2 vertex columns + quad strip indices) from a polyline.
  function emitRibbon(out, n, width, bright, kind) {
    const base = vCount;
    for (let i = 0; i <= n; i++) {
      const o = i * 3;
      const x = out[o];
      const y = out[o + 1];
      const z = out[o + 2];
      const i0 = i > 0 ? i - 1 : i;
      const i1 = i < n ? i + 1 : i;
      let tx = out[i1 * 3] - out[i0 * 3];
      let ty = out[i1 * 3 + 1] - out[i0 * 3 + 1];
      let tz = out[i1 * 3 + 2] - out[i0 * 3 + 2];
      const tl = Math.sqrt(tx * tx + ty * ty + tz * tz);
      if (tl > 0.000001) { tx /= tl; ty /= tl; tz /= tl; } else { tx = 0; ty = -1; tz = 0; }
      const along = i / n;
      for (let s = 0; s < 2; s++) {
        const vi = vCount++;
        const v3 = vi * 3;
        const v4 = vi * 4;
        posArr[v3] = x; posArr[v3 + 1] = y; posArr[v3 + 2] = z;
        tanArr[v3] = tx; tanArr[v3 + 1] = ty; tanArr[v3 + 2] = tz;
        sideArr[vi] = s === 0 ? -1 : 1;
        parArr[v4] = width;
        parArr[v4 + 1] = along;
        parArr[v4 + 2] = bright;
        parArr[v4 + 3] = kind;
      }
    }
    for (let i = 0; i < n; i++) {
      const a = base + i * 2;
      const b = a + 1;
      const c = a + 2;
      const d = a + 3;
      idxArr[iCount++] = a;
      idxArr[iCount++] = c;
      idxArr[iCount++] = b;
      idxArr[iCount++] = b;
      idxArr[iCount++] = c;
      idxArr[iCount++] = d;
    }
    segTotal += n;
    ribbonCount++;
  }

  function drawInterval(m) {
    return m === 1 ? STORM_MIN + schedRand() * STORM_SPAN : CLEAR_MIN + schedRand() * CLEAR_SPAN;
  }

  // Deterministic kind draw from the independent kindRand stream.
  function drawKind() {
    if (!sheetEnabled) return KIND_FAR;          // exact R9 behaviour
    const u = kindRand();
    if (!nearEnabled) return u < 0.32 ? KIND_SHEET : KIND_FAR;
    if (mode === 1) {
      if (u < 0.18) return KIND_SHEET;
      return u < 0.80 ? KIND_NEAR : KIND_FAR;
    }
    if (u < 0.32) return KIND_SHEET;
    return u < 0.78 ? KIND_NEAR : KIND_FAR;
  }

  // Build 3–5 ribbons for a channel top→bottom using the current strikeRand
  // sequence. `floorY` clamps fork ends, `wMul` widens the stroke, `reachCap`
  // (v3 near only; 0 = R10 exact) caps the lateral fork reach at 0.16·r.
  function buildBolt(topX, topY, topZ, botX, botY, botZ, r, wMul, reachCap) {
    const spanY = topY - botY;
    const dropCap = Math.min(60, spanY * 0.42);
    const subDropCap = Math.min(30, spanY * 0.22);
    genPolyline(scratchA, SEG_MAIN, topX, topY, topZ, botX, botY, botZ, r * 0.052);
    const mainW = r * (0.011 + strikeRand() * 0.005) * widthScale * wMul;
    emitRibbon(scratchA, SEG_MAIN, mainW, brightScale, 0);

    const cux = botX - topX;
    const cuz = botZ - topZ;
    let cul = Math.sqrt(cux * cux + cuz * cuz);
    if (cul < 0.001) cul = 1;
    const cpx = -cuz / cul;
    const cpz = cux / cul;

    const forkCount = 2 + (strikeRand() < 0.55 ? 1 : 0);             // 2 or 3 forks
    const subCount = strikeRand() < 0.40 ? 1 : 0;                   // total 3..5 ribbons
    const subFork = subCount > 0 ? Math.floor(strikeRand() * forkCount) : -1;

    for (let f = 0; f < forkCount; f++) {
      let ai = Math.floor((0.12 + f * 0.15 + strikeRand() * 0.12) * SEG_MAIN);
      if (ai < 2) ai = 2;
      if (ai > SEG_MAIN - 3) ai = SEG_MAIN - 3;
      const ax = scratchA[ai * 3];
      const ay = scratchA[ai * 3 + 1];
      const az = scratchA[ai * 3 + 2];
      let hx = scratchA[(ai + 1) * 3] - scratchA[(ai - 1) * 3];
      let hz = scratchA[(ai + 1) * 3 + 2] - scratchA[(ai - 1) * 3 + 2];
      const hl0 = Math.sqrt(hx * hx + hz * hz);
      if (hl0 > 0.0001) { hx /= hl0; hz /= hl0; } else { hx = cpx; hz = cpz; }
      const ang = (strikeRand() < 0.5 ? -1 : 1) * (0.50 + strikeRand() * 0.75);
      const ca = Math.cos(ang);
      const sa = Math.sin(ang);
      const fdx = hx * ca - hz * sa;
      const fdz = hx * sa + hz * ca;
      const len = (0.30 + strikeRand() * 0.32) * spanY;
      let reach = len * (0.35 + strikeRand() * 0.45);
      if (reachCap > 0 && reach > reachCap) reach = reachCap;
      let ey = ay - len;
      if (ey < floorY) ey = floorY;
      if (ey > ay - dropCap) ey = ay - dropCap;
      const ex = ax + fdx * reach;
      const ez = az + fdz * reach;
      genPolyline(scratchB, SEG_FORK, ax, ay, az, ex, ey, ez, len * 0.07);
      const fw = r * (0.006 + strikeRand() * 0.003) * widthScale * wMul;
      const fb = (0.62 + strikeRand() * 0.20) * brightScale;
      emitRibbon(scratchB, SEG_FORK, fw, fb, 0.7);

      if (f === subFork) {
        let si = 3 + Math.floor(strikeRand() * 5);
        if (si > SEG_FORK - 2) si = SEG_FORK - 2;
        const sx = scratchB[si * 3];
        const sy = scratchB[si * 3 + 1];
        const sz = scratchB[si * 3 + 2];
        let gx = scratchB[(si + 1) * 3] - scratchB[(si - 1) * 3];
        let gz = scratchB[(si + 1) * 3 + 2] - scratchB[(si - 1) * 3 + 2];
        const gl0 = Math.sqrt(gx * gx + gz * gz);
        if (gl0 > 0.0001) { gx /= gl0; gz /= gl0; } else { gx = fdx; gz = fdz; }
        const ang2 = (strikeRand() < 0.5 ? -1 : 1) * (0.55 + strikeRand() * 0.60);
        const c2 = Math.cos(ang2);
        const s2 = Math.sin(ang2);
        const gdx = gx * c2 - gz * s2;
        const gdz = gx * s2 + gz * c2;
        const slen = len * 0.45;
        let sreach = slen * 0.45;
        if (reachCap > 0 && sreach > reachCap * 0.45) sreach = reachCap * 0.45;
        let sey = sy - slen;
        if (sey < floorY) sey = floorY;
        if (sey > sy - subDropCap) sey = sy - subDropCap;
        genPolyline(scratchC, SEG_SUB, sx, sy, sz, sx + gdx * sreach, sey, sz + gdz * sreach, slen * 0.07);
        const sw = r * (0.0045 + strikeRand() * 0.002) * widthScale * wMul;
        const sb2 = (0.50 + strikeRand() * 0.15) * brightScale;
        emitRibbon(scratchC, SEG_SUB, sw, sb2, 1.0);
      }
    }
  }

  // Place the near-field cloud-flash band from the live camera frame.
  function placeSheet(bearing) {
    if (!sheetEnabled) return;
    const sr = sheetBandMin + strikeRand() * (sheetBandMax - sheetBandMin);
    const azHalf = SHEET_AZ_MIN + strikeRand() * SHEET_AZ_SPAN;
    const topElev = framePitch + frameVfov * 0.5;
    const halfH = frameVfov * SHEET_ELEV_HALF;
    let cElev = framePitch + frameVfov * SHEET_ELEV_BIAS;
    if (cElev < SHEET_ELEV_MIN_LO + halfH) cElev = SHEET_ELEV_MIN_LO + halfH;
    let lo = cElev - halfH;
    let hi = cElev + halfH;
    if (lo < SHEET_ELEV_MIN_LO) { lo = SHEET_ELEV_MIN_LO; hi = lo + halfH * 2; }
    const hiMax = topElev - frameVfov * SHEET_ELEV_TOP_GAP;
    if (hi > hiMax) { hi = hiMax; }
    if (hi - lo < frameVfov * SHEET_ELEV_MIN_SPAN) {
      hi = lo + frameVfov * SHEET_ELEV_MIN_SPAN;
      if (hi > hiMax) hi = hiMax;
      if (hi - lo < 0.02) { lo = Math.max(0.006, hi - 0.06); if (lo >= hi) { lo = hi - 0.02; } }
    }
    if (hi < lo) { const tmp = lo; lo = hi; hi = tmp; }
    // Camera pitched below the horizon far enough that no sky is in frame:
    // park the band above the frame top so it is clipped away instead of
    // smearing a glow over the ground.
    if (topElev < 0.03) { lo = 0.06; hi = 0.14; }
    const bJit = (strikeRand() * 2 - 1) * SHEET_BEARING_JITTER;
    sheetUniforms.uBearing.value = bearing + bJit;
    sheetUniforms.uAzHalf.value = azHalf;
    sheetUniforms.uElevLo.value = lo;
    sheetUniforms.uElevHi.value = hi;
    sheetUniforms.uRadius.value = sr;
    sheetUniforms.uSeed.value = strikeRand();
    counts.sheetRadius = sr;
    counts.sheetAzimuth = bearing + bJit;
    counts.sheetElevLo = lo;
    counts.sheetElevHi = hi;
  }

  // Clamped live tune readers (zero allocation; NaN falls back to the mode default).
  function curNearGain() { return clamp(num(tune.nearGain, timingR10 ? 1 : 1.15), 0.2, 3); }
  function curSheetGain() { return clamp(num(tune.sheetGain, timingR10 ? 1 : 1.05), 0.1, 3); }
  function curSheetAttack() { return clamp(num(tune.sheetAttack, timingR10 ? SHEET_ATTACK : 0.010), 0.004, 0.06); }
  function curAimSpread() { return clamp(num(tune.aimSpread, placementR10 ? 1 : V3_AZ_SPREAD_FRAC), 0.15, 0.95); }
  function curSiteAz() { return clamp(num(tune.siteAz, V3_SITE_AZ), 0.15, 0.95); }
  function curBoltHalo() { return clamp(num(tune.boltHalo, 1), 0, 3); }

  // Fraction of the main-channel centre line (33 points of ribbon 0) inside the live
  // camera frame (camera yaw/pitch + projection-derived vfov/hfov).
  function mainChannelInFrame() {
    if (segTotal <= 0 || ribbonCount <= 0) return 0;
    const fl = Math.sqrt(fwdX * fwdX + fwdZ * fwdZ);
    const fx = fl > 1e-4 ? fwdX / fl : 0;
    const fz = fl > 1e-4 ? fwdZ / fl : -1;
    const cp = Math.cos(framePitch);
    const sp = Math.sin(framePitch);
    const tanV = Math.tan(frameVfov * 0.5);
    const tanH = Math.tan(frameHalfH);
    const fx3 = fx * cp, fy3 = sp, fz3 = fz * cp;
    let inside = 0;
    for (let i = 0; i <= SEG_MAIN; i++) {
      const o = i * 6;                       // vertex 2*i (column s=0), ribbon 0 base 0
      const dx = posArr[o] - camPos.x;
      const dy = posArr[o + 1] - camPos.y;
      const dz = posArr[o + 2] - camPos.z;
      const z = dx * fx3 + dy * fy3 + dz * fz3;
      if (z <= 0.01) continue;
      const nx = (dx * (-fz) + dz * fx) / z / tanH;
      const ny = (-dx * fx * sp + dy * cp - dz * fz * sp) / z / tanV;
      if (nx >= -1 && nx <= 1 && ny >= -1 && ny <= 1) inside++;
    }
    return inside / (SEG_MAIN + 1);
  }

  // Rebuild the geometry for one strike and arm the flash.
  function startStrike(amp, kind) {
    const camX = camPos.x;
    const camZ = camPos.z;
    const az0 = Math.atan2(fwdZ, fwdX);

    // v3 site-outward side hint: +1/-1 = open side of the outpost station, 0 = centre view.
    let side = 0;
    if (!placementR10) {
      const rc = Math.sqrt(camX * camX + camZ * camZ);
      if (rc > V3_SITE_RADIAL && (camX * fwdX + camZ * fwdZ) > V3_SITE_OUT_DOT * rc) {
        const fl = Math.sqrt(fwdX * fwdX + fwdZ * fwdZ);
        if (fl > 1e-4) {
          const rhx = -fwdZ / fl, rhz = fwdX / fl;
          const d = camX * rhx + camZ * rhz;
          side = d >= 0 ? -1 : 1;
        }
      }
    }

    let bearing, sheetBearing;
    if (placementR10) {
      // R10 exact: one spread draw, sheet shares the bolt bearing.
      bearing = az0 + (strikeRand() * 2 - 1) * azSpread;
      sheetBearing = bearing;
    } else if (side !== 0) {
      // Site views: aim the channel on the open side of the outpost station.
      bearing = az0 + side * (curSiteAz() + strikeRand() * V3_SITE_AZ_SPAN);
      sheetBearing = az0 + side * (V3_SITE_SHEET_AZ + strikeRand() * V3_SITE_SHEET_AZ_SPAN);
    } else {
      bearing = az0 + (strikeRand() * 2 - 1) * frameHalfH * curAimSpread();
      sheetBearing = az0 + (strikeRand() * 2 - 1) * V3_CENTER_SHEET_AZ;
    }
    const cb = Math.cos(bearing);
    const sb = Math.sin(bearing);

    // Cloud flash is part of every strike (drawn in every kind when enabled).
    if (sheetEnabled) placeSheet(sheetBearing);

    if (kind === KIND_SHEET && sheetEnabled) {
      vCount = 0;
      iCount = 0;
      segTotal = 0;
      ribbonCount = 0;
      boltGeom.setDrawRange(0, 0);
      counts.ribbons = 0;
      counts.verts = 0;
      counts.boltTris = 0;
      counts.boltRadius = 0;
      counts.boltTopY = 0;
      counts.boltBottomY = 0;
      counts.boltAzimuth = bearing;
      counts.lastRadius = counts.sheetRadius;
      counts.lastTopY = 0;
      counts.lastBottomY = 0;
      counts.lastAzimuth = bearing;
      counts.sheetKindAmp = timingR10 ? SHEET_AMP_SHEET : V3_AMP_SHEET;
      counts.sheetStrikes += 1;
      counts.nearMainInFrame = 0;
      counts.nearTopElev = 0;
      counts.nearBottomElev = 0;
    } else {
      let r, topX, topY, topZ, botX, botY, botZ, wMul, reachCap;
      if (kind === KIND_NEAR && nearEnabled) {
        if (placementR10) {
          // R10 exact near band (500–900 m, foot 1.5–8.5 m above the -17 datum).
          const uNear = strikeRand();
          r = NEAR_R_MIN + NEAR_R_SPAN * uNear * uNear * uNear;
          topX = camX + cb * r;
          topZ = camZ + sb * r;
          const drift = NEAR_DRIFT * r;
          botX = topX + (strikeRand() * 2 - 1) * drift;
          botZ = topZ + (strikeRand() * 2 - 1) * drift;
          let gy = DEFAULT_GROUND_Y;
          if (groundFn) {
            const g = groundFn(topX, topZ);
            if (typeof g === 'number' && Number.isFinite(g)) gy = g;
          } else if (groundYOpt !== null) gy = groundYOpt;
          botY = gy + 1.5 + strikeRand() * 7;
          const topElev = clamp((framePitch + frameVfov * 0.5) + NEAR_TOP_MARGIN + strikeRand() * NEAR_TOP_MARGIN_SPAN,
            NEAR_TOP_MIN_ELEV, NEAR_TOP_MAX_ELEV);
          topY = camPos.y + r * Math.tan(topElev);
          if (topY > NEAR_TOP_MAX_Y) topY = NEAR_TOP_MAX_Y;
          if (topY < botY + NEAR_SPAN_MIN) topY = botY + NEAR_SPAN_MIN;
          floorY = botY + (topY - botY) * 0.12;
          wMul = NEAR_WIDTH_MUL;
          reachCap = 0;
        } else {
          // v3 near band: r 130–220 m, foot just under the terrain, top frameTop + 2.5–4°.
          const uNear = strikeRand();
          r = nearBandMin + (nearBandMax - nearBandMin) * uNear * uNear;
          topX = camX + cb * r;
          topZ = camZ + sb * r;
          const drift = NEAR_DRIFT * r;
          botX = topX + (strikeRand() * 2 - 1) * drift;
          botZ = topZ + (strikeRand() * 2 - 1) * drift;
          let gy = V3_NEAR_GROUND_Y;
          if (groundFn) {
            const g = groundFn(topX, topZ);
            if (typeof g === 'number' && Number.isFinite(g)) gy = g;
          } else if (groundYOpt !== null) gy = groundYOpt;
          botY = gy - V3_NEAR_BOT_UNDER - strikeRand() * V3_NEAR_BOT_SPAN;
          const frameTop = framePitch + frameVfov * 0.5;
          const topElev = clamp(frameTop + V3_NEAR_TOP_MARGIN + strikeRand() * V3_NEAR_TOP_MARGIN_SPAN,
            Math.max(frameTop + 0.015, 0.12), NEAR_TOP_MAX_ELEV);
          topY = camPos.y + r * Math.tan(topElev);
          if (topY > NEAR_TOP_MAX_Y) topY = NEAR_TOP_MAX_Y;
          if (topY < botY + V3_NEAR_MIN_SPAN) topY = botY + V3_NEAR_MIN_SPAN;
          floorY = botY + (topY - botY) * 0.12;
          wMul = NEAR_WIDTH_MUL;
          reachCap = r * V3_NEAR_REACH_FRAC;
        }
        counts.nearStrikes += 1;
        counts.sheetKindAmp = timingR10 ? SHEET_AMP_NEAR : V3_AMP_NEAR;
      } else {
        // R9 far band — identical placement draws/order to Round 9.
        r = R_MIN + strikeRand() * R_SPAN;
        topX = camX + cb * r;
        topZ = camZ + sb * r;
        topY = TOP_MIN + strikeRand() * TOP_SPAN;
        botY = BOT_MIN + strikeRand() * BOT_SPAN;
        const drift = 0.085 * r;
        botX = topX + (strikeRand() * 2 - 1) * drift;
        botZ = topZ + (strikeRand() * 2 - 1) * drift;
        floorY = 250;
        wMul = 1;
        reachCap = 0;
        counts.farStrikes += 1;
        if (timingR10) counts.sheetKindAmp = sheetEnabled ? SHEET_AMP_FAR : 0;
        else counts.sheetKindAmp = sheetEnabled ? V3_AMP_FAR : 0;
      }

      vCount = 0;
      iCount = 0;
      segTotal = 0;
      ribbonCount = 0;
      buildBolt(topX, topY, topZ, botX, botY, botZ, r, wMul, reachCap);

      posAttr.needsUpdate = true;
      tanAttr.needsUpdate = true;
      sideAttr.needsUpdate = true;
      parAttr.needsUpdate = true;
      idxAttr.needsUpdate = true;
      boltGeom.setDrawRange(0, iCount);

      counts.ribbons = ribbonCount;
      counts.verts = vCount;
      counts.boltTris = segTotal * 2;
      counts.lastRadius = r;
      counts.lastTopY = topY;
      counts.lastBottomY = botY;
      counts.lastAzimuth = bearing;
      counts.boltRadius = r;
      counts.boltTopY = topY;
      counts.boltBottomY = botY;
      counts.boltAzimuth = bearing;
      counts.nearTopElev = Math.atan2(topY - camPos.y, r);
      counts.nearBottomElev = Math.atan2(botY - camPos.y, r);
      counts.nearMainInFrame = mainChannelInFrame();

      if (glowUniforms) glowUniforms.uAz.value.set(cb, sb);
    }
    if (sheetUniforms) {
      sheetUniforms.uAmp.value = sheetBright * (counts.sheetKindAmp || 0) * curSheetGain();
    }
    counts.nearAzOffset = bearing - az0;
    counts.sheetAzOffset = sheetBearing - az0;
    counts.nearSiteSide = side;

    strikeT = lastT;
    strikeAmp = amp;
    active = amp > 0;
    lastKind = kind;
    counts.lastKind = kind;
    counts.strikes += 1;
  }

  function envelope(age) {
    if (age < 0) return 0;
    if (age < T_SECOND) {
      const a = age < ATTACK ? age / ATTACK : 1;
      return a * Math.exp(-age / MAIN_TAU);
    }
    return SEC_AMP * Math.exp(-(age - T_SECOND) / SEC_TAU);
  }

  // Four-stroke sheet flicker (closed form, ≤1, zero after STRIKE_END).
  function sheetEnvelope(age) {
    if (age < 0 || age > STRIKE_END) return 0;
    let s = 0;
    if (age >= SHEET_S0_AT) {
      const d = age - SHEET_S0_AT;
      s += SHEET_S0_AMP * (d < SHEET_ATTACK ? d / SHEET_ATTACK : 1) * Math.exp(-d / SHEET_S0_TAU);
    }
    if (age >= SHEET_S1_AT) {
      const d = age - SHEET_S1_AT;
      s += SHEET_S1_AMP * (d < SHEET_ATTACK ? d / SHEET_ATTACK : 1) * Math.exp(-d / SHEET_S1_TAU);
    }
    if (age >= SHEET_S2_AT) {
      const d = age - SHEET_S2_AT;
      s += SHEET_S2_AMP * (d < SHEET_ATTACK ? d / SHEET_ATTACK : 1) * Math.exp(-d / SHEET_S2_TAU);
    }
    if (age >= SHEET_S3_AT) {
      const d = age - SHEET_S3_AT;
      s += SHEET_S3_AMP * (d < SHEET_ATTACK ? d / SHEET_ATTACK : 1) * Math.exp(-d / SHEET_S3_TAU);
    }
    return s > 1 ? 1 : s;
  }

  // v3 per-kind sheet flicker (closed form, ≤1, zero after STRIKE_END).
  function sheetEnvelopeV3(age, kind, attack) {
    if (age < 0 || age > STRIKE_END) return 0;
    const table = kind === KIND_NEAR ? SHEET_V3_NEAR
      : kind === KIND_FAR ? SHEET_V3_FAR : SHEET_V3_SHEET;
    let s = 0;
    for (let i = 0; i < table.length; i++) {
      const row = table[i];
      if (age >= row[0]) {
        const d = age - row[0];
        s += row[1] * (d < attack ? d / attack : 1) * Math.exp(-d / row[2]);
      }
    }
    return s > 1 ? 1 : s;
  }

  // v3 fast return-stroke core flare envelope (uHit): main stroke + 60 ms echo + second
  // stroke at 176 ms (synced to the R9 0.18 s second flash); closed form, ≤1.
  function hitEnvelopeV3(age, attack) {
    if (age < 0 || age > STRIKE_END) return 0;
    let h = 0;
    {
      const d = age;
      h += (d < attack ? d / attack : 1) * Math.exp(-d / HIT_MAIN_TAU);
    }
    if (age >= HIT_ECHO_AT) {
      const d = age - HIT_ECHO_AT;
      h += 0.35 * (d < attack ? d / attack : 1) * Math.exp(-d / HIT_ECHO_TAU);
    }
    if (age >= HIT_SECOND_AT) {
      const d = age - HIT_SECOND_AT;
      h += 0.85 * (d < attack ? d / attack : 1) * Math.exp(-d / HIT_SECOND_TAU);
    }
    return h > 1 ? 1 : h;
  }

  // ── public methods ────────────────────────────────────────────────────────

  function trigger(strength, kind) {
    if (disposed) return false;
    const amp = clamp01(num(strength, 1));
    const k = parseKind(kind, sheetEnabled, nearEnabled);
    startStrike(amp, k);
    nextAt = lastT + drawInterval(mode);
    return true;
  }

  function setPixelRatio(pr) {
    if (typeof pr === 'number' && Number.isFinite(pr) && pr > 0.1) pixelRatio = pr;
    return pixelRatio;
  }

  function resize(w, h) {
    if (typeof w === 'number' && Number.isFinite(w) && w > 0) viewW = w;
    if (typeof h === 'number' && Number.isFinite(h) && h > 0) viewH = h;
    return [viewW, viewH];
  }

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const dtc = Number.isFinite(dt) ? clamp(dt, 0, 0.25) : 0;
    let t;
    if (Number.isFinite(elapsed)) { t = elapsed; timeAcc = elapsed; }
    else { timeAcc += dtc; t = timeAcc; }

    if (t < lastT - 0.000001) {       // clock reset (elapsed rewound)
      active = false;
      gateOpen = false;
      nextAt = t;
    }
    lastT = t;

    // Camera is optional: keep the last eye/frame so uniforms stay finite.
    if (camera && camera.position) {
      const cx = camera.position.x;
      const cy = camera.position.y;
      const cz = camera.position.z;
      if (Number.isFinite(cx) && Number.isFinite(cy) && Number.isFinite(cz)) {
        camPos.set(cx, cy, cz);
      }
      let dirX = fwdX, dirZ = fwdZ;
      if (camera.matrixWorld && camera.matrixWorld.elements) {
        const e = camera.matrixWorld.elements;
        const gx = -e[8];
        const gy = -e[9];
        const gz = -e[10];
        const gl = Math.sqrt(gx * gx + gy * gy + gz * gz);
        if (gl > 0.0001 && Number.isFinite(gl)) {
          dirX = gx; dirZ = gz;
          framePitch = Math.asin(clamp(gy / gl, -1, 1));
        }
        const hgl = Math.sqrt(gx * gx + gz * gz);
        if (hgl > 0.0001 && Number.isFinite(hgl)) {
          fwdX = gx / hgl;
          fwdZ = gz / hgl;
        }
      } else if (typeof camera.getWorldDirection === 'function') {
        camera.getWorldDirection(_fwd);
        const gl = Math.sqrt(_fwd.x * _fwd.x + _fwd.z * _fwd.z);
        if (gl > 0.0001 && Number.isFinite(gl)) {
          fwdX = _fwd.x / gl;
          fwdZ = _fwd.z / gl;
        }
        if (Number.isFinite(_fwd.y)) framePitch = Math.asin(clamp(_fwd.y, -1, 1));
      }
      // Keep the strike inside the central ~72 % of the camera's horizontal
      // FOV (three projection: elements[0] = 1 / (aspect * tan(vfov/2))).
      if (camera.projectionMatrix && camera.projectionMatrix.elements) {
        const p0 = camera.projectionMatrix.elements[0];
        const p1 = camera.projectionMatrix.elements[5];
        if (Number.isFinite(p0) && p0 > 0.05) {
          const sp = Math.atan((1 / p0) * 0.72);
          if (Number.isFinite(sp)) azSpread = clamp(sp, AZ_SPREAD_MIN, AZ_SPREAD_MAX);
          const hh = Math.atan(1 / p0);
          if (Number.isFinite(hh)) frameHalfH = clamp(hh, 0.2, 1.25);
        }
        if (Number.isFinite(p1) && p1 > 0.1) {
          const vf = 2 * Math.atan(1 / p1);
          if (Number.isFinite(vf)) frameVfov = clamp(vf, 0.35, 1.9);
        }
      }
    }

    let night = 0;
    let storm = 0;
    if (state) {
      night = clamp01(num(state.nightF, 0));
      storm = clamp01(num(state.stormF, 0));
    }

    const stormMode = storm > STORM_THRESH ? 1 : 0;
    const open = auto && night > NIGHT_MIN;

    if (mode !== stormMode) {
      mode = stormMode;
      if (open) nextAt = t + drawInterval(mode);
    }
    if (open && !gateOpen) {
      nextAt = t + drawInterval(mode);
    }
    gateOpen = open;

    if (open && t >= nextAt) {
      startStrike(1, drawKind());
      nextAt = t + drawInterval(mode);
    }

    // Live v3 tune values (clamped every frame; NaN falls back to the mode default).
    const tNearGain = curNearGain();
    const tSheetGain = curSheetGain();
    const tSheetAttack = curSheetAttack();
    const tBoltHalo = curBoltHalo();
    const tAimSpread = curAimSpread();
    if (boltUniforms) {
      boltUniforms.uHalo.value = tBoltHalo;
      boltUniforms.uBoost.value = lastKind === KIND_NEAR ? tNearGain : 1;
    }
    if (sheetUniforms) {
      sheetUniforms.uAmp.value = sheetBright * (counts.sheetKindAmp || 0) * tSheetGain;
    }

    let f = 0;
    let p = 0;
    let hit = 0;
    const gate = sstep(NIGHT_MIN, NIGHT_FULL, night);
    if (active) {
      const age = t - strikeT;
      if (age < 0 || age > STRIKE_END) {
        active = false;
      } else if (gate > 0) {
        // Both envelopes are strictly gated at the night threshold: nightF <= 0.25 -> 0.
        f = clamp01(envelope(age) * strikeAmp * gate);
        if (timingR10) {
          p = clamp01(sheetEnvelope(age) * strikeAmp * gate);
        } else {
          p = clamp01(sheetEnvelopeV3(age, lastKind, tSheetAttack) * strikeAmp * gate);
          const hitAmp = lastKind === KIND_NEAR ? V3_HIT_NEAR
            : lastKind === KIND_FAR ? V3_HIT_FAR : V3_HIT_SHEET;
          hit = clamp01(hitEnvelopeV3(age, tSheetAttack) * strikeAmp * gate * hitAmp);
        }
      }
    }

    api.flash = f;

    // Optional sky uniform: detect lazily so a sky object wired after
    // construction still takes over from the fallback glow.
    if (!skyFlash && opts.sky && opts.sky.mat && opts.sky.mat.uniforms && opts.sky.mat.uniforms.uFlash) {
      skyFlash = opts.sky.mat.uniforms.uFlash;
    }
    if (skyFlash) skyFlash.value = f;
    if (env) env.flash = f;

    boltUniforms.uFlash.value = f;
    boltUniforms.uTime.value = t;

    const boltOn = f > 0.002 && counts.boltTris > 0;
    boltMesh.visible = boltOn;
    const glowOn = !!glowMesh && !skyFlash && f > 0.002;
    if (glowMesh) glowMesh.visible = glowOn;
    if (glowOn) {
      glowMesh.position.set(camPos.x, 0, camPos.z);
      glowUniforms.uFlash.value = f;
    }
    const sheetOn = !!sheetMesh && (p > 0.002 || hit > 0.002);
    if (sheetMesh) {
      sheetMesh.visible = sheetOn;
      sheetUniforms.uPulse.value = p;
      sheetUniforms.uHit.value = hit;
      sheetUniforms.uTime.value = t;
    }

    counts.flash = f;
    counts.sheetPulse = p;
    counts.sheetOn = sheetOn ? 1 : 0;
    counts.nightF = night;
    counts.stormF = storm;
    counts.schedule = mode;
    counts.nextIn = open ? Math.max(0, nextAt - t) : 0;
    counts.skyFlash = skyFlash ? 1 : 0;
    counts.glow = (glowEnabled && !skyFlash) ? 1 : 0;
    counts.framePitch = framePitch;
    counts.frameVfov = frameVfov;
    counts.nearGainNow = tNearGain;
    counts.sheetGainNow = tSheetGain;
    counts.sheetAttackNow = tSheetAttack;
    counts.aimSpreadNow = tAimSpread;
    counts.siteAzNow = curSiteAz();
    counts.boltHaloNow = tBoltHalo;
    counts.activeDraws = (boltOn ? 1 : 0) + (glowOn ? 1 : 0) + (sheetOn ? 1 : 0);
    counts.tris = (boltOn ? counts.boltTris : 0) + (glowOn ? GLOW_TRIS : 0) + (sheetOn ? SHEET_TRIS : 0);
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    active = false;
    api.flash = 0;
    counts.flash = 0;
    counts.sheetPulse = 0;
    counts.sheetOn = 0;
    counts.activeDraws = 0;
    counts.tris = 0;
    if (skyFlash) skyFlash.value = 0;
    if (env) env.flash = 0;
    boltUniforms.uFlash.value = 0;
    if (glowUniforms) glowUniforms.uFlash.value = 0;
    if (sheetUniforms) { sheetUniforms.uPulse.value = 0; sheetUniforms.uHit.value = 0; }
    boltMesh.visible = false;
    if (sheetMesh) sheetMesh.visible = false;
    if (glowMesh) glowMesh.visible = false;
    if (group.parent) group.parent.remove(group);
    boltGeom.dispose();
    boltMat.dispose();
    if (sheetGeom) sheetGeom.dispose();
    if (sheetMat) sheetMat.dispose();
    if (glowGeom) glowGeom.dispose();
    if (glowMat) glowMat.dispose();
    group.clear();
  }

  const api = {
    group,
    update,
    setPixelRatio,
    resize,
    dispose,
    trigger,
    counts,
    flash: 0,
    materials: { bolt: boltMat, glow: glowMat, sheet: sheetMat },
    uniforms: { bolt: boltUniforms, glow: glowUniforms, sheet: sheetUniforms },
    config: {
      seed,
      maxRibbons: MAX_RIBBONS,
      maxSeg: MAX_SEG,
      glowRadius: GLOW_RADIUS,
      glowHeight: GLOW_HEIGHT,
      clearInterval: [CLEAR_MIN, CLEAR_MIN + CLEAR_SPAN],
      stormInterval: [STORM_MIN, STORM_MIN + STORM_SPAN],
      stormThreshold: STORM_THRESH,
      nightMin: NIGHT_MIN,
      strikeSeconds: STRIKE_END,
      mainTime: MAIN_TIME,
      secondAt: T_SECOND,
      secondAmp: SEC_AMP,
      // v2
      sheet: sheetEnabled,
      nearBolts: nearEnabled,
      sheetTris: sheetEnabled ? SHEET_TRIS : 0,
      sheetVerts: sheetEnabled ? SHEET_VERTS : 0,
      sheetAzSegments: SHEET_AZ,
      sheetElSegments: SHEET_EL,
      nearBand: [nearBandMin, nearBandMax],
      farBand: [R_MIN, R_MIN + R_SPAN],
      sheetBand: [sheetBandMin, sheetBandMax],
      sheetElevBias: SHEET_ELEV_BIAS,
      sheetElevHalf: SHEET_ELEV_HALF,
      kinds: { sheet: KIND_SHEET, near: KIND_NEAR, far: KIND_FAR },
      defaultGroundY: DEFAULT_GROUND_Y,
      sheetStrokes: [
        [SHEET_S0_AT, SHEET_S0_AMP, SHEET_S0_TAU],
        [SHEET_S1_AT, SHEET_S1_AMP, SHEET_S1_TAU],
        [SHEET_S2_AT, SHEET_S2_AMP, SHEET_S2_TAU],
        [SHEET_S3_AT, SHEET_S3_AMP, SHEET_S3_TAU],
      ],
      // v3
      placementMode: placementR10 ? 'r10' : 'v3',
      timingMode: timingR10 ? 'r10' : 'v3',
      nearBandV3: [V3_NEAR_R_MIN, V3_NEAR_R_MIN + V3_NEAR_R_SPAN],
      nearBandR10: [NEAR_R_MIN, NEAR_R_MIN + NEAR_R_SPAN],
      sheetBandV3: [V3_SHEET_R_MIN, V3_SHEET_R_MIN + V3_SHEET_R_SPAN],
      sheetBandR10: [SHEET_R_MIN, SHEET_R_MIN + SHEET_R_SPAN],
      nearGroundY: V3_NEAR_GROUND_Y,
      nearBotUnder: [V3_NEAR_BOT_UNDER, V3_NEAR_BOT_UNDER + V3_NEAR_BOT_SPAN],
      nearTopMargin: [V3_NEAR_TOP_MARGIN, V3_NEAR_TOP_MARGIN + V3_NEAR_TOP_MARGIN_SPAN],
      nearMinSpan: V3_NEAR_MIN_SPAN,
      nearReachFrac: V3_NEAR_REACH_FRAC,
      aimSpread: V3_AZ_SPREAD_FRAC,
      sheetCenterAz: V3_CENTER_SHEET_AZ,
      siteRadial: V3_SITE_RADIAL,
      siteOutDot: V3_SITE_OUT_DOT,
      siteAz: [V3_SITE_AZ, V3_SITE_AZ + V3_SITE_AZ_SPAN],
      siteSheetAz: [V3_SITE_SHEET_AZ, V3_SITE_SHEET_AZ + V3_SITE_SHEET_AZ_SPAN],
      sheetAmpV3: { sheet: V3_AMP_SHEET, near: V3_AMP_NEAR, far: V3_AMP_FAR },
      sheetStrokesV3: {
        sheet: SHEET_V3_SHEET.map((r) => r.slice()),
        near: SHEET_V3_NEAR.map((r) => r.slice()),
        far: SHEET_V3_FAR.map((r) => r.slice()),
      },
      hitEnvelope: { echoAt: HIT_ECHO_AT, secondAt: HIT_SECOND_AT, mainTau: HIT_MAIN_TAU,
        echoTau: HIT_ECHO_TAU, secondTau: HIT_SECOND_TAU,
        amp: { sheet: V3_HIT_SHEET, near: V3_HIT_NEAR, far: V3_HIT_FAR } },
      tune: { nearGain: tune.nearGain, sheetGain: tune.sheetGain, sheetAttack: tune.sheetAttack,
        aimSpread: tune.aimSpread, siteAz: tune.siteAz, boltHalo: tune.boltHalo },
    },
    tune,
  };

  return api;
}

export default createThunder;
