// m11 numeric/behavioural audit for out/environment.js against the shipped src/world/environment.js.
// Stages both modules in scripts/.load/ (rewriting only the noise import), runs them headlessly with
// a deterministic stub field/sky/renderer, and writes audits/environment_numeric_table.json.
// Usage: node .ultramath/smy2g33zh/m11/scripts/numeric_table.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import crypto from 'node:crypto';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const REPO = path.resolve(OUT, '../../..');
const LOAD = path.join(HERE, '.load');
const AUDITS = path.join(OUT, 'audits');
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

const origMod = await stage('orig', path.join(REPO, 'src/world/environment.js'));
const newMod = await stage('new', path.join(OUT, 'out/environment.js'));
const OrigEnv = origMod.Environment;
const NewEnv = newMod.Environment;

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

function run(Env, { dayT = 0.313, storm = {}, frames = 8, dt = 1 / 60, viewDir = VIEW, elapsed0 = 10 } = {}) {
  const scene = makeScene();
  const sky = makeSky();
  const field = makeField(storm);
  const renderer = makeRenderer();
  const env = new Env(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9; // skip PMREM (needs a GL context)
  let st;
  for (let i = 0; i < frames; i++) st = env.update(dt, FOCUS, elapsed0 + i * dt, renderer, viewDir);
  return { env, st, scene, sky, field, renderer };
}

const lin = c => [+c.r.toFixed(4), +c.g.toFixed(4), +c.b.toFixed(4)];
const vec = v => [+v.x.toFixed(4), +v.y.toFixed(4), +v.z.toFixed(4)];
const hex = c => '#' + c.getHexString().toUpperCase();
const r5 = v => +v.toFixed(5);
const r4 = v => +v.toFixed(4);
function snap(r, isNew) {
  const e = r.env, s = r.st;
  const o = {
    dayT: r4(e.dayT), clock: s.clock,
    dayF: r5(s.dayF), nightF: r5(s.nightF), duskF: r5(s.duskF), stormF: r5(s.stormF), sunShade: r5(s.sunShade),
    sunDir: vec(s.sunDir), moonDir: vec(e.moonDir),
    fogDensity: +e.fog.density.toFixed(6), fogColor: hex(e.fog.color), fogLinear: lin(e.fog.color),
    clearColor: hex(r.renderer.clearColor),
    sunIntensity: +e.sun.intensity.toFixed(4), sunColor: hex(e.sun.color), sunLinear: lin(e.sun.color),
    sunPos: vec(e.sun.position), sunTarget: vec(e.sun.target.position),
    hemiIntensity: +e.hemi.intensity.toFixed(4), hemiSky: hex(e.hemi.color), hemiSkyLinear: lin(e.hemi.color),
    hemiGround: hex(e.hemi.groundColor), hemiGroundLinear: lin(e.hemi.groundColor),
    ambIntensity: +e.amb.intensity.toFixed(4), ambColor: hex(e.amb.color), ambLinear: lin(e.amb.color),
    fillIntensity: +e.fill.intensity.toFixed(4), fillColor: hex(e.fill.color),
    streetLevel: +r.scene.getObjectByName('terrain').userData.streetLevel.value.toFixed(4),
    streetLight: +r.scene.getObjectByName('street-lights').material.uniforms.uLight.value.toFixed(4),
    skyCall: r.sky.calls[r.sky.calls.length - 1].map(v => (typeof v === 'number' ? +v.toFixed(6) : v)),
  };
  if (isNew) {
    o.fillMagentaIntensity = +e.fillMagenta.intensity.toFixed(4);
    o.fillCyanIntensity = +e.fillCyan.intensity.toFixed(4);
    o.fillMagentaPos = vec(e.fillMagenta.position); o.fillCyanPos = vec(e.fillCyan.position);
  }
  return o;
}

const failures = [];
function check(cond, msg) { if (!cond) failures.push(msg); return !!cond; }
const eq = (a, b, tol = 1e-9) => (typeof a === 'number' && typeof b === 'number') ? Math.abs(a - b) <= tol : a === b;

// ── 1. sweep: state / downstream contract parity + before/after table ────────────────────────
const sweep = [];
for (const dayT of GRID) {
  const ro = run(OrigEnv, { dayT });
  const rn = run(NewEnv, { dayT });
  const so = snap(ro, false), sn = snap(rn, true);
  sweep.push({ dayT, before: so, after: sn });
  for (const k of ['dayT', 'clock', 'dayF', 'nightF', 'duskF', 'stormF', 'sunShade', 'sunDir', 'moonDir',
    'sunIntensity', 'sunPos', 'sunTarget', 'hemiIntensity', 'ambIntensity', 'fillIntensity',
    'streetLevel', 'streetLight']) {
    check(eq(so[k], sn[k], 1e-9) || JSON.stringify(so[k]) === JSON.stringify(sn[k]), `sweep ${dayT} mismatch on ${k}: ${JSON.stringify(so[k])} vs ${JSON.stringify(sn[k])}`);
  }
  check(JSON.stringify(so.skyCall) === JSON.stringify(sn.skyCall), `sky.setSun args differ at dayT ${dayT}`);
  check(sn.sunColor !== undefined && sn.hemiSky !== undefined, 'snapshot missing');
}

// ── 2. public surface parity ─────────────────────────────────────────────────────────────────
const sceneA = makeScene(), sceneB = makeScene();
const envA = new OrigEnv(sceneA, makeSky(), { shadow: 1024 }, makeField());
const envB = new NewEnv(sceneB, makeSky(), { shadow: 1024 }, makeField());
const ownA = Object.keys(envA), ownB = Object.keys(envB);
const missingFields = ownA.filter(k => !(k in envB));
const stateKeysA = Object.keys(envA.state).sort(), stateKeysB = Object.keys(envB.state).sort();
const addedFields = ownB.filter(k => !(k in envA));
const protoA = Object.getOwnPropertyNames(Object.getPrototypeOf(envA)).sort();
const protoB = Object.getOwnPropertyNames(Object.getPrototypeOf(envB)).sort();
const getterOK = envB.weather === 'clear' && (() => { envB.toggleWeather(); const w = envB.weather; envB.toggleWeather(); return w === 'storm' && envB.weather === 'clear'; })();
envB.forceNight(); const forceNightOK = envB.dayT === 0.02;
check(missingFields.length === 0, 'missing public fields: ' + missingFields.join(','));
check(JSON.stringify(stateKeysA) === JSON.stringify(stateKeysB), 'state key set changed: ' + stateKeysA + ' vs ' + stateKeysB);
check(protoA.every(k => protoB.includes(k)), 'missing prototype members: ' + protoA.filter(k => !protoB.includes(k)));
check(getterOK, 'weather getter / toggleWeather contract broken');
check(forceNightOK, 'forceNight contract broken');
envB.envTimer = 1e9;
check(envB.state === envB.update(1 / 60, FOCUS, 0, makeRenderer(), VIEW), 'update() must return this.state');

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

// ── 3. fog visibility anchors ────────────────────────────────────────────────────────────────
const fogFrac = (rho, d) => 1 - Math.exp(-((d * rho) ** 2));
const canonical = [
  ['night', 0.02], ['night', 0.05], ['dusk', 0.74], ['dusk', 0.7468], ['dusk', 0.75],
  ['dusk', 0.7556], ['dusk', 0.758], ['day', 0.295], ['day', 0.313], ['day', 0.40], ['day', 0.50], ['day', 0.60], ['day', 0.70],
];
const anchors = [];
for (const [label, dayT] of canonical) {
  const rn = run(NewEnv, { dayT });
  const ro = run(OrigEnv, { dayT });
  const rho = rn.env.fog.density;
  anchors.push({
    label, dayT, dayF: r5(rn.st.dayF), duskF: r5(rn.st.duskF), nightF: r5(rn.st.nightF),
    beforeRho: +ro.env.fog.density.toFixed(6), afterRho: +rho.toFixed(6),
    fog110: +(fogFrac(rho, 110) * 100).toFixed(1), fog500: +(fogFrac(rho, 500) * 100).toFixed(1),
    fog820: +(fogFrac(rho, 820) * 100).toFixed(1), fog900: +(fogFrac(rho, 900) * 100).toFixed(1),
  });
}
for (const a of anchors) {
  if (a.label === 'night') {
    check(a.afterRho >= 0.0011 && a.afterRho <= 0.0014, `night rho ${a.afterRho} outside [0.0011,0.0014] (dayT ${a.dayT})`);
    check(a.fog500 >= 25 && a.fog500 <= 35, `night fog500 ${a.fog500}% outside 25-35% (dayT ${a.dayT})`);
    check(a.fog820 >= 62 && a.fog820 <= 76, `night fog820 ${a.fog820}% not ~70% (dayT ${a.dayT})`);
  }
  if (a.label === 'dusk') {
    check(a.afterRho >= 0.0018 && a.afterRho <= 0.0022, `dusk rho ${a.afterRho} outside [0.0018,0.0022] (dayT ${a.dayT})`);
  }
  if (a.label === 'day') {
    check(a.afterRho >= 0.0026 && a.afterRho <= 0.0032, `day rho ${a.afterRho} outside [0.0026,0.0032] (dayT ${a.dayT})`);
    if (a.afterRho >= 0.0029) check(a.fog110 >= 8 && a.fog110 <= 20, `day fog110 ${a.fog110}% outside 8-20% (dayT ${a.dayT})`);
  }
}

// ── 4. storm additive term ───────────────────────────────────────────────────────────────────
const stormCases = [];
for (const [label, here, local, viewDir] of [['full+view', 1, 1, VIEW], ['full-noview', 1, 1, null], ['half+view', 0.5, 0.5, VIEW]]) {
  const clear = run(NewEnv, { dayT: 0.02, viewDir });
  const storm = run(NewEnv, { dayT: 0.02, viewDir, storm: { here, local, amplitude: here, speed: 18, gustEnv: 0.8, dustLoad: 0.7 } });
  const ro = run(OrigEnv, { dayT: 0.02, viewDir, storm: { here, local, amplitude: here, speed: 18, gustEnv: 0.8, dustLoad: 0.7 } });
  const add = +(storm.env.fog.density - clear.env.fog.density).toFixed(6);
  stormCases.push({ label, here, stormF: r5(storm.st.stormF), clearRho: +clear.env.fog.density.toFixed(6), stormRho: +storm.env.fog.density.toFixed(6), additive: add, origStormRho: +ro.env.fog.density.toFixed(6), stormFogColor: hex(storm.env.fog.color), stormSunShade: r5(storm.st.sunShade) });
  if (here === 1) check(add >= 0.012, `storm additive ${add} < 0.012 (${label})`);
  // storm state parity with original: stormF & sunShade identical
  check(eq(r5(ro.st.stormF), r5(storm.st.stormF)) && eq(Math.round(ro.st.sunShade * 1e5), Math.round(storm.st.sunShade * 1e5)), `storm state differs from original (${label})`);
}
// daytime dust-storm sun-path shading parity (el high, local dust)
{
  const o = run(OrigEnv, { dayT: 0.313, storm: { here: 0.7, local: 0.8, amplitude: 0.8, speed: 15, gustEnv: 0.6, dustLoad: 0.5 } });
  const n = run(NewEnv, { dayT: 0.313, storm: { here: 0.7, local: 0.8, amplitude: 0.8, speed: 15, gustEnv: 0.6, dustLoad: 0.5 } });
  check(Math.abs(o.env.sunShade - n.env.sunShade) < 1e-12, 'daytime storm sunShade differs from original');
  check(Math.abs(o.env.sun.intensity - n.env.sun.intensity) < 1e-9, 'daytime storm sun intensity differs from original');
}

// ── 5. neon counter-fill checks ──────────────────────────────────────────────────────────────
const fillChecks = {};
{
  const night = run(NewEnv, { dayT: 0.02 });
  const day = run(NewEnv, { dayT: 0.313 });
  const noon = run(NewEnv, { dayT: 0.5 });
  const dusk = run(NewEnv, { dayT: 0.75 });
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
  fillChecks.dusk = { dayT: 0.75, magenta: +dusk.env.fillMagenta.intensity.toFixed(4), cyan: +dusk.env.fillCyan.intensity.toFixed(4), nightF: r5(dusk.st.nightF), duskF: r5(dusk.st.duskF) };
  fillChecks.day = { dayT: 0.313, magenta: +D.fillMagenta.intensity.toFixed(4), cyan: +D.fillCyan.intensity.toFixed(4) };
  fillChecks.noon = { dayT: 0.5, magenta: +noon.env.fillMagenta.intensity.toFixed(4), cyan: +noon.env.fillCyan.intensity.toFixed(4) };
  check(N.fillMagenta.intensity >= 0.5 && N.fillMagenta.intensity <= 0.9, `night magenta fill ${N.fillMagenta.intensity} outside [0.5,0.9]`);
  check(N.fillCyan.intensity >= 0.5 && N.fillCyan.intensity <= 0.9, `night cyan fill ${N.fillCyan.intensity} outside [0.5,0.9]`);
  check(dotKey < -0.5, `magenta fill is not opposite the key (dot=${dotKey.toFixed(3)})`);
  check(dotKeyCyan < -0.5, `cyan fill is not on the opposite hemisphere (dot=${dotKeyCyan.toFixed(3)})`);
  check(D.fillMagenta.intensity === 0 && D.fillCyan.intensity === 0, 'day fills should be 0');
  check(noon.env.fillMagenta.intensity === 0 && noon.env.fillCyan.intensity === 0, 'noon fills should be 0');
  // linear tracking with nightF: samples must be monotone in nightF over the dusk->night sweep
  let lastN = -1, lastM = -1, mono = true;
  for (const t of [0.75, 0.7556, 0.758, 0.76, 0.77, 0.78, 0.82, 0.9, 0.02]) {
    const r = run(NewEnv, { dayT: t });
    const m = r.env.fillMagenta.intensity;
    if (m + 1e-12 < lastM) mono = false;
    lastM = m; lastN = r.st.nightF;
  }
  fillChecks.monotoneInNightF = mono;
  check(mono, 'fill intensities must rise monotonically with nightF');
}

// ── 6. 120-frame continuous dynamic sweep (cycleOn, varied focus/field) ─────────────────────
let dynBad = 0, dynMaxRho = 0, dynMinRho = 9;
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
    st = env.update(1 / 60, f, i / 60, renderer, VIEW);
    const vals = [env.fog.density, env.fog.color.r, env.fog.color.g, env.fog.color.b, env.sun.intensity, env.sun.color.r,
      env.hemi.intensity, env.amb.intensity, env.fill.intensity, env.fillMagenta.intensity, env.fillCyan.intensity,
      env.fillMagenta.position.x, env.fillMagenta.position.y, env.fillMagenta.position.z,
      env.fillCyan.position.x, env.fillCyan.position.y, env.fillCyan.position.z,
      env.sun.position.x, env.sun.position.y, env.sun.position.z, st.sunDir.x, st.sunDir.y, st.sunDir.z,
      st.dayF, st.nightF, st.duskF, st.stormF, st.sunShade, renderer.clearColor.r];
    if (!vals.every(Number.isFinite)) dynBad++;
    dynMaxRho = Math.max(dynMaxRho, env.fog.density); dynMinRho = Math.min(dynMinRho, env.fog.density);
  }
  check(dynBad === 0, `${dynBad} non-finite values in 120-frame dynamic sweep`);
  check(dynMinRho >= 0.0012 && dynMaxRho <= 0.060, `dynamic rho range ${dynMinRho}..${dynMaxRho} out of bounds`);
  check(sky.calls.length === 120, 'sky.setSun not called every frame');
}

