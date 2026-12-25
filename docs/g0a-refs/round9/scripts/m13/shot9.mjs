#!/usr/bin/env node
// shot9.mjs — RED STARBASE Round 9 real-machine screenshot tool.
// Headless Chrome (chrome-headless-shell 159, SwiftShader WebGL2) + CDP, derived from
// .scratch/chrome/shoot.mjs (left untouched) with the WP m13 additions:
//   • process-group cleanup for Chrome and for the static server it auto-spawns (kill -pgid),
//   • repeatable --eval=<js> / --eval-file=<path> injected before the settle wait
//     (and --eval-after / --eval-after-file injected after the settle frames, pre-capture),
//   • full JSON record: <prefix>.json + a compact one-line summary on stdout,
//   • frame draw stats accumulated over one whole composer frame (renderer.info.autoReset=false),
//   • env / sky / post / neon / megacity / camera snapshot + console error capture + timings.
//
// Usage:
//   node shot9.mjs <outPrefix> [--day=0.02] [--warp=x,z,tx,tz] [--photo] [--storm]
//        [--wait=2500] [--frames=6] [--frame-ms=120] [--w=1280] [--h=720]
//        [--quality=std|hi|ultra] [--query=...] [--port=5173] [--serve=1|0]
//        [--eval='js']... [--eval-file=path]... [--eval-after='js']... [--eval-after-file=path]...
//        [--lenient-eval] [--repo=path] [--chrome=path] [--timeout=240000]
//
// Exit codes: 0 ok · 1 setup/server failure · 2 boot failure · 3 start failure ·
//             4 eval failure · 5 timeout · 6 screenshot failure · 64 bad usage.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vmArgv = process.argv.slice(2);
if (!vmArgv.length || vmArgv[0].startsWith('--')) {
  console.error('usage: shot9.mjs <outPrefix> [--day=0.02 --photo --wait=2500 --eval=js ...]');
  process.exit(64);
}
const prefix = vmArgv[0].replace(/\.png$/, '');
const opt = {};
const evals = [], evalsAfter = [];
const KNOWN = new Set(['day', 'warp', 'photo', 'wait', 'w', 'h', 'quality', 'query', 'storm',
  'frames', 'frame-ms', 'port', 'serve', 'repo', 'chrome', 'timeout', 'lenient-eval',
  'probe', 'capture-delay', 'snap', 'view', 'stop-loop', 'eval', 'eval-file', 'eval-after', 'eval-after-file']);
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

// Standard R8/R9 viewpoints (same x,z,forward table as the Blender preview set; warp face =
// pos - forward*100 so the ±4 m stance search cannot tilt the heading).  --view=start|hub|
// site_n|site_s|site_e|site_w sets --warp unless --warp was given explicitly.
const VIEW_TABLE = {
  start: [-22, -33.6, 78, -33.6], hub: [0, 0, 0, -100],
  site_n: [0, -175, 0, -75], site_s: [0, 175, 0, 75],
  site_e: [175, 0, 75, 0], site_w: [-175, 0, -75, 0],
};
if (opt.view !== undefined) {
  if (!VIEW_TABLE[opt.view]) { console.error('unknown --view ' + opt.view + ' (start|hub|site_n|site_s|site_e|site_w)'); process.exit(64); }
  if (!opt.warp) opt.warp = VIEW_TABLE[opt.view].join(',');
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
ws.addEventListener('message', ev => {
  let m; try { m = JSON.parse(ev.data); } catch { return; }
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); return; }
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

// ── page: boot → start → setup → evals → settle → info → screenshot ─────────────────────────────
await send('Page.enable');
await send('Runtime.enable');
await send('Log.enable');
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
  const r = await evalRaw(`(() => { const r = window.__RSB; const b = document.getElementById('start-btn'); if (!r || !b || !r.state) return null; return { started: r.state.started, loader: document.getElementById('loader')?.className || null, btn: b.offsetParent !== null }; })()`);
  boot = r.ok ? r.value : null;
  if (boot && boot.btn && !boot.started) { bootAt = Date.now(); break; }
  await sleepMs(250);
}
if (!boot || !bootAt) {
  console.error('boot failed: ' + JSON.stringify(boot) + ' ' + errTail.slice(-300));
  cleanup(2);
}
if (opt.quality) await evalRaw(`(() => { try { const k = 'rsb.settings'; const s = JSON.parse(localStorage.getItem(k) || '{}'); s.quality = ${JSON.stringify(String(opt.quality))}; localStorage.setItem(k, JSON.stringify(s)); } catch {} return true; })()`);

const startT = Date.now();
{
  const r = await evalRaw(`document.getElementById('start-btn').click(); true`);
  if (!r.ok) { console.error('start click failed: ' + r.error); cleanup(3); }
}
let started = false;
for (let i = 0; i < 320; i++) {
  const r = await evalRaw(`!!window.__RSB?.state?.started`);
  if (r.ok && r.value === true) { started = true; break; }
  await sleepMs(250);
}
if (!started) { console.error('start failed'); cleanup(3); }
const startedAt = Date.now();

