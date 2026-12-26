#!/usr/bin/env node
// readability_audit.mjs (v4, R11 m8) — CPU readability audit of sky_holo.js v4's low bodies
// against the real R10 megacity std geometry (439,671 tris) at 1280x720, exact z-buffer.
//
// For all six photo views + two chase views it casts one ray per pixel, intersects lowring
// (y=190, r 840..960) and band (r=1400, y 220..360), depth-tests against audits/zbuf_*.f32,
// evaluates the literal R10 shader transcription (scripts/shader_cpu_ref.mjs) + the v4 enhance
// delta (scripts/shader_v4_ref.mjs), and reports:
//   * visible pixels of each low body, baseline / enhanced mean linear luma, added pixels
//     (deltaY > 0.02 soft, > 0.10 core), lift ratio, delta percentiles;
//   * A/B/C programme pattern distinctness (luma-delta correlation & mean |diff| on visible px);
//   * baseline night uEnhance=0 (exact 0) vs uEnhance=1 lift;
//   * optional full-frame raw hologram layers for the hub photo preview (previews/*.png).
// Usage: node scripts/readability_audit.mjs [--raw-hub] [--out audits/readability_r11.json]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { lowringFS, bandFS } from './shader_cpu_ref.mjs';
import { lowringEnhanceDelta, bandEnhanceDelta, enhanceAttenuation } from './shader_v4_ref.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const AUD = path.join(ROOT, 'audits');
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(AUD, 'readability_r11.json');
const wantRawHub = argv.includes('--raw-hub');
const meta = JSON.parse(fs.readFileSync(path.join(AUD, 'zbuf_meta.json'), 'utf8'));
const W = meta.W, H = meta.H;
const RING = { r0: 840, r1: 960, y: 190 };
const BAND = { r: 1400, y0: 220, y1: 360, yc: 290 };

function camBasis(quat) {
  const [x, y, z, w] = quat;
  const xx = x * x, yy = y * y, zz = z * z, xy = x * y, xz = x * z, yz = y * z, wx = w * x, wy = w * y, wz = w * z;
  const right = [1 - 2 * (yy + zz), 2 * (xy + wz), 2 * (xz - wy)];
  const up = [2 * (xy - wz), 1 - 2 * (xx + zz), 2 * (yz + wx)];
  const back = [2 * (xz + wy), 2 * (yz - wx), 1 - 2 * (xx + yy)];
  const fwd = [-back[0], -back[1], -back[2]];
  return { right, up, fwd };
}
function makeUniforms(fov, variant) {
  const focal = (1 / Math.tan((fov * Math.PI / 180) / 2)) * 0.5 * H;
  const u = {
    uFocal: focal, uPR: 1, uDetail: 0.55, uStorm: 0, uNight: 1, uDusk: 0, uLevel: 1,
    uTime: 12.0, uShow: 0, uShowT: 12.0, uShowPh: 0, uShowProg: 0, uEnhance: 0,
  };
  if (variant === 'showA' || variant === 'showB' || variant === 'showC') {
    u.uShow = 1; u.uShowT = 20.0; u.uShowPh = 0.25;
    u.uShowProg = variant === 'showA' ? 0 : variant === 'showB' ? 1 : 2;
    u.uEnhance = 1;
  } else if (variant === 'showA0') {
    u.uShow = 1; u.uShowT = 20.0; u.uShowPh = 0.25; u.uShowProg = 0; u.uEnhance = 0;
  } else if (variant === 'night1') {
    u.uEnhance = 1;
  }
  return u;
}
const VARIANTS = ['night0', 'night1', 'showA0', 'showA', 'showB', 'showC'];
const U = Object.fromEntries(VARIANTS.map(v => [v, makeUniforms(55, v)]));

const luma = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
function pct(sorted, p) {
  if (!sorted.length) return 0;
  const i = Math.min(sorted.length - 1, Math.max(0, Math.floor(p * (sorted.length - 1))));
  return sorted[i];
}
function addStats(a, d) { a[0] += d[0]; a[1] += d[1]; a[2] += d[2]; }

