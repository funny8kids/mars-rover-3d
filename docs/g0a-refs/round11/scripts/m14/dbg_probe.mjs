#!/usr/bin/env node
// dbg_probe.mjs — m14 development harness: same boot/warp/photo/settle sequence as shot10.mjs
// but WITHOUT the 34 s Page.captureScreenshot, so in-page probe mechanics can be debugged
// cheaply.  Official sweep measurements still run through m13 shot10.mjs (PNG per view).
// Usage: node scripts/dbg_probe.mjs <view> <eval-after-file> [--q=std]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const vmArgv = process.argv.slice(2);
const view = vmArgv[0];
const evalFile = vmArgv[1];
const repo = path.resolve(path.join(__dirname, '../../../..')); // m14 -> smy3piz6g -> .ultramath -> repo
const P = {
  start: [-22, -33.6, 78, -33.6], hub: [0, 0, 0, -100],
  site_n: [0, -175, 0, -75], site_s: [0, 175, 0, 75], site_e: [175, 0, 75, 0], site_w: [-175, 0, -75, 0],
}[view];
if (!P) { console.error('unknown view ' + view); process.exit(64); }
const W = 1280, H = 720, PORT = 5173;
const CHROME = path.join(repo, '.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const LOGF = path.join(__dirname, '..', '.scratch', 'dbg_probe.log');
const log = (m) => { try { fs.appendFileSync(LOGF, `[${((Date.now()-t0)/1000).toFixed(1)}s] ${m}\n`); } catch {} };

let chromeProc = null, ws = null, exited = false;
function killGroup(p) { if (!p || !p.pid) return; try { process.kill(-p.pid, 'SIGKILL'); } catch {} try { p.kill('SIGKILL'); } catch {} }
function cleanup(code) { if (exited) return; exited = true; try { ws && ws.close(); } catch {} killGroup(chromeProc); process.exit(code); }
process.on('uncaughtException', (e) => { console.error('FATAL', e && e.stack || e); cleanup(1); });
process.on('unhandledRejection', (e) => { console.error('FATAL', e && e.stack || e); cleanup(1); });

const devPort = 9300 + (process.pid % 400);
const t0 = Date.now();
chromeProc = spawn(CHROME, ['--no-sandbox', `--remote-debugging-port=${devPort}`, '--use-angle=swiftshader',
  '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--window-size=${W},${H}`, '--mute-audio',
  '--disable-dev-shm-usage', '--hide-scrollbars', 'about:blank'], { stdio: ['ignore', 'pipe', 'pipe'], detached: true });
chromeProc.stderr.on('data', () => {}); chromeProc.stdout.on('data', () => {});
async function devtoolsUrl() {
  for (let i = 0; i < 100; i++) {
    try { const j = await (await fetch(`http://127.0.0.1:${devPort}/json/list`)).json(); const p = j.find(t => t.type === 'page'); if (p && p.webSocketDebuggerUrl) return p.webSocketDebuggerUrl; } catch {}
    await sleep(200);
  }
  throw new Error('devtools timeout');
}
ws = new WebSocket(await devtoolsUrl());
await new Promise((res, rej) => { ws.addEventListener('open', res, { once: true }); ws.addEventListener('error', () => rej(new Error('ws error')), { once: true }); });
let msgId = 0; const pending = new Map();
ws.addEventListener('message', (ev) => { let m; try { m = JSON.parse(ev.data); } catch { return; } if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
function send(method, params = {}, timeoutMs = 300000) {
  return new Promise((res, rej) => { const id = ++msgId; const tm = setTimeout(() => { pending.delete(id); rej(new Error('CDP timeout ' + method)); }, timeoutMs); pending.set(id, m => { clearTimeout(tm); res(m); }); ws.send(JSON.stringify({ id, method, params })); });
}
async function evalRaw(expression, timeoutMs = 120000) {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true, timeout: timeoutMs }, timeoutMs + 5000);
  const res = r.result || {};
  if (res.exceptionDetails) { const d = res.exceptionDetails; return { ok: false, error: [d.text, d.exception?.description].filter(Boolean).join(' ').slice(0, 900) }; }
  const rr = res.result || {}; let value = rr.value; if (value === undefined) value = rr.unserializableValue !== undefined ? String(rr.unserializableValue) : null;
  return { ok: true, value };
}
await send('Page.enable'); await send('Runtime.enable');
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
await send('Page.addScriptToEvaluateOnNewDocument', { source: `try { const k='rsb.settings'; const s=JSON.parse(localStorage.getItem(k)||'{}'); s.quality='std'; localStorage.setItem(k, JSON.stringify(s)); } catch {}` });
await send('Page.navigate', { url: `http://127.0.0.1:${PORT}/index.html` });
let ok = false;
for (let i = 0; i < 240; i++) {
  const r = await evalRaw(`(() => { const r = window.__RSB; const b = document.getElementById('start-btn'); if (!r || !b || !r.state) return null; return { started: r.state.started, btn: b.offsetParent !== null }; })()`);
  if (r.ok && r.value && r.value.btn && !r.value.started) { ok = true; break; }
  await sleep(250);
}
log('boot ' + ok); if (!ok) { console.error('boot failed'); cleanup(2); }
const bootMs = Date.now() - t0;
await evalRaw(`document.getElementById('start-btn').click(); true`);
let started = false;
for (let i = 0; i < 320; i++) { const r = await evalRaw(`!!window.__RSB?.state?.started`); if (r.ok && r.value === true) { started = true; break; } await sleep(250); }
log('started ' + started); if (!started) { console.error('start failed'); cleanup(3); }
const frozen = vmArgv[2] === 'frozen';
log('setDay'); await evalRaw(`window.__RSB.setDay(0.02)`);
log('warp'); await evalRaw(`window.__RSB.warp(${P[0]}, ${P[1]}, [${P[2]}, ${P[3]}], 4)`);
if (frozen) {
  log('freeze'); await evalRaw(`(() => { try { window.__RSB.post().composer.renderer.setAnimationLoop(null); return true; } catch (e) { return false; } })()`);
  await sleep(200); log('readydone');
} else {
  log('photo'); await evalRaw(`window.__RSB.photo(true)`);
  log('snap90'); await evalRaw(`(() => { const r = window.__RSB; for (let i = 0; i < 90; i++) r.frame(1/30); return true; })()`); log('snap90done');
  await sleep(2500); log('waitdone');
  for (let i = 0; i < 6; i++) { await evalRaw(`window.__RSB.shootFrame ? window.__RSB.shootFrame(1/30) : null`); await sleep(120); }
  log('framesdone');
} const src = fs.readFileSync(path.resolve(evalFile), 'utf8');
const tEval = Date.now();
if (src.trimStart().startsWith('[')) {
  const steps = JSON.parse(src);
  const outs = [];
  for (const st of steps) {
    const t1 = Date.now();
    let r;
    try { r = await evalRaw(st.src, st.timeout || 20000); } catch (e) { r = { ok: false, error: String(e && e.message || e) }; }
    const ms = Date.now() - t1;
    log('step ' + st.name + ' ' + ms + 'ms ok=' + r.ok + (r.ok ? '' : ' err=' + r.error));
    outs.push({ name: st.name, ms, ok: r.ok, value: r.ok ? r.value : r.error });
  }
  fs.writeFileSync(path.join(__dirname, '..', '.scratch', 'dbg_last.json'), JSON.stringify(outs, null, 1));
  console.log(JSON.stringify({ ok: true, view, bootMs, steps: outs.length, totalMs: Date.now() - t0 }));
  cleanup(0);
}
const r = await evalRaw(src, 110000);
const evalMs = Date.now() - tEval; log('evaldone ' + evalMs + ' ok=' + r.ok);
if (!r.ok) { console.error('eval failed: ' + r.error); cleanup(4); }
fs.writeFileSync(path.join(__dirname, '..', '.scratch', 'dbg_last.json'), JSON.stringify(r.value, null, 1));
console.log(JSON.stringify({ ok: true, view, bootMs, evalMs, totalMs: Date.now() - t0, nResults: r.value && r.value.results ? r.value.results.length : null }));
cleanup(0);
