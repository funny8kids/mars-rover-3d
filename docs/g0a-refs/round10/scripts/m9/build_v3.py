#!/usr/bin/env python3
"""build_v3.py — deterministic build of out/sky_holo.js (Round 10 v3) from the R9 v2 baseline
(docs/g0a-refs/round9/modules/sky_holo.js == src/fx/sky_holo.js at HEAD faf9383).

Every edit is an exact single-match replacement; the baseline sha256 is asserted first.
Run twice -> byte-identical output (sha256 printed).
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
BASE = os.path.join(REPO, 'docs', 'g0a-refs', 'round9', 'modules', 'sky_holo.js')
OUT = os.path.join(ROOT, 'out', 'sky_holo.js')
BASE_SHA = 'acde7ab05a213f6d38a0aa8ebef51811af185a1330271d69805392cc777bb56f'

def sha(b):
    return hashlib.sha256(b).hexdigest()

src = open(BASE, encoding='utf8').read()
assert sha(src.encode()) == BASE_SHA, 'R9 baseline sha mismatch: %s' % sha(src.encode())

edits = []
def rep(old, new, tag):
    global src
    n = src.count(old)
    assert n == 1, 'anchor %s matched %d times' % (tag, n)
    src = src.replace(old, new)
    edits.append(tag)

# ── 1. header comment ─────────────────────────────────────────────────────────────────────────
rep(
"""// Round 8 "Sky Vault" — sky holograms. Round 9 v2 adds the night-show layer.
//""",
"""// Round 8 "Sky Vault" — sky holograms. Round 9 v2 adds the night-show layer.
// Round 10 v3 adds two low-altitude, photo/chase-visible bodies + program-switching show batches.
//
// v3 (Round 10) is a strict contract superset of v2: the R8 four holograms keep their anchors,
// geometry, shaders and the 11 v2 uniforms bit-for-bit (baseline uShow=0 is unchanged), and the
// module adds:
//   * SKY_HOLO_LOW_POSES: two low-altitude bodies at y in [180, 360] around the plaza/pit so the
//     layer reads from the photo (55 deg, pitch -10.5 deg -> top +17 deg) and chase (56 deg,
//     pitch -11.7 deg -> top +16.3 deg) cameras instead of only from the sky:
//       5. lowring  low sky ring   horizontal annulus r 840..960 m at y = 190 m around the plaza
//                                  (12-14 deg elevation from the pit: glows through the skyline
//                                  gaps around the whole horizon).
//       6. band     horizon light band   open cylinder r = 1400 m, y 220..360 m (anchor 290):
//                                  an aurora curtain wrapped around the skyline.
//     -> 6 draws / 1,954 tris total (still one closed geometry + one ShaderMaterial per body).
//   * setShow(level, phase, program) "setShow v2": program = 0/'A' (cyan tide), 1/'B' (magenta
//     storm), 2/'C' (white-hot finale) switches palette, sector/column counts, glyph batch
//     streams and show waves on ALL six bodies while a show runs (all program terms are x uShow,
//     so baseline is unchanged); program omitted keeps the current program; level 0 resets it.
//     Also accepts one object ({ level, phase, program }), plus setProgram(p) and show().
//   * tune = { intensity: 1, low: 1 }: `low` scales only the two low bodies (default 1).
//   * new uniform uShowProg (0..2) on all six materials; counts adds lowBodies, activeLow,
//     lowLevel, trisLowRing, trisBand, program.
//   * update()/setShow() remain zero-allocation and deterministic (no Math.random/Date).
//""", 'header')

rep(
"""// Four giant, world-anchored holographic projections hover over the pit skyline. They are pure
// GPU procedural shaders (no textures, no canvas, no external images, no CPU animation): each
// hologram is one closed piece of geometry (an annulus / a sphere / a quad / a disc) and one
// ShaderMaterial, so the whole layer costs exactly 4 draw calls and 1,506 triangles.
//""",
"""// Six world-anchored holographic projections: the four giant R8 sky bodies plus the two R10
// low-altitude bodies. They are pure GPU procedural shaders (no textures, no canvas, no external
// images, no CPU animation): each hologram is one closed piece of geometry (an annulus / a
// sphere / a quad / a disc / a second annulus / an open cylinder) and one ShaderMaterial, so the
// whole layer costs exactly 6 draw calls and 1,954 triangles.
//
//   5. lowring 低空光环   horizontal annulus r 840..960 m at y = 190 m around the plaza (0, 190, 0):
//                        double rails, tick rings, sector glyph band, comet sweep, show waves.
//   6. band    天际光带   open cylinder r = 1400 m, y 220..360 m at (0, 290, 0): 60 aurora
//                        columns, data blocks, sweep pulse, show ignition columns.
//""", 'header bodies')

