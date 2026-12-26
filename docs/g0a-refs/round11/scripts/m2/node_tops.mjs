#!/usr/bin/env node
// Node-local bbox (min/max) of every named node in the mega GLBs (for kit mount planning).
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const names = process.argv.slice(2).length ? process.argv.slice(2) : ['mega_megablocks','mega_gate','mega_refinery','mega_rimwall','mega_skyring','mega_holotower','mega_stadium','mega_arch','mega_pyramid','mega_spire','mega_holo_ads','mega_show_arrays','mega_sky_crown'];
for (const name of names) {
  let root; try { root = await loadModel(name); } catch (e) { console.log(name, 'MISSING'); continue; }
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert();
  const rows = [];
  root.traverse((o) => {
    if (o === root) return;
    if (!o.name) return;
    // node-local bbox for named group nodes with children meshes
    let hasMesh = false; o.traverse(x => { if (x.isMesh) hasMesh = true; });
    if (!hasMesh) return;
    // only report top-level named children + their direct named children
    if (o.parent !== root && o.parent.parent !== root) return;
    const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
    const bb = new THREE.Box3();
    const v = new THREE.Vector3();
    o.traverse((x) => {
      if (!x.isMesh) return;
      const g = x.geometry; const p = g.getAttribute('position');
      if (!p) return;
      const mm = new THREE.Matrix4().multiplyMatrices(inv, x.matrixWorld);
      for (let i = 0; i < p.count; i += Math.max(1, Math.floor(p.count / 400))) {
        v.fromBufferAttribute(p, i).applyMatrix4(mm); bb.expandByPoint(v);
      }
      // include corners of bbox too
      if (!g.boundingBox) g.computeBoundingBox();
      const b2 = g.boundingBox;
      for (let k = 0; k < 8; k++) {
        v.set(k & 1 ? b2.max.x : b2.min.x, k & 2 ? b2.max.y : b2.min.y, k & 4 ? b2.max.z : b2.min.z).applyMatrix4(mm);
        bb.expandByPoint(v);
      }
    });
    rows.push([o.name, o.children.length, bb.min.toArray().map(x=>+x.toFixed(1)), bb.max.toArray().map(x=>+x.toFixed(1))]);
  });
  console.log('== ' + name);
  for (const r of rows) console.log('  ', r[0].padEnd(22), 'kids=' + r[1], 'min', JSON.stringify(r[2]), 'max', JSON.stringify(r[3]));
}
