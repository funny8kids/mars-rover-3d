import * as THREE from 'three';

const SKY_VS = `
varying vec3 vDir;
void main(){
  vDir = normalize(position);
  vec4 wp = modelMatrix * vec4(position,1.0);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0);
}`;
// Round 11 — "Finale" sky v5 = R10 sky v4 + cloud ceiling curtain, distant in-cloud sheet
// lightning, halo v2 and a sky-side night top-band rolloff. v5 adds on top of every R10
// layer documented below (all night-gated by rainNight, storm-gated by (1-smoothstep(0.05,
// 0.65,uStorm)) and reduced to R10 exactly by the new keys):
//   * cloud ceiling: a second larger billow field (+1 fbm3 call site) thickens the
//     overcast above el ~5 deg with a deep warm-grey body (R/B ~ 1.5) and a faint city-glow
//     underside; scaled by uTopW (default 1; 0 removes every uTopW term -> R10 night);
//   * night top-band rolloff: multiplicative upper-dome trim above el ~3.5 deg with a
//     warm-grey tint (blue dimmed slightly more) — horizon slot (y < 0.06) and city-glow
//     band keep R10 values; scaled by uTopW;
//   * distant in-cloud sheet lightning: two deterministic uTime cycles
//     (5.3 s / 8.9 s) fire wide pale-blue sheets inside the cloud deck with a fast attack
//     and a re-strike; hashed azimuth/altitude, show-program tinted, scaled by uSheetW
//     (default 1; 0 = off);
//   * halo v2 under the existing uHaloW weight (0..2, still linear): 22 deg ring core + broad
//     cool skirt + crisp inner rim + faint 20 deg forward-scatter wash, and the cloud silver
//     rim now also scales with uHaloW (uHaloW=0 = all lunar halo off).
// R10's 15 uniforms keep their names, order and defaults; uTopW/uSheetW are appended.
//
// Round 10 — "Rainy Neon Night" sky v4 = R9 sky v3 + rain-night weather, lower dome top, halo.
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
// Round 9 — "Rainy Neon Night" sky v3. Same interface, same 7 original uniforms, same Mars
// performance (sun disc/glow, lunar maria, wind-sheared dust veils, tableland rim, storm dust
// and billows) and the same celestial bodies as Round 8 (13° ringed gas giant, 26°-tilted orbital
// arc with 120 beads + 4 station zones, second moon, 3 aurora curtains, brighter Milky Way with
// its two-scale dust lane, three nebulae, sparse meteors). Round 9 adds:
//   * 10-azimuth city-glow dome re-weighted to 0.623× R8 (primary 17°/72°/141° kept as strong
//     peaks at ×0.74; secondary lobes ×0.52–0.58) with a slightly lower vertical extent
//     (band top 0.172, tail 0.345) so the horizon stops washing out;
//   * uGlowW (default 1.0): total glow-dome weight multiplier, tunable at runtime;
//   * uShow (default 0, 0..1 night-show level): orbital-ring bead pulse wave, station-zone
//     pulse, aurora ×(1+0.75·show) + travelling brightness ripple, glow-dome azimuth wave;
//   * uFlash (default 0, 0..1 lightning): night-gated cool-white lift on sky + horizon band +
//     cloud/haze interior, bounded to 0.33 scalar add (<= 0.35 cap).
// The R8 layers follow unchanged:
//   1. the ringed gas giant enlarged 9° → 12.95° across at az −128.66°, el 23.62°: cloud belts,
//      storm oval, polar hoods, terminator, cyan limb haze, and a 30.2°-wide tilted ring with a
//      Cassini gap, a thin outer division and fine ringlets — night clear, day ghost, storm swallowed;
//   2. a celestial orbital-ring arc: great circle peaking due west at el 26.0° (ring plane tilted
//      26° from the horizon), 1.2° band, cyan-white + amber twin rails, 120 twinkling beads and
//      4 station zones (all on the visible half-arc) — drawn after planet/moons, storm swallowed,
//      10 % day ghost;
//   3. a second warm-grey moon (Ø 2.2°) at az 105°, el 44°;
//   4. a denser two-layer star field, a brighter Milky Way (+60 %) with a hot core and a two-scale
//      dark dust lane, and three low-altitude magenta / cyan / violet nebulae;
//   5. ten horizon city-glow domes: the R7 eight ×1.3 brighter and ×1.3 taller plus new
//      105°/285°, in y ∈ [−0.02, 0.19] with a 30 % scatter tail out to y ≈ 0.39;
//   6. three taller, wider aurora curtains (cyan-green → violet, flowing);
//   7. sparse shooting stars (one 2 s streak every 7 s);
//   8. all of it driven by the existing uniforms only — nightF from uSunDir.y, storm from uStorm.
// New fbm cost vs R7: exactly +1 call site (rift2 in the Milky Way dust lane). Planet, rings,
// orbital arc, second moon, aurora, glows, beads and meteors use vn/h21/sin only. GLSL1-safe
// (float literals, no arrays, no mat2, atan guarded with 1e-8).
const SKY_FS = `
precision highp float;
varying vec3 vDir;
uniform vec3 uSunDir;
uniform vec3 uMoonDir;
uniform float uMoonF;
uniform float uDay;      // 0 night .. 1 noon, already dimmed by dust
uniform float uDayRaw;   // the sun's true altitude, so the dust can still light the air
uniform float uStorm;
uniform float uTime;
uniform float uGlowW;    // R9: total city-glow dome weight multiplier (default 1.0)
uniform float uShow;     // R9: night-show level 0..1 (ring/aurora/glow pulses; 0 = baseline)
uniform float uFlash;    // R9: lightning flash 0..1 (sky/cloud/horizon lift, max +0.33)
uniform float uRain;     // R10: rain-night layer master 0..1 (cloud deck + rain curtains + drizzle)
uniform float uCloud;    // R10: low rain-cloud cover multiplier (1 = authored, 0 = clear night)
uniform float uDomeH;    // R10: night light-dome height scale (1 = R10 reshaped dome; <=1 lower)
uniform float uShowProg; // R10: show program palette 0 = A cyan, 1 = B magenta, 2 = C white-hot
uniform float uHaloW;    // R10: moon halo weight (22° ice ring + corona; 1 = authored, 0 = off)
uniform float uTopW;     // R11: night cloud-ceiling + top-band rolloff weight (1 = authored, 0 = R10 night)
uniform float uSheetW;   // R11: distant in-cloud sheet-lightning weight (1 = authored, 0 = off)

float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){
  vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y);
}
// R10 periodic value noise: p.x wraps every nx lattice cells (azimuth-in-turns * nx), so the
// rain-shaft field closes seamlessly across az ±180°. Same 4 h21 taps as vn().
float pvn(vec2 p, float nx){
  vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  float x0 = mod(i.x, nx), x1 = mod(i.x + 1.0, nx);
  return mix(mix(h21(vec2(x0, i.y)), h21(vec2(x1, i.y)), f.x),
             mix(h21(vec2(x0, i.y + 1.0)), h21(vec2(x1, i.y + 1.0)), f.x), f.y);
}
float fbm2(vec2 p){ float s=0.,a=.5; for(int i=0;i<5;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }
float fbm3(vec2 p){ float s=0.,a=.5; for(int i=0;i<3;i++){ s+=a*vn(p); p*=2.07; a*=.5;} return s; }

// Ridgelines are sampled on a circle in azimuth, so the silhouette closes on itself without a seam.
// smoothstep flattens the summits: Martian horizon features are table mesas, not triangular peaks.
float mesa(float a, float seed, float f){
  vec2 p = vec2(cos(a), sin(a)) * f;
  float h = vn(p + seed) + vn(p * 2.3 + seed + 7.0) * 0.40 + vn(p * 5.7 + seed + 19.0) * 0.13;
  return smoothstep(0.30, 0.78, h / 1.53);
}

// Gaussian lobe around one azimuth, wrapped to [-pi, pi] so the seam at ±180° is invisible.
float glowLobe(float az, float az0, float w){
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

// One aurora curtain: a vertical sheet whose lower edge undulates with azimuth and time and
// whose brightness is broken into rays. w is the azimuth half-width, hgt the vertical e-fold.
float auroraCurtain(float az, float y, float az0, float w, float h0, float hgt, float seed){
  float da = mod(az - az0 + 3.14159265, 6.2831853) - 3.14159265;
  float aw = exp(-(da * da) / (w * w));
  if (aw < 0.004) return 0.0;
  float y0 = h0 + 0.055 * sin(az * 4.2 + uTime * 0.13 + seed) + 0.026 * sin(az * 10.0 - uTime * 0.08 + seed * 2.0);
  float h = y - y0;
  float body = smoothstep(0.0, 0.026, h) * exp(-max(h, 0.0) / hgt);
  // R8: the ray field drifts sideways with uTime so the curtain reads as flowing.
  float ray = 0.40 + 0.60 * vn(vec2(az * 11.5 + seed + uTime * 0.055, uTime * 0.040 + seed + y * 1.4));
  // R9: uShow (0..1) adds a travelling brightness ripple along the curtain (x1.0..1.25); the
  // R8 drift phase above is untouched, so changing uShow never steps the pattern.
  float ash = clamp(uShow, 0.0, 1.0);
  return aw * body * ray * (1.0 + 0.25 * ash * sin(az * 6.0 - uTime * 2.2 + seed));
}

// R8 orbital-ring station zone: 1 inside [a0-hw, a0+hw] along the ring arc, 0 outside, wrapped
// to [-pi, pi] so the seam at +-180 deg is invisible.
float orbZone(float a, float a0, float hw){
  float da = mod(a - a0 + 3.14159265, 6.2831853) - 3.14159265;
  return 1.0 - smoothstep(hw * 0.72, hw, abs(da));
}

// R11 distant in-cloud sheet lightning: one deterministic cycle (period cyc seconds). Each
// window hashes an azimuth and an altitude inside the cloud deck and fires a wide pale sheet
// with a fast attack, a re-strike at ~0.18 s and an exponential decay (active 0.85 s).
// Returns 0..1 envelope x spatial lobe; uTime is the only time source (no random, no Date).
float sheetFlash(float t, float cyc, float seed, float azr, float y, float dsh){
  float tc = t / cyc;
  float k = floor(tc);
  float lt = (tc - k) * cyc;
  if (lt > 0.85) return 0.0;
  float r1 = h21(vec2(k, seed + 1.7));
  float r2 = h21(vec2(k, seed + 5.3));
  float r3 = h21(vec2(k, seed + 9.1));
  float az0 = (r1 * 2.0 - 1.0) * 3.14159265;
  float y0 = 0.115 + 0.150 * r2;
  float lobe = glowLobe(azr, az0, 0.36 + 0.22 * r2);
  float dy = (y - y0) / 0.090;
  float band = exp(-dy * dy);
  float p1 = exp(-lt * 6.5) + 0.70 * exp(-max(lt - 0.18, 0.0) * 8.0) * step(0.18, lt);
  float att = smoothstep(0.0, 0.035, lt);
  return (0.45 + 0.55 * r3) * lobe * band * p1 * att * (0.35 + 0.65 * dsh);
}

void main(){
  vec3 d = normalize(vDir);
  float y = clamp(d.y, -1.0, 1.0);

  // A warm atmospheric band falls off quickly into a blue mineral sky.
  // Ground-level shots usually see just the bottom 20 degrees of the dome.
  float sunHeight = uSunDir.y;
  float dayF = uDay;
  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);   // R10: also read by the rain-night deck
  float rainNight = 1.0 - smoothstep(-0.12, 0.05, sunHeight); // == environment nightF (edge order kept ascending for GLSL): 0 at dusk, 1 deep night
  float twilight = smoothstep(-0.17,0.11,sunHeight);
  float duskF = twilight * (1.0 - smoothstep(0.08,0.43,sunHeight));
  vec3 zen = mix(vec3(0.001,0.004,0.013),vec3(0.027,0.123,0.208),dayF);
  vec3 hor = mix(vec3(0.042,0.076,0.113),vec3(1.06,0.585,0.318),twilight);
  hor = mix(hor,vec3(1.26,0.306,0.092),duskF);
  vec3 mid = mix(vec3(0.009,0.024,0.054),vec3(0.223,0.351,0.45),dayF);
  mid = mix(mid,vec3(0.435,0.20,0.16),duskF*0.63);
  vec3 sky = mix(hor,mid,smoothstep(0.038,0.34,y));
  sky = mix(sky,zen,smoothstep(0.185,0.75,y));
  sky = mix(sky,hor*0.48,1.0-smoothstep(-0.16,0.0,y));

  // sun disc + glow
  float sdot = max(dot(d, uSunDir), 0.0);
  // 0.99985/0.99993 puts the disc's hard edge at acos → 0.99°, ramping from 0.68°, instead of the
  // old band's 1.52°→2.14°. The sun on Mars is 0.35–0.7° across; at 4.2° wide the disc was six times
  // its real size and was the frame's biggest emitter by pixels even when it only clipped a corner:
  // raycasting the blown histogram cell by cell (tools/clip-attribution-probe.mjs) puts 49 of 120 and
  // 70 of 119 blown cells of the day/tap:motor clip frame on the sky sphere itself (that pose, sampled
  // twice at HEAD), and that is a lower bound — the dome is drawn with depthWrite off, so a cell where
  // some geometry is nearer gets credited to that geometry even where the sky is what painted it.
  // After the cut the same vantage, re-passed twice on the bytes that ship, holds 18 and 20 of 32 / 34
  // blown cells (tools/logs/cell-attribution-2026-09-27.txt; the pass-to-pass drift is the post chain's
  // grain, which src/fx/post.js:124-125 hashes against elapsed time, not the dome). What is left
  // there is the glow tail below, not the disc. The 66-frame pair
  // (clip-sweep-2026-09-27-baseline-head.log → -working-after.log) takes day/pad:motor 1.5 → 0.2 and
  // day/tap:motor 0.7 → 0.2; day/pad:launch reads 0.3 on both sides of that pair, so whatever it is,
  // it is not the disc, and it is under the 0.5 bar either way.
  float disc = smoothstep(0.99982, 0.999915, sdot);
  // The old corona spread 0.30 out to a 20-degree radius on top of a 0.10 hemisphere-wide wash,
  // so the sun read as a white hole rather than a disc with a rim.
  // 0.9/0.22 → 0.62/0.165. The 66-frame census (clip-sweep-2026-09-28.log) has exactly one red frame,
  // day/pad:launch at clip 0.9 % against the 0.5 % bar, and cdp-clip-owner-probe.mjs says those 138 px
  // are this term, not a mesh: hiding the only 3.2x1.55 panel in frame moves 138 -> 136, and rotating
  // the same pose 90 deg away from the sun moves it to 0. The disc itself stays at 5.0 (it is ~3 px
  // wide and a sun is allowed to be bright) — what was too wide is the halo that reads as a white plate
  // around it. The tail keeps its shape, only the radius where it clears the tone-mapped white point
  // shrinks.
  float glow = pow(sdot, 560.0) * 0.47 + pow(sdot, 44.0) * 0.26 + pow(sdot, 5.0) * 0.17;
  vec3 sunCol = mix(vec3(1.0, 0.55, 0.28), vec3(1.0, 0.87, 0.72), dayF);
  // 5.0, not 22.0. The disc only has to clear the tone-mapped white point (ACES is at 0.99 by 4.0), and
  // UnrealBloomPass puts the *excess* over its threshold into the mip chain — so at 22 the sun painted a
  // third of the frame from a position outside the frame altogether. Measured at the motor-pad vantage
  // (sun 53° off-axis, i.e. not visible), against the bloom that existed then (day threshold 2.9):
  // 12.3 % of the sample blown with the disc at 22, 2.3 % with the pass switched off, 5.2 % at half
  // strength — the disc was the bloom's fuel, not the ground.
  // The 2.9 it was measured against is gone: main.js:2566 now lerps the threshold 6.0 → 0.42 with
  // nightF, so at noon the disc at 5.0 no longer feeds the pass at all. What survives here is the
  // second half of that finding — a disc has to stay near the white point or the *sky* around it is the
  // next thing that gets veiled. The 1.5 % the old note ended on is gone: its 187 pixels were the
  // gantry's sunlit grey metal (fixed in world/assets.js, desun()), and the corona-and-disc remainder
  // is what the smaller disc above is for.
  sky += sunCol * (disc * 5.0 + glow) * (0.47 * twilight + dayF * 0.56) * (1.0 - duskF * 0.15);
  // Forward scattering off suspended fines. Clearing the disc away with the day factor also threw
  // away the only thing that made a dust storm read as *dust* rather than brown fog: the sun still
  // shines through a Martian storm, it just smears into a wide sheath around itself. This is lit by
  // the sun's real altitude, so it survives the dimming rather than going out with it.
  float aureole = pow(sdot, 6.0) * 0.75 + pow(sdot, 1.8) * 0.30;
  sky += vec3(1.0, 0.56, 0.24) * aureole * uStorm * uDayRaw * (1.0 - smoothstep(0.55, 1.0, uStorm) * 0.45);

  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);
  // R9 show / flash drivers. At uShow = 0 and uFlash = 0 every layer is at its R9 baseline.
  float showL = clamp(uShow, 0.0, 1.0);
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
  float ceilA = 0.0;                                        // R11 cloud-ceiling opacity
  vec3 ceilCol = vec3(0.0);                                 // R11 cloud-ceiling radiance
  float sheetA = 0.0;                                       // R11 sheet-lightning envelope
  if (cloudW > 0.002 && y > 0.028) {
    vec2 cbase = d.xz / max(y + 0.110, 0.110);
    float cf1 = fbm3(vec2(cbase.x * 0.42, cbase.y * 1.15) + vec2(uTime * 0.010, uTime * 0.004));  // +1 fbm
    // 2-octave detail from vn only: keeps the low-elevation projection below Nyquist (a third
    // fbm octave would reach ~1 cell/px near el 3-5° and shimmer in motion).
    vec2 cdet = vec2(cbase.x * 2.60 + 5.1, cbase.y * 4.50 + 1.7) - vec2(uTime * 0.030, 0.0);
    float cf2 = 0.62 * vn(cdet) + 0.38 * vn(cdet * 2.03 + 3.7);
    float dens = cf1 * 0.70 + cf2 * 0.30;
    // R11 cloud ceiling: a second, larger slow billow field (+1 fbm3) that closes
    // the upper dome and gives the overcast readable structure above the R10 deck.
    float cf3 = fbm3(vec2(cbase.x * 0.24 + 3.7, cbase.y * 0.66 + 1.9) + vec2(-uTime * 0.007, uTime * 0.0025));  // +1 fbm
    float bill = cf3 * 0.58 + dens * 0.42;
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
    cCol += vec3(0.16, 0.20, 0.32) * (mbrk * (1.0 - mbrk) * 1.8) * (0.4 + 0.6 * cf2) * clamp(uHaloW, 0.0, 2.0);
    cCover = clamp(cov * cloudW, 0.0, 0.96);
    // R11 cloud ceiling: billows thicken with elevation (el > ~5 deg), keeping the low
    // horizon slot (y < 0.05) and the R10 deck untouched. The body is a deep warm grey
    // (R/B ~ 1.5) so the darkened top stays in the R10 cloud hue, never drifting blue.
    float ceilK = clamp(uTopW, 0.0, 2.0);
    float ceilY = smoothstep(0.092, 0.250, y + 0.060 * (cf3 - 0.5));
    ceilA = clamp(ceilY * (0.40 + 0.60 * smoothstep(0.30, 0.66, bill)) * cloudW * ceilK, 0.0, 0.90);
    ceilCol = mix(vec3(0.009, 0.007, 0.0055), vec3(0.036, 0.028, 0.021), smoothstep(0.32, 0.72, bill)) * (0.62 + 0.38 * cf2);
    ceilCol += glowWarm * vec3(1.0, 0.97, 0.82) * 0.085 * (1.0 - smoothstep(0.11, 0.26, y)) * showTint * showLit;
    ceilCol += vec3(0.10, 0.13, 0.20) * (mbrk * (1.0 - mbrk) * 1.4) * clamp(uHaloW, 0.0, 2.0) * (0.4 + 0.6 * cf2);
    // R11 distant in-cloud sheet lightning: two staggered deterministic cycles.
    sheetA = (sheetFlash(uTime, 5.3, 11.0, azr, y, dsh) + 0.80 * sheetFlash(uTime + 2.7, 8.9, 23.0, azr, y, dsh))
           * cloudW * clamp(uSheetW, 0.0, 2.0);
  }

  // ── 1. Ringed gas giant ────────────────────────────────────────────────────────────────────
  // R8: dir = normalize(−0.60, 0.42, −0.75) → az −128.66°, el 23.62°. Gnomonic radius R = 0.1135
  // = tan(6.48°) → angular diameter 2·atan(R) = 12.95° (R7 was 9.0°). Ring spans 1.34R → 2.38R →
  // outer angular diameter 30.2° (R7 19.5°). The tangent frame is built from the fixed direction;
  // pp is the gnomonic offset from disc centre. occ carries how much sky the planet + ring cover so
  // stars/nebula/aurora behind it are occluded. Only pixels within ~17° of centre (pd > 0.955,
  // ≈1.7 % of the dome) enter the branch.
  float occ = 0.0;
  float giantVis = stormClear * (0.11 + 0.89 * nightF);
  vec3 Pdir = normalize(vec3(-0.60, 0.42, -0.75));
  float pd = dot(d, Pdir);
  if (pd > 0.955 && giantVis > 0.004) {
    vec3 Px = normalize(cross(vec3(0.0, 1.0, 0.0), Pdir));
    vec3 Py = cross(Pdir, Px);
    vec2 pp = vec2(dot(d, Px), dot(d, Py)) / max(pd, 0.86);
    float R = 0.1135;                                   // tan(6.48°) angular radius, 12.95° across
    float rr = length(pp);

    // planet disc: normal of the unit sphere at this gnomonic offset
    float pa = 1.0 - smoothstep(R * 0.985, R * 1.008, rr);
    vec3 pcol = vec3(0.0);
    if (pa > 0.002) {
      vec2 q = pp / R;
      vec2 qr = vec2(q.x * 0.951 + q.y * 0.309, -q.x * 0.309 + q.y * 0.951); // 18° axis tilt
      float qz = sqrt(max(1.0 - dot(q, q), 0.0));
      // latitude with slight curl so the clouds read as flowing belts, not flat stripes
      float lat = qr.y + 0.085 * sin(qr.x * 3.4 + 1.2) + 0.035 * sin(qr.x * 7.7 + 0.4);
      float b1 = vn(vec2(lat * 4.6 + 2.3, 0.37));
      float b2 = vn(vec2(lat * 11.5 + 6.1, 1.91));
      float b3 = vn(vec2(lat * 26.0 + 9.7, 2.63));
      float band = b1 * 0.49 + b2 * 0.33 + b3 * 0.18;
      vec3 cA = vec3(0.82, 0.56, 0.36);                 // amber cream zone
      vec3 cB = vec3(0.13, 0.36, 0.53);                 // deep teal belt
      vec3 cC = vec3(0.57, 0.16, 0.49);                 // magenta storm
      pcol = mix(cB, cA, smoothstep(0.30, 0.62, band));
      pcol = mix(pcol, cC, smoothstep(0.62, 0.86, band) * 0.58);
      // R8: one great storm oval + darkened polar hoods (no extra texture fetch, q-space only)
      float spot = 1.0 - smoothstep(0.10, 0.24, length(qr - vec2(-0.30, 0.16)));
      pcol = mix(pcol, vec3(0.86, 0.46, 0.24), spot * 0.46);
      pcol *= 1.0 - 0.24 * smoothstep(0.54, 0.96, abs(qr.y));
      vec3 nrm = vec3(q, qz);
      float ndl = dot(nrm, normalize(vec3(-0.52, 0.36, 0.58)));  // artistic key: crescent to the left
      float lit = smoothstep(-0.22, 0.44, ndl);
      float limb = pow(1.0 - qz, 3.0);
      pcol *= 0.042 + 0.900 * lit;                      // faint night side; 0.90 keeps the 2× larger
                                                        // disc near the night bloom threshold (mean ~0.40)
      pcol += vec3(0.20, 0.62, 0.95) * limb * (0.15 + 0.85 * lit) * 0.55; // cyan limb haze
    }

    // ring: intersect the view ray with the ring plane through the planet centre (D = 1 in R units)
    vec3 nr = normalize(vec3(0.0, -0.82, 0.57));        // tilted so the near half arcs below centre
    vec3 u = vec3(pp, 1.0);
    float s = nr.z / max(dot(nr, u), 0.06);
    vec3 xp = u * s;
    vec3 dx = xp - vec3(0.0, 0.0, 1.0);
    float bx = dx.x;
    float by = dx.y * nr.z - dx.z * nr.y;               // ring-plane basis e2 = (0, nr.z, -nr.y)
    float rho = sqrt(bx * bx + by * by) / R;
    float rn = (rho - 1.34) / 1.04;                     // 0..1 across the ring (1.34R → 2.38R)
    float rede = smoothstep(0.0, 0.05, rn) * (1.0 - smoothstep(0.95, 1.0, rn));
    float rgap = smoothstep(0.030, 0.075, abs(rn - 0.56));  // Cassini-style gap, ~0 across its core
    float rgap2 = 0.30 + 0.70 * smoothstep(0.012, 0.038, abs(rn - 0.875)); // thin outer division
    float rb1 = vn(vec2(rn * 22.0, 7.3));
    float rb2 = vn(vec2(rn * 55.0, 2.9));
    float rb3 = vn(vec2(rn * 126.0, 4.7));              // fine ringlets
    float rpat = 0.40 + 0.60 * (rb1 * 0.46 + rb2 * 0.32 + rb3 * 0.22);
    float ringA = rede * (0.03 + 0.97 * rgap) * rgap2 * rpat * 0.95;
    float rlit = 0.55 + 0.45 * smoothstep(-0.6, 0.6, dot(nr, normalize(vec3(-0.52, 0.36, 0.58))));
    vec3 ringCol = mix(vec3(0.36, 0.48, 0.70), vec3(0.94, 0.78, 0.56), 0.30 + 0.60 * rb1) * rlit;
    // near half (xp.z < 1) crosses in front of the disc; far half is hidden by the sphere
    float front = 1.0 - step(1.0, xp.z);
    float rf = ringA * front;
    float rb = ringA * (1.0 - front) * (1.0 - pa);
    float trans = 1.0;
    vec3 acc = vec3(0.0);
    trans *= 1.0 - rb; acc += ringCol * rb;
    trans *= 1.0 - pa; acc += pcol * pa;
    trans *= 1.0 - rf; acc += ringCol * rf;
    float ga = (1.0 - trans) * giantVis;
    sky = mix(sky, acc / max(1.0 - trans, 0.0001), ga);
    occ = ga;
  }

  // ── 2. Stars, Milky Way, nebulae (night) ──────────────────────────────────────────────────
  if(nightF > 0.01){
    // azimuth cells converge toward the zenith, so thin the field out there instead
    // of painting a bright crowd overhead
    float conv = clamp(sqrt(max(0.0, 1.0 - d.y * d.y)), 0.2, 1.0);
    float occF = 1.0 - occ;
    vec3 mwAxis = normalize(vec3(0.45, 0.7, -0.3));
    float band = exp(-pow(abs(dot(d, mwAxis)) * 3.2, 2.0));
    vec2 sph = vec2(atan(d.z + 0.00000001, d.x + 0.00000001), acos(clamp(d.y, -1.0, 1.0))); // +1e-8 keeps atan finite at the zenith
    vec2 sc = sph * 140.0;
    vec2 cf = fract(sc) - 0.5;
    float st = h21(floor(sc));
    float mag = fract(st * 91.7);
    // the galactic band is where the dense field lives
    float lit = smoothstep(0.984 - band * 0.024, 0.9997, st) * conv;
    float tw = 0.75 + 0.25 * sin(uTime * 2.8 + st * 71.0);
    float star = lit * tw * (1.0-smoothstep(0.02, 0.28 - mag * 0.12, length(cf)));
    // second, sparser layer of brighter hero stars with a cyan / amber / magenta tint
    vec2 sc2 = sph * 58.0 + vec2(11.3, 2.7);
    vec2 cf2 = fract(sc2) - 0.5;
    float st2 = h21(floor(sc2) + 5.3);
    float mag2 = fract(st2 * 57.3);
    float lit2 = smoothstep(0.9915, 0.9997, st2) * conv;
    float tw2 = 0.70 + 0.30 * sin(uTime * (1.6 + mag2 * 2.8) + st2 * 131.0);
    float star2 = lit2 * tw2 * (1.0 - smoothstep(0.012, 0.34 - mag2 * 0.22, length(cf2)));
    vec3 starTint = mix(vec3(0.62, 0.84, 1.00), vec3(1.00, 0.82, 0.62), step(0.55, mag2));
    starTint = mix(starTint, vec3(1.00, 0.58, 0.86), step(0.86, mag2));
    // Milky Way: R8 brighter (+60 %), narrower hot core and a two-scale dark dust lane
    // (+1 fbm call: rift2; rift and mwShape's two fbm calls are R7's).
    float mwCore = exp(-pow(abs(dot(d, mwAxis)) * 8.5, 2.0));
    float rift = fbm3(vec2(sph.x * 1.7, sph.y * 5.0) + 7.0);
    float rift2 = fbm3(vec2(sph.x * 4.2 + 3.1, sph.y * 11.0) + 21.0);
    float mwShape = 0.32 + fbm2(sc * 0.05) * 0.62 + fbm3(sc * 0.12 + 3.0) * 0.38;
    float dustLane = smoothstep(0.48, 0.78, rift) * (0.52 + 0.48 * smoothstep(0.34, 0.70, rift2));
    mwShape *= 1.0 - 0.74 * dustLane;
    vec3 mwCol = mix(vec3(0.36, 0.49, 1.00), vec3(0.95, 0.52, 0.86), smoothstep(0.36, 0.76, mwShape));
    mwCol = mix(mwCol, vec3(1.00, 0.86, 0.68), mwCore * 0.50 * (0.35 + 0.65 * mwShape));
    float mw = band * (0.62 + 0.38 * mwCore) * mwShape * 0.185;
    sky += (vec3(0.94, 0.96, 1.0) * star * 0.72
          + starTint * star2 * (0.85 + mag2 * 0.90)
          + mwCol * mw) * nightF * (1.0 - uStorm) * occF;

    // Low-altitude nebulae: three soft cyan / magenta / violet patches sharing one wisp field
    // (+2 fbm calls). Centres sit at el ≈ 15–19° so they clear the mesa ridge in the gaps.
    vec2 nq = vec2(sph.x * 1.9, sph.y * 5.2);
    float n1 = fbm3(nq + 3.7);
    float n2 = fbm3(nq * 2.3 + 11.0);
    float wisp = 0.22 + 0.78 * smoothstep(0.30, 0.72, n1 * 0.62 + n2 * 0.38);
    float nlow = smoothstep(0.01, 0.13, y) * (1.0 - smoothstep(0.30, 0.56, y));
    float nm1 = smoothstep(0.86, 0.985, dot(d, normalize(vec3(0.82, 0.30, 0.42))));
    float nm2 = smoothstep(0.86, 0.985, dot(d, normalize(vec3(-0.42, 0.32, 0.85))));
    float nm3 = smoothstep(0.86, 0.985, dot(d, normalize(vec3(-0.80, 0.26, -0.55))));
    vec3 neb = vec3(0.06, 0.42, 0.56) * nm1 * 0.78
             + vec3(0.56, 0.09, 0.48) * nm2 * 0.44
             + vec3(0.34, 0.24, 0.72) * nm3 * 0.42;
    sky += neb * wisp * nlow * nightF * (1.0 - uStorm) * occF * 0.80;

    // Sparse meteor: one 2 s streak in every 7 s window, fully deterministic from uTime.
    if (uStorm < 0.5) {
      float cyc = uTime / 7.0;
      float sk = floor(cyc);
      float lt = (cyc - sk) * 7.0;
      if (lt < 2.0) {
        float r1 = h21(vec2(sk, 1.7));
        float r2 = h21(vec2(sk, 9.3));
        float r3 = h21(vec2(sk, 4.1));
        float az0 = r1 * 6.2831853;
        float el0 = 0.34 + 0.42 * r2;
        float ce = cos(el0);
        vec3 C = vec3(cos(az0) * ce, sin(el0), sin(az0) * ce);
        float cd = dot(d, C);
        if (cd > 0.94) {
          vec3 Tx = normalize(cross(vec3(0.0, 1.0, 0.0), C));
          vec3 Ty = cross(C, Tx);
          vec2 p = vec2(dot(d, Tx), dot(d, Ty)) / max(cd, 0.9);
          float ang = 0.55 + r3 * 1.1;
          vec2 mdir = vec2(cos(ang), sin(ang));
          float prog = lt * 0.5;                       // 0..1 over the 2 s burn
          vec2 head = mdir * (-0.15 + prog * 0.30);
          vec2 rel = p - head;
          float behind = -dot(rel, mdir);
          float perp = dot(rel, vec2(-mdir.y, mdir.x));
          float tb = clamp(behind / 0.18, 0.0, 1.0);
          float tail = (1.0 - smoothstep(0.0, 1.0, tb)) * step(0.0, behind);
          float w = 0.0024 * (1.0 - 0.72 * tb);
          float line = exp(-(perp * perp) / max(w * w, 0.00000001));
          float headGlow = exp(-dot(rel, rel) / 0.00018);
          float fade = smoothstep(0.0, 0.12, prog) * (1.0 - smoothstep(0.86, 1.0, prog));
          float meteor = (line * tail * 0.90 + headGlow * 1.50) * fade;
          sky += vec3(0.86, 0.95, 1.0) * meteor * nightF * (1.0 - uStorm * 1.6) * occF * 0.90;
        }
      }
    }
  }

  // ── 4. Aurora curtains ────────────────────────────────────────────────────────────────────
  // R8: three taller, wider sheets — az ≈ −60° (broad teal→violet), az ≈ 155° (green→violet),
  // az ≈ 22° (cyan-green→violet). R7's two curtains started at y 0.155/0.185 and faded by 0.86;
  // R8 starts at 0.19–0.225 and fades at 0.68–0.97, so they reach the upper third of the dome.
  if (nightF > 0.01 && uStorm < 0.9 && y > 0.06) {
    float azn = atan(d.z + 0.00000001, d.x + 0.00000001);
    float a1 = auroraCurtain(azn, y, -1.05, 0.68, 0.190, 0.27, 1.7);
    float a2 = auroraCurtain(azn, y, 2.70, 0.52, 0.225, 0.23, 5.3);
    float a3 = auroraCurtain(azn, y, 0.38, 0.50, 0.205, 0.25, 9.1);
    vec3 ac1 = mix(vec3(0.06, 1.00, 0.68), vec3(0.38, 0.32, 0.98), smoothstep(0.26, 0.66, y));
    vec3 ac2 = mix(vec3(0.28, 1.00, 0.50), vec3(0.74, 0.30, 0.96), smoothstep(0.28, 0.68, y));
    vec3 ac3 = mix(vec3(0.10, 0.95, 0.84), vec3(0.66, 0.36, 1.00), smoothstep(0.24, 0.62, y));
    float fadeTop = 1.0 - smoothstep(0.68, 0.97, y);
    // R9 show: aurora brightens ×(1 + 0.75·show) (uShow = 0 -> exactly the R8 amplitude).
    sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52) * fadeTop * nightF
         * (1.0 - smoothstep(0.05, 0.65, uStorm)) * (1.0 - occ) * (1.0 + 0.75 * showL);
  }

  // the moon: the night key light has a visible source, so the dune shadows
  // actually point away from something in the sky
  if (uMoonF > 0.01){
    float mdot = max(dot(d, uMoonDir), 0.0);
    float halo = pow(mdot, 900.0) * 0.55 + pow(mdot, 60.0) * 0.10 + pow(mdot, 7.0) * 0.022;
    sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;
    // R10: 22° lunar ice halo (cos 22° = 0.9272, ±2.2°) + tight corona; cool-white ring with a
    // slightly warm inner rim toward the moon. Cloud cover composites over it further down.
    float h22r = (mdot - 0.9272) / 0.0135;
    float h22 = exp(-h22r * h22r);
    float hcor = pow(mdot, 480.0) * 0.28;
    vec3 hCol = mix(vec3(0.52, 0.64, 0.94), vec3(0.95, 0.88, 0.78), smoothstep(0.9272, 0.9480, mdot) * 0.55);
    // R11 halo v2: a broad cool skirt around the 22° ring, a crisp inner rim on the ring's
    // moonward edge and a faint 20° forward-scatter wash on the overcast. Every term still
    // carries clamp(uHaloW, 0, 2), so the R10 linear halo weight holds exactly.
    float haloWk = clamp(uHaloW, 0.0, 2.0);
    float h22b = exp(-h22r * h22r * 0.16);
    float hRim = exp(-(mdot - 0.9410) * (mdot - 0.9410) / 0.000016);
    sky += hCol * (h22 * 0.130 + hcor + h22b * 0.026) * uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));
    float hWash = (1.0 - smoothstep(0.9988, 0.9995, mdot));   // keep the R10 moon disc untouched
    sky += (vec3(0.30, 0.40, 0.66) * hRim * 0.055 + vec3(0.34, 0.44, 0.70) * pow(mdot, 18.0) * 0.016 * hWash)
         * uMoonF * haloWk * (1.0 - smoothstep(0.05, 0.70, uStorm));
    // the disc is only ~1.5° wide, so the maria are evaluated inside it — projecting the whole
    // sky through a gnomonic UV would divide by ~0 behind the moon and feed sin() values near
    // 1e10, which is enough to NaN the entire dome white
    if (mdot > 0.9990){
      float disc = smoothstep(0.99930, 0.99958, mdot);
      vec3 ma = normalize(uMoonDir);
      vec3 mt = normalize(cross(vec3(0.0, 1.0, 0.0), ma));
      vec3 mb = cross(ma, mt);
      vec2 mp = vec2(dot(d, mt), dot(d, mb)) / max(mdot, 0.999);
      float r = length(mp) / 0.0265;
      float maria = fbm2(mp * 110.0 + 4.0);
      vec3 moonCol = mix(vec3(0.96, 0.97, 1.0), vec3(0.54, 0.59, 0.74), smoothstep(0.34, 0.74, maria));
      moonCol *= 1.0 - 0.34 * smoothstep(0.45, 1.0, r);   // limb darkening keeps it a sphere
      sky += moonCol * disc * 2.2 * uMoonF;
    }
  }

  // ── 5. Second moon (R8) ───────────────────────────────────────────────────────────────────
  // A warm-grey 2.2° disc at az 105°, el 44° — far from both the main moon (az 41°/−139°, el 34–38°)
  // and the giant planet (az −129°, el 24°). Driven by nightF/duskF, swallowed by uStorm, hidden
  // behind the giant planet (occ). Maria use vn only (no fbm); limb darkening + soft terminator.
  float m2Vis = (nightF + duskF * 0.35) * (1.0 - smoothstep(0.05, 0.70, uStorm)) * (1.0 - occ);
  if (m2Vis > 0.004) {
    float m2d = max(dot(d, vec3(-0.186179, 0.694658, 0.694829)), 0.0);
    sky += vec3(0.78, 0.70, 0.58) * (pow(m2d, 6000.0) * 0.34 + pow(m2d, 500.0) * 0.02) * m2Vis;
    if (m2d > 0.99960) {
      float disc2 = smoothstep(0.99980, 0.999845, m2d);   // half-max radius 1.10° → Ø 2.20°
      vec3 m2a = vec3(-0.186179, 0.694658, 0.694829);
      vec3 m2t = normalize(cross(vec3(0.0, 1.0, 0.0), m2a));
      vec3 m2b = cross(m2a, m2t);
      vec2 m2p = vec2(dot(d, m2t), dot(d, m2b)) / max(m2d, 0.9993);
      float m2r = length(m2p) / 0.0192;                 // sin(1.1°) → Ø 2.2°
      float m2mar = vn(m2p * 52.0 + 2.0) * 0.62 + vn(m2p * 21.0 + 7.0) * 0.38;
      vec3 m2col = mix(vec3(0.88, 0.82, 0.70), vec3(0.50, 0.46, 0.42), smoothstep(0.38, 0.72, m2mar));
      m2col *= 1.0 - 0.42 * smoothstep(0.42, 1.0, m2r);   // limb darkening keeps it a sphere
      vec3 m2n = vec3(m2p / 0.0192, sqrt(max(1.0 - m2r * m2r, 0.0)));
      float m2lit = smoothstep(-0.28, 0.55, dot(m2n, normalize(vec3(-0.46, 0.34, 0.82))));
      m2col *= 0.40 + 0.60 * m2lit;                     // soft terminator toward the left limb
      sky += m2col * disc2 * 1.45 * m2Vis;
    }
  }

  // ── 6. Celestial orbital-ring arc (R8) ─────────────────────────────────────────────────────
  // A colossal orbital band crossing the night sky. Great circle whose plane is inclined 26° from
  // the horizon: it peaks due west (az 180°) at el 26.0° and meets the horizon at az 90° (south)
  // and az 270° (north). Plane normal N = (0.438371, 0.898794, 0); in-plane basis A = +Z (d.z),
  // B = (0.898794, -0.438371, 0). Half-width 0.60° → band 1.2° wide (WP 0.8–1.4°).
  // Painted AFTER the planet, both moons and the aurora so it passes in front of them, before the
  // high veils / mesa / dust / city glow. Twin rails (cyan-white + amber), ~120 twinkling beads
  // and 4 station zones; vn/h21 only (no fbm). Day ghost 10 %, storm swallows it.
  float oD = dot(d, vec3(0.438371, 0.898794, 0.0));
  if (abs(oD) < 0.034) {
    float orbVis = (0.10 + 0.90 * nightF) * (1.0 - smoothstep(0.04, 0.68, uStorm))
                 * smoothstep(-0.020, 0.015, y);
    float ou = oD / 0.01047;                          // −1..1 across the 1.2° band
    float oS = atan(dot(d, vec3(0.898794, -0.438371, 0.0)), d.z);  // angle around the ring
    float oa = 1.0 - smoothstep(0.82, 1.0, abs(ou));  // grated band edge
    float rib = 0.55 + 0.45 * sin(oS * 90.0);         // ~90 truss ribs around the circle
    vec3 oCol = vec3(0.09, 0.13, 0.20) * (0.45 + 0.35 * rib) * oa;
    // twin rails: cyan-white inner (ou = −0.44), amber outer (ou = +0.44), 36 panels
    // squared terms written as x*x: GLSL ES pow(x,y) is undefined for x < 0 even when y = 2.0
    float rt1 = (ou + 0.44) / 0.17;
    float rt2 = (ou - 0.44) / 0.17;
    float rl1 = exp(-rt1 * rt1);
    float rl2 = exp(-rt2 * rt2);
    float rseg = 0.72 + 0.28 * sin(oS * 36.0);
    oCol += (vec3(0.50, 0.92, 1.00) * rl1 * 0.58 + vec3(1.00, 0.62, 0.22) * rl2 * 0.48) * rseg;
    // 120 beads: one 3° cell around the circle (120 / 2π = 19.0986 cells per rad), jittered
    // across the band, alternating cyan-white / amber, each twinkling with its own phase.
    float bCell = mod(floor(oS * 19.098593), 120.0);
    float bF = fract(oS * 19.098593) - 0.5;
    float bH = h21(vec2(bCell, 7.1));
    float bOff = (bH - 0.5) * 1.10;
    float bDist = length(vec2(bF, (ou - bOff) * 0.20));
    float bead = 1.0 - smoothstep(0.08, 0.22, bDist);
    float bTw = 0.45 + 0.55 * (0.5 + 0.5 * sin(uTime * (1.2 + bH * 2.6) + bH * 47.0));
    vec3 bCol = mix(vec3(0.45, 0.90, 1.00), vec3(1.00, 0.68, 0.30), step(0.55, fract(bH * 3.7)));
    // R9 show: a pulse wave runs around the 120 beads (10 cycles per revolution, bCell*pi/6),
    // x1.0..1.95 at uShow = 1 and exactly 1 at uShow = 0 (R9 baseline). bTw is R8's untouched.
    float bShow = 1.0 + 0.95 * showL * (0.5 + 0.5 * sin(uTime * 3.4 - bCell * 0.5235988));
    oCol += bCol * bead * bTw * 1.05 * bShow;
    // 4 station zones, all on the visible half-arc (s ∈ (−π, 0) is above the horizon) and
    // above the tableland ridge (el ≥ 14°):
    //   s −2.50 → az −124°, el 15.2° (just below the giant planet)
    //   s −1.75 → az −169°, el 25.6° (near the western peak)
    //   s −0.95 → az  141°, el 20.9°
    //   s −0.60 → az  122°, el 14.3°
    // segmented lit blocks + amber edge accents + a wider soft halo
    float osta = max(max(orbZone(oS, -2.50, 0.085), orbZone(oS, -1.75, 0.075)),
                     max(orbZone(oS, -0.95, 0.095), orbZone(oS, -0.60, 0.080)));
    float ostaH = max(max(orbZone(oS, -2.50, 0.160), orbZone(oS, -1.75, 0.140)),
                      max(orbZone(oS, -0.95, 0.170), orbZone(oS, -0.60, 0.150)));
    float oSeg = 0.62 + 0.38 * sin(oS * 150.0);       // window columns inside a station
    // R9 show: the four station zones breathe in sequence and their halo lifts with uShow.
    float oShow = 1.0 + 0.85 * showL * (0.55 + 0.45 * sin(uTime * 2.6 + oS * 6.0));
    oCol += vec3(0.66, 0.90, 1.00) * osta * (0.34 + 0.34 * oSeg) * (0.75 + 0.25 * abs(ou)) * oShow;
    oCol += vec3(1.00, 0.66, 0.26) * osta * smoothstep(0.30, 0.62, abs(ou)) * 0.42 * oShow;
    oCol += vec3(0.35, 0.62, 0.95) * ostaH * 0.20 * (0.40 + 0.60 * oa) * (1.0 + 0.70 * showL);
    // soft halo around the whole band, faded to zero before the branch gate so there is no seam
    float og = oD / 0.020;
    float oGlow = exp(-og * og) * (1.0 - smoothstep(0.026, 0.034, abs(oD)));
    oCol += (vec3(0.30, 0.55, 0.92) * 0.10 + vec3(1.00, 0.72, 0.36) * 0.03) * oGlow;
    sky += oCol * orbVis;
  }

  // High dust veils. A smooth two-colour gradient is the main reason the dome reads as a flat
  // colour field: wind-sheared cirrus gives the sky structure, and drifting bands give it time.
  // Projected onto a plane at unit height so the pattern stays the same size overhead instead of
  // converging at the zenith.
  float cloudFlash = 0.0;          // R9: cirrus/haze mask reused by the uFlash lift below
  if (y > 0.012){
    vec2 cp = d.xz / max(y, 0.05);
    float veil = fbm3(vec2(cp.x * 0.40, cp.y * 1.30) + vec2(uTime * 0.0035, uTime * 0.0012));
    float filament = fbm3(vec2(cp.x * 1.7, cp.y * 5.4) - vec2(uTime * 0.0085, 0.0));
    float cover = smoothstep(0.50, 0.79, veil) * (0.30 + 0.80 * smoothstep(0.30, 0.74, filament));
    // cp = d.xz / y diverges toward the horizon, so the filament field goes far above Nyquist
    // within a few degrees of it and aliased into the flat white scratches that dominated every
    // driving frame. The veils now start well above the horizon line.
    float fade = smoothstep(0.075, 0.34, y) * (1.0 - smoothstep(0.62, 0.98, y));
    // +1e-4 keeps the horizontal normal finite when the view points straight at the zenith
    vec2 sd = normalize(vec2(d.x, d.z) + 1e-4);
    vec2 sdSun = normalize(vec2(uSunDir.x, uSunDir.z) + 1e-4);
    float sunward = pow(max(dot(sd, sdSun), 0.0), 1.6);
    // sunward veils catch the key light; the rest of the field stays a cool, thin grey
    vec3 veilCol = mix(vec3(0.55, 0.56, 0.68), vec3(1.00, 0.83, 0.65), 0.25 + sunward * 0.75);
    // A storm lifts its dust *above* the weather layer, so the high veils thicken rather than
    // being painted out by the ochre below — suppressing them is what turned the old storm sky into
    // one flat brown disc with no structure and no motion overhead.
    veilCol = mix(veilCol, vec3(0.85, 0.52, 0.27), uStorm * 0.8);
    float veilW = (0.032 + 0.72 * dayF + 0.39 * duskF) * (1.0 + uStorm * 1.6);
    sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));
    cloudFlash = cover * fade;     // R9 flash: the same veil field is lit from inside (max +0.15)
  }

  // R10: the rain-cloud deck sits over the celestial layers and is lit from inside by lightning.
  if (cCover > 0.002) {
    sky = mix(sky, cCol, cCover);
    cloudFlash = max(cloudFlash, cCover);
  }
  // R11: the cloud ceiling composites over the deck (denser and darker overhead) and the
  // distant sheet lightning lights it from inside. Both are rainNight + storm gated upstream
  // through cloudW; uTopW / uSheetW = 0 skip them and restore the R10 night exactly.
  if (ceilA > 0.002) {
    sky = mix(sky, ceilCol, ceilA);
    cloudFlash = max(cloudFlash, ceilA);
  }
  if (sheetA > 0.0005) {
    sky += vec3(0.52, 0.66, 0.96) * mix(vec3(1.0), showPal(uShowProg), 0.35 * showL)
         * (sheetA * 0.100) * (1.0 + 0.30 * showL);
  }

  // Tableland lit along the rim, then a closer escarpment. The extra
  // stepped fissures turn broad silhouettes into distinct rock terraces.
  if (y < 0.31) {
    float az = atan(d.z, d.x);
    vec2 rimDir = normalize(d.xz + 0.00001);
    float crest = mesa(az, 1.7, 3.8);
    float fine = fbm3(rimDir * 41.0);
    float teeth = fbm3(rimDir * 87.0 + 5.4);
    float farLine = 0.103 + crest*0.085 + smoothstep(0.62,0.93,crest)*0.020 + teeth*0.018;
    float nearLine = 0.046 + mesa(az,9.4,6.3)*0.079 + fine*0.021;
    float bed = fbm3(rimDir*27.0 + vec2(y*13.0, y*22.0));
    float scarp = smoothstep(0.32,0.70,bed + 0.06*sin(y*450.0+bed*5.0));
    vec3 farRock = mix(vec3(0.022,0.036,0.070),mix(vec3(0.53,0.24,0.136),vec3(0.65,0.396,0.23),dayF),twilight);
    vec3 nearRock = mix(vec3(0.014,0.02,0.041),vec3(0.35,0.166,0.098),twilight);
    farRock *= 1.0 + (teeth-0.5) * smoothstep(0.06,0.22,y) * 0.12;
    nearRock *= 1.0 + (scarp-0.5) * smoothstep(0.03,0.13,y) * 0.24;
    float ridgeA = 1.0 - uStorm * 0.8;
    sky = mix(sky, mix(farRock,hor,0.34 * (1.0-smoothstep(0.075,0.205,y))), (1.0-smoothstep(farLine-0.0015,farLine+0.0015,y))*ridgeA);
    sky = mix(sky, mix(nearRock,hor,0.34 * (1.0-smoothstep(0.02,0.15,y))), (1.0-smoothstep(nearLine-0.0015,nearLine+0.0015,y))*ridgeA);
  }

  // ── 3. Horizon city-glow domes ────────────────────────────────────────────────────────────
  // R8: ten neon light domes ringing the horizon, weights ×1.3 and ×1.3 taller (band top 0.1885,
  // tail to 0.39). R9 re-weights them for the deep-rain-night look:
  //   * overall amplitude 0.623× R8 (weight sum 3.539 vs 5.677): the three primary clusters —
  //     17° refinery/arco_a2 (0.715→0.529), 72° gate (0.676→0.500), 141° twin arcology
  //     (0.728→0.539) — stay strong peaks at ×0.74, the seven secondary lobes drop to ×0.52–0.58
  //     (105° 0.229, 110° 0.267, 216° 0.332, 264° 0.291, 285° 0.229, 305° 0.332, 345° 0.291);
  //   * vertical extent slightly pulled in: main band y ∈ [−0.03, 0.172] (was 0.1885), scatter
  //     tail to 0.345 (was 0.39), branch gate y < 0.345 (was 0.39) — band profile integral ×0.912,
  //     so integrated dome energy ≈0.57× R8;
  //   * uGlowW (default 1.0) multiplies the whole dome; uShow adds a 4-cycle azimuth wave
  //     ×(1 + 0.55·show·sin(4·az − 2.4·t)) so lobes light up in sequence (show = 0 -> 1.0).
  // Painted after the mesa ridge: light pollution lives in the air in front of the far range, so
  // the ridge keeps its silhouette and the glow reads in its gaps and over its foot. Night + dusk
  // only, and the dust pass below swallows it in a storm.
  // R10 reshaping: at night the band top drops 0.172 -> 0.112 (el ~6.4°) and the scatter tail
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

  // ── R10 distant rain curtains ────────────────────────────────────────────────────────────────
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
  // than overhead, so the same suspension paints a bright butterscotch band on the skyline and only
  // a thin maroon wash at the zenith. The old version lerped the whole dome toward one brown at one
  // weight — that flat tint is the other half of why the storm looked like a filter, not weather.
  float am = min(1.0 / (0.20 + max(y, 0.0) * 1.55), 5.0);
  vec3 dustLow  = vec3(0.78, 0.44, 0.19);
  vec3 dustHigh = vec3(0.23, 0.095, 0.055);
  vec3 dustCol = mix(dustLow, dustHigh, smoothstep(0.03, 0.72, y)) * (0.42 + uDayRaw * 0.78);
  sky = mix(sky, dustCol, min(uStorm * am * 0.5, 0.93));
  // Billows blown along the base of the dome. This is the only motion in the storm that is not
  // particle-sized, and it is what tells you the wall out there is travelling.
  if (uStorm > 0.02 && y < 0.34){
    vec2 bp = vec2(atan(d.z, d.x) * 2.6 + uTime * 0.055, y * 7.0 - uTime * 0.022);
    float band2 = fbm3(bp) * 0.6 + fbm3(bp * 2.7 + 3.1) * 0.4;
    float billow = smoothstep(0.44, 0.88, band2) * (1.0-smoothstep(0.01, 0.34, y));
    sky = mix(sky, dustLow * (0.5 + uDayRaw * 0.8), billow * uStorm * 0.55);
  }

  // ── R11 night top-band rolloff (sky side) ───────────────────────────────────────────────────
  // v4 reshaped the light dome and covered the dome in rain cloud; what is left of a low
  // camera's top third is the dome's own upper sky. v5 darkens the night dome above el ~3.5°
  // with a smooth night-only, storm-gated weight; the tint is warm grey (blue dimmed a bit
  // more than red) so the dimmed dome keeps the R10 cloud hue. The horizon slot (y < 0.06,
  // el < 3.4°) and the city-glow band keep their R10 values. uTopW = 0 -> factor exactly 1.0
  // (R10 night); rainNight + storm gate keep day, dusk and the full sandstorm bit-identical.
  float topK = clamp(uTopW, 0.0, 2.0) * rainNight * (1.0 - smoothstep(0.05, 0.65, uStorm));
  if (topK > 0.001) {
    float dk = smoothstep(0.060, 0.300, y);
    float dkAmt = clamp(topK * (0.20 * dk + 0.06 * smoothstep(0.20, 0.60, y)), 0.0, 0.68);
    sky *= vec3(1.0 - 0.60 * dkAmt, 1.0 - 0.86 * dkAmt, 1.0 - 1.00 * dkAmt);
  }

  // ── 9. Lightning flash (R9 uFlash) ─────────────────────────────────────────────────────────
  // uFlash is driven by thunder_lightning.js (0..1 double-flash envelope). The cool-white lift is
  // gated by nightF (no daytime overexposure is possible) and bounded by construction:
  //   0.07 sky-wide + 0.11 horizon band (fHor) + 0.15 cloud/haze interior (cloudFlash, above)
  //   = 0.33 max scalar add, times max channel 1.00 -> <= 0.35 cap. uFlash = 0 adds nothing.
  if (flashL > 0.001) {
    float fHor = exp(-max(y, 0.0) * 3.6);
    sky += vec3(0.62, 0.76, 1.00) * (flashL * nightF * (0.07 + 0.11 * fHor + 0.15 * cloudFlash));
  }
  gl_FragColor = vec4(sky, 1.0);
  #include <colorspace_fragment>
}`;

