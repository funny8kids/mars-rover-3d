// m11 — derive scripts/_probe_lib.mjs (occluders + cameras + strikeStats) from probe_v3.mjs
// so scan_site.mjs can run parameter sweeps without duplicating the world model.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const src = fs.readFileSync(path.join(__dirname, 'probe_v3.mjs'), 'utf8');
const cut = src.indexOf('const out = { views: {}, firstTrigger: {}, summary: {} };');
if (cut < 0) { console.error('probe_v3 marker not found'); process.exit(1); }
let lib = src.slice(0, cut).replace("import { createThunder } from '../out/thunder_lightning.js';\n", '');
lib = "import { createThunder } from '../out/thunder_lightning.js';\n" + lib
  + '\nexport { views, strikeStats, sheetStats, ST, createThunder, occludedBefore, stationBlockedRay };\n';
fs.writeFileSync(path.join(__dirname, '_probe_lib.mjs'), lib);
console.log('wrote scripts/_probe_lib.mjs');
