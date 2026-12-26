#!/usr/bin/env node
// integration_m5_probe.mjs — drive neon_life v5 with the show director over 420 s at 30 Hz and
// verify the v5 contract end to end:
//   * director: prefers the Round-11 m5 deliverable (.ultramath/smy3piz6g/m5/out/night_show.js)
//     when present, otherwise the integrated Round-10 src/fx/night_show.js (v2)
//   * all R10 show uniforms follow the director exactly as the Round-10 reference module does
//     (v5 vs R10 reference, driven side by side frame by frame -> 0 mismatches)
//   * every v5-only uniform (uBurst / uBurstPhase / uBurstAz / uResp / uBal) stays exactly 0
//     for the whole director-driven run (defaults neutral: R10 behaviour preserved)
//   * 3 programs rotate, 3 s pre-show ramp, rest baseline restores after every show
//   * optional firework burst channel: life.pulseBurst() produces uBurst > 0 next frame
// Writes audits/integration_m5.json; exits 0 iff ok.
import * as THREE from 'three';
import { mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const BASE = resolve(HERE, '..');
const REPO = resolve(BASE, '..', '..', '..');
const AUD = resolve(BASE, 'audits');
const SRC_M5 = resolve(REPO, '.ultramath', 'smy3piz6g', 'm5', 'out', 'night_show.js');
const SRC_R10_DIRECTOR = resolve(REPO, 'src', 'fx', 'night_show.js');
const M5 = existsSync(SRC_M5) ? SRC_M5 : SRC_R10_DIRECTOR;

const rec = { probe: 'neon_life_v5_m5_integration', director: M5, director_source: M5 === SRC_M5 ? 'm5_r11' : 'src_r10_v2', ok: true };
const fail = (m) => { rec.ok = false; rec.failures = rec.failures || []; rec.failures.push(m); };

const { createNightShow } = await import(pathToFileURL(M5).href);
const v5mod = await import(pathToFileURL(resolve(BASE, 'out', 'neon_life.js')).href);
const r10mod = await import(pathToFileURL(resolve(REPO, 'docs', 'g0a-refs', 'round10', 'modules', 'neon_life.js')).href);
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();

const mkEnv = () => ({ state: { nightF: 1 } });
const env5 = mkEnv(), envR = mkEnv();
const life5 = v5mod.createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1, env: env5 });
const lifeR = r10mod.createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1, env: envR });
const sky5 = { mat: { uniforms: { uShow: { value: 0 } } } };
const skyR = { mat: { uniforms: { uShow: { value: 0 } } } };
const show5 = createNightShow({ sky: sky5, neonLife: life5, env: env5 });
const showR = createNightShow({ sky: skyR, neonLife: lifeR, env: envR });