// ── 7. determinism: repeat the sweep and hash it ────────────────────────────────────────────
const sweep2 = [];
for (const dayT of GRID.slice(0, 8)) sweep2.push(snap(run(NewEnv, { dayT }), true));
const repeatHash1 = crypto.createHash('sha256').update(JSON.stringify(sweep.slice(0, 8).map(r => r.after))).digest('hex');
const repeatHash2 = crypto.createHash('sha256').update(JSON.stringify(sweep2)).digest('hex');
check(repeatHash1 === repeatHash2, 'repeat sweep is not deterministic');

const report = {
  module: 'm11 environment.js', generatedBy: 'scripts/numeric_table.mjs',
  publicSurface: { ownFieldsOrig: ownA, ownFieldsNew: ownB, addedFields, missingFields, stateKeys: stateKeysB, protoMembers: protoB },
  sweep, anchors, stormCases, fillChecks,
  dynamicSweep: { frames: 120, nonFinite: dynBad, rhoMin: +dynMinRho.toFixed(6), rhoMax: +dynMaxRho.toFixed(6) },
  determinism: { repeatHash1, repeatHash2, equal: repeatHash1 === repeatHash2 },
  failures, pass: failures.length === 0,
};
const outFile = path.join(AUDITS, 'environment_numeric_table.json');
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');

