#!/usr/bin/env node
// Sync NIGHT_SHOW_FIREWORKS (out/night_show.js) + T15 REF (out/selftest.mjs) to the current
// m4 out/fireworks.js FIREWORKS_PROGRAMS (burst times t + shell sizes s).
// Run: .scratch/node/bin/node .ultramath/smy3piz6g/m5/scripts/sync_m4_schedule.mjs
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const HERE = path.dirname(new URL(import.meta.url).pathname);
const OUT = path.resolve(HERE, '..', 'out');
const SW = path.resolve(HERE, '..', '..');
const M4 = path.join(SW, 'm4', 'out', 'fireworks.js');
const m4 = await import(pathToFileURL(M4).href);
const P = m4.FIREWORKS_PROGRAMS;
const LEADS = [1.10, 0.80, 1.20];
const NAMES = { A: 'A 青潮 — cyan tide', B: 'B 品红风暴 — magenta storm', C: 'C 白热终章 — white-hot finale' };
const KEYS = ['cyan', 'magenta', 'white'];

function fmt(v, nd) {
  let s = v.toFixed(nd);
  if (s.includes('.')) s = s.replace(/0+$/, '');
  if (s.endsWith('.')) s += '0';
  return s;
}
function wrapLine(vals, perLine) {
  const strs = vals.map((v) => fmt(v, 2));
  const lines = [];
  for (let i = 0; i < strs.length; i += perLine) lines.push(strs.slice(i, i + perLine).join(', '));
  return lines.join(',\n      ');
}
const tables = [];
for (let pi = 0; pi < 3; pi++) {
  const bursts = P[pi].bursts.map((b) => b.t);
  const power = P[pi].bursts.map((b) => b.s);
  let lead = LEADS[pi];
  if (bursts[0] - lead < 0.05) lead = Math.max(0.05, Math.floor((bursts[0] - 0.05) * 100) / 100);
  const launches = bursts.map((b) => Math.round((b - lead) * 1000) / 1000);
  tables.push({ id: P[pi].id, key: KEYS[pi], lead, bursts, launches, power });
}

// ── 1. night_show.js terminated block ──────────────────────────────────────────────────────────
const nsPath = path.join(OUT, 'night_show.js');
let ns = fs.readFileSync(nsPath, 'utf8');
const i0 = ns.indexOf('export const NIGHT_SHOW_FIREWORKS = Object.freeze([');
if (i0 < 0) throw new Error('NIGHT_SHOW_FIREWORKS not found');
let i1 = ns.indexOf(']);\n', i0);
if (i1 < 0) throw new Error('end not found');
i1 += 4;
let block = 'export const NIGHT_SHOW_FIREWORKS = Object.freeze([\n';
for (const t of tables) {
  block += `  Object.freeze({                                   // ${NAMES[t.id]}\n`;
  block += `    index: ${t.id === 'A' ? 0 : t.id === 'B' ? 1 : 2}, id: '${t.id}', key: '${t.key}', lead: ${fmt(t.lead, 2)},\n`;
  block += `    bursts: Object.freeze([${wrapLine(t.bursts, 10)}]),\n`;
  block += `    launches: Object.freeze([${wrapLine(t.launches, 10)}]),\n`;
  block += `    power: Object.freeze([${wrapLine(t.power, 10)}]),\n`;
  block += '  }),\n';
}
block += ']);\n';
ns = ns.slice(0, i0) + block + ns.slice(i1);
// keep the header comment generic (no hardcoded counts)
ns = ns.replace(/mirror m4 fireworks\.js FIREWORKS_SCHEDULE \/ FIREWORKS_PROGRAMS\n\/\/ \(A \d+ bursts, B \d+, C \d+; s = [0-9.]+\)/,
  'mirror m4 fireworks.js FIREWORKS_SCHEDULE / FIREWORKS_PROGRAMS\n// (burst times t and shell sizes s, re-synced with scripts/sync_m4_schedule.mjs)');
fs.writeFileSync(nsPath, ns);

// ── 2. selftest REF block ──────────────────────────────────────────────────────────────────────
const stPath = path.join(OUT, 'selftest.mjs');
let st = fs.readFileSync(stPath, 'utf8');
const r0 = st.indexOf('/*__REF_START__*/');
const r1 = st.indexOf('/*__REF_END__*/');
if (r0 < 0 || r1 < 0) throw new Error('REF markers not found');
let ref = '/*__REF_START__*/[\n';
for (const t of tables) {
  ref += `    [[${t.bursts.join(', ')}],\n`;
  ref += `     [${t.power.map((v) => v.toFixed(2)).join(', ')}]],\n`;
}
ref += '  ]/*__REF_END__*/';
st = st.slice(0, r0) + ref + st.slice(r1 + '/*__REF_END__*/'.length);
fs.writeFileSync(stPath, st);

console.log(JSON.stringify({
  m4sha: (await import('node:crypto')).createHash('sha256').update(fs.readFileSync(M4)).digest('hex').slice(0, 12),
  counts: tables.map((t) => ({ id: t.id, n: t.bursts.length, lead: t.lead, firstLaunch: t.launches[0], lastBurst: t.bursts.at(-1) })),
}, null, 1));
