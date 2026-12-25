#!/usr/bin/env node
// shot10.mjs — RED STARBASE Round 10 real-machine screenshot tool (m13).
//
// Headless Chrome (chrome-headless-shell 159, SwiftShader WebGL2) + CDP. Derived from the
// Round-9 `shot9.mjs` (kept verbatim in .ultramath/smy2mscs2/m13/scripts/shot9.mjs) with the
// Round-10 work-package additions:
//   • --menu            capture the boot loader / menu splash cover (NO start click, NO WebGL frame):
//                       waits for #menu visible, /afterglow.png decoded and document.fonts.ready.
//   • --chase           non-photo chase camera: warp (chase face table = same visible scene as the
//                       photo viewpoint, rover heading along the view), stop the rAF loop and converge
//                       the chase rig with N x __RSB.frame(1/30) (default 90, deterministic).
//   • --shot=show       trigger the night show, advance the simulation clock with __RSB.frame(1/30)
//                       until nightShow.state.t >= --show-t (default 23 s), THEN render/capture that
//                       exact frame.  --show-program=<p> is forwarded to trigger(p) (R10 m5 v2).
//   • --shot=bolt       trigger thunder and land the capture on the flash envelope PEAK: probe the
//                       envelope in 2 ms __RSB.frame() steps, then re-trigger and replay to the
//                       argmax step (R9 peak = 0.7866 at age 12 ms; adaptive for R10 envelopes).
//   • --net-log         CDP Network domain: every request with status >= 400 or loadingFailed is
//                       written to <prefix>.net.json and summarised in <prefix>.json info.network.
//   • gather superset   all R9 info keys unchanged + exported sky/post uniforms (auto-appended, so
//                       R10 sky v4 / post v4 new keys are captured without editing the tool),
//                       exposure, envShow, nightShow/thunder/wetGround/skyHolo/nightAudio/showBeams,
//                       megacity mount summary (crown counts) and network.
//
// Everything proven in shot9 is retained: process-group cleanup for Chrome and the auto-spawned
// static server, --eval/--eval-file (before --wait) and --eval-after (after the settle frames),
// full composer frame draw stats (renderer.info.autoReset=false), blank-frame hard failure,
// --quality written before page scripts, --stop-loop before capture.
//
// Usage:
//   node shot10.mjs <outPrefix> [--view=start] [--day=0.02] [--photo|--chase] [--menu]
//        [--shot=show|bolt] [--show-t=23] [--show-program=A] [--bolt-strength=1]
//        [--warp=x,z,tx,tz] [--snap=90] [--storm] [--wait=2500] [--frames=6] [--frame-ms=120]
//        [--w=1280] [--h=720] [--quality=std|hi|ultra] [--query=...] [--port=5173] [--serve=1|0]
//        [--eval='js']... [--eval-file=path]... [--eval-after='js']... [--eval-after-file=path]...
//        [--net-log] [--lenient-eval] [--probe=0] [--stop-loop=0] [--capture-delay=<ms>]
//        [--repo=path] [--chrome=path] [--timeout=240000]
//
// Exit codes: 0 ok · 1 setup/server failure · 2 boot failure · 3 start failure · 4 eval failure ·
//             5 timeout · 6 screenshot failure · 64 bad usage.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vmArgv = process.argv.slice(2);
if (!vmArgv.length || vmArgv[0].startsWith('--')) {
  console.error('usage: shot10.mjs <outPrefix> [--view=start --day=0.02 --photo --wait=2500 | --chase | --menu | --shot=show|bolt ...] (see SHOT-TOOL10.md)');
  process.exit(64);
}
const prefix = vmArgv[0].replace(/\.png$/, '');
const opt = {};
const evals = [], evalsAfter = [];
const KNOWN = new Set(['day', 'warp', 'view', 'photo', 'chase', 'menu', 'snap', 'storm', 'wait', 'w', 'h', 'quality',
  'query', 'frames', 'frame-ms', 'port', 'serve', 'repo', 'chrome', 'timeout', 'lenient-eval', 'probe',
  'capture-delay', 'stop-loop', 'eval', 'eval-file', 'eval-after', 'eval-after-file',
  'shot', 'show-t', 'show-program', 'bolt-strength', 'net-log']);
for (const a of vmArgv.slice(1)) {
  const m = /^--([^=]+)(?:=(.*))?$/s.exec(a);
  if (!m) { console.error('bad argument: ' + a); process.exit(64); }
  const k = m[1], v = m[2] ?? '1';
  if (!KNOWN.has(k)) { console.error('unknown option: --' + k); process.exit(64); }
  if (k === 'eval') { evals.push({ src: v, label: v.slice(0, 160) }); continue; }
  if (k === 'eval-after') { evalsAfter.push({ src: v, label: v.slice(0, 160) }); continue; }
  if (k === 'eval-file') { const p = path.resolve(v); evals.push({ src: fs.readFileSync(p, 'utf8'), label: 'file:' + v }); continue; }
  if (k === 'eval-after-file') { const p = path.resolve(v); evalsAfter.push({ src: fs.readFileSync(p, 'utf8'), label: 'file:' + v }); continue; }
  opt[k] = v;
}
const flag = (v) => v !== undefined && v !== '0' && v !== 'false';
const isPhoto = flag(opt.photo);
const isChase = flag(opt.chase);
const isMenu = flag(opt.menu);
const netLogOn = flag(opt['net-log']);
const shotMode = String(opt.shot ?? 'none');
if (!['none', 'show', 'bolt'].includes(shotMode)) { console.error('unknown --shot ' + shotMode + ' (show|bolt)'); process.exit(64); }
if (isMenu && (isPhoto || isChase || shotMode !== 'none')) { console.error('--menu cannot be combined with --photo/--chase/--shot'); process.exit(64); }
if (isPhoto && isChase) { console.error('choose one camera mode: --photo or --chase'); process.exit(64); }
const showT = +(opt['show-t'] ?? 23);
if (shotMode === 'show' && (!Number.isFinite(showT) || showT < 0 || showT > 120)) { console.error('bad --show-t: ' + opt['show-t']); process.exit(64); }
const showProgramRaw = opt['show-program'] !== undefined ? String(opt['show-program']) : null;
const showProgramExpr = showProgramRaw === null ? null
  : (/^-?\d+(\.\d+)?$/.test(showProgramRaw) ? showProgramRaw : JSON.stringify(showProgramRaw));
const boltStrength = Math.max(0, Math.min(1, +(opt['bolt-strength'] ?? 1)));
if (!Number.isFinite(boltStrength)) { console.error('bad --bolt-strength'); process.exit(64); }

