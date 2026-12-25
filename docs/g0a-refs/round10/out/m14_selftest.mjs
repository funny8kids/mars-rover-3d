#!/usr/bin/env node
// m14 selftest — RED STARBASE Round 10 real-machine tuning deliverable check.
//   node out/selftest.mjs  -> prints one JSON line, exit 0 (all pass) / 1 (any fail).
// Checks:
//   A  deliverables exist (TUNING-R10.md, audits, 22 preview png+json, scripts)
//   B  sweep manifest: 22 shots, view split, all ok, evals applied, 1280x720 PNG headers
//   C  self-consistency: independent PNG decode of 8 shots -> mean/median/clip/T/B/B/R match
//      audits/sweep_stats.json; T/B budget arithmetic; 22 <= 22 budget
//   D  TUNING-R10.md required sections + key numbers (R9 baseline, final measured, R10 table,
//      re-verify commands, T/B/site_n risk statements)
//   E  reproducibility: re-run analyze.py + make_tuning_r10.py -> byte-identical outputs
//   F  determinism scan (no Math.random / Date in m14 scripts; shot9.mjs is the unmodified m13 copy)
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.dirname(HERE);
const REPO = path.resolve(OUT, '..', '..', '..');
const AUD = path.join(OUT, 'audits');
const PRE = path.join(OUT, 'previews');
const results = [];
let failed = 0;
function check(id, cond, detail) {
  results.push({ id, ok: !!cond, ...(detail !== undefined ? { detail } : {}) });
  if (!cond) failed++;
}
const sha = (buf) => crypto.createHash('sha256').update(buf).digest('hex');
const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));

// ── C helper: minimal PNG decoder (8-bit RGB / RGBA, non-interlaced)
function decodePng(file) {
  const b = fs.readFileSync(file);
  if (b.slice(0, 8).toString('latin1') !== '\x89PNG\r\n\x1a\n') throw new Error('not png');
  let off = 8, w = 0, h = 0, ct = 0, bd = 0, il = 0; const idat = [];
  while (off < b.length) {
    const len = b.readUInt32BE(off); const type = b.slice(off + 4, off + 8).toString('latin1');
    const data = b.slice(off + 8, off + 8 + len); off += 12 + len;
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); bd = data[8]; ct = data[9]; il = data[12]; }
    else if (type === 'IDAT') idat.push(data);
    else if (type === 'IEND') break;
  }
  if (bd !== 8 || il !== 0 || (ct !== 2 && ct !== 6)) throw new Error('unsupported png ct=' + ct + ' bd=' + bd + ' il=' + il);
  const bpp = ct === 6 ? 4 : 3, stride = w * bpp;
  const raw = zlib.inflateSync(Buffer.concat(idat));
  const px = Buffer.alloc(h * stride);
  let p = 0;
  for (let y = 0; y < h; y++) {
    const ft = raw[p++];
    for (let x = 0; x < stride; x++) {
      const v = raw[p++]; const a = x >= bpp ? px[y * stride + x - bpp] : 0;
      const up = y > 0 ? px[(y - 1) * stride + x] : 0;
      const c = (x >= bpp && y > 0) ? px[(y - 1) * stride + x - bpp] : 0;
      let o;
      if (ft === 0) o = v;
      else if (ft === 1) o = v + a;
      else if (ft === 2) o = v + up;
      else if (ft === 3) o = v + ((a + up) >> 1);
      else if (ft === 4) {
        const pp = a + up - c, pa = Math.abs(pp - a), pb = Math.abs(pp - up), pc = Math.abs(pp - c);
        o = v + (pa <= pb && pa <= pc ? a : (pb <= pc ? up : c));
      } else throw new Error('bad filter ' + ft);
      px[y * stride + x] = o & 255;
    }
  }
  return { w, h, bpp, px };
}
function pngStats(file) {
  const { w, h, bpp, px } = decodePng(file);
  const n = w * h; const lum = new Float32Array(n);
  let sr = 0, sg = 0, sb = 0, clipAny = 0, tSum = 0, bSum = 0;
  const tEnd = Math.round(h / 3), bStart = Math.round(h * 2 / 3);
  let tN = 0, bN = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = (y * w + x) * bpp, r = px[i], g = px[i + 1], bl = px[i + 2];
      const l = 0.2126 * r + 0.7152 * g + 0.0722 * bl; lum[y * w + x] = l;
      sr += r; sg += g; sb += bl;
      if (Math.max(r, g, bl) >= 250) clipAny++;
      if (y < tEnd) { tSum += l; tN++; } else if (y >= bStart) { bSum += l; bN++; }
    }
  }
  const sorted = Float32Array.from(lum).sort();
  const med = n % 2 ? sorted[(n - 1) >> 1] : (sorted[n / 2 - 1] + sorted[n / 2]) / 2;
  let sum = 0; for (let i = 0; i < n; i++) sum += lum[i];
  return {
    w, h, mean: sum / n, median: med, clip_any_pct: 100 * clipAny / n,
    T: tSum / tN, B: bSum / bN, 'T/B': (tSum / tN) / (bSum / bN),
    B_R: (sb / n) / Math.max(sr / n, 1e-6),
  };
}
const near = (a, b, tol) => typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) <= tol;

