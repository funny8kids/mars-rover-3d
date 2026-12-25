#!/usr/bin/env python3
"""Build out/sky.js (Round 10 sky v4) from the R9 baseline src/world/sky.js.

Every patch is an exact, single-occurrence replacement: the script fails loudly if the baseline
does not match, so it is deterministic and safe to re-run (two runs -> identical sha256).

What changes vs R9 (src/world/sky.js, sha256 f7da51f6...1a66):
  1. header comment;
  2. +5 uniforms (declared + initialised): uRain=1, uCloud=1, uDomeH=1, uShowProg=0, uHaloW=1.
     The original 7 + uGlowW/uShow/uFlash keep their names/order/defaults; SKY_VS, geometry,
     material options, envScene and setSun() stay byte-identical;
  3. glowAt(azg) helper (the same 10 lobes/weights as R9's dome) + showPal(program) helper;
  4. nightF hoisted above the base sky (same expression, same value);
  5. rain-night low cloud deck (+2 fbm3 call sites): two-octave wind-drifted cover, horizon slot
     open, composited over stars/Milky Way/aurora/moons/orbital arc (occlusion), lit from below
     by the 10-lobe city glow (in-cloud light pollution), by the show level and by uFlash;
  6. rain curtains (vn only): distant falling rain shafts + glow-lit mist foot;
  7. light dome reshaped for night: band top 0.172 -> 0.112, tail 0.345 -> 0.205, upper taper
     gCap (1 - 0.40*smoothstep) — all blended by nightF so dusk keeps R9's dome exactly;
     uDomeH scales the height;
  8. uShow v2: 3-harmonic azimuth wave + breathing + program palette tint + in-cloud glow;
  9. moon halo: 22 deg ice ring + tight corona inside the moon branch (uHaloW);
 10. cloudFlash = max(R9 veil mask, rain-cloud cover) inside the unchanged uFlash bound.
"""
import os, hashlib, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MYDIR, '..', '..', '..'))
BASE = os.path.join(REPO, 'src', 'world', 'sky.js')
OUT = os.path.join(MYDIR, 'out', 'sky.js')
EXPECT_BASE_SHA = 'f7da51f6454e76c9f1a2a25b3939c419288e68767b0ab9b932e8b750eeaf1a66'

PATCHES = []

# ── 1. header ────────────────────────────────────────────────────────────────────────────────────
PATCHES.append((
'// Round 9 — "Rainy Neon Night" sky v3. Same interface, same 7 original uniforms, same Mars',
'''// Round 10 — "Rainy Neon Night" sky v4 = R9 sky v3 + rain-night weather, lower dome top, halo.
// v4 adds on top of every R9 layer documented below:
//   * rain-night low cloud deck (uRain / uCloud, +2 fbm3 call sites): wind-drifted two-octave
//     cover, open in the horizon slot, composited over stars / Milky Way / aurora / moons /
//     orbital arc (rainy-night occlusion) and lit from below by the same 10 city-glow lobes
//     (in-cloud light pollution) + uShow + uFlash;
//   * distant rain curtains + glow-lit mist foot (vn only, drifting downwind with uTime);
//   * light dome reshaped at night: band top 0.172 -> 0.112, scatter tail 0.345 -> 0.205 and an
//     upper-band taper gCap — lowers the top of a low-camera frame (T/B), dusk keeps R9 exactly;
//     uDomeH (default 1) scales the dome height;
//   * uShow v2: 3-harmonic azimuth wave + vertical breathing + palette tint by uShowProg
//     (0 = A cyan, 1 = B magenta, 2 = C white-hot) + show-lit cloud deck;
//   * uHaloW (default 1): 22° lunar ice halo + tight corona inside the existing moon branch.
// The original 7 uniforms + uGlowW/uShow/uFlash keep their R9 names, order and defaults; at
// uShow = 0 the R9 show terms and every v4 show factor reduce to exactly 1.0.
// Round 9 — "Rainy Neon Night" sky v3. Same interface, same 7 original uniforms, same Mars'''))

