#!/usr/bin/env node
// tools/qa/fun-risk.mjs — WP-F3 货运/救援 风险↔收益 QA.
// Run:  .scratch/node/bin/node tools/qa/fun-risk.mjs
//
// What it proves:
//   1. API + data contract stayed compatible (old exports, save keys, mission data).
//   2. Tier / radius / speed / hold / impact / cooldown boundaries behave exactly as documented.
//   3. A scripted drive over all 5 cargo routes and the 4-drone rescue yields the same
//      deterministic result twice, never NaN, never an endless loop.
//   4. Before/after tables: the OLD scoring formula is recomputed from the SAME trajectory
//      (damage & time were not changed), so the delta is purely the new grade/clean/time rules.
//   5. Fun metrics: score variance across play styles, score cliffs ("decision points"),
//      and failure-cause readability.
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '../..');

// Browser surface the imported modules touch on import — identical to the swarm brief mock.
globalThis.localStorage = { _d: {}, getItem(k) { return this._d[k] ?? null; }, setItem(k, v) { this._d[k] = String(v); }, removeItem(k) { delete this._d[k]; } };
globalThis.document = {
  body: { classList: { add() {}, remove() {}, toggle() {} }, appendChild() {} },
  documentElement: { style: { setProperty() {} }, lang: '' },
  getElementById() { return null; },
  createElement() { return { style: { setProperty() {} }, classList: { add() {} }, append() {} }; },
  querySelector() { return null; }, querySelectorAll() { return []; }, addEventListener() {},
};
globalThis.window = globalThis;

const D = await import(pathToFileURL(path.join(root, 'src/deliveries.js')).href);
const F = await import(pathToFileURL(path.join(root, 'src/frontier.js')).href);
const I18N = await import(pathToFileURL(path.join(root, 'src/i18n.js')).href);

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else { fail++; failures.push(msg); console.log('  FAIL ' + msg); } }
function eq(actual, expected, msg) { ok(Object.is(actual, expected), `${msg} (got ${JSON.stringify(actual)}, want ${JSON.stringify(expected)})`); }
function near(a, b, tol, msg) { ok(Number.isFinite(a) && Math.abs(a - b) <= tol, `${msg} (got ${a}, want ${b}±${tol})`); }
function section(name, fn) {
  const p0 = pass, f0 = fail;
  fn();
  console.log(`[${fail === f0 ? 'PASS' : 'FAIL'}] ${name}  (${pass - p0} checks)`);
}
const audio = { cues: [], cue(n) { this.cues.push(n); } };
const clearStore = () => { localStorage._d = {}; };
const CJK = /[\u3400-\u9fff]/;
const sum = a => a.reduce((x, y) => x + y, 0);
const variance = a => { const m = sum(a) / a.length; return sum(a.map(v => (v - m) ** 2)) / a.length; };

// ═════════════════════════════════════════════════════════════════════════════
// 0. Syntax check (same binary that runs this script)
// ═════════════════════════════════════════════════════════════════════════════
section('syntax: node --check on both modules', () => {
  for (const rel of ['src/deliveries.js', 'src/frontier.js']) {
    const r = spawnSync(process.execPath, ['--check', path.join(root, rel)], { encoding: 'utf8' });
    eq(r.status, 0, `node --check ${rel}: ${r.stderr}`);
  }
});

// ═════════════════════════════════════════════════════════════════════════════
// 1. API + data contract
// ═════════════════════════════════════════════════════════════════════════════
section('API + data contract', () => {
  for (const k of ['deliveries', 'freight', 'freightBest', 'freightText', 'mineHaul', 'packageStep', 'stormRelay'])
    ok(k in D, `deliveries.js still exports ${k}`);
  for (const k of ['circuit', 'landmarkMask', 'newPatrol', 'patrolRadius', 'patrolText', 'ping', 'records', 'rescueRoute',
    'scanLandmark', 'signalBest', 'siteColor', 'siteGuide', 'siteMask', 'stepPatrol', 'visitSite'])
    ok(k in F, `frontier.js still exports ${k}`);
  for (const k of ['stopRadius', 'cargoTiers', 'clockTiers', 'cleanLegPt', 'cleanRunPt', 'hitScale', 'cargoTier', 'clockTier',
    'cargoPct', 'cargoCourseBonus', 'recordFreight', 'cargoScore'])
    ok(k in D, `deliveries.js adds ${k}`);
  for (const k of ['healthTiers', 'patrolClockTiers', 'chainPt', 'chainCap', 'directPt', 'directAllow', 'directPad',
    'cleanRunPt', 'timeRate', 'healthTier', 'patrolClock', 'patrolLegBonus', 'patrolFinishBonus'])
    ok(k in F, `frontier.js adds ${k}`);

  eq(D.deliveries.length, 3, 'three story deliveries');
  eq(D.deliveries.map(c => c.limit).join(','), '95,108,125', 'delivery limits unchanged');
  eq(D.mineHaul.limit, 112, 'mineHaul limit unchanged');
  eq(D.stormRelay.limit, 138, 'stormRelay limit unchanged');
  eq(D.mineHaul.job, 3, 'mineHaul job 3');
  eq(D.stormRelay.job, 4, 'stormRelay job 4');
  eq(D.deliveries.map(c => c.stops.length).join(','), '3,4,5', 'stop counts unchanged');
  for (let i = 0; i < 3; i++) {
    const c = D.freight(i);
    eq(c.job, i, `freight(${i}).job`);
    eq(c.path.length, c.stops.length, `freight(${i}).path length`);
    ok(c.path.every((p, j) => p[0] === c.stops[j][0] && p[1] === c.stops[j][1]), `freight(${i}).path == stops`);
  }
  eq(D.hitScale(D.freight(2)), 4, 'gyro fragile ×4');
  eq(D.hitScale(D.freight(0)), 2, 'normal cargo ×2');
  eq(D.hitScale(D.mineHaul), 2, 'mine ×2');
  eq(D.hitScale(D.stormRelay), 2, 'storm ×2');
  eq(D.hitScale({ job: 2 }), 4, 'legacy job===2 still ×4');
  eq(F.rescueRoute.path.length, 8, 'rescue route 4 drones × (pod,site)');
  eq(F.circuit.path.length, 32, 'rift circuit 32 gates');
  eq(F.patrolRadius, 8.5, 'patrolRadius unchanged');
  eq(F.siteColor.length, 4, 'siteColor 4');
  eq(F.siteGuide.length, 4, 'siteGuide 4');
  ok(F.siteMask() === 0 && F.signalBest() === 0 && F.landmarkMask() === 0, 'fresh save reads empty');
});

