#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const cand = process.argv[2] || path.join(OUT, '..', '..', '..', 'src', 'world', 'megacity.js');
const M = await loadCandidate(cand);
const base = { ...M.CULL };
const runs = [
  ['base', {}],
  ['lod2_all32_cm24', { lodPx: 2.0, lodAllPx: 3.2, lodCellMax: 2.0, lodAllCellMax: 2.4 }],
  ['lod25_all40_cm26', { lodPx: 2.5, lodAllPx: 4.0, lodCellMax: 2.2, lodAllCellMax: 2.6 }],
  ['lod25_all32_cm24', { lodPx: 2.5, lodAllPx: 3.2, lodCellMax: 2.0, lodAllCellMax: 2.4 }],
  ['lod20_all24_cm18', { lodPx: 2.0, lodAllPx: 2.4, lodCellMax: 1.5, lodAllCellMax: 1.8 }],
];
const tables = {};
for (const [name, ov] of runs) {
  Object.assign(M.CULL, base, ov);
  for (const q of ['hi', 'std']) {
    const mg = await M.createMegacity(new THREE.Scene(), q === 'hi' ? {} : { quality: 'std' });
    tables[name + '/' + q] = Object.fromEntries(Object.entries(mg.stats.byAsset).map(([k, v]) => [k, v.tris]));
    console.log(name, q, mg.stats.draws, mg.stats.tris);
  }
}
const assets = Object.keys(tables['base/hi']);
for (const a of assets) {
  const row = runs.map(([n]) => `${n}:${tables[n + '/hi'][a]}/${tables[n + '/std'][a]}`);
  console.log(a.padEnd(18), row.join('  '));
}
