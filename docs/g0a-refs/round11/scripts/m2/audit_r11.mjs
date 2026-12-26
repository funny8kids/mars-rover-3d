#!/usr/bin/env node
// m2 R11 audit generator (real GLBs + m12 festival kit): glow probe, festival probe, perf table.
// Writes audits/glow_probe.json, audits/festival_probe.json, audits/perf_table.json.
import * as THREE from 'three';
import fs from 'node:fs';
import path from 'node:path';
import { loadCandidate, OUT, ROOT } from './_glb.mjs';
const A = path.join(OUT, 'audits');
fs.mkdirSync(A, { recursive: true });
const R10 = await loadCandidate(path.join(ROOT, 'src', 'world', 'megacity.js'));
const V6 = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const near = (a, b, eps = 1e-9) => Math.abs(a - b) <= eps;

// ── glow probe ────────────────────────────────────────────────────────────────────────────────
{
  const mg = await V6.createMegacity(new THREE.Scene(), {});
  const mats = mg.materials.filter((m) => /^(neon_|mega_windows|mega_ads)/.test(m.name || ''));
  const base = mats.map((m) => ({ name: m.name, rgb: m.emissive.toArray(), ei: m.emissiveIntensity }));
  const snap = () => mats.map((m) => m.emissive.toArray());
  const exactBase = () => mats.every((m, i) => m.emissive.toArray().every((v, c) => v === base[i].rgb[c]));
  const out = { tool: 'm2/scripts/audit_r11.mjs', glowGroups: V6.GLOW_GROUPS, tuneKeys: V6.GLOW_TUNE_KEYS, tuneDefault: V6.GLOW_TUNE_DEFAULT, glowDusk: V6.GLOW_DUSK, planDefault: V6.DEFAULT_PLAN.nightGlow, materials: base.length, emissiveIntensityTouched: false };
  mg.update(0, 0, null, { nightF: 1, duskF: 0, stormF: 0 });
  out.defaultNightNoop = exactBase() && mg.nightGlow.writes === 0;
  const tbl = { glowWindows: 0.72, glowAds: 0.78, glowCyan: 0.80, glowMagenta: 0.88, glowAmber: 0.86, glowWhite: 0.80, glowRed: 0.88 };
  mg.setNightGlow(tbl);
  mg.update(0, 0, null, { nightF: 1, duskF: 0, stormF: 0 });
  out.recommendedTable = tbl;
  out.recommendedScale = JSON.parse(JSON.stringify(mg.nightGlow.scale));
  out.recommendedWeight = mg.nightGlow.weight;
  out.huePreserved = mats.every((m, i) => {
    const e = m.emissive.toArray(), b = base[i].rgb;
    if (b[0] > 0.01) { if (!near(e[1] / e[0], b[1] / b[0], 1e-6)) return false; if (!near(e[2] / e[0], b[2] / b[0], 1e-6)) return false; }
    else if (b[2] > 0.01 && !near(e[1] / e[2], b[1] / b[2], 1e-6)) return false;
    return true;
  });
  out.appliedMaxErr = Math.max(...mats.flatMap((m, i) => m.emissive.toArray().map((v, c) => Math.abs(v - base[i].rgb[c] * mg.nightGlow.scale[groupOf(m.name)]))));
  function groupOf(n) { return n === 'mega_windows' ? 'windows' : n === 'mega_ads' ? 'ads' : n.replace('neon_', ''); }
  out.emissiveIntensityUnchanged = mats.every((m, i) => m.emissiveIntensity === base[i].ei);
  const eiBefore = mats.map((m) => m.emissiveIntensity);
  mg.update(0, 0, null, { nightF: 1, duskF: 0, stormF: 0.93 });
  out.stormNightWeight = mg.nightGlow.weight;
  out.stormIntensityUntouched = mats.every((m, i) => m.emissiveIntensity === eiBefore[i]);
  mg.update(0, 0, null, { nightF: 0.502, duskF: 0.72, stormF: 0 });
  out.duskWeight = mg.nightGlow.weight;
  out.duskExactRestore = exactBase();
  mg.update(0, 0, null, { nightF: 0, duskF: 0, dayF: 1 });
  out.dayWeight = mg.nightGlow.weight;
  out.dayExactRestore = exactBase();
  out.gateCurve = [0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3].map((d) => +V6.nightGlowWeight(1, d).toFixed(5));
  out.gateByNightF = [0, 0.25, 0.5, 0.75, 1].map((n) => +V6.nightGlowWeight(n, 0).toFixed(5));
  out.statsGlow = mg.stats.glow;
  out.nightGlowState = JSON.parse(JSON.stringify(mg.nightGlow));
  mg.dispose();
  out.disposeRestoresBase = exactBase();
  fs.writeFileSync(path.join(A, 'glow_probe.json'), JSON.stringify(out, null, 1));
  console.log('glow_probe:', JSON.stringify({ defaultNightNoop: out.defaultNightNoop, huePreserved: out.huePreserved, appliedMaxErr: out.appliedMaxErr, duskExact: out.duskExactRestore, dayExact: out.dayExactRestore, gateCurve: out.gateCurve, recom: out.recommendedScale }));
}

