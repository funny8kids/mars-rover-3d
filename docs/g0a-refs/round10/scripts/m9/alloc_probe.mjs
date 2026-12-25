#!/usr/bin/env node
// alloc_probe.mjs — runtime zero-allocation / reference-stability probe (run with --expose-gc).
// 2,000 warmup frames, then 20,000 scripted frames with setShow(level, phase, program) every
// frame + periodic setProgram/tune/camera/state changes. Heap growth must stay under 400 KiB.
import * as THREE from 'three';
import { createSkyHolo } from '../out/sky_holo.js';
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const holo = createSkyHolo(null, { pixelRatio: 1.5, height: 720 });
const KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh', 'uShowProg'];
const refs = {
  mats: holo.materials.slice(), uni: holo.materials.map(m => m.uniforms), counts: holo.counts,
  children: holo.group.children.slice(), keys: holo.materials.map(m => Object.keys(m.uniforms).join(',')),
  countsKeys: Object.keys(holo.counts).join(','),
};
const states = [
  { nightF: 1, duskF: 0, stormF: 0 }, { nightF: 0, duskF: 1, stormF: 0 },
  { nightF: 1, duskF: 0, stormF: 0.6 }, { nightF: 0, duskF: 0, stormF: 0 },
];
function step(i) {
  const dt = i % 11 === 0 ? 0.25 : 1 / 60;
  const t = i / 60;
  if (i % 3 === 0) holo.setShow(0.3 + 0.7 * ((i % 600) / 600), (i % 4) / 4, i % 3);
  else if (i % 3 === 1) holo.setShow(1, 0.5, 'C');
  else holo.setShow(0, 0);
  if (i % 97 === 0) holo.setProgram(i % 3);
  if (i % 131 === 0) { holo.tune.intensity = i % 262 === 0 ? 0.8 : 1; holo.tune.low = i % 262 === 0 ? 0.7 : 1; }
  holo.update(dt, t, i % 17 === 0 ? null : cam, states[i % 4]);
  for (let c = 0; c < 6; c++) for (const k of KEYS) if (!Number.isFinite(holo.materials[c].uniforms[k].value)) return 1;
  if (holo.materials[0].uniforms !== refs.uni[0]) return 2;
  if (holo.counts !== refs.counts || Object.keys(holo.counts).join(',') !== refs.countsKeys) return 3;
  return 0;
}
function stable() {
  if (holo.group.children.length !== 6) return false;
  for (let c = 0; c < 6; c++) {
    if (holo.materials[c] !== refs.mats[c] || holo.materials[c].uniforms !== refs.uni[c]) return false;
    if (holo.group.children[c] !== refs.children[c]) return false;
    if (Object.keys(holo.materials[c].uniforms).join(',') !== refs.keys[c]) return false;
  }
  return true;
}
let bad = 0;
for (let i = 0; i < 2000; i++) bad += step(i) ? 1 : 0;
for (const k of ['intensity', 'low']) holo.tune[k] = 1;
global.gc?.(); global.gc?.();
const heap0 = process.memoryUsage().heapUsed;
for (let i = 0; i < 20000; i++) bad += step(i) ? 1 : 0;
global.gc?.(); global.gc?.();
const heap1 = process.memoryUsage().heapUsed;
const growth = heap1 - heap0;
const stableOK = stable();
const res = {
  tool: 'alloc_probe.mjs', frames: 20000, bad, stable: stableOK,
  heap0, heap1, growthBytes: growth, limitBytes: 400 * 1024,
  gcAvailable: typeof global.gc === 'function',
  ok: bad === 0 && stableOK && (typeof global.gc !== 'function' || growth < 400 * 1024),
};
console.log(JSON.stringify(res));
process.exit(res.ok ? 0 : 1);