// Standard R8/R9/R10 viewpoints (same x,z,forward table as the Blender preview set).
//   photo mode : photo orbit camera sits at rover + dir(face)*cos(pitch)*8 and looks BACK at the
//                rover, so the scene the picture shows lies opposite dir(face) → warp face =
//                pos - forward*100.
//   chase mode : the chase camera sits BEHIND the rover and looks along the heading, so the same
//                visible scene needs the rover to face `forward` → warp face = pos + forward*100.
//                The chase camera then lands ~8.7 m behind the rover at the same bearing as the
//                photo camera (same framing, plus rover + HUD).
const VIEW_TABLE = {
  start: [-22, -33.6, 78, -33.6], hub: [0, 0, 0, -100],
  site_n: [0, -175, 0, -75], site_s: [0, 175, 0, 75],
  site_e: [175, 0, 75, 0], site_w: [-175, 0, -75, 0],
};
const CHASE_VIEW_TABLE = {
  start: [-22, -33.6, -122, -33.6], hub: [0, 0, 0, 100],
  site_n: [0, -175, 0, -275], site_s: [0, 175, 0, 275],
  site_e: [175, 0, 275, 0], site_w: [-175, 0, -275, 0],
};
if (opt.view !== undefined) {
  const tbl = isChase ? CHASE_VIEW_TABLE : VIEW_TABLE;
  if (!tbl[opt.view]) { console.error('unknown --view ' + opt.view + ' (start|hub|site_n|site_s|site_e|site_w)'); process.exit(64); }
  if (!opt.warp) opt.warp = tbl[opt.view].join(',');
}
const W = +(opt.w || 1280), H = +(opt.h || 720);
const sleepMs = ms => new Promise(r => setTimeout(r, ms));
const t0 = Date.now();
const repo = path.resolve(opt.repo || path.join(__dirname, '../../../..'));
const PORT = +(opt.port || 5173);
const wantServe = opt.serve !== '0';
const maxTotal = +(opt.timeout || 600000);
let errTail = '';

// ── process-group lifecycle ────────────────────────────────────────────────────────────────────
let chromeProc = null, serverProc = null, ws = null, exited = false, watchdog = null;
function killGroup(p) {
  if (!p || !p.pid) return;
  try { process.kill(-p.pid, 'SIGKILL'); } catch {}
  try { p.kill('SIGKILL'); } catch {}
}
function cleanup(code) {
  if (exited) return;
  exited = true;
  if (watchdog) clearTimeout(watchdog);
  try { ws && ws.close(); } catch {}
  killGroup(chromeProc); killGroup(serverProc);
  process.exit(code);
}
process.on('SIGINT', () => cleanup(130));
process.on('SIGTERM', () => cleanup(143));
process.on('uncaughtException', e => { console.error('FATAL', (e && e.stack) || e); cleanup(1); });
process.on('unhandledRejection', e => { console.error('FATAL', (e && e.stack) || e); cleanup(1); });
watchdog = setTimeout(() => { console.error('TIMEOUT after ' + maxTotal + ' ms'); cleanup(5); }, maxTotal);

const baseUrl = `http://127.0.0.1:${PORT}/index.html`;
async function reachable(url, ms = 800) {
  const ac = new AbortController();
  const tm = setTimeout(() => ac.abort(), ms);
  try { const r = await fetch(url, { signal: ac.signal }); return r.ok; }
  catch { return false; }
  finally { clearTimeout(tm); }
}

// ── static server (auto-spawn only when 127.0.0.1:PORT is not already serving) ─────────────────
let serverSpawned = false;
if (!(await reachable(baseUrl))) {
  if (!wantServe) { console.error(`server not reachable at ${baseUrl} (and --serve=0)`); cleanup(1); }
  const servePy = path.join(repo, 'tools/serve.py');
  if (!fs.existsSync(servePy)) { console.error('missing ' + servePy); cleanup(1); }
  serverProc = spawn('python3', [servePy, String(PORT)], { cwd: repo, stdio: ['ignore', 'ignore', 'pipe'], detached: true });
  serverProc.stderr.on('data', d => { errTail = (errTail + d).slice(-4000); });
  serverProc.stdout.on('data', () => {});
  let up = false;
  for (let i = 0; i < 60; i++) { if (await reachable(baseUrl, 400)) { up = true; break; } await sleepMs(150); }
  if (!up) { console.error('serve.py did not come up on port ' + PORT + ': ' + errTail.slice(-300)); cleanup(1); }
  serverSpawned = true;
}

// ── Chrome (own process group so SIGKILL reaps renderer/gpu helpers too) ────────────────────────
const CHROME = path.resolve(opt.chrome || path.join(repo, '.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell'));
if (!fs.existsSync(CHROME)) { console.error('missing chrome binary ' + CHROME); cleanup(1); }
const devPort = 9300 + (process.pid % 400);
const chromeArgs = ['--no-sandbox', `--remote-debugging-port=${devPort}`, '--use-angle=swiftshader',
  '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--window-size=${W},${H}`, '--mute-audio',
  '--disable-dev-shm-usage', '--hide-scrollbars', 'about:blank'];
const chromeT0 = Date.now();
chromeProc = spawn(CHROME, chromeArgs, { stdio: ['ignore', 'pipe', 'pipe'], detached: true });
chromeProc.stderr.on('data', d => { errTail = (errTail + d).slice(-4000); });
chromeProc.stdout.on('data', () => {});

