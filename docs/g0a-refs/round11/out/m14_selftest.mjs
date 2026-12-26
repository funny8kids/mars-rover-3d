#!/usr/bin/env node
// selftest.mjs — m14 R11 deliverables self-check (Node only, no Chrome).
// Validates the audits/*.json aggregation and that out/TUNING-R11.md carries the measured numbers.
// Exit 0 + prints JSON {ok:true, checks:N}; exit 1 lists the failed checks.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const fails = [];
let checks = 0;
const ok = (cond, msg) => { checks++; if (!cond) fails.push(msg); };
const J = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const near = (a, b, tol) => Math.abs(a - b) <= tol;

const MF = J('audits/manifest.json');
const SW = J('audits/sweep_stats.json');
const RP = J('audits/r10_baseline_repro.json');
const FV = J('audits/final_validation.json');
const SD = J('audits/storm_dusk.json');
const FW = J('audits/show_fireworks.json');
const SC = J('audits/stats_core_check.json');
const MD = fs.readFileSync(path.join(ROOT, 'out/TUNING-R11.md'), 'utf8');

// 1. manifest + PNG budget
ok(MF.n <= 24 && MF.n >= 20, `manifest run count ${MF.n} within budget (<=24)`);
for (const m of MF.runs) {
  const pp = path.join(ROOT, m.png), jp = path.join(ROOT, m.json);
  ok(fs.existsSync(pp) && fs.statSync(pp).size > 100000, `png exists+size ${m.name}`);
  ok(fs.existsSync(jp), `json exists ${m.name}`);
}
ok(MF.runs.some(m => m.name === 'sw_show_A') && MF.runs.some(m => m.name === 'sw_show_B'), 'show runs present');
ok(MF.runs.some(m => m.name === 'sw_storm') && MF.runs.some(m => m.name === 'sw_dusk'), 'storm/dusk runs present');
for (const v of ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']) {
  ok(MF.runs.some(m => m.name === 'fin_' + v && m.view === v), 'fin run ' + v);
}

// 2. sweep stats sanity
ok(Object.keys(SW).length >= 14, `sweep count ${Object.keys(SW).length} >= 14`);
for (const [name, e] of Object.entries(SW)) {
  const b = e.inpage_base;
  for (const k of ['mean', 'median', 'top', 'bot', 'tbr', 'blue_red_ratio', 'clip_any_pct', 'hbar_share_pct']) {
    ok(Number.isFinite(b[k]), `${name} base.${k} finite`);
  }
  ok(Object.keys(e.variants).length >= 1 || /^sw_show/.test(name), `${name} has variants`);
  for (const [vn, v] of Object.entries(e.variants)) {
    ok(Number.isFinite(v.mean) && Number.isFinite(v.median), `${name}.${vn} finite`);
    ok(v.delta && Number.isFinite(v.delta.tbr), `${name}.${vn}.delta finite`);
  }
}
// key sensitivities measured
ok(SW.sw_start.variants.abl_all.delta.top < -30, 'abl_all top delta < -30');
ok(SW.sw_start.variants.abl_neon.delta.top < -20, 'abl_neon top delta < -20');
ok(SW.sw_start.variants.m3top_w100.delta.tbr < -0.35, 'm3top_w100 start dT/B < -0.35');
ok(SW.sw_hub.variants.m3top_w100.delta.tbr < -0.40, 'm3top_w100 hub dT/B < -0.40');
ok(SW.sw_site_e.variants.m3top_w100.delta.tbr < -0.30, 'm3top_w100 site_e dT/B < -0.30');
ok(SW.sw_site_e.variants.abl_ads.delta.top < -9, 'site_e abl_ads top delta < -9');
ok(SW.sw_site_n.variants.crystal_0.delta.mean === 0 || Math.abs(SW.sw_site_n.variants.crystal_0.delta.mean) < 0.01, 'crystal emissive has no effect on site_n');
ok(SW.sw_site_n.variants.hideWet.delta.median < -1.5, 'wet layer contributes > 1.5 to site_n median');
ok(SW.sw3_site_n.variants.diag_hideTerrain.delta.bot < -5, 'terrain dominates site_n bottom band');
ok(SW.sw2_site_n.variants.exp_90.delta.median < -5, 'exp 0.90 site_n dMedian < -5');
ok(SW.sw2_site_n.variants.toneW_50.delta.blue_red_ratio < -0.25, 'toneW 0.5 site_n dB/R < -0.25');
ok(SW.sw_start.variants.skyCloud_0.delta.top > 4, 'uCloud 0 brightens start top by > 4');
ok(SW.sw_start.variants.fogS_150.delta.top < -5, 'fogScale 1.5 start top < -5');

// 3. baseline reproduction vs r10f
for (const v of ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w']) {
  const r = RP[v];
  ok(!!r, 'repro ' + v);
  if (!r) continue;
  const tol = r.source === 'canvas_inpage' ? 2.0 : 1.0;
  ok(Math.abs(r.delta.mean) <= tol && Math.abs(r.delta.median) <= tol, `baseline repro ${v} within ${tol} luma`);
}

