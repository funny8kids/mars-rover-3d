#!/usr/bin/env node
// scripts/probe_contract.mjs — simulate the m15 runtime_probe + m16 qa11 handle contract for
// out/fireworks.js without a browser, and print one JSON verdict.  Exit 0 = all pass.
import * as THREE from 'three';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const mod = await import(pathToFileURL(path.join(HERE, '..', 'out', 'fireworks.js')).href);
const m = mod;
const num = (v) => (typeof v === 'number' && Number.isFinite(v)) ? v : null;
function fakeScene() { return { added: [], add(...o) { this.added.push(...o); }, remove() {}, getObjectByName() { return null; }, traverse() {} }; }
const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.1, 2000); cam.position.set(0, 2, 0); cam.updateMatrixWorld();
const NIGHT = { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
const DAY = { nightF: 0, duskF: 0, dayF: 1, stormF: 0 };
const out = { three: THREE.REVISION, checks: [], ok: true };
const ok = (c, msg, detail) => { out.checks.push({ ok: !!c, msg, detail }); if (!c) out.ok = false; };

// ── m15-style probe ──────────────────────────────────────────────────────────────────────────
const anchors = [];
for (let i = 0; i < 14; i++) anchors.push({ name: 'a' + i, x: 320 * Math.cos(i), y: 60, z: 320 * Math.sin(i), kind: 'pylon' });
for (const [tag, opts] of [['synth', { anchors }], ['empty', {}]]) {
  try {
    const fw = m.createFireworks(fakeScene(), opts);
    const rk = Object.keys(fw).sort();
    if (tag === 'synth') {
      const need = ['group', 'update', 'setShow', 'setPixelRatio', 'resize', 'dispose', 'counts', 'tune'];
      ok(need.every((k) => rk.includes(k)), 'probe: return keys superset', rk);
      ok(fw.group && fw.group.isObject3D, 'probe: group is Object3D');
      ok(fw.group.children.length >= 1, 'probe: group children', fw.group.children.length);
      const c = fw.counts;
      ok(c.draws >= 1 && c.draws <= 2, 'probe: draws 1-2', c.draws);
      ok(c.tris >= 1 && c.tris <= 8000, 'probe: tris 1-8000', c.tris);
      ok(fw.tune && typeof fw.tune === 'object', 'probe: tune object');
      fw.setPixelRatio(1); fw.resize(1280, 720);
      fw.setShow(1, 0.25); fw.setShow(0.5, 0.6);
      fw.update(0.016, 1.0, cam, NIGHT);
      ok(fw.group.visible === true, 'probe: night visible', fw.group.visible);
      fw.update(0.016, 1.1, cam, DAY);
      ok(fw.group.visible === false, 'probe: day hidden', fw.group.visible);
      ok(fw.counts.activeDraws === 0, 'probe: day activeDraws 0', fw.counts.activeDraws);
      fw.update(0.016, 1.2, cam, NIGHT);
      ok(fw.group.visible === true, 'probe: night again visible');
      fw.setShow(0, 0);
      fw.update(0.016, 1.3, cam, NIGHT);
      ok(fw.group.visible === false, 'probe: setShow(0,0) hides');
      // tolerant setShow forms (m15: setShow(program) no-throw)
      let threw = false;
      try { fw.setShow('B'); fw.setShow('C'); fw.setShow(0); fw.setShow(1); fw.setShow('A', 0.25, 1, 0, 5); } catch (e) { threw = true; }
      ok(!threw, 'probe: tolerant setShow forms no-throw');
      fw.dispose();
    } else {
      ok(fw.counts.tris === 6504 && fw.counts.draws === 1, 'probe: empty opts builds same module', { tris: fw.counts.tris });
      fw.dispose();
    }
  } catch (e) { ok(false, `probe: ${tag} ctor threw`, String(e).slice(0, 200)); }
}

// ── qa11-style handle + state snapshot ───────────────────────────────────────────────────────
{
  const fw = m.createFireworks(fakeScene(), { anchors });
  const h = {};
  h.setShow = typeof fw.setShow === 'function'; h.update = typeof fw.update === 'function';
  h.dispose = typeof fw.dispose === 'function'; h.setPixelRatio = typeof fw.setPixelRatio === 'function';
  h.resize = typeof fw.resize === 'function';
  h.hasGroup = !!(fw.group && typeof fw.group === 'object');
  h.counts = fw.counts; h.tune = fw.tune;
  h.state = fw.state; h.program = fw.program; h.programKey = fw.programKey;
  h.uniforms = {};
  for (const U of fw.uniforms) for (const k of Object.keys(U)) if (num(U[k].value) !== null) h.uniforms[k] = +U[k].value.toFixed(5);
  ok(Object.values({ setShow: h.setShow, update: h.update, dispose: h.dispose, setPixelRatio: h.setPixelRatio, resize: h.resize }).every(Boolean),
    'qa11: handle function markers');
  ok(h.hasGroup === true, 'qa11: hasGroup');
  ok(h.uniforms.uShow !== undefined && h.uniforms.uProgram !== undefined && h.uniforms.uNight !== undefined
    && h.uniforms.uLevel !== undefined && h.uniforms.uStorm !== undefined && h.uniforms.uTime !== undefined,
    'qa11: uniform keys uShow/uProgram/uNight/uLevel/uStorm/uTime', Object.keys(h.uniforms).length);
  // show at t=6.0 hub-like (program A)
  fw.setShow(1, 0.25, 0, 0, 6.0);
  fw.update(1 / 30, 10.0, cam, NIGHT);
  ok(fw.group.visible === true && fw.counts.activeDraws === 1, 'qa11: show active marker', { vis: fw.group.visible, ad: fw.counts.activeDraws });
  ok(typeof fw.state.active === 'number' && fw.state.active > 0, 'qa11: state.active (burst score) > 0', fw.state.active);
  ok(fw.state.program === 0 && fw.program === 0 && fw.programKey === 'A', 'qa11: program telemetry A');
  ok(fw.uniforms[0].uShow.value > 0.02, 'qa11: uShow > 0.02');
  ok(fw.counts.activeBursts >= 1 && fw.counts.burstsFired >= 3, 'qa11: t=6 activeBursts/burstsFired', { a: fw.counts.activeBursts, f: fw.counts.burstsFired });
  // program switch snapshot must differ (idle -> B -> C)
  const snap = () => JSON.stringify({ state: { active: fw.state.active, level: fw.state.level, phase: fw.state.phase, program: fw.state.program, t: fw.state.t }, counts: fw.counts, tune: fw.tune, u: h.uniforms });
  fw.setShow(0, 0, 0, 0); fw.update(1 / 30, 11, cam, NIGHT);
  const probeB = () => {
    fw.setShow(1, 0.25, 1, 0, 1.5);
    fw.update(1 / 30, 12, cam, NIGHT);
    return { state: { active: fw.state.active, level: fw.state.level, phase: fw.state.phase, program: fw.state.program, t: fw.state.t }, counts: JSON.parse(JSON.stringify(fw.counts)), tune: JSON.parse(JSON.stringify(fw.tune)), uAll: { uProgram: fw.uniforms[0].uProgram.value, uShow: fw.uniforms[0].uShow.value } };
  };
  const idleSnap = JSON.stringify({ state: { active: fw.state.active, level: fw.state.level, program: fw.state.program }, counts: fw.counts });
  const b = probeB();
  fw.setShow(0, 0, 0, 0); fw.update(1 / 30, 13, cam, NIGHT);
  fw.setShow(1, 0.25, 2, 0, 1.5); fw.update(1 / 30, 14, cam, NIGHT);
  const c = { program: fw.state.program, countsProgram: fw.counts.program, uProgram: fw.uniforms[0].uProgram.value, active: fw.state.active };
  ok(b.state.program === 1 && b.counts.program === 1 && b.uAll.uProgram === 1, 'qa11: program B snapshot', b.state);
  ok(c.program === 2 && c.countsProgram === 2 && c.uProgram === 2 && c.active > 0, 'qa11: program C snapshot', c);
  ok(idleSnap !== JSON.stringify({ state: { active: fw.state.active, level: fw.state.level, program: fw.state.program }, counts: fw.counts }),
    'qa11: program snapshot differs from idle');
  // day-off handle
  fw.setShow(1, 0.25, 0, 0, 6.0);
  fw.update(1 / 30, 15, cam, DAY);
  ok(fw.group.visible === false && fw.counts.activeDraws === 0 && fw.uniforms[0].uShow.value > 0.02 && fw.uniforms[0].uNight.value === 0,
    'qa11: day hidden (groupVisible false, activeDraws 0)');
  fw.dispose();
}
console.log(JSON.stringify(out));
process.exit(out.ok ? 0 : 1);
