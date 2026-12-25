// skyline_vis.mjs — exact z-buffer visibility of candidate low-altitude hologram bodies from
// the six R9 photo views + six chase views (real megacity std geometry, 320×180 depth buffers).
// Usage: node scripts/skyline_vis.mjs [out.json]
import path from 'node:path';
import fs from 'node:fs';
import { buildWorldTris, rasterize, cameraFromPose, ndcOf } from './raster_lib.mjs';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 320, H = 180;
const { positions, indices, triCount } = await buildWorldTris('std');
console.error('tris', triCount);
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cams = {};
const zbufs = {};
const t0 = Date.now();
for (const v of views) {
  for (const mode of ['photo', 'chase']) {
    const k = v + ':' + mode;
    const cam = cameraFromPose(poses[v][mode], mode === 'photo' ? 55 : poses[v].chase.fov);
    cams[k] = cam;
    zbufs[k] = rasterize(cam, positions, indices, W, H);
  }
}
console.error('raster 12 cams in', Date.now() - t0, 'ms');
// skyline top elevation per column (in NDC pixels)
const skyTop = {};
for (const k of Object.keys(cams)) {
  const cam = cams[k]; const zb = zbufs[k];
  const cols = [];
  for (let x = 0; x < W; x++) {
    let topRow = H;
    for (let y = 0; y < H; y++) { if (zb[y * W + x] < 1.0) { topRow = y; break; } }
    cols.push(topRow); // smaller row = higher
  }
  const rows = cols.slice().sort((a, b) => a - b);
  skyTop[k] = { topRowP25: rows[Math.floor(W * 0.25)], topRowMedian: rows[Math.floor(W * 0.5)], topRowP75: rows[Math.floor(W * 0.75)], minTopRow: rows[0], cov: rows.filter(r => r < H).length + '/' + W };
}
function visStats(points) {
  const res = {};
  for (const [k, cam] of Object.entries(cams)) {
    const zb = zbufs[k];
    let inF = 0, vis = 0, sumRow = 0;
    for (let i = 0; i < points.length; i++) {
      const p = points[i];
      const q = ndcOf(cam, p[0], p[1], p[2]);
      if (!q) continue;
      if (q[0] < -1 || q[0] > 1 || q[1] < -1 || q[1] > 1) continue;
      inF++;
      const px = Math.min(W - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * W)));
      const py = Math.min(H - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * H)));
      // unoccluded if point z <= zbuf + eps (eps covers 1px depth granularity; NDC z is ~1/z)
      if (q[2] <= zb[py * W + px] + 2.5e-4) { vis++; sumRow += (0.5 - q[1] * 0.5) * 720; }
    }
    res[k] = { inFrame: +(100 * inF / points.length).toFixed(1), visible: +(100 * vis / points.length).toFixed(1), row: vis ? Math.round(sumRow / vis) : null };
  }
  return res;
}
function ringPoints(R, y, width = 24, n = 240, cx = 0, cz = 0) {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    for (const dr of [-width / 2, 0, width / 2]) pts.push([cx + Math.cos(a) * (R + dr), y, cz + Math.sin(a) * (R + dr)]);
  }
  return pts;
}
function curtainPoints(R, y0, y1, n = 240, rows = 8) {
  const pts = [];
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    for (let r = 0; r < rows; r++) pts.push([Math.cos(a) * R, y0 + (y1 - y0) * r / (rows - 1), Math.sin(a) * R]);
  }
  return pts;
}
const cands = {};
const ex = {
  halo: ringPoints(206, 1080, 148, 120, -300, -700),
  sphere: (() => { const p = []; for (let i = 0; i < 90; i++) for (let j = 1; j < 9; j++) { const la = (j / 9 - 0.5) * Math.PI; const lo = i / 90 * 2 * Math.PI; p.push([80 + 130 * Math.cos(la) * Math.cos(lo), 560 + 130 * Math.sin(la), -330 + 130 * Math.cos(la) * Math.sin(lo)]); } return p; })(),
  banner: (() => { const p = []; for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) p.push([-520 + (i / 11 - 0.5) * 150, 520 + (j / 11 - 0.5) * 380, 330]); return p; })(),
  rune: ringPoints(50, 380, 100, 120, 170, 520),
};
for (const [k, pts] of Object.entries(ex)) cands['EXISTING_' + k] = pts;
for (const R of [600, 700, 800, 900, 1000, 1100, 1200, 1350, 1500, 1700, 2000]) {
  for (const y of [180, 220, 260, 300, 360]) cands[`ring_R${R}_y${y}`] = ringPoints(R, y);
}
for (const R of [800, 950, 1100, 1250, 1400, 1600, 1900]) {
  for (const [y0, y1] of [[60, 240], [100, 320], [140, 360], [180, 360]]) cands[`curtain_R${R}_y${y0}-${y1}`] = curtainPoints(R, y0, y1);
}
const report = { tris: triCount, skylineTopRow: skyTop, candidates: {} };
const summary = [];
for (const [name, pts] of Object.entries(cands)) {
  const st = visStats(pts);
  const keys = Object.keys(st);
  const mean = keys.reduce((a, k) => a + st[k].visible, 0) / keys.length;
  const meanPhoto = views.reduce((a, v) => a + st[v + ':photo'].visible, 0) / 6;
  const meanChase = views.reduce((a, v) => a + st[v + ':chase'].visible, 0) / 6;
  report.candidates[name] = { meanVisible: +mean.toFixed(1), meanPhoto: +meanPhoto.toFixed(1), meanChase: +meanChase.toFixed(1), views: st };
  summary.push([name, +mean.toFixed(1), +meanPhoto.toFixed(1), +meanChase.toFixed(1), ...views.map(v => `${st[v + ':photo'].visible}/${st[v + ':chase'].visible}`)]);
}
console.log('== skyline top row (px of 180; smaller=higher) per camera');
for (const [k, s] of Object.entries(skyTop)) console.log(k.padEnd(14), 'cov', s.cov, 'p25', s.topRowP25, 'med', s.topRowMedian, 'p75', s.topRowP75);
console.log('== candidates: mean | photo | chase | photo/chase vis% per view');
summary.sort((a, b) => b[1] - a[1]);
for (const r of summary) console.log(r[0].padEnd(28), String(r[1]).padStart(5), String(r[2]).padStart(5), String(r[3]).padStart(5), ' ', r.slice(4).join('  '));
const outFile = process.argv[2] || path.join(OUT, 'audits', 'skyline_vis.json');
fs.writeFileSync(outFile, JSON.stringify(report, null, 1));
console.log('wrote', outFile);
