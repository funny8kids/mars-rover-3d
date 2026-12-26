import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { FXAAShader } from 'three/addons/shaders/FXAAShader.js';
import { DepthAOpass } from './depth_ao.js';

// RED STARBASE · Round 11 "Finale · Skyline Balance" — cyberpunk night-city post chain, v5.
//
// v5 is the R10 chain (pass list, render targets, anamorphic pass, bloom untouched, all 41 R10
// uniforms and their defaults) with ONE new night-only block: the top-band roll-off that trims the
// upper third of the frame to bring T/B down while keeping bright emitters, and leaves day and
// dusk bit-identical (its derived gate is exactly 0 there). The public surface is still
// createPost() -> { composer, bloom, ssao, final, fxaa, setSize }. final.uniforms grows 41 -> 44
// (+3: uTopAmt derived, uTopW and uTopHiW tuners). Zero new passes, zero new render targets, zero
// new texture taps (FINAL stays at 11 texture2D calls).
//
// R11 change (work package m3):
//  6. Night top-band roll-off (R11). Derived uniform uTopAmt = cyberTopRolloffAmount(night, storm):
//     exactly 0 by day and dusk (uNight < 0.30 -> 0) and 0 inside a storm (the dust wall keeps its
//     own height and the storm median is not charged for the clear-night roll-off), 0.60 at clear
//     night (TOP_ROLLOFF.base). Tuner uTopW (default 1, clamp 0..2.5, 0 = off => R10 night
//     bit-exact) scales it. Where active the block multiplies the upper frame by a smooth vertical
//     weight (uv.y 0.50 -> 0.98), adds a soft top-corner vignette (+22%), protects bright emitters
//     through a max-channel highlight shoulder (0.35..1.30 linear, keeps up to 85%, uTopHiW default
//     1 scales it) and blends the rolled-off energy toward 1.5x the R10 toe floor (0.0180, 0.0162,
//     0.0117) instead of zero so the dark upper sky does not crush. Measured on the R10 final
//     frames with the CPU inverse-ACES model (scripts/predict_v5.py): T/B start/hub/site_e
//     1.503/1.556/1.465 -> 1.125/1.116/1.118, six-view mean 50.35 -> 45.62, median mean 43.82 ->
//     41.22, B/R mean 1.817 -> 1.848, dark% max 2.31%; day/dusk delta 0.0000007 (float round-trip).
//
// R10 history kept below.
//
// v4 is the Round 9 chain (pass list, render targets, anamorphic pass, bloom untouched) with the
// look closed out for Round 10 and the lightning glare added. The public surface is still the one
// main.js / fx/director.js drive: createPost() returns { composer, bloom, ssao, final, fxaa,
// setSize }, and every uniform those two files write every frame (uTime, uSunUV, uGodRay, uCA,
// uGrain, uVignette, uDirt, uDirtTex, uFlash, uFlashCol, uHeat, uHotspot, uStorm, uGrade, uNight,
// uRes, uExposure) keeps its name, type and old meaning. The R7 (9), R8 (4) and R9 (4) uniforms are
// preserved verbatim: final.uniforms grows from 35 keys to 41 (6 new, see the block below). Bloom's
// three knobs are still owned by main.js and are never touched here.
//
// R10 changes (real-device R9 feedback: B/R 1.70 -> 2.49 cold, median still >50 at site_n/site_w,
// lightning invisible, rain lens too static, crushed night blacks):
//  1. White balance + split-tone closure (cyber block). R9's cool shadow tint (0.73, 1.015, 1.33)
//     at 0.98 weight was the main cold cast. v4 adds a night-only white balance driven by the new
//     derived uniform uWarmAmt (0 by day, 1 clear night, 0.43 storm night) and tuner uWarmW
//     (default 1, 0 = off): low/mid tones get (1 + 0.040 wb, 1 - 0.008 wb, 1 - 0.060 wb), while
//     bright neon is protected 90 % by hiW and magenta signs 65 % by magKeep. The cool shadow
//     split keeps its R9 hue but drops to 0.75 weight (uToneW scales it, 0..2); the 0.92 magenta/
//     amber highlight split is unchanged except cyan-dominant highlights blend 95 % back to a
//     neutral cool so cyan neon is no longer pushed to blue. On the six R9 night previews a linear
//     ACES-domain model puts six-view mean B/R at 1.99 (R9 2.49), cyan 32.3 % (29.9), magenta
//     3.90 % (2.84), day/dusk bit-identical (night gate 0). No new pass, target or draw call.
//  2. Toe lift (anti-crush). The R9 indigo floors (0.0006, 0.0028, 0.0110) / (0, 0.0006, 0.0030)
//     fade out with the night gate and are replaced at night by ONE neutral-warm toe floor
//     (0.0120, 0.0108, 0.0078) on the toe mask (cLum < 0.10), scaled by tuner uToeW (default 1).
//     Night dark% (luma <= 10) on the six R9 previews drops 0.26 -> 0.01 (hub 1.57 -> 0.05) with
//     no blue added and without lifting the mid-band median (50.43 -> 50.20 in the model).
//  3. Rain lens v2. The 12 sliding beads now use a stick-slip fall curve (ease out/in) and
//     coalesce: the bead grows as it descends while a hashed satellite droplet is pulled into its
//     head and merged with a brief glint pulse. The 16 static beads condense: they swell, drift a
//     hair and release at the end of their cycle. RAIN_LENS keeps the 6x2 + 8x2 = 28 inventory and
//     adds {merging: 12, condensing: 16, version: 4}. Still exactly ONE extra tDiffuse tap.
//  4. Lightning glare (R10). New input uniform uLightning (0..1; the integrator writes it from
//     env.flash each frame, after thunder.update) plus tuner uLightW (default 1, 0 = off). It adds
//     a cool-white wide halo built from the half-res streak buffer: the centre sample is the
//     anamorphic tap shared with the bar, plus exactly TWO new tStreak taps at +/- 0.012 UV-y
//     (LIGHTNING_STEP). A small analytic radial + upper-frame lift keeps the glare readable even
//     when the sky flash did not clear the streak threshold (at uLightning = 1 the analytic part
//     peaks around +0.04 linear -> +20..25 sRGB levels at frame centre, +8..10 at the top edge).
//     Gated by uAnaGate so a disabled anamorphic pass never feeds a stale texture; zero cost at
//     uLightning = 0.
//  5. Sample budget: FINAL now takes 7 tDiffuse taps (R9: 7), 3 tStreak taps (R9: 1, +2) and 1
//     uDirtTex tap, i.e. the two lightning taps are the only new samples in the shader.
//
// Integration note (one line in main.js, next to `fu.uFlash.value = launch.flash;`):
//     fu.uLightning.value = env.flash || 0;
// If the line is absent, uLightning stays 0 and the glare is a no-op. uFlash keeps its old launch
// bias meaning; it is NOT reused for lightning.
//
// main.js bloom (still owned by main.js, NOT written here): R9's night gate stays — strength *
// (1 - nightF * 0.42), threshold 0.45 at night. See REPORT.md for the R10 tuning recommendations.
//
// R7/R8/R9 history kept for reference:
//  * R7 chain: anamorphic streaks at half res (4 horizontal 9-tap passes), cyan/magenta split-tone,
//    radial RGB split, holo scanline. 7 passes with SSAO / 6 without, no extra RT or draw call.
//  * R8: stronger anamorphic + cross starburst (2 full-frame taps), stronger split, CA cap 0.0026.
//  * R9: anamorphic night weight 0.80 -> 0.48, extract threshold 0.55 -> 0.95, blur sigma
//    0.0501 -> 0.0280, starburst 0.62 -> 0.42, CA cap 0.0026 -> 0.0020, wet-glass rain lens
//    (12 sliding + 16 static drops, 1 tap), tuners uAnaW / uStarW / uRainLensW (default 1).
//
// Everything is a pure function of uNight/uStorm/uTime/uLightning, so two runs on the same clock
// give the same pixels; nothing here allocates in render() or in the per-frame sync.
//
// NOTE: docs/ARCHITECTURE.md carries a generated line-count row for src/fx/post.js (check-js --arch-check);
// re-run `node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md` after integrating this file.