# ── 2. exports: low poses + programs + budget ─────────────────────────────────────────────────
rep(
"""// The banner faces the pit centre: three.js rotation.y so local +Z points at (0, 0) from (x, z)
// — the same faceCentre() convention megacity.js uses.
function faceCentre(x, z) { return Math.atan2(-x, -z); }

// Geometry budget is fixed and small: 96*2 (halo) + 32*19*2 (sphere) + 2 (banner) + 96 (rune).
export const SKY_HOLO_BUDGET = Object.freeze({
  holograms: 4, draws: 4, tris: 1506,
  trisByKey: Object.freeze({ halo: 192, sphere: 1216, banner: 2, rune: 96 }),
});
""",
"""// v3 low-altitude bodies (anchors in metres; y in [180, 360] per the R10 brief). The first four
// R8 anchors above are unchanged — these two are appended, never replacing anything.
export const SKY_HOLO_LOW_POSES = Object.freeze([
  Object.freeze({ key: 'lowring', name: 'holo-lowring', x: 0, y: 190, z: 0, ry: 0, size: 'Ø1920 m low sky ring (r 840..960, y=190)' }),
  Object.freeze({ key: 'band',    name: 'holo-band',    x: 0, y: 290, z: 0, ry: 0, size: 'r=1400 m x 140 m horizon light band (y 220..360)' }),
]);

// Show programs (setShow v2): A cyan tide / B magenta storm / C white-hot finale.
export const SKY_HOLO_PROGRAMS = Object.freeze([
  Object.freeze({ key: 'A', name: 'cyan-tide', program: 0 }),
  Object.freeze({ key: 'B', name: 'magenta-storm', program: 1 }),
  Object.freeze({ key: 'C', name: 'white-hot', program: 2 }),
]);

// The banner faces the pit centre: three.js rotation.y so local +Z points at (0, 0) from (x, z)
// — the same faceCentre() convention megacity.js uses.
function faceCentre(x, z) { return Math.atan2(-x, -z); }

// Geometry budget is fixed and small: 96*2 (halo) + 32*19*2 (sphere) + 2 (banner) + 96 (rune)
// + 128*2 (lowring) + 96*2 (band) = 1,954 tris, 6 draws.
export const SKY_HOLO_BUDGET = Object.freeze({
  holograms: 6, lowBodies: 2, draws: 6, tris: 1954,
  trisByKey: Object.freeze({ halo: 192, sphere: 1216, banner: 2, rune: 96, lowring: 256, band: 192 }),
});
""", 'budget+exports')

# ── 3. HOLO_FS_HEAD: uShowProg + program palette helpers ──────────────────────────────────────
rep(
"""uniform float uShowPh;  // 0..1 show phase => pattern batch / sweep offsets (0 at baseline)
varying vec3 vLocal;""",
"""uniform float uShowPh;  // 0..1 show phase => pattern batch / sweep offsets (0 at baseline)
uniform float uShowProg; // 0..2 show program: 0 = A cyan tide, 1 = B magenta storm, 2 = C white-hot
varying vec3 vLocal;""", 'uniform uShowProg')

rep(
"""float duskTint(float dusk, float night) {
  return 0.55 * dusk * (1.0 - 0.6 * night);
}
`;""",
"""float duskTint(float dusk, float night) {
  return 0.55 * dusk * (1.0 - 0.6 * night);
}
// Program palette (setShow v2): A cyan / B magenta / C white-hot main + accent. Callers multiply
// by uShow (or reset uShowProg to 0 at level 0), so baseline uShow=0 never changes colour.
vec3 showProgMain() {
  float pA = 1.0 - step(0.5, uShowProg);
  float pB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));
  float pC = step(1.5, uShowProg);
  return vec3(0.06, 0.78, 1.0) * pA + vec3(1.0, 0.10, 0.68) * pB + vec3(0.98, 0.94, 0.86) * pC;
}
vec3 showProgAccent() {
  float pA = 1.0 - step(0.5, uShowProg);
  float pB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));
  float pC = step(1.5, uShowProg);
  return vec3(0.84, 0.95, 1.0) * pA + vec3(0.06, 0.78, 1.0) * pB + vec3(1.0, 0.52, 0.10) * pC;
}
`;""", 'prog helpers')

# ── 4. HALO_FS show-only program tints ────────────────────────────────────────────────────────
rep(
"""  float gph = floor(uShowT * mix(0.45, 1.55, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float bit = step(0.46, h21(vec2(ci * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));""",
"""  float gph = floor(uShowT * mix(0.45, 1.55, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0) + uShow * uShowProg * 9.0);
  float bit = step(0.46, h21(vec2(ci * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));""", 'halo gph')

rep(
"""  vec3 symCol = mix(cyan, mag, step(0.5, h21(vec2(ci * 3.7 + 1.3, ri + 9.0))));
  col += symCol * sym * inSym""",
"""  vec3 symCol = mix(cyan, mag, step(0.5, h21(vec2(ci * 3.7 + 1.3, ri + 9.0))));
  symCol = mix(symCol, showProgMain(), 0.45 * uShow);
  col += symCol * sym * inSym""", 'halo symCol')

rep(
"""  float showWave = exp(-dwv * dwv) * (1.0 - wr);
  col += white * showWave * uShow * 1.1;""",
"""  float showWave = exp(-dwv * dwv) * (1.0 - wr);
  col += mix(white, showProgMain(), 0.55 * uShow) * showWave * uShow * 1.1;""", 'halo wave')

# ── 5. SPHERE_FS show-only program tints ──────────────────────────────────────────────────────
rep(
"""  float cs = cos(uShowT * 0.23 + uShowPh * 6.2831853);
  float ss = sin(uShowT * 0.23 + uShowPh * 6.2831853);""",
"""  float cs = cos(uShowT * 0.23 + uShowPh * 6.2831853 + uShowProg * 1.0471976);
  float ss = sin(uShowT * 0.23 + uShowPh * 6.2831853 + uShowProg * 1.0471976);""", 'sphere arcs rot')

