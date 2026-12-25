import * as THREE from 'three';

// Round 7 "Neon Afterglow" — the living neon layer over the Night City ring (coordinator module,
// replacing the abandoned m13 WP). Barely any geometry, almost all of it solved on the GPU:
//   1. sky traffic  — every craft is a camera-facing ribbon (tail dim → head white-hot) that runs
//      its lane analytically from uTime; 5 rings, 2-way colours, one draw call, zero CPU per car.
//   2. beacons      — blinking additive points on the megastructure crowns (one draw call).
//   3. searchlights — open additive cones standing on the same crowns, swaying on the GPU (one draw).
//   4. holo pulse   — a gentle emissive breathing on the billboard materials handed in by megacity.js.
// Deterministic (seeded), allocation-free per frame, fades in with env.state.nightF / duskF.

const LANES = [
  { R: 268, y: 96,  speed: 46, dir: 1,  share: 0.18, tail: [1.0, 0.16, 0.08], head: [1.0, 0.86, 0.72] },
  { R: 338, y: 132, speed: 58, dir: -1, share: 0.22, tail: [0.10, 0.72, 1.0], head: [0.85, 0.97, 1.0] },
  { R: 430, y: 176, speed: 66, dir: 1,  share: 0.22, tail: [1.0, 0.12, 0.55], head: [1.0, 0.82, 0.94] },
  { R: 545, y: 224, speed: 74, dir: -1, share: 0.20, tail: [1.0, 0.45, 0.06], head: [1.0, 0.92, 0.72] },
  { R: 670, y: 292, speed: 84, dir: 1,  share: 0.18, tail: [0.18, 0.62, 1.0], head: [0.80, 0.95, 1.0] },
];

// Crown beacons: positions in the standard plan (world metres), matched to the authored tops and
// the megacity.js placement (including the eight dropped skyline towers and the re-seated dome /
// monolith at 288° / 304°). megacity.js can pass its own list through opts.anchors.
const DEFAULT_ANCHORS = [
  [-300, 912, -700], [-300, 2604, -700], [-352, 796, -700], [-248, 796, -700],
  [720, 520, -320], [738, 505, -328], [980, 330, 240],
  [-546.9, 522, 444.3], [-733.1, 462, 595.7],
  [247.9, 240, 494.5], [92.1, 240, 545.5], [170, 256, 520], [244.1, 100, 495.8], [95.9, 100, 544.2],
  [488.2, 118, 18.4], [589.3, 168, 36.9], [630, 218, 101.8], [623.1, 268, 158.2],
  [537.0, 418, -640.0], [0.0, 365, -830.3], [-141.3, 377, -801.1], [-538.6, 366, -641.9],
  [-783.3, 330, -285.1], [-819.3, 316, 144.5], [-142.8, 270, 809.6], [141.5, 245, 802.6],
  [253.4, 168, -779.8], [458.5, 430, -679.8], [-410.0, 422, 710.1],
];

// Searchlight anchors (indices into the anchor list) with colour + length.
const BEAMS = [
  { at: 0, len: 900, col: [0.55, 0.92, 1.0] },
  { at: 4, len: 840, col: [1.0, 0.35, 0.82] },
  { at: 7, len: 780, col: [0.55, 0.92, 1.0] },
  { at: 8, len: 780, col: [1.0, 0.35, 0.82] },
  { at: 9, len: 700, col: [1.0, 0.62, 0.22] },
  { at: 10, len: 700, col: [0.55, 0.92, 1.0] },
  { at: 18, len: 720, col: [1.0, 0.35, 0.82] },
  { at: 19, len: 720, col: [0.55, 0.92, 1.0] },
  { at: 21, len: 720, col: [1.0, 0.62, 0.22] },
  { at: 28, len: 720, col: [0.55, 0.92, 1.0] },
];

