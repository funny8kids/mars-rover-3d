// three GLTFLoader smoke for m12 / WP-M10: parses baseline & out GLBs, compares scene graph.
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const ROOT = process.argv[2];
const NAMES = ['hazard_sign', 'lamp', 'telemetry_board', 'comm_dish', 'telescope'];

async function summarize(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene; scene.updateMatrixWorld(true);
  const meshes = [];
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.getAttribute('position'), uv = g.getAttribute('uv'), nrm = g.getAttribute('normal');
    const mats = (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m.name);
    meshes.push({ name: o.name, mats, pos: pos ? pos.count : 0, uv: !!uv, nrm: !!nrm,
                  tris: g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0) });
  });
  // exact world bbox: transform every vertex (Box3.setFromObject inflates rotated local AABBs)
  const box = new THREE.Box3();
  const v = new THREE.Vector3();
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const pos = o.geometry.getAttribute('position');
    for (let i = 0; i < pos.count; i++) { v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld); box.expandByPoint(v); }
  });
  const nodes = [];
  scene.traverse((o) => { const a = gltf.parser.associations.get(o); if (a && a.nodes !== undefined) nodes.push(o.name); });
  return { tris: meshes.reduce((s, m) => s + m.tris, 0), verts: meshes.reduce((s, m) => s + m.pos, 0),
           meshCount: meshes.length, materialNames: [...new Set(meshes.flatMap((m) => m.mats))].sort(),
           nodes, allUV: meshes.filter((m) => m.mats.some((n) => m.mats.length)).length,
           missingNormal: meshes.filter((m) => !m.nrm).length,
           bbox: { min: box.min.toArray().map((v) => +v.toFixed(4)), max: box.max.toArray().map((v) => +v.toFixed(4)) } };
}

const out = { three: THREE.REVISION, assets: {}, pass: true };
for (const name of NAMES) {
  const a = await summarize(path.join(ROOT, 'public/assets', name + '.glb'));
  const b = await summarize(path.join(ROOT, '.ultramath/smy28e0d8/m12/out', name + '.glb'));
  const checks = {
    nodesSame: JSON.stringify(a.nodes) === JSON.stringify(b.nodes),
    matsSame: JSON.stringify(a.materialNames) === JSON.stringify(b.materialNames),
    meshCountOk: b.meshCount <= a.meshCount && JSON.stringify(a.materialNames) === JSON.stringify(b.materialNames),
    noMissingNormal: b.missingNormal === 0,
  };
  const failed = Object.entries(checks).filter(([, v]) => !v).map(([k]) => k);
  if (failed.length) out.pass = false;
  out.assets[name] = { checks, failed, a, b };
  console.log(name, failed.length ? 'FAIL ' + failed.join(',') : 'PASS', 'tris', a.tris, '->', b.tris,
              'bboxDelta', Math.max(...a.bbox.min.map((v, i) => Math.abs(v - b.bbox.min[i])),
                                   ...a.bbox.max.map((v, i) => Math.abs(v - b.bbox.max[i]))).toFixed(4));
}
fs.writeFileSync(path.join(ROOT, '.ultramath/smy28e0d8/m12/audits/three_load_check.json'), JSON.stringify(out, null, 1));
console.log('THREE_OK', out.pass);
