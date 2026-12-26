#!/usr/bin/env node
// static_scan.mjs — RED STARBASE R10 static resource / 404 scanner (m16).
//
// Deterministic (no Date / Math.random in the JSON, sorted arrays): answers
// "does every resource the game names resolve to a real file — and, with the
// default HTTP checks, to HTTP 200 from tools/serve.py?"
//
// What is collected
//   1. index.html literal refs: <link href>, <script src>, <img src>, srcset,
//      inline style url(...), importmap entries (bare-specifier map).
//   2. CSS literal refs: url(...) and @import in every src/**/*.css.
//   3. JS ES imports (static + literal dynamic import()), resolved relative to
//      the importing module; bare specifiers resolved through the importmap.
//   4. JS runtime literal resource strings (fetch / new Audio / .src / ...).
//   5. Template literals + string concatenations that build resource paths,
//      expanded from their identifier domains (loadModel roster, SFX bank,
//      track names, flight parts, same-file string arrays).
//   6. loadModel() / loader() roster: literal args, ternaries, spec.asset
//      object properties, for..of arrays and .map() over const arrays
//      (spread, KENNEY.map(K) template helpers, ...).
//   7. Every file under public/ at its vite URL (/rel), resolved with vite's
//      rule "repo root first, then public/" (assets -> public/assets symlink
//      included), marked referenced / unreferenced.
//   8. HTTP 200 checks (default on; reuses 127.0.0.1:5173 or spawns
//      tools/serve.py on a free port) for every public/ URL and every
//      resolved reference URL.
//   9. Optional --net: cold-boots index.html in chrome-headless-shell
//      (SwiftShader), clicks start, records every Network response and flags
//      status >= 400 / loadingFailed.
//
// Usage (from anywhere; paths resolve from this file):
//   node static_scan.mjs [--out=audits/static_scan.json] [--quiet]
//        [--repo=<path>] [--src=src] [--public=public]
//        [--no-http] [--http-url=http://127.0.0.1:5173] [--no-serve]
//        [--net] [--net-wait=8000] [--net-timeout=180000] [--net-no-start] [--chrome=<path>]
//   --out is relative to $OUT (.ultramath/<swarm>/m16) unless absolute.
//
// Exit codes: 0 = clean (0 missing, 0 non-200, 0 net failures)
//             1 = at least one missing ref / non-200 / net failure
//             2 = usage or setup error
import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');

// ── CLI ──────────────────────────────────────────────────────────────────────
const argv = process.argv.slice(2);
const opt = {};
for (const a of argv) {
  const m = /^--([^=]+)(?:=(.*))?$/.exec(a);
  if (m) opt[m[1]] = m[2] === undefined ? true : m[2];
  else { console.error('bad argument: ' + a); process.exit(2); }
}
const KNOWN = new Set(['out', 'quiet', 'repo', 'src', 'public', 'no-http', 'http-url', 'no-serve',
  'net', 'net-wait', 'net-timeout', 'net-no-start', 'chrome', 'timeout']);
for (const k of Object.keys(opt)) if (!KNOWN.has(k)) { console.error('unknown option: --' + k); process.exit(2); }

const REPO = path.resolve(process.cwd(), opt.repo && opt.repo !== true ? String(opt.repo) : path.join(HERE, '../../../..'));
const SRC_REL = opt.src && opt.src !== true ? String(opt.src) : 'src';
const PUB_REL = opt.public && opt.public !== true ? String(opt.public) : 'public';
const OUT_JSON = opt.out && opt.out !== true ? path.resolve(OUT, String(opt.out)) : null;
const QUIET = !!opt.quiet;
const HTTP_ON = !opt['no-http'];
const HTTP_URL_ARG = opt['http-url'] && opt['http-url'] !== true ? String(opt['http-url']).replace(/\/+$/, '') : null;
const ALLOW_SPAWN_SERVER = !opt['no-serve'];
const NET_ON = !!opt.net;
const NET_WAIT = +(opt['net-wait'] ?? 8000);
const NET_TIMEOUT_MS = +(opt['net-timeout'] ?? 180000); // menu-ready and start each get this budget
const NET_START = !opt['net-no-start'];
const CHROME = path.resolve(REPO, opt.chrome && opt.chrome !== true ? String(opt.chrome)
  : '.scratch/chrome/chrome-headless-shell-linux64/chrome-headless-shell');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const posix = (p) => p.split(path.sep).join('/');
const sha16 = (buf) => crypto.createHash('sha256').update(buf).digest('hex').slice(0, 16);
const isFile = (p) => { try { return fs.statSync(p).isFile(); } catch { return false; } };
const isDir = (p) => { try { return fs.statSync(p).isDirectory(); } catch { return false; } };

function walk(dir, out = []) {
  let ents;
  try { ents = fs.readdirSync(dir, { withFileTypes: true }); } catch { return out; }
  ents.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  for (const e of ents) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (e.isFile()) out.push(p);
  }
  return out;
}

// ── source lexer helpers ─────────────────────────────────────────────────────
function skipString(src, i) {
  const q = src[i]; const n = src.length; i++;
  while (i < n) {
    const c = src[i];
    if (c === '\\') { i += 2; continue; }
    if (c === q) return i + 1;
    if (c === '\n') return i; // unterminated
    i++;
  }
  return n;
}
function skipTemplate(src, i) {
  const n = src.length; i++; // skip opening `
  while (i < n) {
    const c = src[i];
    if (c === '\\') { i += 2; continue; }
    if (c === '`') return i + 1;
    if (c === '$' && src[i + 1] === '{') {
      i += 2; let depth = 1;
      while (i < n && depth > 0) {
        const d = src[i];
        if (d === '\\') { i += 2; continue; }
        if (d === "'" || d === '"') { i = skipString(src, i); continue; }
        if (d === '`') { i = skipTemplate(src, i); continue; }
        if (d === '/' && src[i + 1] === '/') { while (i < n && src[i] !== '\n') i++; continue; }
        if (d === '/' && src[i + 1] === '*') { i += 2; while (i < n && !(src[i] === '*' && src[i + 1] === '/')) i++; i += 2; continue; }
        if (d === '{') depth++;
        else if (d === '}') depth--;
        i++;
      }
      continue;
    }
    i++;
  }
  return n;
}
// Replace comments with spaces (newlines kept so line numbers stay valid).
function stripComments(src) {
  const n = src.length; const out = []; let i = 0;
  let prevSig = '', prevWord = '';
  const REGEX_PREV = '(,=:[!&|?{};+-*%~^<>';
  const REGEX_WORDS = new Set(['return', 'typeof', 'case', 'in', 'of', 'new', 'delete', 'void', 'throw', 'else', 'do', 'yield', 'await']);
  while (i < n) {
    const c = src[i], d = src[i + 1];
    if (c === '/' && d === '/') { while (i < n && src[i] !== '\n') { out.push(' '); i++; } continue; }
    if (c === '/' && d === '*') {
      out.push(' ', ' ', ' '); i += 2;
      while (i < n && !(src[i] === '*' && src[i + 1] === '/')) { out.push(src[i] === '\n' ? '\n' : ' '); i++; }
      if (i < n) { out.push(' ', ' '); i += 2; }
      continue;
    }
    if (c === "'" || c === '"') {
      const st = i; i = skipString(src, i);
      out.push(src.slice(st, i)); prevSig = c; prevWord = ''; continue;
    }
    if (c === '`') {
      const st = i; i = skipTemplate(src, i);
      // keep the template text verbatim: extractTemplates() needs it, and the
      // resource regexes look at templates separately.
      out.push(src.slice(st, i)); prevSig = '`'; prevWord = ''; continue;
    }
    const canRegex = !prevSig || REGEX_PREV.includes(prevSig) || REGEX_WORDS.has(prevWord);
    if (c === '/' && canRegex) {
      const st = i; i++; let inClass = false;
      while (i < n) {
        const ch = src[i]; i++;
        if (ch === '\\' && i < n) { i++; continue; }
        if (ch === '[') inClass = true;
        else if (ch === ']') inClass = false;
        else if (ch === '/' && !inClass) break;
        else if (ch === '\n') break;
      }
      out.push(src.slice(st, i)); prevSig = '/'; prevWord = ''; continue;
    }
    out.push(c);
    if (!/\s/.test(c)) {
      if (/[A-Za-z0-9_$]/.test(c)) prevWord = /[A-Za-z0-9_$]/.test(prevSig) ? prevWord + c : c;
      else prevWord = '';
      prevSig = c;
    }
    i++;
  }
  return out.join('');
}
function lineAt(src, idx) {
  let line = 1;
  for (let i = 0; i < idx && i < src.length; i++) if (src[i] === '\n') line++;
  return line;
}
function matchBracket(s, openIdx) {
  const open = s[openIdx];
  const close = open === '(' ? ')' : open === '[' ? ']' : open === '{' ? '}' : null;
  if (!close) return -1;
  let depth = 0;
  for (let i = openIdx; i < s.length; i++) {
    const c = s[i];
    if (c === "'" || c === '"') { i = skipString(s, i) - 1; continue; }
    if (c === '`') { i = skipTemplate(s, i) - 1; continue; }
    if (c === open) depth++;
    else if (c === close) { depth--; if (depth === 0) return i; }
  }
  return -1;
}
function splitTopLevel(s, sep = ',') {
  const parts = []; let depth = 0; let start = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === "'" || c === '"') { i = skipString(s, i) - 1; continue; }
    if (c === '`') { i = skipTemplate(s, i) - 1; continue; }
    if ('([{'.includes(c)) depth++;
    else if (')]}'.includes(c)) depth--;
    else if (c === sep && depth === 0) { parts.push(s.slice(start, i)); start = i + 1; }
  }
  parts.push(s.slice(start));
  return parts.map((x) => x.trim()).filter((x) => x.length);
}
function parseStrLit(s) {
  if (s.length < 2) return null;
  const q = s[0];
  if ((q !== "'" && q !== '"') || s[s.length - 1] !== q) return null;
  const body = s.slice(1, -1);
  if (q === '"') { try { return JSON.parse(s); } catch { return null; } }
  let out = '';
  for (let i = 0; i < body.length; i++) {
    const c = body[i];
    if (c === '\\' && i + 1 < body.length) {
      const d = body[++i];
      out += d === 'n' ? '\n' : d === 't' ? '\t' : d === 'r' ? '\r' : d;
    } else out += c;
  }
  return out;
}

