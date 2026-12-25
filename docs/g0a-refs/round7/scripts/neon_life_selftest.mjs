import * as THREE from 'three';
import { createNeonLife } from './neon_life.js';
const scene = new THREE.Scene();
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6);
cam.updateMatrixWorld();
cam.updateProjectionMatrix();
const bill = new THREE.MeshStandardMaterial({ name: 'mega_ads', emissive: new THREE.Color(1, 1, 1), emissiveIntensity: 3.5 });
const life = createNeonLife(scene, { density: 1.0, billboards: [bill], pixelRatio: 1.5 });
let fails = 0;
const ok = (c, m) => { if (!c) { console.log('FAIL', m); fails++; } };
ok(life.group.parent === scene, 'group in scene');
ok(life.counts.draws === 3 && life.counts.cars === 260, 'counts');
const mats = life.materials;
for (let i = 0; i < 120; i++) {
  const state = i % 3 === 0 ? undefined : { nightF: Math.min(1, i / 60), duskF: i < 20 ? 0.5 : 0, stormF: 0.1, dayF: 0 };
  life.update(1 / 60, i / 60, i % 17 === 0 ? null : cam, state);
  for (const m of mats) for (const k of Object.keys(m.uniforms)) {
    const v = m.uniforms[k].value;
    if (typeof v === 'number' && !Number.isFinite(v)) { console.log('nonfinite', m.name, k); fails++; }
  }
  if (!Number.isFinite(bill.emissiveIntensity)) { console.log('bill nan'); fails++; }
}
const g = life.group;
let meshes = 0, pts = 0, tris = 0;
g.traverse(o => {
  if (o.isMesh) { meshes++; const idx = o.geometry.getIndex(); if (idx) tris += idx.count / 3; }
  if (o.isPoints) pts++;
});
ok(meshes === 2 && pts === 1, `objects meshes=${meshes} points=${pts}`);
ok(tris <= 1000, `tris=${tris}`);
// all buffer attributes finite
for (const m of [life.group.children[0], life.group.children[1], life.group.children[2]]) {
  for (const k of Object.keys(m.geometry.attributes)) {
    const a = m.geometry.attributes[k].array;
    for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) { console.log('attr nan', k, i); fails++; break; }
  }
}
life.setPixelRatio(2); life.setQuality('std'); life.resize(1920, 1080);
life.update(0.016, 2.0, cam, { nightF: 1, duskF: 0 });
ok(Math.abs(mats[1].uniforms.uLevel.value - 1) < 1e-6, 'night level');
life.dispose();
ok(life.group.parent === null, 'disposed');
ok(Math.abs(bill.emissiveIntensity - 3.5) < 1e-9, 'billboard restored');
console.log(JSON.stringify({ selftest: 'neon_life', ok: fails === 0, fails, counts: life.counts, tris }));
process.exit(fails ? 1 : 0);
