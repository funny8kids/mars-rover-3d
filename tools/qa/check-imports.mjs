#!/usr/bin/env node
// tools/qa/check-imports.mjs — dependency-free static import/export checker for src/ (WP-C1).
//
// Checks, with a small template-aware JS lexer (no npm dependencies):
//   1. every relative import / dynamic import resolves to an existing file under src/
//   2. every named import exists in the target module's exports (no missing exports)
//   3. the relative-import graph under src/ is acyclic (0 cycles)
//   4. no file declares the same top-level binding twice
//   5. no unused imports (an imported binding never referenced outside its import statement)
//   6. every export of src/core/*.js is imported by at least one module (no dangling exports)
//
// Usage: node tools/qa/check-imports.mjs [--json]
// Exit code 0 = all checks pass, 1 = at least one failure.

import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const SRC = path.join(ROOT, 'src');
const JSON_OUT = process.argv.includes('--json');

// ── lexer (keeps only what the checks need) ────────────────────────────────────
const PUNCT_BEFORE_REGEX = new Set(['(', ',', '=', ':', '[', '!', '&', '|', '?', '{', '}', ';', '=>', 'return', 'typeof', 'void', 'delete', 'in', 'of', 'instanceof', 'new', 'do', 'else', 'case', 'yield', 'await', '||', '&&', '??', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=']);
const KEYWORDS = new Set(['break','case','catch','class','const','continue','debugger','default','delete','do','else','export','extends','finally','for','function','if','import','in','instanceof','new','return','super','switch','this','throw','try','typeof','var','void','while','with','yield','let','static','enum','await','async','of','true','false','null','undefined']);
function lex(src) {
  const toks = [];
  let i = 0, line = 1;
  const n = src.length;
  const push = (type, start, end) => toks.push({ type, value: src.slice(start, end), start, end, line });
  const prev = () => toks.length ? toks[toks.length - 1] : null;
  const regexAllowed = () => { const p = prev(); if (!p) return true; if (p.type === 'punct' || p.type === 'id') return PUNCT_BEFORE_REGEX.has(p.value); return false; };
  const tplDepths = [];
  function scanTemplateBody() {
    const segStart = i;
    while (i < n) {
      const c = src[i];
      if (c === '\\') { i += 2; continue; }
      if (c === '`') { push('str', segStart, i + 1); i++; return; }
      if (c === '$' && src[i + 1] === '{') { push('str', segStart, i); push('tplOpen', i, i + 2); i += 2; tplDepths.push(1); return; }
      if (c === '\n') line++;
      i++;
    }
    push('str', segStart, i);
  }
  while (i < n) {
    const c = src[i];
    if (c === ' ' || c === '\t' || c === '\r' || c === '\n') { if (c === '\n') line++; i++; continue; }
    if (c === '/' && src[i + 1] === '/') { while (i < n && src[i] !== '\n') i++; continue; }
    if (c === '/' && src[i + 1] === '*') { i += 2; while (i < n && !(src[i] === '*' && src[i + 1] === '/')) { if (src[i] === '\n') line++; i++; } i += 2; continue; }
    if (c === '"' || c === "'") {
      const q = c; const start = i; i++;
      while (i < n && src[i] !== q) { if (src[i] === '\\') i++; else if (src[i] === '\n') line++; i++; }
      i++; push('str', start, i); continue;
    }
    if (c === '`') { i++; scanTemplateBody(); continue; }
    if (/[A-Za-z_$]/.test(c)) { const start = i; i++; while (i < n && /[\w$]/.test(src[i])) i++; push('id', start, i); continue; }
    if (/[0-9]/.test(c) || (c === '.' && /[0-9]/.test(src[i + 1] || ''))) {
      const start = i; i++;
      while (i < n && /[\w.]/.test(src[i])) { if ((src[i] === 'e' || src[i] === 'E') && (src[i + 1] === '+' || src[i + 1] === '-')) i++; i++; }
      push('num', start, i); continue;
    }
    if (c === '/' && regexAllowed()) {
      const start = i; i++; let inClass = false;
      while (i < n) {
        const d = src[i];
        if (d === '\\') { i += 2; continue; }
        if (d === '[') inClass = true; else if (d === ']') inClass = false;
        else if (d === '/' && !inClass) { i++; break; } else if (d === '\n') break;
        i++;
      }
      while (i < n && /[a-z]/i.test(src[i])) i++;
      push('regex', start, i); continue;
    }
    const three = src.slice(i, i + 3), two = src.slice(i, i + 2);
    let p = c;
    if (['===', '!==', '>>>', '...', '**=', '&&=', '||=', '??='].includes(three)) p = three;
    else if (['=>', '==', '!=', '<=', '>=', '&&', '||', '??', '?.', '++', '--', '+=', '-=', '*=', '/=', '%=', '&=', '|=', '^=', '**', '<<', '>>'].includes(two)) p = two;
    const start = i; i += p.length;
    push('punct', start, i);
    if (tplDepths.length) {
      if (p === '{') tplDepths[tplDepths.length - 1]++;
      else if (p === '}') {
        tplDepths[tplDepths.length - 1]--;
        if (tplDepths[tplDepths.length - 1] === 0) { tplDepths.pop(); scanTemplateBody(); }
      }
    }
  }
  return toks;
}

// ── per-file analysis ───────────────────────────────────────────────────────────
function parseModule(src) {
  const toks = lex(src);
  const imports = [];   // { spec, line, names:[{imported, local}], namespace, sideEffect, dynamic }
  const exports = new Set();
  const topDecls = new Map(); // name -> [lines]
  const importRanges = [];
  const declareTop = (name, line) => { if (!topDecls.has(name)) topDecls.set(name, []); topDecls.get(name).push(line); };
  const strVal = t => t.value.slice(1, -1);

  for (let k = 0; k < toks.length; k++) {
    const t = toks[k];
    if (t.type === 'id' && t.value === 'import') {
      const nx = toks[k + 1];
      if (nx?.value === '(') { // dynamic import('...')
        if (toks[k + 2]?.type === 'str') imports.push({ spec: strVal(toks[k + 2]), line: t.line, names: [], namespace: null, sideEffect: false, dynamic: true });
        continue;
      }
      if (nx?.type === 'str') { // side-effect import '...'
        imports.push({ spec: strVal(nx), line: t.line, names: [], namespace: null, sideEffect: true, dynamic: false });
        const semi = toks[k + 2]?.value === ';' ? toks[k + 2].end : nx.end; importRanges.push([t.start, semi]);
        continue;
      }
      let j = k + 1;
      let names = [], namespace = null;
      if (toks[j]?.value === '*') { namespace = toks[j + 2].value; j += 3; }
      else {
        if (toks[j]?.type === 'id' && toks[j + 1]?.value !== 'from' && toks[j + 1]?.value !== ',') {
          names.push({ imported: 'default', local: toks[j].value }); declareTop(toks[j].value, toks[j].line); j++;
        } else if (toks[j]?.type === 'id' && toks[j + 1]?.value === ',') {
          names.push({ imported: 'default', local: toks[j].value }); declareTop(toks[j].value, toks[j].line); j += 2;
        }
        if (toks[j]?.value === '{') {
          j++;
          while (j < toks.length && toks[j].value !== '}') {
            if (toks[j].type === 'id') {
              const imported = toks[j].value; let local = imported;
              if (toks[j + 1]?.value === 'as') { local = toks[j + 2].value; j += 2; }
              names.push({ imported, local }); declareTop(local, toks[j].line);
            }
            j++;
          }
          j++;
        }
      }
      while (j < toks.length && !(toks[j].type === 'id' && toks[j].value === 'from')) j++;
      const fromTok = toks[j];
      const specTok = toks[j + 1];
      if (fromTok && specTok?.type === 'str') {
        imports.push({ spec: strVal(specTok), line: t.line, names, namespace, sideEffect: false, dynamic: false });
        if (namespace) declareTop(namespace, t.line);
        const semi = toks[j + 2]?.value === ';' ? toks[j + 2].end : specTok.end;
        importRanges.push([t.start, semi]);
      }
      k = j;
      continue;
    }
    if (t.type === 'id' && t.value === 'export') {
      const nx = toks[k + 1];
      if (nx?.type === 'id' && (nx.value === 'function' || nx.value === 'class')) {
        let j = k + 2;
        if (nx.value === 'function' && toks[j]?.value === '*') j++;
        if (toks[j]?.type === 'id') exports.add(toks[j].value);
        continue;
      }
      if (nx?.type === 'id' && (nx.value === 'const' || nx.value === 'let' || nx.value === 'var')) {
        // walk every declarator of the export statement (supports `export const a=1, b=2;`)
        let j = k + 2, base = 0, expectName = true;
        for (; j < toks.length; j++) {
          const w = toks[j];
          if (w.type === 'tplOpen') { base++; continue; }
          if (w.type === 'punct') {
            if (w.value === '{' || w.value === '[' || w.value === '(') {
              if (expectName && base === 0 && (w.value === '{' || w.value === '[')) {
                let dd = 0, jj = j;
                for (; jj < toks.length; jj++) {
                  const u = toks[jj];
                  if (u.value === '{' || u.value === '[') dd++;
                  else if (u.value === '}' || u.value === ']') { dd--; if (dd === 0) break; }
                  else if (u.type === 'id' && !KEYWORDS.has(u.value) && toks[jj + 1]?.value !== ':') exports.add(u.value);
                }
                j = jj; expectName = false; base = 0; continue;
              }
              base++; continue;
            }
            if (w.value === '}' || w.value === ']' || w.value === ')') { base--; continue; }
            if (base === 0 && w.value === ';') break;
            if (base === 0 && w.value === ',') { expectName = true; continue; }
            if (base === 0 && w.value === '=') { expectName = false; continue; }
          }
          if (expectName && base === 0 && w.type === 'id' && !KEYWORDS.has(w.value)) { exports.add(w.value); expectName = false; }
        }
        k = j;
        continue;
      }
      if (nx?.type === 'id' && nx.value === 'async' && toks[k + 2]?.value === 'function') {
        let j = k + 3; if (toks[j]?.value === '*') j++;
        if (toks[j]?.type === 'id') { exports.add(toks[j].value); }
        continue;
      }
      if (nx?.value === '{') {
        let j = k + 2;
        while (j < toks.length && toks[j].value !== '}') {
          if (toks[j].type === 'id') {
            let name = toks[j].value;
            if (toks[j + 1]?.value === 'as') { name = toks[j + 2].value; j += 2; }
            exports.add(name);
          }
          j++;
        }
        continue;
      }
      if (nx?.type === 'id' && nx.value === 'default') { exports.add('default'); continue; }
      continue;
    }
  }

  // top-level declarations (function/class/const/let/var) for duplicate detection
  let depth = 0;
  for (let k = 0; k < toks.length; k++) {
    const t = toks[k];
    if (t.type === 'tplOpen') { depth++; continue; }
    if (t.type === 'punct') {
      if (t.value === '{' || t.value === '(' || t.value === '[') depth++;
      else if (t.value === '}' || t.value === ')' || t.value === ']') depth--;
      continue;
    }
    if (depth !== 0 || t.type !== 'id') continue;
    if (t.value === 'function' || t.value === 'class') {
      let j = k + 1; if (toks[j]?.value === '*') j++;
      if (toks[j]?.type === 'id') declareTop(toks[j].value, t.line);
      continue;
    }
    if (t.value === 'const' || t.value === 'let' || t.value === 'var') {
      let j = k + 1, base = 0, expectName = true;
      for (; j < toks.length; j++) {
        const w = toks[j];
        if (w.type === 'tplOpen') { base++; continue; }
        if (w.type === 'punct') {
          if (w.value === '{' || w.value === '[' || w.value === '(') {
            if (expectName && base === 0 && (w.value === '{' || w.value === '[')) {
              let dd = 0, jj = j;
              for (; jj < toks.length; jj++) {
                const u = toks[jj];
                if (u.value === '{' || u.value === '[') dd++;
                else if (u.value === '}' || u.value === ']') { dd--; if (dd === 0) break; }
                else if (u.type === 'id' && !KEYWORDS.has(u.value) && toks[jj + 1]?.value !== ':') declareTop(u.value, u.line);
              }
              j = jj; expectName = false; base = 0; continue;
            }
            base++; continue;
          }
          if (w.value === '}' || w.value === ']' || w.value === ')') { base--; continue; }
          if (base === 0 && w.value === ';') break;
          if (base === 0 && w.value === ',') { expectName = true; continue; }
          if (base === 0 && w.value === '=') { expectName = false; continue; }
        }
        if (expectName && base === 0 && w.type === 'id' && !KEYWORDS.has(w.value)) { declareTop(w.value, w.line); expectName = false; }
      }
      continue;
    }
  }

  // identifier occurrence counts outside import statements (for unused-import check)
  const isImportPos = off => importRanges.some(([a, b]) => off >= a && off <= b);
  return { toks, imports, exports, topDecls, isImportPos };
}

// ── walk src/ ───────────────────────────────────────────────────────────────────
function walk(dir) {
  const out = [];
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walk(p));
    else if (ent.isFile() && ent.name.endsWith('.js')) out.push(p);
  }
  return out.sort();
}
const files = walk(SRC);
const rel = f => path.relative(ROOT, f).replace(/\\/g, '/');
const analyses = new Map();
const errors = [];
const warnings = [];

