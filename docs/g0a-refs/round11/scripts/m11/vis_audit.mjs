// m11 (R11) — lightning visibility / occlusion audit on the R10 megacity layout (CPU, no Chrome).
// Adapts .ultramath/smy30sq63/m3/scripts/visibility_occlusion.mjs (R10) to the R10 final camera
// poses (docs/g0a-refs/round10/audits/final_shots) + scans the *near-field* radii (100–900 m)
// where the v3 near CG bolt may be placed.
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
const OUT = path.resolve(__dirname, '../audits/visibility_audit.json');
const DEG = Math.PI / 180;
const SKYLINE_DROP = new Set(['sky_tower_00', 'sky_tower_01', 'sky_tower_02', 'sky_tower_04',
  'sky_tower_05', 'sky_tower_08', 'sky_tower_16', 'sky_tower_17']);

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
    if (!ok) continue;
    if (ok && tmin > 0.1 && tmin < maxDist - 2) return true;
  }
  return false;
}

// ── cameras: R10 final shots (6 photo + 2 chase) ─────────────────────────────
const FORWARD = { start: [-1, 0], hub: [0, 1], site_n: [0, -1], site_s: [0, 1], site_e: [1, 0], site_w: [-1, 0] };
const VIEWS = [
  { name: 'start', shot: 'r10_start', photo: true }, { name: 'hub', shot: 'r10_hub', photo: true },
  { name: 'site_n', shot: 'r10_site_n', photo: true }, { name: 'site_s', shot: 'r10_site_s', photo: true },
  { name: 'site_e', shot: 'r10_site_e', photo: true }, { name: 'site_w', shot: 'r10_site_w', photo: true },
  { name: 'chase_start', shot: 'r10_chase_start', photo: false },
  { name: 'chase_hub', shot: 'r10_chase_hub', photo: false },
];
const cameras = {};
for (const v of VIEWS) {
  const j = JSON.parse(fs.readFileSync(path.join(SHOTS, v.shot + '.json'), 'utf8'));
  const cam = j.info.camera, st = j.info.state;
  const pos = cam.pos;
  let fwd;
  if (v.photo) {
    const look = [st.pos[0], st.pos[1] - 0.459 + 1.3, st.pos[2]];
    fwd = new THREE.Vector3(look[0] - pos[0], look[1] - pos[1], look[2] - pos[2]).normalize();
  } else {
    const vf = FORWARD[v.name.replace('chase_', '')];
    const pitch = -11.667 * DEG;   // R10 chase rig (m3 report)
    fwd = new THREE.Vector3(vf[0] * Math.cos(pitch), Math.sin(pitch), vf[1] * Math.cos(pitch)).normalize();
  }
  const right = new THREE.Vector3().crossVectors(fwd, new THREE.Vector3(0, 1, 0)).normalize();
  const up = new THREE.Vector3().crossVectors(right, fwd).normalize();
  const vfov = cam.fov * DEG;
  const tanV = Math.tan(vfov / 2), tanH = tanV * 16 / 9;
  const pitch = Math.asin(fwd.y);
  cameras[v.name] = { pos, fwd, right, up, tanV, tanH, pitch, vfov, topElev: pitch + vfov / 2, az: Math.atan2(fwd.z, fwd.x) };
}
function inFrame(c, dx, dy, dz) {
  const z = dx * c.fwd.x + dy * c.fwd.y + dz * c.fwd.z;
  if (z <= 0.01) return false;
  const x = (dx * c.right.x + dy * c.right.y + dz * c.right.z) / z / c.tanH;
  const y = (dx * c.up.x + dy * c.up.y + dz * c.up.z) / z / c.tanV;
  return Math.abs(x) <= 1 && Math.abs(y) <= 1;
}
const dirFrom = (az, elev) => { const ce = Math.cos(elev); return [Math.cos(az) * ce, Math.sin(elev), Math.sin(az) * ce]; };