// ── A: deliverables
const required = [
  'out/TUNING-R10.md', 'scripts/m14lib.py', 'scripts/jobs_r10.py', 'scripts/run_jobs.py',
  'scripts/analyze.py', 'scripts/make_tuning_r10.py', 'scripts/shot9.mjs', 'scripts/stats.py',
  'scripts/final_cfg.json', 'audits/sweep_stats.json', 'audits/sensitivity.json',
  'audits/sensitivity.csv', 'audits/final_vs_r9.json', 'audits/tb_budget.json',
  'audits/r9_baseline_stats.json', 'audits/base10_crosscheck.json', 'audits/sweep_manifest.json',
];
for (const f of required) check('A:exists:' + f, fs.existsSync(path.join(OUT, f)));

const SW = readJson(path.join(AUD, 'sweep_stats.json'));
const SENS = readJson(path.join(AUD, 'sensitivity.json'));
const FIN = readJson(path.join(AUD, 'final_vs_r9.json'));
const TB = readJson(path.join(AUD, 'tb_budget.json'));
const R9 = readJson(path.join(AUD, 'r9_baseline_stats.json'));
const B10 = readJson(path.join(AUD, 'base10_crosscheck.json'));
const md = fs.readFileSync(path.join(OUT, 'out/TUNING-R10.md'), 'utf8');
const NAMES = ['s_base', 's_exp044', 's_exp054', 's_glow070', 's_glow100', 'h_glow070', 's_fogS090', 's_fogS110',
  's_fogC065', 's_warm1', 's_warm2', 's_fillRatio', 's_wet020', 's_wetRefl19', 's_postS060', 's_postS035',
  'storm_lift080', 'diag_nosky', 'final_start', 'final_hub', 'final_site_e', 'final_storm'];