// ═════════════════════════════════════════════════════════════════════════════
// 2. Cargo pure grades & boundaries
// ═════════════════════════════════════════════════════════════════════════════
section('cargo tiers / clock tiers / percent', () => {
  eq(D.cargoTier(100).id, 'S', 'integrity 100 -> S');
  eq(D.cargoTier(99.999).id, 'A', '99.999 -> A');
  eq(D.cargoTier(80).id, 'A', '80 -> A');
  eq(D.cargoTier(79.999).id, 'B', '79.999 -> B');
  eq(D.cargoTier(50).id, 'B', '50 -> B');
  eq(D.cargoTier(49.999).id, 'C', '49.999 -> C');
  eq(D.cargoTier(0.001).id, 'C', '0.001 -> C');
  eq(D.cargoTier(0).id, 'C', '0 -> C (alive check happens in packageStep)');
  eq(D.cargoTier(NaN).id, 'C', 'NaN -> C, never throws');
  ok(D.cargoTiers.every(t => t.zh && t.en && t.zh !== t.en), 'every tier has zh+en titles');
  ok(D.clockTiers.every(t => t.zh && t.en && t.zh !== t.en), 'every clock tier has zh+en titles');
  const c = { limit: 100 };
  eq(D.clockTier(c, 69).id, 'rush', 'left 31% -> rush');
  eq(D.clockTier(c, 70).id, 'rush', 'left exactly 30% -> rush');
  eq(D.clockTier(c, 70.001).id, 'steady', 'left 29.999% -> steady');
  eq(D.clockTier(c, 88).id, 'steady', 'left exactly 12% -> steady');
  eq(D.clockTier(c, 88.001).id, 'clutch', 'left 11.999% -> clutch');
  eq(D.clockTier(c, 120).id, 'clutch', 'over time -> clutch, no NaN');
  eq(D.cargoPct(100), 100, 'pct 100');
  eq(D.cargoPct(99.9), 99, 'pct floors (99.9 -> 99, never claims S)');
  eq(D.cargoPct(79.99), 79, 'pct floors at tier edge');
  eq(D.cargoPct(-5), 0, 'pct clamps low');
  eq(D.cargoPct(120), 100, 'pct clamps high');
  eq(D.cargoPct(NaN), 0, 'pct NaN -> 0');
  eq(D.stopRadius({ x: -16, z: -17 }), 19, 'deck apron 19 m');
  eq(D.stopRadius({ x: 0, z: 0 }), 11, 'normal pad 11 m');
  eq(D.stopRadius(null), 11, 'missing gate -> 11 (no throw)');
});

section('packageStep boundaries', () => {
  clearStore();
  const fake = { name: ['测试', 'Test'], limit: 100, job: 0, stops: [[0, 0, 'A', 'A'], [-16, 0, 'B', 'B']], path: [[0, 0], [-16, 0]] };
  const mk = () => ({ cargo: fake, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 0, gates: fake.path.map(([x, z]) => ({ x, z })), active: true });
  const phys = (x, z, speed = 0, impact = 0) => ({ x, z, speed, impact });

  // 11 m pad radius: 10.99 counts, 11.01 does not.
  let r = mk(); audio.cues = [];
  D.packageStep(r, phys(10.99, 0, 1), 0.1, audio); ok(r.hold > 0, 'distance 10.99 < 11 accumulates hold');
  r = mk(); D.packageStep(r, phys(11.01, 0, 1), 0.1, audio); eq(r.hold, 0, 'distance 11.01 does not accumulate');
  // 19 m deck radius.
  r = mk(); r.idx = 1; D.packageStep(r, phys(-16 + 18.99, 0, 1), 0.1, audio); ok(r.hold > 0, 'deck 18.99 < 19 accumulates hold');
  r = mk(); r.idx = 1; D.packageStep(r, phys(-16 + 19.01, 0, 1), 0.1, audio); eq(r.hold, 0, 'deck 19.01 does not accumulate');

  // speed gate 1.55 m/s
  r = mk(); D.packageStep(r, phys(0, 0, 1.54), 0.1, audio); ok(r.hold > 0, 'speed 1.54 counts as parked');
  r = mk(); r.hold = 1.0; D.packageStep(r, phys(0, 0, 1.56), 0.1, audio); eq(r.hold, 0, 'speed 1.56 resets hold to 0');

  // 1.4 s hold -> one stop, one cue
  r = mk(); audio.cues = [];
  for (let i = 0; i < 13; i++) D.packageStep(r, phys(0, 0, 0), 0.1, audio);
  eq(r.idx, 0, '13×0.1 s < 1.4 s keeps idx');
  D.packageStep(r, phys(0, 0, 0), 0.1, audio);
  eq(r.idx, 1, '14×0.1 s completes the stop');
  eq(r.hold, 0, 'hold resets after unload');
  eq(audio.cues.filter(x => x === 'checkpoint').length, 1, 'exactly one checkpoint cue');
  // dt = 0 is a no-op
  r = mk(); r.hold = 0.5; D.packageStep(r, phys(0, 0, 0), 0, audio); eq(r.hold, 0.5, 'dt=0 keeps hold');

  // impact threshold 3.0 / 3.01 and the 0.55 s cooldown
  r = mk(); D.packageStep(r, phys(500, 500, 0, 3.0), 0.1, audio); eq(r.integrity, 100, 'impact 3.0 -> no damage');
  r = mk(); D.packageStep(r, phys(500, 500, 0, 3.01), 0.1, audio); near(r.integrity, 97.98, 1e-9, 'impact 3.01 -> -(1.01)×2');
  r = mk(); audio.cues = [];
  D.packageStep(r, phys(500, 500, 0, 6), 0.1, audio); near(r.integrity, 92, 1e-9, 'impact 6 -> -(4)×2');
  D.packageStep(r, phys(500, 500, 0, 6), 0.1, audio); near(r.integrity, 92, 1e-9, 'second hit inside 0.55 s ignored');
  for (let i = 0; i < 5; i++) D.packageStep(r, phys(500, 500, 0, 0), 0.1, audio);
  D.packageStep(r, phys(500, 500, 0, 6), 0.1, audio); near(r.integrity, 84, 1e-9, 'hit after cooldown applies');
  eq(audio.cues.filter(x => x === 'miss').length, 2, 'miss cue only when damage lands');

  // fragile ×4 vs normal ×2
  const gyro = D.freight(2);
  r = { cargo: gyro, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 0, gates: gyro.path.map(([x, z]) => ({ x, z })), active: true };
  D.packageStep(r, phys(999, 999, 0, 6), 0.1, audio); near(r.integrity, 84, 1e-9, 'gyro impact 6 -> -16');
  r = mk(); D.packageStep(r, phys(999, 999, 0, 6), 0.1, audio); near(r.integrity, 92, 1e-9, 'normal impact 6 -> -8');

  // failure reasons
  r = mk(); r.integrity = 1;
  let res = D.packageStep(r, phys(999, 999, 0, 5), 0.1, audio);
  ok(res && res.failure === true && res.score === 0 && res.reason === 'integrity', 'integrity failure -> {score:0,failure,reason:integrity}');
  // main.js advances race.t by dt before calling packageStep, so the unit feeds the already-ticked t.
  r = mk(); r.t = 100.01;
  res = D.packageStep(r, phys(999, 999, 0, 0), 0.02, audio);
  ok(res && res.failure === true && res.score === 0 && res.reason === 'time', 'time failure -> {score:0,failure,reason:time}');
  // exactly on the deadline still fails
  r = mk(); r.t = 100;
  res = D.packageStep(r, phys(999, 999, 0, 0), 0.01, audio);
  eq(res && res.reason, 'time', 'race.t >= limit fails');
});

