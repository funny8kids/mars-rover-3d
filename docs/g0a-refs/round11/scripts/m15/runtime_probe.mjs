#!/usr/bin/env node
// runtime_probe.mjs — headless (Node, no WebGL) runtime contract probe for the Round 10 JS
// deliverables (m1..m11). Prints one deterministic JSON object on stdout; exits 0 unless the
// arguments are unusable. Each probe is wrapped in try/catch so one unavailable factory never
// hides the export surface of the others. Used by verify_round10.py / collect_perf_r10.py /
// atmos_scorecard_r10.py.
import * as THREE from 'three';
import crypto from 'node:crypto';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const files = process.argv.slice(2);
const out = { three: THREE.REVISION, files: {}, ok: true };
const num = (v, n = 5) => (typeof v === 'number' && Number.isFinite(v) ? +v.toFixed(n) : v);
const arr = (v) => (v && typeof v.x === 'number' ? [num(v.x), num(v.y), num(v.z)] : v);
const jsonSafe = (v) => JSON.parse(JSON.stringify(v));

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
const STATE_DAY = { nightF: 0, duskF: 0, dayF: 1, stormF: 0 };

// Synthetic megacity surface for the show_beams (m11) factory: 76 point anchors + the 27 R9 show
// mounts + the 14 Round-10 crown mounts (sky_fan x6, cloud_lens x2, holo_ribbon x6) in the same
// record shape megacity.js produces ({ name, asset, node, kind, host, hostNode, x,y,z, ry, scale,
// sx,sy,sz, lx,ly,lz, lry, color }).
function synthMegacity() {
  const anchors = [];
  for (let i = 0; i < 76; i++) {
    const a = i * 0.31;
    anchors.push({ name: 'anchor_' + i, x: Math.cos(a) * 420, y: 120 + (i % 6) * 120, z: Math.sin(a) * 420,
      color: ['cyan', 'magenta', 'amber', 'white', 'red'][i % 5], kind: ['muzzle', 'lens', 'ring', 'emitter', 'point'][i % 5], host: null });
  }
  const mounts = [];
  const add = (host, node, x, y, z, color, crown) => {
    mounts.push({ name: 'show_' + host + '_' + mounts.length, asset: crown ? 'mega_sky_crown' : 'mega_show_arrays',
      node, kind: 'show', host, hostNode: null, x, y, z, ry: 0, scale: 1, sx: 1, sy: 1, sz: 1,
      lx: 0, ly: 0, lz: 0, lry: 0, color, crown: !!crown });
  };
  // R9 27: beam_pod 18, ring_emitter 1, holo_lens 2, laser_mast 6
  for (let i = 0; i < 4; i++) add('pyramid', 'beam_pod', 23.5 * Math.cos(i * 1.57), 810, 23.5 * Math.sin(i * 1.57), 'cyan', false);
  for (let i = 0; i < 4; i++) add('stadium', 'beam_pod', 118 * Math.cos(i * 1.57), 300 + i * 30, 118 * Math.sin(i * 1.57), 'cyan', false);
  add('stadium', 'ring_emitter', 0, 320.4, 0, 'magenta', false);
  add('holotower', 'beam_pod', 0, 401.4, 15, 'cyan', false);
  add('holotower', 'beam_pod', 0, 401.4, -15, 'cyan', false);
  add('holotower', 'holo_lens', 0, 422.0, 0, 'white', false);
  add('arch', 'beam_pod', 240, 480.6, 0, 'cyan', false);
  add('arch', 'beam_pod', -240, 480.6, 0, 'cyan', false);
  add('arch', 'holo_lens', 0, 537.5, 0, 'white', false);
  for (let i = 0; i < 3; i++) add('rimwall_a', 'laser_mast', 300 * i, 184, 80, 'magenta', false);
  for (let i = 0; i < 3; i++) add('rimwall_b', 'laser_mast', 320 * i, 176.9, 80, 'magenta', false);
  for (let i = 0; i < 6; i++) add('skyring_pier', 'beam_pod', 240 * Math.cos(i * 1.05), 94, 240 * Math.sin(i * 1.05), 'cyan', false);
  // R10 crown 14: sky_fan 6 (pyramid 4 + arch 2), cloud_lens 2 (arch + stadium), holo_ribbon 6
  for (let i = 0; i < 4; i++) add('pyramid', 'sky_fan', 24 * Math.cos(i * 1.57), 810, 24 * Math.sin(i * 1.57), 'cyan', true);
  add('arch', 'sky_fan', 240, 480.6, 0, 'cyan', true);
  add('arch', 'sky_fan', -240, 480.6, 0, 'cyan', true);
  add('arch', 'cloud_lens', 0, 526.75, 0, 'white', true);
  add('stadium', 'cloud_lens', 0, 323.3, 0, 'white', true);
  for (let i = 0; i < 3; i++) add('rimwall_a', 'holo_ribbon', -76, 184, 100 + 40 * i, 'magenta', true);
  for (let i = 0; i < 3; i++) add('rimwall_b', 'holo_ribbon', 80, 176.9, 100 + 40 * i, 'magenta', true);
  return {
    group: new THREE.Group(), anchors, showMounts: mounts, materials: [], instances: [],
    materialGroups: { cyan: [], magenta: [], amber: [], white: [], red: [], windows: [], ads: [] },
    stats: { draws: 70, tris: 500000 }, layout: {},
  };
}

