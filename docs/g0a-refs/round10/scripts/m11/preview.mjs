#!/usr/bin/env node
// scripts/preview.mjs — deterministic CPU / numeric preview for show_beams.js (no Chrome, no GPU).
//
// Rebuilds the R9 megacity anchors/showMounts from megacity.js's pure exports (scripts/
// mock_megacity.mjs, cross-checked against the R9 real-GLB audit: 76 anchors, max delta 0.5 mm)
// and the Round 10 crown-kit superset (14 crown mounts), creates the show_beams layer for both
// and rasterises the module's own geometry at 320×180 with the same shading math as the fragment
// shader (silhouette edge, axial falloff, noise shimmer, show packets, storm flicker, night
// guard, palette hue) into an additive frame buffer for:
//   * the six standard photo-orbit views (shot9 VIEW_TABLE, photo pitch 12.6°, fov 55.05)
//   * two chase-camera views (start / hub, cruise fov 61, 12 m/s)
//   * states: night idle (uShow 0), night show (uShow 1, phase 0.25 magenta), day (hidden)
// Writes audits/preview_state.json, audits/preview_table.txt and previews/ppm/*.ppm (converted to
// PNG contact sheets by scripts/render_previews.py).
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';
import { buildR9Mock, buildR10Mock, REPO } from './mock_megacity.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const AUD = path.join(ROOT, 'audits');
const PPM = path.join(ROOT, 'previews', 'ppm');
mkdirSync(AUD, { recursive: true });
mkdirSync(PPM, { recursive: true });

const { createShowBeams } = await import(pathToFileURL(path.join(ROOT, 'out', 'show_beams.js')).href);
const { surfaceAt } = await import(pathToFileURL(path.join(REPO, 'src', 'world', 'height.js')).href);

const W = 320, H = 180;
const ASPECT = 1280 / 720;
const DEG = Math.PI / 180;
const TAU = Math.PI * 2;

// ── views ─────────────────────────────────────────────────────────────────────────────────────
// photo-orbit: rover at (px,pz) heading (tx,tz); camera 8 m behind along the heading? No:
// updatePhotoCam() puts the camera at target + (sin yaw, cos yaw)·cos(pitch)·dist with
// yaw = atan2(hx, hz) — i.e. 8 m AHEAD of the rover looking back over it (shot9's "face" warp).
const VIEW_TABLE = {
  start: [-22, -33.6, 78, -33.6], hub: [0, 0, 0, -100],
  site_n: [0, -175, 0, -75], site_s: [0, 175, 0, 75],
  site_e: [175, 0, 75, 0], site_w: [-175, 0, -75, 0],
};

function photoCamera(v, name) {
  const [px, pz, tx, tz] = v;
  const dx = tx - px, dz = tz - pz;
  const l = Math.hypot(dx, dz);
  const hx = dx / l, hz = dz / l;
  const pitch = 0.22, dist = 8;
  const cam = new THREE.PerspectiveCamera(55.05, ASPECT, 0.4, 9000);
  // Use the archived R9 real-camera pose when it is present (final_shots JSON): the warp stance
  // search moves the rover up to ±4 m, so the real camera sits up to ~4 m off the ideal point.
  let cx = px + hx * Math.cos(pitch) * dist;
  let cz = pz + hz * Math.cos(pitch) * dist;
  let cy = Math.max(surfaceAt(cx, cz) + 1.2, surfaceAt(px, pz) + 1 + Math.sin(pitch) * dist);
  let lx = px, lz = pz, ly = surfaceAt(px, pz) + 1.3;
  try {
    const j = JSON.parse(readFileSync(path.join(REPO, 'docs/g0a-refs/round9/audits/final_shots', `final_${name}.json`), 'utf8'));
    const p = j && j.info && j.info.camera && j.info.camera.pos;
    if (Array.isArray(p) && p.length === 3 && p.every(Number.isFinite)) {
      cx = p[0]; cy = p[1]; cz = p[2];
      lx = cx - hx * dist * Math.cos(pitch);
      lz = cz - hz * dist * Math.cos(pitch);
      // updatePhotoCam looks at t.y + 1.3 with the camera at t.y + 1 + sin(pitch)·dist
      ly = cy - 1 - Math.sin(pitch) * dist + 1.3;
    }
  } catch { /* analytic pose */ }
  cam.position.set(cx, cy, cz);
  cam.lookAt(lx, ly, lz);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  return { cam, target: [px, surfaceAt(px, pz), pz], yaw: Math.atan2(hx, hz) };
}

