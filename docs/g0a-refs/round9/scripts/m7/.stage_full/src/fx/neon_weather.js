import * as THREE from 'three';

// ─────────────────────────────────────────────────────────────────────────────
// neon_weather.js — RED STARBASE round 7 ("Neon Afterglow"): the weather that lives
// in the neon.
//
// One camera-centred atmosphere module, three effects, three draw calls:
//   • rain   — an InstancedMesh of up to 2 400 thin camera-facing ribbons wrapped
//              in an r=90 m × h=110 m cylinder around the camera. Every drop's
//              fall, wind drift and wrap is evaluated in the vertex shader from
//              uTime, so update() writes uniforms only and never touches a buffer.
//   • embers — up to 520 additive Points drifting upward and curling inside an
//              r=48 m column: warm amber/orange, some magenta, a few cyan motes.
//   • mist   — up to three stacked additive floor-hugging glow sheets
//              (y = 1.4 / 3.4 / 5.8 m) with drifting value-noise wisps, anchored
//              in world space so the sheets can follow the camera without the
//              fog sliding under it.
//
// Visibility is driven by env.state: rain follows nightF/duskF and drops to
// 40 % in a storm; embers are a night effect with a faint daylight floor; mist
// fades out once the camera climbs above the low fog deck.  update() performs
// zero allocations, tolerates camera === null (the last known eye is kept) and
// dispose() releases every GPU resource.
//
// Budgets (hard, independent of quality):
//   rain   1 draw  ≤ 4 800 tris  (2 400 instanced quads × 2 tris)
//   embers 1 draw  ≤   520 points (0 tris)
//   mist   1 draw  ≤     6 tris  (2–3 quads, one merged mesh)
//   total  ≤ 3 draws, ≤ 4 806 tris, 0 textures, 0 bytes of texture memory.
// ─────────────────────────────────────────────────────────────────────────────

const TAU = Math.PI * 2;
const DEG = Math.PI / 180;

// Fixed GPU allocations. Quality only changes how much of the allocation is drawn.
const MAX_RAIN = 2400;
const MAX_EMBERS = 520;
const RAIN_RADIUS = 90;            // m — looping cylinder around the camera
const RAIN_HEIGHT = 110;           // m
const EMBER_RADIUS = 48;           // m — inside the 40–70 m envelope
const EMBER_HEIGHT = 26;           // m
const MIST_SIZE = 164;             // m — edge length of each floor sheet
const MIST_Y = [1.4, 3.4, 5.8];    // m — inside the 1–7 m band
const MIST_TINT = [0.16, 0.80, 0.46]; // cyan-blue / magenta-violet / violet-amber
const MIST_PHASE = [0.13, 0.57, 0.91];
const BASE_WIND = 0.62;            // rad — prevailing heading the rain leans along
const DEFAULT_SEED = 0x20770414;

// std / hi / ultra densities from the work package. A bare number is used as-is.
const DENSITY = { low: 0.4, std: 0.55, medium: 0.55, hi: 0.8, high: 0.8, ultra: 1.0 };

