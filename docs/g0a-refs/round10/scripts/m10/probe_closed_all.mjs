#!/usr/bin/env node
// Closed-shell check per mesh of the side=2 GLBs (arch/gate/show_arrays): boundary edges / non-manifold.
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
globalThis.fetch = async (url, ...rest) => { const u = typeof url === 'string' ? url : (url && url.url) || String(url); const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u); if (mm) { let p = path.join(ROOT, 'public', 'assets', mm[1]); if (!fs.existsSync(p) && process.env.RSB_GLB_DIR) p = path.join(process.env.RSB_GLB_DIR, mm[1]); if (!fs.existsSync(p)) return new Response('nf', { status: 404 }); return new Response(fs.readFileSync(p), { status: 200 }); } return origFetch(url, ...rest); };
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
for (const name of fs.readdirSync(path.join(ROOT, 'public', 'assets')).filter(f=>/^mega_.*.glb$/.test(f)).map(f=>f.slice(0,-4))) {
  const root = await loadModel(name);
  root.updateMatrixWorld(true);
  let totTri = 0, boundaryTri = 0, openMeshes = 0, meshes = 0;
  root.traverse((o) => {
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry;
    const pos = g.getAttribute('position');
    const idx = g.index ? g.index.array : null;
    const nTri = idx ? idx.length / 3 : pos.count / 3;
    totTri += nTri;
    // quantize positions to weld seams
    const keyOf = (i) => `${Math.round(pos.getX(i)*1000)},${Math.round(pos.getY(i)*1000)},${Math.round(pos.getZ(i)*1000)}`;
    const edges = new Map();
    for (let t = 0; t < nTri; t++) {
      const a = keyOf(idx ? idx[t*3] : t*3), b = keyOf(idx ? idx[t*3+1] : t*3+1), c = keyOf(idx ? idx[t*3+2] : t*3+2);
      for (const [p, q] of [[a,b],[b,c],[c,a]]) { const k = p < q ? p+'|'+q : q+'|'+p; edges.set(k, (edges.get(k) || 0) + 1); }
    }
    let boundary = 0;
    for (const v of edges.values()) if (v === 1) boundary++;
    if (boundary > 0) { openMeshes++; boundaryTri += boundary; }
  });
  console.log(`${name.padEnd(18)} meshes=${meshes} tris=${totTri} openMeshes=${openMeshes} boundaryEdges=${boundaryTri}`);
}
