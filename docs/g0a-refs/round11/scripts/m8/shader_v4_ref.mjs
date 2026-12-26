// shader_v4_ref.mjs — literal JS transcription of the v4 enhance delta blocks in
// out/sky_holo.js (LOWRING_FS / BAND_FS), used only by the CPU readability audit.
// `lowringEnhanceDelta` / `bandEnhanceDelta` return the final linear-RGB colour ADDED by
// the `if (uEnhance > 0.001)` block (after dusk tint + glitch/flicker/level factor), so
// `oldFinal(uEnhance=0) + delta` equals the v4 pixel value when uEnhance=1.
const fract = x => x - Math.floor(x);
const step = (e, x) => (x >= e ? 1 : 0);
const sstep = (a, b, x) => { let t = (x - a) / (b - a); t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a * (1 - t) + b * t;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const mod = (x, y) => ((x % y) + y) % y;
function h21(x, y) {
  let px = fract(x * 123.34), py = fract(y * 345.45);
  const d = px * (px + 34.345) + py * (py + 34.345);
  px += d; py += d;
  return fract(px * py);
}
function aaLine(d, hw, px) { const w = Math.max(hw, px * 0.72); return 1 - sstep(w - px, w + px, d); }
function aaBand(d, hw, px) { const w = Math.max(hw, px * 0.72); return 1 - sstep(w - px, w + px, d); }
function progMain(p) {
  const pA = 1 - step(0.5, p), pB = step(0.5, p) * (1 - step(1.5, p)), pC = step(1.5, p);
  return [0.06 * pA + 1.0 * pB + 0.98 * pC, 0.78 * pA + 0.10 * pB + 0.94 * pC, 1.0 * pA + 0.68 * pB + 0.86 * pC];
}
function progAccent(p) {
  const pA = 1 - step(0.5, p), pB = step(0.5, p) * (1 - step(1.5, p)), pC = step(1.5, p);
  return [0.84 * pA + 0.06 * pB + 1.0 * pC, 0.95 * pA + 0.78 * pB + 0.52 * pC, 1.0 * pA + 1.0 * pB + 0.10 * pC];
}
const m3 = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
const add = (c, col, w) => { c[0] += col[0] * w; c[1] += col[1] * w; c[2] += col[2] * w; };
const WHITE = [0.84, 0.95, 1.0];

function finalFactor(tint, k) { return [tint[0] * k, tint[1] * k, tint[2] * k]; }
function duskTint(u) { return 0.55 * u.uDusk * (1.0 - 0.6 * u.uNight); }
function tintOf(u) { const dt = duskTint(u); return [mix(1, 1.15, dt), mix(1, 0.80, dt), mix(1, 0.86, dt)]; }

function lowringK(a, u) {
  const glq = Math.floor(u.uTime * 2.1);
  const glitch = step(h21(glq, 41.0), 0.05 + 0.22 * u.uStorm);
  const glAng = (h21(glq, 6.0) * 2.0 - 1.0) * 3.14159;
  const glBand = 1.0 - sstep(0.05, 0.11, Math.abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  const drop = 1.0 - 0.5 * glitch * glBand;
  const fl = (0.86 + 0.14 * Math.sin(u.uTime * 2.3) * Math.sin(u.uTime * 0.61 + 1.7)) * (1.0 - 0.25 * u.uStorm);
  return u.uLevel * fl * drop * (1.0 + 0.6 * u.uShow);
}

function bandK(a, u) {
  const gq = Math.floor(u.uTime * 2.3);
  const glitch = step(h21(gq, 47.0), 0.05 + 0.22 * u.uStorm);
  const glAng = (h21(gq, 8.0) * 2.0 - 1.0) * 3.14159;
  const glBand = 1.0 - sstep(0.05, 0.11, Math.abs(mod(a - glAng + 3.14159265, 6.2831853) - 3.14159265));
  const drop = 1.0 - 0.5 * glitch * glBand;
  const fl = (0.86 + 0.14 * Math.sin(u.uTime * 2.1) * Math.sin(u.uTime * 0.57 + 2.2)) * (1.0 - 0.25 * u.uStorm);
  return u.uLevel * fl * drop * (1.0 + 0.6 * u.uShow);
}

export function lowringEnhanceCol(r, a, vDist, u) {
  if (!(u.uEnhance > 0.001)) return [0, 0, 0];
  const px = vDist / Math.max(u.uFocal * u.uPR, 1.0);
  const eGain = u.uEnhance * (0.25 + 0.75 * u.uShow);
  const pMain = progMain(u.uShowProg);
  const pAcc = progAccent(u.uShowProg);
  const eB = step(0.5, u.uShowProg) * (1.0 - step(1.5, u.uShowProg));
  const eC = step(1.5, u.uShowProg);
  const eA = 1.0 - eB - eC;
  const nMot = 24.0 - 4.0 * eB - 8.0 * eC;
  const hwF = 0.300 - 0.050 * eB - 0.100 * eC;
  const ma = (a - u.uShowT * 0.032 + 3.14159265) / 6.2831853 * nMot;
  const mi = Math.floor(ma);
  const mf = fract(ma) - 0.5;
  const mu = mf / hwF;
  const mv = (r - 900.0) / 56.0;
  const mPanel = 1.0 - sstep(hwF * 0.86, hwF, Math.abs(mf));
  const arcW = hwF * (6.2831853 / nMot) * r;
  const pux = px / Math.max(arcW, 1.0);
  const pvy = px / 56.0;
  const pe = Math.max(pux, pvy);
  const mClamp = mPanel * step(846.0, r) * step(r, 956.0);
  const wave = 0.36 * Math.sin(mu * 8.5 + 0.6);
  const crest = aaBand(Math.abs(mv - wave), 0.17, pe * 2.4)
              + aaBand(Math.abs(mv - wave * 0.55 + 0.46), 0.10, pe * 2.0) * 0.75
              + aaBand(Math.abs(mv - wave * 0.55 - 0.44), 0.075, pe * 1.8) * 0.55;
  const zig = (Math.abs(fract(mu * 1.9 + 0.30) - 0.5) * 2.0 - 0.5) * 1.25;
  const bolt = aaBand(Math.abs(mv - zig), 0.17, pe * 2.6)
             + aaBand(Math.abs(mv + zig * 0.72 - 0.10), 0.085, pe * 2.1) * 0.65;
  const dia = Math.abs(mu) * 0.78 + Math.abs(mv) * 0.95;
  const crown = aaBand(Math.abs(dia - 0.62), 0.13, pe * 2.4)
              + (1.0 - sstep(0.22, 0.34, dia)) * 0.75
              + aaBand(Math.abs(mu), 0.13, pe * 2.2) * sstep(0.48, 0.58, Math.abs(mv)) * step(Math.abs(mv), 0.94) * 0.85;
  const emblem = (crest * eA + bolt * eB + crown * eC) * mClamp;
  const embCol = m3(pMain, pAcc, 0.25 + 0.20 * Math.sin(mi * 1.9 + u.uShowT * 0.7));
  const col = [0, 0, 0];
  add(col, embCol, emblem * eGain * 0.78);
  const rim = (aaLine(Math.abs(r - 953.0), 2.2, px) + aaLine(Math.abs(r - 847.0), 1.8, px)) * mPanel;
  add(col, m3(pAcc, WHITE, 0.25), rim * eGain * 0.48);
  return col;
}

export function bandEnhanceCol(a, yl, vDist, u) {
  if (!(u.uEnhance > 0.001)) return [0, 0, 0];
  const px = vDist / Math.max(u.uFocal * u.uPR, 1.0);
  const eGain = u.uEnhance * (0.25 + 0.75 * u.uShow);
  const pMain = progMain(u.uShowProg);
  const pAcc = progAccent(u.uShowProg);
  const eB = step(0.5, u.uShowProg) * (1.0 - step(1.5, u.uShowProg));
  const eC = step(1.5, u.uShowProg);
  const eA = 1.0 - eB - eC;
  const nMot = 24.0 - 4.0 * eB - 8.0 * eC;
  const hwF = 0.300 - 0.050 * eB - 0.100 * eC;
  const ma = (a - u.uShowT * 0.022 + 3.14159265) / 6.2831853 * nMot;
  const mi = Math.floor(ma);
  const mf = fract(ma) - 0.5;
  const mu = mf / hwF;
  const mv = yl / 70.0;
  const mPanel = 1.0 - sstep(hwF * 0.86, hwF, Math.abs(mf));
  const arcW = hwF * (6.2831853 / nMot) * 1400.0;
  const pux = px / Math.max(arcW, 1.0);
  const pvy = px / 70.0;
  const pe = Math.max(pux, pvy);
  const mClamp = mPanel * step(-69.0, yl) * step(yl, 69.0);
  const waveA = 0.42 * Math.sin(mu * 8.0 + 0.8);
  const tide = aaBand(Math.abs(mv - waveA), 0.085, pe * 2.4)
             + aaBand(Math.abs(mv - waveA * 0.5 - 0.48), 0.065, pe * 2.0) * 0.80
             + aaBand(Math.abs(mv - waveA * 0.5 + 0.48), 0.065, pe * 2.0) * 0.80;
  const zb = (Math.abs(fract(mv * 0.95 + 0.25) - 0.5) * 2.0 - 0.5) * 1.25;
  const bolt = aaBand(Math.abs(mu - zb), 0.095, pe * 2.8)
             + aaBand(Math.abs(mu + zb * 0.65 - 0.12), 0.055, pe * 2.2) * 0.65;
  const dia = Math.abs(mu) * 0.85 + Math.abs(mv) * 0.80;
  const crown = aaBand(Math.abs(dia - 0.52), 0.085, pe * 2.6)
              + (1.0 - sstep(0.16, 0.26, dia)) * 0.70
              + aaBand(Math.abs(Math.abs(mu) - 0.52), 0.045, pe * 2.0) * step(Math.abs(mv), 0.62) * 0.70
              + aaBand(Math.abs(mv), 0.045, pe * 1.8) * step(0.32, Math.abs(mu)) * step(Math.abs(mu), 0.86) * 0.55;
  const emblem = (tide * eA + bolt * eB + crown * eC) * mClamp;
  const embCol = m3(pMain, pAcc, 0.20 + 0.20 * Math.sin(mi * 1.7 + u.uShowT * 0.6));
  const col = [0, 0, 0];
  add(col, embCol, emblem * eGain * 0.94);
  const bracket = aaBand(Math.abs(Math.abs(mu) - 0.94), 0.035, pe * 1.6) * step(Math.abs(mv), 0.86);
  add(col, pAcc, bracket * mClamp * eGain * 0.38);
  return col;
}

// Final linear RGB added by the v4 block (after dusk tint + flicker/glitch/level factor).
export function lowringEnhanceDelta(r, a, vDist, u) {
  const c = lowringEnhanceCol(r, a, vDist, u);
  const tint = tintOf(u), k = lowringK(a, u);
  const f = finalFactor(tint, k);
  return [c[0] * f[0], c[1] * f[1], c[2] * f[2]];
}

export function bandEnhanceDelta(a, yl, vDist, u) {
  const c = bandEnhanceCol(a, yl, vDist, u);
  const tint = tintOf(u), k = bandK(a, u);
  const f = finalFactor(tint, k);
  return [c[0] * f[0], c[1] * f[1], c[2] * f[2]];
}

// Contrast rebalance applied to the existing R10 col inside the uEnhance block (both low bodies).
// uShow is clamped to 1 because show level is 0..1; at night this is 0.88, at full show 1.00.
export function enhanceAttenuation(u) {
  const e = clamp(u.uEnhance, 0.0, 1.0);
  return 1.0 - 0.12 * e * (1.0 - clamp(u.uShow, 0.0, 1.0));
}