# ── 2. new uniform declarations ──────────────────────────────────────────────────────────────────
PATCHES.append((
'''uniform float uFlash;    // R9: lightning flash 0..1 (sky/cloud/horizon lift, max +0.33)
''',
'''uniform float uFlash;    // R9: lightning flash 0..1 (sky/cloud/horizon lift, max +0.33)
uniform float uRain;     // R10: rain-night layer master 0..1 (cloud deck + rain curtains + drizzle)
uniform float uCloud;    // R10: low rain-cloud cover multiplier (1 = authored, 0 = clear night)
uniform float uDomeH;    // R10: night light-dome height scale (1 = R10 reshaped dome; <=1 lower)
uniform float uShowProg; // R10: show program palette 0 = A cyan, 1 = B magenta, 2 = C white-hot
uniform float uHaloW;    // R10: moon halo weight (22° ice ring + corona; 1 = authored, 0 = off)
'''))

# ── 3. helpers: glowAt + showPal ─────────────────────────────────────────────────────────────────
PATCHES.append((
'''float glowLobe(float az, float az0, float w){
  float da = mod(az - az0 + 3.14159265, 6.2831853) - 3.14159265;
  return exp(-(da * da) / (w * w));
}
''',
'''float glowLobe(float az, float az0, float w){
  float da = mod(az - az0 + 3.14159265, 6.2831853) - 3.14159265;
  return exp(-(da * da) / (w * w));
}

// R10: the 10-lobe light-pollution colour at azimuth azg — the exact R9 dome lobes/weights
// (sum 3.539). Reused by the horizon dome and by the cloud/rain layers (in-cloud glow).
vec3 glowAt(float azg){
  vec3 c = vec3(0.0);
  c += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.529;
  c += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.500;
  c += vec3(1.00, 0.56, 0.16) * glowLobe(azg, 1.83, 0.24) * 0.229;
  c += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.267;
  c += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.539;
  c += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.332;
  c += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.291;
  c += vec3(0.22, 0.86, 1.00) * glowLobe(azg, 4.97, 0.25) * 0.229;
  c += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.332;
  c += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.291;
  return c;
}

// R10 uShow v2: show program palette (0 = A cyan tide, 1 = B magenta storm, 2 = C white-hot).
// Applied only as a mix(1, showPal, k*showL) tint, so at uShow = 0 it is exactly 1.0.
vec3 showPal(float pr){
  float p = clamp(pr, 0.0, 2.0);
  vec3 a = vec3(0.72, 1.12, 1.20);
  vec3 b = vec3(1.26, 0.76, 1.22);
  vec3 c = vec3(1.24, 1.14, 1.00);
  return mix(mix(a, b, clamp(p, 0.0, 1.0)), c, clamp(p - 1.0, 0.0, 1.0));
}
'''))

# ── 3b. periodic value noise for the seamless rain-shaft ring ─────────────────────────────────────
PATCHES.append((
'''float fbm2(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }''',
'''// R10 periodic value noise: p.x wraps every nx lattice cells (azimuth-in-turns * nx), so the
// rain-shaft field closes seamlessly across az ±180°. Same 4 h21 taps as vn().
float pvn(vec2 p, float nx){
  vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  float x0 = mod(i.x, nx), x1 = mod(i.x + 1.0, nx);
  return mix(mix(h21(vec2(x0, i.y)), h21(vec2(x1, i.y)), f.x),
             mix(h21(vec2(x0, i.y + 1.0)), h21(vec2(x1, i.y + 1.0)), f.x), f.y);
}
float fbm2(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }'''))

# ── 4. nightF hoisted above the base sky ─────────────────────────────────────────────────────────
PATCHES.append((
'''  float sunHeight = uSunDir.y;
  float dayF = uDay;
''',
'''  float sunHeight = uSunDir.y;
  float dayF = uDay;
  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);   // R10: also read by the rain-night deck
  float rainNight = 1.0 - smoothstep(-0.12, 0.05, sunHeight); // == environment nightF (edge order kept ascending for GLSL): 0 at dusk, 1 deep night
'''))
PATCHES.append((
'''  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);
  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);
''',
'''  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);
'''))

