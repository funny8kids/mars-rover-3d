#!/usr/bin/env python3
"""Evidence completeness check for a repair member's candidate GLB.

For <member>/out/<asset>.glb: does the member directory contain
  - a reproducible script (Blender .py or .sh wrapper) mentioning the asset
  - >= 1 preview image per asset (prefer before/after) in previews/
  - REPORT.md mentioning the asset
Returns dict; informational only (the quality gate judges the GLB itself).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(ROOT, '..'))


def evidence_for(member, asset):
    mdir = os.path.join(SWARM, member)
    out = dict(member=member, asset=asset, scripts=[], blender_scripts=[], previews=[], report=False,
               report_mentions=False, report_bytes=0)
    if not os.path.isdir(mdir):
        return out
    for pat in ('**/*.py', '**/*.sh'):
        for p in glob.glob(os.path.join(mdir, pat), recursive=True):
            if os.sep + 'out' + os.sep in p or os.sep + 'previews' + os.sep in p:
                continue
            try:
                txt = open(p, errors='ignore').read()
            except Exception:
                continue
            if asset in os.path.basename(p) or ('"%s"' % asset in txt or "'%s'" % asset in txt or asset in txt):
                if asset in txt or asset in os.path.basename(p):
                    out['scripts'].append(os.path.relpath(p, SWARM))
                    if 'bpy' in txt or 'AppRun' in txt or 'blender' in txt.lower():
                        out['blender_scripts'].append(os.path.relpath(p, SWARM))
    for p in glob.glob(os.path.join(mdir, '**', '*'), recursive=True):
        if not os.path.isfile(p):
            continue
        low = os.path.basename(p).lower()
        if low.endswith(('.png', '.jpg', '.jpeg')) and asset.lower() in low:
            out['previews'].append(os.path.relpath(p, SWARM))
    rp = os.path.join(mdir, 'REPORT.md')
    if os.path.isfile(rp):
        out['report'] = True
        try:
            t = open(rp, errors='ignore').read()
            out['report_mentions'] = asset in t
            out['report_bytes'] = len(t)
        except Exception:
            pass
    out['score'] = ('S' if out['blender_scripts'] or out['scripts'] else '-') + \
                   ('P%d' % len(out['previews']) if out['previews'] else 'P0') + \
                   ('R' if out['report_mentions'] else '-')
    return out


if __name__ == '__main__':
    m, a = sys.argv[1], sys.argv[2]
    print(json.dumps(evidence_for(m, a), indent=1))