// ═════════════════════════════════════════════════════════════════════════════
// Scripted cargo drive (deterministic, shared by tables & assertions)
// ═════════════════════════════════════════════════════════════════════════════
const routeLen = c => { let L = 0, px = c.start[0], pz = c.start[1]; for (const s of c.stops) { L += Math.hypot(s[0] - px, s[1] - pz); px = s[0]; pz = s[1]; } return L; };
const cargoSpeed = (c, used) => Math.max(2.2, routeLen(c) / Math.max(1, c.limit * used - c.stops.length * 1.4));
function simCargo(c, opt = {}) {
  const race = { cargo: c, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: opt.course ?? 0,
    gates: c.path.map(([x, z]) => ({ x, z })), active: true };
  const dt = opt.dt ?? 1 / 60;
  let x = c.start[0], z = c.start[1], res = null, steps = 0;
  let hitsLeft = opt.hits ?? 0, nextHit = opt.nextHit ?? 3;
  const cues = []; const aud = { cue(n) { cues.push(n); } };
  const phys = { x, z, speed: 0, impact: 0 };
  const maxSteps = Math.ceil((c.limit + 40) / dt);
  while (!res && steps < maxSteps) {
    steps++;
    race.t += dt;
    if (race.idx >= race.gates.length) break;
    const p = race.gates[race.idx];
    const d = Math.hypot(p.x - x, p.z - z);
    let speed = 0;
    if (!(d < D.stopRadius(p)) && !opt.stationary) {
      speed = cargoSpeed(c, opt.used ?? 0.6);
      const st = Math.min(d, speed * dt);
      if (d > 1e-9) { x += (p.x - x) / d * st; z += (p.z - z) / d * st; }
    }
    phys.x = x; phys.z = z; phys.speed = speed; phys.impact = 0;
    if (hitsLeft > 0 && race.t >= nextHit && race.hitDelay <= 0) { phys.impact = opt.impact ?? 4; hitsLeft--; nextHit = race.t + 2; }
    res = D.packageStep(race, phys, dt, aud);
  }
  const oldScore = res && !res.failure ? Math.ceil((c.limit - race.t) * 10 + race.integrity * 12) : 0;
  return { res, t: race.t, integrity: race.integrity, oldScore, cues, steps, race };
}

section('cargo full-run assertions (scripted drive)', () => {
  clearStore();
  const courses = [D.freight(0), D.freight(1), D.freight(2), D.mineHaul, D.stormRelay];
  for (const c of courses) {
    const p = simCargo(c, { used: 0.6, hits: 0 });
    ok(p.res && p.res.failure === false, `${c.name[0]}: clean drive finishes`);
    eq(p.res.tier, 'S', `${c.name[0]}: clean drive -> S`);
    eq(p.res.hits, 0, `${c.name[0]}: zero hits`);
    eq(p.res.cleanLegs, c.stops.length, `${c.name[0]}: every leg clean`);
    eq(p.res.clean, c.stops.length * D.cleanLegPt + D.cleanRunPt, `${c.name[0]}: clean payout`);
    eq(p.oldScore, Math.ceil((c.limit - p.t) * 10 + 100 * 12), `${c.name[0]}: old reference is the untouched formula`);
    ok(p.res.score > 0 && Number.isFinite(p.res.score), `${c.name[0]}: finite score ${p.res.score}`);
    eq(D.freightBest(c.job), p.res.score, `${c.name[0]}: best record written = score`);

    const q = simCargo(c, { used: 0.6, hits: 1, impact: 4 });
    eq(q.res.tier, 'A', `${c.name[0]}: one 4 m/s bump -> A (92-96%)`);
    near(q.integrity, c.job === 2 ? 92 : 96, 1e-9, `${c.name[0]}: one bump leaves ${c.job === 2 ? 92 : 96}`);
    eq(q.res.cleanLegs, c.stops.length - 1, `${c.name[0]}: the hit leg is not clean`);
    eq(q.res.clean, (c.stops.length - 1) * D.cleanLegPt, `${c.name[0]}: clean-run bonus lost`);
    ok(q.res.score < p.res.score, `${c.name[0]}: S > A`);
  }
  // determinism: same inputs -> byte-identical result
  const a = simCargo(D.freight(1), { used: 0.6, hits: 2, impact: 5 });
  const b = simCargo(D.freight(1), { used: 0.6, hits: 2, impact: 5 });
  eq(JSON.stringify(a.res), JSON.stringify(b.res), 'same script -> identical result object');
  eq(a.t, b.t, 'same script -> identical finish time');
  ok(!Number.isFinite(a.steps) ? false : a.steps < 60 * 300, 'run finishes in bounded steps (no endless loop)');

  // course bonus: mine job 3 pays 300, storm job 4 pays 450 only on S, gyro job 2 pays 0
  eq(D.cargoCourseBonus(D.mineHaul, { integrity: 50 }, { failure: false }), 300, 'mine top-up 300');
  eq(D.cargoCourseBonus(D.stormRelay, { integrity: 100 }, { failure: false }), 450, 'storm S top-up 450');
  eq(D.cargoCourseBonus(D.stormRelay, { integrity: 99 }, { failure: false }), 0, 'storm non-S top-up 0');
  eq(D.cargoCourseBonus(D.freight(2), { integrity: 100 }, { failure: false }), 0, 'gyro is not paid the mine +300 (old trial-index bug)');
  eq(D.cargoCourseBonus(D.freight(2), { integrity: 0 }, { failure: true }), 0, 'failure never pays a top-up');

  // recordFreight guards + monotonic best
  clearStore();
  eq(D.recordFreight(D.freight(0), NaN), false, 'recordFreight ignores NaN');
  eq(D.recordFreight(D.freight(0), 0), false, 'recordFreight ignores 0');
  eq(D.recordFreight(D.freight(0), 500), true, 'recordFreight writes first score');
  eq(D.recordFreight(D.freight(0), 400), false, 'lower score does not overwrite');
  eq(D.freightBest(0), 500, 'best stays 500');
  eq(D.recordFreight(D.freight(0), 600), true, 'higher score overwrites');
  eq(D.freightBest(0), 600, 'best now 600');

  // a reused race object (like main's Object.assign) starts a fresh run state
  clearStore();
  const c0 = D.freight(0);
  const race = { cargo: c0, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 3, gates: c0.path.map(([x, z]) => ({ x, z })), active: true };
  const ph = { x: c0.start[0], z: c0.start[1], speed: 0, impact: 0 };
  // fake a short first run that hit once and completed a leg
  D.packageStep(race, { x: 0, z: 0, speed: 0, impact: 4 }, 0.1, audio);
  race.hold = 1.35; D.packageStep(race, { ...ph, x: c0.path[0][0], z: c0.path[0][1], speed: 0 }, 0.1, audio);
  ok(race.idx === 1, 'first mini-run advanced a stop');
  // main's beginTrial resets these fields only:
  Object.assign(race, { idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0 });
  race.t = 1 / 60;
  const fresh = D.packageStep(race, { ...ph, x: 100, z: 100, speed: 0 }, 1 / 60, audio);
  eq(fresh, null, 'fresh run is in progress');
  eq(race._cargoRun.hits, 0, 'fresh run resets hit counter');
  eq(race._cargoRun.cleanLegs, 0, 'fresh run resets clean legs');
});