// All template literals of a source (original text), with line + ${expr} list.
function extractTemplates(src) {
  const res = []; const n = src.length; let i = 0;
  let prevSig = '', prevWord = '';
  const REGEX_PREV = '(,=:[!&|?{};+-*%~^<>';
  const REGEX_WORDS = new Set(['return', 'typeof', 'case', 'in', 'of', 'new', 'delete', 'void', 'throw', 'else', 'do', 'yield', 'await']);
  while (i < n) {
    const c = src[i], d = src[i + 1];
    if (c === '/' && d === '/') { while (i < n && src[i] !== '\n') i++; continue; }
    if (c === '/' && d === '*') { i += 2; while (i < n && !(src[i] === '*' && src[i + 1] === '/')) i++; i += 2; continue; }
    if (c === "'" || c === '"') { i = skipString(src, i); prevSig = c; prevWord = ''; continue; }
    if (c === '`') {
      const st = i;
      const end = skipTemplate(src, i);
      const raw = src.slice(st, end);
      // split content into chunks/exprs
      const body = raw.slice(1, -1);
      const chunks = []; const exprs = [];
      let cur = '';
      for (let k = 0; k < body.length; k++) {
        const ch = body[k];
        if (ch === '\\') { cur += ch + (body[k + 1] ?? ''); k++; continue; }
        if (ch === '$' && body[k + 1] === '{') {
          let dep = 1; let k2 = k + 2;
          while (k2 < body.length && dep > 0) {
            const c2 = body[k2];
            if (c2 === "'" || c2 === '"') { k2 = skipString(body, k2); continue; }
            if (c2 === '`') { k2 = skipTemplate(body, k2); continue; }
            if (c2 === '{') dep++;
            else if (c2 === '}') dep--;
            k2++;
          }
          chunks.push(cur); cur = '';
          exprs.push(body.slice(k + 2, k2 - 1).trim());
          k = k2 - 1;
          continue;
        }
        cur += ch;
      }
      chunks.push(cur);
      res.push({ raw, chunks, exprs, line: lineAt(src, st), index: st });
      i = end; prevSig = '`'; prevWord = ''; continue;
    }
    const canRegex = !prevSig || REGEX_PREV.includes(prevSig) || REGEX_WORDS.has(prevWord);
    if (c === '/' && canRegex) {
      i++; let inClass = false;
      while (i < n) {
        const ch = src[i]; i++;
        if (ch === '\\' && i < n) { i++; continue; }
        if (ch === '[') inClass = true;
        else if (ch === ']') inClass = false;
        else if (ch === '/' && !inClass) break;
        else if (ch === '\n') break;
      }
      prevSig = '/'; prevWord = ''; continue;
    }
    if (!/\s/.test(c)) {
      if (/[A-Za-z0-9_$]/.test(c)) prevWord = /[A-Za-z0-9_$]/.test(prevSig) ? prevWord + c : c;
      else prevWord = '';
      prevSig = c;
    }
    i++;
  }
  return res;
}

// ── vite-style URL resolution: repo root first, public/ fallback ─────────────
function normUrl(u) {
  let s = String(u).split('#')[0].split('?')[0];
  if (!s.startsWith('/')) s = '/' + s;
  s = path.posix.normalize(s);
  if (s.length > 1 && s.endsWith('/')) s = s.slice(0, -1);
  return s;
}
function resolveVite(urlPath) {
  const rel = normUrl(urlPath).replace(/^\/+/, '');
  const rootPath = path.join(REPO, rel);
  const pubPath = path.join(REPO, PUB_REL, rel);
  const rootOk = rel !== '' && isFile(rootPath);
  const pubOk = rel !== '' && isFile(pubPath);
  let via = null, file = null;
  if (rootOk) {
    file = rootPath;
    if (pubOk) {
      let same = false;
      try { same = fs.realpathSync(rootPath) === fs.realpathSync(pubPath); } catch { same = false; }
      via = same ? 'public-via-root-symlink' : 'root';
    } else via = 'root';
  } else if (pubOk) { file = pubPath; via = 'public'; }
  return { url: normUrl(urlPath), rel: posix(rel), root: rootOk, public: pubOk, exists: rootOk || pubOk, via, file };
}

// ── collectors ───────────────────────────────────────────────────────────────
const missing = [];   // { kind, raw, url, from, line, note }
const refs = [];      // resolved refs { kind, raw, url, from, line, exists, via }
function addRef(kind, raw, url, from, line, extra = {}) {
  const r = resolveVite(url);
  const rec = { kind, raw, url: r.url, from, line, exists: r.exists, via: r.via, file: r.rel, ...extra };
  refs.push(rec);
  if (!r.exists) missing.push({ kind, raw, url: r.url, from, line, note: extra.note || null });
  return rec;
}

