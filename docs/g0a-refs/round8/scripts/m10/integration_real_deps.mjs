// m10 (R8) integration check: out/environment.js driven by the REAL src/world/sky.js (createSky)
// and src/world/storm.js (StormField), headless. Storm scenarios are pinned so the run is
// deterministic. Writes audits/integration_real_deps.json.
// Usage: node .ultramath/smy2ic203/m10/scripts/integration_real_deps.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const REPO = path.resolve(OUT, '../../..');
const BASE = path.join(HERE, '.load/int');
mkdirSync(path.join(BASE, 'world'), { recursive: true });
mkdirSync(path.join(BASE, 'utils'), { recursive: true });
writeFileSync(path.join(BASE, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/sky.mjs'), readFileSync(path.join(REPO, 'src/world/sky.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/storm.mjs'), readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/environment.mjs'), readFileSync(path.join(OUT, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
const imp = f => import(pathToFileURL(path.join(BASE, f)).href);
const { createSky } = await imp('world/sky.mjs');
const { StormField } = await imp('world/storm.mjs');
const { Environment } = await imp('world/environment.mjs');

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

const scenarios = [
  { name: 'calm_night', dayT: 0.02, pin: ['calm', FOCUS, 150, 0.4] },
  { name: 'calm_dusk', dayT: 0.75, pin: ['calm', FOCUS, 150, 0.4] },
  { name: 'calm_day', dayT: 0.313, pin: ['calm', FOCUS, 150, 0.4] },
  { name: 'peak_night', dayT: 0.02, pin: ['peak', FOCUS, -50, 0.7] },
  { name: 'front_day', dayT: 0.313, pin: ['front', FOCUS, -30, 0.7] },
];
const results = [];
for (const sc of scenarios) {
  const scene = makeScene();
  const sky = createSky(scene);
  const field = new StormField(() => 0);
  field.pin(...sc.pin);
  const env = new Environment(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = sc.dayT; env.envTimer = 1e9;
  const renderer = { setClearColor() {} };
  let st; let bad = 0;
  for (let i = 0; i < 40; i++) {
    st = env.update(1 / 60, FOCUS, 100 + i / 60, renderer, VIEW);
    const u = sky.mat.uniforms;
    const vals = [u.uSunDir.value.x, u.uSunDir.value.y, u.uSunDir.value.z, u.uMoonDir.value.x, u.uMoonDir.value.y, u.uMoonDir.value.z,
      u.uMoonF.value, u.uDay.value, u.uDayRaw.value, u.uStorm.value, u.uTime.value,
      env.fog.density, env.fog.color.r, env.fog.color.g, env.fog.color.b, env.sun.intensity, env.hemi.intensity,
      env.amb.intensity, env.fill.intensity, env.fillMagenta.intensity, env.fillCyan.intensity,
      st.dayF, st.nightF, st.duskF, st.stormF, st.sunShade, st.stormAmp, st.stormSpeed, st.stormGust, st.stormLoad, st.stormEta];
    if (!finiteArr(vals)) bad++;
  }
  const u = sky.mat.uniforms;
  const row = {
    name: sc.name, dayT: sc.dayT, bad,
    state: { dayF: +st.dayF.toFixed(4), nightF: +st.nightF.toFixed(4), duskF: +st.duskF.toFixed(4), stormF: +st.stormF.toFixed(4), stormPhase: st.stormPhase, stormAmp: +st.stormAmp.toFixed(3), sunShade: +st.sunShade.toFixed(4), clock: st.clock, sunDir: st.sunDir.toArray().map(v => +v.toFixed(4)) },
    sky: { uDay: +u.uDay.value.toFixed(4), uDayRaw: +u.uDayRaw.value.toFixed(4), uStorm: +u.uStorm.value.toFixed(4), uMoonF: +u.uMoonF.value.toFixed(4), uMoonDir: u.uMoonDir.value.toArray().map(v => +v.toFixed(4)), uSunDir: u.uSunDir.value.toArray().map(v => +v.toFixed(4)) },
    fog: { density: +env.fog.density.toFixed(5), hex: '#' + env.fog.color.getHexString().toUpperCase() },
    lights: { sun: +env.sun.intensity.toFixed(3), hemi: +env.hemi.intensity.toFixed(3), amb: +env.amb.intensity.toFixed(3), fill: +env.fill.intensity.toFixed(3), magenta: +env.fillMagenta.intensity.toFixed(3), cyan: +env.fillCyan.intensity.toFixed(3) },
  };
  results.push(row);
  check(bad === 0, `${sc.name}: ${bad} frames with non-finite values`);
  check(st.clock === `${String(Math.floor((sc.dayT * 24) % 24)).padStart(2, '0')}:${String(Math.floor((sc.dayT * 24 * 60) % 60)).padStart(2, '0')}`, `${sc.name}: clock mismatch`);
  if (sc.name === 'calm_night') {
    check(u.uMoonF.value > 0.9, 'calm night uMoonF should be ~nightF');
    check(u.uStorm.value < 0.05, 'calm night uStorm should be ~0');
    check(Math.abs(env.fog.density - 0.00095) < 1e-12, `calm night fog density ${env.fog.density} != 0.00095`);
    check(Math.abs(env.fillMagenta.intensity - 0.95) < 1e-9 && Math.abs(env.fillCyan.intensity - 0.72) < 1e-9, 'calm night fills != 0.95/0.72');
    check(Math.abs(env.hemi.intensity - 2.36) < 1e-9 && Math.abs(env.amb.intensity - 0.66) < 1e-9, 'calm night hemi/amb != 2.36/0.66');
    check(env.fog.color.getHexString().toUpperCase() === '353A66', `calm night fog hex ${env.fog.color.getHexString()} != 353A66`);
  }
  if (sc.name === 'calm_day') {
    check(Math.abs(env.fog.density - 0.00280) < 1e-12, `calm day fog density ${env.fog.density} != 0.00280`);
    check(env.fillMagenta.intensity === 0 && env.fillCyan.intensity === 0, 'calm day fills must be 0');
  }
  if (sc.name === 'calm_dusk') {
    check(Math.abs(env.fog.density - 0.001728) < 1e-5, `calm dusk fog density ${env.fog.density} != ~0.00173`);
  }
  if (sc.name === 'peak_night') {
    check(st.stormF > 0.5, `peak pinned stormF ${st.stormF} should be substantial`);
    check(env.fog.density - 0.00095 >= 0.012, `peak storm additive ${(env.fog.density - 0.00095).toFixed(5)} < 0.012`);
  }
}

// real toggleWeather / forceNight / weather contract
{
  const scene = makeScene();
  const sky = createSky(scene);
  const field = new StormField(() => 0);
  field.holdSky();
  const env = new Environment(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.envTimer = 1e9;
  check(env.weather === 'clear', 'weather should start clear');
  const w1 = env.toggleWeather();
  check(w1 === 'storm' && env.weather === 'storm', 'toggleWeather -> storm failed');
  const w2 = env.toggleWeather();
  // the shipped state machine puts the field into 'clearing' and reports 'storm' until it finishes
  check(w2 === 'storm' && env.weather === 'storm' && field.phase === 'clearing', 'toggleWeather -> clearing failed');
  env.forceNight();
  check(env.dayT === 0.02, 'forceNight failed');
}

const report = { generatedBy: 'scripts/integration_real_deps.mjs', r8: { fogNight: 0.00095, fogDusk: 0.00175, fogDay: 0.00280, fills: [0.95, 0.72] }, scenarios: results, failures, pass: failures.length === 0 };
writeFileSync(path.join(OUT, 'audits/integration_real_deps.json'), JSON.stringify(report, null, 2) + '\n');
for (const r of results) console.log(`${r.name.padEnd(11)} clock=${r.state.clock} nightF=${r.state.nightF.toFixed(2)} duskF=${r.state.duskF.toFixed(2)} stormF=${r.state.stormF.toFixed(2)} fog=${r.fog.hex} rho=${r.fog.density} hemi=${r.lights.hemi} amb=${r.lights.amb} sun=${r.lights.sun} fills=${r.lights.magenta}/${r.lights.cyan} moonF=${r.sky.uMoonF} storm=${r.sky.uStorm}`);
console.log('FAILURES:', failures.length);
for (const f of failures) console.log(' -', f);
console.log(report.pass ? 'M10_R8_INTEGRATION_PASS' : 'M10_R8_INTEGRATION_FAIL');
process.exit(report.pass ? 0 : 1);