// 4. F3 final validation
const c = FV.candidate;
ok(c && c.megAll === 0.75 && c.exp === 0.86 && c.toneW === 0.25 && c.warmW === 2, 'F3 candidate levers recorded');
ok(c && c.m3top.w === 1 && c.envTune.nightKeyWarm === 1 && c.envTune.nightFillWarm === 1 && c.sky.uCloud === 1.3 && c.sky.uDomeH === 0.8, 'F3 candidate secondary levers');
let sumMean = 0, sumMed = 0, maxMed = -1, maxClip = -1, maxBR = -1;
const V6 = ['start', 'hub', 'site_n', 'site_s', 'site_e', 'site_w'];
for (const v of V6) {
  const w = FV.views[v];
  ok(!!w, 'final view ' + v);
  for (const [k, val] of Object.entries(w.verdict)) ok(val === true, `F3 verdict ${v}.${k}`);
  sumMean += w.png.mean; sumMed += w.png.median;
  maxMed = Math.max(maxMed, w.png.median); maxClip = Math.max(maxClip, w.png.clip_any_pct); maxBR = Math.max(maxBR, w.png.blue_red_ratio);
}
ok(near(sumMean / 6, FV.summary.f3_mean, 0.01), 'f3_mean recompute');
ok(near(sumMed / 6, FV.summary.f3_median, 0.01), 'f3_median recompute');
ok(near(maxMed, FV.summary.f3_median_max, 0.001) && maxMed <= 50, 'f3 median max <= 50');
ok(maxClip < 1.2, 'f3 clip max < 1.2');
ok(maxBR <= 2.1, 'f3 B/R all <= 2.1');
ok(FV.summary.f3_mean <= 46, 'f3 six-view mean <= 46');
ok(near(FV.views.site_n.png.median, 49.103, 0.01), 'site_n F3 median 49.10');
ok(near(FV.views.site_n.png.blue_red_ratio, 2.060, 0.005), 'site_n F3 B/R 2.060');
ok(near(FV.views.hub.png.tbr, 1.036, 0.005), 'hub F3 T/B 1.036');
ok(near(FV.views.start.png.tbr, 0.9951, 0.005), 'start F3 T/B 0.995');
ok(near(FV.views.site_e.png.tbr, 0.9936, 0.005), 'site_e F3 T/B 0.994');
// component decomposition
const cne = FV.views.site_n.components.F3_noexp.stats, cnt = FV.views.site_n.components.F3_notone.stats;
ok(cne.median > 50 && FV.views.site_w.components.F3_noexp.stats.median > 50, 'F3_noexp leaves site_n/site_w median > 50');
ok(cnt.blue_red_ratio > 2.3, 'F3_notone site_n B/R > 2.3 (night tone key needed)');

// 5. storm / dusk
const st = SD.sw_storm;
ok(st.variants.exp_86.delta.median < -4, 'storm exp_86 dMedian < -4');
ok(st.variants.F3_storm.stats.median < 38 && st.variants.F3_storm_noexp.stats.median > 38, 'storm: F3 fails, F3_noexp passes');
ok(Math.abs(st.variants.megAll_75.delta.median) < 0.3, 'storm megAll has ~no effect');
ok(st.r10f.median > 38, 'r10f storm median > 38');
const du = SD.sw_dusk;
ok(du.variants.wet_25.delta.median < -0.9 && du.variants.wet_25.delta.median > -1.2, 'dusk wet_25 dMedian ~ -1.03');
ok(Math.abs(du.variants.warmW_200.delta.mean) < 0.2 && Math.abs(du.variants.skyCloud_130.delta.mean) < 0.2, 'dusk warmW/cloud safe');
ok(Math.abs(du.r10f.mean - du.png.mean) < 1.0, 'dusk PNG matches r10f');

// 6. show / fireworks
const vis = FW.fireworks_visibility;
ok(vis.fw_counts.draws === 1 && vis.fw_counts.tris === 6504 && vis.fw_counts.tris <= 8000, 'fireworks 1 draw / 6504 tris');
ok(near(vis.diff_vs_fw_off.pct_pixels_ge_8_luma, 1.768, 0.001), 'fireworks visibility 1.768% pixels >=8');
ok(vis.diff_vs_fw_off.pct_pixels_ge_24_luma > 0.1 && vis.diff_vs_fw_off.max_abs_luma > 100, 'fireworks bright peaks');
for (const n of ['sw_show_A', 'sw_show_B']) {
  ok(FW[n] && FW[n].fwCounts && FW[n].fwCounts.draws === 1 && FW[n].fwCounts.tris === 6504, n + ' fw counts');
  ok(FW[n] && FW[n].png && FW[n].png.mean > 30 && FW[n].png.mean < 55, n + ' png mean sane');
}
ok(FW.sw_show_B.png.magenta_pct > FW.sw_show_A.png.magenta_pct && FW.sw_show_B.png.cyan_pct < FW.sw_show_A.png.cyan_pct, 'program B is more magenta / less cyan than A');
ok(FW.option_b_no_exposure.summary.median_over_50.length === 2 && FW.option_b_no_exposure.summary.mean_mean <= 46, 'option B: only 2 medians fail, mean passes');

// 7. stats ruler cross-check + doc consistency
ok(SC.ok === true && SC.images.start.ok && SC.images.site_n.ok && SC.images.start.worstAbsDiff <= 0.001 && SC.images.site_n.worstAbsDiff <= 0.001, 'stats_core vs stats10 <= 0.001');
for (const s of ['F3', '49.10', '2.060', '39.163', '1.036', '0.995', '6504', 'uToneWN', 'stormLift', '选项 B', '复验命令', 'nightHeightFog', '1.768', 'TUNING-R11']) {
  ok(MD.includes(s), 'TUNING-R11.md contains ' + JSON.stringify(s));
}
ok(MD.length > 20000, 'TUNING-R11.md size ' + MD.length);

const out = { ok: fails.length === 0, checks, failed: fails.slice(0, 20), manifest_runs: MF.n, sweeps: Object.keys(SW).length,
  f3: FV.summary, fw_pct8: vis.diff_vs_fw_off.pct_pixels_ge_8_luma };
fs.writeFileSync(path.join(ROOT, 'audits/selftest.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify(out));
process.exit(fails.length === 0 ? 0 : 1);
