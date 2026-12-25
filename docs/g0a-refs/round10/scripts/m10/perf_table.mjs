#!/usr/bin/env node
// Build audits/perf_table.json (compact before/after table) from audits/real_check.json.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..');
const rc = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'real_check.json'), 'utf8'));
const b = rc.baselineR9;
const FX_HI_R10 = 19412;   // neon_life 2768 + sky_holo 1954 + weather 5786 + wet_ground 4608 + thunder 1664 + show_beams 2632
const FX_STD_R10 = 17550;  // weather 4164 + wet 4608 + thunder 1664 + life 2528 + holo 1954 + beams 2632
const FX_HI_R9 = 15052, FX_STD_R9 = 13430;
const out = {
  note: 'megacity.js v5 before/after (real 19 GLB build, assets.js loadModel + unstub; raw-loader m15 probe numbers in megacity_probe_*.json)',
  global: [
    { metric: 'hi draws', r9: b.draws, r10: rc.draws, delta: rc.delta.draws, target: '<=80', pass: rc.draws <= 80 },
    { metric: 'hi tris (megacity incl crown)', r9: b.tris, r10: rc.tris, delta: rc.delta.tris, target: 'core<=540k / total frame<=590k' },
    { metric: 'hi tris core (R9 assets, no crown)', r9: b.tris, r10: rc.tris - rc.crown.tris, delta: rc.delta.coreTris, target: '<=540000', pass: rc.tris - rc.crown.tris <= 540000 },
    { metric: 'hi total frame tris (megacity + FX R10 est)', r9: b.tris + FX_HI_R9, r10: rc.tris + FX_HI_R10, target: '<=590000', pass: rc.tris + FX_HI_R10 <= 590000 },
    { metric: 'hi verts', r9: b.verts, r10: rc.verts, delta: rc.delta.verts },
    { metric: 'hi materials', r9: b.materials, r10: rc.materials },
    { metric: 'std draws (megacity)', r9: b.std.draws, r10: rc.std.draws, delta: rc.delta.stdDraws, target: '<=95', pass: rc.std.draws <= 95 },
    { metric: 'std tris (megacity)', r9: b.std.tris, r10: rc.std.tris, delta: rc.delta.stdTris, target: '<=470000 (body)', pass: rc.std.tris <= 470000 },
    { metric: 'std total frame tris (megacity + FX R10 est)', r9: b.std.tris + FX_STD_R9, r10: rc.std.tris + FX_STD_R10, target: '<=470000 (frame)', pass: rc.std.tris + FX_STD_R10 <= 470000 },
  ],
  drawsByGroup: { r9: b.drawsByGroup, r10: rc.drawsByGroup },
  cull: { hi: rc.cull, std: rc.std.cull },
  byAsset: rc.byAsset,
  rawProbe: { see: 'audits/megacity_probe_r9.json / megacity_probe_r10.json' },
};
fs.writeFileSync(path.join(OUT, 'audits', 'perf_table.json'), JSON.stringify(out, null, 1) + '\n');
console.log(JSON.stringify(out.global, null, 1));
