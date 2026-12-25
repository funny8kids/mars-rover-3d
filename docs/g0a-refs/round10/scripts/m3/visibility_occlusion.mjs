// m3 — Round 10 lightning visibility / occlusion analysis (CPU, no Chrome).
//
// Answers, on the real R9 megacity layout + the six R9 photo-camera poses:
//   • why the R9 far bolt (r 900–1500, y 250–900) was cropped above the frame;
//   • whether the v2 sheet band (elev Lo..Hi, ±17–21°, r 520–900) and near bolt
//     (r 500–900, ground→top) land in frame and how much of them the real
//     skyline volumes occlude.
//
// Occluder model: every placed structure volume of the std megacity tier
// (monuments, 5 megablocks, 4 kept rimwall chords, skyring spans/piers, the
// landmark giants spire / arcologies / gate / refinery, and the 14 kept
// skyline towers + dome / monolith / antenna) turned into a world AABB from
// its GLB node-local bbox and its layout placement (T·Ry·S). AABBs are
// slightly conservative for rotated footprints. Base clutter inside r<150 m
// and the moving airships are not modelled (noted in the report).
//
// Usage: node .ultramath/smy30sq63/m3/scripts/visibility_occlusion.mjs > audits/visibility_occlusion.json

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
const SHOTS = path.join(ROOT, 'docs/g0a-refs/round9/audits/final_shots');

const DEG = Math.PI / 180;
const SKYLINE_DROP = new Set(['sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04',
  'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17']);

// ── GLB bbox helpers ────────────────────────────────────────────────────────
const loader = new GLTFLoader();
async function loadGlb(name) {
  const buf = fs.readFileSync(path.join(ASSETS, name));
  const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  return loader.parseAsync(ab, '');
}
function bboxOfGeometryList(meshList, rootNode) {
  const inv = new THREE.Matrix4().copy(rootNode.matrixWorld).invert();
  const m = new THREE.Matrix4();
  const v = new THREE.Vector3();
  const box = new THREE.Box3();
  for (const o of meshList) {
    m.multiplyMatrices(inv, o.matrixWorld);
    const pos = o.geometry.getAttribute('position');
    const step = Math.max(1, Math.floor(pos.count / 20000));
    for (let i = 0; i < pos.count; i += step) {
      v.fromBufferAttribute(pos, i).applyMatrix4(m);
      box.expandByPoint(v);
    }
  }
  return box;
}
// Returns { local: {nodeName -> Box3 in node-local coords}, world: {nodeName -> Box3 in GLB world coords} }
async function glbBoxes(name) {
  const gltf = await loadGlb(name);
  gltf.scene.updateMatrixWorld(true);
  const local = {}, world = {};
  const top = gltf.scene.children.filter((c) => c.isObject3D);
  for (const node of top) {
    const meshes = [];
    node.traverse((o) => { if (o.isMesh) meshes.push(o); });
    if (!meshes.length) continue;
    local[node.name] = bboxOfGeometryList(meshes, node);
    const wb = new THREE.Box3();
    for (const o of meshes) wb.union(new THREE.Box3().setFromObject(o));
    world[node.name] = wb;
  }
  return { local, world };
}

// ── occluder list (oriented boxes: world→local matrix + local box) ──────────
const occluders = [];   // { name, inv: Matrix4, min:[x,y,z], max:[x,y,z] }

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

const layout = computeRound8Layout(DEFAULT_PLAN);   // std-tier filter applied below

const pyramid = await glbBoxes('mega_pyramid.glb');
const stadium = await glbBoxes('mega_stadium.glb');
const arch = await glbBoxes('mega_arch.glb');
const holotower = await glbBoxes('mega_holotower.glb');
const megablocks = await glbBoxes('mega_megablocks.glb');
const rimwall = await glbBoxes('mega_rimwall.glb');
const skyring = await glbBoxes('mega_skyring.glb');

