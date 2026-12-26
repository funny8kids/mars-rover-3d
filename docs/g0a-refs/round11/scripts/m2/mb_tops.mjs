#!/usr/bin/env node
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const root = await loadModel('mega_megablocks'); root.updateMatrixWorld(true);
for (const c of 'abcdef') {
  let node = null; root.traverse(o => { if (!node && o.name === 'megablock_' + c) node = o; });
  node.updateWorldMatrix(true, true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  const v = new THREE.Vector3();
  let ymax = -1e9; const pts = [];
  node.traverse(o => {
    if (!o.isMesh) return;
    const mm = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const p = o.geometry.getAttribute('position');
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(mm); if (v.y > ymax) ymax = v.y; pts.push([v.x, v.y, v.z]); }
  });
  const top = pts.filter(p => p[1] > ymax - 6);
  console.log('megablock_' + c, 'ymax', ymax.toFixed(1), 'top-6cm? n', top.length,
    'x[', Math.min(...top.map(p=>p[0])).toFixed(1), Math.max(...top.map(p=>p[0])).toFixed(1), '] z[',
    Math.min(...top.map(p=>p[2])).toFixed(1), Math.max(...top.map(p=>p[2])).toFixed(1), ']');
  // highest vertices
  pts.sort((a,b)=>b[1]-a[1]);
  console.log('   top verts:', pts.slice(0,6).map(p=>p.map(x=>+x.toFixed(1)).join(',')).join(' | '));
}
