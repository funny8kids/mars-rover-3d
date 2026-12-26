#!/usr/bin/env python3
"""build_selftest_v5.py — generate out/selftest.mjs (neon_life v5, Round 11 m10) from the
Round-10 v4 selftest (sha256 checked) by appending Round-11 sections T–X and updating the
header / import / final tag. Sections A–S of the R10 selftest are kept verbatim: they must pass
on v5 unmodified, so the file doubles as an R8 + R9 + R10 compatibility proof.

Usage: python3 scripts/build_selftest_v5.py [r10_selftest_path]
"""
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MEMBER = os.path.dirname(HERE)
OUT_DIR = os.path.join(MEMBER, "out")
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_R10 = os.path.join(REPO, ".ultramath", "smy30sq63", "m8", "out", "selftest.mjs")
R10_ST_SHA = "e3d89277b544dad3ada9254e801746d6a4c124775109da19264d11db5eb0d594"

NEW_HEADER = """// selftest.mjs — neon_life v5 (Round 11, m10). Run with:  node out/selftest.mjs
// (optional: node --expose-gc out/selftest.mjs   adds heap-growth probes)
//
// Superset of the Round-10 v4 selftest: sections A–S are kept verbatim (they pass on v5
// unmodified, so the file doubles as an R8 + R9 + R10 compatibility proof) and sections T–X
// cover Round 11:
// T  v5 graded LOD ladder: LOD_LEVELS table, setLODLevel/fractional/setLOD new names,
//    pillar-shell drawRange, setTrisBudget, opts.lodLevel / opts.trisBudget, R10 purity
// U  v5 shader formula audit: v5 terms are exact x1 no-ops at defaults; response tide/strobe/
//    swell ranges per program; burst wave peaks; balance multiplier
// V  v5 runtime API: setBurst/pulseBurst envelopes, state.burst/env.burst feeds, showBalance
//    per-program per-layer deltas, response.level/setShowResponse, show().burst
// W  v5 determinism + 20 000-frame zero-alloc with burst/response/balance/fractional LOD
// X  v5 vs Round-10 reference module: exports/return keys/uniform superset, buffers/counts
//    byte-equal, 120 rest + 180 show frames all R10 uniforms bit-equal (new uniforms 0)
//
// (v4 header)"""

OLD_IMPORT = "import { createNeonLife, SHADERS, SHOW_PROGRAMS } from './neon_life.js';"
NEW_IMPORT = "import { createNeonLife, SHADERS, SHOW_PROGRAMS, LOD_LEVELS, BURST_SCHEDULE, BURST_AUTO_TIMING } from './neon_life.js';"

OLD_TAIL = "console.log(JSON.stringify({ selftest: 'neon_life_v4', ok: fails === 0, fails, checks }));"
NEW_TAIL = "console.log(JSON.stringify({ selftest: 'neon_life_v5', ok: fails === 0, fails, checks }));"

