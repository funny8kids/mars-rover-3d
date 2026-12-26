#!/usr/bin/env node
// Rimwall tower top geometry: cross-section footprint around local x=+76 (rimwall_a) / -80 (b).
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
  const pts = [];
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(mm); if (v.y > 168) pts.push([v.x, v.y, v.z]); }
  });
  console.log('==', nn, 'verts y>168:', pts.length);
  for (const [lo, hi] of [[60, 95], [-95, -60], [60, 100], [-100, -60]]) {
    const sel = pts.filter(p => p[0] >= lo && p[0] <= hi);
    if (!sel.length) continue;
    const xs = sel.map(p=>p[0]), ys = sel.map(p=>p[1]), zs = sel.map(p=>p[2]);
    console.log(`  x in [${lo},${hi}]: n=${sel.length} x[${Math.min(...xs).toFixed(1)},${Math.max(...xs).toFixed(1)}] y[${Math.min(...ys).toFixed(1)},${Math.max(...ys).toFixed(1)}] z[${Math.min(...zs).toFixed(1)},${Math.max(...zs).toFixed(1)}]`);
    // histogram of y
  }
  // top verts (y > 178) clustered by x sign
  const top = pts.filter(p => p[1] > 178);
  const pos = top.filter(p => p[0] > 0), neg = top.filter(p => p[0] < 0);
  for (const [nm, arr] of [['x>0', pos], ['x<0', neg]]) {
    if (!arr.length) { console.log('  top', nm, 'none'); continue; }
    const xs = arr.map(p=>p[0]), ys = arr.map(p=>p[1]), zs = arr.map(p=>p[2]);
    console.log(`  top(y>178) ${nm}: n=${arr.length} x[${Math.min(...xs).toFixed(1)},${Math.max(...xs).toFixed(1)}] y[${Math.min(...ys).toFixed(1)},${Math.max(...ys).toFixed(1)}] z[${Math.min(...zs).toFixed(1)},${Math.max(...zs).toFixed(1)}]`);
  }
}
