#!/usr/bin/env node
// three r169 GLTFLoader load check: baseline vs out for the five WP-M6 assets.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const REPO = path.resolve(ROOT, '..', '..', '..');
const NAMES = ['pipe_kit', 'tank_farm', 'cryo_tank', 'lox_stand', 'portable_generator'];
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
async function loadSummary(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const loader = new GLTFLoader();
  const gltf = await loader.parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  const meshes = [];
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    const nrm = g.getAttribute('normal');
    const uv = g.getAttribute('uv');
    const mats = (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m.name);
    meshes.push({ name: o.name, mats, posCount: pos ? pos.count : 0,
      triCount: g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0),
      hasNormal: !!nrm, hasUV: !!uv });
  });
  const box = new THREE.Box3().setFromObject(scene);
  const bbox = { min: box.min.toArray().map((v) => +v.toFixed(4)), max: box.max.toArray().map((v) => +v.toFixed(4)) };
  const nodes = [];
  scene.traverse((o) => { const a = gltf.parser.associations.get(o); if (a && a.nodes !== undefined) nodes.push(o.name); });
  return { meshes, matNames: [...new Set(meshes.flatMap((m) => m.mats))].sort(), nodeNames: nodes,
    meshCount: meshes.length, totalTris: meshes.reduce((s, m) => s + m.triCount, 0),
    totalVerts: meshes.reduce((s, m) => s + m.posCount, 0), bbox };
}
const out = { three: THREE.REVISION, assets: {}, pass: true };
for (const name of NAMES) {
  const b = await loadSummary(path.join(REPO, 'public', 'assets', name + '.glb'));
  const a = await loadSummary(path.join(ROOT, 'out', name + '.glb'));
  const r = {
    loaded: true,
    meshCount: [b.meshCount, a.meshCount],
    materialNamesSame: JSON.stringify(b.matNames) === JSON.stringify(a.matNames),
    nodeNamesSame: JSON.stringify(b.nodeNames) === JSON.stringify(a.nodeNames),
    totalTris: [b.totalTris, a.totalTris], totalVerts: [b.totalVerts, a.totalVerts],
    bboxBefore: b.bbox, bboxAfter: a.bbox,
    allNormals: a.meshes.every((m) => m.hasNormal),
  };
  r.ok = r.materialNamesSame && r.nodeNamesSame && r.allNormals && r.meshCount[0] === r.meshCount[1];
  out.assets[name] = r;
  out.pass = out.pass && r.ok;
  console.log(`${r.ok ? 'PASS' : 'FAIL'} ${name} meshes ${b.meshCount}->${a.meshCount} tris ${b.totalTris}->${a.totalTris} matsSame=${r.materialNamesSame} nodesSame=${r.nodeNamesSame} bboxAfter=${JSON.stringify(a.bbox)}`);
}
fs.writeFileSync(path.join(ROOT, 'audits', 'three_load_check.json'), JSON.stringify(out, null, 1));
console.log('THREE_LOAD_CHECK', out.pass ? 'PASS' : 'FAIL', 'three r' + THREE.REVISION);
process.exit(out.pass ? 0 : 1);
