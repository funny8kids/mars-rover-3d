// m9 bench — update()/resample() CPU cost for wet_ground.js v3 (Node).
// Same shape as the R10 m2 bench, plus R11 burst/show feeds (setBurst, 5-arg setShow, autoBurst).
import * as THREE from 'three';
import { createWetGround } from '../out/wet_ground.js';
const ground = (x, z) => 2.2 * Math.sin(x * 0.031 + 0.4) + 1.5 * Math.cos(z * 0.043 - 0.2);
const cam = { position: new THREE.Vector3(0, 7, 0) };
const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
const wg = createWetGround(null, { groundAt: ground, pixelRatio: 1 });
for (let i = 0; i < 200; i++) wg.update(1 / 60, i / 60, cam, st);
// R10-equivalent loop: update + setShow(level, phase, program)
const N = 5000;
const t0 = process.hrtime.bigint();
for (let i = 0; i < N; i++) {
  wg.update(1 / 60, 10 + i / 60, cam, st);
  if (i % 3 === 0) { wg.setShow(0.5 + 0.5 * Math.sin(i), (i % 60) / 60, i % 3); }
}
const t1 = process.hrtime.bigint();
const dtMs = Number(t1 - t0) / 1e6 / N;
// R11 show loop: 5-arg setShow + setBurst + autoBurst enabled + state.burst every 7th frame
wg.tune.autoBurst = 1; wg.tune.showRefl = 1.6; wg.tune.ringGain = 0.55;
const stB = { nightF: 1, duskF: 0, stormF: 0, dayF: 0, burst: 0.6, burstX: 120, burstZ: -400, burstTint: 'B' };
const t1b = process.hrtime.bigint();
for (let i = 0; i < N; i++) {
  const s = i % 7 === 0 ? stB : st;
  wg.update(1 / 60, 100 + i / 60, cam, s);
  wg.setShow(0.6 + 0.4 * Math.sin(i * 0.1), (i % 60) / 60, i % 3, 0, 0.5 + 0.5 * Math.cos(i * 0.17));
  wg.setBurst(0.2 + 0.2 * Math.sin(i * 0.3), 100 + (i % 97), -300 - (i % 53), i % 3);
}
const t1c = process.hrtime.bigint();
const dtMsR11 = Number(t1c - t1b) / 1e6 / N;
// resample cost: jump 30 m every frame
const M = 400;
let res0 = wg.counts.resamples;
const t2 = process.hrtime.bigint();
for (let i = 0; i < M; i++) { cam.position.x = 1000 + i * 30; wg.update(1 / 60, 1000 + i / 60, cam, st); }
const t3 = process.hrtime.bigint();
const rMs = Number(t3 - t2) / 1e6 / M;
const out = {
  update_ms_per_frame: dtMs, update_r11_ms_per_frame: dtMsR11, resample_ms_per_call: rMs,
  resamples: wg.counts.resamples - res0, frames: N,
  counts_keys: Object.keys(wg.counts).length, uniforms: Object.keys(wg.uniforms).length,
  tune_keys: Object.keys(wg.tune).length,
};
console.log(JSON.stringify(out));
wg.dispose();
