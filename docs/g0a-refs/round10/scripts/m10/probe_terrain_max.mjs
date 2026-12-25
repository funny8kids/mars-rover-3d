#!/usr/bin/env node
// Radial profile of the HIGHEST terrain over all azimuths (so a triangle below it is buried at
// every azimuth). Builds a 10 m table 240..900 m and prints it as a JS constant + samples.
import { surfaceAt } from '../../../../src/world/height.js';
const bins = [];
for (let r0 = 240; r0 < 900; r0 += 10) {
  let mx = -Infinity;
  for (let k = 0; k < 720; k++) {
    const a = k / 720 * Math.PI * 2;
    // sample the whole annulus [r0, r0+10] on a few radii
    for (const rr of [r0, r0 + 5, r0 + 9.9]) {
      const h = surfaceAt(rr * Math.cos(a), rr * Math.sin(a));
      if (h > mx) mx = h;
    }
  }
  bins.push(+mx.toFixed(2));
}
console.log('const TERRAIN_MAX = [' + bins.join(',') + '];');
const sel = [240, 250, 260, 270, 280, 290, 300, 320, 350, 400, 450, 500, 550, 600, 700, 800, 890];
for (const r of sel) console.log(r, bins[Math.floor((r - 240) / 10)]);
