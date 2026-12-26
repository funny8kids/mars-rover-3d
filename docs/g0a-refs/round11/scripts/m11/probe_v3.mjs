// m11 (R11) — v3 lightning probe: runs the real out/thunder_lightning.js against the R10
// photo/chase cameras, the real std-megacity OBB set and the rasterised outpost-station
// silhouettes; reports in-frame and unoccluded main-channel fractions (v3 vs R10 legacy).
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { fileURLToPath } from 'node:url';
import { computeRound8Layout, DEFAULT_PLAN, R7_OCCUPANCY } from '../../../../src/world/megacity.js';
import { createThunder } from '../out/thunder_lightning.js';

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
    if (ok && tmin > 0.1 && tmin < maxDist - 2) { globalThis.__lastBlock = b.name; return true; }
  }
  return false;
}


const FORWARD = { start: [-1, 0], hub: [0, 1], site_n: [0, -1], site_s: [0, 1], site_e: [1, 0], site_w: [-1, 0] };
const VIEW_DEFS = [
  { name: 'start', shot: 'r10_start', photo: true }, { name: 'hub', shot: 'r10_hub', photo: true },
  { name: 'site_n', shot: 'r10_site_n', photo: true }, { name: 'site_s', shot: 'r10_site_s', photo: true },
  { name: 'site_e', shot: 'r10_site_e', photo: true }, { name: 'site_w', shot: 'r10_site_w', photo: true },
  { name: 'chase_start', shot: 'r10_chase_start', photo: false, fov: 56 },
  { name: 'chase_hub', shot: 'r10_chase_hub', photo: false, fov: 56 },
];
const views = [];
for (const v of VIEW_DEFS) {
  const j = JSON.parse(fs.readFileSync(path.join(SHOTS, v.shot + '.json'), 'utf8'));
  const camData = j.info.camera, st = j.info.state;
  const cam = new THREE.PerspectiveCamera(camData.fov, 16 / 9, 0.4, 9000);
  cam.position.fromArray(camData.pos);
  if (v.photo) {
    cam.lookAt(st.pos[0], st.pos[1] - 0.459 + 1.3, st.pos[2]);
  } else {
    const fw = FORWARD[v.name.replace('chase_', '')];
    const p = -11.667 * DEG;
    cam.lookAt(cam.position.x + fw[0] * 100 * Math.cos(p), cam.position.y + 100 * Math.sin(p),
      cam.position.z + fw[1] * 100 * Math.cos(p));
  }
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  views.push({ ...v, cam, camPos: cam.position.clone() });
}
// station masks (320x180 P5)
const SMW = 320, SMH = 180;
const smasks = {};
for (const v of VIEW_DEFS) {
  const buf = fs.readFileSync(path.resolve(__dirname, `../audits/station_mask_${v.name}.pgm`));
  const m = /P5\s+(\d+)\s+(\d+)\s+(\d+)\s/.exec(buf.toString('latin1', 0, 64));
  smasks[v.name] = buf.subarray(m[0].length, m[0].length + SMW * SMH);
}
function stationBlockedRay(viewName, cam, dx, dy, dz) {
  const e = cam.matrixWorld.elements;
  const fx = -e[8], fy = -e[9], fz = -e[10];
  const rx = e[0], ry = e[1], rz = e[2];
  const ux = e[4], uy = e[5], uz = e[6];
  const z = dx * fx + dy * fy + dz * fz;
  if (z <= 0.01) return false;
  const p0 = cam.projectionMatrix.elements[0], p5 = cam.projectionMatrix.elements[5];
  // ndc x = (dir·right)/(dir·fwd) / (1/p0) = (dir·right)*p0/z
  const nx = (dx * rx + dy * ry + dz * rz) * p0 / z;
  const ny = (dx * ux + dy * uy + dz * uz) * p5 / z;
  if (nx < -1 || nx > 1 || ny < -1 || ny > 1) return false;
  const px = Math.min(SMW - 1, Math.max(0, Math.floor((nx * 0.5 + 0.5) * SMW)));
  const py = Math.min(SMH - 1, Math.max(0, Math.floor((1 - (ny * 0.5 + 0.5)) * SMH)));
  return smasks[viewName][py * SMW + px] > 0;
}
const _p = new THREE.Vector3();
function ndcInFrame(cam, x, y, z) {
  _p.set(x, y, z).project(cam);
  return _p.z < 1 && _p.x >= -1 && _p.x <= 1 && _p.y >= -1 && _p.y <= 1;
}
const ST = { nightF: 1, duskF: 0, stormF: 0, dayF: 0 };

