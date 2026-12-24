#!/usr/bin/env python3
"""A6 before/after budget audit + 41-asset library projection.

Imports the m14 gate (art_budget_check.py, stdlib only) read-only so the verdict
reported here is the same function the repo gate runs. Writes audits/a6_before_after.json.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'docs', 'GDD-refs', 'm14'))
import art_budget_check as gate  # noqa: E402

NAMES = ['astronaut', 'sol_rover', 'starship_stack', 'drum_crate']

def verdict(name, path):
    s = gate.glb_stats(path)
    cls, b = gate.classify(name, gate.DEFAULT_BUDGETS)
    viol = []
    if s['tris'] > b['maxTris']: viol.append(f"tris {s['tris']}>{b['maxTris']}")
    if s['verts'] > b['maxVerts']: viol.append(f"verts {s['verts']}>{b['maxVerts']}")
    if s['kb'] > b['maxKB']: viol.append(f"kb {s['kb']:.0f}>{b['maxKB']}")
    if s['maxResPx'] > b['maxResPx']: viol.append(f"res {s['maxResPx']}>{b['maxResPx']}")
    if s['mats'] > b['maxMats']: viol.append(f"mats {s['mats']}>{b['maxMats']}")
    if s['imgMB'] > b['maxImgMB']: viol.append(f"tex {s['imgMB']:.1f}>{b['maxImgMB']}")
    return dict(cls=cls, limits=dict(maxTris=b['maxTris'], maxVerts=b['maxVerts'], maxKB=b['maxKB'],
                maxResPx=b['maxResPx'], maxMats=b['maxMats'], maxImgMB=b['maxImgMB']),
                tris=s['tris'], verts=s['verts'], kb=round(s['kb'], 2), imgMB=round(s['imgMB'], 3),
                maxResPx=s['maxResPx'], mats=s['mats'], matNames=s['matNames'],
                ok=not viol, violations=viol)

def main():
    out = {'repo': REPO, 'gate': 'docs/GDD-refs/m14/art_budget_check.py', 'assets': {}}
    for n in NAMES:
        b = verdict(n, os.path.join(REPO, 'public', 'assets', n + '.glb'))
        a = verdict(n, os.path.join(ROOT, 'out', n + '.glb'))
        def pct(x0, x1):
            return round((x1 - x0) / x0 * 100, 2) if x0 else None
        out['assets'][n] = {
            'before': b, 'after': a,
            'delta': {'tris_pct': pct(b['tris'], a['tris']), 'verts_pct': pct(b['verts'], a['verts']),
                      'kb_pct': pct(b['kb'], a['kb']), 'imgMB_pct': pct(b['imgMB'], a['imgMB']),
                      'tris_abs': a['tris'] - b['tris'], 'verts_abs': a['verts'] - b['verts']},
            'fixed': (not b['ok']) and a['ok'],
        }
    # full 41-asset library projection with the 4 replacements applied
    loaded_txt = os.path.join(REPO, 'docs', 'GDD-refs', 'm14', 'loaded_files.txt')
    files = []
    for rel in open(loaded_txt):
        rel = rel.strip()
        if rel:
            files.append(os.path.normpath(os.path.join(os.path.dirname(loaded_txt), rel)))
    files = sorted(files)
    before_fail = []; after_fail = []
    for f in files:
        n = os.path.splitext(os.path.basename(f))[0]
        vb = verdict(n, f)
        if not vb['ok']: before_fail.append(n)
        va = verdict(n, os.path.join(ROOT, 'out', n + '.glb')) if n in NAMES else vb
        if not va['ok']: after_fail.append(n)
    out['library'] = {'assets': len(files), 'fail_before': len(before_fail), 'fail_after_projected': len(after_fail),
                      'pass_before': len(files) - len(before_fail), 'pass_after_projected': len(files) - len(after_fail),
                      'fail_before_names': sorted(before_fail), 'fail_after_names': sorted(after_fail),
                      'fixed': sorted(set(before_fail) - set(after_fail)),
                      'note': 'projection assumes the 4 out/*.glb replace public/assets/<name>.glb; repo untouched'}
    out['all_4_fixed'] = all(v['fixed'] for v in out['assets'].values())
    json.dump(out, open(os.path.join(ROOT, 'audits', 'a6_before_after.json'), 'w'), indent=1)
    for n, v in out['assets'].items():
        print('%-15s %-10s tris %6d->%6d (%+.1f%%) verts %6d->%6d kb %7.0f->%6.0f tex %.2f->%.2f  %s -> %s' % (
            n, v['after']['cls'], v['before']['tris'], v['after']['tris'], v['delta']['tris_pct'],
            v['before']['verts'], v['after']['verts'], v['before']['kb'], v['after']['kb'],
            v['before']['imgMB'], v['after']['imgMB'],
            'FAIL' if not v['before']['ok'] else 'PASS', 'PASS' if v['after']['ok'] else 'FAIL'))
    lib = out['library']
    print('\nLIBRARY %d assets: pass %d fail %d -> pass %d fail %d (fixed %s)' % (
        lib['assets'], lib['pass_before'], lib['fail_before'], lib['pass_after_projected'],
        lib['fail_after_projected'], ','.join(lib['fixed'])))
    print('A6_ALL_FIXED', out['all_4_fixed'])
    return 0 if out['all_4_fixed'] else 1

if __name__ == '__main__':
    sys.exit(main())
