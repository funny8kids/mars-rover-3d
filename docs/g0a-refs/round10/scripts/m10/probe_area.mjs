#!/usr/bin/env node
// World-space triangle area / edge-length distribution of the baked static batch, per asset.
import * as THREE from 'three';
import path from 'node:path';
import { loadCandidate, OUT } from './_env.mjs';

const quality = process.argv[2] || 'hi';
const M = await loadCandidate(path.join(OUT, '.scratch', 'mg_diag.js'));
const per = new Map();
const AREA_EDGES = [0.01, 0.03, 0.1, 0.25, 0.5, 1, 2];
const EDGE_EDGES = [0.2, 0.4, 0.8, 1.5, 3];
globalThis.__RSB_DIAG__ = (material, chunk, ctx) => {
  if (ctx.startsWith('inst|')) return;
  const { pos, idx, indexCount } = chunk;
  const nTri = indexCount / 3;
  let rec = per.get(ctx);
  if (!rec) per.set(ctx, rec = { tris: 0, area: AREA_EDGES.map(() => 0), edge: EDGE_EDGES.map(() => 0), areaSum: 0 });
  rec.tris += nTri;
  for (let t = 0; t < nTri; t++) {
    const i0 = idx[t*3], i1 = idx[t*3+1], i2 = idx[t*3+2];
    const ax = pos[i0*3], ay = pos[i0*3+1], az = pos[i0*3+2];
    const bx = pos[i1*3], by = pos[i1*3+1], bz = pos[i1*3+2];
    const cx = pos[i2*3], cy = pos[i2*3+1], cz = pos[i2*3+2];
    const e1x = bx-ax, e1y = by-ay, e1z = bz-az;
    const e2x = cx-ax, e2y = cy-ay, e2z = cz-az;
    const e3x = cx-bx, e3y = cy-by, e3z = cz-bz;
    const nx = e1y*e2z - e1z*e2y, ny = e1z*e2x - e1x*e2z, nz = e1x*e2y - e1y*e2x;
    const area = 0.5 * Math.hypot(nx, ny, nz);
    rec.areaSum += area;
    const maxE = Math.max(Math.hypot(e1x,e1y,e1z), Math.hypot(e2x,e2y,e2z), Math.hypot(e3x,e3y,e3z));
    for (let k = 0; k < AREA_EDGES.length; k++) if (area < AREA_EDGES[k]) rec.area[k]++;
    for (let k = 0; k < EDGE_EDGES.length; k++) if (maxE < EDGE_EDGES[k]) rec.edge[k]++;
  }
};
const mg = await M.createMegacity(new THREE.Scene(), quality === 'hi' ? {} : { quality });
const total = { tris: 0, area: AREA_EDGES.map(() => 0), edge: EDGE_EDGES.map(() => 0), areaSum: 0 };
for (const v of per.values()) { total.tris += v.tris; v.area.forEach((c,k)=>total.area[k]+=c); v.edge.forEach((c,k)=>total.edge[k]+=c); total.areaSum += v.areaSum; }
console.log('AREA buckets (tri area < X m2):', AREA_EDGES.map((e,k)=>`${e}:${total.area[k]}`).join('  '));
console.log('EDGE buckets (max edge < X m):', EDGE_EDGES.map((e,k)=>`${e}:${total.edge[k]}`).join('  '));
console.log('total tris baked static:', total.tris, 'areaSum m2:', total.areaSum.toFixed(0));
for (const [k, v] of [...per.entries()].sort((a,b)=>b[1].tris-a[1].tris)) {
  console.log(k.padEnd(42), String(v.tris).padStart(6), ' a<0.1:', String(v.area[2]).padStart(5), ' a<0.25:', String(v.area[3]).padStart(5), ' a<0.5:', String(v.area[4]).padStart(5), ' e<0.4:', String(v.edge[1]).padStart(5), ' e<0.8:', String(v.edge[2]).padStart(5), ' e<1.5:', String(v.edge[3]).padStart(5));
}
