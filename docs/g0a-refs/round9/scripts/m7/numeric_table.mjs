// m7 (R9) numeric/behavioural audit for out/environment.js against the frozen R8 baseline
// (scripts/baseline_r8_environment.js, else the shipped src/world/environment.js).
// Stages both modules in scripts/.load/ (rewriting only the noise import), runs them headlessly
// with a deterministic stub field/sky/renderer, and writes audits/environment_numeric_table.json.
// Usage: node .ultramath/smy2mscs2/m7/scripts/numeric_table.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import crypto from 'node:crypto';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/utils/noise.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const LOAD = path.join(HERE, '.load');
const AUDITS = path.join(MEMBER, 'audits');
mkdirSync(AUDITS, { recursive: true });

function stage(tag, srcEnv) {
  const base = path.join(LOAD, tag);
  mkdirSync(path.join(base, 'world'), { recursive: true });
  mkdirSync(path.join(base, 'utils'), { recursive: true });
  writeFileSync(path.join(base, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
  const env = readFileSync(srcEnv, 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'");
  writeFileSync(path.join(base, 'world/environment.mjs'), env);
  return import(pathToFileURL(path.join(base, 'world/environment.mjs')).href);
}

const BASELINE = existsSync(path.join(HERE, 'baseline_r8_environment.js'))
  ? path.join(HERE, 'baseline_r8_environment.js') : path.join(REPO, 'src/world/environment.js');
const origMod = await stage('orig', BASELINE);
const newMod = await stage('new', path.join(MEMBER, 'out/environment.js'));
const OrigEnv = origMod.Environment;
const NewEnv = newMod.Environment;

// R9 targets (WP m7) — the numbers the new module is supposed to move.
const T = {
  FOG_NIGHT: 0.00105, FOG_DUSK: 0.00175, FOG_DAY: 0.00280,
  HEMI_TERM: 0.55, AMB_TERM: 0.28,
  FILL_MAGENTA: 0.55, FILL_CYAN: 0.42,
  NIGHT_SKY: [0.07125, 0.15375, 0.31125], NIGHT_SKY_RATIO: 0.75,
  NIGHT_FOG: [0.028, 0.034, 0.105], NIGHT_FOG_HEX: '2F345B',
  NIGHT_HEMI: 1.40 + 0.55, NIGHT_AMB: 0.16 + 0.28,
  FLASH_COOL: [0.78, 0.84, 1.0], FLASH_GAIN: 0.8, FLASH_FOG: 0.5,
  TUNE_KEYS: ['nightHemi', 'nightAmb', 'fillScale', 'fogScale', 'fogColorMul'],
};

// ── deterministic stubs ───────────────────────────────────────────────────────────────────────
function makeField(o = {}) {
  const cfg = { here: 0, local: 0, amplitude: 0, speed: 0, gustEnv: 0, dustLoad: 0, wx: 1, wz: 0, tick: 13, phase: 'calm', ...o };
  return {
    phase: cfg.phase, amplitude: cfg.amplitude, speed: cfg.speed, gustEnv: cfg.gustEnv,
    dustLoad: cfg.dustLoad, wx: cfg.wx, wz: cfg.wz, tick: cfg.tick,
    advance(dt, focus) { return typeof cfg.here === 'function' ? cfg.here(dt, focus) : cfg.here; },
    local(x, z) { return typeof cfg.local === 'function' ? cfg.local(x, z) : cfg.local; },
    eta(x, z) { return 0; },
    force(p) { this.phase = p === 'watch' ? 'watch' : 'calm'; },
  };
}
function makeScene() {
  const scene = new THREE.Scene();
  const terrain = new THREE.Object3D(); terrain.name = 'terrain';
  terrain.userData.streetLevel = { value: 0 }; scene.add(terrain);
  const lights = new THREE.Object3D(); lights.name = 'street-lights';
  lights.material = { uniforms: { uLight: { value: 0 } } }; scene.add(lights);
  return scene;
}
function makeSky() {
  return {
    envScene: new THREE.Scene(), calls: [],
    setSun(dir, day, storm, time, moonDir, moonF, dayRaw) {
      this.calls.push([dir.x, dir.y, dir.z, day, storm, time, moonDir.x, moonDir.y, moonDir.z, moonF, dayRaw]);
    },
  };
}
function makeRenderer() {
  return { clearColor: null, clearAlpha: 1, setClearColor(c, a) { this.clearColor = c.clone(); this.clearAlpha = a; } };
}

const FOCUS = new THREE.Vector3(-22, 3, -33.6);
const VIEW = new THREE.Vector3(0.3, 0, -0.95).normalize();
const GRID = [0.0, 0.02, 0.05, 0.10, 0.15, 0.20, 0.25, 0.28, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70,
  0.72, 0.735, 0.74, 0.7468, 0.75, 0.7556, 0.758, 0.76, 0.77, 0.78, 0.82, 0.88, 0.94, 0.999];

function run(Env, { dayT = 0.313, storm = {}, frames = 8, dt = 1 / 60, viewDir = VIEW, elapsed0 = 10, tune = null, flash = null } = {}) {
  const scene = makeScene();
  const sky = makeSky();
  const field = makeField(storm);
  const renderer = makeRenderer();
  const env = new Env(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9; // skip PMREM (needs a GL context)
  if (tune && env.tune) Object.assign(env.tune, tune);
  if (flash !== null && 'flash' in env) env.flash = flash;
  let st;
  for (let i = 0; i < frames; i++) st = env.update(dt, FOCUS, elapsed0 + i * dt, renderer, viewDir);
  return { env, st, scene, sky, field, renderer };
}

const lin = c => [+c.r.toFixed(6), +c.g.toFixed(6), +c.b.toFixed(6)];
const vec = v => [+v.x.toFixed(6), +v.y.toFixed(6), +v.z.toFixed(6)];
const hex = c => '#' + c.getHexString().toUpperCase();
const r5 = v => +v.toFixed(5);
const r6 = v => +v.toFixed(6);
const luma = c => 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
function snap(r, isNew) {
  const e = r.env, s = r.st;
  const o = {
    dayT: +e.dayT.toFixed(4), clock: s.clock,
    dayF: r5(s.dayF), nightF: r5(s.nightF), duskF: r5(s.duskF), stormF: r5(s.stormF), sunShade: r5(s.sunShade),
    sunDir: vec(s.sunDir), moonDir: vec(e.moonDir),
    fogDensity: r6(e.fog.density), fogColor: hex(e.fog.color), fogLinear: lin(e.fog.color), fogLuma: +luma(e.fog.color).toFixed(5),
    clearColor: hex(r.renderer.clearColor),
    sunIntensity: +e.sun.intensity.toFixed(4), sunColor: hex(e.sun.color), sunLinear: lin(e.sun.color),
    sunPos: vec(e.sun.position), sunTarget: vec(e.sun.target.position),
    hemiIntensity: +e.hemi.intensity.toFixed(4), hemiSky: hex(e.hemi.color), hemiSkyLinear: lin(e.hemi.color), hemiSkyLuma: +luma(e.hemi.color).toFixed(5),
    hemiGround: hex(e.hemi.groundColor), hemiGroundLinear: lin(e.hemi.groundColor),
    ambIntensity: +e.amb.intensity.toFixed(4), ambColor: hex(e.amb.color), ambLinear: lin(e.amb.color),
    fillIntensity: +e.fill.intensity.toFixed(4), fillColor: hex(e.fill.color),
    streetLevel: +r.scene.getObjectByName('terrain').userData.streetLevel.value.toFixed(4),
    streetLight: +r.scene.getObjectByName('street-lights').material.uniforms.uLight.value.toFixed(4),
    skyCall: r.sky.calls[r.sky.calls.length - 1].map(v => (typeof v === 'number' ? +v.toFixed(6) : v)),
  };
  o.fillMagentaIntensity = +e.fillMagenta.intensity.toFixed(4);
  o.fillCyanIntensity = +e.fillCyan.intensity.toFixed(4);
  if (isNew) {
    o.fillMagentaPos = vec(e.fillMagenta.position); o.fillCyanPos = vec(e.fillCyan.position);
    o.tune = { ...e.tune }; o.flash = e.flash;
  }
  return o;
}

const failures = [];
function check(cond, msg) { if (!cond) failures.push(msg); return !!cond; }
const eq = (a, b, tol = 1e-9) => (typeof a === 'number' && typeof b === 'number') ? Math.abs(a - b) <= tol : a === b;

// ── 1. sweep: state / sun / moon / downstream contract parity + before/after table ──────────
const sweep = [];
const STATE_KEYS = ['clock', 'dayF', 'duskF', 'nightF', 'stormAmp', 'stormEta', 'stormF', 'stormGust',
  'stormLoad', 'stormPhase', 'stormSpeed', 'stormWindX', 'stormWindZ', 'sunDir', 'sunShade'];
const PARITY_KEYS = ['dayT', 'clock', 'dayF', 'nightF', 'duskF', 'stormF', 'sunShade', 'sunDir', 'moonDir',
  'sunIntensity', 'sunColor', 'sunLinear', 'sunPos', 'sunTarget', 'fillIntensity', 'fillColor',
  'streetLevel', 'streetLight'];
let hemiDown = true, ambDown = true, fillDown = true;
for (const dayT of GRID) {
  const ro = run(OrigEnv, { dayT });
  const rn = run(NewEnv, { dayT });
  const so = snap(ro, false), sn = snap(rn, true);
  sweep.push({ dayT, before: so, after: sn });
  for (const k of PARITY_KEYS) {
    check(eq(so[k], sn[k], 1e-9) || JSON.stringify(so[k]) === JSON.stringify(sn[k]),
      `sweep ${dayT} parity mismatch on ${k}: ${JSON.stringify(so[k])} vs ${JSON.stringify(sn[k])}`);
  }
  check(JSON.stringify(so.skyCall) === JSON.stringify(sn.skyCall), `sky.setSun args differ at dayT ${dayT}`);
  for (const k of STATE_KEYS) {
    const a = ro.st[k], b = rn.st[k];
    const same = (typeof a === 'number') ? a === b : JSON.stringify(a) === JSON.stringify(b);
    check(same, `state.${k} not bit-identical at dayT ${dayT}: ${a} vs ${b}`);
  }
  // R9 convergence: every light family may only move DOWN vs R8 (never up), and night hits targets.
  if (rn.env.hemi.intensity > ro.env.hemi.intensity + 1e-12) hemiDown = false;
  if (rn.env.amb.intensity > ro.env.amb.intensity + 1e-12) ambDown = false;
  if (rn.env.fillMagenta.intensity > ro.env.fillMagenta.intensity + 1e-12) fillDown = false;
  if (rn.env.fillCyan.intensity > ro.env.fillCyan.intensity + 1e-12) fillDown = false;
  if (rn.env.fill.intensity !== ro.env.fill.intensity) check(false, `plain fill.intensity changed at dayT ${dayT}: ${rn.env.fill.intensity} vs ${ro.env.fill.intensity}`);
  // full-day palette is untouched (dayF === 1 rows)
  if ([0.313, 0.40, 0.50, 0.60].includes(dayT)) {
    for (const k of ['fogColor', 'fogLinear', 'fogDensity', 'sunColor', 'hemiSky', 'hemiSkyLinear', 'hemiGround', 'hemiGroundLinear',
      'ambColor', 'ambLinear', 'hemiIntensity', 'ambIntensity', 'fillIntensity']) {
      check(JSON.stringify(so[k]) === JSON.stringify(sn[k]), `day palette changed at dayT ${dayT} on ${k}: ${JSON.stringify(so[k])} vs ${JSON.stringify(sn[k])}`);
    }
    check(sn.fillMagentaIntensity === 0 && sn.fillCyanIntensity === 0, `day neon fills must stay 0 at dayT ${dayT}: ${sn.fillMagentaIntensity}/${sn.fillCyanIntensity}`);
  }
}
check(hemiDown, 'night hemi.intensity rose above R8 somewhere in the sweep');
check(ambDown, 'night amb.intensity rose above R8 somewhere in the sweep');
check(fillDown, 'neon fill rose above R8 somewhere in the sweep');

// ── 2. public surface parity ─────────────────────────────────────────────────────────────────
const sceneA = makeScene(), sceneB = makeScene();
const envA = new OrigEnv(sceneA, makeSky(), { shadow: 1024 }, makeField());
const envB = new NewEnv(sceneB, makeSky(), { shadow: 1024 }, makeField());
const ownA = Object.keys(envA), ownB = Object.keys(envB);
const missingFields = ownA.filter(k => !(k in envB));
const addedFields = ownB.filter(k => !(k in envA));
const stateKeysA = Object.keys(envA.state).sort(), stateKeysB = Object.keys(envB.state).sort();
const protoA = Object.getOwnPropertyNames(Object.getPrototypeOf(envA)).sort();
const protoB = Object.getOwnPropertyNames(Object.getPrototypeOf(envB)).sort();
const getterOK = envB.weather === 'clear' && (() => { envB.toggleWeather(); const w = envB.weather; envB.toggleWeather(); return w === 'storm' && envB.weather === 'clear'; })();
envB.forceNight(); const forceNightOK = envB.dayT === 0.02;
check(missingFields.length === 0, 'missing public fields: ' + missingFields.join(','));
check(JSON.stringify(addedFields.sort()) === JSON.stringify(['flash', 'tune'].sort()), 'added public fields != [tune, flash]: ' + addedFields.join(','));
check(JSON.stringify(stateKeysA) === JSON.stringify(stateKeysB), 'state key set changed: ' + stateKeysA + ' vs ' + stateKeysB);
check(stateKeysB.length === 15, `state key count ${stateKeysB.length} != 15`);
check(protoA.every(k => protoB.includes(k)) && protoB.every(k => protoA.includes(k)), 'prototype members changed');
check(getterOK, 'weather getter / toggleWeather contract broken');
check(forceNightOK, 'forceNight contract broken');
envB.envTimer = 1e9;
check(envB.state === envB.update(1 / 60, FOCUS, 0, makeRenderer(), VIEW), 'update() must return this.state');

// tune / flash defaults
check(JSON.stringify(Object.keys(envB.tune)) === JSON.stringify(T.TUNE_KEYS), 'tune keys != ' + T.TUNE_KEYS.join(',') + ': ' + Object.keys(envB.tune).join(','));
check(T.TUNE_KEYS.every(k => envB.tune[k] === 1), 'tune defaults must all be 1');
check(envB.flash === 0, 'flash default must be 0');

// first DirectionalLight in traversal order must remain the key sun (dev-api shot() contract)
for (const [tag, scene, sun] of [['orig', sceneA, envA.sun], ['new', sceneB, envB.sun]]) {
  let first = null, count = 0;
  scene.traverse(o => { if (o.isDirectionalLight) { count++; if (!first) first = o; } });
  check(first === sun, `${tag}: first DirectionalLight in traversal is not sun`);
  if (tag === 'new') {
    check(count === 4, `new scene directional light count ${count} != 4 (sun, fill, fillMagenta, fillCyan)`);
    check(envB.fillMagenta.castShadow === false && envB.fillCyan.castShadow === false, 'neon fills must not cast shadows');
    check(envB.fillMagenta.target === envB.sun.target && envB.fillCyan.target === envB.sun.target, 'neon fills must share sun.target');
    check(envB.sun.castShadow === true, 'sun must keep castShadow');
  }
}

// ── 3. R9 night fog density + transmittance anchors ──────────────────────────────────────────
const fogFrac = (rho, d) => 1 - Math.exp(-((d * rho) ** 2));
const FRACS = [110, 500, 820, 900, 1100];
const canonical = [
  ['night', 0.02], ['night', 0.05], ['dusk', 0.74], ['dusk', 0.7468], ['dusk', 0.75],
  ['dusk', 0.7556], ['dusk', 0.758], ['night', 0.77], ['night', 0.82], ['night', 0.88], ['night', 0.94],
  ['day', 0.295], ['day', 0.313], ['day', 0.40], ['day', 0.50], ['day', 0.60], ['day', 0.70],
];
const anchors = [];
for (const [label, dayT] of canonical) {
  const rn = run(NewEnv, { dayT });
  const ro = run(OrigEnv, { dayT });
  const rho = rn.env.fog.density, rhoO = ro.env.fog.density;
  const row = {
    label, dayT, dayF: r5(rn.st.dayF), duskF: r5(rn.st.duskF), nightF: r5(rn.st.nightF),
    beforeRho: r6(rhoO), afterRho: r6(rho), deltaRho: +(rho - rhoO).toFixed(8),
  };
  for (const d of FRACS) { row['beforeFog' + d] = +(fogFrac(rhoO, d) * 100).toFixed(2); row['fog' + d] = +(fogFrac(rho, d) * 100).toFixed(2); }
  anchors.push(row);
}
for (const a of anchors) {
  const r = run(NewEnv, { dayT: a.dayT }).env.fog.density;
  if (a.label === 'night' && (a.dayT === 0.02 || a.dayT === 0.05)) {
    check(r === T.FOG_NIGHT, `night rho ${r} !== ${T.FOG_NIGHT} (dayT ${a.dayT})`);
    check(a.fog500 >= 23.7 && a.fog500 <= 24.5, `night fog500 ${a.fog500}% outside 23.7-24.5 (target 24.1)`);
    check(a.fog820 >= 51.8 && a.fog820 <= 53.0, `night fog820 ${a.fog820}% outside 51.8-53.0 (target 52.4)`);
    check(a.fog1100 >= 73.0 && a.fog1100 <= 74.3, `night fog1100 ${a.fog1100}% outside 73.0-74.3 (target 73.7)`);
    check(a.fog1100 <= 74.0, `night fog1100 ${a.fog1100}% > 74%: too far above the WP 72% cap`);
    check(a.beforeFog1100 >= 66.0 && a.beforeFog1100 <= 67.0, `baseline night fog1100 ${a.beforeFog1100}% != ~66.4%`);
    check(r >= 0.00105 && r <= 0.00125, `night rho ${r} outside WP range 0.00105-0.00125`);
  }
  if (a.label === 'night' && a.dayT >= 0.8) {
    check(r === T.FOG_NIGHT, `deep-night rho ${r} !== ${T.FOG_NIGHT} (dayT ${a.dayT})`);
    check(Math.abs(a.deltaRho - 1e-4) < 1e-9, `deep-night deltaRho ${a.deltaRho} != +0.0001 (dayT ${a.dayT})`);
  }
  if (a.label === 'night' && a.dayT === 0.77) { // last trace of the dusk tail (duskF 0.024): between the two anchors
    check(r > T.FOG_NIGHT && r < 0.00110, `dusk-tail rho ${r} outside (0.00105, 0.00110) at dayT 0.77`);
    check(a.deltaRho > 9e-5 && a.deltaRho < 1e-4, `dusk-tail deltaRho ${a.deltaRho} outside (9e-5, 1e-4)`);
  }
  if (a.dayT === 0.74 || a.dayT === 0.7468) {
    check(Math.abs(r - T.FOG_DUSK) < 1e-5, `dusk anchor rho ${r} != ${T.FOG_DUSK} (dayT ${a.dayT})`);
    check(Math.abs(a.deltaRho) <= 1e-7, `dusk anchor deltaRho ${a.deltaRho} vs R8 > 1e-7`);
  }
  if (a.label === 'dusk' && ![0.74, 0.7468].includes(a.dayT)) {
    check(a.afterRho >= 0.00140 && a.afterRho <= 0.00185, `dusk shoulder rho ${a.afterRho} outside [0.00140,0.00185] (dayT ${a.dayT})`);
    check(Math.abs(a.deltaRho) <= 6e-5, `dusk shoulder deltaRho ${a.deltaRho} vs R8 > 6e-5 (dayT ${a.dayT})`);
  }
  if (a.label === 'day' && [0.313, 0.40, 0.50, 0.60].includes(a.dayT)) {
    check(r === T.FOG_DAY, `day rho ${r} !== ${T.FOG_DAY} (dayT ${a.dayT})`);
    check(a.deltaRho === 0, `day rho delta ${a.deltaRho} != 0 (dayT ${a.dayT})`);
    check(a.fog110 >= 8.8 && a.fog110 <= 9.4, `day fog110 ${a.fog110}% outside 8.8-9.4 (target 9.1)`);
  }
  if (a.label === 'day' && a.dayT === 0.295) check(a.afterRho >= 0.00250 && a.afterRho <= 0.00285, `day shoulder rho ${a.afterRho} outside [0.00250,0.00285]`);
}

// ── 4. storm additive term (unchanged formula, same additive as baseline, >= 0.012) ─────────
const stormCases = [];
for (const [label, here, local, viewDir] of [['full+view', 1, 1, VIEW], ['full-noview', 1, 1, null], ['half+view', 0.5, 0.5, VIEW]]) {
  const st = { here, local, amplitude: here, speed: 18, gustEnv: 0.8, dustLoad: 0.7 };
  const clear = run(NewEnv, { dayT: 0.02, viewDir });
  const storm = run(NewEnv, { dayT: 0.02, viewDir, storm: st });
  const ro = run(OrigEnv, { dayT: 0.02, viewDir, storm: st });
  const clearO = run(OrigEnv, { dayT: 0.02, viewDir });
  const add = +(storm.env.fog.density - clear.env.fog.density).toFixed(9);
  const addO = +(ro.env.fog.density - clearO.env.fog.density).toFixed(9);
  stormCases.push({
    label, here, stormF: r5(storm.st.stormF), clearRho: r6(clear.env.fog.density), stormRho: r6(storm.env.fog.density),
    additive: add, origAdditive: addO, origStormRho: r6(ro.env.fog.density), beforeClearRho: r6(clearO.env.fog.density),
    stormFogColor: hex(storm.env.fog.color), origStormFogColor: hex(ro.env.fog.color),
    fogColorDelta: lin(storm.env.fog.color).map((v, i) => +(v - lin(ro.env.fog.color)[i]).toFixed(5)),
    stormSunShade: r5(storm.st.sunShade), origSunIntensity: +ro.env.sun.intensity.toFixed(4), sunIntensity: +storm.env.sun.intensity.toFixed(4),
  });
  if (here === 1) check(add >= 0.012, `storm additive ${add} < 0.012 (${label})`);
  check(Math.abs(add - addO) < 1e-12, `storm additive changed vs baseline (${label}): ${add} vs ${addO}`);
  check(eq(r5(ro.st.stormF), r5(storm.st.stormF)) && eq(Math.round(ro.st.sunShade * 1e5), Math.round(storm.st.sunShade * 1e5)), `storm state differs from original (${label})`);
  check(Math.abs(storm.env.sun.intensity - ro.env.sun.intensity) < 1e-12, `storm sun.intensity differs from baseline (${label})`);
}
// daytime and dusk-anchor storms stay bit-identical (day/dusk anchors unchanged + same additive)
{
  const st = { here: 0.7, local: 0.8, amplitude: 0.8, speed: 15, gustEnv: 0.6, dustLoad: 0.5 };
  for (const dayT of [0.313, 0.74]) {
    const o = run(OrigEnv, { dayT, storm: st }), n = run(NewEnv, { dayT, storm: st });
    check(Math.abs(o.env.fog.density - n.env.fog.density) <= 1e-7, `storm total changed at dayT ${dayT}: ${o.env.fog.density} vs ${n.env.fog.density}`);
    check(hex(o.env.fog.color) === hex(n.env.fog.color), `storm fog colour changed at dayT ${dayT}`);
    check(Math.abs(o.env.sun.intensity - n.env.sun.intensity) < 1e-12, `storm sun.intensity changed at dayT ${dayT}`);
  }
}

// ── 5. night palette + hemi/amb (R9 convergence) ─────────────────────────────────────────────
const palette = {};
{
  const n = run(NewEnv, { dayT: 0.02 }), o = run(OrigEnv, { dayT: 0.02 });
  const N = n.env, O = o.env;
  palette.night = {
    fogLinear: lin(N.fog.color), fogHex: hex(N.fog.color), fogBeforeHex: hex(O.fog.color),
    fogLuma: +luma(N.fog.color).toFixed(5), fogBeforeLuma: +luma(O.fog.color).toFixed(5),
    fogLumaRatio: +(luma(N.fog.color) / luma(O.fog.color)).toFixed(4),
    hemiSkyLinear: lin(N.hemi.color), hemiSkyHex: hex(N.hemi.color), hemiSkyBeforeHex: hex(O.hemi.color),
    hemiSkyLuma: +luma(N.hemi.color).toFixed(5), hemiSkyBeforeLuma: +luma(O.hemi.color).toFixed(5),
    hemiSkyRatio: +(luma(N.hemi.color) / luma(O.hemi.color)).toFixed(4),
    hemiGroundHex: hex(N.hemi.groundColor), hemiGroundBeforeHex: hex(O.hemi.groundColor),
    ambLinear: lin(N.amb.color), ambHex: hex(N.amb.color), ambBeforeHex: hex(O.amb.color),
    ambLuma: +luma(N.amb.color).toFixed(5), ambBeforeLuma: +luma(O.amb.color).toFixed(5),
    hemiIntensity: +N.hemi.intensity.toFixed(4), hemiBeforeIntensity: +O.hemi.intensity.toFixed(4),
    hemiRatio: +(N.hemi.intensity / O.hemi.intensity).toFixed(4),
    ambIntensity: +N.amb.intensity.toFixed(4), ambBeforeIntensity: +O.amb.intensity.toFixed(4),
    ambRatio: +(N.amb.intensity / O.amb.intensity).toFixed(4),
    fillIntensity: +N.fill.intensity.toFixed(4), fillBeforeIntensity: +O.fill.intensity.toFixed(4),
  };
  check(Math.abs(N.fog.color.r - T.NIGHT_FOG[0]) < 1e-9 && Math.abs(N.fog.color.g - T.NIGHT_FOG[1]) < 1e-9 && Math.abs(N.fog.color.b - T.NIGHT_FOG[2]) < 1e-9,
    `night fog color ${[N.fog.color.r, N.fog.color.g, N.fog.color.b]} != ${T.NIGHT_FOG}`);
  check(hex(N.fog.color) === '#' + T.NIGHT_FOG_HEX, `night fog hex ${hex(N.fog.color)} != #${T.NIGHT_FOG_HEX}`);
  check(N.fog.color.b > N.fog.color.g * 2.5 && N.fog.color.b > N.fog.color.r * 2.5 && N.fog.color.g > N.fog.color.r && N.fog.color.b - N.fog.color.g > 0.05,
    'night fog is no longer indigo-violet leaning deep blue');
  check(luma(N.fog.color) / luma(O.fog.color) > 0.77 && luma(N.fog.color) / luma(O.fog.color) < 0.81, `night fog luma ratio ${(luma(N.fog.color) / luma(O.fog.color)).toFixed(4)} not ~0.79`);
  check(Math.abs(N.hemi.color.r - T.NIGHT_SKY[0]) < 1e-9 && Math.abs(N.hemi.color.g - T.NIGHT_SKY[1]) < 1e-9 && Math.abs(N.hemi.color.b - T.NIGHT_SKY[2]) < 1e-9,
    `night hemi sky color != ${T.NIGHT_SKY}`);
  check(Math.abs(luma(N.hemi.color) / luma(O.hemi.color) - T.NIGHT_SKY_RATIO) < 0.002, `NIGHT_SKY luma ratio ${(luma(N.hemi.color) / luma(O.hemi.color)).toFixed(4)} != 0.75`);
  check(hex(N.hemi.groundColor) === hex(O.hemi.groundColor), 'NIGHT_GROUND should stay untouched');
  check(N.amb.color.b > N.amb.color.g * 2.0 && N.amb.color.b > N.amb.color.r * 3.0, 'night ambient lost its blue-violet pull');
  check(Math.abs(N.hemi.intensity - T.NIGHT_HEMI) < 1e-9, `night hemi.intensity ${N.hemi.intensity} != ${T.NIGHT_HEMI}`);
  check(Math.abs(N.amb.intensity - T.NIGHT_AMB) < 1e-15, `night amb.intensity ${N.amb.intensity} != ${T.NIGHT_AMB}`);
  check(Math.abs(N.fill.intensity - O.fill.intensity) < 1e-12, 'plain fill.intensity must stay the R8 value');
  check(N.hemi.intensity < O.hemi.intensity && N.amb.intensity < O.amb.intensity, 'night hemi/amb did not converge downward');
  // formula decomposition: hemi = lerp(1.40,1.53,0)*(1+0) + nightF*0.55 ; amb = 0.16 + 0 + nightF*0.28 + 0
  check(Math.abs(N.hemi.intensity - (1.40 + 1.0 * T.HEMI_TERM)) < 1e-12, `night hemi ${N.hemi.intensity} != 1.40 + 0.55`);
  check(Math.abs(N.amb.intensity - (0.16 + 1.0 * T.AMB_TERM)) < 1e-15, `night amb ${N.amb.intensity} != 0.16 + 0.28`);
}

// ── 6. neon counter-fill checks ──────────────────────────────────────────────────────────────
const fillChecks = {};
{
  const night = run(NewEnv, { dayT: 0.02 });
  const day = run(NewEnv, { dayT: 0.313 });
  const noon = run(NewEnv, { dayT: 0.5 });
  const dusk = run(NewEnv, { dayT: 0.74 });
  const duskO = run(OrigEnv, { dayT: 0.74 });
  const N = night.env, D = day.env;
  const mh = Math.hypot(N.moonDir.x, N.moonDir.z) || 1;
  const mhx = N.moonDir.x / mh, mhz = N.moonDir.z / mh;
  const vx = N.fillMagenta.position.x - N.sun.target.position.x, vz = N.fillMagenta.position.z - N.sun.target.position.z;
  const vl = Math.hypot(vx, vz) || 1;
  const dotKey = (vx * mhx + vz * mhz) / vl;
  const cx = N.fillCyan.position.x - N.sun.target.position.x, cz = N.fillCyan.position.z - N.sun.target.position.z;
  const cl = Math.hypot(cx, cz) || 1;
  const dotKeyCyan = (cx * mhx + cz * mhz) / cl;
  fillChecks.night = {
    magenta: +N.fillMagenta.intensity.toFixed(4), cyan: +N.fillCyan.intensity.toFixed(4),
    magentaColor: hex(N.fillMagenta.color), cyanColor: hex(N.fillCyan.color),
    magentaPos: vec(N.fillMagenta.position), cyanPos: vec(N.fillCyan.position),
    dotOppositeKey: +dotKey.toFixed(4), dotOppositeKeyCyan: +dotKeyCyan.toFixed(4),
    castShadowM: N.fillMagenta.castShadow, castShadowC: N.fillCyan.castShadow,
  };
  fillChecks.dusk = {
    dayT: 0.74, nightF: r5(dusk.st.nightF), duskF: r5(dusk.st.duskF),
    magenta: +dusk.env.fillMagenta.intensity.toFixed(4), cyan: +dusk.env.fillCyan.intensity.toFixed(4),
    beforeMagenta: +duskO.env.fillMagenta.intensity.toFixed(4), beforeCyan: +duskO.env.fillCyan.intensity.toFixed(4),
  };
  fillChecks.day = { dayT: 0.313, magenta: +D.fillMagenta.intensity.toFixed(4), cyan: +D.fillCyan.intensity.toFixed(4) };
  fillChecks.noon = { dayT: 0.5, magenta: +noon.env.fillMagenta.intensity.toFixed(4), cyan: +noon.env.fillCyan.intensity.toFixed(4) };
  check(Math.abs(N.fillMagenta.intensity - T.FILL_MAGENTA) < 1e-12, `night magenta fill ${N.fillMagenta.intensity} != ${T.FILL_MAGENTA}`);
  check(Math.abs(N.fillCyan.intensity - T.FILL_CYAN) < 1e-12, `night cyan fill ${N.fillCyan.intensity} != ${T.FILL_CYAN}`);
  check(dotKey < -0.5, `magenta fill is not opposite the key (dot=${dotKey.toFixed(3)})`);
  check(dotKeyCyan < -0.5, `cyan fill is not on the opposite hemisphere (dot=${dotKeyCyan.toFixed(3)})`);
  check(D.fillMagenta.intensity === 0 && D.fillCyan.intensity === 0, 'day fills should be 0');
  check(noon.env.fillMagenta.intensity === 0 && noon.env.fillCyan.intensity === 0, 'noon fills should be 0');
  check(dusk.st.nightF === 0 && Math.abs(dusk.env.fillMagenta.intensity / duskO.env.fillMagenta.intensity - 0.55 / 0.95) < 1e-12, 'dusk fill ratio != 0.55/0.95');
  let lastM = -1, mono = true;
  for (const t of [0.75, 0.7556, 0.758, 0.76, 0.77, 0.78, 0.82, 0.9, 0.02]) {
    const r = run(NewEnv, { dayT: t });
    const m = r.env.fillMagenta.intensity;
    if (m + 1e-12 < lastM) mono = false;
    lastM = m;
  }
  fillChecks.monotoneInNightF = mono;
  check(mono, 'fill intensities must rise monotonically with nightF');
}

// ── 7. tune{} knobs table + assertions ───────────────────────────────────────────────────────
const tuneTable = [];
{
  const cases = [
    ['default', {}],
    ['nightHemi 0.6', { nightHemi: 0.6 }], ['nightHemi 0', { nightHemi: 0 }], ['nightHemi 1.5', { nightHemi: 1.5 }],
    ['nightAmb 0.5', { nightAmb: 0.5 }], ['nightAmb 0', { nightAmb: 0 }],
    ['fillScale 0.5', { fillScale: 0.5 }], ['fillScale 0', { fillScale: 0 }],
    ['fogScale 0.85', { fogScale: 0.85 }], ['fogScale 0.976', { fogScale: 0.976 }], ['fogScale 1.15', { fogScale: 1.15 }], ['fogScale 1.3', { fogScale: 1.3 }],
    ['fogColorMul 0.7', { fogColorMul: 0.7 }], ['fogColorMul 0.85', { fogColorMul: 0.85 }],
    ['all 0.6/0.5/0.5/0.85/0.7', { nightHemi: 0.6, nightAmb: 0.5, fillScale: 0.5, fogScale: 0.85, fogColorMul: 0.7 }],
  ];
  for (const [label, tune] of cases) {
    const r = run(NewEnv, { dayT: 0.02, tune });
    const e = r.env;
    const row = {
      label, tune: { ...e.tune },
      hemi: +e.hemi.intensity.toFixed(4), amb: +e.amb.intensity.toFixed(4), fill: +e.fill.intensity.toFixed(4),
      mag: +e.fillMagenta.intensity.toFixed(4), cyan: +e.fillCyan.intensity.toFixed(4),
      rho: r6(e.fog.density), fog500: +(fogFrac(e.fog.density, 500) * 100).toFixed(2), fog1100: +(fogFrac(e.fog.density, 1100) * 100).toFixed(2),
      fogHex: hex(e.fog.color), fogLinear: lin(e.fog.color), clearHex: hex(r.renderer.clearColor),
    };
    tuneTable.push(row);
    const th = e.tune.nightHemi ?? 1, ta = e.tune.nightAmb ?? 1, tf = e.tune.fillScale ?? 1, tg = e.tune.fogScale ?? 1, tc = e.tune.fogColorMul ?? 1;
    check(Math.abs(e.hemi.intensity - (1.40 + 0.55 * th)) < 1e-12, `tune ${label}: hemi ${e.hemi.intensity} != 1.40+0.55*${th}`);
    check(Math.abs(e.amb.intensity - (0.16 + 0.28 * ta)) < 1e-15, `tune ${label}: amb ${e.amb.intensity} != 0.16+0.28*${ta}`);
    check(Math.abs(e.fill.intensity - 0.37) < 1e-12, `tune ${label}: plain fill changed`);
    check(Math.abs(e.fillMagenta.intensity - 0.55 * tf) < 1e-12 && Math.abs(e.fillCyan.intensity - 0.42 * tf) < 1e-12, `tune ${label}: fills != 0.55/0.42 * ${tf}`);
    check(Math.abs(e.fog.density - 0.00105 * tg) < 1e-15, `tune ${label}: rho ${e.fog.density} != 0.00105*${tg}`);
    check(Math.abs(e.fog.color.r - 0.028 * tc) < 1e-9 && Math.abs(e.fog.color.g - 0.034 * tc) < 1e-9 && Math.abs(e.fog.color.b - 0.105 * tc) < 1e-9, `tune ${label}: fog colour != NIGHT_FOG*${tc}`);
    check(hex(r.renderer.clearColor) === hex(e.fog.color), `tune ${label}: clearColor != fog colour`);
  }
  const byLabel = Object.fromEntries(tuneTable.map(r => [r.label, r]));
  check(byLabel['nightHemi 0.6'].amb === byLabel['default'].amb && byLabel['nightHemi 0.6'].mag === byLabel['default'].mag && byLabel['nightHemi 0.6'].rho === byLabel['default'].rho, 'nightHemi leaked into other knobs');
  check(byLabel['nightAmb 0.5'].hemi === byLabel['default'].hemi, 'nightAmb leaked into hemi');
  check(byLabel['fillScale 0.5'].hemi === byLabel['default'].hemi && byLabel['fillScale 0.5'].amb === byLabel['default'].amb, 'fillScale leaked into hemi/amb');
  check(byLabel['fogScale 0.85'].fogHex === byLabel['default'].fogHex, 'fogScale changed fog colour');
  check(byLabel['fogColorMul 0.7'].rho === byLabel['default'].rho, 'fogColorMul leaked into density');
  check(byLabel['fogScale 0.976'].fog1100 <= 72.0 && byLabel['fogScale 0.976'].fog1100 >= 71.5, `fogScale 0.976 -> 1100m ${byLabel['fogScale 0.976'].fog1100}% != ~72%`);
  // combined
  check(byLabel['all 0.6/0.5/0.5/0.85/0.7'].fogLinear[2] === 0.0735 || Math.abs(byLabel['all 0.6/0.5/0.5/0.85/0.7'].fogLinear[2] - 0.0735) < 1e-9, 'combined fogColorMul wrong');
  // robustness: partial / null / non-finite tune objects, in-place reset
  const e1 = run(NewEnv, { dayT: 0.02 }).env; e1.tune = { fogScale: 0.85 };
  e1.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  check(Math.abs(e1.fog.density - 0.00105 * 0.85) < 1e-15 && e1.hemi.intensity === 1.95 && Math.abs(e1.amb.intensity - 0.44) < 1e-15 && e1.fillMagenta.intensity === 0.55, 'partial tune object fallback failed');
  const e2 = run(NewEnv, { dayT: 0.02 }).env; e2.tune = null;
  e2.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  check(e2.hemi.intensity === 1.95 && e2.fog.density === 0.00105 && e2.fillMagenta.intensity === 0.55, 'null tune fallback failed');
  const e3 = run(NewEnv, { dayT: 0.02 }).env; e3.tune = { nightHemi: NaN, nightAmb: Infinity, fillScale: 'x', fogScale: undefined, fogColorMul: -Infinity };
  e3.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  check(e3.hemi.intensity === 1.95 && Math.abs(e3.amb.intensity - 0.44) < 1e-15 && e3.fillMagenta.intensity === 0.55 && e3.fog.density === 0.00105 && hex(e3.fog.color) === '#2F345B', 'non-finite tune fallback failed');
  const e4 = run(NewEnv, { dayT: 0.02 }).env;
  const before = [e4.hemi.intensity, e4.amb.intensity, e4.fog.density, hex(e4.fog.color), e4.fillMagenta.intensity];
  Object.assign(e4.tune, { nightHemi: 0.4, nightAmb: 0.3, fillScale: 0.2, fogScale: 1.4, fogColorMul: 0.6 });
  e4.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  const mid = [e4.hemi.intensity, e4.amb.intensity, e4.fog.density, hex(e4.fog.color), e4.fillMagenta.intensity];
  Object.assign(e4.tune, { nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1 });
  e4.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  const after = [e4.hemi.intensity, e4.amb.intensity, e4.fog.density, hex(e4.fog.color), e4.fillMagenta.intensity];
  check(JSON.stringify(before) !== JSON.stringify(mid) && JSON.stringify(before) === JSON.stringify(after), 'in-place tune reset did not restore baseline bit-for-bit');
  // daytime fogScale scales day density too
  const e5 = run(NewEnv, { dayT: 0.313, tune: { fogScale: 0.85 } }).env;
  check(Math.abs(e5.fog.density - 0.0028 * 0.85) < 1e-15, `day fogScale 0.85 -> ${e5.fog.density} != 0.00238`);
}

// ── 8. flash input table + assertions ────────────────────────────────────────────────────────
const flashTable = [];
{
  for (const f of [0, 0.25, 0.5, 0.75, 1]) {
    const r = run(NewEnv, { dayT: 0.02, flash: f });
    const e = r.env;
    const row = {
      flash: f,
      hemi: +e.hemi.intensity.toFixed(4), amb: +e.amb.intensity.toFixed(4), fill: +e.fill.intensity.toFixed(4),
      mag: +e.fillMagenta.intensity.toFixed(4), cyan: +e.fillCyan.intensity.toFixed(4),
      fogHex: hex(e.fog.color), fogLinear: lin(e.fog.color), clearHex: hex(r.renderer.clearColor),
      rho: r6(e.fog.density), sunIntensity: +e.sun.intensity.toFixed(6),
    };
    flashTable.push(row);
    const g = 1 + 0.8 * f;
    check(Math.abs(e.hemi.intensity - 1.95 * g) < 1e-12, `flash ${f}: hemi ${e.hemi.intensity} != 1.95*${g}`);
    check(Math.abs(e.amb.intensity - 0.44 * g) < 1e-9 && Math.abs(e.fill.intensity - 0.37 * g) < 1e-12, `flash ${f}: amb/fill wrong`);
    check(Math.abs(e.fillMagenta.intensity - 0.55 * g) < 1e-12 && Math.abs(e.fillCyan.intensity - 0.42 * g) < 1e-12, `flash ${f}: fills wrong`);
    const a = 0.5 * f;
    check(Math.abs(e.fog.color.r - (0.028 + a * (0.78 - 0.028))) < 1e-9 && Math.abs(e.fog.color.g - (0.034 + a * (0.84 - 0.034))) < 1e-9 &&
      Math.abs(e.fog.color.b - (0.105 + a * (1.0 - 0.105))) < 1e-9, `flash ${f}: fog colour != lerp 0.5*flash to FLASH_COOL`);
    check(hex(r.renderer.clearColor) === hex(e.fog.color), `flash ${f}: clearColor != fog colour`);
    check(e.fog.density === 0.00105, `flash ${f}: fog density changed`);
  }
  const z = run(NewEnv, { dayT: 0.02 }), one = run(NewEnv, { dayT: 0.02, flash: 1 });
  check(JSON.stringify(z.st) === JSON.stringify(one.st), 'flash changed state');
  check(JSON.stringify(z.sky.calls[z.sky.calls.length - 1]) === JSON.stringify(one.sky.calls[one.sky.calls.length - 1]), 'flash changed sky.setSun args');
  check(z.env.sun.intensity === one.env.sun.intensity && hex(z.env.sun.color) === hex(one.env.sun.color) &&
    vec(z.env.sun.position).join() === vec(one.env.sun.position).join(), 'flash changed the sun key');
  check(one.env.flash === 1, 'update() wrote env.flash back');
  // clamp + non-numeric
  const hi = run(NewEnv, { dayT: 0.02, flash: 2 }).env, ng = run(NewEnv, { dayT: 0.02, flash: -1 }).env;
  const nan = run(NewEnv, { dayT: 0.02, flash: NaN }).env, str = run(NewEnv, { dayT: 0.02, flash: 'x' }).env;
  check(hi.hemi.intensity === one.env.hemi.intensity && hex(hi.fog.color) === hex(one.env.fog.color), 'flash 2 not clamped to 1');
  check(ng.hemi.intensity === z.env.hemi.intensity && hex(ng.fog.color) === hex(z.env.fog.color), 'flash -1 not clamped to 0');
  check(nan.hemi.intensity === z.env.hemi.intensity && str.hemi.intensity === z.env.hemi.intensity, 'flash NaN/"x" not treated as 0');
  // compose with tune
  const tf = run(NewEnv, { dayT: 0.02, tune: { fillScale: 0.5, fogColorMul: 0.5 }, flash: 1 }).env;
  check(Math.abs(tf.fillMagenta.intensity - 0.55 * 0.5 * 1.8) < 1e-12 && Math.abs(tf.hemi.intensity - 1.95 * 1.8) < 1e-12, 'tune+flash composition wrong');
  check(Math.abs(tf.fog.color.r - (0.028 * 0.5 + 0.5 * (0.78 - 0.028 * 0.5))) < 1e-9, 'fogColorMul must apply before flash lerp');
  // on -> off restore
  const e = run(NewEnv, { dayT: 0.02 }).env;
  const b = [e.hemi.intensity, e.amb.intensity, hex(e.fog.color), e.fillMagenta.intensity];
  e.flash = 0.7; e.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  const m = [e.hemi.intensity, e.amb.intensity, hex(e.fog.color), e.fillMagenta.intensity];
  e.flash = 0; e.update(1 / 60, FOCUS, 10, makeRenderer(), VIEW);
  const a = [e.hemi.intensity, e.amb.intensity, hex(e.fog.color), e.fillMagenta.intensity];
  check(JSON.stringify(b) !== JSON.stringify(m) && JSON.stringify(b) === JSON.stringify(a), 'flash reset did not restore baseline bit-for-bit');
}

// ── 9. 120-frame continuous dynamic sweep (cycleOn, varied focus/field, tune+flash active) ───
let dynBad = 0, dynMaxRho = 0, dynMinRho = 9, dynKeyBad = 0;
{
  const scene = makeScene(), sky = makeSky(), renderer = makeRenderer();
  const field = makeField({ here: (dt, f) => 0.5 + 0.5 * Math.sin(f.z * 0.01), local: (x, z) => 0.5 + 0.5 * Math.sin(x * 0.02 + z * 0.017), amplitude: 0.6, speed: 12, gustEnv: 0.5, dustLoad: 0.4 });
  const env = new NewEnv(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.envTimer = 1e9; env.cycleOn = true; env.dayHold = false; env.dayT = 0.20;
  const f = new THREE.Vector3();
  let st;
  for (let i = 0; i < 120; i++) {
    env.dayT = (0.20 + i / 120 * 0.9) % 1; // walk day -> dusk -> night -> dawn in 120 frames
    f.set(-22 + 30 * Math.sin(i * 0.07), 3, -33.6 + 25 * Math.cos(i * 0.05));
    if (i >= 30 && i < 90) {
      const k = (i - 30) / 60;
      env.tune.nightHemi = 0.6 + 0.8 * k; env.tune.nightAmb = 1.2 - 0.6 * k;
      env.tune.fillScale = 0.5 + 0.8 * Math.sin(k * Math.PI); env.tune.fogScale = 0.85 + 0.4 * k;
      env.tune.fogColorMul = 1 - 0.3 * Math.sin(k * Math.PI);
    } else {
      for (const k of T.TUNE_KEYS) env.tune[k] = 1;
    }
    env.flash = (i % 40 >= 20 && i % 40 < 26) ? Math.sin((i % 40 - 20) / 6 * Math.PI) : 0;
    st = env.update(1 / 60, f, i / 60, renderer, VIEW);
    if (Object.keys(env.state).length !== 15) dynKeyBad++;
    const vals = [env.fog.density, env.fog.color.r, env.fog.color.g, env.fog.color.b, env.sun.intensity, env.sun.color.r,
      env.hemi.intensity, env.amb.intensity, env.fill.intensity, env.fillMagenta.intensity, env.fillCyan.intensity,
      env.fillMagenta.position.x, env.fillMagenta.position.y, env.fillMagenta.position.z,
      env.fillCyan.position.x, env.fillCyan.position.y, env.fillCyan.position.z,
      env.sun.position.x, env.sun.position.y, env.sun.position.z, st.sunDir.x, st.sunDir.y, st.sunDir.z,
      st.dayF, st.nightF, st.duskF, st.stormF, st.sunShade, renderer.clearColor.r, renderer.clearColor.g, renderer.clearColor.b];
    if (!vals.every(Number.isFinite)) dynBad++;
    dynMaxRho = Math.max(dynMaxRho, env.fog.density); dynMinRho = Math.min(dynMinRho, env.fog.density);
  }
  check(dynBad === 0, `${dynBad} non-finite values in 120-frame dynamic sweep`);
  check(dynKeyBad === 0, `state key count changed in ${dynKeyBad}/120 frames`);
  check(dynMinRho >= 0.0006 && dynMaxRho <= 0.060, `dynamic rho range ${dynMinRho}..${dynMaxRho} out of bounds`);
  check(sky.calls.length === 120, 'sky.setSun not called every frame');
}

// ── 10. determinism: repeat the sweep and hash it ───────────────────────────────────────────
const sweep2 = [];
for (const dayT of GRID.slice(0, 8)) sweep2.push(snap(run(NewEnv, { dayT }), true));
const repeatHash1 = crypto.createHash('sha256').update(JSON.stringify(sweep.slice(0, 8).map(r => r.after))).digest('hex');
const repeatHash2 = crypto.createHash('sha256').update(JSON.stringify(sweep2)).digest('hex');
check(repeatHash1 === repeatHash2, 'repeat sweep is not deterministic');

// ── 11. compact R8 -> R9 comparison table ───────────────────────────────────────────────────
const comparison = [];
for (const dayT of [0.02, 0.74, 0.75, 0.7556, 0.313, 0.50]) {
  const row = sweep.find(r => r.dayT === dayT) || { before: snap(run(OrigEnv, { dayT }), false), after: snap(run(NewEnv, { dayT }), true) };
  const pick = o => ({
    dayF: o.dayF, nightF: o.nightF, duskF: o.duskF, fogDensity: o.fogDensity, fogColor: o.fogColor, fogLuma: o.fogLuma,
    hemiIntensity: o.hemiIntensity, hemiSky: o.hemiSky, hemiSkyLuma: o.hemiSkyLuma, hemiGround: o.hemiGround,
    ambIntensity: o.ambIntensity, ambColor: o.ambColor, fillIntensity: o.fillIntensity, fillMagenta: o.fillMagentaIntensity, fillCyan: o.fillCyanIntensity,
    sunIntensity: o.sunIntensity, sunColor: o.sunColor, clock: o.clock,
  });
  comparison.push({ dayT, before: pick(row.before), after: pick(row.after) });
}

const report = {
  module: 'm7 environment.js (R9 v3)', generatedBy: 'scripts/numeric_table.mjs',
  targets: T,
  publicSurface: { ownFieldsOrig: ownA, ownFieldsNew: ownB, addedFields, missingFields, stateKeys: stateKeysB, stateKeyCount: stateKeysB.length, protoMembers: protoB },
  sweep, anchors, stormCases, palette, fillChecks, tuneTable, flashTable, comparison,
  dynamicSweep: { frames: 120, nonFinite: dynBad, stateKeyBad: dynKeyBad, rhoMin: r6(dynMinRho), rhoMax: r6(dynMaxRho) },
  determinism: { repeatHash1, repeatHash2, equal: repeatHash1 === repeatHash2 },
  failures, pass: failures.length === 0,
};
const outFile = path.join(AUDITS, 'environment_numeric_table.json');
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');

// ── console summary ────────────────────────────────────────────────────────────────────────
console.log('=== fog anchors (after, R9; before = R8) ===');
console.log('label  dayT   dayF  duskF nightF |  rho     dRho      110m% 500m% 820m% 900m% 1100m% | beforeRho before1100%');
for (const a of anchors) console.log(`${a.label.padEnd(5)} ${String(a.dayT).padEnd(6)} ${a.dayF.toFixed(2)}  ${a.duskF.toFixed(2)}  ${a.nightF.toFixed(2)}   | ${a.afterRho.toFixed(5)} ${String(a.deltaRho).padEnd(10)} ${String(a.fog110).padStart(5)} ${String(a.fog500).padStart(5)} ${String(a.fog820).padStart(5)} ${String(a.fog900).padStart(5)} ${String(a.fog1100).padStart(6)} | ${a.beforeRho.toFixed(5)} ${String(a.beforeFog1100).padStart(6)}`);
console.log('\n=== before/after comparison (selected) ===');
for (const c of comparison) {
  const b = c.before, a = c.after;
  console.log(`dayT ${String(c.dayT).padEnd(6)} | fog ${b.fogColor} ${b.fogDensity.toFixed(5)} -> ${a.fogColor} ${a.fogDensity.toFixed(5)} | hemi ${b.hemiIntensity.toFixed(2)} -> ${a.hemiIntensity.toFixed(2)} (${b.hemiSky} -> ${a.hemiSky}) | amb ${b.ambIntensity.toFixed(2)} -> ${a.ambIntensity.toFixed(2)} | fills ${b.fillMagenta}/${b.fillCyan} -> ${a.fillMagenta}/${a.fillCyan} | sunI ${b.sunIntensity} -> ${a.sunIntensity}`);
}
console.log('\n=== night palette ===');
console.log(JSON.stringify(palette.night));
console.log('\n=== storm ===');
for (const s of stormCases) console.log(JSON.stringify(s));
console.log('\n=== neon fills ===');
console.log(JSON.stringify(fillChecks));
console.log('\n=== tune table ===');
for (const t of tuneTable) console.log(JSON.stringify(t));
console.log('\n=== flash table ===');
for (const t of flashTable) console.log(JSON.stringify(t));
console.log('\n=== surface ===');
console.log('added fields:', addedFields.join(', ') || '(none)', '| missing:', missingFields.length, '| state keys equal:', JSON.stringify(stateKeysA) === JSON.stringify(stateKeysB), '| count:', stateKeysB.length, '| tune:', Object.keys(envB.tune).join(','), '| flash:', envB.flash);
console.log('dynamic 120f:', JSON.stringify(report.dynamicSweep), '| determinism:', repeatHash1 === repeatHash2, repeatHash1.slice(0, 16));
console.log(`\nFAILURES: ${failures.length}`);
for (const f of failures) console.log('  - ' + f);
console.log(report.pass ? 'M7_R9_NUMERIC_PASS' : 'M7_R9_NUMERIC_FAIL');
process.exit(report.pass ? 0 : 1);
