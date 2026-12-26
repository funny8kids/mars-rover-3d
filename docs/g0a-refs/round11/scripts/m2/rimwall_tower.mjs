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
  const pts = [];
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(mm); if (Math.abs(v.x - cx) < 16 && v.y > 172) pts.push([v.x, v.y, v.z]); }
  });
  console.log('==', nn, 'near x=', cx, 'n', pts.length);
  // z bands
  for (let z0 = -18; z0 < 22; z0 += 4) {
    const sel = pts.filter(p => p[2] >= z0 && p[2] < z0 + 4);
    if (!sel.length) continue;
    const ys = sel.map(p=>p[1]);
    console.log(`  z[${z0},${z0+4}): n=${sel.length} y max ${Math.max(...ys).toFixed(1)} min ${Math.min(...ys).toFixed(1)}`);
  }
  // highest 20 points
  pts.sort((a,b)=>b[1]-a[1]);
  console.log('  top points:', pts.slice(0, 8).map(p => p.map(x=>+x.toFixed(1)).join(',')).join(' | '));
}
