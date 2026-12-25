#!/usr/bin/env node
// Projected-pixel-area cull yield: per-triangle min distance to the playable cylinder (r<=R0),
// px area at 720p / FOV60, and yields for several thresholds (plus ground cull combos).
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';

const quality = process.argv[2] || 'hi';
const R0 = Number(process.argv[3] || 280);
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_diag.js'));
const T = { tris: 0, ground: 0, px: [0.02, 0.05, 0.1, 0.25, 0.5, 1.0].map(() => 0), pxGround: [0.02, 0.05, 0.1, 0.25, 0.5, 1.0].map(() => 0) };
const per = new Map();
const PX = [0.02, 0.05, 0.1, 0.25, 0.5, 1.0];
const MPX = 2 * Math.tan(Math.PI / 6) / 720; // metres per pixel per metre distance
globalThis.__RSB_DIAG__ = (material, chunk, ctx) => {
  if (ctx.startsWith('inst|')) return;
  const { pos, idx, indexCount } = chunk;
  const nTri = indexCount / 3;
  let rec = per.get(ctx); if (!rec) per.set(ctx, rec = { tris: 0, g: 0, px: PX.map(() => 0) });
  for (let t = 0; t < nTri; t++) {
    const i0 = idx[t*3], i1 = idx[t*3+1], i2 = idx[t*3+2];
    const ax = pos[i0*3], ay = pos[i0*3+1], az = pos[i0*3+2];
    const bx = pos[i1*3], by = pos[i1*3+1], bz = pos[i1*3+2];
    const cx = pos[i2*3], cy = pos[i2*3+1], cz = pos[i2*3+2];
    const maxY = Math.max(ay, by, cy);
    let ground = false;
    if (maxY < 0) ground = true;
    else if (maxY < 1.0) {
      const e1x = bx-ax, e1y = by-ay, e1z = bz-az;
      const e2x = cx-ax, e2y = cy-ay, e2z = cz-az;
      const nx = e1y*e2z - e1z*e2y, ny = e1z*e2x - e1x*e2z, nz = e1x*e2y - e1y*e2x;
      const len = Math.hypot(nx, ny, nz) || 1;
      if (ny / len < -0.25) ground = true;
    }
    const e1x = bx-ax, e1y = by-ay, e1z = bz-az;
    const e2x = cx-ax, e2y = cy-ay, e2z = cz-az;
    const nx = e1y*e2z - e1z*e2y, ny = e1z*e2x - e1x*e2z, nz = e1x*e2y - e1y*e2x;
    const area = 0.5 * Math.hypot(nx, ny, nz);
    const rTri = Math.hypot((ax+bx+cx)/3, (az+bz+cz)/3);
    const dmin = Math.max(1, rTri - R0);
    const pxArea = area / ((MPX * dmin) ** 2);
    if (ground) { T.ground++; rec.g++; }
    for (let k = 0; k < PX.length; k++) {
      if (pxArea < PX[k]) { T.px[k]++; rec.px[k]++; if (ground) T.pxGround[k]++; }
    }
  }
  T.tris += nTri; rec.tris += nTri;
};
const mg = await M.createMegacity(new THREE.Scene(), quality === 'hi' ? {} : { quality });
console.log('R0 =', R0, 'total baked tris', T.tris, 'ground-cull', T.ground);
PX.forEach((p, k) => console.log(`  pxArea<${p}: ${T.px[k]}  (+ground union ${T.px[k] + T.ground - T.pxGround[k]})`));
for (const [k, v] of [...per.entries()].sort((a,b)=>b[1].px[3]-a[1].px[3]).slice(0, 25)) console.log(k.padEnd(42), String(v.tris).padStart(6), 'g', String(v.g).padStart(4), 'px<0.1', String(v.px[2]).padStart(5), 'px<0.25', String(v.px[3]).padStart(5), 'px<0.5', String(v.px[4]).padStart(5));
