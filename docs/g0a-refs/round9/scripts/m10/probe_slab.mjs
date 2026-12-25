#!/usr/bin/env node
// Slab occupancy grid at a y-range: prints an ASCII map + top-surface height map (max y per cell).
// Usage: node probe_slab.mjs <glb> <node> <yLo> <yHi> <cell> <half>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, yLoS, yHiS, cellS, halfS] = process.argv.slice(2);
const yLo = +yLoS, yHi = +yHiS, cell = +cellS, half = +halfS;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const grid = new Map();
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.y < yLo || v.y > yHi) continue;
    const gx = Math.round(v.x / cell), gz = Math.round(v.z / cell);
    if (Math.abs(gx) > half / cell || Math.abs(gz) > half / cell) continue;
    const k = gx + ',' + gz;
    const g = grid.get(k) || { n: 0, ymax: -1e9 };
    g.n++; g.ymax = Math.max(g.ymax, v.y);
    grid.set(k, g);
  }
});
const n = Math.round(half / cell);
console.log(`slab y[${yLo},${yHi}] cell=${cell} (rows z=-half..+half, cols x=-half..+half); digit = floor(ymax/10) or '.'`);
for (let gz = -n; gz <= n; gz++) {
  let row = '';
  for (let gx = -n; gx <= n; gx++) {
    const g = grid.get(gx + ',' + gz);
    if (!g) { row += ' . '; continue; }
    row += String(Math.max(0, Math.floor(g.ymax / 10))).padStart(2, '0') + ' ';
  }
  console.log(`gz=${String(gz).padStart(3)} | ${row}`);
}