function strikeStats(api, view) {
  const c = api.counts;
  const pos = api.group.children[0].geometry.attributes.position.array;
  let inF = 0, vis = 0, n = 0;
  const cx = view.camPos.x, cy = view.camPos.y, cz = view.camPos.z;
  for (let i = 0; i <= 32; i++) {
    const o = i * 6;
    const x = pos[o], y = pos[o + 1], z = pos[o + 2];
    if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(z)) continue;
    n++;
    if (!ndcInFrame(view.cam, x, y, z)) continue;
    inF++;
    const ddx = x - cx, ddy = y - cy, ddz = z - cz;
    const dl = Math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz) || 1;
    const nx = ddx / dl, ny = ddy / dl, nz = ddz / dl;
    if (occludedBefore(cx, cy, cz, nx, ny, nz, c.lastRadius)) continue;
    if (stationBlockedRay(view.name, view.cam, nx, ny, nz)) continue;
    vis++;
  }
  const denom = Math.max(1, n);
  return {
    r: c.lastRadius, inFrame: inF / denom, visTotal: vis / denom, visInFrame: inF ? vis / inF : 0,
    mainInFrameCount: c.nearMainInFrame, azOff: c.nearAzOffset, side: c.nearSiteSide,
    topElev: c.nearTopElev, botElev: c.nearBottomElev,
  };
}
function sheetStats(api, view) {
  const u = api.uniforms.sheet;
  const bearing = u.uBearing.value, azHalf = u.uAzHalf.value, lo = u.uElevLo.value, hi = u.uElevHi.value;
  const r = u.uRadius.value;
  let tot = 0, inF = 0, vis = 0;
  for (let j = 0; j < 9; j++) for (let i = 0; i < 13; i++) {
    const az = bearing + (i / 12 * 2 - 1) * azHalf;
    const el = lo + (j / 8) * (hi - lo);
    const ce = Math.cos(el);
    const dx = Math.cos(az) * ce, dy = Math.sin(el), dz = Math.sin(az) * ce;
    tot++;
    const x = view.camPos.x + dx * r, y = view.camPos.y + dy * r, z = view.camPos.z + dz * r;
    if (!ndcInFrame(view.cam, x, y, z)) continue;
    inF++;
    if (occludedBefore(view.camPos.x, view.camPos.y, view.camPos.z, dx, dy, dz, r)) continue;
    if (stationBlockedRay(view.name, view.cam, dx, dy, dz)) continue;
    vis++;
  }
  return { r, inFrame: inF / tot, visTotal: vis / tot, visInFrame: inF ? vis / inF : 0 };
}

