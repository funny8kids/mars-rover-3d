import path from 'node:path';
import { pathToFileURL } from 'node:url';
const here = path.dirname(new URL(import.meta.url).pathname);
const out = path.resolve(here, '..', 'out', 'night_show.js');
const ref = path.resolve(here, '..', 'audits', 'r9_night_show_ref.js');
const v2 = await import(pathToFileURL(out).href);
const r9 = await import(pathToFileURL(ref).href);

const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
function world(mod) {
  const neon = [];
  const vals = { cyan: [1.2, 0.75], magenta: [1.05, 0.9], amber: [0.95, 1.1], white: [1.3, 0.8], red: [0.85, 1.0] };
  for (const g of GROUPS) { for (const v of vals[g]) neon.push({ name: 'neon_' + g, emissiveIntensity: v }); }
  const other = [{ name: 'mega_windows', emissiveIntensity: 0.66 }, { name: 'mega_ads', emissiveIntensity: 0.77 }];
  const rec = { holo: [], life: [], beams: [], wet: [], cues: [], envLog: [] };
  const mk = (arr, name) => ({ setShow(l, p, pr) { arr.push([l, p, pr]); } });
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const env = { state: { nightF: 1 }, show: 0 };
  const megacity = { materials: [...neon, ...other] };
  const w = { neon, other, rec, sky, env, megacity };
  w.opts = { megacity, sky, skyHolo: mk(rec.holo), neonLife: mk(rec.life), showBeams: mk(rec.beams), wetGround: mk(rec.wet), audio: { showCue(k, p) { rec.cues.push([k, p]); } }, env };
  w.mod = mod;
  return w;
}
// R9 equivalence over 0..120 s
{
  const w1 = world(r9), w2 = world(v2);
  const s1 = r9.createNightShow(w1.opts), s2 = v2.createNightShow(w2.opts);
  let maxLevelDiff = 0, matDiff = 0, uDiff = 0, stateDiff = 0, envDiff = 0, cueDiff = 0, showDiff = 0;
  const DT = 1 / 60;
  for (let f = 0; f <= 120 * 60; f++) {
    const t = f * DT;
    s1.update(DT, t, w1.env.state); s2.update(DT, t, w2.env.state);
    const a = s1.state, b = s2.state;
    if (a.active !== b.active || a.phase !== b.phase || a.level !== b.level || a.t !== b.t || a.cycle !== b.cycle) stateDiff++;
    if (a.level !== b.level) maxLevelDiff = Math.max(maxLevelDiff, Math.abs(a.level - b.level));
    for (let i = 0; i < w1.neon.length; i++) if (w1.neon[i].emissiveIntensity !== w2.neon[i].emissiveIntensity) matDiff++;
    for (let i = 0; i < w1.other.length; i++) if (w1.other[i].emissiveIntensity !== w2.other[i].emissiveIntensity) matDiff++;
    if (w1.sky.mat.uniforms.uShow.value !== w2.sky.mat.uniforms.uShow.value) uDiff++;
    if (w1.env.show !== w2.env.show) envDiff++;
  }
  const h1 = w1.rec.holo, h2 = w2.rec.holo;
  if (h1.length !== h2.length) showDiff++;
  else for (let i = 0; i < h1.length; i++) if (h1[i][0] !== h2[i][0] || h1[i][1] !== h2[i][1]) showDiff++;
  const l1 = w1.rec.life, l2 = w2.rec.life;
  if (l1.length !== l2.length) showDiff++; else for (let i = 0; i < l1.length; i++) if (l1[i][0] !== l2[i][0] || l1[i][1] !== l2[i][1]) showDiff++;
  const c1 = w1.rec.cues, c2 = w2.rec.cues;
  if (c1.length !== c2.length) cueDiff++; else for (let i = 0; i < c1.length; i++) if (c1[i][0] !== c2[i][0]) cueDiff++;
  const r9keys = ['enabled','active','phase','level','peakLevel','peakGain','shows','scheduled','triggered','completed','releases','cues','cuesStart','cuesPeak','cuesEnd','updates','materials','cyan','magenta','amber','white','red','period','duration','startAt','nightMin'];
  const cDiff = r9keys.filter(k => s1.counts[k] !== s2.counts[k]);
  console.log('R9eq', { stateDiff, matDiff, uDiff, envDiff, showDiff, cueDiff, cDiff,
    c1: s1.counts.shows, c2: s2.counts.shows, holoCalls2: h2.length });
}
// 380 s schedule rotation (scheduled only)
{
  const w = world(v2);
  const s = v2.createNightShow(w.opts);
  const DT = 1 / 60;
  const starts = [];
  let was = false, preMax = 0, preFrames = 0, prevPre = 0;
  const preWindows = [];
  for (let f = 0; f <= 380 * 60; f++) {
    const t = f * DT;
    s.update(DT, t, w.env.state);
    const st = s.state;
    if (st.active && !was) starts.push({ t: +t.toFixed(3), prog: st.program, phase: st.phase });
    if (st.pre > 0 && prevPre <= 0) preWindows.push({ t: +t.toFixed(3), prog: st.program, pre: +st.pre.toFixed(3) });
    if (st.pre > 0) { preFrames++; if (st.pre > preMax) preMax = st.pre; }
    prevPre = st.pre;
    was = st.active;
  }
  console.log('schedule', { starts, preWindows, preFrames, preMax: +preMax.toFixed(4),
    programA: s.counts.programA, programB: s.counts.programB, programC: s.counts.programC,
    cues: w.rec.cues.length, cuesPre: s.counts.cuesPre, preW: s.counts.preWindows,
    peakLevel: s.counts.peakLevel, peakGain: s.counts.peakGain, completed: s.counts.completed });
  console.log('cues', w.rec.cues.map(x => x.join(':')).join(' '));
}
