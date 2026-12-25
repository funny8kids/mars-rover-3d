#!/usr/bin/env node
// Azimuth-sector maxima probe: for vertices with r in [rMin,rMax], y in [yMin,yMax], group by
// `sect` deg sector and print count, max y, mean x/z of top decile.
// Usage: node probe_az.mjs <glb> <node> <yMin> <yMax> <rMin> <rMax> <sectDeg> [cell]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const [file, nodeName, yMinS, yMaxS, rMinS, rMaxS, sectS] = process.argv.slice(2);
const yMin = +yMinS, yMax = +yMaxS, rMin = +rMinS, rMax = +rMaxS, sect = +sectS;
const D = Math.PI / 180;
const buf = fs.readFileSync(file);
const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene; root.updateMatrixWorld(true);
const node = root.getObjectByName(nodeName) || root;
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const sec = new Map();
node.traverse((o) => {
  if (!o.isMesh) return;
  const pos = o.geometry.getAttribute('position');
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(m);
    if (v.y < yMin || v.y > yMax) continue;
    const r = Math.hypot(v.x, v.z);
    if (r < rMin || r > rMax) continue;
    let az = Math.atan2(v.z, v.x) / D; if (az < 0) az += 360;
    const k = Math.floor(az / sect) * sect;
    const s = sec.get(k) || { n: 0, ymax: -1e9, pts: [] };
    s.n++; s.ymax = Math.max(s.ymax, v.y);
    if (v.y > s.ymax - 6) s.pts.push([v.x, v.y, v.z]);
    sec.set(k, s);
  }
});
for (const k of [...sec.keys()].sort((a, b) => a - b)) {
  const s = sec.get(k);
  if (s.n < 3) continue;
  let mx = 0, mz = 0, my = 0;
  for (const p of s.pts) { mx += p[0]; mz += p[2]; my += p[1]; }
  const n = s.pts.length;
  console.log(`az[${k},${k + sect}) n=${s.n} ymax=${s.ymax.toFixed(1)} topMean=(${(mx / n).toFixed(1)}, ${(my / n).toFixed(1)}, ${(mz / n).toFixed(1)}) r=${Math.hypot(mx / n, mz / n).toFixed(1)}`);
}
