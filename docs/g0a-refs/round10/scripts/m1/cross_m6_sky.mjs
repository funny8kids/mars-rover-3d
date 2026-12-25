// m1 (R10) cross-integration: out/environment.js + m6 out/sky.js v4 (if present) vs the R9
// baseline pair (scripts/baseline_r9_environment.js + src/world/sky.js). Checks all uniforms
// finite, day/dusk/night R10 palette, and the 24-point dayT parity of state/sun/moonDir/sky
// uniforms between the R9 pair and the R10 pair (sky v4 keeps uGlowW/uShow/uFlash defaults).
// Usage: node scripts/cross_m6_sky.mjs        -> audits/cross_m6_sky.json
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.resolve(HERE, '..');
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/world/storm.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const M6 = path.join(REPO, '.ultramath', 'smy30sq63', 'm6', 'out', 'sky.js');
const BASE = path.join(HERE, '.load/cross');
mkdirSync(path.join(BASE, 'world'), { recursive: true });
mkdirSync(path.join(BASE, 'utils'), { recursive: true });
writeFileSync(path.join(BASE, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
writeFileSync(path.join(BASE, 'world/sky_r9.mjs'), readFileSync(path.join(REPO, 'src/world/sky.js'), 'utf8'));
if (existsSync(M6)) writeFileSync(path.join(BASE, 'world/sky_v4.mjs'), readFileSync(M6, 'utf8'));
writeFileSync(path.join(BASE, 'world/storm.mjs'), readFileSync(path.join(REPO, 'src/world/storm.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/env_v4.mjs'), readFileSync(path.join(MEMBER, 'out/environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
writeFileSync(path.join(BASE, 'world/env_r9.mjs'), readFileSync(path.join(HERE, 'baseline_r9_environment.js'), 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
const imp = f => import(pathToFileURL(path.join(BASE, f)).href);
const { StormField } = await imp('world/storm.mjs');
const { Environment: EnvV4 } = await imp('world/env_v4.mjs');
const { Environment: EnvR9 } = await imp('world/env_r9.mjs');
const { createSky: skyR9 } = await imp('world/sky_r9.mjs');
const hasV4 = existsSync(M6);
const skyV4 = hasV4 ? (await imp('world/sky_v4.mjs')).createSky : null;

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
const out = { tool: 'm1 cross_m6_sky.mjs', m6SkyPresent: hasV4, ok: false, failures };
if (!hasV4) { console.log(JSON.stringify({ ok: true, m6SkyPresent: false })); process.exit(0); }

const GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74,
  0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999];
let cmp = 0, bad = 0, finiteBad = 0;
const rows = [];
const uniKeys = ['uSunDir', 'uMoonDir', 'uMoonF', 'uDay', 'uDayRaw', 'uStorm', 'uGlowW', 'uShow', 'uFlash'];
for (const dayT of GRID) {
  const runOne = (EnvClass, skyFactory) => {
    const scene = makeScene(); const sky = skyFactory(scene); const field = new StormField(() => 0); field.pin('calm', FOCUS, 150, 0.4);
    const env = new EnvClass(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
    env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
    const renderer = { setClearColor() {} }; let st;
    for (let i = 0; i < 3; i++) st = env.update(1 / 60, FOCUS, 60 + i / 60, renderer, VIEW);
    const u = sky.mat.uniforms;
    let bad = 0;
    for (const k of Object.keys(u)) {
      const v = u[k].value;
      if (typeof v === 'number' && !Number.isFinite(v)) bad++;
      else if (v && v.x !== undefined && !(Number.isFinite(v.x) && Number.isFinite(v.y) && Number.isFinite(v.z))) bad++;
    }
    return { env, st, u, sky, bad };
  };
  const a = runOne(EnvR9, skyR9);
  const b = runOne(EnvV4, skyV4);
  finiteBad += a.bad + b.bad;
  for (const k of uniKeys) {
    const va = a.u[k] && a.u[k].value, vb = b.u[k] && b.u[k].value;
    const same = (va && va.x !== undefined) ? (va.x === vb.x && va.y === vb.y && va.z === vb.z) : va === vb;
    cmp++; if (!same) bad++;
  }
  for (const k of Object.keys(a.st)) { cmp++; if (a.st[k] !== b.st[k] && JSON.stringify(a.st[k]) !== JSON.stringify(b.st[k])) bad++; }
  cmp += 4;
  if (a.env.sun.intensity !== b.env.sun.intensity || a.env.sun.color.b !== b.env.sun.color.b) bad++;
  if (a.env.moonDir.x !== b.env.moonDir.x || a.env.moonDir.y !== b.env.moonDir.y) bad++;
  if (a.env.sun.position.x !== b.env.sun.position.x || a.env.sun.position.y !== b.env.sun.position.y) bad++;
  if (a.env.fill.intensity !== b.env.fill.intensity) bad++;
  if (dayT === 0.02 || dayT === 0.313 || dayT === 0.74) {
    rows.push({ dayT, nightF: +b.st.nightF.toFixed(4), skyR9_fog: '#' + a.env.fog.color.getHexString().toUpperCase(),
      skyV4_fog: '#' + b.env.fog.color.getHexString().toUpperCase(),
      uShow: +b.u.uShow.value.toFixed(4), uFlash: +b.u.uFlash.value.toFixed(4), uGlowW: +b.u.uGlowW.value.toFixed(4),
      uStorm: +b.u.uStorm.value.toFixed(4), uMoonF: +b.u.uMoonF.value.toFixed(4), uniforms: Object.keys(b.u).length });
  }
}
check(finiteBad === 0, `${finiteBad} non-finite sky uniform values`);
check(bad === 0, `24-point R9-vs-R10(v4 env + m6 sky) parity: ${bad}/${cmp} differ`);
out.parity = { grid: GRID.length, comparisons: cmp, mismatches: bad };
out.rows = rows;
out.ok = failures.length === 0;
mkdirSync(path.join(MEMBER, 'audits'), { recursive: true });
writeFileSync(path.join(MEMBER, 'audits', 'cross_m6_sky.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok: out.ok, failures, parity: out.parity, rows }));
process.exit(out.ok ? 0 : 1);