// 1. monuments (4)
for (const [key, glb, nodeName] of [['pyramid', pyramid, 'pyramid_assembly'], ['stadium', stadium, 'stadium_assembly'],
  ['arch', arch, 'arch_assembly'], ['holotower', holotower, 'holotower_assembly']]) {
  const rec = layout.monuments[key];
  if (!rec) continue;
  addAabbFromLocal(key, glb.local[nodeName], rec);
}
// 2. megablocks: std maxCount 5 → first five placed
for (const rec of layout.megablocks.slice(0, 5)) {
  const letter = rec.node.replace('megablock_', '');
  addAabbFromLocal(rec.name, megablocks.local[rec.node], rec);
}
// 3. rimwall: std skip [3,5,9] by chord index
for (const rec of layout.rimwall) {
  if ([3, 5, 9].includes(rec.index)) continue;
  addAabbFromLocal(rec.name, rimwall.local[rec.node], rec);
}
// 4. skyring: std pierIndices [0,4,8] (spans all kept)
for (const rec of layout.skyring) {
  if (rec.part === 'pier' && ![0, 4, 8].includes(rec.index)) continue;
  addAabbFromLocal(rec.name, skyring.local[rec.node], rec);
}
// 5. landmark giants (whole-GLB assets placed by plan.landmarks)
const giantGlbs = {};
for (const spec of DEFAULT_PLAN.landmarks) {
  if (spec.asset === 'mega_skyline') continue;
  const file = spec.asset + '.glb';
  if (!giantGlbs[file]) giantGlbs[file] = await glbBoxes(file);
  const gb = giantGlbs[file];
  // placement ry: same rule as megacity.js (faceCentre / ryFrom)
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
    if (Math.max(sz.x, sz.z) < 14) continue;         // skip tether / climber needles
    addObb(spec.name + ':' + nodeName, wb, m);
  }
}
// 6. skyline towers kept in std: R7 list minus SKYLINE_DROP, even index only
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
// 7. dome / monolith / antenna (re-seated by SKYLINE_MOVE → R7 occupancy positions)
addWorldBox('sky_landmark_dome', [253, -780], 178, 178, -35, 167);
addWorldBox('sky_landmark_monolith', [459, -680], 55.5, 55.5, -45, 428);
addWorldBox('sky_landmark_antenna', [-410, 710], 54, 52, -45, 422);

// ── ray vs oriented box (slab in box-local space) ───────────────────────────
const _ro = new THREE.Vector3();
const _rd = new THREE.Vector3();
function occludedBefore(ox, oy, oz, dx, dy, dz, maxDist) {
  _ro.set(ox, oy, oz);
  _rd.set(dx, dy, dz);
  for (let i = 0; i < occluders.length; i++) {
    const b = occluders[i];
    const e = b.inv.elements;
    const lx = e[0] * _ro.x + e[4] * _ro.y + e[8] * _ro.z + e[12];
    const ly = e[1] * _ro.x + e[5] * _ro.y + e[9] * _ro.z + e[13];
    const lz = e[2] * _ro.x + e[6] * _ro.y + e[10] * _ro.z + e[14];
    const ddx = e[0] * dx + e[4] * dy + e[8] * dz;
    const ddy = e[1] * dx + e[5] * dy + e[9] * dz;
    const ddz = e[2] * dx + e[6] * dy + e[10] * dz;
    let tmin = 0, tmax = 1e9, ok = true;
    if (Math.abs(ddx) < 1e-12) { if (lx < b.min[0] || lx > b.max[0]) ok = false; }
    else { let t1 = (b.min[0] - lx) / ddx, t2 = (b.max[0] - lx) / ddx; if (t1 > t2) { const t = t1; t1 = t2; t2 = t; } tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) ok = false; }
    if (!ok) continue;
    if (Math.abs(ddy) < 1e-12) { if (ly < b.min[1] || ly > b.max[1]) ok = false; }
    else { let t1 = (b.min[1] - ly) / ddy, t2 = (b.max[1] - ly) / ddy; if (t1 > t2) { const t = t1; t1 = t2; t2 = t; } tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) ok = false; }
    if (!ok) continue;
    if (Math.abs(ddz) < 1e-12) { if (lz < b.min[2] || lz > b.max[2]) ok = false; }
    else { let t1 = (b.min[2] - lz) / ddz, t2 = (b.max[2] - lz) / ddz; if (t1 > t2) { const t = t1; t1 = t2; t2 = t; } tmin = Math.max(tmin, t1); tmax = Math.min(tmax, t2); if (tmin > tmax) ok = false; }
    if (ok && tmin > 0.1 && tmin < maxDist - 2) return true;
  }
  return false;
}