rep(
"""  col += cyan * aaLine(d4, 0.9, px) * w4 * dash4 * 1.50 * uShow * face;""",
"""  col += mix(cyan, showProgMain(), uShow) * aaLine(d4, 0.9, px) * w4 * dash4 * 1.50 * uShow * face;""", 'sphere k4')

rep(
"""  col += white * aaLine(d5, 0.9, px) * w5 * dash5 * 1.45 * uShow * face;""",
"""  col += mix(white, showProgAccent(), 0.6 * uShow) * aaLine(d5, 0.9, px) * w5 * dash5 * 1.45 * uShow * face;""", 'sphere k5')

# ── 6. BANNER_FS show-only program tints ──────────────────────────────────────────────────────
rep(
"""                        vec2(hcol, 71.0 + floor(uShowT * mix(0.7, 1.9, uShow) + step(0.001, uShow) * 13.0)),""",
"""                        vec2(hcol, 71.0 + floor(uShowT * mix(0.7, 1.9, uShow) + step(0.001, uShow) * (13.0 + uShowProg * 6.0))),""", 'banner header batch')

rep(
"""  float showBand = exp(-dsy * dsy) * (1.0 - smoothstep(72.0, 75.0, abs(x)));
  col += cyan * showBand * uShow * 0.55;""",
"""  float showBand = exp(-dsy * dsy) * (1.0 - smoothstep(72.0, 75.0, abs(x)));
  col += mix(cyan, showProgMain(), 0.7 * uShow) * showBand * uShow * 0.55;""", 'banner scan')

# ── 7. RUNE_FS show-only program tints ────────────────────────────────────────────────────────
rep(
"""  float gph = floor(uShowT * mix(0.40, 1.50, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0));
  float hb = h21(vec2(ci * 5.73 + qi.x + gph * 1.11, ri * 3.31 + qi.y + 0.7));
  float ignite = 0.5 + 0.5 * sin(ar2 * 3.0 + uShowPh * 6.2831853 - uShowT * 1.4);""",
"""  float gph = floor(uShowT * mix(0.40, 1.50, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0) + uShow * uShowProg * 7.0);
  float hb = h21(vec2(ci * 5.73 + qi.x + gph * 1.11, ri * 3.31 + qi.y + 0.7));
  float ignite = 0.5 + 0.5 * sin(ar2 * 3.0 + uShowPh * 6.2831853 - uShowT * 1.4 + uShow * uShowProg * 2.0943951);""", 'rune gph+ignite')

rep(
"""  runeCol = mix(runeCol, white, 0.35 * uShow * (0.4 + 0.6 * ignite));""",
"""  runeCol = mix(runeCol, mix(white, showProgMain(), 0.6 * uShow), 0.35 * uShow * (0.4 + 0.6 * ignite));""", 'rune col')

rep(
"""  col += white * pulse2 * 0.40 * uShow * (1.0 - smoothstep(90.0, 96.0, r));""",
"""  col += mix(white, showProgAccent(), 0.5 * uShow) * pulse2 * 0.40 * uShow * (1.0 - smoothstep(90.0, 96.0, r));""", 'rune pulse2')