# ── 5. rain-night cloud deck (computed before the celestial layers, composited after them) ───────
PATCHES.append((
'''  float showL = clamp(uShow, 0.0, 1.0);
  float flashL = clamp(uFlash, 0.0, 1.0);
''',
'''  float showL = clamp(uShow, 0.0, 1.0);
  float flashL = clamp(uFlash, 0.0, 1.0);

  // ── R10 rain-night low cloud deck ─────────────────────────────────────────────────────────────
  // Wind-drifted two-octave fbm3 cover on a unit-height projection (cells keep their size
  // overhead). It opens a clean horizon slot (el < ~2.5°) so the neon skyline stays clear and
  // closes over the dome; rainW is night-gated and storm-gated, so day / dusk / dust storm keep
  // their R9 sky bit-for-bit (rainW = 0 -> cCover = 0 -> nothing composited).
  float rainW = clamp(uRain, 0.0, 1.0) * rainNight * (1.0 - smoothstep(0.05, 0.65, uStorm));
  float cloudW = clamp(uCloud, 0.0, 1.5) * rainW;
  float azr = atan(d.z + 0.00000001, d.x + 0.00000001);
  vec3 glowN = glowAt(azr) * (1.0 / 3.539);                 // normalised light-pollution colour
  vec3 showTint = mix(vec3(1.0), showPal(uShowProg), 0.60 * showL);
  float cCover = 0.0;                                       // 0..1 cloud opacity at this pixel
  vec3 cCol = vec3(0.0);
  if (cloudW > 0.002 && y > 0.028) {
    vec2 cbase = d.xz / max(y + 0.110, 0.110);
    float cf1 = fbm3(vec2(cbase.x * 0.42, cbase.y * 1.15) + vec2(uTime * 0.010, uTime * 0.004));  // +1 fbm
    // 2-octave detail from vn only: keeps the low-elevation projection below Nyquist (a third
    // fbm octave would reach ~1 cell/px near el 3-5° and shimmer in motion).
    vec2 cdet = vec2(cbase.x * 2.60 + 5.1, cbase.y * 4.50 + 1.7) - vec2(uTime * 0.030, 0.0);
    float cf2 = 0.62 * vn(cdet) + 0.38 * vn(cdet * 2.03 + 3.7);
    float dens = cf1 * 0.70 + cf2 * 0.30;
    float env = smoothstep(0.036, 0.105, y) * (0.94 + 0.06 * smoothstep(0.20, 0.62, y));
    float cov = smoothstep(0.24, 0.40, dens + 0.08 * env) * env;
    // a moon break: the rain deck thins around the moon (uMoonDir) so the disc and its 22° halo
    // read through the overcast, with a silver-lined rim where the cloud edge catches moonlight.
    vec3 mn = normalize(uMoonDir);
    float mbrk = smoothstep(0.90, 0.968, dot(d, mn)) * clamp(uMoonF, 0.0, 1.0);   // full <15°, zero >26°
    cov *= 1.0 - 0.82 * mbrk;
    // Cloud shading: density dsh drives the body (thick belly scatters more light), the underside
    // weight under = light from the city below (el 3-12°), and the 10-lobe glow + a broad warm
    // city bounce light it. Thick cloud tops stay dark; the show lifts it (uShow v2).
    float dsh = smoothstep(0.28, 0.76, dens);
    float under = exp(-max(y - 0.03, 0.0) * 6.0);
    float showLit = 1.0 + showL * (0.60 + 0.40 * sin(azr * 3.0 - uTime * 2.1));
    vec3 glowWarm = glowN * vec3(1.30, 0.97, 0.60);
    vec3 cityAmb = vec3(0.050, 0.038, 0.032) * (0.50 + 0.50 * under);
    vec3 lit = (glowWarm * 2.20 + cityAmb) * showTint * (0.34 + 0.90 * under) * (0.42 + 0.58 * dsh) * showLit;
    vec3 body = mix(vec3(0.016, 0.013, 0.011), vec3(0.062, 0.047, 0.035), dsh) * (0.72 + 0.28 * cf2);
    cCol = body * (0.52 + 0.48 * dsh) + lit * 0.55;
    cCol += vec3(0.16, 0.20, 0.32) * (mbrk * (1.0 - mbrk) * 1.8) * (0.4 + 0.6 * cf2);
    cCover = clamp(cov * cloudW, 0.0, 0.96);
  }
'''))

