#!/usr/bin/env node
// m5 integration probe v10 — night_show v2 driving the REAL Round 10 peer modules
// (m9 sky_holo v3, m8 neon_life v4, m11 show_beams, m2 wet_ground v2, m4 night_audio v2,
//  m6 sky v4) over 400 s at 60 Hz in the main.js frame order:
//   nightShow.update → neonLife.update → skyHolo.update → showBeams.update → wetGround.update →
//   nightAudio.update
// Writes out/integration_v10.json; exit 0 when every hand-off check passes.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as THREE from 'three';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..', '..', '..');           // repo root
const SW = path.resolve(HERE, '..', '..');                         // .ultramath/smy30sq63
const OUT = path.resolve(HERE, '..', 'out');
const load = (p) => import(pathToFileURL(p).href);
const sha = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex').slice(0, 12);

const { createNightShow } = await load(path.join(OUT, 'night_show.js'));
const peers = {};
async function tryPeer(member, file, key) {
  const p = path.join(SW, member, 'out', file);
  if (!fs.existsSync(p)) { peers[file] = { present: false }; return null; }
  try {
    const m = await load(p);
    peers[file] = { present: true, member, sha: sha(p), export: key, ok: typeof m[key] === 'function' };
    return m;
  } catch (e) { peers[file] = { present: true, member, sha: sha(p), export: key, error: String(e).slice(0, 200) }; return null; }
}
const mSky = await tryPeer('m6', 'sky.js', 'createSky');
const mHolo = await tryPeer('m9', 'sky_holo.js', 'createSkyHolo');
const mLife = await tryPeer('m8', 'neon_life.js', 'createNeonLife');
const mBeams = await tryPeer('m11', 'show_beams.js', 'createShowBeams');
const mWet = await tryPeer('m2', 'wet_ground.js', 'createWetGround');
const WET_TINTS = mWet && mWet.WET_GROUND_SHOW_TINTS ? mWet.WET_GROUND_SHOW_TINTS : null;
const mAudio = await tryPeer('m4', 'night_audio.js', 'createNightAudio');

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.28, 9000);
camera.position.set(-22, 6, -33.6);
camera.updateMatrixWorld();
camera.updateProjectionMatrix();

const defs = [['neon_cyan', 1.2, 0.75], ['neon_magenta', 1.05, 0.9], ['neon_amber', 0.95, 1.1],
  ['neon_white', 1.3, 0.8], ['neon_red', 0.85, 1.0]];
const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const groupsObj = { cyan: [], magenta: [], amber: [], white: [], red: [], windows: [], ads: [] };
const mats = [];
for (const [name, a, b] of defs) {
  for (const v of [a, b]) {
    const m = new THREE.MeshStandardMaterial({ name, emissiveIntensity: v });
    mats.push(m);
  }
}
for (let g = 0; g < 5; g++) groupsObj[GROUPS[g]] = [mats[g * 2], mats[g * 2 + 1]];
const base = mats.map((m) => m.emissiveIntensity);
const megacity = { materials: mats, materialGroups: groupsObj };
const envState = { nightF: 1, duskF: 0, dayF: 0, stormF: 0 };
const env = { state: envState, show: 0 };

const sky = mSky ? mSky.createSky(scene) : null;
const holo = mHolo ? mHolo.createSkyHolo(scene, { pixelRatio: 1, height: 720 }) : null;
const life = mLife ? mLife.createNeonLife(scene, { env, density: 0.8 }) : null;
const beams = mBeams ? mBeams.createShowBeams(scene, { megacity, pixelRatio: 1 }) : null;
const wet = mWet ? mWet.createWetGround(scene, { pixelRatio: 1, tune: { wetness: 0.40, refl: 1.25, ripple: 0.30 } }) : null;
const audioRaw = mAudio ? mAudio.createNightAudio({ getFlash: () => 0, isMuted: () => false, getContext: () => null }) : null;
const cueLog = [];
const audio = audioRaw ? {
  showCuePre: audioRaw.showCuePre, showCueKinds: audioRaw.showCueKinds,
  showCue(kind, program) { cueLog.push([kind, program]); try { return audioRaw.showCue(kind, program); } catch (e) { return false; } },
} : { showCue(kind, program) { cueLog.push([kind, program]); return false; } };

const show = createNightShow({ megacity, sky, skyHolo: holo, neonLife: life, showBeams: beams, wetGround: wet, audio, env });