// chase camera at cruise (chase.js): arm 8.475, up 4.03, look 5.03 m ahead at +1.36, fov 61.04.
function chaseCamera(v) {
  const [px, pz, tx, tz] = v;
  const ty = surfaceAt(px, pz);
  const dx = tx - px, dz = tz - pz;
  const l = Math.hypot(dx, dz);
  const hx = dx / l, hz = dz / l;
  const travel = 12;
  const fov = 56 + travel * 0.42;
  const arm = 8.7 - (fov - 56) * 0.045;
  const la = (4.23 + travel * 0.067);
  const cam = new THREE.PerspectiveCamera(fov, ASPECT, 0.4, 9000);
  cam.position.set(px - hx * arm, ty + 4.03, pz - hz * arm);
  cam.lookAt(px + hx * la, ty + 1.36, pz + hz * la);
  cam.updateMatrixWorld(true);
  cam.updateProjectionMatrix();
  return { cam, target: [px, ty, pz], yaw: Math.atan2(hx, hz) };
}

const VIEWS = [];
for (const k of ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']) VIEWS.push([k, photoCamera(VIEW_TABLE[k], k)]);
VIEWS.push(['chase_start', chaseCamera(VIEW_TABLE.start)]);
VIEWS.push(['chase_hub', chaseCamera(VIEW_TABLE.hub)]);

// ── JS mirror of the fragment shader ──────────────────────────────────────────────────────────
function clamp(v, lo, hi) { return v < lo ? lo : v > hi ? hi : v; }
function h31(x, y, z) {
  const d = x * 127.1 + y * 311.7 + z * 74.7;
  const s = Math.sin(d) * 43758.5453;
  return s - Math.floor(s);
}
function vn3(x, y, z) {
  const ix = Math.floor(x), iy = Math.floor(y), iz = Math.floor(z);
  let fx = x - ix, fy = y - iy, fz = z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  const mix = (a, b, t) => a + (b - a) * t;
  return mix(
    mix(mix(h31(ix, iy, iz), h31(ix + 1, iy, iz), fx),
        mix(h31(ix, iy + 1, iz), h31(ix + 1, iy + 1, iz), fx), fy),
    mix(mix(h31(ix, iy, iz + 1), h31(ix + 1, iy, iz + 1), fx),
        mix(h31(ix, iy + 1, iz + 1), h31(ix + 1, iy + 1, iz + 1), fx), fy), fz);
}
function smoothstep(e0, e1, x) {
  const t = clamp((x - e0) / (e1 - e0), 0, 1);
  return t * t * (3 - 2 * t);
}
function showHue(ph) {
  const x = (ph - Math.floor(ph)) * 4;
  const c0 = [0.16, 0.78, 1.00], c1 = [1.00, 0.24, 0.86], c2 = [1.00, 0.62, 0.20], c3 = [0.92, 0.95, 1.00];
  const mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const s0 = smoothstep(0.72, 1.0, x), s1 = smoothstep(0.72, 1.0, x - 1), s2 = smoothstep(0.72, 1.0, x - 2), s3 = smoothstep(0.72, 1.0, x - 3);
  let o = mix3(c0, c1, s0);
  if (x >= 1) o = mix3(o, mix3(c1, c2, s1), 1);
  if (x >= 2) o = mix3(o, mix3(c2, c3, s2), 1);
  if (x >= 3) o = mix3(o, mix3(c3, c0, s3), 1);
  return o;
}

// Per-vertex shaded RGB (col * a) for the current uniforms — mirrors the FS main().
function shadeVertex(attr, i, camPos, U) {
  const px = attr.pos[i * 3], py = attr.pos[i * 3 + 1], pz = attr.pos[i * 3 + 2];
  const nx = attr.nor[i * 3], ny = attr.nor[i * 3 + 1], nz = attr.nor[i * 3 + 2];
  let vx = camPos.x - px, vy = camPos.y - py, vz = camPos.z - pz;
  const vl = Math.hypot(vx, vy, vz) || 1;
  vx /= vl; vy /= vl; vz /= vl;
  const dot = Math.abs(nx * vx + ny * vy + nz * vz);
  const edge = Math.pow(dot, 2.0);
  const s = clamp(attr.coord[i * 2], 0, 1);
  const u = attr.coord[i * 2 + 1];
  const dens = Math.exp(-s * 0.85);
  const turb = 0.80 + 0.36 * vn3(
    Math.cos(u * 2.0) * 1.65 + attr.pha[i] * 9.0,
    Math.sin(u * 2.0) * 1.65,
    s * 3.1 - U.uTime * 0.30 + attr.pha[i] * 5.0);
  const wave = 0.5 + 0.5 * Math.sin(s * 7.5 - U.uTime * 2.3 + attr.pha[i] * 6.2831 + U.uShowPh * 6.2831);
  const packets = 1.0 + U.uShow * 0.45 * wave * wave * wave;
  const flick = 1.0 - U.uStorm * (0.16 + 0.16 * Math.sin(U.uTime * 11.0 + attr.pha[i] * 37.0));
  const nightGuard = 0.62 + (1.0 - 0.62) * clamp(U.uNight, 0, 1);
  const tail = 1.0 - smoothstep(0.58, 1.0, s);
  const head = smoothstep(0.0, 0.035, s);
  const boost = U.uIdle + U.uShow * (1.0 + U.uShowGain);
  const hue = showHue(U.uShowPh);
  const hm = clamp(U.uHueMix * U.uShow, 0, 1);
  const br = attr.col[i * 3], bg = attr.col[i * 3 + 1], bb = attr.col[i * 3 + 2];
  const cr = br + (hue[0] - br) * hm;
  const cg = bg + (hue[1] - bg) * hm;
  const cb = bb + (hue[2] - bb) * hm;
  let a = edge * dens * turb * tail * head * attr.fade[i] * packets * flick * nightGuard * boost * U.uLevel * 0.34;
  if (!(a >= 0.0012)) a = 0;
  return [cr * a, cg * a, cb * a];
}

// Triangle → source mapping from the module's fixed segment counts.
const TRIS_BY_VARIANT = { cone: 12 * 6 * 2, fan: 10 * 6 * 2, curtain: 10 * 7 * 2 };
function triSourceMap(poses) {
  const arr = [];
  poses.forEach((p, si) => {
    const n = TRIS_BY_VARIANT[p.variant];
    for (let k = 0; k < n; k++) arr.push(si);
  });
  return arr;
}

function makeAttr(sb) {
  const g = sb.group.children[0].geometry;
  return {
    pos: g.getAttribute('position').array,
    nor: g.getAttribute('normal').array,
    col: g.getAttribute('aColor').array,
    coord: g.getAttribute('aCoord').array,
    pha: g.getAttribute('aPhase').array,
    fade: g.getAttribute('aFade').array,
    idx: g.getIndex().array,
    vcount: g.getAttribute('position').count,
  };
}

// Rasterise the beam layer for one view/state.  Returns metrics + an RGB frame buffer.
function renderBeams(sb, view, U, triSrc) {
  const cam = view.cam;
  const attr = makeAttr(sb);
  const mvp = new THREE.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse);
  const e = mvp.elements;
  const nv = attr.vcount;
  const sx = new Float32Array(nv), sy = new Float32Array(nv), depthW = new Float32Array(nv);
  const vr = new Float32Array(nv), vg = new Float32Array(nv), vb = new Float32Array(nv);
  const camPos = cam.position;
  for (let i = 0; i < nv; i++) {
    const x = attr.pos[i * 3], y = attr.pos[i * 3 + 1], z = attr.pos[i * 3 + 2];
    const w = e[3] * x + e[7] * y + e[11] * z + e[15];
    depthW[i] = w;
    const nx = (e[0] * x + e[4] * y + e[8] * z + e[12]) / w;
    const ny = (e[1] * x + e[5] * y + e[9] * z + e[13]) / w;
    sx[i] = (nx * 0.5 + 0.5) * W;
    sy[i] = (1 - (ny * 0.5 + 0.5)) * H;
    const rgb = shadeVertex(attr, i, camPos, U);
    vr[i] = rgb[0]; vg[i] = rgb[1]; vb[i] = rgb[2];
  }
  const fb = new Float32Array(W * H * 3);
  const perSrcPx = new Float32Array(sb.poses.length);
  const perSrcSum = new Float32Array(sb.poses.length);
  const idx = attr.idx;
  const nTri = idx.length / 3;
  for (let t = 0; t < nTri; t++) {
    const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2];
    if (depthW[a] <= 0.08 || depthW[b] <= 0.08 || depthW[c] <= 0.08) continue;
    const ax = sx[a], ay = sy[a], bx = sx[b], by = sy[b], cx = sx[c], cy = sy[c];
    const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
    if (Math.abs(area) < 1e-6) continue;
    const inv = 1 / area;
    let x0 = Math.floor(Math.min(ax, bx, cx)); let x1 = Math.ceil(Math.max(ax, bx, cx));
    let y0 = Math.floor(Math.min(ay, by, cy)); let y1 = Math.ceil(Math.max(ay, by, cy));
    if (x1 < 0 || y1 < 0 || x0 >= W || y0 >= H) continue;
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W - 1) x1 = W - 1; if (y1 > H - 1) y1 = H - 1;
    const si = triSrc[t];
    for (let y = y0; y <= y1; y++) {
      const py = y + 0.5;
      for (let x = x0; x <= x1; x++) {
        const px = x + 0.5;
        const w0 = ((bx - px) * (cy - py) - (cx - px) * (by - py)) * inv;
        const w1 = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) * inv;
        const w2 = 1 - w0 - w1;
        if (w0 < -1e-4 || w1 < -1e-4 || w2 < -1e-4) continue;
        const r = vr[a] * w0 + vr[b] * w1 + vr[c] * w2;
        const g = vg[a] * w0 + vg[b] * w1 + vg[c] * w2;
        const bl = vb[a] * w0 + vb[b] * w1 + vb[c] * w2;
        if (r + g + bl < 1e-5) continue;
        const o = (y * W + x) * 3;
        fb[o] += r; fb[o + 1] += g; fb[o + 2] += bl;
        perSrcPx[si] += 1;
        perSrcSum[si] += (r + g + bl) / 3;
      }
    }
  }
  // metrics
  let sum = 0, max = 0, cov = 0, bright = 0, bandSum = 0, bandCov = 0, bandN = 0, clip = 0;
  const bandH = Math.round(H * 0.28);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const o = (y * W + x) * 3;
      const l = fb[o] * 0.2126 + fb[o + 1] * 0.7152 + fb[o + 2] * 0.0722;
      sum += l;
      if (l > max) max = l;
      if (l > 0.01) cov++;
      if (l > 0.25) bright++;
      if (l > 1.0) clip++;
      if (y < bandH) { bandSum += l; bandN++; if (l > 0.01) bandCov++; }
    }
  }
  const N = W * H;
  const perBeam = [];
  for (let i = 0; i < sb.poses.length; i++) {
    if (perSrcPx[i] > 0) {
      perBeam.push({ name: sb.poses[i].name, px: +perSrcPx[i].toFixed(0), mean: +(perSrcSum[i] / perSrcPx[i]).toFixed(4) });
    }
  }
  perBeam.sort((p, q) => q.px - p.px);
  return {
    fb,
    metrics: {
      coveredPx: cov, coveredPct: +(cov / N * 100).toFixed(3),
      brightPx: bright, brightPct: +(bright / N * 100).toFixed(3),
      clipPx: clip,
      meanAdd: +(sum / N).toFixed(5),
      meanAddMax: +max.toFixed(4),
      skyBandPct: +(bandCov / Math.max(1, bandN) * 100).toFixed(3),
      skyBandMeanAdd: +(bandSum / Math.max(1, bandN)).toFixed(5),
      beamsVisible: perBeam.length,
      topBeams: perBeam.slice(0, 6),
    },
  };
}

