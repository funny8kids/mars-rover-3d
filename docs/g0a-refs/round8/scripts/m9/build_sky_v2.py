#!/usr/bin/env python3
"""Build out/sky.js (Round 8 "Sky Vault Siege" sky v2) from the R7 baseline src/world/sky.js.

Every patch is an exact, single-occurrence replacement: the script fails loudly if the baseline
does not match, so it is deterministic and safe to re-run. Only the shader body (plus its header
comment) changes; createSky(), SKY_VS, the uniform block, setSun() and envScene are untouched.
"""
import os, sys, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MYDIR, '..', '..', '..'))
BASE = os.path.join(REPO, 'src', 'world', 'sky.js')
OUT = os.path.join(MYDIR, 'out', 'sky.js')

PATCHES = []

# ── 1. header comment ────────────────────────────────────────────────────────────────────────────
PATCHES.append((
"""// Round 7 — "Neon Afterglow" cyberpunk sky. Same uniforms and same Mars performance (sun disc,
// lunar maria, wind-sheared dust veils, tableland rim, storm dust) plus six night-city layers:
//   1. a ringed gas giant fixed at az ≈ −129°, el ≈ 20.5° (9° across), cloud bands + terminator +
//      a tilted ring ellipse with a Cassini gap — night clear, day ghost, storm swallowed;
//   2. a denser two-layer star field, a brighter Milky Way with a dust rift, and three low-altitude
//      magenta / cyan / violet nebulae;
//   3. eight horizon city-glow domes (amber / cyan / violet / magenta) in y ∈ [−0.02, 0.12]
//      with a 30 % scatter tail up to y ≈ 0.30 so they read over the retained mesa ridge;
//   4. two cyan-green aurora curtains;
//   5. sparse shooting stars (one 2 s streak every 7 s);
//   6. all of it driven by the existing uniforms only — nightF from uSunDir.y, storm from uStorm.
// New fbm cost: exactly 3 extra call sites (1 Milky Way rift, 2 shared nebula wisps); the planet,
// ring, aurora, glows and meteors use vn/h21/sin only. GLSL1-safe (float literals, no arrays).""",
"""// Round 8 — "Sky Vault Siege" sky. Same uniforms, same interface and the same Mars performance
// (sun disc/glow, lunar maria, wind-sheared dust veils, tableland rim, storm dust and billows)
// as Round 7, now with these night layers:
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
// (float literals, no arrays, no mat2, atan guarded with 1e-8)."""))

# ── 2. aurora helper: flowing rays, taller body ──────────────────────────────────────────────────
PATCHES.append((
"""  float y0 = h0 + 0.045 * sin(az * 5.0 + uTime * 0.11 + seed) + 0.022 * sin(az * 11.0 - uTime * 0.07 + seed * 2.0);
  float h = y - y0;
  float body = smoothstep(0.0, 0.022, h) * exp(-max(h, 0.0) / hgt);
  float ray = 0.48 + 0.52 * vn(vec2(az * 12.0 + seed, uTime * 0.035 + seed + y * 1.5));
  return aw * body * ray;
}""",
"""  float y0 = h0 + 0.055 * sin(az * 4.2 + uTime * 0.13 + seed) + 0.026 * sin(az * 10.0 - uTime * 0.08 + seed * 2.0);
  float h = y - y0;
  float body = smoothstep(0.0, 0.026, h) * exp(-max(h, 0.0) / hgt);
  // R8: the ray field drifts sideways with uTime so the curtain reads as flowing.
  float ray = 0.40 + 0.60 * vn(vec2(az * 11.5 + seed + uTime * 0.055, uTime * 0.040 + seed + y * 1.4));
  return aw * body * ray;
}

// R8 orbital-ring station zone: 1 inside [a0-hw, a0+hw] along the ring arc, 0 outside, wrapped
// to [-pi, pi] so the seam at +-180 deg is invisible.
float orbZone(float a, float a0, float hw){
  float da = mod(a - a0 + 3.14159265, 6.2831853) - 3.14159265;
  return 1.0 - smoothstep(hw * 0.72, hw, abs(da));
}"""))

