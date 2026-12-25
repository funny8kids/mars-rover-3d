#!/usr/bin/env node
// Dump material signatures across all mega GLBs (what differs between same-name materials).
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
globalThis.fetch = async (url, ...rest) => { const u = typeof url === 'string' ? url : (url && url.url) || String(url); const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u); if (mm) { const p = path.join(ROOT, 'public', 'assets', mm[1]); if (!fs.existsSync(p)) return new Response('nf', { status: 404 }); return new Response(fs.readFileSync(p), { status: 200 }); } return origFetch(url, ...rest); };
const { loadModel } = await import(pathToFileURL(path.join(TMP, 'assets.js')).href);
const files = fs.readdirSync(path.join(ROOT, 'public', 'assets')).filter(f => /^mega_.*\.glb$/.test(f)).map(f => f.replace(/\.glb$/, ''));
const seen = new Map();
for (const name of files) {
  const root = await loadModel(name);
  root.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    for (const m of mats) {
      if (!m) continue;
      const key = `${m.name}|${m.type}|c${m.color ? [m.color.r,m.color.g,m.color.b].map(v=>v.toFixed(3)) : ''}|e${m.emissive?[m.emissive.r,m.emissive.g,m.emissive.b].map(v=>v.toFixed(3)):''}|ei${(m.emissiveIntensity??1).toFixed(2)}|m${(m.metalness??0).toFixed(2)}|r${(m.roughness??0).toFixed(2)}|o${(m.opacity??1).toFixed(2)}|t${m.transparent?1:0}|s${m.side}|vc${m.vertexColors?1:0}|map${m.map?1:0}|emap${m.emissiveMap?1:0}|nmap${m.normalMap?1:0}|vk${Object.keys(m.userData||{}).join(',')}`;
      let set = seen.get(m.name); if (!set) seen.set(m.name, set = new Map());
      if (!set.has(key)) set.set(key, []);
      set.get(key).push(name);
    }
  });
}
for (const [nm, set] of [...seen.entries()].sort()) {
  console.log(`== ${nm}  (${set.size} variants)`);
  if (set.size === 1) { const [k, v] = [...set.entries()][0]; if (nm.startsWith('neon') || ['mega_windows','mega_ads'].includes(nm)) console.log('   ', k, '<-', [...new Set(v)].join(',')); continue; }
  for (const [k, v] of set) console.log('   ', k, '<-', [...new Set(v)].join(','));
}
