// three@0.169 GLTFLoader load smoke + runtime contract check for WP-R12
// (olm.glb / reactor_tap.glb: .scratch/latest baseline vs out candidate).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..', '..', '..');
const OUT = path.join(ROOT, '.ultramath', 'smy2cen3n', 'm12', 'out');
const LATEST = path.join(ROOT, '.scratch', 'latest');
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function parse(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return await new GLTFLoader().parseAsync(ab, '');
}

function exactBBox(root) {
  root.updateMatrixWorld(true);
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  const v = new THREE.Vector3();
  root.traverse((o) => {
    if (!o.isMesh) return;
    const pos = o.geometry.getAttribute('position');
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      mn[0] = Math.min(mn[0], v.x); mn[1] = Math.min(mn[1], v.y); mn[2] = Math.min(mn[2], v.z);
      mx[0] = Math.max(mx[0], v.x); mx[1] = Math.max(mx[1], v.y); mx[2] = Math.max(mx[2], v.z);
    }
  });
  return { min: mn.map((x) => +x.toFixed(4)), max: mx.map((x) => +x.toFixed(4)) };
}

function summary(gltf) {
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);
  let meshes = 0, tris = 0;
  const mats = new Set(), nodes = new Set();
  scene.traverse((o) => {
    nodes.add(o.name);
    if (!o.isMesh) return;
    meshes++;
    const g = o.geometry, pos = g.getAttribute('position');
    tris += g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0);
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) mats.add(m.name);
  });
  return { meshes, tris, mats: [...mats].sort(), nodes: [...nodes].filter(Boolean).sort(), exact: exactBBox(scene) };
}

// ---- src/world/assets.js alignLaunchFurniture('olm') + recentre(replicated) ----
function alignOlm(root) {
  const assembly = root.getObjectByName('olm');
  const remove = [];
  assembly.traverse((o) => {
    const n = o.name; const p = o.position;
    p.set(p.x, -p.z, p.y);
    if (/^clamp_\d+$/.test(n)) {
      o.rotation.y = -Math.atan2(p.z, p.x);
      p.x *= 1.43; p.z *= 1.43;
    }
    if (n.startsWith('clamp_base')) { p.set(0, 0.75, 0); o.rotation.x = Math.PI / 2; }
    if (n.startsWith('clamp_arm')) { p.set(-1.5, 1.8, 0); o.rotation.set(0, 0, 0); }
    if (n.startsWith('clamp_hyd')) p.set(0, 1.0, 0);
    if (n.startsWith('water_ring_')) remove.push(o);
    if (n.startsWith('nozzle_')) p.y = 2.65;
  });
  for (const n of remove) n.removeFromParent();
  root.updateMatrixWorld(true);
  // recentre(): shift root.children x/z by bbox centre
  const b = new THREE.Box3().setFromObject(root);
  const dx = (b.min.x + b.max.x) / 2, dz = (b.min.z + b.max.z) / 2;
  for (const c of root.children) { c.position.x -= dx; c.position.z -= dz; }
  root.updateMatrixWorld(true);
  return { recentreShift: [+dx.toFixed(6), +dz.toFixed(6)], removed: remove.length };
}

// ---- src/world/assets.js alignLaunchFurniture('reactor_tap') leg stretch ----
function alignTap(root) {
  const legs = [];
  root.traverse((o) => {
    if (!o.isMesh) return;
    if (o.name.startsWith('leg_')) {
      o.position.y = (4.85 + 0.4) * 0.5;
      o.scale.y = (4.85 - 0.4) / 2.8;
      legs.push(o);
    }
    if (o.material?.name === 'tap_iron') { o.material.color.set(0x8b9da3); o.material.metalness = 0.47; o.material.roughness = 0.46; }
    if (/^(deck|flange|cage_hoop|rail[0-3]_[03])$/.test(o.name)) {
      o.material = new THREE.MeshStandardMaterial({ name: 'tap_enamel', color: 0xea7228, metalness: 0.26, roughness: 0.42 });
    }
  });
  root.updateMatrixWorld(true);
  const spans = {};
  const v = new THREE.Vector3();
  for (const o of legs) {
    const pos = o.geometry.getAttribute('position');
    let ymin = 1e9, ymax = -1e9;
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
      ymin = Math.min(ymin, v.y); ymax = Math.max(ymax, v.y);
    }
    spans[o.name] = [+ymin.toFixed(4), +ymax.toFixed(4)];
  }
  return { legSpans: spans };
}

const out = {};
let pass = true;
for (const name of ['olm', 'reactor_tap']) {
  const b = await parse(path.join(LATEST, name + '.glb'));
  const a = await parse(path.join(OUT, name + '.glb'));
  const sb = summary(b), sa = summary(a);
  const nodesSame = JSON.stringify(sb.nodes) === JSON.stringify(sa.nodes);
  const matsSame = JSON.stringify(sb.mats) === JSON.stringify(sa.mats);
  const dbox = sa.exact.min.map((v, i) => +(v - sb.exact.min[i]).toFixed(5)).concat(
    sa.exact.max.map((v, i) => +(v - sb.exact.max[i]).toFixed(5)));
  const row = { loaded: true, meshes: [sb.meshes, sa.meshes], tris: [sb.tris, sa.tris], nodesSame, matsSame,
    exactBBoxDelta: dbox, afterExactBBox: sa.exact, afterMats: sa.mats };
  if (!nodesSame || !matsSame || dbox.some((x) => Math.abs(x) > 1e-4)) pass = false;
  if (name === 'olm') {
    const r = alignOlm(a.scene);
    const eb = exactBBox(a.scene);
    row.runtimeOlm = { ...r, bbox: eb,
      runtimeOk: Math.abs(eb.min[0] + 22) < 1e-3 && Math.abs(eb.max[0] - 22) < 1e-3 &&
        Math.abs(eb.min[1]) < 1e-3 && Math.abs(eb.max[1] - 4.64) < 1e-3 &&
        Math.abs(eb.min[2] + 22) < 1e-3 && Math.abs(eb.max[2] - 22) < 1e-3 };
    if (!row.runtimeOlm.runtimeOk) pass = false;
  } else {
    const r = alignTap(a.scene);
    row.runtimeTap = { ...r,
      legOk: Object.values(r.legSpans).length === 4 &&
        Object.values(r.legSpans).every(([lo, hi]) => Math.abs(lo - 0.4) < 1e-3 && Math.abs(hi - 4.85) < 1e-3) };
    if (!row.runtimeTap.legOk) pass = false;
  }
  out[name] = row;
  console.log(name, 'load OK meshes', sb.meshes, '->', sa.meshes, 'tris', sb.tris, '->', sa.tris,
    'nodesSame=' + nodesSame, 'matsSame=' + matsSame, 'bboxDelta=' + JSON.stringify(dbox));
  if (row.runtimeOlm) console.log('  runtimeOlm', JSON.stringify(row.runtimeOlm));
  if (row.runtimeTap) console.log('  runtimeTap', JSON.stringify(row.runtimeTap));
}
out.pass = pass;
fs.writeFileSync(path.join(HERE, '..', 'audits', 'three_load_check.json'), JSON.stringify(out, null, 1));
console.log('THREE_LOAD_CHECK', pass ? 'PASS' : 'FAIL');
process.exit(pass ? 0 : 1);