# ── 3. giant planet block (bigger, storm oval, 3-scale ring, extra division) ─────────────────────
OLD_PLANET = """  // ── 1. Ringed gas giant ────────────────────────────────────────────────────────────────────
  // Fixed at dir ≈ (−0.60, 0.36, −0.75) → az ≈ −129°, el ≈ 20.5°, angular radius 4.5° (9° across).
  // The tangent frame is built from the fixed direction; pp is the gnomonic offset from disc centre.
  // occ carries how much of the sky the planet + ring cover so stars/nebula behind it are occluded.
  float occ = 0.0;
  float giantVis = stormClear * (0.11 + 0.89 * nightF);
  vec3 Pdir = normalize(vec3(-0.60, 0.36, -0.75));
  float pd = dot(d, Pdir);
  if (pd > 0.982 && giantVis > 0.004) {
    vec3 Px = normalize(cross(vec3(0.0, 1.0, 0.0), Pdir));
    vec3 Py = cross(Pdir, Px);
    vec2 pp = vec2(dot(d, Px), dot(d, Py)) / max(pd, 0.86);
    float R = 0.0787;                                   // tan(4.5°) angular radius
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
      float b1 = vn(vec2(lat * 5.2 + 2.3, 0.37));
      float b2 = vn(vec2(lat * 12.0 + 6.1, 1.91));
      float b3 = vn(vec2(lat * 27.0 + 9.7, 2.63));
      float band = b1 * 0.50 + b2 * 0.32 + b3 * 0.18;
      vec3 cA = vec3(0.80, 0.55, 0.36);                 // amber cream zone
      vec3 cB = vec3(0.15, 0.38, 0.53);                 // deep teal belt
      vec3 cC = vec3(0.52, 0.17, 0.50);                 // magenta storm
      pcol = mix(cB, cA, smoothstep(0.30, 0.62, band));
      pcol = mix(pcol, cC, smoothstep(0.63, 0.86, band) * 0.55);
      vec3 nrm = vec3(q, qz);
      float ndl = dot(nrm, normalize(vec3(-0.50, 0.38, 0.58)));  // artistic key: crescent to the left
      float lit = smoothstep(-0.20, 0.42, ndl);
      float limb = pow(1.0 - qz, 3.0);
      pcol *= 0.055 + 0.945 * lit;                      // faint night side, crisp terminator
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
    float rn = (rho - 1.30) / 0.88;                     // 0..1 across the ring (1.30R → 2.18R)
    float rede = smoothstep(0.0, 0.05, rn) * (1.0 - smoothstep(0.94, 1.0, rn));
    float rgap = smoothstep(0.030, 0.075, abs(rn - 0.56));  // Cassini-style gap, ~0 across its core
    float rb1 = vn(vec2(rn * 22.0, 7.3));
    float rb2 = vn(vec2(rn * 55.0, 2.9));
    float rpat = 0.45 + 0.55 * (rb1 * 0.65 + rb2 * 0.35);
    float ringA = rede * (0.03 + 0.97 * rgap) * rpat * 0.95;
    float rlit = 0.55 + 0.45 * smoothstep(-0.6, 0.6, dot(nr, normalize(vec3(-0.50, 0.38, 0.58))));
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
  }"""

NEW_PLANET = """  // ── 1. Ringed gas giant ────────────────────────────────────────────────────────────────────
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
  }"""
PATCHES.append((OLD_PLANET, NEW_PLANET))

# ── 4. Milky Way: brighter + hot core + two-scale dust lane (+1 fbm call) ───────────────────────
PATCHES.append((
"""    // Milky Way: brighter band, colour drift, and a dark dust rift (+1 fbm call)
    float rift = fbm3(vec2(sph.x * 1.7, sph.y * 5.0) + 7.0);
    float mwShape = 0.32 + fbm2(sc * 0.05) * 0.62 + fbm3(sc * 0.12 + 3.0) * 0.38;
    mwShape *= 1.0 - 0.62 * smoothstep(0.50, 0.78, rift);
    vec3 mwCol = mix(vec3(0.40, 0.52, 0.96), vec3(0.82, 0.50, 0.86), smoothstep(0.40, 0.78, mwShape));
    float mw = band * mwShape * 0.115;""",
"""    // Milky Way: R8 brighter (+60 %), narrower hot core and a two-scale dark dust lane
    // (+1 fbm call: rift2; rift and mwShape's two fbm calls are R7's).
    float mwCore = exp(-pow(abs(dot(d, mwAxis)) * 8.5, 2.0));
    float rift = fbm3(vec2(sph.x * 1.7, sph.y * 5.0) + 7.0);
    float rift2 = fbm3(vec2(sph.x * 4.2 + 3.1, sph.y * 11.0) + 21.0);
    float mwShape = 0.32 + fbm2(sc * 0.05) * 0.62 + fbm3(sc * 0.12 + 3.0) * 0.38;
    float dustLane = smoothstep(0.48, 0.78, rift) * (0.52 + 0.48 * smoothstep(0.34, 0.70, rift2));
    mwShape *= 1.0 - 0.74 * dustLane;
    vec3 mwCol = mix(vec3(0.36, 0.49, 1.00), vec3(0.95, 0.52, 0.86), smoothstep(0.36, 0.76, mwShape));
    mwCol = mix(mwCol, vec3(1.00, 0.86, 0.68), mwCore * 0.50 * (0.35 + 0.65 * mwShape));
    float mw = band * (0.62 + 0.38 * mwCore) * mwShape * 0.185;"""))

