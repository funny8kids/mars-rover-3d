#!/usr/bin/env node
// Region stats probe: vertices inside xz box and y>threshold → bbox, ymax, centroid of top 10%.
// Usage: node probe_region.mjs <glb> <node> <x0> <x1> <z0> <z1> <yMin>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, x0S, x1S, z0S, z1S, yMinS] = process.argv.slice(2);
const x0 = +x0S, x1 = +x1S, z0 = +z0S, z1 = +z1S, yMin = +yMinS;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const pts = [];
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.x < x0 || v.x > x1 || v.z < z0 || v.z > z1 || v.y < yMin) continue;
    pts.push([v.x, v.y, v.z]);
  }
});
if (!pts.length) { console.log('none'); process.exit(0); }
let ymax = -1e9; for (const p of pts) ymax = Math.max(ymax, p[1]);
const top = pts.filter((p) => p[1] >= ymax - 4);
let sx = 0, sy = 0, sz = 0, xa = 1e9, xb = -1e9, za = 1e9, zb = -1e9;
for (const [x, y, z] of top) { sx += x; sy += y; sz += z; xa = Math.min(xa, x); xb = Math.max(xb, x); za = Math.min(za, z); zb = Math.max(zb, z); }
const n = top.length;
console.log(`n=${pts.length} ymax=${ymax.toFixed(2)} top4m n=${n} centroid=(${(sx / n).toFixed(2)}, ${(sy / n).toFixed(2)}, ${(sz / n).toFixed(2)}) x=[${xa.toFixed(1)},${xb.toFixed(1)}] z=[${za.toFixed(1)},${zb.toFixed(1)}]`);
