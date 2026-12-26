#!/usr/bin/env node
// selftest.mjs — m15 Round 11 gate self-test (no Chrome, node exit 0).
// Builds three synthetic swarm fixtures (valid / missing / broken) with selftest_fixture.py,
// runs out/verify_round11.py against each, and asserts the gate's verdicts:
//   valid   -> exit 0, 11/11 JS + GLB + all gates PASS
//   valid x2-> byte-identical JSON report (determinism)
//   missing -> exit 1, everything fails
//   broken  -> exit 1, each targeted violation is caught by name
//   live    -> out/runtime_probe.mjs + env_probe.mjs still run on the R10 repo src
//              and verify_round11.py --src public/assets produces a schema-valid report
// Prints one JSON object on stdout; exits 0 iff every self-check passed.
import { execFileSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..', '..', '..');
const WORK = path.join(HERE, '.selftest');
const PY = process.env.PYTHON || 'python3';
const V = path.join(HERE, 'verify_round11.py');
const FIX = path.join(HERE, 'selftest_fixture.py');
const checks = [];
function chk(id, ok, detail) { checks.push({ id, ok: !!ok, detail: String(detail ?? '') }); }
const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');

function run(args, opts = {}) {
  try {
    const so = execFileSync(args[0], args.slice(1), { cwd: REPO, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: opts.timeout || 600000, maxBuffer: 64 * 1024 * 1024 });
    return { rc: 0, out: so };
  } catch (e) {
    return { rc: e.status ?? 127, out: String(e.stdout || '') + String(e.stderr || '') };
  }
}

const T0 = Date.now();
fs.rmSync(WORK, { recursive: true, force: true });
fs.mkdirSync(WORK, { recursive: true });

// 1. build fixtures ---------------------------------------------------------------------------
for (const kind of ['valid', 'missing', 'broken']) {
  const r = run([PY, FIX, path.join(WORK, kind), kind]);
  chk('fixture_' + kind, r.rc === 0, r.rc === 0 ? 'built' : r.out.slice(-200));
}
chk('deliverables_exist', [V, FIX, path.join(HERE, 'runtime_probe.mjs'), path.join(HERE, 'env_probe.mjs'),
  path.join(HERE, 'megacity_probe.mjs'), path.join(HERE, 'baseline_r10_contract.json')]
  .every((p) => fs.existsSync(p)), 'verify/probes/baseline present');

// 2. valid fixture -> must be a clean pass ----------------------------------------------------
const vj1 = path.join(WORK, 'valid_1.json');
const r1 = run([PY, V, '--swarm', path.join(WORK, 'valid'), '--json', vj1, '--quiet']);
let rep1 = null;
try { rep1 = JSON.parse(fs.readFileSync(vj1, 'utf8')); } catch (e) { /* missing */ }
chk('valid_exit0', r1.rc === 0, 'rc=' + r1.rc);
chk('valid_report', !!rep1 && rep1.summary && rep1.summary.ok === true, rep1 ? JSON.stringify(rep1.summary) : 'no report');
if (rep1) {
  const s = rep1.summary;
  chk('valid_all_js', s.js_pass === s.js_total && s.js_total === 11, `js ${s.js_pass}/${s.js_total}`);
  chk('valid_glb', s.glb_pass === 1, 'glb pass=' + s.glb_pass);
  chk('valid_gates', s.gates_pass === s.gates_total && s.gates_total >= 9, `gates ${s.gates_pass}/${s.gates_total}`);
  const fails = [];
  for (const r of rep1.js || []) for (const [k, c] of Object.entries(r.checks || {})) if (!c.pass_) fails.push(r.member + ':' + k);
  for (const [k, c] of Object.entries(rep1.glb?.checks || {})) if (!c.pass_) fails.push('glb:' + k);
  for (const g of rep1.gates || []) if (!g.pass_) fails.push('gate:' + g.check);
  chk('valid_no_failed_checks', fails.length === 0, fails.slice(0, 8).join(' | ') || 'none');
  // every JS module must have gone through the fireworks/night_show/megacity/budget checks
  const byMem = Object.fromEntries((rep1.js || []).map((r) => [r.member, r]));
  chk('valid_m4_fireworks_contract', byMem.m4?.checks?.runtime_contract?.pass_ === true, byMem.m4?.checks?.runtime_contract?.detail || '');
  chk('valid_m5_director', byMem.m5?.checks?.runtime_contract?.pass_ === true, byMem.m5?.checks?.runtime_contract?.detail || '');
  chk('valid_m2_budget', byMem.m2?.checks?.probe_budget?.pass_ === true, byMem.m2?.checks?.probe_budget?.detail || '');
  chk('valid_m1_env24', byMem.m1?.checks?.env24?.pass_ === true, byMem.m1?.checks?.env24?.detail || '');
}

// 3. determinism: second run byte-identical ---------------------------------------------------
const vj2 = path.join(WORK, 'valid_2.json');
const r2 = run([PY, V, '--swarm', path.join(WORK, 'valid'), '--json', vj2, '--quiet']);
chk('determinism_rc', r2.rc === 0, 'rc=' + r2.rc);
chk('determinism_bytes', fs.existsSync(vj1) && fs.existsSync(vj2) && sha(fs.readFileSync(vj1)) === sha(fs.readFileSync(vj2)),
  fs.existsSync(vj1) && fs.existsSync(vj2) ? sha(fs.readFileSync(vj1)).slice(0, 16) : 'missing');

// 4. missing fixture -> every check fails -----------------------------------------------------
const mj = path.join(WORK, 'missing.json');
const rm = run([PY, V, '--swarm', path.join(WORK, 'missing'), '--json', mj, '--quiet']);
let repm = null;
try { repm = JSON.parse(fs.readFileSync(mj, 'utf8')); } catch (e) { /* missing */ }
chk('missing_exit1', rm.rc === 1, 'rc=' + rm.rc);
chk('missing_all_fail', !!repm && repm.summary.ok === false && repm.summary.js_pass === 0 && repm.summary.glb_pass === 0,
  repm ? JSON.stringify(repm.summary) : 'no report');

// 5. broken fixture -> each targeted violation caught by name ---------------------------------
const bj = path.join(WORK, 'broken.json');
const rb = run([PY, V, '--swarm', path.join(WORK, 'broken'), '--json', bj, '--quiet']);
let repb = null;
try { repb = JSON.parse(fs.readFileSync(bj, 'utf8')); } catch (e) { /* missing */ }
chk('broken_exit1', rb.rc === 1, 'rc=' + rb.rc);
if (repb) {
  const byMem = Object.fromEntries((repb.js || []).map((r) => [r.member, r]));
  const gates = Object.fromEntries((repb.gates || []).map((g) => [g.check, g]));
  const glb = repb.glb?.checks || {};
  chk('broken_m1_tune', byMem.m1?.checks?.runtime_contract?.pass_ === false, 'm1 runtime_contract should fail');
  chk('broken_m4_dayhidden', byMem.m4?.checks?.runtime_contract?.pass_ === false, 'm4 day-hidden should fail');
  chk('broken_m5_timing', byMem.m5?.checks?.runtime_contract?.pass_ === false, 'm5 timing should fail');
  chk('broken_m7_gloww', byMem.m7?.checks?.runtime_contract?.pass_ === false, 'm7 uGlowW should fail');
  chk('broken_m9_tune', byMem.m9?.checks?.runtime_contract?.pass_ === false, 'm9 tune default should fail');
  chk('broken_glb_nodes', glb.nodes?.pass_ === false, glb.nodes?.detail || 'glb nodes should fail');
  chk('broken_glb_determinism', glb.determinism?.pass_ === false && glb.determinism?.detail?.includes('DIFFER'), glb.determinism?.detail || '');
  const g13 = Object.keys(gates).find((k) => k.startsWith('m13 baseline previews'));
  chk('broken_m13_preview', !!g13 && gates[g13].pass_ === false, g13 ? gates[g13].detail.slice(0, 120) : 'gate missing');
  const g16 = Object.keys(gates).find((k) => k.startsWith('m16 static_scan'));
  chk('broken_m16_404', !!g16 && gates[g16].pass_ === false, g16 ? gates[g16].detail.slice(0, 120) : 'gate missing');
  const okGates = (repb.gates || []).filter((g) => g.pass_ && !g.check.startsWith('m12 previews')).length;
  chk('broken_others_pass', okGates >= 6, okGates + ' other gates still pass');
}

// 6. live probes on the R10 repo src ----------------------------------------------------------
const envProbe = run(['node', path.join(HERE, 'env_probe.mjs'), path.join(REPO, 'src/world/environment.js'), path.join(REPO, 'src/world/sky.js')]);
let ep = null;
try { ep = JSON.parse(envProbe.out.trim().split('\n').pop()); } catch (e) { /* */ }
chk('live_env_probe', envProbe.rc === 0 && ep && ep.ok === true && ep.points.length === 24, ep ? `points=${ep.points.length} stateKeys=${ep.stateKeys.length}` : envProbe.out.slice(-160));

const lj = path.join(WORK, 'live_integrated.json');
const rl = run([PY, V, '--src', 'public/assets', '--json', lj, '--quiet', '--no-probe']);
let repl = null;
try { repl = JSON.parse(fs.readFileSync(lj, 'utf8')); } catch (e) { /* */ }
chk('live_integrated_runs', !!repl && repl.schema === 'rsb.round11_verify/v1' && repl.integrated === true,
  repl ? `exit=${rl.rc} summary=${JSON.stringify(repl.summary)}` : rl.out.slice(-200));

// 7. report -----------------------------------------------------------------------------------
fs.rmSync(WORK, { recursive: true, force: true });
const failed = checks.filter((c) => !c.ok);
const out = {
  selftest: 'm15 verify_round11',
  ok: failed.length === 0,
  checks: checks.length,
  pass: checks.length - failed.length,
  fail: failed.length,
  ms: Date.now() - T0,
  failures: failed.map((c) => ({ id: c.id, detail: c.detail.slice(0, 200) })),
  results: checks,
};
console.log(JSON.stringify(out));
process.exit(failed.length === 0 ? 0 : 1);
