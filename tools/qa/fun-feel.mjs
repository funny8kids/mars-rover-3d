#!/usr/bin/env node
// WP-F6 · driving feel / camera feedback regression suite (Node, no browser).
//
//   .scratch/node/bin/node --expose-gc tools/qa/fun-feel.mjs
//
// Covers: ChaseCamera cruise parity + boost/drift/impact/storm layers + reduced motion
// + collider boundaries + NaN fuzz + dt convergence; the pure FeelFeedback envelopes and
// damped recoil spring; the pure DroneView rig; the gamepad mapping data in input.js;
// existing feedback.js exports; zero per-frame allocation (GC observer); microbenchmark
// against the 1.4.0 rig (optional baseline file next to the swarm report).
import * as THREE from 'three';
import fs from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';
import { ChaseCamera, FEEL, DRONE_FEEL, DroneView } from '../../src/camera/chase.js';
import { FeelFeedback, FEEL_ENV, boundary, feedbackPool, ghostSkin, timingCurtain } from '../../src/fx/feedback.js';
import {
  PAD_BUTTON, PAD_AXIS, PAD_INTENT, gamepadState, gamepadMenuMask, gamepadMenuEdges, gamepadLook, createInput,
} from '../../src/input.js';

globalThis.innerWidth = 1280;
globalThis.innerHeight = 720;

let fails = 0;
const checks = [];
const sectionCounts = {};
let section = 'general';
function ok(name, cond, detail = '') {
  const good = !!cond;
  if (!good) { fails++; console.log(`  FAIL ${name}${detail ? ` — ${detail}` : ''}`); }
  checks.push({ section, name, ok: good, detail: good ? undefined : String(detail) });
  sectionCounts[section] = (sectionCounts[section] || 0) + (good ? 1 : 0);
  return good;
}
function near(name, got, want, tol, extra = '') {
  return ok(name, Number.isFinite(got) && Number.isFinite(want) && Math.abs(got - want) <= tol,
    `got ${got} want ${want} ±${tol} ${extra}`);
}
function start(label) { section = label; }
function done(label) { console.log(`✓ ${label}: ${sectionCounts[label] || 0} checks`); }

const mkCam = () => new THREE.PerspectiveCamera(56, 16 / 9, 0.1, 3000);
const mkRig = () => new ChaseCamera(mkCam());
const baseV = o => Object.assign({ x: 0, y: 1.2, z: 0, yaw: 0, roll: 0, lateral: 0, wheelAngle: 0, groundY: 0.7 }, o);
function settle(c, v, speed, trauma = 0, seconds = 4, dt = 1 / 60) {
  const n = Math.round(seconds / dt);
  for (let i = 0; i < n; i++) c.update(dt, v, speed, trauma);
  return c;
}
const D2R = Math.PI / 180;

// ───────────────────────────── 1 · API compatibility ─────────────────────────────
start('api');
{
  const c = mkRig();
  ok('ChaseCamera methods preserved', ['setColliders', 'setSurface', 'snapTo', 'clearance', 'update'].every(k => typeof c[k] === 'function'));
  ok('initial plan null', c.plan === null);
  ok('dodge fields preserved', ['n', 'max', 'r', 'x', 'z'].every(k => k in c.dodge));
  c.update(1 / 60, baseV(), 0, 0);
  ok('plan fields present', c.plan && ['back', 'up', 'la', 'stiff', 'lag'].every(k => typeof c.plan[k] === 'number'));
  ok('plan feel readouts added', ['boost', 'drift', 'storm', 'recoil'].every(k => typeof c.plan[k] === 'number'));
  ok('FEEL frozen', Object.isFrozen(FEEL) && Object.isFrozen(DRONE_FEEL) && Object.isFrozen(FEEL_ENV));
  ok('input API preserved', typeof createInput === 'function' && Object.isFrozen(PAD_BUTTON) && Object.isFrozen(PAD_AXIS) && Object.isFrozen(PAD_INTENT));
  // feedback.js existing exports still build with a stub scene (no WebGL needed)
  const added = [];
  const pool = feedbackPool({ add(m) { added.push(m); } });
  ok('feedbackPool API', typeof pool.fire === 'function' && typeof pool.step === 'function' && added.length === 4);
  pool.fire(1, 2, 3, 0x6efbe0, 5);
  pool.step(0.5); pool.step(0.6);
  ok('feedbackPool ring expires', added.every(m => m.visible === false));
  const b = boundary();
  ok('boundary shader intact', b.material?.uniforms?.tint?.value && b.material.uniforms.age.value === -1);
  ok('ghostSkin intact', !!ghostSkin().uniforms?.t);
  const tc = timingCurtain();
  ok('timingCurtain intact', tc.position.y === 3.25 && !!tc.material.uniforms.t);
}
done('api');

// ─────────────────────── 2 · 1.4.0 cruise curve parity ───────────────────────
start('cruise');
{
  for (const rawSpeed of [-5, 0, 5, 10, 13.4, 20, 28, 40, 1e6]) {
    const c = settle(mkRig(), baseV(), rawSpeed);
    const travel = Math.min(28, Math.max(0, rawSpeed));
    const fov = 56 + travel * 0.42;
    const arm = 8.7 - (fov - 56) * 0.045;
    near(`cruise fov speed=${rawSpeed}`, c.fov, fov, 1e-6);
    near(`cruise boom speed=${rawSpeed}`, c.boom, arm, 1e-6);
    near(`cruise la speed=${rawSpeed}`, c.plan.la, 4.23 + travel * 0.067, 1e-6);
    near(`cruise up speed=${rawSpeed}`, c.plan.up, 4.03, 1e-6);
    near(`cruise camera z speed=${rawSpeed}`, c.pos.z, -arm, 1e-5);
    ok(`cruise channels zero speed=${rawSpeed}`,
      c.plan.boost === 0 && c.plan.drift === 0 && c.plan.storm === 0 && c.plan.recoil === 0);
  }
}
done('cruise');

