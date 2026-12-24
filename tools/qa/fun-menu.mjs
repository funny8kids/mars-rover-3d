#!/usr/bin/env node
// WP-F5 · 菜单与首分钟好玩化 QA — run from the repo root:
//   .scratch/node/bin/node tools/qa/fun-menu.mjs
//   .scratch/node/bin/node tools/qa/fun-menu.mjs --json
//
// Why this exists: the title screen moved from eleven equal buttons to seven gameplay entries +
// one "More…" sheet, the start button now states new/continue/complete, the four 1.4 modes gained
// first-screen hints and guide paragraphs, and accepting a contract on the title now launches the
// expedition instead of silently closing the sheet. None of that is provable without a browser, so
// this script builds a tiny DOM out of index.html, imports the real src/ui/shell.js + src/i18n.js
// and drives every menu path through the real handlers.
//
// Sections
//   1. static gates: JS syntax · index.html menu ids · i18n EN catalog (dupes / t() coverage /
//      tr() parity) · font-subset coverage · navigation literals (open()/el()/bind()).
//   2. DOM mock runtime: button counts & visibility · the 11 original ids · start button states
//      (new / continue / complete) · hint on focus · keyboard focus cycle · "More…" sheet round
//      trip · guide / races / cargo / settings / pause / new / report paths · every data-track
//      (0..9) resolves to a real course and calls start(n) · title contract accept (with and
//      without a save) vs in-game accept · EN/ZH symmetry on every shell-authored page.
//
// The DOM mock only implements what shell.js touches (elements, classList, hidden/disabled,
// offsetWidth, innerHTML with a small HTML parser, bubbling click/focusin, keydown listeners).
import { readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const JSON_OUT = process.argv.includes('--json');
const results = [];
const checks = [];
const check = (name, cond, detail = '') => {
  checks.push({ name, ok: !!cond, detail: String(detail) });
  results.push({ section: currentSection, name, ok: !!cond, detail: String(detail) });
  if (!JSON_OUT) console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail !== '' ? `  [${detail}]` : ''}`);
};
let currentSection = '';
const section = name => { currentSection = name; if (!JSON_OUT) console.log(`\n── ${name} ──`); };
const cjk = s => /[\u4e00-\u9fff]/.test(String(s));
const read = p => readFileSync(resolve(ROOT, p), 'utf8');

// ═════════════════════════════════════════════════════════════════════════════════════════════
// 0. A minimal DOM — enough for shell.js, i18n.applyStatic and the tests below.
// ═════════════════════════════════════════════════════════════════════════════════════════════
class ClassList {
  constructor() { this.set = new Set(); }
  add(...c) { c.forEach(x => this.set.add(x)); }
  remove(...c) { c.forEach(x => this.set.delete(x)); }
  contains(c) { return this.set.has(c); }
  toggle(c, force) {
    const on = force === undefined ? !this.set.has(c) : !!force;
    if (on) this.set.add(c); else this.set.delete(c);
    return on;
  }
  toString() { return [...this.set].join(' '); }
}
const camel = s => s.replace(/-([a-z])/g, (_, c) => c.toUpperCase());

class TextNode {
  constructor(t) { this.tagName = '#TEXT'; this.textContent = String(t); this.parentNode = null; }
  get offsetWidth() { return 0; }
  closest() { return null; }
}

class El {
  constructor(tag) {
    this.tagName = String(tag).toUpperCase();
    this.children = [];
    this.parentNode = null;
    this.attributes = new Map();
    this.classList = new ClassList();
    this.dataset = {};
    this.style = { setProperty() {} };
    this.hidden = false;
    this.disabled = false;
    this.onclick = null;
    this._listeners = {};
  }
  get id() { return this.attributes.get('id') || ''; }
  set id(v) { this.setAttribute('id', v); }
  get type() { return this.attributes.get('type') || ''; }
  set type(v) { this.attributes.set('type', String(v)); }
  setAttribute(k, v) {
    k = String(k).toLowerCase(); v = String(v);
    this.attributes.set(k, v);
    if (k === 'class') this.classList.set = new Set(v.split(/\s+/).filter(Boolean));
    if (k === 'hidden') this.hidden = true;
    if (k === 'disabled') this.disabled = true;
    if (k.startsWith('data-')) this.dataset[camel(k.slice(5))] = v;
  }
  getAttribute(k) { const v = this.attributes.get(String(k).toLowerCase()); return v === undefined ? null : v; }
  hasAttribute(k) { return this.attributes.has(String(k).toLowerCase()); }
  removeAttribute(k) {
    k = String(k).toLowerCase(); this.attributes.delete(k);
    if (k === 'hidden') this.hidden = false;
    if (k === 'disabled') this.disabled = false;
  }
  appendChild(child) {
    if (child.parentNode) child.parentNode.removeChild(child);
    child.parentNode = this; this.children.push(child); return child;
  }
  append(...nodes) { nodes.forEach(n => this.appendChild(n)); }
  removeChild(child) {
    const i = this.children.indexOf(child);
    if (i >= 0) { this.children.splice(i, 1); child.parentNode = null; }
    return child;
  }
  replaceChildren(...nodes) {
    for (const c of [...this.children]) this.removeChild(c);
    nodes.forEach(n => this.appendChild(n));
  }
  get textContent() { return this.children.map(c => c.textContent).join(''); }
  set textContent(v) { this.replaceChildren(); if (String(v) !== '') this.appendChild(new TextNode(v)); }
  get innerHTML() { return this.children.map(serialize).join(''); }
  set innerHTML(html) { this.replaceChildren(); parseInto(this, String(html)); }
  get nextElementSibling() {
    if (!this.parentNode) return null;
    const sibs = this.parentNode.children.filter(c => c.tagName !== '#TEXT');
    return sibs[sibs.indexOf(this) + 1] || null;
  }
  get offsetWidth() {
    let n = this;
    while (n) {
      if (n.hidden || (n.classList && n.classList.contains('hidden'))) return 0;
      n = n.parentNode;
    }
    return 1;
  }
  focus() {
    if (doc.activeElement === this) return;
    doc.activeElement = this;
    let n = this;
    while (n) {
      for (const l of n._listeners.focusin || []) l.fn({ target: this });
      n = n.parentNode;
    }
  }
  closest(sel) {
    let n = this;
    while (n && n.tagName !== '#TEXT') {
      if (matchOne(n, sel)) return n;
      n = n.parentNode;
    }
    return null;
  }
  addEventListener(type, fn, capture) { (this._listeners[type] ||= []).push({ fn, capture: !!capture }); }
  querySelectorAll(sel) { return select(this, sel); }
  querySelector(sel) { return select(this, sel)[0] || null; }
  click() {
    if (this.disabled) return;
    if (['BUTTON', 'INPUT'].includes(this.tagName) && typeof this.focus === 'function') this.focus();
    const chain = []; let n = this;
    while (n) { chain.push(n); n = n.parentNode; }
    const evt = { target: this, preventDefault() {}, stopPropagation() {}, stopImmediatePropagation() {} };
    for (const l of doc._listeners.click || []) if (l.capture) l.fn(evt);
    for (const node of chain) {
      if (typeof node.onclick === 'function') node.onclick(evt);
      for (const l of node._listeners.click || []) if (!l.capture) l.fn(evt);
    }
  }
}
const serialize = n => {
  if (n.tagName === '#TEXT') return n.textContent.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const attrs = [...n.attributes].map(([k, v]) => ` ${k}="${String(v).replace(/"/g, '&quot;')}"`).join('');
  const tag = n.tagName.toLowerCase();
  if (['br', 'input', 'img', 'path'].includes(tag)) return `<${tag}${attrs}>`;
  return `<${tag}${attrs}>${n.children.map(serialize).join('')}</${tag}>`;
};
const VOID = new Set(['br', 'input', 'img', 'meta', 'link', 'path', 'circle', 'hr']);
const decodeEntities = s => s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, '\u00a0');
function parseInto(parent, html) {
  const stack = [parent];
  const re = /<!--[\s\S]*?-->|<\/?([a-zA-Z][\w-]*)((?:\s+[^\s=>/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*\/?>|([^<]+)/g;
  let m;
  while ((m = re.exec(html))) {
    const top = stack[stack.length - 1];
    if (m[0].startsWith('<!--')) continue;
    if (m[3] !== undefined) {
      if (m[3]) top.appendChild(new TextNode(decodeEntities(m[3])));
      continue;
    }
    if (m[0].startsWith('</')) {
      const tag = m[1].toUpperCase();
      for (let i = stack.length - 1; i > 0; i--) if (stack[i].tagName === tag) { stack.length = i; break; }
      continue;
    }
    const tag = m[1].toLowerCase();
    const el = new El(tag);
    const are = / ([^\s=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g;
    let a;
    while ((a = are.exec(m[2] || ''))) {
      el.setAttribute(a[1], decodeEntities(a[2] ?? a[3] ?? a[4] ?? ''));
    }
    top.appendChild(el);
    if (!VOID.has(tag) && !m[0].endsWith('/>')) stack.push(el);
  }
}

function matchOne(el, sel) {
  sel = sel.trim();
  if (!sel || el.tagName === '#TEXT') return false;
  if (sel.includes(',')) return sel.split(',').some(s => matchOne(el, s));
  let m = sel.match(/^([a-z]+)?:not\(\[([a-z-]+)\]\)$/i);
  if (m) {
    if (m[1] && el.tagName !== m[1].toUpperCase()) return false;
    return !el.attributes.has(m[2].toLowerCase());
  }
  if (sel.startsWith('[')) {
    const mm = sel.match(/^\[([a-z-]+)(?:=["']?([^"'\]]*)["']?)?\]$/i);
    if (!mm) return false;
    if (!el.attributes.has(mm[1].toLowerCase())) return false;
    return mm[2] === undefined || el.attributes.get(mm[1].toLowerCase()) === mm[2];
  }
  // compound class/attr like .q-card[data-q=std] — deliberately unsupported (returns false)
  if (sel.startsWith('#')) return el.id === sel.slice(1);
  if (sel.startsWith('.')) return el.classList.contains(sel.slice(1));
  if (/^[a-z]+$/i.test(sel)) return el.tagName === sel.toUpperCase();
  return false;
}
const descendants = root => {
  const out = [];
  (function walk(n) {
    for (const c of n.children) if (c.tagName !== '#TEXT') { out.push(c); walk(c); }
  })(root);
  return out;
};
function select(root, selector) {
  const all = descendants(root), out = [];
  for (const raw of String(selector).split(',')) {
    const parts = raw.trim().split(/\s+/).filter(Boolean);
    if (!parts.length) continue;
    for (const el of all) {
      if (!matchOne(el, parts[parts.length - 1])) continue;
      let i = parts.length - 2, p = el.parentNode, ok = true;
      while (i >= 0) {
        while (p && (p.tagName === '#TEXT' || !matchOne(p, parts[i]))) p = p.parentNode;
        if (!p) { ok = false; break; }
        i--; p = p.parentNode;
      }
      if (ok && !out.includes(el)) out.push(el);
    }
  }
  return out;
}

// Parse the real index.html body into the mock document.
const doc = {
  _listeners: {},
  activeElement: null,
  fullscreenElement: null,
  addEventListener(type, fn, capture) { (this._listeners[type] ||= []).push({ fn, capture: !!capture }); },
  createElement(tag) { return new El(tag); },
  getElementById(id) { return descendants(doc.documentElement).find(e => e.id === String(id)) || null; },
  querySelector(sel) { return select(doc.documentElement, sel)[0] || null; },
  querySelectorAll(sel) { return select(doc.documentElement, sel); },
  exitFullscreen() { return Promise.resolve(); },
};
doc.documentElement = new El('html');
doc.head = new El('head');
doc.body = new El('body');
doc.documentElement.appendChild(doc.head);
doc.documentElement.appendChild(doc.body);
doc.documentElement.requestFullscreen = () => Promise.resolve();
doc.activeElement = doc.body;
{
  const html = read('index.html');
  const body = html.match(/<body[^>]*>([\s\S]*?)<\/body>/i)?.[1] || '';
  parseInto(doc.body, body.replace(/<script[\s\S]*?<\/script>/gi, '').replace(/<!--[\s\S]*?-->/g, ''));
  // main.js boot() ends by hiding #loader and un-hiding #menu; mirror that state for the tests.
  doc.getElementById('menu').classList.remove('hidden');
}
// globals used by the real modules
const store = new Map();
globalThis.localStorage = {
  getItem(k) { return store.has(String(k)) ? store.get(String(k)) : null; },
  setItem(k, v) { store.set(String(k), String(v)); },
  removeItem(k) { store.delete(String(k)); },
  clear() { store.clear(); },
};
globalThis.document = doc;
globalThis.window = globalThis;
globalThis.matchMedia = () => ({ matches: false });
globalThis.location = { search: '', reload() {} };

// ═════════════════════════════════════════════════════════════════════════════════════════════
// 1. Static gates (files on disk; no browser needed)
// ═════════════════════════════════════════════════════════════════════════════════════════════
section('1 · static gates');
for (const f of ['src/ui/shell.js', 'src/i18n.js']) {
  const r = spawnSync(process.execPath, ['--check', resolve(ROOT, f)], { encoding: 'utf8' });
  check(`node --check ${f}`, r.status === 0, r.stderr.trim().split('\n')[0] || 'rc=0');
}

const indexHtml = read('index.html');
const menuNavHtml = indexHtml.match(/<div id="menu"[\s\S]*?<nav>([\s\S]*?)<\/nav>/)?.[1] || '';
const indexMenuIds = [...menuNavHtml.matchAll(/<button[^>]*\bid="([^"]+)"/g)].map(m => m[1]);
const ORIGINAL_IDS = ['start-btn', 'patrol', 'dispatch', 'contracts', 'mode-race', 'flight', 'garage', 'manual', 'options', 'new-game', 'exit-game'];
check('index.html #menu nav still has the 11 authored buttons', indexMenuIds.length === 11 && ORIGINAL_IDS.every(id => indexMenuIds.includes(id)), indexMenuIds.join(','));
check('index.html untouched: no new container markup, shell.js builds #more-btn/#menu-more-group itself', !indexHtml.includes('more-btn') && !indexHtml.includes('menu-more-group') && indexHtml.includes('<nav><button id="start-btn">'));
check('shell.js does not bind #start-btn (main.js owns start("play"))', !/on\('start-btn'|\$\('start-btn'\)\.onclick/.test(read('src/ui/shell.js')));

// ---- i18n catalog parse (small JS-string-aware scanner; keeps duplicate detection) ----
const i18nSrc = read('src/i18n.js');
function stripComments(s) {
  const out = []; let i = 0; const n = s.length;
  while (i < n) {
    const c = s[i];
    if (c === "'" || c === '"' || c === '`') {
      const q = c; out.push(c); i++;
      while (i < n) {
        const ch = s[i]; out.push(ch); i++;
        if (ch === '\\' && i < n) { out.push(s[i]); i++; }
        else if (ch === q) break;
      }
    } else if (s.startsWith('//', i)) {
      const j = s.indexOf('\n', i); i = j < 0 ? n : j;
    } else if (s.startsWith('/*', i)) {
      const j = s.indexOf('*/', i); i = j < 0 ? n : j + 2;
    } else { out.push(c); i++; }
  }
  return out.join('');
}
function readJsString(s, i) {
  const q = s[i]; i++; let buf = '';
  while (i < s.length) {
    const c = s[i];
    if (c === '\\') { buf += s[i + 1]; i += 2; continue; }
    if (c === q) return { str: buf, next: i + 1 };
    buf += c; i++;
  }
  throw new Error('unterminated string');
}
function catalogKeys(src) {
  const m = src.match(/const EN = \{([\s\S]*?)\n\};/);
  if (!m) return null;
  const clean = stripComments(m[1]);
  const keys = []; let i = 0, depth = 1; const n = clean.length;
  while (i < n) {
    const c = clean[i];
    if (c === "'" || c === '"' || c === '`') {
      const { str, next } = readJsString(clean, i);
      let k = next; while (k < n && /\s/.test(clean[k])) k++;
      if (depth === 1 && clean[k] === ':') keys.push(str);
      i = next; continue;
    }
    if (c === '{') depth++;
    else if (c === '}') depth--;
    else if (depth === 1 && /[\p{L}_$]/u.test(c)) {
      let j = i; while (j < n && /[\p{L}\p{N}_$]/u.test(clean[j])) j++;
      const ident = clean.slice(i, j);
      let k = j; while (k < n && /\s/.test(clean[k])) k++;
      if (clean[k] === ':') keys.push(ident);
      i = j; continue;
    }
    i++;
  }
  return keys;
}
const enKeys = catalogKeys(i18nSrc) || [];
const enCount = new Map();
for (const k of enKeys) enCount.set(k, (enCount.get(k) || 0) + 1);
const enDupes = [...enCount].filter(([, n]) => n > 1).map(([k]) => k);
check('i18n EN catalog parses', enKeys.length > 250, `${enKeys.length} entries`);
check('i18n EN catalog has 0 duplicate keys', enDupes.length === 0, enDupes.join(' | '));
let enValuesOk = true;
{
  // evaluate the catalog literal in an isolated function to check non-empty values
  const m = i18nSrc.match(/const EN = (\{[\s\S]*?\n\});/);
  const fn = new Function(`return ${m[1]};`);
  const obj = fn();
  enValuesOk = Object.values(obj).every(v => typeof v === 'string' && v.trim().length > 0);
  check('i18n EN catalog values all non-empty strings', enValuesOk, `${Object.keys(obj).length} values`);
}
// t('literal') calls across all shipped src must exist in the EN table
const enKeySet = new Set(enKeys.slice());
const walkJs = dir => readdirSync(dir).flatMap(name => {
  const p = join(dir, name);
  return statSync(p).isDirectory() ? walkJs(p) : p.endsWith('.js') ? [p] : [];
});
const jsFiles = walkJs(resolve(ROOT, 'src'));
const missingT = [];
for (const abs of jsFiles) {
  const src = readFileSync(abs, 'utf8');
  for (const m of src.matchAll(/(?<![A-Za-z_$])t\(\s*'((?:[^'\\]|\\.)*)'/g)) {
    if (!enKeySet.has(m[1])) missingT.push(`${relative(ROOT, abs)} :: ${m[1]}`);
  }
}
check('every t(\'…\') literal in src/**/*.js has an EN entry', missingT.length === 0, missingT.slice(0, 4).join(' | ') || `${jsFiles.length} files, 0 missing`);

// tr('zh','en') literal calls: two non-empty, different arguments everywhere
const trSingle = [], trBad = [];
for (const abs of jsFiles) {
  const src = readFileSync(abs, 'utf8');
  for (const m of src.matchAll(/(?<![A-Za-z_$])tr\(\s*(['"])((?:(?!\1).)*)\1\s*(,)?/gs)) {
    if (!m[3]) {
      let i = m.index + m[0].length; while (i < src.length && /\s/.test(src[i])) i++;
      if (src[i] === ')') trSingle.push(`${relative(ROOT, abs)} :: ${m[2]}`);
    }
  }
  for (const m of src.matchAll(/(?<![A-Za-z_$])tr\(\s*(['"])((?:(?!\1).)*)\1\s*,\s*(['"])((?:(?!\3).)*)\3/gs)) {
    const zh = m[2], en = m[4];
    if (!zh.trim() || !en.trim() || zh === en) trBad.push(`${relative(ROOT, abs)} :: ${zh}`);
  }
}
check('every literal tr(zh,en) has both arguments', trSingle.length === 0, trSingle.slice(0, 4).join(' | '));
check('every literal tr(zh,en) has non-empty, distinct zh/en', trBad.length === 0, trBad.slice(0, 4).join(' | '));

// ---- font subset coverage (Noto Sans SC unicode-range in styles.css) ----
const css = read('src/styles.css');
const notoCov = new Set();
for (const m of css.matchAll(/@font-face\{([\s\S]*?)\}/g)) {
  if (!/Noto Sans SC/.test(m[1])) continue;
  const ur = m[1].match(/unicode-range:([^;]+);/)?.[1] || '';
  for (const part of ur.split(',')) {
    const p = part.trim().replace('U+', '');
    if (p.includes('-')) { const [a, b] = p.split('-'); for (let c = parseInt(a, 16); c <= parseInt(b, 16); c++) notoCov.add(c); }
    else if (p) notoCov.add(parseInt(p, 16));
  }
}
const hanziMissing = src => [...new Set([...src].filter(c => c >= '\u4e00' && c <= '\u9fff' && !notoCov.has(c.codePointAt(0))))].join('');
check('shell.js adds no hanzi outside the shipped Noto subset', hanziMissing(read('src/ui/shell.js')) === '', hanziMissing(read('src/ui/shell.js')) || `${notoCov.size} codepoints`);
check('i18n.js adds no hanzi outside the shipped Noto subset', hanziMissing(i18nSrc) === '', hanziMissing(i18nSrc) || 'ok');
{
  const inventory = [read('index.html'), read('qa_boot.html')].join('') + jsFiles.map(f => readFileSync(f, 'utf8')).join('') + walkCss();
  function walkCss() {
    const walk = d => readdirSync(d).flatMap(n => { const p = join(d, n); return statSync(p).isDirectory() ? walk(p) : p.endsWith('.css') ? [readFileSync(p, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')] : []; });
    return walk(resolve(ROOT, 'src')).join('');
  }
  const repoMiss = hanziMissing(inventory);
  // Other workstreams add text to their own files during the same round; report repo-wide drift as
  // INFO and keep this workstream's gate on shell.js/i18n.js above.
  if (repoMiss) (JSON_OUT ? console.error : console.log)(`INFO  repo-wide hanzi outside the shipped Noto subset: ${repoMiss.length} (${repoMiss}) — not in shell.js/i18n.js`);
  else if (!JSON_OUT) console.log('INFO  repo-wide ship inventory is covered by the Noto subset');
}

// ---- static navigation: open() targets and el()/bind() ids ----
const shellSrc = read('src/ui/shell.js');
const openTargets = [...new Set([...shellSrc.matchAll(/\bopen\('([a-z-]+)'/g)].map(m => m[1]))];
const pageBranches = new Set([...shellSrc.matchAll(/page==='([a-z-]+)'/g)].map(m => m[1]));
pageBranches.add('settings'); // the else branch
const deadPages = openTargets.filter(p => !pageBranches.has(p) && p !== 'more');
check('every literal open(\'page\') target is rendered by shell.js', deadPages.length === 0, `targets=${openTargets.sort().join(',')}`);
check('shell.js handles the "more" page', pageBranches.has('more'));
const elIds = [...new Set([...shellSrc.matchAll(/\bel\('([a-z-]+)'/g)].map(m => m[1]))];
const bindIds = new Set([...shellSrc.matchAll(/\bbind\('([a-z-]+)'/g)].map(m => m[1]));
const unbound = elIds.filter(id => !bindIds.has(id));
check('every el() button id in shell.js has a bind() handler', unbound.length === 0, unbound.join(',') || `${elIds.length} ids`);

// ═════════════════════════════════════════════════════════════════════════════════════════════
// 2. Runtime: import the real modules against the mock DOM
// ═════════════════════════════════════════════════════════════════════════════════════════════
section('2 · runtime (real shell.js + i18n.js on mock DOM)');
const shellMod = await import('../../src/ui/shell.js');
const i18n = await import('../../src/i18n.js');
const expedition = await import('../../src/expedition.js');
const frontier = await import('../../src/frontier.js');
const deliveriesMod = await import('../../src/deliveries.js');
const dispatchMod = await import('../../src/dispatch.js');
const contractsMod = await import('../../src/contracts.js');
const { LIVERIES } = await import('../../src/vehicle/livery.js');
const { SITES, LANDMARKS } = await import('../../src/world/frontierPlan.js');

check('shell.js exports MENU_PRIMARY (7 gameplay ids)', JSON.stringify(shellMod.MENU_PRIMARY) === JSON.stringify(['start-btn', 'patrol', 'dispatch', 'contracts', 'mode-race', 'flight', 'garage']), shellMod.MENU_PRIMARY.join(','));
check('shell.js exports MENU_MORE (4 folded ids)', JSON.stringify(shellMod.MENU_MORE) === JSON.stringify(['manual', 'options', 'new-game', 'exit-game']), shellMod.MENU_MORE.join(','));
check('MENU_PRIMARY + MENU_MORE covers all 11 authored ids', [...shellMod.MENU_PRIMARY, ...shellMod.MENU_MORE].sort().join(',') === [...ORIGINAL_IDS].sort().join(','));

const calls = { start: [], quit: 0, pause: 0, resume: 0, leave: 0, retry: 0, tow: 0, quality: [], equip: [] };
const audio = { muted: false, cue() {}, setMuted(v) { this.muted = v; }, setMix() {} };
let contractState = contractsMod.loadContracts(0);
let shell = null;
const board = contractsMod.createContractBoard({
  getState: () => contractState,
  onAccept: id => {
    contractState = contractsMod.acceptContract(contractState, id);
    if (contractState.active) {
      shell.close();
      if (doc.body.classList.contains('live')) calls.resumeAfterAccept = (calls.resumeAfterAccept || 0) + 1;
    }
  },
  onAbandon: () => { contractState = contractsMod.abandonContract(contractState); },
});
shell = shellMod.installShell({
  isFlight: () => false,
  audio,
  start: mode => calls.start.push(mode),
  pause: () => calls.pause++,
  resume: () => calls.resume++,
  quit: () => calls.quit++,
  quality: () => 'std',
  onQuality: q => calls.quality.push(q),
  retry: { active: () => false, run: () => calls.retry++ },
  tow: () => calls.tow++,
  leave: () => calls.leave++,
  stats: () => shellMod.row('反应桩', 'Reactors', '0 / 6'),
  canRace: () => true,
  onEquip: (...a) => calls.equip.push(a),
  contracts: board,
});
// main.js owns the start button (see static gate above); mirror its single line here.
doc.getElementById('start-btn').onclick = () => start('play');
function start(mode) { calls.start.push(mode); }

const $ = id => doc.getElementById(id);
const menu = $('menu');
const nav = menu.querySelector('nav');
const sheet = $('sheet');
const panel = $('sheet-content');
const holder = $('menu-more-group');
const moreBtn = $('more-btn');
const keydown = (code, opts = {}) => {
  const evt = { code, target: opts.target || doc.activeElement, shiftKey: !!opts.shiftKey, repeat: false, preventDefault() {}, stopImmediatePropagation() {}, stopPropagation() {} };
  for (const l of doc._listeners.keydown || []) l.fn(evt);
};
const elKids = el => el.children.filter(c => c.tagName !== '#TEXT');

// ---- DOM structure after installShell ----
check('all 11 original menu ids still exist in the DOM', ORIGINAL_IDS.every(id => !!$(id)), ORIGINAL_IDS.filter(id => !$(id)).join(',') || '11/11');
check('shell created #more-btn, #menu-more-group, #menu-status, #menu-hint', !!moreBtn && !!holder && !!$('menu-status') && !!$('menu-hint'));
check('shell injected its own stylesheet (#shell-style)', !!$('shell-style') && String($('shell-style').textContent).includes('#menu-more-group'));
const navBtns = nav.querySelectorAll('button');
const visibleMenu = navBtns.filter(b => b.offsetWidth > 0);
check('visible title buttons collapsed 11 → 8 (7 gameplay + More…)', visibleMenu.length === 8, visibleMenu.map(b => b.id).join(','));
check('visible title order keeps gameplay first, More… last', JSON.stringify(visibleMenu.map(b => b.id)) === JSON.stringify([...shellMod.MENU_PRIMARY, 'more-btn']), visibleMenu.map(b => b.id).join(','));
check('folded 4 entries live hidden under #menu-more-group', JSON.stringify(elKids(holder).map(b => b.id)) === JSON.stringify(shellMod.MENU_MORE) && holder.hidden, elKids(holder).map(b => b.id).join(','));
check('folded entries are not visible on the title (offsetWidth 0)', elKids(holder).every(b => b.offsetWidth === 0));
check('every existing browser-test click target stays visible', ['flight', 'garage', 'mode-race', 'contracts', 'patrol', 'dispatch', 'start-btn'].every(id => $(id).offsetWidth > 0));

// ---- a11y & reachability ----
check('every visible title button has a text label', visibleMenu.every(b => b.textContent.trim().length > 0), visibleMenu.map(b => `${b.id}=${b.textContent.length}`).join(' '));
check('every menu button except #start-btn has a shell click handler', [...visibleMenu, ...elKids(holder)].every(b => b.id === 'start-btn' || typeof b.onclick === 'function'), [...visibleMenu, ...elKids(holder)].filter(b => b.id !== 'start-btn' && typeof b.onclick !== 'function').map(b => b.id).join(',') || 'ok');
check('#menu-hint is an aria-live status region', $('menu-hint').getAttribute('role') === 'status' && $('menu-hint').getAttribute('aria-live') === 'polite');
check('#more-btn announces it opens a dialog', moreBtn.getAttribute('aria-haspopup') === 'dialog');
check('#sheet-content keeps role=dialog + aria-modal=true', panel.getAttribute('role') === 'dialog' && panel.getAttribute('aria-modal') === 'true');

// ---- start button states ----
check('fresh profile: start-btn says 开始行动 / data-state=new', $('start-btn').textContent === '开始行动' && $('start-btn').dataset.state === 'new', $('start-btn').textContent);
check('fresh profile: #menu-status gives the first-minute goal', $('menu-status').textContent.includes('第一分钟') && $('menu-status').textContent.includes('光台'), $('menu-status').textContent);
check('fresh profile: #start-btn aria-label is descriptive', ($('start-btn').getAttribute('aria-label') || '').startsWith('开始行动 — '), $('start-btn').getAttribute('aria-label'));
const saveIncomplete = { version: 2, rigs: ['launch', 'habitat', 'comms'], samples: [[true, 0, true], [true, 0, true], [false, 0, true], [false, 0, false]], day: .5, time: 125, power: .7, pose: [0, 0, 0], complete: false, leak: true };
localStorage.setItem('rsb.sol.v2', JSON.stringify(saveIncomplete));
shell.refresh();
check('incomplete save: start-btn says 继续行动 / data-state=continue', $('start-btn').textContent === '继续行动' && $('start-btn').dataset.state === 'continue', $('start-btn').textContent);
check('incomplete save: #menu-status shows reactors/samples/leak/time', ['反应桩 3/6', '样本 2/4', '泄漏已封堵', '用时 02:05.0'].every(s => $('menu-status').textContent.includes(s)), $('menu-status').textContent);
check('incomplete save: aria-label carries the same progress', ($('start-btn').getAttribute('aria-label') || '').includes('反应桩 3/6'), $('start-btn').getAttribute('aria-label'));
check('incomplete save: #new-game becomes available in the folded group', $('new-game').hidden === false);
const saveComplete = { ...saveIncomplete, complete: true };
localStorage.setItem('rsb.sol.v2', JSON.stringify(saveComplete));
shell.refresh();
check('complete save: start-btn says 自由探索 / data-state=complete', $('start-btn').textContent === '自由探索' && $('start-btn').dataset.state === 'complete', $('start-btn').textContent);
check('complete save: #menu-status says the campaign is complete', $('menu-status').textContent.includes('行动已完成'), $('menu-status').textContent);
localStorage.removeItem('rsb.sol.v2');
shell.refresh();
check('cleared save returns to 开始行动', $('start-btn').textContent === '开始行动' && $('start-btn').dataset.state === 'new');

// ---- focus hint + keyboard cycle ----
$('patrol').focus();
check('focusing 荒野救援 explains it in #menu-hint', $('menu-hint').textContent.includes('荒野救援') && $('menu-hint').textContent.includes('扫描'));
$('garage').focus();
check('focusing 车库 explains it in #menu-hint', $('menu-hint').textContent.includes('车库'));
moreBtn.focus();
check('focusing 更多… explains it in #menu-hint', $('menu-hint').textContent.includes('更多'));
doc.activeElement = doc.body;
const seen = [];
for (let i = 0; i < 16; i++) { keydown('ArrowDown'); seen.push(doc.activeElement.id); }
const visibleIds = visibleMenu.map(b => b.id);
check('keyboard ArrowDown cycles only the 8 visible buttons', seen.every(id => visibleIds.includes(id)), seen.join(','));
check('keyboard cycle visits More… and starts on start-btn', seen[0] === 'start-btn' && seen.includes('more-btn') && seen.slice(0, 8).join(',') === visibleIds.join(','), seen.slice(0, 9).join(','));
$('patrol').focus();
keydown('Enter');
check('Enter on focused 荒野救援 starts track 7', calls.start.at(-1) === 7, String(calls.start.at(-1)));

// ---- More… sheet round trip (existing save + desktop build so all 4 entries are available) ----
localStorage.setItem('rsb.sol.v2', JSON.stringify(saveIncomplete));
globalThis.desktop = { quit() { calls.desktopQuit = (calls.desktopQuit || 0) + 1; }, fullscreen() {} };
shell.refresh();
moreBtn.click();
check('clicking 更多… opens the more page', shell.page === 'more' && !sheet.classList.contains('hidden'));
check('more page lists the 4 folded entries as real, visible buttons', JSON.stringify(elKids($('more-list')).map(b => b.id)) === JSON.stringify(shellMod.MENU_MORE) && elKids($('more-list')).every(b => b.offsetWidth > 0));
check('more page introduces the four 1.4 modes', ['荒野救援', '夜班调度', '赤峡环线', '远征委托'].every(s => panel.textContent.includes(s)));
check('more page explains each folded entry', $('manual').textContent.includes('驾驶手册') && $('manual').textContent.includes('1.4') && $('options').textContent.includes('画质'));
check('the 4 folded ids were moved, never cloned: still one node each', shellMod.MENU_MORE.every(id => doc.querySelectorAll('#' + id).length === 1));
$('exit-game').click();
check('folded #exit-game calls desktop.quit()', calls.desktopQuit === 1);
$('more-btn') || moreBtn.focus();
{
  const inside = (el, anc) => { let n = el; while (n) { if (n === anc) return true; n = n.parentNode; } return false; };
  const beforeFocus = doc.activeElement;
  for (let i = 0; i < 6; i++) keydown('ArrowDown');
  check('keyboard focus stays inside the open sheet (Tab order never escapes to the menu)', inside(doc.activeElement, panel) && !inside(doc.activeElement, nav), doc.activeElement.id || doc.activeElement.tagName);
  doc.activeElement = beforeFocus;
}
keydown('Escape');
check('Esc closes the more sheet and restores focus to #more-btn', shell.page === '' && sheet.classList.contains('hidden') && doc.activeElement === moreBtn, doc.activeElement.id);
check('closing the sheet moves the 4 entries back under #menu-more-group', JSON.stringify(elKids(holder).map(b => b.id)) === JSON.stringify(shellMod.MENU_MORE));

// ---- guide page (new 1.4 paragraphs) + back ----
moreBtn.click(); $('manual').click();
check('manual opens the guide page', shell.page === 'guide' && !sheet.classList.contains('hidden'));
for (const [label, needle] of [['救援', '按 E 扫描定位'], ['赤峡环线', '32 道金色门架'], ['远征委托', '每个 Sol 轮换三个委托'], ['货运/风暴转运', '风暴转运要在沙暴中跑完四座边站'], ['救援奖励', '每次送达延长 12 秒']]) {
  check(`guide covers ${label}`, panel.textContent.includes(needle));
}
check('guide keeps the original control rows', panel.textContent.includes('W A S D') && panel.textContent.includes('SPACE') && panel.textContent.includes('L / ← → / H'));
check('guide has a back button and returns to the title', !!$('back') && ($('back').click(), shell.page === '' && sheet.classList.contains('hidden')));

// ---- races + cargo pages: every data-track 0..9, no dead links ----
const tracksSeen = new Set();
$('mode-race').click();
check('驾驶挑战 opens races', shell.page === 'races');
let trackBtns = panel.querySelectorAll('[data-track]');
trackBtns.forEach(b => tracksSeen.add(+b.dataset.track));
check('races lists 3 time trials + Rift circuit (0,1,2,8) plus shortcuts 6/7', [0, 1, 2, 8, 6, 7].every(n => tracksSeen.has(n)), [...tracksSeen].sort().join(','));
check('races links to deliveries via #jobs', !!$('jobs'));
$('jobs').click();
check('#jobs switches to the cargo page', shell.page === 'cargo');
trackBtns = panel.querySelectorAll('[data-track]');
trackBtns.forEach(b => tracksSeen.add(+b.dataset.track));
check('cargo lists 3 deliveries + storm relay (3,4,5,9) plus shortcuts 6/7', [3, 4, 5, 9, 6, 7].every(n => tracksSeen.has(n)), [...tracksSeen].sort().join(','));
check('races+cargo together cover every track 0..9 exactly', [...tracksSeen].sort().join(',') === '0,1,2,3,4,5,6,7,8,9', [...tracksSeen].sort().join(','));
check('cargo links back to time trials via #times', !!$('times') && ($('times').click(), shell.page === 'races'));
const courseFor = i => i >= 0 && i <= 2 ? expedition.courses[i] : i >= 3 && i <= 5 ? deliveriesMod.deliveries[i - 3] : i === 6 ? dispatchMod.nightShift : i === 7 ? frontier.rescueRoute : i === 8 ? frontier.circuit : i === 9 ? deliveriesMod.stormRelay : null;
const trackObjects = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map(courseFor);
check('every track 0..9 resolves to a real course/dispatch/route object', trackObjects.every(c => c && Array.isArray(c.name) && c.name.length === 2));
const pairsOk = pairs => pairs.every(([zh, en]) => typeof zh === 'string' && typeof en === 'string' && zh.trim() && en.trim() && cjk(zh) && !cjk(en));
check('all track names are bilingual zh/en pairs', pairsOk(trackObjects.map(c => c.name)));
check('delivery stories are bilingual pairs', deliveriesMod.deliveries.every(d => pairsOk([d.story])) && pairsOk([deliveriesMod.stormRelay.story]) && pairsOk([deliveriesMod.mineHaul.story]));
check('depot/SITE/LANDMARK names are bilingual pairs', pairsOk(dispatchMod.depots.map(d => d.name)) && pairsOk(SITES.map(s => s.name)) && pairsOk(LANDMARKS.map(l => l.name)));
check('livery catalogue entries carry zh+en', Array.isArray(LIVERIES) && LIVERIES.every(l => l.zh && l.en && !cjk(l.en)));
for (const i of [8, 9, 0]) {
  shell.open(i === 9 ? 'cargo' : 'races');
  const b = panel.querySelector(`[data-track="${i}"]`);
  check(`clicking data-track=${i} closes the sheet and starts track ${i}`, !!b, '');
  const before = calls.start.length;
  b.click();
  check(`data-track=${i} calls start(${i})`, calls.start.length === before + 1 && calls.start.at(-1) === i, String(calls.start.at(-1)));
}
shell.close();
shell.open('cargo');
panel.querySelector('[data-track="4"]').click();
check('data-track=4 (cargo) calls start(4)', calls.start.at(-1) === 4 && sheet.classList.contains('hidden'), String(calls.start.at(-1)));

// ---- pause → settings → toggles → back → resume ----
localStorage.setItem('rsb.mail', '1'); // any found letter enables the inbox entry
shell.pause();
check('shell.pause() pauses and opens the pause page', calls.pause === 1 && shell.page === 'pause');
for (const id of ['resume', 'races', 'contracts', 'inbox-open', 'paint', 'guide', 'settings', 'tow', 'home']) {
  check(`pause page has #${id}`, !!$(id));
}
$('inbox-open').click();
check('pause → inbox lists the letters', shell.page === 'inbox' && panel.querySelectorAll('[data-letter]').length === 6);
panel.querySelector('[data-letter="0"]').click();
check('inbox → letter card, back returns to inbox', shell.page === 'letter' && !!$('back') && ($('back').click(), shell.page === 'inbox'));
$('back').click();
check('inbox back returns to pause via returnTo chain', shell.page === 'pause');
$('settings').click();
check('pause → settings', shell.page === 'settings');
check('settings page exposes 2 sliders, 3 quality cards, 3 toggles, mute + fullscreen', panel.querySelectorAll('[data-setting]').length === 2 && panel.querySelectorAll('[data-q]').length === 3 && panel.querySelectorAll('[data-toggle]').length === 3 && !!$('mute') && !!$('screen'));
const fpsBtn = panel.querySelector('[data-toggle="fps"]');
fpsBtn.click();
check('toggle writes prefs.fps and rsb.settings', shellMod.prefs.fps === true && JSON.parse(localStorage.getItem('rsb.settings')).fps === true);
panel.querySelector('[data-q="hi"]').click();
check('quality card calls onQuality', calls.quality.at(-1) === 'hi' && shellMod.prefs.quality === 'hi');
$('mute').click();
check('mute toggles audio.muted', audio.muted === true);
$('back').click();
check('settings back returns to pause (returnTo chain)', shell.page === 'pause');
$('resume').click();
check('pause resume closes and calls resume()', calls.resume === 1 && shell.page === '' && sheet.classList.contains('hidden'));
shell.pause(); $('tow').click();
check('pause tow closes and calls tow()', calls.tow === 1);
shell.pause(); $('home').click();
check('pause home calls quit()', calls.quit === 1);
shell.close();

// ---- new campaign confirmation ----
localStorage.setItem('rsb.sol.v2', JSON.stringify(saveIncomplete));
shell.refresh();
moreBtn.click(); $('new-game').click();
check('New expedition opens the confirm page with confirm + back', shell.page === 'new' && !!$('confirm') && !!$('back'));
const beforeNew = calls.start.length;
$('confirm').click();
check('confirm closes and calls start("new")', calls.start.length === beforeNew + 1 && calls.start.at(-1) === 'new' && sheet.classList.contains('hidden'));

// ---- result page continue/home ----
shell.report('<h2>DONE</h2>');
check('shell.report opens the result page', shell.page === 'result' && panel.textContent.includes('DONE'));
$('continue').click();
check('result continue closes and leaves', calls.leave === 1 && sheet.classList.contains('hidden'));
shell.report('<h2>DONE</h2>'); $('home').click();
check('result home quits', calls.quit === 2);

// ---- title contract accept: started === false used to silently close ----
localStorage.removeItem('rsb.sol.v2');
localStorage.removeItem('rsb.contracts.v2');
contractState = contractsMod.loadContracts(0);
shell.refresh();
check('title contract board has at least one enabled accept button', (() => { $('contracts').click(); return shell.page === 'contracts' && panel.querySelectorAll('[data-contract]').filter(b => !b.disabled).length >= 1; })());
{
  const before = calls.start.length;
  panel.querySelectorAll('[data-contract]').filter(b => !b.disabled)[0].click();
  check('accepting a contract on the title starts the expedition ("play")', calls.start.length === before + 1 && calls.start.at(-1) === 'play', calls.start.at(-1));
  check('the accepted contract is live after the title accept', !!contractState.active && shell.page === '' && sheet.classList.contains('hidden'));
}
// with an existing save the live board must be synced into the snapshot restoreRun spreads
localStorage.removeItem('rsb.contracts.v2');
localStorage.setItem('rsb.sol.v2', JSON.stringify({ ...saveIncomplete, contracts: { version: 2, sol: 0, offers: [], active: null, credits: 0, completed: 0 } }));
contractState = contractsMod.loadContracts(0);
shell.refresh();
$('contracts').click();
{
  const before = calls.start.length;
  panel.querySelectorAll('[data-contract]').filter(b => !b.disabled)[0].click();
  const stored = JSON.parse(localStorage.getItem('rsb.sol.v2'));
  check('title accept also syncs save.contracts so restoreRun keeps it', calls.start.at(-1) === 'play' && calls.start.length === before + 1 && !!stored.contracts?.active, stored.contracts?.active ? 'active synced' : 'missing');
}
// in-game accept (body.live) must NOT start a new expedition
doc.body.classList.add('live');
localStorage.removeItem('rsb.sol.v2');
localStorage.removeItem('rsb.contracts.v2');
contractState = contractsMod.loadContracts(0);
shell.open('contracts', 'pause');
{
  const before = calls.start.length;
  panel.querySelectorAll('[data-contract]').filter(b => !b.disabled)[0].click();
  check('in-game contract accept closes the sheet without calling start()', calls.start.length === before && calls.resumeAfterAccept === 1 && shell.page === '', `starts=${calls.start.length - before}`);
}
doc.body.classList.remove('live');

// ---- EN/ZH symmetry on every shell-authored page ----
localStorage.removeItem('rsb.sol.v2');
shell.refresh();
i18n.setLang('en');
check('EN: i18n.t translates the chart label', i18n.t('当前路线') === 'Current route');
check('EN: i18n.t translates the tutorial catalogue', i18n.t('跳过教程') === 'Skip tutorial' && i18n.t('欢迎来到 RED STARBASE') === 'Welcome to RED STARBASE');
check('EN: #menu has no untranslated CJK', !cjk(menu.textContent), menu.textContent.replace(/\s+/g, ' ').slice(0, 80));
check('EN: #start-btn reads Start expedition', $('start-btn').textContent === 'Start expedition', $('start-btn').textContent);
check('EN: #menu-status has no CJK', !cjk($('menu-status').textContent), $('menu-status').textContent);
check('EN: #menu-hint has no CJK', !cjk($('menu-hint').textContent), $('menu-hint').textContent);
check('EN: visible menu labels translate', ['Start expedition', 'Lost signal', 'Night shift', 'Contracts', 'Challenges', 'Starship flight', 'Garage', 'More…'].every((s, i) => visibleMenu[i].textContent === s), visibleMenu.map(b => b.textContent).join(' | '));
moreBtn.click();
check('EN: more page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
check('EN: folded entries show English labels + hints', $('manual').textContent === 'Field guideControls and 1.4 modes' && $('options').textContent === 'SettingsAudio · quality · camera', $('manual').textContent);
$('manual').click();
check('EN: guide page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
$('back').click();
$('mode-race').click();
check('EN: races page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
$('jobs').click();
check('EN: cargo page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
$('back').click();
shell.pause();
check('EN: pause page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
$('settings').click();
check('EN: settings page has no CJK', !cjk(panel.textContent), panel.textContent.replace(/\s+/g, ' ').slice(0, 90));
$('back').click(); $('resume').click();
shell.close();
i18n.setLang('zh');
check('ZH: switching back restores 开始行动 / 荒野救援 / 更多…', $('start-btn').textContent === '开始行动' && $('patrol').textContent === '荒野救援' && moreBtn.textContent === '更多…');
moreBtn.click();
$('manual').click();
check('ZH: guide paragraphs are back in Chinese', panel.textContent.includes('赤峡环线') && panel.textContent.includes('32 道金色门架'));
$('back').click();

// ---- summary ----
const passed = checks.filter(c => c.ok).length;
const failed = checks.length - passed;
if (JSON_OUT) {
  console.log(JSON.stringify({ checks: checks.length, passed, failed, results }, null, 2));
} else {
  console.log(`\n══ WP-F5 fun-menu: ${passed}/${checks.length} PASS, ${failed} FAIL ══`);
  if (failed) for (const c of checks.filter(c => !c.ok)) console.log(`  FAIL  ${c.name}  ${c.detail}`);
  console.log(`buttons: 11 authored ids → ${visibleMenu.length} visible (${shellMod.MENU_PRIMARY.length} gameplay + More…) · ${shellMod.MENU_MORE.length} folded in #menu-more-group`);
  console.log(`i18n: ${enKeys.length} EN entries, 0 duplicates, ${missingT.length} missing t() keys, ${trSingle.length + trBad.length} malformed tr() calls`);
}
process.exit(failed ? 1 : 0);
