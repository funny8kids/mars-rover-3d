#!/usr/bin/env node
// Print the R10 post v4 look curves across night 0..1 and storm 0..1 into audits/curves_table.md.
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const TMP = path.join(HERE, '.curves_build');
fs.rmSync(TMP, { recursive: true, force: true }); fs.mkdirSync(TMP, { recursive: true });
fs.copyFileSync(path.join(ROOT, 'out', 'post.js'), path.join(TMP, 'post.js'));
fs.copyFileSync(path.join(REPO, 'src', 'fx', 'depth_ao.js'), path.join(TMP, 'depth_ao.js'));
fs.writeFileSync(path.join(TMP, 'package.json'), '{"type":"module"}');
globalThis.document = { createElement: () => ({ width: 0, height: 0, getContext: () => new Proxy({}, { get: (t, k) => (k === 'createRadialGradient' ? () => ({ addColorStop() {} }) : () => {}), set: () => true }) }) };
const c = await import(pathToFileURL(path.join(TMP, 'post.js')).href);
fs.rmSync(TMP, { recursive: true, force: true });
const lines = ['# post.js v4 look curves (R10)', '', '| night | storm | ana | anaThr | CA | tone | scan | star | starThr | rainLens | warm |', '|---|---|---|---|---|---|---|---|---|---|---|'];
for (const n of [0, 0.2, 0.4, 0.6, 0.8, 1.0]) {
  for (const s of [0, 1]) {
    lines.push(`| ${n.toFixed(1)} | ${s} | ${c.cyberAnamorphicStrength(n, s).toFixed(4)} | ${c.cyberAnaThreshold(n, s).toFixed(4)} | ${c.cyberChromaticAmount(n).toFixed(6)} | ${c.cyberToneWeight(n, s).toFixed(4)} | ${c.cyberScanAmount(n, s).toFixed(5)} | ${c.cyberStarburstAmount(n, s).toFixed(4)} | ${c.cyberStarburstThreshold(n, s).toFixed(3)} | ${c.cyberRainLensAmount(n, s).toFixed(4)} | ${c.cyberWhiteBalanceAmount(n, s).toFixed(4)} |`);
  }
}
lines.push('', '| constant | value |', '|---|---|');
lines.push(`| ANA_BLUR_SIGMA | ${c.ANA_BLUR_SIGMA.toFixed(6)} |`);
lines.push(`| STARBURST_STEP | ${c.STARBURST_STEP} |`);
lines.push(`| LIGHTNING_STEP | ${c.LIGHTNING_STEP} |`);
lines.push(`| RAIN_LENS | ${JSON.stringify(c.RAIN_LENS)} |`);
lines.push(`| TONE_CLOSURE | ${JSON.stringify(c.TONE_CLOSURE)} |`);
lines.push(`| LIGHTNING_GLARE | ${JSON.stringify(c.LIGHTNING_GLARE)} |`);
const out = path.join(ROOT, 'audits', 'curves_table.md');
fs.writeFileSync(out, lines.join('\n') + '\n');
console.log('wrote', out);
