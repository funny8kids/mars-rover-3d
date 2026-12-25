#!/usr/bin/env node
// Find flat, upward-facing mounting pads (|n.y|>0.95 triangles) on a host node.
// Usage: node probe_pads.mjs <glb> <node> <yMin> <minArea> [topN]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, yMinS, minAreaS, topNS] = process.argv.slice(2);
const yMin = +yMinS, minArea = +(minAreaS || 4), topN = +(topNS || 40);
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const buckets = new Map();
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
const abv = new THREE.Vector3(), acv = new THREE.Vector3(), nrm = new THREE.Vector3();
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
    const cy = (a.y + b.y + c.y) / 3;
    if (cy < yMin) continue;
    abv.subVectors(b, a); acv.subVectors(c, a); nrm.crossVectors(abv, acv);
    const area = nrm.length() / 2;
    if (area < 0.5) continue;
    nrm.normalize();
    if (nrm.y < 0.95) continue;
    const cx = (a.x + b.x + c.x) / 3, cz = (a.z + b.z + c.z) / 3;
    const key = `${Math.round(cy / 0.5) * 0.5}|${Math.round(cx / 4)}|${Math.round(cz / 4)}`;
    const g = buckets.get(key) || { area: 0, y: cy, x: 0, z: 0 };
    g.area += area; g.x += cx * area; g.z += cz * area;
    buckets.set(key, g);
  }
});
const list = [...buckets.values()].map((g) => ({ y: g.y, x: g.x / g.area, z: g.z / g.area, area: g.area }))
  .filter((g) => g.area >= minArea).sort((p, q) => q.y - p.y || q.area - p.area).slice(0, topN);
console.log(`pads y>=${yMin} area>=${minArea} (${list.length}):`);
for (const g of list) console.log(`  y=${g.y.toFixed(2)} x=${g.x.toFixed(1)} z=${g.z.toFixed(1)} area=${g.area.toFixed(1)}`);
