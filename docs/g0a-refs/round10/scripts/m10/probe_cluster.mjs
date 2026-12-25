#!/usr/bin/env node
// Vertex-clustering (grid snap) decimation yield on the show-hardware and crown nodes.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './_env.mjs';
import { pathToFileURL } from 'node:url';
const TMP = path.join(ROOT, '.ultramath', 'smy30sq63', 'm10', '.scratch', 'glb_tmp');
if (!fs.existsSync(TMP)) fs.mkdirSync(TMP, { recursive: true });
fs.writeFileSync(path.join(TMP, 'assets.js'), 'export { loadModel } from ' + JSON.stringify(path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/')) + ';\n');
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
globalThis.self = globalThis; globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
if (typeof globalThis.ProgressEvent === 'undefined') globalThis.ProgressEvent = class { constructor(t, i = {}) { this.type = t; Object.assign(this, i); } };
const OrigRequest = globalThis.Request;
globalThis.Request = class extends OrigRequest { constructor(i, n) { if (typeof i === 'string' && i.startsWith('./assets/')) i = 'http://local/assets/' + i.slice(9); super(i, n); } };
const origFetch = globalThis.fetch;
globalThis.fetch = async (url, ...rest) => { const u = typeof url === 'string' ? url : (url && url.url) || String(url); const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u); if (mm) { let p = path.join(ROOT, 'public', 'assets', mm[1]); if (!fs.existsSync(p) && mm[1] === 'mega_sky_crown.glb') p = path.join(ROOT, '.ultramath', 'smy30sq63', 'm12', 'out', mm[1]); if (!fs.existsSync(p) && mm[1] === 'mega_show_arrays.glb') p = path.join(ROOT, '.ultramath', 'smy2mscs2', 'm12', 'out', mm[1]); if (!fs.existsSync(p)) return new Response('nf', { status: 404 }); return new Response(fs.readFileSync(p), { status: 200 }); } return origFetch(url, ...rest); };
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);

function clusterTris(geo, idxArr, cell) {
  const pos = geo.getAttribute('position');
  const map = new Map();
  const rep = new Int32Array(pos.count).fill(-1);
  const reps = [];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const k = `${Math.floor(x / cell)},${Math.floor(y / cell)},${Math.floor(z / cell)}`;
    let r = map.get(k);
    if (r === undefined) { r = reps.length; map.set(k, r); reps.push(i); }
    rep[i] = r;
  }
  let kept = 0; const seen = new Set();
  for (let t = 0; t < idxArr.length; t += 3) {
    const a = rep[idxArr[t]], b = rep[idxArr[t + 1]], c = rep[idxArr[t + 2]];
    if (a === b || b === c || a === c) continue;
    kept++;
  }
  return { verts: reps.length, tris: kept };
}

for (const [asset, nodes] of [['mega_show_arrays', ['beam_pod', 'ring_emitter', 'holo_lens', 'laser_mast']], ['mega_sky_crown', ['sky_fan', 'cloud_lens', 'holo_ribbon']], ['mega_airships', ['airship_a', 'airship_b']], ['mega_flagship', ['mothership_a', 'escort_a']]]) {
  const root = await loadModel(asset); root.updateMatrixWorld(true);
  for (const nn of nodes) {
    let node = null; root.traverse(o => { if (!node && o.name === nn) node = o; });
    if (!node) { console.log(asset, nn, 'MISSING'); continue; }
    node.updateWorldMatrix(true, true);
    const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
    const meshes = [];
    node.traverse(o => { if (!o.isMesh) return; const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld); meshes.push({ geo: o.geometry, mat: m }); });
    const out = [];
    for (const cell of [0, 0.15, 0.25, 0.35, 0.5, 0.75, 1.0]) {
      let tot = 0, verts = 0;
      for (const { geo, mat } of meshes) {
        const pos = geo.getAttribute('position'); const idx = geo.index ? geo.index.array : null;
        const nTri = idx ? idx.length / 3 : pos.count / 3;
        if (cell === 0) { tot += nTri; verts += pos.count; continue; }
        // transform vertices to node-local first
        const p = pos.clone(); p.applyMatrix4(mat);
        const g2 = geo.clone(); g2.setAttribute('position', p);
        const ia = idx || Array.from({ length: pos.count }, (_, i) => i);
        const r = clusterTris(g2, ia, cell);
        tot += r.tris; verts += r.verts;
        g2.dispose();
      }
      out.push(`${cell}:${tot}`);
    }
    let base = 0; node.traverse(o => { if (!o.isMesh) return; base += o.geometry.index ? o.geometry.index.count / 3 : o.geometry.getAttribute('position').count / 3; });
    console.log(`${asset}#${nn.padEnd(12)} tris=${String(base).padStart(5)}  ` + out.join('  '));
  }
}
