#!/usr/bin/env node
// Festival kit tris by node (hi / std) from the real GLB.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_glb.mjs';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const base = {};
for (const q of ['hi', 'std']) {
  const opts = q === 'hi' ? {} : { quality: 'std' };
  const b = await M.createMegacity(new THREE.Scene(), opts);
  base[q] = b.stats.tris;
  console.log(q, 'base', b.stats.draws, b.stats.tris, 'kit', b.stats.festival.tris, JSON.stringify(b.stats.festival.byNode));
  for (const node of ['mortar_pod', 'lantern_rig', 'stage_sign']) {
    const m = await M.createMegacity(new THREE.Scene(), { ...opts, plan: { festivalKit: { skip: [node] } } });
    console.log(' ', q, 'without', node.padEnd(12), 'delta', b.stats.tris - m.stats.tris, 'draws', m.stats.draws);
  }
}