// ────────────────────── 3 · boost / sprint channel ──────────────────────
start('boost');
{
  const c0 = settle(mkRig(), baseV(), 10);
  const c1 = settle(mkRig(), baseV({ boost: 1 }), 10);
  near('boost fov +6.5', c1.fov - c0.fov, FEEL.boostFov, 1e-6);
  near('boost boom tuck', c0.boom - c1.boom, FEEL.boostFov * FEEL.armFovK + FEEL.boostTuck, 1e-6);
  ok('boost look-ahead', c1.plan.la > c0.plan.la + 0.5, `la ${c1.plan.la} vs ${c0.plan.la}`);
  ok('boost lift', c1.plan.up > c0.plan.up + 0.1, `up ${c1.plan.up} vs ${c0.plan.up}`);
  ok('boost channel settles at 1', c1.plan.boost > 0.999999);
  const share0 = c0.boom * Math.tan(c0.fov * D2R / 2);
  const share1 = c1.boom * Math.tan(c1.fov * D2R / 2);
  ok('boost keeps subject size', Math.abs(share1 / share0 - 1) < 0.02, `share ratio ${(share1 / share0).toFixed(4)}`);
  // release decays back to the cruise curve (fresh rig so c1 stays the boosted reference)
  const cRel = settle(mkRig(), baseV({ boost: 1 }), 10); settle(cRel, baseV(), 10, 0, 2);
  ok('boost release decays', Math.abs(cRel.fov - c0.fov) < 0.05 && cRel.plan.boost < 0.002,
    `Δfov ${(cRel.fov - c0.fov).toFixed(4)} boost ${cRel.plan.boost}`);
  // clamps / NaN / external channel
  const cBig = settle(mkRig(), baseV({ boost: 5 }), 10);
  near('boost clamps at 1', cBig.fov, c1.fov, 1e-6);
  const cNeg = settle(mkRig(), baseV({ boost: -3 }), 10);
  near('boost negative treated as 0', cNeg.fov, c0.fov, 1e-6);
  const cNaN = settle(mkRig(), baseV({ boost: NaN }), 10);
  near('boost NaN treated as 0', cNaN.fov, c0.fov, 1e-6);
  const cExt = mkRig(); cExt.boost = 1;
  settle(cExt, baseV(), 10);
  near('external chase.boost channel works', cExt.fov, c1.fov, 1e-6);
  // Sprint fallback derived from speed derivative (main.js does not pass vehicle.boost yet):
  // boost acceleration is ~27 m/s² on RD-06 (normal 13.4, T-8 15.9), so a burst lights up.
  const cAuto = mkRig(); cAuto.update(1 / 60, baseV(), 0, 0);
  for (let i = 0, sp = 0; i < 60; i++) { sp += 26.9 / 60; cAuto.update(1 / 60, baseV(), sp, 0); }
  ok('speed-derived sprint engages on boost accel', cAuto.plan.boost > 0.95, `boost ${cAuto.plan.boost}`);
  const cStock = mkRig(); cStock.update(1 / 60, baseV(), 0, 0);
  let stockBoost = 0;
  for (let i = 0, sp = 0; i < 180; i++) {
    sp += 13.4 * Math.max(.12, 1 - sp / 32) / 60;
    cStock.update(1 / 60, baseV(), sp, 0); stockBoost = Math.max(stockBoost, cStock.plan.boost);
  }
  ok('speed-derived sprint ignores RD-06 stock curve', stockBoost === 0, `max ${stockBoost}`);
  const cTruck = mkRig(); cTruck.update(1 / 60, baseV(), 0, 0);
  let truckBoost = 0;
  for (let i = 0, sp = 0; i < 180; i++) {
    sp += 15.9 * Math.max(.12, 1 - sp / 38) / 60;
    cTruck.update(1 / 60, baseV(), sp, 0); truckBoost = Math.max(truckBoost, cTruck.plan.boost);
  }
  ok('speed-derived sprint ignores T-8 stock curve', truckBoost === 0, `max ${truckBoost}`);
  const cDecel = mkRig(); cDecel.update(1 / 60, baseV(), 30, 0);
  let decelBoost = 0;
  for (let i = 0, sp = 30; i < 60; i++) { sp -= 12 / 60; cDecel.update(1 / 60, baseV(), sp, 0); decelBoost = Math.max(decelBoost, cDecel.plan.boost); }
  ok('speed-derived sprint ignores braking', decelBoost === 0, `max ${decelBoost}`);
  const sprintAt = dt => {
    const c = mkRig(); c.update(dt, baseV(), 0, 0);
    const n = Math.round(1 / dt);
    for (let i = 0; i < n; i++) c.update(dt, baseV(), (i + 1) * dt * 26, 0);
    return c.plan.boost;
  };
  const sp30 = sprintAt(1 / 30), sp60 = sprintAt(1 / 60), sp120 = sprintAt(1 / 120), sp240 = sprintAt(1 / 240);
  ok('sprint fallback dt invariant', Math.max(Math.abs(sp30 - sp240), Math.abs(sp60 - sp240), Math.abs(sp120 - sp240)) < 1e-9
    && sp240 > 0.99, JSON.stringify({ sp30, sp60, sp120, sp240 }));
  // reduced motion keeps 30 % of the lens change
  const cCalm0 = mkRig(); cCalm0.reducedMotion = true; settle(cCalm0, baseV(), 10);
  const cCalm1 = mkRig(); cCalm1.reducedMotion = true; settle(cCalm1, baseV({ boost: 1 }), 10);
  near('calm boost fov scaled', cCalm1.fov - cCalm0.fov, FEEL.boostFov * FEEL.calmScale, 1e-6);
  near('calm boost lift scaled', cCalm1.plan.up - cCalm0.plan.up, FEEL.boostLift * FEEL.calmScale, 1e-6);
}
done('boost');

// ────────────────────── 4 · drift channel ──────────────────────
start('drift');
{
  const cBase = settle(mkRig(), baseV(), 12);
  const cDrift = settle(mkRig(), baseV({ lateral: 6 }), 12);
  near('drift fov', cDrift.fov - cBase.fov, FEEL.driftFov, 1e-5);
  near('drift boom tuck', cBase.boom - cDrift.boom, FEEL.driftFov * FEEL.armFovK + FEEL.driftTuck, 1e-4);
  near('drift roll formula (± skid-shake)', cDrift.rollTilt, 0.018 + 6 * FEEL.driftRoll, 2e-4);
  near('drift shoulder shift', cDrift.pos.x, FEEL.driftSwing, 1e-4);
  ok('drift look into slide', cDrift.look.x > 0.3 && Math.abs(cBase.look.x) < 1e-9, `look.x ${cDrift.look.x}`);
  ok('drift channel settles at 1', cDrift.plan.drift > 0.999999);
  const cL = settle(mkRig(), baseV({ lateral: -6 }), 12);
  near('drift mirror shoulder', cL.pos.x, -cDrift.pos.x, 1e-6);
  near('drift mirror look', cL.look.x, -cDrift.look.x, 1e-6);
  near('drift mirror roll (± skid-shake)', cL.rollTilt, -cDrift.rollTilt, 3e-4);
  const cTiny = settle(mkRig(), baseV({ lateral: 1.3 }), 12);
  ok('drift below threshold inert', cTiny.plan.drift === 0 && cTiny.fov === cBase.fov && cTiny.pos.x === 0);
  const cSlow = settle(mkRig(), baseV({ lateral: 6 }), 2);
  ok('drift needs speed', cSlow.plan.drift === 0);
  const cWild = settle(mkRig(), baseV({ lateral: 500 }), 30);
  ok('drift bounded', cWild.plan.drift > 0.999999 && Math.abs(cWild.rollTilt) <= 0.09
    && Math.abs(cWild.pos.x) <= FEEL.driftSwing + 1e-6, `roll ${cWild.rollTilt} x ${cWild.pos.x}`);
  const cExplicit = settle(mkRig(), baseV({ drift: 0.5, lateral: 0 }), 12);
  near('explicit drift channel honoured', cExplicit.plan.drift, 0.5, 1e-5);
  const cFlag = settle(mkRig(), baseV({ drifting: true, lateral: 0 }), 12);
  near('physics drifting flag floor', cFlag.plan.drift, 0.35, 1e-5);
  // skid shake floor: tiny but non-zero jitter at trauma 0
  let hi = 0;
  for (let i = 0; i < 60; i++) { cDrift.update(1 / 60, baseV({ lateral: 6 }), 12, 0); hi = Math.max(hi, Math.abs(cDrift.cam.position.x - cDrift.pos.x)); }
  ok('drift skid shake bounded', hi > 1e-4 && hi < 5e-3, `peak ${hi}`);
}
done('drift');