const report = {
  tool: 'readability_audit.mjs', version: 4, resolution: [W, H],
  megacityTris: meta.tris,
  uniformDetail: 0.55, focalPhoto55: U.showA.uFocal,
  time: { uTime: 12, uShowTShow: 20, uShowPh: 0.25 },
  thresholds: { soft: 0.02, core: 0.10, depthEps: 2.5e-4 },
  views: {}, summary: {},
};
const rawViews = new Map();

for (const rec of meta.buffers) {
  const key = `${rec.view}:${rec.mode}`;
  const zb = new Float32Array(fs.readFileSync(path.join(AUD, rec.file)).buffer.slice(0));
  // slice() above copies exact byteLength because Buffer may be offset; ensure alignment
  const fov = rec.fov, aspect = rec.aspect, near = rec.near, far = rec.far;
  const pos = rec.pos;
  const { right, up, fwd } = camBasis(rec.quat);
  const tanV = Math.tan((fov * Math.PI / 180) / 2), tanH = tanV * aspect;
  const e10 = -(far + near) / (far - near), e14 = -2.0 * far * near / (far - near);
  const uV = Object.fromEntries(VARIANTS.map(v => [v, makeUniforms(fov, v)]));

  // per-body per-variant accumulators
  const bodyAcc = {};
  for (const body of ['lowring', 'band']) {
    const a = { visible: 0, hit: 0 };
    for (const v of VARIANTS) {
      a[v] = {
        oldY: 0, newY: 0, dY: 0, dMax: 0, soft: 0, core: 0,
        deltas: [], sumR: 0, sumG: 0, sumB: 0, maxChan: 0,
      };
    }
    bodyAcc[body] = a;
  }
  // A/B/C spatial correlation & mean abs diff on visible pixels (combined bodies)
  let sumAA = 0, sumBB = 0, sumCC = 0, sumAB = 0, sumAC = 0, sumBC = 0, sumAbsAB = 0, sumAbsAC = 0, sumAbsBC = 0, bothCount = 0;
  let pixelsWithAny = 0;

  const needRaw = wantRawHub && rec.view === 'hub' && rec.mode === 'photo';
  const raw = needRaw ? Object.fromEntries(['night0', 'night1', 'showA', 'showB', 'showC'].map(v => [v, new Float32Array(W * H * 3)])) : null;

  let zmin = 1e9, zmax = -1e9;
  for (let py = 0; py < H; py++) {
    const ny = 1.0 - ((py + 0.5) / H) * 2.0;
    for (let px = 0; px < W; px++) {
      const nx = ((px + 0.5) / W) * 2.0 - 1.0;
      let dx = fwd[0] + nx * tanH * right[0] + ny * tanV * up[0];
      let dy = fwd[1] + nx * tanH * right[1] + ny * tanV * up[1];
      let dz = fwd[2] + nx * tanH * right[2] + ny * tanV * up[2];
      const inv = 1 / Math.sqrt(dx * dx + dy * dy + dz * dz);
      dx *= inv; dy *= inv; dz *= inv;
      let hitRing = false, hitBand = false, visRing = false, visBand = false;
      let rr = 0, angR = 0, vdR = 0, ylB = 0, angB = 0, vdB = 0;

      // lowring plane intersection
      if (dy > 1e-5) {
        const t = (RING.y - pos[1]) / dy;
        if (t > 0) {
          const Px = pos[0] + t * dx, Py = RING.y, Pz = pos[2] + t * dz;
          rr = Math.hypot(Px, Pz);
          if (rr >= RING.r0 && rr <= RING.r1) {
            hitRing = true;
            const vx = Px - pos[0], vy = Py - pos[1], vz = Pz - pos[2];
            const zc = -(vx * fwd[0] + vy * fwd[1] + vz * fwd[2]);
            const zt = (e10 * zc + e14) / (-zc);
            if (zt <= zb[py * W + px] + 2.5e-4) {
              visRing = true; angR = Math.atan2(Pz, Px); vdR = Math.hypot(vx, vy, vz);
            }
          }
        }
      }
      // band cylinder intersection
      {
        const ox = pos[0], oz = pos[2];
        const A = dx * dx + dz * dz;
        if (A > 1e-9) {
          const B = 2.0 * (ox * dx + oz * dz);
          const C = ox * ox + oz * oz - BAND.r * BAND.r;
          const disc = B * B - 4.0 * A * C;
          if (disc > 0) {
            const sq = Math.sqrt(disc);
            const t1 = (-B - sq) / (2 * A), t2 = (-B + sq) / (2 * A);
            const t = t1 > 0 ? t1 : t2;
            if (t > 0) {
              const Px = ox + t * dx, Py = pos[1] + t * dy, Pz = oz + t * dz;
              if (Py >= BAND.y0 && Py <= BAND.y1) {
                hitBand = true;
                const vx = Px - pos[0], vy = Py - pos[1], vz = Pz - pos[2];
                const zc = -(vx * fwd[0] + vy * fwd[1] + vz * fwd[2]);
                const zt = (e10 * zc + e14) / (-zc);
                if (zt <= zb[py * W + px] + 2.5e-4) {
                  visBand = true; ylB = Py - BAND.yc; angB = Math.atan2(Px, Pz); vdB = Math.hypot(vx, vy, vz);
                }
              }
            }
          }
        }
      }
      if (!visRing && !visBand) {
        if (needRaw) {
          // raw layer stays zero for non-visible pixels
        }
        continue;
      }
      pixelsWithAny++;

      // evaluate each body
      const bodyDeltas = { lowring: null, band: null };
      for (const body of ['lowring', 'band']) {
        const isRing = body === 'lowring';
        if (isRing ? !visRing : !visBand) continue;
        const acc = bodyAcc[body];
        acc.visible++;
        const oldOf = (u) => isRing ? lowringFS(rr, angR, vdR, u) : bandFS(angB, ylB, vdB, u);
        const dOf = (u) => isRing ? lowringEnhanceDelta(rr, angR, vdR, u) : bandEnhanceDelta(angB, ylB, vdB, u);
        const oldBase = oldOf(uV.night0); // old shader is uEnhance-independent (R10)
        bodyDeltas[body] = {};
        for (const v of VARIANTS) {
          const u = uV[v];
          const oldC = oldOf(u);
          const dC = dOf(u);
          const yOld = luma(oldC), dY = luma(dC);
          const atten = enhanceAttenuation(u);
          const yNew = yOld * atten + dY;
          bodyDeltas[body][v] = dY;
          const a = acc[v];
          a.oldY += yOld; a.newY += yNew; a.dY += dY;
          a.sumR += dC[0]; a.sumG += dC[1]; a.sumB += dC[2];
          a.deltas.push(dY);
          if (dY > a.dMax) a.dMax = dY;
          if (dY > 0.02) a.soft++;
          if (dY > 0.10) a.core++;
          const mc = Math.max(oldC[0] * atten + dC[0], oldC[1] * atten + dC[1], oldC[2] * atten + dC[2]);
          if (mc > a.maxChan) a.maxChan = mc;
        }
        if (needRaw) {
          // raw layer holds old+delta final linear hologram contribution (only when enhance>0 variants)
          const rawMap = { night0: uV.night0, night1: uV.night1, showA: uV.showA, showB: uV.showB, showC: uV.showC };
          for (const rk of Object.keys(raw)) {
            const u = rawMap[rk];
            const oc = oldOf(u), dc = dOf(u), at = enhanceAttenuation(u);
            const idx = (py * W + px) * 3;
            raw[rk][idx] += oc[0] * at + dc[0]; raw[rk][idx + 1] += oc[1] * at + dc[1]; raw[rk][idx + 2] += oc[2] * at + dc[2];
          }
        }
      }
      // A/B/C distinctness on combined luma delta
      const dA = (bodyDeltas.lowring ? bodyDeltas.lowring.showA : 0) + (bodyDeltas.band ? bodyDeltas.band.showA : 0);
      const dB = (bodyDeltas.lowring ? bodyDeltas.lowring.showB : 0) + (bodyDeltas.band ? bodyDeltas.band.showB : 0);
      const dC = (bodyDeltas.lowring ? bodyDeltas.lowring.showC : 0) + (bodyDeltas.band ? bodyDeltas.band.showC : 0);
      sumAA += dA * dA; sumBB += dB * dB; sumCC += dC * dC;
      sumAB += dA * dB; sumAC += dA * dC; sumBC += dB * dC;
      sumAbsAB += Math.abs(dA - dB); sumAbsAC += Math.abs(dA - dC); sumAbsBC += Math.abs(dB - dC);
      bothCount++;
    }
  }

  // finalize view stats
  const viewOut = { visibleTotal: pixelsWithAny, visiblePctFrame: +(100 * pixelsWithAny / (W * H)).toFixed(3), bodies: {} };
  for (const body of ['lowring', 'band']) {
    const acc = bodyAcc[body];
    const bo = { visible: acc.visible, visiblePctFrame: +(100 * acc.visible / (W * H)).toFixed(3), variants: {} };
    for (const v of VARIANTS) {
      const a = acc[v];
      const meanOld = acc.visible ? a.oldY / acc.visible : 0;
      const meanNew = acc.visible ? a.newY / acc.visible : 0;
      const meanDelta = acc.visible ? a.dY / acc.visible : 0;
      a.deltas.sort((x, y) => x - y);
      bo.variants[v] = {
        oldMeanLinear: +meanOld.toFixed(5),
        newMeanLinear: +meanNew.toFixed(5),
        deltaMeanOverVisible: +meanDelta.toFixed(5),
        liftRatio: meanOld > 1e-9 ? +(meanNew / meanOld).toFixed(3) : 0,
        deltaP50: +pct(a.deltas, 0.50).toFixed(4),
        deltaP95: +pct(a.deltas, 0.95).toFixed(4),
        deltaP99: +pct(a.deltas, 0.99).toFixed(4),
        deltaMax: +a.dMax.toFixed(4),
        softPixels: a.soft,
        corePixels: a.core,
        softPctOfVisible: acc.visible ? +(100 * a.soft / acc.visible).toFixed(2) : 0,
        corePctOfVisible: acc.visible ? +(100 * a.core / acc.visible).toFixed(2) : 0,
        softPctOfFrame: +(100 * a.soft / (W * H)).toFixed(3),
        corePctOfFrame: +(100 * a.core / (W * H)).toFixed(3),
        meanDeltaRGB: acc.visible ? [a.sumR / acc.visible, a.sumG / acc.visible, a.sumB / acc.visible].map(x => +x.toFixed(5)) : [0, 0, 0],
        maxLinearChannel: +a.maxChan.toFixed(3),
      };
    }
    viewOut.bodies[body] = bo;
  }
  const corr = (sxy, sxx, syy) => (sxx > 1e-12 && syy > 1e-12) ? +(sxy / Math.sqrt(sxx * syy)).toFixed(4) : 0;
  viewOut.programDistinctness = {
    visibleBoth: bothCount,
    corrAB: corr(sumAB, sumAA, sumBB), corrAC: corr(sumAC, sumAA, sumCC), corrBC: corr(sumBC, sumBB, sumCC),
    meanAbsDiffAB: bothCount ? +(sumAbsAB / bothCount).toFixed(4) : 0,
    meanAbsDiffAC: bothCount ? +(sumAbsAC / bothCount).toFixed(4) : 0,
    meanAbsDiffBC: bothCount ? +(sumAbsBC / bothCount).toFixed(4) : 0,
  };
  report.views[key] = viewOut;
  if (needRaw) {
    for (const [rk, arr] of Object.entries(raw)) {
      const f = path.join(AUD, `raw_holo_hub_${rk}.f32`);
      fs.writeFileSync(f, Buffer.from(arr.buffer));
    }
    report.rawHub = { files: Object.fromEntries(Object.keys(raw).map(rk => [rk, `raw_holo_hub_${rk}.f32`])) };
  }
  const hubFmt = (key === 'hub:photo' || key === 'start:photo')
    ? ` | ring vis=${bodyAcc.lowring.visible} showA lift=${viewOut.bodies.lowring.variants.showA.liftRatio}x soft=${viewOut.bodies.lowring.variants.showA.softPctOfVisible}%` +
      ` | band vis=${bodyAcc.band.visible} showA lift=${viewOut.bodies.band.variants.showA.liftRatio}x soft=${viewOut.bodies.band.variants.showA.softPctOfVisible}%`
    : '';
  console.log(`${key}: vis=${pixelsWithAny} (${viewOut.visiblePctFrame}%)${hubFmt} | corrAB=${viewOut.programDistinctness.corrAB} AC=${viewOut.programDistinctness.corrAC} BC=${viewOut.programDistinctness.corrBC}`);
}

