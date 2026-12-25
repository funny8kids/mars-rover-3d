// WP-R9 hub_plaza three@0.169 GLTFLoader load + parity check (input vs output).
// usage: node three_load_hub_plaza.mjs <in.glb> <out.glb> <out.json>
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const [, , IN, OUT, OUTJSON] = process.argv;
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function loadSummary(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  const meshes = [];
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    const nrm = g.getAttribute('normal');
    const mats = (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m.name);
    meshes.push({
      name: o.name, materials: mats,
      tris: g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0),
      verts: pos ? pos.count : 0, hasNormal: !!nrm,
    });
  });
  const box = new THREE.Box3().setFromObject(scene);
  const nodeNames = [];
  scene.traverse((o) => {
    const a = gltf.parser.associations.get(o);
    if (a && a.nodes !== undefined) nodeNames.push(o.name);
  });
  return {
    ok: meshes.length > 0, meshCount: meshes.length,
    totalTris: meshes.reduce((s, m) => s + m.tris, 0),
    totalVerts: meshes.reduce((s, m) => s + m.verts, 0),
    materialNames: [...new Set(meshes.flatMap((m) => m.materials))].sort(),
    nodeNames: nodeNames.sort(),
    allHaveNormals: meshes.every((m) => m.hasNormal),
    bbox: { min: box.min.toArray().map((v) => +v.toFixed(4)), max: box.max.toArray().map((v) => +v.toFixed(4)) },
  };
}

const before = await loadSummary(IN);
const after = await loadSummary(OUT);
const checks = {
  loadOk: before.ok && after.ok,
  nodeNamesSame: JSON.stringify(before.nodeNames) === JSON.stringify(after.nodeNames),
  materialNamesSame: JSON.stringify(before.materialNames) === JSON.stringify(after.materialNames),
  meshCountSame: before.meshCount === after.meshCount,
  allHaveNormals: after.allHaveNormals,
  bboxSame: JSON.stringify(before.bbox) === JSON.stringify(after.bbox),
  trisSame: before.totalTris === after.totalTris,
};
const failed = Object.entries(checks).filter(([, v]) => v === false).map(([k]) => k);
const result = { three: THREE.REVISION, checks, before, after, failed, pass: failed.length === 0 };
fs.writeFileSync(OUTJSON, JSON.stringify(result, null, 1));
console.log('THREE_LOAD hub_plaza', result.pass ? 'PASS' : 'FAIL ' + failed.join(','),
  `meshes ${after.meshCount} tris ${before.totalTris}->${after.totalTris} verts ${before.totalVerts}->${after.totalVerts}`,
  `materials ${after.materialNames.join(',')} bbox ${JSON.stringify(after.bbox.min)}..${JSON.stringify(after.bbox.max)}`);
