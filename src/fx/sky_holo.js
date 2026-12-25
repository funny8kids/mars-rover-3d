import * as THREE from 'three';

// Round 8 "Sky Vault" — sky holograms. Round 9 v2 adds the night-show layer.
//
// v2 (Round 9) keeps the R8 contract bit-for-bit — same 4 exports, same API members, same
// anchors/geometry/projection/clearance, same 8 R8 uniforms — and adds:
//   * setShow(level, phase): level 0..1 scales brightness x(1 + 0.6*level), all spin/scan/scroll
//     motion x(1 + 1.8*level) (a JS-integrated uShowT clock, so changing level never jumps a
//     phase) and switches show-only pattern layers (halo glyph re-batch, banner scroll/scan,
//     sphere extra data arcs, rune ignition wave). phase is a 0..1 normalized cycle position or
//     a 1..3 integer stage index (night_show.js stage 0..3). level = 0, phase = 0 is exact R8
//     baseline.
//   * tune = { intensity: 1 }: live multiplier applied to uLevel every frame (safe defaults).
// New uniforms: uShow (0..1), uShowT (accelerated clock; == uTime while the show is off),
// uShowPh (0..1 show phase). Everything show-only is multiplied by uShow, so at baseline it is
// exactly zero and the R8 shader math is unchanged.
//
// Four giant, world-anchored holographic projections hover over the pit skyline. They are pure
// GPU procedural shaders (no textures, no canvas, no external images, no CPU animation): each
// hologram is one closed piece of geometry (an annulus / a sphere / a quad / a disc) and one
// ShaderMaterial, so the whole layer costs exactly 4 draw calls and 1,506 triangles.
//
//   1. halo   通天光环   annulus Ø560 m around the spire axis, centre (-300, 1080, -700):
//                        double ring, tick rings, 3 gaps, inner glyph band (cyan / magenta).
//   2. sphere sphere       r = 130 m wireframe energy sphere at (80, 560, -330): lat/long grid,
//                        3 orbiting data arcs, 6 pulsing nodes, limb glow.
//   3. banner 垂幅       150 x 380 m vertical banner at (-520, 520, 330) facing the pit centre:
//                        block-glyph columns, header, progress ring, signal bars, scroll + glitch.
//   4. rune   gate rune ring   Ø200 m horizontal rune circle above the gate at (170, 380, 520):
//                        double outer ring, rune band, counter-rotating hexagram, pulse rings.
//
// Conventions (same contract as src/fx/neon_life.js):
//   * `import * as THREE from 'three'` is the only dependency.
//   * createSkyHolo(scene, opts) adds its group to `scene` (null is allowed for tooling) and
//     returns { group, update(dt, elapsed, camera, state), setPixelRatio, resize, dispose, counts }
//     plus convenience members { setQuality, materials, uniforms, poses }.
//   * group stays at the world origin; each mesh carries its fixed anchor matrix
//     (matrixAutoUpdate = false). Nothing is allocated in update().
//   * Materials: transparent + AdditiveBlending + depthWrite:false + depthTest:true + fog:false
//     + DoubleSide; output is linear HDR (the composer's OutputPass does ACES + sRGB).
//   * `state` reads the existing env.state keys nightF / duskF / stormF:
//         level = clamp01(nightF + 0.55 * duskF) * (1 - 0.70 * stormF) * intensity
//     night clear -> 1, dusk-only -> 0.55, night + sandstorm -> 0.30, day -> 0 (hidden).
//   * Deterministic: no Math.random, no Date, no per-frame allocation; every pattern is a pure
//     function of uTime and constants. Same inputs -> identical uniforms and pixels.
//
// Shading notes: every line is antialiased analytically from the projected pixel footprint
//     px = vDist / (uFocal * uPR)   [world metres per physical pixel]
// (uFocal is computed from camera.projectionMatrix.elements[5] * 0.5 * viewH, exactly the
// neon_life.js convention), so thin features get thicker/fainter instead of shimmering with
// distance and devicePixelRatio; no derivative extension is needed (strict ESSL 1.00).

// Fixed world anchors (metres; x = east, y = up, z = south). Keep in sync with REPORT.md.
export const SKY_HOLO_POSES = Object.freeze([
  Object.freeze({ key: 'halo',   name: 'holo-ascension-halo', x: -300, y: 1080, z: -700, ry: 0, size: 'Ø560 m annulus' }),
  Object.freeze({ key: 'sphere', name: 'holo-sphere',         x: 80,   y: 560,  z: -330, ry: 0, size: 'r=130 m sphere' }),
  Object.freeze({ key: 'banner', name: 'holo-banner',         x: -520, y: 520,  z: 330,  ry: 0, size: '150 x 380 m banner' }),
  Object.freeze({ key: 'rune',   name: 'holo-rune',           x: 170,  y: 380,  z: 520,  ry: 0, size: 'Ø200 m rune circle' }),
]);

// The banner faces the pit centre: three.js rotation.y so local +Z points at (0, 0) from (x, z)
// — the same faceCentre() convention megacity.js uses.
function faceCentre(x, z) { return Math.atan2(-x, -z); }

// Geometry budget is fixed and small: 96*2 (halo) + 32*19*2 (sphere) + 2 (banner) + 96 (rune).
export const SKY_HOLO_BUDGET = Object.freeze({
  holograms: 4, draws: 4, tris: 1506,
  trisByKey: Object.freeze({ halo: 192, sphere: 1216, banner: 2, rune: 96 }),
});

// ── shared vertex shader ─────────────────────────────────────────────────────────────────────
const HOLO_VS = /* glsl */`
varying vec3 vLocal;
varying vec3 vWorld;
varying float vDist;
void main() {
  vLocal = position;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vec4 mv = viewMatrix * wp;
  vDist = length(mv.xyz);
  gl_Position = projectionMatrix * mv;
}`;