// ── B: manifest
check('B:shot_count==22', NAMES.length === 22 && Object.keys(SW).length === 22, { n: Object.keys(SW).length });
const split = { start: 0, hub: 0, site_e: 0 };
let stormN = 0, allOk = true, evalsOk = true, pngOk = true, jsonOk = true;
for (const n of NAMES) {
  const x = SW[n];
  if (!x) { allOk = false; continue; }
  if (x.storm) stormN++; else split[x.view] = (split[x.view] || 0) + 1;
  const jp = path.join(PRE, n + '.json'), pp = path.join(PRE, n + '.png');
  if (!fs.existsSync(jp) || !fs.existsSync(pp)) { allOk = false; continue; }
  const j = readJson(jp);
  if (!j.ok) jsonOk = false;
  if (!(j.info.evals || []).every(e => e.ok)) evalsOk = false;
  for (const e of (j.info.evals || [])) {
    if (e.value && typeof e.value === 'object' && 'uGlowW' in e.value) {
      // echo back what the eval wrote
      const want = x.cfg || {};
      if ('exposure_mul' in want && !near(e.value.uExposure, want.exposure_mul / 0.5, 1e-6)) evalsOk = false;
      if ('glowW' in want && !near(e.value.uGlowW, want.glowW, 1e-6)) evalsOk = false;
      if ('postSplit' in want && !near(e.value.splitS, want.postSplit, 1e-6)) evalsOk = false;
    }
  }
  // PNG header dims
  const b = fs.readFileSync(pp);
  if (b.readUInt32BE(16) !== 1280 || b.readUInt32BE(20) !== 720) pngOk = false;
  if (b.length < 100000) pngOk = false;
}
check('B:all_shots_present', allOk);
check('B:view_split_17_2_1_2storm', split.start === 17 && split.hub === 2 && split.site_e === 1 && stormN === 2, { split, stormN });
check('B:all_json_ok', jsonOk);
check('B:all_evals_ok', evalsOk);
check('B:all_png_1280x720_ge100k', pngOk);
check('B:storm_shots_stormF>0.9', SW.storm_lift080.envState.stormF > 0.9 && SW.final_storm.envState.stormF > 0.9);
check('B:clear_shots_nightF==1_stormF==0', ['s_base', 'final_start', 'final_hub', 'final_site_e'].every(n => SW[n].envState.nightF === 1 && SW[n].envState.stormF === 0));

// ── C: independent PNG decode vs sweep_stats.json
const cmp = ['s_base', 's_exp044', 's_glow070', 'h_glow070', 's_postS060', 'final_start', 'final_hub', 'final_site_e', 'final_storm'];
for (const n of cmp) {
  const s = pngStats(path.join(PRE, n + '.png'));
  const st = SW[n].stats;
  const ok = s.w === 1280 && s.h === 720 && near(s.mean, st.mean, 0.02) && near(s.median, st.median, 0.02) &&
    near(s.clip_any_pct, st.clip_any_pct, 0.01) && near(s.T, st.T, 0.02) && near(s.B, st.B, 0.02) &&
    near(s['T/B'], st['T/B'], 0.001) && near(s.B_R, st['B/R'], 0.003);
  check('C:png_decode_matches_stats:' + n, ok, { js: { mean: +s.mean.toFixed(3), median: +s.median.toFixed(3), TB: +s['T/B'].toFixed(4), BR: +s.B_R.toFixed(4) }, py: { mean: st.mean, median: st.median, TB: st['T/B'], BR: st['B/R'] } });
}
// T/B budget arithmetic
for (const v of ['start', 'hub', 'site_e']) {
  const x = TB[v];
  check('C:tb_budget:' + v, near(x.dT_needed, 1.15 * x.B - x.T, 0.06) && near(x.dB_needed, x.T / 1.15 - x.B, 0.06) && x['T/B'] > 1.15);
}
check('C:tb_budget_keys', !!(TB.start && TB.hub && TB.site_e && TB.sky_hide_diag));
check('C:sky_hide_top_delta_small', Math.abs(TB.sky_hide_diag.delta.T) < 1.5 && TB.sky_hide_diag.base.T > 60, TB.sky_hide_diag.delta);
// finals verdicts: B/R & median & clip & hbar pass on R9 tree, T/B fails, storm 35.9<38
const fs_ = FIN.final_start.final, fh = FIN.final_hub.final, fe = FIN.final_site_e.final, fst = FIN.final_storm.final;
check('C:final_start_BR<=2.1', fs_['B/R'] <= 2.10 && fs_.median <= 50 && fs_.clip_any_pct < 1.2 && fs_.hbar <= 3.5 && fs_.hbar_thick <= 10);
check('C:final_hub_BR<=2.1', fh['B/R'] <= 2.10 && fh.median <= 50 && fh.clip_any_pct < 1.2 && fh.hbar <= 3.5 && fh.hbar_thick <= 10);
check('C:final_site_e_BR<=2.1', fe['B/R'] <= 2.10 && fe.median <= 50 && fe.clip_any_pct < 1.2 && fe.hbar <= 3.5 && fe.hbar_thick <= 10);
check('C:final_TB_fails_target', fs_['T/B'] > 1.15 && fh['T/B'] > 1.15 && fe['T/B'] > 1.15);
check('C:final_storm_35_36_below_38', fst.median > 35.5 && fst.median < 36.5 && fst.median < 38);
check('C:control_within_noise', (() => {
  const c = SENS.control_s_base_vs_r9_start;
  return Math.abs(c.mean.delta) <= 0.7 && Math.abs(c.median.delta) <= 0.7 && Math.abs(c['T/B'].delta) <= 0.03 && Math.abs(c['B/R'].delta) <= 0.04;
})(), SENS.control_s_base_vs_r9_start);
check('C:base10_crosscheck_start_within_noise', (() => {
  const s = SW.s_base.stats, b = B10.views.start;
  return Math.abs(s.mean - b.mean) <= 0.7 && Math.abs(s.median - b.median) <= 0.7 && Math.abs(s['T/B'] - b['T/B']) <= 0.03 && Math.abs(s['B/R'] - b['B/R']) <= 0.04;
})());
// R9 baseline stats sanity vs documented R9 numbers
check('C:r9_baseline_numbers', near(R9.start.mean, 58.52, 0.02) && near(R9.start.median, 47.99, 0.02) && near(R9.hub['band_ratios'].top_over_bottom, 1.85, 0.01) && near(R9.storm.median, 30.37, 0.02));