// EffectComposer.setSize() re-sizes every pass to the full effective buffer, so a pass that only
// needs to work in a blurry half-resolution world has to opt out by hand. Without this the
// constructor's resolution argument is silently discarded on the first addPass().
function atScale(pass, k) {
  const base = pass.setSize.bind(pass);
  pass.setSize = (w, h) => base(Math.max(2, Math.round(w * k)), Math.max(2, Math.round(h * k)));
  return pass;
}

// ── Night-city look curves ───────────────────────────────────────────────────────────────────────
// Pure, allocation-free functions of the two state channels every caller already publishes. They are
// exported so the selftest can pin the ranges (and so the numbers in REPORT.md have one source).

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const mixNum = (a, b, t) => a + (b - a) * t;
function smooth01(a, b, x) {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
}

// Anamorphic add weight: 0.10 by day, 0.48 at midnight (R8: 0.80, R7: 0.60); 0.28–0.48 across the
// night band (nightF 0.6–1.0). Storms scatter the light, so the bar is damped up to 30 % inside one.
export function cyberAnamorphicStrength(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return mixNum(0.10, 0.30 + 0.18 * n, n) * (1 - 0.30 * s);
}

// Radial chromatic split: exactly 0 by day, 0.0008–0.0020 across the night band (0.0020 at midnight,
// R8 cap was 0.0026), held down 35 % inside a storm.
export function cyberChromaticAmount(night) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  return (0.0008 + 0.0012 * n) * smooth01(0.02, 0.5, n);
}

// Cyan/magenta split-tone weight: 0.12 by day (so daylight keeps its old hue), 1.0 at night. R8
// strengthens the split inside the FINAL shader (deeper cyan-blue shadows, harder magenta/amber
// highlights, deeper indigo toe floor) while keeping this weight range identical to R7.
export function cyberToneWeight(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return mixNum(0.12, 1.0, smooth01(0.02, 0.85, n)) * (1 - 0.30 * s);
}

// Scanline + holo noise amplitude: unchanged from R7 — 0 by day, 0.014 at night, and the shader
// spends at most 0.86 of it (0.72 darkening + 0.28 * 0.5 signed noise), i.e. <= 0.012 linear,
// safely under the 0.015 cap.
export function cyberScanAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return 0.014 * smooth01(0.10, 0.85, n) * (1 - 0.35 * s);
}

// Highlight-extraction threshold for the streak pass: 2.0 by day (only the sun / specular survives)
// down to 0.95 at night (R8: 0.55 — that gate let every lit window streak, R7: 0.8), raised a little
// inside a storm.
export function cyberAnaThreshold(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return mixNum(2.0, 0.95, smooth01(0.0, 1.0, n)) * (1 + 0.25 * s);
}

// ── Round 8 cross starburst ─────────────────────────────────────────────────────────────────────
// Add weight for the vertical light spikes: exactly 0 by day (so the daylight frame pays only the
// branch test and the two extra taps are never fetched), rising to 0.42 from nightF ~0.9 up (R8:
// 0.62), and damped 40 % inside a storm. uStarW (default 1.0) scales this automatic weight.
export function cyberStarburstAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return 0.42 * smooth01(0.15, 0.90, n) * (1 - 0.40 * s);
}

// Luminance gate for the starburst: a sample has to exceed 2.2 linear in clear night air (the R8
// spec) to throw a spike; by day the gate sits at 3.6 (moot, weight is 0) and a storm raises it
// +30 % so dust does not turn every lit window into a star.
export function cyberStarburstThreshold(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return mixNum(3.6, 2.2, smooth01(0.0, 0.6, n)) * (1 + 0.30 * s);
}

// Vertical tap offset of the starburst, in UV-y units (1.0 = frame height). 0.0075 is ~8 px at
// 1080p and ~5 px at 720p: short enough to stay a spike rather than a second bar.
export const STARBURST_STEP = 0.0075;

// ── Round 9 wet-glass rain lens ─────────────────────────────────────────────────────────────────
// Weight of the lens-rain block: 0 by day (the wet-glass branch is skipped and the extra tap never
// fires — daylight stays exactly as restrained as before), 0.55 on a clear night, 1.0 at midnight in
// a storm. uRainLensW (default 1.0) scales it in the shader and 0 switches the block off.
export function cyberRainLensAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return smooth01(0.12, 0.85, n) * (0.55 + 0.45 * s);
}

// Drop inventory pinned by the selftest and the report: the FINAL shader tiles the frame with one
// screen-space grid for the sliding layer (slideCols x slideRows = 12 beads with wet trails) and one
// for the static layer (staticCols x staticRows = 16 beads) -> 28 procedural drops, inside the
// 18–30 the work package asks for. No texture, no geometry: hashed per cell, animated by uTime.
// R10 keeps the same 28 drops and adds the evolution channels: all 12 sliding beads coalesce with
// a satellite droplet (merging) and all 16 static beads condense (swell -> release, condensing).
export const RAIN_LENS = Object.freeze({
  slideCols: 6, slideRows: 2, staticCols: 8, staticRows: 2,
  sliding: 12, still: 16, total: 28,
  merging: 12, condensing: 16, version: 4,
});

// ── Round 10 white balance, split-tone closure, toe lift, lightning glare ────────────────────────
// White-balance strength derived from the two state channels: exactly 0 by day (daylight stays the
// R9 frame), smoothly up to 1.0 at full night, and damped 60 % inside a storm because the dust wall
// is already magenta-orange. uWarmW (default 1.0) scales this in the shader; 0 restores the R9
// white balance while keeping the split-tone closure and toe lift.
export function cyberWhiteBalanceAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return smooth01(0.10, 0.80, n) * (1 - 0.60 * s);
}

// Split-tone closure constants (mirrored in the FINAL shader; pinned by the selftest and REPORT).
//  * cool: R9 hue, weight trimmed 0.98 -> 0.75 (uToneW scales it) — this is the B/R lever.
//  * hot: R9 magenta / amber highlight pair at 0.92 unchanged — this is what keeps neon colour.
//  * cyanKeep: cyan-dominant highlights blend 95 % toward this neutral-cool tint so the magenta
//    hot split no longer pushes a cyan sign into blue (hue 206 -> 218 becomes 206 -> 208).
//  * toeFloor: neutral-warm anti-crush toe floor replacing the R9 indigo floors (toe mask only).
//  * wbWarm / wbGreen / wbCool: per-channel multipliers of the white balance at wb = 1 (green is
//    trimmed slightly so the warm balance does not lift luma: median stays at the R9 level).
//  * hiProtect / magProtect: how much bright highlights and magenta signs are exempted from WB.
export const TONE_CLOSURE = Object.freeze({
  cool: Object.freeze([0.73, 1.015, 1.33]),
  coolWeight: 0.75,
  hotMagenta: Object.freeze([1.19, 0.82, 1.24]),
  hotAmber: Object.freeze([1.18, 0.98, 0.70]),
  hotWeight: 0.92,
  cyanKeep: Object.freeze([1.01, 0.995, 1.03]),
  cyanKeepWeight: 0.95,
  toeFloor: Object.freeze([0.0120, 0.0108, 0.0078]),
  legacyShadowFloor: Object.freeze([0.0006, 0.0028, 0.0110]),
  legacyToeFloor: Object.freeze([0.0000, 0.0006, 0.0030]),
  wbWarm: 0.040,
  wbGreen: -0.008,
  wbCool: 0.060,
  hiProtect: 0.90,
  magProtect: 0.65,
});

// Lightning glare geometry: two extra tStreak taps at +/- this UV-y offset (the centre tap is the
// anamorphic sample shared with the bar). 0.012 of frame height = 8.6 px at 720p.
export const LIGHTNING_STEP = 0.012;

// Lightning glare shader weights (mirrored in the FINAL shader): halo gain on the streak taps,
// and the analytic base / upper-frame / radial lifts so the glare reads even with a cold streak.
export const LIGHTNING_GLARE = Object.freeze({
  haloGain: 0.22, base: 0.005, sky: 0.015, radial: 0.020, lum: 0.010, maxGlare: 2.5,
});