function writePpm(file, fb) {
  const buf = Buffer.alloc(W * H * 3);
  for (let i = 0; i < W * H * 3; i++) {
    // filmic-ish tonemap: 1 - exp(-x), then gamma 1/2.2
    const v = 1 - Math.exp(-fb[i] * 1.6);
    buf[i] = Math.max(0, Math.min(255, Math.round(255 * Math.pow(v, 1 / 2.2))));
  }
  const head = Buffer.from(`P6\n${W} ${H}\n255\n`, 'ascii');
  writeFileSync(file, Buffer.concat([head, buf]));
}

// ── run ───────────────────────────────────────────────────────────────────────────────────────
const r9 = await buildR9Mock();
const r10 = await buildR10Mock();
const scene = new THREE.Scene();
const beamsR9 = createShowBeams(scene, { megacity: r9, pixelRatio: 1 });
const beamsR10 = createShowBeams(new THREE.Scene(), { megacity: r10, pixelRatio: 1 });

function applyState(sb, st) {
  if (st.show !== undefined) sb.setShow(st.show, st.phase ?? 0);
  sb.update(0.016, st.t ?? 20.0, null, st.env);
  const U = {};
  for (const k of Object.keys(sb.uniforms[0])) U[k] = sb.uniforms[0][k].value;
  return U;
}

