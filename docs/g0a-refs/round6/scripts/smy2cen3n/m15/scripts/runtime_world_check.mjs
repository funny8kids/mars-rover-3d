// Authoritative runtime check: build the real offline world (src/world/props.js buildBase + terrain regrade)
// and inspect the placed lander's world matrix / clearance against the actual surveyed terrain grid.
// Then also test a candidate GLB with the exact same world matrix (from the live object) to quantify out/.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { buildOfflineWorld, ROOT } from '../../../../tools/offline-world.mjs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { surfaceAt, heightAt } from '../../../../src/world/height.js';

const w = await buildOfflineWorld({ rocks: false, stones: false });
const { scene, terrain } = w;
scene.updateMatrixWorld(true);

// find the lander placed by props.js
let lander = null;
scene.traverse(o => {
  if (lander) return;
  const s = o.userData?.rsbScope;
  if (typeof s === 'string' && s.startsWith('lander@')) lander = o;
  if (o.name === 'lander') { /* could be cloned template */ }
});
if (!lander) {
  // fallback: find by geometry clone of lander (tagScope may only tag root child)
  scene.traverse(o => {
    if (lander) return;
    if (o.userData?.rsbScope && String(o.userData.rsbScope).includes('lander')) lander = o;
  });
}
console.log('lander found by scope:', !!lander, lander?.name, lander?.userData?.rsbScope);
const M = lander.matrixWorld.clone();
const pos = new THREE.Vector3(), quat = new THREE.Quaternion(), scl = new THREE.Vector3();
M.decompose(pos, quat, scl);
const eul = new THREE.Euler().setFromQuaternion(quat, 'XYZ');
console.log('world pos', pos.toArray().map(v => +v.toFixed(5)));
console.log('world quat', quat.toArray().map(v => +v.toFixed(5)));
console.log('world euler XYZ', [eul.x, eul.y, eul.z].map(v => +v.toFixed(5)));
console.log('world scale', scl.toArray().map(v => +v.toFixed(5)));
console.log('heightAt(-60,0)', heightAt(-60, 0));
// verify matrix equals our reconstruction
const [yx, yz] = [-60, 0];
const M2 = new THREE.Matrix4().compose(
  new THREE.Vector3(yx, heightAt(yx, yz) + 0.45, yz),
  new THREE.Quaternion().setFromEuler(new THREE.Euler(0.25, 0.6, 1.45, 'XYZ')),
  new THREE.Vector3(1.15, 1.15, 1.15));
let md = 0;
for (let i = 0; i < 16; i++) md = Math.max(md, Math.abs(M.elements[i] - M2.elements[i]));
console.log('matrix delta vs reconstructed (recentre only in root/child offsets -> world matrix should match):', md);

function measure(root, label) {
  root.updateMatrixWorld(true);
  const pts = [];
  root.traverse(o => {
    if (!o.isMesh) return;
    const pa = o.geometry.attributes.position;
    const v = new THREE.Vector3();
    for (let i = 0; i < pa.count; i++) {
      v.fromBufferAttribute(pa, i).applyMatrix4(o.matrixWorld);
      pts.push([v.x, v.y, v.z]);
    }
  });
  let minC = Infinity, maxC = -Infinity, below = 0, minP = null;
  const hist = {};
  for (const [x, y, z] of pts) {
    const c = y - surfaceAt(x, z);
    if (c < minC) { minC = c; minP = [x, y, z, surfaceAt(x, z)]; }
    if (c > maxC) maxC = c;
    if (c < 0) below++;
  }
  // sample terrain across the mesh world footprint
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
  for (const p of pts) { minX = Math.min(minX, p[0]); maxX = Math.max(maxX, p[0]); minZ = Math.min(minZ, p[2]); maxZ = Math.max(maxZ, p[2]); }
  let gmin = Infinity, gmax = -Infinity;
  for (let i = 0; i <= 40; i++) for (let j = 0; j <= 40; j++) {
    const h = surfaceAt(minX + (maxX - minX) * i / 40, minZ + (maxZ - minZ) * j / 40);
    gmin = Math.min(gmin, h); gmax = Math.max(gmax, h);
  }
  console.log(`[${label}] verts=${pts.length} world y=[${Math.min(...pts.map(p=>p[1])).toFixed(4)}, ${Math.max(...pts.map(p=>p[1])).toFixed(4)}] footprint x=[${minX.toFixed(2)},${maxX.toFixed(2)}] z=[${minZ.toFixed(2)},${maxZ.toFixed(2)}] terrain y=[${gmin.toFixed(3)},${gmax.toFixed(3)}]`);
  console.log(`[${label}] clearance(surfaceAt): min=${minC.toFixed(4)} at (${minP[0].toFixed(3)}, ${minP[1].toFixed(3)}, ${minP[2].toFixed(3)}) ground=${minP[3].toFixed(3)}; max=${maxC.toFixed(4)}; below=${below}/${pts.length} (${(100*below/pts.length).toFixed(2)}%)`);
  return { minC, maxC, below, pts: pts.length, minX, maxX, minZ, maxZ, gmin, gmax };
}

// Live placed lander (public/assets geometry)
measure(lander, 'live public/assets');

// Candidate file placed with the exact live world matrix (strip the live model's world transform by applying M to raw scene-space geometry)
async function loadGLB(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return await new Promise((res, rej) => new GLTFLoader().parse(ab, '', g => res(g.scene), rej));
}
// emulate assets.js recentre on candidate, then apply live world matrix M (same as props.js would)
function recentre(root) {
  root.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(root);
  const dx = (b.min.x + b.max.x) / 2, dz = (b.min.z + b.max.z) / 2;
  if (Math.abs(dx) < 1e-4 && Math.abs(dz) < 1e-4) return;
  for (const c of root.children) { c.position.x -= dx; c.position.z -= dz; }
  root.updateMatrixWorld(true);
}
for (const file of process.argv.slice(2)) {
  const sc = await loadGLB(file);
  recentre(sc);
  sc.updateMatrixWorld(true);
  const clone = sc.clone(true);
  clone.matrixAutoUpdate = false;
  clone.matrix.copy(M);
  clone.matrixWorld.copy(M);
  clone.updateMatrixWorld(true);
  // also update children matrices: child matrixWorld should be M * child.matrix
  clone.matrixWorldNeedsUpdate = true;
  clone.updateWorldMatrix(true, true);
  measure(clone, path.basename(file));
}
