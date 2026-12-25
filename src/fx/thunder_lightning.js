import * as THREE from 'three';

// ─────────────────────────────────────────────────────────────────────────────
// thunder_lightning.js — RED STARBASE round 9 ("Rain Night Neon · Sky Show")
// Deterministic thunderstorm lightning for the night sky.
//
// Two draw calls at most, zero textures, zero allocations inside update():
//
//   • bolt — ONE merged additive ribbon mesh carrying 3–5 camera-facing jagged
//            lightning ribbons (main channel + 2–3 forks + an optional sub-fork)
//            rebuilt from a seeded PRNG at every strike. Each ribbon is a
//            midpoint-displaced polyline (32 / 16 / 8 segments); its two vertex
//            columns are expanded toward the camera in the vertex shader with
//            cross(tangent, view), so the lightning always faces the eye, and the
//            fragment shader draws a white-cyan core with a violet halo that
//            fades to zero at the quad edge. Palette: white-cyan → violet.
//            Placement: r 900–1500 m from the camera (in a ±54° cone around the
//            horizontal view direction), heights 250–900 m.
//
//   • glow — fallback low-sky canopy glow: one inward-facing cylinder band
//            (r 1700 m, y 100–1000 m, 64 tris) brightest toward the strike
//            bearing and toward the horizon. It is ONLY drawn when
//            opts.sky.mat.uniforms.uFlash is absent; when the sky v3 dome is
//            wired, thunder writes uFlash instead and this mesh stays hidden.
//
// Flash: double stroke — main flash 0.12 s (τ 0.05 s, 12 ms attack), then a
// second stroke 0.18 s later (amplitude 0.78, τ 0.09 s), exponential decay,
// total ≈0.72 s; always clamped to [0, 1]. The value is written to
// opts.env.flash (when opts.env exists), opts.sky.mat.uniforms.uFlash.value
// (when present) and the returned object's `flash`.
//
// Schedule (deterministic, PRNG seeded, no Math.random / Date):
//   clear night: 12–26 s between strikes; storm (stormF > 0.4): 4–9 s.
//   Only while nightF > 0.25; the output is also gated by
//   smoothstep(0.25, 0.45, nightF) so at nightF ≤ 0.25 flash is exactly 0.
//   A mode switch while armed re-draws the interval in the new cadence.
//
// Contract (same shape as src/fx/neon_weather.js):
//   createThunder(scene, opts) -> { group, update(dt, elapsed, camera, state),
//     setPixelRatio, resize, dispose, counts, flash }
//   plus conveniences: trigger(strength), materials, uniforms.
//   `scene`, `camera`, `state`, `opts.env` and `opts.sky` are all optional.
//   update() reads state.nightF / state.duskF / state.stormF / state.dayF.
//
// Budgets (hard): draws ≤ 2 (bolt + fallback glow), tris ≤ 384
//   (bolt ≤ 5 ribbons × 32 seg × 2 = 320 tris; glow 64 tris), 0 textures.
// ─────────────────────────────────────────────────────────────────────────────

const TAU = Math.PI * 2;
const DEFAULT_SEED = 0x52A3D19E;

// Fixed GPU allocations (independent of runtime).
const MAX_RIBBONS = 5;
const MAX_SEG = 32;
const MAX_PTS = MAX_SEG + 1;
const MAX_VERTS = MAX_RIBBONS * MAX_PTS * 2;   // 330
const MAX_TRIS = MAX_RIBBONS * MAX_SEG * 2;    // 320

// Fallback low-sky canopy glow: inward cylinder band r=1700 m, y=100..1000 m.
const GLOW_RADIUS = 1700;
const GLOW_HEIGHT = 900;
const GLOW_Y = 550;
const GLOW_RADIAL = 32;
const GLOW_TRIS = GLOW_RADIAL * 2;             // 64