// ────────────────────── 5 · impact recoil / rebound ──────────────────────
start('impact');
{
  const c = settle(mkRig(), baseV(), 10);
  const z0 = c.pos.z, y0 = c.look.y;
  c.update(1 / 60, baseV(), 10, 0.5); // trauma spike 0.5 -> hitIn = 1
  let peak = 0, minAfter = 0, dip = 0, roll = 0;
  for (let i = 0; i < 180; i++) {
    c.update(1 / 60, baseV(), 10, 0);
    const rec = c.feel.recoil;
    peak = Math.max(peak, rec); minAfter = Math.min(minAfter, rec);
    dip = Math.max(dip, y0 - c.look.y);
    roll = Math.max(roll, Math.abs(c.rollTilt));
  }
  ok('hit recoil peak bounded', peak > 0.25 && peak < 0.6, `peak ${peak}`);
  ok('hit rebound overshoot', minAfter < -0.004 && minAfter > -0.2, `min ${minAfter}`);
  ok('hit look dip', dip > 0.03, `dip ${dip}`);
  ok('hit roll kick', roll > 0.005, `roll ${roll}`);
  ok('hit settles', Math.abs(c.feel.recoil) < 1e-4 && Math.abs(c.feel.recoilV) < 1e-3,
    `recoil ${c.feel.recoil} v ${c.feel.recoilV}`);
  // dual sign: a further frame after settle must not have moved pos permanently
  near('hit returns to boom', c.pos.z, z0, 1e-3);
  // small trauma noise below the spike gate does not kick
  const cSmall = settle(mkRig(), baseV(), 10);
  cSmall.update(1 / 60, baseV(), 10, 0.02);
  let smallPeak = 0;
  for (let i = 0; i < 30; i++) { cSmall.update(1 / 60, baseV(), 10, 0); smallPeak = Math.max(smallPeak, Math.abs(cSmall.feel.recoil)); }
  ok('sub-threshold trauma no kick', smallPeak === 0, `peak ${smallPeak}`);
  // optional vehicle.impact channel
  const cImp = settle(mkRig(), baseV(), 10);
  cImp.update(1 / 60, baseV({ impact: 5 }), 10, 0);
  let impPeak = 0;
  for (let i = 0; i < 60; i++) { cImp.update(1 / 60, baseV(), 10, 0); impPeak = Math.max(impPeak, cImp.feel.recoil); }
  ok('vehicle.impact kicks recoil', impPeak > 0.05 && impPeak < 0.5, `peak ${impPeak}`);
  // extreme values stay clamped and finite
  const cHuge = settle(mkRig(), baseV(), 10);
  cHuge.update(1 / 60, baseV({ impact: 1000 }), 10, 0);
  let hugeOk = true;
  for (let i = 0; i < 120; i++) {
    cHuge.update(1 / 60, baseV({ impact: 1000 }), 10, 10);
    if (!(Number.isFinite(cHuge.feel.recoil) && Math.abs(cHuge.feel.recoil) <= FEEL_ENV.recoilMax + 1e-12
      && Number.isFinite(cHuge.pos.z) && cHuge.feel.hit <= 1 + 1e-12)) hugeOk = false;
  }
  ok('huge impact clamped finite', hugeOk);
  // wall behind keeps recoil out of the collider
  const cWall = mkRig();
  cWall.setColliders([{ x: 0, z: -5, r: 1, top: 10 }]);
  settle(cWall, baseV(), 0);
  const boomWall = cWall.boom;
  cWall.update(1 / 60, baseV(), 0, 1.0);
  let minZ = 0;
  for (let i = 0; i < 60; i++) { cWall.update(1 / 60, baseV(), 0, 0); minZ = Math.min(minZ, cWall.pos.z); }
  ok('recoil respects wall keep-out', boomWall < 4 && minZ > -3.77, `boom ${boomWall} minZ ${minZ}`);
  // reduced motion: no recoil at all (storm pinned off so the only pose change would be recoil)
  const cCalm = mkRig(); cCalm.reducedMotion = true;
  settle(cCalm, baseV({ storm: 0 }), 10);
  const zCalm = cCalm.pos.z;
  let calmMax = 0, calmRecoilPlan = 0, calmRoll = 0;
  cCalm.update(1 / 60, baseV({ storm: 0 }), 10, 0.9);
  for (let i = 0; i < 60; i++) {
    cCalm.update(1 / 60, baseV({ storm: 0 }), 10, 0);
    calmMax = Math.max(calmMax, Math.abs(cCalm.pos.z - zCalm));
    calmRecoilPlan = Math.max(calmRecoilPlan, Math.abs(cCalm.plan.recoil));
    calmRoll = Math.max(calmRoll, Math.abs(cCalm.rollTilt));
  }
  ok('reduced motion kills recoil', calmMax < 1e-6 && calmRecoilPlan === 0 && calmRoll === 0,
    `max ${calmMax} planRecoil ${calmRecoilPlan} roll ${calmRoll}`);
  // dt invariance of the recoil spring through the camera
  const hitV = baseV({ storm: 0 }); // storm pinned off: the only response measured is the spring
  const hitAt = dt => {
    const r = settle(mkRig(), hitV, 10, 0, 3, dt);
    const before = r.pos.z;
    r.update(dt, hitV, 10, 0.5); // kick + first spring interval, counted in the 0.6 s
    for (let i = 0; i < Math.round(0.6 / dt) - 1; i++) r.update(dt, hitV, 10, 0);
    return { rec: r.feel.recoil, dz: r.pos.z - before };
  };
  const h30 = hitAt(1 / 30), h60 = hitAt(1 / 60), h120 = hitAt(1 / 120), h240 = hitAt(1 / 240);
  ok('recoil dt invariant (recoil)', Math.max(Math.abs(h30.rec - h240.rec), Math.abs(h60.rec - h240.rec), Math.abs(h120.rec - h240.rec)) < 1e-9,
    JSON.stringify({ h30, h60, h120, h240 }));
  ok('recoil dt invariant (camera)', Math.max(Math.abs(h30.dz - h240.dz), Math.abs(h60.dz - h240.dz), Math.abs(h120.dz - h240.dz)) < 1e-8,
    `dz30 ${h30.dz} dz240 ${h240.dz}`);
}
done('impact');

// ────────────────────── 6 · storm channel ──────────────────────
start('storm');
{
  const cCalm = settle(mkRig(), baseV(), 10, 0, 8);
  const cStorm = settle(mkRig(), baseV({ storm: 1 }), 10, 0, 8);
  ok('storm channel settles at 1', cStorm.plan.storm > 0.999999);
  near('storm fov squeeze', cCalm.fov - cStorm.fov, FEEL.stormFov, 1e-5);
  let maxX = 0, maxRoll = 0, maxLook = 0;
  for (let i = 0; i < 360; i++) {
    cStorm.update(1 / 60, baseV({ storm: 1 }), 10, 0);
    maxX = Math.max(maxX, Math.abs(cStorm.pos.x));
    maxRoll = Math.max(maxRoll, Math.abs(cStorm.rollTilt));
    maxLook = Math.max(maxLook, Math.abs(cStorm.look.x - cCalm.look.x));
  }
  ok('storm sway amplitude', maxX > 0.1 && maxX <= FEEL.stormSway + 1e-4, `maxX ${maxX}`);
  ok('storm roll bounded', maxRoll > 0.005 && maxRoll <= FEEL.stormRoll + 1e-9, `roll ${maxRoll}`);
  ok('storm look sway', maxLook > 0.02, `look ${maxLook}`);
  ok('no storm no sway', cCalm.pos.x === 0 && cCalm.rollTilt === 0);
  const cWind = settle(mkRig(), baseV({ windSoft: 0.5 }), 10, 0, 8);
  ok('windSoft feeds storm', cWind.plan.storm > 0.49 && cWind.plan.storm < 0.501, `storm ${cWind.plan.storm}`);
  // storm trauma fallback (main.js caps storm buffeting at 0.34)
  const cFall = settle(mkRig(), baseV(), 10, 0.3, 4);
  ok('trauma band feeds storm', cFall.plan.storm > 0.85 && cFall.plan.storm < 0.9, `storm ${cFall.plan.storm}`);
  const cSpike = settle(mkRig(), baseV(), 10);
  cSpike.update(1 / 60, baseV(), 10, 0.8);
  for (let i = 0; i < 60; i++) cSpike.update(1 / 60, baseV(), 10, 0);
  ok('hit spike does not linger as storm', cSpike.plan.storm < 0.1, `storm ${cSpike.plan.storm}`);
  // reduced motion: no sway/roll, squeeze scaled
  const cC0 = mkRig(); cC0.reducedMotion = true; settle(cC0, baseV(), 10, 0, 8);
  const cC1 = mkRig(); cC1.reducedMotion = true; settle(cC1, baseV({ storm: 1 }), 10, 0, 8);
  near('calm storm squeeze scaled', cC0.fov - cC1.fov, FEEL.stormFov * FEEL.calmScale, 1e-5);
  let calmSway = 0;
  for (let i = 0; i < 120; i++) { cC1.update(1 / 60, baseV({ storm: 1 }), 10, 0); calmSway = Math.max(calmSway, Math.abs(cC1.pos.x)); }
  ok('calm storm no sway/roll', calmSway === 0 && cC1.rollTilt === 0 && cC1.cam.position.x === 0);
  // determinism: two rigs on the same script produce identical state
  const a = mkRig(), b = mkRig();
  for (let i = 0; i < 600; i++) {
    const t = i / 60;
    const v = baseV({ x: 8 * Math.sin(t * .7), z: 8 * Math.cos(t * .7), yaw: .6 * Math.sin(t * .9), lateral: 3 * Math.sin(t * 1.3), boost: .5 + .5 * Math.sin(t * 2), storm: .3 + .3 * Math.cos(t * .5), impact: t > 5 && t < 5.05 ? 4 : 0 });
    a.update(1 / 60, v, 16, 0.12 * Math.sin(t * 3));
    b.update(1 / 60, v, 16, 0.12 * Math.sin(t * 3));
  }
  ok('deterministic across runs', a.fov === b.fov && a.pos.x === b.pos.x && a.pos.y === b.pos.y && a.pos.z === b.pos.z
    && a.rollTilt === b.rollTilt && a.feel.recoil === b.feel.recoil);
}
done('storm');

