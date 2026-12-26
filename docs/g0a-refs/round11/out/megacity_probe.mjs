#!/usr/bin/env node
// megacity_probe.mjs — headless assembly probe for megacity.js v5 (m10) with the real R7/R8 GLBs
// in public/assets, the R9 mega_show_arrays.glb and the Round-10 mega_sky_crown.glb from m12.
// Prints one JSON object with measured draws / tris / verts / instances / anchors / showMounts /
// crown stats. Used by verify_round10.py (perf budgets: hi megacity draws <= 80, hi total tris
// <= 590k, std totals <= 95 draws / <= 470k tris) and collect_perf_r10.py.
// Usage: node megacity_probe.mjs <megacity.js> <assets_dir> [crown.glb] [hi|std]
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { pathToFileURL } from 'node:url';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const [mgPathArg, assetsDir, crownArg, kitArg, qualityArg] = process.argv.slice(2);
const QUALITY = qualityArg || 'hi';
const out = { ok: false };
const OUT_DIR = path.dirname(new URL(import.meta.url).pathname);
const REPO = path.resolve(OUT_DIR, '..', '..', '..', '..');
const CROWN_GLB = crownArg && crownArg !== '-' ? path.resolve(crownArg)
  : (fs.existsSync(path.join(assetsDir, 'mega_sky_crown.glb')) ? path.join(assetsDir, 'mega_sky_crown.glb')
    : path.join(REPO, '.ultramath', 'smy30sq63', 'm12', 'out', 'mega_sky_crown.glb'));
const KIT_GLB = kitArg && kitArg !== '-' ? path.resolve(kitArg)
  : (fs.existsSync(path.join(assetsDir, 'mega_festival_kit.glb')) ? path.join(assetsDir, 'mega_festival_kit.glb') : null);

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
      if (!fs.existsSync(file) && name === 'mega_sky_crown' && fs.existsSync(CROWN_GLB)) file = CROWN_GLB;
      if (!fs.existsSync(file) && name === 'mega_festival_kit' && KIT_GLB && fs.existsSync(KIT_GLB)) file = KIT_GLB;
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
  out.drawsByGroup = st.drawsByGroup || null;
  out.materialCount = st.materials;
  out.showArrays = st.showArrays ? {
    ok: st.showArrays.ok, expected: st.showArrays.expected, placed: st.showArrays.placed,
    byNode: st.showArrays.byNode, tris: st.showArrays.tris,
  } : null;
  out.crown = st.crown ? {
    ok: st.crown.ok, placed: st.crown.placed, expected: st.crown.expected,
    byNode: st.crown.byNode, tris: st.crown.tris,
  } : null;
  out.showMounts = mg.showMounts ? mg.showMounts.length : null;
  if (mg.showMounts) {
    const byNode = {}; const byNodeBase = {}; let crownN = 0;
    for (const x of mg.showMounts) {
      byNode[x.node] = (byNode[x.node] || 0) + 1;
      if (x.crown === true || x.asset === 'mega_sky_crown') crownN++;
      else byNodeBase[x.node] = (byNodeBase[x.node] || 0) + 1;
    }
    out.showMountByNode = byNode;
    out.showMountByNodeBase = byNodeBase;
    out.showMountCrownCount = crownN;
  }
  out.anchors = mg.anchors ? mg.anchors.length : null;
  if (mg.anchors) {
    out.anchorKinds = {};
    for (const a of mg.anchors) { const k = a.kind || '?'; out.anchorKinds[k] = (out.anchorKinds[k] || 0) + 1; }
  }
  out.materialGroups = mg.materialGroups ? Object.fromEntries(Object.entries(mg.materialGroups).map(([k, v]) => [k, v.length])) : null;
  out.byAssetShow = st.byAsset ? st.byAsset.mega_show_arrays : null;
  out.byAssetCrown = st.byAsset ? st.byAsset.mega_sky_crown : null;
  out.byAssetKit = st.byAsset ? st.byAsset.mega_festival_kit : null;
  // R11: night-glow budget surface (informational + gate) ------------------------------------
  const numOr = (v) => (typeof v === 'number' && Number.isFinite(v) ? +v.toFixed(4) : v);
  if (mg.tune && typeof mg.tune === 'object') {
    out.tune = {};
    for (const k of Object.keys(mg.tune).sort()) {
      const v = mg.tune[k];
      out.tune[k] = (typeof v === 'number') ? numOr(v) : (v && typeof v === 'object' ? JSON.parse(JSON.stringify(v)) : String(v));
    }
  }
  out.mgExtraKeys = Object.keys(mg).filter((k) => /budget|tune|glow|night|emissive|festival|state|show/i.test(k)).sort();
  out.mgFnNames = Object.keys(mg).filter((k) => typeof mg[k] === 'function').sort();
  try {
    if (mg.festivalMounts) out.festivalMounts = mg.festivalMounts.length;
    else if (mg.stats && mg.stats.festival) out.festivalMounts = mg.stats.festival.placed;
  } catch (e) { /* ignore */ }
  out.kitGlb = KIT_GLB && fs.existsSync(KIT_GLB) ? KIT_GLB : null;
  out.droppedSkyline = mg.droppedSkyline ? mg.droppedSkyline.length : null;
  out.groupChildren = mg.group ? mg.group.children.length : null;
  out.crownGlb = fs.existsSync(CROWN_GLB) ? CROWN_GLB : null;
  try { mg.dispose(); } catch (e) { /* ignore */ }
} catch (e) {
  out.error = String((e && e.stack) || e).slice(0, 700);
}
try { fs.rmSync(path.join(OUT_DIR, '.mgstage'), { recursive: true, force: true }); } catch (e) { /* ignore */ }
console.log(JSON.stringify(out));
process.exit(out.ok ? 0 : 1);
