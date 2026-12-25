#!/usr/bin/env node
// show2_probe.mjs — measured Round-10 tables for neon_life v4: show-2.0 program matrix
// (program × level -> uProgram / uShowRate / uPre / stats.rate), pre-show ramp (state.pre
// seconds, opts.env.pre seconds, setShow 4th arg), LOD table (density / tier -> drawRange +
// stats), stats day/night drawsActive. Deterministic; writes audits/show2_probe.json.
import * as THREE from 'three';
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createNeonLife, SHOW_PROGRAMS } from '../out/neon_life.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const AUD = resolve(HERE, '../audits');

const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
const NIGHT = { nightF: 1, duskF: 0, stormF: 0 };
const DAY = { nightF: 0, duskF: 0, stormF: 0 };
const r6 = (v) => (typeof v === 'number' && Number.isFinite(v) ? +v.toFixed(6) : v);
const snap = (l) => ({
  uProgram: l.materials.map((m) => m.uniforms.uProgram.value),
  uShowRate: r6(l.materials[0].uniforms.uShowRate.value),
  uPre: r6(l.materials[0].uniforms.uPre.value),
  uShow: r6(l.materials[0].uniforms.uShow.value),
  stats: { program: l.stats.program, pre: r6(l.stats.pre), show: r6(l.stats.show), rate: r6(l.stats.rate), phase: r6(l.stats.phase) },
});

const out = { probe: 'neon_life_show2_v4', three: THREE.REVISION };
out.programs = SHOW_PROGRAMS.map((p) => ({ id: p.id, key: p.key, rate: p.rate, primary: [...p.primary], secondary: [...p.secondary] }));

// ── program × level matrix at full night ─────────────────────────────────────────────────────
{
  const life = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 });
  const rows = [];
  for (let p = 0; p < 3; p++) {
    for (const L of [0, 0.25, 0.5, 0.75, 1]) {
      life.setShow(L, 0.25, p);
      life.update(1 / 60, 1, cam, NIGHT);
      rows.push({ program: p, level: L, ...snap(life) });
    }
  }
  out.matrix = rows;
  // at rest after a program C show: every new uniform back to 0
  life.setShow(1, 0.25, 2); life.update(1 / 60, 1.1, cam, NIGHT);
  life.setShow(0, 0); life.update(1 / 60, 1.2, cam, NIGHT);
  out.restAfterShowC = snap(life);
  life.dispose();
}

// ── pre-show ramp: 4th arg (0..1 or seconds), state.pre seconds, opts.env.pre seconds ───────
{
  const life = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 });
  const ramp = [];
  for (const arg of [0, 0.25, 0.5, 1, 3, 2.25, 1.5, 0.75]) {
    life.setShow(0, 0, 1, arg);
    life.update(1 / 60, 2, cam, NIGHT);
    ramp.push({ arg, ...snap(life) });
  }
  life.setShow(0, 0); life.update(1 / 60, 2.1, cam, NIGHT);
  out.preArgRamp = ramp;
  const stateRows = [];
  for (const preSec of [3, 2.25, 1.5, 0.75, 0, -1]) {
    life.update(1 / 60, 2.2, cam, { ...NIGHT, program: 2, pre: preSec });
    stateRows.push({ preSeconds: preSec, ...snap(life) });
  }
  out.stateFeed = stateRows;
  life.dispose();
  const env = { pre: 0, program: 0 };
  const le = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1, env });
  const envRows = [];
  for (const [preSec, prog] of [[2.25, 1], [1.5, 1], [0.75, 2], [0, 0]]) {
    env.pre = preSec; env.program = prog;
    le.update(1 / 60, 3, cam, NIGHT);
    envRows.push({ envPreSeconds: preSec, envProgram: prog, ...snap(le) });
  }
  out.envFeed = envRows;
  le.dispose();
}

// ── LOD table: density / explicit tier -> drawRange + stats ─────────────────────────────────
{
  const rows = [];
  const mkRow = (label, opts, mutate) => {
    const life = createNeonLife(new THREE.Scene(), { pixelRatio: 1, ...opts });
    if (mutate) mutate(life);
    const tg = life.group.children[0].geometry, bg = life.group.children[2].geometry;
    const s = life.stats;
    rows.push({
      label, ...opts,
      lod: s.lod, tier: s.tier,
      cars: s.cars, carsDrawn: s.carsDrawn, arcs: s.arcs, arcsDrawn: s.arcsDrawn,
      beams: s.beams, beamsDrawn: s.beamsDrawn, beacons: s.beacons,
      tris: s.tris, trisDrawn: s.trisDrawn,
      trafficTrisDrawn: s.trafficTrisDrawn, beamTrisDrawn: s.beamTrisDrawn,
      trafficDrawRange: tg.drawRange.count, beamDrawRange: bg.drawRange.count,
      trafficPct: s.cars ? +(100 * s.carsDrawn / s.cars).toFixed(1) : 0,
      trisPct: s.tris ? +(100 * s.trisDrawn / s.tris).toFixed(1) : 0,
    });
    life.dispose();
  };
  mkRow('density1.0', { density: 1.0 });
  mkRow('density0.8', { density: 0.8 });
  mkRow('density0.55', { density: 0.55 });
  mkRow('density0.2', { density: 0.2 });
  mkRow('density0.8+quality:std', { density: 0.8, quality: 'std' });
  mkRow('density1.0+quality:std', { density: 1.0, quality: 'std' });
  mkRow('density0.8+tier:low', { density: 0.8, tier: 'low' });
  mkRow('density0.8+lod:2', { density: 0.8, lod: 2 });
  mkRow('density0.55+quality:hi', { density: 0.55, quality: 'hi' });
  mkRow('density0.8+setLOD(1)', { density: 0.8 }, (l) => l.setLOD(1));
  mkRow('density0.8+setLOD(2)', { density: 0.8 }, (l) => l.setLOD(2));
  mkRow('density0.55+setQuality(hi)', { density: 0.55 }, (l) => l.setQuality('hi'));
  mkRow('density0.8+setQuality(std)', { density: 0.8 }, (l) => l.setQuality('std'));
  out.lod = rows;
}

// ── stats: drawsActive day vs night, frames counter, key set ────────────────────────────────
{
  const life = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1.5 });
  const keySet = Object.keys(life.stats).sort();
  life.update(1 / 60, 1, cam, DAY);
  const day = { drawsActive: life.stats.drawsActive, frames: life.stats.frames, pixelRatio: life.stats.pixelRatio };
  life.update(1 / 60, 1.1, cam, NIGHT);
  const night = { drawsActive: life.stats.drawsActive, frames: life.stats.frames, pixelRatio: life.stats.pixelRatio };
  out.stats = { keys: keySet, keyCount: keySet.length, day, night, draws: life.stats.draws };
  life.dispose();
}

mkdirSync(AUD, { recursive: true });
writeFileSync(resolve(AUD, 'show2_probe.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify({
  probe: out.probe, programs: out.programs.map((p) => p.id + ':' + p.rate),
  restAfterShowC: out.restAfterShowC,
  lodRows: out.lod.length, statsKeys: out.stats.keyCount,
  exampleStd: out.lod.find((r) => r.label === 'density0.55'),
}));
