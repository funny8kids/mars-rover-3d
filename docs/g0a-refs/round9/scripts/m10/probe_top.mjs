#!/usr/bin/env node
// Probe top-region geometry of a GLB node: vertices grouped by y-band -> radial extents and
// coarse xz occupancy grid.
// Usage: node probe_top.mjs <glb> <nodeName> <yMin> <yMax> <band> [cell]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, yMinS, yMaxS, bandS, cellS] = process.argv.slice(2);
const yMin = +yMinS, yMax = +yMaxS, band = +(bandS || 10), cell = +(cellS || 6);
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene;
root.updateMatrixWorld(true);
let node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const pts = [];
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    pts.push([v.x, v.y, v.z]);
  }
});
console.log(`node ${nodeName}: ${pts.length} verts, y range ${Math.min(...pts.map(p=>p[1])).toFixed(2)}..${Math.max(...pts.map(p=>p[1])).toFixed(2)}`);
for (let y0 = Math.floor(yMin / band) * band; y0 < yMax; y0 += band) {
  const sel = pts.filter((p) => p[1] >= y0 && p[1] < y0 + band);
  if (!sel.length) { console.log(`band y[${y0},${y0 + band}): none`); continue; }
  let rMax = 0, rMin = Infinity, xMin = 1e9, xMax = -1e9, zMin = 1e9, zMax = -1e9;
  for (const [x, y, z] of sel) {
    const r = Math.hypot(x, z);
    rMax = Math.max(rMax, r); rMin = Math.min(rMin, r);
    xMin = Math.min(xMin, x); xMax = Math.max(xMax, x);
    zMin = Math.min(zMin, z); zMax = Math.max(zMax, z);
  }
  console.log(`band y[${y0},${y0 + band}): n=${sel.length} r=[${rMin.toFixed(1)},${rMax.toFixed(1)}] x=[${xMin.toFixed(1)},${xMax.toFixed(1)}] z=[${zMin.toFixed(1)},${zMax.toFixed(1)}]`);
  // coarse grid (cell m) with vertex counts for top bands only
  if (y0 >= yMax - 4 * band) {
    const grid = new Map();
    for (const [x, y, z] of sel) {
      const gx = Math.round(x / cell), gz = Math.round(z / cell);
      const k = gx + ',' + gz;
      const g = grid.get(k) || { n: 0, gx, gz, ymax: -1e9 };
      g.n++; g.ymax = Math.max(g.ymax, y);
      grid.set(k, g);
    }
    const rows = [...grid.values()].sort((a, b) => a.gz - b.gz || a.gx - b.gx);
    console.log('  grid(cell=' + cell + 'm) gx,gz:count@ymax');
    console.log('  ' + rows.map((g) => `${g.gx},${g.gz}:${g.n}@${g.ymax.toFixed(0)}`).join('  '));
  }
}
