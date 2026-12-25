#!/usr/bin/env node
// Crown-mount seating audit against the REAL host GLBs (same ray-cast method as the R9
// mount_audit): for every record of computeCrownMounts(DEFAULT_PLAN, computeRound8Layout(...))
// ray-cast the host top surface down over the m12 base footprint and report how deep the base
// penetrates the host (or how much of the footprint is supported).
//   node scripts/crown_audit.mjs [--out audits/crown_audit.json]
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const ROOT = path.resolve(OUT, '..', '..', '..');
const ASSETS = path.join(ROOT, 'public', 'assets');
const TMP = path.join(OUT, '.scratch', 'crown_audit_tmp');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(OUT, 'out', 'megacity.js'), path.join(TMP, 'megacity.mjs'));
fs.writeFileSync(path.join(TMP, 'assets.js'), "export function loadModel() { throw new Error('audit stub'); }\n");
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}\n');
const M = await import(pathToFileURL(path.join(TMP, 'megacity.mjs')).href);
const plan = M.DEFAULT_PLAN;
const mounts = M.computeCrownMounts(plan, M.computeRound8Layout(plan));

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function loadHost(file, nodeName) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  const root = gltf.scene || gltf.scenes[0]; root.updateMatrixWorld(true);
  const node = root.getObjectByName(nodeName) || root;
  node.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(node.matrixWorld).invert();
  const meshes = [];
  node.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry.clone();
    g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
    g.computeBoundingBox(); g.computeBoundingSphere();
    meshes.push(new THREE.Mesh(g, new THREE.MeshBasicMaterial()));
  });
  const box = new THREE.Box3(); for (const m of meshes) box.expandByObject(m);
  return { meshes, box };
}
function footprint(host, x, z, half, yawRad, n = 7) {
  const rc = new THREE.Raycaster(); rc.far = 5000;
  const down = new THREE.Vector3(0, -1, 0);
  const y0 = host.box.max.y + 200;
  const c = Math.cos(yawRad), s = Math.sin(yawRad);
  const ys = [];
  for (let iz = 0; iz < n; iz++) for (let ix = 0; ix < n; ix++) {
    const u = -half + (2 * half) * (ix / (n - 1)), v = -half + (2 * half) * (iz / (n - 1));
    const px = x + u * c + v * s, pz = z - u * s + v * c;
    rc.set(new THREE.Vector3(px, y0, pz), down);
    const hits = rc.intersectObjects(host.meshes, false);
    ys.push(hits.length ? hits[0].point.y : NaN);
  }
  const fin = ys.filter(Number.isFinite);
  return { hit: fin.length, miss: ys.length - fin.length, min: fin.length ? Math.min(...fin) : null, max: fin.length ? Math.max(...fin) : null, mean: fin.length ? fin.reduce((a, b) => a + b, 0) / fin.length : null, ys };
}
const hostFile = (m) => {
  if (m.host === 'pyramid') return { glb: 'mega_pyramid.glb', node: 'pyramid_assembly' };
  if (m.host === 'stadium') return { glb: 'mega_stadium.glb', node: 'stadium_assembly' };
  if (m.host === 'arch') return { glb: 'mega_arch.glb', node: 'arch_assembly' };
  if (m.host.startsWith('rimwall_')) return { glb: 'mega_rimwall.glb', node: m.hostNode };
  throw new Error('unknown host ' + m.host);
};
// m12 base specs (node-local, from m12 audits/anchors.json)
const BASE = {
  sky_fan: { half: 3.35, depth: 1.6, feet: [[0, 0]] },                  // central hub o6.7, bottom y=-1.6
  cloud_lens: { half: 7, depth: 2.0, feet: [[0, 0]] },                  // 14x14 slab bottom y=-2.0
  holo_ribbon: { half: 2.7, depth: 1.8, feet: [[-51, 0], [51, 0]] },    // two 5.4x5.4 footings at x=+-51, bottom -1.8
};
const cache = new Map();
async function getHost(glb, node) { const k = glb + '|' + node; if (!cache.has(k)) cache.set(k, await loadHost(path.join(ASSETS, glb), node)); return cache.get(k); }

