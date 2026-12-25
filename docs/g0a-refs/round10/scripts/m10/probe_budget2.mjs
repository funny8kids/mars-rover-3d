#!/usr/bin/env node
// Sweep (pxArea, lodPx) grid: hi/std megacity tris.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const cand = process.argv[2] || path.join(OUT, 'out', 'megacity.js');
const M = await loadCandidate(cand);
const combos = [];
for (const px of [0.5, 0.75, 1.0, 1.5]) for (const lod of [0.9, 1.5, 2.0, 3.0]) combos.push([px, lod]);
for (const [px, lod] of combos) {
  M.CULL.pxArea = px; M.CULL.tinyPxArea = Math.min(0.15, px * 0.3); M.CULL.lodPx = lod;
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  console.log(`px=${px} lod=${lod} | hi=${hi.stats.tris} (crown ${hi.stats.crown.tris}, show ${hi.stats.showArrays.tris}) | std=${std.stats.tris} (crown ${std.stats.crown.tris}, show ${std.stats.showArrays.tris})`);
}
