#!/usr/bin/env node
// three.js runtime load check (project-vendored three r169 GLTFLoader, Node).
// Parses baseline + out GLB for the 5 WP-M3 assets; compares scene graph and
// world bbox; additionally simulates src/world/assets.js alignLaunchFurniture
// for 'olm' on the candidate file and checks the resulting runtime bbox.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const NAMES = ['olm', 'high_bay', 'launch_tower', 'lander', 'starship_stack'];
globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

async function parse(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  const gltf = await new GLTFLoader().parseAsync(ab, '');
  return gltf;
}

function summary(scene, gltf) {
  scene.updateMatrixWorld(true);
  let tris = 0, verts = 0; const mats = new Set(); const nodes = [];
  scene.traverse((o) => {
    const assoc = gltf && gltf.parser && gltf.parser.associations.get(o);
    if (assoc && assoc.nodes !== undefined) nodes.push(o.name);
    if (!o.isMesh) return;
    const g = o.geometry, pos = g.getAttribute('position');
    verts += pos ? pos.count : 0;
    tris += g.index ? g.index.count / 3 : (pos ? pos.count / 3 : 0);
    for (const m of (Array.isArray(o.material) ? o.material : [o.material])) mats.add(m.name);
  });
  const box = new THREE.Box3().setFromObject(scene);
  return { tris, verts, mats: [...mats].sort(), nodes: nodes.filter(Boolean), box };
}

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
}

const out = [];
let pass = true;
for (const nm of NAMES) {
  const gb = await parse(path.join(ROOT, 'audits', 'before', nm + '.glb'));
  const b = summary(gb.scene, gb);
  const ga = await parse(path.join(ROOT, 'out', nm + '.glb'));
  const sceneA = ga.scene;
  const a = summary(sceneA, ga);
  const nodesSame = JSON.stringify([...b.nodes].sort()) === JSON.stringify([...a.nodes].sort());
  const matsSame = JSON.stringify(b.mats) === JSON.stringify(a.mats);
  const ok = nodesSame && matsSame && a.tris > 0;
  if (!ok) pass = false;
  const row = {
    asset: nm, three: THREE.REVISION, before: { tris: b.tris, verts: b.verts, bbox: [b.box.min.toArray(), b.box.max.toArray()].map(v => v.map(x => +x.toFixed(3))) },
    after: { tris: a.tris, verts: a.verts, bbox: [a.box.min.toArray(), a.box.max.toArray()].map(v => v.map(x => +x.toFixed(3))) },
    nodesSame, matsSame, ok,
  };
  if (nm === 'olm') {
    alignOlm(sceneA);
    sceneA.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(sceneA);
    const mn = box.min, mx = box.max;
    row.runtimeOlm = { min: mn.toArray().map(x => +x.toFixed(3)), max: mx.toArray().map(x => +x.toFixed(3)),
      minY: +mn.y.toFixed(3), radiusX: +Math.max(Math.abs(mn.x), Math.abs(mx.x)).toFixed(2),
      radiusZ: +Math.max(Math.abs(mn.z), Math.abs(mx.z)).toFixed(2),
      runtimeOk: Math.abs(mn.y) < 0.01 && Math.abs(Math.max(Math.abs(mn.x), Math.abs(mx.x)) - 22) < 0.05
                 && Math.abs(Math.max(Math.abs(mn.z), Math.abs(mx.z)) - 22) < 0.05 };
    if (!row.runtimeOlm.runtimeOk) pass = false;
  }
  out.push(row);
  console.log('THREE_LOAD', nm, 'ok', ok, 'before tris', b.tris, 'after tris', a.tris,
    'after bbox', JSON.stringify(row.after.bbox), row.runtimeOlm ? ('runtimeOlm ' + JSON.stringify(row.runtimeOlm)) : '');
}
fs.writeFileSync(path.join(ROOT, 'audits', 'three_load_check.json'), JSON.stringify({ three: THREE.REVISION, pass, out }, null, 1));
console.log('THREE_LOAD_CHECK', pass ? 'PASS' : 'FAIL', 'three r' + THREE.REVISION);
process.exit(pass ? 0 : 1);
