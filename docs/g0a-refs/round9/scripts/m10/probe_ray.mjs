#!/usr/bin/env node
// Ray-cast top-surface height map: casts straight down from above the node at a grid of (x,z)
// points and reports the highest hit (true visible surface). Host-local coordinates.
// Usage: node probe_ray.mjs <glb> <node> <x0> <x1> <z0> <z1> <step> [yStart]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, x0S, x1S, z0S, z1S, stepS, yStartS] = process.argv.slice(2);
const x0 = +x0S, x1 = +x1S, z0 = +z0S, z1 = +z1S, step = +stepS;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
node.updateMatrixWorld(true);
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const meshes = [];
node.traverse((o) => {
  if (!o.isMesh) return;
  const g = o.geometry.clone();
  g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
  g.computeBoundingBox(); g.computeBoundingSphere();
  meshes.push(new THREE.Mesh(g, new THREE.MeshBasicMaterial()));
});
const box = new THREE.Box3().setFromObject(node);
const yStart = yStartS ? +yStartS : box.max.y + 50;
const rc = new THREE.Raycaster();
rc.far = 5000;
const down = new THREE.Vector3(0, -1, 0);
const nx = Math.floor((x1 - x0) / step) + 1, nz = Math.floor((z1 - z0) / step) + 1;
const grid = [];
let mn = Infinity, mx = -Infinity;
for (let iz = 0; iz < nz; iz++) {
  const row = [];
  for (let ix = 0; ix < nx; ix++) {
    const x = x0 + ix * step, z = z0 + iz * step;
    rc.set(new THREE.Vector3(x, yStart, z), down);
    const hits = rc.intersectObjects(meshes, false);
    const y = hits.length ? hits[0].point.y : NaN;
    row.push(y);
    if (Number.isFinite(y)) { mn = Math.min(mn, y); mx = Math.max(mx, y); }
  }
  grid.push(row);
}
console.log(`ray top-surface x=[${x0},${x1}] z=[${z0},${z1}] step=${step} grid ${nx}x${nz} y=[${mn.toFixed(1)},${mx.toFixed(1)}]`);
let head = 'z\\x  ';
for (let ix = 0; ix < nx; ix++) head += String(Math.round(x0 + ix * step)).padStart(4);
console.log(head);
for (let iz = 0; iz < nz; iz++) {
  let row = String(Math.round(z0 + iz * step)).padStart(4) + ' ';
  for (let ix = 0; ix < nx; ix++) {
    const y = grid[iz][ix];
    row += (Number.isFinite(y) ? String(Math.round(y)) : '--').padStart(4);
  }
  console.log(row);
}