// aggregate photo-only summary
const photoKeys = Object.keys(report.views).filter(k => k.endsWith(':photo'));
const agg = {};
for (const body of ['lowring', 'band']) {
  for (const v of ['night1', 'showA', 'showB', 'showC']) {
    let vis = 0, oldY = 0, newY = 0, soft = 0, core = 0, frame = 0;
    for (const k of photoKeys) {
      const bo = report.views[k].bodies[body], va = bo.variants[v];
      vis += bo.visible; oldY += va.oldMeanLinear * bo.visible; newY += va.newMeanLinear * bo.visible;
      soft += va.softPixels; core += va.corePixels; frame += W * H;
    }
    agg[`${body}:${v}`] = {
      visible: vis,
      oldMeanLinear: +(oldY / vis).toFixed(5), newMeanLinear: +(newY / vis).toFixed(5),
      liftRatio: +(newY / oldY).toFixed(3),
      softPctOfVisible: +(100 * soft / vis).toFixed(2), corePctOfVisible: +(100 * core / vis).toFixed(2),
      softPctOfFrame: +(100 * soft / frame).toFixed(3), corePctOfFrame: +(100 * core / frame).toFixed(3),
    };
  }
}
report.summary.photoSix = agg;
report.summary.programDistinctnessPhotoSix = {};
for (const field of ['corrAB', 'corrAC', 'corrBC', 'meanAbsDiffAB', 'meanAbsDiffAC', 'meanAbsDiffBC']) {
  const vals = photoKeys.map(k => report.views[k].programDistinctness[field]);
  report.summary.programDistinctnessPhotoSix[field] = +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(4);
}
// baseline exactness checks
report.summary.checks = {};
let zeroNight0 = true, allNight0Zero = true;
for (const k of Object.keys(report.views)) {
  for (const body of ['lowring', 'band']) {
    const v0 = report.views[k].bodies[body].variants.night0;
    if (!(v0.deltaMeanOverVisible === 0 && v0.deltaMax === 0 && v0.softPixels === 0 && v0.corePixels === 0)) zeroNight0 = false;
  }
}
report.summary.checks.uEnhance0ExactZero = zeroNight0;
const hub = report.views['hub:photo'];
const hubRead = (v) => !!(hub && hub.bodies.lowring.variants[v].softPctOfVisible >= 15 && hub.bodies.band.variants[v].softPctOfVisible >= 15
  && hub.bodies.lowring.variants[v].liftRatio >= 1.06 && hub.bodies.band.variants[v].liftRatio >= 1.06);