// ═════════════════════════════════════════════════════════════════════════════
// 3. Rescue unit tests
// ═════════════════════════════════════════════════════════════════════════════
section('rescue tiers / ping / repair / escort boundaries', () => {
  clearStore();
  eq(F.healthTier(100).id, 'S', 'health 100 -> S');
  eq(F.healthTier(90).id, 'S', 'health 90 -> S');
  eq(F.healthTier(89.999).id, 'A', '89.999 -> A');
  eq(F.healthTier(60).id, 'A', '60 -> A');
  eq(F.healthTier(59.999).id, 'B', '59.999 -> B');
  eq(F.healthTier(30).id, 'B', '30 -> B');
  eq(F.healthTier(29.999).id, 'C', '29.999 -> C');
  eq(F.healthTier(0).id, 'C', '0 -> C');
  eq(F.healthTier(NaN).id, 'C', 'NaN -> C');
  ok(F.healthTiers.every(t => t.zh && t.en && t.zh !== t.en), 'health tiers bilingual');
  ok(F.patrolClockTiers.every(t => t.zh && t.en && t.zh !== t.en), 'clock tiers bilingual');
  eq(F.patrolClock(100, 64).id, 'rush', 'left 36% -> rush');
  eq(F.patrolClock(100, 65).id, 'rush', 'left exactly 35% -> rush');
  eq(F.patrolClock(100, 65.001).id, 'steady', 'left 34.999% -> steady');
  eq(F.patrolClock(100, 85).id, 'steady', 'left exactly 15% -> steady');
  eq(F.patrolClock(100, 85.001).id, 'clutch', 'left 14.999% -> clutch');
  eq(F.patrolClock(100, 200).id, 'clutch', 'over time -> clutch');

  const mk = () => ({ patrol: F.newPatrol(), gates: F.rescueRoute.path.map(([x, z]) => ({ x, z })), idx: 0, t: 0, active: true, ready: 0 });
  const st = () => ({ started: true, boost: 0, cooling: false });
  let r = mk(), stats = st(), aud = { cues: [], cue(n) { this.cues.push(n); } };
  eq(r.patrol.limit, 150, 'newPatrol limit 150');
  eq(r.patrol.search, true, 'starts searching');
  eq(r.patrol.health, 100, 'starts at 100 health');

  // ping sets 4 s cooldown, 8 s lock, 1 pulse; ignored while cooling / not searching / inactive / ready
  const car = { x: 0, z: 0, yaw: 0, speed: 0, impact: 0 };
  F.ping(r, car, aud);
  eq(r.patrol.ping, 4, 'ping cooldown 4 s');
  eq(r.patrol.lock, 8, 'lock 8 s');
  eq(r.patrol.pulse, 1, 'pulse count 1');
  eq(aud.cues.filter(c => c === 'sonar').length, 1, 'sonar cue once');
  F.ping(r, car, aud); eq(r.patrol.pulse, 1, 'ping ignored during cooldown');
  for (let i = 0; i < 41; i++) F.stepPatrol(r, { ...car, x: 999, z: 999 }, 0.1, stats, aud);
  ok(r.patrol.ping === 0, 'ping cools down after 4.1 s');
  F.ping(r, car, aud); eq(r.patrol.pulse, 2, 'ping fires again after cooldown');
  const r2 = mk(); r2.ready = 1; F.ping(r2, car, aud); eq(r2.patrol.pulse, 0, 'ping ignored while race.ready > 0');
  const r3 = mk(); r3.active = false; F.ping(r3, car, aud); eq(r3.patrol.pulse, 0, 'ping ignored when race inactive');

  // repair: 12×0.1 s at speed 0 inside 8.5 m
  r = mk(); stats = st(); aud = { cues: [], cue(n) { this.cues.push(n); } };
  const pod = r.gates[0];
  let pc = { x: pod.x, z: pod.z, yaw: 0, speed: 0, impact: 0 };
  for (let i = 0; i < 11; i++) F.stepPatrol(r, pc, 0.1, stats, aud);
  eq(r.patrol.search, true, '11×0.1 s < 1.2 s still searching');
  F.stepPatrol(r, pc, 0.1, stats, aud);
  eq(r.patrol.search, false, '12×0.1 s repairs the drone');
  eq(r.idx, 1, 'idx advances to the escort ring');
  eq(r.patrol.health, 100, 'repair restores health 100');
  eq(r.patrol.escortDist, 0, 'escort odometer starts at 0');
  eq(aud.cues.filter(c => c === 'sync').length, 1, 'sync cue once');

  // escort: teleport-sized straight line counts as direct -> S 400 + direct 40
  const site = r.gates[1];
  F.stepPatrol(r, { x: site.x, z: site.z, yaw: 0, speed: 10, impact: 0 }, 0.1, stats, aud);
  eq(r.patrol.count, 1, 'escort counted');
  eq(r.patrol.bonus, 440, 'first clean delivery = 400 (S) + 0 chain + 40 direct');
  eq(r.patrol.last.tier, 'S', 'last tier S');
  eq(r.patrol.last.direct, true, 'direct escort flagged');
  eq(r.patrol.score, 440, 'score += bonus');
  eq(r.patrol.clean, 1, 'clean chain 1');
  eq(r.patrol.limit, 162, 'limit += 12 s');
  eq(r.patrol.search, true, 'next drone search starts');
  eq(F.siteMask(), 1 << 1, 'visitSite(1) recorded');

  // second clean leg: chain 1 -> +25
  r.idx = 2; const pod1 = r.gates[2];
  pc = { x: pod1.x, z: pod1.z, yaw: 0, speed: 0, impact: 0 };
  for (let i = 0; i < 12; i++) F.stepPatrol(r, pc, 0.1, stats, aud);
  eq(r.idx, 3, 'second pod repaired');
  const site2 = r.gates[3];
  F.stepPatrol(r, { x: site2.x, z: site2.z, yaw: 0, speed: 10, impact: 0 }, 0.1, stats, aud);
  eq(r.patrol.bonus, 465, 'second clean delivery = 400 + 25 chain + 40 direct');
  eq(r.patrol.last.chain, 1, 'chain index 1');
  eq(r.patrol.clean, 2, 'clean chain 2');

  // dirty leg: impact 7 -> ceil(4×2.6)=11 -> health 89 -> A, chain resets after paying out
  r.idx = 4; const pod2 = r.gates[4];
  pc = { x: pod2.x, z: pod2.z, yaw: 0, speed: 0, impact: 0 };
  for (let i = 0; i < 12; i++) F.stepPatrol(r, pc, 0.1, stats, aud);
  F.stepPatrol(r, { ...pc, x: pc.x + 30, z: pc.z, speed: 10, impact: 7 }, 0.1, stats, aud);
  eq(r.patrol.health, 89, 'impact 7 -> -ceil(4×2.6)=11');
  eq(r.patrol.bumps, 1, 'bump counted');
  eq(r.patrol.legHit, true, 'leg marked dirty');
  const site3 = r.gates[5];
  // drive the real distance so direct is unambiguous
  const d3 = Math.hypot(site3.x - r.patrol.lx, site3.z - r.patrol.lz);
  F.stepPatrol(r, { x: site3.x, z: site3.z, yaw: 0, speed: 10, impact: 0 }, 0.1, stats, aud);
  eq(r.patrol.last.tier, 'A', 'health 89 -> A');
  eq(r.patrol.bonus, 300 + 2 * 25 + 40, 'third delivery = A 300 + chain 2×25 + direct 40');
  eq(r.patrol.clean, 0, 'dirty leg resets clean chain');
  ok(d3 > 0, 'escort odometer measured a real distance');

  // timeout: no delivery, timer hits 150 s
  const rt = mk(); const stt = st();
  let out = null;
  for (let i = 0; i < 40 && !out; i++) out = F.stepPatrol(rt, { x: 0, z: 0, yaw: 0, speed: 0.5, impact: 0 }, 5, stt, aud);
  ok(out && out.won === false, 'timeout returns won:false');
  eq(out.timeBonus, 0, 'timeout pays no time bonus');
  eq(out.reason, 'time', 'timeout carries reason:time');
  eq(rt.patrol.score, 0, 'timeout before any delivery scores 0');

  // landmark bitmask unchanged
  clearStore();
  eq(F.scanLandmark(0), true, 'scanLandmark(0) first time true');
  eq(F.scanLandmark(0), false, 'scanLandmark(0) second time false');
  eq(F.landmarkMask() & 1, 1, 'landmark bit 0 set');
  eq(F.visitSite(0), 1, 'visitSite(0) -> mask 1');
  eq(F.visitSite(2), 1 | 4, 'visitSite(2) -> mask 1|4');
  eq(F.siteMask(), 5, 'siteMask reads 5');
});