// ────────────────────── 7 · reduced motion + jump/reset ──────────────────────
start('motion');
{
  const c = mkRig(); c.reducedMotion = true;
  let calmOk = true;
  for (let i = 0; i < 300; i++) {
    const t = i / 60;
    c.update(1 / 60, baseV({ lateral: 5 * Math.sin(t * 2), boost: 1, storm: 1, impact: 6 }), 20, i === 100 ? 0.8 : 0.2);
    if (!(c.rollTilt === 0 && c.cam.position.x === 0 && c.cam.position.y === c.pos.y)) calmOk = false;
  }
  ok('calm: zero roll / sway / shake (fixed heading)', calmOk);
  ok('calm finite', Number.isFinite(c.fov) && Number.isFinite(c.pos.z));
  const cy = mkRig(); cy.reducedMotion = true;
  for (let i = 0; i < 300; i++) {
    const t = i / 60;
    cy.update(1 / 60, baseV({ x: 5 * Math.sin(t), z: 5 * Math.cos(t), yaw: .4 * Math.sin(t), lateral: 5 * Math.sin(t * 2), storm: 1 }), 20, 0.3);
  }
  ok('calm turning finite & zero lean', cy.rollTilt === 0 && Number.isFinite(cy.pos.x) && cy.cam.position.y === cy.pos.y);
  // snapTo resets the feel state and suppresses the kick from a stale trauma value
  const r = mkRig();
  settle(r, baseV(), 10, 0.2);
  r.update(1 / 60, baseV({ boost: 1 }), 10, 0);
  const beforeBoost = r.plan.boost;
  r.snapTo(new THREE.Vector3(100, 5, 100));
  ok('snapTo arms reset', r.reset === true && r.pos.x === 100);
  r.update(1 / 60, baseV({ x: 100, y: 5, z: 100, yaw: 1 }), 0, 0.9);
  ok('reset clears feel and kick', r.plan.recoil === 0 && r.plan.boost === 0 && r.plan.storm === 0 && beforeBoost > 0);
  ok('reset snaps heading/fov', Math.abs(r.fov - 56) < 1e-9 && Math.abs(r.heading - 1) < 1e-9);
  // teleport > 4 m without snapTo also jumps (1.4.0 rule)
  const t = mkRig(); settle(t, baseV(), 10);
  t.update(1 / 60, baseV({ x: 50, z: 50, yaw: 1 }), 10, 0);
  ok('teleport jump', Math.abs(t.heading - 1) < 1e-9 && t.fov > 56 && t.fov < 57, `heading ${t.heading} fov ${t.fov}`);
}
done('motion');

// ────────────────────── 8 · collider / boundary handling ──────────────────────
start('bounds');
{
  const c = mkRig();
  c.setColliders([
    { x: 0, z: -5, r: 1, top: 10 },
    { x: 0, z: -6, r: .4, top: 0.5 },   // low rubble ignored (top < vehicle.y + 1.5)
    { x: 100, z: 100, r: 2, top: 10 },  // far away
  ]);
  settle(c, baseV(), 0);
  ok('collider pulls boom and records dodge', c.boom < 4 && c.boom >= 1.1 && c.dodge.n === 1 && c.dodge.max > 1,
    `boom ${c.boom} dodge ${JSON.stringify(c.dodge)}`);
  const cLow = mkRig();
  cLow.setColliders([{ x: 0, z: -5, r: 1, top: 0.5 }]);
  settle(cLow, baseV(), 0);
  near('low collider ignored', cLow.boom, 8.7, 1e-6);
  const cNo = mkRig(); cNo.noClip = true;
  cNo.setColliders([{ x: 0, z: -5, r: 1, top: 10 }]);
  settle(cNo, baseV(), 0);
  near('noClip disables colliders', cNo.boom, 8.7, 1e-6);
  const cMin = mkRig();
  cMin.setColliders([{ x: 0, z: -0.5, r: 1, top: 10 }]);
  settle(cMin, baseV(), 0);
  ok('boom floor 1.1', cMin.boom >= 1.1 - 1e-9, `boom ${cMin.boom}`);
  // clearance() called directly still honours the 1.4.0 signature
  const cc = mkRig(); cc.setColliders([{ x: 0, z: -5, r: 1, top: 10 }]);
  const lim = cc.clearance({ x: 0, y: 1.2, z: 0 }, 0, 1, 8.7);
  ok('clearance() direct call', lim > 3 && lim < 4 && cc.dodge.n === 1, `limit ${lim}`);
  ok('clearance() no colliders pass-through', mkRig().clearance({ x: 0, y: 1, z: 0 }, 0, 1, 8.7) === 8.7);
  // surface clamp lifts the camera over a hill
  const cs = mkRig();
  cs.setSurface(() => 20);
  settle(cs, baseV(), 0);
  ok('surface floor lifts camera', cs.pos.y >= 20 + 1.35 - 1e-9 && cs.pos.y <= 20 + 1.7 + 4.03, `y ${cs.pos.y}`);
  // degenerate vehicle / speed values
  const cNull = mkRig();
  cNull.update(1 / 60, null, undefined, undefined);
  cNull.update(1 / 60, baseV({ x: NaN, y: Infinity, z: -Infinity, yaw: NaN, lateral: NaN }), NaN, NaN);
  ok('null/NaN vehicle yields finite output',
    Number.isFinite(cNull.fov) && Number.isFinite(cNull.boom) && Number.isFinite(cNull.pos.x) && Number.isFinite(cNull.pos.y)
    && Number.isFinite(cNull.pos.z) && Number.isFinite(cNull.rollTilt));
}
done('bounds');

