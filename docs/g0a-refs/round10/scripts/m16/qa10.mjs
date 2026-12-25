#!/usr/bin/env node
// qa10.mjs — RED STARBASE round-10 real-machine QA harness (m16; superset of qa9).
//
// One headless Chrome (chrome-headless-shell + SwiftShader WebGL2), one page, one
// process group that is always killed on exit. Cold-boots index.html while
// recording console errors / uncaught page errors / bad HTTP responses, clicks
// "开始行动", samples fps on the live rAF loop, then freezes it and drives
// night / day / dusk / show / bolt / storm shots through window.__RSB,
// captures PNGs into $OUT/previews/, runs PIL stats (scripts/qa_stats.py,
// R10 metrics: tb_ratio, br_ratio, bar_thick_px) and writes a full JSON record
// under $OUT/audits/.
//
// Round-10 additions over qa9
//   • shots: show_hub (nightShow.trigger() + update-only advance to t≈6 s), bolt_start
//     (thunder.trigger() + adaptive peak-frame scan), night_site_n/s/e/w (--with-sites
//     for the six-viewpoint R10 acceptance: median/T-B/B-R/hbar targets).
//   • --all now runs night_start [,night_hub with --with-hub] [,night_site_* with
//     --with-sites] day_start dusk_start bolt_start show_hub storm_start.
//   • fps sampling before the rAF freeze (boot.fpsSamples) + per-shot msPerFrame.
//   • assertions: show (trigger/uShow/state/cues), bolt (trigger/peak/flash/visible),
//     beams skeleton (show_beams.js module / __RSB.showBeams handle / budget / show
//     response / day-off), and R10 contract-superset skeletons (nightShow program+pre,
//     wetGround.setShow, thunder near/sheet counters, megacity stats.crown, tune /
//     sky / post uniform key counts) that auto-skip on the R9 tree.
//   • r10_eval: informational evaluation of the R10 numeric targets from the PNG
//     stats (median / clip / T-B / B-R / hbar / storm median) — baseline only,
//     it never changes the harness exit code.
//
// Rendering model: right after start the harness samples fps, then stops the
// game's rAF loop (renderer.setAnimationLoop(null)) and every rendered frame
// after that is an explicit __RSB.shootFrame(dt) — the same update(dt)+
// composer.render() pair shoot.mjs runs after its real-time wait. Each shot =
// setDay / warp / photo (/ show trigger+advance / bolt trigger+scan / storm)
// -> N x shootFrame(dt) -> probe -> capture. SwiftShader is slow here:
// Page.captureScreenshot took 56-64 s and canvas.toDataURL 55-71 s, so the
// default capture is gl.readPixels(0,0,w,h) in the same JS task as the last
// shootFrame, chunked over CDP as base64 and turned into an upright PNG by
// scripts/rgba2png.py. --cap=cdp restores the CDP screenshot path.
//
// Usage (from anywhere; paths resolve from this file):
//   .scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/qa10.mjs --smoke
//   .scratch/node/bin/node .ultramath/smy30sq63/m16/scripts/qa10.mjs --all --with-hub
//        --tag=r9base_ --json-out=audits/qa_r10_base.json
//   ... --all --with-hub --with-sites     # + night_site_n/s/e/w (R10 six-view targets)
//   ... --shots=night_start,show_hub,bolt_start,storm_start
//   ... --url=http://127.0.0.1:5173   (default: probe 5173, else own server on a free port)
//   ... --eval='__RSB.env.tune.fogScale=1.2'   JS injected before capture (each shot)
//   ... --boot-eval='...'                      JS injected once right after start
//   ... --frames=6 --dt=0.05 --wait=600        render steps per shot / step dt / settle ms
//   ... --pin-time=2.0   pin env.sky.mat.uniforms.uTime (wrap sky.setSun's time arg); <0 = off
//   ... --fps-samples=4 --fps-interval=1000    pre-freeze rAF fps samples (0 = off)
//   ... --no-stats --json-out=audits/x.json --tag=r10_
//   ... --cap=pixels|cdp   readPixels (default, fast) or Page.captureScreenshot (slow, DOM overlay)
//   ... --server=own       skip the 5173 probe and always spawn a private tools/serve.py
//   ... --strict-r9   force the R9-surface assertions even if no R9 marker is present
//   ... --no-show / --no-bolt   drop show_hub / bolt_start from --all
//
// Exit code: 0 = every assertion pass/warn/skip, 1 = at least one fail,
//            2 = harness / boot failure, 3 = refused (another qa10 Chrome alive).
//
// Shots (all use m13's standard viewpoints, photo mode, fov 55):
//   night_start  dayT 0.02  photo  start view: warp(−22,−33.6 → face 78,−33.6, ±4)
//   night_hub    dayT 0.02  photo  hub view:   warp(0,0 → face 0,−100, ±4)
//   night_site_n/s/e/w  dayT 0.02 photo  the other four standard viewpoints
//   day_start    dayT 0.5   photo  start view (dayF=1, nightF=0, duskF=0)
//   dusk_start   dayT 0.74  photo  start view (duskF≈1)
//   bolt_start   dayT 0.02  photo  start view, thunder.trigger(1) + peak-frame scan
//                                    (frames=2 dt=0.002, capture ≈2 ms after the peak)
//   show_hub     dayT 0.02  photo  hub view, nightShow.trigger() + 6 s update-only
//                                    advance (sky.uShow > 0 at capture)
//   storm_start  dayT 0.02  photo  start view, startStorm() + pinStorm('front', −80)
//                                    (stormF≈0.93, fog ≈0.025 — same as m13's base_storm_start)
//   --storm-standoff=N overrides the pin standoff (150 = wall framed 150 m ahead, stormF 0)
//
// --smoke = night_start, day_start, night_hub
// --all   = night_start [,night_hub] [,night_site_*] day_start dusk_start bolt_start
//           show_hub storm_start   (--with-hub / --with-sites insert the optional ones)
//
// Every photo shot is posed by photoPose (the photo(true) orbit: yaw=phys.yaw,
// pitch 0.22, dist 8, fov 55 — same formula as updatePhotoCam) so the camera
// sits at the clear 8 m orbit from frame 1 instead of lerping through a prop
// ~5-7 m ahead of the START spawn.

import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const REPO = path.resolve(OUT, '../../..');
const PREVIEWS = path.join(OUT, 'previews');
const AUDITS = path.join(OUT, 'audits');
const CHROME = path.join(REPO, '.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell');
const LOCK = path.join(AUDITS, '.qa10.chrome.lock');
const STATS_PY = path.join(HERE, 'qa_stats.py');

// ── CLI ──────────────────────────────────────────────────────────────────────
const argv = process.argv.slice(2);
const opt = {};
for (const a of argv) {
  const m = /^--([^=]+)(?:=(.*))?$/.exec(a);
  if (m) opt[m[1]] = m[2] === undefined ? true : m[2];
  else opt._ = (opt._ || []).concat(a);
}

// Standard viewpoints = m13's R8 baseline (/ s my2ic203 m16 Blender preview set):
// the photo camera sits at rover + dir(face)·cos(0.22)·8 and looks back at the
// rover, so the scene behind the rover lies along `forward`; warp face = pos −
// forward·100 keeps the ±4 m legal-stance search from tilting the heading.
//   start: pos (−22,−33.6), forward (−1,0) → face (78,−33.6)
//   hub:   pos (0,0),        forward (0,1)  → face (0,−100)
const START_VIEW = [-22, -33.6, 78, -33.6, 4];
const HUB_VIEW = [0, 0, 0, -100, 4];
const SITE_N = [0, -175, 0, -75, 4];
const SITE_S = [0, 175, 0, 75, 4];
const SITE_E = [175, 0, 75, 0, 4];
const SITE_W = [-175, 0, -75, 0, 4];
const SHOTS = {
  night_start: { day: 0.02, photo: true, warp: START_VIEW, desc: 'night · start view (−22,−33.6)→−X (m13 standard)' },
  night_hub: { day: 0.02, photo: true, warp: HUB_VIEW, desc: 'night · hub view (0,0)→+Z (m13 standard)' },
  night_site_n: { day: 0.02, photo: true, warp: SITE_N, desc: 'night · site_n view (0,−175)→−Z (R10 six-view)' },
  night_site_s: { day: 0.02, photo: true, warp: SITE_S, desc: 'night · site_s view (0,175)→+Z (R10 six-view)' },
  night_site_e: { day: 0.02, photo: true, warp: SITE_E, desc: 'night · site_e view (175,0)→+X (R10 six-view)' },
  night_site_w: { day: 0.02, photo: true, warp: SITE_W, desc: 'night · site_w view (−175,0)→−X (R10 six-view)' },
  day_start: { day: 0.5, photo: true, warp: START_VIEW, desc: 'day noon (dayT 0.5) · start view' },
  dusk_start: { day: 0.74, photo: true, warp: START_VIEW, desc: 'dusk (dayT 0.74) · start view' },
  bolt_start: { day: 0.02, photo: true, warp: START_VIEW, frames: 2, dt: 0.002, bolt: { strength: 1.0 },
    desc: 'night · start view · thunder.trigger(1) adaptive peak scan → capture ~2 ms after peak' },
  show_hub: { day: 0.02, photo: true, warp: HUB_VIEW, show: { advance: 6.0 },
    desc: 'night · hub view · nightShow.trigger() + 6 s update-only advance (t≈6 s, sky.uShow>0)' },
  storm_start: { day: 0.02, photo: true, warp: START_VIEW, storm: true, desc: 'night storm (pinStorm front at standoff −80 → stormF≈0.93) · start view' },
};

let mode = 'smoke';
let shotIds;
if (opt.shots) { mode = 'custom'; shotIds = String(opt.shots).split(',').map(s => s.trim()).filter(Boolean); }
else if (opt.all) {
  mode = 'all';
  shotIds = ['night_start'];
  if (opt['with-hub']) shotIds.push('night_hub');
  if (opt['with-sites']) shotIds.push('night_site_n', 'night_site_s', 'night_site_e', 'night_site_w');
  shotIds.push('day_start', 'dusk_start');
  if (!opt['no-bolt']) shotIds.push('bolt_start');
  if (!opt['no-show']) shotIds.push('show_hub');
  shotIds.push('storm_start');
} else { shotIds = ['night_start', 'day_start', 'night_hub']; }
for (const id of shotIds) if (!SHOTS[id]) { console.error(`[qa10] unknown shot id "${id}" (known: ${Object.keys(SHOTS).join(', ')})`); process.exit(2); }

const W = +(opt.w || 1280), H = +(opt.h || 720);
const WAIT = +(opt.wait ?? 600);
const FRAMES = +(opt.frames || 6);
const DT = +(opt.dt || 0.05);
const STEP_GAP = +(opt['step-gap'] ?? 0);
const TIMEOUT_S = +(opt.timeout || 60);
const TAG = opt.tag ? String(opt.tag) : '';
const DO_STATS = !opt['no-stats'];
const STRICT_R9 = !!opt['strict-r9'];
const EVAL_PRE = opt.eval && opt.eval !== true ? String(opt.eval) : null;
const EVAL_BOOT = opt['boot-eval'] && opt['boot-eval'] !== true ? String(opt['boot-eval']) : null;
const JSON_OUT = path.resolve(OUT, opt['json-out'] ? String(opt['json-out']) : `audits/qa_${mode}.json`);
const CAP_MODE = opt.cap === 'cdp' ? 'cdp' : 'pixels';
const STORM_STANDOFF = +(opt['storm-standoff'] ?? -80);
const PIN_TIME = opt['pin-time'] === undefined ? 2.0 : +(opt['pin-time']); // s; <0 disables
const FPS_SAMPLES = +(opt['fps-samples'] ?? 4);       // pre-freeze rAF fps samples (0 = off)
const FPS_INTERVAL = +(opt['fps-interval'] ?? 1000);  // ms between samples

const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const sha16 = (buf) => crypto.createHash('sha256').update(buf).digest('hex').slice(0, 16);