// ═════════════════════════════════════════════════════════════════════════════
// Scripted rescue drive
// ═════════════════════════════════════════════════════════════════════════════
function simPatrol(opt = {}) {
  const race = { patrol: F.newPatrol(), gates: F.rescueRoute.path.map(([x, z]) => ({ x, z })), idx: 0, t: 0, active: true, ready: 0 };
  const stats = { started: true, boost: 0, cooling: false };
  const car = { x: F.rescueRoute.start[0], z: F.rescueRoute.start[1], yaw: 0, speed: 0, impact: 0 };
  const dt = opt.dt ?? 1 / 60;
  const aud = { cue() {} };
  let res = null, steps = 0, left = opt.hits ?? 0, nextHit = opt.nextHit ?? 2;
  const hitLegsDone = new Set();
  const events = []; let prevCount = 0;
  const maxSteps = Math.ceil(420 / dt);
  while (!res && steps < maxSteps) {
    steps++;
    const s = race.patrol, t = race.gates[race.idx];
    if (s.search && s.ping <= 0 && s.lock <= 0) F.ping(race, car, aud);
    const dx = t.x - car.x, dz = t.z - car.z, d = Math.hypot(dx, dz);
    let speed = opt.speed ?? 14;
    let head = Math.atan2(dx, dz);
    if (s.search) {
      if (d < F.patrolRadius) speed = 0;
      else { const st = Math.min(d, speed * dt); car.x += Math.sin(head) * st; car.z += Math.cos(head) * st; }
    } else {
      if (opt.detour) head += ((s.count % 2) ? 1 : -1) * opt.detour;
      const st = Math.min(d, speed * dt);
      car.x += Math.sin(head) * st; car.z += Math.cos(head) * st;
    }
    car.yaw = head; car.speed = speed; car.impact = 0;
    if (opt.hitLegs && !s.search && opt.hitLegs.includes(s.count) && !hitLegsDone.has(s.count) && s.grace <= 0) {
      car.impact = opt.impact ?? 6; hitLegsDone.add(s.count);
    } else if (left > 0 && !s.search && s.grace <= 0 && race.t >= nextHit) { car.impact = opt.impact ?? 6; left--; nextHit = race.t + 1.5; }
    const out = F.stepPatrol(race, car, dt, stats, aud);
    if (s.count > prevCount) { events.push({ ...s.last }); prevCount = s.count; }
    if (out) res = out;
  }
  const oldBonus = events.reduce((a, e) => a + 250 + Math.round(e.health * 2), 0);
  const oldTime = res && res.won ? Math.round((race.patrol.limit - race.t) * 6) : 0;
  return { res, events, t: race.t, limit: race.patrol.limit, score: race.patrol.score,
    oldScore: oldBonus + oldTime, oldBonus, oldTime, steps, patrol: race.patrol };
}

section('rescue full-run assertions (scripted drive)', () => {
  clearStore();
  const p = simPatrol({ speed: 14 });
  ok(p.res && p.res.won === true, 'perfect 4-drone run wins');
  eq(p.events.length, 4, 'four deliveries recorded');
  ok(p.events.every(e => e.tier === 'S'), 'all four legs S tier');
  ok(p.events.every(e => e.direct === true), 'all four legs direct');
  eq(p.patrol.bumps, 0, 'zero bumps');
  eq(p.res.cleanRun, true, 'clean-run bonus paid');
  eq(p.res.cleanBonus, F.cleanRunPt, 'clean-run bonus = 150');
  eq(p.events.map(e => e.chain).join(','), '0,1,2,3', 'clean chain 0,1,2,3');
  eq(p.events.map(e => e.bonus).join(','), '440,465,490,515', 'leg payouts 440/465/490/515');
  eq(p.res.clock, 'rush', 'fast finish -> rush clock tier');
  eq(p.events.reduce((a, e) => a + e.bonus, 0) + p.res.timeBonus + p.res.cleanBonus, p.score, 'score = legs + time + clean');
  eq(F.records().score, p.score, 'best score persisted in rsb.frontier.v1');
  eq(F.siteMask(), 15, 'all four site bits set');
  eq(p.res.pb, true, 'pb flag true on first run');

  // determinism
  clearStore();
  const p2 = simPatrol({ speed: 14 });
  eq(JSON.stringify(p2.res), JSON.stringify(p.res), 'same rescue script -> identical result');

  // one hit per leg: S still (health 92) but clean-run and chain are gone
  clearStore();
  const h = simPatrol({ speed: 14, hitLegs: [0, 1, 2, 3], impact: 6 });
  ok(h.res.won, 'hit run still finishes');
  eq(h.patrol.bumps, 4, 'four bumps');
  eq(h.res.cleanRun, false, 'clean-run lost after a bump');
  ok(h.events.every(e => e.health === 92 && e.tier === 'S'), 'impact 6 -> 92 health, still S tier');
  eq(h.events.map(e => e.chain).join(','), '0,0,0,0', 'chain never builds on dirty legs');
  ok(h.score < p.score, 'hit run scores less than perfect');

  // heavy hits: tier drops to C
  clearStore();
  const hh = simPatrol({ speed: 14, hits: 12, impact: 8 });
  ok(hh.res && hh.res.won, 'heavy-hit run still reaches the end');
  ok(hh.events.some(e => e.tier !== 'S'), 'heavy hits drop the health tier');

  // detour: path longer than 1.2× straight -> direct bonus withheld
  clearStore();
  const dt = simPatrol({ speed: 14, detour: 0.95 });
  ok(dt.res && dt.res.won, 'detour run finishes');
  ok(dt.events.every(e => e.direct === false), 'detour loses the direct-escort bonus');
  eq(dt.events[0].bonus, 400, 'first detour leg = 400 (no direct)');
  ok(dt.score < p.score, 'detour scores less than direct clean');

  // slow run: finishes late -> lower clock tier
  clearStore();
  const sl = simPatrol({ speed: 8 });
  ok(sl.res && sl.res.won, 'slow clean run finishes');
  ok(sl.res.clock !== 'rush', 'slow run is not rush tier');
  ok(sl.score < p.score, 'slow clean < fast clean');

  // timeout
  clearStore();
  const to = simPatrol({ speed: 1.2 });
  ok(to.res && to.res.won === false && to.res.reason === 'time', 'crawl times out with reason:time');
  eq(to.score, 0, 'timeout before first delivery scores 0');
});

