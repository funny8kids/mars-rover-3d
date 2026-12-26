#!/usr/bin/env node
// scripts/sim_harness.mjs — 400 s director-timeline simulation: drives out/fireworks.js with a
// night_show v2/v3-like call sequence (120 s period, 28 s shows from 8 s, A/B/C rotation,
// 3 s pre-window, 0.9 s attack, 1.4 s release on forced cut) and reports per-show telemetry.
import * as THREE from 'three';
import { pathToFileURL, fileURLToPath } from 'node:url';
import path from 'node:path';
import { writeFileSync, mkdirSync } from 'node:fs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const { createFireworks, FIREWORKS_PROGRAMS } = await import(pathToFileURL(path.join(HERE, '..', 'out', 'fireworks.js')).href);

const fw = createFireworks(null, { pixelRatio: 1 });
const cam = new THREE.PerspectiveCamera(55, 16 / 9, 0.4, 9000);
const NIGHT = { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
const PERIOD = 120, DUR = 28, START = 8, PRE = 3;
const dt = 1 / 60;
const shows = [];
let cur = null;
for (let i = 0; i < 400 * 60; i++) {
  const t = i * dt;
  const cyc = Math.floor((t - START) / PERIOD);
  const ts = t - (START + cyc * PERIOD);
  const prog = ((cyc % 3) + 3) % 3;
  if (ts >= 0 && ts < DUR) {
    // attack 0.9 s, release 1.4 s, rough level curve 0.5..1
    const envIn = Math.min(1, ts / 0.9);
    const envOut = ts > DUR - 1.4 ? Math.max(0, (DUR - ts) / 1.4) : 1;
    const lvl = Math.min(1, 0.55 + 0.4 * (ts / DUR)) * envIn * envOut;
    fw.setShow(lvl, 0.25 * Math.min(3, Math.floor(ts / 7)), prog, 0);
    if (!cur || cur.start !== t - ts) {
      cur = { cycle: cyc, prog, start: t - ts, maxActive: 0, at6: null, at23: null, fired6: 0, fired23: 0 };
      shows.push(cur);
    }
    fw.update(dt, t, cam, NIGHT);
    cur.maxActive = Math.max(cur.maxActive, fw.counts.activeBursts);
    if (Math.abs(ts - 6.0) < dt * 1.01 && !cur.at6) cur.at6 = { active: fw.counts.activeBursts, fired: fw.counts.burstsFired, score: +fw.state.active.toFixed(3), vis: fw.group.visible, showT: +fw.counts.showT.toFixed(2) };
    if (Math.abs(ts - 23.0) < dt * 1.01 && !cur.at23) cur.at23 = { active: fw.counts.activeBursts, fired: fw.counts.burstsFired, score: +fw.state.active.toFixed(3), vis: fw.group.visible, showT: +fw.counts.showT.toFixed(2) };
  } else {
    // pre window / idle
    const rem = PERIOD - ts;
    if (rem <= PRE && rem > 0) fw.setShow(0, 0, ((cyc + 1) % 3 + 3) % 3, 1 - rem / PRE);
    else fw.setShow(0, 0, prog, 0);
    fw.update(dt, t, cam, NIGHT);
    if (ts >= 0 && ts < DUR) { /* unreachable */ }
    if (cur && ts >= DUR) {
      // record post-show hidden state once
      if (!cur.after) cur.after = { vis: fw.group.visible, showT: fw.counts.showT, activeBursts: fw.counts.activeBursts };
    }
  }
}
const ok = shows.length === 3 || shows.length === 4;
const rows = shows.map((s, i) => ({
  i, program: FIREWORKS_PROGRAMS[s.prog].id, maxActive: s.maxActive, at6: s.at6, at23: s.at23, after: s.after || null,
}));
const allOk = rows.every((r) => r.at6 && r.at6.active >= 1 && r.at6.vis && r.at23 && r.at23.active >= 1 && r.at23.vis && r.after && r.after.vis === false && r.after.activeBursts === 0);
const res = { tool: 'sim_harness.mjs', ok: allOk, shows: rows, counts: fw.counts, state: fw.state };
mkdirSync(path.join(ROOT, 'audits'), { recursive: true });
writeFileSync(path.join(ROOT, 'audits', 'sim_harness.json'), JSON.stringify(res, null, 1));
console.log(JSON.stringify(res));
process.exit(allOk ? 0 : 1);