// ── Chrome lifecycle (one instance, one process group, always killed) ────────
let chromeProc = null;
let lockHeld = false;
let srvSelf = null;
function acquireLock() {
  fs.mkdirSync(AUDITS, { recursive: true });
  try {
    const pid = parseInt(fs.readFileSync(LOCK, 'utf8').trim(), 10);
    if (pid && pid !== process.pid) {
      let alive = false;
      try { process.kill(pid, 0); alive = true; } catch {}
      if (alive) {
        console.error(`[qa10] REFUSED: another qa10 Chrome is alive (lock pid ${pid}, ${LOCK}). One instance at a time.`);
        process.exit(3);
      }
    }
  } catch {}
  fs.writeFileSync(LOCK, String(process.pid) + '\n');
  lockHeld = true;
}
function releaseLock() {
  if (!lockHeld) return;
  try { if (fs.readFileSync(LOCK, 'utf8').trim() === String(process.pid)) fs.unlinkSync(LOCK); } catch {}
  lockHeld = false;
}
function killChrome() {
  const p = chromeProc;
  if (!p) return;
  chromeProc = null;
  try { process.kill(-p.pid, 'SIGKILL'); } catch {}
  try { p.kill('SIGKILL'); } catch {}
}
function cleanup() {
  killChrome();
  releaseLock();
  if (srvSelf) { try { process.kill(-srvSelf.pid, 'SIGKILL'); } catch {} srvSelf = null; }
}
process.on('exit', cleanup);
process.on('SIGINT', () => { cleanup(); process.exit(130); });
process.on('SIGTERM', () => { cleanup(); process.exit(143); });
process.on('uncaughtException', (e) => { console.error('[qa10] uncaught:', e && e.stack || e); cleanup(); process.exit(2); });
process.on('unhandledRejection', (e) => { console.error('[qa10] unhandled:', e && e.stack || e); cleanup(); process.exit(2); });

// ── local server (reuse 5173 when already answering, else own instance) ─────
function freePort() {
  return new Promise((resolve, reject) => {
    const s = net.createServer();
    s.once('error', reject);
    s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); });
  });
}
async function ping(url, ms = 1500) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(ms) });
    if (!r.ok) return false;
    await r.arrayBuffer().catch(() => {});
    return true;
  } catch { return false; }
}
async function ensureServer() {
  if (opt.url && opt.url !== true) {
    const u = String(opt.url).replace(/\/+$/, '');
    if (!(await ping(u + '/index.html', 4000))) throw new Error(`--url ${u} is not answering /index.html`);
    return u;
  }
  const def = 'http://127.0.0.1:5173';
  if (opt.server !== 'own' && await ping(def + '/index.html')) return def;
  const port = await freePort();
  srvSelf = spawn('python3', [path.join(REPO, 'tools/serve.py'), String(port)], { cwd: REPO, stdio: 'ignore', detached: true });
  const u = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 40; i++) { if (await ping(u + '/index.html', 800)) return u; await sleep(150); }
  throw new Error('could not start tools/serve.py');
}

// ── CDP plumbing ─────────────────────────────────────────────────────────────
class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ev = { pageErrors: [], consoleErrors: [], logErrors: [], consoleWarnings: [], netFailures: [], crashed: false, dialogs: [], consoleLog: [] };
    this.ready = new Promise((res, rej) => {
      this.ws.addEventListener('open', res);
      this.ws.addEventListener('error', () => rej(new Error('ws error')));
    });
    this.ws.addEventListener('message', (mev) => {
      let m; try { m = JSON.parse(mev.data); } catch { return; }
      if (m.id && this.pending.has(m.id)) { const p = this.pending.get(m.id); this.pending.delete(m.id); p(m); return; }
      if (m.method) this.onEvent(m.method, m.params || {});
    });
  }
  onEvent(method, p) {
    const ts = Date.now();
    const push = (arr, v, cap = 80) => { if (arr.length < cap) arr.push(v); };
    if (method === 'Runtime.exceptionThrown') {
      const d = p.exceptionDetails || {};
      const ex = d.exception || {};
      push(this.ev.pageErrors, { text: String(ex.description || d.text || 'exception').slice(0, 600), url: d.url || null, line: d.lineNumber ?? null, col: d.columnNumber ?? null, ts });
    } else if (method === 'Runtime.consoleAPICalled') {
      const txt = (p.args || []).map(a => (a.value !== undefined ? String(a.value) : (a.description || a.type || '?'))).join(' ').slice(0, 600);
      const rec = { type: p.type, text: txt, ts };
      if (p.type === 'error') push(this.ev.consoleErrors, rec);
      else if (p.type === 'warning' || p.type === 'warn') push(this.ev.consoleWarnings, rec);
      push(this.ev.consoleLog, rec, 40);
    } else if (method === 'Log.entryAdded') {
      const e = p.entry || {};
      if (e.level === 'error') push(this.ev.logErrors, { source: e.source || null, text: String(e.text || '').slice(0, 600), url: e.url || null, ts });
      else if (e.level === 'warning') push(this.ev.consoleWarnings, { source: e.source || null, text: String(e.text || '').slice(0, 400), ts });
    } else if (method === 'Network.responseReceived') {
      const r = p.response || {};
      if (typeof r.status === 'number' && r.status >= 400) push(this.ev.netFailures, { url: String(r.url || '').slice(0, 240), status: r.status, ts });
    } else if (method === 'Network.loadingFailed') {
      if (!p.canceled && p.errorText && p.errorText !== 'net::ERR_ABORTED') push(this.ev.netFailures, { url: String(p.requestId || ''), error: p.errorText, ts });
    } else if (method === 'Inspector.targetCrashed') {
      this.ev.crashed = true;
    } else if (method === 'Page.javascriptDialogOpening') {
      push(this.ev.dialogs, { type: p.type, message: p.message, ts });
    }
  }
  send(method, params = {}, timeoutMs = 30000) {
    return new Promise((resolve, reject) => {
      const i = ++this.id;
      const timer = setTimeout(() => { if (this.pending.has(i)) { this.pending.delete(i); reject(new Error(`CDP timeout ${method}`)); } }, timeoutMs);
      this.pending.set(i, (m) => { clearTimeout(timer); resolve(m); });
      try { this.ws.send(JSON.stringify({ id: i, method, params })); } catch (e) { clearTimeout(timer); reject(e); }
    });
  }
  async eval(expression, timeoutMs = 30000) {
    const r = await this.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, timeoutMs);
    if (r.error) return { ok: false, error: r.error.message || JSON.stringify(r.error) };
    const res = r.result || {};
    if (res.exceptionDetails) {
      const d = res.exceptionDetails;
      return { ok: false, error: String(d.exception?.description || d.text || 'exception').slice(0, 500) };
    }
    const v = res.result ? res.result.value : undefined;
    return { ok: true, value: v === undefined ? null : v };
  }
  close() { try { this.ws.close(); } catch {} }
}

