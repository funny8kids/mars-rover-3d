#!/usr/bin/env python3
"""WP-R16 · 全库 51 件终检回归 / 终版记分卡工具（只读验收，不改任何 GLB）。

Usage (repo root):
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py stage
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py audit [--only-changed]
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py budget
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py three
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py gate [--only-changed]
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py contracts
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py summary
  python3 .ultramath/smy2cen3n/m16/scripts/accept.py all     # stage..summary

Selection rule: for each of the 51 runtime assets, if the WP-assigned member's
.ultramath/smy2cen3n/<member>/out/<asset>.glb exists -> use it; else use the
input candidate (.scratch/latest/<asset>.glb, flag_cloth -> public/assets/flag_cloth.glb).
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MY = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(MY, '..'))
ROOT = os.path.abspath(os.path.join(SWARM, '..', '..'))
STAGE = os.path.join(MY, 'stage')
AUD_IN = os.path.join(MY, 'audits', 'input')
AUD_OUT = os.path.join(MY, 'audits', 'out')
AUD_GATE = os.path.join(MY, 'audits', 'gate')
AUD_BUD = os.path.join(MY, 'audits', 'budget')
AUD_THREE = os.path.join(MY, 'audits', 'three')
BLENDER = os.path.join(ROOT, '.scratch/blender/squashfs-root/AppRun')
NODE = os.path.join(ROOT, '.scratch/node/bin/node')
AUDIT_PY = os.path.join(ROOT, '.ultramath/smy28e0d8/m2/scripts/visual_audit.py')

# WP-R# -> responsible member and asset list (Round 6b assignment in problem statement)
WP = {
    'tank_farm': 'm1',
    'solar_array': 'm2',
    'sol_tower': 'm3',
    'sol_districts': 'm4',
    'launch_tower': 'm5',
    'high_bay': 'm6',
    'gate': 'm7', 'spaceport_gate': 'm7',
    'roadster': 'm8', 'rover': 'm8',
    'hub_plaza': 'm9',
    'greenhouse': 'm10', 'habitat_dome': 'm10',
    'gantry_service': 'm11',
    'olm': 'm12', 'reactor_tap': 'm12',
    'overhead_crane': 'm13', 'feeder_pillar': 'm13',
    'portable_generator': 'm14', 'cryo_tank': 'm14', 'pipe_kit': 'm14',
    'lander': 'm15',
}
MEMBERS = ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11', 'm12', 'm13', 'm14', 'm15']
M14_PREFAB_11 = ['cargo_pod', 'hub_ceiling', 'hub_console', 'hub_floor', 'hub_lounge', 'hub_portal',
                 'hub_shell_v1', 'hub_storage', 'hub_wayfind', 'hub_window', 'winch_module']

# WP targets from the problem statement (numeric where stated; else None = report only)
TARGETS = {
    'tank_farm': dict(inv=0, coplvis_max=1.0, floating=0, budget_max=25000, tris_expect=22940),
    'solar_array': dict(inv=0, coplvis_max=0.02, nm=0, bnd=0, deg=0, floating=0, budget_max=25000, tris_expect=8112),
    'sol_tower': dict(inv=0, coplvis_max=2.0, budget_max=45000, tris_expect=36812),
    'sol_districts': dict(coplvis_max=5.0, nm_max=120, budget_max=70000, tris_expect=68364),
    'launch_tower': dict(coplvis_max=10.0, inv=0, floating=0, nm=0, budget_max=25000, tris_expect=15776),
    'high_bay': dict(coplvis_max=2.0, nm=0, budget_max=25000, tris_expect=17808, zmax_max=33.77),
    'gate': dict(inv=0, budget_max=10512, tris_expect=10512),
    'spaceport_gate': dict(inv=0, budget_max=21572, tris_expect=21572),
    'roadster': dict(inv=0, coplvis_max=0.02, budget_max=10684, tris_expect=10684),
    'rover': dict(coplvis_max=0.2, budget_max=24676, tris_expect=24676),
    'hub_plaza': dict(coplvis_max=2.0, budget_max=8184, tris_expect=8184, zmin=0.0, zmax=0.20),
    'greenhouse': dict(budget_max=26612, tris_expect=26612),
    'habitat_dome': dict(budget_max=35376, tris_expect=35376),
    'gantry_service': dict(coplvis_max=2.0, nm_max=40, budget_max=33956, tris_expect=33956, zmax=12.57),
    'olm': dict(budget_max=25000, tris_expect=21616),
    'reactor_tap': dict(budget_max=45000, tris_expect=9980),
    'overhead_crane': dict(coplvis_max=1.0, budget_max=25000, tris_expect=22780),
    'feeder_pillar': dict(coplvis_max=0.2, budget_max=25000, tris_expect=3684),
    'portable_generator': dict(deg=0, budget_max=30000, tris_expect=26356),
    'cryo_tank': dict(budget_max=45000, tris_expect=37436),
    'pipe_kit': dict(budget_max=30000, tris_expect=12340),
    'lander': dict(nm=0, budget_max=25000, tris_expect=20292),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def assets():
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(ROOT, 'public/assets/*.glb')))


def input_path(a):
    p = os.path.join(ROOT, '.scratch/latest', a + '.glb')
    if os.path.exists(p):
        return p
    return os.path.join(ROOT, 'public/assets', a + '.glb')


def out_path(a):
    m = WP.get(a)
    if not m:
        return None
    return os.path.join(SWARM, m, 'out', a + '.glb')


def chosen(a):
    op = out_path(a)
    if op and os.path.isfile(op):
        return op, 'out'
    return input_path(a), 'input'


def selection():
    sel = {}
    for a in assets():
        ip, op = input_path(a), out_path(a)
        cp, src = chosen(a)
        rec = dict(asset=a, member=WP.get(a), input=ip, out=op, chosen=cp, source=src,
                   sha_input=sha256(ip), sha_chosen=sha256(cp))
        rec['changed'] = rec['sha_chosen'] != rec['sha_input']
        sel[a] = rec
    return sel


def _link(src, dst):
    if os.path.lexists(dst):
        os.unlink(dst)
    os.symlink(os.path.abspath(src), dst)


def _mirror_dir(src_dir, dst_dir):
    """Real directory dst_dir with symlinked files, recursing into subdirs."""
    os.makedirs(dst_dir, exist_ok=True)
    for name in sorted(os.listdir(src_dir)):
        s, d = os.path.join(src_dir, name), os.path.join(dst_dir, name)
        if os.path.isdir(s):
            _mirror_dir(s, d)
        else:
            _link(s, d)


def cmd_stage(args):
    sel = selection()
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(os.path.join(STAGE, 'public', 'assets'))
    pub = os.path.join(ROOT, 'public', 'assets')
    stage_assets = os.path.join(STAGE, 'public', 'assets')
    for name in sorted(os.listdir(pub)):
        s, d = os.path.join(pub, name), os.path.join(stage_assets, name)
        if os.path.isdir(s):
            _mirror_dir(s, d)
        elif name.endswith('.glb') and name[:-4] in sel:
            _link(sel[name[:-4]]['chosen'], d)
        else:
            _link(s, d)
    for top in ['src', 'docs', 'vendor', 'tools', 'node_modules', 'package.json', 'README.md']:
        s = os.path.join(ROOT, top)
        if os.path.exists(s):
            _link(s, os.path.join(STAGE, top))
    json.dump(sel, open(os.path.join(MY, 'audits', 'selection.json'), 'w'), indent=1)
    n_out = sum(1 for r in sel.values() if r['source'] == 'out')
    print(f'STAGE built: {len(sel)} assets, {n_out} from member out, {len(sel)-n_out} from input')
    for a in sorted(sel):
        r = sel[a]
        if r['source'] == 'out':
            print(f"  OUT  {a:20s} <- {r['member']}/out  sha {r['sha_chosen'][:10]} (input {r['sha_input'][:10]}) changed={r['changed']}")


def _audit_cmd(asset_dir, data_dir, names):
    env = dict(os.environ, RSB_REPO=ROOT, RSB_ASSET_DIR=asset_dir, RSB_DATA_DIR=data_dir,
               PYTHONHASHSEED='0')
    os.makedirs(data_dir, exist_ok=True)
    log = os.path.join(data_dir, '_audit.log')
    with open(log, 'w') as lf:
        procs = []
        pending = list(names)
        # 4 parallel workers manually so we can report per-asset failure cleanly
        workers = []
        it = iter(pending)
        while len(workers) < 4:
            try:
                a = next(it)
            except StopIteration:
                break
            p = subprocess.Popen([BLENDER, '--background', '--python', AUDIT_PY, '--', a],
                                 cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT)
            workers.append((a, p))
        while workers:
            for i, (a, p) in enumerate(list(workers)):
                rc = p.poll()
                if rc is None:
                    continue
                workers.pop(i)
                if rc != 0:
                    print('AUDIT_FAIL', a, rc)
                try:
                    b = next(it)
                    p2 = subprocess.Popen([BLENDER, '--background', '--python', AUDIT_PY, '--', b],
                                          cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT)
                    workers.append((b, p2))
                except StopIteration:
                    pass
                break
            else:
                time.sleep(0.2)
    done = sum(1 for n in names if os.path.isfile(os.path.join(data_dir, 'audit_%s.json' % n)))
    print(f'AUDIT {data_dir}: {done}/{len(names)} jsons')


def cmd_audit(args):
    sel = selection()
    os.makedirs(AUD_OUT, exist_ok=True)
    state_p = os.path.join(AUD_OUT, '_state.json')
    state = json.load(open(state_p)) if os.path.isfile(state_p) else {}
    names = []
    for a in sorted(sel):
        r = sel[a]
        if not args.only_changed:
            names.append(a)
            continue
        if not r['changed']:
            continue
        if state.get(a) != r['sha_chosen']:
            names.append(a)
    if not names:
        print('AUDIT: no changed asset needs re-audit')
    else:
        _audit_cmd(os.path.join(STAGE, 'public', 'assets'), AUD_OUT, names)
        for a in names:
            if sel[a]['changed'] and os.path.isfile(os.path.join(AUD_OUT, 'audit_%s.json' % a)):
                state[a] = sel[a]['sha_chosen']
        json.dump(state, open(state_p, 'w'), indent=1)


def cmd_budget(args):
    os.makedirs(AUD_BUD, exist_ok=True)
    out = os.path.join(AUD_BUD, 'stage_all.txt')
    with open(out, 'w') as f:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'docs/GDD-refs/m14/art_budget_check.py'),
                            '--repo', STAGE, '--all'], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    print('BUDGET exit', r.returncode, '->', out)
    txt = open(out).read().strip().splitlines()
    print('\n'.join(txt[-2:]))
    for ln in txt:
        if 'FAIL' in ln and not ln.startswith('SUMMARY'):
            print('  ', ln)


def cmd_three(args):
    os.makedirs(AUD_THREE, exist_ok=True)
    sel = selection()
    files = [sel[a]['chosen'] for a in sorted(sel)]
    r = subprocess.run([NODE, os.path.join(HERE, 'three_load_check.mjs')] + files,
                       cwd=ROOT, capture_output=True, text=True)
    out = os.path.join(AUD_THREE, 'three_all.json')
    open(out, 'w').write(r.stdout)
    try:
        j = json.loads(r.stdout)
        bad = [os.path.basename(f) for f, v in j['files'].items() if not v.get('ok')]
        print(f"THREE rev={j.get('three')} files={len(j['files'])} overall_ok={j['ok']} bad={bad}")
    except Exception as e:
        print('THREE parse fail', e, r.stderr[:500])


def cmd_gate(args):
    os.makedirs(AUD_GATE, exist_ok=True)
    sel = selection()
    names = sorted(sel) if args.all_gate else [a for a in sorted(sel) if sel[a]['changed']]
    if not names:
        print('GATE: nothing changed yet')
        return
    for a in names:
        r = sel[a]
        jp = os.path.join(AUD_GATE, a + '.json')
        # skip if cached gate result is for the exact current candidate sha
        if os.path.isfile(jp):
            try:
                old = json.load(open(jp))
                if old.get('candidate_audit', {}).get('sha256') == r['sha_chosen']:
                    print(f"GATE {a:20s} {old['status']:6s} failed={old['failed']} waived={old['waived_failed']} (cached)")
                    continue
            except Exception:
                pass
        cmd = [sys.executable, os.path.join(ROOT, 'tools/qa/glb_quality_gate.py'),
               r['chosen'], r['input'], '--repo', ROOT, '--no-node', '--json', jp]
        rr = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        try:
            j = json.load(open(jp))
            print(f"GATE {a:20s} {j['status']:6s} failed={j['failed']} waived={j['waived_failed']}")
        except Exception as e:
            print(f'GATE {a} ERROR rc={rr.returncode} {rr.stdout[-300:]} {rr.stderr[-300:]}')


def cmd_contracts(args):
    out = os.path.join(MY, 'audits', 'contracts_stage.txt')
    with open(out, 'w') as f:
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'docs/GDD/canon/verify_asset_code_contracts.py'),
                            '--repo', STAGE], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    txt = open(out).read().strip().splitlines()
    tail = [l for l in txt if l.startswith('SUMMARY') or l.startswith('VERDICT') or '[FAIL' in l]
    print('CONTRACTS exit', r.returncode, '->', out)
    print('\n'.join(tail[:20]))


# ----------------------------------------------------------------------------
def load_audit(kind, a):
    p = os.path.join(AUD_IN if kind == 'input' else AUD_OUT, 'audit_%s.json' % a)
    if not os.path.isfile(p):
        return None
    return json.load(open(p))


def metrics(j):
    if not j:
        return None
    t = j['totals']
    return dict(
        tris=t['tris'], objs=t['n_objects'], inv=t['inverted_closed_shells'], inc=t['inconsistent_edges'],
        flo=j['n_floating'], deg=t['degenerate_faces'], nm=t['nonmanifold_edges'], bnd=t['boundary_edges'],
        coplvis=j['coplanar_visible_area'], cpair=j['n_coplanar_visible_pairs'],
        copltot=j['coplanar_area_total'], cpairtot=j['n_coplanar_pairs'], dupg=j['duplicate_face_groups'],
        zmin=j['ground']['zmin'], zmax=j['ground']['zmax'],
        bbox_min=j['bbox_min'], bbox_max=j['bbox_max'], nmat=j['n_materials'], nimg=j['n_images'],
    )


def budget_map():
    p = os.path.join(AUD_BUD, 'stage_all.txt')
    res = {}
    if os.path.isfile(p):
        for ln in open(p):
            parts = ln.split()
            if len(parts) >= 9 and (parts[-1] == 'PASS' or parts[-1].startswith('FAIL')):
                res[parts[0]] = dict(cls=parts[1], tris=int(parts[2]), lim=int(parts[3]),
                                     kb=int(parts[4]), texMB=float(parts[5]), res=int(parts[6]),
                                     mats=int(parts[7]), verdict='FAIL' if 'FAIL' in ln else 'PASS',
                                     line=ln.strip())
    return res


def three_map():
    p = os.path.join(AUD_THREE, 'three_all.json')
    res = {}
    if os.path.isfile(p):
        j = json.load(open(p))
        for f, v in j['files'].items():
            res[os.path.splitext(os.path.basename(f))[0]] = v
    return res


def gate_map():
    res = {}
    for p in glob.glob(os.path.join(AUD_GATE, '*.json')):
        a = os.path.splitext(os.path.basename(p))[0]
        if a.startswith('_'):
            continue
        try:
            res[a] = json.load(open(p))
        except Exception:
            pass
    return res


def target_check(a, m, tgt):
    """Return list of (label, expected, actual, ok) for numeric WP targets."""
    out = []
    if m is None:
        return out
    if tgt.get('inv') is not None:
        out.append(('inv', tgt['inv'], m['inv'], m['inv'] == tgt['inv']))
    if tgt.get('nm') is not None:
        out.append(('nm', tgt['nm'], m['nm'], m['nm'] == tgt['nm']))
    if tgt.get('nm_max') is not None:
        out.append(('nm<=', tgt['nm_max'], m['nm'], m['nm'] <= tgt['nm_max']))
    if tgt.get('bnd') is not None:
        out.append(('bnd', tgt['bnd'], m['bnd'], m['bnd'] == tgt['bnd']))
    if tgt.get('deg') is not None:
        out.append(('deg', tgt['deg'], m['deg'], m['deg'] == tgt['deg']))
    if tgt.get('floating') is not None:
        out.append(('float', tgt['floating'], m['flo'], m['flo'] == tgt['floating']))
    if tgt.get('coplvis_max') is not None:
        out.append(('copl<=', tgt['coplvis_max'], m['coplvis'], m['coplvis'] <= tgt['coplvis_max']))
    if tgt.get('zmin') is not None:
        out.append(('zmin', tgt['zmin'], m['zmin'], abs(m['zmin'] - tgt['zmin']) <= 1e-3))
    if tgt.get('zmax') is not None:
        out.append(('zmax', tgt['zmax'], m['zmax'], abs(m['zmax'] - tgt['zmax']) <= 1e-2))
    if tgt.get('zmax_max') is not None:
        out.append(('zmax<=', tgt['zmax_max'], m['zmax'], m['zmax'] <= tgt['zmax_max'] + 1e-3))
    return out


def cmd_summary(args):
    sel = selection()
    bud = budget_map()
    three = three_map()
    gates = gate_map()
    rows = []
    totals = dict(inp={}, out={})
    keys = ['tris', 'inv', 'inc', 'flo', 'deg', 'nm', 'bnd', 'coplvis', 'dupg']
    for k in keys:
        totals['inp'][k] = 0.0
        totals['out'][k] = 0.0
    for a in sorted(sel):
        r = sel[a]
        mi = metrics(load_audit('input', a))
        mo = metrics(load_audit('out', a)) if r['changed'] else mi
        if mi:
            for k in keys:
                totals['inp'][k] += mi[k]
        if mo:
            for k in keys:
                totals['out'][k] += mo[k]
        row = dict(asset=a, member=WP.get(a), source=r['source'], changed=r['changed'],
                   sha_input=r['sha_input'], sha_chosen=r['sha_chosen'],
                   input=mi, out=mo,
                   budget=bud.get(a), three=three.get(a),
                   gate=({k: gates[a].get(k) for k in ('status', 'failed', 'waived_failed')} if a in gates else None),
                   targets=[list(x) for x in target_check(a, mo, TARGETS.get(a, {}))] if mo else [])
        rows.append(row)
    out = dict(generated=time.strftime('%Y-%m-%d %H:%M:%S'), n_assets=len(rows),
               totals=totals, rows=rows)
    json.dump(out, open(os.path.join(MY, 'audits', 'summary.json'), 'w'), indent=1)

    # markdown table
    L = []
    L.append('| asset | WP/member | src | tris in→out | inv | coplvis m² in→out | float | deg | nm | bnd | budget | gate | 3load | targets |')
    L.append('|---|---|---|---:|---|---:|---|---|---|---|---|---|---|---|')
    for row in rows:
        a = row['asset']
        mi, mo = row['input'], row['out']
        if not mi or not mo:
            L.append(f'| {a} | {row["member"] or "-"} | {row["source"]} | MISSING AUDIT | | | | | | | | | | |')
            continue
        inv = f"{mi['inv']}→{mo['inv']}" if row['changed'] else str(mo['inv'])
        cp = f"{mi['coplvis']:.2f}→{mo['coplvis']:.2f}" if row['changed'] else f"{mo['coplvis']:.2f}"
        flo = f"{mi['flo']}→{mo['flo']}" if row['changed'] else str(mo['flo'])
        deg = f"{mi['deg']}→{mo['deg']}" if row['changed'] else str(mo['deg'])
        nm = f"{mi['nm']}→{mo['nm']}" if row['changed'] else str(mo['nm'])
        bnd = f"{mi['bnd']}→{mo['bnd']}" if row['changed'] else str(mo['bnd'])
        tr = f"{mi['tris']}→{mo['tris']}" if row['changed'] else str(mo['tris'])
        b = row['budget']['verdict'] if row['budget'] else '-'
        g = row['gate']['status'] if row['gate'] else ('=' if not row['changed'] else '?')
        if row['gate'] and row['gate']['failed']:
            g += ':' + ','.join(row['gate']['failed'])
        t3 = ('PASS' if row['three'].get('ok') else 'FAIL') if row['three'] else '-'
        tg = ' '.join(('%s %s%s' % (x[0], x[2], '' if x[3] else '(✗ want %s)' % x[1])) for x in row['targets'])
        L.append(f"| {a} | {row['member'] or '-'} | {row['source']} | {tr} | {inv} | {cp} | {flo} | {deg} | {nm} | {bnd} | {b} | {g} | {t3} | {tg} |")
    L.append('')
    L.append('TOTALS input: ' + json.dumps(totals['inp']))
    L.append('TOTALS out:   ' + json.dumps(totals['out']))
    open(os.path.join(MY, 'audits', 'TABLE.md'), 'w').write('\n'.join(L) + '\n')
    print('\n'.join(L[:1] + L[-2:]))
    print('wrote audits/summary.json + audits/TABLE.md')


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('stage'); p.set_defaults(fn=cmd_stage)
    p = sub.add_parser('audit'); p.add_argument('--only-changed', action='store_true'); p.set_defaults(fn=cmd_audit)
    p = sub.add_parser('budget'); p.set_defaults(fn=cmd_budget)
    p = sub.add_parser('three'); p.set_defaults(fn=cmd_three)
    p = sub.add_parser('gate'); p.add_argument('--all-gate', action='store_true'); p.set_defaults(fn=cmd_gate)
    p = sub.add_parser('contracts'); p.set_defaults(fn=cmd_contracts)
    p = sub.add_parser('summary'); p.set_defaults(fn=cmd_summary)
    p = sub.add_parser('all'); p.set_defaults(fn=None)
    a = ap.parse_args()
    if a.cmd == 'all':
        cmd_stage(a); cmd_audit(argparse.Namespace(only_changed=True)); cmd_budget(a)
        cmd_three(a); cmd_gate(argparse.Namespace(all_gate=False)); cmd_contracts(a); cmd_summary(a)
    else:
        a.fn(a)


if __name__ == '__main__':
    main()
