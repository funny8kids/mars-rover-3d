#!/usr/bin/env node
// Sweep CULL knobs on a candidate megacity.js -> per-quality tris / draws + per-asset table.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const cand = process.argv[2] || path.join(OUT, '..', '..', '..', 'src', 'world', 'megacity.js');
const M = await loadCandidate(cand);
const combos = [
  // px, lodPx, lodAllPx, lodCellMax, lodAllCellMax
  [1.0, 1.2, 2.4, 1.5, 1.8],   // R10 baseline
  [1.0, 2.0, 2.4, 1.5, 1.8],
  [1.0, 2.5, 2.4, 1.5, 1.8],
  [1.0, 1.2, 3.2, 1.5, 1.8],
  [1.0, 1.2, 2.4, 1.5, 2.4],
  [1.0, 2.0, 3.2, 1.5, 2.4],
  [1.5, 2.0, 3.2, 1.5, 2.4],
  [1.0, 2.5, 4.0, 1.5, 2.6],
];
const base = { ...M.CULL };
for (const [px, lod, all, cm, allcm] of combos) {
  Object.assign(M.CULL, base, { pxArea: px, tinyPxArea: Math.min(0.15, px * 0.3), lodPx: lod, lodAllPx: all, lodCellMax: cm, lodAllCellMax: allcm });
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  console.log(`px=${px} lod=${lod} all=${all} cm=${cm} allcm=${allcm} | hi ${hi.stats.draws}d ${hi.stats.tris}t | std ${std.stats.draws}d ${std.stats.tris}t | cull ${JSON.stringify(hi.stats.cull)}`);
}
// per-asset for baseline
Object.assign(M.CULL, base);
for (const q of ['hi', 'std']) {
  const mg = await M.createMegacity(new THREE.Scene(), q === 'hi' ? {} : { quality: 'std' });
  console.log(`\n== ${q} byAsset tris`);
  const rows = Object.entries(mg.stats.byAsset).map(([k, v]) => [k, v.tris, v.instances]).sort((a, b) => b[1] - a[1]);
  for (const [k, t, n] of rows) console.log(`  ${String(t).padStart(7)}  x${String(n).padStart(2)}  ${k}`);
}
