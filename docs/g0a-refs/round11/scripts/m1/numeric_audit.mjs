#!/usr/bin/env node
// numeric_audit.mjs — deterministic numeric audit for environment.js R11 v5 (m1).
//
// 1. 24-point dayT parity vs the frozen R10 baseline: state 15 keys + sun/moon/lights/fog/clear/
//    sky.setSun snapshots identical, uNightFog default x = w = 0, with knobs x = strength*nightF.
// 2. Height-fog optical model (FogExp2 opacity at world height y, distance d) for the tune table:
//    base opacity, with-height-fog opacity, upper-haze luma factor.
// 3. Gating / clamp table (day, dusk anchor, clear night, storm night; knob clamps).
// 4. Recommended values + expected T/B deltas come from the real-machine shots (audits/rt_shots.json).
// Writes audits/numeric_audit.json.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import crypto from 'node:crypto';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MEMBER = path.dirname(HERE);
let REPO = MEMBER;
while (!existsSync(path.join(REPO, 'src/utils/noise.js')) && path.dirname(REPO) !== REPO) REPO = path.dirname(REPO);
const LOAD = path.join(HERE, '.audit_load');
mkdirSync(path.join(LOAD, 'world'), { recursive: true });
mkdirSync(path.join(LOAD, 'utils'), { recursive: true });
writeFileSync(path.join(LOAD, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
for (const [tag, file] of [['new', path.join(MEMBER, 'out', 'environment.js')], ['orig', path.join(HERE, 'baseline_r10_environment.js')]]) {
  mkdirSync(path.join(LOAD, tag, 'world'), { recursive: true });
  mkdirSync(path.join(LOAD, tag, 'utils'), { recursive: true });
  writeFileSync(path.join(LOAD, tag, 'utils/noise.mjs'), readFileSync(path.join(REPO, 'src/utils/noise.js'), 'utf8'));
  writeFileSync(path.join(LOAD, tag, 'world/environment.mjs'),
    readFileSync(file, 'utf8').replace("from '../utils/noise.js'", "from '../utils/noise.mjs'"));
}
mkdirSync(path.join(LOAD, 'new/world'), { recursive: true });
const NewEnv = (await import(pathToFileURL(path.join(LOAD, 'new/world/environment.mjs')).href)).Environment;
const OrigEnv = (await import(pathToFileURL(path.join(LOAD, 'orig/world/environment.mjs')).href)).Environment;

const sha = p => crypto.createHash('sha256').update(readFileSync(p)).digest('hex');
const TOP = { lo: 12, hi: 110, gain: 1.0, dark: 0.22, storm: 1.0 };

function makeField(o = {}) {
  const cfg = { here: 0, local: 0, amplitude: 0, speed: 0, gustEnv: 0, dustLoad: 0, wx: 1, wz: 0, tick: 13, phase: 'calm', ...o };
  return {
    phase: cfg.phase, amplitude: cfg.amplitude, speed: cfg.speed, gustEnv: cfg.gustEnv, dustLoad: cfg.dustLoad,
    wx: cfg.wx, wz: cfg.wz, tick: cfg.tick,
    advance() { return cfg.here; }, local() { return cfg.local; }, eta() { return 0; }, force(p) { this.phase = p; },
  };
}
function makeScene() {
  const scene = new THREE.Scene();
  const terrain = new THREE.Object3D(); terrain.name = 'terrain'; terrain.userData.streetLevel = { value: 0 }; scene.add(terrain);
  const lights = new THREE.Object3D(); lights.name = 'street-lights'; lights.material = { uniforms: { uLight: { value: 0 } } }; scene.add(lights);
  return scene;
}
function makeSky() {
  return { envScene: new THREE.Scene(), calls: [], setSun(...a) { this.calls.push(a.map(x => (x && typeof x === 'object' && typeof x.x === 'number' ? [x.x, x.y, x.z] : x))); } };
}
function makeRenderer() { return { clearColor: null, setClearColor(c, a) { this.clearColor = c.clone(); this.clearAlpha = a; } }; }
function run(Env, dayT, tune = null, storm = {}) {
  const scene = makeScene(), sky = makeSky(), field = makeField(storm), renderer = makeRenderer();
  const env = new Env(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field);
  env.dayHold = true; env.dayT = dayT; env.envTimer = 1e9;
  if (tune) Object.assign(env.tune, tune);
  let st;
  for (let i = 0; i < 8; i++) st = env.update(1 / 60, new THREE.Vector3(-22, 3, -33.6), 10 + i / 60, renderer, new THREE.Vector3(0.3, 0, -0.95).normalize());
  return { env, st, sky, renderer };
}
function snap(e, st, sky, renderer) {
  const r3 = v => [v.x, v.y, v.z];
  return JSON.stringify({
    state: Object.fromEntries(Object.keys(st).sort().map(k => [k, (st[k] && typeof st[k] === 'object' && typeof st[k].x === 'number') ? r3(st[k]) : st[k]])),
    sun: [e.sun.intensity, e.sun.color.r, e.sun.color.g, e.sun.color.b, r3(e.sun.position), r3(e.sun.target.position)],
    moon: r3(e.moonDir),
    hemi: [e.hemi.intensity, e.hemi.color.r, e.hemi.color.g, e.hemi.color.b, e.hemi.groundColor.r, e.hemi.groundColor.g, e.hemi.groundColor.b],
    amb: [e.amb.intensity, e.amb.color.r, e.amb.color.g, e.amb.color.b],
    fill: [e.fill.intensity, e.fill.color.r, e.fill.color.g, e.fill.color.b],
    mag: [e.fillMagenta.intensity, e.fillMagenta.color.r, e.fillMagenta.color.g, e.fillMagenta.color.b, r3(e.fillMagenta.position)],
    cya: [e.fillCyan.intensity, e.fillCyan.color.r, e.fillCyan.color.g, e.fillCyan.color.b, r3(e.fillCyan.position)],
    fog: [e.fog.density, e.fog.color.r, e.fog.color.g, e.fog.color.b],
    clear: renderer.clearColor ? [renderer.clearColor.r, renderer.clearColor.g, renderer.clearColor.b] : null,
    sky: sky.calls.length ? sky.calls[sky.calls.length - 1] : null,
    street: [e.streetLevel ? e.streetLevel.value : null, e.streetLights ? e.streetLights.material.uniforms.uLight.value : null, e.streetLights ? e.streetLights.visible : null],
  });
}
const fogU = () => THREE.UniformsLib.fog.uNightFog.value;

const GRID = [0.0, 0.02, 0.05, 0.10, 0.20, 0.25, 0.295, 0.30, 0.313, 0.40, 0.50, 0.60, 0.70, 0.72, 0.74,
  0.7468, 0.75, 0.7556, 0.758, 0.76, 0.78, 0.82, 0.90, 0.999];

const parity = [];
let parityMism = 0, uBad = 0;
for (const dayT of GRID) {
  const o = run(OrigEnv, dayT), n = run(NewEnv, dayT);
  const same = snap(o.env, o.st, o.sky, o.renderer) === snap(n.env, n.st, n.sky, n.renderer);
  if (!same) parityMism++;
  const x0 = fogU().x, w0 = fogU().w;
  if (x0 !== 0 || w0 !== 0) uBad++;
  const k = run(NewEnv, dayT, { nightHeightFog: 1.25, nightTopDark: 1 });
  const xk = fogU().x;
  if (Math.abs(xk - 1.25 * k.st.nightF) > 1e-12) uBad++;
  const ks = snap(k.env, k.st, k.sky, k.renderer) === snap(n.env, n.st, n.sky, n.renderer);
  if (!ks) parityMism++;
  parity.push({ dayT, nightF: +n.st.nightF.toFixed(6), r10SnapshotEqual: same, knobsSnapshotEqual: ks,
    uDefault: [x0, w0], uWithKnobs: [+xk.toFixed(6), fogU().w] });
}

// height-fog optical model
const rho0 = 0.00105 * 0.977;       // R10 tuned night fog density (main.js fogScale 0.977)
const fogFrac = (rho, d) => 1 - Math.exp(-((d * rho) ** 2));
const ss = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
function model(strength, dark, y, d) {
  const hf = ss(TOP.lo, TOP.hi, y) * strength;
  const base = fogFrac(rho0, d);
  const withHF = fogFrac(rho0 * (1 + TOP.gain * hf), d);
  const lumaFactorColour = 1 + (TOP.dark - 1) * Math.min(1, Math.max(0, hf * dark));
  return { hf: +hf.toFixed(4), baseOpacityPct: +(100 * base).toFixed(2), withHFOpacityPct: +(100 * withHF).toFixed(2),
    upperColourLumaFactor: +lumaFactorColour.toFixed(3) };
}
const modelTable = [];
for (const [y, d] of [[40, 300], [60, 400], [100, 500], [120, 600], [150, 700], [150, 800], [200, 800], [150, 1100], [300, 1100]]) {
  const row = { y_m: y, d_m: d };
  for (const s of [0.5, 1.0, 1.5]) row['s' + s] = model(s, 1.0, y, d);
  modelTable.push(row);
}

// gating / clamp table
const ST = { here: 0.9274, local: 0.9274, amplitude: 0.9274, speed: 23, gustEnv: 1, dustLoad: 0.0019, phase: 'front' };
const gate = [];
for (const [label, dayT, storm, hf, td] of [
  ['night clear default', 0.02, {}, 0, 0],
  ['night clear 1/1', 0.02, {}, 1, 1],
  ['night clear 1.5/1', 0.02, {}, 1.5, 1],
  ['night clear 2/1', 0.02, {}, 2, 1],
  ['night storm 1/1', 0.02, ST, 1, 1],
  ['day 0.50 knobs 2/1', 0.50, {}, 2, 1],
  ['dusk 0.74 knobs 2/1', 0.74, {}, 2, 1],
  ['dusk shoulder 0.7556 knobs 2/1', 0.7556, {}, 2, 1],
  ['dusk shoulder 0.758 knobs 2/1', 0.758, {}, 2, 1],
]) {
  run(NewEnv, dayT, { nightHeightFog: hf, nightTopDark: td }, storm);
  gate.push({ case: label, dayT, nightF: null, stormF: null, x: fogU().x, w: fogU().w });
}
for (const g of gate) {
  const r = run(NewEnv, g.dayT, { nightHeightFog: 1, nightTopDark: 1 }, g.case.includes('storm') ? ST : {});
  g.nightF = +r.st.nightF.toFixed(5); g.stormF = +r.st.stormF.toFixed(5);
}
const clampTable = [];
for (const [hf, td] of [[-1, 0], [0, 0], [0.5, 0.5], [2, 1], [9, 3], [NaN, NaN], ['x', Infinity]]) {
  run(NewEnv, 0.02, { nightHeightFog: hf, nightTopDark: td });
  clampTable.push({ input: [String(hf), String(td)], x: fogU().x, w: fogU().w });
}
// storm gate curve
const stormGate = [0, 0.2, 0.5, 0.8, 0.9274, 1].map(s => ({ stormF: s, multiplier: +(1 - TOP.storm * s).toFixed(4) }));

const out = {
  tool: 'numeric_audit.mjs', module: 'environment.js R11 v5',
  baseline: 'scripts/baseline_r10_environment.js', baselineSha256: sha(path.join(HERE, 'baseline_r10_environment.js')),
  moduleSha256: sha(path.join(MEMBER, 'out', 'environment.js')),
  constants: TOP,
  parity: { grid: GRID.length, snapshotsCompared: GRID.length * 2, mismatches: parityMism, uNightFogBad: uBad, points: parity },
  heightFogModel: { rhoNight: rho0, note: 'FogExp2 opacity = 1 - exp(-(d*rho)^2); withHF uses rho*(1 + gain*hf); upper colour = mix(fogColor, vec3(luma*0.22), clamp(hf*dark,0,1))', table: modelTable },
  gating: gate, clamp: clampTable, stormGate,
  recommended: {
    nightHeightFog: { nominal: 1.0, strong: 1.5, range: [0, 2], default: 0 },
    nightTopDark: { nominal: 1.0, range: [0, 1], default: 0 },
    mainJsProposal: 'env.tune.nightHeightFog = 1.0; env.tune.nightTopDark = 1.0; (R10 main.js tune lines unchanged)',
  },
};
writeFileSync(path.join(MEMBER, 'audits', 'numeric_audit.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({ ok: parityMism === 0 && uBad === 0, parityMism, uBad, moduleSha256: out.moduleSha256 }));
if (parityMism !== 0 || uBad !== 0) process.exit(1);
