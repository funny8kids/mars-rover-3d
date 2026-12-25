// WP-R7 three.js GLTFLoader load check: source candidate vs repaired out GLB.
// Run: .scratch/node/bin/node .ultramath/smy2cen3n/m7/scripts/three_load_check.mjs <repo-root> [out.json]
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const ROOT = path.resolve(process.argv[2] || '.');
const OUTJSON = process.argv[3] || null;
const OUTDIR = '.ultramath/smy2cen3n/m7/out';
const NAMES = ['gate', 'spaceport_gate'];

async function load(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  const nodes = [];
  const meshes = [];
  scene.traverse((o) => { nodes.push({ name: o.name, parent: o.parent ? o.parent.name : null, type: o.type }); });
  let tris = 0, verts = 0, missingNormal = 0, missingUV = 0, badIndex = 0, flippedNormals = 0;
  const v = new THREE.Vector3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const ab1 = new THREE.Vector3(), ac1 = new THREE.Vector3(), fn = new THREE.Vector3(), vn = new THREE.Vector3();
  const nm3 = new THREE.Matrix3(), tmpn = new THREE.Vector3();
  const box = new THREE.Box3();
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    const nrm = g.getAttribute('normal');
    const uv = g.getAttribute('uv');
    const mats = (Array.isArray(o.material) ? o.material : [o.material]).map((m) => m && m.name);
    const idx = g.index;
    const ntri = idx ? idx.count / 3 : pos.count / 3;
    tris += ntri; verts += pos.count;
    if (!nrm) missingNormal += ntri;
    if (!uv && o.material && (o.material.map || o.material.normalMap || o.material.roughnessMap)) missingUV += ntri;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      box.expandByPoint(v);
    }
    if (idx) {
      nm3.getNormalMatrix(o.matrixWorld);
      for (let t = 0; t < idx.count; t += 3) {
        const i0 = idx.getX(t), i1 = idx.getX(t + 1), i2 = idx.getX(t + 2);
        if (i0 >= pos.count || i1 >= pos.count || i2 >= pos.count) { badIndex++; continue; }
        if (nrm) {
          a.fromBufferAttribute(pos, i0).applyMatrix4(o.matrixWorld);
          b.fromBufferAttribute(pos, i1).applyMatrix4(o.matrixWorld);
          c.fromBufferAttribute(pos, i2).applyMatrix4(o.matrixWorld);
          ab1.subVectors(b, a); ac1.subVectors(c, a); fn.crossVectors(ab1, ac1);
          if (fn.lengthSq() > 1e-20) {
            fn.normalize();
            vn.set(0, 0, 0);
            for (const ii of [i0, i1, i2]) {
              tmpn.set(nrm.getX(ii), nrm.getY(ii), nrm.getZ(ii)).applyMatrix3(nm3).normalize();
              vn.add(tmpn);
            }
            if (vn.dot(fn) < 0) flippedNormals++;
          }
        }
      }
    }
    meshes.push({ name: o.name, mats, pos: pos.count, tris: ntri, hasNormal: !!nrm, hasUV: !!uv });
  });
  return {
    nodes, nNodes: nodes.length, meshCount: meshes.length, tris, verts, missingNormal, missingUV, badIndex,
    flippedNormals,
    materials: [...new Set(meshes.flatMap((m) => m.mats))].sort(),
    meshNames: meshes.map((m) => m.name).sort(),
    bbox: { min: box.min.toArray().map((x) => +x.toFixed(5)), max: box.max.toArray().map((x) => +x.toFixed(5)) },
  };
}

const out = { three: THREE.REVISION, assets: {}, pass: true };
for (const name of NAMES) {
  const srcFile = path.join(ROOT, '.scratch/latest', name + '.glb');
  const dstFile = path.join(ROOT, OUTDIR, name + '.glb');
  const s = await load(srcFile);
  const d = await load(dstFile);
  const maxd = (p, q) => Math.max(...p.map((x, i) => Math.abs(x - q[i])));
  const bboxDelta = Math.max(maxd(s.bbox.min, d.bbox.min), maxd(s.bbox.max, d.bbox.max));
  const checks = {
    node_names_hierarchy_same: JSON.stringify(s.nodes) === JSON.stringify(d.nodes),
    materials_same: JSON.stringify(s.materials) === JSON.stringify(d.materials),
    mesh_names_same: JSON.stringify(s.meshNames) === JSON.stringify(d.meshNames),
    mesh_count_same: s.meshCount === d.meshCount,
    tris_same: s.tris === d.tris,
    verts_same: s.verts === d.verts,
    bbox_delta_zero: bboxDelta === 0,
    no_missing_normal: d.missingNormal === 0,
    no_missing_uv: d.missingUV === 0,
    no_bad_index: d.badIndex === 0,
    flipped_normals_zero_after: d.flippedNormals === 0,
  };
  const failed = Object.entries(checks).filter(([, v]) => !v).map(([k]) => k);
  if (failed.length) out.pass = false;
  out.assets[name] = { src: { tris: s.tris, verts: s.verts, meshCount: s.meshCount, nNodes: s.nNodes,
                             flippedNormals: s.flippedNormals, bbox: s.bbox },
                       dst: { tris: d.tris, verts: d.verts, meshCount: d.meshCount, nNodes: d.nNodes,
                             flippedNormals: d.flippedNormals, bbox: d.bbox },
                       bboxDelta, checks, failed };
  console.log(name, failed.length ? 'FAIL ' + failed.join(',') : 'PASS',
    `nodes ${s.nNodes}->${d.nNodes} meshes ${s.meshCount}->${d.meshCount} tris ${s.tris}->${d.tris} verts ${s.verts}->${d.verts}`,
    `flippedNormals ${s.flippedNormals}->${d.flippedNormals} bboxDelta ${bboxDelta}`);
}
console.log('THREE_GLTFLOADER_OK', out.pass, 'three', THREE.REVISION);
if (OUTJSON) {
  fs.mkdirSync(path.dirname(OUTJSON), { recursive: true });
  fs.writeFileSync(OUTJSON, JSON.stringify(out, null, 1));
}
process.exit(out.pass ? 0 : 1);