for (const f of files) {
  const src = fs.readFileSync(f, 'utf8');
  const a = parseModule(src);
  analyses.set(f, { ...a, src });
  // duplicate top-level declarations
  for (const [name, ls] of a.topDecls) {
    if (ls.length > 1) errors.push(`${rel(f)}: duplicate top-level declaration '${name}' at lines ${ls.join(', ')}`);
  }
  // import resolution + missing exports
  for (const imp of a.imports) {
    if (!imp.spec.startsWith('.')) continue; // external package (three, three/addons)
    const target = path.resolve(path.dirname(f), imp.spec);
    if (!fs.existsSync(target)) {
      errors.push(`${rel(f)}:${imp.line}: unresolved relative import '${imp.spec}' -> ${path.relative(ROOT, target)}`);
      continue;
    }
    const ta = analyses.get(target) || (() => { const s = fs.readFileSync(target, 'utf8'); const x = parseModule(s); analyses.set(target, { ...x, src: s }); return analyses.get(target); })();
    if (!imp.dynamic && !imp.sideEffect) {
      for (const n of imp.names) {
        if (!ta.exports.has(n.imported)) errors.push(`${rel(f)}:${imp.line}: '${n.imported}' is not exported by ${rel(target)}`);
      }
    }
  }
  // unused imports
  for (const imp of a.imports) {
    const locals = [];
    for (const n of imp.names) locals.push({ name: n.local, line: imp.line });
    if (imp.namespace) locals.push({ name: imp.namespace, line: imp.line });
    for (const { name, line } of locals) {
      let used = 0;
      for (let k = 0; k < a.toks.length; k++) {
        const t = a.toks[k];
        if (t.type !== 'id' || t.value !== name) continue;
        if (a.isImportPos(t.start)) continue;
        used++;
      }
      if (!used) {
        const msg = `${rel(f)}:${line}: unused import '${name}'`;
        if (rel(f) === 'src/main.js' || rel(f).startsWith('src/core/')) errors.push(msg);
        else warnings.push(msg + ' (pre-existing, outside WP-C1 file ownership)');
      }
    }
  }
}