report.summary.checks.hubShowAReadable = hubRead('showA');
report.summary.checks.hubShowBReadable = hubRead('showB');
report.summary.checks.hubShowCReadable = hubRead('showC');
report.summary.checks.baselineNightEnergyNeutral = !!(report.summary.photoSix['lowring:night1'].liftRatio <= 1.02 && report.summary.photoSix['band:night1'].liftRatio <= 1.06);
report.summary.checks.programsDistinct = report.summary.programDistinctnessPhotoSix.corrAB < 0.85
  && report.summary.programDistinctnessPhotoSix.corrAC < 0.85 && report.summary.programDistinctnessPhotoSix.corrBC < 0.85
  && Math.min(report.summary.programDistinctnessPhotoSix.meanAbsDiffAB, report.summary.programDistinctnessPhotoSix.meanAbsDiffAC, report.summary.programDistinctnessPhotoSix.meanAbsDiffBC) > 0.02;
fs.mkdirSync(path.dirname(outFile), { recursive: true });
fs.writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
console.log('CHECKS', report.summary.checks);
console.log('PHOTO6', JSON.stringify(report.summary.photoSix, null, 0).slice(0, 800));
console.log('DISTINCT', report.summary.programDistinctnessPhotoSix);
console.log('wrote', outFile);
