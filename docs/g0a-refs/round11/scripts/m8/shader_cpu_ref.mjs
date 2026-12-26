// shader_cpu_ref.mjs — literal JS transcription of the v3 LOWRING_FS / BAND_FS formulas, used to
// cross-check the Python CPU evaluator in preview_composite.py (same uniforms, same points).
// NOT used by the module; audit only.
const fract = x => x - Math.floor(x);
const step = (e, x) => (x >= e ? 1 : 0);
const sstep = (a, b, x) => { let t = (x - a) / (b - a); t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a * (1 - t) + b * t;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
function h21(x, y) { let px = fract(x * 123.34), py = fract(y * 345.45); const d = px * (px + 34.345) + py * (py + 34.345); px += d; py += d; return fract(px * py); }
function aaLine(d, hw, px) { const w = Math.max(hw, px * 0.72); return 1 - sstep(w - px, w + px, d); }
function duskTint(dusk, night) { return 0.55 * dusk * (1.0 - 0.6 * night); }
function progMain(p) { const pA = 1 - step(0.5, p), pB = step(0.5, p) * (1 - step(1.5, p)), pC = step(1.5, p); return [0.06 * pA + 1.0 * pB + 0.98 * pC, 0.78 * pA + 0.10 * pB + 0.94 * pC, 1.0 * pA + 0.68 * pB + 0.86 * pC]; }
function progAccent(p) { const pA = 1 - step(0.5, p), pB = step(0.5, p) * (1 - step(1.5, p)), pC = step(1.5, p); return [0.84 * pA + 0.06 * pB + 1.0 * pC, 0.95 * pA + 0.78 * pB + 0.52 * pC, 1.0 * pA + 1.0 * pB + 0.10 * pC]; }
const m3 = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];
const add = (c, col, w) => { c[0] += col[0] * w; c[1] += col[1] * w; c[2] += col[2] * w; };
const scale = (c, s) => [c[0] * s, c[1] * s, c[2] * s];

