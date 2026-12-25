// finalist_dense.mjs — dense-sample visible-area measurement (1280×720 px², ≈1-sample-per-px).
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
function evalShape(pts, denomAz) {
  let sumP = 0, minP = 1e9, sumC = 0; const per = [];
  for (const v of views) for (const mode of ['photo', 'chase']) {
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
  return { photo: Math.round(sumP / 6), minPhoto: minP, chase: Math.round(sumC / 6), per };
}
const NA = 2560, NV = 24;
function genRing(R, y, w) { const pts = []; for (let i = 0; i < NA; i++) { const a = i / NA * Math.PI * 2; for (let j = 0; j < NV; j++) { const r = R - w / 2 + w * j / (NV - 1); pts.push([Math.cos(a) * r, y, Math.sin(a) * r]); } } return pts; }
function genCone(R1, y1, R2, y2) { const pts = []; for (let i = 0; i < NA; i++) { const a = i / NA * Math.PI * 2; for (let j = 0; j < NV; j++) { const f = j / (NV - 1); const r = R1 + (R2 - R1) * f, y = y1 + (y2 - y1) * f; pts.push([Math.cos(a) * r, y, Math.sin(a) * r]); } } return pts; }
function genBand(R, y0, y1) { const pts = []; for (let i = 0; i < NA; i++) { const a = i / NA * Math.PI * 2; for (let j = 0; j < NV; j++) pts.push([Math.cos(a) * R, y0 + (y1 - y0) * j / (NV - 1), Math.sin(a) * R]); } return pts; }
const shapes = [
  ['ring R900 y180 w120', genRing(900, 180, 120)],
  ['ring R900 y190 w120', genRing(900, 190, 120)],
  ['ring R900 y200 w120', genRing(900, 200, 120)],
  ['ring R950 y200 w120', genRing(950, 200, 120)],
  ['ring R900 y180 w160', genRing(900, 180, 160)],
  ['ring R860 y180 w100', genRing(860, 180, 100)],
  ['ring R950 y210 w120', genRing(950, 210, 120)],
  ['ring R900 y200 w60', genRing(900, 200, 60)],
  ['ring R1000 y210 w120', genRing(1000, 210, 120)],
  ['cone 900y180->1050y300', genCone(900, 180, 1050, 300)],
  ['cone 900y180->1000y360', genCone(900, 180, 1000, 360)],
  ['cone 850y200->1100y360', genCone(850, 200, 1100, 360)],
  ['cone 800y180->1000y320', genCone(800, 180, 1000, 320)],
  ['band R1150 y180-340', genBand(1150, 180, 340)],
  ['band R1150 y180-360', genBand(1150, 180, 360)],
  ['band R1250 y180-360', genBand(1250, 180, 360)],
  ['band R1050 y180-360', genBand(1050, 180, 360)],
  ['band R1350 y200-360', genBand(1350, 200, 360)],
  ['band R1100 y180-360', genBand(1100, 180, 360)],
];
const rows = [];
for (const [label, pts] of shapes) {
  const s = evalShape(pts);
  rows.push([label, s]);
  console.log(label.padEnd(26), 'photo', String(s.photo).padStart(5), 'minP', String(s.minPhoto).padStart(4), 'chase', String(s.chase).padStart(5), ' per', s.per.map(x => String(x).padStart(4)).join(''));
}
fs.writeFileSync(path.join(OUT, 'audits', 'finalist_dense.json'), JSON.stringify(rows.map(([l, s]) => ({ label: l, ...s })), null, 1));