# ── 8. new low-altitude shaders ──────────────────────────────────────────────────────────────
NEW_SHADERS = r'''
// ── 5. lowring — 低空光环 (v3): horizontal annulus r 840..960 m at y = 190 m around the plaza ──
// Sized so the ring sits at ~12-14 deg elevation from the six pit viewpoints: inside the photo
// frame (55 deg fov, pitch -10.5 deg => top +17.0 deg) and the chase frame (56 deg, pitch -11.7
// deg => top +16.3 deg). At that depth the band is ~11-20 px tall; the visible arcs are the ones
// that pass through the skyline gaps around the horizon (see REPORT visibility audit).
const LOWRING_FS = HOLO_FS_HEAD + /* glsl */`
void main() {
  float r = length(vLocal.xz);
  float a = atan(vLocal.z, vLocal.x);
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 white = vec3(0.84, 0.95, 1.0);
  vec3 col = vec3(0.0);

  // show program weights (all show layers are multiplied by uShow => zero at baseline)
  float pB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));
  float pC = step(1.5, uShowProg);
  vec3 mainCol = mix(cyan, showProgMain(), uShow);
  vec3 accCol = mix(white, showProgAccent(), uShow);

  float ar = a + uShowT * 0.075;   // spinner; uShowT runs x(1+1.8*uShow) faster in a show
  float ar2 = a - uShowT * 0.11;   // counter-spinning tick band

  // edges r 840..960: outer/inner rails + two mid rails
  col += accCol * aaLine(abs(r - 955.0), 1.7, px) * 1.95;
  col += mainCol * aaLine(abs(r - 845.0), 1.5, px) * 1.65;
  float midRail = aaLine(abs(r - 886.0), 0.9, px) + aaLine(abs(r - 914.0), 0.9, px);
  col += mix(mainCol, accCol, 0.55) * midRail * 0.62 * fine;

  // segmented sectors: 72 baseline, 96 (B) / 120 (C) once a show runs
  float segN = 72.0 + 24.0 * pB * uShow + 48.0 * pC * uShow;
  float sa = (ar + 3.14159265) / 6.2831853 * segN;
  float si = floor(sa);
  float sf = fract(sa);
  float segOn = smoothstep(0.05, 0.14, sf) * (1.0 - smoothstep(0.86, 0.95, sf));
  float bandIn = smoothstep(848.0, 858.0, r) * (1.0 - smoothstep(942.0, 952.0, r));
  col += mainCol * segOn * bandIn * 0.22;

  // glyph blocks: 2 radial rows x 4 sub-cells (20 m blocks at r 900), batch stream swaps with show
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.35, 1.35, uShow) + showOn * (17.0 + floor(uShowPh * 4.0) * 5.0 + uShowProg * 11.0));
  float rowf = (r - 858.0) / 42.0;
  float ri = floor(rowf);
  float rv = fract(rowf);
  float rowOk = step(0.0, rowf) * step(rowf, 1.9999);
  vec2 q = vec2(sf * 4.0, rv * 2.0);
  vec2 qi = floor(q);
  vec2 qf = fract(q);
  float bit = step(0.48, h21(vec2(si * 7.31 + qi.x + gph * 1.37, ri * 5.17 + qi.y + 0.5)));
  float cellW = (6.2831853 / segN) * r * 0.25;
  float ax = clamp(px / max(cellW * 0.62, 1.0), 0.05, 0.45);
  float ay = clamp(px / (42.0 * 0.5 * 0.62), 0.05, 0.45);
  vec2 bm = smoothstep(vec2(0.0), vec2(ax, ay), qf) * (1.0 - smoothstep(vec2(1.0) - vec2(ax, ay), vec2(1.0), qf));
  float inner = step(0.12, qf.x) * step(qf.x, 0.88) * step(0.12, qf.y) * step(qf.y, 0.88);
  float sym = bit * bm.x * bm.y * inner * rowOk * segOn;
  vec3 symCol = mix(accCol, mainCol, step(0.5, h21(vec2(si * 3.7 + 1.3 + uShowProg * 2.0, ri + 9.0))));
  col += symCol * sym * (0.55 + 0.45 * fine) * (0.75 + 0.35 * sin(uTime * 2.0 + si * 0.7 + ri * 1.3));

  // outer tick ring r 946..958: 180 minor ticks (2 deg) + 24 major ticks (15 deg)
  float tickBand = smoothstep(944.0, 948.0, r) * (1.0 - smoothstep(954.0, 958.0, r));
  float tMinor = aaLine(abs(fract(ar * 28.64789 + 0.5) - 0.5) * 0.034906585 * r, 0.55, px);
  col += accCol * tMinor * tickBand * 0.85 * fine;
  float majorBand = smoothstep(934.0, 940.0, r) * (1.0 - smoothstep(954.0, 958.0, r));
  float tMajor = aaLine(abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.9, px);
  col += white * tMajor * majorBand * 1.15;

  // inner dashed double ring r 856..870 (counter-spin)
  float dash2 = smoothstep(-0.25, 0.25, sin(ar2 * 24.0));
  col += mainCol * aaLine(abs(r - 858.0), 0.85, px) * 1.15 * (0.28 + 0.72 * dash2) * 0.85;
  col += cyan * aaLine(abs(r - 868.0), 0.7, px) * 1.05 * (0.22 + 0.78 * (1.0 - dash2)) * 0.75;

  // rotating 3-fold comet sweep
  float sweep = pow(0.5 + 0.5 * cos(ar * 3.0 - uShowT * 0.5 + uShowProg * 2.0943951), 12.0);
  col += accCol * sweep * bandIn * 0.80;

  // show-only: 2-fold angular ignition wave + radial wave ring(s); C adds a second white wave
  float ign = pow(0.5 + 0.5 * cos(a * 2.0 - uShowT * 1.2 + uShowPh * 6.2831853), 6.0);
  col += showProgMain() * ign * uShow * bandIn * 0.85;
  float wr = fract(uShowT * 0.22 + uShowPh);
  float waveR = 840.0 + 120.0 * wr;
  float dwv = (r - waveR) / 7.0;
  col += mix(white, showProgMain(), 0.6) * exp(-dwv * dwv) * (1.0 - wr) * uShow * 1.25;
  float wr2 = fract(uShowT * 0.31 + uShowPh * 0.5);
  float waveR2 = 840.0 + 120.0 * wr2;
  float dwv2 = (r - waveR2) / 5.0;
  col += white * exp(-dwv2 * dwv2) * (1.0 - wr2) * uShow * pC * 0.95;

  // time-quantised glitch sector + breathing flicker (same convention as halo)
  float glq = floor(uTime * 2.1);
  float glitch = step(h21(vec2(glq, 41.0)), 0.05 + 0.22 * uStorm);
  float glAng = (h21(vec2(glq, 6.0)) * 2.0 - 1.0) * 3.14159;
  float glBand = 1.0 - smoothstep(0.05, 0.11, abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  float drop = 1.0 - 0.5 * glitch * glBand;
  float fl = (0.86 + 0.14 * sin(uTime * 2.3) * sin(uTime * 0.61 + 1.7)) * (1.0 - 0.25 * uStorm);

  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

// ── 6. band — 天际光带 (v3): open cylinder r = 1400 m, local y -70..70 (world y 220..360) ──────
// An aurora curtain wrapped around the skyline; its 140 m height spans ~5.7 deg. From the pit
// the visible part is the top of the curtain seen through the skyline gaps (see REPORT).
const BAND_FS = HOLO_FS_HEAD + /* glsl */`
void main() {
  float a = atan(vLocal.x, vLocal.z);
  float yl = vLocal.y;                  // -70 .. +70 (world 220 .. 360 at anchor y = 290)
  float h = (yl + 70.0) * 0.007142857;  // 0 .. 1
  float px = vDist / max(uFocal * uPR, 1.0);
  float fine = 0.45 + 0.55 * uDetail;

  vec3 cyan = vec3(0.06, 0.78, 1.0);
  vec3 mag = vec3(1.0, 0.10, 0.68);
  vec3 white = vec3(0.84, 0.95, 1.0);
  vec3 col = vec3(0.0);

  float pB = step(0.5, uShowProg) * (1.0 - step(1.5, uShowProg));
  float pC = step(1.5, uShowProg);
  vec3 mainCol = mix(mag, showProgMain(), uShow);
  vec3 accCol = mix(cyan, showProgAccent(), uShow);

  // 60 curtain columns baseline; 90 (B) / 120 (C) while a show runs
  float cols = 60.0 + 30.0 * pB * uShow + 60.0 * pC * uShow;
  float ca = (a + 3.14159265) / 6.2831853 * cols;
  float ci = floor(ca);
  float cu = fract(ca);
  float showOn = step(0.001, uShow);
  float gph = floor(uShowT * mix(0.25, 1.1, uShow) + showOn * (13.0 + floor(uShowPh * 4.0) * 5.0 + uShowProg * 9.0));
  // column top (aurora drape) + per-column flicker; the show re-batches the stream
  float top0 = 0.34 + 0.66 * h21(vec2(ci * 3.17 + 1.0, 4.2));
  float topS = 0.30 + 0.70 * h21(vec2(ci * 1.91 + gph * 1.37, 2.3));
  float top = mix(top0, topS, showOn);
  float colMask = smoothstep(0.07, 0.24, cu) * (1.0 - smoothstep(0.76, 0.93, cu));
  float vfall = (1.0 - smoothstep(top - 0.18, top, h)) * (0.30 + 0.70 * (1.0 - h));
  float stripe = 0.70 + 0.30 * sin(cu * 18.849556 + ci * 1.7 + uShowT * 0.55);
  col += mainCol * colMask * vfall * stripe * 0.95;

  // base + top rails
  col += accCol * aaLine(abs(yl + 68.0), 1.2, px) * 1.55;
  col += accCol * aaLine(abs(yl - 68.0), 1.2, px) * 1.25;

  // 3-fold sweep pulse travelling around the ring
  float sweep = pow(0.5 + 0.5 * cos(a * 3.0 - uShowT * 0.40 + uShowProg * 1.5707963), 14.0);
  float midBand = smoothstep(0.10, 0.30, h) * (1.0 - smoothstep(0.68, 0.90, h));
  col += mainCol * sweep * midBand * 0.75;
  col += accCol * sweep * sweep * sweep * midBand * uShow * 0.55;

  // data blocks: 72 angular cells, 3 blocks per cell, band h 0.12..0.34
  float cells = 72.0;
  float ga = (a + 3.14159265) / 6.2831853 * cells;
  float gi = floor(ga);
  float gu = fract(ga);
  float gh = (h - 0.12) / 0.22;
  float gOk = step(0.0, gh) * step(gh, 0.9999);
  vec2 q = vec2(gu * 3.0, gh);
  vec2 qi = floor(q);
  vec2 qf = fract(q);
  float bit = step(0.50, h21(vec2(gi * 7.31 + qi.x + gph * 1.37, qi.y + 3.3)));
  float cellW = (6.2831853 / cells) * 1400.0 / 3.0;
  float ax = clamp(px / max(cellW * 0.60, 1.0), 0.05, 0.45);
  float ay = clamp(px / max(31.0 * 0.60, 1.0), 0.05, 0.45);
  vec2 bm = smoothstep(vec2(0.0), vec2(ax, ay), qf) * (1.0 - smoothstep(vec2(1.0) - vec2(ax, ay), vec2(1.0), qf));
  float inner = step(0.12, qf.x) * step(qf.x, 0.88) * step(0.12, qf.y) * step(qf.y, 0.88);
  vec3 bcol = mix(accCol, mainCol, step(0.5, h21(vec2(gi * 2.7 + uShowProg * 3.0, 5.5))));
  col += bcol * bit * bm.x * bm.y * inner * gOk * (0.55 + 0.45 * fine) * (0.70 + 0.30 * sin(uTime * 1.7 + gi * 0.6));

  // show-only: upward wave sweeping the curtain + rotating ignition columns
  float uw = fract(uShowT * 0.16 + uShowPh);
  float waveY = -70.0 + 140.0 * uw;
  float dwy = (yl - waveY) / 11.0;
  col += mix(white, showProgMain(), 0.6) * exp(-dwy * dwy) * uShow * 0.85;
  float ign = pow(0.5 + 0.5 * cos(a * 2.0 - uShowT * 0.9 + uShowPh * 6.2831853), 8.0);
  col += showProgMain() * ign * colMask * (0.30 + 0.70 * (1.0 - h)) * uShow * 1.10;

  // glitch band + flicker (same convention as halo)
  float gq = floor(uTime * 2.3);
  float glitch = step(h21(vec2(gq, 47.0)), 0.05 + 0.22 * uStorm);
  float glAng = (h21(vec2(gq, 8.0)) * 2.0 - 1.0) * 3.14159;
  float glBand = 1.0 - smoothstep(0.05, 0.11, abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  float drop = 1.0 - 0.5 * glitch * glBand;
  float fl = (0.86 + 0.14 * sin(uTime * 2.1) * sin(uTime * 0.57 + 2.2)) * (1.0 - 0.25 * uStorm);

  col *= mix(vec3(1.0), vec3(1.15, 0.80, 0.86), duskTint(uDusk, uNight));
  gl_FragColor = vec4(col * (uLevel * fl * drop * (1.0 + 0.6 * uShow)), 1.0);
}`;

'''
rep("const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh'];",
    NEW_SHADERS + "const UNIFORM_KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh', 'uShowProg'];",
    'new shaders + UNIFORM_KEYS')