const AZ_SPREAD = 0.588;       // R10 photo 16:9 spread (0.72 of half-hFOV)
const GROUND_BOT = -11.5;      // ground -17 + 1.5..8.5 → mean -11.5
const TOP_MARGIN = 0.15;       // frame top + 6..12° → mean 9° = 0.157 rad
const R_LIST = [100, 120, 140, 160, 180, 200, 220, 240, 260, 290, 320, 360, 400, 440, 480, 520, 560, 600, 700, 800, 900];


const out = { occluders: occluders.length, occluderSummary: occSummary, radiusList: R_LIST, views: {} };
// sheet band visibility vs radius (R10 elevation-band formula: centre=pitch+0.36*vfov, half=0.105*vfov)
const SHEET_R_LIST = [150, 170, 190, 210, 230, 250, 270, 300, 340, 380, 420, 460, 520];
function sheetBand(c) {
  const vf = c.vfov;
  const topElev = c.pitch + vf * 0.5;
  const half = vf * 0.105;
  let cElev = c.pitch + vf * 0.36;
  if (cElev < 0.012 + half) cElev = 0.012 + half;
  let lo = cElev - half, hi = cElev + half;
  if (lo < 0.012) { lo = 0.012; hi = lo + half * 2; }
  const hiMax = topElev - vf * 0.03;
  if (hi > hiMax) hi = hiMax;
  if (hi - lo < vf * 0.10) { hi = lo + vf * 0.10; if (hi > hiMax) hi = hiMax; }
  return { lo, hi };
}
for (const v of VIEWS) {
  const c = cameras[v.name];
  const band = sheetBand(c);
  const sheetByR = {};
  for (const sr of SHEET_R_LIST) {
    let sum = 0, worst = 1;
    for (let bi = 0; bi < 21; bi++) {
      const b = c.az + ((bi / 20) * 2 - 1) * AZ_SPREAD;
      let inside = 0, total = 0;
      for (let ei = 0; ei < 11; ei++) {
        const e = band.lo + (ei / 10) * (band.hi - band.lo);
        for (let ai = 0; ai < 13; ai++) {
          const dAz = ((ai / 12) * 2 - 1) * 0.33;
          const [dx, dy, dz] = dirFrom(b + dAz, e);
          if (!inFrame(c, dx, dy, dz)) continue;
          total++;
          if (!occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, sr)) inside++;
        }
      }
      const f = total ? inside / total : 0;
      sum += f; worst = Math.min(worst, f);
    }
    sheetByR[sr] = { meanPct: +(sum / 21 * 100).toFixed(1), worstPct: +(worst * 100).toFixed(1) };
  }
  (out.views[v.name] ||= {}).sheet = { elevLoDeg: +(band.lo / DEG).toFixed(2), elevHiDeg: +(band.hi / DEG).toFixed(2), byR: sheetByR };
}

