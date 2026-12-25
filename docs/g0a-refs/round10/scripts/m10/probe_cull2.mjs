#!/usr/bin/env node
// World-space cull-yield probe v2: per-asset attribution for the baked static batch.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';

const quality = process.argv[2] || 'hi';
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_diag.js'));
const per = new Map();
const T = { tris: 0, sub0: 0, subNeg: 0, under: 0, lowDown: 0 };
globalThis.__RSB_DIAG__ = (material, chunk, ctx) => {
  const { pos, idx, indexCount } = chunk;
  const nTri = indexCount / 3;
  let sub0 = 0, subNeg = 0, under = 0, ld = 0;
  for (let t = 0; t < nTri; t++) {
    const i0 = idx[t*3], i1 = idx[t*3+1], i2 = idx[t*3+2];
    const y0 = pos[i0*3+1], y1 = pos[i1*3+1], y2 = pos[i2*3+1];
    const maxY = Math.max(y0, y1, y2);
    if (maxY < 0) sub0++;
    if (maxY < -2.0) subNeg++;
    if (maxY < 0.5) under++;
    if (maxY < 1.0) {
      const ax = pos[i0*3], az = pos[i0*3+2];
      const bx = pos[i1*3], bz = pos[i1*3+2];
      const cx = pos[i2*3], cz = pos[i2*3+2];
      const e1x = bx-ax, e1y = y1-y0, e1z = bz-az;
      const e2x = cx-ax, e2y = y2-y0, e2z = cz-az;
      const nx = e1y*e2z - e1z*e2y, ny = e1z*e2x - e1x*e2z, nz = e1x*e2y - e1y*e2x;
      const len = Math.hypot(nx, ny, nz) || 1;
      if (ny/len < -0.25) ld++;
    }
  }
  const rec = per.get(ctx) || per.set(ctx, { tris: 0, sub0: 0, subNeg: 0, under: 0, lowDown: 0 }).get(ctx);
  rec.tris += nTri; rec.sub0 += sub0; rec.subNeg += subNeg; rec.under += under; rec.lowDown += ld;
  T.tris += nTri; T.sub0 += sub0; T.subNeg += subNeg; T.under += under; T.lowDown += ld;
};
const mg = await M.createMegacity(new THREE.Scene(), quality === 'hi' ? {} : { quality });
console.log(JSON.stringify({ quality, stats: { draws: mg.stats.draws, tris: mg.stats.tris, byGroup: mg.stats.drawsByGroup }, T }, null, 1));
for (const [k, v] of [...per.entries()].sort((a,b)=>(b[1].sub0 + b[1].lowDown) - (a[1].sub0 + a[1].lowDown))) {
  if (v.sub0 + v.lowDown > 20) console.log(k.padEnd(46), JSON.stringify(v));
}
