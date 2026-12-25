#!/usr/bin/env node
// integration_m5_probe.mjs — drive neon_life v4 with the delivered m5 night_show.js v2 director
// (setShow(level, phase, program, pre)) and verify the show-2.0 contract end to end without any
// main.js wiring: program rotation A -> B -> C over 3 cycles, 3 s pre-show ramp, in-show colours /
// rhythm, rest-baseline restore after every show. Deterministic; audits/integration_m5.json.
import * as THREE from 'three';
import { writeFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createNeonLife } from '../out/neon_life.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const AUD = resolve(HERE, '../audits');
const M5 = resolve(HERE, '../../m5/out/night_show.js');

const rec = { probe: 'neon_life_m5_integration', m5: M5, ok: true };
const fail = (m) => { rec.ok = false; rec.failures = rec.failures || []; rec.failures.push(m); };

if (!existsSync(M5)) {
  rec.ok = true; rec.skipped = 'm5 night_show.js not delivered yet';
  mkdirSync(AUD, { recursive: true });
  writeFileSync(resolve(AUD, 'integration_m5.json'), JSON.stringify(rec, null, 1) + '\n');
  console.log(JSON.stringify({ probe: rec.probe, skipped: rec.skipped }));
  process.exit(0);
}

const { createNightShow } = await import(pathToFileURL(M5).href);
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const life = createNeonLife(scene, { density: 0.8, pixelRatio: 1 });
const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
const env = { state: { nightF: 1 } };
const show = createNightShow({ sky, neonLife: life, env });

const U = (k) => life.materials[0].uniforms[k].value;
const STATE = { nightF: 1, duskF: 0, stormF: 0 };
const DT = 1 / 30;
const samples = { preSeen: [], programAtShow: {}, restOk: true, showLevels: [] };
let restFrames = 0;
const preErr = { uPre: 0, uProgram: 0, uShow: 0 };
for (let i = 0; i < Math.round(420 / DT); i++) {
  const t = i * DT;
  show.update(DT, t, STATE);
  life.update(DT, t, cam, STATE);
  const st = show.state;
  if (st.pre > 0 && !st.active) {
    // m5 state.pre = seconds remaining in the 3 s window; its 4th setShow arg is the ramp 1 - pre/3.
    const ramp = Math.max(0, Math.min(1, 1 - st.pre / 3));
    samples.preSeen.push({ t: +t.toFixed(2), program: st.program, preRamp: +ramp.toFixed(3), uPre: +U('uPre').toFixed(3), uProgram: U('uProgram'), show: U('uShow') });
    if (Math.abs(U('uPre') - ramp) > 2e-3) preErr.uPre++;
    if (U('uShow') !== 0) preErr.uShow++;
    if (ramp > 1e-6 && U('uProgram') !== st.program) preErr.uProgram++;
    if (ramp <= 1e-6 && U('uProgram') !== 0) preErr.uProgram++;
  }
  if (st.active) {
    if (!(st.program in samples.programAtShow)) samples.programAtShow[st.program] = { uProgramOk: true, maxShow: 0, maxRate: -9, minRate: 9 };
    const s = samples.programAtShow[st.program];
    if (U('uShow') > 1e-6 && U('uProgram') !== st.program) { s.uProgramOk = false; fail('uProgram ' + U('uProgram') + ' != state.program ' + st.program + ' at t=' + t.toFixed(2)); }
    if (U('uShow') > 0.02 && U('uProgram') !== st.program) fail('uProgram mismatch above 0.02 at t=' + t.toFixed(2));
    s.maxShow = Math.max(s.maxShow, U('uShow'));
    s.maxRate = Math.max(s.maxRate, U('uShowRate'));
    s.minRate = Math.min(s.minRate, U('uShowRate'));
    samples.showLevels.push(U('uShow'));
  } else {
    restFrames++;
    if (st.pre <= 0 && (U('uShow') !== 0 || U('uPre') !== 0 || U('uShowRate') !== 0 || U('uProgram') !== 0)) {
      samples.restOk = false;
      if ((samples.restBad = (samples.restBad || 0) + 1) < 4) fail('rest uniform nonzero at t=' + t.toFixed(2) + ' ' + [U('uShow'), U('uPre'), U('uShowRate'), U('uProgram')].join('/'));
    }
  }
}
rec.scheduled = {
  cycleSeconds: 420,
  showsStarted: show.counts.shows,
  scheduled: show.counts.scheduled,
  completed: show.counts.completed,
  preWindows: show.counts.preWindows,
  programA: show.counts.programA, programB: show.counts.programB, programC: show.counts.programC,
  preSample: samples.preSeen.slice(0, 2).concat(samples.preSeen.slice(-2)),
  preSamples: samples.preSeen.length,
  preMaxRamp: samples.preSeen.length ? Math.max(...samples.preSeen.map((x) => x.preRamp)) : 0,
  preMaxUPre: samples.preSeen.length ? Math.max(...samples.preSeen.map((x) => x.uPre)) : 0,
  preErr,
  programAtShow: samples.programAtShow,
  restOk: samples.restOk,
  restFrames,
  showLevelMax: Math.max(...samples.showLevels),
};
if (Object.keys(samples.programAtShow).length < 3) fail('did not see all 3 programs');
const RATE = { 0: 0, 1: 0.5, 2: -0.25 };
for (const p of ['0', '1', '2']) {
  const s = samples.programAtShow[p];
  if (!s) continue;
  const want = RATE[p] * s.maxShow;
  if (p === '0') {
    if (s.maxRate !== 0 || s.minRate !== 0) fail('program A rate delta must stay 0 (got ' + s.minRate + '..' + s.maxRate + ')');
  } else if (p === '1') {
    if (Math.abs(s.maxRate - want) > 2e-3) fail('program B max rate ' + s.maxRate + ' != ' + want);
  } else {
    if (Math.abs(s.minRate - want) > 2e-3) fail('program C min rate ' + s.minRate + ' != ' + want);
  }
  if (s.maxShow < 0.5) fail('program ' + p + ' never reached show level (max ' + s.maxShow + ')');
}
if (!(samples.preSeen.length > 0)) fail('no pre-show frames observed');
if (samples.preSeen.length && samples.preSeen[0].uPre > 0.05) fail('pre ramp should start near 0');
if (samples.preSeen.length && samples.preSeen[samples.preSeen.length - 1].uPre < 0.5) fail('pre ramp should build toward 1');
if (preErr.uPre || preErr.uProgram || preErr.uShow) fail('pre feed errors ' + JSON.stringify(preErr));