# ── 6. cloud composite after the high dust veils (before the tableland) ──────────────────────────
PATCHES.append((
'''    cloudFlash = cover * fade;     // R9 flash: the same veil field is lit from inside (max +0.15)
  }
''',
'''    cloudFlash = cover * fade;     // R9 flash: the same veil field is lit from inside (max +0.15)
  }

  // R10: the rain-cloud deck sits over the celestial layers and is lit from inside by lightning.
  if (cCover > 0.002) {
    sky = mix(sky, cCol, cCover);
    cloudFlash = max(cloudFlash, cCover);
  }
'''))

# ── 7. moon halo (inside the existing uMoonF branch) ─────────────────────────────────────────────
PATCHES.append((
'''    float halo = pow(mdot, 900.0) * 0.55 + pow(mdot, 60.0) * 0.10 + pow(mdot, 7.0) * 0.022;
    sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;
''',
'''    float halo = pow(mdot, 900.0) * 0.55 + pow(mdot, 60.0) * 0.10 + pow(mdot, 7.0) * 0.022;
    sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;
    // R10: 22° lunar ice halo (cos 22° = 0.9272, ±2.2°) + tight corona; cool-white ring with a
    // slightly warm inner rim toward the moon. Cloud cover composites over it further down.
    float h22r = (mdot - 0.9272) / 0.0135;
    float h22 = exp(-h22r * h22r);
    float hcor = pow(mdot, 480.0) * 0.28;
    vec3 hCol = mix(vec3(0.52, 0.64, 0.94), vec3(0.95, 0.88, 0.78), smoothstep(0.9272, 0.9480, mdot) * 0.55);
    sky += hCol * (h22 * 0.130 + hcor) * uMoonF * clamp(uHaloW, 0.0, 2.0) * (1.0 - smoothstep(0.05, 0.70, uStorm));
'''))

# ── 8. glow dome: reshape (night-blended) + uShow v2 ─────────────────────────────────────────────
PATCHES.append((
'''  if (y < 0.345) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.054, 0.172, y));
    float gt = (1.0 - smoothstep(0.143, 0.345, y)) * smoothstep(0.107, 0.148, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = vec3(0.0);
    gcol += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.529; // amber   · refinery  az  17° · primary ×0.74
    gcol += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.500; // cyan    · gate      az  72° · primary ×0.74
    gcol += vec3(1.00, 0.56, 0.16) * glowLobe(azg, 1.83, 0.24) * 0.229; // amber   ·           az 105° · secondary ×0.52
    gcol += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.267; // violet  ·           az 110° · secondary ×0.54
    gcol += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.539; // magenta · twin      az 141° · primary ×0.74
    gcol += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.332; // violet  ·           az 216° · secondary ×0.58
    gcol += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.291; // blue    ·           az 264° · secondary ×0.56
    gcol += vec3(0.22, 0.86, 1.00) * glowLobe(azg, 4.97, 0.25) * 0.229; // cyan    ·           az 285° · secondary ×0.52
    gcol += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.332; // rose    ·           az 305° · secondary ×0.58
    gcol += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.291; // amber   ·           az 345° · secondary ×0.56
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    float gShow = 1.0 + 0.55 * showL * sin(azg * 4.0 - uTime * 2.4);  // R9 show: azimuth wave
    sky += gcol * (gy + gt * 0.30) * gsh * gAct * max(uGlowW, 0.0) * gShow;
  }
''',
'''  // R10 reshaping: at night the band top drops 0.172 -> 0.112 (el ~6.4°) and the scatter tail
  // 0.345 -> 0.205 (el ~11.8°) with an upper-band amplitude taper gCap, so a low-camera frame's
  // top third stops washing out while the bright horizon band (el 0-4°) is untouched. All of it
  // is blended by nightF (duskF = 0 at night, nightF = 0 at dusk) so dusk keeps R9's dome exactly.
  // uDomeH scales the night dome height (m14 knob: 0.85-1.10).
  float dh = mix(1.0, clamp(uDomeH, 0.5, 1.5), rainNight);
  float gTop = mix(0.172, 0.112, rainNight) * dh;
  float gTail = mix(0.345, 0.205, rainNight) * dh;
  if (y < gTail) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(mix(0.054, 0.034, rainNight) * dh, gTop, y));
    float gt = (1.0 - smoothstep(mix(0.143, 0.092, rainNight) * dh, gTail, y))
             * smoothstep(mix(0.107, 0.058, rainNight) * dh, mix(0.148, 0.090, rainNight) * dh, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = glowAt(azg);
    float gCap = 1.0 - 0.40 * rainNight * smoothstep(0.036 * dh, gTop, y);
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    // R10 uShow v2: 3-harmonic azimuth wave (R9's 4-cycle at 0.44 + 7-cycle + 2-cycle), vertical
    // breathing and palette tint by program. At uShow = 0 every factor is exactly 1.0 (R9 line).
    float gBreath = 1.0 + 0.16 * showL * sin(uTime * 1.7 + azg * 2.0);
    float gShow = 1.0 + showL * (0.44 * sin(azg * 4.0 - uTime * 2.4)
                               + 0.20 * sin(azg * 7.0 - uTime * 3.7 + 1.3)
                               + 0.14 * sin(azg * 2.0 + uTime * 1.1));
    vec3 gTint = mix(vec3(1.0), showPal(uShowProg), 0.50 * showL * (0.5 + 0.5 * sin(azg * 3.0 - uTime * 1.8)));
    sky += gcol * gTint * (gy + gt * 0.30) * gBreath * gsh * gAct * max(uGlowW, 0.0) * gShow * gCap;
  }
'''))

