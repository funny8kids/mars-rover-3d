#!/usr/bin/env node
// Inspect the delivered mega_festival_kit.glb: nodes, tris, node-local bboxes, materials.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { TMP, prepare, OUT } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const kitPath = path.join(OUT, '..', 'm12', 'out', 'mega_festival_kit.glb');
const out = { file: kitPath, exists: fs.existsSync(kitPath) };
if (out.exists) {
  out.bytes = fs.statSync(kitPath).size;
  const root = await loadModel('mega_festival_kit');
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const nodes = []; const mats = new Set(); let totalTris = 0;
  root.traverse((o) => { if (o.isMesh) { const ms = Array.isArray(o.material) ? o.material : [o.material]; for (const m of ms) if (m) mats.add(m.name); } });
  for (const name of ['mortar_pod', 'lantern_rig', 'stage_sign']) {
    let node = null; root.traverse(o => { if (!node && o.name === name) node = o; });
    if (!node) { nodes.push({ name, found: false }); continue; }
    node.updateWorldMatrix(true, true);
    const ninv = new THREE.Matrix4().copy(node.matrixWorld).invert();
    const bb = new THREE.Box3(); const v = new THREE.Vector3(); let tris = 0, meshes = 0;
    node.traverse((x) => {
      if (!x.isMesh) return;
      meshes++;
      const g = x.geometry; const p = g.getAttribute('position');
      tris += (g.index ? g.index.count : p.count) / 3;
      const mm = new THREE.Matrix4().multiplyMatrices(ninv, x.matrixWorld);
      if (!g.boundingBox) g.computeBoundingBox();
      const b2 = g.boundingBox;
      for (let k = 0; k < 8; k++) { v.set(k & 1 ? b2.max.x : b2.min.x, k & 2 ? b2.max.y : b2.min.y, k & 4 ? b2.max.z : b2.min.z).applyMatrix4(mm); bb.expandByPoint(v); }
    });
    nodes.push({ name, found: true, tris: Math.round(tris), meshes, bboxMin: bb.min.toArray().map(x => +x.toFixed(2)), bboxMax: bb.max.toArray().map(x => +x.toFixed(2)), size: bb.getSize(new THREE.Vector3()).toArray().map(x => +x.toFixed(2)) });
    totalTris += tris;
  }
  out.nodes = nodes; out.totalTris = Math.round(totalTris); out.materials = [...mats].sort();
}
console.log(JSON.stringify(out, null, 1));
