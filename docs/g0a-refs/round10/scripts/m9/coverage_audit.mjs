// coverage_audit.mjs — exact 1280×720 pixel coverage of the two v3 low-altitude bodies from the
// 12 R9 photo/chase cameras (real megacity std depth raster, 1 ray per screen pixel).
// Writes audits/coverage_r10.json and merges into audits/visibility_r10.json.
import path from 'node:path'; import fs from 'node:fs';
import * as THREE from 'three';
import { buildWorldTris, rasterize } from './raster_lib.mjs';
import { createSkyHolo } from '../out/sky_holo.js';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 1280, H = 720;
const { positions, indices } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const views = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
const holo = createSkyHolo(null, { pixelRatio: 1, height: 720 });
const rg = holo.group.children[4].geometry.parameters;
const bg = holo.group.children[5].geometry.parameters;
const RING = { r0: rg.innerRadius, r1: rg.outerRadius, y: holo.group.children[4].position.y };
const BAND = { r: bg.radiusTop, y0: holo.group.children[5].position.y - bg.height / 2, y1: holo.group.children[5].position.y + bg.height / 2 };
holo.dispose();
function basis(quat) {
  const q = new THREE.Quaternion().fromArray(quat);
  const m = new THREE.Matrix4().makeRotationFromQuaternion(q).elements;
  return { right: [m[0], m[1], m[2]], up: [m[4], m[5], m[6]], fwd: [-m[8], -m[9], -m[10]] };
}
const out = { resolution: [W, H], note: 'exact 1-ray-per-pixel coverage; visible = unoccluded by megacity std geometry', views: {} };
for (const v of views) for (const mode of ['photo', 'chase']) {
  const rec = poses[v][mode];
  const fov = mode === 'photo' ? 55 : rec.fov;
  const cam = new THREE.PerspectiveCamera(fov, W / H, 0.4, 9000);
  cam.position.fromArray(rec.pos); cam.quaternion.fromArray(rec.quat);
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  const zb = rasterize(cam, positions, indices, W, H);
  const { right, up, fwd } = basis(rec.quat);
  const pos = rec.pos;
  const tanV = Math.tan(fov * Math.PI / 360), tanH = tanV * W / H;
  const pm = cam.projectionMatrix.elements;
  const e10 = pm[10], e14 = pm[14];
  const fwdArr = fwd;
  let ringHit = 0, ringVis = 0, bandHit = 0, bandVis = 0;
  let ringRowMin = H, ringRowMax = -1, bandRowMin = H, bandRowMax = -1;
  let ringColMin = W, ringColMax = -1, bandColMin = W, bandColMax = -1;
  for (let py = 0; py < H; py++) {
    const ny = (1 - (py + 0.5) / H * 2) * tanV;
    for (let px = 0; px < W; px++) {
      const nx = ((px + 0.5) / W * 2 - 1) * tanH;
      let dx = fwdArr[0] + nx * right[0] + ny * up[0];
      let dy = fwdArr[1] + nx * right[1] + ny * up[1];
      let dz = fwdArr[2] + nx * right[2] + ny * up[2];
      const il = 1 / Math.sqrt(dx * dx + dy * dy + dz * dz); dx *= il; dy *= il; dz *= il;
      const z = zb[py * W + px];
      // ring plane y = RING.y
      if (dy > 1e-5) {
        const t = (RING.y - pos[1]) / dy;
        if (t > 0) {
          const hx = pos[0] + t * dx, hz = pos[2] + t * dz;
          const rr = Math.hypot(hx, hz);
          if (rr >= RING.r0 && rr <= RING.r1) {
            ringHit++;
            const zc = -((hx - pos[0]) * fwdArr[0] + (RING.y - pos[1]) * fwdArr[1] + (hz - pos[2]) * fwdArr[2]);
            const zn = (e10 * zc + e14) / -zc;
            if (zn <= z + 2.5e-4) { ringVis++; if (py < ringRowMin) ringRowMin = py; if (py > ringRowMax) ringRowMax = py; if (px < ringColMin) ringColMin = px; if (px > ringColMax) ringColMax = px; }
          }
        }
      }
      // band cylinder r = BAND.r
      const A = dx * dx + dz * dz;
      if (A > 1e-12) {
        const B = 2 * (pos[0] * dx + pos[2] * dz);
        const C = pos[0] * pos[0] + pos[2] * pos[2] - BAND.r * BAND.r;
        const disc = B * B - 4 * A * C;
        if (disc > 0) {
          const sq = Math.sqrt(disc);
          let t = (-B - sq) / (2 * A); if (t <= 0) t = (-B + sq) / (2 * A);
          if (t > 0) {
            const hy = pos[1] + t * dy;
            if (hy >= BAND.y0 && hy <= BAND.y1) {
              const hx = pos[0] + t * dx, hz = pos[2] + t * dz;
              bandHit++;
              const zc = -((hx - pos[0]) * fwdArr[0] + (hy - pos[1]) * fwdArr[1] + (hz - pos[2]) * fwdArr[2]);
              const zn = (e10 * zc + e14) / -zc;
              if (zn <= z + 2.5e-4) { bandVis++; if (py < bandRowMin) bandRowMin = py; if (py > bandRowMax) bandRowMax = py; if (px < bandColMin) bandColMin = px; if (px > bandColMax) bandColMax = px; }
            }
          }
        }
      }
    }
  }
  out.views[v + ':' + mode] = {
    ringHit, ringVis, ringVisPctOfFrame: +(100 * ringVis / (W * H)).toFixed(2), ringVisPctOfHit: ringHit ? +(100 * ringVis / ringHit).toFixed(1) : 0,
    ringRows: ringVis ? [ringRowMin, ringRowMax] : null, ringCols: ringVis ? [ringColMin, ringColMax] : null,
    bandHit, bandVis, bandVisPctOfFrame: +(100 * bandVis / (W * H)).toFixed(2), bandVisPctOfHit: bandHit ? +(100 * bandVis / bandHit).toFixed(1) : 0,
    bandRows: bandVis ? [bandRowMin, bandRowMax] : null, bandCols: bandVis ? [bandColMin, bandColMax] : null,
    totalVis: ringVis + bandVis, totalVisPctOfFrame: +(100 * (ringVis + bandVis) / (W * H)).toFixed(2),
  };
}
const pv = views.map(v => out.views[v + ':photo']);
const cv = views.map(v => out.views[v + ':chase']);
out.summary = {
  ring: { photoMeanPx: Math.round(pv.reduce((a, s) => a + s.ringVis, 0) / 6), photoMinPx: Math.min(...pv.map(s => s.ringVis)), chaseMeanPx: Math.round(cv.reduce((a, s) => a + s.ringVis, 0) / 6) },
  band: { photoMeanPx: Math.round(pv.reduce((a, s) => a + s.bandVis, 0) / 6), photoMinPx: Math.min(...pv.map(s => s.bandVis)), chaseMeanPx: Math.round(cv.reduce((a, s) => a + s.bandVis, 0) / 6) },
  total: { photoMeanPx: Math.round(pv.reduce((a, s) => a + s.totalVis, 0) / 6), photoMinPx: Math.min(...pv.map(s => s.totalVis)), photoMeanPctOfFrame: +(pv.reduce((a, s) => a + s.totalVisPctOfFrame, 0) / 6).toFixed(2), chaseMeanPx: Math.round(cv.reduce((a, s) => a + s.totalVis, 0) / 6) },
};
fs.writeFileSync(path.join(OUT, 'audits', 'coverage_r10.json'), JSON.stringify(out, null, 1));
const visFile = path.join(OUT, 'audits', 'visibility_r10.json');
if (fs.existsSync(visFile)) {
  const vis = JSON.parse(fs.readFileSync(visFile, 'utf8'));
  vis.exactCoverage = out;
  fs.writeFileSync(visFile, JSON.stringify(vis, null, 1));
}
console.log('== exact visible pixels @1280×720 (photo | chase)');
for (const v of views) {
  const a = out.views[v + ':photo'], b = out.views[v + ':chase'];
  console.log(v.padEnd(7), 'ring', String(a.ringVis).padStart(6), '/', String(b.ringVis).padStart(6), ' band', String(a.bandVis).padStart(6), '/', String(b.bandVis).padStart(6),
    ' total', String(a.totalVis).padStart(6), `(${a.totalVisPctOfFrame}%)`, '/', String(b.totalVis).padStart(6),
    ' rows', a.ringRows ? `${a.ringRows[0]}-${a.ringRows[1]}` : '-', a.bandRows ? `${a.bandRows[0]}-${a.bandRows[1]}` : '-');
}
console.log('summary', JSON.stringify(out.summary));