// ── D: TUNING-R10.md content
const must = [
  '# TUNING-R10', '## 1. 方法与口径', '## 2. R9 真机问题', '## 3. 真机敏感度表',
  '## 4. 专章：为什么 R9 树上的运行时旋钮拉不动 T/B', '## 5. 专章：site_n / site_w median',
  '## 6. R10 推荐默认值表', '## 7. 判据达标预测', '## 8. 复验命令', '## 9. 遗留 / 未做', '## 附录 A：22 张清单',
];
for (const m of must) check('D:section:' + m, md.includes(m));
const mustTxt = [
  '0.44', 'stormLift', '1.6', 'nightKeyWarm', 'nightFillWarm', 'uGlowW', 'fogScale', 'fogColorMul',
  'uToneW', 'uWarmW', 'uToeW', 'uCloud', 'uDomeH', 'wetness', 'refl', 'show_beams', 'mega_sky_crown',
  'run_jobs.py', 'selftest.mjs', 'shot9.mjs', '2.45→2.04', '1.59 / 1.94 / 1.54', '35.9', '≤1.15', '不达标',
  'diag_nosky', '12.0%', '17.0%', 'site_n', 'site_w', '22 张',
];
for (const t of mustTxt) check('D:text:' + t, md.includes(t));
// numbers embedded must equal the audits data (no transcription drift)
const fstartTxt = `med **${FIN.final_start.final.median.toFixed(2)}** / B/R **${FIN.final_start.final['B/R'].toFixed(2)}** / T/B **${FIN.final_start.final['T/B'].toFixed(2)}**`;
check('D:final_start_numbers_in_md', md.includes(fstartTxt), fstartTxt);
const fhubTxt = `med **${FIN.final_hub.final.median.toFixed(2)}** / B/R **${FIN.final_hub.final['B/R'].toFixed(2)}** / T/B **${FIN.final_hub.final['T/B'].toFixed(2)}**`;
check('D:final_hub_numbers_in_md', md.includes(fhubTxt), fhubTxt);
check('D:storm_final_in_md', md.includes(FIN.final_storm.final.median.toFixed(2)));
check('D:recommended_main_exposure_044', /main\.js.*0\.44/s.test(md) && /夜间曝光乘子/.test(md));
check('D:stormLift_16', /stormLift.*1\.6|1\.6.*stormLift/s.test(md));
check('D:table_rows_landing', ['**m1**', '**m2**', '**m6**', '**m7**', '**m10**'].every(k => md.includes(k)));
check('D:shot_count_line', md.includes('共 **22 张**') && md.includes('≤22 张'));

