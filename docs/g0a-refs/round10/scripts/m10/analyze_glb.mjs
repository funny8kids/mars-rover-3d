#!/usr/bin/env node
// Per-GLB geometry audit: tris, bbox, sub-ground tris, downward under-faces, degenerate tris,
// exact duplicate tris, per-node / per-material breakdown. Uses the repo asset registry.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './_env.mjs';
import { fileURLToPath, pathToFileURL } from 'node:url';

const TMP = path.join(ROOT, '.ultramath', 'smy30sq63', 'm10', '.scratch', 'glb_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.writeFileSync(path.join(TMP, 'assets.js'), 'export { loadModel } from ' + JSON.stringify(path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/')) + ';\n');
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');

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
    const p = path.join(ROOT, 'public', 'assets', mm[1]);
    if (!fs.existsSync(p)) return new Response('nf', { status: 404 });
    return new Response(fs.readFileSync(p), { status: 200 });
  }
  return origFetch(url, ...rest);
};
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);

function geoStats(o, parentMatrix, world) {
  const g = o.geometry;
  const pos = g.getAttribute('position');
  const nrm = g.getAttribute('normal');
  if (!pos) return null;
  const idx = g.index ? g.index.array : null;
  const nTri = idx ? idx.length / 3 : pos.count / 3;
  // world transform: root.matrixWorld is identity; use o.matrixWorld directly if root updated
  const wm = new THREE.Matrix4().multiplyMatrices(world, o.matrixWorld);
  const nm = new THREE.Matrix3().getNormalMatrix(wm);
  let yMin = Infinity, yMax = -Infinity;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(wm);
    if (v.y < yMin) yMin = v.y; if (v.y > yMax) yMax = v.y;
  }
  let subGround = 0, underLow = 0, degen = 0;
  const seen = new Set();
  let dup = 0;
  const va = new THREE.Vector3(), vb = new THREE.Vector3(), vc = new THREE.Vector3();
  const na = new THREE.Vector3(), nb = new THREE.Vector3(), nc = new THREE.Vector3();
  const e1 = new THREE.Vector3(), e2 = new THREE.Vector3(), fn = new THREE.Vector3();
  for (let t = 0; t < nTri; t++) {
    const i0 = idx ? idx[t * 3] : t * 3, i1 = idx ? idx[t * 3 + 1] : t * 3 + 1, i2 = idx ? idx[t * 3 + 2] : t * 3 + 2;
    va.fromBufferAttribute(pos, i0).applyMatrix4(wm);
    vb.fromBufferAttribute(pos, i1).applyMatrix4(wm);
    vc.fromBufferAttribute(pos, i2).applyMatrix4(wm);
    const ymax = Math.max(va.y, vb.y, vc.y);
    if (ymax < 0.05) subGround++;
    e1.subVectors(vb, va); e2.subVectors(vc, va);
    fn.crossVectors(e1, e2);
    const area2 = fn.length();
    if (area2 < 1e-9) { degen++; continue; }
    // geometric normal y (normalized)
    const nyn = fn.y / area2;
    if (ymax < 0.5 && nyn < -0.2) underLow++;
    // duplicate test: canonical sorted vertex key (quantized)
    const q = (p) => `${Math.round(p.x * 1000)},${Math.round(p.y * 1000)},${Math.round(p.z * 1000)}`;
    const ks = [q(va), q(vb), q(vc)].sort();
    const key = ks.join('|');
    if (seen.has(key)) dup++; else seen.add(key);
  }
  return { nTri, nVert: pos.count, yMin, yMax, subGround, underLow, degen, dup };
}

const assets = process.argv.slice(2).filter(a => !a.startsWith('--'));
const list = assets.length ? assets : fs.readdirSync(path.join(ROOT, 'public', 'assets')).filter(f => /^mega_.*\.glb$/.test(f)).map(f => f.replace(/\.glb$/, ''));
const out = {};
for (const name of list) {
  let root;
  try { root = await loadModel(name); } catch (e) { console.log(name, 'ERR', e.message); continue; }
  root.updateMatrixWorld(true);
  const perNode = {};
  let total = { nTri: 0, nVert: 0, subGround: 0, underLow: 0, degen: 0, dup: 0 };
  root.traverse((o) => {
    if (!o.isMesh) return;
    // node label: the top-level ancestor under root
    let top = o; while (top.parent && top.parent !== root) top = top.parent;
    const s = geoStats(o, null, new THREE.Matrix4());
    if (!s) return;
    const key = top.name || '(root)';
    const r = perNode[key] || (perNode[key] = { nTri: 0, nVert: 0, subGround: 0, underLow: 0, degen: 0, dup: 0, meshes: 0, mats: {} });
    r.meshes++;
    for (const k of ['nTri', 'nVert', 'subGround', 'underLow', 'degen', 'dup']) { r[k] += s[k]; total[k] += s[k]; }
    const mn = Array.isArray(o.material) ? o.material.map(m=>m.name).join(',') : (o.material && o.material.name) || '?';
    r.mats[mn] = (r.mats[mn] || 0) + s.nTri;
  });
  out[name] = { total, perNode };
}
if (process.argv.includes('--summary')) {
  for (const [n, d] of Object.entries(out)) {
    const t = d.total;
    console.log(`${n.padEnd(20)} tris=${String(t.nTri).padStart(7)} verts=${String(t.nVert).padStart(7)} sub=${String(t.subGround).padStart(6)} underLow=${String(t.underLow).padStart(5)} degen=${String(t.degen).padStart(4)} dup=${String(t.dup).padStart(5)} nodes: ${Object.entries(d.perNode).map(([k,v])=>k+':'+v.nTri).join(' ')}`);
  }
} else if (process.argv.includes('--nodes')) {
  for (const [n, d] of Object.entries(out)) {
    console.log('==', n, JSON.stringify(d.total));
    for (const [k, v] of Object.entries(d.perNode)) console.log('   ', k.padEnd(22), JSON.stringify({ tris: v.nTri, verts: v.nVert, sub: v.subGround, underLow: v.underLow, degen: v.degen, dup: v.dup, meshes: v.meshes }));
  }
} else {
  console.log(JSON.stringify(out, null, 1));
}
fs.rmSync(TMP, { recursive: true, force: true });
