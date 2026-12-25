// m1 (R10) integration check: out/environment.js and the frozen R9 baseline driven by the REAL
// src/world/sky.js (createSky) and src/world/storm.js (StormField), headless.
// Covers: five pinned scenarios x 40 frames (finite + R9 parity of state/sun/moon/sky uniforms),
// 24-point dayT parity with the real sky, tune knobs against the real sky uniforms, stormLift
// on a real pinned storm front. Writes audits/integration_real_deps.json.
// Usage: node scripts/integration_real_deps.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/world/storm.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const BASE = path.join(HERE, '.load/int');
mkdirSync(path.join(BASE, 'world'), { recursive: true });
mkdirSync(path.join(BASE, 'utils'), { recursive: true });
writeFileSync(path.join(BASE, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/sky.mjs'), readFileSync(path.join(REPO, 'src/world/sky.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/storm.mjs'), readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/environment.mjs'), readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/environment_r9.mjs'), readFileSync(path.join(MEMBER, 'scripts/baseline_r9_environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
const imp = f => import(pathToFileURL(path.join(BASE, f)).href);
const { createSky } = await imp('world/sky.mjs');
const { StormField } = await imp('world/storm.mjs');
const { Environment } = await imp('world/environment.mjs');
const { Environment: EnvironmentR9 } = await imp('world/environment_r9.mjs');

const failures = [];
const check = (c, m) => { if (!c) failures.push(m); return !!c; };
const FOCUS = new THREE.Vector3(-22, 3, -33.6);
const VIEW = new THREE.Vector3(0.3, 0, -0.95).normalize();
function makeScene() {
  const scene = new THREE.Scene();
  const terrain = new THREE.Object3D(); terrain.name = 'terrain'; terrain.userData.streetLevel = { value: 0 }; scene.add(terrain);
  const lights = new THREE.Object3D(); lights.name = 'street-lights'; lights.material = { uniforms: { uLight: { value: 0 } } }; scene.add(lights);
  return scene;
}
const finiteArr = a => a.every(Number.isFinite);
const fogFrac = (rho, d) => 1 - Math.exp(-((d * rho) ** 2));
const hx = c => '#' + c.getHexString().toUpperCase();

const scenarios = [
  { name: 'calm_night', dayT: 0.02, pin: ['calm', FOCUS, 150, 0.4], tune: null },
  { name: 'calm_dusk', dayT: 0.74, pin: ['calm', FOCUS, 150, 0.4], tune: null },
  { name: 'calm_day', dayT: 0.313, pin: ['calm', FOCUS, 150, 0.4], tune: null },
  { name: 'peak_night', dayT: 0.02, pin: ['peak', FOCUS, -50, 0.7], tune: null },
  { name: 'front_day', dayT: 0.313, pin: ['front', FOCUS, -30, 0.7], tune: null },
  { name: 'front_night_stormLift0', dayT: 0.02, pin: ['front', FOCUS, -80, 0.7], tune: { stormLift: 0 } },
  { name: 'front_night_stormLift1', dayT: 0.02, pin: ['front', FOCUS, -80, 0.7], tune: null },
  { name: 'front_night_warm', dayT: 0.02, pin: ['front', FOCUS, -80, 0.7], tune: { nightKeyWarm: 0.5, nightFillWarm: 0.5 } },
];
const results = [];
let stormPair = null;
for (const sc of scenarios) {
  const scene = makeScene();
  const sky = createSky(scene);
  const field = new StormField(() => 0);
  field.pin(...sc.pin);
  const env = new Environment(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = sc.dayT; env.envTimer = 1e9;
  if (sc.tune) Object.assign(env.tune, sc.tune);
  const renderer = { setClearColor() {} };
  let st; let bad = 0;
  const u = sky.mat.uniforms;
  const calls = [];
  const origSetSun = sky.setSun.bind(sky);
  sky.setSun = (...a) => { calls.push(a.map(x => (typeof x === 'number' ? x : x && x.x !== undefined ? [x.x, x.y, x.z] : x))); return origSetSun(...a); };
  for (let i = 0; i < 40; i++) {
    st = env.update(1 / 60, FOCUS, 100 + i / 60, renderer, VIEW);
    const vals = [u.uSunDir.value.x, u.uSunDir.value.y, u.uSunDir.value.z, u.uMoonDir.value.x, u.uMoonDir.value.y, u.uMoonDir.value.z,
      u.uMoonF.value, u.uDay.value, u.uDayRaw.value, u.uStorm.value, u.uTime.value,
      env.fog.density, env.fog.color.r, env.fog.color.g, env.fog.color.b, env.sun.intensity, env.hemi.intensity,
      env.amb.intensity, env.fill.intensity, env.fillMagenta.intensity, env.fillCyan.intensity,
      st.dayF, st.nightF, st.duskF, st.stormF, st.sunShade, st.stormAmp, st.stormSpeed, st.stormGust, st.stormLoad, st.stormEta];
    if (!finiteArr(vals)) bad++;
  }
  const rho = env.fog.density;
  const row = {
    name: sc.name, dayT: sc.dayT, bad, tune: env.tune,
    state: { dayF: +st.dayF.toFixed(4), nightF: +st.nightF.toFixed(4), duskF: +st.duskF.toFixed(4), stormF: +st.stormF.toFixed(4), stormPhase: st.stormPhase, stormAmp: +st.stormAmp.toFixed(3), sunShade: +st.sunShade.toFixed(4), clock: st.clock },
    sky: { uDay: +u.uDay.value.toFixed(4), uDayRaw: +u.uDayRaw.value.toFixed(4), uStorm: +u.uStorm.value.toFixed(4), uMoonF: +u.uMoonF.value.toFixed(4) },
    fog: { density: +rho.toFixed(7), hex: hx(env.fog.color), fog500: +(fogFrac(rho, 500) * 100).toFixed(2), fog820: +(fogFrac(rho, 820) * 100).toFixed(2), fog1100: +(fogFrac(rho, 1100) * 100).toFixed(2) },
    lights: { sun: +env.sun.intensity.toFixed(5), hemi: +env.hemi.intensity.toFixed(5), amb: +env.amb.intensity.toFixed(5), fill: +env.fill.intensity.toFixed(5), magenta: +env.fillMagenta.intensity.toFixed(5), cyan: +env.fillCyan.intensity.toFixed(5) },
    colors: { hemiHex: hx(env.hemi.color), ambHex: hx(env.amb.color), magHex: hx(env.fillMagenta.color), cyaHex: hx(env.fillCyan.color), sunHex: hx(env.sun.color) },
    skyCall: calls.length,
  };
  results.push(row);
  check(bad === 0, `${sc.name}: ${bad} frames with non-finite values`);
  check(calls.length === 40, `${sc.name}: sky.setSun called ${calls.length} times`);
  if (sc.name === 'calm_night') {
    check(u.uMoonF.value > 0.9 && u.uStorm.value < 0.05, 'calm night sky uniforms off');
    check(rho === 0.00105, `calm night rho ${rho} != 0.00105`);
    check(row.fog.hex === '#37354F', `calm night fog hex ${row.fog.hex} != #37354F`);
    check(Math.abs(env.hemi.intensity - 1.95) < 1e-9 && Math.abs(env.amb.intensity - 0.44) < 1e-15, 'calm night hemi/amb != 1.95/0.44');
    check(Math.abs(env.fillMagenta.intensity - 0.55) < 1e-12 && Math.abs(env.fillCyan.intensity - 0.42) < 1e-12, 'calm night fills != 0.55/0.42');
    check(row.colors.hemiHex === '#5B6C89' && row.colors.magHex === '#FF69C5' && row.colors.cyaHex === '#59EAF8', 'calm night v4 palette colours wrong: ' + JSON.stringify(row.colors));
    check(env.tune.nightKeyWarm === 0 && env.tune.nightFillWarm === 0 && env.tune.stormLift === 1, 'new tune defaults changed by update');
  }
  if (sc.name === 'calm_day') {
    check(rho === 0.0028, `calm day rho ${rho} != 0.0028`);
    check(env.fillMagenta.intensity === 0 && env.fillCyan.intensity === 0, 'calm day fills must be 0');
    check(row.fog.hex === '#C29D87' && row.colors.hemiHex === '#A0C5E2' && row.colors.ambHex === '#899EB3', 'calm day palette changed: ' + JSON.stringify(row.colors));
  }
  if (sc.name === 'calm_dusk') {
    check(Math.abs(rho - 0.00175) < 1e-6, `calm dusk rho ${rho} != 0.00175`);
    check(row.fog.hex === '#C56F84' && row.colors.hemiHex === '#AD8BB2', 'calm dusk palette changed: ' + row.fog.hex + ' ' + row.colors.hemiHex);
  }
  if (sc.name === 'front_night_stormLift1') stormPair = stormPair || {};
  if (sc.name === 'front_night_stormLift0') stormPair = { ...(stormPair || {}), lift0: row };
  if (sc.name === 'front_night_stormLift1') stormPair.lift1 = row;
  if (sc.name === 'front_night_warm') stormPair.warm = row;
}
if (stormPair && stormPair.lift0 && stormPair.lift1) {
  const g = stormPair.lift1.fog.density === stormPair.lift0.fog.density &&
    Math.abs(stormPair.lift1.fog.hex && (parseInt(stormPair.lift1.fog.hex.slice(1, 3), 16) / Math.max(1, parseInt(stormPair.lift0.fog.hex.slice(1, 3), 16)) - 1.5)) < 0.5;
  check(stormPair.lift1.fog.density === stormPair.lift0.fog.density, 'stormLift must not change fog density');
  check(stormPair.lift1.lights.hemi > stormPair.lift0.lights.hemi * 1.2, 'stormLift should lift hemi by >= 1.2x on the real storm front');
  check(stormPair.warm && stormPair.warm.fog.density === stormPair.lift1.fog.density, 'warm knobs must not change storm fog density');
  check(stormPair.warm && stormPair.warm.lights.hemi === stormPair.lift1.lights.hemi, 'warm knobs must not change storm hemi intensity');
}

// 24-point parity with the real sky: instantiate baseline and new, compare sky uniform values +
// state + sun/moonDir at each dayT (calm field, same elapsed).
{
  const GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74,
    0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999];
  let bad = 0, cmp = 0;
  for (const dayT of GRID) {
    const runOne = (EnvClass) => {
      const scene = makeScene(); const sky = createSky(scene); const field = new StormField(() => 0); field.pin('calm', FOCUS, 150, 0.4);
      const env = new EnvClass(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
      env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
      const renderer = { setClearColor() {} }; let st;
      for (let i = 0; i < 3; i++) st = env.update(1 / 60, FOCUS, 50 + i / 60, renderer, VIEW);
      const u = sky.mat.uniforms;
      return { env, st, u, sky };
    };
    const a = runOne(EnvironmentR9), b = runOne(Environment);
    const keys = ['uSunDir', 'uMoonDir', 'uMoonF', 'uDay', 'uDayRaw', 'uStorm'];
    for (const k of keys) {
      const va = a.u[k].value, vb = b.u[k].value;
      const same = (va && va.x !== undefined) ? (va.x === vb.x && va.y === vb.y && va.z === vb.z) : va === vb;
      cmp++; if (!same) bad++;
    }
    for (const k of ['uGlowW', 'uShow', 'uFlash']) { cmp++; if (a.u[k].value !== b.u[k].value) bad++; }
    for (const k of Object.keys(a.st)) { cmp++; if (a.st[k] !== b.st[k] && JSON.stringify(a.st[k]) !== JSON.stringify(b.st[k])) bad++; }
    cmp += 4;
    if (a.env.sun.intensity !== b.env.sun.intensity || hx(a.env.sun.color) !== hx(b.env.sun.color)) bad++;
    if (a.env.moonDir.x !== b.env.moonDir.x || a.env.moonDir.y !== b.env.moonDir.y || a.env.moonDir.z !== b.env.moonDir.z) bad++;
    if (a.env.sun.position.x !== b.env.sun.position.x || a.env.sun.position.y !== b.env.sun.position.y || a.env.sun.position.z !== b.env.sun.position.z) bad++;
    if (a.env.fill.intensity !== b.env.fill.intensity || hx(a.env.fill.color) !== hx(b.env.fill.color)) bad++;
  }
  check(bad === 0, `real-sky 24-point parity: ${bad}/${cmp} values differ`);
  var realSkyParity = { grid: GRID.length, comparisons: cmp, mismatches: bad };
}

const out = { tool: 'm1 integration_real_deps.mjs', ok: failures.length === 0, failures, scenarios: results, realSkyParity };
mkdirSync(path.join(MEMBER, 'audits'), { recursive: true });
writeFileSync(path.join(MEMBER, 'audits', 'integration_real_deps.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok: out.ok, failures, scenarios: results.map(r => r.name + ':' + r.fog.hex + '/stormF' + r.state.stormF), realSkyParity }));
if (failures.length) process.exit(1);