const out = { views: {}, firstTrigger: {}, summary: {} };
const N_STRIKES = 120;
for (let vi = 0; vi < views.length; vi++) {
  const view = views[vi];
  for (const mode of ['v3', 'r10']) {
    const api = createThunder(new THREE.Scene(), mode === 'r10' ? { seed: 9000 + vi, auto: false, legacy: true } : { seed: 9000 + vi, auto: false });
    api.update(1 / 60, 0, view.cam, ST);
    const agg = { inFrameSum: 0, visTotalSum: 0, visInFrameSum: 0, worstVisInFrame: 1, good: 0,
      minR: 1e9, maxR: 0, sideUses: 0, azOffMin: 9, azOffMax: -9 };
    let sheetInSum = 0, sheetVisSum = 0, sheetVisInSum = 0;
    for (let s = 0; s < N_STRIKES; s++) {
      api.trigger(1, 'near');
      const m = strikeStats(api, view);
      agg.inFrameSum += m.inFrame; agg.visTotalSum += m.visTotal; agg.visInFrameSum += m.visInFrame;
      agg.worstVisInFrame = Math.min(agg.worstVisInFrame, m.visInFrame);
      if (m.visInFrame >= 0.5) agg.good++;
      agg.minR = Math.min(agg.minR, m.r); agg.maxR = Math.max(agg.maxR, m.r);
      if (m.side !== 0) agg.sideUses++;
      agg.azOffMin = Math.min(agg.azOffMin, m.azOff); agg.azOffMax = Math.max(agg.azOffMax, m.azOff);
      api.trigger(1, 'sheet');
      const sh = sheetStats(api, view);
      sheetInSum += sh.inFrame; sheetVisSum += sh.visTotal; sheetVisInSum += sh.visInFrame;
      api.update(1 / 60, (s + 1) / 60, view.cam, ST);
    }
    out.views[view.name] = out.views[view.name] || {};
    out.views[view.name][mode] = {
      near: {
        inFramePct: +(agg.inFrameSum / N_STRIKES * 100).toFixed(1),
        visOfTotalPct: +(agg.visTotalSum / N_STRIKES * 100).toFixed(1),
        visOfInFramePct: +(agg.visInFrameSum / N_STRIKES * 100).toFixed(1),
        worstVisInFramePct: +(agg.worstVisInFrame * 100).toFixed(1),
        goodStrikePct: +(agg.good / N_STRIKES * 100).toFixed(1),
        rRange: [+agg.minR.toFixed(1), +agg.maxR.toFixed(1)],
        sideUses: agg.sideUses,
        azOffDeg: [+(agg.azOffMin / DEG).toFixed(1), +(agg.azOffMax / DEG).toFixed(1)],
      },
      sheet: {
        inFramePct: +(sheetInSum / N_STRIKES * 100).toFixed(1),
        visOfTotalPct: +(sheetVisSum / N_STRIKES * 100).toFixed(1),
        visOfInFramePct: +(sheetVisInSum / N_STRIKES * 100).toFixed(1),
      },
    };
    api.dispose();
  }
  // default-seed first trigger (what shot10/shot11 --shot=bolt captures at age 12 ms)
  for (const mode of ['v3', 'r10']) {
    const api = createThunder(new THREE.Scene(), mode === 'r10' ? { legacy: true } : {});
    api.update(1 / 60, 0, view.cam, ST);
    api.trigger(1);
    api.update(1 / 60, 0.012, view.cam, ST);
    const m = strikeStats(api, view);
    const sh = sheetStats(api, view);
    out.firstTrigger[view.name] = out.firstTrigger[view.name] || {};
    out.firstTrigger[view.name][mode] = {
      r: +m.r.toFixed(1), azOffDeg: +(m.azOff / DEG).toFixed(1), side: m.side,
      topElevDeg: +(m.topElev / DEG).toFixed(1), botElevDeg: +(m.botElev / DEG).toFixed(1),
      inFramePct: +(m.inFrame * 100).toFixed(1), visOfInFramePct: +(m.visInFrame * 100).toFixed(1),
      visOfTotalPct: +(m.visTotal * 100).toFixed(1), mainInFrameCount: +(m.mainInFrameCount * 100).toFixed(1),
      sheetR: +sh.r.toFixed(1), sheetInFramePct: +(sh.inFrame * 100).toFixed(1),
      sheetVisOfInFramePct: +(sh.visInFrame * 100).toFixed(1),
      flash: +api.flash.toFixed(4), pulse: +api.counts.sheetPulse.toFixed(4),
      uHit: +api.uniforms.sheet.uHit.value.toFixed(4), uBoost: api.uniforms.bolt.uBoost.value,
      tris: api.counts.tris, activeDraws: api.counts.activeDraws,
    };
    api.dispose();
  }
}
// summary means
for (const mode of ['v3', 'r10']) {
  let inSum = 0, visInSum = 0, goodSum = 0, shIn = 0, shVisIn = 0, n = 0;
  for (const v of Object.keys(out.views)) {
    const q = out.views[v][mode];
    inSum += q.near.inFramePct; visInSum += q.near.visOfInFramePct; goodSum += q.near.goodStrikePct;
    shIn += q.sheet.inFramePct; shVisIn += q.sheet.visOfInFramePct; n++;
  }
  out.summary[mode] = {
    nearInFramePctMean: +(inSum / n).toFixed(1), nearVisOfInFramePctMean: +(visInSum / n).toFixed(1),
    nearGoodStrikePctMean: +(goodSum / n).toFixed(1),
    sheetInFramePctMean: +(shIn / n).toFixed(1), sheetVisOfInFramePctMean: +(shVisIn / n).toFixed(1),
  };
}
fs.writeFileSync(path.resolve(__dirname, '../audits/probe_v3.json'), JSON.stringify(out, null, 1));
for (const v of Object.keys(out.views)) {
  const a = out.views[v].v3, b = out.views[v].r10;
  console.log(v.padEnd(12), 'NEAR v3 inFrame', String(a.near.inFramePct).padStart(5), 'visOfIn', String(a.near.visOfInFramePct).padStart(5),
    'good', String(a.near.goodStrikePct).padStart(5), '| r10 visOfIn', String(b.near.visOfInFramePct).padStart(5),
    '|| SHEET v3 visOfIn', String(a.sheet.visOfInFramePct).padStart(5), 'r10', String(b.sheet.visOfInFramePct).padStart(5));
}
console.log('FIRST TRIGGER (default seed, age 12 ms):');
for (const v of Object.keys(out.firstTrigger)) {
  const a = out.firstTrigger[v].v3, b = out.firstTrigger[v].r10;
  console.log(v.padEnd(12), 'v3 r', a.r, 'az', a.azOffDeg, 'inFrame', a.inFramePct, 'visOfIn', a.visOfInFramePct,
    'flash', a.flash, 'pulse', a.pulse, 'hit', a.uHit, '| r10 r', b.r, 'inFrame', b.inFramePct, 'visOfIn', b.visOfInFramePct);
}
console.log('SUMMARY', JSON.stringify(out.summary));
