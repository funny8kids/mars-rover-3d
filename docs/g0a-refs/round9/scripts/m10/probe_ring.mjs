#!/usr/bin/env node
// Annulus x sector max-y map (host-local, centre cx,cz).
// Usage: node probe_ring.mjs <glb> <node> <cx> <cz> <rMax> <dr> <sectDeg> <yMin> <yMax>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, cxS, czS, rMaxS, drS, sectS, yMinS, yMaxS] = process.argv.slice(2);
const cx = +cxS, cz = +czS, rMax = +rMaxS, dr = +drS, sect = +sectS, yMin = +yMinS, yMax = +yMaxS;
const D = Math.PI / 180;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const nr = Math.round(rMax / dr), ns = Math.round(360 / sect);
const grid = Array.from({ length: nr }, () => new Array(ns).fill(-1e9));
const cnt = Array.from({ length: nr }, () => new Array(ns).fill(0));
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.y < yMin || v.y > yMax) continue;
    const dx = v.x - cx, dz = v.z - cz;
    const r = Math.hypot(dx, dz);
    const ri = Math.floor(r / dr);
    if (ri < 0 || ri >= nr) continue;
    let az = Math.atan2(dz, dx) / D; if (az < 0) az += 360;
    const si = Math.floor(az / sect) % ns;
    if (v.y > grid[ri][si]) grid[ri][si] = v.y;
    cnt[ri][si]++;
  }
});
let head = 'r\\az ';
for (let s = 0; s < ns; s++) head += String(s * sect).padStart(4);
console.log(head);
for (let ri = 0; ri < nr; ri++) {
  let row = String(ri * dr).padStart(4) + ' ';
  for (let s = 0; s < ns; s++) row += (grid[ri][s] < -1e8 ? '.' : String(Math.round(grid[ri][s]))).padStart(4);
  console.log(row);
}