for (const v of VIEWS) {
  const c = cameras[v.name];
  const NB = 21;
  const byR = {};
  for (const rr of R_LIST) {
    let inFrameSamples = 0, totalSamples = 0, visAll = 0;
    let sumVisFrac = 0, minVisFrac = 1, clearAz = 0;
    let height = 0;
    const botElev = Math.atan((GROUND_BOT - c.pos[1]) / rr);
    const topElev = Math.min(c.topElev + TOP_MARGIN, 0.86);
    const topY = c.pos[1] + rr * Math.tan(topElev);
    height = topY - GROUND_BOT;
    for (let bi = 0; bi < NB; bi++) {
      const b = c.az + ((bi / (NB - 1)) * 2 - 1) * AZ_SPREAD;
      let vis = 0, inF = 0, tot = 0;
      for (let ei = 0; ei < 40; ei++) {
        const e = botElev + (ei / 39) * (topElev - botElev);
        const [dx, dy, dz] = dirFrom(b, e);
        tot++;
        if (inFrame(c, dx, dy, dz)) inF++;
        if (!occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, rr)) vis++;
      }
      const f = vis / tot;
      sumVisFrac += f; minVisFrac = Math.min(minVisFrac, f);
      if (f >= 0.7) clearAz++;
      totalSamples += tot; inFrameSamples += inF; visAll += vis;
    }
    byR[rr] = {
      meanVisPct: +(sumVisFrac / NB * 100).toFixed(1),
      minVisPct: +(minVisFrac * 100).toFixed(1),
      clearAzPct: +(clearAz / NB * 100).toFixed(1),
      inFramePct: +(inFrameSamples / totalSamples * 100).toFixed(1),
      visAllPct: +(visAll / totalSamples * 100).toFixed(1),
      boltHeightM: +height.toFixed(1),
      topY: +topY.toFixed(1),
    };
  }
  Object.assign(out.views[v.name] ||= {}, { pose: { pos: c.pos, pitchDeg: +(c.pitch / DEG).toFixed(2), vfovDeg: +(c.vfov / DEG).toFixed(2), topElevDeg: +(c.topElev / DEG).toFixed(2), azDeg: +(c.az / DEG).toFixed(1) }, byR });
}
fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log('occluders', occluders.length);
console.log('occluder summary (rmin<450):');
for (const o of occSummary) if (o.rmin < 460) console.log(' ', o.name.padEnd(26), 'r', String(o.rmin).padStart(6), '-', String(o.rmax).padStart(6), 'y', o.ymin, '-', o.ymax);
for (const v of Object.keys(out.views)) {
  console.log('\n' + v, JSON.stringify(out.views[v].pose));
  const row = [];
  for (const rr of R_LIST) {
    const b = out.views[v].byR[rr];
    row.push(`${rr}:${b.meanVisPct}/${b.clearAzPct}`);
  }
  console.log(' meanVis/clearAz by r ->', row.join(' '));
  const srow = [];
  for (const sr of SHEET_R_LIST) { const b = out.views[v].sheet.byR[sr]; srow.push(`${sr}:${b.meanPct}/${b.worstPct}`); }
  console.log(' sheet mean/worst by r ->', srow.join(' '));
}


