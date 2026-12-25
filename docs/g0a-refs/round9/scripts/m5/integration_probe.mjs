#!/usr/bin/env node
// m5 integration probe — night_show against the REAL R8 src/fx/sky_holo.js handle (no setShow →
// uLevel fallback path), in the exact call order main.js will use (skyHolo.update then
// nightShow.update). Prints the uLevel trace and exits 0 when the fallback multiplies and restores.
// Run: .scratch/node/bin/node .ultramath/smy2mscs2/m5/scripts/integration_probe.mjs
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const { createNightShow } = await import(pathToFileURL(path.join(HERE, '..', 'out', 'night_show.js')).href);
const { createSkyHolo } = await import(pathToFileURL(path.join(REPO, 'src', 'fx', 'sky_holo.js')).href);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
camera.position.set(0, 40, 300);
const holo = createSkyHolo(scene, { pixelRatio: 1, height: 900 });
console.log('R8 sky_holo handle: has setShow =', typeof holo.setShow, ' uniforms =', holo.uniforms.length);

const show = createNightShow({ skyHolo: holo });
const DT = 1 / 60;
let maxLevel = 0, maxRatio = 0, minRatio = 10, bad = 0, restoredAfter = false;
let activeFrames = 0;
for (let i = 0; i <= Math.round(36.2 / DT); i++) {
  const el = i * DT;
  const st = { nightF: 1, duskF: 0, stormF: 0 };
  holo.update(DT, el, camera, st);                 // main.js order: skyHolo first
  show.update(DT, el, st);                         // then nightShow (same frame multiply)
  const ss = show.state;
  if (ss.active) {
    activeFrames++;
    if (ss.level > maxLevel) maxLevel = ss.level;
    for (let k = 0; k < holo.uniforms.length; k++) {
      const ratio = holo.uniforms[k].uLevel.value / 1.0;   // base level at nightF=1 is 1
      if (ratio > maxRatio) maxRatio = ratio;
      if (ratio < minRatio) minRatio = ratio;
      if (ratio < 1 - 1e-12 || ratio > 1 + 0.6 + 1e-9) bad++;
    }
  }
}
const baseAfter = holo.uniforms.map((u) => +u.uLevel.value.toFixed(6));
restoredAfter = holo.uniforms.every((u) => Math.abs(u.uLevel.value - 1) < 1e-9);
console.log(JSON.stringify({
  activeFrames, maxLevel: +maxLevel.toFixed(4), maxRatio: +maxRatio.toFixed(4),
  minRatio: +minRatio.toFixed(4), bad, baseAfter, restoredAfter,
}, null, 1));
process.exit(bad === 0 && restoredAfter && maxRatio > 1.59 ? 0 : 1);
