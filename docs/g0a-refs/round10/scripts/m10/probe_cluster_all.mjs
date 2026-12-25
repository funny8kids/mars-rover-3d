#!/usr/bin/env node
// Vertex-clustering yield on every mega asset root/node at several cell sizes (no distance model:
// just raw decimation yield table to judge where clustering has leverage).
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
globalThis.fetch = async (url, ...rest) => { const u = typeof url === 'string' ? url : (url && url.url) || String(url); const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u); if (mm) { let p = path.join(ROOT, 'public', 'assets', mm[1]); if (!fs.existsSync(p) && mm[1] === 'mega_sky_crown.glb') p = path.join(ROOT, '.ultramath', 'smy30sq63', 'm12', 'out', mm[1]); if (!fs.existsSync(p)) return new Response('nf', { status: 404 }); return new Response(fs.readFileSync(p), { status: 200 }); } return origFetch(url, ...rest); };
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
function clusterTris(pos, idxArr, cell) {
  const map = new Map(); const rep = new Int32Array(pos.count); const reps = [];
  for (let i = 0; i < pos.count; i++) {
    const k = `${Math.floor(pos.getX(i) / cell)},${Math.floor(pos.getY(i) / cell)},${Math.floor(pos.getZ(i) / cell)}`;
    let r = map.get(k); if (r === undefined) { r = reps.length; map.set(k, r); reps.push(i); } rep[i] = r;
  }
  let kept = 0;
  for (let t = 0; t < idxArr.length; t += 3) { const a = rep[idxArr[t]], b = rep[idxArr[t+1]], c = rep[idxArr[t+2]]; if (a === b || b === c || a === c) continue; kept++; }
  return kept;
}
const files = fs.readdirSync(path.join(ROOT, 'public', 'assets')).filter(f => /^mega_.*\.glb$/.test(f)).map(f => f.replace(/\.glb$/, ''));
const CELLS = [0.25, 0.5, 0.75, 1.0];
for (const asset of [...files, 'mega_sky_crown']) {
  let root; try { root = await loadModel(asset); } catch { continue; }
  root.updateMatrixWorld(true);
  const meshes = []; root.traverse(o => { if (o.isMesh) meshes.push(o); });
  const out = []; let base = 0;
  for (const cell of [0].concat(CELLS)) {
    let tot = 0;
    for (const o of meshes) {
      const g = o.geometry; const pos = g.getAttribute('position'); const idx = g.index ? g.index.array : null;
      const ia = idx || Array.from({ length: pos.count }, (_, i) => i);
      if (cell === 0) tot += ia.length / 3; else tot += clusterTris(pos, ia, cell);
    }
    if (cell === 0) base = tot;
    out.push(`${cell}:${tot}`);
  }
  console.log(asset.padEnd(20), `base=${String(base).padStart(6)}  ` + out.join('  '));
}
