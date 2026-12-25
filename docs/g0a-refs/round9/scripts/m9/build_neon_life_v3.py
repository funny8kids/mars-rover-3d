#!/usr/bin/env python3
"""build_neon_life_v3.py — generate out/neon_life.js (RED STARBASE round 9, m9) from the
Round-8 v2 baseline (src/fx/neon_life.js, sha256 checked) by exact single-match replacements.

Every replacement must match exactly once; the script refuses to write if any anchor is missing
or ambiguous. Deterministic: baseline in -> byte-identical output on every run (sha256 printed).

Round-9 v3 changes (all additions; R8 interfaces / layout / uniforms / baseline look preserved):
  * setShow(level, phase)  — level clamped 0..1, phase wrapped to [0,1); level 0 == exact R8.
  * tune = { beam, pillar, traffic, beacon } — per-layer intensity multipliers, default 1,
    read live every frame in update() (non-finite / negative -> 1).
  * shader-only show gains (existing 4 shaders; 5 new uniforms, no new pass/draw):
      beam     brightness x(1 + 0.9*L), swing amplitude x(1 + 0.8*L)
      pillar   brightness x(1 + 1.2*L) + 3 Hz pulse (+-30% * L)
      traffic  brightness x(1 + 0.35*L)
      beacons  base x(1 + 0.45*L) + synchronized azimuth wave L*(0.18 + 0.95*pow(wave,4))
    With uShow = 0 every expression reduces exactly to the R8 formula (x*1.0 / +0.0).

Usage: python3 scripts/build_neon_life_v3.py [baseline_path]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
OUT_DIR = os.path.join(MEMBER, "out")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_BASELINE = os.path.join(REPO, "src", "fx", "neon_life.js")
R8_SHA256 = "5fae15b25fa910f84f7de8f1275c23602ad3efb6370775f802e7c5015c157836"
OUT_NAME = "neon_life.js"

# ───────────────────────────── replacements (label, old, new) ─────────────────────────────

R = []

R.append((
    "header",
    '''import * as THREE from 'three';

// Round 8 "Sky Vault" — neon_life v2 (m13). The living light layer over the besieged ring city,
// rebuilt around the Round-8 megastructure layout:''',
    '''import * as THREE from 'three';

// Round 9 "Rain Neon · Sky Show" — neon_life v3 (m9). Whole-file superset of the Round-8 v2
// module: every R8 export, method, field, uniform name, lane / anchor / mount layout and the R8
// baseline look are preserved bit-for-bit while no show runs (tune all 1, setShow level 0).
//
// v3 adds the show-driven modulation consumed by fx/night_show.js:
//   • setShow(level, phase) — level clamped 0..1, phase wrapped to [0,1). With level 0 the whole
//     layer returns exactly to the R8 baseline (all show uniforms 0, uLevel formulas unchanged).
//   • tune — live per-layer intensity multipliers tune.beam / tune.pillar / tune.traffic /
//     tune.beacon (default 1, non-finite / negative -> 1), read every frame. e.g. life.tune.beam = 0.8.
//   Show gains at level L (live in the four existing shaders; new uniforms uShow on all four +
//   uShowPhase on the beacons; no new pass / draw call; update() stays allocation-free):
//     searchlights  brightness ×(1 + 0.9·L),  swing amplitude ×(1 + 0.8·L)
//     sky pillar    brightness ×(1 + 1.2·L) + 3 Hz pulse (2–4 Hz band, ±30 % · L)
//     traffic       brightness ×(1 + 0.35·L)
//     beacons       base ×(1 + 0.45·L) + synchronized azimuth wave L·(0.18 + 0.95·wave⁴)
//   Every uShow term multiplies to x*1.0 / +0.0 at L = 0, so level 0 is bit-identical to R8.
//
// Round 8 "Sky Vault" — neon_life v2 (m13). The living light layer over the besieged ring city,
// rebuilt around the Round-8 megastructure layout:''',
))

# ── shaders ──────────────────────────────────────────────────────────────────────────────

R.append((
    "TRAFFIC_FS",
    '''const TRAFFIC_FS = /* glsl */`
precision highp float;
uniform float uLevel;
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
void main() {
  float t = vC.x;
  float s = vC.y;
  float across = 1.0 - s * s;
  float along = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.86, 1.0, t)) * (0.16 + 0.84 * pow(t, 2.6));
  float a = across * across * along * vFade * (1.0 + vHero);
  gl_FragColor = vec4(vCol * (a * uLevel * 1.35), 1.0);
}`;''',
    '''const TRAFFIC_FS = /* glsl */`
precision highp float;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — traffic brightness x(1 + 0.35*uShow)
varying vec2 vC;
varying vec3 vCol;
varying float vFade;
varying float vHero;
void main() {
  float t = vC.x;
  float s = vC.y;
  float across = 1.0 - s * s;
  float along = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.86, 1.0, t)) * (0.16 + 0.84 * pow(t, 2.6));
  float a = across * across * along * vFade * (1.0 + vHero);
  float gain = 1.0 + 0.35 * uShow;
  gl_FragColor = vec4(vCol * (a * uLevel * 1.35 * gain), 1.0);
}`;''',
))

R.append((
    "BEACON_VS",
    '''const BEACON_VS = /* glsl */`
uniform float uTime;
uniform float uFocal;
uniform float uPR;
attribute vec3 aColor;
attribute float aPhase;
attribute float aSize;
varying vec3 vCol;
varying float vBlink;
void main() {
  vec4 mv = modelViewMatrix * vec4(position, 1.0);
  gl_Position = projectionMatrix * mv;
  float d = max(1.0, -mv.z);
  gl_PointSize = clamp(aSize * uFocal / d, 1.5 * uPR, 22.0 * uPR);
  float w = 0.5 + 0.5 * sin(uTime * (1.15 + fract(aPhase) * 1.9) + aPhase * 17.0);
  float w2 = 0.5 + 0.5 * sin(uTime * (0.43 + fract(aPhase * 3.7) * 0.5) + aPhase * 29.0);
  vBlink = 0.12 + 0.80 * pow(w, 6.0) + 0.08 * w2;
  vCol = aColor;
}`;''',
    '''const BEACON_VS = /* glsl */`
uniform float uTime;
uniform float uFocal;
uniform float uPR;
uniform float uShow;       // R9: 0..1 show level — beacon boost + synchronized wave
uniform float uShowPhase;  // R9: 0..1 show phase — shifts the travelling azimuth wave
attribute vec3 aColor;
attribute float aPhase;
attribute float aSize;
varying vec3 vCol;
varying float vBlink;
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
  float wave = 0.5 + 0.5 * sin(az * 2.0 - uTime * 2.4 + uShowPhase * 6.2831853);
  vBlink = base * (1.0 + 0.45 * uShow) + uShow * (0.18 + 0.95 * pow(wave, 4.0));
  vCol = aColor;
}`;''',
))

R.append((
    "BEAM_VS",
    '''const BEAM_VS = /* glsl */`
uniform float uTime;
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
  float sw = uTime * 0.16 + aPhase;
  vec3 dir = normalize(aAxis + vec3(sin(sw) * 0.44, 0.0, cos(sw * 0.83 + 1.3) * 0.44));''',
    '''const BEAM_VS = /* glsl */`
uniform float uTime;
uniform float uShow;     // R9: 0..1 show level — swing amplitude x(1 + 0.8*uShow)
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
  float sw = uTime * 0.16 + aPhase;
  float swing = 0.44 * (1.0 + 0.8 * uShow);
  vec3 dir = normalize(aAxis + vec3(sin(sw) * swing, 0.0, cos(sw * 0.83 + 1.3) * swing));''',
))

R.append((
    "BEAM_FS",
    '''const BEAM_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
void main() {
  float along = pow(1.0 - vFrac, 1.65) * (0.74 + 0.26 * sin(uTime * 0.9 + vPhase * 21.0 + vFrac * 6.0));
  float a = along * (0.20 + 0.80 * vRim);
  gl_FragColor = vec4(vCol * (a * uLevel * 0.62), 1.0);
}`;''',
    '''const BEAM_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — searchlight brightness x(1 + 0.9*uShow)
varying vec3 vCol;
varying float vFrac;
varying float vRim;
varying float vPhase;
void main() {
  float along = pow(1.0 - vFrac, 1.65) * (0.74 + 0.26 * sin(uTime * 0.9 + vPhase * 21.0 + vFrac * 6.0));
  float a = along * (0.20 + 0.80 * vRim);
  float gain = 1.0 + 0.9 * uShow;
  gl_FragColor = vec4(vCol * (a * uLevel * 0.62 * gain), 1.0);
}`;''',
))

R.append((
    "PILLAR_FS",
    '''const PILLAR_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
varying float vFrac;
varying float vRim;
varying float vShell;
void main() {
  float core = pow(vRim, mix(1.8, 1.05, vShell));
  float breath = 0.72 + 0.28 * sin(uTime * 0.85);
  float wave = 0.80 + 0.20 * sin(uTime * 1.7 - vFrac * 26.0);
  float topFade = mix(1.0, 0.40, smoothstep(0.0, 1.0, vFrac));
  float shellA = mix(1.0, 0.24, vShell);
  float a = core * breath * wave * topFade * shellA;
  vec3 c0 = vec3(0.55, 0.93, 1.0);
  vec3 c1 = vec3(0.74, 0.36, 1.0);
  vec3 col = mix(c0, c1, smoothstep(0.0, 1.0, vFrac));
  col += vec3(0.55, 0.90, 1.0) * pow(1.0 - vFrac, 6.0) * 0.85;
  gl_FragColor = vec4(col * (a * uLevel * 1.20), 1.0);
}`;''',
    '''const PILLAR_FS = /* glsl */`
precision highp float;
uniform float uTime;
uniform float uLevel;
uniform float uShow;     // R9: 0..1 show level — pillar brightness x(1 + 1.2*uShow) + 3 Hz pulse
varying float vFrac;
varying float vRim;
varying float vShell;
void main() {
  float core = pow(vRim, mix(1.8, 1.05, vShell));
  float breath = 0.72 + 0.28 * sin(uTime * 0.85);
  float wave = 0.80 + 0.20 * sin(uTime * 1.7 - vFrac * 26.0);
  float topFade = mix(1.0, 0.40, smoothstep(0.0, 1.0, vFrac));
  float shellA = mix(1.0, 0.24, vShell);
  float a = core * breath * wave * topFade * shellA;
  vec3 c0 = vec3(0.55, 0.93, 1.0);
  vec3 c1 = vec3(0.74, 0.36, 1.0);
  vec3 col = mix(c0, c1, smoothstep(0.0, 1.0, vFrac));
  col += vec3(0.55, 0.90, 1.0) * pow(1.0 - vFrac, 6.0) * 0.85;
  float pulse = 0.5 + 0.5 * sin(uTime * 18.8495559);   // 3 Hz show pulse (2-4 Hz band)
  float gain = (1.0 + 1.2 * uShow) * (1.0 + 0.6 * uShow * (pulse - 0.5));
  gl_FragColor = vec4(col * (a * uLevel * 1.20 * gain), 1.0);
}`;''',
))

# ── material uniforms ────────────────────────────────────────────────────────────────────

R.append((
    "trafficMat uniforms",
    '''  const trafficMat = new THREE.ShaderMaterial({
    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uCam: { value: new THREE.Vector3(0, 10, 0) },
    },''',
    '''  const trafficMat = new THREE.ShaderMaterial({
    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 },
      uCam: { value: new THREE.Vector3(0, 10, 0) },
    },''',
))

R.append((
    "beaconMat uniforms",
    '''  const beaconMat = new THREE.ShaderMaterial({
    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
    },''',
    '''  const beaconMat = new THREE.ShaderMaterial({
    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
      uShow: { value: 0 }, uShowPhase: { value: 0 },
    },''',
))

R.append((
    "beamMat uniforms",
    '''  const beamMat = new THREE.ShaderMaterial({
    name: 'NeonSearchlights',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 } },''',
    '''  const beamMat = new THREE.ShaderMaterial({
    name: 'NeonSearchlights',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 } },''',
))

R.append((
    "pillarMat uniforms",
    '''  const pillarMat = new THREE.ShaderMaterial({
    name: 'NeonSkyPillar',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 } },''',
    '''  const pillarMat = new THREE.ShaderMaterial({
    name: 'NeonSkyPillar',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 }, uShow: { value: 0 } },''',
))

# ── show state / setShow / tune ──────────────────────────────────────────────────────────

R.append((
    "show state + setShow + tune",
    '''  let pixelRatio = opts.pixelRatio ?? ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  let viewH = opts.height ?? ((typeof window !== 'undefined' && window.innerHeight) || 900);
  let clockT = 0, lastElapsed = 0;''',
    '''  let pixelRatio = opts.pixelRatio ?? ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  let viewH = opts.height ?? ((typeof window !== 'undefined' && window.innerHeight) || 900);
  let clockT = 0, lastElapsed = 0;

  // ── R9 show state + tune knobs ──────────────────────────────────────────────────────────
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
  function getShow() { return { level: showLevel, phase: showPhase }; }''',
))

R.append((
    "update uniforms (tune + show)",
    '''    const lvl = clamp01(nf + 0.55 * df);
    const stormDim = 1 - 0.35 * sf;
    trafficMat.uniforms.uTime.value = clockT;
    trafficMat.uniforms.uLevel.value = 0.07 + 0.93 * lvl;
    beaconMat.uniforms.uTime.value = clockT;
    beaconMat.uniforms.uLevel.value = (0.12 + 0.88 * lvl) * (1 - 0.2 * sf);
    beaconMat.uniforms.uPR.value = pixelRatio;
    beamMat.uniforms.uTime.value = clockT;
    beamMat.uniforms.uLevel.value = lvl * stormDim;
    pillarMat.uniforms.uTime.value = clockT;
    pillarMat.uniforms.uLevel.value = (0.06 + 0.94 * lvl) * stormDim;''',
    '''    const lvl = clamp01(nf + 0.55 * df);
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
    pillarMat.uniforms.uShow.value = showLevel;''',
))

R.append((
    "return object (setShow + tune + show getter)",
    '''  return {
    group, update, setQuality, setPixelRatio, resize, dispose, counts,
    materials: [trafficMat, beaconMat, beamMat, pillarMat], holo,
    anchors, lanes: laneInfo, layout, obstacles, planSource: res.source,
  };
}''',
    '''  return {
    group, update, setQuality, setPixelRatio, resize, dispose, counts,
    materials: [trafficMat, beaconMat, beamMat, pillarMat], holo,
    anchors, lanes: laneInfo, layout, obstacles, planSource: res.source,
    // R9 additions (non-breaking): show control + live tune knobs + show-state probe.
    setShow, tune, show: getShow,
  };
}''',
))


def main():
    baseline = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_BASELINE
    with open(baseline, "rb") as f:
        raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != R8_SHA256:
        print(f"FAIL baseline {baseline} sha256 {sha} != R8 {R8_SHA256}", file=sys.stderr)
        return 1
    src = raw.decode("utf-8")
    out = src
    for label, old, new in R:
        n = out.count(old)
        if n != 1:
            print(f"FAIL anchor '{label}' matched {n} times (need 1)", file=sys.stderr)
            return 1
        out = out.replace(old, new, 1)
    os.makedirs(OUT_DIR, exist_ok=True)
    dst = os.path.join(OUT_DIR, OUT_NAME)
    data = out.encode("utf-8")
    tmp = dst + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dst)
    h = hashlib.sha256(data).hexdigest()
    print(f"baseline {baseline}")
    print(f"baseline sha256 {sha}")
    print(f"replacements {len(R)}")
    print(f"out {dst}")
    print(f"bytes {len(data)}")
    print(f"sha256 {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
