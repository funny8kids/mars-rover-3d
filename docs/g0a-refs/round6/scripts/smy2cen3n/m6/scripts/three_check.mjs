// Three.js r169 GLTFLoader load check for high_bay input vs output
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const files = process.argv.slice(2);
const parse = (buf) => new Promise((res, rej) => new GLTFLoader().parse(
  buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '', res, rej));

const out = {};
for (const f of files) {
  const g = await parse(readFileSync(f));
  const objs = [];
  const mats = new Set();
  let tris = 0;
  g.scene.updateMatrixWorld(true);
  g.scene.traverse((o) => {
    if (!o.isMesh) return;
    objs.push(o.name);
    const m = Array.isArray(o.material) ? o.material : [o.material];
    m.forEach((x) => mats.add(x.name));
    const idx = o.geometry.index;
    tris += (idx ? idx.count : o.geometry.attributes.position.count) / 3;
  });
  const box = new THREE.Box3().setFromObject(g.scene);
  out[f] = {
    nodes: (() => { let n = 0; g.scene.traverse(() => n++); return n; })(),
    meshes: objs.length, tris, mats: [...mats].sort(),
    bboxMin: box.min.toArray().map((x) => +x.toFixed(5)),
    bboxMax: box.max.toArray().map((x) => +x.toFixed(5)),
    meshNames: objs.sort(),
  };
}
const ks = Object.keys(out);
console.log(JSON.stringify(out, null, 1));
const a = out[ks[0]], b = out[ks[1]];
const same = JSON.stringify({ ...a, bboxMin: 0, bboxMax: 0 }) === JSON.stringify({ ...b, bboxMin: 0, bboxMax: 0 });
const bboxDelta = Math.max(...a.bboxMin.map((v, i) => Math.abs(v - b.bboxMin[i])), ...a.bboxMax.map((v, i) => Math.abs(v - b.bboxMax[i])));
console.log('THREE_CHECK', same ? 'PASS' : 'FAIL', 'meshNamesSame=' + (JSON.stringify(a.meshNames) === JSON.stringify(b.meshNames)),
  'matsSame=' + (JSON.stringify(a.mats) === JSON.stringify(b.mats)), 'bboxDelta=' + bboxDelta.toFixed(6));
