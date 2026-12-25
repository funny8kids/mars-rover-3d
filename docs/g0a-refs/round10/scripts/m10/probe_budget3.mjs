#!/usr/bin/env node
// Sweep CULL knobs including whole-city LOD.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const combos = [
  [0.5, 0.9, 0, 1.2], [0.5, 0.9, 0.8, 1.2], [0.5, 0.9, 1.2, 1.2], [0.5, 0.9, 1.6, 1.2],
  [1.0, 0.9, 0, 1.2], [1.0, 0.9, 0.8, 1.2], [1.0, 0.9, 1.2, 1.2], [1.0, 1.5, 1.2, 1.2],
  [0.75, 1.2, 0.8, 1.2], [0.75, 1.2, 1.2, 1.2],
];
for (const [px, lod, all, cm] of combos) {
  M.CULL.pxArea = px; M.CULL.tinyPxArea = Math.min(0.15, px * 0.3); M.CULL.lodPx = lod; M.CULL.lodAllPx = all; M.CULL.lodCellMax = cm;
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  console.log(`px=${px} lod=${lod} all=${all} cm=${cm} | hi=${hi.stats.tris} (crown ${hi.stats.crown.tris} show ${hi.stats.showArrays.tris}) | std=${std.stats.tris} (crown ${std.stats.crown.tris} show ${std.stats.showArrays.tris})`);
}
