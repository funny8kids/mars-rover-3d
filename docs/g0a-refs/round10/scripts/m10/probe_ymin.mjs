#!/usr/bin/env node
// World-space y range per asset of the baked static batch + tris below thresholds.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_diag.js'));
const per = new Map();
globalThis.__RSB_DIAG__ = (material, chunk, ctx) => {
  if (ctx.startsWith('inst|')) return;
  const { pos, idx, indexCount } = chunk;
  const nTri = indexCount / 3;
  let rec = per.get(ctx); if (!rec) per.set(ctx, rec = { tris: 0, ymin: Infinity, ymax: -Infinity, neg2: 0, neg10: 0, below1: 0, below5: 0, below10: 0, below15: 0 });
  for (let i = 0; i < pos.length; i += 3) { const y = pos[i+1]; if (y < rec.ymin) rec.ymin = y; if (y > rec.ymax) rec.ymax = y; }
  for (let t = 0; t < nTri; t++) {
    const y0 = pos[idx[t*3]*3+1], y1 = pos[idx[t*3+1]*3+1], y2 = pos[idx[t*3+2]*3+1];
    const mx = Math.max(y0, y1, y2), mn = Math.min(y0, y1, y2);
    if (mx < -2) rec.neg2++;
    if (mx < -10) rec.neg10++;
    if (mx < 1) rec.below1++;
    if (mx < 5) rec.below5++;
    if (mx < 10) rec.below10++;
    if (mx < 15) rec.below15++;
  }
  rec.tris += nTri;
};
const mg = await M.createMegacity(new THREE.Scene(), {});
for (const [k, v] of [...per.entries()].sort((a,b)=>a[1].ymin-b[1].ymin)) {
  console.log(k.padEnd(42), `ymin=${v.ymin.toFixed(1).padStart(6)} ymax=${v.ymax.toFixed(0).padStart(5)} tris=${String(v.tris).padStart(6)} <1:${String(v.below1).padStart(5)} <5:${String(v.below5).padStart(5)} <10:${String(v.below10).padStart(5)} <15:${String(v.below15).padStart(5)}`);
}
