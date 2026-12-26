// m11 — scan tune.siteAz (open-side aim angle) on the 4 site views with the real module.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createThunder } from '../out/thunder_lightning.js';
import { views, strikeStats, ST } from './_probe_lib.mjs';
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const siteViews = views.filter((v) => v.name.startsWith('site_'));
const results = {};
const N = 60;
for (const azDeg of [22, 24, 25, 26, 27, 28, 29, 30, 32, 34]) {
  const row = {};
  let sum = 0, sumGood = 0;
  for (const view of siteViews) {
    const api = createThunder(new (await import('three')).Scene(), { seed: 9000, auto: false });
    api.tune.siteAz = azDeg * Math.PI / 180;
    api.update(1 / 60, 0, view.cam, ST);
    let vs = 0, good = 0, worst = 1;
    for (let s = 0; s < N; s++) {
      api.trigger(1, 'near');
      const m = strikeStats(api, view);
      vs += m.visInFrame; worst = Math.min(worst, m.visInFrame);
      if (m.visInFrame >= 0.5) good++;
      api.update(1 / 60, (s + 1) / 60, view.cam, ST);
    }
    row[view.name] = { visOfIn: +(vs / N * 100).toFixed(1), good: +(good / N * 100).toFixed(1), worst: +(worst * 100).toFixed(1) };
    sum += vs / N; sumGood += good / N;
    api.dispose();
  }
  results[azDeg] = { ...row, meanVisOfIn: +(sum / 4 * 100).toFixed(1), meanGood: +(sumGood / 4 * 100).toFixed(1) };
  console.log(String(azDeg).padStart(3), 'meanVis', String(results[azDeg].meanVisOfIn).padStart(5), 'meanGood', String(results[azDeg].meanGood).padStart(5),
    Object.entries(row).map(([k, v]) => `${k}:${v.visOfIn}/${v.good}`).join(' '));
}
fs.writeFileSync(path.resolve(__dirname, '../audits/site_az_scan.json'), JSON.stringify(results, null, 1));
