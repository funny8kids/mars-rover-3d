// visibility_audit.mjs — Round 10 m9 deliverable audit: exact-z-buffer visibility of the two
// new low-altitude hologram bodies (as built by out/sky_holo.js v3) + the four R9 bodies from
// the six R9 photo views and six chase views against the real R9 megacity (std, 510,184 tris).
// Output: audits/visibility_r10.json (+ printed table).
import path from 'node:path';
import fs from 'node:fs';
import * as THREE from 'three';
import { buildWorldTris, rasterize, cameraFromPose, ndcOf } from './raster_lib.mjs';
import { createSkyHolo, SKY_HOLO_LOW_POSES, SKY_HOLO_POSES } from '../out/sky_holo.js';

const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 640, H = 360, SW = 1280, SH = 720;
const { positions, indices, triCount } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cams = {}; const zbufs = {};
for (const v of views) for (const mode of ['photo', 'chase']) {
  const k = v + ':' + mode;
  const cam = cameraFromPose(poses[v][mode], mode === 'photo' ? 55 : poses[v].chase.fov);
  cams[k] = cam; zbufs[k] = rasterize(cam, positions, indices, W, H);
}
// read the actual built geometry parameters so the audit tracks the module
const holo = createSkyHolo(null, { pixelRatio: 1, height: 720 });
const ringMesh = holo.group.children[4], bandMesh = holo.group.children[5];
ringMesh.geometry.computeBoundingBox();
const ringGeom = ringMesh.geometry.parameters;      // RingGeometry: innerRadius, outerRadius
const bandGeom = bandMesh.geometry.parameters;      // CylinderGeometry: radiusTop, height
const ringY = ringMesh.position.y, bandY = bandMesh.position.y;
holo.dispose();
const RING = { r0: ringGeom.innerRadius, r1: ringGeom.outerRadius, y: ringY };
const BAND = { r: bandGeom.radiusTop, y0: bandY - bandGeom.height / 2, y1: bandY + bandGeom.height / 2 };

// skyline stats per camera
const skyline = {};
for (const [k, cam] of Object.entries(cams)) {
  const zb = zbufs[k];
  const topRow = [];
  let skyTopHalf = 0, topHalf = 0, skyAll = 0;
  for (let x = 0; x < W; x++) {
    let r = H;
    for (let y = 0; y < H; y++) if (zb[y * W + x] < 1.0) { r = y; break; }
    topRow.push(r);
  }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const isSky = zb[y * W + x] >= 1.0;
    if (isSky) { skyAll++; if (y < H / 2) skyTopHalf++; }
    if (y < H / 2) topHalf++;
  }
  const sorted = topRow.slice().sort((a, b) => a - b);
  skyline[k] = {
    topRowP25: sorted[Math.floor(W * 0.25)], topRowMedian: sorted[Math.floor(W * 0.5)], topRowP75: sorted[Math.floor(W * 0.75)],
    colsSkyAtTopRow: topRow.filter(r => r === 0).length,
    skyPctAboveHorizon: +(100 * skyTopHalf / topHalf).toFixed(1),
    skyPctFrame: +(100 * skyAll / (W * H)).toFixed(1),
  };
}

