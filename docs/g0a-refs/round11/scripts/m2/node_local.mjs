#!/usr/bin/env node
// Node-local bbox (relative to each node's own origin, after removing the node's own matrix) for chosen nodes.
import * as THREE from 'three';
import path from 'node:path';
import { TMP, prepare } from './_glb.mjs';
import { pathToFileURL } from 'node:url';
prepare();
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const spec = [
  ['mega_rimwall', ['rimwall_a', 'rimwall_b']],
  ['mega_skyring', ['skyring_span', 'skyring_pier']],
  ['mega_holo_ads', ['billboard_a', 'billboard_b', 'billboard_c', 'neon_arch', 'light_pylon']],
  ['mega_megablocks', ['megablock_a','megablock_b','megablock_c','megablock_d','megablock_e','megablock_f']],
  ['mega_pyramid', ['pyramid_assembly']],
  ['mega_stadium', ['stadium_assembly']],
  ['mega_holotower', ['holotower_assembly']],
  ['mega_arch', ['arch_assembly']],
  ['mega_gate', ['gate_pylon_l', 'gate_pylon_r', 'gate_ring']],
  ['mega_refinery', ['refinery_assembly']],
  ['mega_spire', ['spire_assembly']],
];
for (const [asset, names] of spec) {
  let root; try { root = await loadModel(asset); } catch (e) { console.log(asset, 'MISSING'); continue; }
  root.updateMatrixWorld(true);
  const all = [];
  root.traverse(o => { if (o.name) all.push(o); });
  console.log('== ' + asset);
  for (const nn of names) {
    let node = null;
    for (const o of all) if (o.name === nn) { node = o; break; }
    if (!node) {
      // maybe the whole GLB is one assembly named differently: report top-level names
      console.log('  ', nn, 'NOT FOUND; top-level:', root.children.map(c => c.name).join(','));
      continue;
    }
    node.updateWorldMatrix(true, true);
    const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
    const bb = new THREE.Box3(); const v = new THREE.Vector3();
    node.traverse((x) => {
      if (!x.isMesh) return;
      const g = x.geometry; const p = g.getAttribute('position');
      if (!p) return;
      const mm = new THREE.Matrix4().multiplyMatrices(inv, x.matrixWorld);
      if (!g.boundingBox) g.computeBoundingBox();
      const b2 = g.boundingBox;
      for (let k = 0; k < 8; k++) {
        v.set(k & 1 ? b2.max.x : b2.min.x, k & 2 ? b2.max.y : b2.min.y, k & 4 ? b2.max.z : b2.min.z).applyMatrix4(mm);
        bb.expandByPoint(v);
      }
    });
    // also report children of node (named) with local ymax
    console.log('  ', nn.padEnd(20), 'min', JSON.stringify(bb.min.toArray().map(x=>+x.toFixed(1))), 'max', JSON.stringify(bb.max.toArray().map(x=>+x.toFixed(1))));
  }
}