export function lowringFS(r, a, vDist, u) {
  const px = vDist / Math.max(u.uFocal * u.uPR, 1.0);
  const fine = 0.45 + 0.55 * u.uDetail;
  const cyan = [0.06, 0.78, 1.0], white = [0.84, 0.95, 1.0];
  const col = [0, 0, 0];
  const pB = step(0.5, u.uShowProg) * (1 - step(1.5, u.uShowProg));
  const pC = step(1.5, u.uShowProg);
  const mainCol = m3(cyan, progMain(u.uShowProg), u.uShow);
  const accCol = m3(white, progAccent(u.uShowProg), u.uShow);
  const ar = a + u.uShowT * 0.075, ar2 = a - u.uShowT * 0.11;
  add(col, accCol, aaLine(Math.abs(r - 955.0), 1.7, px) * 1.95);
  add(col, mainCol, aaLine(Math.abs(r - 845.0), 1.5, px) * 1.65);
  const midRail = aaLine(Math.abs(r - 886.0), 0.9, px) + aaLine(Math.abs(r - 914.0), 0.9, px);
  add(col, m3(mainCol, accCol, 0.55), midRail * 0.62 * fine);
  const segN = 72.0 + 24.0 * pB * u.uShow + 48.0 * pC * u.uShow;
  const sa = (ar + 3.14159265) / 6.2831853 * segN;
  const si = Math.floor(sa), sf = fract(sa);
  const segOn = sstep(0.05, 0.14, sf) * (1 - sstep(0.86, 0.95, sf));
  const bandIn = sstep(848.0, 858.0, r) * (1 - sstep(942.0, 952.0, r));
  add(col, mainCol, segOn * bandIn * 0.22);
  const showOn = step(0.001, u.uShow);
  const gph = Math.floor(u.uShowT * mix(0.35, 1.35, u.uShow) + showOn * (17.0 + Math.floor(u.uShowPh * 4.0) * 5.0 + u.uShowProg * 11.0));
  const rowf = (r - 858.0) / 42.0, ri = Math.floor(rowf), rv = fract(rowf);
  const rowOk = step(0.0, rowf) * step(rowf, 1.9999);
  const qx = sf * 4.0, qy = rv * 2.0, qix = Math.floor(qx), qiy = Math.floor(qy), qfx = fract(qx), qfy = fract(qy);
  const bit = step(0.48, h21(si * 7.31 + qix + gph * 1.37, ri * 5.17 + qiy + 0.5));
  const cellW = (6.2831853 / segN) * r * 0.25;
  const ax = clamp(px / Math.max(cellW * 0.62, 1.0), 0.05, 0.45);
  const ay = clamp(px / (42.0 * 0.5 * 0.62), 0.05, 0.45);
  const bmx = sstep(0.0, ax, qfx) * (1 - sstep(1.0 - ax, 1.0, qfx));
  const bmy = sstep(0.0, ay, qfy) * (1 - sstep(1.0 - ay, 1.0, qfy));
  const inner = step(0.12, qfx) * step(qfx, 0.88) * step(0.12, qfy) * step(qfy, 0.88);
  const sym = bit * bmx * bmy * inner * rowOk * segOn;
  const symCol = m3(accCol, mainCol, step(0.5, h21(si * 3.7 + 1.3 + u.uShowProg * 2.0, ri + 9.0)));
  add(col, symCol, sym * (0.55 + 0.45 * fine) * (0.75 + 0.35 * Math.sin(u.uTime * 2.0 + si * 0.7 + ri * 1.3)));
  const tickBand = sstep(944.0, 948.0, r) * (1 - sstep(954.0, 958.0, r));
  const tMinor = aaLine(Math.abs(fract(ar * 28.64789 + 0.5) - 0.5) * 0.034906585 * r, 0.55, px);
  add(col, accCol, tMinor * tickBand * 0.85 * fine);
  const majorBand = sstep(934.0, 940.0, r) * (1 - sstep(954.0, 958.0, r));
  const tMajor = aaLine(Math.abs(fract(ar * 3.8197186 + 0.5) - 0.5) * 0.26179939 * r, 0.9, px);
  add(col, white, tMajor * majorBand * 1.15);
  const dash2 = sstep(-0.25, 0.25, Math.sin(ar2 * 24.0));
  add(col, mainCol, aaLine(Math.abs(r - 858.0), 0.85, px) * 1.15 * (0.28 + 0.72 * dash2) * 0.85);
  add(col, cyan, aaLine(Math.abs(r - 868.0), 0.7, px) * 1.05 * (0.22 + 0.78 * (1 - dash2)) * 0.75);
  const sweep = Math.pow(0.5 + 0.5 * Math.cos(ar * 3.0 - u.uShowT * 0.5 + u.uShowProg * 2.0943951), 12.0);
  add(col, accCol, sweep * bandIn * 0.80);
  const ign = Math.pow(0.5 + 0.5 * Math.cos(a * 2.0 - u.uShowT * 1.2 + u.uShowPh * 6.2831853), 6.0);
  add(col, progMain(u.uShowProg), ign * u.uShow * bandIn * 0.85);
  const wr = fract(u.uShowT * 0.22 + u.uShowPh);
  const waveR = 840.0 + 120.0 * wr, dwv = (r - waveR) / 7.0;
  add(col, m3(white, progMain(u.uShowProg), 0.6), Math.exp(-dwv * dwv) * (1 - wr) * u.uShow * 1.25);
  const wr2 = fract(u.uShowT * 0.31 + u.uShowPh * 0.5);
  const waveR2 = 840.0 + 120.0 * wr2, dwv2 = (r - waveR2) / 5.0;
  add(col, white, Math.exp(-dwv2 * dwv2) * (1 - wr2) * u.uShow * pC * 0.95);
  const glq = Math.floor(u.uTime * 2.1);
  const glitch = step(h21(glq, 41.0), 0.05 + 0.22 * u.uStorm);
  const glAng = (h21(glq, 6.0) * 2.0 - 1.0) * 3.14159;
  const glBand = 1 - sstep(0.05, 0.11, Math.abs(((a - glAng + 3.14159265) % 6.2831853 + 6.2831853) % 6.2831853 - 3.14159265));
  const drop = 1 - 0.5 * glitch * glBand;
  const fl = (0.86 + 0.14 * Math.sin(u.uTime * 2.3) * Math.sin(u.uTime * 0.61 + 1.7)) * (1 - 0.25 * u.uStorm);
  const dt = duskTint(u.uDusk, u.uNight);
  const tint = [mix(1, 1.15, dt), mix(1, 0.80, dt), mix(1, 0.86, dt)];
  const k = u.uLevel * fl * drop * (1 + 0.6 * u.uShow);
  return [col[0] * tint[0] * k, col[1] * tint[1] * k, col[2] * tint[2] * k];
}