async function devtoolsUrl() {
  for (let i = 0; i < 100; i++) {
    try {
      const j = await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json();
      const p = j.find(t => t.type === 'page');
      if (p && p.webSocketDebuggerUrl) return p.webSocketDebuggerUrl;
    } catch {}
    await sleepMs(200);
  }
  throw new Error('devtools timeout: ' + errTail.slice(-300));
}
ws = new WebSocket(await devtoolsUrl());
await new Promise((res, rej) => {
  ws.addEventListener('open', res, { once: true });
  ws.addEventListener('error', () => rej(new Error('websocket error')), { once: true });
});
let msgId = 0;
const pending = new Map();
const events = { exceptions: [], errors: [], warnings: [] };
// ── network log (--net-log): every request, responses >= 400 and loadingFailed ──────────────────
const netLog = netLogOn ? { order: [], byId: new Map() } : null;
function netHandle(m) {
  if (!netLog) return;
  const p = m.params || {};
  if (m.method === 'Network.requestWillBeSent') {
    const rec = { id: p.requestId, url: p.request?.url || '', method: p.request?.method || 'GET',
      type: p.type || null, status: null, mime: null, failed: false, errorText: null, canceled: false,
      encodedBytes: null, fromDiskCache: false };
    if (!netLog.byId.has(p.requestId)) netLog.order.push(p.requestId);
    netLog.byId.set(p.requestId, rec);
  } else if (m.method === 'Network.responseReceived') {
    const rec = netLog.byId.get(p.requestId);
    if (rec) {
      rec.status = p.response?.status ?? null;
      rec.mime = p.response?.mimeType ?? null;
      rec.fromDiskCache = !!p.response?.fromDiskCache;
    }
  } else if (m.method === 'Network.loadingFailed') {
    const rec = netLog.byId.get(p.requestId);
    if (rec) { rec.failed = true; rec.errorText = p.errorText || 'loadingFailed'; rec.canceled = !!p.canceled; }
  } else if (m.method === 'Network.loadingFinished') {
    const rec = netLog.byId.get(p.requestId);
    if (rec) rec.encodedBytes = p.encodedDataLength ?? null;
  }
}
function netSummary() {
  if (!netLog) return null;
  const reqs = netLog.order.map(id => netLog.byId.get(id)).filter(Boolean);
  const ge400 = reqs.filter(r => typeof r.status === 'number' && r.status >= 400);
  const failed = reqs.filter(r => r.failed === true && !r.canceled);
  const canceled = reqs.filter(r => r.failed === true && r.canceled);
  const byStatus = {};
  for (const r of reqs) {
    const k = typeof r.status === 'number' ? String(r.status) : (r.failed ? (r.canceled ? 'canceled' : 'failed') : 'pending');
    byStatus[k] = (byStatus[k] || 0) + 1;
  }
  return { enabled: true, total: reqs.length, ge400, failed, canceled, byStatus, requests: reqs };
}
function netBrief(s) {
  if (!s) return null;
  return { enabled: true, total: s.total, ge400: s.ge400.length, failed: s.failed.length, canceled: s.canceled.length,
    byStatus: s.byStatus,
    bad: s.ge400.concat(s.failed).map(r => ({ url: r.url, status: r.status, errorText: r.errorText, type: r.type })) };
}
ws.addEventListener('message', ev => {
  let m; try { m = JSON.parse(ev.data); } catch { return; }
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); return; }
  if (m.method && m.method.startsWith('Network.')) { netHandle(m); return; }
  if (m.method === 'Runtime.exceptionThrown') {
    const d = m.params?.exceptionDetails;
    const text = [d?.text, d?.exception?.description].filter(Boolean).join(' ').slice(0, 400);
    if (events.exceptions.length < 40) events.exceptions.push(text);
  } else if (m.method === 'Runtime.consoleAPICalled') {
    const type = m.params?.type;
    if (type !== 'error' && type !== 'warning' && type !== 'assert') return;
    const text = (m.params.args || []).map(a => a.value !== undefined
      ? (typeof a.value === 'string' ? a.value : (() => { try { return JSON.stringify(a.value); } catch { return String(a.value); } })())
      : (a.description || a.type)).join(' ').slice(0, 400);
    const arr = type === 'warning' ? events.warnings : events.errors;
    if (arr.length < 40) arr.push(text);
  } else if (m.method === 'Log.entryAdded') {
    const e = m.params?.entry;
    if (!e || e.level === 'verbose' || e.level === 'info') return;
    const arr = e.level === 'warning' ? events.warnings : (e.level === 'error' ? events.errors : null);
    if (arr && arr.length < 40) arr.push(String(e.text || '').slice(0, 400));
  }
});
function send(method, params = {}, timeoutMs = 120000) {
  return new Promise((res, rej) => {
    const id = ++msgId;
    const tm = setTimeout(() => { pending.delete(id); rej(new Error('CDP timeout ' + method)); }, timeoutMs);
    pending.set(id, m => { clearTimeout(tm); res(m); });
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evalRaw(expression, timeoutMs = 120000) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, timeout: timeoutMs }, timeoutMs + 5000);
  const res = r.result || {};
  if (res.exceptionDetails) {
    const d = res.exceptionDetails;
    return { ok: false, error: [d.text, d.exception?.description].filter(Boolean).join(' ').slice(0, 700), value: null };
  }
  const rr = res.result || {};
  let value = rr.value;
  if (value === undefined) value = rr.unserializableValue !== undefined ? String(rr.unserializableValue) : null;
  return { ok: true, value };
}

// ── page: enable domains → navigate → boot ──────────────────────────────────────────────────────
await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');
if (netLogOn) await send('Network.enable');
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
// --quality: prefs are read from localStorage('rsb.settings') at module load, so install the
// override before any page script runs (shoot.mjs wrote it after boot, when it was already too late).
if (opt.quality) {
  const q = JSON.stringify(String(opt.quality));
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `try { const k = 'rsb.settings'; const s = JSON.parse(localStorage.getItem(k) || '{}'); s.quality = ${q}; localStorage.setItem(k, JSON.stringify(s)); } catch {}`,
  });
}
const pageUrl = `${baseUrl}${opt.query ? '?' + opt.query : ''}`;
const navT = Date.now();
await send('Page.navigate', { url: pageUrl });
let boot = null, bootAt = 0;
for (let i = 0; i < 240; i++) {
  const r = await evalRaw(`(() => { const r = window.__RSB; const b = document.getElementById('start-btn'); const m = document.getElementById('menu'); const l = document.getElementById('loader'); if (!r || !b || !r.state) return null; return { started: r.state.started, loader: l?.className || null, menuHidden: m ? m.classList.contains('hidden') : null, btn: b.offsetParent !== null }; })()`);
  boot = r.ok ? r.value : null;
  if (boot && boot.btn && !boot.started) { bootAt = Date.now(); break; }
  await sleepMs(250);
}
if (!boot || !bootAt) {
  console.error('boot failed: ' + JSON.stringify(boot) + ' ' + errTail.slice(-300));
  cleanup(2);
}
if (opt.quality) await evalRaw(`(() => { try { const k = 'rsb.settings'; const s = JSON.parse(localStorage.getItem(k) || '{}'); s.quality = ${JSON.stringify(String(opt.quality))}; localStorage.setItem(k, JSON.stringify(s)); } catch {} return true; })()`);

const setup = [];
const evalResults = [];
let startedAt = 0, started = false, waitMs = 0, frames = 0, frameMs = 0, framesT = 0, framesDoneT = 0;
let frameStatsRes = { ok: true, value: null };
let gathered = null, loopStopped = false, earlyLoopStopped = false, shotShot = null;

async function stepEval(expr, label) {
  const r = await evalRaw(expr);
  if (!r.ok && opt['lenient-eval'] === undefined) { console.error('eval failed: ' + label + ' :: ' + r.error); cleanup(4); }
  return r;
}

