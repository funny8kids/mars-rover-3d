#!/usr/bin/env node
// WP-R16 (m16) three.js GLTFLoader load smoke check for candidate GLBs.
// Usage: node three_load_check.mjs <a.glb> [b.glb ...]
// Prints one JSON object on stdout. Exit 0 iff every file parsed and produced meshes.
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const files = process.argv.slice(2);
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const out = { three: THREE.REVISION, files: {}, ok: true };
for (const f of files) {
  try {
    const buf = fs.readFileSync(f);
    const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const loader = new GLTFLoader();
    const gltf = await loader.parseAsync(ab, '');
    const scene = gltf.scene;
    scene.updateMatrixWorld(true);
    let meshes = 0, tris = 0, verts = 0;
    const mats = new Set(); const nodes = [];
    scene.traverse((o) => {
      const a = gltf.parser.associations.get(o);
      if (a && a.nodes !== undefined) nodes.push(o.name);
      if (o.isMesh) {
        meshes++;
        const g = o.geometry;
        const pos = g.getAttribute('position');
        tris += g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0);
        verts += pos ? pos.count : 0;
        const ms = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of ms) mats.add(m && m.name !== undefined ? m.name : '');
      }
    });
    const box = new THREE.Box3().setFromObject(scene);
    const rec = {
      ok: meshes > 0 && tris > 0,
      meshes, tris, verts,
      materials: [...mats].sort(),
      nodeCount: nodes.length,
      bbox: { min: box.min.toArray(), max: box.max.toArray() },
    };
    if (!rec.ok) out.ok = false;
    out.files[f] = rec;
  } catch (e) {
    out.ok = false;
    out.files[f] = { ok: false, error: String((e && e.stack) || e) };
  }
}
console.log(JSON.stringify(out));
process.exit(out.ok ? 0 : 1);