// ── station masks + v3 aim study ────────────────────────────────────────────
const SMW = 320, SMH = 180;
const stationMasks = {};
for (const v of VIEWS.map((x) => x.name)) {
  const buf = fs.readFileSync(path.resolve(__dirname, `../audits/station_mask_${v}.pgm`));
  // P5 header: P5\n320 180\n255\n
  const text = buf.toString('latin1', 0, 64);
  const m = /P5\s+(\d+)\s+(\d+)\s+(\d+)\s/.exec(text);
  const off = m[0].length;
  stationMasks[v] = buf.subarray(off, off + SMW * SMH);
}
function stationBlocked(v, c, dx, dy, dz) {
  const mk = stationMasks[v];
  const z = dx * c.fwd.x + dy * c.fwd.y + dz * c.fwd.z;
  if (z <= 0.01) return false;
  const nx = (dx * c.right.x + dy * c.right.y + dz * c.right.z) / z / c.tanH;
  const ny = (dx * c.up.x + dy * c.up.y + dz * c.up.z) / z / c.tanV;
  if (nx < -1 || nx > 1 || ny < -1 || ny > 1) return false;
  const px = Math.min(SMW - 1, Math.max(0, Math.floor((nx * 0.5 + 0.5) * SMW)));
  const py = Math.min(SMH - 1, Math.max(0, Math.floor((1 - (ny * 0.5 + 0.5)) * SMH)));
  return mk[py * SMW + px] > 0;
}
function measureColumn(v, c, rr, bearing, botElev, topElev, useStation = true) {
  let vis = 0, inF = 0, tot = 0;
  for (let ei = 0; ei < 40; ei++) {
    const e = botElev + (ei / 39) * (topElev - botElev);
    const [dx, dy, dz] = dirFrom(bearing, e);
    tot++;
    const inFrameHit = inFrame(c, dx, dy, dz);
    if (!inFrameHit) continue;
    inF++;
    if (occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, rr)) continue;
    if (useStation && stationBlocked(v, c, dx, dy, dz)) continue;
    vis++;
  }
  return { visFrac: vis / tot, inFrameFrac: inF / tot, visOfInFrame: inF ? vis / inF : 0 };
}
function mulberry32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const study = { bearingScan: {}, scenarios: {} };
// (1) bearing scan at r=150 with station masks: visible fraction of the bolt column by offset (deg)
for (const v of VIEWS) {
  const c = cameras[v.name];
  const halfH = Math.atan(c.tanH);
  const topElev = Math.min(c.topElev + 0.05, 0.86);
  const botElev = Math.atan((GROUND_BOT - c.pos[1]) / 150);
  const row = {};
  for (let deg = -42; deg <= 42; deg += 3) {
    const b = c.az + deg * DEG;
    const mm = measureColumn(v.name, c, 150, b, botElev, topElev, true);
    row[deg] = +(mm.visFrac * 100).toFixed(1);
  }
  study.bearingScan[v.name] = { halfHfovDeg: +(halfH / DEG).toFixed(1), visPctByOffsetDeg: row };
}
// (2) strike-scenario simulation -------------------------------------------------
function simulate(name, views, place, nStrikes = 300, seed = 424242) {
  const rnd = mulberry32(seed);
  const per = {};
  for (const v of views) {
    const c = cameras[v.name];
    const halfH = Math.atan(c.tanH);
    let sumVis = 0, sumIn = 0, sumVisIn = 0, minVis = 1, good = 0;
    for (let i = 0; i < nStrikes; i++) {
      const p = place(c, rnd, halfH);
      const m = measureColumn(v.name, c, p.r, p.bearing, p.botElev, p.topElev, true);
      sumVis += m.visFrac; sumIn += m.inFrameFrac; sumVisIn += m.visOfInFrame;
      minVis = Math.min(minVis, m.visFrac);
      if (m.visOfInFrame >= 0.5) good++;
    }
    per[v.name] = {
      visPct: +(sumVis / nStrikes * 100).toFixed(1),
      inFramePct: +(sumIn / nStrikes * 100).toFixed(1),
      visOfInFramePct: +(sumVisIn / nStrikes * 100).toFixed(1),
      worstVisPct: +(minVis * 100).toFixed(1),
      goodColPct: +(good / nStrikes * 100).toFixed(1),
    };
  }
  return per;
}
const nearBot = (c, r, gy, rnd) => Math.atan(((gy + 1.5 + rnd() * 7) - c.pos[1]) / r);
// R10 near placement (as shipped): r=500+400u^3, bearing ±0.588 rad, top frameTop+0.10..0.20, ground -17
function placeR10(c, rnd) {
  const r = 500 + 400 * Math.pow(rnd(), 3);
  const bearing = c.az + (rnd() * 2 - 1) * 0.588;
  const topElev = Math.min(Math.max(c.topElev + 0.10 + rnd() * 0.10, 0.34), 0.86);
  const botElev = Math.atan(((-17 + 1.5 + rnd() * 7) - c.pos[1]) / r);
  return { r, bearing, botElev, topElev };
}
// v3 candidate: site-outward -> open-side bias; center -> central spread; r 130..230; top frameTop+0.03..0.07
function sideSign(c) {
  const fx = c.fwd.x, fz = c.fwd.z;
  const fl = Math.hypot(fx, fz) || 1;
  const rhx = -fz / fl, rhz = fx / fl;       // true horizontal right of the view
  const d = c.pos[0] * rhx + c.pos[2] * rhz;
  return d >= 0 ? -1 : 1;                    // open side = opposite the outpost station
}
function placeV3(c, rnd, halfH) {
  const rc = Math.hypot(c.pos[0], c.pos[2]);
  const out = rc > 1e-3 ? (c.pos[0] * c.fwd.x + c.pos[2] * c.fwd.z) / rc : 0;
  const siteish = rc > 100 && out > 0.5;
  let off;
  if (siteish) {
    off = sideSign(c) * (0.32 + 0.16 * rnd());   // 18..27 deg into the open side
  } else {
    off = (rnd() * 2 - 1) * 0.55 * halfH;
  }
  const r = 130 + 100 * rnd();
  const topElev = Math.min(c.topElev + 0.03 + rnd() * 0.04, 0.86);
  const botElev = Math.atan(((-20 + 0.0 + rnd() * 0.0) - c.pos[1]) / r);
  return { r, bearing: c.az + off, botElev, topElev };
}
function placeV3b(c, rnd, halfH) {
  // final v3 defaults: siteAz 26.2-27.3 deg, r 130+90u^2, top margin 1.15-2.3 deg, foot -20.5..-23
  const rc = Math.hypot(c.pos[0], c.pos[2]);
  const out = rc > 1e-3 ? (c.pos[0] * c.fwd.x + c.pos[2] * c.fwd.z) / rc : 0;
  const siteish = rc > 100 && out > 0.5;
  let off;
  if (siteish) {
    off = sideSign(c) * (0.457 + 0.035 * rnd());
  } else {
    off = (rnd() * 2 - 1) * 0.55 * halfH;
  }
  const u = rnd();
  const r = 130 + 90 * u * u;
  const topElev = Math.min(c.topElev + 0.020 + rnd() * 0.020, 0.86);
  const botElev = Math.atan((-20 - 0.5 - rnd() * 2.5 - c.pos[1]) / r);
  return { r, bearing: c.az + off, botElev, topElev };
}
// v3 simple (no station heuristic): central spread ±0.55 halfHfov, r 130..230
function placeV3central(c, rnd, halfH) {
  const r = 130 + 100 * rnd();
  const off = (rnd() * 2 - 1) * 0.55 * halfH;
  const topElev = Math.min(c.topElev + 0.03 + rnd() * 0.04, 0.86);
  const botElev = Math.atan((-20 - c.pos[1]) / r);
  return { r, bearing: c.az + off, botElev, topElev };
}
const allViews = VIEWS;
const centerViews = VIEWS.filter((v) => /^(start|hub|chase_)/.test(v.name));
const siteViews = VIEWS.filter((v) => /^site_/.test(v.name));
study.scenarios.r10 = simulate('r10', allViews, placeR10);
study.scenarios.v3central = simulate('v3central', allViews, placeV3central);
study.scenarios.v3open = simulate('v3open', allViews, placeV3);
study.scenarios.v3final = simulate('v3final', allViews, placeV3b);
fs.writeFileSync(path.resolve(__dirname, '../audits/aim_study.json'), JSON.stringify(study, null, 1));
console.log('\n=== bearing scan vis% at r=150 (+ = toward view right) ===');
for (const v of Object.keys(study.bearingScan)) console.log(v.padEnd(12), JSON.stringify(study.bearingScan[v].visPctByOffsetDeg));
for (const k of ['r10', 'v3central', 'v3open', 'v3final']) {
  console.log('\n=== scenario', k, '===');
  for (const v of Object.keys(study.scenarios[k])) {
    const q = study.scenarios[k][v];
    console.log(v.padEnd(12), 'vis', String(q.visPct).padStart(5), 'inFrame', String(q.inFramePct).padStart(5), 'visOfIn', String(q.visOfInFramePct).padStart(5), 'worst', String(q.worstVisPct).padStart(5), 'goodCol', String(q.goodColPct).padStart(5));
  }
}


