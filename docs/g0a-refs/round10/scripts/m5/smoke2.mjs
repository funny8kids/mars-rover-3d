import path from 'node:path';
import { pathToFileURL } from 'node:url';
const here = path.dirname(new URL(import.meta.url).pathname);
const out = path.resolve(here, '..', 'out', 'night_show.js');
const v2 = await import(pathToFileURL(out).href);
const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
function world(mod) {
  const neon = [];
  const vals = { cyan: [1.2, 0.75], magenta: [1.05, 0.9], amber: [0.95, 1.1], white: [1.3, 0.8], red: [0.85, 1.0] };
  for (const g of GROUPS) { for (const v of vals[g]) neon.push({ name: 'neon_' + g, emissiveIntensity: v }); }
  const other = [{ name: 'mega_windows', emissiveIntensity: 0.66 }];
  const rec = { holo: [], life: [], beams: [], wet: [], cues: [] };
  const mk = (arr) => ({ setShow(l, p, pr) { arr.push([l, p, pr]); } });
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const env = { state: { nightF: 1 }, show: 0 };
  const megacity = { materials: [...neon, ...other] };
  return { neon, other, rec, sky, env, megacity,
    opts: { megacity, sky, skyHolo: mk(rec.holo), neonLife: mk(rec.life), showBeams: mk(rec.beams), wetGround: mk(rec.wet), audio: { showCue(k, p) { rec.cues.push([k, p]); }, showCueKinds: ['pre', 'start', 'peak', 'end'] }, env } };
}
for (const prog of [0, 1, 2]) {
  const w = world(v2);
  const s = v2.createNightShow(w.opts);
  const DT = 1 / 60;
  // run 100 s idle at night to advance to rest, then trigger program at t=100
  for (let f = 0; f <= 100 * 60; f++) s.update(DT, f * DT, w.env.state);
  const t0 = 100;
  const ok = s.trigger(prog);
  const base = w.neon.map(m => m.emissiveIntensity);
  const run = [0,0,0,0,0], maxRun = [0,0,0,0,0], zeros = [0,0,0,0,0];
  const gainMax = [0,0,0,0,0];
  let lvlMax = 0, lvlMin = 9, activeFrames = 0, phases = new Set();
  const firstGain = [0,0,0,0,0];
  for (let f = 1; f <= Math.round(28.5 / DT); f++) {
    const t = t0 + f * DT;
    s.update(DT, t, w.env.state);
    const st = s.state;
    if (!st.active) continue;
    activeFrames++;
    phases.add(st.phase);
    if (st.level > lvlMax) lvlMax = st.level;
    if (st.level < lvlMin) lvlMin = st.level;
    for (let g = 0; g < 5; g++) {
      const gain = (w.neon[g * 2].emissiveIntensity / base[g * 2]) - 1;
      if (gain > gainMax[g]) gainMax[g] = gain;
      if (gain > 1e-9) { run[g]++; if (run[g] > maxRun[g]) maxRun[g] = run[g]; }
      else { run[g] = 0; zeros[g]++; }
    }
    if (f === 30) for (let g = 0; g < 5; g++) firstGain[g] = +((w.neon[g * 2].emissiveIntensity / base[g * 2]) - 1).toFixed(4);
  }
  console.log('prog', prog, 'trigger ok', ok, 'activeFrames', activeFrames, 'phases', [...phases].sort().join(','),
    'lvlMax', +lvlMax.toFixed(4), 'lvlMin', +lvlMin.toFixed(4),
    'maxRunSec', maxRun.map(x => +(x / 60).toFixed(3)), 'zeroFrames', zeros,
    'gainMax', gainMax.map(x => +x.toFixed(4)), 'at0.5s', firstGain);
  console.log('  cues:', w.rec.cues.slice(-4).map(x => x.join(':')).join(' '),
    'holoEnd:', w.rec.holo[w.rec.holo.length - 1].join(':'),
    'wetEnd:', w.rec.wet[w.rec.wet.length - 1].join(':'),
    'beamsEnd:', w.rec.beams[w.rec.beams.length - 1].join(':'),
    'restored', w.neon.every((m, i) => m.emissiveIntensity === base[i]),
    'envEnd', w.env.show, w.env.program, w.env.pre, 'countsA/B/C', s.counts.programA, s.counts.programB, s.counts.programC,
    'cuesPre', s.counts.cuesPre, 'cues', s.counts.cuesStart, s.counts.cuesPeak, s.counts.cuesEnd);
}