function occluded(ox, oy, oz, dx, dy, dz) { return occludedBefore(ox, oy, oz, dx, dy, dz, 1e9); }

// ── camera poses from the R9 final shots ────────────────────────────────────
const VIEWS = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cameras = {};
for (const v of VIEWS) {
  const j = JSON.parse(fs.readFileSync(path.join(SHOTS, `final_${v}.json`), 'utf8'));
  const cam = j.info.camera, rov = j.info.rover;
  const pos = cam.pos;
  // updatePhotoCam looks at (phys.x, phys.y + 1.3, phys.z); state.pos[1] = phys.y and t.y = phys.y - 0.459
  const look = [rov.pos[0], rov.pos[1] - 0.459 + 1.3, rov.pos[2]];
  const fwd = new THREE.Vector3(look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]).normalize();
  const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, fwd).normalize();
  const vfov = cam.fov * DEG;
  const tanV = Math.tan(vfov / 2);
  const tanH = tanV * 16 / 9;
  const pitch = Math.asin(fwd.y);
  cameras[v] = { pos, fwd, right, up, tanV, tanH, pitch, topElev: pitch + vfov / 2 };
}

// angular-visibility helpers ------------------------------------------------
function inFrame(c, dx, dy, dz) {
  const z = dx * c.fwd.x + dy * c.fwd.y + dz * c.fwd.z;
  if (z <= 0.01) return false;
  const x = (dx * c.right.x + dy * c.right.y + dz * c.right.z) / z / c.tanH;
  const y = (dx * c.up.x + dy * c.up.y + dz * c.up.z) / z / c.tanV;
  return Math.abs(x) <= 1 && Math.abs(y) <= 1;
}
function dirFrom(c, azAbs, elev) {
  const ce = Math.cos(elev);
  return [Math.cos(azAbs) * ce, Math.sin(elev), Math.sin(azAbs) * ce];
}
const viewAz = (c) => Math.atan2(c.fwd.z, c.fwd.x);

// camera-independent strike geometry (must match thunder_lightning.js v2)
const AZ_SPREAD = 0.588;        // photo 16:9 55.05°: atan((1/p0)*0.72)
const SHEET_AZ_HALF = 0.33;     // mean of 0.30..0.36
const NEAR_R = 700;             // mid near band
const GROUND_Y = -17;
const NEAR_BOT = -13;           // mean bottom (-17 + 1.5 + 3.5)
const NEAR_TOP_ELEV = 0.2974 + 0.15;  // frame top + 6–12° mean

const out = { occluders: occluders.length, cameras: {}, views: {}, note:
  'occludedBefore(..., R): a sample on the lightning surface at horizontal distance R is hidden only if a real ' +
  'skyline volume is hit closer than R (the lightning material is additive, depthWrite off, depthTest on, ' +
  'renderOrder 18/20 > storm wall 4, so it draws in front of farther geometry and over the dust wall). ' +
  '"openSky" = unoccluded with no distance limit (sky gaps).' };
