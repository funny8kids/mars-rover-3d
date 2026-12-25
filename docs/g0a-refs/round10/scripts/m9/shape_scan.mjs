// shape_scan.mjs — visible px² scan over low-altitude hologram shapes (ring / cone / band).
import path from 'node:path'; import fs from 'node:fs';
import { buildWorldTris, rasterize, cameraFromPose, ndcOf } from './raster_lib.mjs';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 640, H = 360, SW = 1280, SH = 720;
const { positions, indices } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cams = {}; const zbufs = {};
for (const v of views) for (const mode of ['photo', 'chase']) {
  const k = v + ':' + mode;
  const cam = cameraFromPose(poses[v][mode], mode === 'photo' ? 55 : poses[v].chase.fov);
  cams[k] = cam; zbufs[k] = rasterize(cam, positions, indices, W, H);
}
function evalShape(pts) {
  let sumP = 0, minP = 1e9, sumC = 0; const per = [];
  for (const v of views) {
    for (const mode of ['photo', 'chase']) {
      const k = v + ':' + mode; const cam = cams[k]; const zb = zbufs[k];
      const set = new Set();
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i]; const q = ndcOf(cam, p[0], p[1], p[2]);
        if (!q || q[0] < -1 || q[0] > 1 || q[1] < -1 || q[1] > 1) continue;
        const px = Math.min(W - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * W)));
        const py = Math.min(H - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * H)));
        if (q[2] <= zb[py * W + px] + 2.5e-4) {
          const sx = Math.min(SW - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * SW)));
          const sy = Math.min(SH - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * SH)));
          set.add(sy * SW + sx);
        }
      }
      per.push(set.size);
      if (mode === 'photo') { sumP += set.size; minP = Math.min(minP, set.size); }
      else sumC += set.size;
    }
  }
  return { photo: Math.round(sumP / 6), minPhoto: minP, chase: Math.round(sumC / 6), per };
}
function genRing(R, y, w, nAz = 480, nV = 10) {
  const pts = [];
  for (let i = 0; i < nAz; i++) { const a = i / nAz * Math.PI * 2; for (let j = 0; j < nV; j++) { const r = R - w / 2 + w * j / (nV - 1); pts.push([Math.cos(a) * r, y, Math.sin(a) * r]); } }
  return pts;
}
function genCone(R1, y1, R2, y2, nAz = 480, nV = 12) {
  const pts = [];
  for (let i = 0; i < nAz; i++) { const a = i / nAz * Math.PI * 2; for (let j = 0; j < nV; j++) { const f = j / (nV - 1); const r = R1 + (R2 - R1) * f; const y = y1 + (y2 - y1) * f; pts.push([Math.cos(a) * r, y, Math.sin(a) * r]); } }
  return pts;
}
function genBand(R, y0, y1, nAz = 480, nV = 14) {
  const pts = [];
  for (let i = 0; i < nAz; i++) { const a = i / nAz * Math.PI * 2; for (let j = 0; j < nV; j++) pts.push([Math.cos(a) * R, y0 + (y1 - y0) * j / (nV - 1), Math.sin(a) * R]); }
  return pts;
}
const rows = [];
for (const R of [750, 800, 850, 900, 950, 1000]) for (const y of [180, 200, 220]) for (const w of [60, 120, 180]) {
  const s = evalShape(genRing(R, y, w)); rows.push([`ring R${R} y${y} w${w}`, s]);
}
for (const [R1, y1, R2, y2] of [[750, 180, 1000, 320], [800, 180, 1050, 340], [750, 200, 1050, 350], [850, 180, 1100, 360], [800, 180, 950, 280], [700, 180, 1000, 360], [900, 180, 1150, 360], [800, 220, 1050, 360]]) {
  const s = evalShape(genCone(R1, y1, R2, y2)); rows.push([`cone R${R1}y${y1}->R${R2}y${y2}`, s]);
}
for (const R of [850, 950, 1050, 1150, 1250, 1350]) for (const [y0, y1] of [[180, 340], [180, 360], [200, 360]]) {
  const s = evalShape(genBand(R, y0, y1)); rows.push([`band R${R} y${y0}-${y1}`, s]);
}
rows.sort((a, b) => (b[1].photo + b[1].chase) - (a[1].photo + a[1].chase));
for (const [label, s] of rows.slice(0, 40)) {
  console.log(label.padEnd(28), 'photo', String(s.photo).padStart(5), 'minP', String(s.minPhoto).padStart(4), 'chase', String(s.chase).padStart(5), ' per', s.per.map(x => String(x).padStart(4)).join(''));
}
fs.writeFileSync(path.join(OUT, 'audits', 'shape_scan.json'), JSON.stringify(rows.slice(0, 80).map(([l, s]) => ({ label: l, ...s })), null, 1));