// ── sheet scenarios (with stations) ─────────────────────────────────────────
function sheetBandOf(c) {
  const vf = c.vfov;
  const topElev = c.pitch + vf * 0.5;
  const half = vf * 0.105;
  let cElev = c.pitch + vf * 0.36;
  if (cElev < 0.012 + half) cElev = 0.012 + half;
  let lo = cElev - half, hi = cElev + half;
  if (lo < 0.012) { lo = 0.012; hi = lo + half * 2; }
  const hiMax = topElev - vf * 0.03;
  if (hi > hiMax) hi = hiMax;
  if (hi - lo < vf * 0.10) { hi = lo + vf * 0.10; if (hi > hiMax) hi = hiMax; }
  return { lo, hi };
}
function measureSheet(v, c, sr, bearing, azHalf, lo, hi) {
  let vis = 0, inF = 0, tot = 0, totAll = 0;
  for (let ei = 0; ei < 11; ei++) {
    const e = lo + (ei / 10) * (hi - lo);
    for (let ai = 0; ai < 13; ai++) {
      const az = bearing + ((ai / 12) * 2 - 1) * azHalf;
      const [dx, dy, dz] = dirFrom(az, e);
      totAll++;
      if (!inFrame(c, dx, dy, dz)) continue;
      inF++; tot++;
      if (occludedBefore(c.pos[0], c.pos[1], c.pos[2], dx, dy, dz, sr)) continue;
      if (stationBlocked(v, c, dx, dy, dz)) continue;
      vis++;
    }
  }
  return { visOfInFrame: tot ? vis / tot : 0, inFrameFrac: tot / totAll };
}
function simulateSheet(name, place, n = 60, seed = 777) {
  const rnd = mulberry32(seed);
  const per = {};
  for (const v of VIEWS) {
    const c = cameras[v.name];
    const band = sheetBandOf(c);
    let sumVisIn = 0, sumIn = 0, sumVisAll = 0, worst = 1;
    for (let i = 0; i < n; i++) {
      const p = place(c, rnd, band);
      const m = measureSheet(v.name, c, p.sr, p.bearing, p.azHalf, band.lo, band.hi);
      sumVisIn += m.visOfInFrame; sumIn += m.inFrameFrac; sumVisAll += m.visOfInFrame * m.inFrameFrac;
      worst = Math.min(worst, m.visOfInFrame);
    }
    per[v.name] = { visOfInFramePct: +(sumVisIn / n * 100).toFixed(1), inFramePct: +(sumIn / n * 100).toFixed(1),
      visAllPct: +(sumVisAll / n * 100).toFixed(1), worstPct: +(worst * 100).toFixed(1) };
  }
  return per;
}
function sheetR10(c, rnd) {
  const sr = 340 + 80 * rnd();
  const bearing = c.az + (rnd() * 2 - 1) * 0.588 + (rnd() * 2 - 1) * 0.05;
  const azHalf = 0.30 + 0.06 * rnd();
  return { sr, bearing, azHalf };
}
function sheetV3(c, rnd) {
  const rc = Math.hypot(c.pos[0], c.pos[2]);
  const out = rc > 1e-3 ? (c.pos[0] * c.fwd.x + c.pos[2] * c.fwd.z) / rc : 0;
  const siteish = rc > 100 && out > 0.5;
  const sr = 190 + 50 * rnd();            // 190..240 (in front of rimwall everywhere)
  let off;
  if (siteish) off = sideSign(c) * (0.36 + 0.10 * rnd());   // 20.6..26.4 deg open side
  else off = (rnd() * 2 - 1) * 0.30;
  return { sr, bearing: c.az + off, azHalf: 0.30 + 0.06 * rnd() };
}
function sheetV3center(c, rnd) {
  const sr = 190 + 50 * rnd();
  const bearing = c.az + (rnd() * 2 - 1) * 0.25;
  return { sr, bearing, azHalf: 0.30 + 0.06 * rnd() };
}
const sheetScen = {
  r10: simulateSheet('r10', sheetR10),
  v3: simulateSheet('v3', sheetV3),
  v3center: simulateSheet('v3center', sheetV3center),
};
fs.writeFileSync(path.resolve(__dirname, '../audits/sheet_study.json'), JSON.stringify(sheetScen, null, 1));
for (const k of Object.keys(sheetScen)) {
  console.log('\n=== sheet scenario', k, '===');
  for (const v of Object.keys(sheetScen[k])) {
    const q = sheetScen[k][v];
    console.log(v.padEnd(12), 'inFrame', String(q.inFramePct).padStart(5), 'visOfIn', String(q.visOfInFramePct).padStart(5), 'visAll', String(q.visAllPct).padStart(5), 'worst', String(q.worstPct).padStart(5));
  }
}
