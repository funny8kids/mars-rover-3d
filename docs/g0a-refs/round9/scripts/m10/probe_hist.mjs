#!/usr/bin/env node
// y-histogram + xz extents of vertices in a box, 1 m bins.
// Usage: node probe_hist.mjs <glb> <node> <x0> <x1> <z0> <z1> <yMin> <yMax>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, x0S, x1S, z0S, z1S, yMinS, yMaxS] = process.argv.slice(2);
const x0 = +x0S, x1 = +x1S, z0 = +z0S, z1 = +z1S, yMin = +yMinS, yMax = +yMaxS;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const bins = new Map();
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.x < x0 || v.x > x1 || v.z < z0 || v.z > z1 || v.y < yMin || v.y > yMax) continue;
    const k = Math.floor(v.y);
    const b = bins.get(k) || { n: 0, xa: 1e9, xb: -1e9, za: 1e9, zb: -1e9, sx: 0, sz: 0 };
    b.n++; b.xa = Math.min(b.xa, v.x); b.xb = Math.max(b.xb, v.x); b.za = Math.min(b.za, v.z); b.zb = Math.max(b.zb, v.z);
    b.sx += v.x; b.sz += v.z; bins.set(k, b);
  }
});
for (const k of [...bins.keys()].sort((a, b) => b - a)) {
  const b = bins.get(k);
  console.log(`y[${k},${k + 1}): n=${b.n} x=[${b.xa.toFixed(1)},${b.xb.toFixed(1)}] z=[${b.za.toFixed(1)},${b.zb.toFixed(1)}] mean=(${(b.sx / b.n).toFixed(1)},${(b.sz / b.n).toFixed(1)})`);
}
