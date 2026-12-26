#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
for (const [asset, nodeName, yCut] of [['mega_gate', 'gate_ring', 235], ['mega_spire', 'spire_crown', 860], ['mega_pyramid', 'pyramid_assembly', 820]]) {
  const root = await loadModel(asset); root.updateMatrixWorld(true);
  let node = null;
  if (nodeName) root.traverse(o => { if (!node && o.name === nodeName) node = o; });
  if (!node) node = root;
  node.updateWorldMatrix(true, true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  const v = new THREE.Vector3();
  const byY = new Map();
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(mm);
      if (v.y < yCut) continue;
      const k = Math.round(v.y / 4) * 4;
      let r = byY.get(k); if (!r) byY.set(k, r = { xmin: 1e9, xmax: -1e9, zmin: 1e9, zmax: -1e9, n: 0 });
      r.xmin = Math.min(r.xmin, v.x); r.xmax = Math.max(r.xmax, v.x);
      r.zmin = Math.min(r.zmin, v.z); r.zmax = Math.max(r.zmax, v.z); r.n++;
    }
  });
  console.log('==', asset, nodeName || '(root)', 'y>=', yCut);
  for (const y of [...byY.keys()].sort((a,b)=>b-a)) {
    const r = byY.get(y);
    console.log(`  y~${y}: x[${r.xmin.toFixed(0)},${r.xmax.toFixed(0)}] z[${r.zmin.toFixed(0)},${r.zmax.toFixed(0)}] n=${r.n}`);
  }
}