function sampleSurface(kind, nAz = 2560, nV = 24) {
  const pts = [];
  if (kind === 'lowring') {
    for (let i = 0; i < nAz; i++) {
      const a = i / nAz * Math.PI * 2;
      for (let j = 0; j < nV; j++) {
        const r = RING.r0 + (RING.r1 - RING.r0) * j / (nV - 1);
        pts.push([Math.cos(a) * r, RING.y, Math.sin(a) * r, a]);
      }
    }
  } else if (kind === 'band') {
    for (let i = 0; i < nAz; i++) {
      const a = i / nAz * Math.PI * 2;
      for (let j = 0; j < nV; j++) pts.push([Math.cos(a) * BAND.r, BAND.y0 + (BAND.y1 - BAND.y0) * j / (nV - 1), Math.sin(a) * BAND.r, a]);
    }
  } else if (kind === 'halo') {
    for (let i = 0; i < 1440; i++) { const a = i / 1440 * Math.PI * 2; for (const dr of [0, 74]) { const r = 132 + dr; pts.push([-300 + Math.cos(a) * r, 1080, -700 + Math.sin(a) * r, a]); } }
  } else if (kind === 'sphere') {
    for (let i = 0; i < 90; i++) for (let j = 1; j < 9; j++) { const la = (j / 9 - 0.5) * Math.PI, lo = i / 90 * 2 * Math.PI; pts.push([80 + 130 * Math.cos(la) * Math.cos(lo), 560 + 130 * Math.sin(la), -330 + 130 * Math.cos(la) * Math.sin(lo), lo]); }
  } else if (kind === 'banner') {
    for (let i = 0; i < 16; i++) for (let j = 0; j < 16; j++) pts.push([-520 + (i / 15 - 0.5) * 150, 520 + (j / 15 - 0.5) * 380, 330, 0]);
  } else if (kind === 'rune') {
    for (let i = 0; i < 1440; i++) { const a = i / 1440 * Math.PI * 2; for (const dr of [0, 100]) { const r = 1 + dr; pts.push([170 + Math.cos(a) * r, 380, 520 + Math.sin(a) * r, a]); } }
  }
  return pts;
}

function auditBody(name, pts) {
  const per = {};
  let sumPxP = 0, sumPxC = 0, minPx = 1e9, sumVisP = 0, sumVisC = 0, minVis = 1e9;
  const visAzByView = {};
  for (const v of views) for (const mode of ['photo', 'chase']) {
    const k = v + ':' + mode; const cam = cams[k]; const zb = zbufs[k];
    const set = new Set();
    let inF = 0, vis = 0, sumRow = 0, elevMin = 1e9, elevMax = -1e9;
    const camp = cam.position;
    const f = new THREE.Vector3(); cam.getWorldDirection(f);
    const visAz = new Set();
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i]; const q = ndcOf(cam, p[0], p[1], p[2]);
      if (!q || q[0] < -1 || q[0] > 1 || q[1] < -1 || q[1] > 1) continue;
      inF++;
      const px = Math.min(W - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * W)));
      const py = Math.min(H - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * H)));
      if (q[2] <= zb[py * W + px] + 2.5e-4) {
        vis++;
        const sx = Math.min(SW - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * SW)));
        const sy = Math.min(SH - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * SH)));
        set.add(sy * SW + sx);
        sumRow += (0.5 - q[1] * 0.5) * 720;
        const dx = p[0] - camp.x, dy = p[1] - camp.y, dz = p[2] - camp.z;
        const el = Math.atan2(dy, Math.hypot(dx, dz)) * 180 / Math.PI;
        elevMin = Math.min(elevMin, el); elevMax = Math.max(elevMax, el);
        visAz.add(Math.floor((((p[3] + Math.PI) / (2 * Math.PI)) * 360) % 360));
      }
    }
    // longest contiguous visible azimuth run (deg, 1-deg bins)
    let longest = 0, run = 0;
    for (let a = 0; a < 720; a++) { if (visAz.has(a % 360)) { run++; longest = Math.max(longest, run); } else run = 0; }
    longest = Math.min(360, longest);
    per[k] = {
      inFramePct: +(100 * inF / pts.length).toFixed(1),
      visiblePct: +(100 * vis / pts.length).toFixed(1),
      visiblePctOfInFrame: inF ? +(100 * vis / inF).toFixed(1) : 0,
      visiblePx: set.size,
      pctFrame: +(100 * set.size / (SW * SH)).toFixed(3),
      meanRow: vis ? Math.round(sumRow / vis) : null,
      elevMinDeg: vis ? +elevMin.toFixed(2) : null,
      elevMaxDeg: vis ? +elevMax.toFixed(2) : null,
      longestVisibleArcDeg: longest,
    };
    if (mode === 'photo') { sumPxP += set.size; minPx = Math.min(minPx, set.size); sumVisP += per[k].visiblePct; }
    else { sumPxC += set.size; sumVisC += per[k].visiblePct; }
    if (mode === 'photo') minVis = Math.min(minVis, per[k].visiblePct);
  }
  const r = {
    body: name,
    meanPhotoPx: Math.round(sumPxP / 6), minPhotoPx: minPx,
    meanChasePx: Math.round(sumPxC / 6),
    meanVisiblePctPhoto: +(sumVisP / 6).toFixed(1),
    meanVisiblePctChase: +(sumVisC / 6).toFixed(1),
    minPhotoVisiblePct: +minVis.toFixed(1),
    per,
  };
  return r;
}

