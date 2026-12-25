// m1 (R10) numeric audit: 24-point dayT parity + night palette + tune grid + storm lift grid.
// Stages out/environment.js and scripts/baseline_r9_environment.js; writes audits/numeric_audit.json.
// Usage: node scripts/numeric_audit.mjs
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.dirname(HERE);
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/utils/noise.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const LOAD = path.join(MEMBER, 'scripts', '.audit_load');
mkdirSync(LOAD, { recursive: true });
function stage(tag, srcEnv) {
  const base = path.join(LOAD, tag);
  mkdirSync(path.join(base, 'world'), { recursive: true });
  mkdirSync(path.join(base, 'utils'), { recursive: true });
  writeFileSync(path.join(base, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
  const env = readFileSync(srcEnv, 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'");
  writeFileSync(path.join(base, 'world/environment.mjs'), env);
  return import(pathToFileURL(path.join(base, 'world/environment.mjs')).href);
}
const NewEnv = (await stage('new', path.join(MEMBER, 'out/environment.js'))).Environment;
const OrigEnv = (await stage('orig', path.join(MEMBER, 'scripts/baseline_r9_environment.js'))).Environment;

function makeField(o = {}) {
  const cfg = { here: 0, local: 0, amplitude: 0, speed: 0, gustEnv: 0, dustLoad: 0, wx: 1, wz: 0, tick: 13, phase: 'calm', ...o };
  return { phase: cfg.phase, amplitude: cfg.amplitude, speed: cfg.speed, gustEnv: cfg.gustEnv, dustLoad: cfg.dustLoad,
    wx: cfg.wx, wz: cfg.wz, tick: cfg.tick, advance() { return cfg.here; }, local() { return cfg.local; },
    eta() { return 0; }, force(p) { this.phase = p; } };
}
function makeScene() {
  const scene = new THREE.Scene();
  const terrain = new THREE.Object3D(); terrain.name = 'terrain'; terrain.userData.streetLevel = { value: 0 }; scene.add(terrain);
  const lights = new THREE.Object3D(); lights.name = 'street-lights';
  lights.material = { uniforms: { uLight: { value: 0 } } }; scene.add(lights);
  return scene;
}
function makeSky() {
  return { envScene: new THREE.Scene(), calls: [], setSun(dir, day, storm, time, moon, moonF, dayRaw) {
    this.calls.push([dir.x, dir.y, dir.z, day, storm, time, moon.x, moon.y, moon.z, moonF, dayRaw]); } };
}
const FOCUS = new THREE.Vector3(-22, 3, -33.6);
const VIEW = new THREE.Vector3(0.3, 0, -0.95).normalize();
const STATE_KEYS = ['sunDir', 'dayF', 'nightF', 'duskF', 'stormF', 'clock', 'stormAmp', 'stormPhase',
  'stormSpeed', 'stormGust', 'stormLoad', 'stormWindX', 'stormWindZ', 'stormEta', 'sunShade'];
const NL = { mag: 110 / Math.hypot(240, 110), cya: 85 / Math.hypot(240, 85), moon: 0.613, fill: 0.333 };
const MAIN_NIGHT = { hemi: 0.60, amb: 0.75, mag: 0.85, cya: 0.85, sun: 0.55, fill: 1.0 };
function basis(e, m = MAIN_NIGHT) {
  const vecs = {
    hemi: [e.hemi.color.r * e.hemi.intensity * m.hemi, e.hemi.color.g * e.hemi.intensity * m.hemi, e.hemi.color.b * e.hemi.intensity * m.hemi],
    amb: [e.amb.color.r * e.amb.intensity * m.amb, e.amb.color.g * e.amb.intensity * m.amb, e.amb.color.b * e.amb.intensity * m.amb],
    fillMagenta: [e.fillMagenta.color.r * e.fillMagenta.intensity * m.mag * NL.mag, e.fillMagenta.color.g * e.fillMagenta.intensity * m.mag * NL.mag, e.fillMagenta.color.b * e.fillMagenta.intensity * m.mag * NL.mag],
    fillCyan: [e.fillCyan.color.r * e.fillCyan.intensity * m.cya * NL.cya, e.fillCyan.color.g * e.fillCyan.intensity * m.cya * NL.cya, e.fillCyan.color.b * e.fillCyan.intensity * m.cya * NL.cya],
    moon: [e.sun.color.r * e.sun.intensity * m.sun * NL.moon, e.sun.color.g * e.sun.intensity * m.sun * NL.moon, e.sun.color.b * e.sun.intensity * m.sun * NL.moon],
    plainFill: [e.fill.color.r * e.fill.intensity * m.fill * NL.fill, e.fill.color.g * e.fill.intensity * m.fill * NL.fill, e.fill.color.b * e.fill.intensity * m.fill * NL.fill],
  };
  const tot = [0, 0, 0];
  for (const k in vecs) for (let i = 0; i < 3; i++) tot[i] += vecs[k][i];
  const r = x => +x.toFixed(6);
  const shares = {};
  for (const k in vecs) shares[k] = vecs[k].map((v, i) => +(v / tot[i]).toFixed(4));
  return { tot: tot.map(r), br: +(tot[2] / tot[0]).toFixed(4), luma: +(0.2126 * tot[0] + 0.7152 * tot[1] + 0.0722 * tot[2]).toFixed(5), shares };
}
function run(Env, { dayT = 0.313, storm = {}, tune = null, frames = 4 } = {}) {
  const scene = makeScene(), sky = makeSky(), field = makeField(storm), renderer = { clearColor: null, setClearColor(c) { this.clearColor = c.clone(); } };
  const env = new Env(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
  if (tune) Object.assign(env.tune, tune);
  let st;
  for (let i = 0; i < frames; i++) st = env.update(1 / 60, FOCUS, 10 + i / 60, renderer, VIEW);
  return { env, st, sky, renderer };
}
const hx = c => '#' + c.getHexString().toUpperCase();
const arr3 = c => [+c.r.toFixed(6), +c.g.toFixed(6), +c.b.toFixed(6)];
const luma3 = a => +(0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]).toFixed(5);

// ── 24-point parity table ───────────────────────────────────────────────────────────────────
const GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74,
  0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999];
const parity = [];
let mismatches = 0, comparisons = 0;
for (const dayT of GRID) {
  const o = run(OrigEnv, { dayT }), n = run(NewEnv, { dayT });
  const fields = {};
  let stOk = true;
  for (const k of STATE_KEYS) {
    const a = o.st[k], b = n.st[k];
    const same = typeof a === 'number' ? a === b : JSON.stringify(a) === JSON.stringify(b);
    comparisons++; if (!same) { stOk = false; mismatches++; }
  }
  const sunOk = o.env.sun.intensity === n.env.sun.intensity && ['r', 'g', 'b'].every(c => o.env.sun.color[c] === n.env.sun.color[c]) &&
    ['x', 'y', 'z'].every(c => o.env.sun.position[c] === n.env.sun.position[c] && o.env.sun.target.position[c] === n.env.sun.target.position[c]);
  const moonOk = ['x', 'y', 'z'].every(c => o.env.moonDir[c] === n.env.moonDir[c]);
  const fillOk = o.env.fill.intensity === n.env.fill.intensity && hx(o.env.fill.color) === hx(n.env.fill.color);
  const skyOk = JSON.stringify(o.sky.calls.at(-1)) === JSON.stringify(n.sky.calls.at(-1));
  const streetOk = o.env.streetLevel.value === n.env.streetLevel.value && o.env.streetLights.material.uniforms.uLight.value === n.env.streetLights.material.uniforms.uLight.value;
  for (const ok of [sunOk, moonOk, fillOk, skyOk, streetOk]) { comparisons++; if (!ok) mismatches++; }
  parity.push({ dayT, nightF: +n.st.nightF.toFixed(6), dayF: +n.st.dayF.toFixed(6), duskF: +n.st.duskF.toFixed(6),
    state15: stOk, sun: sunOk, moon: moonOk, fill: fillOk, skySetSun: skyOk, street: streetOk,
    stateKeys: Object.keys(n.st).length, r9StateKeys: Object.keys(o.st).length });
}

// ── anchor palette table (R9 vs R10) ────────────────────────────────────────────────────────
const anchors = [];
for (const dayT of [0.02, 0.74, 0.7468, 0.75, 0.7556, 0.313, 0.50]) {
  const o = run(OrigEnv, { dayT }), n = run(NewEnv, { dayT });
  const row = { dayT, nightF: +n.st.nightF.toFixed(6) };
  for (const [tag, r] of [['r9', o], ['r10', n]]) {
    const e = r.env;
    row[tag] = {
      fogHex: hx(e.fog.color), fogLinear: arr3(e.fog.color), fogLuma: luma3(arr3(e.fog.color)), fogRho: +e.fog.density.toFixed(7),
      hemiSkyHex: hx(e.hemi.color), hemiSkyLuma: luma3(arr3(e.hemi.color)), hemiGroundHex: hx(e.hemi.groundColor),
      ambHex: hx(e.amb.color), ambLuma: luma3(arr3(e.amb.color)),
      fillMagentaHex: hx(e.fillMagenta.color), fillCyanHex: hx(e.fillCyan.color),
      hemiI: +e.hemi.intensity.toFixed(6), ambI: +e.amb.intensity.toFixed(6),
      fillMagentaI: +e.fillMagenta.intensity.toFixed(6), fillCyanI: +e.fillCyan.intensity.toFixed(6),
      sunHex: hx(e.sun.color), sunI: +e.sun.intensity.toFixed(6), sunLinear: arr3(e.sun.color),
      basis: basis(e),
    };
  }
  anchors.push(row);
}

// ── tune grid at full night (dayT 0.02) ─────────────────────────────────────────────────────
const tuneGrid = [];
function tuneRow(label, tune) {
  const r = run(NewEnv, { dayT: 0.02, tune });
  const e = r.env;
  tuneGrid.push({ label, tune: tune || {}, hemiI: +e.hemi.intensity.toFixed(6), ambI: +e.amb.intensity.toFixed(6),
    fillI: +e.fill.intensity.toFixed(6), magI: +e.fillMagenta.intensity.toFixed(6), cyanI: +e.fillCyan.intensity.toFixed(6),
    fogRho: +e.fog.density.toFixed(7), fogHex: hx(e.fog.color), fogLuma: luma3(arr3(e.fog.color)),
    sunHex: hx(e.sun.color), sunLinear: arr3(e.sun.color), sunBOverR: +(e.sun.color.b / e.sun.color.r).toFixed(4),
    hemiSkyHex: hx(e.hemi.color), hemiSkyBOverR: +(e.hemi.color.b / e.hemi.color.r).toFixed(4),
    magHex: hx(e.fillMagenta.color), cyanHex: hx(e.fillCyan.color),
    basisBR: basis(e).br, basisLuma: basis(e).luma,
    clearHex: hx(r.renderer.clearColor) });
}
tuneRow('default');
for (const v of [0.8, 0.6, 0, 1.5]) tuneRow('nightHemi ' + v, { nightHemi: v });
for (const v of [0.5, 0, 1.5]) tuneRow('nightAmb ' + v, { nightAmb: v });
for (const v of [0.5, 0, 1.5]) tuneRow('fillScale ' + v, { fillScale: v });
for (const v of [0.9, 0.977, 1.05, 1.1]) tuneRow('fogScale ' + v, { fogScale: v });
for (const v of [0.85, 0.9, 1.0]) tuneRow('fogColorMul ' + v, { fogColorMul: v });
for (const v of [0.25, 0.35, 0.5, 0.75, 1.0]) tuneRow('nightKeyWarm ' + v, { nightKeyWarm: v });
for (const v of [0.25, 0.5, 1.0]) tuneRow('nightFillWarm ' + v, { nightFillWarm: v });
tuneRow('recommended (key .35 / fill .5 / fogScale 1.0 / fogColorMul .85)', { nightKeyWarm: 0.35, nightFillWarm: 0.5, fogScale: 1.0, fogColorMul: 0.85 });
tuneRow('warm max (key 1 / fill 1)', { nightKeyWarm: 1, nightFillWarm: 1 });

// ── storm lift grid (dayT 0.02, stormF 0.9274 as measured in final_storm.json) ──────────────
const ST = { here: 0.9274, local: 0.9274, amplitude: 0.9274, speed: 23, gustEnv: 1, dustLoad: 0.0019, phase: 'front' };
const stormGrid = [];
for (const lift of [0, 0.5, 1, 1.25, 1.5]) {
  const r = run(NewEnv, { dayT: 0.02, storm: ST, tune: { stormLift: lift } });
  const e = r.env;
  stormGrid.push({ stormLift: lift, hemiI: +e.hemi.intensity.toFixed(6), ambI: +e.amb.intensity.toFixed(6),
    fillI: +e.fill.intensity.toFixed(6), magI: +e.fillMagenta.intensity.toFixed(6), cyanI: +e.fillCyan.intensity.toFixed(6),
    fogHex: hx(e.fog.color), fogLinear: arr3(e.fog.color), fogLuma: luma3(arr3(e.fog.color)), fogRho: +e.fog.density.toFixed(7),
    clearHex: hx(r.renderer.clearColor), sunI: +e.sun.intensity.toFixed(6), sunHex: hx(e.sun.color),
    stateFingerprint: JSON.stringify([r.st.dayF, r.st.nightF, r.st.stormF, r.st.clock, r.st.sunShade]) });
}

// ── stormF gating grid at stormLift 1 (fog gain = 1 + 0.62 * stormF) ───────────────────────
const stormGate = [];
for (const sm of [0, 0.2, 0.5, 0.8, 0.9274, 1.0]) {
  const r0 = run(NewEnv, { dayT: 0.02, storm: { here: sm, local: sm, amplitude: sm, speed: 23, gustEnv: 1, dustLoad: 0.0019, phase: 'front' }, tune: { stormLift: 0 } });
  const r1 = run(NewEnv, { dayT: 0.02, storm: { here: sm, local: sm, amplitude: sm, speed: 23, gustEnv: 1, dustLoad: 0.0019, phase: 'front' }, tune: { stormLift: 1 } });
  stormGate.push({ stormF: sm, fogGain: +(r1.env.fog.color.b / r0.env.fog.color.b).toFixed(6),
    lightGain: +(r1.env.hemi.intensity / r0.env.hemi.intensity).toFixed(6),
    expectedFog: +(1 + 0.62 * sm).toFixed(6), expectedLight: +(1 + 0.32 * sm).toFixed(6) });
}

const out = {
  tool: 'm1 numeric_audit.mjs', module: 'environment.js v4', parity: { grid: GRID.length, comparisons, mismatches, rows: parity },
  anchors, tuneGrid, stormGrid, stormGate,
};
mkdirSync(path.join(MEMBER, 'audits'), { recursive: true });
writeFileSync(path.join(MEMBER, 'audits', 'numeric_audit.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok: mismatches === 0, comparisons, mismatches, anchors: anchors.length, tuneRows: tuneGrid.length, stormRows: stormGrid.length }));
if (mismatches) process.exit(1);