# ── 9. makeUniforms: uShowProg ────────────────────────────────────────────────────────────────
rep(
"""    uShow: { value: 0 },
    uShowT: { value: 0 },
    uShowPh: { value: 0 },
  };
}""",
"""    uShow: { value: 0 },
    uShowT: { value: 0 },
    uShowPh: { value: 0 },
    uShowProg: { value: 0 },
  };
}""", 'makeUniforms uShowProg')

# ── 10. createSkyHolo: enabled 6, tune {intensity, low} ───────────────────────────────────────
rep(
"""  const enabled = [true, true, true, true];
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
""",
"""  const enabled = [true, true, true, true, true, true];
  if (opts.enable && typeof opts.enable === 'object') {
    for (let i = 0; i < 6; i++) {
      const k = i < 4 ? SKY_HOLO_POSES[i].key : SKY_HOLO_LOW_POSES[i - 4].key;
      if (opts.enable[k] === false) enabled[i] = false;
    }
  }

  // Live tuning knobs (v2 -> v3): tune.intensity multiplies uLevel of all six bodies;
  // tune.low (new) multiplies uLevel of the two low-altitude bodies only. 1 = neutral.
  const tune = { intensity: 1, low: 1 };
  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.intensity)) {
    tune.intensity = Math.min(4, Math.max(0, opts.tune.intensity));
  }
  if (opts.tune && typeof opts.tune === 'object' && Number.isFinite(opts.tune.low)) {
    tune.low = Math.min(4, Math.max(0, opts.tune.low));
  }
""", 'enabled+tune')

