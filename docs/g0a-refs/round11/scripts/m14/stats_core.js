// stats_core.js — m14 R11 in-page colourimetric ruler.
// Faithful JS port of the m13 stats10.py definitions (Rec.709 luma on 8-bit sRGB, clip/dark,
// three-band means, B/R, colour windows, hbar proxy).  Used both by the Node cross-check
// (scripts/check_stats_core.mjs vs stats10.py) and embedded in the --eval-after probes.
// computeStats(rgba: Uint8ClampedArray|Uint8Array, W, H, reuse?) -> plain object.
export function computeStats(d, W, H, reuse) {
  const N = W * H;
  let lum = reuse && reuse.lum && reuse.lum.length === N ? reuse.lum : new Float32Array(N);
  let tmp = reuse && reuse.tmp && reuse.tmp.length === N ? reuse.tmp : new Float32Array(N);
  const hrun = reuse && reuse.hrun && reuse.hrun.length === N ? reuse.hrun : new Int32Array(N);
  const vrun = reuse && reuse.vrun && reuse.vrun.length === N ? reuse.vrun : new Int32Array(N);
  if (reuse) { reuse.lum = lum; reuse.tmp = tmp; reuse.hrun = hrun; reuse.vrun = vrun; }
  hrun.fill(0); vrun.fill(0);
  let sum = 0, sr = 0, sg = 0, sb = 0, clipAny = 0, clipL = 0, dark = 0;
  for (let i = 0, j = 0; i < N; i++, j += 4) {
    const R = d[j], G = d[j + 1], B = d[j + 2];
    const L = 0.2126 * R + 0.7152 * G + 0.0722 * B;
    lum[i] = L; sum += L;
    sr += R; sg += G; sb += B;
    const mx = R > G ? (R > B ? R : B) : (G > B ? G : B);
    if (mx >= 250) clipAny++;
    if (L >= 250) clipL++;
    if (L <= 10) dark++;
  }
  const mean = sum / N;
  const y1 = Math.round(H / 3), y2 = Math.round((2 * H) / 3);
  let sTop = 0, sMid = 0, sBot = 0;
  for (let y = 0; y < y1; y++) { const row = y * W; for (let x = 0; x < W; x++) sTop += lum[row + x]; }
  for (let y = y1; y < y2; y++) { const row = y * W; for (let x = 0; x < W; x++) sMid += lum[row + x]; }
  for (let y = y2; y < H; y++) { const row = y * W; for (let x = 0; x < W; x++) sBot += lum[row + x]; }
  const top = sTop / (y1 * W), mid = sMid / ((y2 - y1) * W), bot = sBot / ((H - y2) * W);
  tmp.set(lum); tmp.sort();
  const mid_i = N >> 1;
  const median = (N & 1) ? tmp[mid_i] : 0.5 * (tmp[mid_i - 1] + tmp[mid_i]);
  const pct = (q) => { const pos = q * (N - 1), lo = Math.floor(pos), fr = pos - lo; return lo + 1 < N ? tmp[lo] + (tmp[lo + 1] - tmp[lo]) * fr : tmp[lo]; };
  const p5 = pct(0.05), p95 = pct(0.95);
  // colour windows (stats10.py PARAMS: cyan 160-210, magenta 275-335, amber 15-60, neon sat>=.45 val>=.55)
  let cy = 0, mg = 0, am = 0, ne = 0;
  for (let i = 0, j = 0; i < N; i++, j += 4) {
    const R = d[j], G = d[j + 1], B = d[j + 2];
    const mx = R > G ? (R > B ? R : B) : (G > B ? G : B);
    const mn = R < G ? (R < B ? R : B) : (G < B ? G : B);
    const ch = mx - mn;
    const sat = mx > 0 ? ch / mx : 0;
    const val = mx / 255;
    if (sat >= 0.45 && val >= 0.55) ne++;
    if (ch > 1e-6 && sat >= 0.22 && val >= 0.12) {
      let hue;
      if (mx === R) hue = (((G - B) / ch) % 6 + 6) % 6;
      else if (mx === G) hue = (B - R) / ch + 2;
      else hue = (R - G) / ch + 4;
      hue *= 60;
      if (hue >= 160 && hue < 210) cy++;
      else if (hue >= 275 && hue < 335) mg++;
      else if (hue >= 15 && hue < 60 && sat >= 0.28) am++;
    }
  }
  // hbar proxy: luma>=150, horizontal run >=24 px and >=2.5x vertical run
  for (let y = 0; y < H; y++) {
    const base = y * W; let x = 0;
    while (x < W) {
      if (lum[base + x] >= 150) {
        const s = x; while (x < W && lum[base + x] >= 150) x++;
        const len = x - s;
        for (let k = s; k < x; k++) hrun[base + k] = len;
      } else x++;
    }
  }
  for (let x = 0; x < W; x++) {
    let y = 0;
    while (y < H) {
      if (lum[y * W + x] >= 150) {
        const s = y; while (y < H && lum[y * W + x] >= 150) y++;
        const len = y - s;
        for (let k = s; k < y; k++) vrun[k * W + x] = len;
      } else y++;
    }
  }
  let nb = 0, thickSum = 0, thickMax = 0, lenSum = 0;
  for (let i = 0; i < N; i++) {
    if (lum[i] >= 150 && hrun[i] >= 24 && hrun[i] >= 2.5 * vrun[i]) {
      nb++; thickSum += vrun[i]; lenSum += hrun[i];
      if (vrun[i] > thickMax) thickMax = vrun[i];
    }
  }
  const r3 = (v) => Math.round(v * 1000) / 1000;
  return {
    mean: r3(mean), median: r3(median), p5: r3(p5), p95: r3(p95),
    clip_pct: r3(100 * clipL / N), clip_any_pct: r3(100 * clipAny / N), dark_pct: r3(100 * dark / N),
    top: r3(top), mid: r3(mid), bot: r3(bot), tbr: r3(top / Math.max(bot, 1e-6)),
    blue_red_ratio: r3(sb / Math.max(sr, 1e-6)), blue_green_ratio: r3(sb / Math.max(sg, 1e-6)),
    cyan_pct: r3(100 * cy / N), magenta_pct: r3(100 * mg / N), amber_pct: r3(100 * am / N), neon_pct: r3(100 * ne / N),
    hbar_share_pct: r3(100 * nb / N), hbar_mean_thick: r3(nb ? thickSum / nb : 0), hbar_max_thick: thickMax,
    hbar_mean_len: r3(nb ? lenSum / nb : 0),
  };
}
