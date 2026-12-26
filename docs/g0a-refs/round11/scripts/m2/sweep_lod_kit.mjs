#!/usr/bin/env node
// CULL LOD sweep WITH the real festival kit present (m12 GLB fallback in _glb.mjs).
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const base = { ...M.CULL };
const combos = [
  [2.0, 3.2, 2.0, 2.4],
  [2.4, 3.2, 2.2, 2.4],
  [2.4, 3.6, 2.2, 2.6],
  [2.6, 3.6, 2.2, 2.6],
  [2.5, 4.0, 2.2, 2.6],
];
for (const [lodPx, lodAllPx, lodCellMax, lodAllCellMax] of combos) {
  Object.assign(M.CULL, base, { lodPx, lodAllPx, lodCellMax, lodAllCellMax });
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  console.log(`lodPx=${lodPx} lodAllPx=${lodAllPx} cap=${lodCellMax}/${lodAllCellMax} | hi ${hi.stats.draws}d ${hi.stats.tris}t (core ${hi.stats.tris - hi.stats.festival.tris}, kit ${hi.stats.festival.tris}) | std ${std.stats.draws}d ${std.stats.tris}t (kit ${std.stats.festival.tris})`);
}
