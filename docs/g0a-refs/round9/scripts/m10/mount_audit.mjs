#!/usr/bin/env node
// Show-mount seating audit against the REAL host GLBs: for every mount in SHOW_MOUNT_TABLE
// (resolved by computeShowMounts(DEFAULT_PLAN, computeRound8Layout(DEFAULT_PLAN))) ray-cast the
// host top surface over the hardware base footprint and check that the base penetrates the host
// by >= 1 m (WP: 底座下探 >= 1 m 嵌入、不悬空).
//   node scripts/mount_audit.mjs [--out audits/mount_audit.json]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { loadHost, footprint } from './ray_footprint.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const ROOT = path.resolve(OUT, '..', '..', '..');
const ASSETS = path.join(ROOT, 'public', 'assets');
const TMP = path.join(OUT, '.scratch', 'audit_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'out', 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('audit stub'); }\n");
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
const M = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);
const plan = M.DEFAULT_PLAN;
const layout = M.computeRound8Layout(plan);
const mounts = M.computeShowMounts(plan, layout);

// host key -> { glb, node }
const hostFile = (m) => {
  if (m.host === 'pyramid') return { glb: 'mega_pyramid.glb', node: 'pyramid_assembly' };
  if (m.host === 'stadium') return { glb: 'mega_stadium.glb', node: 'stadium_assembly' };
  if (m.host === 'holotower') return { glb: 'mega_holotower.glb', node: 'holotower_assembly' };
  if (m.host === 'arch') return { glb: 'mega_arch.glb', node: 'arch_assembly' };
  if (m.host.startsWith('rimwall_')) return { glb: 'mega_rimwall.glb', node: m.hostNode };
  if (m.host.startsWith('skyring_pier_')) return { glb: 'mega_skyring.glb', node: 'skyring_pier' };
  throw new Error('unknown host ' + m.host);
};
// hardware base dimensions (m12 spec, local units before scale)
function baseOf(m) {
  const s = m.scale;
  if (m.node === 'beam_pod') return { kind: 'square', half: 6 * s, bottom: m.ly - 4 * s, top: m.ly - 1 * s };
  if (m.node === 'laser_mast') return { kind: 'square', half: 3 * s, bottom: m.ly - 10 * s, top: m.ly - 8 * s };
  if (m.node === 'holo_lens') return { kind: 'square', half: 4 * s, bottom: m.ly - 2 * s, top: m.ly + 6 * s };
  if (m.node === 'ring_emitter') return { kind: 'annulus', rIn: 15 * s, rMid: 18 * s, rOut: 21 * s, bottom: m.ly - 2 * s, top: m.ly + 11.2 * s };
  throw new Error('unknown node ' + m.node);
}

const hostCache = new Map();
async function getHost(glb, node) {
  const k = glb + '|' + node;
  if (!hostCache.has(k)) hostCache.set(k, await loadHost(path.join(ASSETS, glb), node));
  return hostCache.get(k);
}

async function sample(host, m, base) {
  if (base.kind === 'square') {
    const r = footprint(host, m.lx, m.lz, base.half, (m.lry * 180) / Math.PI, 7);
    return { ys: r, min: r.min, max: r.max, mean: r.mean, support: null, frac: null };
  }
  // annulus: 3 rings x 24 rays, ray-cast down
  const THREE = await import('three');
  const rc = new THREE.Raycaster(); rc.far = 5000;
  const down = new THREE.Vector3(0, -1, 0);
  const y0 = host.box.max.y + 100;
  const ys = [];
  for (const rr of [base.rIn, base.rMid, base.rOut]) {
    for (let k = 0; k < 24; k++) {
      const a = (k / 24) * Math.PI * 2;
      const px = m.lx + rr * Math.cos(a), pz = m.lz + rr * Math.sin(a);
      rc.set(new THREE.Vector3(px, y0, pz), down);
      const hits = rc.intersectObjects(host.meshes, false);
      ys.push(hits.length ? hits[0].point.y : NaN);
    }
  }
  const fin = ys.filter(Number.isFinite);
  return { ys: fin.length, min: Math.min(...fin), max: Math.max(...fin), mean: fin.reduce((a, b) => a + b, 0) / fin.length, support: null, frac: null };
}