// Strike envelope — double stroke.
// Main stroke lasts 0.12 s (exp decay τ = 0.12 / 2.4 = 0.05 s -> 9 % left at 0.12 s),
// second stroke starts 0.18 s after the first (amp 0.78, τ 0.09 s -> 11 % left 0.18 s later).
const T_SECOND = 0.18;
const MAIN_TIME = 0.12;
const MAIN_TAU = MAIN_TIME / 2.4;              // 0.05 s
const SEC_AMP = 0.78;
const SEC_TAU = 0.09;
const ATTACK = 0.012;
const STRIKE_END = 0.72;

// Sky placement (metres).
const R_MIN = 900, R_SPAN = 600;               // 900–1500 m from the camera
const TOP_MIN = 840, TOP_SPAN = 60;            // 840–900 m
const BOT_MIN = 250, BOT_SPAN = 80;            // 250–330 m
const AZ_SPREAD = 0.60;                        // default ±34°; refined from camera projection
const AZ_SPREAD_MIN = 0.25, AZ_SPREAD_MAX = 0.75;
const SEG_MAIN = 32, SEG_FORK = 16, SEG_SUB = 8;

// Schedule.
const CLEAR_MIN = 12, CLEAR_SPAN = 14;         // 12–26 s
const STORM_MIN = 4, STORM_SPAN = 5;           // 4–9 s
const STORM_THRESH = 0.4;
const NIGHT_MIN = 0.25;
const NIGHT_FULL = 0.45;

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function num(v, d) { return typeof v === 'number' && Number.isFinite(v) ? v : d; }
function sstep(a, b, x) {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
}

// Deterministic PRNG (mulberry32). Two independent streams: one for the strike
// schedule, one for the bolt geometry, so a state change that re-draws an
// interval never shifts the shape of the next bolt.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ── shaders (GLSL ES 1.00 only: float literals carry a dot, no int/float
//    mixing, no arrays, no loops; three compiles them through its ES1 path) ──

const BOLT_VS = /* glsl */`
attribute vec3 aTangent;
attribute float aSide;
attribute vec4 aParam;
uniform float uFlash;
uniform float uTime;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  vec3 wp = position;
  vec3 toCam = cameraPosition - wp;
  vec3 side = cross(aTangent, toCam);
  float sl = length(side);
  side = sl > 0.0001 ? side / sl : vec3(1.0, 0.0, 0.0);
  float along = aParam.y;
  float taper = mix(0.62, 1.12, smoothstep(0.0, 0.10, along)) * (1.0 - 0.58 * smoothstep(0.72, 1.0, along));
  float wob = 1.0 + 0.10 * sin(uTime * 73.0 + along * 41.0 + aParam.w * 7.0);
  float w = aParam.x * taper * wob;
  wp += side * (aSide * w);
  vAcross = aSide;
  vAlong = along;
  vBright = aParam.z;
  vKind = aParam.w;
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}
`;

const BOLT_FS = /* glsl */`
precision highp float;
uniform float uFlash;
varying float vAcross;
varying float vAlong;
varying float vBright;
varying float vKind;
void main(){
  if (uFlash <= 0.002) discard;
  float ax = abs(vAcross);
  float core = exp(-ax * ax * 30.0);
  float halo = exp(-ax * ax * 4.5);
  float ends = smoothstep(0.0, 0.035, vAlong) * (1.0 - smoothstep(0.90, 1.0, vAlong));
  vec3 violet = vec3(0.46, 0.22, 1.0);
  vec3 cyan = vec3(0.62, 0.88, 1.0);
  vec3 white = vec3(1.0, 1.0, 1.0);
  vec3 col = mix(violet, cyan, clamp(core * 1.15 + (1.0 - vKind) * 0.20, 0.0, 1.0));
  col = mix(col, white, core * core * 0.75);
  float amp = (core * 1.45 + halo * 0.42) * vBright * ends * uFlash;
  gl_FragColor = vec4(col * amp, 1.0);
}
`;

const GLOW_VS = /* glsl */`
varying vec3 vWorld;
varying float vH;
void main(){
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vH = clamp((position.y - 100.0) / 900.0, 0.0, 1.0);
  gl_Position = projectionMatrix * viewMatrix * wp;
}
`;

