#!/usr/bin/env node
// Load the 17 REAL GLBs (R7 from public/assets, R8 from the authors' out/ dirs) through GLTFLoader
// (Node, no GL) and feed them to createMegacity() → exact runtime draws / tris / verts / materials
// for the hi and std tiers.  Writes audits/real_glb_check.json.
//
//   node scripts/real_check.mjs

import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const HERE = path.dirname(fileURLToPath(import.meta.url));
const M12 = path.resolve(HERE, '..');
const REPO = path.resolve(M12, '..', '..', '..');
const OUT = path.join(M12, 'out');
const AUDITS = path.join(M12, 'audits');
const TMP = path.join(M12, '.scratch', 'real_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('real_check stub'); }\n");
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
const { createMegacity, MEGACITY_ASSETS, DEFAULT_PLAN } = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);

const R8_DIR = { mega_rimwall: 'm1', mega_skyring: 'm2', mega_pyramid: 'm3', mega_stadium: 'm4', mega_megablocks: 'm5', mega_holotower: 'm6', mega_flagship: 'm7', mega_arch: 'm8' };
function glbPath(name) {
  const alt = path.join(REPO, '.ultramath', 'smy2ic203', R8_DIR[name] || '', 'out', name + '.glb');
  if (R8_DIR[name] && fs.existsSync(alt)) return alt;
  const pub = path.join(REPO, 'public', 'assets', name + '.glb');
  if (fs.existsSync(pub)) return pub;
  return alt;
}
const loader = new GLTFLoader();
const cache = new Map();
async function load(name) {
  if (cache.has(name)) return cache.get(name);
  const f = glbPath(name);
  if (!fs.existsSync(f)) throw new Error('no GLB for ' + name + ' at ' + f);
  const buf = fs.readFileSync(f);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await loader.parseAsync(ab, '');
  cache.set(name, gltf.scene);
  return gltf.scene;
}
const files = Object.fromEntries(MEGACITY_ASSETS.map((n) => [n, glbPath(n)]));

const scene = new THREE.Scene();
const hi = await createMegacity(scene, { loader: load });
const std = await createMegacity(new THREE.Scene(), { loader: load, quality: 'std' });
// optional hi-tier trims toward the WP caps (documented in REPORT): 1 mothership + 1 escort, 6 megablocks
const lite = await createMegacity(new THREE.Scene(), { loader: load, plan: {
  flagship: { ships: [DEFAULT_PLAN.flagship.ships[0]], escorts: [] },
  megablocks: { maxCount: 6 },
  rimwall: { skip: [3, 10] },
} });
// R7-only baseline on the same GLBs (all 8 R8 fail) for the delta table
const r7 = await createMegacity(new THREE.Scene(), { loader: async (n) => { if (R8_DIR[n]) throw new Error('r7only'); return load(n); } });

const summary = (mg) => ({
  assets: mg.stats.assets, instances: mg.stats.instances, draws: mg.stats.draws, tris: mg.stats.tris, verts: mg.stats.verts,
  drawsByGroup: mg.stats.drawsByGroup, materials: mg.stats.materials, materialNames: mg.stats.materialNames,
  airships: mg.stats.airships, flagship: mg.stats.flagship, droppedSkyline: mg.droppedSkyline.length,
  missing: mg.missing, nodeFallbacks: mg.stats.nodeFallbacks,
  byAsset: mg.stats.byAsset,
});
const out = { files: Object.fromEntries(Object.entries(files).map(([k, v]) => [k, path.relative(REPO, v)])), r7: summary(r7), hi: summary(hi), std: summary(std), lite: summary(lite),
  delta: { r7Base: { draws: r7.stats.draws, tris: r7.stats.tris, verts: r7.stats.verts },
    hiVsR7: { draws: hi.stats.draws - r7.stats.draws, tris: hi.stats.tris - r7.stats.tris, verts: hi.stats.verts - r7.stats.verts },
    stdVsR7: { draws: std.stats.draws - r7.stats.draws, tris: std.stats.tris - r7.stats.tris },
    liteVsR7: { draws: lite.stats.draws - r7.stats.draws, tris: lite.stats.tris - r7.stats.tris } },
  budget: { r7Statement: { draws: 54, tris: 307836 }, caps: { hiTris: 500000, hiDraws: 85, newTris: 180000, newDraws: 24 },
    hi: { tris: hi.stats.tris, draws: hi.stats.draws }, std: { tris: std.stats.tris, draws: std.stats.draws }, lite: { tris: lite.stats.tris, draws: lite.stats.draws } } };
fs.mkdirSync(AUDITS, { recursive: true });
fs.writeFileSync(path.join(AUDITS, 'real_glb_check.json'), JSON.stringify(out, null, 1));
console.log('R7  draws', r7.stats.draws, 'tris', r7.stats.tris, 'verts', r7.stats.verts, 'materials', r7.stats.materials, 'inst', r7.stats.instances, 'dropped', r7.droppedSkyline.length);
console.log('HI  draws', hi.stats.draws, 'tris', hi.stats.tris, 'verts', hi.stats.verts, 'materials', hi.stats.materials, 'inst', hi.stats.instances, 'missing', JSON.stringify(hi.missing), 'fallbacks', JSON.stringify(hi.stats.nodeFallbacks));
console.log('LITE draws', lite.stats.draws, 'tris', lite.stats.tris, 'verts', lite.stats.verts, 'inst', lite.stats.instances);
console.log('STD draws', std.stats.draws, 'tris', std.stats.tris, 'verts', std.stats.verts, 'inst', std.stats.instances, 'missing', JSON.stringify(std.missing));
console.log('groups hi', JSON.stringify(hi.stats.drawsByGroup), 'std', JSON.stringify(std.stats.drawsByGroup));
for (const n of MEGACITY_ASSETS) console.log('  ', n.padEnd(16), JSON.stringify(hi.stats.byAsset[n]));
console.log('budget', JSON.stringify(out.budget));
fs.rmSync(TMP, { recursive: true, force: true });
