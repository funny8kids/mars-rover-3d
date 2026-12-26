#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const root = await loadModel('mega_rimwall'); root.updateMatrixWorld(true);
for (const [nn, cx] of [['rimwall_a', 76], ['rimwall_b', -80]]) {
  let node = null; root.traverse(o => { if (!node && o.name === nn) node = o; });
  node.updateWorldMatrix(true, true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  const v = new THREE.Vector3();
  const bins = new Map();
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(mm);
      if (Math.abs(v.x - cx) < 20 && v.y > 176) {
        const key = `${Math.round(v.x)},${Math.round(v.y)},${Math.round(v.z)}`;
        bins.set(key, (bins.get(key) || 0) + 1);
      }
    }
  });
  console.log('==', nn, 'unique rounded verts y>176 near tower:', bins.size);
  const pts = [...bins.keys()].map(s => s.split(',').map(Number));
  const ys = [...new Set(pts.map(p=>p[1]))].sort((a,b)=>b-a);
  console.log('  y levels:', ys.join(', '));
  for (const y of ys.slice(0, 6)) {
    const sel = pts.filter(p => p[1] === y);
    console.log(`   y=${y}: x[${Math.min(...sel.map(p=>p[0]))},${Math.max(...sel.map(p=>p[0]))}] z[${Math.min(...sel.map(p=>p[2]))},${Math.max(...sel.map(p=>p[2]))}] n=${sel.length}`);
  }
}
