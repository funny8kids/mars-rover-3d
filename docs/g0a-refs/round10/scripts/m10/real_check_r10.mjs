#!/usr/bin/env node
// Real-GLB check for megacity.js v5: builds the R9 baseline (src/world/megacity.js) and the R10
// deliverable (out/megacity.js) from the 19 real public/assets/mega_*.glb through the repo asset
// registry (assets.js loadModel + unstub), and reports draws / tris / verts / cull / crown /
// materialGroups / anchors / showMounts for hi + std, plus the before/after table.
//   node scripts/real_check_r10.mjs [--out audits/real_check.json]
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const ROOT = path.resolve(OUT, '..', '..', '..');
const TMP = path.join(OUT, '.scratch', 'real_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
const assetsRel = path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/');

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
if (typeof globalThis.ProgressEvent === 'undefined') globalThis.ProgressEvent = class { constructor(type, init = {}) { this.type = type; Object.assign(this, init); } };
const OrigRequest = globalThis.Request;
globalThis.Request = class extends OrigRequest {
  constructor(input, init) {
    if (typeof input === 'string' && input.startsWith('./assets/')) input = 'http://local/assets/' + input.slice(9);
    super(input, init);
  }
};
const origFetch = globalThis.fetch;
globalThis.fetch = async (url, ...rest) => {
  const u = typeof url === 'string' ? url : (url && url.url) || String(url);
  const mm = /^http:\/\/local\/assets\/(.+)$/.exec(u);
  if (mm) {
    let p = path.join(ROOT, 'public', 'assets', mm[1]);
    if (!fs.existsSync(p) && mm[1] === 'mega_show_arrays.glb') {
      const c = path.join(ROOT, '.ultramath', 'smy2mscs2', 'm12', 'out', 'mega_show_arrays.glb');
      if (fs.existsSync(c)) p = c;
    }
    if (!fs.existsSync(p) && mm[1] === 'mega_sky_crown.glb') {
      const c = process.env.RSB_SKY_CROWN_GLB || path.join(ROOT, '.ultramath', 'smy30sq63', 'm12', 'out', 'mega_sky_crown.glb');
      if (fs.existsSync(c)) p = c;
    }
    if (!fs.existsSync(p)) return new Response('not found', { status: 404 });
    return new Response(fs.readFileSync(p), { status: 200 });
  }
  return origFetch(url, ...rest);
};

async function importCandidate(srcPath) {
  const tag = path.basename(srcPath).replace(/[^a-z0-9]/gi, '_');
  const sub = path.join(TMP, tag);
  fs.mkdirSync(sub, { recursive: true });
  fs.copyFileSync(srcPath, path.join(sub, 'megacity.mjs'));
  fs.writeFileSync(path.join(sub, 'assets.js'), `export { loadModel } from ${JSON.stringify(path.relative(sub, path.join(ROOT, 'src', 'world', 'assets.js')).split(path.sep).join('/'))};\n`);
  fs.writeFileSync(path.join(sub, 'package.json'), '{"type":"module"}\n');
  return import(pathToFileURL(path.join(sub, 'megacity.mjs')).href + '?t=' + fs.statSync(srcPath).mtimeMs);
}

const baselineSrc = path.join(OUT, '..', '..', 'smy2mscs2', 'm10', 'out', 'megacity.js');
const M9 = await importCandidate(fs.existsSync(baselineSrc) ? baselineSrc : path.join(ROOT, 'src', 'world', 'megacity.js'));
const M10 = await importCandidate(path.join(OUT, 'out', 'megacity.js'));

async function build(M, opts = {}) {
  const t0 = Date.now();
  const mg = await M.createMegacity(new THREE.Scene(), opts);
  return { mg, ms: Date.now() - t0 };
}
const groupNames = (arr) => arr.map((m) => m.name || m.type || '?');

const baseHi = (await build(M9)).mg;
const baseStd = (await build(M9, { quality: 'std' })).mg;
const { mg: hi, ms: hiMs } = await build(M10);
const { mg: std, ms: stdMs } = await build(M10, { quality: 'std' });
const crownOff = (await build(M10, { plan: { showArrays: { enabled: false } } })).mg;
const showOff = (await build(M10, { plan: { skyCrown: { enabled: false } } })).mg;

const byAssetTable = {};
for (const k of Object.keys(hi.stats.byAsset)) {
  byAssetTable[k] = { r9: baseHi.stats.byAsset[k] ? baseHi.stats.byAsset[k].tris : null, r10: hi.stats.byAsset[k].tris, r10std: std.stats.byAsset[k].tris, instances: hi.stats.byAsset[k].instances };
}
const summary = {
  three: THREE.REVISION,
  assets: hi.stats.assets,
  missing: hi.missing,
  instances: hi.instances.length,
  draws: hi.stats.draws, tris: hi.stats.tris, verts: hi.stats.verts, materials: hi.stats.materials,
  drawsByGroup: hi.stats.drawsByGroup,
  byAsset: byAssetTable,
  cull: hi.stats.cull,
  crown: hi.stats.crown,
  showArrays: hi.stats.showArrays,
  showMounts: hi.showMounts.length,
  crownMounts: hi.showMounts.filter((m) => m.crown).length,
  anchors: hi.anchors.length,
  anchorKinds: hi.anchors.reduce((o, a) => { o[a.kind] = (o[a.kind] || 0) + 1; return o; }, {}),
  anchorColors: hi.anchors.reduce((o, a) => { o[a.color] = (o[a.color] || 0) + 1; return o; }, {}),
  materialGroups: Object.fromEntries(Object.entries(hi.materialGroups).map(([k, v]) => [k, groupNames(v)])),
  materialNames: hi.stats.materialNames.slice().sort(),
  droppedSkyline: hi.droppedSkyline.length,
  buildMs: hiMs,
  std: { instances: std.instances.length, draws: std.stats.draws, tris: std.stats.tris, verts: std.stats.verts, materials: std.stats.materials, drawsByGroup: std.stats.drawsByGroup, crown: std.stats.crown, showArrays: std.stats.showArrays, anchors: std.anchors.length, showMounts: std.showMounts.length, cull: std.stats.cull, buildMs: stdMs },
  showArraysOff: { draws: crownOff.stats.draws, tris: crownOff.stats.tris, showMounts: crownOff.showMounts.length, crown: crownOff.stats.crown },
  skyCrownOff: { draws: showOff.stats.draws, tris: showOff.stats.tris, showMounts: showOff.showMounts.length, crown: showOff.stats.crown },
  baselineR9: {
    assets: baseHi.stats.assets, instances: baseHi.instances.length, draws: baseHi.stats.draws, tris: baseHi.stats.tris, verts: baseHi.stats.verts,
    materials: baseHi.stats.materials, drawsByGroup: baseHi.stats.drawsByGroup, showMounts: baseHi.showMounts.length, anchors: baseHi.anchors.length,
    std: { instances: baseStd.instances.length, draws: baseStd.stats.draws, tris: baseStd.stats.tris, verts: baseStd.stats.verts, materials: baseStd.stats.materials, drawsByGroup: baseStd.stats.drawsByGroup },
  },
};
summary.delta = {
  draws: hi.stats.draws - baseHi.stats.draws,
  tris: hi.stats.tris - baseHi.stats.tris,
  verts: hi.stats.verts - baseHi.stats.verts,
  stdDraws: std.stats.draws - baseStd.stats.draws,
  stdTris: std.stats.tris - baseStd.stats.tris,
  coreTris: (hi.stats.tris - hi.stats.crown.tris) - baseHi.stats.tris,
};

console.log(JSON.stringify(summary, null, 1));
const outArg = process.argv.indexOf('--out');
if (outArg > 0) {
  const p = process.argv[outArg + 1];
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify(summary, null, 1) + '\n');
  console.log('wrote', p);
  const extra = path.join(path.dirname(p), 'show_mounts.json');
  fs.writeFileSync(extra, JSON.stringify({
    note: 'world-space mega_show_arrays (27) + mega_sky_crown (14, crown:true) mounts + 90 anchors from megacity.js v5 (real GLB build)',
    showArrays: hi.stats.showArrays,
    crown: hi.stats.crown,
    mounts: hi.showMounts.map((m) => ({
      name: m.name, node: m.node, asset: m.asset, crown: m.crown === true,
      host: m.host, hostNode: m.hostNode,
      x: +m.x.toFixed(3), y: +m.y.toFixed(3), z: +m.z.toFixed(3), ry: +m.ry.toFixed(6),
      scale: m.scale, sx: +m.sx.toFixed(5), sy: +m.sy.toFixed(5), sz: +m.sz.toFixed(5),
      lx: m.lx, ly: m.ly, lz: m.lz, lry: +m.lry.toFixed(6), color: m.color,
    })),
    anchors: hi.anchors.map((a) => ({ ...a, x: +a.x.toFixed(3), y: +a.y.toFixed(3), z: +a.z.toFixed(3) })),
  }, null, 1) + '\n');
  console.log('wrote', extra);
}
fs.rmSync(TMP, { recursive: true, force: true });