// one whole composer frame with info accumulation, so calls/tris cover every pass
// (scene — ssao — bloom — anamorphic — final — fxaa), not just the last fullscreen quad.
async function frameStatsProbe() {
  if (opt.probe === '0') return { ok: true, value: null };
  return await evalRaw(`(() => { try {
  const r = window.__RSB; const post = r.post(); const rn = post.composer.renderer;
  const prev = rn.info.autoReset; rn.info.autoReset = false; rn.info.reset();
  post.composer.render();
  const i = rn.info.render, m = rn.info.memory, pr = rn.info.programs;
  const out = { calls: i.calls, triangles: i.triangles, points: i.points, lines: i.lines, frame: i.frame,
    geometries: m.geometries, textures: m.textures, programs: pr ? pr.length : null };
  rn.info.autoReset = prev; rn.info.reset();
  return out;
} catch (e) { return { error: String(e && e.message || e) }; } })()`);
}

function gatherInPage() {
  const r = window.__RSB;
  const out = {};
  const rn = (v, d) => (typeof v === 'number' && Number.isFinite(v)) ? +v.toFixed(d === undefined ? 4 : d) : null;
  const vec3 = (v) => (v && typeof v.x === 'number') ? [rn(v.x, 3), rn(v.y, 3), rn(v.z, 3)] : null;
  const safe = (name, fn) => { try { out[name] = fn(); } catch (e) { out[name + '_err'] = String((e && e.message) || e); } };
  if (!r) return { error: 'no __RSB' };
  const post = (() => { try { return r.post ? r.post() : null; } catch { return null; } })();
  const env = (() => { try { return r.env ? r.env() : null; } catch { return null; } })();
  safe('state', () => r.state || null);
  safe('quality', () => r.state && r.state.quality);
  safe('fps', () => rn(r.state && r.state.fps, 2));
  safe('pixelRatio', () => rn(post && post.composer && post.composer.renderer && post.composer.renderer.getPixelRatio(), 3));
  safe('drawSize', () => [post.composer.renderer.domElement.width, post.composer.renderer.domElement.height]);
  safe('exposure', () => rn(post && post.composer && post.composer.renderer && post.composer.renderer.toneMappingExposure, 4));
  safe('envState', () => {
    const s = env && env.state; if (!s) return null;
    const o = {};
    for (const k of Object.keys(s)) {
      const v = s[k];
      if (typeof v === 'number') o[k] = rn(v, 4);
      else if (typeof v === 'string' || typeof v === 'boolean') o[k] = v;
      else if (v && typeof v.x === 'number') o[k] = [rn(v.x, 4), rn(v.y, 4), rn(v.z, 4)];
    }
    return o;
  });
  safe('fogDensity', () => env && env.fog ? rn(env.fog.density, 6) : null);
  safe('fogColor', () => env && env.fog ? { hex: '#' + env.fog.color.getHexString(), linear: env.fog.color.toArray().map(v => rn(v, 4)) } : null);
  safe('lights', () => env ? {
    hemi: rn(env.hemi && env.hemi.intensity, 3), amb: rn(env.amb && env.amb.intensity, 3),
    fill: rn(env.fill && env.fill.intensity, 3), fillMagenta: rn(env.fillMagenta && env.fillMagenta.intensity, 3),
    fillCyan: rn(env.fillCyan && env.fillCyan.intensity, 3), sun: rn(env.sun && env.sun.intensity, 3),
    sunColor: env.sun && env.sun.color ? '#' + env.sun.color.getHexString() : null,
    hemiSky: env.hemi && env.hemi.color ? '#' + env.hemi.color.getHexString() : null,
    hemiGround: env.hemi && env.hemi.groundColor ? '#' + env.hemi.groundColor.getHexString() : null,
  } : null);
  safe('envTune', () => env && env.tune ? JSON.parse(JSON.stringify(env.tune)) : null);
  safe('envFlash', () => env && typeof env.flash === 'number' ? rn(env.flash, 4) : null);
  safe('envShow', () => env && typeof env.show === 'number' ? rn(env.show, 4) : null);
  safe('skyUniforms', () => {
    const u = env && env.sky && env.sky.mat && env.sky.mat.uniforms; if (!u) return null;
    const names = ['uDay', 'uDayRaw', 'uStorm', 'uTime', 'uMoonF', 'uGlowW', 'uShow', 'uFlash', 'uGlow', 'uAuroraW'];
    const o = {};
    for (const n of names) if (u[n] && typeof u[n].value === 'number') o[n] = rn(u[n].value, 4);
    if (u.uSunDir && u.uSunDir.value) o.uSunDirY = rn(u.uSunDir.value.y, 4);
    // R10 superset: append every numeric uniform the v4 sky exposes that the R9 list did not name.
    for (const k of Object.keys(u)) {
      if (k in o) continue;
      const v = u[k] && u[k].value;
      if (typeof v === 'number') o[k] = rn(v, 4);
      else if (v && typeof v.y === 'number') o[k + 'Y'] = rn(v.y, 4);
    }
    return o;
  });
  safe('post', () => {
    if (!post) return null;
    const b = post.bloom, u = post.final && post.final.uniforms;
    const o = { bloom: b ? { strength: rn(b.strength, 4), threshold: rn(b.threshold, 4), radius: rn(b.radius, 4) } : null, final: null };
    if (u) {
      const names = ['uNight', 'uStorm', 'uCyberAna', 'uCyberCA', 'uCaAmount', 'uAnaStrength', 'uAnaThreshold',
        'uAnaGate', 'uStarAmt', 'uStarThr', 'uStarStep', 'uCyberStar', 'uFlash', 'uExposure', 'uGrade',
        'uVignette', 'uGrain', 'uAnaW', 'uStarW', 'uRainLensW'];
      const f = {};
      for (const n of names) if (u[n] && typeof u[n].value === 'number') f[n] = rn(u[n].value, 5);
      // R10 superset: append new numeric/vec uniforms (white balance, split toning, rain lens v2 ...).
      for (const k of Object.keys(u)) {
        if (k in f) continue;
        const v = u[k] && u[k].value;
        if (typeof v === 'number') f[k] = rn(v, 5);
        else if (v && typeof v.x === 'number') f[k] = [rn(v.x, 4), rn(v.y, 4), rn(v.z, 4)];
      }
      o.final = f;
    }
    return o;
  });
  safe('camera', () => {
    const c = r.camera ? r.camera() : null; if (!c) return null;
    return { pos: vec3(c.position), fov: rn(c.fov, 2), near: rn(c.near, 3), far: rn(c.far, 1),
      up: c.up ? vec3(c.up) : null };
  });
  safe('rover', () => {
    const s = r.state || {}; const p = r.phys ? r.phys() : null;
    return { pos: Array.isArray(s.pos) ? s.pos.map(v => rn(v, 2)) : null, yaw: rn(p && p.yaw, 4), speed: rn(p && p.speed, 3) };
  });
  safe('neon', () => r.neon ? r.neon() : null);
  safe('megacity', () => {
    const m = r.megacity ? r.megacity() : null; if (!m) return null;
    const o = { missing: m.missing || [], stats: m.stats || null };
    try {
      if (Array.isArray(m.showMounts)) o.showMounts = { count: m.showMounts.length, crown: m.showMounts.filter(x => x && x.crown).length };
      else if (m.showMounts && typeof m.showMounts === 'object') o.showMounts = { count: Object.keys(m.showMounts).length };
      if (m.anchors) o.anchors = Array.isArray(m.anchors) ? { count: m.anchors.length } : { keys: Object.keys(m.anchors).length };
      if (m.materialGroups) {
        const g = {};
        for (const k of Object.keys(m.materialGroups)) { const v = m.materialGroups[k]; g[k] = Array.isArray(v) ? v.length : 0; }
        o.materialGroups = g;
      }
    } catch (e) { o.summary_err = String((e && e.message) || e); }
    return o;
  });
  safe('showOn', () => rn(r.showOn, 3));
  safe('nightShow', () => { const s = r.nightShow; if (!s) return null; return { state: s.state || null, counts: s.counts || null }; });
  safe('thunder', () => { const t = r.thunder; if (!t) return null; return { flash: rn(t.flash, 6), counts: t.counts || null }; });
  safe('wetGround', () => {
    const w = r.wetGround; if (!w) return null;
    const o = { tune: w.tune || null, counts: w.counts || null };
    try { if (typeof w.showState === 'function') o.show = w.showState(); else if (typeof w.show === 'number') o.show = w.show; } catch {}
    return o;
  });
  safe('skyHolo', () => { const h = r.skyHolo; if (!h) return null; const o = { counts: h.counts || null }; try { if (h.showState !== undefined) o.show = h.showState; } catch {} return o; });
  safe('nightAudio', () => { const a = r.nightAudio; if (!a) return null; return { counts: a.counts || null }; });
  safe('showBeams', () => {
    let b = r.showBeams ?? r.showBeamRig ?? r.showBeamsRig ?? null;
    if (typeof b === 'function') b = b();
    if (!b) return null;
    const o = {};
    if (b.counts) o.counts = b.counts;
    if (b.state) o.state = b.state;
    if (b.tune) o.tune = b.tune;
    return o;
  });
  safe('modules', () => ({
    neonWeather: !!r.neonWeather, neonLife: !!r.neonLife, skyHolo: !!r.skyHolo, megacity: !!r.megacity,
    others: ['wetGround', 'thunder', 'nightAudio', 'nightShow'].filter(k => !!r[k]),
    r10: ['showBeams', 'showBeamRig', 'showBeamsRig', 'wetGround', 'skyHolo'].filter(k => !!r[k]),
  }));
  return out;
}
async function gatherAll() {
  const res = await evalRaw(`(${gatherInPage.toString()})()`);
  if (!res.ok) { console.error('gather failed: ' + res.error); cleanup(6); }
  return res.value || {};
}

