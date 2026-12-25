// Dump heightAt (analytic) over the storm-site footprint for a Blender runtime render.
import fs from 'node:fs';
import { heightAt } from '../../../../src/world/height.js';
const x0 = -71, x1 = -56, z0 = -6, z1 = 10, step = 0.4;
const nx = Math.round((x1 - x0) / step) + 1, nz = Math.round((z1 - z0) / step) + 1;
const heights = [];
for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
  const x = x0 + i * step, z = z0 + j * step;
  heights.push(+heightAt(x, z).toFixed(4));
}
fs.writeFileSync(process.argv[2], JSON.stringify({ x0, z0, step, nx, nz, heights }));
console.log('wrote', process.argv[2], nx, nz, 'min', Math.min(...heights), 'max', Math.max(...heights));
