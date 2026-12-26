#!/usr/bin/env node
// integration_real.mjs — R11 m1 cross-check against the REAL src/world/sky.js and src/world/storm.js.
//
// Stages copies of src/world/sky.js, src/world/storm.js, out/environment.js (v5) and
// scripts/baseline_r10_environment.js (R10) under scripts/.load/real and drives the real StormField
// + real createSky() over the 24-point dayT grid. Asserts:
//   * every real sky uniform stays finite and identical between v5 (default tune) and the R10
//     baseline at all 24 points (state + sun/moonDir + sky.setSun + all sky uniforms);
//   * with the new knobs on (1.25/1.0) the real sky uniforms are still identical, while the shared
//     uNightFog.x follows strength * nightF;
//   * shader chunk patch is visible on THREE.ShaderChunk and the shared uniform is on ShaderLib.
// Writes audits/integration_real.json.
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.dirname(HERE);
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/world/storm.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const BASE = path.join(HERE, '.load/real');
mkdirSync(path.join(BASE, 'world'), { recursive: true });
mkdirSync(path.join(BASE, 'utils'), { recursive: true });
writeFileSync(path.join(BASE, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/sky.mjs'), readFileSync(path.join(REPO, 'src/world/sky.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/storm.mjs'),
  readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/env_v5.mjs'),
  readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/env_r10.mjs'),
  readFileSync(path.join(HERE, 'baseline_r10_environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
const imp = f => import(pathToFileURL(path.join(BASE, f)).href);
const { StormField } = await imp('world/storm.mjs');
const { createSky } = await imp('world/sky.mjs');
const { Environment: EnvV5 } = await imp('world/env_v5.mjs');
const { Environment: EnvR10 } = await imp('world/env_r10.mjs');

const failures = [];
const check = (c, m) => { if (!c) failures.push(m); return !!c; };
const FOCUS = new THREE.Vector3(-22, 3, -33.6);
const VIEW = new THREE.Vector3(0.3, 0, -0.95).normalize();
function fakeScene() {
  const scene = new THREE.Scene();
  const terrain = new THREE.Object3D(); terrain.name = 'terrain'; terrain.userData.streetLevel = { value: 0 }; scene.add(terrain);
  const lights = new THREE.Object3D(); lights.name = 'street-lights'; lights.material = { uniforms: { uLight: { value: 0 } } }; scene.add(lights);
  return scene;
}
function run(Env, dayT, tune) {
  const scene = fakeScene();
  const sky = createSky(scene);
  const field = new StormField(() => 1);
  const renderer = { setClearColor() {} };
  const env = new Env(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
  if (tune) Object.assign(env.tune, tune);
  let st;
  for (let i = 0; i < 8; i++) st = env.update(1 / 60, FOCUS, 10 + i / 60, renderer, VIEW);
  return { env, st, sky };
}
const UNI = ['uSunDir', 'uMoonDir', 'uMoonF', 'uDay', 'uDayRaw', 'uStorm', 'uGlowW', 'uShow', 'uFlash'];
const GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74,
  0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999];
const uval = v => (v && typeof v === 'object' && typeof v.x === 'number' ? [v.x, v.y, v.z] : v);
let mism = 0, badU = 0, finiteBad = 0;
const rows = [];
const fogU = () => THREE.UniformsLib.fog.uNightFog.value;
for (const dayT of GRID) {
  const o = run(EnvR10, dayT), n = run(EnvV5, dayT), k = run(EnvV5, dayT, { nightHeightFog: 1.25, nightTopDark: 1 });
  const su = s => JSON.stringify(UNI.map(u => uval(s.mat.uniforms[u].value)));
  const so = JSON.stringify([o.st.clock, ...UNI.map(u => uval(o.sky.mat.uniforms[u].value)), o.st.dayF, o.st.nightF, o.st.duskF, o.st.stormF]);
  const sn = JSON.stringify([n.st.clock, ...UNI.map(u => uval(n.sky.mat.uniforms[u].value)), n.st.dayF, n.st.nightF, n.st.duskF, n.st.stormF]);
  if (su(o.sky) !== su(n.sky)) mism++;
  if (so !== sn) mism++;
  if (su(o.sky) !== su(k.sky)) mism++;
  const expX = 1.25 * k.st.nightF;
  const xk = fogU().x;
  if (Math.abs(xk - expX) > 1e-12) badU++;
  run(EnvV5, dayT); // leave the uniform at default
  if (fogU().x !== 0) badU++;
  for (const s of [o, n, k]) for (const u of UNI) {
    const v = s.sky.mat.uniforms[u].value;
    const arr = (v && typeof v === 'object' && typeof v.x === 'number') ? [v.x, v.y, v.z] : [v];
    if (!arr.every(x => typeof x === 'number' && Number.isFinite(x))) finiteBad++;
  }
  rows.push({ dayT, nightF: +n.st.nightF.toFixed(5), xWithKnobs: +xk.toFixed(6), skyUniformsEqual: su(o.sky) === su(n.sky) });
}
// final default run leaves the shared uniform off
run(EnvV5, 0.02);
check(fogU().x === 0, 'default tune left uNightFog.x != 0');
check(mism === 0, `${mism} real-sky parity mismatches`);
check(badU === 0, `${badU} uNightFog.x law violations`);
check(finiteBad === 0, `${finiteBad} non-finite real sky uniforms`);
check(THREE.ShaderChunk.fog_fragment.includes('uNightFog'), 'three chunk patch not installed before real sky/materials');
const out = { tool: 'integration_real.mjs', realSky: 'src/world/sky.js', realStorm: 'src/world/storm.js',
  ok: failures.length === 0, failures, grid: GRID.length, parityMismatches: mism, uNightFogBad: badU, nonFinite: finiteBad,
  skyUniforms: UNI, rows };
writeFileSync(path.join(MEMBER, 'audits', 'integration_real.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({ ok: out.ok, grid: out.grid, parityMismatches: mism, uNightFogBad: badU, nonFinite: finiteBad }));
if (failures.length) { for (const f of failures) console.error('FAIL ' + f); process.exit(1); }