if (isMenu) {
  // ── menu cover capture: boot → menu visible (never clicks start, never renders WebGL) ─────────
  const menuReadyRes = await evalRaw(`(async () => {
    const cover = new Image(); cover.src = '/afterglow.png';
    const coverOk = await new Promise(res => {
      if (cover.complete && cover.naturalWidth > 0) return res(true);
      let done = false; const fin = v => { if (!done) { done = true; res(v); } };
      cover.onload = () => fin(true); cover.onerror = () => fin(false);
      setTimeout(() => fin(cover.complete && cover.naturalWidth > 0), 12000);
    });
    let fontsStatus = null;
    try { await document.fonts.ready; fontsStatus = document.fonts.status; } catch {}
    return { coverOk, coverW: cover.naturalWidth, coverH: cover.naturalHeight, fontsStatus };
  })()`, 40000);
  if (!menuReadyRes.ok) { console.error('menu ready eval failed: ' + menuReadyRes.error); cleanup(4); }
  waitMs = +(opt.wait ?? 1200);
  await sleepMs(waitMs);
  const menuStateRes = await evalRaw(`(() => {
    const m = document.getElementById('menu'); const l = document.getElementById('loader');
    const sb = document.getElementById('start-btn');
    const bg = m ? getComputedStyle(m).backgroundImage : null;
    const res = performance.getEntriesByType('resource').filter(e => /afterglow\\.png/.test(e.name)).map(e => ({
      name: e.name, duration: Math.round(e.duration), transferSize: e.transferSize, decodedBodySize: e.decodedBodySize,
      responseStatus: e.responseStatus ?? null }));
    let natural = null;
    try { const im = new Image(); im.src = '/afterglow.png'; natural = { complete: im.complete, w: im.naturalWidth, h: im.naturalHeight }; } catch {}
    const r = sb ? sb.getBoundingClientRect() : null;
    return {
      menuVisible: !!m && !m.classList.contains('hidden'),
      loaderHidden: !!l && l.classList.contains('hidden'),
      backgroundImage: bg,
      coverResource: res,
      cover: natural,
      fonts: (document.fonts && document.fonts.status) || null,
      startBtn: r ? { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } : null,
      startLabel: sb ? sb.textContent.trim() : null,
      wordmark: (document.querySelector('.wordmark') || {}).textContent || null,
      bodyClass: document.body.className,
      title: document.title,
    };
  })()`);
  if (!menuStateRes.ok) { console.error('menu state eval failed: ' + menuStateRes.error); cleanup(4); }
  setup.push({ step: 'menu', ok: true, state: menuStateRes.value });
  const menuState = menuStateRes.value || {};
  const ready = menuReadyRes.value || {};
  if (!menuState.menuVisible || !menuState.loaderHidden) {
    console.error('menu not visible (menuVisible=' + menuState.menuVisible + ' loaderHidden=' + menuState.loaderHidden + ')');
    cleanup(2);
  }
  gathered = await gatherAll();
  gathered.menu = { ready, state: menuState, coverOk: ready.coverOk === true };
  frameStatsRes = { ok: true, value: null };
  waitMs = waitMs;
  frames = 0; frameMs = 0; framesT = Date.now(); framesDoneT = framesT;
} else {
  // ── game start → setup → evals → settle → eval-after → frame probe → gather ─────────────────
  const startT = Date.now();
  {
    const r = await evalRaw(`document.getElementById('start-btn').click(); true`);
    if (!r.ok) { console.error('start click failed: ' + r.error); cleanup(3); }
  }
  for (let i = 0; i < 320; i++) {
    const r = await evalRaw(`!!window.__RSB?.state?.started`);
    if (r.ok && r.value === true) { started = true; break; }
    await sleepMs(250);
  }
  if (!started) { console.error('start failed'); cleanup(3); }
  startedAt = Date.now();
  if (opt.day !== undefined) {
    const r = await stepEval(`window.__RSB.setDay(${+opt.day})`, 'setDay');
    setup.push({ step: 'day', arg: +opt.day, ok: r.ok, value: r.value ?? null });
  }
  if (opt.warp) {
    const [x, z, tx, tz] = String(opt.warp).split(',').map(Number);
    const r = await stepEval(`window.__RSB.warp(${x}, ${z}, [${tx}, ${tz}], 4)`, 'warp');
    setup.push({ step: 'warp', arg: [x, z, tx, tz], ok: r.ok, value: r.value ?? null });
  }
  if (isChase) {
    // Non-photo chase camera. Freeze the rAF loop first so elapsed/frames only advance through our
    // explicit __RSB.frame(1/30) steps (otherwise tick() runs update(dt) against the wall clock and
    // the flash / show phase / auto-degrade drift between runs).
    const r0 = await evalRaw(`(() => { try { window.__RSB.post().composer.renderer.setAnimationLoop(null); return true; } catch (e) { return false; } })()`);
    earlyLoopStopped = !!(r0.ok && r0.value === true);
    setup.push({ step: 'chase-freeze', ok: r0.ok, value: earlyLoopStopped });
    const snapN = +(opt.snap ?? 90);
    if (snapN > 0) {
      const rs = await stepEval(`(() => { const r = window.__RSB; for (let i = 0; i < ${snapN}; i++) r.frame(1/30); return true; })()`, 'chase-snap');
      setup.push({ step: 'chase-snap', n: snapN, ok: rs.ok, value: rs.value ?? null });
    }
  }
  if (isPhoto) {
    const r = await stepEval(`window.__RSB.photo(true)`, 'photo');
    setup.push({ step: 'photo', ok: r.ok });
    // Photo mode's orbit camera is an exponential follower of the rover (updatePhotoCam: lerp
    // dt*5).  The rAF ticks during --wait depend on SwiftShader frame time, so a warp that moved
    // the rover 175 m left the camera 28 m short on one view and 5 m short on another.  Step the
    // simulation clock with __RSB.frame() (update-only, no render — cheap) right after toggling
    // photo: 90 x 1/30 s leaves (5/6)^90 < 1e-7 of any starting offset, so every view lands on
    // the exact rover + dir(face)*cos(0.22)*8 orbit.  --snap=0 restores shoot.mjs's racy behaviour.
    // Only snap when a viewpoint was asked for (--view/--warp): the game's raw START heading puts
    // that exact orbit point at (-29.8, 3.3, -33.6) inside the gate geometry (a black frame —
    // measured 2026-12-25, m13 _evaltest), whereas shoot.mjs's unconverged camera stopped ~4 m
    // short and looked clear.  Use --view=start for a clear start frame.
    const snapDefault = (opt.warp || opt.view) ? 90 : 0;
    const snapN = +(opt.snap ?? snapDefault);
    if (snapN > 0) {
      const rs = await stepEval(`(() => { const r = window.__RSB; for (let i = 0; i < ${snapN}; i++) r.frame(1/30); return true; })()`, 'photo-snap');
      setup.push({ step: 'photo-snap', n: snapN, ok: rs.ok });
    }
  }
  if (opt.storm) {
    const r = await stepEval(`window.__RSB.startStorm()`, 'storm');
    setup.push({ step: 'storm', ok: r.ok, value: r.value ?? null });
  }
  for (const e of evals) {
    const et = Date.now();
    const r = await stepEval(e.src, e.label);
    evalResults.push({ label: e.label, ok: r.ok, ms: Date.now() - et, value: r.value ?? null, error: r.error ?? null });
  }
  waitMs = +(opt.wait || 4000);
  const waitT = Date.now();
  await sleepMs(waitMs);
  frames = +(opt.frames ?? 6); frameMs = +(opt['frame-ms'] ?? 120);
  framesT = Date.now();
  for (let i = 0; i < frames; i++) {
    await evalRaw(`window.__RSB.shootFrame ? window.__RSB.shootFrame(1/30) : null`);
    await sleepMs(frameMs);
  }
  framesDoneT = Date.now();
  for (const e of evalsAfter) {
    const et = Date.now();
    const r = await stepEval(e.src, e.label);
    evalResults.push({ label: e.label, ok: r.ok, ms: Date.now() - et, value: r.value ?? null, error: r.error ?? null, after: true });
  }
  // Round-10 shot modes run AFTER the settle frames and BEFORE the frame probe, so the single
  // composer.render() of the probe is the frame the screenshot freezes (no further update runs).
  if (shotMode === 'show') {
    const showRes = await evalRaw(`(() => {
      const r = window.__RSB; const ns = r.nightShow;
      if (!ns || typeof ns.trigger !== 'function') return { ok: false, error: 'no nightShow.trigger' };
      const env = (() => { try { return r.env(); } catch (e) { return null; } })();
      const target = ${showT};
      const before = ns.state || null;
      let trig;
      ${showProgramExpr !== null ? `trig = ns.trigger(${showProgramExpr});` : `trig = ns.trigger();`}
      let steps = 0, dt = 1 / 30;
      const maxSteps = Math.ceil((target + 2.5) / dt) + 60;
      let t = (ns.state && typeof ns.state.t === 'number') ? ns.state.t : 0;
      while (steps < maxSteps) {
        r.frame(dt); steps++;
        const s = ns.state;
        t = (s && typeof s.t === 'number') ? s.t : t + dt;
        if (t >= target - 1e-6) break;
        if (s && s.active === false && steps > 3 && !(typeof s.pre === 'number' && s.pre > 0)) break;
      }
      const s = ns.state || null;
      const skyU = (() => { try { return r.env().sky.mat.uniforms.uShow.value; } catch (e) { return null; } })();
      const ok = trig !== false && !!(s && ((s.active === true) || t > 0));
      return { ok, triggered: trig, program: ${showProgramRaw === null ? 'null' : showProgramExpr}, target, steps, dt,
        before, state: s, counts: ns.counts || null, uShow: skyU,
        envShow: env && typeof env.show === 'number' ? env.show : null };
    })()`, 600000);
    if (!showRes.ok) { console.error('show shot eval failed: ' + showRes.error); cleanup(4); }
    shotShot = showRes.value || null;
    setup.push({ step: 'shot-show', ok: !!(shotShot && shotShot.ok), value: shotShot ? { triggered: shotShot.triggered, target: shotShot.target, steps: shotShot.steps, t: shotShot.state && shotShot.state.t, phase: shotShot.state && shotShot.state.phase, level: shotShot.state && shotShot.state.level } : null });
    if (!shotShot || !shotShot.ok) { console.error('shot=show failed: ' + JSON.stringify(shotShot)); cleanup(4); }
  }
  if (shotMode === 'bolt') {
    const boltRes = await evalRaw(`(() => {
      const r = window.__RSB; const th = r.thunder;
      if (!th || typeof th.trigger !== 'function') return { ok: false, error: 'no thunder.trigger' };
      const env = (() => { try { return r.env(); } catch (e) { return null; } })();
      const flashNow = () => {
        if (typeof th.flash === 'number' && Number.isFinite(th.flash)) return th.flash;
        if (env && typeof env.flash === 'number' && Number.isFinite(env.flash)) return env.flash;
        return 0;
      };
      const strength = ${boltStrength};
      const DT = 0.002;
      const trig = th.trigger(strength);
      let prev = -1, peakStep = 0, peakVal = -1, probeSteps = 0, first = null;
      for (let i = 0; i < 150; i++) {
        r.frame(DT); probeSteps = i + 1;
        const f = flashNow();
        if (first === null) first = f;
        if (f > peakVal + 1e-12) { peakVal = f; peakStep = i + 1; }
        else if (f < prev - 1e-9) break;
        prev = f;
      }
      // Replay to the argmax step: the rendered frame is exactly the flash peak of the envelope.
      const trig2 = th.trigger(strength);
      for (let i = 0; i < peakStep; i++) r.frame(DT);
      const finalFlash = flashNow();
      const skyU = (() => { try { return r.env().sky.mat.uniforms.uFlash.value; } catch (e) { return null; } })();
      const counts = th.counts || null;
      const ok = finalFlash > 0.05;
      return { ok, trigger: trig, replayTrigger: trig2, strength, dt: DT, probeSteps, peakStep, peakVal, first,
        finalFlash, envFlash: env && typeof env.flash === 'number' ? env.flash : null, skyFlash: skyU,
        counts: counts ? { ribbons: counts.ribbons, verts: counts.verts, boltTris: counts.boltTris, tris: counts.tris,
          activeDraws: counts.activeDraws, strikes: counts.strikes, flash: counts.flash, schedule: counts.schedule,
          lastRadius: counts.lastRadius, lastTopY: counts.lastTopY, lastBottomY: counts.lastBottomY, lastAzimuth: counts.lastAzimuth } : null };
    })()`, 300000);
    if (!boltRes.ok) { console.error('bolt shot eval failed: ' + boltRes.error); cleanup(4); }
    shotShot = boltRes.value || null;
    setup.push({ step: 'shot-bolt', ok: !!(shotShot && shotShot.ok), value: shotShot ? { peakStep: shotShot.peakStep, peakVal: shotShot.peakVal, finalFlash: shotShot.finalFlash, dt: shotShot.dt } : null });
    if (!shotShot || !shotShot.ok) { console.error('shot=bolt failed: ' + JSON.stringify(shotShot)); cleanup(4); }
  }
  frameStatsRes = await frameStatsProbe();
  gathered = await gatherAll();
  // Frame the canvas: the probe's composer.render() above is the last render before capture, so
  // the screenshot shows exactly the state eval-after / --shot left behind.
}

