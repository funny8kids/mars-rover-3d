#!/usr/bin/env node
// m5 integration probe v11 — night_show v3 driving the REAL Round 11 peer modules
//   m1 environment.js v5   m2 megacity.js v6    m4 fireworks.js     m6 night_audio.js v3
//   m8 sky_holo.js v4      m9 wet_ground.js v3  m11 thunder_lightning.js v3
// (+ m7 sky v5, m10 neon_life v5, src show_beams when present) over 400 s at 60 Hz in the
// main.js frame order:
//   thunder.update → env.update → megacity.update → nightShow.update → neonLife.update →
//   showBeams.update → skyHolo.update → wetGround.update → nightAudio.update → fireworks.update
// Missing R11 peer out/ files fall back to the R10 src/ modules (recorded fallback: true) so the
// harness runs before every peer publishes; the final record must show all 7 required peers
// present from .ultramath/smy3piz6g/mN/out/.
// Writes out/integration_v11.json; exit 0 when every hand-off check passes.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

globalThis.self = globalThis;
globalThis.createImageBitmap = async () => ({ width: 1, height: 1, close() {} });

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..', '..', '..');       // repo root
const SW = path.resolve(HERE, '..', '..');                      // .ultramath/smy3piz6g
const OUT = path.resolve(HERE, '..', 'out');
const STAGE = path.join(HERE, '.stage');
const sha = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex').slice(0, 12);

// ── stage a src/ tree with the R11 peer files copied over it (so relative imports resolve) ────
fs.rmSync(STAGE, { recursive: true, force: true });
const walk = (dir, rel) => {
  const d = rel ? path.join(STAGE, 'src', rel) : path.join(STAGE, 'src');
  fs.mkdirSync(d, { recursive: true });
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const sp = path.join(dir, e.name), dp = path.join(d, e.name);
    if (e.isDirectory()) walk(sp, rel ? path.join(rel, e.name) : e.name);
    else fs.symlinkSync(sp, dp);
  }
};
walk(path.join(ROOT, 'src'), '');
const PEERS = [
  ['m1', 'environment.js', 'world/environment.js', true],
  ['m2', 'megacity.js', 'world/megacity.js', true],
  ['m4', 'fireworks.js', 'fx/fireworks.js', true],
  ['m6', 'night_audio.js', 'audio/night_audio.js', true],
  ['m8', 'sky_holo.js', 'fx/sky_holo.js', true],
  ['m9', 'wet_ground.js', 'fx/wet_ground.js', true],
  ['m11', 'thunder_lightning.js', 'fx/thunder_lightning.js', true],
  ['m7', 'sky.js', 'world/sky.js', false],
  ['m10', 'neon_life.js', 'fx/neon_life.js', false],
];
const peers = {};
for (const [mem, file, rel, required] of PEERS) {
  const p = path.join(SW, mem, 'out', file);
  const target = path.join(STAGE, 'src', rel);
  const srcFallback = path.join(ROOT, 'src', rel);
  if (fs.existsSync(p)) {
    fs.rmSync(target, { force: true });
    fs.copyFileSync(p, target);
    peers[file] = { present: true, member: mem, required, fallback: false, sha: sha(p) };
  } else {
    peers[file] = { present: false, member: mem, required, fallback: true, sha: fs.existsSync(srcFallback) ? sha(srcFallback) : null };
  }
}
{
  const mine = path.join(OUT, 'night_show.js');
  const target = path.join(STAGE, 'src', 'fx', 'night_show.js');
  fs.rmSync(target, { force: true });
  fs.copyFileSync(mine, target);
  peers['night_show.js'] = { present: true, member: 'm5', required: true, fallback: false, sha: sha(mine) };
}
const imp = (rel) => import(pathToFileURL(path.join(STAGE, 'src', rel)).href);

