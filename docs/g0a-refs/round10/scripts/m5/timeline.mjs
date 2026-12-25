#!/usr/bin/env node
// m5 timeline v2 — 0.25 s samples of each program's 28 s show + the 3 s pre window.
// Run: .scratch/node/bin/node .ultramath/smy30sq63/m5/scripts/timeline.mjs
// Writes out/show_timeline.json (deterministic).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(HERE, '..', 'out');
const { createNightShow, NIGHT_SHOW_PROGRAMS } = await import(pathToFileURL(path.join(OUT, 'night_show.js')).href);
const GROUPS = ['cyan', 'magenta', 'amber', 'white', 'red'];
const VALS = { cyan: [1.2, 0.75], magenta: [1.05, 0.9], amber: [0.95, 1.1], white: [1.3, 0.8], red: [0.85, 1.0] };
const r4 = (v) => +v.toFixed(4);
const DT = 1 / 60;

function world() {
  const neon = [], base = [];
  for (const g of GROUPS) for (const v of VALS[g]) { neon.push({ name: 'neon_' + g, emissiveIntensity: v }); base.push(v); }
  const sky = { mat: { uniforms: { uShow: { value: 0 } } } };
  const env = { state: { nightF: 1 }, show: 0 };
  const h = { setShow() {} };
  return { neon, base, sky, env, opts: { megacity: { materials: neon }, sky, skyHolo: h, neonLife: h, showBeams: h, wetGround: h, env } };
}

const out = { stepSeconds: 0.25, programs: [], preWindow: [] };

for (let prog = 0; prog < 3; prog++) {
  const P = NIGHT_SHOW_PROGRAMS[prog];
  const w = world();
  const s = createNightShow(w.opts);
  s.trigger(prog);
  const samples = [];
  let f = 0;
  const mark = (tt) => {
    while (f < 1681 && f * DT < tt - 1e-9) {
      f++;
      s.update(DT, f * DT, w.env.state);
      if (Math.abs(f * DT - tt) < DT * 0.51) break;
    }
  };
  for (let k = 0; k <= 28 * 4; k++) {
    const tt = k * 0.25;
    mark(tt);
    const st = s.state;
    const gains = GROUPS.map((g, i) => r4(w.neon[i * 2].emissiveIntensity / w.base[i * 2] - 1));
    samples.push({ t: tt, active: st.active, phase: st.phase, level: r4(st.level), uShow: r4(w.sky.mat.uniforms.uShow.value), gains });
  }
  out.programs.push({ program: P.id, key: P.key, name: P.name, hitPeriod: P.hitPeriod, stageEdges: P.stages.map((x) => x.start), samples });
}

// pre window: 4.75 .. 8.0 s (pre 3.25 not yet; 0.25 step)
{
  const w = world();
  const s = createNightShow(w.opts);
  let f = 0;
  for (let k = 0; k <= 20; k++) {
    const t = 4.5 + k * 0.25;
    while (f < Math.round(t * 60)) { f++; s.update(DT, f * DT, w.env.state); }
    const st = s.state;
    out.preWindow.push({ t, active: st.active, program: st.program, pre: r4(st.pre), level: r4(st.level) });
  }
}

fs.writeFileSync(path.join(OUT, 'show_timeline.json'), JSON.stringify(out, null, 1));
console.log(JSON.stringify({
  ok: true, programs: out.programs.map((p) => ({ id: p.program, samples: p.samples.length,
    levelPeak: Math.max(...p.samples.map((x) => x.level)),
    lead0: p.samples[4] && p.samples[4].gains })),
  preWindow: out.preWindow.filter((x) => x.pre > 0).map((x) => `${x.t}:p${x.program}:pre${x.pre}`).slice(0, 4),
}, null, 1));