// Stop the renderer's animation loop before the capture.  In photo mode tick() re-runs the whole
// composer every rAF; while Page.captureScreenshot waits for SwiftShader to drain, those extra
// frames pile up behind it (33-93 s captures measured on a shared 4-core box).  Stopping the
// loop leaves the last composer.render() frame in the canvas; the capture then costs a fraction
// of that.  --stop-loop=0 keeps the loop running (old shoot.mjs-like behaviour).
if (!isMenu && opt['stop-loop'] !== '0') {
  if (earlyLoopStopped) {
    loopStopped = true;
  } else {
    const r = await evalRaw(`(() => { try { window.__RSB.post().composer.renderer.setAnimationLoop(null); return true; } catch (e) { return false; } })()`);
    loopStopped = !!(r.ok && r.value === true);
    if (loopStopped) await sleepMs(250);
  }
}

// ── screenshot ────────────────────────────────────────────────────────────────────────────────
const captureDelay = +(opt['capture-delay'] || 0);
if (captureDelay > 0) await sleepMs(captureDelay);
const shotT = Date.now();
let pngBuf = null;
const captures = [];
const minPngBytes = Math.max(10000, Math.round(W * H * 0.12)); // 1280x720 -> 110,592 B
for (let attempt = 0; attempt < 2; attempt++) {
  try {
    const s = await send('Page.captureScreenshot', { format: 'png' }, 240000);
    if (!s.result || !s.result.data) throw new Error('no screenshot data');
    const buf = Buffer.from(s.result.data, 'base64');
    captures.push({ bytes: buf.length, ms: Date.now() - shotT });
    if (!pngBuf || buf.length > pngBuf.length) pngBuf = buf;
    // A blank SwiftShader frame compresses to a few tens of KB; a real night frame is ~1 MB.
    // Under CPU contention the compositor occasionally hands back a cleared surface — force one
    // fresh composer frame and capture again.
    if (pngBuf.length >= minPngBytes) break;
    if (!isMenu) {
      await evalRaw(`(() => { try { window.__RSB.shootFrame ? window.__RSB.shootFrame(1/30) : window.__RSB.post().composer.render(); return true; } catch (e) { return false; } })()`);
    }
    await sleepMs(1500);
  } catch (e) {
    captures.push({ error: String((e && e.message) || e), ms: Date.now() - shotT });
    if (attempt === 1) { console.error('screenshot failed: ' + ((e && e.message) || e)); cleanup(6); }
    await sleepMs(2000);
  }
}
if (!pngBuf || pngBuf.length < minPngBytes) {
  // Do not ship a black frame as if it were a baseline.  The usual cause is the photo orbit
  // camera sitting inside geometry; --view=<name> uses the proven clear viewpoints.
  const failRec = { tool: 'shot10.mjs', version: 2, ok: false, error: 'blank capture (< ' + minPngBytes + ' B)', prefix,
    bytes: pngBuf ? pngBuf.length : 0, captures, argv: vmArgv, options: opt,
    hint: isMenu ? 'menu cover failed to load — check /afterglow.png (public/ mount in tools/serve.py)'
      : (isPhoto ? 'photo orbit camera may be inside geometry — try --view=start (or one of hub/site_n/site_s/site_e/site_w)' : 'check WebGL render') };
  try { fs.mkdirSync(path.dirname(path.resolve(prefix)), { recursive: true }); fs.writeFileSync(`${prefix}.json`, JSON.stringify(failRec, null, 1) + '\n'); } catch {}
  try { fs.rmSync(`${prefix}.png`, { force: true }); } catch {}
  console.error('blank capture (' + (pngBuf ? pngBuf.length : 0) + ' B < ' + minPngBytes + ' B x2) — ' + failRec.hint);
  cleanup(6);
}
const shotMs = Date.now() - shotT;
fs.mkdirSync(path.dirname(path.resolve(prefix)), { recursive: true });
fs.writeFileSync(`${prefix}.png`, pngBuf);

