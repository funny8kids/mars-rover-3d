#!/usr/bin/env node
// Footprint surface audit: ray-casts down on an n×n grid over a square footprint (optionally
// rotated by yaw) at host-local (x,z), reports min/max/mean top-surface y. Used to size the
// show-mount origin heights so every plinth sinks >= 1 m below the lowest surface it covers.
// Usage: node ray_footprint.mjs <glb> <node> <x> <z> <half> [yawDeg] [n]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
export function loadHost(file, nodeName) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return new GLTFLoader().parseAsync(ab, '').then((gltf) => {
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
    return { meshes, node, box: new THREE.Box3().setFromObject(node) };
  });
}
export function footprint(host, x, z, half, yawDeg = 0, n = 5, yStart = null) {
  const rc = new THREE.Raycaster(); rc.far = 5000;
  const down = new THREE.Vector3(0, -1, 0);
  const y0 = yStart ?? host.box.max.y + 100;
  const c = Math.cos(yawDeg * Math.PI / 180), s = Math.sin(yawDeg * Math.PI / 180);
  const ys = [];
  for (let iz = 0; iz < n; iz++) for (let ix = 0; ix < n; ix++) {
    const u = -half + (2 * half) * (ix / (n - 1)), v = -half + (2 * half) * (iz / (n - 1));
    const px = x + u * c + v * s, pz = z - u * s + v * c;
    rc.set(new THREE.Vector3(px, y0, pz), down);
    const hits = rc.intersectObjects(host.meshes, false);
    ys.push(hits.length ? hits[0].point.y : NaN);
  }
  const fin = ys.filter(Number.isFinite);
  return { min: Math.min(...fin), max: Math.max(...fin), mean: fin.reduce((a, b) => a + b, 0) / fin.length, miss: ys.length - fin.length, n: ys.length };
}
if (process.argv[1] && process.argv[1].endsWith('ray_footprint.mjs')) {
  const [file, nodeName, xS, zS, halfS, yawS, nS] = process.argv.slice(2);
  const host = await loadHost(file, nodeName);
  const r = footprint(host, +xS, +zS, +halfS, +(yawS || 0), +(nS || 5));
  console.log(JSON.stringify(r));
}