const report = {
  tool: 'visibility_audit.mjs',
  megacity: { quality: 'std', tris: triCount },
  resolution: [SW, SH], depthRaster: [W, H],
  cameras: Object.fromEntries(Object.entries(poses).flatMap(([v, c]) => [
    [v + ':photo', { pos: c.photo.pos, fov: c.photo.fov, pitchDeg: c.photo.pitchDeg, elevTopDeg: c.photo.elevTop }],
    [v + ':chase', { pos: c.chase.pos, fov: c.chase.fov, pitchDeg: c.chase.pitchDeg, elevTopDeg: c.chase.elevTop }],
  ])),
  lowBodies: {
    lowring: { anchor: SKY_HOLO_LOW_POSES[0], geom: RING },
    band: { anchor: SKY_HOLO_LOW_POSES[1], geom: BAND },
  },
  r9Bodies: SKY_HOLO_POSES,
  skyline,
  visibility: {},
};

const bodies = [
  ['lowring', sampleSurface('lowring')],
  ['band', sampleSurface('band')],
  ['existing_halo', sampleSurface('halo')],
  ['existing_sphere', sampleSurface('sphere')],
  ['existing_banner', sampleSurface('banner')],
  ['existing_rune', sampleSurface('rune')],
];
for (const [nm, pts] of bodies) report.visibility[nm] = auditBody(nm, pts);

fs.writeFileSync(path.join(OUT, 'audits', 'visibility_r10.json'), JSON.stringify(report, null, 1));

console.log('== skyline (320-col depth raster at 640×360 -> top rows scaled to 720p = ×2)');
for (const [k, s] of Object.entries(skyline)) {
  console.log(k.padEnd(13), 'topRowP25', s.topRowP25, 'med', s.topRowMedian, 'P75', s.topRowP75, ' sky>horizon%', s.skyPctAboveHorizon, ' skyFrame%', s.skyPctFrame);
}
console.log('\n== low-altitude bodies: visible px² @1280×720 (photo / chase) + visible %');
for (const nm of ['lowring', 'band', 'existing_halo', 'existing_sphere', 'existing_banner', 'existing_rune']) {
  const r = report.visibility[nm];
  console.log(r.body.padEnd(16), 'meanPhotoPx', String(r.meanPhotoPx).padStart(5), 'min', String(r.minPhotoPx).padStart(4), 'meanChasePx', String(r.meanChasePx).padStart(5), ' visP%', r.meanVisiblePctPhoto, '/', r.meanVisiblePctChase);
  for (const v of views) {
    const p = r.per[v + ':photo'], c = r.per[v + ':chase'];
    console.log('   ', v.padEnd(7), 'photo', `${p.visiblePx}px (${p.visiblePct}%, inF ${p.inFramePct}%, row ${p.meanRow}, el ${p.elevMinDeg}..${p.elevMaxDeg}, arc ${p.longestVisibleArcDeg}°)`.padEnd(70),
      'chase', `${c.visiblePx}px (${c.visiblePct}%, row ${c.meanRow})`);
  }
}