const STATE = { nightF: 1, duskF: 0, stormF: 0 };
const DT = 1 / 30;
// main.js hands neonLife.update() env.state (15 keys incl. clock); burstAuto reads state.clock.
const STATE_C = { nightF: 1, duskF: 0, stormF: 0, clock: 0 };
// burstAuto life: second v5 instance with opts.burstAuto so we can verify the opt-in schedule path
const envA = mkEnv();
const lifeA = v5mod.createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1, env: envA, burstAuto: true });
let autoMax = 0, autoRestMax = 0, autoShowMax = 0;
const V5_UNIFORMS = {
  NeonTraffic: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
  NeonBeacons: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
  NeonSearchlights: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
  NeonSkyPillar: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
};
const diffAll = () => {
  let bad = 0, v5nz = 0;
  for (let i = 0; i < 4; i++) {
    const mb = lifeR.materials[i], ma = life5.materials[i];
    for (const k of Object.keys(mb.uniforms)) {
      const va = ma.uniforms[k].value, vb = mb.uniforms[k].value;
      if (typeof vb === 'number') { if (va !== vb) bad++; }
      else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) bad++; }
    }
    for (const k of V5_UNIFORMS[mb.name]) if (ma.uniforms[k].value !== 0) v5nz++;
  }
  return { bad, v5nz };
};
const U = (life, k) => life.materials[0].uniforms[k].value;
const samples = { preSeen: 0, preMaxRamp: 0, programAtShow: {}, restFrames: 0, showMax: 0 };
let mismatch = 0, v5nonzero = 0, preBad = 0, restBad = 0;
for (let i = 0; i < Math.round(420 / DT); i++) {
  const t = i * DT;
  show5.update(DT, t, STATE); showR.update(DT, t, STATE);
  life5.update(DT, t, cam, STATE); lifeR.update(DT, t, cam, STATE);
  STATE_C.clock = t;
  lifeA.update(DT, t, cam, STATE_C);
  const autoU = lifeA.materials[0].uniforms.uBurst.value;
  if (show5.state.active) { autoShowMax = Math.max(autoShowMax, autoU); }
  else if (show5.state.pre <= 0) { autoRestMax = Math.max(autoRestMax, autoU); }
  const d = diffAll();
  mismatch += d.bad; v5nonzero += d.v5nz;
  const st = show5.state;
  if (st.pre > 0 && !st.active) {
    samples.preSeen++;
    const ramp = Math.max(0, Math.min(1, 1 - st.pre / 3));
    samples.preMaxRamp = Math.max(samples.preMaxRamp, ramp);
    if (Math.abs(U(life5, 'uPre') - ramp) > 2e-3) preBad++;
  }
  if (st.active) {
    if (!(st.program in samples.programAtShow)) samples.programAtShow[st.program] = true;
    samples.showMax = Math.max(samples.showMax, U(life5, 'uShow'));
  } else {
    samples.restFrames++;
    if (st.pre <= 0 && (U(life5, 'uShow') !== 0 || U(life5, 'uPre') !== 0 || U(life5, 'uShowRate') !== 0)) restBad++;
  }
}
rec.scheduled = {
  cycleSeconds: 420,
  shows: show5.counts.shows, scheduled: show5.counts.scheduled, completed: show5.counts.completed,
  preWindows: show5.counts.preWindows,
  programA: show5.counts.programA, programB: show5.counts.programB, programC: show5.counts.programC,
  restFrames: samples.restFrames, showMax: samples.showMax,
  preSamples: samples.preSeen, preMaxRamp: samples.preMaxRamp,
  programsSeen: Object.keys(samples.programAtShow),
};
rec.equiv = { frames: Math.round(420 / DT), r10UniformMismatch: mismatch, v5UniformNonZero: v5nonzero };
rec.inv = { preBad, restBad };
if (mismatch !== 0) fail('v5 differs from R10 reference over director run (' + mismatch + ')');
if (v5nonzero !== 0) fail('v5-only uniforms nonzero under director (' + v5nonzero + ')');
if (preBad !== 0) fail('pre ramp mismatch (' + preBad + ')');
if (restBad !== 0) fail('rest baseline not restored (' + restBad + ')');
if (Object.keys(samples.programAtShow).length < 3) fail('did not see all 3 programs (' + Object.keys(samples.programAtShow).join(',') + ')');

// optional firework burst channel: pulseBurst -> uBurst envelope, director untouched afterwards
const tEnd = 420;
life5.setShow(0, 0); life5.update(DT, tEnd, cam, STATE);
const peak = life5.pulseBurst(1, 0.6);
let bMax = 0;
for (let i = 0; i <= 45; i++) {
  const t = tEnd + 0.06 + i * DT;
  show5.update(DT, t, STATE);
  life5.update(DT, t, cam, STATE);
  bMax = Math.max(bMax, life5.materials[1].uniforms.uBurst.value);
}
rec.burst = { strength: 1, peak: bMax, showStateAfter: { active: show5.state.active, level: show5.state.level } };
if (!(peak === 1 && bMax > 0.8)) fail('pulseBurst did not raise uBurst (peak ' + bMax + ')');
rec.burstAuto = { showMax: autoShowMax, restMax: autoRestMax };
if (!(autoShowMax > 0.55)) fail('burstAuto never raised uBurst during shows (max ' + autoShowMax + ')');
if (!(autoRestMax === 0)) fail('burstAuto nonzero outside shows (' + autoRestMax + ')');
// exact peak of burstAuto: at clock = 8 + A[0] + 0.06 -> min(1, power[0] * 0.75) (reads the
// module's own exported BURST_SCHEDULE so it tracks the mirrored m5 timetable)
const A0 = v5mod.BURST_SCHEDULE[0].times[0];
const wantPeak = Math.min(1, v5mod.BURST_SCHEDULE[0].power[0] * 0.75);
lifeA.update(DT, 8 + A0 + 0.06, cam, Object.assign({}, STATE_C, { clock: 8 + A0 + 0.06 }));
const autoPeak = lifeA.materials[0].uniforms.uBurst.value;
rec.burstAuto.peak = autoPeak;
rec.burstAuto.wantPeak = wantPeak;
if (Math.abs(autoPeak - wantPeak) > 1e-9) fail('burstAuto A shell 0 peak ' + autoPeak + ' != ' + wantPeak);

lifeA.dispose(); life5.dispose(); lifeR.dispose();
try { show5.dispose(); showR.dispose(); } catch (e) { /* optional */ }
rec.ok = rec.ok && (!rec.failures || rec.failures.length === 0);
mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'integration_m5.json'), JSON.stringify(rec, null, 1) + '\n');
console.log(JSON.stringify({ probe: rec.probe, ok: rec.ok, director_source: rec.director_source, scheduled: rec.scheduled, equiv: rec.equiv, inv: rec.inv, burst: rec.burst, burstAuto: rec.burstAuto }));
process.exit(rec.ok ? 0 : 1);