const SR_LIST = [340, 360, 380, 400, 420, 460, 520, 600, 700, 880];
const R_LIST = [500, 520, 540, 560, 600, 650, 700, 780, 860, 900];
for (const v of VIEWS) {
  const c = cameras[v];
  const vz = viewAz(c);
  const topDeg = c.topElev / DEG;
  const vfov = 55.05 * DEG;
  const halfH = vfov * 0.105;
  const cElev = c.pitch + vfov * 0.36;
  const lo = cElev - halfH, hi = Math.min(cElev + halfH, c.topElev - vfov * 0.03);
  const NB = 21;
  // --- (A) sheet: visible fraction of the in-frame band, by sheet radius ---
  const sheetByR = {};
  for (const sr of SR_LIST) {
    let sum = 0, worst = 1;
    for (let bi = 0; bi < NB; bi++) {
      const b = vz + ((bi / (NB - 1)) * 2 - 1) * AZ_SPREAD;
      let inside = 0, total = 0;
      for (let ei = 0; ei < 11; ei++) {
        const e = lo + (ei / 10) * (hi - lo);
        for (let ai = 0; ai < 13; ai++) {
          const dAz = ((ai / 12) * 2 - 1) * SHEET_AZ_HALF;
          const [dx, dy, dz] = dirFrom(c, b + dAz, e);
          if (!inFrame(c, dx, dy, dz)) continue;
          total++;
          if (!occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, sr)) inside++;
        }
      }
      const f = total ? inside / total : 0;
      sum += f; worst = Math.min(worst, f);
    }
    sheetByR[sr] = { meanPct: +(sum / NB * 100).toFixed(1), worstPct: +(worst * 100).toFixed(1) };
  }
  // open-sky-only reference
  let skySum = 0;
  for (let bi = 0; bi < NB; bi++) {
    const b = vz + ((bi / (NB - 1)) * 2 - 1) * AZ_SPREAD;
    let inside = 0, total = 0;
    for (let ei = 0; ei < 11; ei++) {
      const e = lo + (ei / 10) * (hi - lo);
      for (let ai = 0; ai < 13; ai++) {
        const dAz = ((ai / 12) * 2 - 1) * SHEET_AZ_HALF;
        const [dx, dy, dz] = dirFrom(c, b + dAz, e);
        if (!inFrame(c, dx, dy, dz)) continue;
        total++;
        if (!occluded(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz)) inside++;
      }
    }
    skySum += total ? inside / total : 0;
  }
  // --- (B) near bolt: visible corridor fraction 0.8°..frameTop by bolt radius ---
  const nearByR = {};
  for (const rr of R_LIST) {
    let sum = 0, clearAz = 0;
    for (let bi = 0; bi < NB; bi++) {
      const b = vz + ((bi / (NB - 1)) * 2 - 1) * AZ_SPREAD;
      let vis = 0, total = 0;
      for (let ei = 0; ei < 40; ei++) {
        const e = (0.8 + (ei / 39) * (topDeg - 0.8)) * DEG;
        const [dx, dy, dz] = dirFrom(c, b, e);
        total++;
        if (!occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, rr)) vis++;
      }
      const f = vis / total;
      sum += f;
      if (f >= 0.7) clearAz++;
    }
    nearByR[rr] = { meanPct: +(sum / NB * 100).toFixed(1), clearAzPct: +(clearAz / NB * 100).toFixed(1) };
  }
  // --- (C) R9 far bolt: in-frame part is elev 9.4°..frameTop at r 900–1500 ---
  const farByR = {};
  for (const rr of [1000, 1200, 1460]) {
    let sum = 0, clearAz = 0;
    for (let bi = 0; bi < NB; bi++) {
      const b = vz + ((bi / (NB - 1)) * 2 - 1) * AZ_SPREAD;
      let vis = 0, total = 0;
      for (let ei = 0; ei < 24; ei++) {
        const e = (9.4 + (ei / 23) * (topDeg - 9.4)) * DEG;
        const [dx, dy, dz] = dirFrom(c, b, e);
        total++;
        if (!occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, rr)) vis++;
      }
      const f = vis / total;
      sum += f;
      if (f >= 0.7) clearAz++;
    }
    farByR[rr] = { meanPct: +(sum / NB * 100).toFixed(1), clearAzPct: +(clearAz / NB * 100).toFixed(1) };
  }
  out.views[v] = {
    camera: { pos: c.pos.map((x) => +x.toFixed(2)), topElevDeg: +topDeg.toFixed(2) },
    sheet: {
      elevLoDeg: +(lo / DEG).toFixed(2), elevHiDeg: +(hi / DEG).toFixed(2),
      byRadius: sheetByR, openSkyOnlyPct: +(skySum / NB * 100).toFixed(1),
    },
    nearBolt: { byRadius: nearByR },
    farBolt: { byRadius: farByR },
  };
}

