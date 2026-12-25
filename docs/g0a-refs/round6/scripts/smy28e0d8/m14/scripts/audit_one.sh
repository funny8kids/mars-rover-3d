#!/bin/bash
# usage: audit_one.sh <name>   (audits out/<name>.glb and compares with baseline audit)
set -e
cd "$(dirname "$0")/../../../.."
M=.ultramath/smy28e0d8/m14
PYTHONHASHSEED=0 .scratch/blender/squashfs-root/AppRun --background --python $M/scripts/gdd_audit.py -- --glb $PWD/$M/out/$1.glb --out $M/tmp/audit_out_$1.json 2>&1 | grep -E "AUDITED|Error|Traceback" || true
python3 $M/scripts/compare_audit.py $1 $M/tmp/audit_out_$1.json
python3 docs/GDD-refs/m14/art_budget_check.py --repo . $M/out/$1.glb | grep -E "^$1 |SUMMARY"
