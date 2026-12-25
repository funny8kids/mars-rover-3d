#!/usr/bin/env node
// runtime_probe.mjs — headless (Node, no WebGL) runtime contract probe for the Round 9 JS
// deliverables. Prints one deterministic JSON object on stdout; exits 0 unless the arguments are
// unusable. Each probe is wrapped in try/catch so a single unavailable factory does not hide the
// export surface of the others. Used by verify_round9.py and atmos_scorecard.py.
import * as THREE from 'three';
import crypto from 'node:crypto';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const files = process.argv.slice(2);
const out = { three: THREE.REVISION, files: {}, ok: true };
const num = (v, n = 4) => (typeof v === 'number' && Number.isFinite(v) ? +v.toFixed(n) : v);

function fakeScene() {
  return {
    added: [],
    add(...o) { this.added.push(...o); },
    remove() {},
    getObjectByName() { return null; },
    traverse() {},
  };
}
function fakeField() {
  return {
    phase: 'calm', amplitude: 0, speed: 0, gustEnv: 1, dustLoad: 0, wx: 1, wz: 0, tick: 0,
    advance: () => 0, local: () => 0, eta: () => -1, force() {}, pin() { return { state: {} }; },
  };
}
function fakeSky() {
  return {
    mat: { uniforms: { uFlash: { value: 0 } } },
    setSun() {}, envScene: new THREE.Scene(),
  };
}
function probeCamera() {
  const c = new THREE.PerspectiveCamera(60, 16 / 9, 0.1, 2000);
  c.position.set(0, 2, 0);
  c.updateMatrixWorld();
  return c;
}
const STATE_NIGHT = { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
const modOf = {};
async function getMod(f) {
  if (!modOf[f]) modOf[f] = await import(pathToFileURL(path.resolve(f)).href);
  return modOf[f];
}

for (const f of files) {
  const base = path.basename(f);
  const rec = { file: f, base, ok: false };
  out.files[f] = rec;
  let m;
  try {
    m = await getMod(f);
    rec.keys = Object.keys(m).sort();
    rec.ok = true;
  } catch (e) {
    rec.error = String((e && e.stack) || e).slice(0, 400);
    out.ok = false;
    continue;
  }
  try {
    if (base === 'sky.js') {
      const sky = m.createSky(fakeScene());
      const u = sky.mat && sky.mat.uniforms ? sky.mat.uniforms : {};
      rec.uniformKeys = Object.keys(u).sort();
      rec.uniforms = {
        uGlowW: num(u.uGlowW && u.uGlowW.value),
        uShow: num(u.uShow && u.uShow.value),
        uFlash: num(u.uFlash && u.uFlash.value),
      };
      rec.hasSetSun = typeof sky.setSun === 'function';
      rec.hasEnvScene = !!sky.envScene;
    } else if (base === 'environment.js') {
      const skyFile = files.find((x) => path.basename(x) === 'sky.js');
      let sky = fakeSky();
      if (skyFile) {
        try { sky = (await getMod(skyFile)).createSky(fakeScene()); } catch (e) { /* stub */ }
      }
      const env = new m.Environment(fakeScene(), sky, { shadow: 1024, envUpdateHz: 2 }, fakeField());
      rec.tune = env.tune ? Object.fromEntries(Object.entries(env.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.flash = num(env.flash);
      rec.stateKeys = env.state ? Object.keys(env.state).sort() : [];
      rec.hasUpdate = typeof env.update === 'function';
      rec.hasToggleWeather = typeof env.toggleWeather === 'function';
      rec.weather = env.weather;
    } else if (base === 'post.js') {
      rec.curves = {};
      for (const fn of ['cyberAnamorphicStrength', 'cyberAnaThreshold', 'cyberStarburstAmount', 'cyberChromaticAmount', 'cyberToneWeight', 'cyberScanAmount']) {
        if (typeof m[fn] === 'function') {
          try { rec.curves[fn] = num(fn === 'cyberChromaticAmount' ? m[fn](1) : m[fn](1, 0)); }
          catch (e) { rec.curves[fn] = 'ERR ' + String(e).slice(0, 80); }
        }
      }
      rec.starStep = num(m.STARBURST_STEP);
    } else if (base === 'megacity.js') {
      rec.assets = Array.isArray(m.MEGACITY_ASSETS) ? m.MEGACITY_ASSETS.slice() : null;
      rec.hasShowArraysAsset = !!(rec.assets && rec.assets.includes('mega_show_arrays'));
      if (typeof m.computeRound8Layout === 'function' && m.DEFAULT_PLAN) {
        const lay = m.computeRound8Layout(m.DEFAULT_PLAN);
        const core = {};
        for (const k of ['monuments', 'rimwall', 'rimwallDropped', 'skyring', 'megablocks', 'megablocksSkipped', 'flagship', 'droppedSkyline', 'occupancy']) {
          core[k] = lay[k];
        }
        rec.layoutHash = crypto.createHash('sha256').update(JSON.stringify(core)).digest('hex');
        rec.layoutLens = {
          rimwall: lay.rimwall ? lay.rimwall.length : null,
          rimwallDropped: lay.rimwallDropped ? lay.rimwallDropped.length : null,
          skyring: lay.skyring ? lay.skyring.length : null,
          megablocks: lay.megablocks ? lay.megablocks.length : null,
          megablocksSkipped: lay.megablocksSkipped ? lay.megablocksSkipped.length : null,
          flagship: lay.flagship ? lay.flagship.length : null,
          droppedSkyline: lay.droppedSkyline ? lay.droppedSkyline.length : null,
          occupancy: lay.occupancy ? lay.occupancy.length : null,
          monuments: lay.monuments ? Object.keys(lay.monuments).length : null,
        };
        rec.layoutExtraKeys = Object.keys(lay).filter((k) => !(k in core) && k !== 'log');
      }
      if (typeof m.DEFAULT_PLAN === 'object') {
        rec.planHash = crypto.createHash('sha256').update(JSON.stringify(m.DEFAULT_PLAN)).digest('hex');
      }
      if (typeof m.computeShowMounts === 'function' && m.DEFAULT_PLAN) {
        try {
          const lay2 = m.computeRound8Layout(m.DEFAULT_PLAN);
          const mounts = m.computeShowMounts(m.DEFAULT_PLAN, lay2);
          rec.showMountCount = mounts.length;
          const byNode = {};
          for (const x of mounts) { const k = x.node || '?'; byNode[k] = (byNode[k] || 0) + 1; }
          rec.showMountByNode = byNode;
          rec.showMountHosts = [...new Set(mounts.map((x) => x.host))].sort();
          rec.showMountScales = [Math.min(...mounts.map((x) => x.scale)), Math.max(...mounts.map((x) => x.scale))];
        } catch (e) { rec.showMountError = String(e).slice(0, 200); }
      }
      if (Array.isArray(m.SHOW_MOUNT_TABLE)) rec.showMountTableRows = m.SHOW_MOUNT_TABLE.length;
      if (m.HOST_ANCHORS) rec.hostAnchorHosts = Object.keys(m.HOST_ANCHORS);
      if (m.SHOW_ANCHORS) rec.showAnchorNodes = Object.keys(m.SHOW_ANCHORS);
      if (Array.isArray(m.SHOW_NODE_NAMES)) rec.showNodeNames = m.SHOW_NODE_NAMES.slice();
    } else if (base === 'neon_weather.js') {
      const nw = m.createNeonWeather(fakeScene(), { pixelRatio: 1 });
      rec.returnKeys = Object.keys(nw).sort();
      rec.byQuality = {};
      for (const q of ['std', 'hi', 'ultra']) {
        try {
          if (typeof nw.setQuality === 'function') nw.setQuality(q);
          const c = nw.counts || {};
          rec.byQuality[q] = {
            density: num(c.density), rainDrops: c.rainDrops, splashes: c.splashes,
            draws: c.draws, activeDraws: c.activeDraws, tris: c.tris, maxDraws: c.maxDraws, maxTris: c.maxTris,
          };
        } catch (e) { rec.byQuality[q] = 'ERR ' + String(e).slice(0, 100); }
      }
      rec.countsKeys = nw.counts ? Object.keys(nw.counts).sort() : [];
      try { if (typeof nw.update === 'function') nw.update(0.016, 1.0, probeCamera(), STATE_NIGHT); } catch (e) { rec.updateError = String(e).slice(0, 160); }
      try { if (typeof nw.dispose === 'function') nw.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'wet_ground.js') {
      const wg = m.createWetGround(fakeScene(), { groundAt: null });
      rec.returnKeys = Object.keys(wg).sort();
      rec.tune = wg.tune ? Object.fromEntries(Object.entries(wg.tune).map(([k, v]) => [k, num(v)])) : null;
      const cam = probeCamera();
      if (typeof wg.setPixelRatio === 'function') wg.setPixelRatio(1);
      if (typeof wg.resize === 'function') wg.resize(1280, 720);
      for (let i = 0; i < 3; i++) if (typeof wg.update === 'function') wg.update(0.016, 1.0 + i * 0.016, cam, STATE_NIGHT);
      rec.counts = wg.counts ? JSON.parse(JSON.stringify(wg.counts)) : null;
      try { if (typeof wg.dispose === 'function') wg.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'thunder_lightning.js') {
      const th = m.createThunder(fakeScene(), {});
      rec.returnKeys = Object.keys(th).sort();
      rec.counts = th.counts ? JSON.parse(JSON.stringify(th.counts)) : null;
      rec.flash0 = num(th.flash);
      const cam = probeCamera();
      if (typeof th.update === 'function') {
        for (let i = 0; i < 5; i++) th.update(0.016, i * 0.016, cam, STATE_NIGHT);
      }
      rec.flash5 = num(th.flash);
      try { if (typeof th.dispose === 'function') th.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'night_audio.js') {
      const au = m.createNightAudio({});
      rec.returnKeys = Object.keys(au).sort();
      rec.counts = au.counts ? JSON.parse(JSON.stringify(au.counts)) : null;
      let noopOk = true;
      try {
        if (au.setEnabled) au.setEnabled(true);
        if (au.setVolume) au.setVolume(0.5);
        if (au.update) au.update(0.016, 0.0, STATE_NIGHT);
        if (au.thunder) au.thunder(1);
        if (au.showCue) { au.showCue('start'); au.showCue('peak'); au.showCue('end'); }
        if (au.setEnabled) au.setEnabled(false);
        if (au.dispose) au.dispose();
      } catch (e) { noopOk = false; rec.noopError = String(e).slice(0, 200); }
      rec.noopOk = noopOk;
      rec.hasAudioContext = typeof globalThis.AudioContext !== 'undefined';
    } else if (base === 'night_show.js') {
      const ns = m.createNightShow({});
      rec.returnKeys = Object.keys(ns).sort();
      rec.counts = ns.counts ? JSON.parse(JSON.stringify(ns.counts)) : null;
      rec.state0 = ns.state ? JSON.parse(JSON.stringify(ns.state)) : null;
      let runOk = true;
      try {
        if (ns.setEnabled) ns.setEnabled(true);
        for (let i = 0; i < 5; i++) if (ns.update) ns.update(0.016, i * 0.016, STATE_NIGHT);
        if (ns.trigger) ns.trigger();
        rec.stateAfterTrigger = ns.state ? JSON.parse(JSON.stringify(ns.state)) : null;
        for (let i = 0; i < 5; i++) if (ns.update) ns.update(0.016, 0.1 + i * 0.016, STATE_NIGHT);
        rec.stateAfter5 = ns.state ? JSON.parse(JSON.stringify(ns.state)) : null;
        if (ns.setEnabled) ns.setEnabled(false);
      } catch (e) { runOk = false; rec.runError = String(e).slice(0, 200); }
      rec.runOk = runOk;
    } else if (base === 'neon_life.js') {
      const nl = m.createNeonLife(fakeScene(), { instances: [] });
      rec.returnKeys = Object.keys(nl).sort();
      rec.counts = nl.counts ? JSON.parse(JSON.stringify(nl.counts)) : null;
      rec.tune = nl.tune ? Object.fromEntries(Object.entries(nl.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.hasSetShow = typeof nl.setShow === 'function';
      if (typeof nl.setShow === 'function') {
        try { nl.setShow(0.5, 0.25); nl.setShow(0, 0); } catch (e) { rec.setShowError = String(e).slice(0, 160); }
      }
      try { if (typeof nl.update === 'function') nl.update(0.016, 1.0, probeCamera(), STATE_NIGHT); } catch (e) { rec.updateError = String(e).slice(0, 160); }
      try { if (typeof nl.dispose === 'function') nl.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'sky_holo.js') {
      const sh = m.createSkyHolo(fakeScene(), {});
      rec.returnKeys = Object.keys(sh).sort();
      rec.counts = sh.counts ? JSON.parse(JSON.stringify(sh.counts)) : null;
      rec.tune = sh.tune ? Object.fromEntries(Object.entries(sh.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.hasSetShow = typeof sh.setShow === 'function';
      if (typeof sh.setShow === 'function') {
        try { sh.setShow(0.5, 0.25); sh.setShow(0, 0); } catch (e) { rec.setShowError = String(e).slice(0, 160); }
      }
      try { if (typeof sh.update === 'function') sh.update(0.016, 1.0, probeCamera(), STATE_NIGHT); } catch (e) { rec.updateError = String(e).slice(0, 160); }
      try { if (typeof sh.dispose === 'function') sh.dispose(); } catch (e) { /* dispose probe */ }
    }
  } catch (e) {
    rec.probeError = String((e && e.stack) || e).slice(0, 400);
  }
}
console.log(JSON.stringify(out));