// ═════════════════════════════════════════════════════════════════════════════
// 4. i18n + HUD text checks
// ═════════════════════════════════════════════════════════════════════════════
section('HUD text (zh/en) + failure readability', () => {
  clearStore();
  const mkCargoRace = c => ({ cargo: c, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 0,
    gates: c.path.map(([x, z]) => ({ x, z })), active: true });
  const cases = [
    [D.freight(0), ['货物完好度', 'Cargo integrity']],
    [D.freight(2), ['货物完好度', 'Cargo integrity']],
    [D.mineHaul, ['矿石完整度', 'Ore integrity']],
    [D.stormRelay, ['电池完好度', 'Cell integrity']],
  ];
  for (const [zh, en] of [['zh', 'zh'], ['en', 'en']]) {
    I18N.setLang(zh);
    for (const [c, [zhLabel, enLabel]] of cases) {
      const r = mkCargoRace(c);
      const txt = D.freightText(r, { x: 999, z: 999 });
      for (const k of ['tag', 'goal', 'task', 'context', 'help']) ok(typeof txt[k] === 'string', `${c.name[1]} ${zh}.${k} is a string`);
      ok(txt.task.includes(zh === 'zh' ? zhLabel : enLabel), `${c.name[1]} ${zh}: task uses "${zh === 'zh' ? zhLabel : enLabel}"`);
      ok(txt.task.includes('S') && txt.task.includes(en === 'en' ? 'Flawless' : '无瑕转运'), `${c.name[1]} ${zh}: task prints grade S`);
      if (zh === 'en') ok(!CJK.test(txt.tag + txt.goal + txt.task + txt.context + txt.help), `${c.name[1]} en: no CJK leaks`);
    }
    const rp = { patrol: F.newPatrol(), gates: F.rescueRoute.path.map(([x, z]) => ({ x, z })), idx: 0, t: 0, active: true, ready: 0 };
    const car = { x: 999, z: 999, yaw: 0, speed: 0, impact: 0 };
    const pt = F.patrolText(rp, car);
    for (const k of ['tag', 'goal', 'task', 'context', 'help']) ok(typeof pt[k] === 'string', `patrolText ${zh}.${k} string`);
    if (zh === 'en') ok(!CJK.test(pt.tag + pt.goal + pt.task + pt.context + pt.help), 'patrolText en: no CJK leaks');
    // cooldown text
    rp.patrol.ping = 2.5;
    const pc = F.patrolText(rp, car);
    ok(pc.help.includes(zh === 'zh' ? '脉冲冷却' : 'Pulse cooling'), `${zh}: ping cooldown shown`);
    // escort tier text
    rp.patrol.search = false; rp.patrol.health = 65; rp.patrol.clean = 1;
    const pe = F.patrolText(rp, car);
    ok(pe.task.includes(zh === 'zh' ? '轻度受损' : 'Scuffed') && pe.task.includes('300'), `${zh}: escort prints tier + PT`);
    ok(pe.task.includes(zh === 'zh' ? '连扫 ×1' : 'Chain ×1'), `${zh}: escort prints chain`);
    // clutch warning
    const rcl = mkCargoRace(D.freight(0)); rcl.t = 90;
    const ctxt = D.freightText(rcl, { x: 999, z: 999 });
    ok(ctxt.context.includes(zh === 'zh' ? '压哨' : 'Clutch'), `${zh}: clutch warning shows`);
    // accrued clean legs shown when the context line is otherwise free
    const rcl2 = mkCargoRace(D.freight(0));
    rcl2._cargoRun = { cleanLegs: 2, hits: 0, legHit: false, lastT: 0, idx: 0, integrity: 100, course: 0 };
    const ct2 = D.freightText(rcl2, { x: 999, z: 999 });
    ok(ct2.context.includes(zh === 'zh' ? '干净路段 ×2' : 'Clean legs ×2'), `${zh}: clean legs shown in HUD`);
  }
  I18N.setLang('zh');

  // distinct grade titles & failure reasons exist (readability counters)
  eq(new Set(D.cargoTiers.map(t => t.zh)).size, 4, '4 distinct cargo grade titles');
  eq(new Set(D.clockTiers.map(t => t.zh)).size, 3, '3 distinct clock grade titles');
  eq(new Set(F.healthTiers.map(t => t.zh)).size, 4, '4 distinct rescue grade titles');
  eq(new Set(F.patrolClockTiers.map(t => t.zh)).size, 3, '3 distinct rescue clock titles');
  clearStore();
  const c = D.freight(0);
  const rFail = { cargo: c, idx: 0, t: c.limit, integrity: 100, hold: 0, hitDelay: 0, course: 0, gates: c.path.map(([x, z]) => ({ x, z })), active: true };
  const resT = D.packageStep(rFail, { x: 999, z: 999, speed: 0, impact: 0 }, 0.02, audio);
  eq(resT.reason, 'time', 'time failure names its reason');
  const rFail2 = { cargo: c, idx: 0, t: 0, integrity: 1, hold: 0, hitDelay: 0, course: 0, gates: c.path.map(([x, z]) => ({ x, z })), active: true };
  const resI = D.packageStep(rFail2, { x: 999, z: 999, speed: 0, impact: 9 }, 0.02, audio);
  eq(resI.reason, 'integrity', 'integrity failure names its reason');
});

function mkCargoRace(c) {
  return { cargo: c, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 0,
    gates: c.path.map(([x, z]) => ({ x, z })), active: true };
}

// ═════════════════════════════════════════════════════════════════════════════
// 5. Fuzz: no NaN, bounded state, no throw (5000 cargo + 5000 rescue frames)
// ═════════════════════════════════════════════════════════════════════════════
section('fuzz 10k frames: no NaN / bounded / no endless loop', () => {
  clearStore();
  // deterministic LCG so the fuzz is reproducible
  let seed = 0xC0FFEE;
  const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const courses = [D.freight(0), D.freight(1), D.freight(2), D.mineHaul, D.stormRelay];
  const race = mkCargoRace(courses[0]);
  race.course = 7;
  let bad = 0, steps = 0;
  for (let i = 0; i < 5000; i++) {
    if (race.idx >= race.cargo.stops.length || race.integrity <= 0 || race.t >= race.cargo.limit || i % 700 === 699) {
      const c = courses[(i / 700 | 0) % courses.length];
      Object.assign(race, { cargo: c, idx: 0, t: 0, integrity: 100, hold: 0, hitDelay: 0, course: 7,
        gates: c.path.map(([x, z]) => ({ x, z })) });
    }
    const gate = race.gates[race.idx];
    const dt = rnd() * 0.25;
    race.t += dt;
    const phys = { x: gate.x + (rnd() - 0.5) * 30, z: gate.z + (rnd() - 0.5) * 30, speed: rnd() * 3, impact: rnd() < 0.05 ? rnd() * 25 : 0 };
    if (rnd() < 0.03) phys.impact = NaN;
    let res;
    try { res = D.packageStep(race, phys, dt, audio); } catch (e) { bad++; break; }
    steps++;
    if (!Number.isFinite(race.integrity) || race.integrity < 0 || race.integrity > 100) bad++;
    if (!Number.isFinite(race.hold) || race.hold < 0) bad++;
    if (!Number.isFinite(race.hitDelay) || race.hitDelay < 0) bad++;
    if (res && (res.failure ? res.score !== 0 : !Number.isFinite(res.score))) bad++;
    if (res && res.reason && !['integrity', 'time', ''].includes(res.reason)) bad++;
  }
  eq(bad, 0, '5000 cargo fuzz frames: no NaN / out-of-range / throw');

  const race2 = { patrol: F.newPatrol(), gates: F.rescueRoute.path.map(([x, z]) => ({ x, z })), idx: 0, t: 0, active: true, ready: 0 };
  const stats = { started: true, boost: 0, cooling: false };
  let bad2 = 0;
  for (let i = 0; i < 5000; i++) {
    if (race2.idx >= race2.gates.length || race2.t >= race2.patrol.limit) {
      Object.assign(race2, { patrol: F.newPatrol(), idx: 0, t: 0, active: true, ready: 0 });
    }
    const t = race2.gates[race2.idx];
    const car = { x: t.x + (rnd() - 0.5) * 25, z: t.z + (rnd() - 0.5) * 25, yaw: rnd() * 6.28, speed: rnd() * 12, impact: rnd() < 0.05 ? rnd() * 25 : 0 };
    if (rnd() < 0.03) car.impact = NaN;
    let res;
    try { res = F.stepPatrol(race2, car, rnd() * 0.25, stats, audio); } catch (e) { bad2++; break; }
    const s = race2.patrol;
    for (const k of ['t', 'hold', 'ping', 'lock', 'grace', 'notice', 'health', 'score', 'escortDist'])
      if (!Number.isFinite(s[k] ?? (k === 't' ? race2.t : 0))) bad2++;
    if (s.health < 0 || s.health > 100 || s.hold < 0 || s.escortDist < 0) bad2++;
    if (res && !Number.isFinite(res.timeBonus)) bad2++;
  }
  eq(bad2, 0, '5000 rescue fuzz frames: no NaN / out-of-range / throw');
});

