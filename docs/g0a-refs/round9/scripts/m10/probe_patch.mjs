#!/usr/bin/env node
// Horizontal top-facing patch stats in a box & y-band.
// Usage: node probe_patch.mjs <glb> <node> <x0> <x1> <z0> <z1> <yLo> <yHi> [minArea]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, x0S, x1S, z0S, z1S, yLoS, yHiS, minAS] = process.argv.slice(2);
const x0 = +x0S, x1 = +x1S, z0 = +z0S, z1 = +z1S, yLo = +yLoS, yHi = +yHiS, minA = +(minAS || 2);
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
const abv = new THREE.Vector3(), acv = new THREE.Vector3(), nrm = new THREE.Vector3();
const tris = [];
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const idx = o.geometry.index;
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const triCount = idx ? idx.count / 3 : pos.count / 3;
  for (let t = 0; t < triCount; t++) {
    const i0 = idx ? idx.getX(t * 3) : t * 3, i1 = idx ? idx.getX(t * 3 + 1) : t * 3 + 1, i2 = idx ? idx.getX(t * 3 + 2) : t * 3 + 2;
    a.fromBufferAttribute(pos, i0).applyMatrix4(m);
    b.fromBufferAttribute(pos, i1).applyMatrix4(m);
    c.fromBufferAttribute(pos, i2).applyMatrix4(m);
    const cx = (a.x + b.x + c.x) / 3, cy = (a.y + b.y + c.y) / 3, cz = (a.z + b.z + c.z) / 3;
    if (cx < x0 || cx > x1 || cz < z0 || cz > z1 || cy < yLo || cy > yHi) continue;
    abv.subVectors(b, a); acv.subVectors(c, a); nrm.crossVectors(abv, acv);
    const area = nrm.length() / 2; if (area < 0.2) continue;
    nrm.normalize(); if (nrm.y < 0.9) continue;
    tris.push({ area, cx, cy, cz, minx: Math.min(a.x, b.x, c.x), maxx: Math.max(a.x, b.x, c.x), minz: Math.min(a.z, b.z, c.z), maxz: Math.max(a.z, b.z, c.z), y: cy });
  }
});
const total = tris.reduce((s, t) => s + t.area, 0);
let sx = 0, sy = 0, sz = 0;
for (const t of tris) { sx += t.cx * t.area; sy += t.cy * t.area; sz += t.cz * t.area; }
console.log(`patches in box [${x0},${x1}]x[${z0},${z1}] y[${yLo},${yHi}]: n=${tris.length} area=${total.toFixed(1)} centroid=(${(sx / total).toFixed(2)}, ${(sy / total).toFixed(2)}, ${(sz / total).toFixed(2)})`);
if (total > 0) {
  const minx = Math.min(...tris.map(t => t.minx)), maxx = Math.max(...tris.map(t => t.maxx));
  const minz = Math.min(...tris.map(t => t.minz)), maxz = Math.max(...tris.map(t => t.maxz));
  console.log(`  extent x=[${minx.toFixed(1)},${maxx.toFixed(1)}] z=[${minz.toFixed(1)},${maxz.toFixed(1)}] yRange=[${Math.min(...tris.map(t=>t.y)).toFixed(1)},${Math.max(...tris.map(t=>t.y)).toFixed(1)}]`);
}
