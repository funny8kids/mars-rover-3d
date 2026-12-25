#!/usr/bin/env node
// three.js r169 GLTFLoader load smoke test for the three WP-M2 rework GLBs.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const M4 = path.resolve(HERE, '..');
const REPO = path.resolve(M4, '..', '..', '..');
const NAMES = ['astronaut', 'optimus_bot', 'drone'];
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
    const mats = (Array.isArray(o.material) ? o.material : [o.material]);
    meshes.push({
      name: o.name, material: mats.map((m) => m.name).join('+'),
      posCount: g.getAttribute('position') ? g.getAttribute('position').count : 0,
      triCount: g.index ? g.index.count / 3 : (g.getAttribute('position') ? g.getAttribute('position').count / 3 : 0),
      hasNormal: !!g.getAttribute('normal'),
      hasUV: !!g.getAttribute('uv'),
      worldPos: o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(4)),
    });
  });
  const box = new THREE.Box3().setFromObject(scene);
  const rotors = [];
  scene.traverse((o) => {
    if (o.isMesh && o.material && /rotor/.test(o.material.name)) {
      const before = o.quaternion.clone();
      o.rotation.y += 1.0;
      o.updateMatrix();
      rotors.push({ name: o.name, pivot: o.getWorldPosition(new THREE.Vector3()).toArray().map((v) => +v.toFixed(4)),
                    material: o.material.name, spun: true });
      o.quaternion.copy(before);
    }
  });
  return {
    file: path.basename(file), bytes: buf.length, meshCount: meshes.length,
    totalTris: meshes.reduce((s, m) => s + m.triCount, 0),
    totalVerts: meshes.reduce((s, m) => s + m.posCount, 0),
    materialNames: [...new Set(meshes.flatMap((m) => m.material.split('+')))].sort(),
    allHaveNormal: meshes.every((m) => m.hasNormal),
    bbox: { min: box.min.toArray().map((v) => +v.toFixed(4)), max: box.max.toArray().map((v) => +v.toFixed(4)) },
    rotors, meshes, nodeNames: meshes.map((m) => m.name).sort(),
  };
}

const out = {};
let ok = true;
for (const n of NAMES) {
  for (const [tag, dir] of [['before', path.join(REPO, 'public', 'assets')], ['after', path.join(M4, 'out')]]) {
    try {
      out[`${n}:${tag}`] = await loadSummary(path.join(dir, `${n}.glb`));
    } catch (e) {
      ok = false;
      out[`${n}:${tag}`] = { error: String(e) };
    }
  }
}
fs.writeFileSync(path.join(M4, 'audits', 'three_load_check.json'), JSON.stringify(out, null, 1));
for (const n of NAMES) {
  for (const tag of ['before', 'after']) {
    const s = out[`${n}:${tag}`];
    if (s.error) { console.log(n, tag, 'ERROR', s.error); continue; }
    console.log(`${n} ${tag}: bytes=${s.bytes} meshes=${s.meshCount} tris=${s.totalTris} verts=${s.totalVerts} mats=${s.materialNames.length} normals=${s.allHaveNormal} bbox=${JSON.stringify(s.bbox)}`);
    if (n === 'drone' && tag === 'after') console.log('  rotors spun about local Y:', JSON.stringify(s.rotors));
  }
}
console.log(ok ? 'THREE_LOAD_OK' : 'THREE_LOAD_FAIL');
process.exit(ok ? 0 : 1);