# ── 5. aurora: three taller/wider flowing curtains ───────────────────────────────────────────────
PATCHES.append((
"""  // ── 4. Aurora curtains ────────────────────────────────────────────────────────────────────
  // Two cyan-green sheets: one at az ≈ −60° (broad, teal), one at az ≈ 155° (narrow, green→violet).
  if (nightF > 0.01 && uStorm < 0.9 && y > 0.08) {
    float azn = atan(d.z + 0.00000001, d.x + 0.00000001);
    float a1 = auroraCurtain(azn, y, -1.05, 0.50, 0.155, 0.19, 1.7);
    float a2 = auroraCurtain(azn, y, 2.70, 0.34, 0.185, 0.15, 5.3);
    vec3 ac1 = mix(vec3(0.07, 0.98, 0.70), vec3(0.16, 0.58, 0.95), smoothstep(0.18, 0.46, y));
    vec3 ac2 = mix(vec3(0.30, 1.00, 0.50), vec3(0.72, 0.35, 0.95), smoothstep(0.22, 0.52, y));
    float fadeTop = 1.0 - smoothstep(0.52, 0.86, y);
    sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.52) * fadeTop * nightF
         * (1.0 - smoothstep(0.05, 0.65, uStorm)) * (1.0 - occ);
  }""",
"""  // ── 4. Aurora curtains ────────────────────────────────────────────────────────────────────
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
    sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52) * fadeTop * nightF
         * (1.0 - smoothstep(0.05, 0.65, uStorm)) * (1.0 - occ);
  }"""))

# ── 6. second moon + orbital ring arc, inserted after the main moon block ────────────────────────
PATCHES.append((
"""  // High dust veils. A smooth two-colour gradient is the main reason the dome reads as a flat""",
"""  // ── 5. Second moon (R8) ───────────────────────────────────────────────────────────────────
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
    oCol += bCol * bead * bTw * 1.05;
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
    oCol += vec3(0.66, 0.90, 1.00) * osta * (0.34 + 0.34 * oSeg) * (0.75 + 0.25 * abs(ou));
    oCol += vec3(1.00, 0.66, 0.26) * osta * smoothstep(0.30, 0.62, abs(ou)) * 0.42;
    oCol += vec3(0.35, 0.62, 0.95) * ostaH * 0.20 * (0.40 + 0.60 * oa);
    // soft halo around the whole band, faded to zero before the branch gate so there is no seam
    float og = oD / 0.020;
    float oGlow = exp(-og * og) * (1.0 - smoothstep(0.026, 0.034, abs(oD)));
    oCol += (vec3(0.30, 0.55, 0.92) * 0.10 + vec3(1.00, 0.72, 0.36) * 0.03) * oGlow;
    sky += oCol * orbVis;
  }

  // High dust veils. A smooth two-colour gradient is the main reason the dome reads as a flat"""))