const rows = [];
for (const m of mounts) {
  const hf = hostFile(m);
  const host = await getHost(hf.glb, hf.node);
  const spec = BASE[m.node];
  const s = m.scale;
  const baseBottom = m.ly - spec.depth * s;       // host-local y of the lowest base vertex
  let allYs = [], feet = [];
  for (const [fx, fz] of spec.feet) {
    // rotating the mount by lry moves the footing offsets in host-local space
    const ox = fx * s * Math.cos(m.lry) + fz * s * Math.sin(m.lry);
    const oz = -fx * s * Math.sin(m.lry) + fz * s * Math.cos(m.lry);
    const r = footprint(host, m.lx + ox, m.lz + oz, spec.half * s, m.lry, 7);
    feet.push({ cx: +(m.lx + ox).toFixed(2), cz: +(m.lz + oz).toFixed(2), hit: r.hit, miss: r.miss, supportMax: r.max === null ? null : +r.max.toFixed(2), supportMin: r.min === null ? null : +r.min.toFixed(2) });
    allYs = allYs.concat(r.ys);
  }
  const fin = allYs.filter(Number.isFinite);
  const supportMax = fin.length ? Math.max(...fin) : null;
  const supportMin = fin.length ? Math.min(...fin) : null;
  const touching = fin.filter((y) => y >= baseBottom - 0.05).length;
  rows.push({
    name: m.name, node: m.node, host: m.host, hostNode: m.hostNode,
    hostLocal: { lx: +m.lx.toFixed(2), ly: m.ly, lz: +m.lz.toFixed(2), lryDeg: +((m.lry * 180) / Math.PI).toFixed(2) },
    scale: s, baseBottomHostLocal: +baseBottom.toFixed(2),
    supportMax: supportMax === null ? null : +supportMax.toFixed(2),
    supportMin: supportMin === null ? null : +supportMin.toFixed(2),
  });
  const row = rows[rows.length - 1];
  row.embed = supportMax === null ? null : +(supportMax - baseBottom).toFixed(2);
  row.supportFrac = fin.length ? +(touching / fin.length).toFixed(2) : 0;
  row.rays = fin.length; row.miss = allYs.length - fin.length;
  row.feet = feet;
  row.verdict = row.embed === null ? 'NO_HOST_HIT' : (row.embed >= 1 && row.supportFrac >= 0.25 ? 'SEATED' : (row.embed >= 1 ? 'CROSS-BEAM' : (row.embed > -0.5 ? 'TOUCH' : 'FLOATING')));
  if (m.node === 'holo_ribbon') {
    row.note = 'm12 holo_ribbon is a 108 m twin-mast span (mast bases at node-local x=+/-51); the WP anchor (a:-76,184 / b:+80,176.9) is a single rimwall tower top, so both mast feet hang over the 52 m parapet (aerial holo band at tower-crown height). Wall-top seat alternative: set this row ly=53.2 (base bottom 53.2-1.8*scale lands on the 52 m parapet, embed ~1 m).';
  } else if (m.host === 'stadium') {
    row.note = 'cloud_lens sits on the hub apex y=323.3 (WP): 14x14 base bottom 321.4 touches the apex, the dome at r=7 is ~292 -> 2% footprint support, same deliberate hub/halo seat as the R9 stadium ring_emitter.';
  } else if (m.node === 'sky_fan' && m.host === 'pyramid') {
    row.note = 'sky_fan 6.7 m hub at r=24 bridges the pyramid merlon rings (808.8-811.7) over the 791 terrace: 18-31% footprint support, same cross-beam seat as the R9 beam_pod plinths. Lowering ly to 809.2 deepens the embed to >=1.1 m.';
  }
}
const summary = { asset: 'mega_sky_crown', mounts: rows.length, rows };
const counts = rows.reduce((o, r) => { o[r.verdict] = (o[r.verdict] || 0) + 1; return o; }, {});
summary.verdicts = counts;
console.log(JSON.stringify(summary, null, 1));
const oi = process.argv.indexOf('--out');
if (oi > 0) { fs.mkdirSync(path.dirname(process.argv[oi + 1]), { recursive: true }); fs.writeFileSync(process.argv[oi + 1], JSON.stringify(summary, null, 1) + '\n'); console.log('wrote', process.argv[oi + 1]); }
fs.rmSync(TMP, { recursive: true, force: true });
