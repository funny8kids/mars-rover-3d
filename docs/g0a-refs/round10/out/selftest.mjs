#!/usr/bin/env node
// selftest.mjs — m15 Round 10 self-test (node out/selftest.mjs -> exit 0, prints JSON).
// Validates the m15 deliverables themselves and the verify_round10.py gate against synthetic
// swarm fixtures: valid (must pass 21/21 -> exit 0), broken (targeted contract violations ->
// exit 1 with the expected FAIL checks), missing (empty swarm -> exit 1), plus determinism and
// the live swarm report shape.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync, spawnSync } from 'node:child_process';

const HERE = path.dirname(new URL(import.meta.url).pathname);
const MYDIR = path.dirname(HERE);
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const SWARM = path.dirname(MYDIR);
const NODE = fs.existsSync(path.join(REPO, '.scratch', 'node', 'bin', 'node'))
  ? path.join(REPO, '.scratch', 'node', 'bin', 'node') : process.execPath;
const PY = 'python3';
const TMP = path.join(HERE, '.selftest_tmp');
const checks = [];
let n = 0;
function ok(name, pass, detail) {
  checks.push({ name, pass: !!pass, detail: String(detail === undefined ? '' : detail).slice(0, 300) });
  n++;
}
function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, {
    cwd: opts.cwd || REPO,
    env: { ...process.env, PYTHONHASHSEED: '0' },
    encoding: 'utf8', timeout: opts.timeout || 300000,
  });
  return { rc: r.status, so: r.stdout || '', se: r.stderr || '' };
}
function sha(p) {
  return crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
}
const sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);

