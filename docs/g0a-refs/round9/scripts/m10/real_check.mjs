#!/usr/bin/env node
// Real-GLB check for megacity.js v3: builds the city from public/assets/mega_*.glb through the
// repo asset registry (assets.js loadModel: GLTFLoader + unstub) and reports draws / tris /
// verts / materials / materialGroups / anchors / showArrays.
//   node scripts/real_check.mjs [--out audits/real_check.json]
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const ROOT = path.resolve(OUT, '..', '..', '..');       // repo root
const TMP = path.join(OUT, '.scratch', 'real_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'out', 'megacity.js'), path.join(TMP, 'megacity.mjs'));
// assets.js re-export: loadModel comes straight from the repo registry, so unstub()/material
// policy run exactly as in the browser.
fs.writeFileSync(path.join(TMP, 'assets.js'),
  "export { loadModel } from '" + path.relative(TMP, path.join(ROOT, 'src', 'world', 'assets.js')).replace(/\\/g, '/') + "';\n");
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
if (typeof globalThis.ProgressEvent === 'undefined') {
  globalThis.ProgressEvent = class ProgressEvent { constructor(type, init = {}) { this.type = type; Object.assign(this, init); } };
}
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
      // pre-integration fallback: the kit GLB still lives in m12's out/ (or RSB_SHOW_GLB)
      const cand = process.env.RSB_SHOW_GLB || path.join(ROOT, '.ultramath', 'smy2mscs2', 'm12', 'out', 'mega_show_arrays.glb');
      if (fs.existsSync(cand)) p = cand;
    }
    if (!fs.existsSync(p)) return new Response('not found', { status: 404 });
    return new Response(fs.readFileSync(p), { status: 200 });
  }
  return origFetch(url, ...rest);
};

const M = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);

async function build(opts = {}) {
  const t0 = Date.now();
  const mg = await M.createMegacity(new THREE.Scene(), opts);
  return { mg, ms: Date.now() - t0 };
}

const { mg, ms } = await build();
const groupNames = (arr) => arr.map((m) => m.name || m.type || '?');
const summary = {
  three: THREE.REVISION,
  buildMs: ms,
  assets: mg.stats.assets,
  missing: mg.missing,
  instances: mg.instances.length,
  draws: mg.stats.draws,
  tris: mg.stats.tris,
  verts: mg.stats.verts,
  materials: mg.stats.materials,
  drawsByGroup: mg.stats.drawsByGroup,
  byAsset: mg.stats.byAsset,
  showArrays: mg.stats.showArrays,
  showMounts: mg.showMounts.length,
  anchors: mg.anchors.length,
  anchorKinds: mg.anchors.reduce((o, a) => { o[a.kind] = (o[a.kind] || 0) + 1; return o; }, {}),
  anchorColors: mg.anchors.reduce((o, a) => { o[a.color] = (o[a.color] || 0) + 1; return o; }, {}),
  materialGroups: Object.fromEntries(Object.entries(mg.materialGroups).map(([k, v]) => [k, groupNames(v)])),
  materialNames: mg.stats.materialNames.slice().sort(),
  droppedSkyline: mg.droppedSkyline.length,
  showArrayGlbPresent: fs.existsSync(path.join(ROOT, 'public', 'assets', 'mega_show_arrays.glb')),
};
const std = (await build({ quality: 'std' })).mg;
summary.std = {
  instances: std.instances.length, draws: std.stats.draws, tris: std.stats.tris, verts: std.stats.verts,
  materials: std.stats.materials, showArrays: std.stats.showArrays, anchors: std.anchors.length,
};
const noShow = (await build({ plan: { showArrays: { enabled: false } } })).mg;
summary.showOff = { draws: noShow.stats.draws, tris: noShow.stats.tris, verts: noShow.stats.verts, showTris: noShow.stats.tris ? (mg.stats.tris - noShow.stats.tris) : null };
summary.showDelta = { draws: mg.stats.draws - noShow.stats.draws, tris: mg.stats.tris - noShow.stats.tris, verts: mg.stats.verts - noShow.stats.verts };

console.log(JSON.stringify(summary, null, 1));
const outArg = process.argv.indexOf('--out');
if (outArg > 0) {
  const p = process.argv[outArg + 1];
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, JSON.stringify(summary, null, 1) + '\n');
  console.log('wrote', p);
  // world-space mount + anchor tables for the coordinator / night_show / QA
  const extra = path.join(path.dirname(p), 'show_mounts.json');
  fs.writeFileSync(extra, JSON.stringify({
    note: 'world-space mega_show_arrays mounts + anchors from megacity.js v3 (real GLB build)',
    showArrays: mg.stats.showArrays,
    mounts: mg.showMounts.map((m) => ({
      name: m.name, node: m.node, host: m.host, hostNode: m.hostNode,
      x: +m.x.toFixed(3), y: +m.y.toFixed(3), z: +m.z.toFixed(3), ry: +m.ry.toFixed(6),
      scale: m.scale, sx: +m.sx.toFixed(5), sy: +m.sy.toFixed(5), sz: +m.sz.toFixed(5),
      lx: m.lx, ly: m.ly, lz: m.lz, lry: +m.lry.toFixed(6), color: m.color,
    })),
    anchors: mg.anchors.map((a) => ({ ...a, x: +a.x.toFixed(3), y: +a.y.toFixed(3), z: +a.z.toFixed(3) })),
  }, null, 1) + '\n');
  console.log('wrote', extra);
}
fs.rmSync(TMP, { recursive: true, force: true });
