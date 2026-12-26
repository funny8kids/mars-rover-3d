#version 100
precision highp float;
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;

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
uniform float uRingGain;
uniform float uShowRefl;
uniform float uFireworkGain;
uniform float uBurst;
uniform float uShow;
uniform float uShowPhase;
uniform vec3 uShowTint;
uniform vec3 uBurstTint;
uniform vec2 uBurstDir;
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
  float ringAmt = clamp(uRingGain, 0.0, 4.0);
  float showReflW = clamp(uShowRefl, 0.0, 4.0);
  float fwAmt = clamp(uFireworkGain, 0.0, 4.0);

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
  // R11: uRingGain trims the rain rings (+ their mirror wobble) only; the
  // landing sparkle below stays on uRipple × uGlint.  uRingGain = 1 is R10.
  rip *= ringAmt;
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
  float shr = sh * showReflW;
  float sph = clamp(uShowPhase, 0.0, 1.0);
  float waveD = fract(sph - r * 0.010) - 0.5;
  float sWave = exp(-waveD * waveD * 49.0);
  float sBeat = 0.5 + 0.5 * sin(sph * 12.5663706);
  float sBoost = 0.28 + 0.26 * sBeat + 0.55 * sWave;
  neon *= 1.0 + shr * sBoost;
  neon += uShowTint * (shr * (0.18 + 0.62 * sWave) * mirror * (0.05 + 0.92 * fresR) * radial * reflLvl * 0.16);

  // ④b firework burst reflection (R11) — every term carries uBurst, so the
  //     default uBurst = 0 is the exact R10 baseline: puddle flood + mirrored
  //     burst column along the camera → burst azimuth + world-cell glitter.
  float bst = clamp(uBurst, 0.0, 1.0) * fwAmt;
  if (bst > 0.0005) {
    vec2 bto = uBurstDir - uCamPos.xz;
    vec2 bdir = bto / max(length(bto), 1.0);
    float bfront = smoothstep(-0.18, 0.42, dot(dir, bdir));
    float bth = dir.x * bdir.y - dir.y * bdir.x + wob * 1.6;
    float bx = bth / max(0.16 * spreadW, 0.004);
    float bx2 = bx * bx;
    float bcore = exp(-bx2);
    float bhalo = exp(-bx2 * 0.085);
    float bprof = 0.55 * bcore * bcore + 0.62 * bcore + 0.42 * bhalo;
    float bFres = 0.05 + 0.92 * fresR;
    float bBase = bst * mirror * bFres * radial * reflLvl;
    vec3 burst = uBurstTint * (bBase * (0.26 + 0.22 * deep + 0.30 * bfront * bprof));
    vec2 gq = p / 2.4;
    vec2 gid = floor(gq);
    vec2 gf = fract(gq) - 0.5;
    float gh = hash12(gid + vec2(9.1, 3.7));
    vec2 gc = (vec2(fract(gh * 11.3), fract(gh * 7.1)) - 0.5) * 0.5;
    vec2 gd2 = (gf - gc) * 2.4;
    float gd = length(gd2);
    float tw = 0.5 + 0.5 * sin(t * (4.0 + 7.0 * gh) + gh * 6.2831853);
    float glit = exp(-gd * gd * 180.0) * tw * tw * tw;
    burst += uBurstTint * (glit * bBase * (0.45 + 0.55 * deep) * 0.80);
    neon += burst;
  }

  // ⑤ wet asphalt film + puddle sky glow (+ damp shoreline fringe)
  float duskMix = clamp(uDusk * (1.0 - uNight), 0.0, 1.0);
  vec3 skyC = mix(uSkyCol, uDuskCol, duskMix);
  float sheen = (0.30 + 0.70 * filmN) * (0.55 + 0.45 * flatness) * (0.35 + 0.65 * fres);
  vec3 base = skyC * (sheen * wetLvl * (1.0 - 0.55 * clamp(uDay, 0.0, 1.0)) * (0.11 + 0.035 * damp));
  float dome = (0.35 + 0.65 * filmN) * (puddle * 0.55 + deep * 0.65 + damp * 0.12) * (0.30 + 0.70 * fres);
  vec3 skyRefl = skyC * (dome * wetLvl * 0.42);

  vec3 col = (neon + rippleCol + base + skyRefl) * (edge * uGain);
  gl_FragColor = vec4(col, 1.0);
}
