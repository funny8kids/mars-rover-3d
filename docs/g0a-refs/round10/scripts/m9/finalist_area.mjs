// finalist_area.mjs — visible screen area (1280×720 px²) + visible fraction for finalist
// low-altitude hologram surfaces against the exact R9 megacity z-buffers (640×360 depth raster).
import path from 'node:path';
import fs from 'node:fs';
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
function surfStats(genFn, nAz, nV, label) {
  const pts = [];
  for (let i = 0; i < nAz; i++) for (let j = 0; j < nV; j++) pts.push(genFn(i / nAz, nV === 1 ? 0 : j / (nV - 1)));
  const out = {};
  let sumPx = 0, sumIn = 0, minPx = 1e9;
  for (const v of views) for (const mode of ['photo', 'chase']) {
    const k = v + ':' + mode; const cam = cams[k]; const zb = zbufs[k];
    const set = new Set();
    let inF = 0;
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i]; const q = ndcOf(cam, p[0], p[1], p[2]);
      if (!q || q[0] < -1 || q[0] > 1 || q[1] < -1 || q[1] > 1) continue;
      inF++;
      const px = Math.min(W - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * W)));
      const py = Math.min(H - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * H)));
      if (q[2] <= zb[py * W + px] + 2.5e-4) {
        const sx = Math.min(SW - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * SW)));
        const sy = Math.min(SH - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * SH)));
        set.add(sy * SW + sx);
      }
    }
    // scale sampled-pixel count by sampling density vs 1px (samples per px ~ nAz/nAzPx)
    out[k] = { inFrame: +(100 * inF / pts.length).toFixed(1), px: set.size, pctFrame: +(100 * set.size / (SW * SH)).toFixed(2) };
    if (mode === 'photo') { sumPx += set.size; sumIn += 100 * inF / pts.length; minPx = Math.min(minPx, set.size); }
  }
  return { label, meanPhotoPx: Math.round(sumPx / 6), minPhotoPx: minPx, meanPhotoInFrame: +(sumIn / 6).toFixed(1), out };
}
const rings = [
  [900, 200, 60], [900, 180, 60], [950, 200, 60], [850, 180, 60], [1000, 220, 60],
  [900, 200, 40], [900, 200, 80], [950, 220, 80], [1000, 200, 80], [1050, 220, 80],
];
const bands = [
  [1000, 180, 340], [950, 180, 340], [1050, 180, 340], [900, 180, 340], [1000, 180, 360],
  [1050, 180, 360], [900, 180, 320], [950, 160, 340], [1100, 180, 360], [1000, 200, 360],
];
const report = { note: 'px = unique visible pixels at 1280×720 from dense surface sampling', rings: [], bands: [] };
const rows = [];
for (const [R, y, w] of rings) {
  const st = surfStats((u, v) => { const a = u * Math.PI * 2; const r = R - w / 2 + v * w; return [Math.cos(a) * r, y, Math.sin(a) * r]; }, 720, 10, `ring R${R} y${y} w${w}`);
  report.rings.push(st);
  rows.push([st.label, st.meanPhotoPx, st.minPhotoPx, st.meanPhotoInFrame, ...views.map(v => `${st.out[v + ':photo'].px}/${st.out[v + ':chase'].px}`)]);
}
for (const [R, y0, y1] of bands) {
  const st = surfStats((u, v) => { const a = u * Math.PI * 2; return [Math.cos(a) * R, y0 + v * (y1 - y0), Math.sin(a) * R]; }, 720, 14, `band R${R} y${y0}-${y1}`);
  report.bands.push(st);
  rows.push([st.label, st.meanPhotoPx, st.minPhotoPx, st.meanPhotoInFrame, ...views.map(v => `${st.out[v + ':photo'].px}/${st.out[v + ':chase'].px}`)]);
}
console.log('== visible px² at 1280×720 (photo/chase per view)');
for (const r of rows) console.log(r[0].padEnd(24), 'meanPhoto', String(r[1]).padStart(6), 'min', String(r[2]).padStart(5), 'inF%', String(r[3]).padStart(5), ' ', r.slice(4).join('  '));
fs.writeFileSync(path.join(OUT, 'audits', 'finalist_area.json'), JSON.stringify(report, null, 1));