// ────────────────────── 9 · dt convergence (camera) ──────────────────────
start('dt');
{
  // Vehicle pose is an analytic function of time; sampling at interval midpoints
  // removes the first-order input error so what is left is the rig's own integrator.
  const scenario = t => {
    const v = baseV({
      x: 10 * Math.sin(t * .6), y: 1.2 + .2 * Math.sin(t * 2), z: 10 * Math.cos(t * .6) - 10,
      yaw: .5 * Math.sin(t * .8), lateral: 4 * Math.sin(t * 1.7),
      boost: t > 3 ? 1 : 0, storm: t > 5 ? .5 : 0,
    });
    const speed = 14 + 8 * Math.sin(t * 1.1);
    const trauma = (t > 1.5 && t < 1.65) ? .5 : 0;
    return [v, speed, trauma];
  };
  const run = dt => {
    const c = mkRig();
    const n = Math.round(8 / dt);
    for (let i = 0; i < n; i++) {
      const [v, speed, trauma] = scenario((i + .5) * dt);
      c.update(dt, v, speed, trauma);
    }
    return { x: c.pos.x, y: c.pos.y, z: c.pos.z, fov: c.fov, roll: c.rollTilt, boom: c.plan.back, rec: c.feel.recoil };
  };
  const r30 = run(1 / 30), r60 = run(1 / 60), r120 = run(1 / 120), r240 = run(1 / 240);
  const err = (a, b) => Math.max(Math.abs(a.x - b.x), Math.abs(a.y - b.y), Math.abs(a.z - b.z), Math.abs(a.fov - b.fov) * 0.1, Math.abs(a.roll - b.roll), Math.abs(a.rec - b.rec));
  const e30 = err(r30, r240), e60 = err(r60, r240), e120 = err(r120, r240);
  ok('dt convergence monotone', e30 >= e60 - 1e-12 && e60 >= e120 - 1e-12 && e120 < 0.03,
    `e30 ${e30.toFixed(4)} e60 ${e60.toFixed(4)} e120 ${e120.toFixed(4)}`);
  const dtRatio = e60 / Math.max(e120, 1e-12);
  ok('dt convergence at least first order (error shrinks ≥1.4× per halving)', dtRatio > 1.4 && dtRatio < 3.6, `e60/e120 ${dtRatio.toFixed(2)}`);
  console.log(`  dt convergence vs 1/240: e30 ${e30.toFixed(4)} · e60 ${e60.toFixed(4)} · e120 ${e120.toFixed(4)} (e60/e120 ${dtRatio.toFixed(2)})`);
  ok('dt run finite', [r30, r60, r120, r240].every(r => Object.values(r).every(Number.isFinite)));
}
done('dt');

// ────────────────────── 10 · NaN fuzz (4000 frames) ──────────────────────
start('fuzz');
{
  const c = mkRig();
  c.setColliders([{ x: 0, z: -5, r: 1, top: 10 }, { x: 2, z: -4, r: .5, top: 10 }, { x: -3, z: -7, r: 1.5, top: 10 }]);
  const bad = [NaN, Infinity, -Infinity, undefined, null, 'x', 1e9, -1e9, 0];
  let rnd = 12345;
  const r = () => (rnd = (rnd * 1664525 + 1013904223) >>> 0) / 4294967296;
  const pick = v => r() < 0.08 ? bad[Math.floor(r() * bad.length)] : v;
  let allFinite = true, boundsOk = true, firstBad = '';
  for (let i = 0; i < 4000; i++) {
    const dt = r() < 0.05 ? [0, -1, 0.5, 1][Math.floor(r() * 4)] : r() * 0.05;
    const veh = {
      x: pick((r() - .5) * 200), y: pick(r() * 30), z: pick((r() - .5) * 200), yaw: pick(r() * 20 - 10),
      lateral: pick(r() * 40 - 20), boost: pick(r() * 2 - .5), storm: pick(r() * 2 - .5),
      impact: pick(r() * 30), drift: pick(r() * 2 - .5),
    };
    const speed = pick(r() * 80 - 10), trauma = pick(r() * 3);
    if (r() < 0.01) c.snapTo(new THREE.Vector3(r() * 100, r() * 10, r() * 100));
    try {
      c.update(dt, veh, speed, trauma);
    } catch (e) { allFinite = false; firstBad = `throw ${e.message}`; break; }
    const nums = [c.fov, c.boom, c.rollTilt, c.pos.x, c.pos.y, c.pos.z, c.look.x, c.look.y, c.look.z,
      c.lookV.x, c.lookV.y, c.lookV.z, c.cam.position.x, c.cam.position.y, c.cam.position.z,
      c.cam.up.x, c.cam.up.y, c.cam.up.z, c.plan.back, c.plan.up, c.plan.la, c.plan.stiff, c.plan.lag,
      c.plan.boost, c.plan.drift, c.plan.storm, c.plan.recoil, c.feel.boost, c.feel.drift, c.feel.storm,
      c.feel.hit, c.feel.recoil, c.feel.recoilV, c.dodge.max];
    if (!nums.every(Number.isFinite)) { allFinite = false; firstBad = `iter ${i} non-finite`; break; }
    if (c.fov < 50 || c.fov > 95 || c.boom < 1.1 - 1e-9 || Math.abs(c.rollTilt) > 0.0900001
      || Math.abs(c.feel.recoil) > FEEL_ENV.recoilMax + 1e-9 || c.feel.hit > 1 + 1e-9) {
      boundsOk = false; firstBad = `iter ${i} bounds fov=${c.fov} boom=${c.boom} roll=${c.rollTilt} rec=${c.feel.recoil}`; break;
    }
  }
  ok('fuzz 4000 frames finite', allFinite, firstBad);
  ok('fuzz 4000 frames bounded', boundsOk, firstBad);
}
done('fuzz');