// ── shared fragment prelude (ESSL 1.00: no arrays, no loops, no derivatives, float literals) ──
const HOLO_FS_HEAD = /* glsl */`
precision highp float;
uniform float uTime;    // elapsed seconds
uniform float uLevel;   // night/dusk/storm visibility (0..1, computed in update())
uniform float uStorm;   // env.state.stormF (0..1): extra flicker + glitch probability
uniform float uNight;   // env.state.nightF (0..1): colour guard
uniform float uDusk;    // env.state.duskF (0..1): warm dusk tint
uniform float uFocal;   // projectionMatrix.elements[5] * 0.5 * viewH  [CSS px]
uniform float uPR;      // renderer pixel ratio
uniform float uDetail;  // 0.55 std .. 1.0 hi/ultra; dims the finest pattern layers
uniform float uShow;    // 0..1 night-show level (setShow): brightness x(1+0.6*uShow) + show-only layers
uniform float uShowT;   // show-accelerated clock: d/dt = 1 + 1.8*uShow (== uTime while show is off)
uniform float uShowPh;  // 0..1 show phase => pattern batch / sweep offsets (0 at baseline)
varying vec3 vLocal;
varying vec3 vWorld;
varying float vDist;

// Hash without sine (Dave Hoskins style): stable across GPU drivers, deterministic.
float h21(vec2 p) {
  p = fract(p * vec2(123.34, 345.45));
  p += dot(p, p + 34.345);
  return fract(p.x * p.y);
}
// Distance d to a line axis, half width hw (metres), pixel footprint px (metres/pixel).
float aaLine(float d, float hw, float px) {
  float w = max(hw, px * 0.72);
  return 1.0 - smoothstep(w - px, w + px, d);
}
float duskTint(float dusk, float night) {
  return 0.55 * dusk * (1.0 - 0.6 * night);
}
`;

// ── 1. halo — 通天光环 ───────────────────────────────────────────────────────────────────────
const HALO_FS = HOLO_FS_HEAD + /* glsl */`
void main() {
  float r = length(vLocal.xz);
  float a = atan(vLocal.z, vLocal.x);
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 mag = vec3(1.0, 0.10, 0.68);
  vec3 white = vec3(0.84, 0.95, 1.0);
  vec3 col = vec3(0.0);

  float ar = a + uShowT * 0.11;   // outer assembly spin; uShowT runs x(1+1.8*uShow) faster in a show
  float ar2 = a - uShowT * 0.17;  // inner glyph band, opposite spin

  // outer band r 244..280: two rails, 3 gaps at 120 deg, minor/major tick rings, sweep
  float inOuter = step(244.0, r) * step(r, 280.0);
  float gd = 2.0943951;
  float ga = mod(ar - 0.55 + gd * 0.5, gd) - gd * 0.5;
  float gapMask = smoothstep(0.070, 0.095, abs(ga));
  float rail = aaLine(abs(r - 278.5), 1.0, px) * 2.0 + aaLine(abs(r - 245.4), 0.8, px) * 1.4;
  col += white * rail * gapMask * inOuter;
  float dashA = 0.5 + 0.5 * sin(ar * 24.0);
  col += cyan * (0.09 + 0.07 * dashA) * inOuter * gapMask;

  float tMinor = aaLine(abs(fract(ar * 19.098593 + 0.5) - 0.5) * 0.05235988 * r, 0.40, px);
  float bandMinor = smoothstep(259.0, 263.0, r) * (1.0 - smoothstep(271.0, 275.0, r));
  col += white * tMinor * bandMinor * 1.05 * gapMask * fine;

  float tMajor = aaLine(abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.65, px);
  float bandMajor = smoothstep(249.0, 253.0, r) * (1.0 - smoothstep(275.0, 279.0, r));
  col += white * tMajor * bandMajor * 1.65 * gapMask;

  float sweep = pow(0.5 + 0.5 * cos(ar - uShowT * 0.45), 22.0);
  col += white * sweep * inOuter * gapMask * 0.85;

  // middle dashed double ring r 210..224
  float dash2 = smoothstep(-0.25, 0.25, sin(ar2 * 36.0));
  col += mag * aaLine(abs(r - 211.4), 0.75, px) * 1.45 * (0.30 + 0.70 * dash2) * step(208.0, r);
  col += cyan * aaLine(abs(r - 222.6), 0.75, px) * 1.45 * (0.30 + 0.70 * (1.0 - dash2)) * step(r, 226.0);

  // inner symbol band r 156..198: 36 angular cells x 3 rows, each 4 x 5 block glyphs
  float inSym = step(156.0, r) * step(r, 198.0);
  col += cyan * (aaLine(abs(r - 157.4), 0.65, px) * 1.25 + aaLine(abs(r - 196.6), 0.65, px) * 1.25) * step(154.0, r) * step(r, 200.0);

  float cf = (ar2 + 3.14159265) * 5.72957795;   // 36 cells around the ring
  float ci = floor(cf);
  float cu = fract(cf);
  float rowf = (r - 162.0) / 10.0;              // 3 rows of 10 m
  float ri = floor(rowf);
  float rv = fract(rowf);
  float rowOk = step(0.0, rowf) * step(rowf, 2.9999);

  vec2 q = vec2(cu * 4.0, rv * 5.0);
  vec2 qi = floor(q);
  vec2 qf = fract(q);
  // show (uShow > 0): the symbol band swaps to a fresh batch stream and changes faster
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.45, 1.55, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float bit = step(0.46, h21(vec2(ci * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));
  float ax = clamp(px / max(0.04363 * r, 1.0), 0.05, 0.45);
  float ay = clamp(px / 2.0, 0.05, 0.45);
  vec2 bm = smoothstep(vec2(0.0), vec2(ax, ay), qf) * (1.0 - smoothstep(vec2(1.0 - ax, 1.0 - ay), vec2(1.0), qf));
  float cellMask = smoothstep(0.06, 0.16, cu) * (1.0 - smoothstep(0.84, 0.94, cu))
                 * smoothstep(0.05, 0.15, rv) * (1.0 - smoothstep(0.85, 0.95, rv));
  float sym = bit * bm.x * bm.y * cellMask * rowOk;
  vec3 symCol = mix(cyan, mag, step(0.5, h21(vec2(ci * 3.7 + 1.3, ri + 9.0))));
  col += symCol * sym * inSym * (0.55 + 0.45 * fine) * (0.80 + 0.30 * sin(uTime * 2.1 + ci * 0.7 + ri * 1.3));

  // show-only: a bright wave ring expanding from the inner hole to the outer rim (0 at baseline)
  float wr = fract(uShowT * 0.28 + uShowPh * 0.5);
  float waveR = 132.0 + 148.0 * wr;
  float dwv = (r - waveR) / 5.5;
  float showWave = exp(-dwv * dwv) * (1.0 - wr);
  col += white * showWave * uShow * 1.1;

  // time-quantised glitch sector + breathing flicker
  float glq = floor(uTime * 2.1);
  float glitch = step(h21(vec2(glq, 37.0)), 0.05 + 0.22 * uStorm);
  float glAng = (h21(vec2(glq, 5.0)) * 2.0 - 1.0) * 3.14159;
  float glBand = 1.0 - smoothstep(0.05, 0.11, abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  float drop = 1.0 - 0.5 * glitch * glBand;
  float fl = (0.86 + 0.14 * sin(uTime * 2.3) * sin(uTime * 0.61 + 1.7)) * (1.0 - 0.25 * uStorm);

  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 2. sphere — sphere ─────────────────────────────────────────────────────────────────────────
const SPHERE_FS = HOLO_FS_HEAD + /* glsl */`
float nodeGlow(vec3 n, vec3 d, float s) {
  float c = clamp(dot(n, d), -1.0, 1.0);
  float dm = acos(c) * 130.0;
  return exp(-(dm * dm) / (s * s));
}

