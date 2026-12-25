// m6 sanity: load mega_holo_ads.glb with three, confirm kit node names & local base-origin bboxes.
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const f = process.argv[2];
const ab = fs.readFileSync(f).buffer;
const gltf = await new GLTFLoader().parseAsync(ab, '');
const root = gltf.scene;
root.updateMatrixWorld(true);
const want = ['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon'];
let ok = true;
for (const n of want) {
  const o = root.getObjectByName(n);
  if (!o) { console.log('MISSING', n); ok = false; continue; }
  const pos = o.position.clone();
  const mats = new Set(); let tris = 0;
  o.traverse((c) => { if (c.isMesh) { tris += c.geometry.index.count / 3; mats.add(c.material.name); } });
  o.position.set(0, 0, 0); o.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(o);
  console.log(n, 'children', o.children.length, 'mats', mats.size, 'tris', tris,
    'layoutPos', pos.toArray().map(v => +v.toFixed(2)),
    'localBBox', box.min.toArray().map(v => +v.toFixed(2)), box.max.toArray().map(v => +v.toFixed(2)));
  o.position.copy(pos); o.updateMatrixWorld(true);
  // facing check: screen front (+Z) material mega_ads must exist
  if (!mats.has('mega_ads') && n !== 'light_pylon') { console.log('  WARN no mega_ads on', n); }
}
console.log('NODE_CHECK_OK', ok);
process.exit(ok ? 0 : 1);