// ────────────────────── 11 · FeelFeedback pure envelopes ──────────────────────
start('envelopes');
{
  const E = FEEL_ENV;
  // exact exponential rise at any frame size
  for (const dt of [1 / 30, 1 / 60, 1 / 120, 1 / 240]) {
    const f = new FeelFeedback();
    const n = Math.round(0.5 / dt);
    for (let i = 0; i < n; i++) f.step(dt, 1, 0, 0, 0, 0);
    near(`boost rise exact dt=${dt.toFixed(4)}`, f.boost, 1 - Math.exp(-E.boostRise * 0.5), 1e-12);
  }
  // fall uses the fall rate
  {
    const f = new FeelFeedback();
    for (let i = 0; i < 300; i++) f.step(1 / 60, 1, 0, 0, 0, 0);
    for (let i = 0; i < 120; i++) f.step(1 / 60, 0, 0, 0, 0, 0);
    near('boost fall exact', f.boost, Math.exp(-E.boostFall * 2), 1e-12);
  }
  // drift/storm/drone channels follow their own targets & clamps
  {
    const f = new FeelFeedback();
    for (let i = 0; i < 600; i++) f.step(1 / 60, 5, -2, 0.5, NaN, 0);
    near('channel clamp high', f.boost, 1, 1e-9);
    ok('channel clamp low', f.drift === 0);
    near('storm target 0.5', f.storm, 0.5, 1e-6);
    ok('NaN target -> 0', f.drone === 0);
    f.reset();
    ok('reset zeroes', f.boost === 0 && f.drift === 0 && f.storm === 0 && f.drone === 0 && f.hit === 0 && f.recoil === 0 && f.recoilV === 0);
  }
  // hit impulse: decay + spring analytic value + rebound + settle
  {
    const f = new FeelFeedback();
    f.kick(1);
    ok('kick sets velocity', f.recoilV === E.recoilKick && f.hit === 1);
    for (let i = 0; i < 30; i++) f.step(1 / 60, 0, 0, 0, 0, 0);
    const t = 0.5, w = E.springOmega, z = E.springZeta, wd = w * Math.sqrt(1 - z * z);
    // exact solution for kick(1): x0=0, v0=recoilKick
    const xe = Math.exp(-z * w * t) * (E.recoilKick / wd) * Math.sin(wd * t);
    near('spring closed form @0.5s', f.recoil, xe, 1e-9);
    const f2 = new FeelFeedback(); f2.kick(1);
    let peak = 0, min = 0;
    for (let i = 0; i < 180; i++) { f2.step(1 / 60, 0, 0, 0, 0, 0); peak = Math.max(peak, f2.recoil); min = Math.min(min, f2.recoil); }
    ok('spring rebound visible', peak > 0.3 && peak < 0.5 && min < -0.004 && min > -0.2, `peak ${peak} min ${min}`);
    ok('spring settles', Math.abs(f2.recoil) < 1e-4 && Math.abs(f2.recoilV) < 1e-3, `rec ${f2.recoil} v ${f2.recoilV}`);
  }
  // dt invariance through the semigroup: 0.7 s at any step size equals closed form
  {
    const v0 = E.recoilKick, T = 0.7, w = E.springOmega, z = E.springZeta, wd = w * Math.sqrt(1 - z * z);
    const xe = Math.exp(-z * w * T) * (v0 / wd) * Math.sin(wd * T);
    for (const dt of [1 / 30, 1 / 60, 1 / 120, 1 / 240]) {
      const f = new FeelFeedback(); f.kick(1);
      const n = Math.round(T / dt);
      for (let i = 0; i < n; i++) f.step(dt, 0, 0, 0, 0, 0);
      near(`recoil dt-invariant dt=${dt.toFixed(4)}`, f.recoil, xe, 1e-9);
    }
  }
  // impulse decay & clamping
  {
    const f = new FeelFeedback(); f.kick(1);
    for (let i = 0; i < 60; i++) f.step(1 / 60, 0, 0, 0, 0, 0);
    near('hit envelope decays', f.hit, Math.exp(-E.hitDecay * 1), 1e-9);
    for (let i = 0; i < 100; i++) f.kick(100);
    ok('kick clamps', f.hit === 1 && f.recoilV === E.recoilVMax, `hit ${f.hit} v ${f.recoilV}`);
    for (let i = 0; i < 240; i++) f.step(1 / 60, 0, 0, 0, 0, 0);
    ok('bounded recoil', Math.abs(f.recoil) <= E.recoilMax && Number.isFinite(f.recoil));
  }
  // degenerate dt / inputs
  {
    const f = new FeelFeedback(); f.step(1 / 60, 1, 1, 1, 1, 1);
    const snap = { ...f };
    f.step(0, 0, 0, 0, 0, 0); f.step(-1, 0, 0, 0, 0, 0); f.step(NaN, 0, 0, 0, 0, 0);
    ok('dt<=0 is a no-op', f.boost === snap.boost && f.drift === snap.drift && f.storm === snap.storm && f.drone === snap.drone && f.hit === snap.hit);
    f.step(10, NaN, NaN, NaN, NaN, NaN);
    ok('huge dt clamps finite', [f.boost, f.drift, f.storm, f.drone, f.hit, f.recoil, f.recoilV].every(Number.isFinite));
    const g = new FeelFeedback(); g.step(1 / 60, 0, 0, 0, 0, 5);
    ok('impact arg kicks', g.hit > 0 && g.recoilV > 0);
  }
}
done('envelopes');

// ────────────────────── 12 · DroneView pure rig ──────────────────────
start('drone');
{
  const D = DRONE_FEEL;
  const st = (o = {}) => Object.assign({ x: 0, y: 10, z: 0, cameraYaw: 0, cameraPitch: 0.3, vx: 0, vy: 0, vz: 0, speed: 0, maxSpeed: 80 }, o);
  // first step snaps exactly
  {
    const v = new DroneView();
    const s = st({ x: 3, y: 20, z: -4, cameraYaw: 0.5 });
    v.step(1 / 60, s);
    const cp = Math.cos(0.3), dist = D.distBase;
    near('drone snap x', v.camX, 3 + Math.sin(0.5) * cp * dist, 1e-9);
    near('drone snap y', v.camY, 20 + Math.sin(0.3) * dist + D.altOffset, 1e-9);
    near('drone snap z', v.camZ, -4 + Math.cos(0.5) * cp * dist, 1e-9);
    near('drone fov base', v.fov, D.fovBase, 1e-12);
    ok('drone look at target', v.lookX === 3 && v.lookY === 21 && v.lookZ === -4);
  }
  // constant state dwell: dt-invariant closed form
  {
    const res = [];
    for (const dt of [1 / 30, 1 / 60, 1 / 120, 1 / 240]) {
      const v = new DroneView();
      const s = st({ x: 5, y: 15, z: -2, cameraYaw: 0.4, cameraPitch: 0.25, speed: 80 });
      v.step(dt, s);
      const n = Math.round(2 / dt) - 1;
      for (let i = 0; i < n; i++) v.step(dt, s);
      res.push(v);
    }
    const fovWant = D.fovBase + D.fovSpeed * (1 - Math.exp(-D.fovRate * 2));
    for (const v of res) near('drone dwell fov closed form', v.fov, fovWant, 1e-9);
    const spread = a => Math.max(...res.map(v => Math.abs(v[a] - res[3][a])));
    ok('drone dwell dt invariant', Math.max(spread('camX'), spread('camY'), spread('camZ'), spread('fov')) < 1e-9,
      `spread ${Math.max(spread('camX'), spread('camY'), spread('camZ'), spread('fov'))}`);
    near('drone dist tucks at top speed', res[0].dist, D.distBase - D.distTuck, 1e-12);
  }
  // step change at t=1.5 s is identical at every dt (all rates exact)
  {
    const A = st({ x: 0, y: 10, z: 0, cameraYaw: 0, cameraPitch: 0.3, speed: 0 });
    const B = st({ x: 20, y: 30, z: -10, cameraYaw: 0.7, cameraPitch: 0.2, speed: 60, vx: 30, vz: -20 });
    const run = dt => {
      const v = new DroneView();
      const n = Math.round(3 / dt);
      for (let i = 0; i < n; i++) {
        const tEnd = (i + 1) * dt;
        v.step(dt, tEnd <= 1.5 + 1e-12 ? A : B);
      }
      return v;
    };
    const vs = [run(1 / 30), run(1 / 60), run(1 / 120), run(1 / 240)];
    const d = vs.map(v => Math.abs(v.camX - vs[3].camX) + Math.abs(v.camY - vs[3].camY) + Math.abs(v.camZ - vs[3].camZ) + Math.abs(v.fov - vs[3].fov));
    ok('drone step-change dt invariant', Math.max(...d) < 1e-9, `max ${Math.max(...d)}`);
    ok('drone responds to step', Math.abs(vs[0].camX - vs[0].camX) === 0 && vs[0].fov > 60 && vs[0].fov <= 75 + 1e-9);
  }
  // banking / pitch signs & bounds
  {
    const v = new DroneView();
    const s = st({ speed: 40, vx: 40, vz: 0 });
    for (let i = 0; i < 120; i++) v.step(1 / 60, s);
    ok('drone banks into strafe', v.bank > 0.02 && v.bank <= D.bankMax + 1e-12, `bank ${v.bank}`);
    const v2 = new DroneView();
    const s2 = st({ speed: 80, vx: 0, vz: -80 });
    for (let i = 0; i < 120; i++) v2.step(1 / 60, s2);
    ok('drone pitches with forward speed', v2.pitch > 0.01 && v2.pitch <= D.pitchMax + 1e-12, `pitch ${v2.pitch}`);
    ok('drone fov range', v2.fov <= D.fovBase + D.fovSpeed + 1e-9 && v2.fov >= D.fovBase, `fov ${v2.fov}`);
  }
  // shot kick pulse decays
  {
    const v = new DroneView();
    const s = st({ speed: 0 });
    for (let i = 0; i < 60; i++) v.step(1 / 60, s);
    v.kickShot(1);
    for (let i = 0; i < 30; i++) v.step(1 / 60, s);
    ok('drone shot kick raises fov', v.fov > D.fovBase + 1, `fov ${v.fov}`);
    for (let i = 0; i < 240; i++) v.step(1 / 60, s);
    ok('drone shot kick decays', Math.abs(v.fov - D.fovBase) < 1e-3 && v.kick === 0, `fov ${v.fov} kick ${v.kick}`);
    v.kickShot(99);
    ok('drone kick clamped', v.kick === D.kickMax);
  }
  // resetView snaps, reducedMotion removes flutter, apply poses the camera
  {
    const v = new DroneView();
    const s = st({ x: 0, y: 10, z: 0 });
    v.step(1 / 60, s);
    v.step(1 / 60, st({ x: 100, y: 40, z: 100, speed: 80 }));
    v.resetView();
    v.step(1 / 60, st({ x: 100, y: 40, z: 100, speed: 80 }));
    ok('drone resetView snaps', v.dist === D.distBase - D.distTuck && Math.abs(v.camX - v.x) < 0.05);
    const vr = new DroneView();
    vr.step(1 / 60, st({ speed: 80, reducedMotion: true }));
    for (let i = 0; i < 60; i++) vr.step(1 / 60, st({ speed: 80, reducedMotion: true }));
    ok('drone reduced motion no flutter', vr.x === vr.camX && vr.y === vr.camY);
    const cam = mkCam();
    cam.fov = 56;
    const va = new DroneView();
    va.step(1 / 60, st({ x: 1, y: 2, z: 3, speed: 80 }));
    for (let i = 0; i < 60; i++) va.step(1 / 60, st({ x: 1, y: 2, z: 3, speed: 80 }));
    va.apply(cam);
    ok('drone apply poses camera', cam.position.x === va.x && cam.position.y === va.y && cam.position.z === va.z
      && Math.abs(cam.fov - va.fov) < 1e-4 && Math.abs(cam.up.length() - 1) < 1e-9
      && Number.isFinite(cam.quaternion.x) && Number.isFinite(cam.quaternion.w), `fov ${cam.fov} vs ${va.fov}`);
  }
  // degenerate inputs + fuzz
  {
    let rnd = 987654321;
    const r = () => (rnd = (rnd * 1664525 + 1013904223) >>> 0) / 4294967296;
    const bad = [NaN, Infinity, -Infinity, undefined, null, 1e9, -1e9];
    const v = new DroneView();
    let good = true, why = '';
    for (let i = 0; i < 3000; i++) {
      const pk = x => r() < 0.08 ? bad[Math.floor(r() * bad.length)] : x;
      const dt = r() < 0.05 ? [0, -1, 0.5, 1][Math.floor(r() * 4)] : r() * 0.05;
      const s = { x: pk(r() * 200 - 100), y: pk(r() * 90), z: pk(r() * 200 - 100), cameraYaw: pk(r() * 20 - 10),
        cameraPitch: pk(r() * 6 - 3), vx: pk(r() * 200 - 100), vz: pk(r() * 200 - 100), speed: pk(r() * 300 - 50),
        maxSpeed: pk(r() * 200), reducedMotion: r() < 0.2 };
      try { v.step(dt, s); } catch (e) { good = false; why = e.message; break; }
      const nums = [v.fov, v.dist, v.kick, v.bank, v.pitch, v.camX, v.camY, v.camZ, v.x, v.y, v.z, v.lookX, v.lookY, v.lookZ, v.upX, v.upZ];
      if (!nums.every(Number.isFinite) || v.fov < D.fovBase - 1e-9 || v.fov > D.fovBase + D.fovSpeed + D.kickFov + 1e-6
        || v.dist < D.distBase - D.distTuck - 1e-9 || v.dist > D.distBase + 1e-9
        || Math.abs(v.bank) > D.bankMax + 1e-9 || Math.abs(v.pitch) > D.pitchMax + 1e-9) {
        good = false; why = `iter ${i} fov=${v.fov} dist=${v.dist} bank=${v.bank}`; break;
      }
    }
    ok('drone fuzz 3000 finite & bounded', good, why);
    const cam = mkCam(); v.apply(cam);
    ok('drone apply after fuzz finite', Number.isFinite(cam.position.x) && Number.isFinite(cam.quaternion.w));
  }
}
done('drone');

