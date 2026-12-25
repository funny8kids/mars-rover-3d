#!/usr/bin/env node
// env_probe.mjs — 24-point dayT determinism probe for environment.js (m1).
// Prints one deterministic JSON object: for dayT = i/24 (i=0..23), the 15 state values, the sun /
// moon direction vectors and the sky.setSun() argument list. verify_round10.py compares the
// state + direction + setSun slice bit-identically against out/baseline_r9_contract.json
// (captured from the R9 tree before integration), per the Round-10 m1 contract.
// Usage: node env_probe.mjs <environment.js> [sky.js]
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { pathToFileURL } from 'node:url';

const HERE = path.dirname(new URL(import.meta.url).pathname);
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const args = process.argv.slice(2);
const envArg = args.find((a) => a.endsWith('environment.js'));
const skyArg = args.find((a) => a.endsWith('sky.js'));
const out = { ok: false, points: [], stateKeys: [], tune: null, flash: null };

function stage(envPath, skyPath) {
  if (fs.existsSync(path.join(path.dirname(envPath), '..', 'utils', 'noise.js'))) return envPath;
  const stageDir = path.join(HERE, '.stage-env');
  fs.rmSync(stageDir, { recursive: true, force: true });
  const src = path.join(REPO, 'src');
  const walk = (dir, rel) => {
    const d = rel ? path.join(stageDir, 'src', rel) : path.join(stageDir, 'src');
    fs.mkdirSync(d, { recursive: true });
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const sp = path.join(dir, e.name);
      const dp = path.join(d, e.name);
      if (e.isDirectory()) walk(sp, rel ? path.join(rel, e.name) : e.name);
      else fs.symlinkSync(sp, dp);
    }
  };
  walk(src, '');
  const target = path.join(stageDir, 'src', 'world', 'environment.js');
  fs.rmSync(target, { force: true });
  fs.copyFileSync(envPath, target);
  if (skyPath) {
    const st = path.join(stageDir, 'src', 'world', 'sky.js');
    fs.rmSync(st, { force: true });
    fs.copyFileSync(skyPath, st);
  }
  return target;
}

function fakeScene() {
  return { added: [], add(...o) { this.added.push(...o); }, remove() {}, getObjectByName() { return null; }, traverse() {} };
}
function fakeField() {
  return {
    phase: 'calm', amplitude: 0, speed: 0, gustEnv: 1, dustLoad: 0, wx: 1, wz: 0, tick: 0,
    advance: () => 0, local: () => 0, eta: () => -1, force() {}, pin() { return { state: {} }; },
  };
}
const v3 = (v) => [v.x, v.y, v.z];
const col = (c) => [c.r, c.g, c.b];

(async () => {
  let envPath = path.resolve(envArg);
  try {
    envPath = stage(envPath, skyArg ? path.resolve(skyArg) : null);
    const m = await import(pathToFileURL(envPath).href);
    let sky;
    const setSunCalls = [];
    if (skyArg) {
      for (const cand of [path.resolve(skyArg), path.join(HERE, '.stage-env', 'src', 'world', 'sky.js')]) {
        try {
          const sm = await import(pathToFileURL(cand).href);
          sky = sm.createSky(fakeScene());
          const orig = sky.setSun;
          sky.setSky = null;
          sky.setSun = ((origFn) => function (...a) { setSunCalls.push(a); return origFn.apply(this, a); })(orig);
          break;
        } catch (e) { /* try next */ }
      }
    }
    if (!sky) {
      sky = {
        mat: { uniforms: {} }, envScene: new THREE.Scene(),
        setSun(...a) { setSunCalls.push(a); },
      };
    }
    const env = new m.Environment(fakeScene(), sky, { shadow: 1024, envUpdateHz: 2 }, fakeField());
    if (env.cycleOn !== undefined) env.cycleOn = false;
    if (env.dayHold !== undefined) env.dayHold = true;
    env.dayT = 0;
    env.envTimer = 1e9;  // skip the PMREM cube capture (needs a WebGL renderer)
    const renderer = { setClearColor() {} };
    const focus = new THREE.Vector3(0, 0, 0);
    out.tune = env.tune ? Object.fromEntries(Object.entries(env.tune).map(([k, v]) => [k, v])) : null;
    out.stateKeys = env.state ? Object.keys(env.state).sort() : [];
    out.flash = env.flash;
    for (let i = 0; i < 24; i++) {
      const t = i / 24;
      env.dayT = t;
      setSunCalls.length = 0;
      env.update(1 / 60, focus, 12.34, renderer, null);
      const st = env.state;
      const state = {};
      for (const k of Object.keys(st).sort()) {
        const v = st[k];
        state[k] = (v && typeof v === 'object' && typeof v.x === 'number') ? v3(v) : v;
      }
      const calls = setSunCalls.map((a) => a.map((x) => {
        if (x && typeof x === 'object' && typeof x.x === 'number' && typeof x.w !== 'number') return v3(x);
        if (x && typeof x === 'object' && typeof x.x === 'number') return v3(x);
        return x === undefined ? null : x;
      }));
      out.points.push({
        dayT: t,
        state,
        moonDir: v3(env.moonDir),
        sunPos: v3(env.sun.position),
        sunTarget: v3(env.sun.target.position),
        setSun: calls.length ? calls[calls.length - 1] : null,
        // informational only (retuned by R10, not compared):
        info: {
          sunColor: col(env.sun.color), sunIntensity: env.sun.intensity,
          hemiIntensity: env.hemi.intensity, ambIntensity: env.amb.intensity,
          fillIntensity: env.fill.intensity, fillMagenta: env.fillMagenta.intensity,
          fillCyan: env.fillCyan.intensity, fogDensity: env.fog.density, fogColor: col(env.fog.color),
        },
      });
    }
    out.ok = true;
  } catch (e) {
    out.error = String((e && e.stack) || e).slice(0, 600);
  }
  try { fs.rmSync(path.join(HERE, '.stage-env'), { recursive: true, force: true }); } catch (e) { /* ignore */ }
  console.log(JSON.stringify(out));
  process.exit(out.ok ? 0 : 1);
})();