export function bandFS(a, yl, vDist, u) {
  const px = vDist / Math.max(u.uFocal * u.uPR, 1.0);
  const fine = 0.45 + 0.55 * u.uDetail;
  const cyan = [0.06, 0.78, 1.0], mag = [1.0, 0.10, 0.68], white = [0.84, 0.95, 1.0];
  const col = [0, 0, 0];
  const h = (yl + 70.0) * 0.007142857;
  const pB = step(0.5, u.uShowProg) * (1 - step(1.5, u.uShowProg));
  const pC = step(1.5, u.uShowProg);
  const mainCol = m3(mag, progMain(u.uShowProg), u.uShow);
  const accCol = m3(cyan, progAccent(u.uShowProg), u.uShow);
  const cols = 60.0 + 30.0 * pB * u.uShow + 60.0 * pC * u.uShow;
  const ca = (a + 3.14159265) / 6.2831853 * cols;
  const ci = Math.floor(ca), cu = fract(ca);
  const showOn = step(0.001, u.uShow);
  const gph = Math.floor(u.uShowT * mix(0.25, 1.1, u.uShow) + showOn * (13.0 + Math.floor(u.uShowPh * 4.0) * 5.0 + u.uShowProg * 9.0));
  const top0 = 0.34 + 0.66 * h21(ci * 3.17 + 1.0, 4.2);
  const topS = 0.30 + 0.70 * h21(ci * 1.91 + gph * 1.37, 2.3);
  const top = mix(top0, topS, showOn);
  const colMask = sstep(0.07, 0.24, cu) * (1 - sstep(0.76, 0.93, cu));
  const vfall = (1 - sstep(top - 0.18, top, h)) * (0.30 + 0.70 * (1 - h));
  const stripe = 0.70 + 0.30 * Math.sin(cu * 18.849556 + ci * 1.7 + u.uShowT * 0.55);
  add(col, mainCol, colMask * vfall * stripe * 0.95);
  add(col, accCol, aaLine(Math.abs(yl + 68.0), 1.2, px) * 1.55);
  add(col, accCol, aaLine(Math.abs(yl - 68.0), 1.2, px) * 1.25);
  const sweep = Math.pow(0.5 + 0.5 * Math.cos(a * 3.0 - u.uShowT * 0.40 + u.uShowProg * 1.5707963), 14.0);
  const midBand = sstep(0.10, 0.30, h) * (1 - sstep(0.68, 0.90, h));
  add(col, mainCol, sweep * midBand * 0.75);
  add(col, accCol, sweep * sweep * sweep * midBand * u.uShow * 0.55);
  const cells = 72.0;
  const ga = (a + 3.14159265) / 6.2831853 * cells;
  const gi = Math.floor(ga), gu = fract(ga);
  const gh = (h - 0.12) / 0.22;
  const gOk = step(0.0, gh) * step(gh, 0.9999);
  const qx = gu * 3.0, qy = gh, qix = Math.floor(qx), qiy = Math.floor(qy), qfx = fract(qx), qfy = fract(qy);
  const bit = step(0.50, h21(gi * 7.31 + qix + gph * 1.37, qiy + 3.3));
  const cellW = (6.2831853 / cells) * 1400.0 / 3.0;
  const ax = clamp(px / Math.max(cellW * 0.60, 1.0), 0.05, 0.45);
  const ay = clamp(px / Math.max(31.0 * 0.60, 1.0), 0.05, 0.45);
  const bmx = sstep(0.0, ax, qfx) * (1 - sstep(1.0 - ax, 1.0, qfx));
  const bmy = sstep(0.0, ay, qfy) * (1 - sstep(1.0 - ay, 1.0, qfy));
  const inner = step(0.12, qfx) * step(qfx, 0.88) * step(0.12, qfy) * step(qfy, 0.88);
  const bcol = m3(accCol, mainCol, step(0.5, h21(gi * 2.7 + u.uShowProg * 3.0, 5.5)));
  add(col, bcol, bit * bmx * bmy * inner * gOk * (0.55 + 0.45 * fine) * (0.70 + 0.30 * Math.sin(u.uTime * 1.7 + gi * 0.6)));
  const uw = fract(u.uShowT * 0.16 + u.uShowPh);
  const waveY = -70.0 + 140.0 * uw, dwy = (yl - waveY) / 11.0;
  add(col, m3(white, progMain(u.uShowProg), 0.6), Math.exp(-dwy * dwy) * u.uShow * 0.85);
  const ign = Math.pow(0.5 + 0.5 * Math.cos(a * 2.0 - u.uShowT * 0.9 + u.uShowPh * 6.2831853), 8.0);
  add(col, progMain(u.uShowProg), ign * colMask * (0.30 + 0.70 * (1 - h)) * u.uShow * 1.10);
  const gq = Math.floor(u.uTime * 2.3);
  const glitch = step(h21(gq, 47.0), 0.05 + 0.22 * u.uStorm);
  const glAng = (h21(gq, 8.0) * 2.0 - 1.0) * 3.14159;
  const glBand = 1 - sstep(0.05, 0.11, Math.abs(((a - glAng + 3.14159265) % 6.2831853 + 6.2831853) % 6.2831853 - 3.14159265));
  const drop = 1 - 0.5 * glitch * glBand;
  const fl = (0.86 + 0.14 * Math.sin(u.uTime * 2.1) * Math.sin(u.uTime * 0.57 + 2.2)) * (1 - 0.25 * u.uStorm);
  const dt = duskTint(u.uDusk, u.uNight);
  const tint = [mix(1, 1.15, dt), mix(1, 0.80, dt), mix(1, 0.86, dt)];
  const k = u.uLevel * fl * drop * (1 + 0.6 * u.uShow);
  return [col[0] * tint[0] * k, col[1] * tint[1] * k, col[2] * tint[2] * k];
}

if (process.argv[1] && process.argv[1].endsWith('shader_cpu_ref.mjs')) {
  import('node:fs').then(fs => {
    const inp = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
    const out = { lowring: [], band: [] };
    for (const p of inp.lowring) out.lowring.push(lowringFS(p.r, p.a, p.vDist, p.u));
    for (const p of inp.band) out.band.push(bandFS(p.a, p.yl, p.vDist, p.u));
    fs.writeFileSync(process.argv[3], JSON.stringify(out));
    console.log(JSON.stringify({ n: inp.lowring.length + inp.band.length }));
  });
}
