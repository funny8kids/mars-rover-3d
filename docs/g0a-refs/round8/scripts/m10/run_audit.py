#!/usr/bin/env python3
"""m10 (R8) one-command audit: node --check, selftest, numeric table, real-deps integration,
repo check-js, previews, hashes -> audits/run_audit_summary.json (exit 0 = all pass).

Usage: python3 .ultramath/smy2ic203/m10/scripts/run_audit.py
"""
import hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
NODE = os.path.join(REPO, '.scratch', 'node', 'bin', 'node')
AUD = os.path.join(OUT, 'audits')
PREV = os.path.join(OUT, 'previews')
os.makedirs(AUD, exist_ok=True); os.makedirs(PREV, exist_ok=True)
env = dict(os.environ, PYTHONHASHSEED='0')

def run(cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd or OUT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.returncode, p.stdout

def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 16), b''):
            h.update(b)
    return h.hexdigest()

steps = []
def step(name, cmd, out_file=None):
    rc, out = run(cmd)
    if out_file:
        open(os.path.join(AUD, out_file), 'w').write(out)
    steps.append({'name': name, 'cmd': cmd, 'exit': rc, 'tail': out.strip().splitlines()[-1] if out.strip() else ''})
    print(f'{"PASS" if rc == 0 else "FAIL"} {name}  ({out.strip().splitlines()[-1] if out.strip() else ""})')
    return rc == 0

ok = True
ok &= step('node --check out/environment.js', [NODE, '--check', os.path.join(OUT, 'out', 'environment.js')])
ok &= step('node --check out/selftest.mjs', [NODE, '--check', os.path.join(OUT, 'out', 'selftest.mjs')])
ok &= step('node --check scripts/numeric_table.mjs', [NODE, '--check', os.path.join(HERE, 'numeric_table.mjs')])
ok &= step('node --check scripts/integration_real_deps.mjs', [NODE, '--check', os.path.join(HERE, 'integration_real_deps.mjs')])
ok &= step('selftest (Node+three, 120 frames)', [NODE, os.path.join(OUT, 'out', 'selftest.mjs')], 'selftest_console.txt')
ok &= step('numeric table (29-point sweep + targets)', [NODE, os.path.join(HERE, 'numeric_table.mjs')], 'numeric_console.txt')
ok &= step('integration with real sky.js + storm.js', [NODE, os.path.join(HERE, 'integration_real_deps.mjs')], 'integration_console.txt')

# repo check-js on a staged copy (out/environment.js + src/utils/noise.js + package.json)
stage = os.path.join(HERE, '.stage')
os.makedirs(os.path.join(stage, 'src', 'world'), exist_ok=True)
os.makedirs(os.path.join(stage, 'src', 'utils'), exist_ok=True)
shutil.copyfile(os.path.join(OUT, 'out', 'environment.js'), os.path.join(stage, 'src', 'world', 'environment.js'))
shutil.copyfile(os.path.join(REPO, 'src', 'utils', 'noise.js'), os.path.join(stage, 'src', 'utils', 'noise.js'))
shutil.copyfile(os.path.join(REPO, 'package.json'), os.path.join(stage, 'package.json'))
ok &= step('repo tools/qa/check-js.mjs (staged)',
           [NODE, os.path.join(REPO, 'tools', 'qa', 'check-js.mjs'), '--root', stage, '--roots', 'src', '--json',
            '--out', os.path.join(AUD, 'check_js_environment.json')], 'check_js_console.txt')

# previews
p = subprocess.run(['python3', os.path.join(HERE, 'make_previews.py')], cwd=OUT, env=env, text=True,
                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
open(os.path.join(AUD, 'previews_console.txt'), 'w').write(p.stdout)
steps.append({'name': 'previews (matplotlib/Pillow)', 'exit': p.returncode, 'tail': p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ''})
print(('PASS' if p.returncode == 0 else 'FAIL') + ' previews  (' + (p.stdout.strip().splitlines()[-1] if p.stdout.strip() else '') + ')')
ok &= p.returncode == 0

# full src tree check-js with the new module dropped in (all 72 files, real import graph)
stage_full = os.path.join(HERE, '.stage_full')
if os.path.isdir(stage_full):
    shutil.rmtree(stage_full)
shutil.copytree(os.path.join(REPO, 'src'), os.path.join(stage_full, 'src'))
shutil.copyfile(os.path.join(REPO, 'package.json'), os.path.join(stage_full, 'package.json'))
shutil.copyfile(os.path.join(OUT, 'out', 'environment.js'), os.path.join(stage_full, 'src', 'world', 'environment.js'))
ok &= step('repo check-js full src tree (new environment.js swapped in)',
           [NODE, os.path.join(REPO, 'tools', 'qa', 'check-js.mjs'), '--root', stage_full, '--roots', 'src', '--json',
            '--out', os.path.join(AUD, 'check_js_full_src.json')], 'check_js_full_console.txt')

# unified diff vs shipped baseline for the coordinator's review (frozen R7 copy)
import difflib
base_file = os.path.join(HERE, 'baseline_r7_environment.js')
if not os.path.exists(base_file):
    base_file = os.path.join(REPO, 'src', 'world', 'environment.js')
a = open(base_file).read().splitlines(keepends=True)
b = open(os.path.join(OUT, 'out', 'environment.js')).read().splitlines(keepends=True)
diff = ''.join(difflib.unified_diff(a, b, fromfile='a/src/world/environment.js', tofile='b/src/world/environment.js'))
open(os.path.join(AUD, 'environment.diff'), 'w').write(diff)
steps.append({'name': 'unified diff vs shipped baseline', 'exit': 0, 'tail': f'{len(diff.splitlines())} lines'})
print(f'PASS diff  ({len(diff.splitlines())} lines -> audits/environment.diff)')

base_hash = sha(base_file) if os.path.exists(base_file) else '(none)'
hashes = {
    'out/environment.js': sha(os.path.join(OUT, 'out', 'environment.js')),
    'out/selftest.mjs': sha(os.path.join(OUT, 'out', 'selftest.mjs')),
    'scripts/baseline_r7_environment.js': base_hash,
    'audits/environment_numeric_table.json': sha(os.path.join(AUD, 'environment_numeric_table.json')),
    'audits/integration_real_deps.json': sha(os.path.join(AUD, 'integration_real_deps.json')),
}
for f in sorted(os.listdir(PREV)):
    if f.endswith('.png'):
        hashes['previews/' + f] = sha(os.path.join(PREV, f))

# confirm selftest JSON ok
try:
    st = json.load(open(os.path.join(AUD, 'selftest_console.txt')))
    ok &= bool(st.get('ok')) and st.get('failures') == []
except Exception as e:
    ok = False; st = {'error': str(e)}
summ = {
    'module': 'm10 environment.js R8 v2',
    'ok': bool(ok),
    'steps': steps,
    'selftest': {k: st.get(k) for k in ('ok', 'checks', 'baselineCompared', 'determinismSha256')},
    'hashes': hashes,
}
json.dump(summ, open(os.path.join(AUD, 'run_audit_summary.json'), 'w'), indent=2); open(os.path.join(AUD, 'run_audit_summary.json'), 'a').write('\n')
print('\nHASH out/environment.js', hashes['out/environment.js'])
print('M10_R8_AUDIT_PASS' if ok else 'M10_R8_AUDIT_FAIL')
sys.exit(0 if ok else 1)
