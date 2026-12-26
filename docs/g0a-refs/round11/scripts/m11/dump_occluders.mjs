// m11 (R11) — dump the 57 std-megacity occluder OBBs (world->local inv matrix + local box)
// to audits/occluders.json for composite_sim.py's ray-vs-OBB visibility mask.
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { fileURLToPath } from 'node:url';
import { computeRound8Layout, DEFAULT_PLAN, R7_OCCUPANCY } from '../../../../src/world/megacity.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '../../../..');
const ASSETS = path.join(ROOT, 'public/assets');
const SHOTS = path.join(ROOT, 'docs/g0a-refs/round10/audits/final_shots');
const DEG = Math.PI / 180;
const SKYLINE_DROP = new Set(['sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04',
  'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17']);
const loader = new GLTFLoader();
async function loadGlb(name) {
  const buf = fs.readFileSync(path.join(ASSETS, name));
  return loader.parseAsync(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength), '');
}
function bboxOfGeometryList(meshList, rootNode) {
  const inv = new THREE.Matrix4().copy(rootNode.matrixWorld).invert();
  const m = new THREE.Matrix4(); const v = new THREE.Vector3(); const box = new THREE.Box3();
  for (const o of meshList) {
    m.multiplyMatrices(inv, o.matrixWorld);
    const pos = o.geometry.getAttribute('position');
    const step = Math.max(1, Math.floor(pos.count / 20000));
    for (let i = 0; i < pos.count; i += step) { v.fromBufferAttribute(pos, i).applyMatrix4(m); box.expandByPoint(v); }
  }
  return box;
}
async function glbBoxes(name) {
  const gltf = await loadGlb(name); gltf.scene.updateMatrixWorld(true);
  const local = {}, world = {};
  for (const node of gltf.scene.children.filter((c) => c.isObject3D)) {
    const meshes = []; node.traverse((o) => { if (o.isMesh) meshes.push(o); });
    if (!meshes.length) continue;
    local[node.name] = bboxOfGeometryList(meshes, node);
    const wb = new THREE.Box3(); for (const o of meshes) wb.union(new THREE.Box3().setFromObject(o));
    world[node.name] = wb;
  }
  return { local, world };
}
const occluders = [];
function addObb(name, box, worldMatrix) {
  const inv = new THREE.Matrix4().copy(worldMatrix).invert();
  occluders.push({ name, inv, min: box.min.toArray(), max: box.max.toArray() });
}
function addAabbFromLocal(name, box, rec) {
  const sx = rec.sx ?? rec.scale ?? 1, sy = rec.sy ?? rec.scale ?? 1, sz = rec.sz ?? rec.scale ?? 1;
  const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rec.ry || 0);
  const m = new THREE.Matrix4().compose(new THREE.Vector3(rec.x || 0, rec.y || 0, rec.z || 0), q,
    new THREE.Vector3(sx, sy, sz));
  addObb(name, box, m);
}
function addWorldBox(name, center, halfX, halfZ, yMin, yMax) {
  const m = new THREE.Matrix4().makeTranslation(center[0], 0, center[1]);
  const box = new THREE.Box3(new THREE.Vector3(-halfX, yMin, -halfZ), new THREE.Vector3(halfX, yMax, halfZ));
  addObb(name, box, m);
}

const layout = computeRound8Layout(DEFAULT_PLAN);
const pyramid = await glbBoxes('mega_pyramid.glb');
const stadium = await glbBoxes('mega_stadium.glb');
const arch = await glbBoxes('mega_arch.glb');
const holotower = await glbBoxes('mega_holotower.glb');
const megablocks = await glbBoxes('mega_megablocks.glb');
const rimwall = await glbBoxes('mega_rimwall.glb');
const skyring = await glbBoxes('mega_skyring.glb');