const setup = [];
async function stepEval(expr, label) {
  const r = await evalRaw(expr);
  if (!r.ok && opt['lenient-eval'] === undefined) { console.error('eval failed: ' + label + ' :: ' + r.error); cleanup(4); }
  return r;
}
if (opt.day !== undefined) {
  const r = await stepEval(`window.__RSB.setDay(${+opt.day})`, 'setDay');
  setup.push({ step: 'day', arg: +opt.day, ok: r.ok, value: r.value ?? null });
}
if (opt.warp) {
  const [x, z, tx, tz] = String(opt.warp).split(',').map(Number);
  const r = await stepEval(`window.__RSB.warp(${x}, ${z}, [${tx}, ${tz}], 4)`, 'warp');
  setup.push({ step: 'warp', arg: [x, z, tx, tz], ok: r.ok, value: r.value ?? null });
}
if (opt.photo) {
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

const evalResults = [];
for (const e of evals) {
  const et = Date.now();
  const r = await stepEval(e.src, e.label);
  evalResults.push({ label: e.label, ok: r.ok, ms: Date.now() - et, value: r.value ?? null, error: r.error ?? null });
}
const waitMs = +(opt.wait || 4000);
const waitT = Date.now();
await sleepMs(waitMs);
const frames = +(opt.frames ?? 6), frameMs = +(opt['frame-ms'] ?? 120);
const framesT = Date.now();
for (let i = 0; i < frames; i++) {
  await evalRaw(`window.__RSB.shootFrame ? window.__RSB.shootFrame(1/30) : null`);
  await sleepMs(frameMs);
}
const framesDoneT = Date.now();
for (const e of evalsAfter) {
  const et = Date.now();
  const r = await stepEval(e.src, e.label);
  evalResults.push({ label: e.label, ok: r.ok, ms: Date.now() - et, value: r.value ?? null, error: r.error ?? null, after: true });
}

// One whole composer frame with info accumulation, so calls/tris cover every pass
// (scene — ssao — bloom — anamorphic — final — fxaa), not just the last fullscreen quad.
// shoot.mjs read r.renderer (undefined on __RSB) and per-pass info, hence its old JSON error.
const frameStatsRes = opt.probe === '0' ? { ok: true, value: null } : await evalRaw(`(() => { try {
  const r = window.__RSB; const post = r.post(); const rn = post.composer.renderer;
  const prev = rn.info.autoReset; rn.info.autoReset = false; rn.info.reset();
  post.composer.render();
  const i = rn.info.render, m = rn.info.memory, pr = rn.info.programs;
  const out = { calls: i.calls, triangles: i.triangles, points: i.points, lines: i.lines, frame: i.frame,
    geometries: m.geometries, textures: m.textures, programs: pr ? pr.length : null };
  rn.info.autoReset = prev; rn.info.reset();
  return out;
} catch (e) { return { error: String(e && e.message || e) }; } })()`);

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
  } : null);
  safe('envTune', () => env && env.tune ? JSON.parse(JSON.stringify(env.tune)) : null);
  safe('envFlash', () => env && typeof env.flash === 'number' ? rn(env.flash, 4) : null);
  safe('skyUniforms', () => {
    const u = env && env.sky && env.sky.mat && env.sky.mat.uniforms; if (!u) return null;
    const names = ['uDay', 'uDayRaw', 'uStorm', 'uTime', 'uMoonF', 'uGlowW', 'uShow', 'uFlash', 'uGlow', 'uAuroraW'];
    const o = {};
    for (const n of names) if (u[n] && typeof u[n].value === 'number') o[n] = rn(u[n].value, 4);
    if (u.uSunDir && u.uSunDir.value) o.uSunDirY = rn(u.uSunDir.value.y, 4);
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
      o.final = f;
    }
    return o;
  });
  safe('camera', () => {
    const c = r.camera ? r.camera() : null; if (!c) return null;
    return { pos: vec3(c.position), fov: rn(c.fov, 2), near: rn(c.near, 3), far: rn(c.far, 1) };
  });
  safe('rover', () => {
    const s = r.state || {}; const p = r.phys ? r.phys() : null;
    return { pos: Array.isArray(s.pos) ? s.pos.map(v => rn(v, 2)) : null, yaw: rn(p && p.yaw, 4), speed: rn(p && p.speed, 3) };
  });
  safe('neon', () => r.neon ? r.neon() : null);
  safe('megacity', () => {
    const m = r.megacity ? r.megacity() : null; if (!m) return null;
    return { missing: m.missing || [], stats: m.stats || null };
  });
  safe('showOn', () => rn(r.showOn, 3));
  safe('modules', () => ({
    neonWeather: !!r.neonWeather, neonLife: !!r.neonLife, skyHolo: !!r.skyHolo, megacity: !!r.megacity,
    others: ['wetGround', 'thunder', 'nightAudio', 'nightShow'].filter(k => !!r[k]),
  }));
  return out;
}
const gatherRes = await evalRaw(`(${gatherInPage.toString()})()`);
if (!gatherRes.ok) { console.error('gather failed: ' + gatherRes.error); cleanup(6); }
const gathered = gatherRes.value || {};

