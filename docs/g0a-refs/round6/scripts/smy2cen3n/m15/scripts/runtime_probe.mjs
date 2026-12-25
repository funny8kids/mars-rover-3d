// WP-R15: quantify DAWN-7 lander runtime placement from src/world/props.js + src/world/assets.js.
// Reads a GLB, emulates loadModel()/recentre() (assets.js), then the props.js placement:
//   const w = put('lander', yx, yz, 1.15, 0.6, 0.45);
//   w.rotation.z = 1.45; w.rotation.x = 0.25;
// with ZONES.storm.pos = [-60, 0]; reports world bbox and clearance vs heightAt / rendered terrain grid.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import fs from 'node:fs';
import path from 'node:path';
import { heightAt, installSurfaceGrid, surfaceAt, resetLots, claimLot } from '../../../../src/world/height.js';
import { groundCoord, groundIndex } from '../../../../src/world/outerTerrain.js';
import { TERRAIN, ZONES } from '../../../../src/config.js';

const repo = path.resolve(import.meta.dirname, '../../../..');
const glbPath = process.argv[2] || path.join(repo, '.scratch/latest/lander.glb');
const label = process.argv[3] || 'candidate';

function loadGLB(file) {
  const buf = fs.readFileSync(file);
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return new Promise((resolve, reject) => {
    new GLTFLoader().parse(ab, '', (gltf) => resolve(gltf.scene), reject);
  });
}

// --- assets.js loadModel(): alignLaunchFurniture (no-op for lander) + unstub + recentre ---
function recentre(root) {
  root.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(root);
  const dx = (b.min.x + b.max.x) / 2, dz = (b.min.z + b.max.z) / 2;
  const moved = { dx, dz, before: { min: b.min.toArray(), max: b.max.toArray() } };
  if (Math.abs(dx) < 1e-4 && Math.abs(dz) < 1e-4) { moved.applied = false; return moved; }
  for (const c of root.children) { c.position.x -= dx; c.position.z -= dz; }
  root.updateMatrixWorld(true);
  moved.applied = true;
  const b2 = new THREE.Box3().setFromObject(root);
  moved.after = { min: b2.min.toArray(), max: b2.max.toArray() };
  return moved;
}

const NO_RECENTRE = new Set(['sol_kite','sol_outposts','rim_rock', 'lox_stand', 'flag_cloth', 'sol_tower', 'starship_stack', 'sol_districts']);

const scene = await loadGLB(glbPath);
// GLTFLoader returns gltf.scenes[0] which is a Group named 'Scene'; models.lander in assets.js is gltf.scenes[0].
// In the lander GLB the scene contains root node 'lander' -> child 'lander_body'.
let moved = null;
if (!NO_RECENTRE.has('lander')) moved = recentre(scene);

// props.js placement
const [yx, yz] = ZONES.storm.pos;
resetLots(); // storm has no claimLot/grade; verify heightAt equality with raw after reset
const yGroundAnalytic = heightAt(yx, yz);
const w = scene.clone(true); // cloneModel(model) = model.clone()
w.scale.setScalar(1.15);
w.position.set(yx, yGroundAnalytic + 0.45, yz);
w.rotation.y = 0.6;
w.rotation.z = 1.45;
w.rotation.x = 0.25;
w.updateMatrixWorld(true);

const eulerOrder = w.rotation.order;
const bbox = new THREE.Box3().setFromObject(w);
console.log(`[${label}] glb=${glbPath}`);
console.log(`[${label}] recentre=${JSON.stringify(moved)}`);
console.log(`[${label}] rotation order=${eulerOrder} euler=${[w.rotation.x, w.rotation.y, w.rotation.z].map(v=>v.toFixed(4)).join(',')} scale=${w.scale.x} pos=${w.position.toArray().map(v=>v.toFixed(4)).join(',')}`);
console.log(`[${label}] heightAt(${yx},${yz})=${yGroundAnalytic.toFixed(5)} placeY=${w.position.y.toFixed(5)}`);
console.log(`[${label}] world bbox min=[${bbox.min.toArray().map(v=>v.toFixed(4))}] max=[${bbox.max.toArray().map(v=>v.toFixed(4))}] size=[${bbox.getSize(new THREE.Vector3()).toArray().map(v=>v.toFixed(4))}]`);

