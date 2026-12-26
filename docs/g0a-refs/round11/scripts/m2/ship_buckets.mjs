#!/usr/bin/env node
// Per-material bucket extents of the 4 ship nodes (local bbox), to judge sub-pixel buckets.
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
for (const [asset, nodes] of [['mega_airships', ['airship_a', 'airship_b']], ['mega_flagship', ['mothership_a', 'escort_a']]]) {
  const root = await loadModel(asset); root.updateMatrixWorld(true);
  for (const nn of nodes) {
    let node = null; root.traverse(o => { if (!node && o.name === nn) node = o; });
    node.updateWorldMatrix(true, true);
    const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
    const byMat = new Map();
    node.traverse(o => {
      if (!o.isMesh) return;
      const mat = Array.isArray(o.material) ? o.material[0] : o.material;
      const nm = mat && mat.name || '?';
      const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
      const g = o.geometry; const p = g.getAttribute('position');
      let r = byMat.get(nm); if (!r) byMat.set(nm, r = { tris: 0, min: [1e9,1e9,1e9], max: [-1e9,-1e9,-1e9] });
      r.tris += (g.index ? g.index.count : p.count) / 3;
      const v = new THREE.Vector3();
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(mm); const a = v.toArray(); for (let k=0;k<3;k++){ if(a[k]<r.min[k]) r.min[k]=a[k]; if(a[k]>r.max[k]) r.max[k]=a[k]; } }
    });
    console.log('== ' + asset + ' / ' + nn);
    for (const [nm, r] of [...byMat.entries()].sort((a,b)=>a[1].tris-b[1].tris)) {
      const ext = r.max.map((v,i)=>+(v-r.min[i]).toFixed(2));
      const diag = Math.hypot(...ext).toFixed(2);
      console.log('  ' + nm.padEnd(15), String(r.tris).padStart(6), 'tris  ext', JSON.stringify(ext), 'diag', diag);
    }
  }
}
