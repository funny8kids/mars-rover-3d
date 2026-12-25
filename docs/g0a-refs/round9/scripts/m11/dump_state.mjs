#!/usr/bin/env node
// dump_state.mjs (R9 v2) — run the real sky_holo.js v2 module for the scripted preview moments and
// dump the exact uniforms (uTime/uLevel/uStorm/uNight/uDusk/uFocal/uPR/uDetail + uShow/uShowT/
// uShowPh) plus cameras to audits/preview_state.json. scripts/sim_preview.py evaluates the same
// shader math on those values.
//   * *_night views: baseline, setShow(0) -> uShowT === uTime bit-exact.
//   * *_show / *_mid views: setShow(level, phase) two seconds before t=13.7 (showDur=2.0), so
//     uShowT = 11.7 + 2.0*(1 + 1.8*level) (17.3 at level 1, 15.5 at level 0.5).
// Usage: node scripts/dump_state.mjs [--out ../audits/preview_state.json]
import * as THREE from 'three';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { createSkyHolo } from '../out/sky_holo.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(HERE, '..', 'audits', 'preview_state.json');

const W = 1280, H = 720, FOV = 60;
const NIGHT = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };
const DAY = { nightF: 0, duskF: 0, stormF: 0, dayF: 1 };

// Preview cameras: eye height 3 m (gameplay eye height), inside the pit, looking up at each
// hologram. They are illustrative — not the 6 gameplay scorecard viewpoints.
export const PREVIEW_VIEWS = [
  { id: 'halo_night',   holo: 'halo',   pos: [40, 3, -150], target: [-300, 1080, -700], time: 13.7, state: NIGHT },
  { id: 'sphere_night', holo: 'sphere', pos: [120, 3, 30],  target: [80, 560, -330],    time: 13.7, state: NIGHT },
  { id: 'banner_night', holo: 'banner', pos: [0, 3, 0],     target: [-520, 520, 330],   time: 13.7, state: NIGHT },
  { id: 'rune_night',   holo: 'rune',   pos: [0, 3, 0],     target: [170, 380, 520],    time: 13.7, state: NIGHT },
  { id: 'halo_show',    holo: 'halo',   pos: [40, 3, -150], target: [-300, 1080, -700], time: 13.7, state: NIGHT, show: 1.0, phase: 0.35, showDur: 2.0 },
  { id: 'sphere_show',  holo: 'sphere', pos: [120, 3, 30],  target: [80, 560, -330],    time: 13.7, state: NIGHT, show: 1.0, phase: 0.55, showDur: 2.0 },
  { id: 'banner_show',  holo: 'banner', pos: [0, 3, 0],     target: [-520, 520, 330],   time: 13.7, state: NIGHT, show: 1.0, phase: 0.70, showDur: 2.0 },
  { id: 'rune_show',    holo: 'rune',   pos: [0, 3, 0],     target: [170, 380, 520],    time: 13.7, state: NIGHT, show: 1.0, phase: 0.85, showDur: 2.0 },
  { id: 'halo_mid',     holo: 'halo',   pos: [40, 3, -150], target: [-300, 1080, -700], time: 13.7, state: NIGHT, show: 0.5, phase: 0.20, showDur: 2.0 },
  { id: 'rune_mid',     holo: 'rune',   pos: [0, 3, 0],     target: [170, 380, 520],    time: 13.7, state: NIGHT, show: 0.5, phase: 0.20, showDur: 2.0 },
  { id: 'sphere_day',   holo: 'sphere', pos: [120, 3, 30],  target: [80, 560, -330],    time: 13.7, state: DAY },
];

const KEY_TO_INDEX = { halo: 0, sphere: 1, banner: 2, rune: 3 };
const views = [];
let poses = null;
for (const v of PREVIEW_VIEWS) {
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, W / H, 0.4, 9000);
  camera.position.set(v.pos[0], v.pos[1], v.pos[2]);
  camera.lookAt(v.target[0], v.target[1], v.target[2]);
  camera.updateMatrixWorld();
  camera.updateProjectionMatrix();
  const holo = createSkyHolo(scene, { pixelRatio: 1.0, height: H });
  poses = holo.poses;
  const show = v.show || 0;
  const phase = v.phase || 0;
  const dur = v.showDur || 0;
  if (show > 0) {
    holo.setShow(0, 0);
    holo.update(1 / 60, v.time - dur, camera, v.state);   // baseline clocks up to the show start
    holo.setShow(show, phase);
    holo.update(1 / 60, v.time, camera, v.state);         // accelerate over the last `dur` seconds
  } else {
    holo.setShow(0, 0);
    holo.update(1 / 60, v.time, camera, v.state);         // baseline: uShowT === uTime
  }
  const u = holo.materials[KEY_TO_INDEX[v.holo]].uniforms;
  views.push({
    id: v.id, holo: v.holo,
    pos: v.pos, target: v.target, fov: FOV,
    state: v.state,
    showArg: { level: show, phase },
    uniforms: {
      uTime: u.uTime.value, uLevel: u.uLevel.value, uStorm: u.uStorm.value,
      uNight: u.uNight.value, uDusk: u.uDusk.value, uFocal: u.uFocal.value,
      uPR: u.uPR.value, uDetail: u.uDetail.value,
      uShow: u.uShow.value, uShowT: u.uShowT.value, uShowPh: u.uShowPh.value,
    },
    level: holo.counts.level, showLevel: holo.counts.show, activeDraws: holo.counts.activeDraws,
    visible: holo.group.children[KEY_TO_INDEX[v.holo]].visible,
    baselineClockExact: u.uShowT.value === u.uTime.value,
  });
  holo.dispose();
}

const report = {
  module: 'sky_holo_v2', three: THREE.REVISION,
  output: {
    width: W, height: H, fov: FOV,
    exposure: 1.03 + 0.08, // main.js night: 1.03 + nightF * .08 - dayF * .04
    bloom: { threshold: 0.42, strength: 0.48 * (1 - 0.35), radius: 0.62 }, // hi tier at night
  },
  poses,
  views,
};
mkdirSync(path.dirname(outFile), { recursive: true });
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
for (const v of views) {
  const u = v.uniforms;
  console.log(v.id.padEnd(13), 'uLevel=' + u.uLevel.toFixed(3), 'uShow=' + u.uShow.toFixed(2), 'uShowPh=' + u.uShowPh.toFixed(2),
    'uShowT=' + u.uShowT.toFixed(3), 'uTime=' + u.uTime.toFixed(3), 'exact=' + v.baselineClockExact, 'visible=' + v.visible, 'draws=' + v.activeDraws);
}
console.log('wrote', outFile);
