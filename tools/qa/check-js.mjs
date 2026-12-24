#!/usr/bin/env node
/**
 * tools/qa/check-js.mjs — RED STARBASE · zero-dependency JS static checks
 *
 * Usage (from the repo root, or anywhere — the default root is resolved from this file):
 *   node tools/qa/check-js.mjs                       # table summary
 *   node tools/qa/check-js.mjs --verbose             # + per-file table
 *   node tools/qa/check-js.mjs --json                # JSON on stdout (no table)
 *   node tools/qa/check-js.mjs --out report.json     # also write the JSON report
 *   node tools/qa/check-js.mjs --roots src           # limit the scan roots (comma separated)
 *   node tools/qa/check-js.mjs --no-syntax           # skip `node --check`
 *   node tools/qa/check-js.mjs --no-imports          # report import stats, do not fail on them
 *   node tools/qa/check-js.mjs --top 15              # rows in the comment-density leaderboard
 *   node tools/qa/check-js.mjs --arch-check docs/ARCHITECTURE.md
 *   node tools/qa/check-js.mjs --arch-write docs/ARCHITECTURE.md
 *   node tools/qa/check-js.mjs --selftest
 *   node tools/qa/check-js.mjs --help
 *
 * What it does (stdlib only — no npm install):
 *   1. SYNTAX  — runs `node --check <file>` for every .js/.mjs/.cjs under the scan roots,
 *                using process.execPath (so it checks with the same Node that runs this tool).
 *   2. IMPORTS — lexes each file (comments, strings, template literals and regex literals are
 *                tokenised properly, so text inside a comment/string is never mistaken for an
 *                import) and extracts static `import ... from`, side-effect `import '...'`,
 *                `export ... from`, dynamic `import('...')` and CommonJS `require('...')`.
 *                • relative specifiers (`./`, `../`) must resolve to a real file on disk
 *                • bare specifiers must be a Node builtin, a package.json dependency, or mapped
 *                  by index.html's <script type="importmap"> (src may only use `dependencies`)
 *                • root-absolute specifiers (`/...`) are reported as warnings (browser importmap
 *                  / local absolute paths — not statically resolvable from the repo root)
 *                • Tarjan SCC over the relative-import graph: any cycle (incl. self-loop) fails
 *   3. SIZE    — physical lines / code lines / comment-only lines / blank lines / bytes, plus
 *                comment density by line (comment-only lines ÷ total lines) and by character
 *                (comment characters ÷ (comment + code characters)). Line classification comes
 *                from the lexer: a `const x = 1; // note` line is a CODE line, `// note` alone
 *                is a COMMENT line, and a whitespace-only line (even inside a block comment
 *                with no characters on it) is BLANK.
 *   4. ARCH    — `--arch-check` / `--arch-write` reconcile the measured JS line counts under src/
 *                with the two generated tables in docs/ARCHITECTURE.md
 *                (markers `<!-- ARCH:MODULE-TABLE:START/END -->` and
 *                 `<!-- ARCH:AREA-TABLE:START/END -->`).
 *
 * Exit code: 0 = all enabled checks pass; 1 = at least one failure; 2 = usage error.
 * JSON schema: red-starbase.check-js/v1 (stable keys; see buildReport()).
 */
