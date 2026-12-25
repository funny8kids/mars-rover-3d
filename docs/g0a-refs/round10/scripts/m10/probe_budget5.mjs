#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const combos = [
  // px, lod, all, cm, rPlay, yPlay
  [1.0, 1.5, 0, 1.2, 270, 140],
  [1.0, 1.5, 0, 1.2, 252, 80],
  [1.0, 1.5, 0, 1.2, 252, 50],
  [1.0, 1.5, 0, 1.2, 240, 50],
  [1.0, 1.5, 1.0, 1.2, 252, 80],
  [1.0, 1.5, 1.2, 1.2, 252, 80],
  [1.0, 1.5, 1.5, 1.2, 252, 80],
  [1.0, 2.0, 1.5, 1.5, 252, 80],
];
for (const [px, lod, all, cm, rp, yp] of combos) {
  M.CULL.pxArea = px; M.CULL.tinyPxArea = Math.min(0.15, px * 0.3); M.CULL.lodPx = lod; M.CULL.lodAllPx = all; M.CULL.lodCellMax = cm; M.CULL.rPlay = rp; M.CULL.yPlay = yp;
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  console.log(`px=${px} lod=${lod} all=${all} cm=${cm} rp=${rp} yp=${yp} | hi=${hi.stats.tris} core=${hi.stats.tris - hi.stats.crown.tris} | std=${std.stats.tris}`);
}
