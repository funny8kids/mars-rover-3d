// WP-M5 three@0.169 GLTFLoader load smoke (Node, no browser image decode).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MYDIR = path.resolve(HERE, '..');
const REPO = path.resolve(MYDIR, '../../..');
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function loadSummary(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  let meshCount = 0, totalTris = 0, totalVerts = 0;
  const mats = new Set(), nodeNames = [];
  const matParams = {};
  scene.traverse((o) => {
    const a = gltf.parser.associations.get(o);
    if (a && a.nodes !== undefined) nodeNames.push(o.name);
    if (!o.isMesh) return;
    meshCount++;
    const g = o.geometry;
    totalTris += g.index ? g.index.count / 3 : g.getAttribute('position').count / 3;
    totalVerts += g.getAttribute('position').count;
    const ms = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of ms) {
      mats.add(m.name);
      matParams[m.name] = {
        color: m.color ? m.color.getHexString() : null,
        rough: m.roughness !== undefined ? +m.roughness.toFixed(5) : null,
        metal: m.metalness !== undefined ? +m.metalness.toFixed(5) : null,
        emissive: m.emissive ? m.emissive.getHexString() : null,
        emissiveIntensity: m.emissiveIntensity !== undefined ? +m.emissiveIntensity.toFixed(5) : null,
        side: m.side, transparent: !!m.transparent,
      };
    }
  });
  const box = new THREE.Box3().setFromObject(scene);
  return {
    meshCount, totalTris, totalVerts,
    materialNames: [...mats].sort(), matParams,
    nodeNames: nodeNames.slice().sort(),
    nodeCount: nodeNames.length,
    bbox: { min: box.min.toArray().map((v) => +v.toFixed(5)), max: box.max.toArray().map((v) => +v.toFixed(5)) },
    hasNormals: (() => { let ok = true; scene.traverse((o) => { if (o.isMesh && !o.geometry.getAttribute('normal')) ok = false; }); return ok; })(),
  };
}

const NAMES = ['sol_tower', 'sol_outposts', 'sol_districts'];
const BBOX_TOL = { sol_tower: 1e-4, sol_outposts: 1e-4, sol_districts: 0.02 };
const res = { three: THREE.REVISION, assets: {}, pass: true };
for (const name of NAMES) {
  const before = await loadSummary(path.join(REPO, 'public/assets', name + '.glb'));
  const after = await loadSummary(path.join(MYDIR, 'out', name + '.glb'));
  const bboxDelta = Math.max(
    ...before.bbox.min.map((v, i) => Math.abs(v - after.bbox.min[i])),
    ...before.bbox.max.map((v, i) => Math.abs(v - after.bbox.max[i])));
  const nodeNamesSame = JSON.stringify(before.nodeNames) === JSON.stringify(after.nodeNames);
  const matNamesSame = JSON.stringify(before.materialNames) === JSON.stringify(after.materialNames);
  let matParamsOk = true;
  const mdiffs = [];
  for (const k of before.materialNames) {
    const a = before.matParams[k], b = after.matParams[k];
    if (!b) { matParamsOk = false; mdiffs.push(k + ':missing'); continue; }
    for (const f of Object.keys(a)) {
      if (typeof a[f] === 'number' && typeof b[f] === 'number') {
        if (Math.abs(a[f] - b[f]) > 2e-3) { matParamsOk = false; mdiffs.push(`${k}.${f}:${a[f]}->${b[f]}`); }
      } else if (a[f] !== b[f]) { matParamsOk = false; mdiffs.push(`${k}.${f}:${a[f]}->${b[f]}`); }
    }
  }
  const ok = nodeNamesSame && matNamesSame && matParamsOk && after.hasNormals && bboxDelta <= BBOX_TOL[name];
  if (!ok) res.pass = false;
  res.assets[name] = {
    ok, loaded: true, meshCount: after.meshCount, meshCountBefore: before.meshCount,
    trisBefore: before.totalTris, trisAfter: after.totalTris,
    vertsBefore: before.totalVerts, vertsAfter: after.totalVerts,
    nodeCount: after.nodeCount, nodeNamesSame, matNamesSame, matParamsOk, mdiffs,
    bboxDelta: +bboxDelta.toFixed(6), bboxOk: bboxDelta <= BBOX_TOL[name],
    bboxAfter: after.bbox,
  };
  console.log(name, JSON.stringify(res.assets[name]));
}
fs.writeFileSync(path.join(MYDIR, 'audits', 'three_load_check.json'), JSON.stringify(res, null, 1));
console.log('THREE_LOAD_CHECK', res.pass ? 'PASS' : 'FAIL');
process.exit(res.pass ? 0 : 1);
