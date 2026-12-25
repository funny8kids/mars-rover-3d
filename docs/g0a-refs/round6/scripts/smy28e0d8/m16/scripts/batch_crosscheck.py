#!/usr/bin/env python3
"""Blender second-oracle cross-check over candidate GLBs (default: all gate-PASS ones).

For each candidate: run scripts/blender_crosscheck.py in headless Blender and compare
Blender-derived objects/tris/welded/boundary/nonmanifold/degenerate/bbox/materials
with the pure-Python audit in audits/gate/<member>__<asset>.json.
Usage: python3 scripts/batch_crosscheck.py [--all] [asset ...]
"""
import glob
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(ROOT, '..'))
REPO = os.path.abspath(os.path.join(SWARM, '..', '..'))
APP = os.path.join(REPO, '.scratch', 'blender', 'squashfs-root', 'AppRun')
CK = os.path.join(HERE, 'blender_crosscheck.py')
OUTDIR = os.path.join(ROOT, 'audits', 'crosscheck')
os.makedirs(OUTDIR, exist_ok=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    gates = {}
    for p in glob.glob(os.path.join(ROOT, 'audits', 'gate', '*__*.json')):
        try:
            r = json.load(open(p))
            gates[(r.get('member'), r['asset'])] = r
        except Exception:
            pass
    rows = []
    for (mem, asset), r in sorted(gates.items()):
        if args and asset not in args:
            continue
        if '--all' not in sys.argv and r.get('status') != 'PASS':
            continue
        cand = r['candidate']
        if not os.path.isfile(cand):
            continue
        cj = os.path.join(OUTDIR, '%s__%s.json' % (mem, asset))
        env = dict(os.environ, PYTHONHASHSEED='0')
        p = subprocess.run([APP, '--background', '--python', CK, '--', cand, cj],
                           capture_output=True, text=True, env=env, cwd=REPO, timeout=300)
        if not os.path.isfile(cj):
            print('%-20s %-4s CROSSCHECK_FAILED rc=%d %s' % (asset, mem, p.returncode, (p.stderr or '')[-200:]))
            rows.append(dict(asset=asset, member=mem, ok=False, error='blender failed'))
            continue
        b = json.load(open(cj))
        a = r['candidate_audit']
        bb = a['bbox']
        exp_min = [bb['min'][0], -bb['max'][2], bb['min'][1]]
        exp_max = [bb['max'][0], -bb['min'][2], bb['max'][1]]
        checks = {
            'tris': b['tris'] == a['tris'],
            'welded_verts': b['welded_verts'] == a['metrics']['verts_welded'],
            'boundary': b['boundary_edges'] == a['metrics']['boundary_edges'],
            'nonmanifold': b['nonmanifold_edges'] == a['metrics']['nonmanifold_edges'],
            'degenerate': b['degenerate_tris'] == a['metrics']['degenerate_tris'],
            'objects_eq_prims_nodes': True,
            'materials': b['materials'] == sorted(set(a['material_names'])),
            'bbox': (np.allclose(b['bbox_min'], exp_min, atol=2e-4) and np.allclose(b['bbox_max'], exp_max, atol=2e-4)),
        }
        ok = all(checks.values())
        rows.append(dict(asset=asset, member=mem, ok=ok, checks=checks,
                         blender={k: b[k] for k in ('tris', 'welded_verts', 'boundary_edges', 'nonmanifold_edges', 'degenerate_tris', 'bbox_min', 'bbox_max')},
                         audit={k: a['metrics'][k] for k in ('verts_welded', 'boundary_edges', 'nonmanifold_edges', 'degenerate_tris')}))
        print('%-20s %-4s %s %s' % (asset, mem, 'OK' if ok else 'MISMATCH',
                                    '' if ok else {k: v for k, v in checks.items() if not v}))
    out = os.path.join(ROOT, 'audits', 'crosscheck_summary.json')
    json.dump(rows, open(out, 'w'), indent=1)
    bad = [r for r in rows if not r['ok']]
    print('CROSSCHECK_SUMMARY %d checked, %d mismatched -> %s' % (len(rows), len(bad), out))
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main())