// ── in-page probe (serialised straight into the page) ───────────────────────
// frames = number of __RSB.shootFrame() steps the harness ran since it reset
// renderer.info (autoReset=false); the probe divides the accumulated census by
// it, then restores autoReset.
function probeInPage(frames) {
  const R = window.__RSB;
  const out = { t: Math.round(performance.now()), href: location.href };
  if (!R) { out.error = 'no __RSB'; return out; }
  const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
  const safe = (v) => { try { return JSON.parse(JSON.stringify(v)); } catch (e) { return { __jsonError: String(e) }; } };
  const call = (name) => { try { const v = R[name]; return typeof v === 'function' ? v() : v; } catch (e) { return { __err: String(e) }; } };
  function scan(obj, prefix, bad, depth, seen) {
    depth = depth || 0; seen = seen || new WeakSet();
    if (obj === null || obj === undefined) return;
    const t = typeof obj;
    if (t === 'number') { if (!Number.isFinite(obj)) bad.push(prefix); return; }
    if (t !== 'object') return;
    if (depth > 5 || seen.has(obj)) return;
    seen.add(obj);
    if (Array.isArray(obj)) {
      for (let i = 0; i < obj.length && i < 600; i++) scan(obj[i], prefix + '[' + i + ']', bad, depth + 1, seen);
      return;
    }
    const keys = Object.keys(obj);
    for (let i = 0; i < keys.length && i < 256; i++) {
      const k = keys[i];
      let v; try { v = obj[k]; } catch (e) { continue; }
      scan(v, prefix ? prefix + '.' + k : k, bad, depth + 1, seen);
    }
  }

  // __RSB.state
  let st = null; try { st = R.state || null; } catch (e) {}
  out.state = st ? safe(st) : null;
  const stateBad = []; scan(st, 'state', stateBad); out.stateBad = stateBad;

  // env (R.env() is a method in R8; tolerate a property in R9)
  const env = call('env');
  out.env = null;
  if (env && typeof env === 'object' && !env.__err) {
    const es = env.state || {};
    out.env = {
      state: safe({ dayF: es.dayF, nightF: es.nightF, duskF: es.duskF, stormF: es.stormF, clock: es.clock,
        stormPhase: es.stormPhase, stormAmp: es.stormAmp, stormGust: es.stormGust, stormLoad: es.stormLoad, sunShade: es.sunShade }),
      stateKeys: Object.keys(es).length,
      fog: env.fog ? { density: isNum(env.fog.density) ? env.fog.density : null, color: env.fog.color ? [env.fog.color.r, env.fog.color.g, env.fog.color.b] : null } : null,
      tune: env.tune && typeof env.tune === 'object' ? safe(env.tune) : null,
      flash: isNum(env.flash) ? env.flash : null,
      hasUpdate: typeof env.update === 'function',
    };
  }

  // __RSB.neon() counts
  const neon = call('neon');
  const neonBad = [], neonNulls = [];
  if (neon && typeof neon === 'object' && !neon.__err) {
    for (const k of Object.keys(neon)) {
      if (neon[k] === null || neon[k] === undefined) neonNulls.push(k);
      else scan(neon[k], 'neon.' + k, neonBad);
    }
    out.neon = { keys: Object.keys(neon), nulls: neonNulls, bad: neonBad, counts: safe(neon) };
  } else {
    out.neon = { keys: [], nulls: neonNulls, bad: neonBad, counts: null, error: neon && neon.__err || 'neon() missing' };
  }

  // sky uniforms (env.sky.mat.uniforms)
  const sky = env && env.sky ? env.sky : null;
  const su = sky && sky.mat && sky.mat.uniforms ? sky.mat.uniforms : null;
  out.sky = su ? {
    hasMat: true,
    uniforms: Object.fromEntries(['uSunDir', 'uDay', 'uDayRaw', 'uStorm', 'uTime', 'uMoonDir', 'uMoonF', 'uGlowW', 'uShow', 'uFlash'].map(k => [k, !!su[k]])),
    values: Object.fromEntries(['uGlowW', 'uShow', 'uFlash', 'uDay', 'uDayRaw', 'uStorm', 'uTime', 'uMoonF'].map(k => [k, su[k] && isNum(su[k].value) ? su[k].value : null])),
    keys: Object.keys(su).sort(),
    numericKeys: Object.keys(su).filter(k => su[k] && isNum(su[k].value)).sort(),
  } : { hasMat: false, uniforms: {}, values: {}, keys: [], numericKeys: [] };

  // post (R.post() is a method in R8)
  const post = call('post');
  out.post = null;
  if (post && typeof post === 'object' && !post.__err) {
    const fu = post.final && post.final.uniforms ? post.final.uniforms : null;
    const keys = ['uCyberAna', 'uAnaStrength', 'uStarAmt', 'uStarW', 'uAnaW', 'uRainLensW', 'uNight', 'uStorm', 'uFlash', 'uTime', 'uCA', 'uRes'];
    const un = {};
    if (fu) for (const k of keys) {
      const raw = fu[k] ? fu[k].value : undefined;
      un[k] = isNum(raw) ? raw : (raw && typeof raw === 'object' ? safe(raw) : null);
    }
    out.post = {
      hasFinal: !!fu, uniforms: un,
      bloom: post.bloom ? { strength: isNum(post.bloom.strength) ? post.bloom.strength : null, threshold: isNum(post.bloom.threshold) ? post.bloom.threshold : null } : null,
      hasComposer: !!post.composer,
      uniformKeys: fu ? Object.keys(fu).sort() : [],
    };
  }

  // renderer (R8 __RSB has no renderer key -> reach it through post.composer.renderer)
  let rn = null;
  try { rn = post && post.composer ? post.composer.renderer : null; } catch (e) {}
  if (!rn) { try { rn = R.renderer || null; } catch (e) {} }
  if (rn && typeof rn === 'object') {
    const info = rn.info || {};
    const r = info.render || {};
    let pr = null; try { pr = rn.getPixelRatio(); } catch (e) {}
    const cv = rn.domElement || {};
    out.renderer = {
      calls: isNum(r.calls) && frames > 0 ? Math.round(r.calls / frames) : (isNum(r.calls) ? r.calls : null),
      triangles: isNum(r.triangles) && frames > 0 ? Math.round(r.triangles / frames) : (isNum(r.triangles) ? r.triangles : null),
      points: isNum(r.points) && frames > 0 ? Math.round(r.points / frames) : null,
      lines: isNum(r.lines) && frames > 0 ? Math.round(r.lines / frames) : null,
      censusFrames: frames,
      frame: isNum(r.frame) ? r.frame : null,
      pixelRatio: isNum(pr) ? pr : null,
      size: [cv.width || null, cv.height || null],
      memory: info.memory ? { geometries: info.memory.geometries, textures: info.memory.textures } : null,
      via: post && post.composer && post.composer.renderer ? 'post.composer.renderer' : 'R.renderer',
    };
    try { if (info) { info.autoReset = true; if (typeof info.reset === 'function') info.reset(); } } catch (e) {}
  } else out.renderer = null;

  // neon_life / sky_holo / megacity handles (megacity() in R8 returns only {stats,missing})
  const life = call('neonLife'), holo = call('skyHolo'), mc = call('megacity');
  out.life = life && typeof life === 'object' && !life.__err ? { counts: safe(life.counts || null), hasSetShow: typeof life.setShow === 'function', tune: life.tune && typeof life.tune === 'object' ? safe(life.tune) : null } : null;
  out.holo = holo && typeof holo === 'object' && !holo.__err ? { counts: safe(holo.counts || null), hasSetShow: typeof holo.setShow === 'function', tune: holo.tune && typeof holo.tune === 'object' ? safe(holo.tune) : null } : null;
  out.megacity = null;
  if (mc && typeof mc === 'object' && !mc.__err) {
    const s2 = mc.stats || {};
    let mg = null;
    if (mc.materialGroups && typeof mc.materialGroups === 'object') {
      mg = {};
      for (const k of Object.keys(mc.materialGroups)) mg[k] = Array.isArray(mc.materialGroups[k]) ? mc.materialGroups[k].length : -1;
    }
    out.megacity = {
      keys: Object.keys(mc),
      instances: isNum(s2.instances) ? s2.instances : null, draws: isNum(s2.draws) ? s2.draws : null,
      tris: isNum(s2.tris) ? s2.tris : null, missing: safe(mc.missing || []),
      statsShowArrays: s2.showArrays !== undefined ? safe(s2.showArrays) : null,
      statsCrown: s2.crown !== undefined ? safe(s2.crown) : null,
      statsKeys: Object.keys(s2).sort(),
      hasShowMounts: Array.isArray(mc.showMounts), showMounts: Array.isArray(mc.showMounts) ? mc.showMounts.length : null,
      crownMounts: Array.isArray(mc.showMounts) ? mc.showMounts.filter(m => m && m.crown).length : 0,
      hasAnchors: Array.isArray(mc.anchors), anchors: Array.isArray(mc.anchors) ? mc.anchors.length : null,
      materialGroups: mg,
    };
  }

  // R9/R10 module handles that may or may not be exposed on __RSB
  out.handles = {};
  const CAND = ['nightShow', 'nightAudio', 'thunder', 'thunderLightning', 'lightning', 'wetGround', 'wet', 'showBeams'];
  for (const k of CAND) {
    try {
      const raw = R[k];
      if (raw === undefined || raw === null) continue;
      const v = typeof raw === 'function' ? raw() : raw;
      if (!v || typeof v !== 'object') { out.handles[k] = { scalar: safe(v) }; continue; }
      const h = {};
      if (typeof v.setShow === 'function') h.setShow = true;
      if (typeof v.update === 'function') h.update = true;
      if (typeof v.trigger === 'function') h.trigger = true;
      if (typeof v.thunder === 'function') h.thunder = true;
      if (typeof v.showCue === 'function') h.showCue = true;
      if (typeof v.dispose === 'function') h.dispose = true;
      if (typeof v.setPixelRatio === 'function') h.setPixelRatio = true;
      if (typeof v.resize === 'function') h.resize = true;
      if (isNum(v.flash)) h.flash = v.flash;
      if (v.state && typeof v.state === 'object') h.state = safe({ active: v.state.active, phase: v.state.phase, level: v.state.level, t: v.state.t, cycle: v.state.cycle, enabled: v.state.enabled,
        program: v.state.program === undefined ? null : v.state.program, pre: v.state.pre === undefined ? null : v.state.pre });
      if (v.counts && typeof v.counts === 'object') h.counts = safe(v.counts);
      if (v.tune && typeof v.tune === 'object') h.tune = safe(v.tune);
      if (v.uniforms && typeof v.uniforms === 'object') {
        // R9/R10 handles may expose uniforms as an object (wet/thunder) or as an array of
        // uniform-bags (m11 show_beams returns uniforms: [U], U = material.uniforms).
        const uList = Array.isArray(v.uniforms) ? v.uniforms : [v.uniforms];
        const uo = {};
        for (const U of uList) {
          if (!U || typeof U !== 'object') continue;
          for (const uk of ['uShow', 'uShowPh', 'uNight', 'uStorm', 'uLevel', 'uTime', 'uPhase']) {
            const rawU = U[uk];
            if (rawU && isNum(rawU.value)) uo[uk] = +rawU.value.toFixed(5);
          }
        }
        if (Object.keys(uo).length) h.uniforms = uo;
      }
      if (k === 'showBeams' && typeof v.probe === 'function') {
        try {
          const pr = v.probe();
          if (pr && typeof pr === 'object') {
            const pc = pr.counts && typeof pr.counts === 'object' ? safe(pr.counts) : null;
            const pu = pr.uniforms && typeof pr.uniforms === 'object' ? safe(pr.uniforms) : null;
            h.probe = { counts: pc, uniforms: pu, poses: Array.isArray(pr.poses) ? pr.poses.length : null };
          }
        } catch (e) { h.probeError = String(e); }
      }
      if (v.group && typeof v.group === 'object') { h.groupVisible = !!v.group.visible; h.children = Array.isArray(v.group.children) ? v.group.children.length : null; }
      out.handles[k] = h;
    } catch (e) { out.handles[k] = { error: String(e) }; }
  }
  out.apiKeys = Object.keys(R).filter(k => /night|thunder|wet|lightning|show|audio/i.test(k));

  // scene census: named R9 objects + ShaderMaterial uniform fingerprints
  // (finds the weather/rain material by its uWind+uLevel pair even though R8
  // does not expose the module handle on __RSB).
  const sceneNames = [];
  const shaderHits = [];
  let shaderTotal = 0, meshTotal = 0;
  try {
    const sc = call('scene');
    if (sc && typeof sc.traverse === 'function') {
      const MK = ['uWind', 'uLevel', 'uNight', 'uDusk', 'uDay', 'uStorm', 'uWet', 'uWetness', 'uRefl', 'uRipple', 'uSplash', 'uShow', 'uFlash', 'uRain', 'uGroundAt', 'uTime'];
      sc.traverse(o => {
        if (o.isMesh || o.isPoints || o.isLine || o.isSprite) meshTotal++;
        const nm = o.name || '';
        if (nm && sceneNames.length < 30 && /(wet_?ground|thunder|lightning|night_?show|splash|show_?array|beam_pod|ring_emitter|holo_lens|laser_mast)/i.test(nm)) {
          sceneNames.push({ name: nm, type: o.type, visible: !!o.visible });
        }
        if (!o.material) return;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (!m || !m.uniforms) continue;
          const keys = [];
          for (const k of MK) if (m.uniforms[k] !== undefined) keys.push(k);
          if (!keys.length) continue;
          shaderTotal++;
          if (shaderHits.length >= 48) continue;
          const uv = (k) => (m.uniforms[k] && isNum(m.uniforms[k].value)) ? m.uniforms[k].value : null;
          let pv = null; try { pv = o.parent ? !!o.parent.visible : null; } catch (e) {}
          shaderHits.push({
            name: nm, type: o.type, visible: !!o.visible, parentVisible: pv,
            keys, uLevel: uv('uLevel'), uNight: uv('uNight'), uStorm: uv('uStorm'), uShow: uv('uShow'),
            matName: m.name || '', matType: m.type || '',
          });
        }
      });
    }
  } catch (e) { out.sceneScanError = String(e); }
  out.sceneNames = sceneNames;
  out.sceneMeshTotal = meshTotal;
  out.shaderCensus = { total: shaderTotal, hits: shaderHits };
  out.rain = shaderHits.find(h => h.keys.includes('uWind') && h.keys.includes('uLevel')) || null;
  out.wetShaders = shaderHits.filter(h => h.keys.some(k => /wet|refl|ripple/i.test(k))).slice(0, 6);
  out.splashShaders = shaderHits.filter(h => h.keys.includes('uSplash') || h.keys.includes('uGroundAt')).slice(0, 6);
  out.showShaders = shaderHits.filter(h => h.keys.includes('uShow')).slice(0, 6);

  // R9 marker map. Core markers are reachable through R8-style dev-api
  // (env(), post(), env.sky.mat.uniforms, neon().weather); handle markers need
  // the integrated dev-api to expose the module object.
  const fu2 = post && post.final && post.final.uniforms ? post.final.uniforms : null;
  const core = {
    envTune: !!(env && env.tune && typeof env.tune === 'object'),
    envFlash: !!(env && typeof env.flash === 'number'),
    skyGlowW: !!(su && su.uGlowW),
    skyShow: !!(su && su.uShow),
    skyFlash: !!(su && su.uFlash),
    postAnaW: !!(fu2 && fu2.uAnaW),
    postStarW: !!(fu2 && fu2.uStarW),
    postRainLensW: !!(fu2 && fu2.uRainLensW),
    weatherSplashes: !!(neon && neon.weather && typeof neon.weather === 'object' && Object.prototype.hasOwnProperty.call(neon.weather, 'splashes')),
  };
  const handles = {
    lifeSetShow: !!(life && typeof life === 'object' && typeof life.setShow === 'function'),
    holoSetShow: !!(holo && typeof holo === 'object' && typeof holo.setShow === 'function'),
    mcShowMounts: !!(mc && typeof mc === 'object' && Array.isArray(mc.showMounts)),
    mcAnchors: !!(mc && typeof mc === 'object' && Array.isArray(mc.anchors)),
    mcMaterialGroups: !!(mc && typeof mc === 'object' && mc.materialGroups && typeof mc.materialGroups === 'object'),
  };
  out.markers = { ...core, ...handles };
  out.r9core = Object.values(core).some(Boolean);
  out.r9 = out.r9core || Object.values(handles).some(Boolean);
  return out;
}
const probeExpr = (n) => `(${probeInPage.toString()})(${n})`;

const BOOT_EXPR = `(() => { const r = window.__RSB; const b = document.getElementById('start-btn'); const rl = document.getElementById('reload');
  const ld = document.getElementById('loader');
  return { hasR: !!r, hasState: !!(r && r.state), btn: !!(b && b.offsetParent !== null), started: !!(r && r.state && r.state.started),
    bootErr: window.__BOOT_ERR ? String(window.__BOOT_ERR) : null, reloadShown: !!(rl && rl.hidden === false),
    loader: ld ? ld.className : null, loadText: (document.getElementById('load-text') || {}).textContent || null }; })()`;

// ── PIL stats ────────────────────────────────────────────────────────────────
function pilStats(file) {
  const r = spawnSync('python3', [STATS_PY, file, '--compact'], { cwd: OUT, encoding: 'utf8', env: { ...process.env, PYTHONHASHSEED: '0' }, timeout: 60000 });
  if (r.status !== 0) return { error: String(r.stderr || '').slice(0, 300) || `exit ${r.status}` };
  try { const j = JSON.parse(r.stdout); return j[0] || { error: 'empty stats' }; } catch (e) { return { error: String(e) }; }
}

// ── assertions bookkeeping ───────────────────────────────────────────────────
const assertions = [];
function A(id, status, detail) { assertions.push({ id, status, detail: detail === undefined ? '' : String(detail) }); }
const short = (v, n = 160) => { const s = typeof v === 'string' ? v : JSON.stringify(v); return s && s.length > n ? s.slice(0, n) + '…' : s; };
const listTxt = (arr, n = 3) => (arr || []).slice(0, n).map(x => short(x, 180)).join(' | ') + ((arr || []).length > n ? ` …(+${arr.length - n})` : '');

function rainState(probe) {
  const rain = probe.rain;
  const wc = probe.neon && probe.neon.counts && probe.neon.counts.weather;
  const drops = wc && typeof wc.rainDrops === 'number' ? wc.rainDrops : null;
  const splashes = wc && typeof wc.splashes === 'number' ? wc.splashes : null;
  const activeDraws = wc && typeof wc.activeDraws === 'number' ? wc.activeDraws : null;
  const lvl = rain && typeof rain.uLevel === 'number' ? rain.uLevel : null;
  const vis = rain ? (rain.visible && rain.parentVisible !== false) : null;
  let on = null, how = 'none';
  if (lvl !== null) { on = lvl > 0.05; how = 'uLevel'; }
  else if (vis !== null) { on = vis; how = 'visible'; }
  else if (activeDraws !== null && drops !== null && drops > 0) { on = activeDraws > 0; how = 'activeDraws(includes embers)'; }
  return { on, how, lvl, vis, drops, splashes, activeDraws };
}