// ── cycle detection over relative imports ──────────────────────────────────────
const graph = new Map();
for (const f of files) {
  const a = analyses.get(f);
  const deps = [];
  for (const imp of a.imports) {
    if (!imp.spec.startsWith('.')) continue;
    const target = path.resolve(path.dirname(f), imp.spec);
    if (fs.existsSync(target)) deps.push(target);
  }
  graph.set(f, deps);
}
const cycles = [];
const state = new Map(); // 0/undefined unvisited, 1 in-stack, 2 done
const stack = [];
function dfs(f) {
  state.set(f, 1); stack.push(f);
  for (const d of graph.get(f) || []) {
    if (!state.get(d)) dfs(d);
    else if (state.get(d) === 1) {
      const idx = stack.indexOf(d);
      cycles.push(stack.slice(idx).concat(d).map(rel).join(' -> '));
    }
  }
  stack.pop(); state.set(f, 2);
}
for (const f of files) if (!state.get(f)) dfs(f);
for (const c of cycles) errors.push(`import cycle: ${c}`);

// ── dangling exports from src/core/*.js ────────────────────────────────────────
const importedNames = new Map(); // target file -> Set(imported names)
for (const f of files) {
  const a = analyses.get(f);
  for (const imp of a.imports) {
    if (!imp.spec.startsWith('.')) continue;
    const target = path.resolve(path.dirname(f), imp.spec);
    if (!importedNames.has(target)) importedNames.set(target, new Set());
    for (const n of imp.names) importedNames.get(target).add(n.imported);
    if (imp.namespace) importedNames.get(target).add('*');
  }
}
for (const f of files) {
  if (!rel(f).startsWith('src/core/')) continue;
  const a = analyses.get(f);
  const used = importedNames.get(f) || new Set();
  for (const e of a.exports) {
    if (!used.has(e) && !used.has('*')) errors.push(`${rel(f)}: exported '${e}' is not imported anywhere (dangling)`);
  }
}

// ── report ─────────────────────────────────────────────────────────────────────
const summary = {
  ok: errors.length === 0,
  files: files.length,
  imports: [...analyses.values()].reduce((n, a) => n + a.imports.length, 0),
  externalImports: [...analyses.values()].reduce((n, a) => n + a.imports.filter(i => !i.spec.startsWith('.')).length, 0),
  relativeImports: [...analyses.values()].reduce((n, a) => n + a.imports.filter(i => i.spec.startsWith('.')).length, 0),
  cycles: cycles.length,
  errors,
  warnings,
};
if (JSON_OUT) {
  console.log(JSON.stringify(summary, null, 2));
} else {
  console.log(`check-imports: ${summary.files} files, ${summary.relativeImports} relative imports, ${summary.externalImports} external imports, ${summary.cycles} cycles`);
  for (const e of errors) console.log('  ERROR ' + e);
  for (const w of warnings) console.log('  WARN  ' + w);
  console.log(errors.length ? `FAILED (${errors.length} error${errors.length > 1 ? 's' : ''})` : 'PASS — 0 errors');
}
process.exit(errors.length ? 1 : 0);
