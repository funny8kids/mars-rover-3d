#!/usr/bin/env python3
"""build_selftest_v4.py — generate out/selftest.mjs (neon_life v4, Round 10 m8) from the
Round-9 v3 selftest (sha256 checked) by appending Round-10 sections O–S and updating the
header / import / final tag. Sections A–N of the R9 selftest are kept verbatim: they still pass
on v4 (proven by scripts/run_audit.py), so the file doubles as an R8+R9 compatibility proof.

Usage: python3 scripts/build_selftest_v4.py [r9_selftest_path]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
OUT_DIR = os.path.join(MEMBER, "out")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_R9 = os.path.join(REPO, ".ultramath", "smy2mscs2", "m9", "out", "selftest.mjs")
R9_ST_SHA = "95413d9563cc13b5ae465ffd5667a176821b24d3611f2490c4682efb1560f262"

OLD_HEADER = """// selftest.mjs — neon_life v3 (Round 9, m9). Run with:  node out/selftest.mjs
// (optional: node --expose-gc out/selftest.mjs   adds a 20 000-frame heap-growth probe)
//"""

NEW_HEADER = """// selftest.mjs — neon_life v4 (Round 10, m8). Run with:  node out/selftest.mjs
// (optional: node --expose-gc out/selftest.mjs   adds heap-growth probes)
//
// Superset of the Round-9 v3 selftest: sections A–N are kept verbatim (they still pass on v4,
// so the file doubles as an R8+R9 baseline-equivalence proof) and sections O–S cover Round 10:
// O  show 2.0: SHOW_PROGRAMS table, setShow(level, phase, program, pre), selector forms,
//    setProgram, state.program/state.pre + opts.env feeds, pre-show ramp, rest gating
// P  quality LOD: traffic / searchlight drawRange per tier, density inference, setLOD/setQuality,
//    stats object (identity, keys, drawsActive, trisDrawn)
// Q  R9 baseline equivalence vs docs/g0a-refs/round9/modules/neon_life.js (rest frames, show
//    frames, program B/C + reset recovery, buffers/lanes/anchors/counts)
// R  R10 shader formula audit: shader palette constants == SHOW_PROGRAMS, rest identity 1.0/0.0,
//    rate / pre / hot gain terms parsed from the shipped GLSL
// S  show-2.0 + LOD determinism + 20 000-frame zero-alloc structural checks (+ heap probe)
//"""

OLD_IMPORT = "import { createNeonLife, SHADERS } from './neon_life.js';"
NEW_IMPORT = "import { createNeonLife, SHADERS, SHOW_PROGRAMS } from './neon_life.js';"

OLD_TAIL = "console.log(JSON.stringify({ selftest: 'neon_life_v3', ok: fails === 0, fails, checks }));"
NEW_TAIL = "console.log(JSON.stringify({ selftest: 'neon_life_v4', ok: fails === 0, fails, checks }));"