const { createNightShow, NIGHT_SHOW_FIREWORKS, NIGHT_SHOW_TIMING } = await imp('fx/night_show.js');
const mEnv = await imp('world/environment.js').catch(() => null);
const mSky = await imp('world/sky.js').catch(() => null);
const mMega = await imp('world/megacity.js').catch(() => null);
const mHolo = await imp('fx/sky_holo.js').catch(() => null);
const mWet = await imp('fx/wet_ground.js').catch(() => null);
const mThunder = await imp('fx/thunder_lightning.js').catch(() => null);
const mAudio = await imp('audio/night_audio.js').catch(() => null);
const mBeams = await imp('fx/show_beams.js').catch(() => null);
const mLife = await imp('fx/neon_life.js').catch(() => null);
const FW_FILE = path.join(STAGE, 'src', 'fx', 'fireworks.js');
const mFw = fs.existsSync(FW_FILE) ? await imp('fx/fireworks.js').catch((e) => ({ __err: String(e) })) : null;

// director table flat arrays (for exact expectations)
const FW = NIGHT_SHOW_FIREWORKS;
const FW_N = FW.map((F) => F.bursts.length);
const FW_BOFF = [0, FW_N[0], FW_N[0] + FW_N[1]];
const FW_TOTAL = FW_N[0] + FW_N[1] + FW_N[2];
const FW_BURST = new Float64Array(FW_TOTAL);
for (let pi = 0; pi < 3; pi++) for (let i = 0; i < FW_N[pi]; i++) FW_BURST[FW_BOFF[pi] + i] = FW[pi].bursts[i];
const EXP_TOTAL_400 = 2 * FW_N[0] + FW_N[1] + FW_N[2];    // A B C A over 400 s

const WET_TINTS = mWet && mWet.WET_GROUND_SHOW_TINTS ? mWet.WET_GROUND_SHOW_TINTS : null;

// ── world ──────────────────────────────────────────────────────────────────────────────────────
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
camera.position.set(-22, 6, -33.6);
camera.updateMatrixWorld();
camera.updateProjectionMatrix();

function fakeField() {
  return {
    phase: 'calm', amplitude: 0, speed: 0, gustEnv: 1, dustLoad: 0, wx: 1, wz: 0, tick: 0,
    advance: () => 0, local: () => 0, eta: () => -1, force() {}, pin() { return { state: {} }; },
  };
}
const rendererStub = { setClearColor() {} };
const sky = mSky ? mSky.createSky(scene) : {
  mat: { uniforms: { uShow: { value: 0 }, uFlash: { value: 0 }, uGlowW: { value: 1 } } },
  setSun() {}, envScene: new THREE.Scene(),
};
const field = fakeField();
const env = mEnv ? new mEnv.Environment(scene, sky, { shadow: 1024, envUpdateHz: 2 }, field) : null;
if (env) {
  env.cycleOn = false;
  env.dayT = 0.0;              // midnight → nightF = 1, duskF = 0, dayF = 0
  env.envTimer = 1e9;          // never run PMREM/CubeCamera in Node (no WebGL)
}

