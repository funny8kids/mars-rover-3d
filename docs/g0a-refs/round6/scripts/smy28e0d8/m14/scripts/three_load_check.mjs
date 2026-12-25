#!/usr/bin/env node
// GLTFLoader (three@0.169 vendor) load + parity check for m14 out/*.glb vs source.
// Run: .scratch/node/bin/node .ultramath/smy28e0d8/m14/scripts/three_load_check.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '../../../..');
const M = path.join(ROOT, '.ultramath/smy28e0d8/m14');
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const SRC = {
  hub_floor: 'docs/GDD-assets/hub/hub_floor.glb',
  hub_ceiling: 'docs/GDD-assets/hub/hub_ceiling.glb',
  hub_portal: 'docs/GDD-assets/hub/hub_portal.glb',
  hub_window: 'docs/GDD-assets/hub/hub_window.glb',
  hub_wayfind: 'docs/GDD-assets/hub/hub_wayfind.glb',
  hub_console: 'docs/GDD-assets/hub/hub_console.glb',
  hub_lounge: 'docs/GDD-assets/hub/hub_lounge.glb',
  hub_storage: 'docs/GDD-assets/hub/hub_storage.glb',
  hub_shell_v1: 'docs/GDD-assets/hub/hub_shell_v1.glb',
  cargo_pod: 'docs/GDD-assets/modules/cargo_pod.glb',
  winch_module: 'docs/GDD-assets/modules/winch_module.glb',
};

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
    const m = Array.isArray(o.material) ? o.material[0] : o.material;
    meshes.push({
      name: o.name, material: m ? m.name : null,
      posCount: pos ? pos.count : 0,
      triCount: g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0),
      hasNormal: !!nrm, hasUV: !!uv,
    });
  });
  const box = new THREE.Box3().setFromObject(scene);
  const nodeNames = [];
  scene.traverse((o) => {
    const a = gltf.parser.associations.get(o);
    if (a && a.nodes !== undefined) nodeNames.push(o.name);
  });
  return {
    meshes, meshCount: meshes.length,
    materialNames: [...new Set(meshes.map((m) => m.material))].sort(),
    totalTris: meshes.reduce((s, m) => s + m.triCount, 0),
    totalVerts: meshes.reduce((s, m) => s + m.posCount, 0),
    nodeNames,
    bbox: { min: box.min.toArray().map((v) => +v.toFixed(4)), max: box.max.toArray().map((v) => +v.toFixed(4)) },
  };
}

const result = { three: THREE.REVISION, assets: {}, pass: true };
for (const [name, srcRel] of Object.entries(SRC)) {
  const base = await loadSummary(path.join(ROOT, srcRel));
  const cand = await loadSummary(path.join(M, 'out', name + '.glb'));
  const missingNodes = base.nodeNames.filter((n) => !cand.nodeNames.includes(n));
  const addedNodes = cand.nodeNames.filter((n) => !base.nodeNames.includes(n));
  const matSame = JSON.stringify(base.materialNames) === JSON.stringify(cand.materialNames);
  const bboxDelta = [0, 1, 2].map((i) => +(cand.bbox.max[i] - base.bbox.max[i]).toFixed(4))
    .concat([0, 1, 2].map((i) => +(cand.bbox.min[i] - base.bbox.min[i]).toFixed(4)));
  const ok = missingNodes.length === 0 && matSame && cand.totalTris > 0 && cand.meshes.every((m) => m.hasNormal);
  if (!ok) result.pass = false;
  result.assets[name] = {
    ok, baseTris: base.totalTris, candTris: cand.totalTris,
    baseVerts: base.totalVerts, candVerts: cand.totalVerts,
    baseMeshes: base.meshCount, candMeshes: cand.meshCount,
    materialSame: matSame, materials: cand.materialNames,
    missingNodes, addedNodes, bboxDelta,
  };
  console.log((ok ? 'PASS' : 'FAIL'), name, 'tris', base.totalTris, '->', cand.totalTris,
    'verts', base.totalVerts, '->', cand.totalVerts, 'mats', matSame ? 'same' : 'DIFF',
    'nodes missing', missingNodes.length, 'added', addedNodes.length, 'bboxΔ', JSON.stringify(bboxDelta));
}
fs.writeFileSync(path.join(M, 'audit', 'three_load_check.json'), JSON.stringify(result, null, 1));
console.log('OVERALL', result.pass ? 'PASS' : 'FAIL', 'three', result.three);
process.exit(result.pass ? 0 : 1);