import { readFileSync, writeFileSync, existsSync, statSync, readdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { builtinModules } from 'node:module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_ROOT = path.resolve(HERE, '..', '..');
const SCHEMA = 'red-starbase.check-js/v1';
const JS_EXT = new Set(['.js', '.mjs', '.cjs']);
const SKIP_DIRS = new Set(['node_modules', '.git', '.scratch', '.ultramath', 'vendor', 'dist', 'release']);
const DEFAULT_ROOTS = ['src', 'tools', 'desktop', 'vite.config.js'];
const MODULE_START = '<!-- ARCH:MODULE-TABLE:START -->';
const MODULE_END = '<!-- ARCH:MODULE-TABLE:END -->';
const AREA_START = '<!-- ARCH:AREA-TABLE:START -->';
const AREA_END = '<!-- ARCH:AREA-TABLE:END -->';

// Keywords after which a `/` starts a regex literal rather than a division.
const REGEX_PREV_OK = new Set([
  'return', 'typeof', 'instanceof', 'in', 'of', 'new', 'delete', 'void', 'throw',
  'case', 'do', 'else', 'yield', 'await', 'extends',
]);

function usageError(msg) {
  console.error(`check-js: ${msg}\nRun with --help for usage.`);
  process.exit(2);
}

function parseArgs(argv) {
  const opt = {
    root: DEFAULT_ROOT,
    roots: DEFAULT_ROOTS.slice(),
    syntax: true,
    imports: true,
    json: false,
    out: null,
    verbose: false,
    top: 12,
    archCheck: null,
    archWrite: null,
    selftest: false,
    help: false,
  };
  const valueOf = (flag, i) => {
    const v = argv[i + 1];
    if (v === undefined) usageError(`${flag} needs a value`);
    return v;
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') opt.help = true;
    else if (a === '--root') { opt.root = path.resolve(valueOf(a, i)); i++; }
    else if (a === '--roots') { opt.roots = valueOf(a, i).split(',').map((s) => s.trim()).filter(Boolean); i++; }
    else if (a === '--no-syntax') opt.syntax = false;
    else if (a === '--no-imports') opt.imports = false;
    else if (a === '--json') opt.json = true;
    else if (a === '--out') { opt.out = path.resolve(valueOf(a, i)); i++; }
    else if (a === '--verbose' || a === '-v') opt.verbose = true;
    else if (a === '--top') { opt.top = Number(valueOf(a, i)); i++; if (!Number.isFinite(opt.top) || opt.top < 0) usageError('--top needs a non-negative number'); }
    else if (a === '--arch-check') { opt.archCheck = path.resolve(valueOf(a, i)); i++; }
    else if (a === '--arch-write') { opt.archWrite = path.resolve(valueOf(a, i)); i++; }
    else if (a === '--selftest') opt.selftest = true;
    else usageError(`unknown option: ${a}`);
  }
  return opt;
}

const HELP = `tools/qa/check-js.mjs — RED STARBASE JS static checks (stdlib only)

  node tools/qa/check-js.mjs [options]

  --root <dir>            repo root (default: two levels above this file)
  --roots <a,b,...>       scan roots (default: ${DEFAULT_ROOTS.join(',')})
  --no-syntax             skip node --check
  --no-imports            report import stats but do not fail on missing / bare / cycles
  --json                  print the JSON report instead of the table
  --out <file>            write the JSON report to <file> (table still printed)
  --verbose               also print the per-file size table
  --top <n>               comment-density leaderboard rows (default 12)
  --arch-check <file>     verify ARCH:MODULE-TABLE / ARCH:AREA-TABLE numbers in a markdown file
  --arch-write <file>     regenerate those two tables in place
  --selftest              run the built-in lexer/import/cycle/table unit checks
  -h, --help              this text
`;

/* ───────────────────────────── file discovery ───────────────────────────── */

function collectFiles(root, roots) {
  const out = new Set();
  const walk = (abs, relPosix) => {
    const st = statSync(abs);
    if (st.isFile()) {
      if (JS_EXT.has(path.extname(abs))) out.add(relPosix);
      return;
    }
    if (!st.isDirectory()) return;
    if (SKIP_DIRS.has(path.basename(abs))) return;
    const names = readdirSync(abs).sort();
    for (const name of names) walk(path.join(abs, name), relPosix ? `${relPosix}/${name}` : name);
  };
  for (const r of roots) {
    const abs = path.resolve(root, r);
    if (!existsSync(abs)) usageError(`scan root not found: ${r}`);
    const rel = path.relative(root, abs).split(path.sep).join('/');
    walk(abs, rel === '' ? '' : rel);
  }
  return [...out].sort();
}

/* ───────────────────────────────── lexer ────────────────────────────────── */

function isDigit(c) { return c >= '0' && c <= '9'; }
function isIdentStart(c) {
  if (!c) return false;
  return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || c === '_' || c === '$' || c.charCodeAt(0) > 127;
}
function isIdentPart(c) {
  if (!c) return false;
  return isIdentStart(c) || isDigit(c);
}
function isWhitespace(c) {
  return c === ' ' || c === '\t' || c === '\r' || c === '\f' || c === '\v' || c === '\u00a0' || c === '\ufeff';
}

/**
 * Lex one JS source file. Returns tokens plus per-line masks for size stats.
 * Token: { t: 'id'|'str'|'p'|'num'|'tpl'|'re', v, line }
 */
function lexJs(text) {
  const n = text.length;
  let line = 1;
  let lineCount = 0;
  for (let k = 0; k < n; k++) if (text.charCodeAt(k) === 10) lineCount++;
  if (n > 0 && text.charCodeAt(n - 1) !== 10) lineCount++;
  const codeMask = new Uint8Array(lineCount + 2);
  const commentMask = new Uint8Array(lineCount + 2);
  const tokens = [];
  let commentChars = 0;
  let codeChars = 0;
  let i = 0;
  let prev = null;

  const push = (t, v, ln) => {
    const tok = { t, v, line: ln };
    tokens.push(tok);
    prev = tok;
    return tok;
  };

  const regexAllowed = () => {
    if (!prev) return true;
    if (prev.t === 'id') return REGEX_PREV_OK.has(prev.v);
    if (prev.t === 'num' || prev.t === 'str' || prev.t === 'tpl' || prev.t === 're') return false;
    if (prev.t === 'p') return !(prev.v === ')' || prev.v === ']' || prev.v === '}' || prev.v === '++' || prev.v === '--');
    return true;
  };

  if (text.startsWith('#!')) {
    codeMask[1] = 1;
    while (i < n && text[i] !== '\n') { i++; codeChars++; }
  }

  function scanString(q) {
    const ln = line;
    codeMask[line] = 1; codeChars++; i++;
    let val = '';
    while (i < n) {
      const c = text[i];
      if (c === '\\') {
        const e = text[i + 1];
        if (e === '\n') { line++; i += 2; codeMask[line] = 1; continue; }
        if (e !== undefined) val += e;
        i += 2; codeChars += 2; codeMask[line] = 1; continue;
      }
      if (c === '\n') break;
      i++; codeChars++; codeMask[line] = 1;
      if (c === q) break;
      val += c;
    }
    push('str', val, ln);
  }

  function scanRegex() {
    const ln = line;
    codeMask[line] = 1; codeChars++; i++;
    let inClass = false;
    while (i < n) {
      const c = text[i];
      if (c === '\n') break;
      if (c === '\\') { i += 2; codeChars += 2; codeMask[line] = 1; continue; }
      i++; codeChars++; codeMask[line] = 1;
      if (c === '[') inClass = true;
      else if (c === ']') inClass = false;
      else if (c === '/' && !inClass) break;
    }
    while (i < n && isIdentPart(text[i])) { i++; codeChars++; codeMask[line] = 1; }
    push('re', '', ln);
  }

  function scanCode(stopOnBrace) {
    let braceDepth = 0;
    while (i < n) {
      const c = text[i];
      if (c === '\n') { line++; i++; continue; }
      if (isWhitespace(c)) { i++; continue; }
      // comments
      if (c === '/' && text[i + 1] === '/') {
        commentMask[line] = 1;
        i += 2; commentChars += 2;
        while (i < n && text[i] !== '\n') { i++; commentChars++; }
        continue;
      }
      if (c === '/' && text[i + 1] === '*') {
        commentMask[line] = 1;
        i += 2; commentChars += 2;
        while (i < n) {
          if (text[i] === '*' && text[i + 1] === '/') { commentMask[line] = 1; i += 2; commentChars += 2; break; }
          if (text[i] === '\n') { line++; i++; continue; }
          commentMask[line] = 1; commentChars++; i++;
        }
        continue;
      }
      if (c === '/') {
        if (regexAllowed()) { scanRegex(); continue; }
        codeMask[line] = 1; codeChars++; i++;
        push('p', '/', line);
        continue;
      }
      if (c === '"' || c === "'") { scanString(c); continue; }
      if (c === '`') { scanTemplate(); continue; }
      if (stopOnBrace) {
        if (c === '{') braceDepth++;
        else if (c === '}') {
          if (braceDepth === 0) { codeMask[line] = 1; codeChars++; i++; return; }
          braceDepth--;
        }
      }
      if (isIdentStart(c)) {
        codeMask[line] = 1;
        const start = i;
        while (i < n && isIdentPart(text[i])) { i++; codeChars++; }
        push('id', text.slice(start, i), line);
        continue;
      }
      if (isDigit(c) || (c === '.' && isDigit(text[i + 1]))) {
        codeMask[line] = 1;
        const start = i;
        while (i < n && (isIdentPart(text[i]) || text[i] === '.')) { i++; codeChars++; }
        push('num', text.slice(start, i), line);
        continue;
      }
      // punctuation (keep ++ / -- as one token for the regex heuristic)
      codeMask[line] = 1;
      if ((c === '+' && text[i + 1] === '+') || (c === '-' && text[i + 1] === '-')) {
        i += 2; codeChars += 2;
        push('p', c + c, line);
      } else {
        i++; codeChars++;
        push('p', c, line);
      }
    }
  }

  function scanTemplate() {
    const ln = line;
    codeMask[line] = 1; codeChars++; i++;
    while (i < n) {
      const c = text[i];
      if (c === '\\') {
        if (text[i + 1] === '\n') { line++; i += 2; codeMask[line] = 1; continue; }
        i += 2; codeChars += 2; codeMask[line] = 1; continue;
      }
      if (c === '\n') { line++; i++; continue; }
      if (c === '`') { i++; codeChars++; codeMask[line] = 1; break; }
      if (c === '$' && text[i + 1] === '{') {
        i += 2; codeChars += 2; codeMask[line] = 1;
        scanCode(true);
        continue;
      }
      i++; codeChars++; codeMask[line] = 1;
    }
    push('tpl', '', ln);
  }

  scanCode(false);

  let codeLines = 0;
  let commentLines = 0;
  let blankLines = 0;
  for (let l = 1; l <= lineCount; l++) {
    const hasCode = codeMask[l] === 1;
    const hasComment = commentMask[l] === 1;
    if (hasCode) codeLines++;
    else if (hasComment) commentLines++;
    else blankLines++;
  }

  return { tokens, lineCount, codeLines, commentLines, blankLines, commentChars, codeChars };
}

/* ───────────────────────────── import extraction ────────────────────────── */

function extractImports(tokens) {
  const out = [];
  const T = tokens;
  for (let k = 0; k < T.length; k++) {
    const t = T[k];
    if (t.t === 'id' && t.v === 'import') {
      const a = T[k + 1];
      if (!a) continue;
      if (a.t === 'p' && a.v === '.') continue;                 // import.meta
      if (a.t === 'p' && a.v === '(') {                          // dynamic import('...')
        const s = T[k + 2];
        const after = T[k + 3];
        if (s && s.t === 'str' && after && after.t === 'p' && (after.v === ')' || after.v === ',')) {
          out.push({ spec: s.v, kind: 'dynamic', line: t.line });
        }
        continue;
      }
      if (a.t === 'str') { out.push({ spec: a.v, kind: 'static', line: t.line }); continue; }
      let sawFrom = false;
      for (let j = k + 1; j < T.length && j < k + 400; j++) {
        const u = T[j];
        if (u.t === 'p' && (u.v === ';' || u.v === '=')) break;
        if (u.t === 'id' && u.v === 'from') { sawFrom = true; continue; }
        if (sawFrom && u.t === 'str') { out.push({ spec: u.v, kind: 'static', line: t.line }); break; }
        if (u.t === 'id' && (u.v === 'import' || u.v === 'export')) break;
      }
      continue;
    }
    if (t.t === 'id' && t.v === 'export') {
      const a = T[k + 1];
      if (!a) continue;
      if (a.t === 'p' && (a.v === '{' || a.v === '*')) {
        let sawFrom = false;
        for (let j = k + 2; j < T.length && j < k + 500; j++) {
          const u = T[j];
          if (u.t === 'p' && u.v === ';') break;
          if (u.t === 'id' && u.v === 'from') { sawFrom = true; continue; }
          if (sawFrom && u.t === 'str') { out.push({ spec: u.v, kind: 'reexport', line: t.line }); break; }
          if (u.t === 'id' && (u.v === 'import' || u.v === 'export')) break;
        }
      }
      continue;
    }
    if (t.t === 'id' && t.v === 'require') {
      const a = T[k + 1], s = T[k + 2], b = T[k + 3];
      if (a && a.t === 'p' && a.v === '(' && s && s.t === 'str' && b && b.t === 'p' && b.v === ')') {
        out.push({ spec: s.v, kind: 'require', line: t.line });
      }
    }
  }
  return out;
}

/* ───────────────────────────── import resolution ─────────────────────────── */

function packageName(spec) {
  if (spec.startsWith('@')) {
    const parts = spec.split('/');
    return parts.length >= 2 ? `${parts[0]}/${parts[1]}` : spec;
  }
  return spec.split('/')[0];
}

function readImportMap(root, warnings) {
  const file = path.join(root, 'index.html');
  if (!existsSync(file)) return {};
  try {
    const html = readFileSync(file, 'utf8');
    const m = html.match(/<script\b[^>]*\btype=["']importmap["'][^>]*>([\s\S]*?)<\/script>/i);
    if (!m) return {};
    const json = JSON.parse(m[1]);
    return json && typeof json.imports === 'object' && json.imports ? json.imports : {};
  } catch (err) {
    warnings.push({ kind: 'importmap-parse', message: String(err && err.message ? err.message : err) });
    return {};
  }
}

function importMapMatches(spec, importMap) {
  for (const key of Object.keys(importMap)) {
    if (key.endsWith('/') ? spec.startsWith(key) : spec === key) return true;
  }
  return false;
}

function readPackageDeps(root) {
  const file = path.join(root, 'package.json');
  if (!existsSync(file)) return { deps: new Set(), devDeps: new Set() };
  const pkg = JSON.parse(readFileSync(file, 'utf8'));
  const deps = new Set([
    ...Object.keys(pkg.dependencies || {}),
    ...Object.keys(pkg.optionalDependencies || {}),
  ]);
  const devDeps = new Set(Object.keys(pkg.devDependencies || {}));
  return { deps, devDeps };
}

/* ───────────────────────────── cycle detection ──────────────────────────── */

function findCycles(nodes, graph) {
  let counter = 0;
  const index = new Map();
  const low = new Map();
  const onStack = new Set();
  const stack = [];
  const sccs = [];

  const strong = (v) => {
    index.set(v, counter);
    low.set(v, counter);
    counter++;
    stack.push(v);
    onStack.add(v);
    const edges = graph.get(v) || new Set();
    for (const w of edges) {
      if (!index.has(w)) {
        strong(w);
        low.set(v, Math.min(low.get(v), low.get(w)));
      } else if (onStack.has(w)) {
        low.set(v, Math.min(low.get(v), index.get(w)));
      }
    }
    if (low.get(v) === index.get(v)) {
      const comp = [];
      for (;;) {
        const w = stack.pop();
        onStack.delete(w);
        comp.push(w);
        if (w === v) break;
      }
      sccs.push(comp);
    }
  };

  for (const v of [...nodes].sort()) if (!index.has(v)) strong(v);
  const cycles = [];
  for (const comp of sccs) {
    if (comp.length > 1) cycles.push(comp.slice().sort());
    else if ((graph.get(comp[0]) || new Set()).has(comp[0])) cycles.push(comp.slice());
  }
  cycles.sort((a, b) => a[0].localeCompare(b[0]));
  return cycles;
}

/* ─────────────────────────────── arch tables ────────────────────────────── */

function percent(part, whole) {
  if (!whole) return '0.0%';
  return `${((part / whole) * 100).toFixed(1)}%`;
}

function buildAreaRows(modules) {
  const map = new Map();
  for (const m of modules) {
    const dir = path.posix.dirname(m.path);
    const area = dir === '.' ? '(root)' : `${dir}/`;
    let a = map.get(area);
    if (!a) { a = { area, files: 0, bytes: 0, lines: 0, codeLines: 0, commentLines: 0, blankLines: 0 }; map.set(area, a); }
    a.files++;
    a.bytes += m.bytes;
    a.lines += m.lines;
    a.codeLines += m.codeLines;
    a.commentLines += m.commentLines;
    a.blankLines += m.blankLines;
  }
  return [...map.values()].sort((a, b) => a.area.localeCompare(b.area));
}

function renderModuleTable(srcModules) {
  const rows = [];
  rows.push('| File | Lines | Code | Comment | Blank | Bytes | Imports | Importers |');
  rows.push('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
  for (const m of srcModules) {
    rows.push(`| \`${m.path}\` | ${m.lines} | ${m.codeLines} | ${m.commentLines} | ${m.blankLines} | ${m.bytes} | ${m.imports} | ${m.importers} |`);
  }
  return rows.join('\n');
}

function renderAreaTable(areas) {
  const rows = [];
  rows.push('| Area | Files | Lines | Code | Comment | Blank | Comment % | Bytes |');
  rows.push('| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
  for (const a of areas) {
    rows.push(`| \`${a.area}\` | ${a.files} | ${a.lines} | ${a.codeLines} | ${a.commentLines} | ${a.blankLines} | ${percent(a.commentLines, a.lines)} | ${a.bytes} |`);
  }
  return rows.join('\n');
}

function replaceBlock(doc, startMarker, endMarker, body, label) {
  const s = doc.indexOf(startMarker);
  const e = doc.indexOf(endMarker);
  if (s < 0 || e < 0 || e < s) throw new Error(`${label}: markers ${startMarker} / ${endMarker} not found in order`);
  const before = doc.slice(0, s + startMarker.length);
  const after = doc.slice(e);
  return `${before}\n${body}\n${after}`;
}

function writeArchFile(file, srcModules, areas) {
  let doc = readFileSync(file, 'utf8');
  doc = replaceBlock(doc, MODULE_START, MODULE_END, renderModuleTable(srcModules), 'module table');
  doc = replaceBlock(doc, AREA_START, AREA_END, renderAreaTable(areas), 'area table');
  writeFileSync(file, doc);
}

function parseTableRows(doc, startMarker, endMarker) {
  const s = doc.indexOf(startMarker);
  const e = doc.indexOf(endMarker);
  if (s < 0 || e < 0 || e < s) return null;
  const lines = doc.slice(s + startMarker.length, e).split('\n').map((l) => l.trim()).filter(Boolean);
  const rows = [];
  for (const line of lines) {
    if (!line.startsWith('|')) continue;
    const cells = line.replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim());
    if (cells.every((c) => /^:?-{3,}:?$/.test(c))) continue;
    if (cells[0] === 'File' || cells[0] === 'Area') continue;
    rows.push(cells);
  }
  return rows;
}

function checkArchFile(file, srcModules, areas) {
  const failures = [];
  if (!existsSync(file)) return [`arch file not found: ${file}`];
  const doc = readFileSync(file, 'utf8');

  const mRows = parseTableRows(doc, MODULE_START, MODULE_END);
  if (mRows === null) failures.push('ARCH:MODULE-TABLE markers missing');
  else {
    const expected = new Map(srcModules.map((m) => [m.path, m]));
    const seen = new Set();
    for (const cells of mRows) {
      const pp = cells[0].replace(/^`|`$/g, '');
      seen.add(pp);
      const m = expected.get(pp);
      if (!m) { failures.push(`module row not in src: ${pp}`); continue; }
      const want = [m.lines, m.codeLines, m.commentLines, m.blankLines, m.bytes, m.imports, m.importers];
      const got = cells.slice(1, 8).map((c) => Number(c));
      const names = ['lines', 'code', 'comment', 'blank', 'bytes', 'imports', 'importers'];
      for (let k = 0; k < want.length; k++) {
        if (!Number.isFinite(got[k]) || got[k] !== want[k]) failures.push(`module ${pp} ${names[k]}: doc=${cells[k + 1]} measured=${want[k]}`);
      }
    }
    for (const p of [...expected.keys()].sort()) if (!seen.has(p)) failures.push(`module row missing from doc: ${p}`);
  }

  const aRows = parseTableRows(doc, AREA_START, AREA_END);
  if (aRows === null) failures.push('ARCH:AREA-TABLE markers missing');
  else {
    const expected = new Map(areas.map((a) => [a.area, a]));
    const seen = new Set();
    for (const cells of aRows) {
      const area = cells[0].replace(/^`|`$/g, '');
      seen.add(area);
      const a = expected.get(area);
      if (!a) { failures.push(`area row not measured: ${area}`); continue; }
      const want = [a.files, a.lines, a.codeLines, a.commentLines, a.blankLines, a.bytes];
      const cols = [1, 2, 3, 4, 5, 7];
      const got = cols.map((k) => Number(String(cells[k]).replace(/,/g, '')));
      const names = ['files', 'lines', 'code', 'comment', 'blank', 'bytes'];
      for (let k = 0; k < want.length; k++) {
        if (!Number.isFinite(got[k]) || got[k] !== want[k]) failures.push(`area ${area} ${names[k]}: doc=${cells[cols[k]]} measured=${want[k]}`);
      }
    }
    for (const a of [...expected.keys()].sort()) if (!seen.has(a)) failures.push(`area row missing from doc: ${a}`);
  }
  return failures;
}

/* ──────────────────────────────── selftest ──────────────────────────────── */

function runSelfTest() {
  let pass = 0;
  const fails = [];
  const eq = (name, got, want) => {
    const a = JSON.stringify(got), b = JSON.stringify(want);
    if (a === b) { pass++; console.log(`PASS  ${name}`); }
    else { fails.push(`${name}: got ${a} want ${b}`); console.log(`FAIL  ${name}: got ${a} want ${b}`); }
  };

  const src1 = [
    '#!/usr/bin/env node',
    '// import x from "fake-comment"',
    'const a = 1; // trailing',
    '/* block',
    '   line',
    '*/',
    'const re = /a\\/\\/b[/]c/g; const d = a / 2 / 3;',
    'const t = `x ${a + 1} import("fake-tpl") // nope`;',
    "import x from './real.js';",
    "export { q } from './re.js';",
    "const p = import('./dyn.js');",
    "const c = require('./cjs.cjs');",
  ].join('\n') + '\n';
  const l1 = lexJs(src1);
  eq('lexer lines', l1.lineCount, 12);
  eq('lexer comment-only lines', l1.commentLines, 4); // lines 2,4,5,6
  eq('lexer code lines', l1.codeLines, 8);
  eq('lexer blank lines', l1.blankLines, 0);
  eq('imports: kinds + specs + lines',
    extractImports(l1.tokens).map((i) => [i.kind, i.spec, i.line]),
    [['static', './real.js', 9], ['reexport', './re.js', 10], ['dynamic', './dyn.js', 11], ['require', './cjs.cjs', 12]]);
  eq('imports ignore strings/comments/templates', extractImports(l1.tokens).length, 4);

  const l2 = lexJs('\n\n  \n');
  eq('whitespace-only file lines/blank', [l2.lineCount, l2.blankLines, l2.codeLines, l2.commentLines], [3, 3, 0, 0]);
  const l3 = lexJs('');
  eq('empty file', [l3.lineCount, l3.blankLines, l3.codeLines, l3.commentLines], [0, 0, 0, 0]);
  const l4 = lexJs('/* one\ntwo */\n// tail\nconst v = "// not a comment";\n');
  eq('block comment lines + string with slashes', [l4.lineCount, l4.commentLines, l4.codeLines, l4.blankLines], [4, 3, 1, 0]);
  const l5 = lexJs('const s = "a\\\nb";\n');
  eq('string line continuation is code on both lines', [l5.codeLines, l5.blankLines, l5.commentLines], [2, 0, 0]);

  const g2 = new Map([['a', new Set(['b'])], ['b', new Set(['a'])], ['c', new Set()]]);
  eq('cycle: 2-node SCC', findCycles(new Set(['a', 'b', 'c']), g2), [['a', 'b']]);
  const g3 = new Map([['x', new Set(['x'])]]);
  eq('cycle: self-loop', findCycles(new Set(['x']), g3), [['x']]);
  const g4 = new Map([['a', new Set(['b'])], ['b', new Set(['c'])], ['c', new Set()]]);
  eq('cycle: DAG has none', findCycles(new Set(['a', 'b', 'c']), g4), []);

  const mt = renderModuleTable([{ path: 'src/x.js', lines: 10, codeLines: 6, commentLines: 2, blankLines: 2, bytes: 100, imports: 1, importers: 3 }]);
  eq('module table row', mt.includes('| `src/x.js` | 10 | 6 | 2 | 2 | 100 | 1 | 3 |'), true);
  const at = renderAreaTable([{ area: 'src/', files: 1, lines: 10, codeLines: 6, commentLines: 2, blankLines: 2, bytes: 100 }]);
  eq('area table row', at.includes('| `src/` | 1 | 10 | 6 | 2 | 2 | 20.0% | 100 |'), true);

  console.log(`\nselftest: ${pass} passed, ${fails.length} failed`);
  return fails.length ? 1 : 0;
}

/* ───────────────────────────────── driver ───────────────────────────────── */

function scanAll(root, relFiles) {
  const files = [];
  for (const rel of relFiles) {
    const abs = path.join(root, rel);
    const st = statSync(abs);
    const text = readFileSync(abs, 'utf8');
    const lex = lexJs(text);
    const rawImports = extractImports(lex.tokens);
    files.push({
      path: rel,
      abs,
      bytes: st.size,
      lines: lex.lineCount,
      codeLines: lex.codeLines,
      commentLines: lex.commentLines,
      blankLines: lex.blankLines,
      commentChars: lex.commentChars,
      codeChars: lex.codeChars,
      rawImports,
      imports: 0,
      importers: 0,
    });
  }
  return files;
}

function runSyntax(files) {
  const failures = [];
  let checked = 0;
  for (const f of files) {
    checked++;
    const r = spawnSync(process.execPath, ['--check', f.abs], { encoding: 'utf8', timeout: 30000 });
    if (r.error || r.status !== 0) {
      const detail = r.error ? String(r.error.message || r.error) : String(r.stderr || '').trim();
      failures.push({ file: f.path, status: r.status, stderr: detail.split('\n').slice(0, 8) });
    }
  }
  return { checked, passed: checked - failures.length, failed: failures.length, failures };
}

function main() {
  const opt = parseArgs(process.argv.slice(2));
  if (opt.help) { process.stdout.write(HELP); return 0; }
  if (opt.selftest) return runSelfTest();

  const warnings = [];
  const failures = { syntax: [], missingImports: [], cycles: [], bareUnknown: [], arch: [] };

  if (!existsSync(opt.root)) usageError(`root not found: ${opt.root}`);
  if (opt.archWrite && !existsSync(opt.archWrite)) usageError(`arch file not found: ${opt.archWrite}`);
  const relFiles = collectFiles(opt.root, opt.roots);
  const files = scanAll(opt.root, relFiles);
  const byPath = new Map(files.map((f) => [f.path, f]));
  const relSet = new Set(files.map((f) => f.path));

  /* ---- imports ---- */
  const { deps, devDeps } = readPackageDeps(opt.root);
  const importMap = readImportMap(opt.root, warnings);
  const nodeBuiltins = new Set(builtinModules.map((m) => m.replace(/^node:/, '')));
  const graph = new Map(files.map((f) => [f.path, new Set()]));
  const importStats = { total: 0, static: 0, dynamic: 0, reexport: 0, require: 0, relative: 0, relativeResolved: 0, missing: 0, bare: 0, bareOk: 0, bareUnknown: 0, absolute: 0 };
  const importFailures = { missing: [], bare: [] };

  for (const f of files) {
    f.imports = f.rawImports.length;
    for (const imp of f.rawImports) {
      importStats.total++;
      importStats[imp.kind] = (importStats[imp.kind] || 0) + 1;
      const spec = imp.spec;
      if (spec.startsWith('./') || spec.startsWith('../')) {
        importStats.relative++;
        const clean = spec.split('?')[0].split('#')[0];
        const targetAbs = path.resolve(path.dirname(f.abs), clean);
        let resolvedAbs = null;
        let extensionless = false;
        const tryFile = (p) => { try { return statSync(p).isFile(); } catch { return false; } };
        const tryDir = (p) => { try { return statSync(p).isDirectory(); } catch { return false; } };
        if (tryFile(targetAbs)) resolvedAbs = targetAbs;
        else {
          for (const ext of ['.js', '.mjs', '.cjs']) {
            if (tryFile(targetAbs + ext)) { resolvedAbs = targetAbs + ext; extensionless = true; break; }
          }
          if (!resolvedAbs && tryDir(targetAbs)) {
            for (const idx of ['index.js', 'index.mjs', 'index.cjs']) {
              const p = path.join(targetAbs, idx);
              if (tryFile(p)) { resolvedAbs = p; extensionless = true; break; }
            }
          }
        }
        if (!resolvedAbs) {
          importStats.missing++;
          importFailures.missing.push({ file: f.path, line: imp.line, spec });
          continue;
        }
        importStats.relativeResolved++;
        const resolvedRel = path.relative(opt.root, resolvedAbs).split(path.sep).join('/');
        if (extensionless) warnings.push({ kind: 'extensionless-import', file: f.path, line: imp.line, spec });
        if (relSet.has(resolvedRel)) graph.get(f.path).add(resolvedRel);
      } else if (spec.startsWith('/')) {
        importStats.absolute++;
        warnings.push({ kind: 'absolute-specifier', file: f.path, line: imp.line, spec });
      } else {
        importStats.bare++;
        const bareName = spec.startsWith('node:') ? spec.slice(5) : spec;
        const isBuiltin = spec.startsWith('node:') ? nodeBuiltins.has(bareName) : nodeBuiltins.has(spec);
        const pkg = packageName(spec);
        let ok = false;
        if (isBuiltin) ok = true;
        else if (importMapMatches(spec, importMap)) ok = true;
        else if (deps.has(pkg)) ok = true;
        else if (!f.path.startsWith('src/') && devDeps.has(pkg)) ok = true;
        if (ok) importStats.bareOk++;
        else {
          importStats.bareUnknown++;
          importFailures.bare.push({
            file: f.path, line: imp.line, spec,
            reason: devDeps.has(pkg) ? 'devDependency used from src (not a runtime dependency)' : 'not a builtin / dependency / importmap key',
          });
        }
      }
    }
    f.rawImports = undefined;
  }
  for (const f of files) {
    for (const target of graph.get(f.path) || []) {
      const t = byPath.get(target);
      if (t) t.importers++;
    }
  }

  const cycles = findCycles(relSet, graph);
  if (opt.imports) {
    failures.missingImports = importFailures.missing;
    failures.bareUnknown = importFailures.bare;
    failures.cycles = cycles;
  }

  /* ---- syntax ---- */
  let syntax = { checked: 0, passed: 0, failed: 0, failures: [] };
  if (opt.syntax) syntax = runSyntax(files);
  failures.syntax = syntax.failures;

  /* ---- aggregate stats ---- */
  const modules = files.map((f) => ({
    path: f.path,
    lines: f.lines,
    codeLines: f.codeLines,
    commentLines: f.commentLines,
    blankLines: f.blankLines,
    bytes: f.bytes,
    commentDensity: f.lines ? f.commentLines / f.lines : 0,
    commentCharRatio: (f.commentChars + f.codeChars) ? f.commentChars / (f.commentChars + f.codeChars) : 0,
    imports: f.imports,
    importers: f.importers,
    _chars: [f.commentChars, f.codeChars],
  }));
  const totals = { files: modules.length, bytes: 0, lines: 0, codeLines: 0, commentLines: 0, blankLines: 0, commentChars: 0, codeChars: 0 };
  for (const m of modules) {
    totals.bytes += m.bytes;
    totals.lines += m.lines;
    totals.codeLines += m.codeLines;
    totals.commentLines += m.commentLines;
    totals.blankLines += m.blankLines;
    totals.commentChars += m._chars[0];
    totals.codeChars += m._chars[1];
  }
  const areas = buildAreaRows(modules);
  const srcModules = modules.filter((m) => m.path.startsWith('src/')).map((m) => ({ ...m }));
  const orphans = srcModules
    .filter((m) => m.path !== 'src/main.js' && m.importers === 0)
    .map((m) => m.path)
    .sort();
  const topCommentDensity = modules
    .filter((m) => m.lines >= 40)
    .slice()
    .sort((a, b) => (b.commentDensity - a.commentDensity) || (b.lines - a.lines) || a.path.localeCompare(b.path))
    .slice(0, opt.top)
    .map((m) => ({ path: m.path, lines: m.lines, commentLines: m.commentLines, commentDensity: m.commentDensity }));

  /* ---- arch check / write ---- */
  let arch = null;
  if (opt.archWrite) {
    writeArchFile(opt.archWrite, srcModules, areas);
    arch = { mode: 'write', file: opt.archWrite, failures: [] };
  }
  if (opt.archCheck) {
    const af = checkArchFile(opt.archCheck, srcModules, areas);
    failures.arch = af;
    arch = { mode: 'check', file: opt.archCheck, failures: af };
  }

  const ok = failures.syntax.length === 0 && failures.missingImports.length === 0 && failures.cycles.length === 0 &&
    failures.bareUnknown.length === 0 && failures.arch.length === 0;

  const report = {
    schema: SCHEMA,
    generatedAt: new Date().toISOString(),
    root: opt.root,
    node: process.version,
    ok,
    options: { roots: opt.roots, syntax: opt.syntax, imports: opt.imports },
    summary: {
      files: totals.files,
      bytes: totals.bytes,
      lines: totals.lines,
      codeLines: totals.codeLines,
      commentLines: totals.commentLines,
      blankLines: totals.blankLines,
      commentDensity: totals.lines ? totals.commentLines / totals.lines : 0,
      commentCharRatio: (totals.commentChars + totals.codeChars) ? totals.commentChars / (totals.commentChars + totals.codeChars) : 0,
      syntax: { checked: syntax.checked, passed: syntax.passed, failed: syntax.failed },
      imports: importStats,
      cycles: cycles.length,
      warnings: warnings.length,
    },
    failures,
    warnings,
    areas,
    modules: modules.map(({ _chars, ...rest }) => rest),
    orphans,
    topCommentDensity,
    arch,
  };

  if (opt.out) writeFileSync(opt.out, JSON.stringify(report, null, 2) + '\n');

  if (opt.json) {
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  } else {
    printTable(report, opt, syntax);
  }
  return ok ? 0 : 1;
}

/* ─────────────────────────────── table output ───────────────────────────── */

function comma(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
function padR(s, w) { s = String(s); return s.length >= w ? s : s + ' '.repeat(w - s.length); }
function padL(s, w) { s = String(s); return s.length >= w ? s : ' '.repeat(w - s.length) + s; }
function pct(x) { return `${(x * 100).toFixed(1)}%`; }

function printTable(report, opt, syntax) {
  const s = report.summary;
  const out = [];
  out.push(`check-js · RED STARBASE · ${s.files} files · node ${report.node}`);
  out.push(`root: ${report.root}`);
  out.push('');
  if (opt.syntax) {
    const okS = syntax.failed === 0;
    out.push(`  syntax   ${okS ? 'PASS' : 'FAIL'}  ${syntax.passed}/${syntax.checked} files pass node --check`);
  } else {
    out.push('  syntax   SKIP  (--no-syntax)');
  }
  if (opt.imports) {
    const imp = s.imports;
    const okI = imp.missing === 0 && imp.bareUnknown === 0 && s.cycles === 0;
    out.push(`  imports  ${okI ? 'PASS' : 'FAIL'}  ${imp.total} imports (${imp.static} static, ${imp.dynamic} dynamic, ${imp.reexport} re-export, ${imp.require} require)`);
    out.push(`           relative ${imp.relativeResolved}/${imp.relative} resolved, missing ${imp.missing} · bare ${imp.bareOk}/${imp.bare} ok · absolute ${imp.absolute} (warn) · ${s.cycles} cycles`);
  } else {
    out.push('  imports  SKIP  (--no-imports)');
  }
  out.push(`  size     ${comma(s.lines)} lines · ${comma(s.codeLines)} code · ${comma(s.commentLines)} comment (${pct(s.commentDensity)}) · ${comma(s.blankLines)} blank · ${comma(s.bytes)} B`);
  out.push(`           comment chars ${pct(s.commentCharRatio)} of code+comment chars`);
  out.push('');

  out.push('  areas');
  out.push(`    ${padR('area', 22)}${padL('files', 6)}${padL('lines', 9)}${padL('comment', 9)}${padL('density', 9)}${padL('bytes', 12)}`);
  for (const a of report.areas) {
    out.push(`    ${padR(a.area, 22)}${padL(a.files, 6)}${padL(comma(a.lines), 9)}${padL(comma(a.commentLines), 9)}${padL(a.lines ? pct(a.commentLines / a.lines) : '0.0%', 9)}${padL(comma(a.bytes), 12)}`);
  }
  out.push('');

  if (opt.verbose) {
    out.push('  files (largest first)');
    out.push(`    ${padR('file', 44)}${padL('lines', 7)}${padL('code', 7)}${padL('comm', 7)}${padL('blank', 7)}${padL('bytes', 10)}${padL('imp', 5)}${padL('in', 4)}`);
    for (const m of report.modules.slice().sort((a, b) => b.lines - a.lines || a.path.localeCompare(b.path))) {
      out.push(`    ${padR(m.path, 44)}${padL(m.lines, 7)}${padL(m.codeLines, 7)}${padL(m.commentLines, 7)}${padL(m.blankLines, 7)}${padL(m.bytes, 10)}${padL(m.imports, 5)}${padL(m.importers, 4)}`);
    }
    out.push('');
  }

  if (report.topCommentDensity.length) {
    out.push(`  top comment density (files >= 40 lines)`);
    for (const m of report.topCommentDensity) {
      out.push(`    ${padR(m.path, 46)} ${padL(m.commentLines, 5)}/${padL(m.lines, 5)}  ${pct(m.commentDensity)}`);
    }
    out.push('');
  }

  if (report.arch) {
    if (report.arch.mode === 'write') out.push(`  arch     WROTE  ${report.arch.file}`);
    else {
      out.push(`  arch     ${report.arch.failures.length ? 'FAIL' : 'PASS'}  ${report.arch.file}`);
      for (const f of report.arch.failures) out.push(`    - ${f}`);
    }
    out.push('');
  }

  const warnList = report.warnings;
  if (warnList.length) {
    out.push(`  warnings (${warnList.length})`);
    for (const w of warnList.slice(0, 12)) {
      if (w.kind === 'absolute-specifier' || w.kind === 'extensionless-import') out.push(`    - ${w.kind}: ${w.file}:${w.line} '${w.spec}'`);
      else out.push(`    - ${w.kind}: ${w.message}`);
    }
    if (warnList.length > 12) out.push(`    ... +${warnList.length - 12} more`);
    out.push('');
  }

  const f = report.failures;
  const failLines = [];
  for (const x of f.syntax) failLines.push(`syntax ${x.file}: ${(x.stderr || []).join(' | ')}`);
  for (const x of f.missingImports) failLines.push(`missing import ${x.file}:${x.line} '${x.spec}'`);
  for (const x of f.bareUnknown) failLines.push(`unresolved bare import ${x.file}:${x.line} '${x.spec}' (${x.reason})`);
  for (const c of f.cycles) failLines.push(`import cycle: ${c.join(' -> ')} -> ${c[0]}`);
  for (const x of f.arch) failLines.push(`arch: ${x}`);
  if (failLines.length) {
    out.push(`  FAILURES (${failLines.length})`);
    for (const line of failLines) out.push(`    - ${line}`);
    out.push('');
  }
  out.push(`RESULT: ${report.ok ? 'PASS' : 'FAIL'}  (${report.failures.syntax.length} syntax, ${report.failures.missingImports.length} missing, ${report.failures.bareUnknown.length} bare, ${report.failures.cycles.length} cycles${report.arch ? `, ${report.arch.failures.length} arch` : ''})`);
  process.stdout.write(out.join('\n') + '\n');
}


const IS_MAIN = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (IS_MAIN) process.exitCode = main();

export { lexJs, extractImports, checkArchFile, renderModuleTable, renderAreaTable, findCycles };