const STATES = {
  night_idle: { env: { nightF: 1, duskF: 0, dayF: 0, stormF: 0 }, show: 0, phase: 0, t: 20.0 },
  night_show: { env: { nightF: 1, duskF: 0, dayF: 0, stormF: 0 }, show: 1, phase: 0.25, t: 20.0 },
  storm_show: { env: { nightF: 1, duskF: 0, dayF: 0, stormF: 1 }, show: 1, phase: 0.25, t: 20.0 },
  day: { env: { nightF: 0, duskF: 0, dayF: 1, stormF: 0 }, show: 1, phase: 0.25, t: 20.0 },
};

const out = {
  tool: 'preview.mjs',
  resolution: [W, H],
  module: 'out/show_beams.js',
  megacityMock: {
    r9: { anchors: r9.anchors.length, showMounts: r9.showMounts.length },
    r10: { anchors: r10.anchors.length, showMounts: r10.showMounts.length, crowns: r10.crowns.length },
  },
  counts: { r9: beamsR9.counts, r10: beamsR10.counts },
  configs: {},
  states: Object.keys(STATES),
};

const triSrcR9 = triSourceMap(beamsR9.poses);
const triSrcR10 = triSourceMap(beamsR10.poses);

for (const cfg of [['R9', beamsR9, triSrcR9], ['R10', beamsR10, triSrcR10]]) {
  const [cname, sb, triSrc] = cfg;
  out.configs[cname] = {};
  for (const sname of Object.keys(STATES)) {
    const st = STATES[sname];
    const U = applyState(sb, st);
    out.configs[cname][sname] = { views: {} };
    if (sb.counts.activeDraws === 0) {
      // day: hidden by JS gate → zero frame, no rasterisation
      for (const [vname, view] of VIEWS) {
        out.configs[cname][sname].views[vname] = { activeDraws: 0, coveredPx: 0, coveredPct: 0, brightPx: 0, meanAdd: 0, beamsVisible: 0 };
        if (sname === 'day') writePpm(path.join(PPM, `${cname}_${sname}_${vname}.ppm`), new Float32Array(W * H * 3));
      }
      continue;
    }
    for (const [vname, view] of VIEWS) {
      const r = renderBeams(sb, view, U, triSrc);
      out.configs[cname][sname].views[vname] = { activeDraws: sb.counts.activeDraws, ...r.metrics };
      writePpm(path.join(PPM, `${cname}_${sname}_${vname}.ppm`), r.fb);
    }
  }
}