const fsRes = frameStatsRes.ok && frameStatsRes.value && !frameStatsRes.value.error ? frameStatsRes.value : null;
const stateObj = gathered.state || {};
const envState = gathered.envState || {};
const net = netSummary();
let netFile = null;
if (netLogOn) {
  netFile = `${prefix}.net.json`;
  fs.writeFileSync(netFile, JSON.stringify({ tool: 'shot10.mjs', version: 2, prefix, url: pageUrl,
    summary: { total: net.total, ge400: net.ge400.length, failed: net.failed.length, canceled: net.canceled.length, byStatus: net.byStatus },
    requests: net.requests }, null, 1) + '\n');
}
const info = {
  // headline numbers (same names shoot.mjs / shot9.mjs promised)
  fps: gathered.fps ?? null,
  calls: fsRes ? fsRes.calls : null,
  tris: fsRes ? fsRes.triangles : null,
  quality: gathered.quality ?? null,
  nightF: envState.nightF ?? null, duskF: envState.duskF ?? null, dayF: envState.dayF ?? null, stormF: envState.stormF ?? null,
  fogDensity: gathered.fogDensity ?? null,
  pixelRatio: gathered.pixelRatio ?? null,
  drawSize: gathered.drawSize ?? null,
  // full snapshot (R9 keys unchanged)
  frameStats: fsRes,
  state: stateObj,
  envState,
  fogColor: gathered.fogColor ?? null,
  lights: gathered.lights ?? null,
  envTune: gathered.envTune ?? null,
  envFlash: gathered.envFlash ?? null,
  envShow: gathered.envShow ?? null,
  exposure: gathered.exposure ?? null,
  skyUniforms: gathered.skyUniforms ?? null,
  post: gathered.post ?? null,
  camera: gathered.camera ?? null,
  rover: gathered.rover ?? null,
  neon: gathered.neon ?? null,
  megacity: gathered.megacity ?? null,
  showOn: gathered.showOn ?? null,
  loopStopped,
  modules: gathered.modules ?? null,
  // Round-10 superset
  nightShow: gathered.nightShow ?? null,
  thunder: gathered.thunder ?? null,
  wetGround: gathered.wetGround ?? null,
  skyHolo: gathered.skyHolo ?? null,
  nightAudio: gathered.nightAudio ?? null,
  showBeams: gathered.showBeams ?? null,
  menu: gathered.menu ?? null,
  shot: shotShot,
  network: netBrief(net),
  setup,
  evals: evalResults,
  console: {
    exceptions: events.exceptions.slice(0, 40),
    errors: events.errors.slice(0, 40),
    warnings: events.warnings.slice(0, 40),
  },
};
for (const k of Object.keys(gathered)) if (k.endsWith('_err')) info[k] = gathered[k];

