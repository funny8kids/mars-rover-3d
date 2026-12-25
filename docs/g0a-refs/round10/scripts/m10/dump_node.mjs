#!/usr/bin/env node
// Dump the mesh list of one GLB node (name, material, tris, bbox in node-local space).
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './_env.mjs';
import { pathToFileURL } from 'node:url';

const TMP = path.join(ROOT, '.ultramath', 'smy30sq63', 'm10', '.scratch', 'glb_tmp');
if (!fs.existsSync(TMP)) {
  fs.mkdirSync(TMP, { recursive: true });
  fs.writeFileSync(path.join(TMP, 'assets.js'), 'export { loadModel } from ' + JSON.stringify(path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/')) + ';\n');
  fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
}
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
if (typeof globalThis.ProgressEvent === 'undefined') globalThis.ProgressEvent = class { constructor(t, i = {}) { this.type = t; Object.assign(this, i); } };
const OrigRequest = globalThis.Request;
globalThis.Request = class extends OrigRequest { constructor(i, n) { if (typeof i === 'string' && i.startsWith('./assets/')) i = 'http://local/assets/' + i.slice(9); super(i, n); } };
const origFetch = globalThis.fetch;
globalThis.fetch = async (url, ...rest) => {
  const u = typeof url === 'string' ? url : (url && url.url) || String(url);
  const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u);
  if (mm) {
    let p = path.join(ROOT, 'public', 'assets', mm[1]);
    if (!fs.existsSync(p) && process.env.RSB_GLB_DIR) p = path.join(process.env.RSB_GLB_DIR, mm[1]);
    if (!fs.existsSync(p)) return new Response('nf', { status: 404 });
    return new Response(fs.readFileSync(p), { status: 200 });
  }
  return origFetch(url, ...rest);
};
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);

const asset = process.argv[2], nodeName = process.argv[3];
const root = await loadModel(asset);
root.updateMatrixWorld(true);
let node = root;
if (nodeName) { node = null; root.traverse(o => { if (!node && o.name === nodeName) node = o; }); }
if (!node) { console.log('node not found'); process.exit(1); }
const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
const rows = [];
node.traverse((o) => {
  if (!o.isMesh) return;
  const gb = o.geometry.boundingBox || (o.geometry.computeBoundingBox(), o.geometry.boundingBox);
  const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
  const bb = gb.clone().applyMatrix4(m);
  const pos = o.geometry.getAttribute('position');
  const tris = o.geometry.index ? o.geometry.index.count / 3 : pos.count / 3;
  const mat = Array.isArray(o.material) ? o.material.map(x=>x.name).join(',') : (o.material && o.material.name);
  rows.push({ name: o.name, mat, tris, verts: pos.count, min: bb.min.toArray().map(v=>+v.toFixed(1)), max: bb.max.toArray().map(v=>+v.toFixed(1)) });
});
rows.sort((a,b)=>b.tris-a.tris);
console.log(`${asset}${nodeName?'#'+nodeName:''}  total tris=${rows.reduce((s,r)=>s+r.tris,0)}  meshes=${rows.length}`);
for (const r of rows) console.log(`  ${String(r.tris).padStart(6)} t ${String(r.verts).padStart(6)} v  [${r.mat}]  ${r.name}  bb ${JSON.stringify(r.min)}..${JSON.stringify(r.max)}`);
