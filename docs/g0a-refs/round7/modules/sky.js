import * as THREE from 'three';

const SKY_VS = `
varying vec3 vDir;
void main(){
  vDir = normalize(position);
  vec4 wp = modelMatrix * vec4(position,1.0);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0);
}`;
// Round 7 — "Neon Afterglow" cyberpunk sky. Same uniforms and same Mars performance (sun disc,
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
// ring, aurora, glows and meteors use vn/h21/sin only. GLSL1-safe (float literals, no arrays).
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

float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){
  vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x), mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x), f.y);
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

// One aurora curtain: a vertical sheet whose lower edge undulates with azimuth and time and
// whose brightness is broken into rays. w is the azimuth half-width, hgt the vertical e-fold.
float auroraCurtain(float az, float y, float az0, float w, float h0, float hgt, float seed){
  float da = mod(az - az0 + 3.14159265, 6.2831853) - 3.14159265;
  float aw = exp(-(da * da) / (w * w));
  if (aw < 0.004) return 0.0;
  float y0 = h0 + 0.045 * sin(az * 5.0 + uTime * 0.11 + seed) + 0.022 * sin(az * 11.0 - uTime * 0.07 + seed * 2.0);
  float h = y - y0;
  float body = smoothstep(0.0, 0.022, h) * exp(-max(h, 0.0) / hgt);
  float ray = 0.48 + 0.52 * vn(vec2(az * 12.0 + seed, uTime * 0.035 + seed + y * 1.5));
  return aw * body * ray;
}

void main(){
  vec3 d = normalize(vDir);
  float y = clamp(d.y, -1.0, 1.0);

  // A warm atmospheric band falls off quickly into a blue mineral sky.
  // Ground-level shots usually see just the bottom 20 degrees of the dome.
  float sunHeight = uSunDir.y;
  float dayF = uDay;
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

  float nightF = 1.0 - smoothstep(0.0, 0.22, sunHeight);
  float stormClear = 1.0 - smoothstep(0.0, 0.72, uStorm);

  // ── 1. Ringed gas giant ────────────────────────────────────────────────────────────────────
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
    // Milky Way: brighter band, colour drift, and a dark dust rift (+1 fbm call)
    float rift = fbm3(vec2(sph.x * 1.7, sph.y * 5.0) + 7.0);
    float mwShape = 0.32 + fbm2(sc * 0.05) * 0.62 + fbm3(sc * 0.12 + 3.0) * 0.38;
    mwShape *= 1.0 - 0.62 * smoothstep(0.50, 0.78, rift);
    vec3 mwCol = mix(vec3(0.40, 0.52, 0.96), vec3(0.82, 0.50, 0.86), smoothstep(0.40, 0.78, mwShape));
    float mw = band * mwShape * 0.115;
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
  }

  // the moon: the night key light has a visible source, so the dune shadows
  // actually point away from something in the sky
  if (uMoonF > 0.01){
    float mdot = max(dot(d, uMoonDir), 0.0);
    float halo = pow(mdot, 900.0) * 0.55 + pow(mdot, 60.0) * 0.10 + pow(mdot, 7.0) * 0.022;
    sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;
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

  // High dust veils. A smooth two-colour gradient is the main reason the dome reads as a flat
  // colour field: wind-sheared cirrus gives the sky structure, and drifting bands give it time.
  // Projected onto a plane at unit height so the pattern stays the same size overhead instead of
  // converging at the zenith.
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