// ═════════════════════════════════════════════════════════════════════════════
// 6. Before / after tables and fun metrics
// ═════════════════════════════════════════════════════════════════════════════
const cargoProfiles = [
  { id: 'perfect', used: 0.60, hits: 0 },
  { id: 'rush', used: 0.45, hits: 0 },
  { id: 'steady', used: 0.80, hits: 0 },
  { id: 'clutch', used: 0.94, hits: 0 },
  { id: 'nicked', used: 0.60, hits: 1, impact: 4 },
  { id: 'battered', used: 0.60, hits: 3, impact: 6 },
  { id: 'limping', used: 0.60, hits: 5, impact: 6 },
  { id: 'fastRisky', used: 0.45, hits: 2, impact: 6 },
  { id: 'wrecked', used: 0.60, hits: 8, impact: 20 },
  { id: 'timeout', stationary: true },
];
const courses = [['rain', D.freight(0)], ['mail', D.freight(1)], ['gyro', D.freight(2)], ['mine', D.mineHaul], ['storm', D.stormRelay]];
clearStore();
const cargoRows = [];
for (const [key, c] of courses) {
  for (const prof of cargoProfiles) {
    const r = simCargo(c, { ...prof, course: 0 });
    cargoRows.push({ key, mission: c.name[1], profile: prof.id, t: +r.t.toFixed(1), integrity: +r.integrity.toFixed(1),
      old: r.oldScore, new: r.res ? r.res.score : null, tier: r.res?.tier ?? '-', clock: r.res?.clock ?? '-',
      fail: r.res?.failure ? r.res.reason : '' });
  }
}
console.log('\n── Cargo before/after (same scripted drive; old = ceil((limit−t)×10 + integrity×12), fail=0) ──');
console.log('mission        profile     t(s)  integ  old    new    Δnew/old  grade clock');
for (const row of cargoRows) {
  const oldS = row.fail ? 0 : row.old;
  const base = row.key === 'rain' || true ? null : null;
  console.log(`${row.mission.padEnd(14)} ${row.profile.padEnd(10)} ${String(row.t).padStart(5)} ${String(row.integrity).padStart(6)}  ${String(oldS).padStart(5)}  ${row.new === null ? '  -  ' : String(row.new).padStart(5)}  ${row.fail ? 'FAIL:' + row.fail : ''}`);
}
{
  const rain = cargoRows.filter(r => r.key === 'rain');
  const by = Object.fromEntries(rain.map(r => [r.profile, r]));
  console.log(`  rain perfect: old ${by.perfect.old} -> new ${by.perfect.new} (${((by.perfect.new / by.perfect.old - 1) * 100).toFixed(1)}%)`);
  console.log(`  rain nicked : old ${by.nicked.old} -> new ${by.nicked.new}  (1 bump costs ${by.perfect.new - by.nicked.new} new vs ${by.perfect.old - by.nicked.old} old)`);
  console.log(`  rain battered: old ${by.battered.old} -> new ${by.battered.new}`);
  console.log(`  rain limping: old ${by.limping.old} -> new ${by.limping.new}`);
  console.log(`  rain fastRisky: old ${by.fastRisky.old} -> new ${by.fastRisky.new}  (fast+2 bumps vs slow clean: ${by.clutch.new})`);
}

const rescueProfiles = [
  { id: 'perfect', speed: 14 },
  { id: 'fast', speed: 20 },
  { id: 'slow', speed: 8 },
  { id: 'oneHit', speed: 14, hitLegs: [0, 1, 2, 3], impact: 6 },
  { id: 'heavy', speed: 14, hits: 12, impact: 8 },
  { id: 'detour', speed: 14, detour: 0.95 },
  { id: 'timeout', speed: 1.2 },
];
clearStore();
const rescueRows = [];
for (const prof of rescueProfiles) {
  const r = simPatrol(prof);
  rescueRows.push({ profile: prof.id, t: +r.t.toFixed(1), limit: r.limit, bumps: r.patrol.bumps,
    old: r.oldScore, new: r.res ? r.score : null, won: r.res?.won ?? false, clock: r.res?.clock ?? '-',
    tiers: r.events.map(e => e.tier).join('') || '-', bonus: r.res?.cleanBonus ?? 0 });
}
console.log('\n── Rescue before/after (same scripted drive; old = Σ(250+2·health) + (limit−t)×6) ──');
console.log('profile    t(s) limit bumps  old    new   won  clock  tiers  clean');
for (const r of rescueRows) console.log(`${r.profile.padEnd(9)} ${String(r.t).padStart(5)} ${String(r.limit).padStart(5)} ${String(r.bumps).padStart(4)}  ${String(r.old).padStart(5)}  ${String(r.new).padStart(5)}  ${r.won ? 'yes' : 'no '}   ${r.clock.padEnd(6)} ${r.tiers.padEnd(6)} ${r.bonus}`);
{
  const by = Object.fromEntries(rescueRows.map(r => [r.profile, r]));
  console.log(`  rescue perfect: old ${by.perfect.old} -> new ${by.perfect.new} (${((by.perfect.new / by.perfect.old - 1) * 100).toFixed(1)}%)`);
  console.log(`  rescue oneHit: old ${by.oneHit.old} -> new ${by.oneHit.new}; heavy: old ${by.heavy.old} -> new ${by.heavy.new}; detour: old ${by.detour.old} -> new ${by.detour.new}`);
}

