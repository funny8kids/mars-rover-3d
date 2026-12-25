// scan_candidates.mjs — fine scan of ring / curtain low-altitude hologram placements against the
// exact R9 megacity z-buffer silhouettes (12 cameras). Prints the best candidates by combined
// visibility score. Also estimates visible screen area (px² at 1280×720) for finalists.
import path from 'node:path';
import fs from 'node:fs';
import { buildWorldTris, rasterize, cameraFromPose, ndcOf } from './raster_lib.mjs';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 320, H = 180;
const { positions, indices, triCount } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const cams = {}; const zbufs = {};
for (const v of views) for (const mode of ['photo', 'chase']) {
  const k = v + ':' + mode;
  const cam = cameraFromPose(poses[v][mode], mode === 'photo' ? 55 : poses[v].chase.fov);
  cams[k] = cam; zbufs[k] = rasterize(cam, positions, indices, W, H);
}
function stats(pts) {
  let sumP = 0, sumC = 0, minV = 999; const per = [];
  for (const v of views) {
    let pv = 0, cv = 0;
    for (const mode of ['photo', 'chase']) {
      const k = v + ':' + mode; const cam = cams[k]; const zb = zbufs[k];
      let vis = 0, inF = 0;
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i]; const q = ndcOf(cam, p[0], p[1], p[2]);
        if (!q || q[0] < -1 || q[0] > 1 || q[1] < -1 || q[1] > 1) continue;
        inF++;
        const px = Math.min(W - 1, Math.max(0, Math.floor((q[0] * 0.5 + 0.5) * W)));
        const py = Math.min(H - 1, Math.max(0, Math.floor((0.5 - q[1] * 0.5) * H)));
        if (q[2] <= zb[py * W + px] + 2.5e-4) vis++;
      }
      const pct = 100 * vis / pts.length;
      if (mode === 'photo') pv = pct; else cv = pct;
      per.push(pct);
    }
    sumP += pv; sumC += cv; minV = Math.min(minV, pv, cv);
  }
  return { photo: sumP / 6, chase: sumC / 6, min: minV, per };
}
function ring(R, y, w = 24, n = 180) {
  const pts = [];
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; for (const dr of [-w / 2, 0, w / 2]) pts.push([Math.cos(a) * (R + dr), y, Math.sin(a) * (R + dr)]); }
  return pts;
}
function curtain(R, y0, y1, n = 180, rows = 6) {
  const pts = [];
  for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; for (let r = 0; r < rows; r++) pts.push([Math.cos(a) * R, y0 + (y1 - y0) * r / (rows - 1), Math.sin(a) * R]); }
  return pts;
}
const results = [];
for (let R = 650; R <= 1350; R += 50) for (let y = 160; y <= 300; y += 20) {
  const s = stats(ring(R, y));
  results.push({ kind: 'ring', R, y, score: s.photo + s.chase, ...s });
}
for (let R = 650; R <= 1550; R += 50) for (const [y0, y1] of [[100, 320], [140, 340], [160, 360], [180, 360], [80, 260], [120, 300]]) {
  const s = stats(curtain(R, y0, y1));
  results.push({ kind: 'curtain', R, y0, y1, score: s.photo + s.chase, ...s });
}
results.sort((a, b) => b.score - a.score);
console.log('tris', triCount);
console.log('== top 25 (score = photo% + chase%)');
for (const r of results.slice(0, 25)) {
  console.log((r.kind === 'ring' ? `ring R${r.R} y${r.y}` : `curtain R${r.R} y${r.y0}-${r.y1}`).padEnd(26), 'score', r.score.toFixed(1), 'photo', r.photo.toFixed(1), 'chase', r.chase.toFixed(1), 'min', r.min.toFixed(1), ' per-view', r.per.map(v => v.toFixed(1)).join(','));
}
console.log('== best ring per score band (must min>=1.5)');
const good = results.filter(r => r.min >= 1.5);
for (const r of good.slice(0, 15)) console.log((r.kind === 'ring' ? `ring R${r.R} y${r.y}` : `curtain R${r.R} y${r.y0}-${r.y1}`).padEnd(26), 'score', r.score.toFixed(1), 'photo', r.photo.toFixed(1), 'chase', r.chase.toFixed(1), 'min', r.min.toFixed(1), ' per', r.per.map(v => v.toFixed(1)).join(','));
fs.writeFileSync(path.join(OUT, 'audits', 'candidate_scan.json'), JSON.stringify(results.slice(0, 120), null, 1));
