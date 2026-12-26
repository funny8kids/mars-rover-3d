#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const root = await loadModel('mega_rimwall'); root.updateMatrixWorld(true);
for (const nn of ['rimwall_a', 'rimwall_b']) {
  let node = null; root.traverse(o => { if (!node && o.name === nn) node = o; });
  node.updateWorldMatrix(true, true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  const v = new THREE.Vector3();
  const byX = new Map();
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(mm);
      const bx = Math.round(v.x / 8) * 8;
      let r = byX.get(bx); if (!r) byX.set(bx, r = { ymax: -1e9, zmin: 1e9, zmax: -1e9 });
      if (v.y > r.ymax) r.ymax = v.y;
      if (v.y > 165) { r.zmin = Math.min(r.zmin, v.z); r.zmax = Math.max(r.zmax, v.z); }
    }
  });
  console.log('==', nn, 'x-bin: ymax, z-range(y>165)');
  for (const x of [...byX.keys()].sort((a,b)=>a-b)) {
    const r = byX.get(x);
    console.log(`  x~${String(x).padStart(4)}: ymax ${r.ymax.toFixed(1)}  z[${r.zmin.toFixed(0)},${r.zmax.toFixed(0)}]`);
  }
}
