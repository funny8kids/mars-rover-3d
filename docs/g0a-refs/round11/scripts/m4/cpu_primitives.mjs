#!/usr/bin/env node
// scripts/cpu_primitives.mjs — evaluate the fireworks vertex shader on CPU over the real buffers
// and emit screen-space primitives (streak capsules + core discs) for a (programme, showT, view)
// set.  Feeds scripts/render_previews.py (CPU additive preview over the R10 base10 captures).
// Usage: node scripts/cpu_primitives.mjs [--out ../audits/cpu_preview.json]
import * as THREE from 'three';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const REPO = path.join(ROOT, '..', '..', '..');
const argv = process.argv.slice(2);
const oi = argv.indexOf('--out');
const outFile = oi >= 0 ? argv[oi + 1] : path.join(ROOT, 'audits', 'cpu_preview.json');
mkdirSync(path.dirname(outFile), { recursive: true });

const { createFireworks, FIREWORKS_PROGRAMS } = await import(pathToFileURL(path.join(HERE, '..', 'out', 'fireworks.js')).href);
const POSE = path.join(REPO, '.ultramath', 'smy30sq63', 'm13', 'previews');
const W = 1280, H = 720;

const views = {};
for (const v of ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']) {
  const j = JSON.parse(readFileSync(path.join(POSE, `base10_${v}.json`), 'utf8'));
  const c = j.info.camera, rv = j.info.rover;
  const cam = new THREE.PerspectiveCamera(c.fov, W / H, 0.4, 9000);
  cam.position.set(c.pos[0], c.pos[1], c.pos[2]);
  cam.lookAt(rv.pos[0], rv.pos[1] - 0.46 + 1.3, rv.pos[2]);
  cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
  views[v] = cam;
}

const fw = createFireworks(null, { pixelRatio: 1 });
const g = fw.group.children[0].geometry;
const A = {};
for (const k of Object.keys(g.attributes)) A[k] = g.attributes[k];
const IDX = g.index.array;

const _h = new THREE.Vector3(), _t = new THREE.Vector3(), _v = new THREE.Vector3(), _p = new THREE.Vector3();
function fwPos(o, dir, speed, drag, g0, t, out) {
  const k = Math.max(drag, 0.02), e = Math.exp(-k * t);
  const a = (1 - e) / k, b = (t - a) / k;
  out.set(o[0] + dir[0] * speed * a, o[1] + dir[1] * speed * a - g0 * b, o[2] + dir[2] * speed * a);
  return out;
}
function viewZ(cam, p) { return p.clone().applyMatrix4(cam.matrixWorldInverse).z; }
function toPx(cam, p, out) {
  _v.copy(p).project(cam);
  out[0] = (_v.x * 0.5 + 0.5) * W;
  out[1] = (1 - (_v.y * 0.5 + 0.5)) * H;
  return out;
}

