#!/usr/bin/env node
// m11 WP-M9 runtime load check: parse each before/after GLB through the repo's vendored
// three@0.169 GLTFLoader in Node (no browser). createImageBitmap is stubbed to a 1x1 object so
// textured materials (rim_rock) resolve; geometry counts / scene graph / bbox are real.
//   .scratch/node/bin/node .ultramath/smy28e0d8/m11/scripts/three_load_check.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const THREE = await import(path.join(REPO, 'node_modules/three/build/three.module.js'));
const { GLTFLoader } = await import(path.join(REPO, 'node_modules/three/examples/jsm/loaders/GLTFLoader.js'));
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const PAIRS = [
  ['crystal', 'public/assets/crystal.glb', '.ultramath/smy28e0d8/m11/out/crystal.glb'],
  ['rock_cluster', 'public/assets/rock_cluster.glb', '.ultramath/smy28e0d8/m11/out/rock_cluster.glb'],
  ['rim_rock', 'public/assets/rim_rock.glb', '.ultramath/smy28e0d8/m11/out/rim_rock.glb'],
];

async function summarize(rel) {
  const buf = fs.readFileSync(path.join(REPO, rel));
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  const meshes = [];
  let bad = 0;
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.getAttribute('position'), nrm = g.getAttribute('normal'), uv = g.getAttribute('uv');
    const tri = g.index ? g.index.count / 3 : pos.count / 3;
    for (let i = 0; i < pos.count * 3; i++) if (!Number.isFinite(pos.array[i])) bad++;
    if (nrm) for (let i = 0; i < nrm.count * 3; i++) if (!Number.isFinite(nrm.array[i])) bad++;
    meshes.push({ name: o.name, mat: o.material?.name, tris: tri, verts: pos.count,
                  hasIndex: !!g.index, hasNormal: !!nrm, hasUV: !!uv });
  });
  const box = new THREE.Box3().setFromObject(scene);
  const nodes = Object.keys(gltf.parser.associations ? Object.fromEntries(gltf.parser.associations) : {}).length;
  return { meshes, totalTris: meshes.reduce((s, m) => s + m.tris, 0), totalVerts: meshes.reduce((s, m) => s + m.verts, 0),
           mats: [...new Set(meshes.map((m) => m.mat))].sort(), bad,
           bbox: { min: box.min.toArray().map((v) => +v.toFixed(5)), max: box.max.toArray().map((v) => +v.toFixed(5)) },
           names: meshes.map((m) => m.name).sort() };
}

let ok = true;
for (const [name, base, cand] of PAIRS) {
  const b = await summarize(base), c = await summarize(cand);
  const dmin = Math.max(...b.bbox.min.map((v, i) => Math.abs(v - c.bbox.min[i])));
  const dmax = Math.max(...b.bbox.max.map((v, i) => Math.abs(v - c.bbox.max[i])));
  const checks = {
    meshes: c.meshes.length === b.meshes.length,
    names: JSON.stringify(c.names) === JSON.stringify(b.names),
    mats: JSON.stringify(c.mats) === JSON.stringify(b.mats),
    finite: c.bad === 0,
    attrs: c.meshes.every((m) => m.hasIndex && m.hasNormal && (name !== 'rim_rock' || m.hasUV)),
    bbox: dmin <= 1e-3 && dmax <= 1e-3,
  };
  const pass = Object.values(checks).every(Boolean);
  ok = ok && pass;
  console.log(`THREE_LOAD ${pass ? 'PASS' : 'FAIL'} ${name}: meshes ${b.meshes.length}->${c.meshes.length} tris ${b.totalTris}->${c.totalTris} verts ${b.totalVerts}->${c.totalVerts} mats ${JSON.stringify(c.mats)} bboxDelta ${Math.max(dmin, dmax).toExponential(2)} checks=${JSON.stringify(checks)}`);
}
console.log('THREE_LOAD_CHECK', ok ? 'PASS' : 'FAIL', 'three r169');
process.exit(ok ? 0 : 1);