function synthAnchors() {
  const anchors = [];
  for (let i = 0; i < 76; i++) {
    const a = i * 0.31;
    anchors.push({ name: 'anchor_' + i, x: Math.cos(a) * 420, y: 120 + (i % 6) * 120, z: Math.sin(a) * 420,
      color: ['cyan', 'magenta', 'amber', 'white', 'red'][i % 5], kind: ['muzzle', 'lens', 'ring', 'emitter', 'point'][i % 5], host: null });
  }
  return anchors;
}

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
    rec.error = String((e && e.stack) || e).slice(0, 500);
    out.ok = false;
    continue;
  }
  try {
    if (base === 'sky.js') {
      const sky = m.createSky(fakeScene());
      const u = sky.mat && sky.mat.uniforms ? sky.mat.uniforms : {};
      rec.uniformKeys = Object.keys(u).sort();
      rec.uniforms = {};
      for (const k of rec.uniformKeys) {
        const v = u[k] && u[k].value;
        if (typeof v === 'number') rec.uniforms[k] = num(v);
        else if (v && typeof v.x === 'number') rec.uniforms[k] = arr(v);
      }
      rec.uGlowW = num(u.uGlowW && u.uGlowW.value);
      rec.uShow = num(u.uShow && u.uShow.value);
      rec.uFlash = num(u.uFlash && u.uFlash.value);
      rec.hasSetSun = typeof sky.setSun === 'function';
      rec.hasEnvScene = !!sky.envScene;
    } else if (base === 'environment.js') {
      let sky = fakeSky();
      const skyFile = files.find((x) => path.basename(x) === 'sky.js');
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
      rec.curvesN = {};
      for (const fn of ['cyberAnamorphicStrength', 'cyberAnaThreshold', 'cyberStarburstAmount',
        'cyberChromaticAmount', 'cyberToneWeight', 'cyberScanAmount', 'cyberRainLensAmount']) {
        if (typeof m[fn] === 'function') {
          try {
            if (fn === 'cyberChromaticAmount') { rec.curves[fn] = num(m[fn](1)); rec.curvesN[fn] = num(m[fn](1, 0)); }
            else { rec.curves[fn] = num(m[fn](1, 0)); rec.curvesN[fn] = num(m[fn](1, 1)); }
          } catch (e) { rec.curves[fn] = 'ERR ' + String(e).slice(0, 80); }
        }
      }
      rec.starStep = num(m.STARBURST_STEP);
    } else if (base === 'megacity.js') {
      rec.assets = Array.isArray(m.MEGACITY_ASSETS) ? m.MEGACITY_ASSETS.slice() : null;
      rec.hasShowArraysAsset = !!(rec.assets && rec.assets.includes('mega_show_arrays'));
      rec.hasCrownAsset = !!(rec.assets && rec.assets.includes('mega_sky_crown'));
      rec.crownExports = Object.keys(m).filter((k) => /^SKY_CROWN_/.test(k)).sort();
      rec.hasComputeCrownMounts = typeof m.computeCrownMounts === 'function';
      let lay = null;
      if (typeof m.computeRound8Layout === 'function' && m.DEFAULT_PLAN) {
        lay = m.computeRound8Layout(m.DEFAULT_PLAN);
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
        rec.planKeys = Object.keys(m.DEFAULT_PLAN).sort();
      }
      if (typeof m.computeShowMounts === 'function' && m.DEFAULT_PLAN) {
        try {
          const lay2 = lay || m.computeRound8Layout(m.DEFAULT_PLAN);
          const mounts = m.computeShowMounts(m.DEFAULT_PLAN, lay2);
          rec.showMountCount = mounts.length;
          const byNode = {}; const byNodeBase = {};
          let crownCount = 0;
          for (const x of mounts) {
            const k = x.node || '?'; byNode[k] = (byNode[k] || 0) + 1;
            if (x.crown === true || x.asset === 'mega_sky_crown') crownCount++;
            else byNodeBase[k] = (byNodeBase[k] || 0) + 1;
          }
          rec.showMountByNode = byNode;
          rec.showMountByNodeBase = byNodeBase;
          rec.showMountCrownCount = crownCount;
          rec.showMountHosts = [...new Set(mounts.map((x) => x.host))].sort();
          rec.showMountScales = [Math.min(...mounts.map((x) => x.scale)), Math.max(...mounts.map((x) => x.scale))];
        } catch (e) { rec.showMountError = String(e).slice(0, 200); }
      }
      if (typeof m.computeCrownMounts === 'function' && m.DEFAULT_PLAN) {
        try {
          const lay3 = lay || m.computeRound8Layout(m.DEFAULT_PLAN);
          const cm = m.computeCrownMounts(m.DEFAULT_PLAN, lay3);
          const recs = Array.isArray(cm) ? cm : [];
          rec.crownMountCount = recs.length;
          const byNode = {}; const hosts = {};
          for (const x of recs) {
            const k = x.node || '?'; byNode[k] = (byNode[k] || 0) + 1;
            hosts[x.host] = (hosts[x.host] || 0) + 1;
          }
          rec.crownByNode = byNode;
          rec.crownHosts = hosts;
          const byHostNode = {};
          for (const x of recs) {
            const k = (x.host || '?') + '/' + (x.node || '?');
            if (!byHostNode[k]) byHostNode[k] = { n: 0, yMin: 1e9, yMax: -1e9, xMin: 1e9, xMax: -1e9, zMin: 1e9, zMax: -1e9 };
            const e = byHostNode[k];
            e.n++; e.yMin = Math.min(e.yMin, x.y); e.yMax = Math.max(e.yMax, x.y);
            e.xMin = Math.min(e.xMin, x.x); e.xMax = Math.max(e.xMax, x.x);
            e.zMin = Math.min(e.zMin, x.z); e.zMax = Math.max(e.zMax, x.z);
          }
          rec.crownByHostNode = {};
          for (const k of Object.keys(byHostNode).sort()) {
            const e = byHostNode[k];
            rec.crownByHostNode[k] = { n: e.n, y: [num(e.yMin, 2), num(e.yMax, 2)], x: [num(e.xMin, 2), num(e.xMax, 2)], z: [num(e.zMin, 2), num(e.zMax, 2)] };
          }
          rec.crownCrownFlags = recs.filter((x) => x.crown === true || x.asset === 'mega_sky_crown').length;
          rec.crownSample = recs.length ? Object.fromEntries(Object.entries(recs[0]).filter(([, v]) => typeof v !== 'object' || v === null).map(([k, v]) => [k, typeof v === 'number' ? num(v) : v])) : null;
        } catch (e) { rec.crownMountError = String(e).slice(0, 300); }
      }
      if (Array.isArray(m.SHOW_MOUNT_TABLE)) {
        rec.showMountTableRows = m.SHOW_MOUNT_TABLE.length;
        rec.showMountTableByNode = {};
        for (const r of m.SHOW_MOUNT_TABLE) { const k = r.node || '?'; rec.showMountTableByNode[k] = (rec.showMountTableByNode[k] || 0) + 1; }
      }
      if (Array.isArray(m.SKY_CROWN_NODE_NAMES)) rec.crownNodeNames = m.SKY_CROWN_NODE_NAMES.slice();
      rec.megacityExtraExports = Object.keys(m).filter((k) => /budget|glow|night|emissive|festival|tune/i.test(k)).sort();
      rec.hasComputeFestivalMounts = typeof m.computeFestivalMounts === 'function';
      rec.festivalTableRows = Array.isArray(m.FESTIVAL_MOUNT_TABLE) ? m.FESTIVAL_MOUNT_TABLE.length : null;
      if (typeof m.computeFestivalMounts === 'function' && m.DEFAULT_PLAN) {
        try {
          const lay4 = lay || m.computeRound8Layout(m.DEFAULT_PLAN);
          const fm = m.computeFestivalMounts(m.DEFAULT_PLAN, lay4);
          rec.festivalMountCount = Array.isArray(fm) ? fm.length : null;
        } catch (e) { rec.festivalMountError = String(e).slice(0, 200); }
      }
      if (m.HOST_ANCHORS) rec.hostAnchorHosts = Object.keys(m.HOST_ANCHORS);
      if (m.SHOW_ANCHORS) rec.showAnchorNodes = Object.keys(m.SHOW_ANCHORS);
      if (Array.isArray(m.SHOW_NODE_NAMES)) rec.showNodeNames = m.SHOW_NODE_NAMES.slice();
    } else if (base === 'wet_ground.js') {
      const wg = m.createWetGround(fakeScene(), { groundAt: null });
      rec.returnKeys = Object.keys(wg).sort();
      rec.tune = wg.tune ? Object.fromEntries(Object.entries(wg.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.hasSetShow = typeof wg.setShow === 'function';
      if (typeof wg.setShow === 'function') {
        try { wg.setShow(1, 0.25); wg.setShow(0.5); wg.setShow(0, 0); } catch (e) { rec.setShowError = String(e).slice(0, 200); }
      }
      const cam = probeCamera();
      if (typeof wg.setPixelRatio === 'function') wg.setPixelRatio(1);
      if (typeof wg.resize === 'function') wg.resize(1280, 720);
      for (let i = 0; i < 3; i++) if (typeof wg.update === 'function') wg.update(0.016, 1.0 + i * 0.016, cam, STATE_NIGHT);
      rec.counts = wg.counts ? jsonSafe(wg.counts) : null;
      rec.hasMap = !!(wg.materials && wg.materials.wet && wg.materials.wet.map);
      rec.uniformCount = wg.uniforms ? Object.keys(wg.uniforms).length : (wg.materials && wg.materials.wet && wg.materials.wet.uniforms ? Object.keys(wg.materials.wet.uniforms).length : 0);
      try { if (typeof wg.dispose === 'function') wg.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'thunder_lightning.js') {
      const th = m.createThunder(fakeScene(), {});
      rec.returnKeys = Object.keys(th).sort();
      rec.counts = th.counts ? jsonSafe(th.counts) : null;
      rec.config = th.config ? jsonSafe(th.config) : null;
      rec.flash0 = num(th.flash);
      const cam = probeCamera();
      if (typeof th.update === 'function') {
        for (let i = 0; i < 5; i++) th.update(0.016, i * 0.016, cam, STATE_NIGHT);
      }
      rec.flash5 = num(th.flash);
      if (typeof th.trigger === 'function') {
        try {
          th.trigger(1);
          rec.flashTrigger = num(th.flash);
          for (let i = 0; i < 3; i++) th.update(0.016, 0.08 + i * 0.016, cam, STATE_NIGHT);
          rec.flashTrigger3 = num(th.flash);
          th.trigger();
        } catch (e) { rec.triggerError = String(e).slice(0, 200); }
      }
      try { if (typeof th.dispose === 'function') th.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'night_audio.js') {
      const au = m.createNightAudio({});
      rec.returnKeys = Object.keys(au).sort();
      rec.counts = au.counts ? jsonSafe(au.counts) : null;
      let noopOk = true;
      try {
        if (au.setEnabled) au.setEnabled(true);
        if (au.setVolume) au.setVolume(0.5);
        if (au.update) au.update(0.016, 0.0, STATE_NIGHT);
        if (au.thunder) { au.thunder(1); au.thunder(0.5, { pan: -0.5 }); }
        if (au.showCue) {
          au.showCue('start'); au.showCue('peak'); au.showCue('end');
          au.showCue('start', 1); au.showCue('burst', 0); au.showCue('burst', 1); au.showCue('burst', 2);
          au.showCue('firework', 1);
        }
        if (au.setEnabled) au.setEnabled(false);
        if (au.dispose) au.dispose();
      } catch (e) { noopOk = false; rec.noopError = String(e).slice(0, 200); }
      rec.noopOk = noopOk;
      rec.hasAudioContext = typeof globalThis.AudioContext !== 'undefined';
    } else if (base === 'night_show.js') {
      const ns = m.createNightShow({});
      rec.returnKeys = Object.keys(ns).sort();
      rec.counts = ns.counts ? jsonSafe(ns.counts) : null;
      rec.timing = ns.timing ? jsonSafe(ns.timing) : null;
      rec.state0 = ns.state ? jsonSafe(ns.state) : null;
      let runOk = true;
      try {
        if (ns.setEnabled) ns.setEnabled(true);
        for (let i = 0; i < 5; i++) if (ns.update) ns.update(0.016, i * 0.016, STATE_NIGHT);
        if (ns.trigger) ns.trigger();
        rec.stateAfterTrigger = ns.state ? jsonSafe(ns.state) : null;
        for (let i = 0; i < 5; i++) if (ns.update) ns.update(0.016, 0.1 + i * 0.016, STATE_NIGHT);
        rec.stateAfter5 = ns.state ? jsonSafe(ns.state) : null;
        if (ns.setEnabled) ns.setEnabled(false);
      } catch (e) { runOk = false; rec.runError = String(e).slice(0, 200); }
      rec.runOk = runOk;
      // trigger(program?) — try string and numeric program args on a fresh instance
      for (const [tag, arg] of [['B', 'B'], ['num1', 1]]) {
        try {
          const ns2 = m.createNightShow({});
          if (ns2.setEnabled) ns2.setEnabled(true);
          ns2.update(0.016, 0.0, STATE_NIGHT);
          ns2.trigger(arg);
          rec['stateTrigger_' + tag] = ns2.state ? jsonSafe(ns2.state) : null;
          for (let i = 0; i < 4; i++) ns2.update(0.016, 0.1 + i * 0.016, STATE_NIGHT);
          rec['stateTrigger5_' + tag] = ns2.state ? jsonSafe(ns2.state) : null;
        } catch (e) { rec['triggerError_' + tag] = String(e).slice(0, 160); }
      }
      // R11: fireworks director integration + audio cue kinds ('burst' / 'firework')
      try {
        const fw = {
          setShowCalls: 0, updateCalls: 0, launchCalls: 0, burstCalls: 0, lastShow: null,
          programs: [], maxLevel: 0,
          setShow(...a) {
            this.setShowCalls++;
            this.lastShow = a;
            if (a.length > 2 && typeof a[2] === 'number') this.programs.push(a[2]);
            if (typeof a[0] === 'number' && a[0] > this.maxLevel) this.maxLevel = a[0];
          },
          update(...a) { this.updateCalls++; },
          launch(...a) { this.launchCalls++; },
          burst(...a) { this.burstCalls++; },
          dispose() {},
        };
        const cues = [];
        const au2 = {
          showCue(kind, program) { cues.push([String(kind), typeof program === 'number' ? program : null]); },
          showCueKinds: ['start', 'peak', 'end', 'burst', 'firework', 'pre'], showCuePre: true,
        };
        const ns3 = m.createNightShow({ fireworks: fw, audio: au2 });
        if (ns3.setEnabled) ns3.setEnabled(true);
        let clock = 0.0;   // monotonic elapsed across the three triggered programs
        for (let i = 0; i < 10; i++) { ns3.update(0.016, clock, STATE_NIGHT); clock += 0.016; }
        let fwErr = null;
        try {
          for (const prog of ['A', 'B', 'C']) {
            if (ns3.trigger) ns3.trigger(prog);
            for (let i = 0; i < 32 * 40; i++) { ns3.update(0.025, clock, STATE_NIGHT); clock += 0.025; }
          }
        } catch (e) { fwErr = String((e && e.stack) || e).slice(0, 240); }
        rec.fwSetShowCalls = fw.setShowCalls;
        rec.fwUpdateCalls = fw.updateCalls;
        rec.fwLaunchCalls = fw.launchCalls;
        rec.fwBurstCalls = fw.burstCalls;
        rec.fwPrograms = [...new Set(fw.programs)].sort();
        rec.fwMaxLevel = num(fw.maxLevel);
        rec.fwLastShow = fw.lastShow ? fw.lastShow.slice(0, 5) : null;
        rec.cueKinds = [...new Set(cues.map((c) => c[0]))].sort();
        rec.cueBurstPrograms = [...new Set(cues.filter((c) => c[0] === 'burst' || c[0] === 'firework').map((c) => c[1]))].sort();
        rec.cueCount = cues.length;
        if (fwErr) rec.fwError = fwErr;
      } catch (e) { rec.fwError = String((e && e.stack) || e).slice(0, 240); }
    } else if (base === 'neon_life.js') {
      const nl = m.createNeonLife(fakeScene(), { instances: [] });
      rec.returnKeys = Object.keys(nl).sort();
      rec.counts = nl.counts ? jsonSafe(nl.counts) : null;
      rec.tune = nl.tune ? Object.fromEntries(Object.entries(nl.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.hasSetShow = typeof nl.setShow === 'function';
      if (typeof nl.setShow === 'function') {
        try { nl.setShow(0.5, 0.25); nl.setShow(1, 0.5); nl.setShow(0, 0); } catch (e) { rec.setShowError = String(e).slice(0, 160); }
      }
      try { if (typeof nl.update === 'function') nl.update(0.016, 1.0, probeCamera(), STATE_NIGHT); } catch (e) { rec.updateError = String(e).slice(0, 160); }
      if (typeof nl.setQuality === 'function') {
        try { nl.setQuality('std'); rec.countsStd = nl.counts ? jsonSafe(nl.counts) : null; nl.setQuality('hi'); } catch (e) { rec.qualityError = String(e).slice(0, 160); }
      }
      try { if (typeof nl.dispose === 'function') nl.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'sky_holo.js') {
      const sh = m.createSkyHolo(fakeScene(), {});
      rec.returnKeys = Object.keys(sh).sort();
      rec.counts = sh.counts ? jsonSafe(sh.counts) : null;
      rec.tune = sh.tune ? Object.fromEntries(Object.entries(sh.tune).map(([k, v]) => [k, num(v)])) : null;
      rec.poses = Array.isArray(sh.poses) ? jsonSafe(sh.poses) : null;
      rec.posesConst = Array.isArray(m.SKY_HOLO_POSES) ? jsonSafe(m.SKY_HOLO_POSES) : null;
      rec.hasSetShow = typeof sh.setShow === 'function';
      if (typeof sh.setShow === 'function') {
        try { sh.setShow(0.5, 0.25); sh.setShow(1, 0.5); sh.setShow(0, 0); } catch (e) { rec.setShowError = String(e).slice(0, 160); }
      }
      try { if (typeof sh.update === 'function') sh.update(0.016, 1.0, probeCamera(), STATE_NIGHT); } catch (e) { rec.updateError = String(e).slice(0, 160); }
      try { if (typeof sh.dispose === 'function') sh.dispose(); } catch (e) { /* dispose probe */ }
    } else if (base === 'show_beams.js') {
      for (const [tag, opts] of [['synth', { megacity: synthMegacity() }], ['empty', {}]]) {
        try {
          const sb = m.createShowBeams(fakeScene(), opts);
          rec['returnKeys_' + tag] = Object.keys(sb).sort();
          if (tag === 'synth') {
            rec.returnKeys = rec['returnKeys_' + tag];
            rec.counts = sb.counts ? jsonSafe(sb.counts) : null;
            rec.tune = sb.tune ? jsonSafe(sb.tune) : null;
            rec.groupIsObject3D = !!(sb.group && sb.group.isObject3D);
            rec.groupChildren = sb.group && sb.group.children ? sb.group.children.length : null;
            const cam = probeCamera();
            if (typeof sb.setPixelRatio === 'function') sb.setPixelRatio(1);
            if (typeof sb.resize === 'function') sb.resize(1280, 720);
            let runErr = null;
            try {
              if (typeof sb.setShow === 'function') { sb.setShow(1, 0.25); sb.setShow(0.5, 0.6); }
              sb.update(0.016, 1.0, cam, STATE_NIGHT);
              rec.groupVisibleNight = sb.group ? sb.group.visible : null;
              sb.update(0.016, 1.1, cam, STATE_DAY);
              rec.groupVisibleDay = sb.group ? sb.group.visible : null;
              rec.countsAfterDay = sb.counts ? jsonSafe(sb.counts) : null;
              sb.update(0.016, 1.2, cam, STATE_NIGHT);
              sb.setShow(0, 0);
              sb.update(0.016, 1.3, cam, STATE_NIGHT);
            } catch (e) { runErr = String(e).slice(0, 240); }
            rec.runOk = !runErr;
            if (runErr) rec.runError = runErr;
            rec.counts = sb.counts ? jsonSafe(sb.counts) : rec.counts;
            try { if (typeof sb.dispose === 'function') sb.dispose(); } catch (e) { /* dispose probe */ }
          }
        } catch (e) { rec['error_' + tag] = String((e && e.stack) || e).slice(0, 300); }
      }
    } else if (base === 'fireworks.js') {
      const anchors = synthAnchors();
      for (const [tag, opts] of [['synth', { pixelRatio: 1, anchors }], ['empty', {}]]) {
        try {
          const fw = m.createFireworks(fakeScene(), opts);
          rec['returnKeys_' + tag] = Object.keys(fw).sort();
          if (tag === 'synth') {
            rec.returnKeys = rec['returnKeys_' + tag];
            rec.counts = fw.counts ? jsonSafe(fw.counts) : null;
            rec.tune = fw.tune ? jsonSafe(fw.tune) : null;
            rec.groupIsObject3D = !!(fw.group && fw.group.isObject3D);
            rec.groupChildren = fw.group && fw.group.children ? fw.group.children.length : null;
            let hasMap = false;
            try {
              fw.group.traverse((o) => {
                const mm = o.material;
                if (mm && (mm.map || mm.alphaMap || mm.emissiveMap)) hasMap = true;
                if (Array.isArray(mm)) for (const x of mm) if (x && (x.map || x.alphaMap)) hasMap = true;
              });
            } catch (e) { /* ignore */ }
            rec.hasMap = hasMap;
            const cam = probeCamera();
            if (typeof fw.setPixelRatio === 'function') fw.setPixelRatio(1);
            if (typeof fw.resize === 'function') fw.resize(1280, 720);
            let runErr = null;
            try {
              if (typeof fw.setShow === 'function') {
                fw.setShow(1, 0.25, 0, 0); fw.setShow(0.8, 0.5, 1, 0);
                fw.setShow(0.6, 0.75, 2, 0); fw.setShow(0.5, 0.6);
              }
              fw.update(0.016, 1.0, cam, STATE_NIGHT);
              rec.groupVisibleNight = fw.group ? fw.group.visible : null;
              rec.countsNight = fw.counts ? jsonSafe(fw.counts) : null;
              for (let i = 0; i < 10; i++) fw.update(0.016, 1.1 + i * 0.016, cam, STATE_NIGHT);
              if (typeof fw.setShow === 'function') {
                fw.setShow(1, 0.3, 1, 0); fw.update(0.016, 2.0, cam, STATE_NIGHT);
                rec.countsProgB = fw.counts ? jsonSafe(fw.counts) : null;
                fw.setShow(1, 0.3, 2, 0); fw.update(0.016, 2.1, cam, STATE_NIGHT);
                rec.countsProgC = fw.counts ? jsonSafe(fw.counts) : null;
              }
              fw.update(0.016, 3.0, cam, STATE_DAY);
              rec.groupVisibleDay = fw.group ? fw.group.visible : null;
              rec.countsAfterDay = fw.counts ? jsonSafe(fw.counts) : null;
              fw.update(0.016, 3.1, cam, STATE_NIGHT);
              if (typeof fw.setShow === 'function') fw.setShow(0, 0, 0, 0);
              fw.update(0.016, 3.2, cam, STATE_NIGHT);
              rec.countsAfterIdle = fw.counts ? jsonSafe(fw.counts) : null;
            } catch (e) { runErr = String(e).slice(0, 240); }
            rec.runOk = !runErr;
            if (runErr) rec.runError = runErr;
            try { if (typeof fw.dispose === 'function') fw.dispose(); } catch (e) { /* dispose probe */ }
          }
        } catch (e) { rec['error_' + tag] = String((e && e.stack) || e).slice(0, 300); }
      }
    }
  } catch (e) {
    rec.probeError = String((e && e.stack) || e).slice(0, 500);
  }
}
console.log(JSON.stringify(out));
