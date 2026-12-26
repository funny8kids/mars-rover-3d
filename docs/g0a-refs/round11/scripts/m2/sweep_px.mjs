#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const cand = process.argv[2] || path.join(OUT, '..', '..', '..', 'src', 'world', 'megacity.js');
const M = await loadCandidate(cand);
const base = { ...M.CULL };
for (const px of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8]) {
  Object.assign(M.CULL, base, { pxArea: px, tinyPxArea: Math.min(0.15, px * 0.3) });
  const hi = await M.createMegacity(new THREE.Scene(), {});
  console.log(`px=${px} | hi ${hi.stats.draws}d ${hi.stats.tris}t byGroup=${JSON.stringify(hi.stats.drawsByGroup)} cull=${JSON.stringify(hi.stats.cull)}`);
}