const record = {
  tool: 'shot10.mjs',
  version: 2,
  kind: isMenu ? 'menu' : shotMode !== 'none' ? shotMode : isChase ? 'chase' : 'view',
  ok: true,
  prefix,
  png: `${prefix}.png`,
  json: `${prefix}.json`,
  netJson: netFile,
  bytes: pngBuf.length,
  captures,
  width: W, height: H,
  url: pageUrl,
  argv: vmArgv,
  options: {
    view: opt.view || null, day: opt.day !== undefined ? +opt.day : null, warp: opt.warp || null,
    photo: isPhoto, chase: isChase, menu: isMenu,
    snap: isMenu ? 0 : (isChase ? +(opt.snap ?? 90) : (isPhoto ? +(opt.snap ?? ((opt.warp || opt.view) ? 90 : 0)) : 0)),
    storm: !!opt.storm, wait: waitMs, frames, frameMs, quality: opt.quality || null, query: opt.query || null,
    shot: shotMode, showT: shotMode === 'show' ? showT : null, showProgram: showProgramRaw,
    boltStrength: shotMode === 'bolt' ? boltStrength : null, netLog: netLogOn,
  },
  timing: {
    totalMs: Date.now() - t0, chromeStartMs: bootAt - chromeT0, bootMs: bootAt - navT,
    startMs: startedAt ? startedAt - bootAt : 0, waitMs, framesMs: framesDoneT - framesT, prepMs: shotT - framesDoneT, shotMs, captures,
  },
  host: { node: process.version, platform: process.platform, serverSpawned, port: PORT, devPort },
  info,
  consoleTail: errTail.slice(-1200),
};
fs.writeFileSync(`${prefix}.json`, JSON.stringify(record, null, 1) + '\n');

const summary = {
  ok: true, kind: record.kind, png: record.png, json: record.json, netJson: netFile, bytes: record.bytes,
  ms: record.timing.totalMs, bootMs: record.timing.bootMs,
  fps: info.fps, calls: info.calls, tris: info.tris, quality: info.quality,
  nightF: info.nightF, duskF: info.duskF, stormF: info.stormF, fogDensity: info.fogDensity,
  shot: shotShot ? { ok: shotShot.ok, t: shotShot.state ? shotShot.state.t : null, finalFlash: shotShot.finalFlash ?? null, peakVal: shotShot.peakVal ?? null } : null,
  menu: gathered.menu ? { menuVisible: gathered.menu.state.menuVisible, coverOk: gathered.menu.coverOk } : null,
  network: info.network ? { total: info.network.total, ge400: info.network.ge400, failed: info.network.failed, canceled: info.network.canceled } : null,
  evals: evalResults.map(e => ({ label: e.label, ok: e.ok, ms: e.ms })),
  console: { exceptions: info.console.exceptions.length, errors: info.console.errors.length, warnings: info.console.warnings.length },
};
process.stdout.write(JSON.stringify(summary) + '\n', () => cleanup(0));