// ────────────────────── 13 · gamepad mapping (input.js) ──────────────────────
start('pad');
{
  const pad = o => {
    const axes = Array.from({ length: 8 }, (_, i) => (o.axes && o.axes[i] !== undefined) ? o.axes[i] : 0);
    const buttons = Array.from({ length: 17 }, (_, i) => ({ pressed: !!(o.buttons && o.buttons[i]), value: (o.values && o.values[i]) || 0 }));
    return { mapping: o.mapping || 'standard', axes, buttons };
  };
  ok('neutral pad -> null', gamepadState(pad({})) === null);
  ok('non-standard pad -> null', gamepadState(pad({ mapping: 'xinput', axes: { 0: .9 } })) === null);
  ok('null pad -> null', gamepadState(null) === null && gamepadState({ mapping: 'standard' }) === null);
  const right = gamepadState(pad({ axes: { 0: 0.55 } }));
  const dz55 = ((0.55 - 0.1) / 0.9) ** 1.4;
  ok('stick right -> negative steer', right && Math.abs(right.steer + dz55) < 1e-12, JSON.stringify(right));
  near('steer full range', gamepadState(pad({ axes: { 0: -1 } })).steer, 1, 1e-12);
  ok('deadzone keeps centre quiet', gamepadState(pad({ axes: { 0: 0.05, 1: 0.05 } })) === null);
  const trig = gamepadState(pad({ values: { 7: 0.6, 6: 0.2 } }));
  ok('triggers -> gas/brake', trig && trig.gas === 0.6 && trig.brake === 0.2, JSON.stringify(trig));
  const btn = gamepadState(pad({ buttons: { 0: true, 1: true, 2: true } }));
  ok('buttons -> drift/boost/interact', btn && btn.drift === 1 && btn.boost === 1 && btn.interact === 1, JSON.stringify(btn));
  const shot = gamepadState(pad({ buttons: { 3: true } }));
  ok('shoot button alone is active', shot && shot.drift === 0 && shot.steer === 0);
  const out = {};
  const reused = gamepadState(pad({ axes: { 0: 0.3 } }), out);
  ok('out object reused (no alloc path)', reused === out && typeof out.steer === 'number' && out.gas === 0);
  // menu / photo mappings
  ok('menu mask pause', gamepadMenuMask(pad({ buttons: { 9: true } })) === PAD_INTENT.PAUSE);
  ok('menu mask photo', gamepadMenuMask(pad({ buttons: { 8: true } })) === PAD_INTENT.PHOTO);
  ok('menu mask confirm', gamepadMenuMask(pad({ buttons: { 0: true } })) === PAD_INTENT.CONFIRM);
  ok('menu mask back', gamepadMenuMask(pad({ buttons: { 1: true } })) === PAD_INTENT.BACK);
  ok('menu mask combo', gamepadMenuMask(pad({ buttons: { 9: true, 8: true, 0: true } })) === (PAD_INTENT.PAUSE | PAD_INTENT.PHOTO | PAD_INTENT.CONFIRM));
  ok('menu mask neutral / bad', gamepadMenuMask(pad({})) === 0 && gamepadMenuMask(null) === 0 && gamepadMenuMask({ mapping: 'x' }) === 0);
  ok('menu edges rising only', gamepadMenuEdges(3, 1) === 2 && gamepadMenuEdges(3, 3) === 0 && gamepadMenuEdges(0, 3) === 0);
  const lookOut = [0, 0];
  const look = gamepadLook(pad({ axes: { 2: 0.55, 3: -0.55 } }), 0.003, lookOut);
  ok('photo look reuses out array', look === lookOut && nearValue(lookOut[0], dz55 * 0.003) && nearValue(lookOut[1], -dz55 * 0.003));
  ok('photo look deadzone null', gamepadLook(pad({ axes: { 2: 0.05, 3: 0.05 } })) === null && gamepadLook(null) === null);
  ok('PAD tables intact', PAD_BUTTON.DRIFT === 0 && PAD_BUTTON.BOOST === 1 && PAD_BUTTON.INTERACT === 2 && PAD_BUTTON.SHOOT === 3
    && PAD_BUTTON.PHOTO === 8 && PAD_BUTTON.PAUSE === 9 && PAD_AXIS.LT === 6 && PAD_AXIS.RT === 7);
  function nearValue(a, b) { return Math.abs(a - b) < 1e-12; }
}
done('pad');