// build rendered terrain grid exactly as terrain.js survey(): nodes[i] = heightAt(groundCoord)
const { size, seg } = TERRAIN;
const W = seg + 1;
const nodes = new Float32Array(W * W);
for (let j = 0; j < W; j++) {
  const z = groundCoord(j);
  for (let i = 0; i < W; i++) nodes[j * W + i] = heightAt(groundCoord(i), z);
}
installSurfaceGrid(nodes, seg, size);

// collect world vertices of every mesh
const pts = [];
const meshes = [];
w.traverse((o) => {
  if (!o.isMesh) return;
  meshes.push(o);
  const pos = o.geometry.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld);
    pts.push([v.x, v.y, v.z, o.name]);
  }
});
console.log(`[${label}] meshes=${meshes.length} verts=${pts.length}`);

function minClearances(fn, name) {
  let minC = Infinity, maxC = -Infinity, minP = null, maxP = null;
  let below = 0, below2mm = 0, above = 0, nearTouch = 0;
  const hist = { lt_m050: 0, m050_m010: 0, m010_m002: 0, m002_to_0: 0, zero_to_p002: 0, p002_p010: 0, p010_p050: 0, gt_p050: 0 };
  const samples = [];
  for (const [x, y, z] of pts) {
    const g = fn(x, z);
    const c = y - g;
    if (c < minC) { minC = c; minP = [x, y, z, g]; }
    if (c > maxC) { maxC = c; maxP = [x, y, z, g]; }
    if (c < -0.002) below2mm++;
    if (c < 0) below++;
    if (c > 0.002) above++;
    if (Math.abs(c) <= 0.002) nearTouch++;
    if (c < -0.5) hist.lt_m050++; else if (c < -0.10) hist.m050_m010++; else if (c < -0.002) hist.m010_m002++;
    else if (c <= 0.002) hist.m002_to_0++;
    else if (c <= 0.01) hist['zero_to_p002']++; else if (c <= 0.05) hist.p002_p010++; else if (c <= 0.5) hist.p010_p050++; else hist.gt_p050++;
    samples.push({ x, y, z, g, c });
  }
  samples.sort((a, b) => a.c - b.c);
  const nearest = samples.slice(0, 12).map(s => ({ x: +s.x.toFixed(3), y: +s.y.toFixed(3), z: +s.z.toFixed(3), g: +s.g.toFixed(3), c: +s.c.toFixed(4) }));
  const aboveSample = samples.slice(-5).map(s => ({ x: +s.x.toFixed(3), y: +s.y.toFixed(3), z: +s.z.toFixed(3), g: +s.g.toFixed(3), c: +s.c.toFixed(4) }));
  console.log(`[${label}] ${name}: minClear=${minC.toFixed(4)} at [${minP.slice(0,3).map(v=>v.toFixed(3))}] ground=${minP[3].toFixed(3)}; maxClear=${maxC.toFixed(4)}; below=${below} below2mm=${below2mm} above=${above} nearTouch(<=2mm)=${nearTouch}`);
  console.log(`[${label}] ${name} hist=${JSON.stringify(hist)}`);
  console.log(`[${label}] ${name} lowest12=${JSON.stringify(nearest)}`);
  console.log(`[${label}] ${name} highest5=${JSON.stringify(aboveSample)}`);
  return { minC, maxC, below, above };
}

// relevant vertices: only those within the footprint on the hillside? use all for conservative min.
minClearances((x, z) => heightAt(x, z), 'analytic');
minClearances((x, z) => surfaceAt(x, z), 'rendered');

// terrain range under the lander footprint bbox
let gmin = Infinity, gmax = -Infinity;
for (let ix = 0; ix <= 40; ix++) for (let iz = 0; iz <= 40; iz++) {
  const x = bbox.min.x + (bbox.max.x - bbox.min.x) * ix / 40;
  const z = bbox.min.z + (bbox.max.z - bbox.min.z) * iz / 40;
  const h = surfaceAt(x, z);
  if (h < gmin) gmin = h; if (h > gmax) gmax = h;
}
console.log(`[${label}] footprint x=[${bbox.min.x.toFixed(2)},${bbox.max.x.toFixed(2)}] z=[${bbox.min.z.toFixed(2)},${bbox.max.z.toFixed(2)}] terrain(surface) y range=[${gmin.toFixed(3)},${gmax.toFixed(3)}]`);
