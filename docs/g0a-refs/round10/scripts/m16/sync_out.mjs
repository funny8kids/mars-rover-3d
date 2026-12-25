#!/usr/bin/env node
// sync_out.mjs — copy the canonical m16 deliverables (scripts/*) into out/ so that both
// `.ultramath/smy30sq63/m16/scripts/qa10.mjs` and `.../out/qa10.mjs` exist for verification
// (the WP names scripts/ for the tools and out/<filename> for deliverables). Both copies are
// byte-identical and resolve $OUT to the same m16 directory (dirname(script)/..).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const FILES = ['static_scan.mjs', 'qa10.mjs', 'qa_stats.py', 'rgba2png.py'];
const sha = (p) => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const rows = [];
for (const f of FILES) {
  const src = path.join(HERE, f);
  const dst = path.join(OUT, 'out', f);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  fs.copyFileSync(src, dst);
  const a = sha(src), b = sha(dst);
  rows.push({ file: f, sha256_16: a.slice(0, 16), copied: true, identical: a === b });
}
const ok = rows.every((r) => r.identical);
console.log(JSON.stringify({ ok, out: path.basename(OUT), files: rows }, null, 1));
process.exit(ok ? 0 : 1);