// ── Round 11 night top-band roll-off ────────────────────────────────────────────────────────────
// The R10 real frames put ~83% of the top third's luminance on towers + fog + bloom, not the sky
// dome, so the post chain gets its own vertical lever. One derived uniform + two tuners:
//  * uTopAmt  derived per frame: exactly 0 by day and dusk (night gate smoothstep(0.30, 0.85)),
//             faded to 0 inside a storm (smoothstep(0.25, 0.75, storm) -> 0) so the dust wall keeps
//             its own height and the storm median is untouched, 0.60 at clear night
//             (TOP_ROLLOFF.base, same "derived weight" convention as cyberAnamorphicStrength).
//  * uTopW    tuner (default 1.0): multiplies uTopAmt; clamp 0..2.5 in the shader. 0 disables the
//             block so the night frame is bit-identical to R10; 2.5 saturates maxRoll (0.90).
//  * uTopHiW  tuner (default 1.0): scales the highlight-shoulder protection of bright emitters
//             (0 = no protection, neon dims with the skyline; 2 = stronger; clamp 0..2).
// Shape constants (mirrored verbatim in the FINAL shader, pinned by the selftest):
//  * vertical weight smoothstep(0.50, 0.98, uv.y): ~0 on the horizon band, ~70% mean over the top
//    third, 1 at the top edge;
//  * soft top-corner ellipse (x*1.10, y-0.38) smoothstep(0.56, 0.92) adds +22% at the corners;
//  * highlight shoulder on the max channel: smoothstep(0.35, 1.30, peak) keeps up to 85% of the
//    pixel (neon signs, stars and firework cores stay lit), so the block touches fog/towers most;
//  * pedestal: rolled-off energy is blended toward 1.5x the R10 toe floor (R10 TONE_CLOSURE.toeFloor
//    (0.0120, 0.0108, 0.0078) -> (0.0180, 0.0162, 0.0117)) instead of black, so the already dark
//    upper sky does not crush (R10 hub dark% 0.7 -> stays at 2.3 at the default).
// No texture tap, no pass, no render target: the mask is analytic in uv and the emitter peak.
export const TOP_ROLLOFF = Object.freeze({
  y0: 0.50, y1: 0.98,
  corner: 0.22, cornerX: 1.10, cornerY: 0.38, cornerR0: 0.56, cornerR1: 0.92,
  shoulderLo: 0.35, shoulderHi: 1.30, shoulderKeep: 0.85,
  pedestal: Object.freeze([0.0180, 0.0162, 0.0117]),
  base: 0.60, maxRoll: 0.90, maxW: 2.5, maxHiW: 2.0,
});

// Derived weight of the R11 top-band roll-off: 0 by day and dusk, 0 in a storm, TOP_ROLLOFF.base at
// clear night. Clamped and NaN-safe like the other cyber curves.
export function cyberTopRolloffAmount(night, storm) {
  const n = clamp01(Number.isFinite(night) ? night : 0);
  const s = clamp01(Number.isFinite(storm) ? storm : 0);
  return TOP_ROLLOFF.base * smooth01(0.30, 0.85, n) * (1 - smooth01(0.25, 0.75, s));
}

// Publish the nine derived floats onto the FINAL uniform block. Called from the AnamorphicPass and
// from the wrapped FINAL render so the values are always current in the same frame main.js wrote
// uNight. Zero allocation; non-finite caller writes fall back to the daylight values. The three R9
// tuner weights (uAnaW / uStarW / uRainLensW) are caller-owned: only a non-finite or negative write
// is healed here, so a tuned value survives every frame.
const finiteWeight = (v) => (Number.isFinite(v) ? Math.max(0, v) : 1);
function syncCyber(u) {
  const night = Number.isFinite(u.uNight.value) ? u.uNight.value : 0;
  const storm = Number.isFinite(u.uStorm.value) ? u.uStorm.value : 0;
  u.uAnaStrength.value = cyberAnamorphicStrength(night, storm);
  u.uCaAmount.value = cyberChromaticAmount(night);
  u.uCyberTone.value = cyberToneWeight(night, storm);
  u.uScanAmt.value = cyberScanAmount(night, storm);
  u.uAnaThreshold.value = cyberAnaThreshold(night, storm);
  u.uStarAmt.value = cyberStarburstAmount(night, storm);
  u.uStarThr.value = cyberStarburstThreshold(night, storm);
  u.uRainLens.value = cyberRainLensAmount(night, storm);
  u.uWarmAmt.value = cyberWhiteBalanceAmount(night, storm);
  u.uAnaW.value = finiteWeight(u.uAnaW.value);
  u.uStarW.value = finiteWeight(u.uStarW.value);
  u.uRainLensW.value = finiteWeight(u.uRainLensW.value);
  u.uWarmW.value = finiteWeight(u.uWarmW.value);
  u.uToneW.value = finiteWeight(u.uToneW.value);
  u.uToneWN.value = finiteWeight(u.uToneWN.value);
  u.uToeW.value = finiteWeight(u.uToeW.value);
  u.uLightW.value = finiteWeight(u.uLightW.value);
  // R11 top-band roll-off: derived gate + two tuner weights (same heal-only rule as R9/R10 tuners).
  u.uTopAmt.value = cyberTopRolloffAmount(night, storm);
  u.uTopW.value = finiteWeight(u.uTopW.value);
  u.uTopHiW.value = finiteWeight(u.uTopHiW.value);
  // uLightning is caller-owned (main.js writes env.flash): heal NaN/negative only, keep a tuned
  // value; the shader clamps the upper end at 1.5.
  u.uLightning.value = Number.isFinite(u.uLightning.value) ? Math.max(0, u.uLightning.value) : 0;
}

// ── Anamorphic streak pass ───────────────────────────────────────────────────────────────────────
// Half-resolution, horizontal only: that shape — a bright core with long thin wings left and right —
// is the "anamorphic" signature, and doing it at half resolution is what keeps it affordable (the
// signal is a blur by definition). needsSwap = false: the pass only writes its own two targets; the
// composer's readBuffer keeps the bloomed frame, and FINAL samples the streak through tStreak.