# ── 11. geometry: lowRingGeo + bandGeo ────────────────────────────────────────────────────────
rep(
"""  const runeGeo = new THREE.CircleGeometry(100, 96);              // Ø200 m disc
  runeGeo.rotateX(-Math.PI / 2);
  runeGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 100);

  const geometries = [haloGeo, sphereGeo, bannerGeo, runeGeo];
  const materials = [
    makeMaterial('SkyHoloHalo', HALO_FS, pixelRatio, detail),
    makeMaterial('SkyHoloSphere', SPHERE_FS, pixelRatio, detail),
    makeMaterial('SkyHoloBanner', BANNER_FS, pixelRatio, detail),
    makeMaterial('SkyHoloRune', RUNE_FS, pixelRatio, detail),
  ];
""",
"""  const runeGeo = new THREE.CircleGeometry(100, 96);              // Ø200 m disc
  runeGeo.rotateX(-Math.PI / 2);
  runeGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 100);

  // v3 low-altitude bodies: a wide low ring around the plaza + a horizon curtain band.
  const lowRingGeo = new THREE.RingGeometry(840, 960, 128, 1);    // r 840..960 m annulus
  lowRingGeo.rotateX(-Math.PI / 2);                               // lie in XZ (horizontal)
  lowRingGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 960);

  const bandGeo = new THREE.CylinderGeometry(1400, 1400, 140, 96, 1, true);  // r 1400 m, 140 m
  bandGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0, 0), Math.hypot(1400, 70));

  const geometries = [haloGeo, sphereGeo, bannerGeo, runeGeo, lowRingGeo, bandGeo];
  const materials = [
    makeMaterial('SkyHoloHalo', HALO_FS, pixelRatio, detail),
    makeMaterial('SkyHoloSphere', SPHERE_FS, pixelRatio, detail),
    makeMaterial('SkyHoloBanner', BANNER_FS, pixelRatio, detail),
    makeMaterial('SkyHoloRune', RUNE_FS, pixelRatio, detail),
    makeMaterial('SkyHoloLowRing', LOWRING_FS, pixelRatio, detail),
    makeMaterial('SkyHoloBand', BAND_FS, pixelRatio, detail),
  ];
""", 'geometries+materials')

