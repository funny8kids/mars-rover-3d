import path from 'node:path';
import { pathToFileURL } from 'node:url';
const here = path.dirname(new URL(import.meta.url).pathname);
const v2 = await import(pathToFileURL(path.resolve(here, '..', 'out', 'night_show.js')).href);
const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const vals = { cyan: [1.2, 0.75], magenta: [1.05, 0.9], amber: [0.95, 1.1], white: [1.3, 0.8], red: [0.85, 1.0] };
for (const prog of [0, 1, 2]) {
  const neon = [];
  for (const g of GROUPS) for (const v of vals[g]) neon.push({ name: 'neon_' + g, emissiveIntensity: v });
  const base = neon.map(m => m.emissiveIntensity);
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const env = { state: { nightF: 1 }, show: 0 };
  const s = v2.createNightShow({ megacity: { materials: neon }, sky, env });
  const DT = 1 / 480;
  // warm up 20 s then trigger at 20
  for (let f = 0; f < 60 * 480; f++) s.update(DT, f * DT, env.state);
  s.trigger(prog);
  let prevG = [0, 0, 0, 0, 0], prevL = 0;
  let maxStepG = 0, maxStepL = 0, maxStepLBoundary = 0;
  let zeroFrames = 0, activeFrames = 0, maxRun = [0, 0, 0, 0, 0], run = [0, 0, 0, 0, 0];
  const P = v2.NIGHT_SHOW_PROGRAMS[prog];
  const bounds = P.stages.slice(1).map(x => x.start * 28);
  let bi = 0;
  for (let f = 1; f <= Math.round(28.4 * 480); f++) {
    const t = 60 + f * DT;
    s.update(DT, t, env.state);
    const st = s.state;
    const g = [0, 0, 0, 0, 0];
    let anyG = false;
    for (let k = 0; k < 5; k++) {
      const m = neon[k * 2];
      g[k] = m.emissiveIntensity / base[k * 2] - 1;
      if (g[k] > 1e-12) { anyG = true; run[k]++; if (run[k] > maxRun[k]) maxRun[k] = run[k]; }
      else { run[k] = 0; }
      const d = Math.abs(g[k] - prevG[k]);
      if (st.active && d > maxStepG) maxStepG = d;
    }
    if (st.active) {
      activeFrames++;
      if (!anyG) zeroFrames++;
      const dl = Math.abs(st.level - prevL);
      if (dl > maxStepL) maxStepL = dl;
    }
    prevL = st.level;
    for (let k = 0; k < 5; k++) prevG[k] = g[k];
  }
  console.log('prog', prog, 'hitPeriod', P.hitPeriod,
    'maxStepGain@480', +maxStepG.toFixed(5), 'maxStepLevel@480', +maxStepL.toFixed(5),
    'zeroFrac', +(zeroFrames / activeFrames).toFixed(4),
    'maxRunSec', maxRun.map(x => +(x / 480).toFixed(3)));
}