function primitives(view, prog, showT) {
  const cam = views[view];
  const focal = (H / 2) / Math.tan((cam.fov * Math.PI / 180) / 2);
  const out = [];
  for (let q = 0; q < IDX.length; q += 6) {
    const vi = IDX[q];
    const age = showT - A.aTime.getX(vi);
    const life = Math.max(A.aTime.getY(vi), 0.001);
    if (Math.abs(A.aPhys.getY(vi) - prog) > 0.5 || age < 0 || age > life) continue;
    const kind = A.aPhys.getZ(vi);
    const width = A.aPhys.getW(vi);
    const fadeIn = Math.min(1, Math.max(0, age / 0.025));
    const fadeInS = fadeIn * fadeIn * (3 - 2 * fadeIn);
    const u = Math.min(1, Math.max(0, age / life));
    const ox = A.position.getX(vi), oy = A.position.getY(vi), oz = A.position.getZ(vi);
    const cr = A.aColor.getX(vi), cg = A.aColor.getY(vi), cb = A.aColor.getZ(vi);
    const inten = A.aLook.getW(vi), flick = A.aLook.getY(vi), seed = A.aLook.getZ(vi);
    if (kind > 0.5) {
      _p.set(ox, oy, oz);
      const depth = -viewZ(cam, _p);
      if (depth <= 0.1) continue;
      const grow = 0.30 + 1.7 * (1 - (1 - u) * (1 - u));
      const rad = width * grow;
      const px = toPx(cam, _p, [0, 0]);
      const rpx = rad * focal / depth;
      const k = 1 - u;
      const fade = fadeInS * k * k * inten;
      const twinkle = 1 - flick * (0.5 + 0.5 * Math.sin(0.0 * 0 + seed * 77.0 + 0));
      if (fade > 0.002 && rpx > 0.3) out.push({ t: 'disc', x: +px[0].toFixed(2), y: +px[1].toFixed(2), r: +rpx.toFixed(2), c: [cr, cg, cb], f: +fade.toFixed(4) });
    } else {
      const dx = A.aDir.getX(vi), dy = A.aDir.getY(vi), dz = A.aDir.getZ(vi);
      const sp = A.aTime.getZ(vi), dg = Math.max(A.aTime.getW(vi), 0.02), gv = A.aPhys.getX(vi);
      fwPos([ox, oy, oz], [dx, dy, dz], sp, dg, gv, age, _h);
      const ageTail = Math.max(0, age - A.aLook.getX(vi));
      fwPos([ox, oy, oz], [dx, dy, dz], sp, dg, gv, ageTail, _t);
      const e = Math.exp(-dg * age);
      const vx = dx * sp * e, vy = dy * sp * e - gv * (1 - e) / dg, vz = dz * sp * e;
      const vl = Math.hypot(vx, vy, vz);
      const minL = width * 2.4;
      if (_h.distanceTo(_t) < minL && vl > 1e-4) _t.copy(_h).addScaledVector(_v.set(vx / vl, vy / vl, vz / vl), -minL);
      const depthH = -viewZ(cam, _h), depthT = -viewZ(cam, _t);
      if (depthH <= 0.1 || depthT <= 0.1) continue;
      const ph = toPx(cam, _h, [0, 0]);
      const pt = toPx(cam, _t, [0, 0]);
      const outK = 1 - Math.max(0, Math.min(1, (u - 0.45) / 0.55));
      const twinkle = 1 - flick * Math.max(0, Math.min(1, (u - 0.30) / 0.70)) * (0.5 + 0.5 * Math.sin(11.5 * (27 + 41 * seed) + seed * 93));
      const fade = fadeInS * outK * twinkle * inten;
      if (fade <= 0.002) continue;
      const widPx = width * 1.1 * focal / depthH;
      if (Math.hypot(ph[0] - pt[0], ph[1] - pt[1]) > 0.2) {
        out.push({ t: 'line', x0: +pt[0].toFixed(2), y0: +pt[1].toFixed(2), x1: +ph[0].toFixed(2), y1: +ph[1].toFixed(2),
          w: +Math.max(0.6, widPx).toFixed(2), c: [cr, cg, cb], f: +fade.toFixed(4) });
      }
    }
  }
  return out;
}

const configs = [];
const times = [3.0, 6.0, 8.0, 13.0, 17.0, 20.0, 23.0, 25.5];
const res = { tool: 'cpu_primitives.mjs', width: W, height: H, views: Object.keys(views), frames: {} };
for (let p = 0; p < 3; p++) {
  const id = FIREWORKS_PROGRAMS[p].id;
  for (const t of times) {
    const key = `${id}_t${t}`;
    res.frames[key] = { program: id, t, views: {} };
    for (const v of Object.keys(views)) res.frames[key].views[v] = primitives(v, p, t);
  }
}
writeFileSync(outFile, JSON.stringify(res));
const summary = {};
for (const k of Object.keys(res.frames)) {
  summary[k] = Object.fromEntries(Object.entries(res.frames[k].views).map(([v, ps]) => [v, ps.length]));
}
console.log(JSON.stringify(summary));