const rows = [];
let bad = 0;
for (const m of mounts) {
  const hf = hostFile(m);
  const host = await getHost(hf.glb, hf.node);
  const base = baseOf(m);
  const sampleRes = await sample(host, m, base);
  // support fraction: share of surface samples at or above the base bottom (host reaches the base)
  let support;
  if (base.kind === 'square') {
    const ys = [];
    // re-sample dense (9x9) for the support statistic
    const THREE = await import('three');
    const rc = new THREE.Raycaster(); rc.far = 5000;
    const down = new THREE.Vector3(0, -1, 0);
    const y0 = host.box.max.y + 100;
    const c = Math.cos(m.lry), s = Math.sin(m.lry);
    for (let iz = 0; iz < 9; iz++) for (let ix = 0; ix < 9; ix++) {
      const u = -base.half + 2 * base.half * (ix / 8), v = -base.half + 2 * base.half * (iz / 8);
      rc.set(new THREE.Vector3(m.lx + u * c + v * s, y0, m.lz - u * s + v * c), down);
      const hits = rc.intersectObjects(host.meshes, false);
      if (hits.length) ys.push(hits[0].point.y);
    }
    support = ys.filter((y) => y >= base.bottom).length / Math.max(1, ys.length);
  } else {
    const THREE = await import('three');
    const rc = new THREE.Raycaster(); rc.far = 5000;
    const down = new THREE.Vector3(0, -1, 0);
    const y0 = host.box.max.y + 100;
    const ys = [];
    for (const rr of [15, 18, 21, 24.5]) for (let k = 0; k < 24; k++) {
      const a = (k / 24) * Math.PI * 2, r = rr * m.scale;
      rc.set(new THREE.Vector3(m.lx + r * Math.cos(a), y0, m.lz + r * Math.sin(a)), down);
      const hits = rc.intersectObjects(host.meshes, false);
      if (hits.length) ys.push(hits[0].point.y);
    }
    support = ys.filter((y) => y >= base.bottom).length / Math.max(1, ys.length);
  }
  const embed = sampleRes.max - base.bottom;
  const halo = m.name === 'show_stadium_ring';
  // halo mounts (the stadium crown light ring at the WP's y≈325) are exempt from the embed test
  const ok = halo || (embed >= 1.0 - 1e-6 && support > 0.1);
  if (!ok) bad++;
  rows.push({
    name: m.name, node: m.node, host: m.host, hostGlb: hf.glb,
    lx: +m.lx.toFixed(2), ly: +m.ly.toFixed(2), lz: +m.lz.toFixed(2), scale: m.scale,
    baseBottom: +base.bottom.toFixed(2), baseTop: +base.top.toFixed(2),
    surfMin: +sampleRes.min.toFixed(1), surfMax: +sampleRes.max.toFixed(1), surfMean: +sampleRes.mean.toFixed(1),
    embed: +embed.toFixed(2), support: +support.toFixed(2), halo, ok,
  });
}
console.log('mount                              node         host                 ly    baseBottom  surf[min,max]     embed  support ok');
for (const r of rows) {
  console.log(`${r.name.padEnd(34)} ${r.node.padEnd(12)} ${r.host.padEnd(20)} ${String(r.ly).padStart(6)} ${String(r.baseBottom).padStart(10)}  [${String(r.surfMin).padStart(5)},${String(r.surfMax).padStart(5)}] ${String(r.embed).padStart(7)}  ${String(r.support).padStart(5)} ${r.ok ? 'OK' : 'FAIL'}${r.halo ? ' (halo)' : ''}`);
}
const summary = { mounts: rows.length, failed: bad, halo: rows.filter((r) => r.halo).length, rows };
console.log(`\n${bad === 0 ? 'MOUNT AUDIT OK' : 'MOUNT AUDIT FAILED'} — ${rows.length} mounts, ${rows.filter((r) => !r.halo).length} embedded >= 1 m, ${rows.filter((r) => r.halo).length} halo`);
const outArg = process.argv.indexOf('--out');
if (outArg > 0) {
  fs.mkdirSync(path.dirname(process.argv[outArg + 1]), { recursive: true });
  fs.writeFileSync(process.argv[outArg + 1], JSON.stringify(summary, null, 1) + '\n');
  console.log('wrote', process.argv[outArg + 1]);
}
fs.rmSync(TMP, { recursive: true, force: true });
process.exit(bad === 0 ? 0 : 1);
