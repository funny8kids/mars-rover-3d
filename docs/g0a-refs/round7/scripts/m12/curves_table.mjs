#!/usr/bin/env node
// Prints the derived night-city look curves straight from out/post.js (the same pure functions the
// AnamorphicPass and FINAL hook call every frame) as a markdown table -> audits/curves_table.md.
//   .scratch/node/bin/node .ultramath/smy2g33zh/m12/scripts/curves_table.mjs
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const TMP = path.join(HERE, '.curves_build');
fs.rmSync(TMP, { recursive: true, force: true });
fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.resolve(HERE, '..', 'out', 'post.js'), path.join(TMP, 'post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');
const m = await import(pathToFileURL(path.join(TMP, 'post.js')).href);
fs.rmSync(TMP, { recursive: true, force: true });

const rows = [];
rows.push('| uNight | storm | uAnaStrength | uCaAmount | uCyberTone | uScanAmt | uAnaThreshold |');
rows.push('| ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
for (const storm of [0, 0.5, 1]) {
  for (let i = 0; i <= 10; i++) {
    const n = i / 10;
    rows.push(`| ${n.toFixed(1)} | ${storm.toFixed(1)} | ${m.cyberAnamorphicStrength(n, storm).toFixed(4)} | ${m.cyberChromaticAmount(n).toFixed(6)} | ${m.cyberToneWeight(n, storm).toFixed(4)} | ${m.cyberScanAmount(n, storm).toFixed(5)} | ${m.cyberAnaThreshold(n, storm).toFixed(3)} |`);
  }
}
const text = rows.join('\n') + '\n';
fs.writeFileSync(path.join(HERE, '..', 'audits', 'curves_table.md'), text);
process.stdout.write(text);