// ── console summary ────────────────────────────────────────────────────────────────────────
console.log('=== fog anchors (after) ===');
console.log('label  dayT   dayF  duskF nightF |  rho    110m% 500m% 820m% 900m% | beforeRho');
for (const a of anchors) console.log(`${a.label.padEnd(5)} ${String(a.dayT).padEnd(6)} ${a.dayF.toFixed(2)}  ${a.duskF.toFixed(2)}  ${a.nightF.toFixed(2)}   | ${a.afterRho.toFixed(5)} ${String(a.fog110).padStart(5)} ${String(a.fog500).padStart(5)} ${String(a.fog820).padStart(5)} ${String(a.fog900).padStart(5)} | ${a.beforeRho.toFixed(5)}`);
console.log('\n=== before/after at selected dayT ===');
console.log('dayT   | before fog# / rho       sun#    sunI  hemiSky# / grnd#         ambI | after fog# / rho        sun#    sunI  hemiSky# / grnd#         ambI  fills(m,c)');
for (const dayT of [0.02, 0.313, 0.75, 0.7556, 0.5]) {
  const row = sweep.find(r => r.dayT === dayT);
  const b = row.before, a = row.after;
  console.log(`${String(dayT).padEnd(6)} | ${b.fogColor} ${b.fogDensity.toFixed(5)} ${b.sunColor} ${b.sunIntensity.toFixed(2)} ${b.hemiSky} ${b.hemiGround} ${b.ambIntensity.toFixed(2)} | ${a.fogColor} ${a.fogDensity.toFixed(5)} ${a.sunColor} ${a.sunIntensity.toFixed(2)} ${a.hemiSky} ${a.hemiGround} ${a.ambIntensity.toFixed(2)}  ${a.fillMagentaIntensity.toFixed(2)},${a.fillCyanIntensity.toFixed(2)}`);
}
console.log('\n=== storm ===');
for (const s of stormCases) console.log(JSON.stringify(s));
console.log('\n=== neon fills ===');
console.log(JSON.stringify(fillChecks));
console.log('\n=== surface ===');
console.log('added fields:', addedFields.join(', '), '| missing:', missingFields.length, '| state keys equal:', JSON.stringify(stateKeysA) === JSON.stringify(stateKeysB));
console.log('dynamic 120f:', JSON.stringify(report.dynamicSweep), '| determinism:', repeatHash1 === repeatHash2);
console.log(`\nFAILURES: ${failures.length}`);
for (const f of failures) console.log('  - ' + f);
console.log(report.pass ? 'M11_NUMERIC_PASS' : 'M11_NUMERIC_FAIL');
process.exit(report.pass ? 0 : 1);