// ── fun metrics ──────────────────────────────────────────────────────────────
function cliffsIntegrity(c) {
  let n = 0, prev = null;
  for (let v = 0.25; v <= 100.0001; v += 0.25) {
    const s = D.cargoScore(c, c.limit * 0.5, v, 0, 1).score;
    if (prev !== null && Math.abs(s - prev) > 10) n++;
    prev = s;
  }
  return n;
}
function cliffsClock(c) {
  let n = 0, prev = null;
  for (let i = 0; i <= 200; i++) {
    const t = c.limit * i / 200;
    const s = D.cargoScore(c, t, 85, 0, 1).score;
    if (prev !== null && Math.abs(s - prev) > 10) n++;
    prev = s;
  }
  return n;
}
function oldCliffsIntegrity(c) {
  let n = 0, prev = null;
  for (let v = 0.25; v <= 100; v += 0.25) {
    const s = Math.ceil((c.limit - c.limit * 0.5) * 10 + v * 12);
    if (prev !== null && Math.abs(s - prev) > 10) n++;
    prev = s;
  }
  return n;
}
function oldCliffsClock(c) {
  let n = 0, prev = null;
  for (let i = 0; i <= 200; i++) {
    const t = c.limit * i / 200;
    const s = Math.ceil((c.limit - t) * 10 + 85 * 12);
    if (prev !== null && Math.abs(s - prev) > 10) n++;
    prev = s;
  }
  return n;
}
const cargoMetricRows = courses.map(([key, c]) => {
  const oldCliffs = oldCliffsIntegrity(c) + oldCliffsClock(c);
  const newCliffs = cliffsIntegrity(c) + cliffsClock(c) + (c.stops.length + 1); // + clean-leg per stop + clean-run
  return { key, stops: c.stops.length, oldCliffs, newCliffs,
    oldDP: c.stops.length + oldCliffs, newDP: c.stops.length + newCliffs };
});
console.log('\n── Decision points (stops + score cliffs: integrity scan 0.25%, clock scan limit/200, jump >10 PT) ──');
console.log('mission  stops  oldCliffs oldDP  newCliffs newDP');
for (const r of cargoMetricRows) console.log(`${r.key.padEnd(8)} ${String(r.stops).padStart(5)} ${String(r.oldCliffs).padStart(9)} ${String(r.oldDP).padStart(5)} ${String(r.newCliffs).padStart(9)} ${String(r.newDP).padStart(5)}`);
{
  const oldInt = courses.reduce((a, [, c]) => a + oldCliffsIntegrity(c), 0);
  const oldClk = courses.reduce((a, [, c]) => a + oldCliffsClock(c), 0);
  const newInt = courses.reduce((a, [, c]) => a + cliffsIntegrity(c), 0);
  const newClk = courses.reduce((a, [, c]) => a + cliffsClock(c), 0);
  const clean = courses.reduce((a, [, c]) => a + c.stops.length + 1, 0);
  console.log(`  cargo scanned cliffs: old ${oldInt + oldClk} (integrity ${oldInt}, clock ${oldClk}) -> new ${newInt + newClk} (integrity ${newInt}, clock ${newClk}) + clean cliffs ${clean}`);
  const oldRescue = 0;
  const newRescue = 3 /*health*/ + 2 /*clock*/ + 4 /*chain per leg*/ + 4 /*direct per leg*/ + 1 /*clean run*/;
  console.log(`  rescue scored cliffs: old ${oldRescue} -> new ${newRescue} (health 3 + clock 2 + chain 4 + direct 4 + clean-run 1)`);
  console.log(`  rescue decision points incl. 4 repairs + 4 rings: old 8 -> new ${8 + newRescue}`);
}

// score variance across play styles, normalised by each mission's perfect score
function pool(rows, keyOf, scoreOf) {
  const perfect = {};
  for (const r of rows) { const k = keyOf(r); if (r.profile === 'perfect') perfect[k] = scoreOf(r); }
  return rows.map(r => scoreOf(r) / perfect[keyOf(r)]);
}
{
  // "Play-style spread" on SUCCESSFUL runs only: failure rows are all 0 by design and would
  // dominate the variance with the failure boundary rather than the reward gradient.
  const okCargo = cargoRows.filter(r => !r.fail);
  const okRescue = rescueRows.filter(r => r.won);
  const oldN = pool(okCargo, r => r.key, r => r.old);
  const newN = pool(okCargo, r => r.key, r => r.new);
  const oldR = pool(okRescue, () => 'r', r => r.old);
  const newR = pool(okRescue, () => 'r', r => r.new);
  const oldAllC = pool(cargoRows, r => r.key, r => r.fail ? 0 : r.old);
  const newAllC = pool(cargoRows, r => r.key, r => r.fail ? 0 : r.new);
  const cv = a => Math.sqrt(variance(a)) / (sum(a) / a.length);
  const mm = a => `${Math.min(...a).toFixed(2)}..${Math.max(...a).toFixed(2)}`;
  console.log('\n── Score spread across play styles (normalised to perfect=1.00) ──');
  console.log(`cargo  success-only old: mean ${(sum(oldN) / oldN.length).toFixed(3)} var ${variance(oldN).toFixed(4)} CV ${(cv(oldN) * 100).toFixed(1)}% range ${mm(oldN)}`);
  console.log(`cargo  success-only new: mean ${(sum(newN) / newN.length).toFixed(3)} var ${variance(newN).toFixed(4)} CV ${(cv(newN) * 100).toFixed(1)}% range ${mm(newN)}`);
  console.log(`rescue success-only old: mean ${(sum(oldR) / oldR.length).toFixed(3)} var ${variance(oldR).toFixed(4)} CV ${(cv(oldR) * 100).toFixed(1)}% range ${mm(oldR)}`);
  console.log(`rescue success-only new: mean ${(sum(newR) / newR.length).toFixed(3)} var ${variance(newR).toFixed(4)} CV ${(cv(newR) * 100).toFixed(1)}% range ${mm(newR)}`);
  console.log(`cargo  all-profiles old mean ${(sum(oldAllC) / oldAllC.length).toFixed(3)} -> new mean ${(sum(newAllC) / newAllC.length).toFixed(3)} var ${variance(oldAllC).toFixed(4)} -> ${variance(newAllC).toFixed(4)}`);
  ok(variance(newN) > variance(oldN), 'cargo: new scoring spreads successful play styles wider than old');
  ok(variance(newR) > variance(oldR), 'rescue: new scoring spreads successful play styles wider than old');
  const pv = [sum(oldN) / oldN.length, sum(newN) / newN.length];
  ok(Math.abs(pv[1] / pv[0] - 1) < 0.20, 'cargo: average successful reward within ±20% of before (no inflation)');
  const pr = [sum(oldR) / oldR.length, sum(newR) / newR.length];
  ok(Math.abs(pr[1] / pr[0] - 1) < 0.20, 'rescue: average successful reward within ±20% of before (no inflation)');
}

// failure readability scoreboard
{
  const cargoFailReasons = new Set(cargoRows.filter(r => r.fail).map(r => r.fail));
  const oldFailNames = 2; // main.js ternary on race.integrity<=0: integrity | time
  console.log('\n── Failure penalty readability ──');
  console.log(`cargo failure: old = result {score,failure} only, main infers 2 causes (integrity/time) from race.integrity<=0; no HUD warning before the clock runs out; grades unstated.`);
  console.log(`cargo failure: new = result.reason ∈ {${[...cargoFailReasons].sort().join(',')}} (machine-readable), 4 integrity titles (${D.cargoTiers.map(t => t.zh).join('/')}), 3 clock titles (${D.clockTiers.map(t => t.zh).join('/')}), clutch warning string present.`);
  console.log(`rescue failure: old = result {won,timeBonus,pb}, only cause is time; health 0 still pays 250 PT.`);
  console.log(`rescue failure: new = result.reason ∈ {time} + health grades (${F.healthTiers.map(t => t.zh).join('/')}), clock grades (${F.patrolClockTiers.map(t => t.zh).join('/')}), clean-run +${F.cleanRunPt} PT stated, chain ×${F.chainCap}.`);
  ok(cargoFailReasons.has('integrity') && cargoFailReasons.has('time'), 'both cargo failure reasons are produced by the harness');
}

// ═════════════════════════════════════════════════════════════════════════════
console.log(`\nFUN_RISK_${fail === 0 ? 'PASS' : 'FAIL'} pass=${pass} fail=${fail}`);
if (fail) { console.log('Failures:'); for (const f of failures) console.log(' - ' + f); process.exitCode = 1; }
