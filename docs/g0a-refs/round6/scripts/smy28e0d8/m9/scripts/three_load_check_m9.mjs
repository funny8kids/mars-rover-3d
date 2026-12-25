// three@0.169 GLTFLoader load smoke test for WP-M7 before/after GLBs (Node, no browser).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..', '..', '..'); // repo root
const NAMES = ['overhead_crane', 'gantry_service', 'solar_array', 'feeder_pillar', 'reactor_tap'];
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function summary(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  let meshes = 0, tris = 0, verts = 0, hasNrm = 0, hasUV = 0;
  const mats = new Set(); const nodes = new Set();
  scene.traverse((o) => {
    nodes.add(o.name);
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    verts += pos ? pos.count : 0;
    tris += g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0);
    if (g.getAttribute('normal')) hasNrm++;
    if (g.getAttribute('uv')) hasUV++;
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) mats.add(m.name);
  });
  const b = new THREE.Box3().setFromObject(scene);
  // exact vertex bbox (transform every POSITION by matrixWorld; Box3.setFromObject inflates
  // rotated+non-uniformly-scaled nodes because it maps the local AABB corners)
  let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  const v = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const pos = o.geometry.getAttribute('position');
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      mn = [Math.min(mn[0], v.x), Math.min(mn[1], v.y), Math.min(mn[2], v.z)];
      mx = [Math.max(mx[0], v.x), Math.max(mx[1], v.y), Math.max(mx[2], v.z)];
    }
  });
  return { meshes, tris, verts, hasNrm, hasUV, mats: [...mats].sort(), nodes: [...nodes].sort(),
           bbox: [b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z].map((v) => +v.toFixed(4)),
           exactBBox: [...mn, ...mx].map((v) => +v.toFixed(4)) };
}
const out = {};
for (const n of NAMES) {
  const before = path.join(ROOT, 'public', 'assets', n + '.glb');
  const after = path.join(ROOT, '.ultramath', 'smy28e0d8', 'm9', 'out', n + '.glb');
  const b = await summary(before);
  const a = await summary(after);
  const matsSame = JSON.stringify(b.mats) === JSON.stringify(a.mats);
  const nodesSame = JSON.stringify(b.nodes) === JSON.stringify(a.nodes);
  const dbb = a.bbox.map((v, i) => +(v - b.bbox[i]).toFixed(4));
  const dbb2 = a.exactBBox.map((v, i) => +(v - b.exactBBox[i]).toFixed(5));
  out[n] = { before: b, after: a, matsSame, nodesSame, bboxDelta: dbb, exactBBoxDelta: dbb2, loaded: true };
  console.log(`${n}: load OK meshes ${b.meshes}->${a.meshes} tris ${b.tris}->${a.tris} verts ${b.verts}->${a.verts} matsSame=${matsSame} nodesSame=${nodesSame} bboxDelta=${JSON.stringify(dbb)} exactBBoxDelta=${JSON.stringify(dbb2)}`);
}
fs.writeFileSync(path.join(HERE, '..', 'audits', 'three_load_check.json'), JSON.stringify(out, null, 1));
console.log('THREE_LOAD_CHECK_DONE');