// geometry check of the camera-derived frame angles vs module defaults
out.cameras = Object.fromEntries(VIEWS.map((v) => [v, {
  pitchDeg: +(cameras[v].pitch / DEG).toFixed(2), topDeg: +(cameras[v].topElev / DEG).toFixed(2),
}]));

// ── summary: expected visibility under the module's actual distributions ────
{
  const views = VIEWS;
  const interp = (obj, r) => {
    const keys = Object.keys(obj).map(Number).sort((a, b) => a - b);
    if (r <= keys[0]) return obj[String(keys[0])].meanPct;
    if (r >= keys[keys.length - 1]) return obj[String(keys[keys.length - 1])].meanPct;
    for (let i = 0; i < keys.length - 1; i++) {
      if (r >= keys[i] && r <= keys[i + 1]) {
        const t = (r - keys[i]) / (keys[i + 1] - keys[i]);
        return obj[String(keys[i])].meanPct * (1 - t) + obj[String(keys[i + 1])].meanPct * t;
      }
    }
    return 0;
  };
  const N = 4000;
  const perView = {};
  for (const v of views) {
    let sSum = 0, nSum = 0, fSum = 0;
    for (let i = 0; i < N; i++) {
      const u = (i + 0.5) / N;
      sSum += interp(out.views[v].sheet.byRadius, 340 + 80 * u);           // sheet 340–420 uniform
      nSum += interp(out.views[v].nearBolt.byRadius, 500 + 400 * u * u * u); // near 500–900, u³
      fSum += interp(out.views[v].farBolt.byRadius, 900 + 600 * u);        // far 900–1500 uniform
    }
    perView[v] = { sheetPct: +(sSum / N).toFixed(1), nearBoltPct: +(nSum / N).toFixed(1), farBoltPct: +(fSum / N).toFixed(1) };
  }
  const avg = (k) => +(views.reduce((a, v) => a + perView[v][k], 0) / views.length).toFixed(1);
  out.summary = {
    note: 'expected share of in-frame samples unoccluded by nearer skyline volumes (additive draw over farther geometry)',
    perView,
    meanAcross6: { sheetPct: avg('sheetPct'), nearBoltPct: avg('nearBoltPct'), farBoltPct: avg('farBoltPct') },
  };
}

console.log(JSON.stringify(out, null, 1));

// ── predicted silhouette mask per view (64×36 cells: 1 = occluded sky ray) ──
const maskOut = {};
for (const v of VIEWS) {
  const c = cameras[v];
  const cells = [];
  for (let gy = 0; gy < 36; gy++) {
    for (let gx = 0; gx < 64; gx++) {
      const ndcX = ((gx + 0.5) / 64) * 2 - 1;
      const ndcY = 1 - ((gy + 0.5) / 36) * 2;
      const dx = c.fwd.x + c.right.x * ndcX * c.tanH + c.up.x * ndcY * c.tanV;
      const dy = c.fwd.y + c.right.y * ndcX * c.tanH + c.up.y * ndcY * c.tanV;
      const dz = c.fwd.z + c.right.z * ndcX * c.tanH + c.up.z * ndcY * c.tanV;
      const l = Math.hypot(dx, dy, dz);
      cells.push(occluded(c.pos[0], c.pos[1], c.pos[2], dx / l, dy / l, dz / l) ? 1 : 0);
    }
  }
  maskOut[v] = cells;
}
fs.writeFileSync(path.join(__dirname, '../audits/occlusion_masks.json'), JSON.stringify(maskOut));
