// m7 (R9) integration check: out/environment.js driven by the REAL src/world/sky.js (createSky)
// and src/world/storm.js (StormField), headless. Storm scenarios are pinned so the run is
// deterministic. Also exercises the R9 tune{} knobs and the external flash input against the
// real sky uniforms. Writes audits/integration_real_deps.json.
// Usage: node .ultramath/smy2mscs2/m7/scripts/integration_real_deps.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import crypto from 'node:crypto';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
let REPO = MEMBER;
while (!existsSyncRep(path.join(REPO, 'src/world/storm.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
function existsSyncRep(p) { try { readFileSync(p); return true; } catch { return false; } }
const BASE = path.join(HERE, '.load/int');
mkdirSync(path.join(BASE, 'world'), { recursive: true });
mkdirSync(path.join(BASE, 'utils'), { recursive: true });
writeFileSync(path.join(BASE, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/sky.mjs'), readFileSync(path.join(REPO, 'src/world/sky.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/storm.mjs'), readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/environment.mjs'), readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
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
const fogFrac = (rho, d) => 1 - Math.exp(-((d * rho) ** 2));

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
  const rho = env.fog.density;
  const row = {
    name: sc.name, dayT: sc.dayT, bad,
    state: { dayF: +st.dayF.toFixed(4), nightF: +st.nightF.toFixed(4), duskF: +st.duskF.toFixed(4), stormF: +st.stormF.toFixed(4), stormPhase: st.stormPhase, stormAmp: +st.stormAmp.toFixed(3), sunShade: +st.sunShade.toFixed(4), clock: st.clock, sunDir: st.sunDir.toArray().map(v => +v.toFixed(4)) },
    sky: { uDay: +u.uDay.value.toFixed(4), uDayRaw: +u.uDayRaw.value.toFixed(4), uStorm: +u.uStorm.value.toFixed(4), uMoonF: +u.uMoonF.value.toFixed(4), uMoonDir: u.uMoonDir.value.toArray().map(v => +v.toFixed(4)), uSunDir: u.uSunDir.value.toArray().map(v => +v.toFixed(4)) },
    fog: { density: +rho.toFixed(6), hex: '#' + env.fog.color.getHexString().toUpperCase(), fog500: +(fogFrac(rho, 500) * 100).toFixed(2), fog820: +(fogFrac(rho, 820) * 100).toFixed(2), fog1100: +(fogFrac(rho, 1100) * 100).toFixed(2) },
    lights: { sun: +env.sun.intensity.toFixed(3), hemi: +env.hemi.intensity.toFixed(3), amb: +env.amb.intensity.toFixed(3), fill: +env.fill.intensity.toFixed(3), magenta: +env.fillMagenta.intensity.toFixed(3), cyan: +env.fillCyan.intensity.toFixed(3) },
  };
  results.push(row);
  check(bad === 0, `${sc.name}: ${bad} frames with non-finite values`);
  check(st.clock === `${String(Math.floor((sc.dayT * 24) % 24)).padStart(2, '0')}:${String(Math.floor((sc.dayT * 24 * 60) % 60)).padStart(2, '0')}`, `${sc.name}: clock mismatch`);
  if (sc.name === 'calm_night') {
    check(u.uMoonF.value > 0.9, 'calm night uMoonF should be ~nightF');
    check(u.uStorm.value < 0.05, 'calm night uStorm should be ~0');
    check(rho === 0.00105, `calm night fog density ${rho} !== 0.00105`);
    check(row.fog.hex === '#2F345B', `calm night fog hex ${row.fog.hex} != #2F345B`);
    check(row.fog.fog500 >= 23.7 && row.fog.fog500 <= 24.5 && row.fog.fog820 >= 51.8 && row.fog.fog820 <= 53.0 && row.fog.fog1100 >= 73.0 && row.fog.fog1100 <= 74.3, 'calm night fog fractions outside R9 bands');
    check(Math.abs(env.fillMagenta.intensity - 0.55) < 1e-9 && Math.abs(env.fillCyan.intensity - 0.42) < 1e-9, `calm night fills ${env.fillMagenta.intensity}/${env.fillCyan.intensity} != 0.55/0.42`);
    check(Math.abs(env.hemi.intensity - 1.95) < 1e-9 && Math.abs(env.amb.intensity - 0.44) < 1e-9, `calm night hemi/amb ${env.hemi.intensity}/${env.amb.intensity} != 1.95/0.44`);
    check(env.tune.fogScale === 1 && env.tune.fillScale === 1 && env.flash === 0, 'tune/flash defaults must survive update');
  }
  if (sc.name === 'calm_day') {
    check(rho === 0.00280, `calm day fog density ${rho} !== 0.00280`);
    check(env.fillMagenta.intensity === 0 && env.fillCyan.intensity === 0, 'calm day fills must be 0');
    check(env.hemi.intensity === 1.53 && env.amb.intensity === 0.24, `calm day hemi/amb ${env.hemi.intensity}/${env.amb.intensity} != 1.53/0.24`);
  }
  if (sc.name === 'calm_dusk') {
    check(Math.abs(rho - 0.001730) < 1e-5, `calm dusk fog density ${rho} != ~0.001730`);
  }
  if (sc.name === 'peak_night') {
    check(st.stormF > 0.5, `peak pinned stormF ${st.stormF} should be substantial`);
    check(rho - 0.00105 >= 0.012, `peak storm additive ${(rho - 0.00105).toFixed(5)} < 0.012`);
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
  check(w2 === 'storm' && env.weather === 'storm' && field.phase === 'clearing', 'toggleWeather -> clearing failed');
  env.forceNight();
  check(env.dayT === 0.02, 'forceNight failed');
}

// R9 runtime tune + external flash against the real sky (calm night, real createSky + StormField)
{
  const scene = makeScene();
  const sky = createSky(scene);
  const field = new StormField(() => 0);
  field.holdSky();
  const env = new Environment(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = 0.02; env.envTimer = 1e9;
  const renderer = { setClearColor() {} };
  let st = env.update(1 / 60, FOCUS, 100, renderer, VIEW);
  const base = { rho: env.fog.density, hemi: env.hemi.intensity, amb: env.amb.intensity, mag: env.fillMagenta.intensity, cyan: env.fillCyan.intensity, hex: env.fog.color.getHexString().toUpperCase() };
  check(base.rho === 0.00105 && Math.abs(base.hemi - 1.95) < 1e-9 && Math.abs(base.amb - 0.44) < 1e-9 && Math.abs(base.mag - 0.55) < 1e-9 && Math.abs(base.cyan - 0.42) < 1e-9 && base.hex === '2F345B', 'integration night baseline mismatch');
  // tune sweep through the real update path
  env.tune.fogScale = 0.976; env.tune.fillScale = 0.5; env.tune.nightHemi = 0.6; env.tune.nightAmb = 0.5; env.tune.fogColorMul = 0.7;
  env.update(1 / 60, FOCUS, 100, renderer, VIEW);
  check(Math.abs(fogFrac(env.fog.density, 1100) * 100 - 71.94) < 0.1, `tune fogScale 0.976 -> ${(fogFrac(env.fog.density, 1100) * 100).toFixed(2)}% at 1100 m != 71.94%`);
  check(Math.abs(env.hemi.intensity - (1.40 + 0.55 * 0.6)) < 1e-12 && Math.abs(env.amb.intensity - (0.16 + 0.28 * 0.5)) < 1e-9, 'integration tune hemi/amb mismatch');
  check(Math.abs(env.fillMagenta.intensity - 0.275) < 1e-12 && Math.abs(env.fillCyan.intensity - 0.21) < 1e-12, 'integration tune fill mismatch');
  check(env.fog.color.getHexString().toUpperCase() === '262B4D', `integration tune fogColorMul -> #${env.fog.color.getHexString().toUpperCase()} != #262B4D`);
  // flash written like m3 does, then cleared
  env.flash = 1;
  env.update(1 / 60, FOCUS, 100, renderer, VIEW);
  check(Math.abs(env.hemi.intensity - (1.40 + 0.55 * 0.6) * 1.8) < 1e-12, 'integration flash=1 hemi mismatch');
  const litHex = env.fog.color.getHexString().toUpperCase();
  check(litHex !== '262B4D', 'integration flash did not brighten the fog colour');
  check(env.flash === 1, 'integration: update wrote env.flash back');
  // restore defaults
  for (const k of Object.keys(env.tune)) env.tune[k] = 1;
  env.flash = 0;
  env.update(1 / 60, FOCUS, 100, renderer, VIEW);
  check(env.fog.density === base.rho && env.hemi.intensity === base.hemi && env.amb.intensity === base.amb &&
    env.fillMagenta.intensity === base.mag && env.fillCyan.intensity === base.cyan && env.fog.color.getHexString().toUpperCase() === base.hex,
    'integration tune/flash reset did not restore the night baseline bit-for-bit');
  check(st.dayF === 0 && st.nightF === 1, 'integration baseline state changed');
}

// ── optional cross-check: m6 sky.js v3 (same 7-arg setSun, envScene, + uGlowW/uShow/uFlash) ──
let m6sky = { present: false };
{
  const m6Path = path.join(REPO, '.ultramath/smy2mscs2/m6/out/sky.js');
  let m6Src = null;
  try { m6Src = readFileSync(m6Path, 'utf8'); } catch { /* m6 not delivered: skip */ }
  if (m6Src) {
    const BASE6 = path.join(HERE, '.load/int_m6');
    mkdirSync(path.join(BASE6, 'world'), { recursive: true });
    mkdirSync(path.join(BASE6, 'utils'), { recursive: true });
    writeFileSync(path.join(BASE6, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
    writeFileSync(path.join(BASE6, 'world/sky.mjs'), m6Src);
    writeFileSync(path.join(BASE6, 'world/storm.mjs'), readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
    writeFileSync(path.join(BASE6, 'world/environment.mjs'), readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
    const sky6 = (await import(pathToFileURL(path.join(BASE6, 'world/sky.mjs')).href)).createSky;
    const storm6 = (await import(pathToFileURL(path.join(BASE6, 'world/storm.mjs')).href)).StormField;
    const env6 = (await import(pathToFileURL(path.join(BASE6, 'world/environment.mjs')).href)).Environment;
    const sha6 = crypto.createHash('sha256').update(m6Src).digest('hex');
    const rows6 = [];
    const fails0 = failures.length;
    for (const [name, dayT] of [['calm_night', 0.02], ['calm_dusk', 0.75], ['calm_day', 0.313]]) {
      const scene = makeScene();
      const sky = sky6(scene);
      const field = new storm6(() => 0);
      field.holdSky();
      const env = new env6(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
      env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
      const renderer = { setClearColor() {} };
      let st, bad = 0;
      for (let i = 0; i < 40; i++) {
        st = env.update(1 / 60, FOCUS, 100 + i / 60, renderer, VIEW);
        const u = sky.mat.uniforms;
        if (!finiteArr([u.uSunDir.value.x, u.uSunDir.value.y, u.uSunDir.value.z, u.uMoonDir.value.x, u.uMoonDir.value.y, u.uMoonDir.value.z,
          u.uMoonF.value, u.uDay.value, u.uDayRaw.value, u.uStorm.value, u.uTime.value,
          u.uGlowW.value, u.uShow.value, u.uFlash.value,
          env.fog.density, env.fog.color.r, env.fog.color.g, env.fog.color.b, env.hemi.intensity, env.amb.intensity,
          env.fillMagenta.intensity, env.fillCyan.intensity, st.nightF, st.duskF, st.dayF, st.stormF])) bad++;
      }
      const u = sky.mat.uniforms;
      rows6.push({ name, dayT, bad, fogDensity: +env.fog.density.toFixed(6), fogHex: '#' + env.fog.color.getHexString().toUpperCase(),
        hemi: +env.hemi.intensity.toFixed(4), amb: +env.amb.intensity.toFixed(4), magenta: +env.fillMagenta.intensity.toFixed(4), cyan: +env.fillCyan.intensity.toFixed(4),
        uDay: +u.uDay.value.toFixed(4), uMoonF: +u.uMoonF.value.toFixed(4), uStorm: +u.uStorm.value.toFixed(4),
        uGlowW: +u.uGlowW.value.toFixed(4), uShow: +u.uShow.value.toFixed(4), uFlash: +u.uFlash.value.toFixed(4) });
      check(bad === 0, `m6 sky: ${name}: ${bad} non-finite frames`);
      check(u.uGlowW.value === 1 && u.uShow.value === 0 && u.uFlash.value === 0, `m6 sky ${name}: new uniforms not at defaults (${u.uGlowW.value}, ${u.uShow.value}, ${u.uFlash.value})`);
      if (name === 'calm_night') check(env.fog.density === 0.00105 && Math.abs(env.hemi.intensity - 1.95) < 1e-9 && Math.abs(env.fillMagenta.intensity - 0.55) < 1e-9, 'm6 sky calm_night env targets mismatch');
      if (name === 'calm_day') check(env.fog.density === 0.0028 && env.fillMagenta.intensity === 0, 'm6 sky calm_day env targets mismatch');
    }
    // env.flash is independent of sky uFlash (m3 writes both); writing env.flash must not touch sky uniforms
    m6sky = { present: true, skyPath: m6Path, skySha256: sha6, scenarios: rows6, failures: failures.length - fails0, pass: failures.length === fails0 };
  } else {
    console.log('m6 sky.js v3 not found — cross-check skipped');
  }
}

const report = {
  generatedBy: 'scripts/integration_real_deps.mjs',
  r9: { fogNight: 0.00105, fogDusk: 0.00175, fogDay: 0.00280, fills: [0.55, 0.42], nightHemi: 1.95, nightAmb: 0.44, nightFogHex: '#2F345B', flashCool: [0.78, 0.84, 1.0] },
  scenarios: results, m6SkyV3: m6sky, failures, pass: failures.length === 0,
};
writeFileSync(path.join(MEMBER, 'audits/integration_real_deps.json'), JSON.stringify(report, null, 2) + '\n');
if (m6sky.present) for (const r of m6sky.scenarios) console.log(`m6sky ${r.name.padEnd(11)} fog=${r.fogHex} rho=${r.fogDensity} hemi=${r.hemi} amb=${r.amb} fills=${r.magenta}/${r.cyan} uGlowW=${r.uGlowW} uShow=${r.uShow} uFlash=${r.uFlash} sky#${m6sky.skySha256.slice(0, 12)}`);
for (const r of results) console.log(`${r.name.padEnd(11)} clock=${r.state.clock} nightF=${r.state.nightF.toFixed(2)} duskF=${r.state.duskF.toFixed(2)} stormF=${r.state.stormF.toFixed(2)} fog=${r.fog.hex} rho=${r.fog.density} (500:${r.fog.fog500}% 820:${r.fog.fog820}% 1100:${r.fog.fog1100}%) hemi=${r.lights.hemi} amb=${r.lights.amb} sun=${r.lights.sun} fills=${r.lights.magenta}/${r.lights.cyan} moonF=${r.sky.uMoonF} storm=${r.sky.uStorm}`);
console.log('FAILURES:', failures.length);
for (const f of failures) console.log(' -', f);
console.log(report.pass ? 'M7_R9_INTEGRATION_PASS' : 'M7_R9_INTEGRATION_FAIL');
process.exit(report.pass ? 0 : 1);