const TRAFFIC_VS = /* glsl */`
uniform float uTime;
attribute vec4 aLane;   // R, altitude, signed speed, phase (rad)
attribute vec4 aBody;   // length, width, bob phase, spare
attribute vec2 aCorner; // t: 0 tail .. 1 head ; side: -1 .. +1
attribute vec3 aTail;
attribute vec3 aHead;
uniform vec3 uCam;
varying vec2 vC;
varying vec3 vCol;
void main() {
  float R = aLane.x;
  float th = aLane.w + aLane.z * uTime / R;
  float ang = th - aLane.z * (1.0 - aCorner.x) * aBody.x / R;
  float bob = 0.9 * sin(uTime * 0.23 + aBody.z * 6.2831853);
  vec3 p = vec3(R * cos(ang), aLane.y + bob, R * sin(ang));
  float sgn = aLane.z < 0.0 ? -1.0 : 1.0;
  vec3 axis = sgn * vec3(-sin(ang), 0.0, cos(ang));
  vec3 view = normalize(uCam - p + vec3(0.0, 1e-5, 0.0));
  vec3 side = normalize(cross(axis, view) + vec3(1e-5, 0.0, 0.0));
  vec3 wp = p + side * (aCorner.y * aBody.y * 0.5);
  vC = aCorner;
  vCol = mix(aTail, aHead, smoothstep(0.0, 0.85, aCorner.x));
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;

const TRAFFIC_FS = /* glsl */`
precision highp float;
uniform float uLevel;
varying vec2 vC;
varying vec3 vCol;
void main() {
  float t = vC.x;
  float s = vC.y;
  float across = 1.0 - s * s;
  float along = smoothstep(0.0, 0.16, t) * (1.0 - smoothstep(0.90, 1.0, t)) * (0.22 + 0.78 * t * t);
  float a = across * across * along;
  gl_FragColor = vec4(vCol * (a * uLevel * 1.35), 1.0);
}`;

const BEACON_VS = /* glsl */`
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
  gl_PointSize = clamp(aSize * uFocal / d, 1.5 * uPR, 18.0 * uPR);
  float w = 0.5 + 0.5 * sin(uTime * (1.2 + fract(aPhase) * 1.9) + aPhase * 17.0);
  vBlink = 0.16 + 0.84 * pow(w, 6.0);
  vCol = aColor;
}`;

const BEACON_FS = /* glsl */`
precision highp float;
uniform float uLevel;
varying vec3 vCol;
varying float vBlink;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r2 = dot(p, p);
  if (r2 > 1.0) discard;
  float g = pow(1.0 - r2, 2.6);
  gl_FragColor = vec4(vCol * (g * vBlink * uLevel * 2.2), 1.0);
}`;

const BEAM_VS = /* glsl */`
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
void main() {
  float sw = uTime * 0.16 + aPhase;
  vec3 dir = normalize(aAxis + vec3(sin(sw) * 0.42, 0.0, cos(sw * 0.83 + 1.3) * 0.42));
  vec3 right = normalize(cross(dir, vec3(0.0, 0.0, 1.0)) + vec3(1e-4, 0.0, 0.0));
  vec3 fwd = cross(right, dir);
  float frac = aLocal.y;
  float rad = aLen * 0.105;
  vec3 wp = aOrigin + dir * (frac * aLen) + right * (aLocal.x * rad) + fwd * (aLocal.z * rad);
  vec3 nrm = normalize(right * aLocal.x + fwd * aLocal.z + vec3(1e-5, 0.0, 0.0));
  vec3 view = normalize(cameraPosition - wp + vec3(0.0, 1e-5, 0.0));
  vRim = abs(dot(nrm, view));
  vFrac = frac;
  vCol = aColor;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}`;

const BEAM_FS = /* glsl */`
precision highp float;
uniform float uLevel;
varying vec3 vCol;
varying float vFrac;
varying float vRim;
void main() {
  float along = pow(1.0 - vFrac, 1.7);
  float a = along * (0.22 + 0.78 * vRim);
  gl_FragColor = vec4(vCol * (a * uLevel * 0.55), 1.0);
}`;

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function clamp01(v) {
  return v < 0 ? 0 : v > 1 ? 1 : v;
}

export function createNeonLife(scene, opts = {}) {
  const seed = (opts.seed ?? 0x7E0A11) >>> 0;
  const rnd = mulberry32(seed);
  const maxCars = Math.max(40, Math.min(360, Math.round(260 * (opts.density ?? 0.8))));
  const anchors = Array.isArray(opts.anchors) && opts.anchors.length >= 12
    ? opts.anchors.map(a => [a[0], a[1], a[2]])
    : DEFAULT_ANCHORS;

  const group = new THREE.Group();
  group.name = 'neon-life';
  group.userData.rsbNoMerge = true;

  // ── 1. sky traffic ribbons (one draw) ──────────────────────────────────────
  const carCounts = LANES.map(L => Math.max(4, Math.round(maxCars * L.share)));
  const nCars = carCounts.reduce((a, b) => a + b, 0);
  const vCar = nCars * 4, iCar = nCars * 6;
  const laneAttr = new Float32Array(vCar * 4);
  const bodyAttr = new Float32Array(vCar * 4);
  const cornerAttr = new Float32Array(vCar * 2);
  const tailAttr = new Float32Array(vCar * 3);
  const headAttr = new Float32Array(vCar * 3);
  const idx = new Uint32Array(iCar);
  {
    let v = 0, ii = 0;
    for (let li = 0; li < LANES.length; li++) {
      const L = LANES[li];
      for (let c = 0; c < carCounts[li]; c++) {
        const phase = rnd() * Math.PI * 2;
        const len = 8 + rnd() * 18;
        const width = 1.5 + rnd() * 1.3;
        const bobPh = rnd();
        const signedSpeed = L.speed * L.dir * (0.86 + rnd() * 0.28);
        // one craft in every lane is a slow heavy hauler: longer, brighter
        const heavy = c === 0;
        const len2 = heavy ? len * 1.5 : len;
        const w2 = heavy ? width * 1.35 : width;
        for (let k = 0; k < 4; k++) {
          const t = (k === 1 || k === 3) ? 1 : 0;
          const side = (k >= 2) ? 1 : -1;
          laneAttr.set([L.R, L.y + (heavy ? 6 : 0), signedSpeed, phase], v * 4);
          bodyAttr.set([len2, w2, bobPh, 0], v * 4);
          cornerAttr.set([t, side], v * 2);
          tailAttr.set(L.tail, v * 3);
          headAttr.set(L.head, v * 3);
          v++;
        }
        const b = v - 4;
        idx.set([b, b + 1, b + 2, b + 2, b + 1, b + 3], ii);
        ii += 6;
      }
    }
  }
  const trafficGeo = new THREE.BufferGeometry();
  trafficGeo.setAttribute('aLane', new THREE.BufferAttribute(laneAttr, 4));
  trafficGeo.setAttribute('aBody', new THREE.BufferAttribute(bodyAttr, 4));
  trafficGeo.setAttribute('aCorner', new THREE.BufferAttribute(cornerAttr, 2));
  trafficGeo.setAttribute('aTail', new THREE.BufferAttribute(tailAttr, 3));
  trafficGeo.setAttribute('aHead', new THREE.BufferAttribute(headAttr, 3));
  trafficGeo.setIndex(new THREE.BufferAttribute(idx, 1));
  // `position` is never read by the shader but three's frustum/bounding sphere logic wants it.
  trafficGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(vCar * 3), 3));
  trafficGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 180, 0), 900);
  const trafficMat = new THREE.ShaderMaterial({
    name: 'NeonTraffic',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uCam: { value: new THREE.Vector3(0, 10, 0) },
    },
    vertexShader: TRAFFIC_VS, fragmentShader: TRAFFIC_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
  });
  const traffic = new THREE.Mesh(trafficGeo, trafficMat);
  traffic.name = 'neon-traffic';
  traffic.frustumCulled = false;
  traffic.matrixAutoUpdate = false;
  group.add(traffic);

  // ── 2. beacons (one draw) ──────────────────────────────────────────────────
  const nB = anchors.length;
  const bPos = new Float32Array(nB * 3), bCol = new Float32Array(nB * 3);
  const bPhase = new Float32Array(nB), bSize = new Float32Array(nB);
  const beaconPalette = [[1.0, 0.07, 0.04], [0.05, 0.92, 1.0], [1.0, 0.08, 0.62], [1.0, 0.42, 0.05]];
  for (let i = 0; i < nB; i++) {
    const a = anchors[i];
    bPos.set([a[0], a[1], a[2]], i * 3);
    const col = beaconPalette[i % beaconPalette.length];
    bCol.set(col, i * 3);
    bPhase[i] = (i * 0.6180339) % 1;
    bSize[i] = 5.5 + (i % 3) * 1.6;
  }
  const beaconGeo = new THREE.BufferGeometry();
  beaconGeo.setAttribute('position', new THREE.BufferAttribute(bPos, 3));
  beaconGeo.setAttribute('aColor', new THREE.BufferAttribute(bCol, 3));
  beaconGeo.setAttribute('aPhase', new THREE.BufferAttribute(bPhase, 1));
  beaconGeo.setAttribute('aSize', new THREE.BufferAttribute(bSize, 1));
  beaconGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 400, 0), 1400);
  const beaconMat = new THREE.ShaderMaterial({
    name: 'NeonBeacons',
    uniforms: {
      uTime: { value: 0 }, uLevel: { value: 0 }, uFocal: { value: 700 }, uPR: { value: 1 },
    },
    vertexShader: BEACON_VS, fragmentShader: BEACON_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
  });
  const beacons = new THREE.Points(beaconGeo, beaconMat);
  beacons.name = 'neon-beacons';
  beacons.frustumCulled = false;
  beacons.matrixAutoUpdate = false;
  group.add(beacons);

  // ── 3. searchlight shafts (one draw) ───────────────────────────────────────
  const SEG = 16;
  const nBeams = BEAMS.length;
  const bvCount = nBeams * (SEG + 1) * 2;
  const bOrigin = new Float32Array(bvCount * 3), bAxis = new Float32Array(bvCount * 3);
  const bLocal = new Float32Array(bvCount * 3), bBeamCol = new Float32Array(bvCount * 3);
  const bBeamPhase = new Float32Array(bvCount), bLen = new Float32Array(bvCount);
  const bIdx = new Uint16Array(nBeams * SEG * 6);
  {
    let v = 0, ii = 0;
    for (let bi = 0; bi < nBeams; bi++) {
      const spec = BEAMS[bi];
      const a = anchors[spec.at % nB];
      const phase = (bi * 0.37 + 0.11) % 1;
      for (let s = 0; s <= SEG; s++) {
        const th = (s / SEG) * Math.PI * 2;
        const cx = Math.cos(th), cz = Math.sin(th);
        for (let r = 0; r < 2; r++) {
          const frac = r === 0 ? 0.02 : 1.0;
          bOrigin.set([a[0], a[1], a[2]], v * 3);
          bAxis.set([0.16 * Math.sin(bi * 2.1), 1.0, 0.16 * Math.cos(bi * 1.7)], v * 3);
          bLocal.set([cx, frac, cz], v * 3);
          bBeamCol.set(spec.col, v * 3);
          bBeamPhase[v] = phase;
          bLen[v] = spec.len;
          v++;
        }
        if (s < SEG) {
          const base = bi * (SEG + 1) * 2 + s * 2;
          bIdx.set([base, base + 1, base + 2, base + 2, base + 1, base + 3], ii);
          ii += 6;
        }
      }
    }
  }
  const beamGeo = new THREE.BufferGeometry();
  beamGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(bvCount * 3), 3));
  beamGeo.setAttribute('aOrigin', new THREE.BufferAttribute(bOrigin, 3));
  beamGeo.setAttribute('aAxis', new THREE.BufferAttribute(bAxis, 3));
  beamGeo.setAttribute('aLocal', new THREE.BufferAttribute(bLocal, 3));
  beamGeo.setAttribute('aColor', new THREE.BufferAttribute(bBeamCol, 3));
  beamGeo.setAttribute('aPhase', new THREE.BufferAttribute(bBeamPhase, 1));
  beamGeo.setAttribute('aLen', new THREE.BufferAttribute(bLen, 1));
  beamGeo.setIndex(new THREE.BufferAttribute(bIdx, 1));
  beamGeo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 400, 0), 1600);
  const beamMat = new THREE.ShaderMaterial({
    name: 'NeonSearchlights',
    uniforms: { uTime: { value: 0 }, uLevel: { value: 0 } },
    vertexShader: BEAM_VS, fragmentShader: BEAM_FS,
    transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: true, fog: false,
    side: THREE.DoubleSide,
  });
  const beams = new THREE.Mesh(beamGeo, beamMat);
  beams.name = 'neon-searchlights';
  beams.frustumCulled = false;
  beams.matrixAutoUpdate = false;
  group.add(beams);

  scene.add(group);

  // ── 4. holo pulse targets (materials owned by megacity) ───────────────────
  const holo = [];
  const billSource = Array.isArray(opts.billboards) ? opts.billboards : [];
  for (let i = 0; i < billSource.length; i++) {
    const m = billSource[i];
    if (!m || typeof m.emissiveIntensity !== 'number') continue;
    if (holo.some(h => h.mat === m)) continue;
    holo.push({ mat: m, base: m.emissiveIntensity, phase: (i * 1.37) % 6.283 });
    if (holo.length >= 8) break;
  }

  let pixelRatio = opts.pixelRatio ?? ((typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  let viewH = opts.height ?? ((typeof window !== 'undefined' && window.innerHeight) || 900);
  let clockT = 0, lastElapsed = 0;

  const counts = {
    lanes: LANES.length, cars: nCars, beacons: nB, beams: nBeams,
    draws: 3, tris: nCars * 2 + nBeams * SEG * 2,
  };

  function update(dt, elapsed, camera, state) {
    const step = Number.isFinite(dt) ? Math.max(0, Math.min(0.25, dt)) : 0;
    clockT = Number.isFinite(elapsed) ? elapsed : clockT + step;
    lastElapsed = clockT;
    const hasCam = camera && camera.position && Number.isFinite(camera.position.x);
    if (hasCam) {
      trafficMat.uniforms.uCam.value.copy(camera.position);
      const pm = camera.projectionMatrix && camera.projectionMatrix.elements;
      if (pm) {
        const f = pm[5];
        if (Number.isFinite(f) && f > 0) beaconMat.uniforms.uFocal.value = f * 0.5 * viewH;
      }
    }
    const nf = state && Number.isFinite(state.nightF) ? clamp01(state.nightF) : 0;
    const df = state && Number.isFinite(state.duskF) ? clamp01(state.duskF) : 0;
    const lvl = clamp01(nf + 0.55 * df);
    trafficMat.uniforms.uTime.value = clockT;
    trafficMat.uniforms.uLevel.value = 0.07 + 0.93 * lvl;
    beaconMat.uniforms.uTime.value = clockT;
    beaconMat.uniforms.uLevel.value = 0.12 + 0.88 * lvl;
    beaconMat.uniforms.uPR.value = pixelRatio;
    beamMat.uniforms.uTime.value = clockT;
    beamMat.uniforms.uLevel.value = lvl;
    traffic.visible = true;
    beacons.visible = true;
    beams.visible = lvl > 0.04;
    for (let i = 0; i < holo.length; i++) {
      const h = holo[i];
      const w = Math.sin(clockT * 1.7 + h.phase);
      const flick = Math.sin(clockT * 0.37 + h.phase * 2.3) > 0.985 ? 0.55 : 1.0;
      h.mat.emissiveIntensity = h.base * (0.88 + 0.12 * w) * flick;
    }
  }

  function setQuality(q) {
    // density is baked into the buffers at construction; quality only scales the point/projection
    // uniforms here (a rebuild would need a new createNeonLife).
    if (typeof q === 'number' && Number.isFinite(q)) pixelRatio = Math.max(0.5, Math.min(3, q));
  }

  function setPixelRatio(pr) {
    if (Number.isFinite(pr) && pr > 0) pixelRatio = pr;
  }

  function resize(w, h) {
    if (Number.isFinite(h) && h > 0) viewH = h;
  }

  function dispose() {
    scene.remove(group);
    trafficGeo.dispose(); trafficMat.dispose();
    beaconGeo.dispose(); beaconMat.dispose();
    beamGeo.dispose(); beamMat.dispose();
    for (let i = 0; i < holo.length; i++) holo[i].mat.emissiveIntensity = holo[i].base;
  }

  return { group, update, setQuality, setPixelRatio, resize, dispose, counts, materials: [trafficMat, beaconMat, beamMat], holo };
}

export default createNeonLife;
