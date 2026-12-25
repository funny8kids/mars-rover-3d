#!/usr/bin/env node
// Top-surface height map: per xz cell (cell m) prints integer ymax (or 0) of vertices in y<=yMax.
// Usage: node probe_ymap.mjs <glb> <node> <yMin> <yMax> <cell> <x0> <x1> <z0> <z1>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, yMinS, yMaxS, cellS, x0S, x1S, z0S, z1S] = process.argv.slice(2);
const yMin = +yMinS, yMax = +yMaxS, cell = +cellS, x0 = +x0S, x1 = +x1S, z0 = +z0S, z1 = +z1S;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const map = new Map();
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.y < yMin || v.y > yMax) continue;
    if (v.x < x0 || v.x > x1 || v.z < z0 || v.z > z1) continue;
    const gx = Math.floor((v.x - x0) / cell), gz = Math.floor((v.z - z0) / cell);
    const k = gx + ',' + gz;
    const cur = map.get(k) || -1e9;
    if (v.y > cur) map.set(k, v.y);
  }
});
const nx = Math.ceil((x1 - x0) / cell), nz = Math.ceil((z1 - z0) / cell);
console.log(`ymap cell=${cell} x=[${x0},${x1}] z=[${z0},${z1}] y<=${yMax} (integer ymax, 0=none)`);
let head = '      ';
for (let gx = 0; gx < nx; gx++) head += String(Math.round(x0 + (gx + 0.5) * cell)).padStart(4);
console.log(head);
for (let gz = 0; gz < nz; gz++) {
  let row = String(Math.round(z0 + (gz + 0.5) * cell)).padStart(5) + ' ';
  for (let gx = 0; gx < nx; gx++) {
    const y = map.get(gx + ',' + gz);
    row += (y === undefined ? '.' : String(Math.round(y))).padStart(4);
  }
  console.log(row);
}
