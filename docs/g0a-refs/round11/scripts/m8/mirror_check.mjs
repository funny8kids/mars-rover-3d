#!/usr/bin/env node
// mirror_check.mjs — verify scripts/shader_v4_ref.mjs's v4 constants/formulas mirror
// out/sky_holo.js's LOWRING_FS / BAND_FS v4 blocks (textual invariants), and that
// SKY_HOLO_MOTIFS values match both. Writes audits/mirror_check.json.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const glsl = fs.readFileSync(path.join(ROOT, 'out', 'sky_holo.js'), 'utf8');
const js = fs.readFileSync(path.join(HERE, 'shader_v4_ref.mjs'), 'utf8');
const checks = [];
const ok = (cond, msg) => checks.push({ ok: !!cond, msg });
function hasPair(g, j, label) { ok(glsl.includes(g) && js.includes(j), `${label}: GLSL '${g}' <-> JS '${j}'`); }

hasPair('nMot = 24.0 - 4.0 * eB - 8.0 * eC', 'const nMot = 24.0 - 4.0 * eB - 8.0 * eC', 'motif count');
hasPair('hwF = 0.300 - 0.050 * eB - 0.100 * eC', 'const hwF = 0.300 - 0.050 * eB - 0.100 * eC', 'motif halfWidth');
hasPair('float eGain = uEnhance * (0.25 + 0.75 * uShow);', 'const eGain = u.uEnhance * (0.25 + 0.75 * u.uShow);', 'eGain');
hasPair('col *= 1.0 - 0.12 * clamp(uEnhance, 0.0, 1.0) * (1.0 - clamp(uShow, 0.0, 1.0));',
        'return 1.0 - 0.12 * e * (1.0 - clamp(u.uShow, 0.0, 1.0));', 'contrast rebalance');
hasPair('float mPanel = 1.0 - smoothstep(hwF * 0.86, hwF, abs(mf));', 'const mPanel = 1.0 - sstep(hwF * 0.86, hwF, Math.abs(mf));', 'panel mask');
hasPair('float arcW = hwF * (6.2831853 / nMot) * r;', 'const arcW = hwF * (6.2831853 / nMot) * r;', 'lowring arc width');
hasPair('float arcW = hwF * (6.2831853 / nMot) * 1400.0;', 'const arcW = hwF * (6.2831853 / nMot) * 1400.0;', 'band arc width');
hasPair('float wave = 0.36 * sin(mu * 8.5 + 0.6);', 'const wave = 0.36 * Math.sin(mu * 8.5 + 0.6);', 'lowring wave');
hasPair('float zig = (abs(fract(mu * 1.9 + 0.30) - 0.5) * 2.0 - 0.5) * 1.25;',
        'const zig = (Math.abs(fract(mu * 1.9 + 0.30) - 0.5) * 2.0 - 0.5) * 1.25;', 'lowring bolt');
hasPair('float dia = abs(mu) * 0.78 + abs(mv) * 0.95;', 'const dia = Math.abs(mu) * 0.78 + Math.abs(mv) * 0.95;', 'lowring crown diamond');
hasPair('float waveA = 0.42 * sin(mu * 8.0 + 0.8);', 'const waveA = 0.42 * Math.sin(mu * 8.0 + 0.8);', 'band tide');
hasPair('float zb = (abs(fract(mv * 0.95 + 0.25) - 0.5) * 2.0 - 0.5) * 1.25;',
        'const zb = (Math.abs(fract(mv * 0.95 + 0.25) - 0.5) * 2.0 - 0.5) * 1.25;', 'band bolt');
hasPair('float dia = abs(mu) * 0.85 + abs(mv) * 0.80;', 'const dia = Math.abs(mu) * 0.85 + Math.abs(mv) * 0.80;', 'band crown diamond');
hasPair('col += embCol * emblem * eGain * 0.78;', 'add(col, embCol, emblem * eGain * 0.78);', 'lowring emblem gain');
hasPair('col += mix(pAcc, white, 0.25) * rim * eGain * 0.48;', 'add(col, m3(pAcc, WHITE, 0.25), rim * eGain * 0.48);', 'lowring rim gain');
hasPair('col += embCol * emblem * eGain * 0.94;', 'add(col, embCol, emblem * eGain * 0.94);', 'band emblem gain');
hasPair('col += pAcc * bracket * mClamp * eGain * 0.38;', 'add(col, pAcc, bracket * mClamp * eGain * 0.38);', 'band bracket gain');
hasPair('float mu = mf / hwF;', 'const mu = mf / hwF;', 'mu coordinate');
hasPair('float mv = (r - 900.0) / 56.0;', 'const mv = (r - 900.0) / 56.0;', 'lowring mv');
hasPair('float mv = yl / 70.0;', 'const mv = yl / 70.0;', 'band mv');
// motif table match
ok(glsl.includes("lowring: Object.freeze({ count: 24, halfWidth: 0.300, motif: 'wave' })"), 'SKY_HOLO_MOTIFS lowring A 24/0.300');
ok(glsl.includes("lowring: Object.freeze({ count: 20, halfWidth: 0.250, motif: 'bolt' })"), 'SKY_HOLO_MOTIFS lowring B 20/0.250');
ok(glsl.includes("lowring: Object.freeze({ count: 16, halfWidth: 0.200, motif: 'crown' })"), 'SKY_HOLO_MOTIFS lowring C 16/0.200');
ok(glsl.includes("band: Object.freeze({ count: 24, halfWidth: 0.300, motif: 'wave' })"), 'SKY_HOLO_MOTIFS band A 24/0.300');
ok(glsl.includes("band: Object.freeze({ count: 20, halfWidth: 0.250, motif: 'bolt' })"), 'SKY_HOLO_MOTIFS band B 20/0.250');
ok(glsl.includes("band: Object.freeze({ count: 16, halfWidth: 0.200, motif: 'crown' })"), 'SKY_HOLO_MOTIFS band C 16/0.200');
const report = { tool: 'mirror_check.mjs', ok: checks.every(c => c.ok), total: checks.length, passed: checks.filter(c => c.ok).length, checks };
fs.writeFileSync(path.join(ROOT, 'audits', 'mirror_check.json'), JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ ok: report.ok, total: report.total, passed: report.passed }));
process.exit(report.ok ? 0 : 1);