// Stop the renderer's animation loop before the capture.  In photo mode tick() re-runs the whole
// composer every rAF; while Page.captureScreenshot waits for SwiftShader to drain, those extra
// frames pile up behind it (33-93 s captures measured on a shared 4-core box).  Stopping the
// loop leaves the last composer.render() frame in the canvas; the capture then costs a fraction
// of that.  --stop-loop=0 keeps the loop running (old shoot.mjs-like behaviour).
let loopStopped = false;
if (opt['stop-loop'] !== '0') {
  const r = await evalRaw(`(() => { try { window.__RSB.post().composer.renderer.setAnimationLoop(null); return true; } catch (e) { return false; } })()`);
  loopStopped = !!(r.ok && r.value === true);
  if (loopStopped) await sleepMs(250);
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
    await evalRaw(`(() => { try { window.__RSB.shootFrame ? window.__RSB.shootFrame(1/30) : window.__RSB.post().composer.render(); return true; } catch (e) { return false; } })()`);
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
  const failRec = { tool: 'shot9.mjs', ok: false, error: 'blank capture (< ' + minPngBytes + ' B)', prefix,
    bytes: pngBuf ? pngBuf.length : 0, captures, argv: vmArgv, options: opt,
    hint: opt.photo ? 'photo orbit camera may be inside geometry — try --view=start (or one of hub/site_n/site_s/site_e/site_w)' : 'check WebGL render' };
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
const info = {
  // headline numbers (same names shoot.mjs promised)
  fps: gathered.fps ?? null,
  calls: fsRes ? fsRes.calls : null,
  tris: fsRes ? fsRes.triangles : null,
  quality: gathered.quality ?? null,
  nightF: envState.nightF ?? null, duskF: envState.duskF ?? null, dayF: envState.dayF ?? null, stormF: envState.stormF ?? null,
  fogDensity: gathered.fogDensity ?? null,
  pixelRatio: gathered.pixelRatio ?? null,
  drawSize: gathered.drawSize ?? null,
  // full snapshot
  frameStats: fsRes,
  state: stateObj,
  envState,
  fogColor: gathered.fogColor ?? null,
  lights: gathered.lights ?? null,
  envTune: gathered.envTune ?? null,
  envFlash: gathered.envFlash ?? null,
  skyUniforms: gathered.skyUniforms ?? null,
  post: gathered.post ?? null,
  camera: gathered.camera ?? null,
  rover: gathered.rover ?? null,
  neon: gathered.neon ?? null,
  megacity: gathered.megacity ?? null,
  showOn: gathered.showOn ?? null,
  loopStopped,
  modules: gathered.modules ?? null,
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
  tool: 'shot9.mjs',
  version: 1,
  ok: true,
  prefix,
  png: `${prefix}.png`,
  json: `${prefix}.json`,
  bytes: pngBuf.length,
  captures,
  width: W, height: H,
  url: pageUrl,
  argv: vmArgv,
  options: { view: opt.view || null, day: opt.day !== undefined ? +opt.day : null, warp: opt.warp || null, photo: !!opt.photo, snap: opt.photo ? +(opt.snap ?? ((opt.warp || opt.view) ? 90 : 0)) : 0, storm: !!opt.storm, wait: waitMs, frames, frameMs, quality: opt.quality || null, query: opt.query || null },
  timing: {
    totalMs: Date.now() - t0, chromeStartMs: bootAt - chromeT0, bootMs: bootAt - navT,
    startMs: startedAt - bootAt, waitMs, framesMs: framesDoneT - framesT, prepMs: shotT - framesDoneT, shotMs, captures,
  },
  host: { node: process.version, platform: process.platform, serverSpawned, port: PORT, devPort },
  info,
  consoleTail: errTail.slice(-1200),
};
fs.writeFileSync(`${prefix}.json`, JSON.stringify(record, null, 1) + '\n');

const summary = {
  ok: true, png: record.png, json: record.json, bytes: record.bytes,
  ms: record.timing.totalMs, bootMs: record.timing.bootMs,
  fps: info.fps, calls: info.calls, tris: info.tris, quality: info.quality,
  nightF: info.nightF, duskF: info.duskF, stormF: info.stormF, fogDensity: info.fogDensity,
  evals: evalResults.map(e => ({ label: e.label, ok: e.ok, ms: e.ms })),
  console: { exceptions: info.console.exceptions.length, errors: info.console.errors.length, warnings: info.console.warnings.length },
};
process.stdout.write(JSON.stringify(summary) + '\n', () => cleanup(0));
