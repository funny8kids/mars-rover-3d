#!/usr/bin/env node
// scripts/integration_probe.mjs — 60 Hz, 120 s timeline probe for show_beams.js against the R9
// and R10 megacity mocks.  Simulates the night_show director (28 s show in [8, 36) s, four 7 s
// stages cyan → magenta → amber → white, 0.9 s attack, 1.4 s release) calling
// setShow(level, phase) every frame next to update(dt, elapsed, camera, state), then reports:
//   * uniform ranges / phase sequence / activeDraws counts,
//   * baseline exactness outside the show (uShow === 0, uShowPh === 0),
//   * a sha256 of the whole uniform+counts trace (two runs must match: determinism),
//   * wall time per update (hrtime, reported only — never enters the hash).
// Writes audits/integration_probe.json.  Exit 1 on any failed assertion.
import { createHash } from 'node:crypto';
import { writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import * as THREE from 'three';
import { buildR9Mock, buildR10Mock } from './mock_megacity.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
mkdirSync(path.join(ROOT, 'audits'), { recursive: true });
const { createShowBeams } = await import(pathToFileURL(path.join(ROOT, 'out', 'show_beams.js')).href);

const DT = 1 / 60;
const FRAMES = 120 * 60;
const SHOW_START = 8, SHOW_DUR = 28, ATTACK = 0.9, RELEASE = 1.4;

function envAt(t) {
  // night throughout, plus a short dusk / dawn ramp to exercise the gates
  if (t < 10) return { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
  if (t < 20) return { nightF: 1, duskF: 0, dayF: 0, stormF: 0.6 };
  return { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
}

function showAt(t) {
  const u = (t - SHOW_START) / SHOW_DUR;
  if (u < 0 || u >= 1) return null;
  let level = 1;
  const tin = t - SHOW_START;
  const tout = SHOW_START + SHOW_DUR - t;
  if (tin < ATTACK) level = tin / ATTACK;
  else if (tout < RELEASE) level = tout / RELEASE;
  level = Math.max(0, Math.min(1, level));
  const stage = Math.min(3, Math.floor(u * 4));
  return { level, phase: stage * 0.25 };
}

const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
camera.position.set(-22, 3.3, -33.6);

async function run(tag, mega) {
  const scene = new THREE.Scene();
  const sb = createShowBeams(scene, { megacity: mega, pixelRatio: 1 });
  const h = createHash('sha256');
  let activeFrames = 0, showFrames = 0;
  let minLevel = Infinity, maxLevel = -Infinity, maxShow = 0, minShowPh = Infinity, maxShowPh = -Infinity;
  let baselineExact = 0, baselineFrames = 0;
  const phaseSeq = [];
  const t0 = process.hrtime.bigint();
  for (let f = 0; f < FRAMES; f++) {
    const t = f * DT;
    const sw = showAt(t);
    if (sw) { sb.setShow(sw.level, sw.phase); showFrames++; }
    else sb.setShow(0, 0);
    sb.update(DT, t, camera, envAt(t));
    const u = sb.materials[0].uniforms;
    if (f % 30 === 0) h.update(`t=${t.toFixed(3)};show=${u.uShow.value.toFixed(5)};ph=${u.uShowPh.value.toFixed(4)};`
      + `lvl=${u.uLevel.value.toFixed(5)};n=${u.uNight.value.toFixed(3)};s=${u.uStorm.value.toFixed(3)};ad=${sb.counts.activeDraws};`);
    if (sb.counts.activeDraws === 1) activeFrames++;
    if (u.uLevel.value < minLevel) minLevel = u.uLevel.value;
    if (u.uLevel.value > maxLevel) maxLevel = u.uLevel.value;
    if (u.uShow.value > maxShow) maxShow = u.uShow.value;
    if (u.uShowPh.value < minShowPh) minShowPh = u.uShowPh.value;
    if (u.uShowPh.value > maxShowPh) maxShowPh = u.uShowPh.value;
    if (!sw) {
      baselineFrames++;
      if (u.uShow.value === 0 && u.uShowPh.value === 0) baselineExact++;
    } else if (f % 60 === 0) {
      phaseSeq.push(+u.uShowPh.value.toFixed(2));
    }
  }
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  const trace = h.digest('hex');
  const fails = [];
  if (showFrames !== Math.round(SHOW_DUR * 60)) fails.push(`showFrames ${showFrames}`);
  if (baselineExact !== baselineFrames) fails.push(`baseline reset ${baselineExact}/${baselineFrames}`);
  if (!(maxShow === 1)) fails.push(`maxShow ${maxShow}`);
  if (!(minShowPh === 0 && maxShowPh === 0.75)) fails.push(`phase range ${minShowPh}..${maxShowPh}`);
  if (!(minLevel >= 0 && maxLevel <= 1 + 1e-9)) fails.push(`uLevel range ${minLevel}..${maxLevel}`);
  if (!(activeFrames === FRAMES)) fails.push(`activeFrames ${activeFrames}/${FRAMES}`);
  return {
    tag, frames: FRAMES, showFrames, activeFrames, baselineFrames, baselineExact,
    uLevel: [+minLevel.toFixed(4), +maxLevel.toFixed(4)], maxShow, showPhaseRange: [minShowPh, maxShowPh],
    phaseSeqSample: phaseSeq.slice(0, 12), trace, updateMsPerFrame: +(ms / FRAMES).toFixed(4),
    counts: { ...sb.counts, activeDraws: sb.counts.activeDraws },
    fails,
  };
}

const r9 = await buildR9Mock();
const r10 = await buildR10Mock();
const a = await run('R9', r9);
const a2 = await run('R9-repeat', r9);
const b = await run('R10', r10);
const b2 = await run('R10-repeat', r10);
const checks = {
  r9_deterministic: a.trace === a2.trace,
  r10_deterministic: b.trace === b2.trace,
  r9_clean: a.fails.length === 0,
  r10_clean: b.fails.length === 0,
};
const ok = Object.values(checks).every(Boolean);
const report = {
  tool: 'integration_probe.mjs', ok, checks, dt: DT, seconds: FRAMES * DT,
  show: { start: SHOW_START, duration: SHOW_DUR, attack: ATTACK, release: RELEASE },
  runs: [a, a2, b, b2].map(r => ({ ...r, trace: r.trace.slice(0, 16) + '…' })),
};
writeFileSync(path.join(ROOT, 'audits', 'integration_probe.json'), JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ ok, checks, r9: { trace: a.trace.slice(0, 16), uLevel: a.uLevel, phase: a.showPhaseRange, ms: a.updateMsPerFrame }, r10: { trace: b.trace.slice(0, 16), uLevel: b.uLevel, phase: b.showPhaseRange, ms: b.updateMsPerFrame } }));
process.exit(ok ? 0 : 1);