// manual trigger(program) path, continuing the director clock
const t0 = 420;
life.setShow(0, 0); life.update(DT, t0, cam, STATE);
const trig = show.trigger(1);
let trigOk = false;
if (trig) {
  for (let i = 1; i < 90; i++) {
    const tt = t0 + i * DT;
    show.update(DT, tt, STATE);
    life.update(DT, tt, cam, STATE);
    if (show.state.active && show.state.program === 1 && life.materials[3].uniforms.uShow.value > 0
        && life.materials[3].uniforms.uProgram.value === 1 && life.materials[3].uniforms.uShowRate.value > 0.01) { trigOk = true; break; }
  }
}
rec.trigger = { returned: trig, programBOk: trigOk };
if (!trigOk) fail('trigger(1) did not drive uProgram 1 + uShow > 0 + rate > 0');

// dispose path -> back to baseline
show.dispose();
life.update(DT, 900, cam, STATE);
if (U('uShow') !== 0 || U('uProgram') !== 0 || U('uPre') !== 0 || U('uShowRate') !== 0) fail('dispose did not restore baseline');
rec.disposeOk = true;
life.dispose();

mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'integration_m5.json'), JSON.stringify(rec, null, 1) + '\n');
console.log(JSON.stringify({
  probe: rec.probe, ok: rec.ok,
  shows: rec.scheduled.showsStarted, programs: Object.keys(rec.scheduled.programAtShow),
  preSamples: rec.scheduled.preSamples, preMaxUPre: rec.scheduled.preMaxUPre,
  restOk: rec.scheduled.restOk, triggerOk: rec.trigger.programBOk, failures: rec.failures || [],
}));
process.exit(rec.ok ? 0 : 1);
