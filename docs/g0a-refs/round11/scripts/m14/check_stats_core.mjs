#!/usr/bin/env node
// check_stats_core.mjs — Node cross-check of scripts/stats_core.js against m13 stats10.py.
// Usage: node scripts/check_stats_core.mjs <img.rgba> <W> <H> <stats10_one.json> [name]
import fs from 'node:fs';
import { computeStats } from './stats_core.js';

const [rawPath, Ws, Hs, refPath, name] = process.argv.slice(2);
const W = +Ws, H = +Hs;
const raw = new Uint8Array(fs.readFileSync(rawPath));
const s = computeStats(raw, W, H);
const refAll = JSON.parse(fs.readFileSync(refPath, 'utf8'));
const ref = refAll.images ? Object.values(refAll.images)[0] : refAll;
const pairs = [
  ['mean', s.mean, ref.mean], ['median', s.median, ref.median],
  ['clip_pct', s.clip_pct, ref.clip_pct], ['clip_any_pct', s.clip_any_pct, ref.clip_any_pct],
  ['dark_pct', s.dark_pct, ref.dark_pct],
  ['top', s.top, ref.bands.top.mean], ['mid', s.mid, ref.bands.mid.mean], ['bot', s.bot, ref.bands.bottom.mean],
  ['tbr', s.tbr, ref.band_ratios.top_over_bottom],
  ['blue_red_ratio', s.blue_red_ratio, ref.blue_red_ratio],
  ['cyan_pct', s.cyan_pct, ref.cyan.pct], ['magenta_pct', s.magenta_pct, ref.magenta.pct],
  ['amber_pct', s.amber_pct, ref.amber.pct], ['neon_pct', s.neon_pct, ref.neon.pct],
  ['hbar_share_pct', s.hbar_share_pct, ref.hbar.share_pct],
  ['hbar_mean_thick', s.hbar_mean_thick, ref.hbar.mean_thick_px],
  ['hbar_max_thick', s.hbar_max_thick, ref.hbar.max_thick_px],
];
let worst = 0;
for (const [k, a, b] of pairs) {
  const d = Math.abs(a - b);
  if (d > worst) worst = d;
  const flag = d > (Math.abs(b) > 1 ? 0.01 * Math.abs(b) : 0.01) ? '  MISMATCH' : '';
  console.log(`${String(k).padEnd(18)} js=${String(a).padEnd(10)} py=${String(b).padEnd(10)} d=${d.toFixed(4)}${flag}`);
}
console.log(JSON.stringify({ name: name || rawPath, ok: worst <= 0.02, worstAbsDiff: +worst.toFixed(5) }));
process.exit(worst <= 0.02 ? 0 : 1);