// ────────────────────── 14 · per-frame allocation audit ──────────────────────
start('alloc');
{
  // (1) static audit: the hot paths must not create objects, arrays or closures.
  const strip = x => x.replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');
  const upSrc = strip(ChaseCamera.prototype.update.toString());
  const clSrc = strip(ChaseCamera.prototype.clearance.toString());
  const fbSrc = strip(FeelFeedback.prototype.step.toString());
  const dvSrc = strip(DroneView.prototype.step.toString());
  ok('update: no `new`', !/\bnew\s/.test(upSrc));
  ok('clearance: no `new`', !/\bnew\s/.test(clSrc));
  ok('FeelFeedback.step: no `new` / object / array literal', !/\bnew\s/.test(fbSrc) && !/=\s*[\[{]/.test(fbSrc));
  ok('DroneView.step: no `new` / object / array literal', !/\bnew\s/.test(dvSrc) && !/=\s*[\[{]/.test(dvSrc));
  ok('update: no array literal; only the one-time lazy plan literal',
    !/=\s*\[/.test(upSrc) && (upSrc.match(/=\s*\{/g) || []).length <= 1,
    `object literals ${(upSrc.match(/=\s*\{/g) || []).length}`);
  ok('update: plan reuses the same object', (() => {
    const c = mkRig();
    c.update(1 / 60, baseV(), 0, 0);
    const p = c.plan;
    for (let k = 0; k < 10; k++) c.update(1 / 60, baseV(), 0, 0);
    return c.plan === p;
  })());

  // (2) measured GC pressure: a child process with a 1 MB young-generation semi-space
  // prints one `Scavenge` line per ~1 MB allocated. Markers are written with writeSync on
  // fd 1 so they interleave with V8's own trace on the same fd.
  const chaseFsPath = fileURLToPath(new URL('../../src/camera/chase.js', import.meta.url));
  const basePath = fileURLToPath(new URL('../../.ultramath/smy1rl2b7/m6/baseline/chase-head.js', import.meta.url));
  const scav = (modPath, frames = 150000) => {
    const code = [
      "globalThis.innerWidth=1280;globalThis.innerHeight=720;",
      "const fs=await import('node:fs');",
      "const T=await import('three');",
      "const M=await import(" + JSON.stringify(pathToFileURL(modPath).href) + ");",
      "const c=new M.ChaseCamera(new T.PerspectiveCamera(56,16/9,.1,3000));c.setSurface(()=>0);",
      "const v={x:0,y:1.2,z:0,yaw:0,roll:0,lateral:1,wheelAngle:0,groundY:0.7};",
      "for(let i=0;i<20000;i++)c.update(1/60,v,15,0.1);",
      "fs.writeSync(1,'__START__\\n');",
      "for(let i=0;i<" + frames + ";i++)c.update(1/60,v,15,0.1);",
      "fs.writeSync(1,'__END__\\n');",
    ].join('');
    const r = spawnSync(process.execPath, ['--max-semi-space-size=1', '--trace-gc', '--input-type=module', '-e', code], { encoding: 'utf8' });
    const out = r.stdout || '';
    const a = out.indexOf('__START__'), b = out.indexOf('__END__');
    const between = a >= 0 && b > a ? out.slice(a, b) : '';
    return (between.match(/Scavenge/g) || []).length;
  };
  const newGc = scav(chaseFsPath);
  console.log(`  GC scavenges over 150k frames (1 MB semi-space, lower is better): new rig = ${newGc}`);
  ok('GC pressure bounded (new rig)', newGc <= 40, `new=${newGc}`);
  if (fs.existsSync(basePath)) {
    const oldGc = scav(basePath);
    console.log(`  GC scavenges over 150k frames: 1.4.0 rig = ${oldGc} → new/old = ${(newGc / Math.max(1, oldGc)).toFixed(2)}×`);
    ok('new rig allocates no more than the 1.4.0 rig', newGc <= oldGc, `new ${newGc} old ${oldGc}`);
  } else {
    console.log('  (1.4.0 baseline file not present — GC comparison skipped)');
  }
}
done('alloc');

// ────────────────────── 15 · microbenchmark vs 1.4.0 rig ──────────────────────
start('bench');
{
  const bench = (rig, v, frames = 50000) => {
    for (let i = 0; i < 20000; i++) rig.update(1 / 60, v, 15, 0.1);
    const runs = [];
    for (let r = 0; r < 5; r++) {
      const t0 = process.hrtime.bigint();
      for (let i = 0; i < frames; i++) rig.update(1 / 60, v, 15, 0.1);
      const t1 = process.hrtime.bigint();
      runs.push(Number(t1 - t0) / 1e6 / frames * 1000);
    }
    runs.sort((a, b) => a - b);
    return runs[2];
  };
  const vPlain = baseV({ lateral: 1 });
  const vBusy = baseV({ lateral: 6, boost: 1, storm: 1, impact: 2 });
  const newPlain = bench(mkRig(), vPlain);
  const newBusy = bench(mkRig(), vBusy);
  console.log(`  new rig: cruise ${newPlain.toFixed(2)} µs/update · all layers active ${newBusy.toFixed(2)} µs/update`);
  ok('new rig cruise < 25 µs/update', newPlain < 25, `${newPlain.toFixed(2)}`);
  ok('new rig busy < 30 µs/update', newBusy < 30, `${newBusy.toFixed(2)}`);
  // optional 1.4.0 baseline: lives next to the swarm report, skipped if absent
  const basePath = fileURLToPath(new URL('../../.ultramath/smy1rl2b7/m6/baseline/chase-head.js', import.meta.url));
  if (fs.existsSync(basePath)) {
    const { ChaseCamera: OldChase } = await import(pathToFileURL(basePath).href);
    const oldPlain = bench(new OldChase(mkCam()), vPlain);
    console.log(`  1.4.0 rig: ${oldPlain.toFixed(2)} µs/update → new/old = ${(newPlain / oldPlain).toFixed(2)}×`);
    ok('no perf regression vs 1.4.0 (≤ 1.35×)', newPlain <= oldPlain * 1.35, `new ${newPlain.toFixed(2)} old ${oldPlain.toFixed(2)}`);
  } else {
    console.log('  (1.4.0 baseline file not present — benchmark comparison skipped)');
  }
}
done('bench');

// ────────────────────── summary ──────────────────────
console.log(`\n${fails === 0 ? 'FUN_FEEL_PASS' : 'FUN_FEEL_FAIL'} — ${checks.length} checks, ${fails} failed`);
if (fails) console.log(JSON.stringify(checks.filter(c => !c.ok), null, 1));
console.log('JSON ' + JSON.stringify({ suite: 'fun-feel', pass: checks.length - fails, fail: fails, sections: sectionCounts }));
process.exit(fails ? 1 : 0);
