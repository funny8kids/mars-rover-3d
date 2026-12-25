#!/usr/bin/env node
// Budget sweep: total tris for hi/std vs CULL settings (mutates exported CULL before build).
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const cand = process.argv[2] || path.join(OUT, 'out', 'megacity.js');
const M = await loadCandidate(cand);
const settings = (process.argv[3] || '0.5').split(',').map(Number);
for (const px of settings) {
  M.CULL.pxArea = px;
  M.CULL.tinyPxArea = Math.min(0.15, px * 0.3);
  const hi = await M.createMegacity(new THREE.Scene(), {});
  const std = await M.createMegacity(new THREE.Scene(), { quality: 'std' });
  const c = hi.stats.cull;
  console.log(`pxArea=${px} tiny=${M.CULL.tinyPxArea.toFixed(3)} | hi draws=${hi.stats.draws} tris=${hi.stats.tris} (raw ${c.processed} dropped ${c.dropped} g=${c.droppedGround} px=${c.droppedSubpixel}) | std draws=${std.stats.draws} tris=${std.stats.tris} | crown=${hi.stats.crown.tris} show=${hi.stats.showArrays.tris} | std crown=${std.stats.crown.tris} show=${std.stats.showArrays.tris}`);
}
