// m2 bench — update()/resample() CPU cost for wet_ground.js v2 (Node).
import * as THREE from 'three';
import { createWetGround } from '../out/wet_ground.js';
const ground = (x, z) => 2.2 * Math.sin(x * 0.031 + 0.4) + 1.5 * Math.cos(z * 0.043 - 0.2);
const cam = { position: new THREE.Vector3(0, 7, 0) };
const st = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
const wg = createWetGround(null, { groundAt: ground, pixelRatio: 1 });
for (let i = 0; i < 200; i++) wg.update(1 / 60, i / 60, cam, st);
const N = 5000;
const t0 = process.hrtime.bigint();
for (let i = 0; i < N; i++) {
  wg.update(1 / 60, 10 + i / 60, cam, st);
  if (i % 3 === 0) { wg.setShow(0.5 + 0.5 * Math.sin(i), (i % 60) / 60, i % 3); }
}
const t1 = process.hrtime.bigint();
const frames = N;
const dtMs = Number(t1 - t0) / 1e6 / frames;
// resample cost: jump 30 m every frame
const M = 400;
let res0 = wg.counts.resamples;
const t2 = process.hrtime.bigint();
for (let i = 0; i < M; i++) { cam.position.x = 1000 + i * 30; wg.update(1 / 60, 100 + i / 60, cam, st); }
const t3 = process.hrtime.bigint();
const rMs = Number(t3 - t2) / 1e6 / M;
const out = {
  update_ms_per_frame: dtMs, resample_ms_per_call: rMs,
  resamples: wg.counts.resamples - res0, frames,
  counts_keys: Object.keys(wg.counts).length, uniforms: Object.keys(wg.uniforms).length,
  tune_keys: Object.keys(wg.tune).length,
};
console.log(JSON.stringify(out));
wg.dispose();