// 1. index.html
const htmlPath = path.join(REPO, 'index.html');
const htmlSrc = fs.existsSync(htmlPath) ? fs.readFileSync(htmlPath, 'utf8') : '';
const indexHtml = { file: 'index.html', refs: [], importmap: null };
if (!htmlSrc) missing.push({ kind: 'index-html', raw: 'index.html', url: '/index.html', from: 'index.html', line: 1, note: 'missing index.html' });
{
  const clean = stripComments(htmlSrc);
  const attrRe = /\b(href|src|poster)\s*=\s*(?:"([^"]*)"|'([^']*)')/gi;
  let m;
  while ((m = attrRe.exec(clean))) {
    const raw = (m[2] ?? m[3] ?? '').trim();
    if (!raw || /^(?:data:|https?:|mailto:|javascript:|#)/i.test(raw) || raw.startsWith('{{')) continue;
    const line = lineAt(clean, m.index);
    const url = raw.startsWith('/') ? normUrl(raw) : normUrl('/' + raw);
    indexHtml.refs.push(addRef('html-attr', raw, url, 'index.html', line, { attr: m[1].toLowerCase() }));
  }
  const srcsetRe = /\bsrcset\s*=\s*(?:"([^"]*)"|'([^']*)')/gi;
  while ((m = srcsetRe.exec(clean))) {
    const raw = m[1] ?? m[2] ?? '';
    for (const part of raw.split(',')) {
      const u = part.trim().split(/\s+/)[0];
      if (!u || /^(?:data:|https?:)/i.test(u)) continue;
      indexHtml.refs.push(addRef('html-srcset', u, normUrl(u), 'index.html', lineAt(clean, m.index)));
    }
  }
  // inline url(...) (style blocks / attributes)
  const urlRe = /url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)/gi;
  while ((m = urlRe.exec(clean))) {
    const raw = (m[1] ?? m[2] ?? m[3] ?? '').trim();
    if (!raw || /^(?:data:|https?:|#)/i.test(raw)) continue;
    indexHtml.refs.push(addRef('html-url', raw, normUrl('/' + raw.replace(/^\.?\//, '')), 'index.html', lineAt(clean, m.index)));
  }
  // importmap
  const imRe = /<script\b[^>]*type\s*=\s*["']importmap["'][^>]*>([\s\S]*?)<\/script>/i;
  const im = imRe.exec(htmlSrc);
  if (im) {
    try {
      const j = JSON.parse(im[1]);
      const imports = j.imports || {};
      const entries = [];
      for (const [spec, target] of Object.entries(imports)) {
        const isPrefix = spec.endsWith('/');
        const t = String(target);
        if (/^(?:https?:)/i.test(t)) { entries.push({ spec, target: t, kind: 'remote', exists: true, via: 'remote' }); continue; }
        if (isPrefix) {
          const dirUrl = normUrl(t);
          const rel = dirUrl.replace(/^\/+/, '');
          const ok = isDir(path.join(REPO, rel)) || isDir(path.join(REPO, PUB_REL, rel));
          entries.push({ spec, target: t, prefix: true, dir: dirUrl, exists: ok, via: ok ? 'dir' : null });
          if (!ok) missing.push({ kind: 'importmap-prefix', raw: `${spec} -> ${t}`, url: dirUrl, from: 'index.html', line: lineAt(htmlSrc, im.index), note: 'prefix dir missing' });
        } else {
          const r = addRef('importmap', `${spec} -> ${t}`, normUrl(t), 'index.html', lineAt(htmlSrc, im.index));
          entries.push({ spec, target: t, url: r.url, exists: r.exists, via: r.via });
        }
      }
      indexHtml.importmap = { imports: entries };
    } catch (e) {
      indexHtml.importmap = { error: String(e && e.message || e) };
      missing.push({ kind: 'importmap-json', raw: 'importmap', url: '/index.html', from: 'index.html', line: lineAt(htmlSrc, im.index), note: String(e && e.message || e) });
    }
  }
}

// 2. CSS
const cssFiles = walk(path.join(REPO, SRC_REL)).filter((f) => f.endsWith('.css')).sort();
const css = [];
for (const f of cssFiles) {
  const rel = posix(path.relative(REPO, f));
  const url = '/' + rel;
  const baseDir = path.posix.dirname(url);
  const src = fs.readFileSync(f, 'utf8');
  const clean = stripComments(src);
  const item = { file: rel, refs: [] };
  const urlRe = /url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*?))\s*\)/gi;
  let m;
  while ((m = urlRe.exec(clean))) {
    const raw = (m[1] ?? m[2] ?? m[3] ?? '').trim();
    if (!raw || /^(?:data:|https?:|#)/i.test(raw)) continue;
    const resolved = raw.startsWith('/') ? normUrl(raw) : normUrl(path.posix.join(baseDir, raw));
    item.refs.push(addRef('css-url', raw, resolved, rel, lineAt(clean, m.index)));
  }
  const impRe = /@import\s+(?:url\(\s*["']?([^"')]+)["']?\s*\)|["']([^"']+)["'])/gi;
  while ((m = impRe.exec(clean))) {
    const raw = (m[1] ?? m[2] ?? '').trim();
    if (!raw || /^(?:data:|https?:)/i.test(raw)) continue;
    const resolved = raw.startsWith('/') ? normUrl(raw) : normUrl(path.posix.join(baseDir, raw));
    item.refs.push(addRef('css-import', raw, resolved, rel, lineAt(clean, m.index)));
  }
  css.push(item);
}

// 3-6. JS files
const jsFiles = walk(path.join(REPO, SRC_REL)).filter((f) => f.endsWith('.js')).sort();
const jsImports = { total: 0, bySpecKind: { relative: 0, bare: 0 }, bare: [], files: [] };
const jsLiterals = [];
const templates = [];
const rosterByFile = {};
const globalAssetProps = new Set();
const sfxValues = new Set();
const trackNames = new Set();
const flightParts = new Set();
const globalDecls = new Map(); // name -> {file, expr}
const globalTplFns = new Map();

const fileCtx = new Map();
for (const f of jsFiles) {
  const rel = posix(path.relative(REPO, f));
  const raw = fs.readFileSync(f, 'utf8');
  const code = stripComments(raw);
  const modUrl = '/' + rel;
  const ctx = { rel, raw, code, decls: new Map(), tplFns: new Map(), unresolved: [] };
  // const declarations: arrays and template arrow helpers
  {
    const declRe = /\b(?:export\s+)?const\s+([A-Za-z_$][\w$]*)\s*=\s*/g;
    let m;
    while ((m = declRe.exec(code))) {
      const name = m[1];
      let i = m.index + m[0].length;
      while (i < code.length && /\s/.test(code[i])) i++;
      if (code[i] === '[') {
        const end = matchBracket(code, i);
        if (end > 0) {
          const expr = code.slice(i, end + 1);
          ctx.decls.set(name, expr);
          if (!globalDecls.has(name)) globalDecls.set(name, { file: rel, expr });
        }
      } else {
        // arrow template helper:  (name) => `...${name}...`  /  name => `...`
        const am = /^(\(([^)]*)\)|([A-Za-z_$][\w$]*))\s*=>\s*/.exec(code.slice(i, i + 120));
        if (am) {
          const params = (am[2] ?? am[3] ?? '').split(',').map((s) => s.trim()).filter(Boolean);
          const t0 = i + am[0].length;
          if (code[t0] === '`') {
            const t1 = skipTemplate(code, t0);
            ctx.tplFns.set(name, { params, template: code.slice(t0, t1) });
            if (!globalTplFns.has(name)) globalTplFns.set(name, { params, template: code.slice(t0, t1), file: rel });
          }
        }
      }
    }
  }
  fileCtx.set(rel, ctx);
  // global asset property values (frontierPlan LANDMARKS: asset: 'comm_dish')
  {
    const apRe = /\basset\s*:\s*(?:"([^"]+)"|'([^']+)')/g;
    let m;
    while ((m = apRe.exec(code))) globalAssetProps.add(m[1] ?? m[2]);
  }
  // audio domains
  if (rel === 'src/audio/audio.js') {
    const sfxM = /\bconst\s+SFX\s*=\s*\{([\s\S]*?)\};/.exec(code);
    if (sfxM) {
      const vRe = /:\s*(?:"([^"]+)"|'([^']+)')/g;
      let v;
      while ((v = vRe.exec(sfxM[1]))) sfxValues.add(v[1] ?? v[2]);
    }
    const trRe = /\btrack\s*\([^,]+,\s*(?:"([^"]+)"|'([^']+)')/g;
    let t;
    while ((t = trRe.exec(code))) trackNames.add(t[1] ?? t[2]);
    const bdRe = /\bbuild\s*\(\s*(?:"([^"]+)"|'([^']+)')/g;
    let b;
    while ((b = bdRe.exec(code))) flightParts.add(b[1] ?? b[2]);
  }
}

// import resolution through the importmap
function resolveBare(spec) {
  const im = indexHtml.importmap && indexHtml.importmap.imports ? indexHtml.importmap.imports : [];
  for (const e of im) {
    if (!e.prefix && e.spec === spec) return { url: e.url || normUrl(e.target), via: e.via || 'importmap' };
  }
  for (const e of im) {
    if (e.prefix && spec.startsWith(e.spec)) {
      const rest = spec.slice(e.spec.length);
      const base = e.dir || normUrl(e.target);
      const url = normUrl(base + '/' + rest);
      let r = resolveVite(url);
      if (!r.exists && !url.endsWith('.js')) { const r2 = resolveVite(url + '.js'); if (r2.exists) return { url: r2.url, via: r2.via }; }
      return { url, via: r.exists ? r.via : null };
    }
  }
  return { url: null, via: null };
}

for (const f of jsFiles) {
  const rel = posix(path.relative(REPO, f));
  const ctx = fileCtx.get(rel);
  const { code } = ctx;
  const modUrl = '/' + rel;
  const modDir = path.posix.dirname(modUrl);
  const fileItem = { file: rel, imports: 0, literals: 0, templates: 0 };
  const importSpans = [];
  // (a) imports
  {
    const impRe = /\b(?:import|export)\s+(?:[^'";]*?\s+from\s+)?["']([^"']+)["']/g;
    let m;
    while ((m = impRe.exec(code))) {
      importSpans.push([m.index, m.index + m[0].length]);
      const spec = m[1];
      // skip things like `import.meta` false positives (none: needs quote)
      const line = lineAt(code, m.index);
      jsImports.total++; fileItem.imports++;
      if (spec.startsWith('./') || spec.startsWith('../') || spec.startsWith('/')) {
        jsImports.bySpecKind.relative++;
        let url = spec.startsWith('/') ? normUrl(spec) : normUrl(path.posix.join(modDir, spec));
        let r = resolveVite(url);
        if (!r.exists && !/\.(?:js|mjs|json|css)$/.test(url)) {
          const r2 = resolveVite(url + '.js'); if (r2.exists) { r = r2; url = r2.url; }
        }
        const rec = addRef('js-import', spec, url, rel, line, { module: modUrl });
        if (!rec.exists) rec.note = 'relative import unresolved';
      } else {
        jsImports.bySpecKind.bare++;
        const b = resolveBare(spec);
        const rec = { kind: 'js-import-bare', raw: spec, url: b.url, from: rel, line, exists: b.via !== null, via: b.via, file: b.url ? normUrl(b.url).replace(/^\/+/, '') : null };
        jsImports.bare.push(rec);
        if (!rec.exists) missing.push({ kind: 'js-import-bare', raw: spec, url: b.url, from: rel, line, note: 'bare specifier not mapped in importmap or target missing' });
      }
    }
    const dynRe = /\bimport\s*\(\s*(?:"([^"]+)"|'([^']+)')\s*\)/g;
    let dm;
    while ((dm = dynRe.exec(code))) {
      importSpans.push([dm.index, dm.index + dm[0].length]);
      const spec = dm[1] ?? dm[2];
      const line = lineAt(code, dm.index);
      jsImports.total++; fileItem.imports++;
      if (spec.startsWith('./') || spec.startsWith('../') || spec.startsWith('/')) {
        jsImports.bySpecKind.relative++;
        const url = spec.startsWith('/') ? normUrl(spec) : normUrl(path.posix.join(modDir, spec));
        addRef('js-import-dynamic', spec, url, rel, line, { module: modUrl });
      } else {
        jsImports.bySpecKind.bare++;
        const b = resolveBare(spec);
        jsImports.bare.push({ kind: 'js-import-dynamic-bare', raw: spec, url: b.url, from: rel, line, exists: b.via !== null, via: b.via });
        if (!b.via) missing.push({ kind: 'js-import-bare', raw: spec, url: b.url, from: rel, line, note: 'bare dynamic import unmapped' });
      }
    }
  }
  // (b) runtime literal resource strings (with a slash, known resource extension)
  {
    const strRe = /(["'])((?:\\.|(?!\1)[^\\\n])*)\1/g;
    let m;
    while ((m = strRe.exec(code))) {
      if (importSpans.some(([a, b]) => m.index >= a && m.index < b)) continue;
      const val = parseStrLit(m[0]);
      if (!val || val.length < 4) continue;
      if (/^(?:data:|https?:|mailto:|#)/i.test(val)) continue;
      if (!val.includes('/')) continue;
      if (!/\.(?:glb|ogg|png|jpe?g|webp|woff2?|json|svg|mp3|wav|glsl|txt|css|js|mjs)$/i.test(val)) continue;
      if (/[{}*<>]\s*$/.test(val) || /\s/.test(val)) continue;
      const line = lineAt(code, m.index);
      const url = val.startsWith('/') ? normUrl(val) : normUrl('/' + val.replace(/^\.\//, ''));
      const rec = addRef('js-literal', val, url, rel, line, { module: modUrl });
      jsLiterals.push(rec); fileItem.literals++;
    }
  }
  // (c) template literals building resource paths
  {
    for (const t of extractTemplates(ctx.raw)) {
      const joined = t.chunks.join('\u0000');
      // Must look like ONE resource path (no whitespace / GLSL bodies): placeholders -> 'X'.
      const probe = joined.replace(/\u0000/g, 'X');
      const lastChunk = t.chunks[t.chunks.length - 1] || '';
      const pathish = !/\s/.test(probe) && probe.length <= 160 && probe.includes('/') &&
        /^[A-Za-z0-9_@$%.\-\/]+$/.test(probe) && /\.(?:glb|ogg|png|jpe?g|webp|woff2?|json|svg|mp3|wav|glsl|txt|css|js|mjs)$/i.test(lastChunk || probe);
      if (!pathish) continue;
      if (/^(?:https?:|data:)/i.test(joined.trim())) continue;
      const placeholders = t.exprs.map((e) => ({ expr: e, ident: /^[A-Za-z_$][\w$]*$/.test(e) ? e : null }));
      templates.push({
        file: rel, line: t.line, raw: t.raw.slice(0, 240),
        chunks: t.chunks, exprs: t.exprs, placeholders,
        expansions: [], unresolved: [], domain: null,
      });
      fileItem.templates++;
    }
  }
  // (d) string concatenations building resource paths
  {
    const lines = code.split('\n');
    for (let li = 0; li < lines.length; li++) {
      const ln = lines[li];
      if (!ln.includes('+') || !/['"]/.test(ln)) continue;
      const catRe = /(?:'[^'\n]*'|"[^"\n]*")(?:\s*\+\s*(?:[A-Za-z_$][\w$.]*|'[^'\n]*'|"[^"\n]*"))+/g;
      let m;
      while ((m = catRe.exec(ln))) {
        const parts = splitTopLevel(m[0], '+');
        const lits = [];
        const idents = [];
        let ok = true;
        for (const p of parts) {
          const s = parseStrLit(p);
          if (s !== null) lits.push(s);
          else if (/^[A-Za-z_$][\w$]*$/.test(p)) idents.push(p);
          else { ok = false; break; }
        }
        if (!ok || !idents.length) continue;
        const joined = lits.join('\u0000');
        if (!joined.includes('/')) continue;
        const probe = joined.replace(/\u0000/g, 'X');
        if (/\s/.test(probe) || probe.length > 160 || !/^[A-Za-z0-9_@$%.\-\/]+$/.test(probe)) continue;
        if (!/\.(?:glb|ogg|png|jpe?g|webp|woff2?|json|svg|mp3|wav|glsl|txt|css|js|mjs)$/i.test(lits[lits.length - 1] || '')) continue;
        // rebuild as chunks/exprs in order
        const chunks = []; const exprs = []; let cur = '';
        for (const p of parts) {
          const s = parseStrLit(p);
          if (s !== null) cur += s;
          else { chunks.push(cur); cur = ''; exprs.push(p); }
        }
        chunks.push(cur);
        templates.push({
          file: rel, line: li + 1, raw: m[0].slice(0, 240), chunks, exprs,
          placeholders: exprs.map((e) => ({ expr: e, ident: e })),
          expansions: [], unresolved: [], domain: null, concat: true,
        });
        fileItem.templates++;
      }
    }
  }
  jsImports.files.push(fileItem);
}

// ── array / roster resolution ────────────────────────────────────────────────
function resolveArray(rel, expr, depth = 0) {
  const ctx = fileCtx.get(rel);
  if (!ctx || depth > 12) return null;
  let e = String(expr).trim();
  while (e.startsWith('(') && e.endsWith(')') && matchBracket(e, 0) === e.length - 1) e = e.slice(1, -1).trim();
  const unsupported = (why) => { ctx.unresolved.push({ file: rel, expr: e.slice(0, 120), why }); return null; };
  if (e.startsWith('[') && e.endsWith(']') && matchBracket(e, 0) === e.length - 1) {
    const inner = e.slice(1, -1);
    const out = [];
    for (const el of splitTopLevel(inner)) {
      if (el.startsWith('...')) {
        const rest = el.slice(3).trim();
        const mm = /^([A-Za-z_$][\w$]*)\s*\.\s*map\s*\(\s*([A-Za-z_$][\w$]*)\s*\)$/.exec(rest);
        if (mm) {
          const base = resolveArray(rel, mm[1], depth + 1);
          const fn = ctx.tplFns.get(mm[2]) || globalTplFns.get(mm[2]);
          if (base && fn) { for (const v of base) out.push(applyTplFn(fn, v)); continue; }
          unsupported('spread .map(' + mm[2] + ') unresolved');
          continue;
        }
        const mm2 = /^\[\s*([\s\S]*)\s*\]\s*\.\s*map\s*\(\s*(?:\(([^)]*)\)|([A-Za-z_$][\w$]*))\s*=>\s*(`[^`]*`)\s*\)$/.exec(rest);
        if (mm2) {
          const arr = splitTopLevel(mm2[1]).map((x) => parseStrLit(x)).filter((x) => x !== null);
          const param = (mm2[2] ?? mm2[3] ?? '').trim();
          const tpl = mm2[4];
          for (const v of arr) out.push(tpl.split('${' + param + '}').join(v));
          continue;
        }
        if (/^[A-Za-z_$][\w$]*$/.test(rest)) {
          const base = resolveArray(rel, rest, depth + 1);
          if (base) { for (const v of base) out.push(v); continue; }
          unsupported('spread ' + rest + ' unresolved');
          continue;
        }
        unsupported('spread expression unsupported: ' + rest.slice(0, 60));
        continue;
      }
      const s = parseStrLit(el);
      if (s !== null) { out.push(s); continue; }
      if (el.startsWith('`') && el.endsWith('`') && !el.includes('${')) { out.push(el.slice(1, -1)); continue; }
      if (/^[A-Za-z_$][\w$]*$/.test(el)) {
        if (el === 'undefined' || el === 'null') continue;
        const base = resolveArray(rel, el, depth + 1);
        if (base) { for (const v of base) out.push(v); continue; }
        unsupported('element ident ' + el + ' unresolved');
        continue;
      }
      unsupported('array element unsupported: ' + el.slice(0, 60));
    }
    return out;
  }
  const mapM = /^([A-Za-z_$][\w$]*)\s*\.\s*map\s*\(\s*([A-Za-z_$][\w$]*)\s*\)$/.exec(e);
  if (mapM) {
    const base = resolveArray(rel, mapM[1], depth + 1);
    const fn = ctx.tplFns.get(mapM[2]) || globalTplFns.get(mapM[2]);
    if (base && fn) return base.map((v) => applyTplFn(fn, v));
    unsupported('.map(' + mapM[2] + ') unresolved');
    return null;
  }
  if (/^[A-Za-z_$][\w$]*$/.test(e)) {
    if (ctx.decls.has(e)) return resolveArray(rel, ctx.decls.get(e), depth + 1);
    const g = globalDecls.get(e);
    if (g && resolveArray(g.file, g.expr, depth + 1) !== null) return resolveArray(g.file, g.expr, depth + 1);
    unsupported('identifier ' + e + ' has no array declaration');
    return null;
  }
  unsupported('expression unsupported: ' + e.slice(0, 80));
  return null;
}
function applyTplFn(fn, v) {
  const param = fn.params[0] || 'x';
  return fn.template.slice(1, -1).split('${' + param + '}').join(v);
}

// ── loadModel()/loader() roster extraction ───────────────────────────────────
const roster = new Map(); // name -> { name, sources: [{file,line,form}] }
function rosterAdd(name, file, line, form) {
  if (!name || typeof name !== 'string') return;
  if (!roster.has(name)) roster.set(name, { name, sources: [] });
  roster.get(name).sources.push({ file, line, form });
}
function receiverBefore(code, dotIdx) {
  let i = dotIdx - 1;
  while (i >= 0 && /\s/.test(code[i])) i--;
  const end = i + 1;
  if (code[i] === ')' || code[i] === ']') {
    // walk back to matching opener
    const closeCh = code[i]; const openCh = closeCh === ')' ? '(' : '[';
    let depth = 0;
    for (; i >= 0; i--) {
      const c = code[i];
      if (c === closeCh) depth++;
      else if (c === openCh) { depth--; if (depth === 0) { i--; break; } }
    }
  }
  while (i >= 0 && /[\w$]/.test(code[i])) i--;
  let start = i + 1;
  // include a dotted prefix (a.b.map)
  while (start >= 2 && code[start - 1] === '.' && /[\w$]/.test(code[start - 2] || '')) {
    let j = start - 2;
    while (j >= 0 && /[\w$]/.test(code[j])) j--;
    start = j + 1;
  }
  return code.slice(start, end).trim();
}
function enclosingForOf(code, callIdx, ident) {
  const re = new RegExp('for\\s*\\(\\s*(?:const|let|var)\\s+' + ident + '\\s+of\\s+', 'g');
  let m; let best = null;
  while ((m = re.exec(code))) {
    if (m.index > callIdx) break;
    const open = code.indexOf('(', m.index);
    const close = matchBracket(code, open);
    if (close < 0) continue;
    let j = close + 1;
    while (j < code.length && /\s/.test(code[j])) j++;
    let bodyEnd = -1;
    if (code[j] === '{') bodyEnd = matchBracket(code, j);
    else { bodyEnd = code.indexOf(';', j); }
    if (callIdx > close && callIdx < bodyEnd) {
      const expr = code.slice(open + 1 + (code.slice(open + 1).match(/^[\s\S]*?\bof\s+/) || [''])[0].length, close).trim();
      if (!best || m.index > best.idx) best = { idx: m.index, expr };
    }
  }
  return best;
}
function enclosingMap(code, callIdx, ident) {
  const re = new RegExp('\\.\\s*map\\s*\\(\\s*(?:async\\s*)?(?:\\(\\s*' + ident + '\\s*(?:,[^)]*)?\\)|' + ident + ')\\s*=>', 'g');
  let m; let best = null;
  while ((m = re.exec(code))) {
    if (m.index > callIdx) break;
    const open = code.indexOf('(', m.index);
    const close = matchBracket(code, open);
    if (close < 0) continue;
    let j = m.index + m[0].length;
    while (j < code.length && /\s/.test(code[j])) j++;
    let bodyEnd;
    if (code[j] === '{') bodyEnd = matchBracket(code, j);
    else bodyEnd = code.indexOf(';', j);
    if (bodyEnd < 0) bodyEnd = close;
    if (callIdx >= j && callIdx < bodyEnd && callIdx < close) {
      const recv = receiverBefore(code, m.index);
      if (!best || m.index > best.idx) best = { idx: m.index, expr: recv };
    }
  }
  return best;
}
function resolveObjectPropFromArray(rel, expr, prop) {
  // Resolve `for (const spec of LANDMARKS) loadModel(spec.asset)` by reading the array's
  // object literals: [ { id: 'WX', ..., asset: 'comm_dish' }, ... ] -> ['comm_dish', ...].
  const ctx = fileCtx.get(rel);
  let decl = ctx ? ctx.decls.get(expr) : null;
  if (!decl) { const g = globalDecls.get(expr); if (g) decl = g.expr; }
  if (!decl || !decl.startsWith('[') || !decl.endsWith(']')) return null;
  let inner = decl.slice(1, -1).trim();
  const out = [];
  const re = new RegExp('\\b' + prop + '\\s*:\\s*(?:"([^"]+)"|\'([^\']+)\')', 'g');
  for (const el of splitTopLevel(inner)) {
    if (!el.startsWith('{')) continue;
    let m;
    while ((m = re.exec(el))) out.push(m[1] ?? m[2]);
  }
  return out;
}
for (const f of jsFiles) {
  const rel = posix(path.relative(REPO, f));
  const ctx = fileCtx.get(rel);
  const { code } = ctx;
  const hasLoadModel = /\bloadModel\b/.test(code) || /\bloader\b[^;\n]*loadModel/.test(code);
  if (!hasLoadModel) continue;
  const re = /\b(loadModel|loader)\s*\(/g;
  let m;
  while ((m = re.exec(code))) {
    // skip the definition itself: `export function loadModel(name)`
    const before = code.slice(Math.max(0, m.index - 40), m.index);
    if (/function\s*$/.test(before)) continue;
    const openIdx = m.index + m[0].length - 1;
    const closeIdx = matchBracket(code, openIdx);
    if (closeIdx < 0) continue;
    const arg = code.slice(openIdx + 1, closeIdx).trim();
    const line = lineAt(code, m.index);
    const add = (vals, form) => { for (const v of vals) rosterAdd(v, rel, line, form); };
    const lit = parseStrLit(arg);
    if (lit !== null) { add([lit], 'literal'); continue; }
    const tern = /^[\w$.]+\s*\?\s*(?:"([^"]+)"|'([^']+)')\s*:\s*(?:"([^"]+)"|'([^']+)')$/.exec(arg);
    if (tern) { add([tern[1] ?? tern[2], tern[3] ?? tern[4]].filter(Boolean), 'ternary'); continue; }
    if (/^[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)+$/.test(arg)) {
      const parts = arg.split('.');
      const prop = parts.pop();
      if (prop === 'asset') {
        const rootIdent = parts[0];
        const fo = enclosingForOf(code, m.index, rootIdent);
        const mp = enclosingMap(code, m.index, rootIdent);
        const pickExpr = fo && mp ? (fo.idx > mp.idx ? fo.expr : mp.expr) : fo ? fo.expr : mp ? mp.expr : null;
        let vals = pickExpr ? resolveObjectPropFromArray(rel, pickExpr, 'asset') : null;
        if (vals && vals.length) { add([...new Set(vals)].sort(), 'object-prop(asset<-' + pickExpr + ')'); continue; }
        if (globalAssetProps.size) { add([...globalAssetProps].sort(), 'object-prop-global(asset)'); continue; }
      }
      ctx.unresolved.push({ file: rel, expr: arg, why: 'dotted loadModel arg' });
      continue;
    }
    if (/^[A-Za-z_$][\w$]*$/.test(arg)) {
      const ident = arg;
      const fo = enclosingForOf(code, m.index, ident);
      const mp = enclosingMap(code, m.index, ident);
      const pick = fo && mp ? (fo.idx > mp.idx ? { kind: 'for-of', expr: fo.expr } : { kind: 'map', expr: mp.expr })
        : fo ? { kind: 'for-of', expr: fo.expr } : mp ? { kind: 'map', expr: mp.expr } : null;
      if (!pick) { ctx.unresolved.push({ file: rel, expr: arg, why: 'no enclosing for-of/.map for loadModel(' + ident + ')' }); continue; }
      const vals = resolveArray(rel, pick.expr);
      if (vals) add(vals, pick.kind + '(' + pick.expr + ')');
      else ctx.unresolved.push({ file: rel, expr: arg, why: 'roster array ' + pick.expr + ' unresolved' });
      continue;
    }
    ctx.unresolved.push({ file: rel, expr: arg.slice(0, 80), why: 'unsupported loadModel argument' });
  }
}
const rosterList = [...roster.values()].sort((a, b) => (a.name < b.name ? -1 : 1)).map((e) => {
  const url = normUrl('/assets/' + e.name + '.glb');
  const r = resolveVite(url);
  const rec = { name: e.name, url, exists: r.exists, via: r.via, file: r.exists ? r.rel : null, sources: e.sources };
  if (!r.exists) missing.push({ kind: 'loadModel', raw: e.name, url, from: e.sources[0].file, line: e.sources[0].line, note: 'loadModel roster GLB missing' });
  return rec;
});
// per-file roster view
for (const r of rosterList) {
  for (const s of r.sources) {
    if (!rosterByFile[s.file]) rosterByFile[s.file] = [];
    if (!rosterByFile[s.file].includes(r.name)) rosterByFile[s.file].push(r.name);
  }
}
const jsUnresolved = [];
for (const [rel, ctx] of fileCtx) for (const u of ctx.unresolved) jsUnresolved.push({ file: rel, ...u });

// ── template expansions ──────────────────────────────────────────────────────
const rosterNames = rosterList.map((r) => r.name);
for (const t of templates) {
  const joined = t.chunks.join('\u0000');
  const lastChunk = t.chunks[t.chunks.length - 1] || '';
  let domainName = null, domain = null;
  const single = t.exprs.length === 1 ? t.exprs[0] : null;
  if (single && /\.glb$/i.test(lastChunk) && /assets\//.test(joined)) { domainName = 'loadModel-roster'; domain = rosterNames; }
  else if (single && /\.ogg$/i.test(lastChunk) && /sol-/.test(joined)) { domainName = 'audio.trackNames'; domain = [...trackNames].sort(); }
  else if (single && /\.ogg$/i.test(lastChunk) && /flight-/.test(joined)) { domainName = 'audio.flightParts'; domain = [...flightParts].sort(); }
  else if (single && /\.ogg$/i.test(lastChunk) && /assets\/audio\//.test(joined)) { domainName = 'audio.SFX'; domain = [...sfxValues].sort(); }
  // fallback: same-file const array named like the expression
  if (!domain) {
    for (const e of t.exprs) {
      const ctx = fileCtx.get(t.file);
      if (ctx && ctx.decls.has(e)) {
        const vals = resolveArray(t.file, e);
        if (vals) { domainName = 'const-array:' + e; domain = vals; break; }
      }
    }
  }
  t.domain = domainName;
  if (!domain) {
    t.unresolved.push('no domain for placeholder(s) ' + JSON.stringify(t.exprs));
    jsUnresolved.push({ file: t.file, expr: t.raw.slice(0, 100), why: 'template domain unresolved' });
    continue;
  }
  const seen = new Set();
  for (const val of domain) {
    let s = t.chunks[0] || '';
    for (let k = 0; k < t.exprs.length; k++) s += val + (t.chunks[k + 1] || '');
    if (seen.has(s)) continue;
    seen.add(s);
    const url = s.startsWith('/') ? normUrl(s) : normUrl('/' + s.replace(/^\.\//, ''));
    const r = resolveVite(url);
    t.expansions.push({ value: val, path: s, url: r.url, exists: r.exists, via: r.via });
    addRef('template', s, url, t.file, t.line, { domain: domainName });
  }
  t.expansions.sort((a, b) => (a.url < b.url ? -1 : 1));
}

// ── public/ files at their vite URL ──────────────────────────────────────────
const pubRoot = path.join(REPO, PUB_REL);
const pubFiles = walk(pubRoot);
const extCount = {};
const publicFiles = [];
let totalBytes = 0;
for (const f of pubFiles) {
  const rel = posix(path.relative(pubRoot, f));
  const url = normUrl('/' + rel);
  const buf = fs.readFileSync(f);
  totalBytes += buf.length;
  const r = resolveVite(url);
  const ext = path.extname(rel).toLowerCase() || '(none)';
  extCount[ext] = (extCount[ext] || 0) + 1;
  publicFiles.push({ rel, url, bytes: buf.length, sha256_16: sha16(buf), exists: r.exists, via: r.via, root: r.root, public: r.public });
}
const referencedUrlSet = new Set(refs.filter((r) => r.exists).map((r) => r.url));
for (const p of publicFiles) p.referenced = referencedUrlSet.has(p.url);
const glbAll = publicFiles.filter((p) => p.url.endsWith('.glb'));
const glbUnreferenced = glbAll.filter((p) => !p.referenced).map((p) => p.url);
const unreferencedFiles = publicFiles.filter((p) => !p.referenced).map((p) => p.url);
const shadowed = publicFiles.filter((p) => p.root && p.public && p.via === 'root').map((p) => p.url).filter((u) => !u.startsWith('/assets/'));

// ── HTTP checks ──────────────────────────────────────────────────────────────
let serverProc = null;
function freePort() {
  return new Promise((resolve, reject) => {
    const s = net.createServer();
    s.once('error', reject);
    s.listen(0, '127.0.0.1', () => { const p = s.address().port; s.close(() => resolve(p)); });
  });
}
async function ping(url, ms = 1200) {
  try {
    const r = await fetch(url, { signal: AbortSignal.timeout(ms) });
    await r.arrayBuffer().catch(() => {});
    return r.ok;
  } catch { return false; }
}
async function ensureServer() {
  if (HTTP_URL_ARG) {
    if (!(await ping(HTTP_URL_ARG + '/index.html', 4000))) throw new Error(`--http-url ${HTTP_URL_ARG} not answering /index.html`);
    return HTTP_URL_ARG;
  }
  const def = 'http://127.0.0.1:5173';
  if (await ping(def + '/index.html')) return def;
  if (!ALLOW_SPAWN_SERVER) return null;
  const port = await freePort();
  const servePy = path.join(REPO, 'tools/serve.py');
  if (!fs.existsSync(servePy)) throw new Error('missing tools/serve.py');
  serverProc = spawn('python3', [servePy, String(port)], { cwd: REPO, stdio: 'ignore', detached: true });
  const u = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 60; i++) { if (await ping(u + '/index.html', 800)) return u; await sleep(150); }
  throw new Error('could not start tools/serve.py');
}
function killServer() {
  if (!serverProc) return;
  try { process.kill(-serverProc.pid, 'SIGKILL'); } catch {}
  try { serverProc.kill('SIGKILL'); } catch {}
  serverProc = null;
}

const http = { enabled: false, base: null, checked: 0, ok: 0, bad: [] };
let baseUrl = null;
async function runHttp() {
  if (!HTTP_ON) return;
  baseUrl = await ensureServer();
  if (!baseUrl) { http.enabled = false; http.note = 'no server (--no-serve)'; return; }
  http.enabled = true; http.base = baseUrl;
  // all public files + every uniquely resolved ref URL
  const urlSet = new Set(publicFiles.map((p) => p.url));
  for (const r of refs) urlSet.add(r.url);
  const urls = [...urlSet].sort();
  for (const u of urls) {
    http.checked++;
    let status = 0, len = null, err = null;
    try {
      let res = await fetch(baseUrl + u, { method: 'HEAD', signal: AbortSignal.timeout(15000) });
      if (res.status === 405 || res.status === 501) res = await fetch(baseUrl + u, { signal: AbortSignal.timeout(15000) });
      status = res.status;
      const cl = res.headers.get('content-length');
      if (cl) len = +cl;
      await res.arrayBuffer().catch(() => {});
    } catch (e) { err = String(e && e.message || e); }
    if (status === 200) http.ok++;
    else http.bad.push({ url: u, status: status || null, error: err });
  }
}

// ── optional Chrome Network crawl ────────────────────────────────────────────
async function chromeNet() {
  if (!fs.existsSync(CHROME)) return { enabled: true, error: 'chrome binary missing: ' + CHROME, total: 0, bad: [], failed: [] };
  if (!baseUrl) baseUrl = await ensureServer();
  if (!baseUrl) return { enabled: true, error: 'no server for --net', total: 0, bad: [], failed: [] };
  const W = 1280, H = 720;
  const devPort = 9300 + (process.pid % 400);
  let chromeProc = null;
  let errTail = '';
  const killChrome = () => {
    if (!chromeProc) return;
    try { process.kill(-chromeProc.pid, 'SIGKILL'); } catch {}
    try { chromeProc.kill('SIGKILL'); } catch {}
    chromeProc = null;
  };
  try {
    chromeProc = spawn(CHROME, ['--no-sandbox', `--remote-debugging-port=${devPort}`, '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', `--window-size=${W},${H}`, '--mute-audio',
      '--disable-dev-shm-usage', '--hide-scrollbars', 'about:blank'], { stdio: ['ignore', 'pipe', 'pipe'], detached: true });
    chromeProc.stderr.on('data', (d) => { errTail = (errTail + d).slice(-2000); });
    chromeProc.stdout.on('data', () => {});
    let wsUrl = null;
    for (let i = 0; i < 100; i++) {
      try {
        const j = await (await fetch(`http://127.0.0.1:${devPort}/json/list`, { signal: AbortSignal.timeout(1000) })).json();
        const p = j.find((t) => t.type === 'page');
        if (p && p.webSocketDebuggerUrl) { wsUrl = p.webSocketDebuggerUrl; break; }
      } catch {}
      await sleep(200);
    }
    if (!wsUrl) throw new Error('devtools timeout: ' + errTail.slice(-200));
    const ws = new WebSocket(wsUrl);
    await new Promise((res, rej) => {
      ws.addEventListener('open', res, { once: true });
      ws.addEventListener('error', () => rej(new Error('ws error')), { once: true });
    });
    let msgId = 0;
    const pending = new Map();
    const reqs = new Map();
    const bad = [], failed = [];
    const exceptions = [], consoleErrors = [];
    ws.addEventListener('message', (ev) => {
      let m; try { m = JSON.parse(ev.data); } catch { return; }
      if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); p(m); return; }
      const p = m.params || {};
      if (m.method === 'Runtime.exceptionThrown') {
        const d = p.exceptionDetails || {};
        const t = String((d.exception && d.exception.description) || d.text || 'exception').slice(0, 400);
        if (exceptions.length < 20) exceptions.push(t);
      } else if (m.method === 'Runtime.consoleAPICalled' && (p.type === 'error' || p.type === 'assert')) {
        const t = (p.args || []).map((a) => (a.value !== undefined ? String(a.value) : (a.description || a.type))).join(' ').slice(0, 400);
        if (consoleErrors.length < 20) consoleErrors.push(t);
      } else if (m.method === 'Log.entryAdded') {
        const e = p.entry || {};
        if (e.level === 'error' && consoleErrors.length < 20) consoleErrors.push(String(e.text || '').slice(0, 400));
      } else if (m.method === 'Network.requestWillBeSent') {
        const r = p.request || {};
        if (!reqs.has(p.requestId)) reqs.set(p.requestId, { url: String(r.url || ''), status: null, type: p.type || null, bytes: null });
        else { reqs.get(p.requestId).url = String(r.url || ''); }
      } else if (m.method === 'Network.responseReceived') {
        const r = p.response || {};
        const e = reqs.get(p.requestId) || { url: String(r.url || ''), type: p.type || null };
        e.url = String(r.url || e.url); e.status = r.status ?? null; e.mime = r.mimeType || null; e.fromDiskCache = !!r.fromDiskCache;
        reqs.set(p.requestId, e);
        if (typeof r.status === 'number' && r.status >= 400) bad.push({ url: e.url, status: r.status });
      } else if (m.method === 'Network.loadingFailed') {
        if (!p.canceled && p.errorText && p.errorText !== 'net::ERR_ABORTED') {
          const e = reqs.get(p.requestId);
          failed.push({ url: e ? e.url : String(p.requestId), error: p.errorText });
        }
      } else if (m.method === 'Network.loadingFinished' && p.requestId) {
        const e = reqs.get(p.requestId);
        if (e) e.bytes = p.encodedDataLength ?? null;
      }
    });
    const send = (method, params = {}, timeoutMs = 60000) => new Promise((res, rej) => {
      const id = ++msgId;
      const tm = setTimeout(() => { pending.delete(id); rej(new Error('CDP timeout ' + method)); }, timeoutMs);
      pending.set(id, (m) => { clearTimeout(tm); res(m); });
      try { ws.send(JSON.stringify({ id, method, params })); } catch (e) { clearTimeout(tm); rej(e); }
    });
    const evalRaw = async (expr) => {
      const r = await send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
      const res = r.result || {};
      if (res.exceptionDetails) return { ok: false, error: String(res.exceptionDetails.exception?.description || res.exceptionDetails.text || 'err') };
      return { ok: true, value: res.result ? res.result.value : null };
    };
    await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
    try { await send('Log.enable'); } catch {}
    await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    await send('Page.navigate', { url: baseUrl + '/index.html' });
    let ready = null, readyInfo = null;
    {
      const deadline = Date.now() + NET_TIMEOUT_MS;
      while (Date.now() < deadline) {
        const r = await evalRaw(`(() => { const r = window.__RSB; const b = document.getElementById('start-btn'); const rl = document.getElementById('reload'); const ld = document.getElementById('loader');
          return { r: !!r, s: !!(r && r.state), btn: !!(b && b.offsetParent !== null), started: !!(r && r.state && r.state.started),
            err: window.__BOOT_ERR ? String(window.__BOOT_ERR) : null, reload: !!(rl && rl.hidden === false), loader: ld ? ld.className : null,
            onclick: !!(b && typeof b.onclick === 'function') }; })()`);
        // Must see __RSB + state + visible start button + wired onclick: at the very first
        // paints the stylesheet may not have applied `.hidden` yet, which once made
        // `btn.offsetParent !== null` true before the module had even evaluated.
        if (r.ok && r.value && r.value.r && r.value.s && r.value.btn && r.value.onclick !== false && !r.value.started) { ready = r.value; readyInfo = r.value; break; }
        if (r.ok && r.value && (r.value.err || r.value.reload)) { ready = r.value; readyInfo = r.value; break; }
        await sleep(250);
      }
    }
    let started = false, stateAfter = null, startInfo = null;
    if (ready && NET_START) {
      await evalRaw(`document.getElementById('start-btn').click(); true`);
      const deadline = Date.now() + NET_TIMEOUT_MS;
      while (Date.now() < deadline) {
        const r = await evalRaw(`(() => { const b = window.__RSB; const rl = document.getElementById('reload'); return { started: !!(b && b.state && b.state.started), reload: !!(rl && rl.hidden === false), err: window.__BOOT_ERR ? String(window.__BOOT_ERR) : null }; })()`);
        if (r.ok && r.value && r.value.started) { started = true; startInfo = r.value; break; }
        if (r.ok && r.value && (r.value.reload || r.value.err)) { startInfo = r.value; break; }
        await sleep(250);
      }
      // stop the rAF loop so SwiftShader is not spinning while requests drain
      await evalRaw(`(() => { try { window.__RSB.post().composer.renderer.setAnimationLoop(null); return true; } catch (e) { return false; } })()`);
      await sleep(NET_WAIT);
      const st = await evalRaw(`(() => { try { const s = window.__RSB.state; return { started: s.started, quality: s.quality, fps: s.fps, faults: s.faults }; } catch (e) { return null; } })()`);
      stateAfter = st.ok ? st.value : null;
    } else {
      await sleep(NET_WAIT);
    }
    try { ws.close(); } catch {}
    killChrome();
    const requests = [...reqs.values()].filter((r) => r.url).map((r) => ({ url: r.url, status: r.status, type: r.type, mime: r.mime || null, bytes: r.bytes }));
    requests.sort((a, b) => (a.url < b.url ? -1 : a.url > b.url ? 1 : 0));
    const byPrefix = {};
    for (const r of requests) {
      try {
        if (r.url.startsWith('blob:')) { byPrefix['blob:'] = (byPrefix['blob:'] || 0) + 1; continue; }
        if (r.url.startsWith('data:')) { byPrefix['data:'] = (byPrefix['data:'] || 0) + 1; continue; }
        const u = new URL(r.url);
        const segs = u.pathname.split('/').filter(Boolean);
        const seg = '/' + (segs.length > 1 ? segs[0] : (segs[0] || ''));
        byPrefix[seg] = (byPrefix[seg] || 0) + 1;
      } catch { byPrefix['(bad-url)'] = (byPrefix['(bad-url)'] || 0) + 1; }
    }
    bad.sort((a, b) => (a.url < b.url ? -1 : 1));
    failed.sort((a, b) => (a.url < b.url ? -1 : 1));
    return { enabled: true, base: baseUrl, ready: !!ready, readyInfo, startInfo, started, state: stateAfter, waitMs: NET_WAIT, total: requests.length, byPrefix, bad, failed, requests, exceptions, consoleErrors };
  } catch (e) {
    killChrome();
    return { enabled: true, error: String(e && e.message || e), total: 0, bad: [], failed: [] };
  }
}

// ── run ──────────────────────────────────────────────────────────────────────
const t0 = process.hrtime.bigint();
let network = null;
try {
  await runHttp();
  if (NET_ON) network = await chromeNet();
} catch (e) {
  killServer();
  console.error('[static_scan] setup error: ' + (e && e.stack || e));
  process.exit(2);
}
killServer();

// ── assemble report (deterministic: no timestamps / durations) ───────────────
const byKind = {};
for (const r of refs) byKind[r.kind] = (byKind[r.kind] || 0) + 1;
// dedupe missing by (kind,url,from,line)
const missingDedup = [];
{
  const seen = new Set();
  for (const m of missing) {
    const k = `${m.kind}|${m.url}|${m.from}|${m.line}`;
    if (seen.has(k)) continue;
    seen.add(k); missingDedup.push(m);
  }
  missingDedup.sort((a, b) => (a.url < b.url ? -1 : a.url > b.url ? 1 : 0));
}
const httpBad = http.bad.slice().sort((a, b) => (a.url < b.url ? -1 : 1));
const netBad = network ? (network.bad || []) : [];
const netFailed = network ? (network.failed || []) : [];
const summary = {
  ok: missingDedup.length === 0 && httpBad.length === 0 && netBad.length === 0 && netFailed.length === 0 && !(network && network.error),
  refsTotal: refs.length,
  refsOk: refs.filter((r) => r.exists).length,
  byKind,
  missingCount: missingDedup.length,
  publicFiles: publicFiles.length,
  publicBytes: totalBytes,
  publicReferenced: publicFiles.filter((p) => p.referenced).length,
  publicUnreferenced: publicFiles.length - publicFiles.filter((p) => p.referenced).length,
  glbTotal: glbAll.length,
  glbReferenced: glbAll.filter((p) => p.referenced).length,
  glbUnreferenced: glbUnreferenced.length,
  rosterSize: rosterList.length,
  rosterMissing: rosterList.filter((r) => !r.exists).length,
  templates: templates.length,
  templateExpansions: templates.reduce((a, t) => a + t.expansions.length, 0),
  templateUnresolved: templates.filter((t) => t.unresolved.length).length,
  jsUnresolved: jsUnresolved.length,
  httpEnabled: http.enabled,
  httpChecked: http.checked,
  httpOk: http.ok,
  httpBad: httpBad.length,
  netEnabled: !!network,
  netTotal: network ? network.total : null,
  netBad: netBad.length + netFailed.length,
};
const report = {
  schema: 'rsb-static-scan/1',
  tool: 'static_scan.mjs',
  ok: summary.ok,
  count404: missingDedup.length + httpBad.length + netBad.length + netFailed.length,
  options: { repo: path.basename(REPO), src: SRC_REL, public: PUB_REL, http: HTTP_ON, net: NET_ON },
  summary,
  indexHtml,
  css,
  jsImports: {
    total: jsImports.total, bySpecKind: jsImports.bySpecKind,
    bare: jsImports.bare.slice().sort((a, b) => (a.raw + a.from < b.raw + b.from ? -1 : 1)),
    files: jsImports.files.filter((f) => f.imports || f.literals || f.templates),
  },
  jsLiterals: jsLiterals.slice().sort((a, b) => (a.url + a.from < b.url + b.from ? -1 : 1)),
  templates: templates.slice().sort((a, b) => (a.file + String(a.line) < b.file + String(b.line) ? -1 : 1)),
  loadModel: {
    roster: rosterList,
    byFile: Object.fromEntries(Object.keys(rosterByFile).sort().map((k) => [k, rosterByFile[k]])),
    unresolved: jsUnresolved,
  },
  publicFiles: {
    count: publicFiles.length, bytes: totalBytes, byExt: Object.fromEntries(Object.keys(extCount).sort().map((k) => [k, extCount[k]])),
    glb: { total: glbAll.length, referenced: glbAll.filter((p) => p.referenced).length, unreferenced: glbUnreferenced },
    shadowed: shadowed,
    files: publicFiles,
    unreferencedCount: unreferencedFiles.length,
    unreferenced: unreferencedFiles,
  },
  http: { enabled: http.enabled, base: http.base, checked: http.checked, ok: http.ok, bad: httpBad },
  network: network ? {
    enabled: true, error: network.error || null, base: network.base || null, waitMs: network.waitMs ?? null,
    ready: network.ready ?? null, readyInfo: network.readyInfo ?? null, startInfo: network.startInfo ?? null,
    started: network.started ?? null, state: network.state ?? null,
    total: network.total ?? 0, byPrefix: network.byPrefix || null, bad: netBad, failed: netFailed,
    exceptions: network.exceptions || [], consoleErrors: network.consoleErrors || [],
    requests: network.requests || [],
  } : null,
  missing: missingDedup,
};
if (OUT_JSON) {
  fs.mkdirSync(path.dirname(OUT_JSON), { recursive: true });
  fs.writeFileSync(OUT_JSON, JSON.stringify(report, null, 2) + '\n');
}
const dtMs = Number(process.hrtime.bigint() - t0) / 1e6;
if (!QUIET) {
  console.log(`[static_scan] ${summary.ok ? 'OK' : 'FAIL'} — refs=${summary.refsTotal} ok=${summary.refsOk} missing=${summary.missingCount} | public=${summary.publicFiles} files (${summary.glbTotal} glb: ${summary.glbReferenced} referenced, ${summary.glbUnreferenced} pack/unreferenced) | roster=${summary.rosterSize} (missing ${summary.rosterMissing}) | templates=${summary.templates} expansions=${summary.templateExpansions} unresolved=${summary.templateUnresolved} | http=${http.enabled ? http.ok + '/' + http.checked + ' ok, bad ' + httpBad.length : 'off'}${network ? ` | net=${network.total} req, bad=${netBad.length + netFailed.length}` : ''} | ${dtMs.toFixed(0)}ms`);
  if (missingDedup.length) { console.log('[static_scan] missing:'); for (const m of missingDedup.slice(0, 40)) console.log(`  - [${m.kind}] ${m.raw} -> ${m.url} (${m.from}:${m.line}) ${m.note || ''}`); if (missingDedup.length > 40) console.log(`  … +${missingDedup.length - 40}`); }
  if (httpBad.length) { console.log('[static_scan] http bad:'); for (const b of httpBad.slice(0, 30)) console.log(`  - ${b.url} -> ${b.status} ${b.error || ''}`); }
  if (network) {
    if (network.error) console.log('[static_scan] network error: ' + network.error);
    for (const b of netBad.slice(0, 20)) console.log(`  - net ${b.status} ${b.url}`);
    for (const b of netFailed.slice(0, 20)) console.log(`  - net fail ${b.error} ${b.url}`);
    console.log(`[static_scan] network: total=${network.total} started=${network.started} prefixes=${JSON.stringify(network.byPrefix || {})}`);
  }
  for (const u of jsUnresolved.slice(0, 10)) console.log(`[static_scan] js unresolved: ${u.file} ${u.why} :: ${u.expr}`);
  console.log('[static_scan] roster: ' + rosterList.map((r) => r.name + (r.exists ? '' : ' (MISSING)')).join(', '));
  if (OUT_JSON) console.log('[static_scan] json: ' + path.relative(REPO, OUT_JSON));
}
process.exit(summary.ok ? 0 : 1);
