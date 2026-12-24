#!/usr/bin/env python3
"""before/after budget audit for the KS-2 (A7).

Runs the repo's own docs/GDD-refs/m14/art_budget_check.py unmodified:
  * before: --all over public/assets (the 1.4.0 library as shipped; no sol_kestrel exists)
  * after : same budgets with `sol_kestrel` added to the vehicle class, over the vehicle-class
            GLBs plus our out/sol_kestrel.glb
Writes JSON + raw text logs under audit/.
"""
import importlib.util, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MEMBER = HERE.parent
REPO = MEMBER.parents[2]
M14 = REPO / 'docs' / 'GDD-refs' / 'm14'
ABC = M14 / 'art_budget_check.py'

spec = importlib.util.spec_from_file_location('abc', str(ABC))
abc = importlib.util.module_from_spec(spec); spec.loader.exec_module(abc)

budgets = json.loads(json.dumps(abc.DEFAULT_BUDGETS))
budgets['vehicle']['match'] = budgets['vehicle']['match'][:-2] + '|sol_kestrel)$'   # add KS-2 to vehicle class
(BEFORE_BUDGETS := HERE / 'budgets_3a_with_kestrel.json').write_text(json.dumps(budgets, indent=1))

# ---- before: whole library ----
r0 = subprocess.run([sys.executable, str(ABC), '--repo', str(REPO), '--all'], capture_output=True, text=True)
(HERE / 'before_art_budget_check_all.txt').write_text(r0.stdout + r0.stderr)
rows_before = {}
for line in r0.stdout.splitlines():
    if line and not line.startswith(('asset', 'SUMMARY')) and len(line.split()) > 6:
        parts = line.split()
        rows_before[parts[0]] = line
vehicle_names = ['sol_rover', 'sol_truck', 'crew_rover', 'roadster', 'drone', 'sol_kite']
before_vehicle = {n: rows_before[n] for n in vehicle_names if n in rows_before}

# ---- after: vehicle class + kestrel ----
glbs = [str(REPO / 'public' / 'assets' / (n + '.glb')) for n in vehicle_names]
glbs.append(str(MEMBER / 'out' / 'sol_kestrel.glb'))
r1 = subprocess.run([sys.executable, str(ABC), '--budgets', str(BEFORE_BUDGETS)] + glbs,
                    capture_output=True, text=True)
(HERE / 'after_vehicle_class.txt').write_text(r1.stdout + r1.stderr)
rows_after = {}
for line in r1.stdout.splitlines():
    if line and not line.startswith(('asset', 'SUMMARY')) and len(line.split()) > 6:
        rows_after[line.split()[0]] = line

def parse_row(line):
    p = line.split()
    return dict(name=p[0], cls=p[1], tris=int(p[2]), limit=int(p[3]), kb=float(p[4]), texMB=float(p[5]),
                res=int(p[6]), mats=int(p[7]), verdict=' '.join(p[8:]))

out = dict(
    generator='audit/make_before_after.py',
    note='art_budget_check.py (m14) run unmodified; vehicle class = maxTris 45000 / maxVerts 55000 / maxKB 4096 / maxResPx 1024 / maxMats 16 / maxImgMB 6',
    before={
        'repo_all_assets_summary': r0.stdout.strip().splitlines()[-1],
        'vehicle_class': {k: parse_row(v) for k, v in before_vehicle.items()},
        'kestrel_present': 'sol_kestrel' in rows_before,
    },
    after={
        'vehicle_class_plus_kestrel': {k: parse_row(v) for k, v in rows_after.items()},
        'kestrel_verdict': parse_row(rows_after['sol_kestrel'])['verdict'] if 'sol_kestrel' in rows_after else 'MISSING',
    },
    budgets_file=str(BEFORE_BUDGETS.name),
)
(HERE / 'before_after.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1)[:1800])
print('---- after_vehicle_class.txt ----')
print(r1.stdout)
