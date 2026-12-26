// m9 integration probe — wet_ground v3 + real m4 fireworks.js (and m5 night_show v3 if present).
// Drives one 28 s show per programme (A/B/C) with setShow(level, phase, program, pre, showT) on the
// fireworks instance, calls fw.update() then wetGround.update() with setFireworks(fw), and reports
// the wet-ground burst telemetry.  Read-only: never writes into other members' dirs.
import * as THREE from 'three';
import fs from 'node:fs';
import { createWetGround } from '../out/wet_ground.js';

const FW_PATH = '../../m4/out/fireworks.js';
if (!fs.existsSync(new URL(FW_PATH, import.meta.url))) {
  console.log(JSON.stringify({ ok: false, reason: 'm4/out/fireworks.js not present yet' }));
  process.exit(0);
}
const { createFireworks } = await import(FW_PATH);

const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.1, 5000);
cam.position.set(6, 6.5, 0); cam.updateMatrixWorld();
const scene = new THREE.Scene();
const fw = createFireworks(scene, { pixelRatio: 1 });
const scW = new THREE.Scene();
const wg = createWetGround(scW, { pixelRatio: 1, fireworks: fw });
wg.tune.autoBurst = 0;      // probe the pure sync path
wg.tune.showRefl = 1.6;
wg.tune.ringGain = 0.55;

const out = { ok: true, programs: {}, note: 'wet_ground v3 + real m4 fireworks.js sync probe (Node, no WebGL)' };
const PROGRAM_KEYS = ['A', 'B', 'C'];
for (let prog = 0; prog < 3; prog++) {
  let burstMax = 0, burstOn = 0, frames = 0, anchorHits = 0, anchorMiss = 0, tintOk = true;
  let maxBurstFired = 0, lastShowT = 0;
  // deterministic 1/30 s steps over the 28 s show (like shot10 --shot=show)
  for (let f = 0; f <= 28 * 30; f++) {
    const t = f / 30;
    const phase = Math.min(0.75, Math.floor(t / 7) * 0.25);       // stage/4 grid like night_show
    const lvl = Math.min(1, t / 1.4) * (t > 28 - 1.4 ? Math.max(0, (28 - t) / 1.4) : 1);
    fw.setShow(lvl, phase, prog, 0, t);      // 5th arg = exact show clock (m4 optional)
    wg.setShow(lvl, phase, prog, 0);         // night_show's 4-arg fan-out (R10 call shape)
    const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
    fw.update(1 / 30, 100 + t, cam, st);
    wg.update(1 / 30, 100 + t, cam, st);
    frames++;
    const b = wg.uniforms.uBurst.value;
    if (b > burstMax) burstMax = b;
    if (b > 0.1) burstOn++;
    if (fw.counts.burstsFired > maxBurstFired) maxBurstFired = fw.counts.burstsFired;
    if (b > 0.05) {
      const ax = wg.uniforms.uBurstDir.value.x, az = wg.uniforms.uBurstDir.value.y;
      const hit = fw.events.some(ev => ev.program === prog && Math.abs(ev.x - ax) < 0.01 && Math.abs(ev.z - az) < 0.01);
      if (hit) anchorHits++; else anchorMiss++;
      const tt = wg.uniforms.uBurstTint.value;
      const tgt = (prog === 0) ? [0.18, 0.80, 1.00] : (prog === 1) ? [1.00, 0.22, 0.68] : [1.00, 0.88, 0.72];
      if (Math.abs(tt.r - tgt[0]) > 1e-6 || Math.abs(tt.g - tgt[1]) > 1e-6 || Math.abs(tt.b - tgt[2]) > 1e-6) tintOk = false;
    }
    lastShowT = fw.counts.showT;
  }
  // after show: setShow(0,0) on both like night_show finishShow
  fw.setShow(0, 0, prog, 0);
  fw.update(1 / 30, 130, cam, { nightF: 1, duskF: 0, stormF: 0, dayF: 0 });
  wg.setShow(0, 0, prog, 0);
  wg.update(1 / 30, 130, cam, { nightF: 1, duskF: 0, stormF: 0, dayF: 0 });
  const afterBurst = wg.uniforms.uBurst.value;
  out.programs[PROGRAM_KEYS[prog]] = {
    frames, burstMax: +burstMax.toFixed(4), burstOn, anchorHits, anchorMiss, tintOk,
    burstsFired: maxBurstFired, fwActiveBursts: fw.counts.activeBursts, afterBurst,
  };
  console.log(PROGRAM_KEYS[prog], JSON.stringify(out.programs[PROGRAM_KEYS[prog]]));
}
// unbound instance: with autoBurst 0 the same show frames stay at uBurst 0 (R10 baseline)
const wg2 = createWetGround(new THREE.Scene(), { pixelRatio: 1 });
wg2.setShow(0.9, 0.25, 0);
wg2.update(1 / 30, 105, cam, { nightF: 1, duskF: 0, stormF: 0, dayF: 0 });
out.unboundBurst = wg2.uniforms.uBurst.value;
out.pass = out.programs.A.burstMax > 0.3 && out.programs.B.burstMax > 0.3 && out.programs.C.burstMax > 0.3 &&
  out.programs.A.anchorMiss === 0 && out.programs.B.anchorMiss === 0 && out.programs.C.anchorMiss === 0 &&
  out.programs.A.tintOk && out.programs.B.tintOk && out.programs.C.tintOk &&
  out.programs.A.afterBurst === 0 && out.programs.B.afterBurst === 0 && out.programs.C.afterBurst === 0 &&
  out.unboundBurst === 0;
console.log(JSON.stringify(out));
fs.writeFileSync(new URL('../audits/integration_m4.json', import.meta.url), JSON.stringify(out, null, 1) + '\n');
fw.dispose(); wg.dispose(); wg2.dispose();
process.exit(out.pass ? 0 : 1);