# ── 9. rain curtains after the dome, before the dust ─────────────────────────────────────────────
PATCHES.append((
'''  // Dust load by altitude. The column of air you look through is many times longer at the horizon
''',
'''  // ── R10 distant rain curtains ────────────────────────────────────────────────────────────────
  // Two drifting layers of vertical rain shafts between cloud base and horizon (vn only, no
  // fbm): in front of the city glow they read as grey-blue veils tinted by the lobes behind
  // them, with a brighter mist foot where the shaft meets the horizon air. Night + rain only.
  if (rainW > 0.002 && y > 0.004 && y < 0.230) {
    // integer turns around the circle (azr/2pi * N) keep the shaft noise seamless at az ±180°.
    float uaz = azr * 0.15915494 + 0.5;
    float rsh1 = pvn(vec2(uaz * 24.0 + uTime * 0.045, y * 2.3 - uTime * 0.55), 24.0);
    float rsh2 = pvn(vec2(uaz * 64.0 - uTime * 0.035, y * 3.6 - uTime * 0.95), 64.0);
    float shaft = smoothstep(0.50, 0.84, rsh1 * 0.62 + rsh2 * 0.38);
    float rslot = smoothstep(0.004, 0.018, y) * (1.0 - smoothstep(0.070, 0.185, y));
    float ramt = shaft * rslot * rainW;
    vec3 rCol = vec3(0.034, 0.038, 0.046) + glowN * (1.10 + 0.50 * showL);
    sky = mix(sky, rCol, clamp(ramt * 0.62, 0.0, 0.62));
    // glow-lit mist foot where a shaft meets the horizon air
    sky += (glowN * 0.90 + vec3(0.020, 0.023, 0.030)) * (ramt * exp(-max(y, 0.0) * 14.0) * 0.34) * (1.0 + 0.5 * showL);
  }

  // Dust load by altitude. The column of air you look through is many times longer at the horizon
'''))

# ── 10. createSky uniforms ───────────────────────────────────────────────────────────────────────
PATCHES.append((
'''      uGlowW: { value: 1.0 }, uShow: { value: 0 }, uFlash: { value: 0 },
''',
'''      uGlowW: { value: 1.0 }, uShow: { value: 0 }, uFlash: { value: 0 },
      uRain: { value: 1.0 }, uCloud: { value: 1.0 }, uDomeH: { value: 1.0 },
      uShowProg: { value: 0.0 }, uHaloW: { value: 1.0 },
'''))

def main():
    base = open(BASE, encoding='utf-8').read()
    h = hashlib.sha256(base.encode('utf-8')).hexdigest()
    if h != EXPECT_BASE_SHA:
        print('baseline sha mismatch:', h, 'expected', EXPECT_BASE_SHA); sys.exit(1)
    s = base
    for i, (a, b) in enumerate(PATCHES):
        n = s.count(a)
        if n != 1:
            print(f'patch {i} count={n}: {a[:70]!r}'); sys.exit(1)
        s = s.replace(a, b)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(s)
    print('wrote', os.path.relpath(OUT, REPO), len(s.encode()), hashlib.sha256(s.encode()).hexdigest())

if __name__ == '__main__':
    main()
