import path from 'node:path'; import fs from 'node:fs';
import { buildWorldTris, rasterize, cameraFromPose, ndcOf } from './raster_lib.mjs';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 640, H = 360, SW = 1280, SH = 720;
const { positions, indices } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cams = {}; const zbufs = {};
for (const v of views) for (const mode of ['photo', 'chase']) {
  const k = v + ':' + mode; const cam = cameraFromPose(poses[v][mode], mode === 'photo' ? 55 : poses[v].chase.fov);
  cams[k] = cam; zbufs[k] = rasterize(cam, positions, indices, W, H);
}
function evalShape(pts) {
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
    if (mode === 'photo') { sumP += set.size; minP = Math.min(minP, set.size); } else sumC += set.size;
  }
  return { photo: Math.round(sumP / 6), minPhoto: minP, chase: Math.round(sumC / 6), per };
}
const NA = 2560, NV = 26;
function genBand(R, y0, y1) { const pts = []; for (let i = 0; i < NA; i++) { const a = i / NA * Math.PI * 2; for (let j = 0; j < NV; j++) pts.push([Math.cos(a) * R, y0 + (y1 - y0) * j / (NV - 1), Math.sin(a) * R]); } return pts; }
const rows = [];
for (const R of [1300, 1400, 1500, 1600, 1800]) for (const [y0, y1] of [[200, 360], [220, 360], [180, 360]]) {
  const s = evalShape(genBand(R, y0, y1)); rows.push([`band R${R} y${y0}-${y1}`, s]);
}
rows.sort((a, b) => (b[1].photo + b[1].chase) - (a[1].photo + a[1].chase));
for (const [l, s] of rows) console.log(l.padEnd(24), 'photo', String(s.photo).padStart(5), 'minP', String(s.minPhoto).padStart(4), 'chase', String(s.chase).padStart(5), ' per', s.per.map(x => String(x).padStart(4)).join(''));
fs.writeFileSync(path.join(OUT, 'audits', 'band_scan.json'), JSON.stringify(rows.map(([l, s]) => ({ label: l, ...s })), null, 1));