// ── E: reproducibility (re-run generators, compare sha)
const shaBefore = {
  md: sha(fs.readFileSync(path.join(OUT, 'out/TUNING-R10.md'))),
  sens: sha(fs.readFileSync(path.join(AUD, 'sensitivity.json'))),
  fin: sha(fs.readFileSync(path.join(AUD, 'final_vs_r9.json'))),
  tb: sha(fs.readFileSync(path.join(AUD, 'tb_budget.json'))),
  csv: sha(fs.readFileSync(path.join(AUD, 'sensitivity.csv'))),
};
for (const sc of ['scripts/analyze.py', 'scripts/make_tuning_r10.py']) {
  const r = spawnSync('python3', [path.join(OUT, sc)], { cwd: OUT, encoding: 'utf8', env: { ...process.env, PYTHONHASHSEED: '0' } });
  check('E:rerun:' + sc, r.status === 0, r.status === 0 ? undefined : (r.stderr || '').slice(-200));
}
const shaAfter = {
  md: sha(fs.readFileSync(path.join(OUT, 'out/TUNING-R10.md'))),
  sens: sha(fs.readFileSync(path.join(AUD, 'sensitivity.json'))),
  fin: sha(fs.readFileSync(path.join(AUD, 'final_vs_r9.json'))),
  tb: sha(fs.readFileSync(path.join(AUD, 'tb_budget.json'))),
  csv: sha(fs.readFileSync(path.join(AUD, 'sensitivity.csv'))),
};
check('E:deterministic_outputs', JSON.stringify(shaBefore) === JSON.stringify(shaAfter));

// ── F: determinism scan
for (const f of ['m14lib.py', 'jobs_r10.py', 'run_jobs.py', 'analyze.py', 'make_tuning_r10.py']) {
  const t = fs.readFileSync(path.join(OUT, 'scripts', f), 'utf8').replace(/#.*$/gm, '');
  // time.time() is only used for per-shot wall-clock logging in m14lib/run_jobs (never feeds an output)
  const timerOk = (f === 'm14lib.py' || f === 'run_jobs.py');
  const bad = /Math\.random|\bDate\b|random\.|datetime/.test(t) || (!timerOk && /time\.time\(\)/.test(t));
  check('F:no_random_or_date:' + f, !bad);
}
const shotSrc = fs.readFileSync(path.join(OUT, 'scripts/shot9.mjs'));
const refShot = path.join(REPO, '.ultramath/smy2mscs2/m13/scripts/shot9.mjs');
check('F:shot9_is_unmodified_m13_copy', fs.existsSync(refShot) && sha(shotSrc) === sha(fs.readFileSync(refShot)));
// every non-control shot has an eval recorded; s_base has none
check('F:s_base_no_eval', (SW.s_base.evals || []).length === 0);
check('F:eval_shots_have_eval', NAMES.filter(n => n !== 's_base' && n !== 'diag_nosky').every(n => (SW[n].evals || []).length >= 1));
check('F:diag_nosky_sky_hidden', JSON.stringify(SW.diag_nosky.evals[0].value).includes('"skyVisible":false'));

// ── summary
const out = {
  tool: 'm14/selftest.mjs', round: 10, status: failed === 0 ? 'PASS' : 'FAIL',
  checks: results.length, passed: results.length - failed, failed,
  shots: NAMES.length, md_bytes: Buffer.byteLength(md),
  final: {
    start: { median: fs_.median, BR: fs_['B/R'], TB: fs_['T/B'], clip: fs_.clip_any_pct, hbar: fs_.hbar },
    hub: { median: fh.median, BR: fh['B/R'], TB: fh['T/B'], clip: fh.clip_any_pct },
    site_e: { median: fe.median, BR: fe['B/R'], TB: fe['T/B'], clip: fe.clip_any_pct },
    storm: { median: fst.median, mean: fst.mean, BR: fst['B/R'], TB: fst['T/B'] },
  },
  failures: results.filter(r => !r.ok),
};
console.log(JSON.stringify(out));
process.exit(failed === 0 ? 0 : 1);