export function createSky(scene) {
  // RETAINED RUNTIME PRIMITIVE — the sky, not a prop: SKY_VS throws the position away the moment it
  // reads it (`vDir = normalize(position)`, line 6) and SKY_FS colours each fragment from that
  // direction alone — no UV, no vertex data, no light, no fog — so a GLB shell would be this same
  // sphere wearing this same shader, and the shader is live: Environment.update() rewrites its whole
  // uniform block every frame (environment.js:259) and the storm billows are fbm in uTime. Both
  // numbers below are ray-measured, not guessed (tools/dome-direction-error.mjs, output archived in
  // tools/logs/dome-direction-error-2026-09-27.txt): 48 × 32 leaves 0.0036° of chord error on the
  // direction at the rim, under a ninetieth of the sun disc's 0.314° ramp, and going 4 × finer buys back
  // 0.0027° of it; 7000 is a parallax knob instead — the dome never moves and the eye gets up to
  // 132 m off its centre, so the sky lands up to 1.08° off the true view direction (offset/radius).
  const geo = new THREE.SphereGeometry(7000, 48, 32);
  const mat = new THREE.ShaderMaterial({
    vertexShader: SKY_VS, fragmentShader: SKY_FS,
    uniforms: {
      uSunDir: { value: new THREE.Vector3(0.4, 0.5, 0.2) },
      uMoonDir: { value: new THREE.Vector3(0, 1, 0) },
      uMoonF: { value: 0 },
      uDay: { value: 0.8 }, uDayRaw: { value: 0.8 }, uStorm: { value: 0 }, uTime: { value: 0 },
      uGlowW: { value: 1.0 }, uShow: { value: 0 }, uFlash: { value: 0 },
      uRain: { value: 1.0 }, uCloud: { value: 1.0 }, uDomeH: { value: 1.0 },
      uShowProg: { value: 0.0 }, uHaloW: { value: 1.0 },
      uTopW: { value: 1.0 }, uSheetW: { value: 1.0 },
    },
    side: THREE.BackSide, depthWrite: false, fog: false,
  });
  const mesh = new THREE.Mesh(geo, mat);
  // Draw after opaque geometry so the sky's fractal shader runs only in
  // visible gaps. It still sorts ahead of the transparent dust, lights and FX.
  mesh.renderOrder = 999;
  mesh.frustumCulled = false;
  scene.add(mesh);
  // Metals need an irradiance map, and the only honest source for one on Mars is this dome. The
  // mirror shares the material, so it tracks every uniform for free and PMREM can sample the sky
  // without the whole settlement being re-rendered six times per refresh.
  const envScene = new THREE.Scene();
  envScene.add(new THREE.Mesh(geo, mat));
  return {
    mesh, mat, envScene,
    setSun(dir, day, storm, time, moonDir, moonF, dayRaw) {
      mat.uniforms.uSunDir.value.copy(dir);
      mat.uniforms.uDay.value = day;
      mat.uniforms.uDayRaw.value = dayRaw ?? day;
      mat.uniforms.uStorm.value = storm;
      mat.uniforms.uTime.value = time;
      if (moonDir) mat.uniforms.uMoonDir.value.copy(moonDir);
      mat.uniforms.uMoonF.value = moonF || 0;
    },
  };
}