SECTIONS = r'''
// ───────────────────────────── T. R11 v5 graded LOD ladder ────────────────────────────────
{
  const mk = (opts) => createNeonLife(new THREE.Scene(), { pixelRatio: 1, ...opts });
  ok(Object.isFrozen(LOD_LEVELS) && LOD_LEVELS.length === 6, 'lod5: LOD_LEVELS frozen, 6 rungs');
  ok(LOD_LEVELS.map((r) => r.level).join(',') === '0,1,2,3,4,5', 'lod5: rung levels 0..5');
  ok(LOD_LEVELS.map((r) => r.tier).join(',') === 'hi,std,low,eco,min,micro', 'lod5: rung tiers hi/std/low/eco/min/micro');
  ok(LOD_LEVELS.map((r) => r.carFrac).join(',') === '1,0.62,0.38,0.3,0.22,0.15', 'lod5: carFrac ladder');
  ok(LOD_LEVELS.map((r) => r.beams).join(',') === '999,12,8,6,4,3', 'lod5: beam ladder');
  ok(LOD_LEVELS.map((r) => r.pillarShells).join(',') === '2,2,2,1,1,1', 'lod5: pillar shell switch at rung 3');
  const SHELL_TRIS = 8 * 40 * 2;   // PSLICE * PSEG * 2 = 640
  const hi = mk({ density: 0.8 });
  const c0 = JSON.parse(JSON.stringify(hi.counts));
  ok(c0.draws === 4 && c0.tris === 2768 && c0.cars === 384 && c0.beams === 18, 'lod5: R10 counts unchanged at density 0.8 (' + c0.cars + '/' + c0.beams + '/' + c0.tris + ')');
  ok(hi.stats.lod === 0 && hi.stats.tier === 'hi' && hi.stats.trisDrawn === 2768, 'lod5: default density 0.8 -> hi rung 0');
  const tg = hi.group.children[0].geometry, bg = hi.group.children[2].geometry, pg = hi.group.children[3].geometry;
  ok(pg.drawRange.count === Infinity, 'lod5: pillar drawRange starts full (Infinity)');
  const seen = [], carsSeen = [];
  for (let lv = 0; lv <= 5; lv++) {
    hi.setLODLevel(lv);
    const st = hi.stats;
    const wantCars = lv <= 0 ? 384 : lv <= 2 ? null : Math.max(1, Math.round(384 * LOD_LEVELS[lv].carFrac));
    const wantBeams = lv === 0 ? 18 : LOD_LEVELS[lv].beams;
    const wantShells = LOD_LEVELS[lv].pillarShells;
    ok(st.lod === lv, 'lod5: setLODLevel(' + lv + ') -> stats.lod ' + st.lod);
    ok(st.tier === LOD_LEVELS[lv].tier, 'lod5: rung ' + lv + ' tier ' + st.tier);
    ok(st.beamsDrawn === wantBeams, 'lod5: rung ' + lv + ' beams ' + st.beamsDrawn + ' == ' + wantBeams);
    if (wantCars !== null) ok(st.carsDrawn === wantCars, 'lod5: rung ' + lv + ' cars ' + st.carsDrawn + ' == exact ' + wantCars);
    ok(st.trisDrawn === st.carsDrawn * 2 + st.beamsDrawn * 40 + wantShells * SHELL_TRIS, 'lod5: rung ' + lv + ' trisDrawn formula ' + st.trisDrawn);
    ok(tg.drawRange.start === 0 && tg.drawRange.count === st.carsDrawn * 6, 'lod5: rung ' + lv + ' traffic drawRange');
    ok(bg.drawRange.start === 0 && bg.drawRange.count === st.beamsDrawn * 120, 'lod5: rung ' + lv + ' beam drawRange');
    const wantPillar = wantShells === 2 ? Infinity : wantShells * 8 * 40 * 6;
    ok(pg.drawRange.count === wantPillar, 'lod5: rung ' + lv + ' pillar drawRange ' + pg.drawRange.count + ' == ' + wantPillar);
    ok(JSON.stringify(hi.counts) === JSON.stringify(c0), 'lod5: rung ' + lv + ' geometry counts untouched');
    seen.push(st.trisDrawn);
    carsSeen.push(st.carsDrawn);
  }
  ok(seen[0] > seen[1] && seen[1] > seen[2] && seen[2] > seen[3] && seen[3] > seen[4] && seen[4] > seen[5], 'lod5: trisDrawn strictly falls across rungs (' + seen.join(' > ') + ')');
  ok(carsSeen[0] >= carsSeen[1] && carsSeen[1] >= carsSeen[2] && carsSeen[2] >= carsSeen[3] && carsSeen[3] >= carsSeen[4] && carsSeen[4] >= carsSeen[5], 'lod5: carsDrawn non-increasing across rungs (' + carsSeen.join(' >= ') + ')');
  ok(seen[5] === carsSeen[5] * 2 + 3 * 40 + 640 && carsSeen[5] === Math.round(384 * 0.15), 'lod5: micro trisDrawn ' + seen[5]);
  // integer rungs 0/1/2 via setLODLevel == legacy setLOD exactly (R10 purity)
  const a = mk({ density: 0.55 }), b = mk({ density: 0.55 });
  for (const lv of [0, 1, 2]) {
    a.setLOD(lv);
    b.setLODLevel(lv);
    ok(a.stats.lod === b.stats.lod && a.stats.tier === b.stats.tier && a.stats.carsDrawn === b.stats.carsDrawn
      && a.stats.beamsDrawn === b.stats.beamsDrawn && a.stats.trisDrawn === b.stats.trisDrawn, 'lod5: setLODLevel(' + lv + ') == setLOD(' + lv + ')');
    ok(b.group.children[3].geometry.drawRange.count === Infinity, 'lod5: legacy rung ' + lv + ' pillar full');
  }
  // fractional levels interpolate continuously and switch shells only at rung 3
  const f = mk({ density: 0.8 });
  const lerpCars = (a, b) => Math.round(a + (b - a) * 0.5);
  f.setLODLevel(0.5);
  ok(f.stats.lod === 0.5 && f.stats.tier === 'hi', 'lod5: fractional 0.5 keeps lower rung tier hi');
  ok(f.stats.carsDrawn === lerpCars(carsSeen[0], carsSeen[1]), 'lod5: 0.5 cars ' + f.stats.carsDrawn + ' == lerp(' + carsSeen[0] + ',' + carsSeen[1] + ')');
  ok(f.stats.beamsDrawn === 15, 'lod5: 0.5 beams 15 (got ' + f.stats.beamsDrawn + ')');
  ok(f.stats.trisDrawn === f.stats.carsDrawn * 2 + 15 * 40 + 1280, 'lod5: 0.5 trisDrawn ' + f.stats.trisDrawn);
  f.setLODLevel(2.5);
  ok(f.stats.lod === 2.5 && f.stats.tier === 'low' && f.stats.beamsDrawn === 7 && f.group.children[3].geometry.drawRange.count === Infinity, 'lod5: 2.5 interpolates low->eco, shells still 2');
  ok(f.stats.carsDrawn === lerpCars(carsSeen[2], carsSeen[3]), 'lod5: 2.5 cars ' + f.stats.carsDrawn + ' == lerp(' + carsSeen[2] + ',' + carsSeen[3] + ')');
  f.setLODLevel(3.5);
  ok(f.stats.lod === 3.5 && f.stats.tier === 'eco' && f.stats.beamsDrawn === 5, 'lod5: 3.5 eco->min, beams 5 (got ' + f.stats.beamsDrawn + ')');
  ok(f.stats.carsDrawn === lerpCars(carsSeen[3], carsSeen[4]), 'lod5: 3.5 cars ' + f.stats.carsDrawn + ' == lerp(' + carsSeen[3] + ',' + carsSeen[4] + ')');
  ok(f.group.children[3].geometry.drawRange.count === 8 * 40 * 6, 'lod5: 3.5 pillar inner shell only (1920 idx)');
  f.setLODLevel(9);
  ok(f.stats.lod === 5 && f.stats.tier === 'micro', 'lod5: setLODLevel(9) clamps to micro');
  f.setLODLevel(-3);
  ok(f.stats.lod === 0 && f.stats.tier === 'hi' && f.group.children[3].geometry.drawRange.count === Infinity, 'lod5: setLODLevel(-3) clamps to 0, pillar restored');
  f.setLODLevel('eco');
  ok(f.stats.lod === 3 && f.stats.tier === 'eco', 'lod5: setLODLevel("eco") -> 3');
  f.setLOD('min');
  ok(f.stats.lod === 4 && f.stats.tier === 'min', 'lod5: setLOD("min") -> 4');
  f.setLODLevel('micro');
  ok(f.stats.lod === 5 && f.stats.tier === 'micro', 'lod5: setLODLevel("micro") -> 5');
  const before = f.stats.lod;
  f.setLODLevel('garbage');
  ok(f.stats.lod === before, 'lod5: setLODLevel("garbage") ignored');
  // setTrisBudget: pick the finest rung that fits; budgets from the ladder itself
  const bud = mk({ density: 0.8 });
  const ladderTris = seen.slice();
  for (let lv = 0; lv <= 5; lv++) {
    const got = bud.setTrisBudget(ladderTris[lv]);
    ok(bud.stats.lod === lv && got === ladderTris[lv], 'lod5: setTrisBudget(' + ladderTris[lv] + ') -> rung ' + bud.stats.lod + ' tris ' + got);
  }
  bud.setTrisBudget(ladderTris[2] - 1);
  ok(bud.stats.lod === 3 && bud.stats.trisDrawn <= ladderTris[2] - 1, 'lod5: budget rung2-1 -> rung 3 (' + bud.stats.trisDrawn + ')');
  bud.setLODLevel(0);
  const mid = bud.stats.trisDrawn;
  ok(bud.setTrisBudget(NaN) === mid && bud.stats.lod === 0, 'lod5: setTrisBudget(NaN) ignored');
  ok(bud.setTrisBudget(0) === mid && bud.stats.lod === 0, 'lod5: setTrisBudget(0) ignored');
  ok(bud.setTrisBudget(1) === ladderTris[5] && bud.stats.lod === 5, 'lod5: setTrisBudget(1) floors at micro');
  // opts.lodLevel / opts.trisBudget
  const o1 = mk({ density: 0.55, lodLevel: 'eco' });
  ok(o1.stats.lod === 3 && o1.stats.tier === 'eco', 'lod5: opts.lodLevel eco');
  const o2 = mk({ density: 0.8, lodLevel: 2.25 });
  ok(o2.stats.lod === 2.25 && o2.stats.tier === 'low', 'lod5: opts.lodLevel 2.25');
  const o3 = mk({ density: 0.8, trisBudget: ladderTris[3] });
  ok(o3.stats.lod === 3 && o3.stats.trisDrawn === ladderTris[3], 'lod5: opts.trisBudget -> rung 3');
  const o4 = mk({ density: 0.8 });
  ok(o4.stats.lod === 0 && o4.stats.trisDrawn === 2768, 'lod5: no v5 opts -> R10 inference (hi)');
  const r = mk({ density: 0.55 });
  r.setLODLevel(4);
  r.setLOD(1);
  const ref = mk({ density: 0.55 });
  ok(r.stats.lod === 1 && r.stats.tier === 'std' && r.stats.carsDrawn === ref.stats.carsDrawn && r.stats.beamsDrawn === 12
    && r.stats.trisDrawn === 2084 && r.group.children[3].geometry.drawRange.count === Infinity, 'lod5: setLOD(1) after fine rung == R10 std (2084)');
  console.log('T lod5', JSON.stringify({ density08: seen, micro: seen[5], statsKeys: Object.keys(hi.stats).length }));
}

// ───────────────────────────── U. R11 v5 shader formula audit ───────────────────────────────
{
  const G = (expr, env) => {
    const names = Object.keys(env);
    const fn = new Function(...names, 'clamp', 'abs', 'sin', 'cos', 'pow', 'mix', 'max', 'min',
      'return (' + expr + ');');
    return fn(...names.map((n) => env[n]),
      (v, a, b) => (v < a ? a : v > b ? b : v), Math.abs, Math.sin, Math.cos, Math.pow,
      (a, b, t) => a + (b - a) * t, Math.max, Math.min);
  };
  const nearU = (a, b, eps) => Math.abs(a - b) <= (eps || 1e-9) * Math.max(1, Math.abs(a), Math.abs(b));
  const v5Block = (name, terminator) => {
    const src = SHADERS[name];
    const i = src.indexOf('// R11 v5 (every factor below');
    ok(i >= 0, 'v5f: ' + name + ' has the v5 block marker');
    const j = src.indexOf(terminator, i);
    ok(j > i, 'v5f: ' + name + ' v5 block terminator found');
    return src.slice(i, j);
  };
  const runV5 = (block, inputs) => {
    const env = Object.assign({}, inputs);
    for (const raw of block.split('\n')) {
      const s = raw.replace(/\/\/.*$/, '').trim();
      const m = /^(?:float\s+)?(\w+)\s*(\*=|=)\s*(.+);$/.exec(s);
      if (!m) continue;
      if (m[3].indexOf('vec3(') >= 0) continue;   // colour flash lines checked by text below
      const val = G(m[3], env);
      if (m[2] === '=') env[m[1]] = val; else env[m[1]] = env[m[1]] * val;
    }
    return env;
  };
  const blocks = {
    TRAFFIC_FS: v5Block('TRAFFIC_FS', '\n  gl_FragColor'),
    BEACON_VS: v5Block('BEACON_VS', 'vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);'),
    BEAM_FS: v5Block('BEAM_FS', '\n  gl_FragColor'),
    PILLAR_FS: v5Block('PILLAR_FS', '\n  gl_FragColor'),
  };
  ok(SHADERS.TRAFFIC_FS.match(/gain \*= /g).length === 4, 'v5f: TRAFFIC_FS has 4 gain*= terms (R10 + resp + burst + bal)');
  ok(SHADERS.BEAM_FS.match(/gain \*= /g).length === 4, 'v5f: BEAM_FS has 4 gain*= terms');
  ok(SHADERS.PILLAR_FS.match(/gain \*= /g).length === 4, 'v5f: PILLAR_FS has 4 gain*= terms');
  ok(SHADERS.BEACON_VS.match(/vBlink \*= /g).length === 3, 'v5f: BEACON_VS has 3 vBlink*= terms');
  ok(SHADERS.TRAFFIC_FS.includes('col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);'), 'v5f: traffic warm-white burst mix');
  ok(SHADERS.BEACON_VS.includes('vCol = mix(vCol, vec3(1.0, 0.86, 0.64), 0.35 * uBurst);'), 'v5f: beacon warm-white burst mix');
  ok(SHADERS.BEAM_FS.includes('col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);'), 'v5f: beam warm-white burst mix');
  ok(SHADERS.PILLAR_FS.includes('col = mix(col, vec3(1.0, 0.86, 0.64), 0.30 * uBurst);'), 'v5f: pillar warm-white burst mix');
  const baseTraffic = { uProgram: 0, uShow: 1, uTime: 1.3, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBurstAz: 0, uBal: 0, vAz: 0.7, t: 0.4, hot: 0, gain: 1 };
  const baseBeacon = { uProgram: 0, uShow: 1, uTime: 1.3, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBurstAz: 0, uBal: 0, az: 0.7, hot: 0, vBlink: 1 };
  const baseBeam = { uProgram: 0, uShow: 1, uTime: 1.3, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBal: 0, vPhase: 0.37, vFrac: 0.4, hot: 0, gain: 1 };
  const basePillar = { uProgram: 0, uShow: 1, uTime: 1.3, uShowRate: 0, uResp: 0, uBurst: 0, uBurstPhase: 0, uBal: 0, vFrac: 0.4, hot: 0, gain: 1 };
  const withHot = (o, p) => Object.assign({}, o, { uProgram: p, hot: Math.max(0, Math.min(1, p - 1)) });
  const cases = [
    ['TRAFFIC_FS', baseTraffic, 'gain', [0.30, 0.40, 0.35]],
    ['BEACON_VS', baseBeacon, 'vBlink', [0.35, 0.55, 0.35]],
    ['BEAM_FS', baseBeam, 'gain', [0.30, 0.45, 0.40]],
    ['PILLAR_FS', basePillar, 'gain', [0.30, 0.40, 0.45]],
  ];
  for (const [name, base, outKey, amp] of cases) {
    for (const p of [0, 1, 2]) {
      const env = runV5(blocks[name], withHot(base, p));
      ok(env[outKey] === 1, 'v5f: ' + name + ' program ' + p + ' defaults -> ' + outKey + ' exactly 1 (got ' + env[outKey] + ')');
    }
    for (const p of [0, 1, 2]) {
      const env = runV5(blocks[name], withHot(base, p));
      const want = [p === 0 ? 1 : 0, p === 1 ? 1 : 0, p === 2 ? 1 : 0];
      ok(env.wA === want[0] && env.wB === want[1] && env.wC === want[2], 'v5f: ' + name + ' weights program ' + p + ' -> ' + [env.wA, env.wB, env.wC].join('/'));
    }
    // response ranges: uResp 1, uShow 1 -> multiplier within 1 +/- amp/2, and it explores the band
    for (const p of [0, 1, 2]) {
      let lo = 1e9, hi = -1e9;
      for (let ti = 0; ti < 40; ti++) {
        for (let si = 0; si < 40; si++) {
          const inp = withHot(Object.assign({}, base, { uResp: 1, uShow: 1, uTime: ti * 0.173 + 0.11 }), p);
          if (name === 'TRAFFIC_FS') inp.vAz = si * 0.157;
          else if (name === 'BEACON_VS') inp.az = si * 0.157;
          else if (name === 'BEAM_FS') { inp.vPhase = si / 40; inp.vFrac = ti / 40; }
          else inp.vFrac = si / 40;
          const v = runV5(blocks[name], inp)[outKey];
          if (v < lo) lo = v;
          if (v > hi) hi = v;
        }
      }
      const a2 = amp[p] / 2;
      ok(lo >= 1 - a2 - 1e-9 && hi <= 1 + a2 + 1e-9, 'v5f: ' + name + ' program ' + p + ' response range [' + lo.toFixed(4) + ',' + hi.toFixed(4) + '] within +/-' + a2);
      ok(hi - lo > amp[p] * 0.85, 'v5f: ' + name + ' program ' + p + ' response span ' + (hi - lo).toFixed(4) + ' > 0.85*' + amp[p]);
    }
  }
  // burst peaks and floors at uBurst 1
  {
    let e = runV5(blocks.TRAFFIC_FS, Object.assign({}, baseTraffic, { uBurst: 1, vAz: 0 }));
    ok(nearU(e.gain, 1.65), 'v5f: traffic burst front 1.65 (' + e.gain + ')');
    e = runV5(blocks.TRAFFIC_FS, Object.assign({}, baseTraffic, { uBurst: 1, vAz: Math.PI }));
    ok(nearU(e.gain, 1.15), 'v5f: traffic burst floor 1.15 (' + e.gain + ')');
    e = runV5(blocks.BEACON_VS, Object.assign({}, baseBeacon, { uBurst: 1, az: 0 }));
    ok(nearU(e.vBlink, 2.15), 'v5f: beacon burst front 2.15 (' + e.vBlink + ')');
    e = runV5(blocks.BEACON_VS, Object.assign({}, baseBeacon, { uBurst: 1, az: Math.PI }));
    ok(nearU(e.vBlink, 1.30), 'v5f: beacon burst floor 1.30 (' + e.vBlink + ')');
    e = runV5(blocks.BEAM_FS, Object.assign({}, baseBeam, { uBurst: 1, vPhase: 0, uBurstPhase: 0 }));
    ok(nearU(e.gain, 1.65), 'v5f: beam burst front 1.65 (' + e.gain + ')');
    e = runV5(blocks.BEAM_FS, Object.assign({}, baseBeam, { uBurst: 1, vPhase: 0.5, uBurstPhase: 0 }));
    ok(nearU(e.gain, 1.20), 'v5f: beam burst floor 1.20 (' + e.gain + ')');
    let pLo = 1e9, pHi = -1e9;
    for (let i = 0; i < 200; i++) {
      const v = runV5(blocks.PILLAR_FS, Object.assign({}, basePillar, { uBurst: 1, vFrac: i / 200 })).gain;
      if (v < pLo) pLo = v;
      if (v > pHi) pHi = v;
    }
    ok(nearU(pHi, 1.65) && nearU(pLo, 1.25), 'v5f: pillar burst range [' + pLo.toFixed(3) + ',' + pHi.toFixed(3) + '] == [1.25,1.65]');
  }
  // balance multiplier
  for (const [name, base, outKey] of cases) {
    const inp = Object.assign({}, base, { uBal: 0.25 });
    ok(nearU(runV5(blocks[name], inp)[outKey], 1.25), 'v5f: ' + name + ' uBal 0.25 -> x1.25');
    const inp2 = Object.assign({}, base, { uBal: -0.4 });
    ok(nearU(runV5(blocks[name], inp2)[outKey], 0.6), 'v5f: ' + name + ' uBal -0.4 -> x0.6');
  }
  console.log('U formulas5', JSON.stringify({ noop: 4, programs: 3, burstPeaks: { traffic: 1.65, beacon: 2.15, beam: 1.65, pillar: 1.65 } }));
}

// ───────────────────────────── V. R11 v5 runtime API: burst / balance / response ───────────
{
  const cam = makeCam();
  const nearV = (a, b) => Math.abs(a - b) <= 1e-12 * Math.max(1, Math.abs(a), Math.abs(b));
  const mk = (opts) => createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1, ...opts });
  const night = { nightF: 1, duskF: 0, stormF: 0 };
  const life = mk({});
  const U = (m, k) => life.materials[m].uniforms[k].value;
  const V5U = ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'];
  ok(typeof life.setLODLevel === 'function' && typeof life.setTrisBudget === 'function', 'v5: LOD setters present');
  ok(typeof life.setBurst === 'function' && typeof life.pulseBurst === 'function' && typeof life.setShowResponse === 'function', 'v5: burst/response setters present');
  ok(life.showBalance && ['A', 'B', 'C'].every((id) => ['traffic', 'beacon', 'beam', 'pillar'].every((k) => life.showBalance[id][k] === 1)), 'v5: showBalance default all 1');
  ok(life.response && life.response.level === 0, 'v5: response.level default 0');
  life.update(1 / 60, 1, cam, night);
  for (let m = 0; m < 4; m++) {
    for (const k of V5U) {
      if (k === 'uBurstAz' && m >= 2) { ok(!(k in life.materials[m].uniforms), 'v5: material ' + m + ' has no uBurstAz'); continue; }
      ok(U(m, k) === 0, 'v5: rest material ' + m + ' ' + k + ' === 0');
    }
  }
  ok(life.show().burst === 0, 'v5: show().burst 0 at rest');
  life.setBurst(0.5, 1.25, 0.3);
  life.update(1 / 60, 1.05, cam, night);
  for (let m = 0; m < 4; m++) ok(U(m, 'uBurst') === 0.5 && U(m, 'uBurstPhase') === 0.3, 'v5: setBurst(0.5) material ' + m);
  ok(U(0, 'uBurstAz') === 1.25 && U(1, 'uBurstAz') === 1.25, 'v5: uBurstAz on traffic + beacons');
  ok(life.show().burst === 0.5, 'v5: show().burst 0.5');
  ok(life.setBurst(4) === 1 && life.setBurst(-2) === 0 && life.setBurst('x') === 0, 'v5: setBurst clamps / junk -> 0');
  life.setBurst(0);
  life.update(1 / 60, 1.1, cam, night);
  for (let m = 0; m < 4; m++) ok(U(m, 'uBurst') === 0, 'v5: setBurst(0) clears uBurst');
  // pulseBurst deterministic envelope
  const p1 = mk({}), p2 = mk({});
  p1.pulseBurst(1, 0.4);
  p2.pulseBurst(1, 0.4);
  const envAt = (l, t) => { l.update(1 / 60, t, cam, night); return l.materials[1].uniforms.uBurst.value; };
  const ts = [0.0, 0.03, 0.06, 0.2, 0.53, 0.8, 0.999, 1.0, 1.2];
  const want = ts.map((t) => {
    if (t < 0 || t >= 1) return 0;
    const atk = t < 0.06 ? t / 0.06 : 1;
    const dec = 1 - (t - 0.06) / 0.94;
    return atk * dec * dec;
  });
  let envBad = 0, envP2Bad = 0;
  for (let i = 0; i < ts.length; i++) {
    const e1 = envAt(p1, ts[i]);
    const e2 = envAt(p2, ts[i]);
    if (!nearV(e1, want[i])) { envBad++; console.log('  burst env', ts[i], e1, want[i]); }
    if (e1 !== e2) envP2Bad++;
  }
  ok(envBad === 0, 'v5: pulseBurst envelope matches analytic curve (' + envBad + ' bad)');
  ok(envP2Bad === 0, 'v5: pulseBurst deterministic across instances');
  ok(envAt(p1, 0.06) === 1, 'v5: pulseBurst peak 1 at 0.06 s');
  p1.setBurst(0.5);
  p1.update(1 / 60, 0.53, cam, night);
  ok(nearV(p1.materials[0].uniforms.uBurst.value, 0.5), 'v5: direct setBurst 0.5 > pulse env 0.25 at 0.53 s');
  // state.burst / env.burst feeds
  const envObj = {};
  const e3 = mk({ env: envObj });
  envObj.burst = 0.7; envObj.burstPhase = 0.25; envObj.burstAz = 2.0;
  e3.update(1 / 60, 1.0, cam, night);
  ok(e3.materials[0].uniforms.uBurst.value === 0.7 && e3.materials[1].uniforms.uBurstPhase.value === 0.25
    && e3.materials[1].uniforms.uBurstAz.value === 2.0 && e3.show().burst === 0.7, 'v5: env.burst feeds uniforms');
  const st = { nightF: 1, duskF: 0, stormF: 0, burst: 0.4, burstPhase: 0.6, burstAz: 1.0 };
  e3.update(1 / 60, 1.1, cam, st);
  ok(e3.materials[0].uniforms.uBurst.value === 0.7, 'v5: max(env.burst, state.burst) wins (' + e3.materials[0].uniforms.uBurst.value + ')');
  envObj.burst = 0.2;
  e3.update(1 / 60, 1.2, cam, st);
  ok(e3.materials[0].uniforms.uBurst.value === 0.4 && e3.materials[1].uniforms.uBurstPhase.value === 0.6 && e3.materials[1].uniforms.uBurstAz.value === 1.0, 'v5: state.burst 0.4 > env.burst 0.2');
  envObj.burst = 0; delete st.burst;
  e3.update(1 / 60, 1.3, cam, night);
  ok(e3.materials[0].uniforms.uBurst.value === 0, 'v5: burst feeds cleared -> 0');
  // showBalance: per-program per-layer delta, gated by show
  const bl = mk({});
  bl.setShow(1, 0.25, 1);          // program B
  bl.update(1 / 60, 1.0, cam, night);
  for (let m = 0; m < 4; m++) ok(bl.materials[m].uniforms.uBal.value === 0, 'v5: default balance -> uBal 0 material ' + m);
  bl.showBalance.B.pillar = 0.6; bl.showBalance.B.traffic = 1.25;
  bl.update(1 / 60, 1.05, cam, night);
  ok(nearV(bl.materials[3].uniforms.uBal.value, -0.4), 'v5: B.pillar 0.6 -> uBal -0.4 (' + bl.materials[3].uniforms.uBal.value + ')');
  ok(nearV(bl.materials[0].uniforms.uBal.value, 0.25), 'v5: B.traffic 1.25 -> uBal +0.25');
  ok(bl.materials[2].uniforms.uBal.value === 0 && bl.materials[1].uniforms.uBal.value === 0, 'v5: untouched layers stay 0');
  bl.showBalance.A.pillar = 0.5; bl.showBalance.C.pillar = 0.5;
  bl.update(1 / 60, 1.1, cam, night);
  ok(nearV(bl.materials[3].uniforms.uBal.value, -0.4), 'v5: program A/C balance not applied while B runs');
  bl.setShow(1, 0.25, 2);          // C
  bl.update(1 / 60, 1.15, cam, night);
  ok(nearV(bl.materials[3].uniforms.uBal.value, -0.5), 'v5: C.pillar 0.5 -> uBal -0.5');
  bl.showBalance.C.beam = NaN; bl.showBalance.C.beacon = -3; bl.showBalance.C.pillar = 'x';
  bl.update(1 / 60, 1.2, cam, night);
  ok(bl.materials[3].uniforms.uBal.value === 0 && bl.materials[2].uniforms.uBal.value === 0 && bl.materials[1].uniforms.uBal.value === 0, 'v5: junk balance -> 1 (uBal 0)');
  bl.showBalance.C.pillar = 6;
  bl.update(1 / 60, 1.25, cam, night);
  ok(bl.materials[3].uniforms.uBal.value === 3, 'v5: balance clamped to 4 (uBal 3)');
  bl.showBalance.C.pillar = 1;
  bl.setShow(0, 0);
  bl.showBalance.C.pillar = 0.5;
  bl.update(1 / 60, 1.3, cam, night);
  ok(bl.materials[3].uniforms.uBal.value === 0, 'v5: balance gated off when show level 0');
  // response.level
  const rs = mk({});
  rs.setShow(1, 0.25, 0);
  rs.update(1 / 60, 1.0, cam, night);
  for (let m = 0; m < 4; m++) ok(rs.materials[m].uniforms.uResp.value === 0, 'v5: default response 0 material ' + m);
  rs.response.level = 1;
  rs.update(1 / 60, 1.05, cam, night);
  for (let m = 0; m < 4; m++) ok(rs.materials[m].uniforms.uResp.value === 1, 'v5: response.level 1 -> uResp 1 material ' + m);
  ok(rs.setShowResponse(0.25) === 0.25, 'v5: setShowResponse(0.25)');
  rs.update(1 / 60, 1.1, cam, night);
  ok(rs.materials[0].uniforms.uResp.value === 0.25, 'v5: uResp 0.25');
  rs.setShowResponse(NaN);
  ok(rs.response.level === 0.25, 'v5: setShowResponse(NaN) ignored');
  ok(rs.setShowResponse(7) === 1 && rs.setShowResponse(-2) === 0, 'v5: setShowResponse clamps 0..1');
  ok(mk({ showResponse: 1 }).response.level === 1 && mk({ showResponse: 0.5 }).response.level === 0.5, 'v5: opts.showResponse initial');
  // new channels never touch the R10 uniforms / stats
  rs.setShow(1, 0.25, 1); rs.response.level = 1; rs.setBurst(1, 0.5, 0.5); rs.showBalance.B.pillar = 0.5;
  rs.update(1 / 60, 2, cam, night);
  ok(rs.materials[0].uniforms.uShow.value === 1 && rs.materials[1].uniforms.uShowPhase.value === 0.25
    && rs.materials[0].uniforms.uProgram.value === 1 && rs.materials[0].uniforms.uShowRate.value === 0.5
    && rs.materials[3].uniforms.uLevel.value === 1, 'v5: R10 show uniforms untouched by v5 channels');
  ok(rs.stats.show === 1 && rs.stats.program === 1 && rs.stats.rate === 1.5, 'v5: stats unchanged by v5 channels');
  life.dispose(); p1.dispose(); p2.dispose(); e3.dispose(); bl.dispose(); rs.dispose();
  // burstAuto (opt-in): scheduled burst replay from state.clock + state.nightF using BURST_SCHEDULE
  ok(Object.isFrozen(BURST_SCHEDULE) && BURST_SCHEDULE.length === 3
    && BURST_SCHEDULE.every((b) => b.times.length >= 8 && b.times.length === b.power.length),
    'v5: BURST_SCHEDULE 3 programs, power length == burst count (' + BURST_SCHEDULE.map((b) => b.times.length).join('/') + ')');
  ok(BURST_SCHEDULE.every((b) => b.times.every((t, i) => i === 0 || t > b.times[i - 1]) && b.times[b.times.length - 1] < 28),
    'v5: burst times strictly increasing and inside the 28 s show');
  ok(Object.isFrozen(BURST_AUTO_TIMING) && BURST_AUTO_TIMING.period === 120 && BURST_AUTO_TIMING.duration === 28 && BURST_AUTO_TIMING.startAt === 8, 'v5: BURST_AUTO_TIMING 120/28/8');
  const autoOff = mk({});
  autoOff.update(1 / 60, 10.078, cam, { nightF: 1, duskF: 0, stormF: 0, clock: 10.078 });
  ok(autoOff.materials[0].uniforms.uBurst.value === 0, 'v5: burstAuto default off -> uBurst 0 with clock state');
  const auto = mk({ burstAuto: true });
  const stAt = (clk, nf = 1) => { auto.update(1 / 60, clk, cam, { nightF: nf, duskF: 0, stormF: 0, clock: clk }); return auto.materials[0].uniforms.uBurst.value; };
  const A0 = BURST_SCHEDULE[0].times[0], B0 = BURST_SCHEDULE[1].times[0], C0 = BURST_SCHEDULE[2].times[0];
  const eA0 = stAt(8 + A0 + 0.06);
  ok(nearV(eA0, Math.min(1, BURST_SCHEDULE[0].power[0] * 0.75)), 'v5: burstAuto A burst0 peak ' + eA0);
  const eA0mid = stAt(8 + A0 + 0.53);
  ok(eA0mid > 0.05 && eA0mid < eA0, 'v5: burstAuto A burst0 decays (' + eA0mid + ')');
  ok(stAt(8 + A0 + 1.05) === 0, 'v5: burstAuto A burst0 ended -> 0');
  ok(nearV(stAt(120 + 8 + B0 + 0.06), Math.min(1, BURST_SCHEDULE[1].power[0] * 0.75)), 'v5: burstAuto cycle 1 -> program B burst0');
  ok(nearV(stAt(240 + 8 + C0 + 0.06), Math.min(1, BURST_SCHEDULE[2].power[0] * 0.75)), 'v5: burstAuto cycle 2 -> program C burst0');
  ok(nearV(stAt(360 + 8 + A0 + 0.06), Math.min(1, BURST_SCHEDULE[0].power[0] * 0.75)), 'v5: burstAuto cycle 3 -> program A again');
  ok(stAt(8 + 30) === 0, 'v5: burstAuto outside show -> 0');
  ok(stAt(8 - 1.5) === 0, 'v5: burstAuto pre-window -> 0');
  ok(stAt(8 + A0 + 0.06, 0.2) === 0, 'v5: burstAuto nightF <= 0.3 -> 0');
  auto.setBurstAuto(false);
  ok(stAt(8 + A0 + 0.06) === 0, 'v5: setBurstAuto(false) -> 0');
  auto.setBurstAuto(true);
  ok(nearV(stAt(8 + A0 + 0.06), Math.min(1, BURST_SCHEDULE[0].power[0] * 0.75)), 'v5: setBurstAuto(true) resumes');
  // opts.burstSchedule override: custom 3-program table (times = [1, 2, 3], power = 1 / 0.8 / 0.4)
  const custom = [{ bursts: [1], power: [1] }, { bursts: [1], power: [0.8] }, { bursts: [1], power: [0.4] }];
  ok(typeof auto.setBurstSchedule === 'function', 'v5: setBurstSchedule present');
  const autoC = mk({ burstAuto: true, burstSchedule: custom });
  autoC.update(1 / 60, 8 + 1.06, cam, { nightF: 1, duskyF: 0, duskF: 0, stormF: 0, clock: 8 + 1.06 });
  ok(nearV(autoC.materials[0].uniforms.uBurst.value, 0.75), 'v5: opts.burstSchedule override A -> 0.75');
  autoC.update(1 / 60, 120 + 8 + 1.06, cam, { nightF: 1, duskF: 0, stormF: 0, clock: 120 + 8 + 1.06 });
  ok(nearV(autoC.materials[0].uniforms.uBurst.value, 0.6), 'v5: opts.burstSchedule override B -> 0.6');
  autoC.update(1 / 60, 240 + 8 + 1.06, cam, { nightF: 1, duskF: 0, stormF: 0, clock: 240 + 8 + 1.06 });
  ok(nearV(autoC.materials[0].uniforms.uBurst.value, 0.3), 'v5: opts.burstSchedule override C -> 0.3');
  autoC.dispose();
  // setBurstSchedule runtime override + m4 FIREWORKS_PROGRAMS shape ({ bursts: [{t, s}] })
  const autoD = mk({ burstAuto: true });
  ok(autoD.setBurstSchedule([{ bursts: [{ t: 2, s: 0.8 }] }, { bursts: [{ t: 2, s: 1.2 }] }, { bursts: [{ t: 2, s: 0.4 }] }]) === 3, 'v5: setBurstSchedule(m4 shape) -> 3 programs');
  autoD.update(1 / 60, 8 + 2.06, cam, { nightF: 1, duskF: 0, stormF: 0, clock: 8 + 2.06 });
  ok(nearV(autoD.materials[0].uniforms.uBurst.value, 0.6), 'v5: setBurstSchedule m4 shape A t=2 s=0.8 -> 0.6 (0.8*0.75)');
  autoD.update(1 / 60, 120 + 8 + 2.06, cam, { nightF: 1, duskF: 0, stormF: 0, clock: 120 + 8 + 2.06 });
  ok(nearV(autoD.materials[0].uniforms.uBurst.value, 0.9), 'v5: setBurstSchedule m4 shape B t=2 s=1.2 -> 0.9 (clamped 1.2*0.75)');
  autoD.dispose();
  autoOff.dispose(); auto.dispose();
  console.log('V api5', JSON.stringify({ burstPeak: 1, balance: 'B.pillar 0.6 -> -0.4', response: 'level 0..1', burstAuto: 'A/B/C 0.75 at burst+0.06', burstSchedule: 'override ok' }));
}

// ───────────────────────────── W. R11 v5 determinism + zero-alloc ────────────────────────────
{
  const cam = makeCam();
  const night = { nightF: 0.8, duskF: 0, stormF: 0 };
  const run = (life) => {
    for (let i = 0; i < 240; i++) {
      life.setShow(0.2 + 0.8 * Math.abs(Math.sin(i * 0.11)), (i * 0.013) % 1, i % 3, i % 7 === 0 ? 0.4 : 0);
      if (i === 30) life.response.level = 1;
      if (i === 40) { life.showBalance.B.pillar = 0.6; life.showBalance.C.beam = 1.3; }
      if (i === 50) life.pulseBurst(0.9, 0.7);
      if (i % 25 === 0) life.setLODLevel((i / 25) % 6 * 0.75);
      if (i === 120) life.setBurst(0.4, 1.1, 0.3);
      if (i === 160) life.setBurst(0);
      life.update(1 / 60, i / 60, cam, night);
    }
  };
  const a = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 }), b = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 });
  run(a); run(b);
  let bad = 0;
  for (let m = 0; m < 4; m++) {
    for (const k of Object.keys(a.materials[m].uniforms)) {
      const va = a.materials[m].uniforms[k].value, vb = b.materials[m].uniforms[k].value;
      if (typeof vb === 'number') { if (va !== vb) bad++; }
      else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) bad++; }
    }
  }
  ok(bad === 0, 'det-v5: ' + bad + ' uniform mismatches');
  ok(JSON.stringify(a.stats) === JSON.stringify(b.stats), 'det-v5: stats identical after 240 v5 frames');
  ok(JSON.stringify(a.show()) === JSON.stringify(b.show()), 'det-v5: show() identical');
  ok(JSON.stringify(a.counts) === JSON.stringify(b.counts), 'det-v5: counts identical');
  ok(a.group.children[0].geometry.drawRange.count === b.group.children[0].geometry.drawRange.count
    && a.group.children[2].geometry.drawRange.count === b.group.children[2].geometry.drawRange.count
    && a.group.children[3].geometry.drawRange.count === b.group.children[3].geometry.drawRange.count, 'det-v5: drawRange identical');
  a.dispose(); b.dispose();

  const life = createNeonLife(new THREE.Scene(), { density: 0.8, pixelRatio: 1 });
  const statsRef = life.stats;
  const statsKeys = Object.keys(life.stats).slice().sort().join(',');
  const state = { nightF: 1, duskF: 0, stormF: 0 };
  for (let i = 0; i < 300; i++) { life.setShow(0.5, i / 300, i % 3, i % 2 ? 0.5 : 0); life.update(1 / 60, i / 60, cam, state); }
  let growBytes = null;
  const drive = () => {
    for (let i = 0; i < 20000; i++) {
      life.setShow(0.2 + 0.8 * Math.abs(Math.sin(i * 0.05)), (i % 100) / 100, i % 3, i % 7 === 0 ? 0.4 : 0);
      if (i % 500 === 0) life.setLODLevel((i / 500) % 6);
      if (i % 137 === 0) life.pulseBurst(0.8, (i % 360) * 0.01745);
      if (i % 613 === 0) life.setShowResponse((i % 3) * 0.5);
      if (i % 811 === 0) life.showBalance.B.beam = 1 + (i % 4) * 0.1;
      life.update(1 / 60, 5 + i / 60, cam, state);
    }
  };
  if (typeof global.gc === 'function') {
    global.gc();
    const h0 = process.memoryUsage().heapUsed;
    drive();
    global.gc();
    growBytes = process.memoryUsage().heapUsed - h0;
    ok(growBytes < 400 * 1024, 'zero-alloc-v5: heap growth ' + growBytes + ' B over 20 000 frames (limit 400 KiB)');
  } else {
    drive();
  }
  ok(life.stats === statsRef && Object.keys(life.stats).slice().sort().join(',') === statsKeys, 'zero-alloc-v5: stats identity + key set stable');
  ok(life.stats.frames === 20300, 'zero-alloc-v5: frames counter ' + life.stats.frames);
  checkUniformsFinite(life, 'zero-alloc-v5 end');
  life.dispose();
  console.log('W alloc-v5', JSON.stringify({ frames: 20300, gc: typeof global.gc === 'function', growBytes }));
}

// ───────────────────────────── X. R11 v5 vs Round-10 reference module (superset) ────────────
{
  const baselinePath = resolve(HERE, '../../../../docs/g0a-refs/round10/modules/neon_life.js');
  if (existsSync(baselinePath)) {
    try {
      const mod = await import(pathToFileURL(baselinePath).href);
      const cam = makeCam();
      const mkOpts = (bill) => ({ density: 0.8, pixelRatio: 1.5, billboards: [bill] });
      const billA = new THREE.MeshStandardMaterial({ name: 'mega_ads', emissive: new THREE.Color(1, 1, 1), emissiveIntensity: 3.5 });
      const billB = new THREE.MeshStandardMaterial({ name: 'mega_ads', emissive: new THREE.Color(1, 1, 1), emissiveIntensity: 3.5 });
      const base = mod.createNeonLife(new THREE.Scene(), mkOpts(billA));
      const v5 = createNeonLife(new THREE.Scene(), mkOpts(billB));
      ok(JSON.stringify(base.counts) === JSON.stringify(v5.counts), 'v5-equiv: counts byte-identical to R10');
      ok(JSON.stringify(base.lanes) === JSON.stringify(v5.lanes), 'v5-equiv: lanes identical');
      ok(JSON.stringify(base.anchors) === JSON.stringify(v5.anchors), 'v5-equiv: anchors identical');
      ok(JSON.stringify(base.layout) === JSON.stringify(v5.layout), 'v5-equiv: layout identical');
      ok(JSON.stringify(base.obstacles) === JSON.stringify(v5.obstacles), 'v5-equiv: obstacles identical');
      ok(base.planSource === v5.planSource, 'v5-equiv: planSource identical');
      ok(buffersEqual(geometryBuffers(base), geometryBuffers(v5)), 'v5-equiv: geometry buffers byte-identical');
      const R10_KEYS = ['group', 'update', 'setQuality', 'setPixelRatio', 'resize', 'dispose', 'counts', 'materials', 'holo', 'anchors', 'lanes', 'layout', 'obstacles', 'planSource', 'setShow', 'tune', 'show', 'setProgram', 'setLOD', 'stats'];
      for (const k of R10_KEYS) ok(v5[k] !== undefined, 'v5-equiv: R10 return key ' + k + ' present');
      const V5_KEYS = ['setLODLevel', 'setTrisBudget', 'showBalance', 'response', 'setShowResponse', 'setBurst', 'pulseBurst', 'setBurstAuto', 'setBurstSchedule'];
      for (const k of V5_KEYS) ok(v5[k] !== undefined, 'v5-equiv: v5 return key ' + k + ' present');
      ok(JSON.stringify(Object.keys(v5.tune)) === JSON.stringify(['beam', 'pillar', 'traffic', 'beacon']), 'v5-equiv: tune exactly 4 keys in R9 order');
      const V5_UNIFORMS = {
        NeonTraffic: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
        NeonBeacons: ['uBurst', 'uBurstPhase', 'uBurstAz', 'uResp', 'uBal'],
        NeonSearchlights: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
        NeonSkyPillar: ['uBurst', 'uBurstPhase', 'uResp', 'uBal'],
      };
      let missing = 0, newInitBad = 0;
      for (let mi = 0; mi < base.materials.length; mi++) {
        const mb = base.materials[mi], ma = v5.materials[mi];
        if (ma.name !== mb.name) missing++;
        for (const k of Object.keys(mb.uniforms)) if (!(k in ma.uniforms)) missing++;
        for (const k of V5_UNIFORMS[mb.name]) {
          if (!(k in ma.uniforms)) missing++;
          else if (ma.uniforms[k].value !== 0) newInitBad++;
        }
      }
      ok(missing === 0, 'v5-equiv: v5 uniform keys are a superset of R10 (' + missing + ' missing)');
      ok(newInitBad === 0, 'v5-equiv: all v5-only uniforms start 0 (' + newInitBad + ' bad)');
      const diffAll = () => {
        let bad = 0;
        for (let mi = 0; mi < base.materials.length; mi++) {
          const mb = base.materials[mi], ma = v5.materials[mi];
          for (const k of Object.keys(mb.uniforms)) {
            const va = ma.uniforms[k].value, vb = mb.uniforms[k].value;
            if (typeof vb === 'number') { if (va !== vb) bad++; }
            else if (vb && vb.isVector3) { if (va.x !== vb.x || va.y !== vb.y || va.z !== vb.z) bad++; }
          }
          for (const k of V5_UNIFORMS[mb.name]) if (ma.uniforms[k].value !== 0) bad++;
        }
        return bad;
      };
      let d1 = 0, d2 = 0, d3 = 0, billBad = 0;
      for (let i = 0; i < 120; i++) {
        const state = i % 4 === 0 ? undefined : { nightF: Math.max(0, Math.min(1, (i - 10) / 70)), duskF: i < 25 ? 0.6 : 0, stormF: i % 11 === 0 ? 0.7 : 0, dayF: i > 100 ? 0.3 : 0 };
        const camI = i % 13 === 0 ? null : cam;
        v5.setShow(0, (i * 0.37) % 1);
        if (i % 5 === 0) v5.setShow(0);
        base.update(1 / 60, i / 60, camI, state);
        v5.update(1 / 60, i / 60, camI, state);
        d1 += diffAll();
        if (billA.emissiveIntensity !== billB.emissiveIntensity) billBad++;
      }
      ok(d1 === 0, 'v5-equiv: 120 rest frames identical to R10, v5 uniforms 0 (' + d1 + ' bad)');
      ok(billBad === 0, 'v5-equiv: billboard emissive identical (' + billBad + ' bad)');
      for (let i = 0; i < 180; i++) {
        const L = 0.2 + 0.8 * Math.abs(Math.sin(i * 0.13));
        const ph = (i * 0.071) % 1;
        const pr = i % 3;
        const pre = i % 5 === 0 ? 0.4 : 0;
        base.setShow(L, ph, pr, pre);
        v5.setShow(L, ph, pr, pre);
        base.update(1 / 60, 3 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        v5.update(1 / 60, 3 + i / 60, cam, { nightF: 1, duskF: 0, stormF: 0 });
        d2 += diffAll();
      }
      ok(d2 === 0, 'v5-equiv: 180 show frames (A/B/C + pre) identical to R10, v5 uniforms 0 (' + d2 + ' bad)');
      ok(JSON.stringify(base.stats) === JSON.stringify(v5.stats), 'v5-equiv: stats byte-identical after 300 frames');
      base.setShow({ level: 0.7, phase: 0.4, program: 'magenta', pre: 0.25 });
      v5.setShow({ level: 0.7, phase: 0.4, program: 'magenta', pre: 0.25 });
      base.update(1 / 60, 10, cam, { nightF: 1, duskF: 0, stormF: 0 });
      v5.update(1 / 60, 10, cam, { nightF: 1, duskF: 0, stormF: 0 });
      d3 += diffAll();
      base.setShow(0, 0); v5.setShow(0, 0);
      base.update(1 / 60, 10.1, cam, { nightF: 1, duskF: 0, stormF: 0 });
      v5.update(1 / 60, 10.1, cam, { nightF: 1, duskF: 0, stormF: 0 });
      d3 += diffAll();
      ok(d3 === 0, 'v5-equiv: string selector + reset identical to R10 (' + d3 + ' bad)');
      ok(buffersEqual(geometryBuffers(base), geometryBuffers(v5)), 'v5-equiv: geometry buffers still identical after 300 frames');
      base.dispose(); v5.dispose();
      // cross-member check: BURST_SCHEDULE must mirror the delivered m5 night_show v3 timetable
      const m5Path = resolve(HERE, '../../m5/out/night_show.js');
      if (existsSync(m5Path)) {
        try {
          const m5 = await import(pathToFileURL(m5Path).href);
          const FW = m5.NIGHT_SHOW_FIREWORKS;
          let same = Array.isArray(FW) && FW.length === 3;
          for (let p = 0; same && p < 3; p++) {
            same = FW[p].bursts.length === BURST_SCHEDULE[p].times.length && FW[p].power.length === BURST_SCHEDULE[p].power.length;
            for (let i = 0; same && i < FW[p].bursts.length; i++) same = FW[p].bursts[i] === BURST_SCHEDULE[p].times[i];
            for (let i = 0; same && i < FW[p].power.length; i++) same = FW[p].power[i] === BURST_SCHEDULE[p].power[i];
          }
          // informational only: m5 may still tune its table; opts.burstSchedule / setBurstSchedule
          // overrides the built-in mirror with the director's own export.
          console.log('X m5-timetable', JSON.stringify({ m5: m5Path, matched: same }));
        } catch (e) {
          console.log('X m5-timetable import failed (informational): ' + String(e && e.message || e));
        }
      } else {
        console.log('X m5-timetable skipped (m5 night_show.js not present)');
      }
      console.log('X r10-equiv', JSON.stringify({ baseline: baselinePath, rest: d1, show: d2, selector: d3, billBad }));
    } catch (err) {
      console.log('FAIL r10-equiv threw:', String(err && err.stack || err));
      fails++;
    }
  } else {
    console.log('X r10-equiv skipped (R10 module reference not found at ' + baselinePath + ')');
  }
}
'''


