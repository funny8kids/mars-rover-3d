#!/usr/bin/env node
// megacity_probe.mjs — optional headless assembly probe: loads the 17 R7/R8 mega GLBs (+ the
// R9 mega_show_arrays from ../m12/out when not yet integrated) through the delivered
// megacity.js v3 and prints measured stats (instances / draws / tris / showArrays / anchors).
// Usage: node out/megacity_probe.mjs <megacity.js> <assets_dir> [show_arrays.glb]
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { pathToFileURL } from 'node:url';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const [mgPathArg, assetsDir, showGlb, qualityArg] = process.argv.slice(2);
const QUALITY = qualityArg || "hi";
const out = { ok: false };
const OUT_DIR = path.dirname(new URL(import.meta.url).pathname);
const REPO = path.resolve(OUT_DIR, '..', '..', '..', '..');

// member out/ copies of megacity.js import './assets.js' (a repo src/ sibling): mirror repo/src
// into out/.mgstage with symlinks and a copy of the delivered megacity.js so Node can import it.
function stageMegacity(mgPath) {
  if (fs.existsSync(path.join(path.dirname(mgPath), 'assets.js'))) return mgPath;
  const stage = path.join(OUT_DIR, '.mgstage');
  fs.rmSync(stage, { recursive: true, force: true });
  const src = path.join(REPO, 'src');
  const walk = (dir, rel) => {
    const d = rel ? path.join(stage, 'src', rel) : path.join(stage, 'src');
    fs.mkdirSync(d, { recursive: true });
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const sp = path.join(dir, e.name);
      const dp = path.join(d, e.name);
      if (e.isDirectory()) walk(sp, rel ? path.join(rel, e.name) : e.name);
      else fs.symlinkSync(sp, dp);
    }
  };
  walk(src, '');
  const target = path.join(stage, 'src', 'world', 'megacity.js');
  fs.rmSync(target, { force: true });
  fs.copyFileSync(mgPath, target);
  return target;
}

try {
  const mgPath = stageMegacity(path.resolve(mgPathArg));
  const m = await import(pathToFileURL(mgPath).href);
  const loader = new GLTFLoader();
  const cache = new Map();
  const loadOne = async (file) => {
    const buf = fs.readFileSync(file);
    const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const gltf = await loader.parseAsync(ab, '');
    const root = gltf.scenes[0];
    root.updateMatrixWorld(true);
    return root;
  };
  const load = async (name) => {
    if (!cache.has(name)) {
      let file = path.join(assetsDir, name + '.glb');
      if (!fs.existsSync(file) && name === 'mega_show_arrays' && showGlb) file = showGlb;
      cache.set(name, fs.existsSync(file) ? loadOne(file) : Promise.reject(new Error('missing ' + name)));
    }
    return cache.get(name);
  };
  const scene = new THREE.Scene();
  const t0 = process.hrtime.bigint();
  const mg = await m.createMegacity(scene, { loader: load, quality: QUALITY });
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  const st = mg.stats || {};
  out.ok = true;
  out.buildMs = +ms.toFixed(1);
  out.quality = QUALITY;
  out.instances = mg.instances ? mg.instances.length : null;
  out.assets = st.assets || null;
  out.missing = mg.missing;
  out.draws = st.draws;
  out.tris = st.tris;
  out.verts = st.verts;
  out.drawsByGroup = st.drawsByGroup;
  out.materialNames = st.materialNames;
  out.showArrays = st.showArrays ? { ok: st.showArrays.ok, expected: st.showArrays.expected, placed: st.showArrays.placed, byNode: st.showArrays.byNode, tris: st.showArrays.tris } : null;
  out.showMounts = mg.showMounts ? mg.showMounts.length : null;
  out.showMountTris = mg.showMounts ? mg.showMounts.reduce((s, r) => s + (st.byAsset && st.byAsset.mega_show_arrays ? 0 : 0), 0) : null;
  out.anchors = mg.anchors ? mg.anchors.length : null;
  out.materialGroups = mg.materialGroups ? Object.fromEntries(Object.entries(mg.materialGroups).map(([k, v]) => [k, v.length])) : null;
  out.byAssetShow = st.byAsset ? st.byAsset.mega_show_arrays : null;
  out.droppedSkyline = mg.droppedSkyline ? mg.droppedSkyline.length : null;
  out.groupChildren = mg.group ? mg.group.children.length : null;
  try { mg.dispose(); } catch (e) { /* ignore */ }
} catch (e) {
  out.error = String((e && e.stack) || e).slice(0, 600);
}
console.log(JSON.stringify(out));
process.exit(out.ok ? 0 : 1);