const defs2 = [['neon_cyan', 1.2, 0.75], ['neon_magenta', 1.05, 0.9], ['neon_amber', 0.95, 1.1],
  ['neon_white', 1.3, 0.8], ['neon_red', 0.85, 1.0]];
const DT = 1 / 60;
const s = {
  frames: 0, badSky: 0, badHolo: 0, badHoloPh: 0, badHoloProg: 0, badLife: 0, badLifeProg: 0,
  badBeams: 0, badBeamsPh: 0, badWet: 0, badWetPh: 0, badWetProg: 0, badFinite: 0, preErr: 0, preFrames: 0,
  peakLevel: 0, peakLifePre: 0, maxLevelErr: 0, shows: 0, showFrames: 0, restWrites: 0,
  holoProgMask: 0, lifeProgMask: 0, wetProgMask: 0, holoPhMask: 0,
};
let wasActive = false;
const holoU = holo && holo.materials ? holo.materials.map((m) => m.uniforms) : [];
const lifeU = life && life.materials ? life.materials.map((m) => m.uniforms) : [];
const wetU = wet && wet.uniforms ? wet.uniforms : null;
const END = 400;
for (let f = 0; f <= Math.round(END * 60); f++) {
  const t = f * DT;
  show.update(DT, t, envState);
  if (life) life.update(DT, t, camera, envState);
  if (holo) holo.update(DT, t, camera, envState);
  if (beams) beams.update(DT, t, camera, envState);
  if (wet) wet.update(DT, t, camera, envState);
  if (audioRaw) audioRaw.update(DT, t, envState);
  s.frames++;
  const st = show.state;
  const lvl = st.level;
  const ph = st.phase >= 0 ? st.phase * 0.25 : 0;
  if (st.active) { s.showFrames++; if (lvl > s.peakLevel) s.peakLevel = lvl; }
  if (st.active && !wasActive) s.shows++;
  wasActive = st.active;
  if (!Number.isFinite(lvl) || !Number.isFinite(st.program) || !Number.isFinite(st.pre)) s.badFinite++;
  if (sky) {
    const u = sky.mat.uniforms.uShow.value;
    if (u !== lvl) { s.badSky++; s.maxLevelErr = Math.max(s.maxLevelErr, Math.abs(u - lvl)); }
  }
  if (holo && holoU.length) {
    let ok = true, okPh = true, okPr = true;
    for (const u of holoU) {
      if (u.uShow.value !== lvl) ok = false;
      if (u.uShowPh.value !== (st.active ? ph : 0)) okPh = false;
      if (u.uShowProg && u.uShowProg.value !== (st.active && lvl > 0 ? st.program : 0)) okPr = false;
    }
    if (!ok) s.badHolo++;
    if (!okPh) s.badHoloPh++;
    if (!okPr) s.badHoloProg++;
    if (st.active) {
      s.holoProgMask |= 1 << holoU[0].uShowProg.value;
      s.holoPhMask |= 1 << Math.round(holoU[0].uShowPh.value * 4);
    }
  }
  if (life && life.show) {
    const ls = life.show();
    if (ls.level !== lvl) s.badLife++;
    if (ls.program !== st.program) s.badLifeProg++;
    if (ls.pre > s.peakLifePre) s.peakLifePre = ls.pre;
    if (st.pre > 0) {
      s.preFrames++;
      const want = 1 - st.pre / 3;
      if (Math.abs(ls.pre - want) > 1e-6) s.preErr++;
    }
    if (st.active) s.lifeProgMask |= 1 << ls.program;
  }
  if (beams) {
    const c = beams.counts;
    if (c.show !== lvl) s.badBeams++;
    if (c.showPhase !== (st.active ? ph : 0)) s.badBeamsPh++;
  }
  if (wet) {
    const c = wet.counts;
    if (Math.abs(c.show - lvl) > 1e-12) s.badWet++;
    if (Math.abs(c.showPhase - (st.active ? ph : 0)) > 1e-12) s.badWetPh++;
    if (WET_TINTS && wetU && wetU.uShowTint) {
      const t = WET_TINTS[st.program];
      const c = wetU.uShowTint.value;
      if (Math.abs(c.r - t[0]) > 1e-12 || Math.abs(c.g - t[1]) > 1e-12 || Math.abs(c.b - t[2]) > 1e-12) s.badWetProg++;
    }
    if (st.active) s.wetProgMask |= 1 << st.program;
  }
}
const final = {
  skyShow: sky ? sky.mat.uniforms.uShow.value : null,
  holoShow: holoU.length ? holoU[0].uShow.value : null,
  holoPh: holoU.length ? holoU[0].uShowPh.value : null,
  holoProg: holoU.length && holoU[0].uShowProg ? holoU[0].uShowProg.value : null,
  life: life && life.show ? life.show() : null,
  beamsShow: beams ? beams.counts.show : null,
  wetShow: wet ? wet.counts.show : null,
  envShow: env.show, envProgram: env.program, envPre: env.pre, envPhase: env.showPhase,
};
const emissiveRestored = mats.every((m, i) => m.emissiveIntensity === base[i]);
const cueKinds = cueLog.map((c) => c[0]).join(',');
const cueProgs = cueLog.map((c) => c[1]).join(',');
const checks = {
  peersPresent: Object.values(peers).every((p) => p.present === false || p.ok === true),
  finite: s.badFinite === 0,
  skyTracksLevel: s.badSky === 0,
  holoTracksLevelPhaseProgram: s.badHolo === 0 && s.badHoloPh === 0 && s.badHoloProg === 0,
  holoSawAll4StagesAndPrograms: s.holoPhMask === 0b1111 && (s.holoProgMask & 0b111) === 0b111,
  lifeTracksLevelProgram: s.badLife === 0 && s.badLifeProg === 0 && (s.lifeProgMask & 0b111) === 0b111,
  lifePreRampInPreWindow: s.preFrames === 4 * 180 && s.preErr === 0 && s.peakLifePre > 0.9,
  beamsTrackLevelPhase: s.badBeams === 0 && s.badBeamsPh === 0,
  wetTracksLevelPhaseProgram: s.badWet === 0 && s.badWetPh === 0 && s.badWetProg === 0 && (s.wetProgMask & 0b111) === 0b111,
  fourShowsRotation: s.shows === 4 && show.counts.scheduled === 4 && show.counts.completed === 4
    && show.counts.programA === 2 && show.counts.programB === 1 && show.counts.programC === 1,
  cues: cueKinds === 'pre,start,peak,end,pre,start,peak,end,pre,start,peak,end,pre,start,peak,end'
    && cueProgs === '0,0,0,0,1,1,1,1,2,2,2,2,0,0,0,0' && show.counts.cuesPre === 4,
  peakLevel: s.peakLevel >= 0.999,
  baselineRestored: emissiveRestored && final.skyShow === 0 && final.holoShow === 0 && final.holoPh === 0
    && final.beamsShow === 0 && final.wetShow === 0 && final.life && final.life.level === 0
    && final.life.pre === 0 && final.envShow === 0,
};
const out = {
  ok: Object.values(checks).every(Boolean), endSeconds: END, peers, checks,
  measured: {
    frames: s.frames, showFrames: s.showFrames, shows: s.shows,
    peakLevel: +s.peakLevel.toFixed(6), peakLifePre: +s.peakLifePre.toFixed(4),
    preFrames: s.preFrames, preErr: s.preErr, maxLevelErr: s.maxLevelErr,
    holoProgMask: s.holoProgMask, lifeProgMask: s.lifeProgMask, holoPhMask: s.holoPhMask, wetProgMask: s.wetProgMask,
    bad: { sky: s.badSky, holo: s.badHolo, holoPh: s.badHoloPh, holoProg: s.badHoloProg,
      life: s.badLife, lifeProg: s.badLifeProg, beams: s.badBeams, beamsPh: s.badBeamsPh,
      wet: s.badWet, wetPh: s.badWetPh, wetProg: s.badWetProg },
    counts: show.counts, cueKinds, cueProgs, final,
    audioCounts: audioRaw && audioRaw.counts ? { lastCue: audioRaw.counts.lastCue, cues: audioRaw.counts.cues } : null,
  },
};
fs.writeFileSync(path.join(OUT, 'integration_v10.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({ ok: out.ok, peers: Object.fromEntries(Object.entries(peers).map(([k, v]) => [k, v.present ? (v.ok ? v.sha : 'ERR') : 'missing'])), checks, measured: { peakLevel: out.measured.peakLevel, peakLifePre: out.measured.peakLifePre, preFrames: out.measured.preFrames, preErr: out.measured.preErr, holoPhMask: out.measured.holoPhMask, holoProgMask: out.measured.holoProgMask, lifeProgMask: out.measured.lifeProgMask, bad: out.measured.bad } }, null, 1));
if (holo) holo.dispose();
if (life) life.dispose();
if (beams) beams.dispose();
if (wet) wet.dispose();
if (audioRaw) audioRaw.dispose();
process.exit(out.ok ? 0 : 1);
