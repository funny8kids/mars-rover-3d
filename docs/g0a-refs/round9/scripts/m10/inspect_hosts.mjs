#!/usr/bin/env node
// Geometry inspection of R8 host structures for m10 show-hardware placement.
// Usage: node inspect_hosts.mjs <glb> [<glb> ...]
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

for (const f of process.argv.slice(2)) {
  const buf = fs.readFileSync(f);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const loader = new GLTFLoader();
  const gltf = await loader.parseAsync(ab, '');
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  console.log('=== ' + f + ' ===');
  scene.traverse((o) => {
    const depth = (() => { let d = 0, p = o; while (p && p !== scene) { d++; p = p.parent; } return d; })();
    if (o.isMesh) {
      const g = o.geometry;
      const pos = g.getAttribute('position');
      const tris = g.index ? g.index.count / 3 : pos.count / 3;
      g.computeBoundingBox();
      const bb = g.boundingBox.clone();
      // world bbox
      const wb = new THREE.Box3().setFromObject(o);
      const mats = Array.isArray(o.material) ? o.material.map(m => m.name).join(',') : (o.material ? o.material.name : '');
      console.log(`${'  '.repeat(depth)}MESH ${o.name} tris=${tris} verts=${pos.count} mat=[${mats}] localBox=[${bb.min.toArray().map(v=>v.toFixed(1))}]..[${bb.max.toArray().map(v=>v.toFixed(1))}] world=[${wb.min.toArray().map(v=>v.toFixed(1))}]..[${wb.max.toArray().map(v=>v.toFixed(1))}]`);
    } else {
      const wb = new THREE.Box3().setFromObject(o);
      console.log(`${'  '.repeat(depth)}${o.type} "${o.name}" pos=(${o.position.toArray().map(v=>v.toFixed(1))}) rot=(${o.rotation.toArray().slice(0,3).map(v=>(+v).toFixed(2))}) scale=(${o.scale.toArray().map(v=>v.toFixed(2))}) world=[${wb.min.toArray().map(v=>v.toFixed(1))}]..[${wb.max.toArray().map(v=>v.toFixed(1))}]`);
    }
  });
}