SECTIONS = r'''
// ───────────────────────────── O. R10 show 2.0: programs, rhythms, pre-show ────────────────
{
  const cam = makeCam();
  const life = createNeonLife(new THREE.Scene(), { density: 1.0, pixelRatio: 1 });
  const U = (m, k) => life.materials[m].uniforms[k].value;
  const state = { nightF: 1, duskF: 0, stormF: 0 };
  ok(Array.isArray(SHOW_PROGRAMS) && SHOW_PROGRAMS.length === 3, 'programs: SHOW_PROGRAMS length 3');
  ok(SHOW_PROGRAMS[0].id === 'A' && SHOW_PROGRAMS[1].id === 'B' && SHOW_PROGRAMS[2].id === 'C', 'programs: A/B/C ids');
  ok(SHOW_PROGRAMS[0].key === 'cyan_tide' && SHOW_PROGRAMS[1].key === 'magenta_storm' && SHOW_PROGRAMS[2].key === 'white_finale', 'programs: keys cyan_tide / magenta_storm / white_finale');
  ok(SHOW_PROGRAMS[0].rate === 1 && SHOW_PROGRAMS[1].rate === 1.5 && SHOW_PROGRAMS[2].rate === 0.75, 'programs: rates 1 / 1.5 / 0.75');
  ok(Object.isFrozen(SHOW_PROGRAMS) && Object.isFrozen(SHOW_PROGRAMS[0]) && Object.isFrozen(SHOW_PROGRAMS[1].primary), 'programs: table frozen');
  const s0 = life.show();
  ok(s0.level === 0 && s0.phase === 0 && s0.program === 0 && s0.pre === 0, 'programs: fresh show() = {0,0,0,0}');
  for (let m = 0; m < 4; m++) ok(U(m, 'uProgram') === 0 && U(m, 'uShowRate') === 0 && U(m, 'uPre') === 0, 'programs: fresh material ' + m + ' new uniforms 0');
  // B at full level: uProgram 1, rate delta +0.5
  life.setShow(1, 0.25, 1);
  life.update(1 / 60, 1, cam, state);
  ok(life.show().program === 1, 'programs: numeric 1 selects B');
  for (let m = 0; m < 4; m++) {
    ok(U(m, 'uProgram') === 1, 'programs: B material ' + m + ' uProgram 1');
    ok(Math.abs(U(m, 'uShowRate') - 0.5) < 1e-12, 'programs: B material ' + m + ' uShowRate +0.5 (' + U(m, 'uShowRate') + ')');
    ok(U(m, 'uPre') === 0, 'programs: B material ' + m + ' uPre 0');
  }
  // C at half level: rate delta -0.125, uProgram 2
  life.setShow(0.5, 0.5, 2);
  life.update(1 / 60, 1.05, cam, state);
  ok(U(0, 'uProgram') === 2 && U(3, 'uProgram') === 2, 'programs: C uProgram 2');
  ok(Math.abs(U(0, 'uShowRate') - (-0.125)) < 1e-12, 'programs: C half level uShowRate -0.125 (' + U(0, 'uShowRate') + ')');
  ok(Math.abs(life.stats.rate - 0.875) < 1e-12 && life.stats.program === 2, 'programs: stats rate 0.875 / program 2');
  // A at level 1: identical to R9 (uProgram 0, rate 0, uShowPhase follows)
  life.setShow(1, 0.25, 0);
  life.update(1 / 60, 1.1, cam, state);
  ok(U(0, 'uProgram') === 0 && U(0, 'uShowRate') === 0 && U(1, 'uShowPhase') === 0.25, 'programs: A keeps R9 uniforms (uProgram 0, rate 0)');
  // selector forms
  const forms = [['A', 0], ['b', 1], ['C', 2], ['cyan', 0], ['magenta', 1], ['white', 2], ['cyan_tide', 0], ['magenta_storm', 1], ['white_finale', 2], ['1', 1], [{ program: 2 }, 2], [{ id: 'A' }, 0], [{ index: 1 }, 1], [{ key: 'white_finale' }, 2]];
  for (const [arg, want] of forms) {
    life.setShow(1, 0.25, arg);
    life.update(1 / 60, 1.2, cam, state);
    ok(life.show().program === want && U(0, 'uProgram') === want, 'programs: selector ' + JSON.stringify(arg) + ' -> ' + want + ' (got ' + life.show().program + ')');
  }
  // invalid selector keeps the previous programme; out-of-range numbers clamp
  life.setShow(1, 0.25, 'magenta');
  life.setShow(1, 0.25, 'nope');
  life.setShow(1, 0.25, null);
  life.update(1 / 60, 1.3, cam, state);
  ok(life.show().program === 1, 'programs: invalid selector keeps previous (1)');
  life.setShow(1, 0.25, 9);
  life.update(1 / 60, 1.32, cam, state);
  ok(life.show().program === 2, 'programs: numeric clamp 9 -> C (2)');
  life.setShow(1, 0.25, -4);
  life.update(1 / 60, 1.34, cam, state);
  ok(life.show().program === 2, 'programs: negative numeric ignored');
  // setProgram / object forms
  life.setProgram('C');
  life.update(1 / 60, 1.36, cam, state);
  ok(life.show().program === 2 && U(3, 'uProgram') === 2, 'programs: setProgram("C")');
  life.setShow({ level: 0.8, phase: 0.1, program: 1 });
  life.update(1 / 60, 1.4, cam, state);
  ok(Math.abs(life.show().level - 0.8) < 1e-12 && life.show().program === 1 && Math.abs(life.show().phase - 0.1) < 1e-12, 'programs: setShow({level,phase,program})');
  life.setShow(0.8, { phase: 0.2, program: 2 });
  life.update(1 / 60, 1.45, cam, state);
  ok(life.show().program === 2 && Math.abs(life.show().phase - 0.2) < 1e-12 && Math.abs(life.show().level - 0.8) < 1e-12, 'programs: setShow(level,{phase,program})');
  // pre-show anticipation: level 0 + pre ramp -> uPre > 0, uProgram previews, uShow stays 0
  life.setShow(0, 0, 1, 0.5);
  life.update(1 / 60, 1.5, cam, state);
  ok(life.show().level === 0 && U(0, 'uShow') === 0, 'pre: level 0 keeps uShow 0');
  ok(Math.abs(U(0, 'uPre') - 0.5) < 1e-12 && Math.abs(U(3, 'uPre') - 0.5) < 1e-12, 'pre: uPre 0.5 on traffic + pillar');
  ok(U(0, 'uProgram') === 1 && U(2, 'uProgram') === 1, 'pre: uProgram previews B (1)');
  ok(Math.abs(U(0, 'uShowRate') - 0.175) < 1e-12, 'pre: rate delta 0.35*0.5 = 0.175 (' + U(0, 'uShowRate') + ')');
  life.setShow(0, 0, 1, 3);      // >1 = seconds remaining in the 3 s window -> ramp 0
  life.update(1 / 60, 1.55, cam, state);
  ok(U(0, 'uPre') === 0 && U(0, 'uProgram') === 0, 'pre: 3 s remaining -> ramp 0, uProgram gated 0');
  life.setShow(0, 0, 1, 1.5);    // 1.5 s remaining -> ramp 0.5
  life.update(1 / 60, 1.6, cam, state);
  ok(Math.abs(U(0, 'uPre') - 0.5) < 1e-12, 'pre: 1.5 s remaining -> ramp 0.5 (' + U(0, 'uPre') + ')');
  life.setProgram(1, true);
  life.update(1 / 60, 1.65, cam, state);
  ok(U(0, 'uPre') === 1, 'pre: setProgram(prog, true) -> full ramp');
  // back to rest: setShow(0, 0) clears pre and gates every new uniform to 0
  life.setShow(0, 0);
  life.update(1 / 60, 1.7, cam, state);
  for (let m = 0; m < 4; m++) {
    ok(U(m, 'uShow') === 0 && U(m, 'uShowRate') === 0 && U(m, 'uPre') === 0 && U(m, 'uProgram') === 0, 'pre: rest material ' + m + ' new uniforms 0');
  }
  // update() state feed: state.program + state.pre (seconds remaining, night_show v2 telemetry)
  life.update(1 / 60, 1.8, cam, { nightF: 1, duskF: 0, stormF: 0, program: 2, pre: 1.5 });
  ok(life.show().program === 2 && Math.abs(life.show().pre - 0.5) < 1e-12, 'state feed: program 2 + pre 1.5 s -> pre 0.5');
  ok(U(3, 'uProgram') === 2 && Math.abs(U(3, 'uPre') - 0.5) < 1e-12, 'state feed: uniforms follow');
  ok(life.stats.program === 2 && Math.abs(life.stats.pre - 0.5) < 1e-12, 'state feed: stats follow');
  life.update(1 / 60, 1.85, cam, { nightF: 1, duskF: 0, stormF: 0, program: 2, pre: 0 });
  ok(U(3, 'uPre') === 0 && U(3, 'uProgram') === 0, 'state feed: pre 0 gates uPre/uProgram 0');
  // night_show.state-shaped object (level + program + pre + phase): level/phase drive the show
  life.update(1 / 60, 1.9, cam, { nightF: 1, duskF: 0, stormF: 0, level: 0.6, phase: 1, program: 1, pre: 0 });
  ok(Math.abs(life.show().level - 0.6) < 1e-12 && life.show().program === 1, 'state feed: state.level 0.6 drives show level');
  ok(Math.abs(U(0, 'uShow') - 0.6) < 1e-12 && Math.abs(U(0, 'uShowRate') - 0.3) < 1e-12 && U(0, 'uProgram') === 1, 'state feed: level 0.6 + program B -> uShow 0.6 / rate 0.3 / uProgram 1');
  life.update(1 / 60, 1.95, cam, { nightF: 1, duskF: 0, stormF: 0, level: 0, phase: -1, program: 1, pre: 0 });
  ok(life.show().level === 0 && U(0, 'uShow') === 0 && U(0, 'uShowRate') === 0 && U(0, 'uProgram') === 0, 'state feed: level 0 returns to rest');
  // opts.env feed: night_show v2 mirrors env.pre (seconds) and env.program
  const envStub = { pre: 2.25, program: 'B' };
  const life2 = createNeonLife(new THREE.Scene(), { density: 1.0, pixelRatio: 1, env: envStub });
  life2.setShow(0, 0);
  life2.update(1 / 60, 2.0, cam, { nightF: 1, duskF: 0, stormF: 0 });
  ok(life2.show().program === 1 && Math.abs(life2.show().pre - 0.25) < 1e-12, 'env feed: pre 2.25 s -> 0.25, program B (' + life2.show().pre + ')');
  ok(life2.materials[0].uniforms.uProgram.value === 1 && Math.abs(life2.materials[0].uniforms.uPre.value - 0.25) < 1e-12, 'env feed: uniforms');
  envStub.pre = 0; envStub.program = 0;
  life2.update(1 / 60, 2.1, cam, { nightF: 1, duskF: 0, stormF: 0 });
  ok(life2.materials[0].uniforms.uPre.value === 0 && life2.materials[0].uniforms.uProgram.value === 0, 'env feed: pre 0 -> rest');
  // 3-program sweep: every programme's uniforms stay finite over 90 frames
  for (let p = 0; p < 3; p++) {
    for (let i = 0; i < 30; i++) {
      life.setShow(0.2 + 0.8 * (i / 29), i / 30, p);
      life.update(1 / 60, 3 + p + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
      checkUniformsFinite(life, 'programs sweep p' + p + ' i' + i);
    }
  }
  life.dispose(); life2.dispose();
  console.log('O show2', JSON.stringify({ programs: SHOW_PROGRAMS.map((p) => p.id + ':' + p.rate), checks: 'ok' }));
}

// ───────────────────────────── P. R10 quality LOD (traffic / searchlights) + stats ─────────
{
  const cam = makeCam();
  const mk = (opts) => createNeonLife(new THREE.Scene(), { pixelRatio: 1, ...opts });
  const dayState = { nightF: 0, duskF: 0, stormF: 0 };
  const nightState = { nightF: 1, duskF: 0, stormF: 0 };
  const TRI_PILLAR = 1280;
  const STATS_KEYS = 'arcs,arcsDrawn,beacons,beamTrisDrawn,beams,beamsDrawn,cars,carsDrawn,draws,drawsActive,frames,lod,phase,pixelRatio,pre,program,rate,show,tier,trafficTrisDrawn,tris,trisDrawn';
  const u = mk({ density: 1.0 });
  let s = u.stats;
  ok(s.lod === 0 && s.tier === 'ultra', 'lod: density 1.0 -> ultra lod 0 (' + s.tier + ')');
  ok(s.carsDrawn === s.cars && s.beamsDrawn === s.beams && s.trisDrawn === s.tris, 'lod: full LOD draws everything');
  ok(s.arcsDrawn === s.arcs, 'lod: full LOD draws every arc');
  ok(s.draws === 4 && s.drawsActive === 4, 'stats: draws 4');
  ok(Object.keys(s).slice().sort().join(',') === STATS_KEYS, 'stats: key set stable');
  const statsKeys = Object.keys(s).slice().sort().join(',');
  const statsRef = u.stats;
  u.update(1 / 60, 1, cam, nightState);
  ok(u.stats === statsRef && Object.keys(u.stats).slice().sort().join(',') === statsKeys, 'stats: identity + keys stable after update');
  ok(u.stats.frames === 1 && u.stats.show === 0 && Math.abs(u.stats.rate - 1) < 1e-12, 'stats: frames 1 / show 0 / rate 1');
  u.update(1 / 60, 1.1, cam, dayState);
  ok(u.stats.drawsActive === 2, 'stats: day hides beams + pillar -> drawsActive 2 (got ' + u.stats.drawsActive + ')');
  u.update(1 / 60, 1.2, cam, nightState);
  ok(u.stats.drawsActive === 4, 'stats: night drawsActive 4');
  ok(u.stats.pixelRatio === 1, 'stats: pixelRatio mirrors setter');
  u.dispose();
  const h = mk({ density: 0.8 });
  ok(h.stats.lod === 0 && h.stats.tier === 'hi' && h.stats.carsDrawn === h.counts.cars, 'lod: density 0.8 -> hi lod 0');
  h.dispose();
  // std density 0.55 (main.js std tier) -> inferred LOD 1 with zero wiring
  const sd = mk({ density: 0.55 });
  const sdStatsRef = sd.stats;
  const tg = sd.group.children[0].geometry, bg = sd.group.children[2].geometry;
  const c0 = sd.counts;
  ok(sd.stats.lod === 1 && sd.stats.tier === 'std', 'lod: density 0.55 -> std lod 1');
  ok(sd.stats.carsDrawn < sd.stats.cars && sd.stats.carsDrawn <= Math.ceil(sd.stats.cars * 0.62) && sd.stats.carsDrawn >= Math.floor(sd.stats.cars * 0.45), 'lod: std cars ' + sd.stats.carsDrawn + '/' + sd.stats.cars + ' <= 62%');
  ok(sd.stats.beamsDrawn === 12, 'lod: std beamsDrawn 12 (got ' + sd.stats.beamsDrawn + ')');
  ok(sd.stats.arcsDrawn >= 1 && sd.stats.arcsDrawn < sd.stats.arcs, 'lod: std drops outer arcs (' + sd.stats.arcsDrawn + '/' + sd.stats.arcs + ')');
  ok(tg.drawRange.start === 0 && tg.drawRange.count === sd.stats.carsDrawn * 6, 'lod: traffic drawRange ' + tg.drawRange.count + ' == carsDrawn*6');
  ok(bg.drawRange.start === 0 && bg.drawRange.count === 12 * 20 * 6, 'lod: beam drawRange ' + bg.drawRange.count + ' == 12*SEG*6');
  ok(sd.stats.trafficTrisDrawn === sd.stats.carsDrawn * 2 && sd.stats.beamTrisDrawn === 12 * 20 * 2, 'lod: std per-layer trisDrawn');
  ok(sd.stats.trisDrawn === sd.stats.carsDrawn * 2 + 12 * 20 * 2 + TRI_PILLAR, 'lod: std trisDrawn ' + sd.stats.trisDrawn + ' formula');
  ok(sd.stats.trisDrawn < sd.stats.tris, 'lod: std trisDrawn ' + sd.stats.trisDrawn + ' < total ' + sd.stats.tris);
  ok(tg.index.count === c0.cars * 6 && bg.index.count === c0.beams * 20 * 6, 'lod: index buffers untouched (counts == R9)');
  ok(sd.stats.cars === c0.cars && sd.stats.beams === c0.beams && sd.stats.tris === c0.tris, 'lod: counts imagery unchanged');
  // setLOD / setQuality transitions
  sd.setLOD(2);
  ok(sd.stats === sdStatsRef, 'lod: stats object identity across setLOD');
  ok(sd.stats.lod === 2 && sd.stats.tier === 'low' && sd.stats.beamsDrawn === 8, 'lod: setLOD(2) -> low, 8 beams');
  ok(sd.stats.carsDrawn <= Math.ceil(sd.stats.cars * 0.38) && sd.stats.carsDrawn > 0, 'lod: low cars ' + sd.stats.carsDrawn + ' <= 38%');
  ok(tg.drawRange.count === sd.stats.carsDrawn * 6 && bg.drawRange.count === 8 * 20 * 6, 'lod: low drawRange');
  ok(sd.stats.trisDrawn === sd.stats.carsDrawn * 2 + 8 * 20 * 2 + TRI_PILLAR, 'lod: low trisDrawn formula');
  sd.setQuality('hi');
  ok(sd.stats.lod === 0 && sd.stats.carsDrawn === sd.counts.cars && sd.stats.beamsDrawn === sd.counts.beams, 'lod: setQuality("hi") restores full LOD');
  ok(tg.drawRange.count === sd.counts.cars * 6 && bg.drawRange.count === sd.counts.beams * 20 * 6, 'lod: full drawRange restored');
  ok(sd.stats.trisDrawn === sd.stats.tris, 'lod: full trisDrawn == tris');
  sd.setQuality('std');
  ok(sd.stats.lod === 1 && sd.stats.beamsDrawn === 12 && sd.stats.tier === 'std', 'lod: setQuality("std") -> lod 1');
  sd.setQuality('ultra');
  ok(sd.stats.lod === 0 && sd.stats.tier === 'ultra', 'lod: setQuality("ultra") -> lod 0');
  sd.setQuality(1.5);
  ok(sd.stats.lod === 0, 'lod: numeric setQuality does not change lod');
  sd.setLOD('std'); ok(sd.stats.lod === 1 && sd.stats.tier === 'std', 'lod: setLOD("std")');
  sd.setLOD('low'); ok(sd.stats.lod === 2 && sd.stats.tier === 'low', 'lod: setLOD("low")');
  sd.setLOD('ultra'); ok(sd.stats.lod === 0 && sd.stats.tier === 'ultra', 'lod: setLOD("ultra")');
  sd.setLOD(7); ok(sd.stats.lod === 2, 'lod: setLOD(7) clamps to 2');
  sd.setLOD(-1); ok(sd.stats.lod === 0, 'lod: setLOD(-1) clamps to 0');
  sd.setLOD('garbage'); ok(sd.stats.lod === 0, 'lod: setLOD("garbage") ignored');
  ok(sd.stats === sdStatsRef && Object.keys(sd.stats).slice().sort().join(',') === STATS_KEYS, 'lod: stats identity + key set stable');
  sd.dispose();
  // opts.quality / opts.tier / opts.lod overrides
  const q1 = mk({ density: 0.8, quality: 'std' });
  ok(q1.stats.lod === 1 && q1.stats.tier === 'std', 'lod: opts.quality std overrides density');
  q1.dispose();
  const q2 = mk({ density: 1.0, quality: 'std' });
  ok(q2.stats.lod === 1 && q2.stats.cars === 480 && q2.stats.carsDrawn <= Math.ceil(480 * 0.62) && q2.stats.carsDrawn >= 240, 'lod: quality std + density 1.0 (' + q2.stats.carsDrawn + ')');
  q2.dispose();
  const q3 = mk({ density: 0.55, quality: 'hi' });
  ok(q3.stats.lod === 0 && q3.stats.carsDrawn === q3.counts.cars, 'lod: explicit hi overrides std density inference');
  q3.dispose();
  const q4 = mk({ density: 0.8, tier: 'low' });
  ok(q4.stats.lod === 2 && q4.stats.tier === 'low' && q4.stats.beamsDrawn === 8, 'lod: opts.tier low');
  q4.dispose();
  const q5 = mk({ density: 0.8, lod: 2 });
  ok(q5.stats.lod === 2 && q5.stats.tier === 'low', 'lod: opts.lod 2');
  q5.dispose();
  const q6 = mk({ density: 0.2 });
  ok(q6.stats.lod === 1 && q6.stats.cars === 120 && q6.stats.beamsDrawn === 12, 'lod: floor density 0.2 -> std (120 cars)');
  q6.dispose();
  console.log('P lod', JSON.stringify({ std: { cars: 264, drawn: 162, beams: 12, trisDrawn: 2084 }, low: { beams: 8 }, statsKeys: Object.keys(s).length }));
}

// ───────────────────────────── Q. R9 baseline equivalence vs round-9 reference module ──────
{
  const baselinePath = resolve(HERE, '../../../../docs/g0a-refs/round9/modules/neon_life.js');
  if (existsSync(baselinePath)) {
    try {
      const mod = await import(pathToFileURL(baselinePath).href);
      const mkOpts = (bill) => ({ density: 0.8, pixelRatio: 1.5, billboards: [bill] });
      const cam = makeCam();
      const billA = new THREE.MeshStandardMaterial({ name: 'mega_ads', emissive: new THREE.Color(1, 1, 1), emissiveIntensity: 3.5 });
      const billB = new THREE.MeshStandardMaterial({ name: 'mega_ads', emissive: new THREE.Color(1, 1, 1), emissiveIntensity: 3.5 });
      const base = mod.createNeonLife(new THREE.Scene(), mkOpts(billA));
      const v4 = createNeonLife(new THREE.Scene(), mkOpts(billB));
      ok(JSON.stringify(base.counts) === JSON.stringify(v4.counts), 'r9-equiv: counts identical');
      ok(JSON.stringify(base.lanes) === JSON.stringify(v4.lanes), 'r9-equiv: lanes identical');
      ok(JSON.stringify(base.anchors) === JSON.stringify(v4.anchors), 'r9-equiv: anchors identical');
      ok(JSON.stringify(base.layout) === JSON.stringify(v4.layout), 'r9-equiv: layout identical');
      ok(base.planSource === v4.planSource, 'r9-equiv: planSource identical');
      ok(buffersEqual(geometryBuffers(base), geometryBuffers(v4)), 'r9-equiv: geometry buffers byte-identical');
      for (const k of ['group', 'update', 'setQuality', 'setPixelRatio', 'resize', 'dispose', 'counts', 'materials', 'holo', 'anchors', 'lanes', 'layout', 'obstacles', 'planSource', 'setShow', 'tune', 'show', 'setProgram', 'setLOD', 'stats']) {
        ok(v4[k] !== undefined, 'r9-equiv: v4 return key ' + k + ' present');
      }
      ok(JSON.stringify(Object.keys(v4.tune)) === JSON.stringify(['beam', 'pillar', 'traffic', 'beacon']), 'r9-equiv: tune exactly 4 keys in R9 order');
      ok(v4.tune.beam === 1 && v4.tune.pillar === 1 && v4.tune.traffic === 1 && v4.tune.beacon === 1, 'r9-equiv: tune defaults 1');
      const R9_LEGACY = {
        NeonTraffic: ['uTime', 'uLevel', 'uShow', 'uCam'],
        NeonBeacons: ['uTime', 'uLevel', 'uFocal', 'uPR', 'uShow', 'uShowPhase'],
        NeonSearchlights: ['uTime', 'uLevel', 'uShow'],
        NeonSkyPillar: ['uTime', 'uLevel', 'uShow'],
      };
      const NEW_UNIFORMS = ['uProgram', 'uShowRate', 'uPre'];
      const diff = (mode) => {
        let bad = 0;
        for (let mi = 0; mi < base.materials.length; mi++) {
          const ma = v4.materials[mi], mb = base.materials[mi];
          if (ma.name !== mb.name) { bad++; continue; }
          const keys = mode === 'legacy' ? R9_LEGACY[mb.name] : Object.keys(mb.uniforms);
          for (const k of keys) {
            const va = ma.uniforms[k].value, vb = mb.uniforms[k].value;
            if (typeof vb === 'number') { if (va !== vb) bad++; }
            else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) bad++; }
          }
          for (const k of NEW_UNIFORMS) {
            if (ma.uniforms[k].value !== 0) bad++;
          }
        }
        return bad;
      };
      let u1 = 0, b1 = 0, frames = 0;
      for (let i = 0; i < 120; i++) {
        const state = i % 4 === 0 ? undefined : { nightF: Math.max(0, Math.min(1, (i - 10) / 70)), duskF: i < 25 ? 0.6 : 0, stormF: i % 11 === 0 ? 0.7 : 0, dayF: i > 100 ? 0.3 : 0 };
        const camI = i % 13 === 0 ? null : cam;
        v4.setShow(0, (i * 0.37) % 1);
        if (i % 5 === 0) v4.setShow(0);
        base.update(1 / 60, i / 60, camI, state);
        v4.update(1 / 60, i / 60, camI, state);
        frames++;
        u1 += diff('all');
        if (billA.emissiveIntensity !== billB.emissiveIntensity) b1++;
      }
      ok(u1 === 0, 'r9-equiv: ' + u1 + ' uniform mismatches over ' + frames + ' rest frames (new uniforms all 0)');
      ok(b1 === 0, 'r9-equiv: billboard emissive mismatches ' + b1);
      // show frames: R9 legacy uniforms stay identical while a show runs (program A / 2-arg call)
      let u2 = 0;
      for (let i = 0; i < 120; i++) {
        const L = 0.2 + 0.8 * Math.abs(Math.sin(i * 0.21));
        const ph = (i * 0.073) % 1;
        base.setShow(L, ph);
        v4.setShow(L, ph);
        base.update(1 / 60, 2 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        v4.update(1 / 60, 2 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        u2 += diff('legacy');
      }
      ok(u2 === 0, 'r9-equiv: R9 legacy uniforms identical on 120 show frames (' + u2 + ' mismatches)');
      // show 2.0 programs (B/C) with pre ramp then reset: every uniform back to the R9 control
      let u4 = 0;
      for (let i = 0; i < 90; i++) {
        const L = 0.3 + 0.7 * Math.abs(Math.sin(i * 0.17));
        const ph = (i * 0.11) % 1;
        const pr = i % 3;
        base.setShow(L, ph);
        v4.setShow(L, ph, pr, 0.5);
        base.update(1 / 60, 4 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        v4.update(1 / 60, 4 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        base.setShow(0, 0);
        v4.setShow(0, 0);
        base.update(1 / 60, 5 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        v4.update(1 / 60, 5 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        u4 += diff('all');
      }
      ok(u4 === 0, 'r9-equiv: after program B/C shows + setShow(0,0), all uniforms equal R9 control (' + u4 + ' mismatches)');
      ok(buffersEqual(geometryBuffers(base), geometryBuffers(v4)), 'r9-equiv: geometry buffers still identical after 330 frames');
      ok(JSON.stringify(base.counts) === JSON.stringify(v4.counts), 'r9-equiv: counts still identical');
      base.dispose(); v4.dispose();
      console.log('Q r9-equiv', JSON.stringify({ baseline: baselinePath, restMismatch: u1, billMismatch: b1, showLegacyMismatch: u2, recoveryMismatch: u4 }));
    } catch (err) {
      console.log('FAIL r9-equiv threw:', String(err && err.stack || err));
      fails++;
    }
  } else {
    console.log('Q r9-equiv skipped (R9 module reference not found at ' + baselinePath + ')');
  }
}

// ───────────────────────────── R. R10 shader formula audit (palette / rate / pre) ─────────
{
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
  const mix3 = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
  const evalJS = (expr, vars) => {
    const names = Object.keys(vars);
    const fn = new Function(...names, 'return (' + expr + ');');
    return fn(...names.map((n) => vars[n]));
  };
  const evalClamped = (expr, vars) => {
    const names = Object.keys(vars);
    const fn = new Function(...names, 'clamp', 'abs', 'return (' + expr + ');');
    return fn(...names.map((n) => vars[n]), clamp, Math.abs);
  };
  const near = (a, b, eps) => Math.abs(a - b) <= (eps || 1e-9) * Math.max(1, Math.abs(a), Math.abs(b));
  const parseTint = (src, fnName) => {
    const re = new RegExp('vec3 ' + fnName + '\\(float p\\) \\{\\s*vec3 c = mix\\(vec3\\(([^)]*)\\), vec3\\(([^)]*)\\), clamp\\(p, 0\\.0, 1\\.0\\)\\);\\s*return mix\\(c, vec3\\(([^)]*)\\), clamp\\(p - 1\\.0, 0\\.0, 1\\.0\\)\\);\\s*\\}');
    const m = re.exec(src);
    if (!m) return null;
    const v = (s) => s.split(',').map((x) => Number(x.trim()));
    return { a: v(m[1]), b: v(m[2]), c: v(m[3]) };
  };
  const evalTint = (t, p) => mix3(mix3(t.a, t.b, clamp(p, 0, 1)), t.c, clamp(p - 1, 0, 1));
  const primShaders = [['TRAFFIC_FS', 'progTint'], ['BEACON_VS', 'progTint'], ['BEAM_FS', 'progTint'], ['PILLAR_FS', 'progTint0']];
  for (const [name, fn] of primShaders) {
    const t = parseTint(SHADERS[name], fn);
    ok(!!t, 'formula: ' + name + ' ' + fn + ' parsed');
    if (!t) continue;
    for (let p = 0; p < 3; p++) {
      const got = evalTint(t, p);
      const want = SHOW_PROGRAMS[p].primary;
      ok(near(got[0], want[0]) && near(got[1], want[1]) && near(got[2], want[2]), 'formula: ' + name + ' primary program ' + p + ' == SHOW_PROGRAMS (' + got.map((x) => x.toFixed(3)) + ')');
    }
  }
  const sec = parseTint(SHADERS.PILLAR_FS, 'progTint1');
  ok(!!sec, 'formula: PILLAR_FS progTint1 parsed');
  if (sec) {
    for (let p = 0; p < 3; p++) {
      const got = evalTint(sec, p);
      const want = SHOW_PROGRAMS[p].secondary;
      ok(near(got[0], want[0]) && near(got[1], want[1]) && near(got[2], want[2]), 'formula: PILLAR_FS secondary program ' + p + ' == SHOW_PROGRAMS');
    }
  }
  const grabExpr = (src, re, label) => {
    const m = re.exec(src);
    ok(!!m, 'formula: ' + label + ' parsed');
    return m ? m[1] : 'NaN';
  };
  const gHot = grabExpr(SHADERS.TRAFFIC_FS, /float hot = ([^;]+);/, 'TRAFFIC_FS hot');
  ok(evalClamped(gHot, { uProgram: 0 }) === 0 && evalClamped(gHot, { uProgram: 1 }) === 0 && evalClamped(gHot, { uProgram: 2 }) === 1, 'formula: hot = clamp(uProgram-1,0,1) -> 0/0/1');
  const gMulT = grabExpr(SHADERS.TRAFFIC_FS, /gain \*= ([^;]+);/, 'TRAFFIC_FS gain pre/hot');
  ok(evalJS(gMulT, { uPre: 0, hot: 0, uShow: 0 }) === 1, 'formula: traffic gain multiplier == 1 at rest');
  ok(near(evalJS(gMulT, { uPre: 1, hot: 0, uShow: 0 }), 1.10), 'formula: traffic pre lift +10 %');
  ok(near(evalJS(gMulT, { uPre: 0, hot: 1, uShow: 1 }), 1.25), 'formula: traffic hot (C) +25 % at show 1');
  const gBeat = grabExpr(SHADERS.TRAFFIC_FS, /float beat = ([^;]+);/, 'TRAFFIC_FS beat');
  const beatJS = gBeat.replace(/sin\(/g, 'Math.sin(');
  ok(evalJS(beatJS, { uShow: 0, uTime: 3.3, t: 0.4, uShowRate: 0.5 }) === 1, 'formula: traffic beat == 1 at uShow 0 (any rate)');
  ok(near(evalJS(beatJS, { uShow: 1, uTime: 0.25, t: 0, uShowRate: 0 }), 1.22, 1e-6), 'formula: traffic beat at 1 Hz quarter wave == 1.22');
  for (const name of ['TRAFFIC_FS', 'BEACON_VS', 'BEAM_FS', 'PILLAR_FS']) {
    const amt = grabExpr(SHADERS[name], /float amt = ([^;]+);/, name + ' amt');
    ok(evalJS(amt, { uShow: 0, uPre: 0 }) === 0, 'formula: ' + name + ' amt(0,0) == 0');
    ok(evalJS(amt, { uShow: 1, uPre: 0 }) === 1, 'formula: ' + name + ' amt(1,0) == 1');
    ok(near(evalJS(amt, { uShow: 0, uPre: 1 }), 0.30), 'formula: ' + name + ' amt(0,1) == 0.30');
  }
  const gBlinkMul = grabExpr(SHADERS.BEACON_VS, /vBlink = vBlink \* \(([^;]+)\) \+ uPre \* 0\.22 \* pow\(preWave, 6\.0\);/, 'BEACON_VS vBlink extra');
  ok(evalJS(gBlinkMul, { uPre: 0, hot: 0, uShow: 0 }) === 1, 'formula: beacon pre/hot multiplier == 1 at rest');
  ok(near(evalJS(gBlinkMul, { uPre: 1, hot: 0, uShow: 0 }), 1.10), 'formula: beacon pre lift +10 %');
  ok(near(evalJS(gBlinkMul, { uPre: 0, hot: 1, uShow: 1 }), 1.25), 'formula: beacon hot (C) +25 %');
  const gBeamMul = grabExpr(SHADERS.BEAM_FS, /gain \*= ([^;]+);/, 'BEAM_FS gain pre/hot');
  ok(evalJS(gBeamMul, { uPre: 0, hot: 0, uShow: 0 }) === 1, 'formula: beam gain multiplier == 1 at rest');
  ok(near(evalJS(gBeamMul, { uPre: 1, hot: 0, uShow: 1 }), 1.16), 'formula: beam pre lift +16 %');
  ok(near(evalJS(gBeamMul, { uPre: 0, hot: 1, uShow: 1 }), 1.25), 'formula: beam hot (C) +25 %');
  const gSwing = grabExpr(SHADERS.BEAM_VS, /float sw = ([^;]+);/, 'BEAM_VS sw');
  ok(near(evalJS(gSwing, { uTime: 10, uShowRate: 0, aPhase: 0.3 }), 10 * 0.16 + 0.3, 1e-12), 'formula: beam swing phase == R9 at rate 0');
  ok(SHADERS.PILLAR_FS.includes('sin(uTime * 18.8495559)'), 'formula: pillar baseline 3 Hz pulse kept');
  const gPulseMix = grabExpr(SHADERS.PILLAR_FS, /pulse = mix\(pulse, pulseR, (.+)\);/, 'PILLAR_FS pulse mix');
  ok(evalClamped(gPulseMix, { uShowRate: 0 }) === 0, 'formula: pillar pulse mix weight 0 at rate 0 (program A / rest)');
  ok(evalClamped(gPulseMix, { uShowRate: 0.5 }) === 1 && evalClamped(gPulseMix, { uShowRate: -0.25 }) === 1, 'formula: pillar pulse mix weight 1 at B (+0.5) and C (-0.25)');
  const gPillarMul = grabExpr(SHADERS.PILLAR_FS, /gain \*= ([^;]+);/, 'PILLAR_FS gain pre/hot');
  ok(evalJS(gPillarMul, { uPre: 0, hot: 0, uShow: 0 }) === 1, 'formula: pillar gain multiplier == 1 at rest');
  ok(near(evalJS(gPillarMul, { uPre: 1, hot: 0, uShow: 1 }), 1.15), 'formula: pillar pre lift +15 %');
  ok(near(evalJS(gPillarMul, { uPre: 0, hot: 1, uShow: 1 }), 1.35), 'formula: pillar hot (C) +35 %');
  console.log('R formulas', JSON.stringify({ palettePrograms: 3, tintFns: 5, restIdentity: '1.0/0.0' }));
}

// ───────────────────────────── S. R10 determinism + zero-alloc (programs / pre / LOD) ─────
{
  const cam = makeCam();
  const run = (life) => {
    for (let i = 0; i < 240; i++) {
      const prog = ((i / 40) | 0) % 3;
      if (i % 40 < 8) life.setShow(0, 0, prog, 1 - (i % 40) / 8);
      else life.setShow(0.15 + 0.85 * Math.abs(Math.sin(i * 0.07)), (i * 0.013) % 1, prog);
      if (i === 80) life.setLOD(1);
      if (i === 140) life.setLOD(2);
      if (i === 200) life.setLOD(0);
      life.update(1 / 60, i / 60, cam, { nightF: 0.8 + 0.2 * Math.sin(i * 0.05), duskF: i % 9 === 0 ? 0.3 : 0, stormF: i % 13 === 0 ? 0.4 : 0 });
    }
  };
  const a = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1.5 });
  const b = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1.5 });
  run(a); run(b);
  let uniBad = 0;
  for (let m = 0; m < 4; m++) {
    for (const k of Object.keys(a.materials[m].uniforms)) {
      const va = a.materials[m].uniforms[k].value, vb = b.materials[m].uniforms[k].value;
      if (typeof vb === 'number') { if (va !== vb) uniBad++; }
      else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) uniBad++; }
    }
  }
  ok(uniBad === 0, 'det-v4: ' + uniBad + ' uniform mismatches between identically driven instances');
  ok(JSON.stringify(a.stats) === JSON.stringify(b.stats), 'det-v4: stats identical after 240 show-2.0 frames');
  ok(JSON.stringify(a.show()) === JSON.stringify(b.show()), 'det-v4: show() identical');
  ok(a.group.children[0].geometry.drawRange.count === b.group.children[0].geometry.drawRange.count, 'det-v4: LOD drawRange identical');
  ok(JSON.stringify(a.counts) === JSON.stringify(b.counts), 'det-v4: counts identical');
  ok(a.stats !== b.stats, 'det-v4: separate stats objects');
  a.dispose(); b.dispose();

  // zero-alloc: 20 000 frames cycling programs (numeric), pre ramps and LOD changes
  const life = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 });
  const statsRef = life.stats;
  const statsKeys = Object.keys(life.stats).slice().sort().join(',');
  const state = { nightF: 1, duskF: 0, stormF: 0 };
  for (let i = 0; i < 300; i++) { life.setShow(0.5, i / 300, i % 3, i % 2 ? 0.5 : 0); life.update(1 / 60, i / 60, cam, state); }
  let growBytes = null;
  if (typeof global.gc === 'function') {
    global.gc();
    const h0 = process.memoryUsage().heapUsed;
    for (let i = 0; i < 20000; i++) {
      life.setShow(0.2 + 0.8 * Math.abs(Math.sin(i * 0.05)), (i % 100) / 100, i % 3, i % 7 === 0 ? 0.4 : 0);
      if (i % 500 === 0) life.setLOD(i % 1000 === 0 ? 0 : 1);
      life.update(1 / 60, 5 + i / 60, cam, state);
    }
    global.gc();
    growBytes = process.memoryUsage().heapUsed - h0;
    ok(growBytes < 400 * 1024, 'zero-alloc-v4: heap growth ' + growBytes + ' B over 20 000 frames (limit 400 KiB)');
  } else {
    for (let i = 0; i < 20000; i++) {
      life.setShow(0.2 + 0.8 * Math.abs(Math.sin(i * 0.05)), (i % 100) / 100, i % 3, i % 7 === 0 ? 0.4 : 0);
      if (i % 500 === 0) life.setLOD(i % 1000 === 0 ? 0 : 1);
      life.update(1 / 60, 5 + i / 60, cam, state);
    }
  }
  ok(life.stats === statsRef && Object.keys(life.stats).slice().sort().join(',') === statsKeys, 'zero-alloc-v4: stats identity + key set stable over 20 000 frames');
  ok(life.stats.frames === 20300, 'zero-alloc-v4: frames counter ' + life.stats.frames);
  checkUniformsFinite(life, 'zero-alloc-v4 end');
  life.dispose();
  console.log('S alloc-v4', JSON.stringify({ frames: 20300, gc: typeof global.gc === 'function', growBytes }));
}
'''


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main():
    p = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_R9
    with open(p, encoding="utf-8") as f:
        st = f.read()
    if sha256_text(st) != R9_ST_SHA:
        raise SystemExit("FAIL R9 selftest sha %s != %s" % (sha256_text(st), R9_ST_SHA))
    for label, old in (("header", OLD_HEADER), ("import", OLD_IMPORT), ("tail", OLD_TAIL)):
        if st.count(old) != 1:
            raise SystemExit("FAIL anchor %s matched %d times" % (label, st.count(old)))
    st = st.replace(OLD_HEADER, NEW_HEADER, 1)
    st = st.replace(OLD_IMPORT, NEW_IMPORT, 1)
    st = st.replace(OLD_TAIL, SECTIONS + "\n" + NEW_TAIL, 1)
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "selftest.mjs")
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(st)
    print("selftest_sha256=%s" % sha256_text(st))
    print("bytes=%d lines=%d" % (len(st.encode("utf-8")), st.count("\n") + 1))


if __name__ == "__main__":
    main()