async function main() {
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(TMP, { recursive: true });

  // 1. deliverables exist
  const files = ['verify_round10.py', 'runtime_probe.mjs', 'env_probe.mjs', 'megacity_probe.mjs',
    'collect_perf_r10.py', 'atmos_scorecard_r10.py', 'selftest_fixture.py', 'selftest.mjs',
    'baseline_r9_contract.json', 'ATMOS-SCORECARD-R10.md', 'PERF-BUDGET-R10.md'];
  const missing = files.filter((f) => !fs.existsSync(path.join(HERE, f)) || fs.statSync(path.join(HERE, f)).size < 100);
  ok('deliverables-exist', missing.length === 0 && fs.existsSync(path.join(MYDIR, 'REPORT.md')),
     missing.length ? 'missing: ' + missing.join(',') : files.length + ' out/ files + REPORT.md');

  // 2. syntax
  const pyfiles = ['verify_round10.py', 'collect_perf_r10.py', 'atmos_scorecard_r10.py', 'selftest_fixture.py'];
  let pyok = true; let pydet = [];
  for (const f of pyfiles) {
    try { execFileSync(PY, ['-m', 'py_compile', path.join(HERE, f)], { stdio: 'pipe' }); }
    catch (e) { pyok = false; pydet.push(f + ': ' + String(e.stderr || e).slice(0, 120)); }
  }
  ok('py_compile', pyok, pyok ? pyfiles.length + ' python files compile' : pydet.join(' | '));
  const mjs = ['runtime_probe.mjs', 'env_probe.mjs', 'megacity_probe.mjs', 'selftest.mjs'];
  let mok = true; const mdet = [];
  for (const f of mjs) {
    const r = run(NODE, ['--check', path.join(HERE, f)]);
    if (r.rc !== 0) { mok = false; mdet.push(f + ': ' + (r.se || r.so).slice(0, 120)); }
  }
  ok('node-check', mok, mok ? mjs.length + ' mjs files parse' : mdet.join(' | '));

  // 3. baseline snapshot invariants
  const base = JSON.parse(fs.readFileSync(path.join(HERE, 'baseline_r9_contract.json'), 'utf8'));
  const baseOk = base.schema === 'rsb.round10_baseline_r9/v1'
    && String(base.gitHead || '').startsWith('faf9383')
    && Object.keys(base.files || {}).length === 10
    && (base.environment.dayt24 || []).length === 24
    && base.megacity.layoutHash === 'f886802a11e176c86b1bdb72dfdf746822d662594e0bda3d5e7feccd13523c82'
    && (base.sky.uniformKeys || []).length === 10
    && (base.environment.stateKeys || []).length === 15;
  ok('baseline-r9-snapshot', baseOk,
     'git=' + String(base.gitHead).slice(0, 8) + ' files=' + Object.keys(base.files || {}).length
     + ' dayt24=' + (base.environment.dayt24 || []).length + ' layout=' + String(base.megacity.layoutHash).slice(0, 8));

  // 4. valid fixture -> exit 0, 21/21
  let r = run(PY, [path.join(HERE, 'selftest_fixture.py'), path.join(TMP, 'valid'), 'valid'], { cwd: HERE });
  ok('fixture-build-valid', r.rc === 0, r.so.trim() || r.se.slice(0, 150));
  const vjson = path.join(TMP, 'valid.json');
  r = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', path.join(TMP, 'valid'), '--quiet', '--json', vjson]);
  let vj = null;
  try { vj = JSON.parse(fs.readFileSync(vjson, 'utf8')); } catch (e) { vj = null; }
  const vOk = r.rc === 0 && vj && vj.summary && vj.summary.ok === true && vj.summary.js_pass === 11
    && vj.summary.gates_pass === vj.summary.gates_total && vj.summary.glb_pass === 1 && vj.glb.pass_ === true;
  ok('fixture-valid-passes', vOk,
     'rc=' + r.rc + ' summary=' + JSON.stringify(vj && vj.summary) + (vOk ? '' : ' err=' + (r.se || r.so).slice(-200)));

  // 5. determinism: rerun valid -> byte-identical report
  const vjson2 = path.join(TMP, 'valid2.json');
  const r2 = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', path.join(TMP, 'valid'), '--quiet', '--json', vjson2]);
  const detOk = r2.rc === 0 && fs.existsSync(vjson) && fs.existsSync(vjson2) && sha(vjson) === sha(vjson2);
  ok('fixture-valid-deterministic', detOk, detOk ? 'sha256 ' + sha(vjson).slice(0, 16) + ' identical' : 'reports differ');

  // 6. broken fixture -> exit 1 with expected failures
  r = run(PY, [path.join(HERE, 'selftest_fixture.py'), path.join(TMP, 'broken'), 'broken'], { cwd: HERE });
  const bjson = path.join(TMP, 'broken.json');
  r = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', path.join(TMP, 'broken'), '--quiet', '--json', bjson]);
  let bj = null;
  try { bj = JSON.parse(fs.readFileSync(bjson, 'utf8')); } catch (e) { bj = null; }
  const jsBy = {}; for (const x of (bj ? bj.js : [])) jsBy[x.member] = x;
  const gl = {}; for (const g of ((bj && bj.gates) || [])) gl[g.check] = g.pass_;
  const bExpect = !!bj && r.rc === 1 && bj.summary.ok === false
    && bj.glb.pass_ === false && bj.glb.checks.nodes.pass_ === false && bj.glb.checks.brief.pass_ === false
    && jsBy.m1 && jsBy.m1.checks.env24.pass_ === false && jsBy.m1.checks.runtime_contract.pass_ === false
    && jsBy.m2 && jsBy.m2.checks.runtime_contract.pass_ === false
    && jsBy.m10 && jsBy.m10.checks.runtime_contract.pass_ === false && jsBy.m10.checks.probe_stats.pass_ === false
    && gl['m13 baseline previews (14 png+json 1280x720)'] === false
    && gl['m16 static_scan_r9 (404=0)'] === false;
  ok('fixture-broken-detected', bExpect,
     'rc=' + r.rc + ' summary=' + JSON.stringify(bj && bj.summary) + ' glbNodes=' + (bj && bj.glb.checks.nodes.pass_)
     + ' m1env24=' + (jsBy.m1 && jsBy.m1.checks.env24.pass_) + ' m2rt=' + (jsBy.m2 && jsBy.m2.checks.runtime_contract.pass_)
     + ' m10rt=' + (jsBy.m10 && jsBy.m10.checks.runtime_contract.pass_) + ' m13=' + gl['m13 baseline previews (14 png+json 1280x720)']
     + ' m16scan=' + gl['m16 static_scan_r9 (404=0)']);

  // 7. missing fixture -> exit 1, all zero
  r = run(PY, [path.join(HERE, 'selftest_fixture.py'), path.join(TMP, 'missing'), 'missing'], { cwd: HERE });
  const mjson = path.join(TMP, 'missing.json');
  r = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', path.join(TMP, 'missing'), '--quiet', '--json', mjson]);
  let mj = null;
  try { mj = JSON.parse(fs.readFileSync(mjson, 'utf8')); } catch (e) { mj = null; }
  const mOk = !!mj && r.rc === 1 && mj.summary.ok === false && mj.summary.glb_pass === 0
    && mj.summary.js_pass === 0 && mj.summary.js_total === 11 && mj.summary.gates_total >= 9;
  ok('fixture-missing-fails', mOk, 'rc=' + r.rc + ' summary=' + JSON.stringify(mj && mj.summary));

  // 8. live swarm run (exit may be 1 while peers are still delivering) — report shape only
  const realjson = path.join(TMP, 'real.json');
  r = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', SWARM, '--quiet', '--json', realjson]);
  let rj = null;
  try { rj = JSON.parse(fs.readFileSync(realjson, 'utf8')); } catch (e) { rj = null; }
  const liveOk = !!rj && rj.schema === 'rsb.round10_verify/v1' && Array.isArray(rj.js) && rj.js.length === 11
    && rj.glb && Array.isArray(rj.gates) && rj.gates.length >= 9 && (r.rc === 0 || r.rc === 1);
  ok('live-swarm-report-shape', liveOk,
     'rc=' + r.rc + ' summary=' + JSON.stringify(rj && rj.summary));

  // 9. docs headings
  const sc = fs.readFileSync(path.join(HERE, 'ATMOS-SCORECARD-R10.md'), 'utf8');
  const pf = fs.readFileSync(path.join(HERE, 'PERF-BUDGET-R10.md'), 'utf8');
  const docOk = sc.includes('R9 真机基线 vs R10 目标') && sc.includes('m12 — `mega_sky_crown.glb`')
    && sc.includes('PERF-BUDGET-R10.md') && pf.includes('mega_sky_crown') && pf.includes('megacity v5')
    && pf.includes('≤ 80') && pf.includes('≤ 590,000');
  ok('docs-content', docOk, 'scorecard ' + sc.length + ' chars, perf ' + pf.length + ' chars');

  // 10. --src mode smoke on the R9 tree: repo gates must run (files not integrated yet -> fail ok)
  const intjson = path.join(TMP, 'integrated.json');
  r = run(PY, [path.join(HERE, 'verify_round10.py'), '--repo', REPO, '--swarm', SWARM, '--src', 'public/assets',
    '--quiet', '--no-probe', '--json', intjson], { timeout: 600000 });
  let ij = null;
  try { ij = JSON.parse(fs.readFileSync(intjson, 'utf8')); } catch (e) { ij = null; }
  const gateMap = {}; for (const g of ((ij && ij.gates) || [])) gateMap[g.check] = g.pass_;
  // the 4 repo gates must be executed and their pass value must equal the direct exit status
  // (whether they pass depends on the current repo tree — e.g. build_fonts --check fails if the
  // integrator added CJK glyphs without re-forging the subset).
  const direct = [
    ['audit_double_sided --check', run(NODE, ['tools/audit_double_sided.mjs', '--check'])],
    ['check-js', run(NODE, ['tools/qa/check-js.mjs'])],
    ['check-imports', run(NODE, ['tools/qa/check-imports.mjs'])],
    ['fonts check', run(PY, ['tools/build_fonts.py', '--check'])],
  ];
  const intOk = !!ij && ij.integrated === true && (r.rc === 0 || r.rc === 1)
    && direct.every(([k, dr]) => gateMap[k] === (dr.rc === 0));
  ok('integrated-mode-repo-gates', intOk,
     'rc=' + r.rc + ' gates=' + direct.map(([k, dr]) => k + ':' + gateMap[k] + '(direct ' + dr.rc + ')').join(' '));

  fs.rmSync(TMP, { recursive: true, force: true });
  const passed = checks.filter((c) => c.pass).length;
  const failed = checks.filter((c) => !c.pass);
  const out = {
    selftest: 'm15-verify-round10', ok: failed.length === 0, checks: n, passed, failed: failed.map((c) => c.name),
    results: checks, live: rj ? rj.summary : null,
  };
  console.log(JSON.stringify(out));
  if (failed.length) for (const f of failed) console.error('FAIL', f.name, '-', f.detail);
  process.exit(failed.length ? 1 : 0);
}
main().catch((e) => { console.log(JSON.stringify({ ok: false, error: String(e && e.stack || e) })); process.exit(1); });