async function main() {
  const t0 = Date.now();
  acquireLock();
  const url = await ensureServer();
  console.log(`[qa10] mode=${mode} shots=${shotIds.join(',')} url=${url} viewport=${W}x${H} frames=${FRAMES} dt=${DT} wait=${WAIT}ms tag=${TAG || '-'}`);

  const tree = {};
  for (const rel of ['src/main.js', 'src/core/dev-api.js', 'src/fx/neon_weather.js', 'src/world/environment.js', 'src/world/sky.js', 'src/fx/post.js', 'src/fx/neon_life.js', 'src/fx/sky_holo.js', 'src/world/megacity.js',
    'src/fx/night_show.js', 'src/fx/thunder_lightning.js', 'src/fx/wet_ground.js', 'src/audio/night_audio.js', 'src/fx/show_beams.js']) {
    try { tree[rel] = sha16(fs.readFileSync(path.join(REPO, rel))); } catch { tree[rel] = null; }
  }
  // R10 m11 show_beams module presence (ESM module file on disk, independent of __RSB exposure).
  // Only import when the file exists: a dynamic import of a missing file would itself fire a
  // 404 Network event and falsely fail network-clean on the R9 baseline tree.
  const showBeamsFile = path.join(REPO, 'src/fx/show_beams.js');
  const showBeamsExists = fs.existsSync(showBeamsFile);
  // (R10 coordinator fix: the module probe used to run before Chrome/CDP existed; it now runs
  //  right after the cold boot, when the page origin can resolve /src/fx/show_beams.js.)
  let modProbe = null;

  const dbgPort = await freePort();
  const args = ['--no-sandbox', `--remote-debugging-port=${dbgPort}`, '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
    '--ignore-gpu-blocklist', `--window-size=${W},${H}`, '--mute-audio', '--disable-dev-shm-usage', '--hide-scrollbars', 'about:blank'];
  let chromeErr = '';
  chromeProc = spawn(CHROME, args, { stdio: ['ignore', 'pipe', 'pipe'], detached: true });
  chromeProc.stderr.on('data', d => { chromeErr = (chromeErr + d).slice(-4000); });

  let wsUrl = null;
  for (let i = 0; i < 80; i++) {
    try {
      const j = await (await fetch(`http://127.0.0.1:${dbgPort}/json/list`, { signal: AbortSignal.timeout(1000) })).json();
      const p = j.find(t => t.type === 'page');
      if (p && p.webSocketDebuggerUrl) { wsUrl = p.webSocketDebuggerUrl; break; }
    } catch {}
    await sleep(200);
  }
  if (!wsUrl) throw new Error('devtools timeout: ' + chromeErr.slice(-400));
  let chromeVersion = null;
  try { chromeVersion = (await (await fetch(`http://127.0.0.1:${dbgPort}/json/version`, { signal: AbortSignal.timeout(1500) })).json())['Browser']; } catch {}

  const cdp = new CDP(wsUrl);
  await cdp.ready;
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Log.enable');
  await cdp.send('Network.enable');
  try { await cdp.send('Inspector.enable'); } catch {}
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });

  // ── cold boot ──────────────────────────────────────────────────────────────
  const tNav = Date.now();
  const nav = await cdp.send('Page.navigate', { url: `${url}/index.html` });
  if (nav.error) throw new Error('navigate: ' + (nav.error.message || JSON.stringify(nav.error)));
  let bootInfo = null;
  const pollMs = 200, maxPolls = Math.ceil((TIMEOUT_S * 1000) / pollMs);
  for (let i = 0; i < maxPolls; i++) {
    const r = await cdp.eval(BOOT_EXPR);
    if (!r.ok) { await sleep(pollMs); continue; }
    const b = r.value || {};
    if (b.bootErr || b.reloadShown) { bootInfo = b; bootInfo.failed = true; break; }
    if (b.hasR && b.hasState && b.btn && !b.started) { bootInfo = b; break; }
    await sleep(pollMs);
  }
  const bootWallMs = Date.now() - tNav;
  if (!bootInfo || bootInfo.failed) {
    console.error(`[qa10] BOOT FAILED after ${bootWallMs}ms:`, short(bootInfo), 'pageErrors:', listTxt(cdp.ev.pageErrors), 'consoleErrors:', listTxt(cdp.ev.consoleErrors));
    throw new Error(`boot failed (${bootWallMs}ms) ${short(bootInfo)}`);
  }
  console.log(`[qa10] menu ready in ${bootWallMs}ms (loader=${bootInfo.loader})`);
  // R10 m11 module probe (dynamic import of the shipped module; run on the booted page origin).
  if (showBeamsExists) {
    const modProbeRes = await cdp.eval(`import('/src/fx/show_beams.js').then(m => ({ ok: true, keys: Object.keys(m).sort(), hasFactory: typeof m.createShowBeams === 'function' })).catch(e => ({ ok: false, error: String(e && e.message || e) }))`);
    modProbe = modProbeRes.ok ? modProbeRes.value : { ok: false, error: String(modProbeRes.error || 'eval failed') };
  } else {
    modProbe = { ok: false, absent: true, error: 'src/fx/show_beams.js not in tree' };
  }
  console.log(`[qa10] show_beams module probe: ${modProbe.ok ? 'present ' + short(modProbe.keys) : 'absent (' + short(modProbe.error, 80) + ')'}`);

  // click start
  const tClick = Date.now();
  const click = await cdp.eval(`(() => { const b = document.getElementById('start-btn'); if (!b) return 'no-btn'; b.click(); return 'clicked'; })()`);
  if (!click.ok || click.value !== 'clicked') throw new Error('start click failed: ' + short(click));
  let started = false;
  for (let i = 0; i < maxPolls; i++) {
    const r = await cdp.eval(`(() => { const r = window.__RSB; const rl = document.getElementById('reload'); return { started: !!(r && r.state && r.state.started), reload: !!(rl && rl.hidden === false), bootErr: window.__BOOT_ERR ? String(window.__BOOT_ERR) : null }; })()`);
    if (r.ok && r.value && r.value.started) { started = true; break; }
    if (r.ok && r.value && (r.value.reload || r.value.bootErr)) break;
    await sleep(pollMs);
  }
  const startWallMs = Date.now() - tClick;
  const totalMs = Date.now() - tNav;
  const stateAfterStart = await cdp.eval(`(() => { const r = window.__RSB; if (!r) return null; try { const s = r.state; return { bootMs: s.bootMs, started: s.started, quality: s.quality, fps: s.fps }; } catch (e) { return { err: String(e) }; } })()`);
  const pageBootMs = stateAfterStart.ok && stateAfterStart.value ? stateAfterStart.value.bootMs : null;
  console.log(`[qa10] start ${started ? 'ok' : 'FAILED'} in ${startWallMs}ms (total ${totalMs}ms, state.bootMs=${pageBootMs}, quality=${stateAfterStart.value && stateAfterStart.value.quality})`);
  if (!started) throw new Error('start failed (state.started never became true)');
  await sleep(250);

  // ── pre-freeze fps sampling on the live rAF loop ────────────────────────────
  const fpsSeries = [];
  if (FPS_SAMPLES > 0) {
    for (let i = 0; i < FPS_SAMPLES; i++) {
      await sleep(FPS_INTERVAL);
      const r = await cdp.eval(`(() => { try { const s = window.__RSB.state; return typeof s.fps === 'number' && Number.isFinite(s.fps) ? s.fps : null; } catch (e) { return null; } })()`);
      if (r.ok && typeof r.value === 'number') fpsSeries.push(+r.value.toFixed(2));
    }
  }
  const fpsStats = fpsSeries.length ? { n: fpsSeries.length, series: fpsSeries, min: Math.min(...fpsSeries), max: Math.max(...fpsSeries), mean: +(fpsSeries.reduce((a, b) => a + b, 0) / fpsSeries.length).toFixed(2) } : null;
  console.log(`[qa10] fps samples (pre-freeze rAF, quality=${stateAfterStart.value && stateAfterStart.value.quality}): ${fpsSeries.join(', ') || 'none'}`);
  A('fps-sampled', fpsStats ? 'pass' : 'warn', fpsStats ? `rAF fps samples n=${fpsStats.n} min=${fpsStats.min} max=${fpsStats.max} mean=${fpsStats.mean} (SwiftShader ${stateAfterStart.value && stateAfterStart.value.quality})` : 'no fps samples collected');

  // Freeze the game's rAF loop: from here every rendered frame is an explicit
  // __RSB.shootFrame(dt) call (deterministic, no SwiftShader readback starvation).
  const freeze = await cdp.eval(`(() => { try { const p = window.__RSB.post(); const rn = p && p.composer ? p.composer.renderer : null; if (!rn) return { ok: false, why: 'no renderer' }; rn.setAnimationLoop(null); return { ok: true, frame: rn.info.render.frame }; } catch (e) { return { ok: false, why: String(e) }; } })()`);
  console.log(`[qa10] rAF freeze: ${freeze.ok ? 'ok frame=' + freeze.value.frame : 'FAILED ' + short(freeze.error || freeze.value)}`);
  A('raf-freeze', freeze.ok ? 'pass' : 'warn', freeze.ok ? `setAnimationLoop(null) at renderer frame ${freeze.value.frame}` : short(freeze.error || freeze.value));

  if (PIN_TIME >= 0) {
    // Pin the sky shader's uTime: star twinkle (sin 2.8·t), meteors, beacon
    // pulses and aurora rays all read uTime = sim elapsed, and without a pin
    // the same hub frame varied mean 108.3 @ uTime 1.42 vs 89.2 @ uTime 1.78.
    // __RSB has no elapsed setter (ctx.elapsed is read-only through dev-api),
    // so wrap env.sky.setSun and force its `time` argument (signature kept by
    // sky v3: setSun(dir, day, storm, time, moonDir, moonF, dayRaw)).
    const pin = await cdp.eval(`(() => { try { const env = window.__RSB.env(); const sky = env && env.sky; if (!sky || typeof sky.setSun !== 'function') return { ok: false, why: 'env.sky.setSun missing' }; if (sky.__qa10pin !== undefined) return { ok: true, already: sky.__qa10pin }; const orig = sky.setSun.bind(sky); sky.setSun = function (dir, day, storm, time, moonDir, moonF, dayRaw) { return orig(dir, day, storm, ${PIN_TIME}, moonDir, moonF, dayRaw); }; sky.__qa10pin = ${PIN_TIME}; return { ok: true, pinned: ${PIN_TIME} }; } catch (e) { return { ok: false, why: String(e) }; } })()`);
    const pinOk = pin.ok && pin.value && pin.value.ok;
    console.log(`[qa10] pin-time: ${pinOk ? 'sky.setSun uTime=' + PIN_TIME + 's' : 'FAILED ' + short(pin.error || pin.value)}`);
    A('pin-time', pinOk ? 'pass' : 'warn', pinOk ? `sky.setSun time pinned to ${PIN_TIME}s (sky uTime fixed; <0 disables)` : short(pin.error || pin.value));
  }

  if (EVAL_BOOT) {
    const r = await cdp.eval(String(EVAL_BOOT));
    console.log(`[qa10] boot-eval: ${r.ok ? 'ok ' + short(r.value, 200) : 'ERROR ' + short(r.error)}`);
    A('boot-eval', r.ok ? 'pass' : 'fail', r.ok ? short(r.value, 200) : short(r.error));
  }

  // ── shots ──────────────────────────────────────────────────────────────────
  fs.mkdirSync(PREVIEWS, { recursive: true });
  fs.mkdirSync(AUDITS, { recursive: true });
  const shots = [];
  let prevStorm = false;
  for (let si = 0; si < shotIds.length; si++) {
    const id = shotIds[si];
    const spec = SHOTS[id];
    const tShot = Date.now();
    const steps = [];
    let evalErrs = [];
    const runEval = async (label, expr) => {
      const r = await cdp.eval(expr);
      if (!r.ok) evalErrs.push({ label, error: r.error });
      return r;
    };
    if (prevStorm && !spec.storm) {
      // a pinned storm stays pinned (and dust keeps settling); clear it fully so
      // a shot sequenced after storm_start is not fogged by leftover dust
      const r = await runEval('clearStorm', `(() => { const R = window.__RSB; if (R.unpinStorm) R.unpinStorm(); if (R.clearSky) R.clearSky(); try { const f = R.stormRef && R.stormRef(); if (f) { f.amplitude = 0; f.gust = 0; f.dustLoad = 0; f.phase = 'calm'; } } catch (e) {} return 1; })()`);
      steps.push({ clearStorm: r.ok, ok: r.ok });
    }
    if (spec.day !== undefined) {
      const r = await runEval('setDay', `window.__RSB.setDay(${spec.day})`);
      steps.push({ setDay: spec.day, ok: r.ok });
    }
    if (spec.warp) {
      const [x, z, tx, tz, srch] = spec.warp;
      const r = await runEval('warp', `window.__RSB.warp(${x}, ${z}, [${tx}, ${tz}], ${srch ?? 8})`);
      steps.push({ warp: spec.warp, ok: r.ok });
    }
    if (spec.photo) {
      const r = await runEval('photo', `window.__RSB.photo(true)`);
      steps.push({ photo: true, ok: r.ok });
      // Pose the photo camera at the game's own photo target right away:
      //   updatePhotoCam(): cam = rover + (sin(yaw), cos(yaw)) * cos(pitch) * 8
      //   y = max(surface + 1.2, pose.y + 1 + sin(pitch) * 8), lookAt(rover, +1.3), fov 55
      // (photo(true) sets yaw=phys.yaw, pitch=0.22, dist=8). Without this the
      // default chase->photo lerp crawls the camera through a prop ~5-7 m in
      // front of the START spawn (renders as a black 27-px strip for 3 frames,
      // measured) before reaching the clear 8 m orbit. updatePhotoCam() then
      // keeps the camera exactly here on every shootFrame.
      const r2 = await runEval('photoPose', `(() => { const R = window.__RSB; const t = R.phys().pose(); const yaw = t.yaw, pitch = 0.22, dist = 8;
        const cx = t.x + Math.sin(yaw) * Math.cos(pitch) * dist, cz = t.z + Math.cos(yaw) * Math.cos(pitch) * dist;
        const g = R.ground ? R.ground(cx, cz) : null;
        const cy = Math.max(((g && g.surface) || 0) + 1.2, t.y + 1 + Math.sin(pitch) * dist);
        const cam = R.camera(); cam.position.set(cx, cy, cz); cam.lookAt(t.x, t.y + 1.3, t.z); cam.fov = 55; cam.updateProjectionMatrix(); cam.updateMatrixWorld();
        return [ +cx.toFixed(2), +cy.toFixed(2), +cz.toFixed(2) ]; })()`);
      steps.push({ photoPose: r2.ok ? r2.value : null, ok: r2.ok });
    }
    if (spec.show) {
      // nightShow.trigger() (R9 signature; R10 trigger(program?) accepts no arg too),
      // then advance the sim with update-only __RSB.frame(1/30) steps so the show's
      // local clock reaches `advance` seconds without paying SwiftShader render cost.
      const r = await runEval('show-trigger', `(() => { const R = window.__RSB; const ns = R.nightShow; if (!ns || typeof ns.trigger !== 'function') return { ok: false, why: 'nightShow.trigger missing' }; let ret = null; try { ret = ns.trigger(); } catch (e) { return { ok: false, why: String(e) }; } const st = ns.state || {}; return { ok: true, ret, active: !!st.active, t: st.t ?? null, phase: st.phase ?? null, level: st.level ?? null }; })()`);
      steps.push({ showTrigger: r.ok ? r.value : null, ok: r.ok && !!(r.value && r.value.ok) });
      const adv = +(spec.show.advance ?? 6.0);
      const r2 = await runEval('show-advance', `(() => { const R = window.__RSB; const n = Math.round(${adv} * 30); for (let i = 0; i < n; i++) R.frame(1 / 30); const st = R.nightShow.state || {}; return { t: st.t ?? null, active: !!st.active, phase: st.phase ?? null, level: st.level ?? null, program: st.program === undefined ? null : st.program, pre: st.pre === undefined ? null : st.pre }; })()`);
      steps.push({ showAdvance: r2.ok ? r2.value : null, ok: r2.ok });
    }
    if (spec.bolt) {
      // thunder.trigger(strength) then an adaptive 2 ms update-only scan until the
      // flash envelope passes its peak (R9: 12 ms attack after an 18 ms-early break),
      // so the render frames that follow land on the main stroke near the peak.
      const strength = +(spec.bolt.strength ?? 1.0);
      const r = await runEval('bolt-trigger', `(() => { const R = window.__RSB; const th = R.thunder; if (!th || typeof th.trigger !== 'function') return { ok: false, why: 'thunder.trigger missing' }; let ret = null; try { ret = th.trigger(${strength}); } catch (e) { return { ok: false, why: String(e) }; } let prev = -1, peak = 0, stepsN = 0, age = 0; for (let i = 0; i < 150; i++) { R.frame(0.002); age += 0.002; const f = typeof th.flash === 'number' ? th.flash : 0; if (f > peak) peak = f; stepsN = i + 1; if (i > 3 && f < prev - 1e-4 && prev > 0.05) break; prev = f; } const c = th.counts || {}; return { ok: true, ret, peak: +peak.toFixed(4), steps: stepsN, age: +age.toFixed(4), flash: +(th.flash || 0).toFixed(4), strikes: typeof c.strikes === 'number' ? c.strikes : null, ribbons: typeof c.ribbons === 'number' ? c.ribbons : null }; })()`);
      steps.push({ boltTrigger: r.ok ? r.value : null, ok: r.ok && !!(r.value && r.value.ok) });
    }
    if (spec.storm) { const r = await runEval('storm', `window.__RSB.startStorm()`); steps.push({ startStorm: true, ok: r.ok }); }
    if (WAIT > 0) await sleep(WAIT);
    if (spec.storm) {
      const r = await runEval('pinStorm', `(() => { const s = window.__RSB.pinStorm('front', ${STORM_STANDOFF}); return s && (s.phase + '@' + s.edge); })()`);
      steps.push({ pinStorm: r.ok ? r.value : null, ok: r.ok });
    }
    if (EVAL_PRE) {
      const r = await runEval('eval', String(EVAL_PRE));
      steps.push({ eval: r.ok ? short(r.value, 160) : ('ERR ' + short(r.error, 160)), ok: r.ok });
    }
    // Force the environment reflection probe (scene.environment, PMREM of the
    // sky dome) to refresh on the NEXT shootFrame: Environment.update rebuilds
    // it only when envTimer <= 0 (every 0.5 s of sim time), so with a 0.3 s
    // step budget the reflection map could be left over from the previous
    // shot's daylight (night_hub after day_start: mean 107 with the stale day
    // PMREM vs 89 with the night one). envTimer = 0 -> exactly one rebuild on
    // frame 1, with the current day/storm sky.
    {
      const r = await runEval('envProbe', `(() => { try { const e = window.__RSB.env(); if (!e) return null; e.envTimer = 0; return e.envTimer; } catch (err) { return -1; } })()`);
      steps.push({ envProbe: r.ok ? r.value : null, ok: r.ok });
    }
    // reset renderer.info census; autoReset stays false across the frame steps
    const cen = await cdp.eval(`(() => { try { const rn = window.__RSB.post().composer.renderer; rn.info.autoReset = false; rn.info.reset(); return rn.info.render.frame; } catch (e) { return -1; } })()`);
    if (!cen.ok || cen.value === -1) evalErrs.push({ label: 'census-reset', error: short(cen.error || cen.value) });
    const tFr = Date.now();
    let shotErr = null, capMs = 0, framesDone = 0, camDist = null, capBands = null;
    const shotFrames = Math.max(1, +(spec.frames ?? FRAMES));
    const shotDt = +(spec.dt ?? DT);
    for (let f = 0; f < shotFrames; f++) {
      const r = await cdp.eval(`window.__RSB.shootFrame ? (window.__RSB.shootFrame(${shotDt}), 1) : 0`, 240000);
      framesDone++;
      if (!r.ok) { evalErrs.push({ label: 'shootFrame', error: r.error }); break; }
      if (STEP_GAP > 0) await sleep(STEP_GAP);
    }
    {
      const c = await cdp.eval(`(() => { try { const c = window.__RSB.cam && window.__RSB.cam(); return c && typeof c.dist === 'number' ? c.dist : null; } catch (e) { return null; } })()`);
      camDist = c.ok ? c.value : null;
    }
    // capture render: the frame that is read back below (preserveDrawingBuffer is
    // true in src/main.js, so a readPixels in a later task sees this frame)
    {
      const r = await cdp.eval(`((window.__RSB.shootFrame(${shotDt})), 1)`, 240000);
      framesDone++;
      if (!r.ok) evalErrs.push({ label: 'shootFrame', error: r.error });
    }
    const framesMs = Date.now() - tFr;

    const file = path.join(PREVIEWS, `${TAG}${id}.png`);
    let capData = null;

    // probe first: it reads the renderer.info census accumulated over framesDone
    // frames and restores autoReset (no render happens between here and readPixels).
    const pr = await cdp.eval(probeExpr(framesDone), 240000);
    if (!pr.ok) evalErrs.push({ label: 'probe', error: pr.error });
    const probe = pr.ok ? pr.value : null;

    // capture: banded gl.readPixels(0, y0, w, bh) with retry. preserveDrawingBuffer
    // is true (src/main.js) so the capture frame survives in the backbuffer across
    // tasks. Measured under SwiftShader contention: full-frame readPixels 3-11 s,
    // but occasionally a sync stalls ~100 s and returns a partial buffer (only the
    // first ~27 columns non-zero); 6 x 120-row bands with a non-zero sanity check
    // + retry make the capture self-healing. Page.captureScreenshot (56-64 s,
    // compositor) and canvas.toDataURL (55-71 s) were both far slower.
    if (CAP_MODE === 'pixels') {
      const tCap = Date.now();
      const rsz = probe && probe.renderer && probe.renderer.size || [W, H];
      const cw = rsz[0] || W, ch = rsz[1] || H;
      const BH = +(opt['band-h'] || 120);
      const parts = [], bandsInfo = [];
      capBands = bandsInfo;
      let okPix = true;
      for (let y0 = 0; y0 < ch && okPix; y0 += BH) {
        let got = null, lastWhy = '';
        for (let attempt = 0; attempt < 3 && !got; attempt++) {
          const r = await cdp.eval(`(() => { try { const rn = __RSB.post().composer.renderer; const gl = rn.getContext(); const w = rn.domElement.width, h = rn.domElement.height; const bh = Math.min(${BH}, h - ${y0}); const b = new Uint8Array(w * bh * 4); gl.readPixels(0, ${y0}, w, bh, gl.RGBA, gl.UNSIGNED_BYTE, b); let nz = 0, tot = 0; for (let i = 0; i < b.length; i += 4 * 149) { tot++; if (b[i] || b[i+1] || b[i+2]) nz++; } let nzc = 0, minc = w, maxc = -1; for (let x = 0; x < w; x++) { let any = false; for (let y = 0; y < bh; y += 3) { const i = (y * w + x) * 4; if (b[i] || b[i+1] || b[i+2]) { any = true; break; } } if (any) { nzc++; if (x < minc) minc = x; if (x > maxc) maxc = x; } } let bin = ''; const CH = 0x8000; for (let i = 0; i < b.length; i += CH) bin += String.fromCharCode.apply(null, b.subarray(i, i + CH)); window.__QA10_B64 = btoa(bin); return { nz, tot, w, bh, nzc, minc, maxc, len: window.__QA10_B64.length }; } catch (e) { return { error: String(e) }; } })()`, 300000);
          if (!r.ok || !r.value || !r.value.len) { lastWhy = short(r.error || (r.value && r.value.error) || r.value); continue; }
          const meta = r.value;
          let b64 = '';
          for (let off = 0; off < meta.len; off += 450000) {
            const p = await cdp.eval(`window.__QA10_B64.slice(${off}, ${off + 450000})`, 300000);
            if (!p.ok || typeof p.value !== 'string') { b64 = null; break; }
            b64 += p.value;
          }
          await cdp.eval(`(window.__QA10_B64 = null, 1)`);
          if (!b64 || b64.length !== meta.len) { lastWhy = `b64 ${b64 ? b64.length : 'null'} != ${meta.len}`; continue; }
          const nzRatio = meta.tot ? meta.nz / meta.tot : 0;
          bandsInfo.push({ y0, attempt, nzRatio: +nzRatio.toFixed(4), nzc: meta.nzc, minc: meta.minc, maxc: meta.maxc, len: meta.len });
          if (nzRatio < 0.002 || meta.nzc < meta.w * 0.25) { lastWhy = `blank/partial band (nz=${(nzRatio * 100).toFixed(2)}% cols=${meta.nzc}/${meta.w} [${meta.minc}..${meta.maxc}])`; continue; }
          got = { raw: Buffer.from(b64, 'base64'), nzRatio, attempt };
        }
        if (!got) { okPix = false; shotErr = `readPixels band y=${y0} failed: ${lastWhy}`; evalErrs.push({ label: 'readPixels', error: shotErr }); break; }
        parts.push(got.raw);
      }
      if (okPix) {
        const rawBuf = Buffer.concat(parts);
        if (rawBuf.length !== cw * ch * 4) shotErr = `raw size ${rawBuf.length} != ${cw}x${ch}x4`;
        else {
          const rawFile = path.join(AUDITS, `_qa10_${process.pid}_${id}.rgba`);
          fs.writeFileSync(rawFile, rawBuf);
          const cv = spawnSync('python3', [path.join(HERE, 'rgba2png.py'), rawFile, String(cw), String(ch), file], { encoding: 'utf8', timeout: 120000 });
          try { fs.unlinkSync(rawFile); } catch {}
          if (cv.status !== 0) shotErr = 'rgba2png failed: ' + String(cv.stderr || '').slice(0, 200);
        }
      }
      capMs = Date.now() - tCap;
    } else {
      const tCap = Date.now();
      const s = await cdp.send('Page.captureScreenshot', { format: 'png' }, 300000);
      capMs = Date.now() - tCap;
      if (s.result && s.result.data) capData = 'data:image/png;base64,' + s.result.data;
      else shotErr = 'no screenshot data ' + short(s.error || {});
    }
    if (capData) {
      const b64 = String(capData).replace(/^data:image\/png;base64,/, '');
      fs.writeFileSync(file, Buffer.from(b64, 'base64'));
    }
    const bytes = fs.existsSync(file) ? fs.statSync(file).size : 0;
    const stats = bytes && DO_STATS ? pilStats(file) : null;
    const shot = {
      id, desc: spec.desc, day: spec.day ?? null, file: path.relative(OUT, file), bytes, sha256_16: bytes ? sha16(fs.readFileSync(file)) : null,
      ms: Date.now() - tShot, framesMs, framesDone, shotFrames, shotDt, camDist, capMs, capBands, msPerFrame: Math.round(framesMs / Math.max(1, framesDone)),
      fpsEquiv: framesMs > 0 ? +(1000 / Math.max(1, framesMs / Math.max(1, framesDone))).toFixed(2) : null,
      steps, evalErrors: evalErrs, probe, stats, shotError: shotErr,
    };
    shots.push(shot);

    const st2 = probe && probe.state || {};
    const es = probe && probe.env && probe.env.state || {};
    const wc = probe && probe.neon && probe.neon.counts && probe.neon.counts.weather || {};
    const rn = probe && probe.renderer || {};
    const rnw = probe && probe.rain;
    console.log(`[qa10] shot ${id}: ${bytes}B ${shot.ms}ms (${framesDone} frames@${shotDt}s, ${shot.msPerFrame}ms/frame, camDist=${camDist}, cap ${capMs}ms) | nightF=${es.nightF} duskF=${es.duskF} stormF=${es.stormF} | rain uLevel=${rnw ? rnw.uLevel : null} vis=${rnw ? rnw.visible : null} drops=${wc.rainDrops} splashes=${wc.splashes} | calls=${rn.calls} tris=${rn.triangles} frame=${rn.frame} | q=${st2.quality}${stats && stats.lum_mean !== undefined ? ` | lum mean=${stats.lum_mean} med=${stats.lum_median} clip=${stats.clip_pct}% tb=${stats.tb_ratio} br=${stats.br_ratio} bar=${stats.bar_pct}%/${stats.bar_thick_px}px` : ''}`);
    if (evalErrs.length) console.log(`[qa10]   evalErrors: ${short(evalErrs)}`);
    prevStorm = !!spec.storm;
  }

  // final liveness
  const fin = await cdp.eval(`(() => { const r = window.__RSB; try { const s = r.state; return { started: s.started, paused: s.paused, faults: s.faults, fps: s.fps, quality: s.quality, pos: s.pos }; } catch (e) { return { error: String(e) }; } })()`);
  const p0 = shots[0] && shots[0].probe || null;
  const pN = shots[shots.length - 1] && shots[shots.length - 1].probe || null;

  // ── collect errors & build assertions ──────────────────────────────────────
  const ev = cdp.ev;
  cdp.close();
  killChrome();

  const allPageErrors = ev.pageErrors.concat(ev.dialogs.map(d => ({ text: 'dialog:' + d.type + ' ' + d.message })));
  // R9 (faf9383) fixed tools/serve.py's public/ mount, so /afterglow.png is 200 now;
  // any 4xx/5xx — afterglow.png included — is a real failure in the R10 gate.
  const knownNet = [];
  const badNet = ev.netFailures;
  const knownLog = [];
  const badLog = ev.logErrors;
  const allConsoleErrors = ev.consoleErrors.concat(badLog);

  A('no-uncaught-errors', (allPageErrors.length === 0 && !ev.crashed) ? 'pass' : 'fail',
    ev.crashed ? 'target CRASHED; ' + listTxt(allPageErrors) : (allPageErrors.length ? listTxt(allPageErrors) : 'pageErrors=0 crashed=false'));
  A('no-js-console-errors', allConsoleErrors.length === 0 ? 'pass' : 'fail',
    allConsoleErrors.length ? listTxt(allConsoleErrors) : `console.error=0 log.error(js)=0 (warnings=${ev.consoleWarnings.length})`);
  A('network-clean', badNet.length === 0 && knownNet.length === 0 ? 'pass' : (badNet.length === 0 ? 'warn' : 'fail'),
    badNet.length ? listTxt(badNet) : (knownNet.length ? `known R8 404: ${knownNet.map(f => f.url).join(',')} (missing decorative splash asset; pre-existing src/afterglow.css)` : '4xx/5xx=0 loadingFailed=0'));
  const bootOk = totalMs <= TIMEOUT_S * 1000 && (pageBootMs == null || pageBootMs <= TIMEOUT_S * 1000) && bootWallMs <= TIMEOUT_S * 1000;
  A('boot<=60s', bootOk ? 'pass' : 'fail', `menu ${bootWallMs}ms + start ${startWallMs}ms = ${totalMs}ms; state.bootMs=${pageBootMs}; limit ${TIMEOUT_S}s`);
  A('start-ok', started && fin.ok && fin.value && fin.value.started ? 'pass' : 'fail', `started=${started} final=${short(fin.value)}`);
  const faults = fin.ok && fin.value && typeof fin.value.faults === 'number' ? fin.value.faults : null;
  A('update-faults=0', faults === 0 ? 'pass' : 'fail', `state.faults=${faults}`);
  A('alive-at-end', fin.ok && fin.value && fin.value.started && !fin.value.error && ev.crashed === false ? 'pass' : 'fail', short(fin.value));

  for (const s of shots) {
    const p = s.probe;
    if (!p) { A(`probe@${s.id}`, 'fail', 'probe returned null ' + short(s.evalErrors)); continue; }
    const sb = p.stateBad || [];
    A(`state-finite@${s.id}`, p.state && sb.length === 0 ? 'pass' : 'fail',
      sb.length ? 'non-finite: ' + short(sb, 220) : `keys=${p.state ? Object.keys(p.state).length : 0}`);
    const baseKeys = ['life', 'weather', 'holo'];
    const cnt = p.neon && p.neon.counts || null;
    const missingBase = baseKeys.filter(k => !cnt || cnt[k] == null);
    const nullExtras = (p.neon && p.neon.nulls || []).filter(k => !baseKeys.includes(k));
    const nb = p.neon && p.neon.bad || [];
    A(`neon-counts@${s.id}`, missingBase.length === 0 && nb.length === 0 ? 'pass' : 'fail',
      `${missingBase.length ? 'missing ' + missingBase.join(',') + '; ' : ''}${nb.length ? 'non-finite ' + short(nb, 200) : 'life/weather/holo finite'}${nullExtras.length ? ' (extra null keys: ' + nullExtras.join(',') + ')' : ''}`);
    const rn = p.renderer;
    A(`renderer-live@${s.id}`, rn && rn.calls > 0 && rn.triangles > 0 ? 'pass' : 'fail',
      rn ? `calls/frame=${rn.calls} tris/frame=${rn.triangles} frame=${rn.frame} pr=${rn.pixelRatio} size=${short(rn.size)} mem=${short(rn.memory)}` : 'renderer probe null');
    if (SHOTS[s.id] && SHOTS[s.id].photo) {
      A(`photo-pose@${s.id}`, typeof s.camDist === 'number' && s.camDist >= 7.4 && s.camDist <= 8.4 ? 'pass' : 'fail',
        `camera→rover dist=${s.camDist} (photo orbit target ≈7.9 m, fov 55)`);
    }
    const es = p.env && p.env.state || {};
    const ra = rainState(p);
    if (s.day <= 0.1) {
      A(`night-rain-active@${s.id}`, ra.on === true && (ra.drops == null || ra.drops > 0) ? 'pass' : 'fail',
        `rain ${ra.how}: on=${ra.on} uLevel=${ra.lvl} vis=${ra.vis} drops=${ra.drops} splashes=${ra.splashes} activeDraws=${ra.activeDraws}`);
      A(`nightF@${s.id}`, typeof es.nightF === 'number' && es.nightF >= 0.8 ? 'pass' : 'fail', `nightF=${es.nightF} duskF=${es.duskF} dayF=${es.dayF}`);
    }
    if (s.id === 'day_start') {
      A('day-state', typeof es.dayF === 'number' && es.dayF >= 0.95 && es.nightF <= 0.02 && es.duskF <= 0.02 ? 'pass' : 'fail', `dayF=${es.dayF} nightF=${es.nightF} duskF=${es.duskF}`);
      A('day-rain-off', ra.on === false ? 'pass' : 'fail', `rain ${ra.how}: on=${ra.on} uLevel=${ra.lvl} vis=${ra.vis} drops=${ra.drops}`);
      const uShowD = p.sky && p.sky.values ? p.sky.values.uShow : null;
      const uFlashD = p.sky && p.sky.values ? p.sky.values.uFlash : null;
      const envFlashD = p.env ? p.env.flash : null;
      if (p.r9 || STRICT_R9) {
        A('day-no-thunder', (envFlashD == null || envFlashD < 0.01) && (uFlashD == null || uFlashD < 0.01) ? 'pass' : 'fail', `env.flash=${envFlashD} sky.uFlash=${uFlashD}`);
        const showHandle = p.handles && p.handles.nightShow;
        const hsActive = showHandle && showHandle.state ? showHandle.state.active : null;
        A('day-no-show', (uShowD == null || uShowD < 0.01) && (hsActive === null || hsActive === false) ? 'pass' : 'fail', `sky.uShow=${uShowD} nightShow.active=${hsActive}`);
      } else {
        A('day-no-thunder', 'skip', 'R8 tree: no sky.uFlash / env.flash yet');
        A('day-no-show', 'skip', 'R8 tree: no sky.uShow / nightShow yet');
      }
    }
    if (s.id === 'dusk_start') {
      A('dusk-state', typeof es.duskF === 'number' && es.duskF >= 0.5 ? 'pass' : 'fail', `duskF=${es.duskF} nightF=${es.nightF} dayF=${es.dayF}`);
      A('dusk-rain-active', ra.on === true ? 'pass' : 'fail', `rain ${ra.how}: on=${ra.on} uLevel=${ra.lvl} vis=${ra.vis} drops=${ra.drops}`);
    }
    if (s.id === 'storm_start') {
      A('storm-state', typeof es.stormF === 'number' && es.stormF >= 0.4 ? 'pass' : 'fail', `stormF=${es.stormF} phase=${es.stormPhase}`);
      A('storm-rain-active', ra.on === true ? 'pass' : 'fail', `rain ${ra.how}: on=${ra.on} uLevel=${ra.lvl} vis=${ra.vis} drops=${ra.drops}`);
    }
    if ((p.r9 || STRICT_R9) && p.env) {
      const fl = p.env.flash;
      if (fl !== null && fl !== undefined) A(`flash-range@${s.id}`, fl >= 0 && fl <= 1 ? 'pass' : 'fail', `env.flash=${fl}`);
      const sv = p.sky && p.sky.values || {};
      if (sv.uShow !== null && sv.uShow !== undefined) A(`uShow-range@${s.id}`, sv.uShow >= 0 && sv.uShow <= 1 ? 'pass' : 'fail', `uShow=${sv.uShow}`);
      // R9/R10 thunder contract: flash is clamped to [0,1]; qa9's 0.36 upper bound only held
      // because no strike was ever captured mid-flash. bolt_start now captures the peak (~0.67).
      if (sv.uFlash !== null && sv.uFlash !== undefined) A(`uFlash-range@${s.id}`, sv.uFlash >= 0 && sv.uFlash <= 1 ? 'pass' : 'fail', `uFlash=${sv.uFlash}`);
    }
  }

  // ── R9 surface assertions (auto when a core R9 marker is present, or --strict-r9) ──
  const r9 = !!(p0 && p0.r9core) || !!(pN && pN.r9core) || STRICT_R9;
  if (r9) {
    const p = pN || p0 || {};
    const markers = p.markers || {};
    const coreKeys = ['envTune', 'envFlash', 'skyGlowW', 'skyShow', 'skyFlash', 'postAnaW', 'postStarW', 'postRainLensW', 'weatherSplashes'];
    const missCore = coreKeys.filter(k => !markers[k]);
    A('r9-core-markers', missCore.length === 0 ? 'pass' : 'fail', missCore.length ? 'missing: ' + missCore.join(',') : `all ${coreKeys.length} core R9 markers present`);
    const handleKeys = ['lifeSetShow', 'holoSetShow', 'mcShowMounts', 'mcAnchors', 'mcMaterialGroups'];
    const missH = handleKeys.filter(k => !markers[k]);
    A('r9-handle-markers', missH.length === 0 ? 'pass' : 'warn', missH.length ? 'not exposed on __RSB (dev-api not extended): ' + missH.join(',') : 'all handle markers present');

    const tune = p.env && p.env.tune;
    const tuneKeys = ['nightHemi', 'nightAmb', 'fillScale', 'fogScale', 'fogColorMul'];
    A('r9-env-tune', tune && tuneKeys.every(k => typeof tune[k] === 'number' && Number.isFinite(tune[k])) ? 'pass' : 'fail', tune ? short(tune, 200) : 'env.tune missing');
    A('r9-env-flash', p.env && typeof p.env.flash === 'number' ? 'pass' : 'fail', `env.flash=${p.env ? p.env.flash : 'n/a'}`);
    A('r9-env-state-15', p.env && p.env.stateKeys >= 15 ? 'pass' : 'fail', `env.state keys=${p.env ? p.env.stateKeys : 'n/a'}`);

    const su = p.sky || {};
    const needU = ['uSunDir', 'uDay', 'uDayRaw', 'uStorm', 'uTime', 'uMoonDir', 'uMoonF', 'uGlowW', 'uShow', 'uFlash'];
    const missU = needU.filter(k => !(su.uniforms && su.uniforms[k]));
    A('r9-sky-uniforms', su.hasMat && missU.length === 0 ? 'pass' : 'fail',
      `present=${needU.filter(k => su.uniforms && su.uniforms[k]).length}/${needU.length}${missU.length ? ' missing: ' + missU.join(',') : ''}; values=${short(su.values, 200)}`);

    const pu = p.post && p.post.uniforms || {};
    const needP = ['uCyberAna', 'uAnaStrength', 'uStarAmt', 'uAnaW', 'uStarW', 'uRainLensW'];
    const missP = needP.filter(k => pu[k] === null || pu[k] === undefined);
    const bloomOk = p.post && p.post.bloom && typeof p.post.bloom.strength === 'number' && typeof p.post.bloom.threshold === 'number';
    A('r9-post-uniforms', p.post && p.post.hasFinal && missP.length === 0 && bloomOk ? 'pass' : 'fail',
      `uniforms={${needP.map(k => k + ':' + short(pu[k], 24)).join(', ')}} bloom=${short(p.post && p.post.bloom, 80)}${missP.length ? ' missing: ' + missP.join(',') : ''}`);

    if (markers.lifeSetShow) {
      const lt = p.life && p.life.tune;
      A('r9-life-show', lt && ['beam', 'pillar', 'traffic', 'beacon'].every(k => typeof lt[k] === 'number') ? 'pass' : 'fail', `setShow=true tune=${short(lt, 120)}`);
    } else A('r9-life-show', 'skip', 'neonLife handle not exposed on __RSB');
    if (markers.holoSetShow) {
      const ht = p.holo && p.holo.tune;
      A('r9-holo-show', ht && typeof ht.intensity === 'number' ? 'pass' : 'fail', `setShow=true tune=${short(ht, 120)}`);
    } else A('r9-holo-show', 'skip', 'skyHolo handle not exposed on __RSB');

    const mc = p.megacity || {};
    const ssa = mc.statsShowArrays;
    if (mc.hasShowMounts || mc.hasAnchors || mc.materialGroups) {
      const mgKeys = ['cyan', 'magenta', 'amber', 'white', 'red', 'windows', 'ads'];
      const mgOk = mc.materialGroups && mgKeys.every(k => mc.materialGroups[k] > 0);
      A('r9-megacity-show', mc.hasShowMounts && mc.showMounts > 0 && mc.hasAnchors && mc.anchors >= 30 && mgOk ? 'pass' : 'fail',
        `showMounts=${mc.showMounts} anchors=${mc.anchors} groups=${short(mc.materialGroups, 180)} stats.showArrays=${short(ssa, 120)}`);
    } else if (ssa !== null && ssa !== undefined) {
      A('r9-megacity-show', 'pass', `stats.showArrays=${short(ssa, 160)} (showMounts/anchors/materialGroups not exposed by megacity())`);
    } else {
      const sceneShow = (p.sceneNames || []).filter(x => /beam_pod|ring_emitter|holo_lens|laser_mast|show_?array/i.test(x.name));
      A('r9-megacity-show', sceneShow.length ? 'pass' : 'warn',
        sceneShow.length ? `scene: ${short(sceneShow, 160)}` : 'megacity() exposes only {stats,missing} without showArrays and scene has no named show meshes — check megacity.js integration');
    }
    const missAsset = Array.isArray(mc.missing) && mc.missing.some(x => String(x).includes('mega_show_arrays'));
    A('r9-show-asset', missAsset ? 'warn' : 'pass', missAsset ? 'mega_show_arrays in megacity.missing (GLB not in public/assets yet)' : `missing=${short(mc.missing, 120)}`);

    const wcN = p.neon && p.neon.counts && p.neon.counts.weather;
    const sp = wcN ? wcN.splashes : undefined;
    A('r9-weather-splashes', typeof sp === 'number' && sp >= 300 && sp <= 900 ? 'pass' : 'fail', `counts.splashes=${sp}`);
    const drawsOk = wcN && typeof wcN.draws === 'number' && wcN.draws <= 5 && typeof wcN.tris === 'number' && wcN.tris <= 12000;
    A('r9-weather-budget', drawsOk ? 'pass' : 'fail', wcN ? `draws=${wcN.draws} tris=${wcN.tris}` : 'no weather counts');
    const wg = p.handles && p.handles.wetGround;
    if (wg && wg.counts) {
      const wd = wg.counts.draws, wt = wg.counts.tris;
      A('r9-wet-ground-budget', (wd === undefined || wd <= 1) && (wt === undefined || wt <= 5000) ? 'pass' : 'fail', `counts=${short(wg.counts, 160)}`);
    } else {
      A('r9-wet-ground-budget', 'skip', 'wetGround handle not exposed on __RSB (scene census wet-like shaders=' + (p.wetShaders || []).length + ')');
    }
  }

  // ── Round-10 show / bolt / beams assertions + contract-superset skeletons ────
  // These run on both the R9 baseline tree (R10-only surfaces skip) and the
  // integrated R10 tree (where they activate automatically).
  {
    const probeById = {};
    for (const s of shots) probeById[s.id] = s.probe || null;
    const shotById = {};
    for (const s of shots) shotById[s.id] = s;

    // ---- show_hub: nightShow.trigger() → sky.uShow / state / cues
    if (shotById.show_hub) {
      const sShow = shotById.show_hub;
      const pS = probeById.show_hub || {};
      const trig = (sShow.steps.find(x => x.showTrigger !== undefined) || {}).showTrigger || null;
      const adv = (sShow.steps.find(x => x.showAdvance !== undefined) || {}).showAdvance || null;
      const hs = pS.handles && pS.handles.nightShow || null;
      const stH = hs && hs.state || {};
      const okTrig = !!(trig && trig.ok) && !!(adv && adv.active);
      A('show-trigger@show_hub', okTrig && adv && typeof adv.t === 'number' && adv.t >= 5.0 && adv.t <= 8.0 ? 'pass' : 'fail',
        `trigger=${short(trig, 120)} advance=${short(adv, 140)}`);
      const sv = pS.sky && pS.sky.values || {};
      const uShow = sv.uShow;
      A('show-uShow@show_hub', typeof uShow === 'number' && uShow >= 0.05 && uShow <= 1 ? 'pass' : 'fail',
        `sky.uShow=${uShow} state.level=${stH.level} phase=${stH.phase} t=${stH.t}`);
      const cnt = hs && hs.counts || {};
      A('show-cues@show_hub', typeof cnt.cuesStart === 'number' && cnt.cuesStart >= 1 && typeof cnt.shows === 'number' && cnt.shows >= 1 ? 'pass' : 'fail',
        `counts: shows=${cnt.shows} triggered=${cnt.triggered} cues=${cnt.cues} cuesStart=${cnt.cuesStart} cuesPeak=${cnt.cuesPeak} cuesEnd=${cnt.cuesEnd}`);
      // R10 m5 skeleton: state.program / state.pre
      if (stH.program !== undefined && stH.program !== null) {
        const progOk = (typeof stH.program === 'number' || typeof stH.program === 'string');
        A('r10-show-program@show_hub', progOk && stH.pre !== undefined ? 'pass' : 'fail', `state.program=${short(stH.program)} state.pre=${short(stH.pre)}`);
      } else {
        A('r10-show-program@show_hub', 'skip', 'R9 tree: nightShow v1 state has no program/pre (R10 m5 adds A/B/C rotation + pre 3 s)');
      }
      // R10 m2 skeleton: wetGround.setShow
      const wgh = pS.handles && pS.handles.wetGround;
      if (wgh && wgh.setShow) A('r10-wet-setShow', 'pass', `wetGround.setShow present; tune=${short(wgh.tune, 120)} counts=${short(wgh.counts, 120)}`);
      else A('r10-wet-setShow', 'skip', 'R9 tree: wetGround v1 has no setShow (R10 m2 adds setShow(level))');
    }

    // ---- bolt_start: thunder.trigger() peak flash → env.flash / sky.uFlash
    if (shotById.bolt_start) {
      const sB = shotById.bolt_start;
      const pB = probeById.bolt_start || {};
      const trig = (sB.steps.find(x => x.boltTrigger !== undefined) || {}).boltTrigger || null;
      const ct = pB.neon && pB.neon.counts && pB.neon.counts.thunder || {};
      const envFl = pB.env ? pB.env.flash : null;
      const skyFl = pB.sky && pB.sky.values ? pB.sky.values.uFlash : null;
      A('bolt-trigger@bolt_start', !!(trig && trig.ok) && typeof trig.peak === 'number' && trig.peak >= 0.3 && typeof ct.strikes === 'number' && ct.strikes >= 1 ? 'pass' : 'fail',
        `trigger=${short(trig, 140)} counts.strikes=${ct.strikes} ribbons=${ct.ribbons} activeDraws=${ct.activeDraws} tris=${ct.tris}`);
      A('bolt-flash@bolt_start', typeof envFl === 'number' && envFl >= 0.05 && typeof skyFl === 'number' && skyFl >= 0.05 && Math.abs(envFl - skyFl) <= 0.02 ? 'pass' : 'fail',
        `env.flash=${envFl} sky.uFlash=${skyFl} counts.flash=${ct.flash}`);
      const sNight = shotById.night_start;
      const stB = sB.stats, stN = sNight && sNight.stats;
      if (stB && stN && typeof stB.lum_mean === 'number' && typeof stN.lum_mean === 'number') {
        const ratio = stB.lum_mean / stN.lum_mean;
        A('bolt-visible@bolt_start', ratio >= 1.02 ? 'pass' : 'warn',
          `lum mean bolt=${stB.lum_mean} vs night=${stN.lum_mean} (x${ratio.toFixed(3)}), dark% ${stB.dark_pct} vs ${stN.dark_pct} (same start view)`);
      } else A('bolt-visible@bolt_start', 'skip', 'stats missing');
      // R10 m3 skeleton: near sheet / cloud-ground lightning counters or triggers
      const thKeys = Object.keys(ct);
      const nearKeys = thKeys.filter(k => /sheet|near|cg|cloud|ground/i.test(k));
      const thHandle = pB.handles && (pB.handles.thunder || pB.handles.thunderLightning || pB.handles.lightning);
      const hasNearFn = !!(thHandle && (thHandle.sheet || thHandle.triggerNear || thHandle.triggerSheet));
      if (nearKeys.length || hasNearFn) A('r10-thunder-near@bolt_start', 'pass', `near/sheet markers=${short(nearKeys)} fn=${!!hasNearFn} counts=${short(ct, 220)}`);
      else A('r10-thunder-near@bolt_start', 'skip', 'R9 tree: thunder v1 has no near sheet / cloud-ground class (R10 m3 v2 adds them, <=3 draws / <=6000 tris)');
    }

    // ---- beams skeleton: show_beams.js (R10 m11) module / __RSB.showBeams handle
    {
      const pS = shotById.show_hub ? (probeById.show_hub || {}) : (pN || {});
      const bh = pS.handles && pS.handles.showBeams || null;
      const exposed = !!(bh && !bh.error);
      if (exposed) {
        const fns = ['setShow', 'update', 'dispose', 'setPixelRatio', 'resize'].every(k => bh[k] === true);
        const c = bh.counts || {};
        const budgetOk = typeof c.draws === 'number' && c.draws >= 1 && c.draws <= 2 && typeof c.tris === 'number' && c.tris > 0 && c.tris <= 8000;
        A('beams-handle', fns ? 'pass' : 'fail', `fields=${short({ setShow: bh.setShow, update: bh.update, dispose: bh.dispose, setPixelRatio: bh.setPixelRatio, resize: bh.resize, groupVisible: bh.groupVisible, children: bh.children })} tune=${short(bh.tune, 140)}`);
        A('beams-budget', budgetOk ? 'pass' : 'fail', `counts=${short(c, 220)} (budget 1–2 draws / <=8000 tris)`);
        const uOf = (h) => {
          const out = Object.assign({}, h.uniforms || {});
          if (h.probe && h.probe.uniforms) for (const k of Object.keys(h.probe.uniforms)) if (out[k] === undefined) out[k] = h.probe.uniforms[k];
          return out;
        };
        const u = uOf(bh);
        if (shotById.show_hub) {
          const lvl = typeof u.uShow === 'number' ? u.uShow : (typeof c.show === 'number' ? c.show : null);
          const active = typeof c.activeDraws === 'number' ? c.activeDraws : null;
          A('beams-show@show_hub', lvl !== null && lvl > 0.02 && (active === null || active >= 1) ? 'pass' : 'warn',
            `uShow=${u.uShow} counts.show=${c.show} activeDraws=${active} uLevel=${u.uLevel} uniforms=${short(u, 200)} groupVisible=${bh.groupVisible}`);
        }
        const dayP = probeById.day_start;
        const dayBh = dayP && dayP.handles && dayP.handles.showBeams;
        if (dayBh) {
          const du = uOf(dayBh);
          const dc = dayBh.counts || {};
          const off = typeof du.uNight === 'number' && du.uNight <= 0.05 && (dc.activeDraws === 0 || (typeof du.uShow === 'number' && du.uShow <= 0.05));
          A('beams-day-off@day_start', off ? 'pass' : 'fail',
            `uNight=${du.uNight} uShow=${du.uShow} uLevel=${du.uLevel} activeDraws=${dc.activeDraws} groupVisible=${dayBh.groupVisible}`);
        } else A('beams-day-off@day_start', 'skip', 'showBeams day probe unavailable');
      } else if (modProbe && modProbe.ok && modProbe.hasFactory) {
        A('beams-handle', 'warn', `src/fx/show_beams.js present (exports ${short(modProbe.keys, 120)}) but __RSB.showBeams is not exposed — wire the dev-api getter so the beams can be asserted`);
        A('beams-budget', 'skip', 'no __RSB.showBeams handle');
      } else {
        A('beams-handle', 'skip', 'R9 tree: src/fx/show_beams.js absent and __RSB.showBeams not exposed (R10 m11 adds createShowBeams)');
        A('beams-budget', 'skip', 'R9 tree: show_beams module absent');
      }
    }

    // ---- megacity crown skeleton (R10 m10: stats.crown={ok,placed,byNode,tris} + crown mounts)
    {
      const mc = (pN || p0 || {}).megacity || {};
      if (mc.statsCrown) {
        const c = mc.statsCrown;
        // hi places all 14 crown mounts; the std tier drops 3 rimwall chords (123 of 140
        // instances) and with them 3 holo_ribbon mounts, so std legitimately expects 11.
        const expC = typeof c.expected === 'number' ? c.expected : 14;
        const okC = c.ok === true && typeof c.placed === 'number' && c.placed === expC && expC >= 11 && c.byNode && typeof c.byNode === 'object' && typeof c.tris === 'number' && c.tris > 0;
        A('r10-megacity-crown', okC ? 'pass' : 'fail', `stats.crown=${short(c, 220)} crownMounts=${mc.crownMounts} showMounts=${mc.showMounts} anchors=${mc.anchors}`);
      } else {
        A('r10-megacity-crown', 'skip', 'R9 tree: megacity v3 has no stats.crown (R10 m10 adds mega_sky_crown 14 mounts + stats.crown)');
      }
    }

    // ---- R10 contract-superset skeletons (always evaluate; extras noted)
    {
      const envAny = (pN || {}).env || {};
      const tune = envAny.tune || null;
      const skyAny = (pN || {}).sky || {};
      const postAny = (pN || {}).post || {};
      A('r10-contract-env-tune', tune && ['nightHemi', 'nightAmb', 'fillScale', 'fogScale', 'fogColorMul'].every(k => typeof tune[k] === 'number') ? 'pass' : 'fail',
        `keys=${tune ? Object.keys(tune).sort().join(',') : 'none'} count=${tune ? Object.keys(tune).length : 0}`);
      A('r10-contract-sky-uniforms', (skyAny.numericKeys || []).length >= 8 && ['uGlowW', 'uShow', 'uFlash'].every(k => (skyAny.numericKeys || []).includes(k)) ? 'pass' : 'fail',
        `numeric=${(skyAny.numericKeys || []).length} keys=${(skyAny.numericKeys || []).slice(0, 30).join(',')}`);
      A('r10-contract-post-uniforms', (postAny.uniformKeys || []).length >= 20 ? 'pass' : 'warn',
        `final uniform keys=${(postAny.uniformKeys || []).length}`);
      const extras = [];
      if (tune && Object.keys(tune).length > 5) extras.push('env.tune+' + (Object.keys(tune).length - 5));
      if ((skyAny.numericKeys || []).length > 8) extras.push('sky+' + ((skyAny.numericKeys || []).length - 8));
      if (postAny.uniformKeys && postAny.uniformKeys.length > 35) extras.push('post+' + (postAny.uniformKeys.length - 35));
      A('r10-superset-extras', extras.length ? 'pass' : 'skip', extras.length ? `R10 extras observed: ${extras.join(', ')}` : 'R9 baseline: no extra tune/uniform keys beyond R9 yet');
    }
  }

  // ── informational R10 numeric target evaluation from the PNG stats ──────────
  const r10_eval = { note: 'informational only (baseline record); never changes the exit code', targets: [] };
  {
    const stById = {};
    for (const s of shots) if (s.stats && s.stats.lum_mean !== undefined) stById[s.id] = s.stats;
    const SIX = ['night_start', 'night_hub', 'night_site_n', 'night_site_s', 'night_site_e', 'night_site_w'];
    const T = (name, status, detail) => r10_eval.targets.push({ name, status, detail });
    const have = SIX.filter(k => stById[k]);
    if (have.length) {
      const meds = have.map(k => stById[k].lum_median);
      const meanMed = meds.reduce((a, b) => a + b, 0) / meds.length;
      if (have.length === SIX.length) {
        T('six-median<=50', Math.max(...meds) <= 50 ? 'pass' : 'fail', `medians=${have.map(k => k + ':' + stById[k].lum_median).join(' ')} max=${Math.max(...meds).toFixed(2)}`);
        T('six-median-mean<=46', meanMed <= 46 ? 'pass' : 'fail', `mean of medians=${meanMed.toFixed(2)}`);
        T('six-clip<1.2%', have.every(k => stById[k].clip_pct < 1.2) ? 'pass' : 'fail', have.map(k => k + ':' + stById[k].clip_pct + '%').join(' '));
        T('tb<=1.15(start,hub,site_e)', ['night_start', 'night_hub', 'night_site_e'].every(k => stById[k].tb_ratio <= 1.15) ? 'pass' : 'fail', ['night_start', 'night_hub', 'night_site_e'].map(k => k + ':' + stById[k].tb_ratio).join(' '));
        T('br<=2.1(six)', have.every(k => stById[k].br_ratio <= 2.1) ? 'pass' : 'fail', have.map(k => k + ':' + stById[k].br_ratio).join(' '));
        T('hbar<=3.5%(six)', have.every(k => stById[k].bar_pct <= 3.5) ? 'pass' : 'fail', have.map(k => k + ':' + stById[k].bar_pct + '%').join(' '));
        T('hbar-thick<=10px(six)', have.every(k => stById[k].bar_thick_px <= 10) ? 'pass' : 'fail', have.map(k => k + ':' + stById[k].bar_thick_px + 'px').join(' '));
      } else {
        T('six-view-median', 'pending', `only ${have.join(',')} captured (${SIX.length - have.length} missing; run --with-sites for the full six-view target)`);
        const tb3 = ['night_start', 'night_hub', 'night_site_e'];
        T('tb<=1.15(start,hub,site_e)', tb3.every(k => stById[k]) ? (tb3.every(k => stById[k].tb_ratio <= 1.15) ? 'pass' : 'fail') : 'pending',
          tb3.map(k => k + ':' + (stById[k] ? stById[k].tb_ratio : 'n/a')).join(' '));
        T('br<=2.1(six)', 'pending', have.map(k => k + ':' + stById[k].br_ratio).join(' '));
        T('hbar<=3.5%(six)', 'pending', have.map(k => k + ':' + stById[k].bar_pct + '%/' + stById[k].bar_thick_px + 'px').join(' '));
      }
    } else T('six-view-median', 'pending', 'no night stats');
    if (stById.storm_start) T('storm-median>=38', stById.storm_start.lum_median >= 38 ? 'pass' : 'fail', `storm_start median=${stById.storm_start.lum_median} mean=${stById.storm_start.lum_mean}`);
    else T('storm-median>=38', 'pending', 'storm_start not captured');
    const withStats = shots.filter(s => s.stats && s.stats.clip_pct !== undefined);
    T('clip<1.2%(all shots)', withStats.every(s => s.stats.clip_pct < 1.2) ? 'pass' : 'fail', withStats.map(s => s.id + ':' + s.stats.clip_pct + '%').join(' '));
  }

  // ── write JSON ─────────────────────────────────────────────────────────────
  const counts = { pass: 0, fail: 0, skip: 0, warn: 0 };
  for (const a of assertions) counts[a.status] = (counts[a.status] || 0) + 1;
  const ok = counts.fail === 0;
  const record = {
    schema: 'rsb-qa10/1',
    generated_at: new Date().toISOString(),
    mode, tag: TAG || null, url, viewport: [W, H], frames: FRAMES, dt: DT, waitMs: WAIT, pinTime: PIN_TIME, stormStandoff: STORM_STANDOFF,
    withHub: !!opt['with-hub'], withSites: !!opt['with-sites'], shotIds,
    eval: EVAL_PRE, bootEval: EVAL_BOOT,
    chrome: { version: chromeVersion, path: path.relative(REPO, CHROME), stderr_tail: chromeErr.slice(-600) || null },
    tree,
    showBeamsModule: modProbe,
    boot: { bootWallMs, startWallMs, totalMs, pageBootMs, quality: stateAfterStart.value && stateAfterStart.value.quality, fpsAfterStart: stateAfterStart.value && stateAfterStart.value.fps, fpsSamples: fpsStats, rafFreeze: freeze.ok ? freeze.value : { error: freeze.error } },
    errors: { pageErrors: allPageErrors, consoleErrors: allConsoleErrors, knownConsoleErrors: knownLog, consoleWarnings: ev.consoleWarnings.slice(0, 20), netFailures: ev.netFailures, knownNetFailures: knownNet, crashed: ev.crashed, consoleLog: ev.consoleLog.slice(0, 20) },
    assertions, counts, ok, r9,
    r10_eval,
    shots,
    elapsedMs: Date.now() - t0,
  };
  fs.mkdirSync(path.dirname(JSON_OUT), { recursive: true });
  fs.writeFileSync(JSON_OUT, JSON.stringify(record, null, 2) + '\n');

  // ── console table ──────────────────────────────────────────────────────────
  const pad = (s, n) => String(s).padEnd(n);
  console.log('\n[qa10] assertions:');
  for (const a of assertions) console.log(`  ${pad(a.status.toUpperCase(), 4)} ${pad(a.id, 30)} ${a.detail}`);
  console.log(`\n[qa10] ${ok ? 'PASS' : 'FAIL'} — pass=${counts.pass} fail=${counts.fail} skip=${counts.skip} warn=${counts.warn} | r9=${r9} | ${Date.now() - t0}ms`);
  console.log(`[qa10] json: ${path.relative(REPO, JSON_OUT)}`);
  for (const s of shots) if (s.stats && s.stats.lum_mean !== undefined) console.log(`[qa10] png: ${s.file} ${s.bytes}B sha ${s.sha256_16} | lum mean=${s.stats.lum_mean} median=${s.stats.lum_median} p95=${s.stats.lum_p95} clip=${s.stats.clip_pct}% dark=${s.stats.dark_pct}% sat=${s.stats.sat_mean} bands=${s.stats.band_top}/${s.stats.band_mid}/${s.stats.band_bottom} tb=${s.stats.tb_ratio} br=${s.stats.br_ratio} cyan=${s.stats.cyan_pct}% mag=${s.stats.magenta_pct}% amb=${s.stats.amber_pct}% bar=${s.stats.bar_pct}%(${s.stats.bar_rows}r/${s.stats.bar_thick_px}px)`);
  console.log('[qa10] r10_eval (informational): ' + r10_eval.targets.map(t => `${t.name}=${t.status}`).join(' | '));
  console.log(`[qa10] exit ${ok ? 0 : 1}`);
  return ok ? 0 : 1;
}

main().then((code) => { cleanup(); process.exit(code); }).catch((e) => {
  console.error('[qa10] ERROR:', e && e.stack || e);
  cleanup();
  process.exit(2);
});
