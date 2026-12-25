#!/usr/bin/env node
// Sub-pixel cull yield with 3D distance to the playable cylinder (r<=R0, 0<=y<=YMAX),
// FOV 55 (gameplay), 720p. Also reports edge-length variant and ground/bottom cull union.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';

const quality = process.argv[2] || 'hi';
const R0 = Number(process.argv[3] || 270), YMAX = Number(process.argv[4] || 140);
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_diag.js'));
const PXT = [0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5];
const EDT = [0.5, 1.0, 1.5, 2.0];
const T = { tris: 0, ground: 0, px: PXT.map(() => 0), ed: EDT.map(() => 0), union05: 0, union075: 0 };
const per = new Map();
const MPX = 2 * Math.tan(55 * Math.PI / 360) / 720; // m per px per m distance (FOV55)
globalThis.__RSB_DIAG__ = (material, chunk, ctx) => {
  if (ctx.startsWith('inst|')) return;
  const { pos, idx, indexCount } = chunk;
  const nTri = indexCount / 3;
  for (let t = 0; t < nTri; t++) {
    const i0 = idx[t*3], i1 = idx[t*3+1], i2 = idx[t*3+2];
    const ax = pos[i0*3], ay = pos[i0*3+1], az = pos[i0*3+2];
    const bx = pos[i1*3], by = pos[i1*3+1], bz = pos[i1*3+2];
    const cx = pos[i2*3], cy = pos[i2*3+1], cz = pos[i2*3+2];
    const maxY = Math.max(ay, by, cy);
    const e1x = bx-ax, e1y = by-ay, e1z = bz-az;
    const e2x = cx-ax, e2y = cy-ay, e2z = cz-az;
    const nx = e1y*e2z - e1z*e2y, ny = e1z*e2x - e1x*e2z, nz = e1x*e2y - e1y*e2x;
    const len = Math.hypot(nx, ny, nz);
    const area = 0.5 * len;
    let ground = false;
    if (maxY < 0) ground = true;
    else if (maxY < 1.0 && len > 0 && ny / len < -0.25) ground = true;
    // closest point to playable cylinder: approx using centroid
    const mx = (ax+bx+cx)/3, my = (ay+by+cy)/3, mz = (az+bz+cz)/3;
    const rr = Math.hypot(mx, mz);
    const hEx = Math.max(0, rr - R0);
    const vEx = Math.max(0, my - YMAX, -my);
    const dmin = Math.max(1, Math.hypot(hEx, vEx));
    const pxArea = area / ((MPX * dmin) ** 2);
    const e1 = Math.hypot(e1x,e1y,e1z), e2 = Math.hypot(cx-ax,cy-ay,cz-az), e3 = Math.hypot(cx-bx,cy-by,cz-bz);
    const maxEdgePx = Math.max(e1,e2,e3) / (MPX * dmin);
    if (ground) T.ground++;
    let cull05 = ground, cull075 = ground;
    for (let k = 0; k < PXT.length; k++) if (pxArea < PXT[k]) { T.px[k]++; if (PXT[k] === 0.5) cull05 = true; if (PXT[k] === 0.75) cull075 = true; }
    for (let k = 0; k < EDT.length; k++) if (maxEdgePx < EDT[k]) T.ed[k]++;
    if (cull05) T.union05++;
    if (cull075) T.union075++;
  }
  T.tris += nTri;
};
const mg = await M.createMegacity(new THREE.Scene(), quality === 'hi' ? {} : { quality });
console.log(`R0=${R0} YMAX=${YMAX} FOV55 720p; baked static tris=${T.tris}`);
console.log(`ground/bottom cull: ${T.ground}`);
PXT.forEach((p, k) => console.log(`  pxArea<${p}: ${T.px[k]}`));
EDT.forEach((p, k) => console.log(`  maxEdgePx<${p}: ${T.ed[k]}`));
console.log(`union ground + px<0.5: ${T.union05}   union ground + px<0.75: ${T.union075}`);