# ── 7. city-glow domes: taller + 1.3× brighter, +105° / +285° ───────────────────────────────────
PATCHES.append((
"""  // ── 3. Horizon city-glow domes ────────────────────────────────────────────────────────────
  // Eight neon light domes ringing the horizon inside y ∈ [−0.02, 0.12], with a short scatter
  // tail above the band. Painted after the mesa ridge: light pollution lives in the air in front
  // of the far range, so the ridge keeps its silhouette and the glow reads in its gaps and over
  // its foot. Night + dusk only, and the dust pass below swallows it in a storm.
  if (y < 0.30) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.045, 0.145, y));
    float gt = (1.0 - smoothstep(0.12, 0.30, y)) * smoothstep(0.09, 0.125, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = vec3(0.0);
    gcol += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.55; // amber   · refinery  az  17°
    gcol += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.52; // cyan    · gate      az  72°
    gcol += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.38; // violet  ·           az 110°
    gcol += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.56; // magenta · twin      az 141°
    gcol += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.44; // violet  ·           az 216°
    gcol += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.40; // blue    ·           az 264°
    gcol += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.44; // rose    ·           az 305°
    gcol += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.40; // amber   ·           az 345°
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    sky += gcol * (gy + gt * 0.30) * gsh * gAct;
  }""",
"""  // ── 3. Horizon city-glow domes ────────────────────────────────────────────────────────────
  // R8: ten neon light domes ringing the horizon. The R7 eight are 1.3× brighter (weights ×1.3)
  // and ×1.3 taller: main band y ∈ [−0.03, 0.1885] (was 0.145), scatter tail to y 0.39 (was 0.30).
  // New lobes at az 105° (amber) and az 285° (cyan) answer the R8 mid-ring megastructures.
  // Painted after the mesa ridge: light pollution lives in the air in front of the far range, so
  // the ridge keeps its silhouette and the glow reads in its gaps and over its foot. Night + dusk
  // only, and the dust pass below swallows it in a storm.
  if (y < 0.39) {
    float azg = atan(d.z + 0.00000001, d.x + 0.00000001);
    float gy = smoothstep(-0.03, 0.005, y) * (1.0 - smoothstep(0.0585, 0.1885, y));
    float gt = (1.0 - smoothstep(0.156, 0.39, y)) * smoothstep(0.117, 0.1625, y);
    float gsh = 0.55 + 0.45 * vn(vec2(azg * 21.0, 1.7 + y * 9.0));   // vertical light shafts
    vec3 gcol = vec3(0.0);
    gcol += vec3(1.00, 0.42, 0.10) * glowLobe(azg, 0.30, 0.36) * 0.715; // amber   · refinery  az  17°
    gcol += vec3(0.05, 0.82, 1.00) * glowLobe(azg, 1.26, 0.30) * 0.676; // cyan    · gate      az  72°
    gcol += vec3(1.00, 0.56, 0.16) * glowLobe(azg, 1.83, 0.24) * 0.44;  // amber   · NEW       az 105°
    gcol += vec3(0.45, 0.35, 1.00) * glowLobe(azg, 1.92, 0.26) * 0.494; // violet  ·           az 110°
    gcol += vec3(1.00, 0.10, 0.62) * glowLobe(azg, 2.46, 0.38) * 0.728; // magenta · twin      az 141°
    gcol += vec3(0.55, 0.25, 1.00) * glowLobe(azg, 3.77, 0.34) * 0.572; // violet  ·           az 216°
    gcol += vec3(0.20, 0.55, 1.00) * glowLobe(azg, 4.61, 0.30) * 0.520; // blue    ·           az 264°
    gcol += vec3(0.22, 0.86, 1.00) * glowLobe(azg, 4.97, 0.25) * 0.44;  // cyan    · NEW       az 285°
    gcol += vec3(1.00, 0.26, 0.42) * glowLobe(azg, 5.32, 0.34) * 0.572; // rose    ·           az 305°
    gcol += vec3(1.00, 0.50, 0.14) * glowLobe(azg, 6.02, 0.28) * 0.520; // amber   ·           az 345°
    float gAct = clamp(nightF * 0.90 + duskF * 0.50, 0.0, 1.15) * (1.0 - smoothstep(0.05, 0.65, uStorm));
    sky += gcol * (gy + gt * 0.30) * gsh * gAct;
  }"""))


def main():
    src = open(BASE, 'r', encoding='utf-8').read()
    out = src
    for i, (old, new) in enumerate(PATCHES, 1):
        n = out.count(old)
        if n != 1:
            sys.stderr.write(f'PATCH {i}: expected 1 occurrence, found {n}\n')
            sys.exit(1)
        out = out.replace(old, new, 1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(out)
    print('wrote', OUT, len(out), 'bytes sha256', hashlib.sha256(out.encode()).hexdigest())


if __name__ == '__main__':
    main()
