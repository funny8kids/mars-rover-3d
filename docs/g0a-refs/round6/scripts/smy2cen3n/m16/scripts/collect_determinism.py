#!/usr/bin/env python3
"""Parse audits/determinism_lines.txt (output of rerun_determinism.sh) into audits/determinism.json."""
import json
import os
HERE = os.path.dirname(os.path.abspath(__file__))
MY = os.path.abspath(os.path.join(HERE, '..'))
p = os.path.join(MY, 'audits', 'determinism_lines.txt')
det = {}
for ln in open(p):
    parts = ln.split()
    if len(parts) >= 4 and parts[2] in ('MATCH', 'DIFF', 'NO_OUTPUT'):
        m, a, st = parts[0], parts[1], parts[2]
        if st == 'MATCH':
            det[a] = dict(member=m, out_sha=parts[3], rerun_sha=parts[3], match=True)
        else:
            det[a] = dict(member=m, out_sha='', rerun_sha='', match=False, raw=ln.strip())
json.dump(det, open(os.path.join(MY, 'audits', 'determinism.json'), 'w'), indent=1)
print('determinism entries:', len(det), 'all match:', all(v['match'] for v in det.values()))