for (const [key, glb, nodeName] of [['pyramid', pyramid, 'pyramid_assembly'], ['stadium', stadium, 'stadium_assembly'],
  ['arch', arch, 'arch_assembly'], ['holotower', holotower, 'holotower_assembly']]) {
  const rec = layout.monuments[key];
  if (!rec) continue;
  addAabbFromLocal(key, glb.local[nodeName], rec);
}
for (const rec of layout.megablocks.slice(0, 5)) {
  const letter = rec.node.replace('megablock_', '');
  addAabbFromLocal(rec.name, megablocks.local[rec.node], rec);
}
for (const rec of layout.rimwall) {
  if ([3, 5, 9].includes(rec.index)) continue;
  addAabbFromLocal(rec.name, rimwall.local[rec.node], rec);
}
for (const rec of layout.skyring) {
  if (rec.part === 'pier' && ![0, 4, 8].includes(rec.index)) continue;
  addAabbFromLocal(rec.name, skyring.local[rec.node], rec);
}
const giantGlbs = {};
for (const spec of DEFAULT_PLAN.landmarks) {
  if (spec.asset === 'mega_skyline') continue;
  const file = spec.asset + '.glb';
  if (!giantGlbs[file]) giantGlbs[file] = await glbBoxes(file);
  const gb = giantGlbs[file];
  let ry = 0;
  if (spec.ryFrom && DEFAULT_PLAN.landmarks.find((l) => l.name === spec.ryFrom)) {
    const src = DEFAULT_PLAN.landmarks.find((l) => l.name === spec.ryFrom);
    ry = Math.atan2(-src.x, -src.z);
  } else if (Number.isFinite(spec.ry)) ry = spec.ry;
  else ry = Math.atan2(-(spec.x || 0), -(spec.z || 0));
  if (Number.isFinite(spec.ryOffset)) ry += spec.ryOffset;
  const scale = spec.scale ?? 1;
  const q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry);
  const m = new THREE.Matrix4().compose(new THREE.Vector3(spec.x || 0, spec.y || 0, spec.z || 0), q,
    new THREE.Vector3(scale, scale, scale));
  for (const [nodeName, wb] of Object.entries(gb.world)) {
    const sz = wb.max.clone().sub(wb.min);
    if (Math.max(sz.x, sz.z) < 14) continue;
    addObb(spec.name + ':' + nodeName, wb, m);
  }
}
const skyline = await glbBoxes('mega_skyline.glb');
const skylineKept = R7_OCCUPANCY.skyline.filter((t) => !SKYLINE_DROP.has(t.name));
const skylineStd = skylineKept.filter((t) => parseInt(t.name.slice('sky_tower_'.length), 10) % 2 === 0);
const IDENT = new THREE.Matrix4();
for (const t of skylineStd) {
  const wb = skyline.world[t.name];
  if (!wb) continue;
  if (layout.droppedSkyline.some((d) => d.name === t.name)) continue;
  addObb(t.name, wb, IDENT);
}
addWorldBox('sky_landmark_dome', [253, -780], 178, 178, -35, 167);
addWorldBox('sky_landmark_monolith', [459, -680], 55.5, 55.5, -45, 428);
addWorldBox('sky_landmark_antenna', [-410, 710], 54, 52, -45, 422);

// occluder radial / height summary (clearance diagnosis)
const occSummary = occluders.map((b) => {
  const cx = [-b.min[0], b.max[0]], cz = [-b.min[2], b.max[2]];
  let rmin = 1e9, rmax = 0;
  for (const x of [b.min[0], b.max[0]]) for (const z of [b.min[2], b.max[2]]) {
    // approximate world radial range from local-space corner? local box is axis aligned in world for many;
    // use inv matrix to map local corners to world
    const v = new THREE.Vector3(x, 0, z).applyMatrix4(b.inv.clone().invert());
    const r = Math.hypot(v.x, v.z);
    rmin = Math.min(rmin, r); rmax = Math.max(rmax, r);
  }
  return { name: b.name, rmin: +rmin.toFixed(1), rmax: +rmax.toFixed(1), ymin: +b.min[1].toFixed(1), ymax: +b.max[1].toFixed(1) };
}).sort((a, b) => a.rmin - b.rmin);


fs.writeFileSync(path.resolve(__dirname, '../audits/occluders.json'), JSON.stringify(occluders.map((b) => ({ name: b.name, inv: Array.from(b.inv.elements), min: b.min, max: b.max }))));
console.log('wrote occluders.json', occluders.length);