function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function clamp01(v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
function num(v, d) { return typeof v === 'number' && Number.isFinite(v) ? v : d; }
function sstep(a, b, x) {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
}

// Deterministic PRNG (mulberry32). Every buffer below is a pure function of the
// seed, so two builds with the same opts produce byte-identical attribute data.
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

function resolveDensity(q, fallback) {
  if (typeof q === 'number' && Number.isFinite(q)) return clamp(q, 0.25, 1);
  if (typeof q === 'string') {
    const d = DENSITY[q.toLowerCase()];
    if (Number.isFinite(d)) return d;
    return fallback;
  }
  if (q && typeof q === 'object') {
    if (typeof q.density === 'number' && Number.isFinite(q.density)) return clamp(q.density, 0.25, 1);
    if (typeof q.quality === 'string') return resolveDensity(q.quality, fallback);
  }
  return fallback;
}

// ── shaders (GLSL ES 1.00 only: float literals carry a dot, no int/float mixing,
//    no arrays, no loops; three compiles them on WebGL2 through its ES1 wrapper) ──

const RAIN_VS = `
uniform float uTime, uLevel, uFocal, uPR, uRadius, uHeight;
uniform vec3 uCamPos;
uniform vec2 uWind;
attribute vec3 aVel;
attribute vec4 aParams;
varying float vFade;
varying float vAlong;
varying float vSide;
varying float vBright;
void main(){
  vec3 base = instanceMatrix[3].xyz;
  vec3 vel = aVel + vec3(uWind.x, 0.0, uWind.y);
  float span = uRadius * 2.0;
  float dx = mod(base.x + vel.x * uTime - uCamPos.x + uRadius, span) - uRadius;
  float dz = mod(base.z + vel.z * uTime - uCamPos.z + uRadius, span) - uRadius;
  float r2 = dx * dx + dz * dz;
  float rad = sqrt(r2);
  float edge = 1.0 - smoothstep(uRadius * 0.76, uRadius * 0.99, rad);
  float yy = mod(base.y + vel.y * uTime, uHeight);
  float yFade = smoothstep(0.0, 4.0, yy) * (1.0 - smoothstep(uHeight - 9.0, uHeight, yy));
  vec3 wp = vec3(uCamPos.x + dx, uCamPos.y + yy - uHeight * 0.12, uCamPos.z + dz);
  vec4 mv = viewMatrix * vec4(wp, 1.0);
  float dist = max(-mv.z, 0.15);
  vec3 vdir = normalize(mat3(viewMatrix) * vel);
  vec3 toCam = normalize(-mv.xyz);
  vec3 side = cross(vdir, toCam);
  float sl = length(side);
  side = sl > 0.0001 ? side / sl : vec3(1.0, 0.0, 0.0);
  float minW = dist * (1.15 / max(uFocal * uPR, 1.0));
  float wdt = max(aParams.y, minW);
  vec3 posV = mv.xyz + vdir * ((position.y - 0.5) * aParams.x) + side * (position.x * wdt * 0.5);
  float nearF = smoothstep(0.7, 2.4, dist);
  float farF = 1.0 - smoothstep(uRadius * 0.80, uRadius * 0.99, dist);
  float fade = edge * yFade * nearF * farF * (1.0 - step(uRadius * uRadius, r2));
  vFade = fade * uLevel;
  vAlong = position.y;
  vSide = abs(position.x);
  vBright = aParams.z * (0.8 + 0.2 * aParams.w);
  if (vFade <= 0.0005) {
    gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
  } else {
    gl_Position = projectionMatrix * vec4(posV, 1.0);
  }
}
`;

const RAIN_FS = `
precision highp float;
uniform float uNight, uDusk, uStorm, uDay;
uniform vec3 uColHead, uColTail, uColWarm;
varying float vFade;
varying float vAlong;
varying float vSide;
varying float vBright;
void main(){
  if (vFade <= 0.001) discard;
  float core = 1.0 - smoothstep(0.20, 1.0, vSide);
  float ends = smoothstep(0.0, 0.14, vAlong) * (1.0 - smoothstep(0.84, 1.0, vAlong));
  float taper = mix(0.14, 1.0, vAlong);
  vec3 col = mix(uColTail, uColHead, smoothstep(0.0, 0.8, vAlong));
  col = mix(col, col * vec3(0.86, 0.97, 1.12), uNight);
  col = mix(col, vec3(1.0, 0.56, 0.42), uDusk * 0.22);
  col = mix(col, uColWarm, uStorm * 0.55);
  float a = vFade * vBright * core * ends * taper * (0.62 - 0.16 * uStorm) * (1.0 - 0.20 * uDay);
  gl_FragColor = vec4(col * a, 1.0);
}
`;

const EMBER_VS = `
uniform float uTime, uLevel, uFocal, uPR, uRadius, uHeight;
uniform vec3 uCamPos;
attribute vec3 aColor;
attribute vec4 aParams;
varying vec3 vColor;
varying float vAlpha;
void main(){
  float t = uTime;
  float ph = aParams.y * 6.2831853;
  float cx = sin(t * 0.41 + ph) * 2.1 + sin(t * 0.93 + ph * 2.3) * 0.85;
  float cz = cos(t * 0.37 + ph * 1.7) * 2.1 + cos(t * 0.81 + ph * 3.1) * 0.85;
  float span = uRadius * 2.0;
  float dx = mod(position.x + cx - uCamPos.x + uRadius, span) - uRadius;
  float dz = mod(position.z + cz - uCamPos.z + uRadius, span) - uRadius;
  float rr = sqrt(dx * dx + dz * dz);
  float edge = 1.0 - smoothstep(uRadius * 0.68, uRadius * 0.97, rr);
  float yy = mod(position.y + aParams.z * t, uHeight);
  float yFade = smoothstep(0.0, 3.0, yy) * (1.0 - smoothstep(uHeight - 4.0, uHeight, yy));
  vec3 wp = vec3(uCamPos.x + dx, uCamPos.y + yy - 9.0, uCamPos.z + dz);
  vec4 mv = modelViewMatrix * vec4(wp, 1.0);
  float dist = max(-mv.z, 0.25);
  gl_PointSize = clamp(aParams.x * (uFocal / dist) * uPR, 1.0, 48.0 * uPR);
  float tw = 0.55 + 0.45 * sin(t * aParams.w + ph * 5.0);
  float nearF = smoothstep(1.0, 3.2, dist);
  float farF = 1.0 - smoothstep(uRadius * 0.68, uRadius * 0.97, dist);
  vAlpha = edge * yFade * nearF * farF * tw * uLevel;
  vColor = aColor;
  gl_Position = projectionMatrix * mv;
  if (vAlpha <= 0.0005) gl_Position = vec4(2.0, 2.0, 2.0, 1.0);
}
`;

const EMBER_FS = `
precision highp float;
uniform float uNight, uDusk, uStorm, uDay;
varying vec3 vColor;
varying float vAlpha;
void main(){
  vec2 p = gl_PointCoord - 0.5;
  float d = length(p) * 2.0;
  if (d > 1.0 || vAlpha <= 0.0005) discard;
  float halo = 1.0 - d;
  halo = halo * halo;
  float core = 1.0 - smoothstep(0.0, 0.42, d);
  vec3 c = vColor;
  c = mix(c, vec3(1.0, 0.30, 0.08), uDusk * 0.35);
  c = mix(c, vec3(0.62, 0.60, 0.58), uDay * 0.75);
  c = mix(c, c * vec3(1.05, 0.86, 0.72), uStorm * 0.5);
  c *= mix(0.78, 1.0, uNight);
  float a = (halo * 0.62 + core * 0.5) * vAlpha;
  gl_FragColor = vec4(c * a, 1.0);
}
`;

const MIST_VS = `
uniform float uTime;
uniform vec3 uCamPos;
attribute vec2 aMist;
varying vec2 vWorld;
varying vec2 vLocal;
varying vec2 vMist;
void main(){
  vLocal = position.xz;
  vWorld = position.xz + uCamPos.xz;
  vMist = aMist;
  float bob = 0.22 * sin(uTime * 0.21 + aMist.y * 6.2831853);
  vec3 wp = vec3(uCamPos.x + position.x, position.y + bob, uCamPos.z + position.z);
  gl_Position = projectionMatrix * viewMatrix * vec4(wp, 1.0);
}
`;

const MIST_FS = `
precision highp float;
uniform float uTime, uLevel, uStorm, uNight, uDusk, uDay;
uniform vec3 uColA, uColB, uColWarm;
varying vec2 vWorld;
varying vec2 vLocal;
varying vec2 vMist;
float hash21(vec2 p){
  p = fract(p * vec2(127.1, 311.7));
  p += dot(p, p + 34.23);
  return fract(p.x * p.y);
}
float vnoise(vec2 p){
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
void main(){
  if (uLevel <= 0.001) discard;
  float r = length(vLocal);
  float edge = 1.0 - smoothstep(46.0, 80.0, r);
  if (edge <= 0.001) discard;
  vec2 q = vWorld * 0.031;
  float t = uTime * 0.055;
  float n = vnoise(q + vec2(t, t * 0.63) + vMist.y * 17.0) * 0.62
          + vnoise(q * 2.17 - vec2(t * 1.3, t * 0.8) + 11.3) * 0.38;
  float wisp = smoothstep(0.40, 0.78, n);
  float breathe = 0.55 + 0.45 * sin(uTime * 0.23 + vMist.y * 6.2831853);
  float a = edge * wisp * breathe;
  vec3 col = mix(uColA, uColB, smoothstep(0.15, 0.85, vMist.x));
  col = mix(col, col * vec3(0.82, 0.94, 1.12), uNight);
  col = mix(col, vec3(0.86, 0.36, 0.44), uDusk * 0.32);
  col = mix(col, col * vec3(0.72, 0.70, 0.68), uDay);
  col = mix(col, uColWarm, uStorm * 0.6);
  gl_FragColor = vec4(col * (a * uLevel * 0.36), 1.0);
}
`;

// ── builders ────────────────────────────────────────────────────────────────

function sharedUniforms() {
  return {
    uTime: { value: 0 },
    uCamPos: { value: new THREE.Vector3(0, 8, 0) },
    uNight: { value: 0 },
    uDusk: { value: 0 },
    uStorm: { value: 0 },
    uDay: { value: 0 },
    uLevel: { value: 0 },
  };
}

function transparentMaterial(params) {
  return new THREE.ShaderMaterial({
    ...params,
    transparent: true,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    depthTest: true,
    fog: false,
    side: THREE.DoubleSide,
  });
}

function buildRain(rand) {
  const geom = new THREE.BufferGeometry();
  // Unit ribbon: x ∈ [-1, 1] across the drop, y ∈ [0, 1] from tail to head.
  geom.setAttribute('position', new THREE.BufferAttribute(
    new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3));
  geom.setIndex([0, 1, 2, 0, 2, 3]);

  const vel = new Float32Array(MAX_RAIN * 3);
  const par = new Float32Array(MAX_RAIN * 4);
  const mat = transparentMaterial({
    uniforms: {
      ...sharedUniforms(),
      uWind: { value: new THREE.Vector2(0, 0) },
      uFocal: { value: 900 },
      uPR: { value: 1 },
      uRadius: { value: RAIN_RADIUS },
      uHeight: { value: RAIN_HEIGHT },
      uColHead: { value: new THREE.Color(0.66, 0.90, 1.0) },
      uColTail: { value: new THREE.Color(0.10, 0.32, 0.62) },
      uColWarm: { value: new THREE.Color(0.80, 0.55, 0.34) },
    },
    vertexShader: RAIN_VS,
    fragmentShader: RAIN_FS,
  });

  const mesh = new THREE.InstancedMesh(geom, mat, MAX_RAIN);
  mesh.name = 'neon-rain';
  mesh.frustumCulled = false;
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  mesh.matrixAutoUpdate = false;

  const mArr = mesh.instanceMatrix.array;
  for (let i = 0; i < MAX_RAIN; i++) {
    // Uniform disc in the looping cylinder; y is the phase of the fall.
    const rr = RAIN_RADIUS * Math.sqrt(rand());
    const th = rand() * TAU;
    const x0 = rr * Math.cos(th);
    const z0 = rr * Math.sin(th);
    const y0 = rand() * RAIN_HEIGHT;
    // 8–14° from vertical at rest; the storm bias adds at most ~3.5° (≤ 18° total).
    const lean = (8 + rand() * 6) * DEG;
    const fall = 26 + rand() * 14;                 // 26–40 m/s downward
    const hs = Math.tan(lean) * fall;
    const heading = BASE_WIND + (rand() - 0.5) * 0.56;
    const o3 = i * 3;
    vel[o3] = Math.cos(heading) * hs;
    vel[o3 + 1] = -fall;
    vel[o3 + 2] = Math.sin(heading) * hs;
    const o4 = i * 4;
    par[o4] = 0.6 + rand() * 1.0;                  // streak length 0.6–1.6 m
    par[o4 + 1] = 0.012 + rand() * 0.016;          // ribbon width (m), widened to ≥1.15 px in VS
    par[o4 + 2] = 0.45 + rand() * 0.55;            // brightness
    par[o4 + 3] = rand();                          // seed
    // Per-instance base position lives in the instance matrix translation column.
    const o16 = i * 16;
    mArr[o16] = 1; mArr[o16 + 5] = 1; mArr[o16 + 10] = 1; mArr[o16 + 15] = 1;
    mArr[o16 + 12] = x0; mArr[o16 + 13] = y0; mArr[o16 + 14] = z0;
  }
  geom.setAttribute('aVel', new THREE.InstancedBufferAttribute(vel, 3));
  geom.setAttribute('aParams', new THREE.InstancedBufferAttribute(par, 4));
  mesh.instanceMatrix.setUsage(THREE.StaticDrawUsage);
  mesh.instanceMatrix.needsUpdate = true;
  return { mesh, geom, mat };
}

function buildEmbers(rand) {
  const pos = new Float32Array(MAX_EMBERS * 3);
  const col = new Float32Array(MAX_EMBERS * 3);
  const par = new Float32Array(MAX_EMBERS * 4);
  for (let i = 0; i < MAX_EMBERS; i++) {
    const rr = EMBER_RADIUS * Math.sqrt(rand());
    const th = rand() * TAU;
    pos[i * 3] = rr * Math.cos(th);
    pos[i * 3 + 1] = rand() * EMBER_HEIGHT;
    pos[i * 3 + 2] = rr * Math.sin(th);
    const pick = rand();
    let cr; let cg; let cb;
    if (pick < 0.44) { cr = 1.0; cg = 0.46; cb = 0.12; }        // amber
    else if (pick < 0.66) { cr = 1.0; cg = 0.25; cb = 0.06; }   // ember orange-red
    else if (pick < 0.88) { cr = 1.0; cg = 0.13; cb = 0.52; }   // magenta
    else { cr = 0.14; cg = 0.74; cb = 1.0; }                    // cyan (a few)
    col[i * 3] = cr; col[i * 3 + 1] = cg; col[i * 3 + 2] = cb;
    par[i * 4] = 0.09 + rand() * 0.30;             // sprite size m (reads 2–16 px at 10–50 m)
    par[i * 4 + 1] = rand();                       // phase 0..1
    par[i * 4 + 2] = 0.22 + rand() * 0.55;         // rise m/s
    par[i * 4 + 3] = 1.1 + rand() * 2.6;           // twinkle rad/s
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geom.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  geom.setAttribute('aParams', new THREE.BufferAttribute(par, 4));
  const mat = transparentMaterial({
    uniforms: {
      ...sharedUniforms(),
      uFocal: { value: 900 },
      uPR: { value: 1 },
      uRadius: { value: EMBER_RADIUS },
      uHeight: { value: EMBER_HEIGHT },
    },
    vertexShader: EMBER_VS,
    fragmentShader: EMBER_FS,
  });
  const points = new THREE.Points(geom, mat);
  points.name = 'neon-embers';
  points.frustumCulled = false;
  points.matrixAutoUpdate = false;
  return { points, geom, mat };
}

function buildMist(heights) {
  const n = heights.length;
  const pos = new Float32Array(n * 12);
  const attr = new Float32Array(n * 8);
  const idx = [];
  const h = MIST_SIZE * 0.5;
  const corners = [-h, -h, h, -h, h, h, -h, h];
  for (let i = 0; i < n; i++) {
    const y = heights[i];
    for (let k = 0; k < 4; k++) {
      const vo = (i * 4 + k) * 3;
      pos[vo] = corners[k * 2];
      pos[vo + 1] = y;
      pos[vo + 2] = corners[k * 2 + 1];
      const ao = (i * 4 + k) * 2;
      attr[ao] = MIST_TINT[i];
      attr[ao + 1] = MIST_PHASE[i];
    }
    const b = i * 4;
    idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
  }
  const geom = new THREE.BufferGeometry();
  geom.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geom.setAttribute('aMist', new THREE.BufferAttribute(attr, 2));
  geom.setIndex(idx);
  const mat = transparentMaterial({
    uniforms: {
      ...sharedUniforms(),
      uColA: { value: new THREE.Color(0.06, 0.42, 0.60) },   // cyan-blue
      uColB: { value: new THREE.Color(0.52, 0.08, 0.46) },   // magenta-violet
      uColWarm: { value: new THREE.Color(0.50, 0.24, 0.09) }, // storm dust
    },
    vertexShader: MIST_VS,
    fragmentShader: MIST_FS,
  });
  const mesh = new THREE.Mesh(geom, mat);
  mesh.name = 'neon-mist';
  mesh.frustumCulled = false;
  mesh.castShadow = false;
  mesh.receiveShadow = false;
  mesh.matrixAutoUpdate = false;
  return { mesh, geom, mat };
}

// ── public factory ──────────────────────────────────────────────────────────

export function createNeonWeather(scene, opts = {}) {
  const seed = num(opts.seed, DEFAULT_SEED) >>> 0;
  const rand = mulberry32(seed);

  const group = new THREE.Group();
  group.name = 'neon-weather';
  group.userData.rsbNoMerge = true;
  group.matrixAutoUpdate = false;

  const rain = buildRain(rand);
  const embers = buildEmbers(rand);

  let mistPlanes = 3;
  if (opts.mist === false || opts.mist === 0) mistPlanes = 0;
  else if (typeof opts.mist === 'number' && Number.isFinite(opts.mist)) {
    mistPlanes = Math.max(2, Math.min(3, Math.round(opts.mist)));
  }
  let mistHeights = MIST_Y.slice(0, mistPlanes);
  if (mistPlanes > 0 && Array.isArray(opts.mistY) && opts.mistY.length >= mistPlanes) {
    mistHeights = [];
    for (let i = 0; i < mistPlanes; i++) {
      mistHeights.push(clamp(num(opts.mistY[i], MIST_Y[i]), 1, 7));
    }
  }
  const mist = mistPlanes > 0 ? buildMist(mistHeights) : null;

  group.add(rain.mesh, embers.points);
  if (mist) group.add(mist.mesh);
  if (scene && typeof scene.add === 'function') scene.add(group);

  const ru = rain.mat.uniforms;
  const eu = embers.mat.uniforms;
  const mu = mist ? mist.mat.uniforms : null;
  const shared = mu ? [ru, eu, mu] : [ru, eu];

  const camPos = new THREE.Vector3(0, 8, 0);
  let timeAcc = 0;
  let focal = 900;
  let pixelRatio = (typeof opts.pixelRatio === 'number' && Number.isFinite(opts.pixelRatio) && opts.pixelRatio > 0.1)
    ? opts.pixelRatio
    : ((typeof window !== 'undefined' && Number.isFinite(window.devicePixelRatio) && window.devicePixelRatio > 0)
      ? window.devicePixelRatio : 1);
  let viewH = (typeof window !== 'undefined' && window.innerHeight > 0) ? window.innerHeight : 720;
  let density = DENSITY.std;
  let disposed = false;

  const counts = {
    density: 0,
    rainDrops: 0,
    emberMotes: 0,
    mistPlanes,
    mistActive: mistPlanes,
    maxRainDrops: MAX_RAIN,
    maxEmberMotes: MAX_EMBERS,
    tris: 0,
    draws: 0,
    activeDraws: 0,
    maxTris: MAX_RAIN * 2 + mistPlanes * 2,
    maxDraws: (mist ? 3 : 2),
    rainRadius: RAIN_RADIUS,
    rainHeight: RAIN_HEIGHT,
    emberRadius: EMBER_RADIUS,
    emberHeight: EMBER_HEIGHT,
    rainBoundingTris: MAX_RAIN * 2,
    mistTris: mistPlanes * 2,
  };

  function applyDensity(d) {
    const dd = clamp(d, 0.25, 1);
    const drops = Math.max(900, Math.min(MAX_RAIN, Math.round(MAX_RAIN * dd)));
    const motes = Math.max(180, Math.min(MAX_EMBERS, Math.round(MAX_EMBERS * dd)));
    density = dd;
    rain.mesh.count = drops;
    embers.geom.setDrawRange(0, motes);
    // Floor mist: 2 sheets at std density, 3 at hi/ultra (one merged mesh either way).
    let mistActive = mistPlanes;
    if (mist && mistPlanes === 3) {
      mistActive = dd <= 0.62 ? 2 : 3;
      mist.geom.setDrawRange(0, mistActive * 6);
    }
    const draws = 1 + 1 + (mist ? 1 : 0);
    counts.density = dd;
    counts.rainDrops = drops;
    counts.emberMotes = motes;
    counts.mistPlanes = mistPlanes;
    counts.mistActive = mistActive;
    counts.draws = draws;
    counts.maxDraws = draws;
    counts.tris = drops * 2 + mistActive * 2;
    return counts;
  }

  function setQuality(q) {
    return applyDensity(resolveDensity(q, density));
  }

  function setPixelRatio(pr) {
    if (typeof pr === 'number' && Number.isFinite(pr) && pr > 0.1) pixelRatio = pr;
    return pixelRatio;
  }

  function update(dt, elapsed, camera, state) {
    if (disposed) return;
    const dtc = Number.isFinite(dt) ? clamp(dt, 0, 0.25) : 0;
    let t;
    if (Number.isFinite(elapsed)) { t = elapsed; timeAcc = elapsed; }
    else { timeAcc += dtc; t = timeAcc; }

    // The camera is optional: with null we keep the last eye so the volume
    // does not collapse to the origin (and the uniforms stay finite).
    if (camera && camera.position) {
      const cx = camera.position.x;
      const cy = camera.position.y;
      const cz = camera.position.z;
      if (Number.isFinite(cx) && Number.isFinite(cy) && Number.isFinite(cz)) {
        camPos.set(cx, cy, cz);
        if (camera.projectionMatrix && camera.projectionMatrix.elements) {
          const p11 = camera.projectionMatrix.elements[5];
          if (Number.isFinite(p11) && p11 > 0.1) {
            if (typeof window !== 'undefined' && window.innerHeight > 0) viewH = window.innerHeight;
            focal = p11 * 0.5 * viewH;
          }
        }
      }
    }

    let night = 0;
    let dusk = 0;
    let storm = 0;
    let day = 0;
    let swx = 0.82;
    let swz = 0.57;
    if (state) {
      night = clamp01(num(state.nightF, 0));
      dusk = clamp01(num(state.duskF, 0));
      storm = clamp01(num(state.stormF, 0));
      day = clamp01(num(state.dayF, 0));
      swx = num(state.stormWindX, swx);
      swz = num(state.stormWindZ, swz);
    }

    const wl = Math.sqrt(swx * swx + swz * swz);
    if (wl > 1e-4) { swx /= wl; swz /= wl; } else { swx = 0.82; swz = 0.57; }
    const bias = 1.8 * storm;               // m/s of storm drift added to every drop
    ru.uWind.value.set(swx * bias, swz * bias);

    // Visibility curves. Rain: nightF / duskF, ×0.4 in a storm, ~0 by day.
    // Embers: night with a faint daylight floor. Mist: night/dusk/storm, fading
    // out once the camera is 14–42 m above the crater floor.
    const rainLevel = Math.max(night, dusk * 0.8) * (1 - 0.6 * storm);
    const emberLevel = clamp01(night + dusk * 0.42 + day * 0.035 + storm * 0.16 * (1 - night));
    const mistLevel = clamp01(night + dusk * 0.55 + storm * 0.28) * (1 - sstep(14, 42, camPos.y));

    for (let i = 0; i < shared.length; i++) {
      const u = shared[i];
      u.uTime.value = t;
      u.uCamPos.value.copy(camPos);
      u.uNight.value = night;
      u.uDusk.value = dusk;
      u.uStorm.value = storm;
      u.uDay.value = day;
    }
    ru.uLevel.value = rainLevel;
    ru.uFocal.value = focal;
    ru.uPR.value = pixelRatio;
    eu.uLevel.value = emberLevel;
    eu.uFocal.value = focal;
    eu.uPR.value = pixelRatio;
    if (mu) mu.uLevel.value = mistLevel;

    const rainOn = rainLevel > 0.004;
    const emberOn = emberLevel > 0.004;
    const mistOn = !!mist && mistLevel > 0.004;
    rain.mesh.visible = rainOn;
    embers.points.visible = emberOn;
    if (mist) mist.mesh.visible = mistOn;
    counts.activeDraws = (rainOn ? 1 : 0) + (emberOn ? 1 : 0) + (mistOn ? 1 : 0);
  }

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (group.parent) group.parent.remove(group);
    rain.mesh.dispose();
    rain.geom.dispose();
    rain.mat.dispose();
    embers.geom.dispose();
    embers.mat.dispose();
    if (mist) {
      mist.geom.dispose();
      mist.mat.dispose();
    }
    group.clear();
  }

  applyDensity(resolveDensity(opts.density !== undefined ? opts.density : opts.quality, DENSITY.std));

  return {
    group,
    update,
    setQuality,
    setPixelRatio,
    dispose,
    counts,
    materials: { rain: rain.mat, embers: embers.mat, mist: mist ? mist.mat : null },
    uniforms: { rain: ru, embers: eu, mist: mu },
  };
}

export default createNeonWeather;
