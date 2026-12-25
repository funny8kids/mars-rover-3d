#!/usr/bin/env python3
"""build_neon_life_v4.py — generate out/neon_life.js (RED STARBASE round 10, m8) from the
Round-9 v3 baseline (src/fx/neon_life.js, sha256 checked) by exact replacements.

Every replacement must match exactly once; the script refuses to write if any anchor is missing
or ambiguous. Deterministic: baseline in -> byte-identical output on every run (sha256 printed).

Round-10 v4 changes (all additive; every R9 export / method / uniform / tune key / counts key /
layout / baseline look is preserved bit-for-bit when no show / no pre-show / full LOD runs):

  * show 2.0 response — three rotating programs (A 青潮 cyan tide / B 品红风暴 magenta storm /
    C 白热终章 white finale). The program arrives through m5 night_show v2's
    setShow(level, phase, program) 3rd argument (also setProgram(program, pre), state.program /
    state.pre inside update(), or opts.env.pre / opts.env.program mirrored by night_show v2).
      - programme palette: new scalar uniform uProgram (0/1/2, 0 at rest) selects the shader
        tint table (mix chain, no lookup texture): A cyan, B magenta/red, C white-hot/gold.
      - programme rhythm: new scalar uniform uShowRate (delta, 0 at rest): A x1.0 (R9 pace),
        B x1.5 (double-time storm), C x0.75 (slow swell) + "hot" gain on C (+25/35 %).
      - pre-show anticipation (3 s window): new scalar uniform uPre (0..1 ramp, 0 at rest) lifts
        beacons/traffic/shafts/pillar, previews the upcoming programme tint and speeds the sweep.
      - every new term is x1.0 / +0.0 at uShow = uPre = uShowRate = uProgram = 0, so the R9
        baseline (and the R8 baseline behind it) is bit-identical.
  * quality LOD — traffic + searchlights drawRange trimmed per tier:
        ultra / hi (lod 0): all cars / all beams
        std        (lod 1): 62 % cars (whole outer arcs dropped) / 12 beams
        low        (lod 2): 38 % cars / 8 beams
    setQuality('std'|'hi'|'ultra'|'low'), new setLOD(level|tier); the initial tier is inferred
    from opts.quality/tier/lod or from opts.density (<=0.60 std, >=0.95 ultra) so main.js' std
    density 0.55 gets LOD 1 with no wiring. Geometry, index buffers and counts are unchanged.
  * performance stats — new live `stats` object (stable keys, scalar writes only):
        tier, lod, pixelRatio, draws, drawsActive, cars, carsDrawn, arcs, arcsDrawn, beams,
        beamsDrawn, beacons, tris, trisDrawn, trafficTrisDrawn, beamTrisDrawn, frames, program,
        pre, show, phase, rate.

Usage: python3 scripts/build_neon_life_v4.py [baseline_path]
"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
OUT_DIR = os.path.join(MEMBER, "out")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_BASELINE = os.path.join(REPO, "src", "fx", "neon_life.js")
R9_SHA256 = "6029df87e19a75d04ad744d025344613bc19ec7badd9e2da0216447b553cb75b"
OUT_NAME = "neon_life.js"


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ───────────────────────────── exact single-match replacements ─────────────────────────────
R = []  # (label, old, new)

R.append((
    "header",
    '''import * as THREE from 'three';

// Round 9 "Rain Neon · Sky Show" — neon_life v3 (m9). Whole-file superset of the Round-8 v2
// module: every R8 export, method, field, uniform name, lane / anchor / mount layout and the R8
// baseline look are preserved bit-for-bit while no show runs (tune all 1, setShow level 0).
''',
    '''import * as THREE from 'three';

// Round 10 "Rain Night Gala" — neon_life v4 (m8). Whole-file superset of the Round-9 v3 module:
// every R9 export, method, field, uniform name, tune key, counts key, lane / anchor / mount
// layout and the R9 baseline look are preserved bit-for-bit at rest (no show, no pre-show, full
// LOD): every new uniform is exactly 0 at rest and every new shader term reduces to x1 / +0.
//
// v4 adds four things consumed by the Round-10 show 2.0 director (night_show v2) and the
// quality tiers:
//   • show 2.0 response — three rotating programs (A 青潮 cyan tide / B 品红风暴 magenta storm /
//     C 白热终章 white finale). m5 calls setShow(level, phase, program) with program 0/1/2
//     (strings 'A'/'B'/'C'/'cyan'/'magenta'/'white' accepted too); setProgram(program, pre),
//     state.program / state.pre in update() and opts.env.pre / opts.env.program are also read.
//     New scalar uniforms on all four materials (all 0 at rest):
//       uProgram   0/1/2 program palette selector (shader mix-chain: A cyan, B magenta/red,
//                  C white-hot/gold; C also gets a "hot" gain +25 % traffic/beacons/shafts,
//                  +35 % pillar)
//       uShowRate  rhythm delta (speed = 1 + uShowRate): A 0 (R9 pace), B +0.5 at full level
//                  (double-time storm), C -0.25 (slow swell); pre-show adds up to +0.35
//       uPre       0..1 pre-show anticipation ramp (3 s window): lifts beacons +10 %, traffic
//                  +10 %, shafts +16 %, pillar +15 %, previews the programme tint and sweeps
//   • pre-show anticipation: night_show v2's `state.pre` is the seconds remaining in its 3 s
//     pre-show window (0 outside). update() converts it (ramp = 1 - pre/3) when present in the
//     state argument, or reads the mirrored opts.env.pre / opts.env.program scalars (pass
//     `env` to createNeonLife — recommended one-token main.js wiring). Optional 4th argument
//     setShow(level, phase, program, pre01) accepts a 0..1 ramp or >1 seconds remaining.
//   • quality LOD for traffic + searchlights (drawRange only; geometry / counts untouched):
//     ultra|hi (lod 0) all cars + all beams · std (lod 1) 62 % cars + 12 beams · low (lod 2)
//     38 % cars + 8 beams. setQuality('std'|'hi'|'ultra'|'low') and new setLOD(level|tier);
//     the initial tier is opts.quality/tier/lod, else inferred from opts.density (<=0.60 std,
//     >=0.95 ultra) so main.js' std density 0.55 lands on LOD 1 without wiring.
//   • performance stats — new live `stats` object (stable key set, scalar writes only, zero
//     allocation): tier, lod, pixelRatio, draws, drawsActive, cars, carsDrawn, arcs, arcsDrawn,
//     beacons, beams, beamsDrawn, tris, trisDrawn, trafficTrisDrawn, beamTrisDrawn, frames,
//     program, pre, show, phase, rate. New return keys: stats, setLOD, setProgram (superset).
//
// Round 9 "Rain Neon · Sky Show" — neon_life v3 (m9). Whole-file superset of the Round-8 v2
// module: every R8 export, method, field, uniform name, lane / anchor / mount layout and the R8
// baseline look are preserved bit-for-bit while no show runs (tune all 1, setShow level 0).
''',
))

# ── shaders (whole-block replacement by regex on the const NAME = /* glsl */`...`; form) ──────

SHADERS_NEW = {}

SHADERS_NEW["TRAFFIC_FS"] = '''const TRAFFIC_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — traffic brightness x(1 + 0.35*uShow)
uniform float uProgram;  // R10: show 2.0 program 0=A cyan tide / 1=B magenta storm / 2=C white
uniform float uShowRate; // R10: rhythm delta (speed = 1 + uShowRate; 0 = R9 baseline)
uniform float uPre;      // R10: 0..1 pre-show ramp (0 = R9 baseline)
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float t = vC.x;
  float s = vC.y;
  float across = 1.0 - s * s;
  float along = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.86, 1.0, t)) * (0.16 + 0.84 * pow(t, 2.6));
  float a = across * across * along * vFade * (1.0 + vHero);
  float gain = 1.0 + 0.35 * uShow;
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= 1.0 + 0.10 * uPre + 0.25 * hot * uShow;
  float beat = 1.0 + 0.22 * uShow * sin(uTime * 6.2831853 * (1.0 + uShowRate) + t * 9.0);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  float lum = max(vCol.r, max(vCol.g, vCol.b));
  vec3 col = mix(vCol, progTint(uProgram) * (0.72 + 0.40 * lum), 0.58 * amt);
  gl_FragColor = vec4(col * (a * uLevel * 1.35 * gain * beat), 1.0);
}`;'''

SHADERS_NEW["BEACON_VS"] = '''const BEACON_VS = /* glsl */`
uniform float uTime;
uniform float uFocal;
uniform float uPR;
uniform float uShow;       // R9: 0..1 show level — beacon boost + synchronized wave
uniform float uShowPhase;  // R9: 0..1 show phase — shifts the travelling azimuth wave
uniform float uProgram;    // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uShowRate;   // R10: rhythm delta (wave speed = 1 + uShowRate)
uniform float uPre;        // R10: 0..1 pre-show ramp
attribute vec3 aColor;
attribute float aPhase;
attribute float aSize;
varying vec3 vCol;
varying float vBlink;
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * mv;
  float d = max(1.0, -mv.z);
  gl_PointSize = clamp(aSize * uFocal / d, 1.5 * uPR, 22.0 * uPR);
  float w = 0.5 + 0.5 * sin(uTime * (1.15 + fract(aPhase) * 1.9) + aPhase * 17.0);
  float w2 = 0.5 + 0.5 * sin(uTime * (0.43 + fract(aPhase * 3.7) * 0.5) + aPhase * 29.0);
  float base = 0.12 + 0.80 * pow(w, 6.0) + 0.08 * w2;
  // R9 show: a bright pulse sweeps twice around the ring (azimuth from the beacon's world seat)
  // while every beacon also lifts by a flat 45 %; the +1e-5 keeps atan() defined at (0, 0).
  float az = atan(position.z, position.x + 1e-5);
  float wave = 0.5 + 0.5 * sin(az * 2.0 - uTime * 2.4 * (1.0 + uShowRate) + uShowPhase * 6.2831853);
  vBlink = base * (1.0 + 0.45 * uShow) + uShow * (0.18 + 0.95 * pow(wave, 4.0));
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  float preWave = 0.5 + 0.5 * sin(az - uTime * 1.6 * (1.0 + uShowRate) + uShowPhase * 6.2831853);
  vBlink = vBlink * (1.0 + 0.10 * uPre + 0.25 * hot * uShow) + uPre * 0.22 * pow(preWave, 6.0);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vCol = mix(aColor, progTint(uProgram), 0.55 * amt);
}`;'''

SHADERS_NEW["BEAM_VS"] = '''const BEAM_VS = /* glsl */`
uniform float uTime;
uniform float uShow;     // R9: 0..1 show level — swing amplitude x(1 + 0.8*uShow)
uniform float uShowRate; // R10: rhythm delta (swing speed = 1 + uShowRate; 0 = R9 baseline)
attribute vec3 aOrigin;
attribute vec3 aAxis;
attribute vec3 aLocal;   // x,z radial (unit), y fraction 0..1
attribute vec3 aColor;
attribute float aPhase;
attribute float aLen;
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
void main() {
  float sw = uTime * 0.16 * (1.0 + uShowRate) + aPhase;
  float swing = 0.44 * (1.0 + 0.8 * uShow);
  vec3 dir = normalize(aAxis + vec3(sin(sw) * swing, 0.0, cos(sw * 0.83 + 1.3) * swing));
  vec3 right = normalize(cross(dir, vec3(0.0, 0.0, 1.0)) + vec3(1e-4, 0.0, 0.0));
  vec3 fwd = cross(right, dir);
  float frac = aLocal.y;
  float rad = aLen * 0.085 * (0.10 + 0.90 * frac);
  vec3 wp = aOrigin + dir * (frac * aLen) + right * (aLocal.x * rad) + fwd * (aLocal.z * rad);
  vec3 nrm = normalize(right * aLocal.x + fwd * aLocal.z + vec3(1e-5, 0.0, 0.0));
  vec3 view = normalize(cameraPosition - wp + vec3(0.0, 1e-5, 0.0));
  vRim = abs(dot(nrm, view));
  vFrac = frac;
  vCol = aColor;
  vPhase = aPhase;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;'''

SHADERS_NEW["BEAM_FS"] = '''const BEAM_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — searchlight brightness x(1 + 0.9*uShow)
uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uPre;      // R10: 0..1 pre-show ramp
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
vec3 progTint(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float along = pow(1.0 - vFrac, 1.65) * (0.74 + 0.26 * sin(uTime * 0.9 + vPhase * 21.0 + vFrac * 6.0));
  float a = along * (0.20 + 0.80 * vRim);
  float gain = 1.0 + 0.9 * uShow;
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.16 * uPre) * (1.0 + 0.25 * hot * uShow);
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vec3 col = mix(vCol, progTint(uProgram), 0.60 * amt);
  gl_FragColor = vec4(col * (a * uLevel * 0.62 * gain), 1.0);
}`;'''

SHADERS_NEW["PILLAR_FS"] = '''const PILLAR_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — pillar brightness x(1 + 1.2*uShow) + 3 Hz pulse
uniform float uProgram;  // R10: show 2.0 program 0=A / 1=B / 2=C
uniform float uShowRate; // R10: rhythm delta (pulse speed = 1 + uShowRate)
uniform float uPre;      // R10: 0..1 pre-show ramp
varying float vFrac;
varying float vRim;
varying float vShell;
vec3 progTint0(float p) {
  vec3 c = mix(vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.93, 0.80), clamp(p - 1.0, 0.0, 1.0));
}
vec3 progTint1(float p) {
  vec3 c = mix(vec3(0.48, 0.97, 1.00), vec3(1.00, 0.28, 0.34), clamp(p, 0.0, 1.0));
  return mix(c, vec3(1.00, 0.62, 0.26), clamp(p - 1.0, 0.0, 1.0));
}
void main() {
  float core = pow(vRim, mix(1.8, 1.05, vShell));
  float breath = 0.72 + 0.28 * sin(uTime * 0.85);
  float wave = 0.80 + 0.20 * sin(uTime * 1.7 - vFrac * 26.0);
  float topFade = mix(1.0, 0.40, smoothstep(0.0, 1.0, vFrac));
  float shellA = mix(1.0, 0.24, vShell);
  float a = core * breath * wave * topFade * shellA;
  float amt = uShow + 0.30 * uPre * (1.0 - uShow);
  vec3 c0 = mix(vec3(0.55, 0.93, 1.0), progTint0(uProgram), 0.85 * amt);
  vec3 c1 = mix(vec3(0.74, 0.36, 1.0), progTint1(uProgram), 0.85 * amt);
  vec3 col = mix(c0, c1, smoothstep(0.0, 1.0, vFrac));
  col += mix(vec3(0.55, 0.90, 1.0), progTint0(uProgram), 0.50 * amt) * pow(1.0 - vFrac, 6.0) * 0.85;
  float pulse = 0.5 + 0.5 * sin(uTime * 18.8495559);   // 3 Hz show pulse (2-4 Hz band)
  float pulseR = 0.5 + 0.5 * sin(uTime * 18.8495559 * (1.0 + uShowRate));
  pulse = mix(pulse, pulseR, clamp(abs(uShowRate) * 4.0, 0.0, 1.0));
  float gain = (1.0 + 1.2 * uShow) * (1.0 + 0.6 * uShow * (pulse - 0.5));
  float hot = clamp(uProgram - 1.0, 0.0, 1.0);
  gain *= (1.0 + 0.15 * uPre) * (1.0 + 0.35 * hot * uShow);
  gl_FragColor = vec4(col * (a * uLevel * 1.20 * gain), 1.0);
}`;'''

# ── add SHOW_PROGRAMS table + parsers before the SHADERS export ──────────────────────────────

R.append((
    "programs-table",
    '''// ───────────────────────────── main factory ─────────────────────────────

// Shader sources exported for the audit scripts (selftest G: attribute/uniform/varying wiring).
export const SHADERS = {''',
    '''// ───────────────────────────── show 2.0 programs (R10) ─────────────────────────────
// Three programs rotate on the night_show v2 director (120 s cycle, 28 s show, 3 s pre):
//   A 青潮 cyan tide       — cyan palette, R9 rhythm (rate 1.0)
//   B 品红风暴 magenta storm — magenta/red palette, double-time (rate 1.5)
//   C 白热终章 white finale  — white-hot/gold palette, slow swell (rate 0.75) + hot gain
// The shaders derive the same palette from the scalar uniform uProgram (0/1/2) with a mix
// chain; the tables here are the single source for tools/audits (v4 selftest parses the shader
// constants back and compares them to this table). Frozen: never mutated at runtime.
export const SHOW_PROGRAMS = Object.freeze([
  Object.freeze({ id: 'A', key: 'cyan_tide', label: '青潮', primary: Object.freeze([0.10, 0.86, 1.00]), secondary: Object.freeze([0.48, 0.97, 1.00]), rate: 1.00 }),
  Object.freeze({ id: 'B', key: 'magenta_storm', label: '品红风暴', primary: Object.freeze([1.00, 0.16, 0.72]), secondary: Object.freeze([1.00, 0.28, 0.34]), rate: 1.50 }),
  Object.freeze({ id: 'C', key: 'white_finale', label: '白热终章', primary: Object.freeze([1.00, 0.93, 0.80]), secondary: Object.freeze([1.00, 0.62, 0.26]), rate: 0.75 }),
]);

// Parse a program selector: 0/1/2 (clamped), 'A'/'B'/'C', 'cyan'/'magenta'/'white', the table
// keys ('cyan_tide' / 'magenta_storm' / 'white_finale') or an object carrying .program /
// .index / .id / .key. Returns -1 for anything unrecognised so callers keep their last program.
function parseShowProgram(p) {
  if (typeof p === 'number') {
    if (!Number.isFinite(p)) return -1;
    const v = Math.floor(p);
    if (v < 0) return -1;
    return v > 2 ? 2 : v;
  }
  if (typeof p === 'string') {
    const s = p.trim().toLowerCase();
    if (!s) return -1;
    if (s === '0' || s === 'a') return 0;
    if (s === '1' || s === 'b') return 1;
    if (s === '2' || s === 'c') return 2;
    if (s.indexOf('cyan') >= 0 || s.indexOf('tide') >= 0 || s.indexOf('青') >= 0) return 0;
    if (s.indexOf('magenta') >= 0 || s.indexOf('storm') >= 0 || s.indexOf('品') >= 0) return 1;
    if (s.indexOf('white') >= 0 || s.indexOf('finale') >= 0 || s.indexOf('白') >= 0) return 2;
    return -1;
  }
  if (p && typeof p === 'object') {
    if (p.program !== undefined) return parseShowProgram(p.program);
    if (p.index !== undefined) return parseShowProgram(p.index);
    if (p.id !== undefined) return parseShowProgram(p.id);
    if (p.key !== undefined) return parseShowProgram(p.key);
  }
  return -1;
}

// night_show v2 telemetry: `pre` = seconds remaining in the 3 s pre-show window (0 = off).
function preSecondsToRamp(s) {
  if (typeof s !== 'number' || !Number.isFinite(s) || s <= 0) return 0;
  return clamp01(1 - s / 3);
}

// setShow 4th argument / setProgram pre: 0..1 ramp, or > 1 read as seconds remaining; -1 = absent.
function preArgToRamp(p) {
  if (p === true) return 1;
  if (p === false) return 0;
  if (p === undefined || p === null) return -1;
  const v = Number(p);
  if (!Number.isFinite(v)) return -1;
  if (v <= 0) return 0;
  if (v > 1) return clamp01(1 - v / 3);
  return clamp01(v);
}

// ───────────────────────────── main factory ─────────────────────────────

// Shader sources exported for the audit scripts (selftest G: attribute/uniform/varying wiring).
export const SHADERS = {''',
))

# ── material uniforms: + uProgram, uShowRate, uPre on all four ───────────────────────────────

R.append((
    "trafficMat uniforms",
    '''    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },''',
    '''    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },''',
))

R.append((
    "beaconMat uniforms",
    '''    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
    },''',
    '''    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },''',
))

R.append((
    "beamMat uniforms",
    '''    name: 'NeonSearchlights',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 } },''',
    '''    name: 'NeonSearchlights',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },''',
))

R.append((
    "pillarMat uniforms",
    '''    name: 'NeonSkyPillar',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 } },''',
    '''    name: 'NeonSkyPillar',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uProgram: { value: 0 }, uShowRate: { value: 0 }, uPre: { value: 0 },
    },''',
))

# ── show state: program + pre parsing, setProgram, show() snapshot ───────────────────────────

R.append((
    "show state block",
    '''  // ── R9 show state + tune knobs ──────────────────────────────────────────────────────────
  // setShow(level, phase): level clamped 0..1; phase wrapped to [0,1) and held when omitted.
  // level 0 clears the wave phase and every show uniform -> exact R8 baseline.
  let showLevel = 0, showPhase = 0;
  const tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 };

  // tune values are read live every frame; null / undefined / non-finite / negative -> 1.
  function tuneOf(v) { return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 1; }

  function setShow(level, phase) {
    const l = Number(level);
    showLevel = Number.isFinite(l) ? clamp01(l) : 0;
    if (showLevel === 0) {
      showPhase = 0;
      return;
    }
    if (phase !== undefined) {
      const p = Number(phase);
      if (Number.isFinite(p)) showPhase = p - Math.floor(p);
    }
  }

  // Read-only show state snapshot for QA / dev probes (allocates only when called).
  function getShow() { return { level: showLevel, phase: showPhase }; }
''',
    '''  // ── R9 show state + R10 show 2.0 state + tune knobs ─────────────────────────────────────
  // R9 contract: setShow(level, phase): level clamped 0..1; phase wrapped to [0,1) and held
  // when omitted; level 0 clears the wave phase and every show uniform -> exact R8 baseline.
  // R10 superset: setShow(level, phase, program, pre) — program 0=A 青潮 / 1=B 品红风暴 /
  // 2=C 白热终章 (also 'A'/'B'/'C'/'cyan'/'magenta'/'white'); pre = 0..1 anticipation ramp
  // (> 1 read as seconds remaining in the 3 s pre-show window); object forms accepted too.
  // `opts.env` (optional): night_show v2 mirrors env.pre (seconds) / env.program on it.
  let showLevel = 0, showPhase = 0;
  let showProgram = 0, showPre = 0;
  const envRef = opts.env && typeof opts.env === 'object' ? opts.env : null;
  const tune = { beam: 1, pillar: 1, traffic: 1, beacon: 1 };

  // tune values are read live every frame; null / undefined / non-finite / negative -> 1.
  function tuneOf(v) { return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : 1; }

  function setShow(level, phase, program, pre) {
    let lv = level, ph = phase, pg = program, pr = pre;
    if (lv && typeof lv === 'object') {                 // setShow({ level, phase, program, pre })
      const o = lv;
      lv = o.level !== undefined ? o.level : o.show;
      if (ph === undefined) ph = o.phase;
      if (pg === undefined) pg = o.program;
      if (pr === undefined) pr = o.pre;
    }
    if (ph && typeof ph === 'object') {                 // setShow(level, { phase, program, pre })
      const o = ph;
      if (pg === undefined) pg = o.program !== undefined ? o.program : o.index;
      if (pr === undefined) pr = o.pre;
      ph = o.phase;
    }
    if (pg && typeof pg === 'object') {                 // setShow(level, phase, { program, pre })
      const o = pg;
      if (pr === undefined) pr = o.pre;
      pg = o.program !== undefined ? o.program : (o.index !== undefined ? o.index : (o.id !== undefined ? o.id : o.key));
    }
    const l = Number(lv);
    showLevel = Number.isFinite(l) ? clamp01(l) : 0;
    const pp = parseShowProgram(pg);
    if (pp >= 0) showProgram = pp;
    const pq = preArgToRamp(pr);
    if (showLevel === 0) {
      showPhase = 0;
      showPre = pq > 0 ? pq : 0;
      return;
    }
    showPre = pq > 0 ? pq : 0;
    if (ph !== undefined) {
      const p = Number(ph);
      if (Number.isFinite(p)) showPhase = p - Math.floor(p);
    }
  }

  // R10: change program / pre-show anticipation without touching the show level.
  function setProgram(program, pre) {
    const pp = parseShowProgram(program);
    if (pp >= 0) showProgram = pp;
    const pq = preArgToRamp(pre);
    if (pq >= 0) showPre = pq;
    return showProgram;
  }

  // Read-only show state snapshot for QA / dev probes (allocates only when called).
  function getShow() { return { level: showLevel, phase: showPhase, program: showProgram, pre: showPre }; }
''',
))

# ── LOD + stats block between counts and update() ────────────────────────────────────────────

R.append((
    "lod-stats block",
    '''    anchors: anchors.length, dynamicBeacons: nB - anchors.length,
  };

  function update(dt, elapsed, camera, state) {''',
    '''    anchors: anchors.length, dynamicBeacons: nB - anchors.length,
  };

  // ── R10 quality LOD (traffic / searchlights) + live performance stats ─────────────────────
  // Tier -> budget (drawRange only: geometry, index buffers, counts and the full-LOD look are
  // untouched; beacons stay 1 draw / <= 60 points at every tier):
  //   ultra / hi (lod 0): all cars, all beams
  //   std        (lod 1): 62 % of the cars (whole arcs from the outer rings dropped), 12 beams
  //   low        (lod 2): 38 % of the cars, 8 beams
  const LOD_TIERS = { ultra: 0, hi: 0, std: 1, low: 2 };
  const LOD_FRAC = [1, 0.62, 0.38];
  const LOD_BEAMS = [999, 12, 8];
  // cumulative cars per arc (arcList order == buffer order) -> cut whole arcs from the tail
  const arcCumCars = new Int32Array(arcList.length);
  {
    let acc = 0;
    for (let i = 0; i < arcList.length; i++) { acc += arcList[i].cars; arcCumCars[i] = acc; }
  }
  function trafficCut(carsTarget) {
    if (carsTarget >= nCars) return nCars;
    if (carsTarget <= 0) return 0;
    let keep = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= carsTarget) keep = arcCumCars[i]; else break;
    }
    return keep > 0 ? keep : carsTarget;   // target below the first arc: partial first arc
  }
  let lodLevel = 0;
  let lodTier = 'hi';
  let carsDrawn = nCars, beamsDrawn = nBeams;
  // Live performance stats. One stable object; update() / applyLOD() only write scalars.
  const stats = {
    tier: 'hi', lod: 0, pixelRatio,
    draws: 4, drawsActive: 4,
    cars: nCars, carsDrawn: nCars, arcs: arcList.length, arcsDrawn: arcList.length,
    beams: nBeams, beamsDrawn: nBeams, beacons: nB,
    tris: totalTris, trisDrawn: totalTris,
    trafficTrisDrawn: trafficTris, beamTrisDrawn: beamTris,
    frames: 0, program: 0, pre: 0, show: 0, phase: 0, rate: 1,
  };
  function applyLOD(level, tier) {
    let l = Number(level);
    if (!Number.isFinite(l)) l = 0;
    lodLevel = l <= 0 ? 0 : l < 1.5 ? 1 : 2;
    if (typeof tier === 'string' && tier) lodTier = tier;
    else lodTier = lodLevel === 0 ? 'hi' : lodLevel === 1 ? 'std' : 'low';
    const cars = lodLevel === 0 ? nCars : trafficCut(Math.max(1, Math.round(nCars * LOD_FRAC[lodLevel])));
    const beamsN = lodLevel === 0 ? nBeams : Math.min(nBeams, LOD_BEAMS[lodLevel]);
    let arcsD = 0;
    for (let i = 0; i < arcCumCars.length; i++) {
      if (arcCumCars[i] <= cars) arcsD = i + 1; else break;
    }
    if (cars > 0 && arcsD === 0) arcsD = 1;   // partial first arc
    carsDrawn = cars; beamsDrawn = beamsN;
    trafficGeo.setDrawRange(0, cars * 6);
    beamGeo.setDrawRange(0, beamsN * SEG * 6);
    stats.tier = lodTier; stats.lod = lodLevel;
    stats.carsDrawn = cars; stats.arcsDrawn = arcsD;
    stats.beamsDrawn = beamsN;
    stats.trafficTrisDrawn = cars * 2;
    stats.beamTrisDrawn = beamsN * SEG * 2;
    stats.trisDrawn = cars * 2 + beamsN * SEG * 2 + pillarTris;
    return lodLevel;
  }
  // Initial tier: explicit opts.quality / opts.tier / opts.lod wins; otherwise infer from the
  // density main.js already passes per tier (std 0.55, hi 0.8, ultra 1.0).
  {
    let initLod = -1, initTier = null;
    const qOpt = opts.quality !== undefined ? opts.quality : opts.tier;
    if (typeof qOpt === 'string') {
      const s = qOpt.toLowerCase();
      if (s === 'std' || s === 'standard') { initLod = 1; initTier = 'std'; }
      else if (s === 'low' || s === 'potato') { initLod = 2; initTier = 'low'; }
      else if (s === 'hi' || s === 'high') { initLod = 0; initTier = 'hi'; }
      else if (s === 'ultra') { initLod = 0; initTier = 'ultra'; }
    } else if (typeof qOpt === 'number' && Number.isFinite(qOpt)) {
      initLod = qOpt <= 0 ? 0 : qOpt < 1.5 ? 1 : 2;
    }
    if (initLod < 0 && opts.lod !== undefined) {
      const lv = Number(opts.lod);
      if (Number.isFinite(lv)) initLod = lv <= 0 ? 0 : lv < 1.5 ? 1 : 2;
    }
    if (initLod < 0) {
      if (density <= 0.60) { initLod = 1; initTier = 'std'; }
      else if (density >= 0.95) { initLod = 0; initTier = 'ultra'; }
      else { initLod = 0; initTier = 'hi'; }
    }
    if (!initTier) initTier = initLod === 0 ? 'hi' : initLod === 1 ? 'std' : 'low';
    applyLOD(initLod, initTier);
  }

  function update(dt, elapsed, camera, state) {''',
))

# ── update(): state feeds, new uniforms, stats ───────────────────────────────────────────────

R.append((
    "update body",
    '''    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    const lvl = clamp01(nf + 0.55 * df);
    const stormDim = 1 - 0.35 * sf;
    // R9 tune knobs: live multipliers read every frame; default 1 is a bit-exact no-op, so a
    // fresh module renders the R8 baseline. Mutate fields in place: life.tune.beam = 0.8.
    const tBeam = tuneOf(tune.beam);
    const tPillar = tuneOf(tune.pillar);
    const tTraffic = tuneOf(tune.traffic);
    const tBeacon = tuneOf(tune.beacon);
    trafficMat.uniforms.uTime.value = clockT;
    trafficMat.uniforms.uLevel.value = (0.07 + 0.93 * lvl) * tTraffic;
    trafficMat.uniforms.uShow.value = showLevel;
    beaconMat.uniforms.uTime.value = clockT;
    beaconMat.uniforms.uLevel.value = (0.12 + 0.88 * lvl) * (1 - 0.2 * sf) * tBeacon;
    beaconMat.uniforms.uPR.value = pixelRatio;
    beaconMat.uniforms.uShow.value = showLevel;
    beaconMat.uniforms.uShowPhase.value = showPhase;
    beamMat.uniforms.uTime.value = clockT;
    beamMat.uniforms.uLevel.value = lvl * stormDim * tBeam;
    beamMat.uniforms.uShow.value = showLevel;
    pillarMat.uniforms.uTime.value = clockT;
    pillarMat.uniforms.uLevel.value = (0.06 + 0.94 * lvl) * stormDim * tPillar;
    pillarMat.uniforms.uShow.value = showLevel;
    traffic.visible = true;
    beacons.visible = true;
    beams.visible = lvl > 0.04;
    pillar.visible = lvl > 0.03;
''',
    '''    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const sf = state && Number.isFinite(state.stormF) ? clamp01(state.stormF) : 0;
    // R10 show 2.0 feeds (all optional): state.program / state.pre (night_show v2 telemetry,
    // pre = seconds remaining in its 3 s pre-show window) or an opts.env handle whose scalars
    // env.pre / env.program are mirrored by night_show v2. Absent -> state from setShow stands.
    if (state && typeof state === 'object') {
      const sl = state.level;
      if (typeof sl === 'number' && Number.isFinite(sl)) showLevel = clamp01(sl);
      const sp = state.program;
      if (sp !== undefined && sp !== null) { const pv = parseShowProgram(sp); if (pv >= 0) showProgram = pv; }
      if (typeof state.pre === 'number' && Number.isFinite(state.pre)) showPre = preSecondsToRamp(state.pre);
      else if (state.pre === true) showPre = 1;
      else if (state.pre === false) showPre = 0;
    }
    if (envRef) {
      const eq = envRef.pre;
      if (typeof eq === 'number' && Number.isFinite(eq)) showPre = preSecondsToRamp(eq);
      const eg = envRef.program;
      if (eg !== undefined && eg !== null) { const pv = parseShowProgram(eg); if (pv >= 0) showProgram = pv; }
    }
    const lvl = clamp01(nf + 0.55 * df);
    const stormDim = 1 - 0.35 * sf;
    // R9 tune knobs: live multipliers read every frame; default 1 is a bit-exact no-op, so a
    // fresh module renders the R8 baseline. Mutate fields in place: life.tune.beam = 0.8.
    const tBeam = tuneOf(tune.beam);
    const tPillar = tuneOf(tune.pillar);
    const tTraffic = tuneOf(tune.traffic);
    const tBeacon = tuneOf(tune.beacon);
    // R10 show 2.0: programme rhythm delta + palette index + anticipation ramp. All three new
    // uniforms are exactly 0 at rest (showLevel 0, showPre 0) -> bit-identical R9 baseline.
    const rateDelta = showLevel * (SHOW_PROGRAMS[showProgram].rate - 1) + showPre * 0.35 * (1 - showLevel);
    const progU = showLevel > 0 || showPre > 0 ? showProgram : 0;
    trafficMat.uniforms.uTime.value = clockT;
    trafficMat.uniforms.uLevel.value = (0.07 + 0.93 * lvl) * tTraffic;
    trafficMat.uniforms.uShow.value = showLevel;
    trafficMat.uniforms.uProgram.value = progU;
    trafficMat.uniforms.uShowRate.value = rateDelta;
    trafficMat.uniforms.uPre.value = showPre;
    beaconMat.uniforms.uTime.value = clockT;
    beaconMat.uniforms.uLevel.value = (0.12 + 0.88 * lvl) * (1 - 0.2 * sf) * tBeacon;
    beaconMat.uniforms.uPR.value = pixelRatio;
    beaconMat.uniforms.uShow.value = showLevel;
    beaconMat.uniforms.uShowPhase.value = showPhase;
    beaconMat.uniforms.uProgram.value = progU;
    beaconMat.uniforms.uShowRate.value = rateDelta;
    beaconMat.uniforms.uPre.value = showPre;
    beamMat.uniforms.uTime.value = clockT;
    beamMat.uniforms.uLevel.value = lvl * stormDim * tBeam;
    beamMat.uniforms.uShow.value = showLevel;
    beamMat.uniforms.uProgram.value = progU;
    beamMat.uniforms.uShowRate.value = rateDelta;
    beamMat.uniforms.uPre.value = showPre;
    pillarMat.uniforms.uTime.value = clockT;
    pillarMat.uniforms.uLevel.value = (0.06 + 0.94 * lvl) * stormDim * tPillar;
    pillarMat.uniforms.uShow.value = showLevel;
    pillarMat.uniforms.uProgram.value = progU;
    pillarMat.uniforms.uShowRate.value = rateDelta;
    pillarMat.uniforms.uPre.value = showPre;
    traffic.visible = true;
    beacons.visible = true;
    beams.visible = lvl > 0.04;
    pillar.visible = lvl > 0.03;
    // R10 live performance stats (zero allocation: scalar writes on one stable object).
    stats.frames++;
    stats.drawsActive = 2 + (beams.visible ? 1 : 0) + (pillar.visible ? 1 : 0);
    stats.pixelRatio = pixelRatio;
    stats.program = progU;
    stats.pre = showPre;
    stats.show = showLevel;
    stats.phase = showPhase;
    stats.rate = 1 + rateDelta;
''',
))

# ── setQuality extension + setLOD ────────────────────────────────────────────────────────────

R.append((
    "setQuality + setLOD",
    '''  function setQuality(q) {
    // density / lanes are baked at construction; numeric quality scales the point sprite size.
    if (typeof q === 'number' && Number.isFinite(q)) pixelRatio = Math.max(0.5, Math.min(3, q));
    else if (typeof q === 'string' && q === 'std') pixelRatio = Math.max(0.5, Math.min(pixelRatio, 1));
  }
''',
    '''  function setQuality(q) {
    // density / lanes are baked at construction; numeric quality scales the point sprite size.
    // R10: tier strings also switch the traffic / searchlight LOD (R9 'std' pixel clamp kept).
    if (typeof q === 'number' && Number.isFinite(q)) pixelRatio = Math.max(0.5, Math.min(3, q));
    else if (typeof q === 'string') {
      const s = q.toLowerCase();
      if (s === 'std' || s === 'standard') {
        pixelRatio = Math.max(0.5, Math.min(pixelRatio, 1));
        applyLOD(LOD_TIERS.std, 'std');
      } else if (s === 'hi' || s === 'high') {
        applyLOD(LOD_TIERS.hi, 'hi');
      } else if (s === 'ultra') {
        applyLOD(LOD_TIERS.ultra, 'ultra');
      } else if (s === 'low' || s === 'potato') {
        applyLOD(LOD_TIERS.low, 'low');
      }
    }
  }

  // R10: explicit LOD control (0/'hi'/'ultra' full · 1/'std' 62 % cars + 12 beams · 2/'low'
  // 38 % + 8 beams). Returns the applied numeric LOD level.
  function setLOD(level) {
    if (typeof level === 'number' && Number.isFinite(level)) {
      applyLOD(level, null);
    } else if (typeof level === 'string') {
      const s = level.toLowerCase();
      if (s === 'hi' || s === 'high') applyLOD(LOD_TIERS.hi, 'hi');
      else if (s === 'ultra') applyLOD(LOD_TIERS.ultra, 'ultra');
      else if (s === 'std' || s === 'standard') applyLOD(LOD_TIERS.std, 'std');
      else if (s === 'low' || s === 'potato') applyLOD(LOD_TIERS.low, 'low');
    }
    return lodLevel;
  }
''',
))

# ── return object: stats / setLOD / setProgram ───────────────────────────────────────────────

R.append((
    "return object",
    '''  return {
    group, update, setQuality, setPixelRatio, resize, dispose, counts,
    materials: [trafficMat, beaconMat, beamMat, pillarMat], holo,
    anchors, lanes: laneInfo, layout, obstacles, planSource: res.source,
    // R9 additions (non-breaking): show control + live tune knobs + show-state probe.
    setShow, tune, show: getShow,
  };
}''',
    '''  return {
    group, update, setQuality, setPixelRatio, resize, dispose, counts,
    materials: [trafficMat, beaconMat, beamMat, pillarMat], holo,
    anchors, lanes: laneInfo, layout, obstacles, planSource: res.source,
    // R9 additions (non-breaking): show control + live tune knobs + show-state probe.
    setShow, tune, show: getShow,
    // R10 additions (non-breaking): show 2.0 program/pre control, quality LOD + live stats.
    setProgram, setLOD, stats,
  };
}''',
))


def apply_replacements(src):
    out = src
    for label, old, new in R:
        n = out.count(old)
        if n != 1:
            raise SystemExit("FAIL anchor %s matched %d times (need exactly 1)" % (label, n))
        out = out.replace(old, new, 1)
    # shader blocks: replace the whole `const NAME = /* glsl */`...`;` slice
    for name, new_block in SHADERS_NEW.items():
        pat = re.compile(r"const " + name + r" = /\* glsl \*/`[^`]*`;")
        hits = pat.findall(out)
        if len(hits) != 1:
            raise SystemExit("FAIL shader %s matched %d times (need exactly 1)" % (name, len(hits)))
        out = pat.sub(lambda m: new_block, out, count=1)
    return out


def main():
    base_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BASELINE
    with open(base_path, encoding="utf-8") as f:
        base = f.read()
    base_sha = sha256_text(base)
    if base_sha != R9_SHA256:
        raise SystemExit("FAIL baseline %s sha256 %s != R9 %s" % (base_path, base_sha, R9_SHA256))
    out = apply_replacements(base)
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, OUT_NAME)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(out)
    print("baseline_sha256=%s" % base_sha)
    print("output_sha256=%s" % sha256_text(out))
    print("bytes=%d lines=%d" % (len(out.encode("utf-8")), out.count("\n") + 1))


if __name__ == "__main__":
    main()
