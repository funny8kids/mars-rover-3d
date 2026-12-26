#!/usr/bin/env node
// v5_probe.mjs — measured tables for neon_life v5 (R11 m10):
//   1. graded LOD matrix at density 1.0 / 0.8 / 0.55 / 0.2 (rungs 0..5 + fractional)
//   2. setTrisBudget picks at density 0.8 / 0.55
//   3. pulseBurst envelope samples + setBurst direct channel
//   4. v5 shader response ranges per program (evaluated from the shipped GLSL source)
//   5. showBalance deltas, uniform initial values, counts/tune/stats snapshot
// Writes audits/v5_probe.json, prints a compact summary, exits 0.
import * as THREE from 'three';
import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = resolve(HERE, '..');
const AUD = resolve(BASE, 'audits');
const { createNeonLife, SHADERS, LOD_LEVELS, SHOW_PROGRAMS } = await import(pathToFileURL(resolve(BASE, 'out', 'neon_life.js')).href);

const cam = (() => {
  const c = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
  c.position.set(-22, 6, -33.6); c.updateMatrixWorld(); c.updateProjectionMatrix();
  return c;
})();
const night = { nightF: 1, duskF: 0, stormF: 0 };
const mk = (opts) => createNeonLife(new THREE.Scene(), { pixelRatio: 1, ...opts });
const out = { probe: 'neon_life_v5', programs: SHOW_PROGRAMS.map((p) => ({ id: p.id, key: p.key, rate: p.rate })) };

