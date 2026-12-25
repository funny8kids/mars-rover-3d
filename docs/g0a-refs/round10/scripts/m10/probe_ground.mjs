#!/usr/bin/env node
// Terrain height around the city ring: is the ground at y~0 outside the crater rim?
import { surfaceAt } from '../../../../src/world/height.js';
const rows = [];
for (const r of [250, 260, 265, 270, 280, 300, 340, 400, 440, 500, 560, 600, 640, 700, 800]) {
  let mn = Infinity, mx = -Infinity, sum = 0, n = 0;
  for (let k = 0; k < 72; k++) {
    const a = k / 72 * Math.PI * 2;
    const h = surfaceAt(r * Math.cos(a), r * Math.sin(a));
    mn = Math.min(mn, h); mx = Math.max(mx, h); sum += h; n++;
  }
  rows.push({ r, min: +mn.toFixed(2), mean: +(sum/n).toFixed(2), max: +mx.toFixed(2) });
}
console.log(JSON.stringify(rows));