// ── festival probe ─────────────────────────────────────────────────────────────────────────────
{
  const L = V6.computeRound8Layout(V6.DEFAULT_PLAN);
  const hiSpecs = V6.computeFestivalMounts(V6.DEFAULT_PLAN, L);
  const mg = await V6.createMegacity(new THREE.Scene(), {});
  const mgStd = await V6.createMegacity(new THREE.Scene(), { quality: 'std' });
  const anc = Object.fromEntries(mg.anchors.filter((a) => a.name.startsWith('festival_')).map((a) => [a.name, a]));
  const out = {
    tool: 'm2/scripts/audit_r11.mjs', asset: V6.FESTIVAL_ASSET, nodes: V6.FESTIVAL_NODE_NAMES,
    anchorsMeta: V6.FESTIVAL_ANCHORS, table: V6.FESTIVAL_MOUNT_TABLE,
    hi: { specs: hiSpecs.length, placed: mg.festivalMounts.length, stats: mg.stats.festival, mounts: mg.festivalMounts },
    std: { specs: mgStd.stats.festival.expected, placed: mgStd.festivalMounts.length, stats: mgStd.stats.festival, mounts: mgStd.festivalMounts },
    anchors: Object.values(anc).map((a) => ({ ...a })),
  };
  fs.writeFileSync(path.join(A, 'festival_probe.json'), JSON.stringify(out, null, 1));
  console.log('festival_probe:', JSON.stringify({ hi: mg.stats.festival.byNode, hiTris: mg.stats.festival.tris, std: mgStd.stats.festival.byNode, stdTris: mgStd.stats.festival.tris, anchors: Object.keys(anc).length }));
}

// ── perf table ────────────────────────────────────────────────────────────────────────────────
{
  const r10hi = await R10.createMegacity(new THREE.Scene(), {});
  const r10std = await R10.createMegacity(new THREE.Scene(), { quality: 'std' });
  const v6hi = await V6.createMegacity(new THREE.Scene(), {});
  const v6std = await V6.createMegacity(new THREE.Scene(), { quality: 'std' });
  const row = (mg) => ({ draws: mg.stats.draws, tris: mg.stats.tris, verts: mg.stats.verts, materials: mg.stats.materials, drawsByGroup: mg.stats.drawsByGroup, cull: mg.stats.cull, kitTris: (mg.stats.festival || {}).tris || 0 });
  const out = {
    tool: 'm2/scripts/audit_r11.mjs',
    r10: { hi: row(r10hi), std: row(r10std) },
    v6: { hi: row(v6hi), std: row(v6std) },
    core: { hi: v6hi.stats.tris - v6hi.stats.festival.tris, std: v6std.stats.tris - v6std.stats.festival.tris },
    budgets: { hi_mega_draws_max: 65, hi_mega_draws_stretch: 60, hi_mega_tris_max: 540000, hi_mega_tris_stretch: 520000, hi_total_tris_max: 590000, std_total_draws_max: 95, std_total_tris_max: 470000 },
    delta: {
      hi_tris: v6hi.stats.tris - r10hi.stats.tris, std_tris: v6std.stats.tris - r10std.stats.tris,
      hi_core_tris: (v6hi.stats.tris - v6hi.stats.festival.tris) - r10hi.stats.tris,
    },
    // R11 FX reference figures (from the R10 delivered modules; m15 fx_budget uses the current
    // member counts): R10 hi 19,412 / std 17,550 tris; R11 fireworks <= 8,000.
    ledger_hi_total: { megacity: v6hi.stats.tris, fx_r10: 19412, fireworks_cap: 8000, total_worst: v6hi.stats.tris + 19412 + 8000, cap: 590000 },
    ledger_std_total: { megacity: v6std.stats.tris, fx_r10: 17550, fireworks_cap: 8000, total_worst: v6std.stats.tris + 17550 + 8000, cap: 470000 },
  };
  fs.writeFileSync(path.join(A, 'perf_table.json'), JSON.stringify(out, null, 1));
  console.log('perf_table:', JSON.stringify({ r10: [r10hi.stats.draws, r10hi.stats.tris, r10std.stats.draws, r10std.stats.tris], v6: [v6hi.stats.draws, v6hi.stats.tris, v6std.stats.draws, v6std.stats.tris], core: out.core, delta: out.delta, ledger_std_total: out.ledger_std_total.total_worst }));
}