// 1. LOD matrix
const levels = [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5];
out.lod = { levels: JSON.parse(JSON.stringify(LOD_LEVELS)), matrix: [] };
for (const density of [1.0, 0.8, 0.55, 0.2]) {
  const life = mk({ density });
  const row = { density, cars: life.counts.cars, beams: life.counts.beams, tris: life.counts.tris, draws: life.counts.draws, rungs: [] };
  for (const lv of levels) {
    life.setLODLevel(lv);
    const s = life.stats;
    row.rungs.push({
      level: lv, tier: s.tier, carsDrawn: s.carsDrawn, arcsDrawn: s.arcsDrawn, beamsDrawn: s.beamsDrawn,
      trisDrawn: s.trisDrawn, trafficTrisDrawn: s.trafficTrisDrawn, beamTrisDrawn: s.beamTrisDrawn,
      pillarShells: Math.round((s.trisDrawn - s.trafficTrisDrawn - s.beamTrisDrawn) / 640),
      trafficDrawRange: life.group.children[0].geometry.drawRange.count,
      beamDrawRange: life.group.children[2].geometry.drawRange.count,
      pillarDrawRange: life.group.children[3].geometry.drawRange.count === Infinity ? 'full' : life.group.children[3].geometry.drawRange.count,
    });
  }
  out.lod.matrix.push(row);
  life.dispose();
}
// 2. setTrisBudget picks
out.budget = [];
for (const density of [0.8, 0.55]) {
  const life = mk({ density });
  const row = { density, picks: [] };
  for (const b of [3000, 2500, 2200, 2000, 1800, 1500, 1200, 1100, 1000, 900, 100, 1]) {
    const got = life.setTrisBudget(b);
    row.picks.push({ budget: b, rung: life.stats.lod, tier: life.stats.tier, trisDrawn: got });
  }
  out.budget.push(row);
  life.dispose();
}
// 3. burst envelope
{
  const life = mk({ density: 0.8 });
  life.pulseBurst(1, 0.4);
  const env = [];
  for (const t of [0, 0.03, 0.06, 0.15, 0.3, 0.53, 0.8, 0.99, 1.0, 1.2]) {
    life.update(1 / 60, t, cam, night);
    env.push({ t, uBurst: +life.materials[0].uniforms.uBurst.value.toFixed(6), phase: +life.materials[0].uniforms.uBurstPhase.value.toFixed(6), az: +life.materials[0].uniforms.uBurstAz.value.toFixed(6) });
  }
  out.burst = { pulse: env };
  life.setBurst(0.5, 1.25, 0.3);
  life.update(1 / 60, 2.0, cam, night);
  out.burst.direct = { uBurst: life.materials[0].uniforms.uBurst.value, phase: life.materials[0].uniforms.uBurstPhase.value, az: life.materials[0].uniforms.uBurstAz.value };
  life.dispose();
}
// 4. shader response ranges (same evaluator as selftest U)
{
  const G = (expr, env) => {
    const names = Object.keys(env);
    const fn = new Function(...names, 'clamp', 'abs', 'sin', 'cos', 'pow', 'mix', 'max', 'min', 'return (' + expr + ');');
    return fn(...names.map((n) => env[n]), (v, a, b) => (v < a ? a : v > b ? b : v), Math.abs, Math.sin, Math.cos, Math.pow,
      (a, b, t) => a + (b - a) * t, Math.max, Math.min);
  };
  const block = (name, term) => {
    const src = SHADERS[name];
    const i = src.indexOf('// R11 v5 (every factor below');
    return src.slice(i, src.indexOf(term, i));
  };
  const run = (blk, inputs) => {
    const env = Object.assign({}, inputs);
    for (const raw of blk.split('\n')) {
      const s = raw.replace(/\/\/.*$/, '').trim();
      const m = /^(?:float\s+)?(\w+)\s*(\*=|=)\s*(.+);$/.exec(s);
      if (!m || m[3].indexOf('vec3(') >= 0) continue;
      const v = G(m[3], env);
      if (m[2] === '=') env[m[1]] = v; else env[m[1]] = env[m[1]] * v;
    }
    return env;
  };
  const blocks = {
    TRAFFIC_FS: block('TRAFFIC_FS', '\n  gl_FragColor'),
    BEACON_VS: block('BEACON_VS', 'vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);'),
    BEAM_FS: block('BEAM_FS', '\n  gl_FragColor'),
    PILLAR_FS: block('PILLAR_FS', '\n  gl_FragColor'),
  };
  const bases = {
    TRAFFIC_FS: { uProgram: 0, uShow: 1, uTime: 0, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBurstAz: 0, uBal: 0, vAz: 0, t: 0.4, hot: 0, gain: 1 },
    BEACON_VS: { uProgram: 0, uShow: 1, uTime: 0, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBurstAz: 0, uBal: 0, az: 0, hot: 0, vBlink: 1 },
    BEAM_FS: { uProgram: 0, uShow: 1, uTime: 0, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBal: 0, vPhase: 0.37, vFrac: 0.4, hot: 0, gain: 1 },
    PILLAR_FS: { uProgram: 0, uShow: 1, uTime: 0, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBal: 0, vFrac: 0.4, hot: 0, gain: 1 },
  };
  const outKey = { TRAFFIC_FS: 'gain', BEACON_VS: 'vBlink', BEAM_FS: 'gain', PILLAR_FS: 'gain' };
  out.response = {};
  out.burstShader = {};
  for (const name of Object.keys(blocks)) {
    const base = bases[name], key = outKey[name];
    const row = { rest: [], programs: [] };
    for (const p of [0, 1, 2]) {
      const inp = Object.assign({}, base, { uProgram: p, hot: Math.max(0, Math.min(1, p - 1)) });
      row.rest.push(run(blocks[name], inp)[key]);
      let lo = 1e9, hi = -1e9;
      for (let ti = 0; ti < 40; ti++) for (let si = 0; si < 40; si++) {
        const q = Object.assign({}, inp, { uResp: 1, uShow: 1, uTime: ti * 0.173 + 0.11 });
        if (name === 'TRAFFIC_FS') q.vAz = si * 0.157;
        else if (name === 'BEACON_VS') q.az = si * 0.157;
        else if (name === 'BEAM_FS') { q.vPhase = si / 40; q.vFrac = ti / 40; }
        else q.vFrac = si / 40;
        const v = run(blocks[name], q)[key];
        if (v < lo) lo = v; if (v > hi) hi = v;
      }
      row.programs.push({ program: p, min: +lo.toFixed(4), max: +hi.toFixed(4) });
    }
    out.response[name] = row;
    // burst front/floor (uBurst 1)
    let front, back;
    if (name === 'TRAFFIC_FS') {
      front = run(blocks[name], Object.assign({}, base, { uBurst: 1, vAz: 0 }))[key];
      back = run(blocks[name], Object.assign({}, base, { uBurst: 1, vAz: Math.PI }))[key];
    } else if (name === 'BEACON_VS') {
      front = run(blocks[name], Object.assign({}, base, { uBurst: 1, az: 0 }))[key];
      back = run(blocks[name], Object.assign({}, base, { uBurst: 1, az: Math.PI }))[key];
    } else if (name === 'BEAM_FS') {
      front = run(blocks[name], Object.assign({}, base, { uBurst: 1, vPhase: 0, uBurstPhase: 0 }))[key];
      back = run(blocks[name], Object.assign({}, base, { uBurst: 1, vPhase: 0.5, uBurstPhase: 0 }))[key];
    } else {
      let lo = 1e9, hi = -1e9;
      for (let i = 0; i < 200; i++) {
        const v = run(blocks[name], Object.assign({}, base, { uBurst: 1, vFrac: i / 200 }))[key];
        if (v < lo) lo = v; if (v > hi) hi = v;
      }
      front = hi; back = lo;
    }
    out.burstShader[name] = { front: +front.toFixed(4), floor: +back.toFixed(4) };
    // balance
    out.response[name].balance025 = +run(blocks[name], Object.assign({}, base, { uBal: 0.25 }))[key].toFixed(4);
    out.response[name].balanceM040 = +run(blocks[name], Object.assign({}, base, { uBal: -0.4 }))[key].toFixed(4);
  }
}
// 5. showBalance deltas + snapshot
{
  const life = mk({ density: 0.8 });
  life.setShow(1, 0.25, 1);
  life.update(1 / 60, 1, cam, night);
  const row = { default: [], tuned: [] };
  for (let m = 0; m < 4; m++) row.default.push(life.materials[m].uniforms.uBal.value);
  life.showBalance.B.pillar = 0.6; life.showBalance.B.beam = 1.25; life.showBalance.B.traffic = 1.1; life.showBalance.B.beacon = 0.9;
  life.update(1 / 60, 1.05, cam, night);
  for (let m = 0; m < 4; m++) row.tuned.push(+life.materials[m].uniforms.uBal.value.toFixed(6));
  out.balance = row;
  out.snapshot = { counts: life.counts, tune: life.tune, stats: life.stats, show: life.show(), response: life.response };
  life.dispose();
}

mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'v5_probe.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({
  probe: out.probe,
  lod08: out.lod.matrix[1].rungs.map((r) => r.level + ':' + r.trisDrawn),
  budget08: out.budget[0].picks.map((p) => p.budget + '->' + p.rung + '(' + p.trisDrawn + ')'),
  burstPeak: Math.max(...out.burst.pulse.map((p) => p.uBurst)),
  response: Object.fromEntries(Object.entries(out.response).map(([k, v]) => [k, v.programs.map((p) => p.min + '..' + p.max)])),
  burstShader: out.burstShader,
  balance: out.balance,
}));