// megacity with the real GLBs from public/assets (+ m12 festival kit when present)
const ASSET_DIRS = [path.join(ROOT, 'public', 'assets'), path.join(SW, 'm12', 'out')];
let megacity = null;
if (mMega) {
  const loader = new GLTFLoader();
  const cache = new Map();
  const loadOne = async (file) => {
    const buf = fs.readFileSync(file);
    const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const gltf = await loader.parseAsync(ab, '');
    const root = gltf.scenes[0];
    root.updateMatrixWorld(true);
    return root;
  };
  const load = async (name) => {
    if (!cache.has(name)) {
      let file = null;
      for (const d of ASSET_DIRS) { const f = path.join(d, name + '.glb'); if (fs.existsSync(f)) { file = f; break; } }
      cache.set(name, file ? loadOne(file) : Promise.reject(new Error('missing ' + name)));
    }
    return cache.get(name);
  };
  try { megacity = await mMega.createMegacity(scene, { loader: load, quality: 'std' }); }
  catch (e) { megacity = { __err: String((e && e.stack) || e).slice(0, 400) }; }
}
const skyHolo = mHolo ? mHolo.createSkyHolo(scene, { pixelRatio: 1, height: 720 }) : null;
const wet = mWet ? mWet.createWetGround(scene, { pixelRatio: 1 }) : null;
const wetRec = { setBurstCalls: 0, lastBurst: null };
if (wet && typeof wet.setBurst === 'function') {
  const orig = wet.setBurst;
  wet.setBurst = function (en, x, z, tint) {
    wetRec.setBurstCalls++;
    wetRec.lastBurst = [en, typeof x === 'number' ? x : null, typeof z === 'number' ? z : null, tint];
    return orig.call(wet, en, x, z, tint);
  };
}
const thunder = mThunder ? mThunder.createThunder(scene, { pixelRatio: 1, sky, env }) : null;
const audioRaw = mAudio ? mAudio.createNightAudio({ getFlash: () => (env ? env.flash || 0 : 0), isMuted: () => false, getContext: () => null }) : null;
const cueLog = [];
const audio = audioRaw ? {
  showCuePre: audioRaw.showCuePre, showCueKinds: audioRaw.showCueKinds, showCueBurst: audioRaw.showCueBurst,
  showCue(kind, program, strength, pan, delay) {
    cueLog.push([kind, program, strength]);
    try { return audioRaw.showCue(kind, program, strength, pan, delay); } catch (e) { return false; }
  },
} : { showCue(kind, program, strength) { cueLog.push([kind, program, strength]); return false; } };

// fireworks (m4): recording proxy over the real handle
let fwReal = null, fwErr = null;
const fwRec = { show: [], launches: [], bursts: [] };
if (mFw && typeof mFw.createFireworks === 'function') {
  try {
    const anchors = megacity && Array.isArray(megacity.anchors) ? megacity.anchors : [];
    fwReal = mFw.createFireworks(scene, { pixelRatio: 1, anchors });
  } catch (e) { fwErr = String((e && e.stack) || e).slice(0, 400); }
}
const fireworks = fwReal ? new Proxy(fwReal, {
  get(t, p) {
    if (p === 'setShow') return (level, phase, program, pre, showT) => { fwRec.show.push([level, phase, program, pre, showT]); return t.setShow(level, phase, program, pre, showT); };
    if (p === 'launch') return typeof t.launch === 'function' ? (slot, program, power) => { fwRec.launches.push([slot, program, power]); return t.launch(slot, program, power); } : undefined;
    if (p === 'burst') return typeof t.burst === 'function' ? (slot, program, power) => { fwRec.bursts.push([slot, program, power]); return t.burst(slot, program, power); } : undefined;
    const v = t[p];
    return typeof v === 'function' ? v.bind(t) : v;
  },
}) : null;

// neon materials baseline (right before the director is created, as the director does)
const mgMats = megacity && Array.isArray(megacity.materials) ? megacity.materials : [];
const neonBase = new Map();
for (const m of mgMats) {
  if (m && typeof m.name === 'string' && /^neon_(cyan|magenta|amber|white|red)/.test(m.name)) neonBase.set(m, m.emissiveIntensity);
}

const neonLife = mLife && megacity ? (() => {
  try {
    return mLife.createNeonLife(scene, {
      env, density: 0.55, quality: 'std', pixelRatio: 1,
      billboards: mgMats.filter((m) => m && m.name === 'mega_ads'),
      instances: megacity.instances || [],
    });
  } catch (e) { return null; }
})() : null;
const showBeams = mBeams && megacity ? (() => { try { return mBeams.createShowBeams(scene, { megacity, pixelRatio: 1 }); } catch (e) { return null; } })() : null;

const show = createNightShow({ megacity, sky, skyHolo, neonLife, showBeams, wetGround: wet, audio, env, fireworks });