const ANA_VERT = /* glsl */`varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

// 2x2 box downsample + soft-knee highlight extraction, tinted blue-cyan while keeping a little of the
// emitter's own hue so magenta and amber signs leave a faint signature in the bar.
const ANA_EXTRACT_FRAG = /* glsl */`
precision highp float;
varying vec2 vUv;
uniform sampler2D tInput;
uniform vec2 uTexel;
uniform float uThreshold;
void main() {
  vec2 h = uTexel * 0.5;
  vec3 c = 0.25 * (
    texture2D(tInput, vUv + vec2(-h.x, -h.y)).rgb +
    texture2D(tInput, vUv + vec2( h.x, -h.y)).rgb +
    texture2D(tInput, vUv + vec2(-h.x,  h.y)).rgb +
    texture2D(tInput, vUv + vec2( h.x,  h.y)).rgb
  );
  c = min(max(c, vec3(0.0)), vec3(8.0));
  float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
  float k = smoothstep(uThreshold, uThreshold * 1.45 + 0.06, lum);
  vec3 hi = c * k;
  float hl = dot(hi, vec3(0.2126, 0.7152, 0.0722));
  vec3 tinted = vec3(0.32, 0.74, 1.00) * (hl * 0.55) + hi * 0.10;
  gl_FragColor = vec4(tinted, 1.0);
}`;

// Horizontal 9-tap Gaussian. uStep is a UV offset per tap (a fraction of the frame width), so the bar
// spans the same share of the frame at every resolution and pixel ratio. The gaussian is normalised in
// the loop, so the weights sum to 1 and blurring conserves the extracted energy.
const ANA_BLUR_FRAG = /* glsl */`
precision highp float;
varying vec2 vUv;
uniform sampler2D tInput;
uniform float uStep;
void main() {
  vec3 acc = vec3(0.0);
  float wsum = 0.0;
  for (int i = -4; i <= 4; i++) {
    float fi = float(i);
    float w = exp(-fi * fi * 0.125);
    acc += texture2D(tInput, vec2(vUv.x + fi * uStep, vUv.y)).rgb * w;
    wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, 1.0);
}`;

// Four horizontal passes with compact steps (0.8, 2.0, 5.0, 12.3 texels at a 960 px half-res
// width). Variances add: sigma = 2 * sqrt(sum(step^2)) = 0.0280 of the frame width (R8: 0.0501), so
// the bar reaches roughly +-8 % of the width either side of a neon core instead of +-15 %. 4 is
// inside the 4–8 pass budget.
const ANA_BLUR_STEPS = [0.8 / 960, 2.0 / 960, 5.0 / 960, 12.3 / 960];
export const ANA_BLUR_SIGMA = 2 * Math.sqrt(ANA_BLUR_STEPS.reduce((a, s) => a + s * s, 0));

class AnamorphicPass extends Pass {
  constructor(w, h) {
    super();
    this.isAnamorphicPass = true;
    this.needsSwap = false; // only writes its own targets; the composer's readBuffer is untouched
    const rtOpts = {
      type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter,
      depthBuffer: false, stencilBuffer: false,
    };
    const hw = Math.max(2, Math.round(w * 0.5)), hh = Math.max(2, Math.round(h * 0.5));
    this.rtA = new THREE.WebGLRenderTarget(hw, hh, rtOpts);
    this.rtB = new THREE.WebGLRenderTarget(hw, hh, rtOpts);
    this.rtA.texture.name = 'Anamorphic.rtA';
    this.rtB.texture.name = 'Anamorphic.rtB';
    this.extractMaterial = new THREE.ShaderMaterial({
      name: 'AnamorphicExtract',
      uniforms: { tInput: { value: null }, uTexel: { value: new THREE.Vector2(1 / Math.max(1, w), 1 / Math.max(1, h)) }, uThreshold: { value: cyberAnaThreshold(0, 0) } },
      vertexShader: ANA_VERT, fragmentShader: ANA_EXTRACT_FRAG,
      depthTest: false, depthWrite: false,
    });
    this.blurMaterial = new THREE.ShaderMaterial({
      name: 'AnamorphicBlur',
      uniforms: { tInput: { value: null }, uStep: { value: ANA_BLUR_STEPS[0] } },
      vertexShader: ANA_VERT, fragmentShader: ANA_BLUR_FRAG,
      depthTest: false, depthWrite: false,
    });
    this.fsQuad = new FullScreenQuad(this.extractMaterial);
    this.linkedUniforms = null; // FINAL's uniform block, attached once that pass exists
    this.output = this.rtA;     // even number of blur passes lands back on rtA
    this.blurPasses = ANA_BLUR_STEPS.length;
    this.width = w; this.height = h;
  }

  setSize(w, h) {
    this.width = w; this.height = h;
    const hw = Math.max(2, Math.round(w * 0.5)), hh = Math.max(2, Math.round(h * 0.5));
    this.rtA.setSize(hw, hh);
    this.rtB.setSize(hw, hh);
    this.extractMaterial.uniforms.uTexel.value.set(1 / Math.max(1, w), 1 / Math.max(1, h));
  }

  render(renderer, writeBuffer, readBuffer) {
    const fu = this.linkedUniforms;
    if (fu) {
      syncCyber(fu);
      this.extractMaterial.uniforms.uThreshold.value = fu.uAnaThreshold.value;
    }
    // The fullscreen quad overwrites every pixel, so clearing the target is wasted bandwidth.
    const prevAutoClear = renderer.autoClear;
    renderer.autoClear = false;
    const q = this.fsQuad;
    q.material = this.extractMaterial;
    this.extractMaterial.uniforms.tInput.value = readBuffer.texture;
    renderer.setRenderTarget(this.rtA);
    q.render(renderer);
    q.material = this.blurMaterial;
    let src = this.rtA, dst = this.rtB;
    for (let i = 0; i < ANA_BLUR_STEPS.length; i++) {
      this.blurMaterial.uniforms.tInput.value = src.texture;
      this.blurMaterial.uniforms.uStep.value = ANA_BLUR_STEPS[i];
      renderer.setRenderTarget(dst);
      q.render(renderer);
      const swap = src; src = dst; dst = swap;
    }
    this.output = src;
    if (fu && fu.tStreak.value !== src.texture) fu.tStreak.value = src.texture;
    renderer.autoClear = prevAutoClear;
  }

  dispose() {
    this.rtA.dispose();
    this.rtB.dispose();
    this.extractMaterial.dispose();
    this.blurMaterial.dispose();
    // FullScreenQuad.dispose() frees the module-shared triangle geometry; leave it to the composer.
  }
}

// ── FINAL colour pass ────────────────────────────────────────────────────────────────────────────
const FINAL = {
  uniforms: {
    tDiffuse: { value: null },
    uTime: { value: 0 },
    uSunUV: { value: new THREE.Vector2(0.5, 0.5) },
    uGodRay: { value: 0 },
    uCA: { value: 0 }, // Reduced from 0.15 - less color fringing
    uGrain: { value: 0.03 }, // Reduced from 0.06 - cleaner image
    uVignette: { value: 0.5 }, // Reduced from 0.6 - less darkening
    uDirt: { value: 0 },
    uDirtTex: { value: null },
    uFlash: { value: 0 },
    uHeat: { value: 0 }, uHotspot: { value: new THREE.Vector2(.5, .5) },
    uFlashCol: { value: new THREE.Color(1, 0.5, 0.2) },
    uStorm: { value: 0 },
    uGrade: { value: 1 },
    uNight: { value: 0 },
    uRes: { value: new THREE.Vector2(1, 1) },
    uExposure: { value: 1 }, // renderer.toneMappingExposure owns the exposure
    // ── Round 7 night-city additions ──
    tStreak: { value: null }, // half-res anamorphic streak buffer from AnamorphicPass
    uCyberCA: { value: 0 }, // > 0 pins the radial RGB split by hand; 0 = automatic from uNight
    uCyberAna: { value: 0 }, // > 0 pins the anamorphic add by hand; 0 = automatic from uNight/uStorm
    uCaAmount: { value: 0 }, // derived per frame: 0 by day, 0.0008–0.0020 at night (R9 cap; R8 0.0026)
    uAnaStrength: { value: 0.1 }, // derived per frame: 0.10 by day, 0.28–0.48 across night (R9; R8 0.80)
    uCyberTone: { value: 0.12 }, // derived per frame: 0.12 by day, 1.0 at night (same as R8)
    uScanAmt: { value: 0 }, // derived per frame: 0 by day, 0.014 at night
    uAnaThreshold: { value: 2.0 }, // derived per frame: 2.0 by day, 0.95 at night (R9; R8 0.55; feeds AnamorphicPass)
    uAnaGate: { value: 1 }, // 1 while the AnamorphicPass is enabled; 0 makes FINAL ignore the stored streak
    // ── Round 8 starburst additions ──
    uStarAmt: { value: 0 }, // derived per frame: 0 by day, 0.42 at night (R9; R8 0.62; storm damped)
    uStarThr: { value: 3.6 }, // derived per frame: 3.6 by day, 2.2 linear at night (storm ×1.30)
    uStarStep: { value: STARBURST_STEP }, // vertical tap offset in UV-y (0.0075 ≈ 8 px @1080p), fixed
    uCyberStar: { value: 0 }, // 0 = automatic uStarAmt; > 1e-4 pins the spike weight; < -1e-4 disables
    // ── Round 9 convergence + wet-glass additions ──
    uAnaW: { value: 1.0 }, // tuner: multiplies the automatic anamorphic weight; 0 = no bar (pin still wins)
    uStarW: { value: 1.0 }, // tuner: multiplies the automatic starburst weight; 0 = no spikes (pin still wins)
    uRainLens: { value: 0 }, // derived per frame: 0 by day, 0.55 clear night, 1.0 storm night
    uRainLensW: { value: 1.0 }, // tuner: scales uRainLens; 0 switches the wet-glass block off
    // ── Round 10 white balance / split-tone closure / toe lift / lightning glare ──
    uWarmAmt: { value: 0 }, // derived: 0 by day, 1 clear night, 0.43 storm night (white-balance strength)
    uWarmW: { value: 1.0 }, // tuner: scales uWarmAmt (0 = R9 white balance, 1 = default, 2 = max)
    uToneW: { value: 1.0 }, // tuner: scales the cool shadow split (default weight 0.75; 0 = no cool split)
    uToneWN: { value: 1.0 }, // R11 night-only tuner: scales the cool shadow split at night only (nightGate; 1 = default)
    uToeW: { value: 1.0 }, // tuner: scales the neutral-warm toe lift floors (0 = off, 2 = double)
    uLightning: { value: 0 }, // input 0..1: lightning flash written by main.js from env.flash
    uLightW: { value: 1.0 }, // tuner: scales the lightning glare; 0 switches it off
    // ── Round 11 night top-band roll-off ──
    uTopAmt: { value: 0 }, // derived: 0 by day/dusk/storm, 0.60 clear night (cyberTopRolloffAmount)
    uTopW: { value: 1.0 }, // tuner: scales the roll-off (clamp 0..2.5; 0 = off = R10 night bit-exact)
    uTopHiW: { value: 1.0 }, // tuner: scales the highlight-shoulder protection (clamp 0..2; 0 = none)
  },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `
precision highp float;
varying vec2 vUv;
uniform sampler2D tDiffuse, uDirtTex, tStreak;
uniform float uTime, uGodRay, uCA, uGrain, uVignette, uDirt, uFlash, uGrade, uNight, uStorm, uExposure;
uniform vec2 uSunUV, uRes;
uniform vec3 uFlashCol;
uniform float uHeat;
uniform vec2 uHotspot;
uniform float uCyberCA, uCyberAna, uCaAmount, uAnaStrength, uCyberTone, uScanAmt, uAnaGate;
uniform float uCyberStar, uStarAmt, uStarThr, uStarStep;
uniform float uAnaW, uStarW, uRainLens, uRainLensW;
uniform float uWarmAmt, uWarmW, uToneW, uToeW, uToneWN, uLightning, uLightW;
uniform float uTopAmt, uTopW, uTopHiW;
float h12(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
// R10-RAIN-LIB-BEGIN
// One screen-space layer of water on the lens: a regular grid holding exactly one bead per cell.
// R10 evolution: sliding cells (uSlide > 0.5) use a stick-slip fall curve (ease off the top, run,
// hang, release) and coalesce — the bead grows as it descends while a hashed satellite droplet is
// pulled into its head and absorbed with a short glint pulse. Static cells condense: each bead
// swells slowly, drifts a hair sideways and releases at the end of its cycle. Every length is in
// frame-height units (p = vec2(uv.x * aspect, uv.y)), hashed per cell and animated by uTime only.
// Returns vec4(refractOffset.xy, lensMask, glint). Zero texture taps: the caller takes at most ONE
// tDiffuse tap for both layers.
vec4 rainLayer(vec2 p, vec2 cellDim, float seed, float uSlide, float px){
  vec2 g = p / cellDim;
  vec2 id = floor(g);
  vec2 f = (g - id) * cellDim;
  float h1 = h12(id + vec2(seed, seed * 1.37 + 3.1));
  float h2 = h12(id * 1.7 + vec2(seed + 11.3, seed * 0.71 + 5.7));
  float h3 = h12(id * 2.3 + vec2(seed * 0.53 + 17.9, seed + 23.1));
  float sliding = step(0.5, uSlide);
  float r = mix(0.0045, 0.0095, h3) * mix(0.72, 1.15, sliding);
  float cx = (0.16 + 0.68 * h1) * cellDim.x;
  float headY;
  float trailLen = 0.0;
  float fade = 1.0;
  float merge = 0.0;
  float satX = 0.0;
  float satY = -10.0;
  float satR = 0.0;
  if(sliding > 0.5){
    float speed = 0.017 + 0.032 * h2;
    float raw = fract(uTime * speed + h1 * 7.13 + h2 * 3.7);
    // stick-slip: the bead eases off the top, runs, then hangs before it releases
    float fall = raw * raw * (3.0 - 2.0 * raw);
    // coalescence: the bead grows as it sweeps up smaller droplets on the way down
    merge = smoothstep(0.12, 0.82, raw);
    r *= mix(0.78, 1.34, merge);
    headY = mix(0.60, 0.08, fall) * cellDim.y;
    trailLen = (0.10 + 0.14 * h3) * cellDim.y * mix(0.70, 1.25, merge);
    // satellite droplet: hangs off to the side below the head and is pulled in as merge -> 1
    float close = 1.0 - merge;
    satR = r * (0.30 + 0.10 * h1);
    satX = cx + (h3 - 0.5) * cellDim.x * 0.10 * close;
    satY = headY - (0.012 + 0.014 * h2) * close;
    fade = smoothstep(0.0, 0.10, raw) * (1.0 - smoothstep(0.88, 1.0, raw));
  } else {
    // condensation: beads swell slowly, drift a hair and slide off as they fade
    float grow = fract(uTime * (0.016 + 0.020 * h2) + h1 * 5.7 + h3 * 2.1);
    float gm = smoothstep(0.0, 0.86, grow);
    r *= mix(0.58, 1.22, gm);
    cx += sin(uTime * 0.21 + h1 * 6.2831) * cellDim.x * 0.020 * (0.4 + 0.6 * h2);
    headY = (0.18 + 0.64 * h2) * cellDim.y - smoothstep(0.74, 1.0, grow) * cellDim.y * 0.10;
    fade = smoothstep(0.0, 0.08, grow) * (1.0 - smoothstep(0.90, 1.0, grow));
  }
  float dx = f.x - cx;
  float dy = f.y - headY;
  float q = length(vec2(dx, dy)) / r;
  float aa = clamp(1.6 * px / r, 0.06, 0.5);
  float body = (1.0 - smoothstep(1.0 - aa, 1.0, q)) * fade;
  // Coalescing satellite: a second smaller disc that is absorbed into the head as merge -> 1.
  float sat = 0.0;
  if(sliding > 0.5 && merge < 0.995){
    float sq = length(vec2(f.x - satX, f.y - satY)) / max(satR, 0.00001);
    sat = (1.0 - smoothstep(0.82, 1.0, sq)) * (1.0 - merge) * fade;
  }
  float shape = max(body, sat);
  // Water bead: the sample is flipped in y and pulled outward, so the drop carries an inverted
  // mini-image of the street, strongest at its rim and ~zero in the middle.
  vec2 off = vec2(dx, -dy) * shape * mix(0.85, 1.35, sliding);
  float trail = 0.0;
  if(sliding > 0.5){
    float k = clamp(dy / max(trailLen, 0.0001), 0.0, 1.0);
    float tw = r * mix(0.42, 0.16, k);
    float tm = (1.0 - smoothstep(0.55, 1.0, abs(dx) / max(tw, 0.00001))) * (1.0 - smoothstep(0.80, 1.0, k));
    trail = step(0.0, dy) * tm * fade * (1.0 - shape);
    off.x += dx * 0.9 * trail;
  }
  // Rim ring, lower caustic, one small top-left specular bead and a faint wet-trail glint. As the
  // satellite is absorbed (merge -> 0.80) a short pulse brightens the glint: the wet "blink".
  float ring = shape * smoothstep(0.42, 0.92, q);
  float cau = shape * (1.0 - smoothstep(-0.85, 0.15, dy / max(r, 0.00001)));
  float sd = length(vec2(dx + 0.36 * r, dy - 0.40 * r)) / (r * 0.36);
  float pm = (merge - 0.80) / 0.12;
  float pulse = sliding > 0.5 ? (1.0 + 0.9 * exp(-pm * pm)) : 1.0;
  float glint = (ring * 0.50 + cau * 0.42 + shape * (1.0 - smoothstep(0.35, 1.0, sd)) * 0.85) * pulse + trail * 0.16;
  return vec4(off, max(shape, trail * 0.65), glint);
}
// R10-RAIN-LIB-END
void main(){
  vec2 uv = vUv;
  if(uHeat>0.001){
    vec2 offset=(uv-uHotspot)*vec2(1.8,1.);
    float w=exp(-17.*dot(offset,offset))*uHeat*(1.-smoothstep(-.025,.058,offset.y));
    vec2 roil=sin(uv.yx*vec2(132.,82.)+uTime*vec2(22.,10.)+sin(uv.xy*103.+uTime*8.)*2.5);
    uv+=w*roil*vec2(.00155,.0009);
  }
  vec2 fromCenter = uv - 0.5;
  float r2 = dot(fromCenter, fromCenter);
  vec3 col = texture2D(tDiffuse, uv).rgb;
  // Radial chromatic split. uCA is the legacy knob (main.js keeps it at 0); the night-city lens split is
  // uCaAmount, derived from uNight on the CPU (0 by day, 0.0008–0.0020 at night in R9), and uCyberCA
  // overrides it by hand when non-zero. uStorm eats a little of it because dust is not a lens.
  float caAmt = uCyberCA > 0.00001 ? uCyberCA : uCaAmount;
  float caTot = uCA * r2 * 0.002 + caAmt * (0.5 + r2 * 2.5) * (1.0 - 0.35 * uStorm);
  if(caTot > 0.000001){
    vec2 shift = fromCenter * caTot;
    col.rb = vec2(texture2D(tDiffuse, uv + shift).r, texture2D(tDiffuse, uv - shift).b);
  }
  // R10-RAIN-BEGIN  Wet lens (rain on the glass), v2. Procedural only: 12 stick-slip sliding beads
  // with wet trails that coalesce with a satellite droplet (6x2 cells) + 16 condensing static beads
  // (8x2 cells) = 28 drops, hashed per cell and animated by uTime. Weight uRainLens is derived on
  // the CPU (0 by day, 0.55 clear night, 1.0 storm night) and uRainLensW (default 1, 0 = off)
  // scales it by hand. ONE extra texture2D tap (the inverted refraction inside a bead), taken only
  // where a bead or trail actually covers the pixel: the daylight frame and empty glass pay no
  // sample at all. Glints are cool-white and restrained; the merge pulse is the same tint.
  float rainAmt = uRainLens * clamp(uRainLensW, 0.0, 2.0);
  if(rainAmt > 0.001){
    float asp = uRes.x / max(uRes.y, 1.0);
    vec2 rp = vec2(uv.x * asp, uv.y);
    float rpx = 1.0 / max(uRes.y, 1.0);
    vec4 rSlide = rainLayer(rp, vec2(asp / 6.0, 0.5), 3.7, 1.0, rpx);
    vec4 rStill = rainLayer(rp, vec2(asp / 8.0, 0.5), 9.3, 0.0, rpx);
    float rMask = max(rSlide.z, rStill.z);
    if(rMask > 0.002){
      vec2 rOff = rSlide.xy + rStill.xy;
      vec3 rCol = texture2D(tDiffuse, clamp(uv + vec2(rOff.x / max(asp, 0.1), rOff.y), 0.002, 0.998)).rgb;
      col = mix(col, rCol, clamp(rMask * rainAmt * 0.80, 0.0, 0.72));
      col += vec3(0.60, 0.78, 1.00) * ((rSlide.w + rStill.w) * rainAmt * 0.085);
    }
  }
  // R10-RAIN-END
  // god rays: radial march toward the sun's screen position.
  // The march step has to be bounded and the samples have to stop at the frame edge: with the sun
  // just off-screen the step was larger than the whole frame, so all ten taps clamped onto the same
  // bright sky row and painted solid gold bars across half the image.
  if (uGodRay > 0.001){
    vec3 rays = vec3(0.0);
    vec2 d = clamp((uv - uSunUV) * -0.062, vec2(-0.030), vec2(0.030));
    vec2 p = uv;
    float illum = 1.0;
    for (int i = 0; i < 6; i++){
      p += d;
      float inside = step(0.0, p.x) * step(p.x, 1.0) * step(0.0, p.y) * step(p.y, 1.0);
      vec3 s = texture2D(tDiffuse, clamp(p, 0.001, 0.999)).rgb;
      rays += clamp(s * dot(s, vec3(0.333)) - 0.85, 0.0, 1.75) * illum * inside;
      illum *= 0.84;
    }
    col += rays * 0.055 * uGodRay * vec3(1.0, 0.62, 0.32);
  }
  // Keep light ratios intact. A cool toe and warm shoulder separate the
  // blue steel in shade from the iron oxide in the sun before ACES.
  float lum2 = dot(col, vec3(0.2126, 0.7152, 0.0722));
  float toe = 1.0 - smoothstep(0.02, 0.28, lum2);
  vec3 warm = mix(vec3(1.06,1.0,0.94),vec3(0.98,1.0,1.035),uNight);
  vec3 cold = mix(vec3(0.77,0.975,1.15),vec3(0.9,1.0,1.02),uNight);
  vec3 split = max(mix(vec3(lum2),col,1.065),0.0) * mix(warm,cold,toe);
  split += vec3(0.0018,0.0042,0.0075) * toe;
  col = mix(col,split,uGrade);
  // Night-city split-tone (R10 closure of R8/R9). R9 pushed the shadow side to (0.73, 1.015, 1.33)
  // at 0.98 weight, which is what took night B/R to 2.49 and read cold; v4 closes it out:
  //  1. White balance (uWarmAmt derived: 0 by day, 1 clear night, storm damped): warm the low/mid
  //     tones (fog, steel, sky haze) by (1 + 0.040 wb, 1 - 0.008 wb, 1 - 0.060 wb). Bright neon is
  //     protected 90 % by hiW and magenta signs 65 % by magKeep, so the lift never bleaches a neon
  //     tube or greys out a magenta sign. uWarmW (default 1) scales wb.
  //  2. Split-tone closure: the cool shadow tint keeps its R9 hue but drops to 0.75 weight (uToneW
  //     scales it, 0..2). The 0.92 magenta/amber highlight split is untouched, except cyan-dominant
  //     highlights blend 95 % back to a neutral cool so cyan neon no longer turns blue-violet.
  //  3. Toe lift: the R9 indigo floors (0.0006, 0.0028, 0.0110) / (0.0000, 0.0006, 0.0030) added
  //     blue to every crushed shadow and lifted the broad shadow band; v4 removes them and adds ONE
  //     neutral-warm toe floor (0.0120, 0.0108, 0.0078) on the toe mask (cLum < 0.10), scaled by
  //     uToeW (default 1): crushed blacks lift without blue and without raising the median.
  if (uCyberTone > 0.001){
    float cLum = dot(col, vec3(0.2126, 0.7152, 0.0722));
    float shW = 1.0 - smoothstep(0.015, 0.34, cLum);
    float toeW = 1.0 - smoothstep(0.0, 0.10, cLum);
    float hiW = smoothstep(0.30, 1.00, cLum);
    float warmPix = clamp((col.r - col.b) / (abs(col.r) + abs(col.b) + 0.06) + 0.5, 0.0, 1.0);
    // R10 white balance: warm low/mid tones, protect bright neon (hiW) and magenta signs (magKeep).
    float magKeep = smoothstep(0.03, 0.18, min(col.r, col.b) - col.g);
    float cyanPix = clamp((col.g - col.r) / (col.g + col.r + 0.05), 0.0, 1.0);
    float wb = uWarmAmt * clamp(uWarmW, 0.0, 2.0) * (1.0 - 0.90 * hiW) * (1.0 - 0.65 * magKeep);
    col.r *= 1.0 + 0.040 * wb;
    col.g *= 1.0 - 0.008 * wb;
    col.b *= 1.0 - 0.060 * wb;
    // R10 split-tone closure: R9 cool hue at 0.75 weight (uToneW); hot magenta/amber unchanged;
    // cyan-dominant highlights blend toward neutral so cyan neon stays cyan.
    // Night gate: 0 by day/dusk (R9 cool weight 0.98, no cyan keep, no toe floor -> day and dusk
    // stay the R9 frame), 1 at full night. uNight is the raw caller channel (same as uCyberTone's
    // input); storms keep the closure but uCyberTone already damps it.
    float nightGate = smoothstep(0.08, 0.70, uNight);
    vec3 cool = vec3(0.73, 1.015, 1.33);
    vec3 hot = mix(vec3(1.19, 0.82, 1.24), vec3(1.18, 0.98, 0.70), smoothstep(0.52, 0.92, warmPix));
    float cyanHi = smoothstep(0.25, 0.65, cyanPix) * hiW;
    hot = mix(hot, vec3(1.01, 0.995, 1.03), 0.95 * cyanHi * nightGate);
    float coolW = mix(0.98, 0.75, nightGate);
    // R11 uToneWN: night-only scaling of the cool split (mix(1, ..., nightGate) -> exact at day/dusk).
    float toneN = mix(1.0, clamp(uToneWN, 0.0, 2.0), nightGate);
    vec3 ctint = mix(vec3(1.0), cool, coolW * shW * uCyberTone * clamp(uToneW, 0.0, 2.0) * toneN);
    ctint *= mix(vec3(1.0), hot, 0.92 * hiW * uCyberTone);
    col *= ctint;
    // R10 toe lift: the R9 indigo floors fade out with nightGate (so day/dusk keep the exact R9
    // frame) and are replaced at night by ONE neutral-warm toe floor that lifts crushed blacks
    // without adding blue or lifting the mid-band median (uToeW scales it).
    float legacy = 1.0 - nightGate;
    col += vec3(0.0006, 0.0028, 0.0110) * (shW * uCyberTone * legacy);
    col += vec3(0.0000, 0.0006, 0.0030) * (toeW * uCyberTone * legacy);
    col += vec3(0.0120, 0.0108, 0.0078) * (toeW * uCyberTone * nightGate * clamp(uToeW, 0.0, 2.0));
  }
  // Anamorphic horizontal streaks: blue-cyan additive bar bled sideways out of the bright neon.
  // uAnaGate is 0 whenever the AnamorphicPass is disabled (perf degrade), so the last rendered
  // streak texture is never re-used frozen on screen. R9: uAnaW (default 1) scales the automatic
  // weight only (a pinned uCyberAna still wins); 0 switches the bar off without touching the pass.
  float anaAuto = uAnaStrength * uAnaW;
  float ana = (uCyberAna > 0.0001 ? uCyberAna : anaAuto) * uAnaGate;
  // R10: the streak centre sample is shared between the anamorphic bar and the lightning glare,
  // so the glare costs exactly TWO new taps (the +/- vertical offsets in the lightning block).
  float lightAmt = clamp(uLightning, 0.0, 1.5) * clamp(uLightW, 0.0, 2.0);
  vec3 streakC = vec3(0.0);
  if (ana > 0.001 || lightAmt > 0.001){
    streakC = texture2D(tStreak, uv).rgb;
    if (ana > 0.001) col += streakC * ana;
  }
  // R8-STAR-BEGIN  Cross starburst: short vertical spikes on very bright cores (> uStarThr = 2.2
  // linear in clear night air). Exactly TWO extra full-frame taps of the bloomed HDR frame at
  // +/- uStarStep on UV-y (the centre sample is the frame sample already in col): no new pass, no new render
  // target, no new draw call. uStarAmt is 0 by day (R9: max 0.42 at midnight), so the branch is
  // skipped and the daylight frame fetches nothing extra. uStarW (R9, default 1) scales the
  // automatic weight. uCyberStar: 0 = auto (uStarAmt * uStarW), > 1e-4 pins the weight, < -1e-4 off.
  float star = uCyberStar < -0.0001 ? 0.0 : (uCyberStar > 0.0001 ? uCyberStar : uStarAmt * uStarW);
  if (star > 0.0001){
    vec2 sOff = vec2(0.0, uStarStep);
    vec3 sUp = texture2D(tDiffuse, clamp(uv + sOff, 0.001, 0.999)).rgb;
    vec3 sDn = texture2D(tDiffuse, clamp(uv - sOff, 0.001, 0.999)).rgb;
    float lUp = dot(sUp, vec3(0.2126, 0.7152, 0.0722));
    float lDn = dot(sDn, vec3(0.2126, 0.7152, 0.0722));
    float kUp = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lUp);
    float kDn = smoothstep(uStarThr, uStarThr * 1.55 + 0.10, lDn);
    float sSum = lUp * kUp + lDn * kDn;
    vec3 sHi = sUp * kUp + sDn * kDn;
    // 58 % emitter hue (magenta / amber stars keep their colour) + 42 % cool-white lens tint.
    col += (sHi * 0.22 + vec3(0.72, 0.88, 1.00) * (sSum * 0.16)) * star;
  }
  // R8-STAR-END
  // Dust stratification. The column of air between you and a pixel near the bottom of the frame is
  // far longer than the one to a pixel near the zenith, so the cast has to fall the same way. One
  // tint multiplied over the whole image is what made the old storm read as a sepia filter rather
  // than weather standing over you.
  if (uStorm > 0.001){
    float low = 1.0 - smoothstep(0.06, 0.82, uv.y);
    col = mix(col, col * vec3(1.22, 0.80, 0.44), uStorm * low * 0.34);
    col = mix(col, col * vec3(0.86, 0.74, 0.72), uStorm * (1.0 - low) * 0.22);
  }
  // screen dirt during storms
  if (uDirt > 0.001){
    vec3 dirt = texture2D(uDirtTex, uv * 1.15 + 0.02).rgb;
    col = mix(col, col * vec3(0.72, 0.55, 0.38) + dirt * 0.06, uDirt * 0.8);
  }
  // R10-LIGHTNING-BEGIN  Lightning glare. uLightning (0..1, main.js writes env.flash) feeds a
  // cool-white wide halo taken from the half-res streak buffer: streakC is the anamorphic centre
  // sample shared above, plus exactly TWO new taps at +/- LIGHTNING_STEP (0.012) on UV-y. The
  // streak part is gated by uAnaGate so a disabled anamorphic pass never supplies a stale texture
  // and clamped to 2.5 so a hot core cannot white out the frame; the analytic radial + upper-frame
  // lift keeps a minimum glare even when the sky flash did not clear the streak threshold (at
  // lightAmt 1: ~0.04 linear at frame centre, ~0.02 at the top edge, ~0.005 at the corners).
  // uLightW scales the whole block (0 = off). Zero cost when uLightning = 0.
  if (lightAmt > 0.001){
    vec2 lStep = vec2(0.0, 0.012);
    vec3 lUp = texture2D(tStreak, clamp(uv + lStep, 0.001, 0.999)).rgb;
    vec3 lDn = texture2D(tStreak, clamp(uv - lStep, 0.001, 0.999)).rgb;
    vec3 lGlare = min((streakC * 0.5 + (lUp + lDn) * 0.25) * uAnaGate, vec3(2.5));
    float lLum = dot(lGlare, vec3(0.2126, 0.7152, 0.0722));
    vec2 lc = (uv - 0.5) * vec2(uRes.x / max(uRes.y, 1.0), 1.0);
    float lRad = 1.0 - smoothstep(0.18, 1.10, length(lc));
    float lSky = smoothstep(0.20, 0.95, uv.y);
    col += lGlare * (0.22 * lightAmt);
    col += vec3(0.78, 0.90, 1.03) * (lightAmt * (0.005 + 0.015 * lSky + 0.020 * lRad + 0.010 * min(lLum, 1.5)));
  }
  // R10-LIGHTNING-END
  // R11-TOP-BEGIN  Night top-band roll-off (R11, m3). uTopAmt is derived on the CPU from
  // uNight/uStorm (exactly 0 by day and dusk, 0 in a storm, 0.60 at clear night) and uTopW
  // (default 1, 0 = off) scales it, so the whole block is skipped at topAmt <= 1e-4: day and dusk
  // run the exact R10 arithmetic. Purely procedural, ZERO texture taps (FINAL stays at 11):
  //  1. vertical weight: smooth ramp uv.y 0.50 -> 0.98 (mean ~70% over the top third);
  //  2. soft top-corner vignette: ellipse pinned to the top edge, +22% at the corners;
  //  3. highlight shoulder: max channel above 0.35..1.30 linear keeps up to 85% of its value
  //     (uTopHiW scales the protection) so neon signs, stars and firework cores stay lit;
  //  4. pedestal: the rolled-off energy blends toward 1.5x the R10 toe floor instead of zero,
  //     so the already-dark upper sky does not crush.
  float topAmt = uTopAmt * clamp(uTopW, 0.0, 2.5);
  if (topAmt > 0.0001){
    float topV = smoothstep(0.50, 0.98, uv.y);
    vec2 topC2 = vec2((uv.x - 0.5) * 1.10, uv.y - 0.38);
    float topCv = smoothstep(0.56, 0.92, length(topC2));
    float topMask = topV * (1.0 + 0.22 * topCv);
    float topPeak = max(col.r, max(col.g, col.b));
    float topKeep = clamp(smoothstep(0.35, 1.30, topPeak) * clamp(uTopHiW, 0.0, 2.0), 0.0, 1.0);
    float topRoll = clamp(topAmt * topMask, 0.0, 0.90) * (1.0 - 0.85 * topKeep);
    col = col * (1.0 - topRoll) + vec3(0.0180, 0.0162, 0.0117) * topRoll;
  }
  // R11-TOP-END
  // vignette - stronger for more cinematic feel
  col *= clamp(1.0 - r2 * uVignette * mix(1.45, 0.85, uNight), 0.0, 1.5);
  // launch flash / color bias — a bias, not a whiteout: the frame has to keep its structure
  col = mix(col, col * vec3(1.35, 0.78, 0.58) + uFlashCol * 0.18, uFlash);
  // Night-only holographic scanline + drifting holo noise. uRes.y is the physical row count, so the
  // raster stays one line per four pixels; the rolling envelope hides the pattern in motion and the
  // signed holo noise is banded. Worst case is 0.72 + 0.28*0.5 = 0.86 of uScanAmt <= 0.012 linear.
  if (uScanAmt > 0.0001){
    float sl = 0.5 + 0.5 * sin(uv.y * uRes.y * 1.5708 + uTime * 7.0);
    float roll = 0.62 + 0.38 * sin(uv.y * 17.0 - uTime * 1.6);
    col *= 1.0 - uScanAmt * 0.72 * sl * roll;
    float holo = h12(vec2(floor(uv.y * 240.0), floor((uv.x + uTime * 0.11) * 48.0))) - 0.5;
    col += holo * uScanAmt * 0.28;
  }
  // film grain, scaled by luminance so a night frame never fills with grey snow
  float g = h12(uv * (uRes + uTime * 60.0)) - 0.5;
  col += g * uGrain * (0.06 + 0.54 * clamp(lum2 * 2.4, 0.0, 1.0));
  // exposure adjustment
  col *= uExposure;
  gl_FragColor = vec4(col, 1.0);
}`,
};

// Deterministic dirt canvas: the old makeDirtTexture() called Math.random() 4 200 times, so two boots
// drew two different screen-dirt layers and no capture could be repeated bit-for-bit. mulberry32 with
// a fixed seed keeps the same look (420 orange specks, r 1–15 px) and makes the layer reproducible.
function mulberry32(seed) {
  let a = seed | 0;
  return function () {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeDirtTexture() {
  const s = 512, c = document.createElement('canvas'); c.width = c.height = s;
  const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, s, s);
  const rnd = mulberry32(0x5EED7A11);
  for (let i = 0; i < 420; i++) {
    const x = rnd() * s, y = rnd() * s, r = 1 + rnd() * 14;
    const grad = g.createRadialGradient(x, y, 0, x, y, r);
    grad.addColorStop(0, `rgba(${140 + rnd() * 80 | 0},100,60,${0.05 + rnd() * 0.16})`);
    grad.addColorStop(1, 'rgba(0,0,0,0)');
    g.fillStyle = grad; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  return t;
}

export function createPost(renderer, scene, camera, quality, w, h) {
  // Four samples of MSAA on a half-float buffer is four times the blend bandwidth on every
  // triangle in the scene, and the effect composer then resamples that buffer anyway. The edges
  // come back from the FXAA pass at the end for a twentieth of the cost.
  const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType });
  const composer = new EffectComposer(renderer, rt);
  composer.addPass(new RenderPass(scene, camera));
  if (quality.ssao) {
    // The beauty pass is now the geometry source for contact darkening, so its render target has to
    // publish depth as a texture. EffectComposer keeps two buffers and the pass chain ends on an odd
    // number of swapping passes, so readBuffer alternates between them every frame: both need their
    // own attachment or half the frames would multiply onto an untouched buffer.
    for (const buf of [composer.renderTarget1, composer.renderTarget2]) {
      const d = new THREE.DepthTexture(buf.width, buf.height);
      d.format = THREE.DepthFormat;
      d.type = THREE.UnsignedIntType;
      buf.depthTexture = d;
    }
    // Contact darkening at half resolution. AO is a low-frequency signal with a blur on top of it,
    // so a full-resolution buffer bought nothing but three million extra samples a frame.
    const ssao = atScale(new DepthAOpass(camera, w, h), 0.5);
    // kernelRadius is in view-space metres; min/maxDistance are normalised over cameraNear..Far,
    // and with a 9 000 m far plane one metre of depth is 1/9000 of the range. The old band (0.00004
    // / 0.0014) was 0.36 m … 12.6 m of linear depth, which a 0.65 m kernel can never reach: the map
    // came back uniformly white and the beauty frame was bit-identical with the pass on and off.
    // 2 cm … 3 m is what a 1.2 m hemisphere actually produces, and it is the difference between a
    // gate that stands on the plaza and one that floats over it.
    ssao.kernelRadius = 1.4; ssao.minDistance = 0.000002; ssao.maxDistance = 0.00035;
    composer.addPass(ssao);
  }
  // Bloom mips are by definition blurry, so the chain starts at a quarter of the frame's pixels
  // rather than its full size — the same four bright hull pixels, at a quarter the bandwidth.
  // The three knobs (strength/threshold/radius) stay owned by main.js; this pass never writes them.
  const bloom = atScale(new UnrealBloomPass(new THREE.Vector2(w, h), quality.bloomStrength, 0.55, 1.5), 0.5);
  composer.addPass(bloom);
  // Anamorphic streaks read the bloomed HDR frame (neon cores are already hot there) and publish a
  // half-res texture that FINAL adds back. It never swaps buffers, so FINAL still reads the beauty frame.
  const anamorphic = new AnamorphicPass(w, h);
  composer.addPass(anamorphic);
  const finalPass = new ShaderPass(FINAL);
  finalPass.uniforms.uDirtTex.value = makeDirtTexture();
  finalPass.uniforms.uRes.value.set(w, h);
  anamorphic.linkedUniforms = finalPass.uniforms;
  finalPass.uniforms.tStreak.value = anamorphic.output.texture;
  // The derived cyber floats follow uNight/uStorm in the same frame main.js writes them. Hooking the
  // FINAL render (not only the AnamorphicPass) keeps them in sync even if the streak pass is disabled.
  const finalRender = finalPass.render.bind(finalPass);
  finalPass.render = (r, writeBuffer, readBuffer, deltaTime, maskActive) => {
    syncCyber(finalPass.uniforms);
    finalPass.uniforms.uAnaGate.value = anamorphic.enabled ? 1 : 0;
    return finalRender(r, writeBuffer, readBuffer, deltaTime, maskActive);
  };
  composer.addPass(finalPass);
  composer.addPass(new OutputPass());
  // D3D restricts the explicit bias used for FXAA to [-16,16).
  const fxaa = new ShaderPass({ ...FXAAShader, fragmentShader: FXAAShader.fragmentShader.replaceAll('-100.0','-16.0') });
  const setFxaa = (w, h) => fxaa.uniforms.resolution.value.set(1 / Math.max(1, w), 1 / Math.max(1, h));
  fxaa.setSize = setFxaa;
  composer.addPass(fxaa);
  return {
    composer, bloom, ssao: quality.ssao ? composer.passes[1] : null, final: finalPass, fxaa,
    setSize(w, h) {
      // EffectComposer caches the renderer's pixel ratio at construction, so a resize or an
      // auto-degrade that changes it has to re-publish it or the buffers stay at the old area.
      composer.setPixelRatio(renderer.getPixelRatio());
      composer.setSize(w, h);
      // WebGLRenderTarget.setSize() re-sizes the colour texture and leaves depthTexture.image behind
      // at the old size, and the renderer refuses to bind a depth attachment that disagrees with its
      // render target. Re-publish it here rather than letting the renderer heal the buffer.
      for (const buf of [composer.renderTarget1, composer.renderTarget2]) {
        const d = buf.depthTexture;
        if (d) {
          d.image.width = buf.width;
          d.image.height = buf.height;
          d.needsUpdate = true;
        }
      }
      finalPass.uniforms.uRes.value.set(w * composer._pixelRatio, h * composer._pixelRatio);
    },
  };
}