# ── 12. poses (4 + 2) and meshes loop (6) ─────────────────────────────────────────────────────
rep(
"""  const poses = SKY_HOLO_POSES.map(p => {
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
""",
"""  const poses = SKY_HOLO_POSES.map(p => {
    const o = opts.poses && typeof opts.poses === 'object' ? opts.poses[p.key] : null;
    const x = o && Number.isFinite(o.x) ? o.x : p.x;
    const y = o && Number.isFinite(o.y) ? o.y : p.y;
    const z = o && Number.isFinite(o.z) ? o.z : p.z;
    const ry0 = p.key === 'banner' ? faceCentre(x, z) : 0;
    const ry = o && Number.isFinite(o.ry) ? o.ry : ry0;
    return { key: p.key, name: p.name, x, y, z, ry };
  });
  for (let j = 0; j < SKY_HOLO_LOW_POSES.length; j++) {
    const p = SKY_HOLO_LOW_POSES[j];
    const o = opts.poses && typeof opts.poses === 'object' ? opts.poses[p.key] : null;
    const x = o && Number.isFinite(o.x) ? o.x : p.x;
    const y = o && Number.isFinite(o.y) ? o.y : p.y;
    const z = o && Number.isFinite(o.z) ? o.z : p.z;
    const ry = o && Number.isFinite(o.ry) ? o.ry : p.ry;
    poses.push({ key: p.key, name: p.name, x, y, z, ry });
  }

  const meshes = [];
  for (let i = 0; i < 6; i++) {
    const mesh = new THREE.Mesh(geometries[i], materials[i]);
    mesh.name = poses[i].name;
""", 'poses+meshes')

# ── 13. show state vars + counts ──────────────────────────────────────────────────────────────
rep(
"""  let showLevel = 0;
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
""",
"""  let showLevel = 0;
  let showPhase = 0;
  let showProgram = 0; // v3: 0 = A cyan tide, 1 = B magenta storm, 2 = C white-hot finale
  let showLead = 0;   // extra rotation time accumulated by the show (0 = bit-exact baseline)
  let showClock = 0;  // clockT + showLead, written to uShowT

  const trisByKey = {
    halo: trisOf(haloGeo), sphere: trisOf(sphereGeo),
    banner: trisOf(bannerGeo), rune: trisOf(runeGeo),
    lowring: trisOf(lowRingGeo), band: trisOf(bandGeo),
  };
  const tris = trisByKey.halo + trisByKey.sphere + trisByKey.banner + trisByKey.rune
             + trisByKey.lowring + trisByKey.band;

  const counts = {
    holograms: 6,
    lowBodies: 2,
    draws: 6,
    activeDraws: 0,
    activeLow: 0,
    tris,
    trisHalo: trisByKey.halo,
    trisSphere: trisByKey.sphere,
    trisBanner: trisByKey.banner,
    trisRune: trisByKey.rune,
    trisLowRing: trisByKey.lowring,
    trisBand: trisByKey.band,
    verts: haloGeo.getAttribute('position').count + sphereGeo.getAttribute('position').count
         + bannerGeo.getAttribute('position').count + runeGeo.getAttribute('position').count
         + lowRingGeo.getAttribute('position').count + bandGeo.getAttribute('position').count,
    maxTris: tris,
    maxDraws: 6,
    level: 0,
    lowLevel: 0,
    show: 0,
    showPhase: 0,
    showClock: 0,
    program: 0,
  };
""", 'state+counts')

# ── 14. update(): 6 bodies, low multiplier, program uniform ───────────────────────────────────
rep(
"""    const tv = tune.intensity;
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
""",
"""    const tv = tune.intensity;
    const ti = Number.isFinite(tv) ? Math.min(4, Math.max(0, tv)) : 1;
    const lvT = tune.low;
    const tl = Number.isFinite(lvT) ? Math.min(4, Math.max(0, lvT)) : 1;
    const lvl = clamp01(nf + 0.55 * df) * (1 - 0.70 * sf) * intensity * ti;
    const lowLvl = lvl * tl;
    const ph = showLevel > 0 ? showPhase : 0;
    const pg = showLevel > 0 ? showProgram : 0;

    for (let i = 0; i < 6; i++) {
      const u = materials[i].uniforms;
      u.uTime.value = clockT;
      u.uLevel.value = i < 4 ? lvl : lowLvl;
      u.uStorm.value = sf;
      u.uNight.value = nf;
      u.uDusk.value = df;
      u.uFocal.value = focalCss;
      u.uPR.value = pixelRatio;
      u.uShow.value = showLevel;
      u.uShowT.value = showClock;
      u.uShowPh.value = ph;
      u.uShowProg.value = pg;
    }

    const on = lvl > 0.004;
    const onLow = lowLvl > 0.004;
    let active = 0;
    let activeLow = 0;
    for (let i = 0; i < 6; i++) {
      const vis = (i < 4 ? on : onLow) && enabled[i];
      meshes[i].visible = vis;
      if (vis) { active++; if (i >= 4) activeLow++; }
    }
    counts.level = lvl;
    counts.lowLevel = lowLvl;
    counts.activeDraws = active;
    counts.activeLow = activeLow;
    counts.show = showLevel;
    counts.showPhase = ph;
    counts.showClock = showClock;
    counts.program = pg;
  }
""", 'update')

