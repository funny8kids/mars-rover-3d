#!/usr/bin/env python3
"""Build out/post.js (Round 10 post v4) from src/fx/post.js (R9 post v3) by exact anchored edits.

Every edit asserts that its anchor occurs exactly once in the source, so the build is deterministic
and cannot silently patch the wrong block. Run: python3 .ultramath/smy30sq63/m7/scripts/build_v4.py
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
SRC = os.path.join(REPO, 'src', 'fx', 'post.js')
OUT = os.path.join(ROOT, 'out', 'post.js')

HEADER = r'''// RED STARBASE · Round 10 "Rainy Night Showcase" — cyberpunk night-city post chain, v4.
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

'''

NEW_CURVES = r'''// Drop inventory pinned by the selftest and the report: the FINAL shader tiles the frame with one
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

'''

NEW_SYNC = r'''  u.uRainLens.value = cyberRainLensAmount(night, storm);
  u.uWarmAmt.value = cyberWhiteBalanceAmount(night, storm);
  u.uAnaW.value = finiteWeight(u.uAnaW.value);
  u.uStarW.value = finiteWeight(u.uStarW.value);
  u.uRainLensW.value = finiteWeight(u.uRainLensW.value);
  u.uWarmW.value = finiteWeight(u.uWarmW.value);
  u.uToneW.value = finiteWeight(u.uToneW.value);
  u.uToeW.value = finiteWeight(u.uToeW.value);
  u.uLightW.value = finiteWeight(u.uLightW.value);
  // uLightning is caller-owned (main.js writes env.flash): heal NaN/negative only, keep a tuned
  // value; the shader clamps the upper end at 1.5.
  u.uLightning.value = Number.isFinite(u.uLightning.value) ? Math.max(0, u.uLightning.value) : 0;
'''

NEW_UNIFORMS = r'''    uRainLensW: { value: 1.0 }, // tuner: scales uRainLens; 0 switches the wet-glass block off
    // ── Round 10 white balance / split-tone closure / toe lift / lightning glare ──
    uWarmAmt: { value: 0 }, // derived: 0 by day, 1 clear night, 0.43 storm night (white-balance strength)
    uWarmW: { value: 1.0 }, // tuner: scales uWarmAmt (0 = R9 white balance, 1 = default, 2 = max)
    uToneW: { value: 1.0 }, // tuner: scales the cool shadow split (default weight 0.75; 0 = no cool split)
    uToeW: { value: 1.0 }, // tuner: scales the neutral-warm toe lift floors (0 = off, 2 = double)
    uLightning: { value: 0 }, // input 0..1: lightning flash written by main.js from env.flash
    uLightW: { value: 1.0 }, // tuner: scales the lightning glare; 0 switches it off
'''

NEW_DECL = r'''uniform float uAnaW, uStarW, uRainLens, uRainLensW;
uniform float uWarmAmt, uWarmW, uToneW, uToeW, uLightning, uLightW;'''

NEW_RAIN_LIB = r'''// R10-RAIN-LIB-BEGIN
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
// R10-RAIN-LIB-END'''

NEW_RAIN_BLOCK = r'''  // R10-RAIN-BEGIN  Wet lens (rain on the glass), v2. Procedural only: 12 stick-slip sliding beads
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
'''

NEW_TONE_BLOCK = r'''  // Night-city split-tone (R10 closure of R8/R9). R9 pushed the shadow side to (0.73, 1.015, 1.33)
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
    vec3 ctint = mix(vec3(1.0), cool, coolW * shW * uCyberTone * clamp(uToneW, 0.0, 2.0));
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
'''

NEW_ANA_BLOCK = r'''  float anaAuto = uAnaStrength * uAnaW;
  float ana = (uCyberAna > 0.0001 ? uCyberAna : anaAuto) * uAnaGate;
  // R10: the streak centre sample is shared between the anamorphic bar and the lightning glare,
  // so the glare costs exactly TWO new taps (the +/- vertical offsets in the lightning block).
  float lightAmt = clamp(uLightning, 0.0, 1.5) * clamp(uLightW, 0.0, 2.0);
  vec3 streakC = vec3(0.0);
  if (ana > 0.001 || lightAmt > 0.001){
    streakC = texture2D(tStreak, uv).rgb;
    if (ana > 0.001) col += streakC * ana;
  }
'''

NEW_LIGHTNING_BLOCK = r'''  // R10-LIGHTNING-BEGIN  Lightning glare. uLightning (0..1, main.js writes env.flash) feeds a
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
'''


def replace_slice(text, start_marker, end_marker, new, include_end=False):
    a = text.index(start_marker)
    assert text.count(start_marker) == 1, 'start marker not unique: %r' % start_marker[:60]
    b = text.index(end_marker, a)
    assert text.count(end_marker) == 1, 'end marker not unique: %r' % end_marker[:60]
    if include_end:
        b += len(end_marker)
    return text[:a] + new + text[b:]


def main():
    src = open(SRC, encoding='utf-8').read()
    out = src

    # 1. header comment (keep the import block at the top; replace everything from the old header
    #    down to the atScale helper)
    marker = '// EffectComposer.setSize() re-sizes every pass'
    assert out.count(marker) == 1
    imports = out[:out.index('// RED STARBASE')]
    assert imports.startswith("import * as THREE from 'three';\n") and 'DepthAOpass' in imports
    out = imports + HEADER + out[out.index(marker):]

    # 2. RAIN_LENS + new curves/constants (replace the R9 RAIN_LENS block)
    a = out.index('// Drop inventory pinned by the selftest and the report:')
    b = out.index('// Publish the nine derived floats onto the FINAL uniform block.')
    out = out[:a] + NEW_CURVES + out[b:]

    # 3. syncCyber block
    out = replace_slice(out,
        '  u.uRainLens.value = cyberRainLensAmount(night, storm);\n',
        '  u.uRainLensW.value = finiteWeight(u.uRainLensW.value);\n}\n',
        NEW_SYNC + '}\n', include_end=True)

    # 4. FINAL uniform block: append the six R10 keys
    anchor = '    uRainLensW: { value: 1.0 }, // tuner: scales uRainLens; 0 switches the wet-glass block off\n'
    assert out.count(anchor) == 1
    out = out.replace(anchor, NEW_UNIFORMS)

    # 5. FINAL uniform declarations
    anchor = 'uniform float uAnaW, uStarW, uRainLens, uRainLensW;'
    assert out.count(anchor) == 1
    out = out.replace(anchor, NEW_DECL)

    # 6. rain lib
    out = replace_slice(out, '// R9-RAIN-LIB-BEGIN', '// R9-RAIN-LIB-END', NEW_RAIN_LIB, include_end=True)

    # 7. rain block
    out = replace_slice(out, '  // R9-RAIN-BEGIN', '  // R9-RAIN-END\n', NEW_RAIN_BLOCK, include_end=True)

    # 8. cyber split-tone block
    out = replace_slice(out,
        '  // Night-city split-tone (R8: harder cyan-magenta split and deeper cyan-blue shadows).\n',
        '  // Anamorphic horizontal streaks: blue-cyan additive bar bled sideways out of the bright neon.\n',
        NEW_TONE_BLOCK)

    # 9. anamorphic block: shared streak sample
    out = replace_slice(out,
        '  float anaAuto = uAnaStrength * uAnaW;\n',
        '  // R8-STAR-BEGIN',
        NEW_ANA_BLOCK)

    # 10. lightning block before the vignette
    anchor = '  // vignette - stronger for more cinematic feel\n'
    assert out.count(anchor) == 1
    out = out.replace(anchor, NEW_LIGHTNING_BLOCK + anchor)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(out)
    print('wrote', OUT, len(out), 'bytes', out.count('\n'), 'lines',
          'sha256', hashlib.sha256(out.encode()).hexdigest()[:16])


if __name__ == '__main__':
    main()