const GLOW_FS = /* glsl */`
precision highp float;
uniform float uFlash;
uniform vec2 uAz;
varying vec3 vWorld;
varying float vH;
void main(){
  if (uFlash <= 0.002) discard;
  vec3 d = vWorld - cameraPosition;
  vec2 dir = normalize(d.xz + vec2(0.0001, 0.0));
  float azF = 0.30 + 0.70 * smoothstep(-0.4, 0.95, dot(dir, uAz));
  float band = smoothstep(0.0, 0.10, vH) * (1.0 - smoothstep(0.22, 0.92, vH));
  vec3 col = mix(vec3(0.32, 0.36, 0.85), vec3(0.74, 0.88, 1.0), band);
  float a = band * azF * uFlash * 0.62;
  gl_FragColor = vec4(col * a, 1.0);
}
`;

// ── public factory ──────────────────────────────────────────────────────────

export function createThunder(scene, opts = {}) {
  const seed = (num(opts.seed, DEFAULT_SEED) >>> 0);
  const schedRand = mulberry32((seed ^ 0xA5A5A5A5) >>> 0);
  const strikeRand = mulberry32((seed ^ 0x5A5A5A5A) >>> 0);
  const widthScale = clamp(num(opts.widthScale, 1), 0.25, 2.5);
  const brightScale = clamp(num(opts.brightness, 1), 0.25, 2.5);
  const auto = opts.auto !== false;
  const glowEnabled = opts.glow !== false;

  const group = new THREE.Group();
  group.name = 'thunder-lightning';
  group.userData.rsbNoMerge = true;
  group.matrixAutoUpdate = false;

  // ── bolt: one merged ribbon mesh ──────────────────────────────────────────
  const posArr = new Float32Array(MAX_VERTS * 3);
  const tanArr = new Float32Array(MAX_VERTS * 3);
  const sideArr = new Float32Array(MAX_VERTS);
  const parArr = new Float32Array(MAX_VERTS * 4);
  const idxArr = new Uint16Array(MAX_TRIS * 3);

  const boltGeom = new THREE.BufferGeometry();
  const posAttr = new THREE.BufferAttribute(posArr, 3);
  const tanAttr = new THREE.BufferAttribute(tanArr, 3);
  const sideAttr = new THREE.BufferAttribute(sideArr, 1);
  const parAttr = new THREE.BufferAttribute(parArr, 4);
  const idxAttr = new THREE.BufferAttribute(idxArr, 1);
  posAttr.setUsage(THREE.DynamicDrawUsage);
  tanAttr.setUsage(THREE.DynamicDrawUsage);
  sideAttr.setUsage(THREE.DynamicDrawUsage);
  parAttr.setUsage(THREE.DynamicDrawUsage);
  idxAttr.setUsage(THREE.DynamicDrawUsage);
  boltGeom.setAttribute('position', posAttr);
  boltGeom.setAttribute('aTangent', tanAttr);
  boltGeom.setAttribute('aSide', sideAttr);
  boltGeom.setAttribute('aParam', parAttr);
  boltGeom.setIndex(idxAttr);
  boltGeom.setDrawRange(0, 0);

  const boltUniforms = {
    uFlash: { value: 0 },
    uTime: { value: 0 },
  };
  const boltMat = new THREE.ShaderMaterial({
    uniforms: boltUniforms,
    vertexShader: BOLT_VS,
    fragmentShader: BOLT_FS,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
    side: THREE.DoubleSide,
  });
  const boltMesh = new THREE.Mesh(boltGeom, boltMat);
  boltMesh.name = 'thunder-bolt';
  boltMesh.frustumCulled = false;
  boltMesh.castShadow = false;
  boltMesh.receiveShadow = false;
  boltMesh.matrixAutoUpdate = false;
  boltMesh.visible = false;
  boltMesh.renderOrder = 20;

  // ── fallback low-sky canopy glow (1 draw, hidden when sky uFlash exists) ──
  let glowGeom = null;
  let glowMat = null;
  let glowMesh = null;
  let glowUniforms = null;
  if (glowEnabled) {
    glowGeom = new THREE.CylinderGeometry(GLOW_RADIUS, GLOW_RADIUS, GLOW_HEIGHT, GLOW_RADIAL, 1, true);
    glowGeom.translate(0, GLOW_Y, 0);
    glowUniforms = {
      uFlash: { value: 0 },
      uAz: { value: new THREE.Vector2(0, 1) },
    };
    glowMat = new THREE.ShaderMaterial({
      uniforms: glowUniforms,
      vertexShader: GLOW_VS,
      fragmentShader: GLOW_FS,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
      depthTest: true,
      fog: false,
      side: THREE.BackSide,
    });
    glowMesh = new THREE.Mesh(glowGeom, glowMat);
    glowMesh.name = 'thunder-glow';
    glowMesh.frustumCulled = false;
    glowMesh.castShadow = false;
    glowMesh.receiveShadow = false;
    glowMesh.visible = false;
    glowMesh.renderOrder = 19;
  }

  group.add(boltMesh);
  if (glowMesh) group.add(glowMesh);
  if (scene && typeof scene.add === 'function') scene.add(group);

  // ── state ─────────────────────────────────────────────────────────────────
  const env = opts.env || null;
  let skyFlash = null;
  if (opts.sky && opts.sky.mat && opts.sky.mat.uniforms && opts.sky.mat.uniforms.uFlash) {
    skyFlash = opts.sky.mat.uniforms.uFlash;
  }

  const camPos = new THREE.Vector3(0, 20, 0);
  const _fwd = new THREE.Vector3(0, 0, -1);
  let fwdX = 0;
  let fwdZ = -1;
  let azSpread = AZ_SPREAD;

  let timeAcc = 0;
  let lastT = 0;
  let pixelRatio = (typeof opts.pixelRatio === 'number' && Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0.1)
    ? opts.pixelRatio
    : ((typeof window !== 'undefined' && Number.isFinite(window.devicePixelRatio) && window.devicePixelRatio > 0)
      ? window.devicePixelRatio : 1);
  let viewW = (typeof window !== 'undefined' && window.innerWidth > 0) ? window.innerWidth : 1280;
  let viewH = (typeof window !== 'undefined' && window.innerHeight > 0) ? window.innerHeight : 720;

  let disposed = false;
  let active = false;
  let strikeT = 0;
  let strikeAmp = 1;
  let gateOpen = false;
  let mode = 0;                 // 0 clear night cadence, 1 storm cadence
  let nextAt = 0;

  // Scratch buffers for the polyline builder (never reallocated).
  const scratchA = new Float32Array(MAX_PTS * 3);
  const scratchB = new Float32Array(MAX_PTS * 3);
  const scratchC = new Float32Array(MAX_PTS * 3);

  // Running strike build outputs (avoid object churn).
  let vCount = 0;
  let iCount = 0;
  let segTotal = 0;
  let ribbonCount = 0;

  const counts = {
    ribbons: 0,
    maxRibbons: MAX_RIBBONS,
    verts: 0,
    maxVerts: MAX_VERTS,
    boltTris: 0,
    maxBoltTris: MAX_TRIS,
    glowTris: glowEnabled ? GLOW_TRIS : 0,
    tris: 0,
    maxTris: MAX_TRIS + (glowEnabled ? GLOW_TRIS : 0),
    draws: 1 + (glowEnabled ? 1 : 0),
    activeDraws: 0,
    maxDraws: 1 + (glowEnabled ? 1 : 0),
    strikes: 0,
    flash: 0,
    nightF: 0,
    stormF: 0,
    schedule: 0,
    nextIn: 0,
    skyFlash: 0,
    glow: glowEnabled ? 1 : 0,
    lastRadius: 0,
    lastTopY: 0,
    lastBottomY: 0,
    lastAzimuth: 0,
  };

  // ── build helpers (closure scope: no per-call allocations) ────────────────

  // Midpoint-displacement polyline into `out` (n is a power of two, n+1 points).
  function genPolyline(out, n, ax, ay, az, bx, by, bz, amp) {
    out[0] = ax; out[1] = ay; out[2] = az;
    const e = n * 3;
    out[e] = bx; out[e + 1] = by; out[e + 2] = bz;
    const ux = bx - ax;
    const uz = bz - az;
    let ul = Math.sqrt(ux * ux + uz * uz);
    if (ul < 0.001) ul = 1;
    const perpX = -uz / ul;
    const perpZ = ux / ul;
    let step = n;
    let a = amp;
    while (step > 1) {
      const half = step >> 1;
      for (let i = half; i < n; i += step) {
        const l = (i - half) * 3;
        const r = (i + half) * 3;
        const m = i * 3;
        const d1 = (strikeRand() * 2 - 1) * a;
        const d2 = (strikeRand() * 2 - 1) * a * 0.28;
        out[m] = (out[l] + out[r]) * 0.5 + perpX * d1;
        out[m + 1] = (out[l + 1] + out[r + 1]) * 0.5 + d2;
        out[m + 2] = (out[l + 2] + out[r + 2]) * 0.5 + perpZ * d1;
      }
      step = half;
      a *= 0.56;
    }
  }

  // Emit one ribbon (2 vertex columns + quad strip indices) from a polyline.
  function emitRibbon(out, n, width, bright, kind) {
    const base = vCount;
    for (let i = 0; i <= n; i++) {
      const o = i * 3;
      const x = out[o];
      const y = out[o + 1];
      const z = out[o + 2];
      const i0 = i > 0 ? i - 1 : i;
      const i1 = i < n ? i + 1 : i;
      let tx = out[i1 * 3] - out[i0 * 3];
      let ty = out[i1 * 3 + 1] - out[i0 * 3 + 1];
      let tz = out[i1 * 3 + 2] - out[i0 * 3 + 2];
      const tl = Math.sqrt(tx * tx + ty * ty + tz * tz);
      if (tl > 0.000001) { tx /= tl; ty /= tl; tz /= tl; } else { tx = 0; ty = -1; tz = 0; }
      const along = i / n;
      for (let s = 0; s < 2; s++) {
        const vi = vCount++;
        const v3 = vi * 3;
        const v4 = vi * 4;
        posArr[v3] = x; posArr[v3 + 1] = y; posArr[v3 + 2] = z;
        tanArr[v3] = tx; tanArr[v3 + 1] = ty; tanArr[v3 + 2] = tz;
        sideArr[vi] = s === 0 ? -1 : 1;
        parArr[v4] = width;
        parArr[v4 + 1] = along;
        parArr[v4 + 2] = bright;
        parArr[v4 + 3] = kind;
      }
    }
    for (let i = 0; i < n; i++) {
      const a = base + i * 2;
      const b = a + 1;
      const c = a + 2;
      const d = a + 3;
      idxArr[iCount++] = a;
      idxArr[iCount++] = c;
      idxArr[iCount++] = b;
      idxArr[iCount++] = b;
      idxArr[iCount++] = c;
      idxArr[iCount++] = d;
    }
    segTotal += n;
    ribbonCount++;
  }

  function drawInterval(m) {
    return m === 1 ? STORM_MIN + schedRand() * STORM_SPAN : CLEAR_MIN + schedRand() * CLEAR_SPAN;
  }

  // Rebuild the bolt geometry from the seeded PRNG and arm the flash.
  function startStrike(amp) {
    const camX = camPos.x;
    const camZ = camPos.z;
    const bearing = Math.atan2(fwdZ, fwdX) + (strikeRand() * 2 - 1) * azSpread;
    const r = R_MIN + strikeRand() * R_SPAN;
    const cb = Math.cos(bearing);
    const sb = Math.sin(bearing);
    const topX = camX + cb * r;
    const topZ = camZ + sb * r;
    const topY = TOP_MIN + strikeRand() * TOP_SPAN;
    const botY = BOT_MIN + strikeRand() * BOT_SPAN;
    const drift = 0.085 * r;
    const botX = topX + (strikeRand() * 2 - 1) * drift;
    const botZ = topZ + (strikeRand() * 2 - 1) * drift;

    vCount = 0;
    iCount = 0;
    segTotal = 0;
    ribbonCount = 0;

    // Main channel.
    genPolyline(scratchA, SEG_MAIN, topX, topY, topZ, botX, botY, botZ, r * 0.052);
    const mainW = r * (0.011 + strikeRand() * 0.005) * widthScale;
    emitRibbon(scratchA, SEG_MAIN, mainW, brightScale, 0);

    // Shared chord perpendicular for fork fallbacks.
    const cux = botX - topX;
    const cuz = botZ - topZ;
    let cul = Math.sqrt(cux * cux + cuz * cuz);
    if (cul < 0.001) cul = 1;
    const cpx = -cuz / cul;
    const cpz = cux / cul;

    const forkCount = 2 + (strikeRand() < 0.55 ? 1 : 0);             // 2 or 3 forks
    const subCount = strikeRand() < 0.40 ? 1 : 0;                   // total 3..5 ribbons
    const subFork = subCount > 0 ? Math.floor(strikeRand() * forkCount) : -1;
    const spanY = topY - botY;

    for (let f = 0; f < forkCount; f++) {
      let ai = Math.floor((0.12 + f * 0.15 + strikeRand() * 0.12) * SEG_MAIN);
      if (ai < 2) ai = 2;
      if (ai > SEG_MAIN - 3) ai = SEG_MAIN - 3;
      const ax = scratchA[ai * 3];
      const ay = scratchA[ai * 3 + 1];
      const az = scratchA[ai * 3 + 2];
      // Local horizontal tangent of the main channel at the attachment.
      let hx = scratchA[(ai + 1) * 3] - scratchA[(ai - 1) * 3];
      let hz = scratchA[(ai + 1) * 3 + 2] - scratchA[(ai - 1) * 3 + 2];
      const hl0 = Math.sqrt(hx * hx + hz * hz);
      if (hl0 > 0.0001) { hx /= hl0; hz /= hl0; } else { hx = cpx; hz = cpz; }
      const ang = (strikeRand() < 0.5 ? -1 : 1) * (0.50 + strikeRand() * 0.75);
      const ca = Math.cos(ang);
      const sa = Math.sin(ang);
      const fdx = hx * ca - hz * sa;
      const fdz = hx * sa + hz * ca;
      const len = (0.30 + strikeRand() * 0.32) * spanY;
      const reach = len * (0.35 + strikeRand() * 0.45);
      let ey = ay - len;
      if (ey < 250) ey = 250;
      if (ey > ay - 60) ey = ay - 60;
      const ex = ax + fdx * reach;
      const ez = az + fdz * reach;
      genPolyline(scratchB, SEG_FORK, ax, ay, az, ex, ey, ez, len * 0.07);
      const fw = r * (0.006 + strikeRand() * 0.003) * widthScale;
      const fb = (0.62 + strikeRand() * 0.20) * brightScale;
      emitRibbon(scratchB, SEG_FORK, fw, fb, 0.7);

      if (f === subFork) {
        let si = 3 + Math.floor(strikeRand() * 5);
        if (si > SEG_FORK - 2) si = SEG_FORK - 2;
        const sx = scratchB[si * 3];
        const sy = scratchB[si * 3 + 1];
        const sz = scratchB[si * 3 + 2];
        let gx = scratchB[(si + 1) * 3] - scratchB[(si - 1) * 3];
        let gz = scratchB[(si + 1) * 3 + 2] - scratchB[(si - 1) * 3 + 2];
        const gl0 = Math.sqrt(gx * gx + gz * gz);
        if (gl0 > 0.0001) { gx /= gl0; gz /= gl0; } else { gx = fdx; gz = fdz; }
        const ang2 = (strikeRand() < 0.5 ? -1 : 1) * (0.55 + strikeRand() * 0.60);
        const c2 = Math.cos(ang2);
        const s2 = Math.sin(ang2);
        const gdx = gx * c2 - gz * s2;
        const gdz = gx * s2 + gz * c2;
        const slen = len * 0.45;
        const sreach = slen * 0.45;
        let sey = sy - slen;
        if (sey < 250) sey = 250;
        if (sey > sy - 30) sey = sy - 30;
        genPolyline(scratchC, SEG_SUB, sx, sy, sz, sx + gdx * sreach, sey, sz + gdz * sreach, slen * 0.07);
        const sw = r * (0.0045 + strikeRand() * 0.002) * widthScale;
        const sb2 = (0.50 + strikeRand() * 0.15) * brightScale;
        emitRibbon(scratchC, SEG_SUB, sw, sb2, 1.0);
      }
    }

    posAttr.needsUpdate = true;
    tanAttr.needsUpdate = true;
    sideAttr.needsUpdate = true;
    parAttr.needsUpdate = true;
    idxAttr.needsUpdate = true;
    boltGeom.setDrawRange(0, iCount);

    strikeT = lastT;
    strikeAmp = amp;
    active = amp > 0;

    counts.ribbons = ribbonCount;
    counts.verts = vCount;
    counts.boltTris = segTotal * 2;
    counts.strikes += 1;
    counts.lastRadius = r;
    counts.lastTopY = topY;
    counts.lastBottomY = botY;
    counts.lastAzimuth = bearing;

    if (glowUniforms) glowUniforms.uAz.value.set(cb, sb);
  }

  function envelope(age) {
    if (age < 0) return 0;
    if (age < T_SECOND) {
      const a = age < ATTACK ? age / ATTACK : 1;
      return a * Math.exp(-age / MAIN_TAU);
    }
    return SEC_AMP * Math.exp(-(age - T_SECOND) / SEC_TAU);
  }

  // ── public methods ────────────────────────────────────────────────────────

  function trigger(strength) {
    if (disposed) return false;
    const amp = clamp01(num(strength, 1));
    startStrike(amp);
    nextAt = lastT + drawInterval(mode);
    return true;
  }

  function setPixelRatio(pr) {
    if (typeof pr === 'number' && Number.isFinite(pr) && pr > 0.1) pixelRatio = pr;
    return pixelRatio;
  }

  function resize(w, h) {
    if (typeof w === 'number' && Number.isFinite(w) && w > 0) viewW = w;
    if (typeof h === 'number' && Number.isFinite(h) && h > 0) viewH = h;
    return [viewW, viewH];
  }

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const dtc = Number.isFinite(dt) ? clamp(dt, 0, 0.25) : 0;
    let t;
    if (Number.isFinite(elapsed)) { t = elapsed; timeAcc = elapsed; }
    else { timeAcc += dtc; t = timeAcc; }

    if (t < lastT - 0.000001) {       // clock reset (elapsed rewound)
      active = false;
      gateOpen = false;
      nextAt = t;
    }
    lastT = t;

    // Camera is optional: keep the last eye so uniforms stay finite.
    if (camera && camera.position) {
      const cx = camera.position.x;
      const cy = camera.position.y;
      const cz = camera.position.z;
      if (Number.isFinite(cx) && Number.isFinite(cy) && Number.isFinite(cz)) {
        camPos.set(cx, cy, cz);
      }
      if (camera.matrixWorld && camera.matrixWorld.elements) {
        const e = camera.matrixWorld.elements;
        const gx = -e[8];
        const gz = -e[10];
        const gl = Math.sqrt(gx * gx + gz * gz);
        if (gl > 0.0001 && Number.isFinite(gl)) {
          fwdX = gx / gl;
          fwdZ = gz / gl;
        }
      } else if (typeof camera.getWorldDirection === 'function') {
        camera.getWorldDirection(_fwd);
        const gl = Math.sqrt(_fwd.x * _fwd.x + _fwd.z * _fwd.z);
        if (gl > 0.0001 && Number.isFinite(gl)) {
          fwdX = _fwd.x / gl;
          fwdZ = _fwd.z / gl;
        }
      }
      // Keep the strike inside the central ~72 % of the camera's horizontal
      // FOV (three projection: elements[0] = 1 / (aspect * tan(vfov/2))).
      if (camera.projectionMatrix && camera.projectionMatrix.elements) {
        const p0 = camera.projectionMatrix.elements[0];
        if (Number.isFinite(p0) && p0 > 0.05) {
          const sp = Math.atan((1 / p0) * 0.72);
          if (Number.isFinite(sp)) azSpread = clamp(sp, AZ_SPREAD_MIN, AZ_SPREAD_MAX);
        }
      }
    }

    let night = 0;
    let storm = 0;
    if (state) {
      night = clamp01(num(state.nightF, 0));
      storm = clamp01(num(state.stormF, 0));
    }

    const stormMode = storm > STORM_THRESH ? 1 : 0;
    const open = auto && night > NIGHT_MIN;

    if (mode !== stormMode) {
      mode = stormMode;
      if (open) nextAt = t + drawInterval(mode);
    }
    if (open && !gateOpen) {
      nextAt = t + drawInterval(mode);
    }
    gateOpen = open;

    if (open && t >= nextAt) {
      startStrike(1);
      nextAt = t + drawInterval(mode);
    }

    let f = 0;
    if (active) {
      const age = t - strikeT;
      if (age < 0 || age > STRIKE_END) active = false;
      else f = envelope(age) * strikeAmp;
    }
    const gate = sstep(NIGHT_MIN, NIGHT_FULL, night);
    f = clamp01(f * gate);

    api.flash = f;

    // Optional sky uniform: detect lazily so a sky object wired after
    // construction still takes over from the fallback glow.
    if (!skyFlash && opts.sky && opts.sky.mat && opts.sky.mat.uniforms && opts.sky.mat.uniforms.uFlash) {
      skyFlash = opts.sky.mat.uniforms.uFlash;
    }
    if (skyFlash) skyFlash.value = f;
    if (env) env.flash = f;

    boltUniforms.uFlash.value = f;
    boltUniforms.uTime.value = t;

    const boltOn = f > 0.002;
    boltMesh.visible = boltOn;
    const glowOn = !!glowMesh && !skyFlash && f > 0.002;
    if (glowMesh) glowMesh.visible = glowOn;
    if (glowOn) {
      glowMesh.position.set(camPos.x, 0, camPos.z);
      glowUniforms.uFlash.value = f;
    }

    counts.flash = f;
    counts.nightF = night;
    counts.stormF = storm;
    counts.schedule = mode;
    counts.nextIn = open ? Math.max(0, nextAt - t) : 0;
    counts.skyFlash = skyFlash ? 1 : 0;
    counts.glow = (glowEnabled && !skyFlash) ? 1 : 0;
    counts.activeDraws = (boltOn ? 1 : 0) + (glowOn ? 1 : 0);
    counts.tris = (boltOn ? counts.boltTris : 0) + (glowOn ? GLOW_TRIS : 0);
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    active = false;
    api.flash = 0;
    counts.flash = 0;
    counts.activeDraws = 0;
    counts.tris = 0;
    if (skyFlash) skyFlash.value = 0;
    if (env) env.flash = 0;
    boltUniforms.uFlash.value = 0;
    if (glowUniforms) glowUniforms.uFlash.value = 0;
    boltMesh.visible = false;
    if (glowMesh) glowMesh.visible = false;
    if (group.parent) group.parent.remove(group);
    boltGeom.dispose();
    boltMat.dispose();
    if (glowGeom) glowGeom.dispose();
    if (glowMat) glowMat.dispose();
    group.clear();
  }

  const api = {
    group,
    update,
    setPixelRatio,
    resize,
    dispose,
    trigger,
    counts,
    flash: 0,
    materials: { bolt: boltMat, glow: glowMat },
    uniforms: { bolt: boltUniforms, glow: glowUniforms },
    config: {
      seed,
      maxRibbons: MAX_RIBBONS,
      maxSeg: MAX_SEG,
      glowRadius: GLOW_RADIUS,
      glowHeight: GLOW_HEIGHT,
      clearInterval: [CLEAR_MIN, CLEAR_MIN + CLEAR_SPAN],
      stormInterval: [STORM_MIN, STORM_MIN + STORM_SPAN],
      stormThreshold: STORM_THRESH,
      nightMin: NIGHT_MIN,
      strikeSeconds: STRIKE_END,
      mainTime: MAIN_TIME,
      secondAt: T_SECOND,
      secondAmp: SEC_AMP,
    },
  };

  return api;
}

export default createThunder;