def sha256_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def main():
    p = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_R10
    with open(p, encoding="utf-8") as f:
        st = f.read()
    if sha256_text(st) != R10_ST_SHA:
        raise SystemExit("FAIL R10 selftest sha %s != %s" % (sha256_text(st), R10_ST_SHA))
    # header: replace the whole v4 header block (from the first line up to the last v4 section note)
    i0 = st.index("// selftest.mjs ")
    end_marker = "// S  show-2.0 + LOD determinism + 20 000-frame zero-alloc structural checks (+ heap probe)\n"
    i1 = st.index(end_marker) + len(end_marker)
    st = st[:i0] + NEW_HEADER + "\n" + st[i1:]
    if st.count(OLD_IMPORT) != 1:
        raise SystemExit("FAIL import anchor count %d" % st.count(OLD_IMPORT))
    st = st.replace(OLD_IMPORT, NEW_IMPORT, 1)
    if st.count(OLD_TAIL) != 1:
        raise SystemExit("FAIL tail anchor count %d" % st.count(OLD_TAIL))
    wrapped = "async function runV5Sections() {\n" + SECTIONS + "\n}\nawait runV5Sections();\n"
    st = st.replace(OLD_TAIL, wrapped + "\n" + NEW_TAIL, 1)
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "selftest.mjs")
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(st)
    print("selftest_sha256=%s" % sha256_text(st))
    print("bytes=%d lines=%d" % (len(st.encode("utf-8")), st.count("\n") + 1))


if __name__ == "__main__":
    main()