// ── 400 s @ 60 Hz in main.js order ────────────────────────────────────────────────────────────
const DT = 1 / 60;
const END = 400;
const s = {
  frames: 0, badState: 0, badSky: 0, badHolo: 0, badHoloPh: 0, badHoloProg: 0, badWet: 0, badWetPh: 0, badWetProg: 0,
  badBeams: 0, badBeamsPh: 0, badLife: 0, badLifeProg: 0, fwCalls: 0, fwLiveErr: 0, fwPreErr: 0, fwFiveErr: 0,
  shows: 0, showFrames: 0, peakLevel: 0, envStateKeys: null, envStateChanged: 0,
  holoProgMask: 0, holoPhMask: 0, wetProgMask: 0, lifeProgMask: 0,
  badThunder: 0, thunderFlashMax: 0, wetBurstMax: 0, wetShowErr: 0,
  fwGroupVisibleNight: 0, fwGroupVisibleNightFrames: 0, fwUpdateErr: 0,
  fwShowErr: 0, fwShowTErr: 0, fwFiredErr: 0, fwProgErr: 0, fwBurstTrackErr: 0,
};
if (env) s.envStateKeys = Object.keys(env.state).sort().join(',');
let wasActive = false;
for (let f = 0; f <= Math.round(END * 60); f++) {
  const t = f * DT;
  const st = env ? env.state : { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
  try { if (thunder) thunder.update(DT, t, camera, st); } catch (e) { s.badThunder++; }
  try { if (env) env.update(DT, camera.position, t, rendererStub, null); } catch (e) { s.badState++; }
  try { if (megacity && typeof megacity.update === 'function') megacity.update(DT, t, camera, st); } catch (e) { /* recorded elsewhere */ }
  show.update(DT, t, st);
  try { if (neonLife) neonLife.update(DT, t, camera, st); } catch (e) { /* optional */ }
  try { if (showBeams) showBeams.update(DT, t, camera, st); } catch (e) { /* optional */ }
  try { if (skyHolo) skyHolo.update(DT, t, camera, st); } catch (e) { /* optional */ }
  try { if (wet) wet.update(DT, t, camera, st); } catch (e) { /* optional */ }
  try { if (audioRaw) audioRaw.update(DT, t, st); } catch (e) { /* optional */ }
  if (fwReal) { try { fwReal.update(DT, t, camera, st); } catch (e) { s.fwUpdateErr++; } }
  s.frames++;
  const state = show.state;
  const lvl = state.level;
  const ph = state.phase >= 0 ? state.phase * 0.25 : 0;
  if (!Number.isFinite(lvl) || !Number.isFinite(state.program) || !Number.isFinite(state.pre) || !Number.isFinite(state.t)) s.badState++;
  if (state.active) { s.showFrames++; if (lvl > s.peakLevel) s.peakLevel = lvl; }
  if (state.active && !wasActive) s.shows++;
  wasActive = state.active;
  if (sky && sky.mat && sky.mat.uniforms && sky.mat.uniforms.uShow) {
    if (sky.mat.uniforms.uShow.value !== lvl) s.badSky++;
  }
  if (skyHolo) {
    const mats = skyHolo.materials || [];
    let ok = true, okPh = true, okPr = true;
    for (const m of mats) {
      const u = m && m.uniforms ? m.uniforms : null;
      if (!u) continue;
      if (u.uShow && u.uShow.value !== lvl) ok = false;
      if (u.uShowPh && u.uShowPh.value !== (state.active ? ph : 0)) okPh = false;
      if (state.active && lvl > 0) {
        if (u.uShowProg && u.uShowProg.value !== state.program) okPr = false;
        if (u.uShowProg) s.holoProgMask |= 1 << u.uShowProg.value;
        if (u.uShowPh) s.holoPhMask |= 1 << Math.round(u.uShowPh.value * 4);
      }
    }
    if (!ok) s.badHolo++;
    if (!okPh) s.badHoloPh++;
    if (!okPr) s.badHoloProg++;
  }
  if (wet) {
    const c = wet.counts;
    if (Math.abs(c.show - lvl) > 1e-9) s.badWet++;
    if (Math.abs(c.showPhase - (state.active ? ph : 0)) > 1e-9) s.badWetPh++;
    if (wet.uniforms && wet.uniforms.uShow && Math.abs(wet.uniforms.uShow.value - lvl) > 1e-9) s.wetShowErr++;
    if (WET_TINTS && wet.uniforms && wet.uniforms.uShowTint && state.active && lvl > 0) {
      const tt = WET_TINTS[state.program];
      const col = wet.uniforms.uShowTint.value;
      if (Math.abs(col.r - tt[0]) > 1e-9 || Math.abs(col.g - tt[1]) > 1e-9 || Math.abs(col.b - tt[2]) > 1e-9) s.badWetProg++;
      s.wetProgMask |= 1 << state.program;
    }
    if (typeof c.burst === 'number' && c.burst > s.wetBurstMax) s.wetBurstMax = c.burst;
  }
  if (showBeams) {
    const c = showBeams.counts;
    if (c.show !== lvl) s.badBeams++;
    if (c.showPhase !== (state.active ? ph : 0)) s.badBeamsPh++;
  }
  if (neonLife && typeof neonLife.show === 'function') {
    const ls = neonLife.show();
    if (ls.level !== lvl) s.badLife++;
    if (ls.program !== state.program) s.badLifeProg++;
    if (state.active && lvl > 0) s.lifeProgMask |= 1 << ls.program;
  }
  if (fireworks) {
    if (fwRec.show.length !== s.fwCalls) s.fwCalls = fwRec.show.length;
    if (state.active) {
      const last = fwRec.show[fwRec.show.length - 1];
      if (!last || last[0] !== lvl || last[1] !== ph || last[2] !== state.program || last[3] !== 0) s.fwLiveErr++;
      if (!last || last[4] !== state.t) s.fwFiveErr++;
    } else if (state.pre > 0) {
      const last = fwRec.show[fwRec.show.length - 1];
      const want = 1 - state.pre / 3;
      if (!last || last[0] !== 0 || last[1] !== 0 || last[2] !== state.program || Math.abs(last[3] - want) > 1e-9) s.fwPreErr++;
    }
    if (fwReal && fwReal.group && fwReal.group.visible) { s.fwGroupVisibleNight++; if (state.active) s.fwGroupVisibleNightFrames++; }
    if (fwReal && fwReal.counts && fwReal.uniforms) {
      const c = fwReal.counts;
      if (Math.abs(c.show - lvl) > 1e-12) s.fwShowErr++;
      if (state.active && lvl > 0.004) {
        if (c.showT !== state.t) s.fwShowTErr++;
        if (c.program !== state.program) s.fwProgErr++;
        if (fwReal.uniforms.uShow && fwReal.uniforms.uShow.value !== lvl) s.fwShowErr++;
        if (fwReal.uniforms.uShowT && fwReal.uniforms.uShowT.value !== state.t) s.fwShowTErr++;
        if (fwReal.uniforms.uProgram && fwReal.uniforms.uProgram.value !== state.program) s.fwProgErr++;
        // m4 burstsFired (per show, from showT) === count of timetable bursts ≤ state.t
        let expFired = 0;
        const bo = FW_BOFF[state.program];
        for (let i = 0; i < FW_N[state.program]; i++) if (state.t >= FW_BURST[bo + i]) expFired++;
        if (c.burstsFired !== expFired) s.fwFiredErr++;
      }
    }
  }
  if (thunder) {
    const fl = thunder.flash;
    if (!Number.isFinite(fl) || fl < 0 || fl > 1) s.badThunder++;
    if (fl > s.thunderFlashMax) s.thunderFlashMax = fl;
  }
}
if (env && Object.keys(env.state).sort().join(',') !== s.envStateKeys) s.envStateChanged++;
let neonRestoreBad = 0;
for (const m of mgMats) if (neonBase.has(m) && m.emissiveIntensity !== neonBase.get(m)) neonRestoreBad++;
const wetBurstCallsNight = wetRec.setBurstCalls;

// ── day run: 10 s at noon — no show may start, no firework setShow, fireworks hidden ───────────
const dayStart = { cues: cueLog.length, fw: fwRec.show.length };
let dayShows = 0, dayFwCalls = 0, dayFwVisible = 0, dayFwActive = 0;
if (env) { env.dayT = 0.5; env.envTimer = 1e9; }
for (let f = 0; f <= 10 * 60; f++) {
  const t = END + 1 + f * DT;
  const st = env ? env.state : { nightF: 0, duskF: 0, dayF: 1, stormF: 0 };
  if (env) env.update(DT, camera.position, t, rendererStub, null);
  show.update(DT, t, st);
  if (fwReal) { try { fwReal.update(DT, t, camera, st); } catch (e) { /* ignore */ } }
  const state = show.state;
  if (state.active) dayShows++;
  if (fwRec.show.length > dayStart.fw) dayFwCalls++;
  if (fwReal && fwReal.group && fwReal.group.visible) dayFwVisible++;
  if (fwReal && fwReal.counts && (fwReal.counts.activeBursts > 0 || fwReal.counts.framesVisible > 6700 + 1)) dayFwActive++;
}

// ── assertions ────────────────────────────────────────────────────────────────────────────────
const cueKinds = cueLog.map((c) => c[0]);
const countKind = (k) => cueKinds.filter((x) => x === k).length;
const baseCues = cueLog.filter((c) => c[0] !== 'firework' && c[0] !== 'burst').map((c) => c[0] + ':' + c[1]).join(',');
const fwCues = cueLog.filter((c) => c[0] === 'firework');
const burstCues = cueLog.filter((c) => c[0] === 'burst');
const lastFwShow = fwRec.show.length ? fwRec.show[fwRec.show.length - 1] : null;
const finalState = show.state;
let schedMatch = null, schedErr = 0;
if (mFw && mFw.FIREWORKS_SCHEDULE && Array.isArray(mFw.FIREWORKS_PROGRAMS)) {
  schedMatch = true;
  for (let pi = 0; pi < 3; pi++) {
    const id = ['A', 'B', 'C'][pi];
    const S = mFw.FIREWORKS_SCHEDULE[id];
    const P = mFw.FIREWORKS_PROGRAMS[pi];
    if (!S || !P || !Array.isArray(P.bursts) || S.length !== FW_N[pi]) { schedMatch = false; schedErr++; continue; }
    for (let i = 0; i < FW_N[pi]; i++) {
      if (Math.abs(S[i] - FW[pi].bursts[i]) > 1e-9) { schedMatch = false; schedErr++; }
      if (P.bursts[i] && Math.abs(P.bursts[i].s - FW[pi].power[i]) > 1e-12) { schedMatch = false; schedErr++; }
    }
  }
}
const checks = {
  requiredPeersPresent: PEERS.filter((p) => p[3]).every(([, file]) => peers[file].present),
  megacityReal: !!(megacity && !megacity.__err && megacity.materials && megacity.materials.length > 0
    && megacity.materialGroups && megacity.stats && megacity.stats.draws > 0),
  env15KeysIntact: !!env && s.envStateChanged === 0 && s.envStateKeys.split(',').length === 15,
  skyTracksLevel: s.badSky === 0,
  holoTracksShow: s.badHolo === 0 && s.badHoloPh === 0 && s.badHoloProg === 0
    && s.holoPhMask === 0b1111 && (s.holoProgMask & 0b111) === 0b111,
  wetTracksShow: s.badWet === 0 && s.badWetPh === 0 && s.badWetProg === 0 && s.wetShowErr === 0
    && (s.wetProgMask & 0b111) === 0b111,
  wetBurstHook: !!wet && typeof wet.setBurst === 'function' && wetBurstCallsNight === EXP_TOTAL_400
    && s.wetBurstMax > 0.5 && Math.abs(wet.counts.burst) < 1e-12,
  beamsTrackShow: !showBeams || (s.badBeams === 0 && s.badBeamsPh === 0),
  lifeTracksShow: !neonLife || (s.badLife === 0 && s.badLifeProg === 0 && (s.lifeProgMask & 0b111) === 0b111),
  fourShowsRotation: s.shows === 4 && show.counts.scheduled === 4 && show.counts.completed === 4
    && show.counts.programA === 2 && show.counts.programB === 1 && show.counts.programC === 1
    && s.peakLevel >= 0.999,
  cuesR10Untouched: baseCues === 'pre:0,start:0,peak:0,end:0,pre:1,start:1,peak:1,end:1,pre:2,start:2,peak:2,end:2,pre:0,start:0,peak:0,end:0',
  cuesFireworks: countKind('firework') === EXP_TOTAL_400 && countKind('burst') === EXP_TOTAL_400 && EXP_TOTAL_400 === 2 * FW_N[0] + FW_N[1] + FW_N[2]
    && fwCues.every((c) => c[1] >= 0 && c[1] <= 2) && burstCues.every((c) => c[1] >= 0 && c[1] <= 2)
    && show.counts.fwLaunches === EXP_TOTAL_400 && show.counts.fwBursts === EXP_TOTAL_400
    && show.counts.cuesFirework === EXP_TOTAL_400 && show.counts.cuesBurst === EXP_TOTAL_400
    && cueLog.length === 16 + 2 * EXP_TOTAL_400,
  timetableMatchesM4: schedMatch === true && schedErr === 0,
  fireworksReal: !!fireworks && !fwErr && mFw && typeof mFw.createFireworks === 'function',
  fireworksFedExact: !!fireworks && s.fwLiveErr === 0 && s.fwPreErr === 0 && s.fwFiveErr === 0
    && s.fwUpdateErr === 0 && fwRec.show.length > 5000 && JSON.stringify(lastFwShow.slice(0, 4)) === '[0,0,0,0]',
  fireworksClockSync: !!fwReal && s.fwShowErr === 0 && s.fwShowTErr === 0 && s.fwProgErr === 0 && s.fwFiredErr === 0,
  fireworksBudget: !!fwReal && fwReal.counts.draws >= 1 && fwReal.counts.draws <= 2
    && fwReal.counts.tris >= 3000 && fwReal.counts.tris <= 8000 && fwReal.counts.maxTris === fwReal.counts.tris,
  fireworksDayHidden: dayShows === 0 && dayFwCalls === 0 && dayFwVisible === 0 && dayFwActive === 0,
  audioReal: !!audioRaw && audioRaw.showCueBurst === true && Array.isArray(audioRaw.showCueKinds)
    && audioRaw.showCueKinds.includes('burst') && audioRaw.showCueKinds.includes('firework'),
  thunderOk: !thunder || s.badThunder === 0,
  baselineRestored: neonRestoreBad === 0 && finalState.active === false && finalState.level === 0
    && (skyHolo ? (skyHolo.materials || []).every((m) => !m.uniforms || !m.uniforms.uShow || m.uniforms.uShow.value === 0) : true)
    && (!wet || Math.abs(wet.counts.show) < 1e-12)
    && (!showBeams || showBeams.counts.show === 0)
    && (!sky || !sky.mat || !sky.mat.uniforms.uShow || sky.mat.uniforms.uShow.value === 0)
    && (!fwReal || Math.abs(fwReal.counts.show) < 1e-12),
  envMirrorZeroAtEnd: !env || (env.show === 0 && env.pre === 0 && env.showPhase === 0),
};

const out = {
  ok: Object.values(checks).every(Boolean),
  endSeconds: END,
  peers,
  fireworksModule: mFw ? { present: true, err: fwErr, keys: fwReal ? Object.keys(fwReal).sort() : null } : { present: false },
  wetBurstHook: !wet ? null : { hasSetBurst: typeof wet.setBurst === 'function', calls: wetBurstCallsNight,
    lastBurst: wetRec.lastBurst, maxBurst: +s.wetBurstMax.toFixed(4) },
  checks,
  measured: {
    frames: s.frames, showFrames: s.showFrames, shows: s.shows,
    peakLevel: +s.peakLevel.toFixed(6), holoProgMask: s.holoProgMask, holoPhMask: s.holoPhMask,
    wetProgMask: s.wetProgMask, lifeProgMask: s.lifeProgMask,
    fwCalls: fwRec.show.length, fwHooks: { launches: fwRec.launches.length, bursts: fwRec.bursts.length },
    fwLiveErr: s.fwLiveErr, fwPreErr: s.fwPreErr, fwFiveErr: s.fwFiveErr, fwUpdateErr: s.fwUpdateErr,
    fwShowErr: s.fwShowErr, fwShowTErr: s.fwShowTErr, fwProgErr: s.fwProgErr, fwFiredErr: s.fwFiredErr,
    fwGroupVisibleNight: s.fwGroupVisibleNight, fwGroupVisibleNightFrames: s.fwGroupVisibleNightFrames,
    fwCountsAfter: fwReal ? fwReal.counts : null,
    day: { shows: dayShows, fwCalls: dayFwCalls, fwVisibleFrames: dayFwVisible, fwActiveFrames: dayFwActive },
    cues: { total: cueLog.length, firework: countKind('firework'), burst: countKind('burst'),
      pre: countKind('pre'), start: countKind('start'), peak: countKind('peak'), end: countKind('end') },
    counts: show.counts,
    wetBurstMax: +s.wetBurstMax.toFixed(4),
    thunderFlashMax: +s.thunderFlashMax.toFixed(4),
    megacity: megacity && megacity.stats ? { draws: megacity.stats.draws, tris: megacity.stats.tris,
      instances: (megacity.instances || []).length, missing: megacity.missing,
      firstError: megacity.assets && megacity.assets.mega_spire ? megacity.assets.mega_spire.error : null,
      festival: megacity.stats.festival || null } : (megacity && megacity.__err ? { err: megacity.__err } : null),
    final: {
      state: finalState, skyShow: sky && sky.mat && sky.mat.uniforms.uShow ? sky.mat.uniforms.uShow.value : null,
      wetShow: wet ? wet.counts.show : null, envShow: env ? env.show : null, envProgram: env ? env.program : null,
      lastFwShow, audioCounts: audioRaw ? audioRaw.counts : null,
    },
  },
};
fs.writeFileSync(path.join(OUT, 'integration_v11.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok: out.ok,
  peers: Object.fromEntries(Object.entries(peers).map(([k, v]) => [k, v.present ? (v.member + ':' + v.sha) : ('fallback:' + v.member)])),
  fails: Object.entries(checks).filter(([, v]) => !v).map(([k]) => k),
  checks,
  measured: { frames: out.measured.frames, shows: out.measured.shows, peakLevel: out.measured.peakLevel,
    fwCalls: out.measured.fwCalls, cues: out.measured.cues, wetBurstMax: out.measured.wetBurstMax,
    holoProgMask: out.measured.holoProgMask, wetProgMask: out.measured.wetProgMask,
    megacity: out.measured.megacity, fwShowTErr: out.measured.fwShowTErr, fwFiredErr: out.measured.fwFiredErr } }, null, 1));
try { if (show) show.dispose(); } catch (e) { /* ignore */ }
for (const h of [skyHolo, wet, thunder, audioRaw, showBeams, neonLife, fwReal, megacity]) { try { h && h.dispose && h.dispose(); } catch (e) { /* ignore */ } }
fs.rmSync(STAGE, { recursive: true, force: true });
process.exit(out.ok ? 0 : 1);