// per-view elevation table of the source origins (from the pit centre camera y=3.3)
const elevTable = [];
for (const p of beamsR9.poses) {
  const r = Math.hypot(p.x, p.z);
  elevTable.push({ name: p.name, origin: p.origin, variant: p.variant, color: p.color, r: +r.toFixed(0), y: p.y, elevDeg: +(Math.atan2(p.y - 3.3, r) / DEG).toFixed(1) });
}

writeFileSync(path.join(AUD, 'preview_state.json'), JSON.stringify(out, null, 2) + '\n');

// human-readable table
const lines = [];
lines.push('show_beams CPU preview (320×180, additive linear buffer; meanAdd in 0..1 linear luma)');
lines.push(`R9 counts: ${JSON.stringify(beamsR9.counts)}`);
lines.push(`R10 counts: ${JSON.stringify(beamsR10.counts)}`);
for (const cname of ['R9', 'R10']) {
  for (const sname of Object.keys(STATES)) {
    lines.push(`\n[${cname} / ${sname}]`);
    lines.push('view         beams  covered%  bright%  skyBand%  skyBandMeanAdd  frameMeanAdd  maxAdd');
    for (const [vname] of VIEWS) {
      const m = out.configs[cname][sname].views[vname];
      lines.push(`${vname.padEnd(12)} ${String(m.beamsVisible ?? 0).padStart(5)}  ${String(m.coveredPct ?? 0).padStart(7)}  ${String(m.brightPct ?? 0).padStart(7)}  ${String(m.skyBandPct ?? 0).padStart(8)}  ${String(m.skyBandMeanAdd ?? 0).padStart(14)}  ${String(m.meanAdd ?? 0).padStart(12)}  ${String(m.meanAddMax ?? 0).padStart(6)}`);
    }
  }
}
lines.push('\nR9 source origins (from pit centre y=3.3):');
for (const e of elevTable) lines.push(`  ${e.name.padEnd(32)} ${e.origin.padEnd(8)} ${e.variant.padEnd(7)} ${e.color.padEnd(7)} r=${String(e.r).padStart(4)} y=${String(e.y).padStart(6)} elev=${e.elevDeg}°`);
writeFileSync(path.join(AUD, 'preview_table.txt'), lines.join('\n') + '\n');
console.log(lines.slice(0, 46).join('\n'));
console.log(`\nwrote audits/preview_state.json, audits/preview_table.txt, previews/ppm/*.ppm (${VIEWS.length} views × 4 states × 2 configs)`);