# ── 15. setShow v2 + setProgram + show() ──────────────────────────────────────────────────────
rep(
"""  // setShow(level, phase) — night-show entry point (v2). `level` 0..1 scales the brightness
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
""",
"""  // Program argument parser (v3, setShow v2): 0/1/2 (mod 3), 'A'/'B'/'C', 'cyan'/'magenta'/'white'
  // (and the program names) -> 0/1/2; anything else keeps the current program.
  function parseProgramArg(p, cur) {
    if (typeof p === 'number' && Number.isFinite(p)) {
      const n = Math.floor(p) % 3;
      return n < 0 ? n + 3 : n;
    }
    if (typeof p === 'string') {
      const k = p.trim().toLowerCase();
      if (k === 'a' || k === '0' || k === 'cyan' || k === 'cyan-tide' || k === 'tide') return 0;
      if (k === 'b' || k === '1' || k === 'magenta' || k === 'magenta-storm' || k === 'storm') return 1;
      if (k === 'c' || k === '2' || k === 'white' || k === 'white-hot' || k === 'finale') return 2;
    }
    return cur;
  }

  // setShow(level, phase, program) — night-show entry point (v3 = setShow v2). `level` 0..1 scales
  // the brightness (x(1+0.6*level)), the spin/scan/scroll clock (x(1+1.8*level)) and the show-only
  // pattern layers. `phase` picks the pattern batch / sweep offset: 0..1 is a normalized show-cycle
  // position (fract-wrapped), while an integer stage index 1..3 (night_show.js stage 0..3) maps
  // to 0.25 / 0.5 / 0.75 so the four stages get four distinct batches. `program` (optional, v3)
  // selects the show program: 0/'A' cyan tide, 1/'B' magenta storm, 2/'C' white-hot finale; it
  // switches palettes, sector/column counts, glyph batch streams and show waves on all six
  // bodies. Missing program keeps the previous program; missing or non-finite level -> 0;
  // missing/non-finite phase keeps the previous one. level == 0 resets phase + program and is
  // exact R8 baseline. An object { level, phase, program } is accepted as the single argument.
  // The value persists until the next call (call setShow(0) at the end of a show).
  // Zero allocation, safe after dispose.
  function setShow(level, phase, program) {
    if (disposed) return;
    if (level && typeof level === 'object') {
      program = level.program;
      phase = level.phase;
      level = level.level;
    }
    const lv = Number.isFinite(level) ? clamp01(level) : 0;
    if (Number.isFinite(phase)) {
      let p0;
      if (phase >= 1 && phase <= 3 && phase === Math.floor(phase)) p0 = phase * 0.25;   // stage index
      else p0 = phase - Math.floor(phase);
      if (!(p0 >= 0 && p0 < 1)) p0 = 0;   // guard fract() rounding to 1.0
      showPhase = p0;
    }
    if (program !== undefined && program !== null) showProgram = parseProgramArg(program, showProgram);
    showLevel = lv;
    if (lv <= 0) { showPhase = 0; showProgram = 0; }
    const ph = lv > 0 ? showPhase : 0;
    const pg = lv > 0 ? showProgram : 0;
    for (let i = 0; i < 6; i++) {
      const u = materials[i].uniforms;
      u.uShow.value = lv;
      u.uShowPh.value = ph;
      u.uShowProg.value = pg;
    }
    counts.show = lv;
    counts.showPhase = ph;
    counts.program = pg;
  }

  // setProgram(program) — switch the show program without touching level/phase (v3).
  function setProgram(program) {
    if (disposed) return;
    showProgram = parseProgramArg(program, showProgram);
    const pg = showLevel > 0 ? showProgram : 0;
    for (let i = 0; i < 6; i++) materials[i].uniforms.uShowProg.value = pg;
    counts.program = pg;
  }

  // show() — { level, phase, program } snapshot (allocates; not used by update()).
  function show() {
    return { level: showLevel, phase: showLevel > 0 ? showPhase : 0, program: showLevel > 0 ? showProgram : 0 };
  }
""", 'setShow v2')

# ── 16. loops 4 -> 6 in setPixelRatio/setQuality/dispose + return object ──────────────────────
rep(
"""      for (let i = 0; i < 4; i++) materials[i].uniforms.uPR.value = pixelRatio;""",
"""      for (let i = 0; i < 6; i++) materials[i].uniforms.uPR.value = pixelRatio;""", 'setPixelRatio loop')
rep(
"""    for (let i = 0; i < 4; i++) materials[i].uniforms.uDetail.value = detail;""",
"""    for (let i = 0; i < 6; i++) materials[i].uniforms.uDetail.value = detail;""", 'setQuality loop')
rep(
"""    for (let i = 0; i < 4; i++) {
      geometries[i].dispose();
      materials[i].dispose();
      meshes[i].visible = false;
    }
    group.clear();
    counts.activeDraws = 0;
    counts.level = 0;
  }

  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, tune };""",
"""    for (let i = 0; i < 6; i++) {
      geometries[i].dispose();
      materials[i].dispose();
      meshes[i].visible = false;
    }
    group.clear();
    counts.activeDraws = 0;
    counts.activeLow = 0;
    counts.level = 0;
    counts.lowLevel = 0;
  }

  return { group, update, setPixelRatio, setQuality, resize, dispose, counts, materials, uniforms: materials.map(m => m.uniforms), poses, setShow, setProgram, show, tune, lowPoses: SKY_HOLO_LOW_POSES };""", 'dispose+return')

# ── write ─────────────────────────────────────────────────────────────────────────────────────
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf8').write(src)
print('edits', len(edits), 'lines', src.count('\n') + 1, 'bytes', len(src.encode()), 'sha256', sha(src.encode()))
