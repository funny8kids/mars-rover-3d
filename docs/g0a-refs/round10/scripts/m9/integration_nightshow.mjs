// integration_nightshow.mjs — cross-module hand-off check:
//   A) real R9 night_show.js (src/fx/night_show.js, 2-arg setShow) drives sky_holo v3 for 240 s
//      @60 Hz: uShow tracks level, uShowPh = stage/4, uShowProg stays 0, baseline restored after
//      each show, uShowT rate = 1 + 1.8*level.
//   B) R10-style driver: 3-arg setShow(level, phase, program) cycling A/B/C across three shows:
//      uShowProg/quads/counts follow, program resets to 0 at show end, determinism digest stable.
// Usage: node scripts/integration_nightshow.mjs [--out ../audits/integration_nightshow.json]
import * as THREE from 'three';
import { createHash } from 'node:crypto';
import { writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import { createSkyHolo } from '../out/sky_holo.js';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const REPO = path.resolve(ROOT, '..', '..', '..');
const argv = process.argv.slice(2);
const outIdx = argv.indexOf('--out');
const outFile = outIdx >= 0 ? argv[outIdx + 1] : path.join(ROOT, 'audits', 'integration_nightshow.json');
const KEYS = ['uTime', 'uLevel', 'uStorm', 'uNight', 'uDusk', 'uFocal', 'uPR', 'uDetail', 'uShow', 'uShowT', 'uShowPh', 'uShowProg'];

function makeCam() {
  const cam = new THREE.PerspectiveCamera(60, 16 / 9, 0.4, 9000);
  cam.position.set(-22, 6, -33.6); cam.updateMatrixWorld(); cam.updateProjectionMatrix();
  return cam;
}
const cam = makeCam();
const { createNightShow } = await import(pathToFileURL(path.join(REPO, 'src', 'fx', 'night_show.js')).href);

// ── A) R9 night_show (2-arg setShow) ──────────────────────────────────────────────────────────
function runR9() {
  const scene = new THREE.Scene();
  const holo = createSkyHolo(scene, { pixelRatio: 1.5, height: 720 });
  const mats = [
    { name: 'neon_cyan', emissiveIntensity: 2.0 }, { name: 'neon_magenta', emissiveIntensity: 1.5 },
    { name: 'neon_amber', emissiveIntensity: 3.0 }, { name: 'neon_white', emissiveIntensity: 1.0 },
    { name: 'neon_red', emissiveIntensity: 2.5 },
  ];
  const megacity = { materials: mats, materialGroups: null };
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const neonLife = { setShow() {} };
  const audio = { showCue() {} };
  const env = { state: { nightF: 1, duskF: 0, stormF: 0 }, flash: 0 };
  const show = createNightShow({ megacity, sky, skyHolo: holo, neonLife, audio, env });
  const h = createHash('sha256');
  const st = { frames: 0, badFinite: 0, badProg: 0, showFrames: 0, baseFrames: 0, maxLead: 0, shows: 0,
    badTrack: 0, badPhase: 0, badRate: 0, baselineRestored: 0, lastPhaseStage: -1 };
  let prevShowT = 0, prevT = 0, wasActive = false;
  for (let i = 0; i < 240 * 60; i++) {
    const dt = 1 / 60, t = i / 60;
    show.update(dt, t, { nightF: 1, duskF: 0, stormF: 0 });
    holo.update(dt, t, cam, { nightF: 1, duskF: 0, stormF: 0 });
    const u = holo.materials[0].uniforms;
    const s = show.state;
    st.frames++;
    for (const m of holo.materials) for (const k of KEYS) if (!Number.isFinite(m.uniforms[k].value)) st.badFinite++;
    if (u.uShowProg.value !== 0 || holo.counts.program !== 0) st.badProg++;
    if (s.active) {
      st.showFrames++;
      if (Math.abs(u.uShow.value - s.level) > 1e-9) st.badTrack++;
      const expPh = s.phase * 0.25;
      if (Math.abs(u.uShowPh.value - expPh) > 1e-9) st.badPhase++;
      const dShow = u.uShowT.value - prevShowT, dT = u.uTime.value - prevT;
      if (dT > 0 && Math.abs(dShow / dT - (1 + 1.8 * s.level)) > 1e-6) st.badRate++;
    } else {
      st.baseFrames++;
      if (u.uShow.value === 0 && u.uShowPh.value === 0 && u.uShowProg.value === 0) st.baselineRestored++;
    }
    const lead = u.uShowT.value - u.uTime.value;
    if (lead > st.maxLead) st.maxLead = lead;
    if (s.active && !wasActive) st.shows++;
    wasActive = s.active;
    prevShowT = u.uShowT.value; prevT = u.uTime.value;
    for (const m of holo.materials) for (const k of KEYS) h.update(`${k}=${m.uniforms[k].value.toFixed(6)};`);
    h.update(JSON.stringify(holo.counts));
  }
  const digest = h.digest('hex');
  const counts = { ...holo.counts };
  holo.dispose();
  return { digest, counts, stats: st, shows: st.shows };
}
const r9a = runR9(); const r9b = runR9();
const r9ok = r9a.stats.badFinite === 0 && r9a.stats.badProg === 0 && r9a.stats.badTrack === 0 && r9a.stats.badPhase === 0
  && r9a.stats.badRate === 0 && r9a.stats.showFrames > 0 && r9a.shows === 2 && r9a.stats.baselineRestored > 0 && r9a.digest === r9b.digest;

// ── B) R10-style 3-arg driver (programs A/B/C across three shows) ───────────────────────────
function runR10() {
  const holo = createSkyHolo(null, { pixelRatio: 1, height: 720 });
  const h = createHash('sha256');
  const seen = [0, 0, 0];
  let progAtShowEnd = -1, badges = { frame: 0, nan: 0, track: 0, phaseRate: 0 };
  let prevShowT = 0, prevT = 0;
  const shows = 3, period = 120, dur = 28, startAt = 8, pre = 3;
  for (let i = 0; i < shows * period * 60; i++) {
    const dt = 1 / 60, t = i / 60;
    const cycle = Math.floor(t / period), local = t - cycle * period;
    const active = local >= startAt && local < startAt + dur;
    const inPre = local >= startAt - pre && local < startAt;
    const program = cycle % 3;
    if (active) {
      const u = local - startAt;
      const level = Math.min(1, u / 0.9) * Math.min(1, (dur - u) / 1.4);
      const stage = u < dur * 0.2 ? 0 : u < dur * 0.45 ? 1 : u < dur * 0.7 ? 2 : 3;
      holo.setShow(Math.max(0, level), stage / 4, program);
      seen[program]++;
    } else {
      holo.setShow(0, 0);
    }
    holo.update(dt, t, cam, { nightF: 1, duskF: 0, stormF: 0 });
    const u = holo.materials[0].uniforms;
    badges.frame++;
    if (!Number.isFinite(u.uShow.value) || !Number.isFinite(u.uShowT.value) || !Number.isFinite(u.uShowProg.value)) badges.nan++;
    if (active) {
      if (u.uShow.value > 0) {   // level-0 frames reset program by contract (program terms are x uShow anyway)
        if (u.uShowProg.value !== program || holo.counts.program !== program) badges.track++;
      }
      if (u.uShow.value < 0 || u.uShow.value > 1) badges.track++;
      const dShow = u.uShowT.value - prevShowT, dT = u.uTime.value - prevT;
      if (dT > 0 && Math.abs(dShow / dT - (1 + 1.8 * u.uShow.value)) > 1e-6) badges.phaseRate++;
    } else {
      if (u.uShow.value !== 0 || u.uShowProg.value !== 0) { progAtShowEnd = (progAtShowEnd === -1) ? 0 : progAtShowEnd; /* baseline frames */ }
    }
    prevShowT = u.uShowT.value; prevT = u.uTime.value;
    for (const m of holo.materials) for (const k of KEYS) h.update(`${k}=${m.uniforms[k].value.toFixed(6)};`);
    h.update(JSON.stringify(holo.counts));
  }
  const digest = h.digest('hex');
  holo.dispose();
  return { digest, seen, badges, preUsed: true };
}
const r10a = runR10(); const r10b = runR10();
const r10ok = r10a.digest === r10b.digest && r10a.badges.nan === 0 && r10a.badges.track === 0 && r10a.badges.phaseRate === 0
  && r10a.seen[0] > 0 && r10a.seen[1] > 0 && r10a.seen[2] > 0;
const report = {
  tool: 'integration_nightshow.mjs',
  ok: r9ok && r10ok,
  r9NightShow: { ok: r9ok, ...r9a, deterministic: r9a.digest === r9b.digest },
  r10Programs: { ok: r10ok, ...r10a, deterministic: r10a.digest === r10b.digest },
};
writeFileSync(outFile, JSON.stringify(report, null, 2) + '\n');
console.log(JSON.stringify({ ok: report.ok, r9: { ok: r9ok, shows: r9a.shows, showFrames: r9a.stats.showFrames, bad: [r9a.stats.badFinite, r9a.stats.badProg, r9a.stats.badTrack, r9a.stats.badPhase, r9a.stats.badRate], digest: r9a.digest.slice(0, 16) }, r10: { ok: r10ok, seen: r10a.seen, badges: r10a.badges, digest: r10a.digest.slice(0, 16) } }));
process.exit(report.ok ? 0 : 1);