void main() {
  vec3 n = normalize(vLocal);
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;
  float lat = asin(clamp(n.y, -1.0, 1.0));
  float lon = atan(n.z, n.x) + uShowT * 0.06;
  float cl = max(cos(lat), 0.001);

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 mag = vec3(1.0, 0.10, 0.68);
  vec3 amber = vec3(1.0, 0.46, 0.08);
  vec3 white = vec3(0.84, 0.95, 1.0);

  // lat / long grid, 15 deg cells on a 130 m sphere (arc lengths in metres)
  float uLat = lat * 3.8197186;
  float dLat = abs(fract(uLat + 0.5) - 0.5) * 0.26179939 * 130.0;
  float latLine = aaLine(dLat, 0.55, px) * smoothstep(0.06, 0.30, cl);
  float uLon = lon * 3.8197186;
  float dLon = abs(fract(uLon + 0.5) - 0.5) * 0.26179939 * 130.0 * cl;
  float lonLine = aaLine(dLon, 0.55, px) * smoothstep(0.04, 0.22, cl) * fine;

  // limb glow + back-hemisphere dimming (DoubleSide, no depth write)
  vec3 V = normalize(cameraPosition - vWorld);
  float ndv = abs(dot(n, V));
  float rim = pow(1.0 - ndv, 2.6);
  float face = gl_FrontFacing ? 1.0 : 0.5;

  vec3 col = vec3(0.0);
  col += cyan * (latLine * 0.90 + lonLine * 0.60) * face;
  col += cyan * rim * 1.05 * face;
  col += white * pow(rim, 4.0) * 0.85 * face;
  col += vec3(0.02, 0.09, 0.16) * (0.22 + rim) * face;

  // 3 orbiting data arcs (great-circle bands, rotating about Y)
  float ca = cos(uShowT * 0.11), sa = sin(uShowT * 0.11);
  vec3 nr = vec3(ca * n.x + sa * n.z, n.y, -sa * n.x + ca * n.z);

  vec3 k1 = normalize(vec3(0.35, 0.78, 0.52));
  float d1 = abs(dot(nr, k1)) * 130.0;
  float a1 = dot(nr, normalize(cross(k1, vec3(0.0, 0.0, 1.0))));
  float w1 = smoothstep(-0.30, -0.12, a1) * (1.0 - smoothstep(0.35, 0.55, a1));
  float dash1 = 0.55 + 0.45 * sin(a1 * 22.0 - uShowT * 2.6);
  col += white * aaLine(d1, 0.85, px) * w1 * dash1 * 1.55 * face;

  vec3 k2 = normalize(vec3(-0.62, 0.30, 0.72));
  float d2 = abs(dot(nr, k2)) * 130.0;
  float a2 = dot(nr, normalize(cross(k2, vec3(0.0, 0.0, 1.0))));
  float w2 = smoothstep(0.10, 0.25, a2) * (1.0 - smoothstep(0.60, 0.80, a2));
  float dash2 = 0.55 + 0.45 * sin(a2 * 19.0 + uShowT * 2.1);
  col += amber * aaLine(d2, 0.85, px) * w2 * dash2 * 1.45 * face;

  vec3 k3 = normalize(vec3(0.10, -0.86, 0.50));
  float d3 = abs(dot(nr, k3)) * 130.0;
  float a3 = dot(nr, normalize(cross(k3, vec3(0.0, 0.0, 1.0))));
  float w3 = smoothstep(-0.75, -0.55, a3) * (1.0 - smoothstep(-0.15, 0.05, a3));
  float dash3 = 0.55 + 0.45 * sin(a3 * 24.0 - uShowT * 3.0);
  col += mag * aaLine(d3, 0.85, px) * w3 * dash3 * 1.35 * face;

  // show-only data arcs: two extra great-circle bands, rotated with uShowT and swept by uShowPh
  // (every term is x uShow, so baseline uShow=0 leaves the R8 image unchanged)
  float cs = cos(uShowT * 0.23 + uShowPh * 6.2831853);
  float ss = sin(uShowT * 0.23 + uShowPh * 6.2831853);
  vec3 nr2 = vec3(cs * n.x + ss * n.z, n.y, -ss * n.x + cs * n.z);
  vec3 k4 = normalize(vec3(0.70, -0.45, 0.55));
  float d4 = abs(dot(nr2, k4)) * 130.0;
  float a4 = dot(nr2, normalize(cross(k4, vec3(0.0, 0.0, 1.0))));
  float w4 = smoothstep(-0.85, -0.70, a4) * (1.0 - smoothstep(0.55, 0.70, a4));
  float dash4 = 0.55 + 0.45 * sin(a4 * 26.0 - uShowT * 4.2);
  col += cyan * aaLine(d4, 0.9, px) * w4 * dash4 * 1.50 * uShow * face;
  vec3 k5 = normalize(vec3(-0.30, -0.60, 0.74));
  float d5 = abs(dot(nr2, k5)) * 130.0;
  float a5 = dot(nr2, normalize(cross(k5, vec3(0.0, 0.0, 1.0))));
  float w5 = smoothstep(-0.45, -0.30, a5) * (1.0 - smoothstep(0.50, 0.65, a5));
  float dash5 = 0.55 + 0.45 * sin(a5 * 21.0 + uShowT * 3.6);
  col += white * aaLine(d5, 0.9, px) * w5 * dash5 * 1.45 * uShow * face;

  // 6 pulsing nodes on the shell
  float s = max(2.0, px * 1.6);
  float nd = 0.0;
  nd += nodeGlow(n, normalize(vec3(0.80, 0.42, 0.42)), s) * (0.62 + 0.38 * sin(uTime * 1.7));
  nd += nodeGlow(n, normalize(vec3(-0.60, 0.55, 0.58)), s) * (0.62 + 0.38 * sin(uTime * 2.3 + 1.4));
  nd += nodeGlow(n, normalize(vec3(0.15, -0.68, 0.72)), s) * (0.62 + 0.38 * sin(uTime * 1.3 + 2.7));
  nd += nodeGlow(n, normalize(vec3(0.55, -0.20, -0.81)), s) * (0.62 + 0.38 * sin(uTime * 1.9 + 4.1));
  nd += nodeGlow(n, normalize(vec3(-0.75, -0.35, 0.56)), s) * (0.62 + 0.38 * sin(uTime * 2.6 + 5.3));
  nd += nodeGlow(n, normalize(vec3(0.10, 0.90, -0.42)), s) * (0.62 + 0.38 * sin(uTime * 1.5 + 0.6));
  col += cyan * nd * 1.5 * (1.0 + 0.8 * uShow) * face;
  col += white * pow(min(nd, 1.0), 6.0) * 1.6 * (1.0 + 0.6 * uShow) * face;

  // vertical scan sweep
  float sweep = exp(-pow((fract(uShowT * 0.09) * 2.8 - 1.4 - n.y) * 5.5, 2.0));
  col += cyan * sweep * (latLine + lonLine) * 0.75 * face;

  float fl = (0.88 + 0.12 * sin(uTime * 2.1) * sin(uTime * 0.57 + 2.2)) * (1.0 - 0.25 * uStorm);
  col *= mix(vec3(1.0), vec3(1.12, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 3. banner — 垂幅 ─────────────────────────────────────────────────────────────────────────
const BANNER_FS = HOLO_FS_HEAD + /* glsl */`
float glyphBlock(vec2 q, vec2 id, vec2 aa) {
  vec2 g = q * vec2(5.0, 7.0);
  vec2 gi = floor(g);
  vec2 gf = fract(g);
  float bit = step(0.44, h21(id * 9.13 + gi));
  vec2 m = smoothstep(vec2(0.0), aa, gf) * (1.0 - smoothstep(vec2(1.0) - aa, vec2(1.0), gf));
  return bit * m.x * m.y;
}

void main() {
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;
  float x = vLocal.x;
  float y = vLocal.y;

  // time-quantised signal break: a horizontal band dislocates sideways and fills with noise
  float gq = floor(uTime * 2.7);
  float gh = h21(vec2(gq, 11.0));
  float gy = (h21(vec2(gq, 3.0)) * 2.0 - 1.0) * 170.0;
  float band = step(gh, 0.10 + 0.22 * uStorm) * (1.0 - smoothstep(4.0, 9.0, abs(y - gy)));
  x += band * (h21(vec2(gq, 5.0)) * 18.0 - 9.0);

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 mag = vec3(1.0, 0.10, 0.68);
  vec3 amber = vec3(1.0, 0.46, 0.08);
  vec3 white = vec3(0.84, 0.95, 1.0);
  vec3 col = vec3(0.0);

  // frame: cyan outer + magenta inner border (150 x 380 m board)
  float borderV = aaLine(abs(abs(x) - 73.2), 0.9, px) * (1.0 - smoothstep(186.5, 188.5, abs(y)));
  float borderH = aaLine(abs(abs(y) - 186.8), 0.9, px) * (1.0 - smoothstep(72.0, 74.5, abs(x)));
  col += cyan * (borderV + borderH) * 1.55;
  float innerV = aaLine(abs(abs(x) - 70.6), 0.45, px) * (1.0 - smoothstep(183.5, 185.0, abs(y)));
  float innerH = aaLine(abs(abs(y) - 184.2), 0.45, px) * (1.0 - smoothstep(69.5, 71.5, abs(x)));
  col += mag * (innerV + innerH) * 0.85;

  // header y 150..178: 6 big block glyphs + underline + tick ruler
  float hx = (x + 68.0) / 22.66667;
  float hcol = floor(hx);
  float hu = fract(hx);
  float hIn = step(0.0, hx) * step(hx, 5.9999) * step(150.0, y) * step(y, 178.0);
  float hv = (y - 150.0) / 28.0;
  float hg = glyphBlock(vec2(0.12 + 0.76 * hu, 0.12 + 0.76 * hv),
                        vec2(hcol, 71.0 + floor(uShowT * mix(0.7, 1.9, uShow) + step(0.001, uShow) * 13.0)),
                        vec2(clamp(px / 3.44, 0.04, 0.45), clamp(px / 3.04, 0.04, 0.45)));
  col += mix(white, cyan, 0.35) * hg * hIn * 1.55 * (0.65 + 0.35 * fine);
  col += cyan * aaLine(abs(y - 147.4), 0.9, px) * (1.0 - smoothstep(70.0, 72.0, abs(x))) * 1.6;
  float ht = abs(fract((x + 68.0) / 5.666667 + 0.5) - 0.5) * 5.666667;
  col += white * aaLine(ht, 0.35, px) * step(180.2, y) * step(y, 183.4) * step(-68.0, x) * step(x, 68.0) * 0.9 * fine;

  // body y -70..142: 5 columns of 5x7 glyph blocks scrolling upward
  float yb = y - uShowT * 11.0;   // scroll: x(1+1.8*uShow) faster during a show
  float bx = (x + 68.0) / 27.2;
  float bcol = floor(bx);
  float bu = fract(bx);
  float by = (yb + 6000.0) / 24.0;
  float brow = floor(by);
  float bv = fract(by);
  float bodyIn = smoothstep(-72.0, -69.0, y) * (1.0 - smoothstep(139.0, 142.0, y))
               * step(0.0, bx) * step(bx, 4.9999);
  float gb = glyphBlock(vec2(0.12 + 0.76 * bu, 0.12 + 0.76 * bv),
                        vec2(bcol + 13.0, brow + 5.0),
                        vec2(clamp(px / 4.13, 0.04, 0.45), clamp(px / 2.60, 0.04, 0.45)));
  float ch = h21(vec2(bcol + 3.1, brow + 7.7));
  vec3 gcol = mix(cyan, white, step(0.55, ch));
  gcol = mix(gcol, mag, step(0.88, h21(vec2(bcol + 9.3, brow + 1.1))));
  gcol = mix(gcol, amber, step(0.94, h21(vec2(bcol + 5.7, brow + 4.4))));
  float gbr = 0.55 + 0.65 * ch + 0.9 * step(0.93, ch);
  col += gcol * gb * bodyIn * gbr * fine * (0.70 + 0.30 * sin(uTime * 1.6 + ch * 9.0));

  // progress ring, centre (-30, -124): track r 27..35, 24 outer ticks, core
  vec2 pc = vec2(x + 30.0, y + 124.0);
  float pr = length(pc);
  float pang = atan(pc.y, pc.x);
  float pa = fract((1.5707963 - pang) / 6.2831853);   // 0 at 12 o'clock, clockwise
  float prog = fract(uShowT * 0.043 + 0.08 + uShowPh * 0.25);
  float arcOn = 1.0 - smoothstep(prog - 0.008, prog + 0.008, pa);
  float ringBand = step(27.0, pr) * step(pr, 35.0);
  col += cyan * ringBand * (0.16 + 1.35 * arcOn);
  col += white * ringBand * aaLine(abs(pa - prog) * 6.2831853 * pr, 2.2, px) * 0.9;
  col += cyan * (aaLine(abs(pr - 27.0), 0.5, px) + aaLine(abs(pr - 35.0), 0.5, px)) * 1.15;
  float pt = abs(fract(pa * 24.0 + 0.5) - 0.5) * (6.2831853 / 24.0) * pr;
  col += white * aaLine(pt, 0.35, px) * step(36.5, pr) * step(pr, 39.5) * 0.9 * fine;
  col += white * exp(-pr * pr / 42.0) * 1.25;
  col += cyan * aaLine(abs(pr - 12.0), 0.5, px) * 0.9;

  // signal bars, x 8..69, baseline y -178
  float bxf = (x - 8.0) / 5.5;
  float bi = floor(bxf);
  float buu = fract(bxf);
  float barsIn = step(0.0, bxf) * step(bxf, 10.9999) * step(-180.0, y) * step(y, -84.0);
  float barW = smoothstep(0.14, 0.32, buu) * (1.0 - smoothstep(0.68, 0.86, buu));
  float bh = 10.0 + 66.0 * pow(abs(sin(uShowT * 1.9 + bi * 0.83)), 1.5) * (0.45 + 0.55 * h21(vec2(bi, floor(uShowT * 2.5))));
  float hgt = y + 178.0;
  float barTop = 1.0 - smoothstep(bh - max(1.2, px * 0.8), bh + px * 0.8, hgt);
  float bar = barW * smoothstep(0.0, px, hgt) * barTop * barsIn;
  vec3 barCol = mix(amber, cyan, step(0.5, mod(bi, 2.0)));
  col += barCol * bar * 1.35 * fine;
  col += barCol * barW * smoothstep(0.0, px, hgt) * step(hgt, 76.0) * barsIn * 0.05;

  // show-only: a bright scan line sweeping down the board (0 at baseline)
  float showY = fract(uShowT * 0.17 + uShowPh) * 420.0 - 210.0;
  float dsy = (y - showY) * 0.15;
  float showBand = exp(-dsy * dsy) * (1.0 - smoothstep(72.0, 75.0, abs(x)));
  col += cyan * showBand * uShow * 0.55;

  // footer line
  col += cyan * aaLine(abs(y + 181.4), 0.6, px) * (1.0 - smoothstep(70.0, 72.0, abs(x))) * 1.0;

  // glitch band mix + flicker + signal dropout
  float nz = step(0.55, h21(vec2(floor(x * 0.8), floor(y * 1.1) + gq)));
  col = mix(col, col * 0.30 + white * (0.35 + 0.45 * nz), band * 0.75);

  float fl = (0.86 + 0.14 * sin(uTime * 6.3) * sin(uTime * 1.7 + 0.4));
  fl *= 1.0 - 0.32 * step(h21(vec2(floor(uTime * 5.0), 29.0)), 0.055);
  fl *= 1.0 - 0.22 * uStorm;

  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 4. rune — gate rune ring ───────────────────────────────────────────────────────────────────────
const RUNE_FS = HOLO_FS_HEAD + /* glsl */`
void main() {
  float r = length(vLocal.xz);
  float a = atan(vLocal.z, vLocal.x);
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 mag = vec3(1.0, 0.10, 0.68);
  vec3 amber = vec3(1.0, 0.46, 0.08);
  vec3 white = vec3(0.84, 0.95, 1.0);
  vec3 col = vec3(0.0);

  float ar = a + uShowT * 0.12;
  float ar2 = a - uShowT * 0.19;

  // 1. outer double ring r 90..96 + two tick rings
  col += cyan * (aaLine(abs(r - 90.6), 0.65, px) + aaLine(abs(r - 95.4), 0.65, px)) * 1.65;
  float t1 = aaLine(abs(fract(ar * 19.098593 + 0.5) - 0.5) * 0.05235988 * r, 0.30, px);
  col += white * t1 * smoothstep(90.6, 91.3, r) * (1.0 - smoothstep(94.7, 95.4, r)) * 0.95 * fine;
  float t2 = aaLine(abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.42, px);
  col += white * t2 * smoothstep(84.0, 85.0, r) * (1.0 - smoothstep(89.6, 90.6, r)) * 1.35;

  // 2. rune band r 72..88: 24 cells x 2 rows, 3 x 3 blocks per cell
  col += mag * (aaLine(abs(r - 72.4), 0.55, px) + aaLine(abs(r - 87.6), 0.55, px)) * 1.15;
  float cf = (ar2 + 3.14159265) * 3.8197186;
  float ci = floor(cf);
  float cu = fract(cf);
  float rowf = (r - 74.0) / 6.0;
  float ri = floor(rowf);
  float rv = fract(rowf);
  float rowOk = step(0.0, rowf) * step(rowf, 1.9999);
  vec2 q = vec2(cu * 3.0, rv * 3.0);
  vec2 qi = floor(q);
  vec2 qf = fract(q);
  // show: the rune band swaps batch stream and runes ignite in a rotating wave (lit threshold
  // 0.46 -> 0.16..0.35). uShow=0 keeps threshold exactly 0.46 (baseline).
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.40, 1.50, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float hb = h21(vec2(ci * 5.73 + qi.x + gph * 1.11, ri * 3.31 + qi.y + 0.7));
  float ignite = 0.5 + 0.5 * sin(ar2 * 3.0 + uShowPh * 6.2831853 - uShowT * 1.4);
  float bit = step(0.46 - 0.30 * uShow * (0.35 + 0.65 * ignite), hb);
  float ax = clamp(px / max(0.08727 * r, 1.0), 0.05, 0.45);
  float ay = clamp(px / 2.0, 0.05, 0.45);
  vec2 bm = smoothstep(vec2(0.0), vec2(ax, ay), qf) * (1.0 - smoothstep(vec2(1.0 - ax, 1.0 - ay), vec2(1.0), qf));
  float cellMask = smoothstep(0.08, 0.20, cu) * (1.0 - smoothstep(0.80, 0.92, cu))
                 * smoothstep(0.06, 0.16, rv) * (1.0 - smoothstep(0.84, 0.94, rv));
  float rune = bit * bm.x * bm.y * cellMask * rowOk;
  vec3 runeCol = mix(mag, cyan, step(0.5, h21(vec2(ci * 2.1 + 4.0, ri + 2.0))));
  runeCol = mix(runeCol, white, 0.35 * uShow * (0.4 + 0.6 * ignite));
  col += runeCol * rune * (0.55 + 0.45 * fine) * (0.85 + 0.30 * sin(uTime * 2.0 + ci * 0.5 + ri * 1.7));

  // 3. dashed ring r 60..64 (36 dashes, counter-spin)
  float dsh = smoothstep(-0.25, 0.25, sin(ar * 36.0));
  col += mag * aaLine(abs(r - 62.0), 0.7, px) * 1.35 * (0.30 + 0.70 * dsh);

  // 4. hexagram r <= 54: two counter-rotating equilateral triangles (edge lines at R/2 = 27)
  vec2 p = vLocal.xz;
  float rot = uShowT * 0.22;
  float rot2 = -uShowT * 0.22 + 1.0471976;
  float hex = 0.0;
  hex += aaLine(abs(dot(p, vec2(cos(rot), sin(rot))) - 27.0), 0.75, px);
  hex += aaLine(abs(dot(p, vec2(cos(rot + 2.0943951), sin(rot + 2.0943951))) - 27.0), 0.75, px);
  hex += aaLine(abs(dot(p, vec2(cos(rot + 4.1887902), sin(rot + 4.1887902))) - 27.0), 0.75, px);
  hex += aaLine(abs(dot(p, vec2(cos(rot2), sin(rot2))) - 27.0), 0.75, px);
  hex += aaLine(abs(dot(p, vec2(cos(rot2 + 2.0943951), sin(rot2 + 2.0943951))) - 27.0), 0.75, px);
  hex += aaLine(abs(dot(p, vec2(cos(rot2 + 4.1887902), sin(rot2 + 4.1887902))) - 27.0), 0.75, px);
  hex *= 1.0 - smoothstep(54.0, 57.0, r);
  col += mix(amber, white, 0.40) * hex * 1.15 * (1.0 + 0.5 * uShow);

  // 5. inner ring r 24..30 + 12 ticks + glowing core
  col += cyan * (aaLine(abs(r - 24.6), 0.65, px) * 1.45 + aaLine(abs(r - 29.6), 0.55, px) * 1.05);
  float t3 = aaLine(abs(fract(ar * 7.6394373 + 0.5) - 0.5) * 0.1308997 * r, 0.38, px);
  col += white * t3 * smoothstep(24.6, 25.4, r) * (1.0 - smoothstep(28.8, 29.6, r)) * 1.0 * fine;
  col += white * exp(-r * r / 70.0) * (1.25 + 0.50 * uShow);
  col += cyan * exp(-r * r / 900.0) * (0.40 + 0.20 * uShow);

  // 6. six spokes r 63..71
  float sp = aaLine(abs(fract(ar * 0.95492966 + 0.5) - 0.5) * 0.1308997 * r, 0.45, px);
  col += cyan * sp * smoothstep(62.5, 64.5, r) * (1.0 - smoothstep(70.0, 72.0, r)) * 0.75;

  // 7. expanding pulse rings
  float pulse = pow(max(0.0, sin((r - uShowT * 14.0) * 0.28)), 12.0);
  col += cyan * pulse * 0.30 * (1.0 - smoothstep(90.0, 96.0, r));
  // show-only second pulse wave, white and faster (0 at baseline)
  float pulse2 = pow(max(0.0, sin((r - uShowT * 24.0) * 0.24)), 16.0);
  col += white * pulse2 * 0.40 * uShow * (1.0 - smoothstep(90.0, 96.0, r));

  // glitch sector + flicker
  float glq = floor(uTime * 1.9);
  float glitch = step(h21(vec2(glq, 53.0)), 0.05 + 0.22 * uStorm);
  float glAng = (h21(vec2(glq, 7.0)) * 2.0 - 1.0) * 3.14159;
  float glBand = 1.0 - smoothstep(0.10, 0.18, abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  float drop = 1.0 - 0.5 * glitch * glBand;
  float fl = (0.87 + 0.13 * sin(uTime * 2.6) * sin(uTime * 0.49 + 1.1)) * (1.0 - 0.25 * uStorm);

  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh'];

function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }

function makeUniforms(pr, detail) {
  return {
    uTime: { value: 0 },
    uLevel: { value: 0 },
    uStorm: { value: 0 },
    uNight: { value: 0 },
    uDusk: { value: 0 },
    uFocal: { value: 700 },
    uPR: { value: pr },
    uDetail: { value: detail },
    uShow: { value: 0 },
    uShowT: { value: 0 },
    uShowPh: { value: 0 },
  };
}

function makeMaterial(name, fragmentShader, pr, detail) {
  return new THREE.ShaderMaterial({
    name,
    uniforms: makeUniforms(pr, detail),
    vertexShader: HOLO_VS,
    fragmentShader,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
    side: THREE.DoubleSide,
    toneMapped: false,
  });
}

function trisOf(geo) {
  const idx = geo.getIndex();
  return idx ? idx.count / 3 : geo.getAttribute('position').count / 3;
}

export function createSkyHolo(scene, opts = {}) {
  const intensity = Number.isFinite(opts.intensity) ? Math.max(0, opts.intensity) : 1;
  let pixelRatio = Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0 ? opts.pixelRatio : ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  let viewH = Number.isFinite(opts.height) && opts.height > 0 ? opts.height : ((typeof window !== 'undefined' && window.innerHeight) || 900);
  let detail = Number.isFinite(opts.detail) ? clamp01(opts.detail) : 1;
  const enabled = [true, true, true, true];
  if (opts.enable && typeof opts.enable === 'object') {
    for (let i = 0; i < 4; i++) {
      const k = SKY_HOLO_POSES[i].key;
      if (opts.enable[k] === false) enabled[i] = false;
    }
  }

  // Live tuning knob (v2): tune.intensity multiplies uLevel every frame. 1 = neutral.
  const tune = { intensity: 1 };
  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.intensity)) {
    tune.intensity = Math.min(4, Math.max(0, opts.tune.intensity));
  }

  const group = new THREE.Group();
  group.name = 'sky-holo';
  group.userData.rsbNoMerge = true;

  // ── geometry (all local, origin at each hologram's own centre) ────────────────────────────
  const haloGeo = new THREE.RingGeometry(132, 280, 96, 1);      // Ø560 m annulus
  haloGeo.rotateX(-Math.PI / 2);                                  // lie in XZ (horizontal)
  haloGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 280);

  const sphereGeo = new THREE.SphereGeometry(130, 32, 20);        // r = 130 m
  sphereGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 130);

  const bannerGeo = new THREE.PlaneGeometry(150, 380, 1, 1);      // 150 x 380 m, +Z faces pit
  bannerGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), Math.hypot(75, 190));

  const runeGeo = new THREE.CircleGeometry(100, 96);              // Ø200 m disc
  runeGeo.rotateX(-Math.PI / 2);
  runeGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 100);

  const geometries = [haloGeo, sphereGeo, bannerGeo, runeGeo];
  const materials = [
    makeMaterial('SkyHoloHalo', HALO_FS, pixelRatio, detail),
    makeMaterial('SkyHoloSphere', SPHERE_FS, pixelRatio, detail),
    makeMaterial('SkyHoloBanner', BANNER_FS, pixelRatio, detail),
    makeMaterial('SkyHoloRune', RUNE_FS, pixelRatio, detail),
  ];

  // Fixed WP anchors. opts.poses may override individual entries ({ key: { x, y, z, ry } }) for a
  // coordinator nudge without editing the module; `ry` defaults to faceCentre() for the banner.
  const poses = SKY_HOLO_POSES.map(p => {
    const o = opts.poses && typeof opts.poses === 'object' ? opts.poses[p.key] : null;
    const x = o && Number.isFinite(o.x) ? o.x : p.x;
    const y = o && Number.isFinite(o.y) ? o.y : p.y;
    const z = o && Number.isFinite(o.z) ? o.z : p.z;
    const ry0 = p.key === 'banner' ? faceCentre(x, z) : 0;
    const ry = o && Number.isFinite(o.ry) ? o.ry : ry0;
    return { key: p.key, name: p.name, x, y, z, ry };
  });

  const meshes = [];
  for (let i = 0; i < 4; i++) {
    const mesh = new THREE.Mesh(geometries[i], materials[i]);
    mesh.name = SKY_HOLO_POSES[i].name;
    mesh.position.set(poses[i].x, poses[i].y, poses[i].z);
    mesh.rotation.y = poses[i].ry;
    mesh.updateMatrix();
    mesh.matrixAutoUpdate = false;
    // Explicit bounding spheres are set above, so three's own frustum test can cull a hologram
    // that is out of view (draws drop below 4 without any extra work).
    mesh.userData.rsbNoMerge = true;
    group.add(mesh);
    meshes.push(mesh);
  }
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── state ─────────────────────────────────────────────────────────────────────────────────
  let clockT = 0;
  let focalCss = 700;
  let disposed = false;
  // Show layer (v2): setShow(level, phase) stores level 0..1 + phase 0..1; update() integrates
  // showClock at d/dt = 1 + 1.8*showLevel (equals clockT exactly whenever the show stays off).
  let showLevel = 0;
  let showPhase = 0;
  let showLead = 0;   // extra rotation time accumulated by the show (0 = bit-exact baseline)
  let showClock = 0;  // clockT + showLead, written to uShowT

  const trisByKey = {
    halo: trisOf(haloGeo), sphere: trisOf(sphereGeo),
    banner: trisOf(bannerGeo), rune: trisOf(runeGeo),
  };
  const tris = trisByKey.halo + trisByKey.sphere + trisByKey.banner + trisByKey.rune;

  const counts = {
    holograms: 4,
    draws: 4,
    activeDraws: 0,
    tris,
    trisHalo: trisByKey.halo,
    trisSphere: trisByKey.sphere,
    trisBanner: trisByKey.banner,
    trisRune: trisByKey.rune,
    verts: haloGeo.getAttribute('position').count + sphereGeo.getAttribute('position').count
         + bannerGeo.getAttribute('position').count + runeGeo.getAttribute('position').count,
    maxTris: tris,
    maxDraws: 4,
    level: 0,
    show: 0,
    showPhase: 0,
    showClock: 0,
  };

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    const prevClock = clockT;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;
    // show clock: showLead accumulates the extra time (deltaT * 1.8 * showLevel), so
    // showClock = clockT + showLead advances at x(1 + 1.8*showLevel) and is bit-identical to
    // clockT whenever the show has never been on (showLead === 0).
    const deltaT = clockT > prevClock ? clockT - prevClock : 0;
    showLead += deltaT * (1.8 * showLevel);
    showClock = clockT + showLead;

    if (camera && camera.projectionMatrix && camera.projectionMatrix.elements) {
      const f = camera.projectionMatrix.elements[5];
      if (Number.isFinite(f) && f > 0) focalCss = f * 0.5 * viewH;
    }

    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    // tune.intensity is a live multiplier; non-finite falls back to 1, clamped to [0, 4].
    const tv = tune.intensity;
    const ti = Number.isFinite(tv) ? Math.min(4, Math.max(0, tv)) : 1;
    const lvl = clamp01(nf + 0.55 * df) * (1 - 0.70 * sf) * intensity * ti;
    const ph = showLevel > 0 ? showPhase : 0;

    for (let i = 0; i < 4; i++) {
      const u = materials[i].uniforms;
      u.uTime.value = clockT;
      u.uLevel.value = lvl;
      u.uStorm.value = sf;
      u.uNight.value = nf;
      u.uDusk.value = df;
      u.uFocal.value = focalCss;
      u.uPR.value = pixelRatio;
      u.uShow.value = showLevel;
      u.uShowT.value = showClock;
      u.uShowPh.value = ph;
    }

    const on = lvl > 0.004;
    let active = 0;
    for (let i = 0; i < 4; i++) {
      const vis = on && enabled[i];
      meshes[i].visible = vis;
      if (vis) active++;
    }
    counts.level = lvl;
    counts.activeDraws = active;
    counts.show = showLevel;
    counts.showPhase = ph;
    counts.showClock = showClock;
  }

  // setShow(level, phase) — night-show entry point (v2). `level` 0..1 scales the brightness
  // (x(1+0.6*level)), the spin/scan/scroll clock (x(1+1.8*level)) and the show-only pattern
  // layers. `phase` picks the pattern batch / sweep offset: 0..1 is a normalized show-cycle
  // position (fract-wrapped), while an integer stage index 1..3 (night_show.js stage 0..3) maps
  // to 0.25 / 0.5 / 0.75 so the four stages get four distinct batches. Missing or non-finite
  // level -> 0; missing/non-finite phase keeps the previous one. level == 0 resets the phase and
  // is exact R8 baseline. The value persists until the next call (call setShow(0) at the end of a
  // show). Zero allocation, safe after dispose.
  function setShow(level, phase) {
    if (disposed) return;
    const lv = Number.isFinite(level) ? clamp01(level) : 0;
    if (Number.isFinite(phase)) {
      let p0;
      if (phase >= 1 && phase <= 3 && phase === Math.floor(phase)) p0 = phase * 0.25;   // stage index
      else p0 = phase - Math.floor(phase);
      if (!(p0 >= 0 && p0 < 1)) p0 = 0;   // guard fract() rounding to 1.0
      showPhase = p0;
    }
    showLevel = lv;
    if (lv <= 0) showPhase = 0;
    const ph = lv > 0 ? showPhase : 0;
    for (let i = 0; i < 4; i++) {
      const u = materials[i].uniforms;
      u.uShow.value = lv;
      u.uShowPh.value = ph;
    }
    counts.show = lv;
    counts.showPhase = ph;
  }

  function setPixelRatio(pr) {
    if (Number.isFinite(pr) && pr > 0) {
      pixelRatio = Math.max(0.25, Math.min(4, pr));
      for (let i = 0; i < 4; i++) materials[i].uniforms.uPR.value = pixelRatio;
    }
  }

  // Optional quality hook (same call pattern as neon_life.js): a number is treated as a pixel
  // ratio; 'std' dims the finest glyph/tick layers to 55 %, 'hi' to 85 %, 'ultra' to 100 %.
  // The four holograms always stay on — the layer is only 4 draws / 1,506 tris at every tier.
  function setQuality(q) {
    if (typeof q === 'number' && Number.isFinite(q)) { setPixelRatio(q); return; }
    const key = String(q || '').toLowerCase();
    detail = key === 'std' ? 0.55 : key === 'hi' ? 0.85 : 1.0;
    for (let i = 0; i < 4; i++) materials[i].uniforms.uDetail.value = detail;
  }

  function resize(w, h) {
    if (Number.isFinite(h) && h > 0) viewH = h;
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (scene && typeof scene.remove === 'function') scene.remove(group);
    for (let i = 0; i < 4; i++) {
      geometries[i].dispose();
      materials[i].dispose();
      meshes[i].visible = false;
    }
    group.clear();
    counts.activeDraws = 0;
    counts.level = 0;
  }

  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, tune };
}

export default createSkyHolo;
