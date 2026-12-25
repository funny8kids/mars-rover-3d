#!/usr/bin/env bash
# WP-M8 one-shot rebuild + audit + parity + budget + GLTFLoader smoke (cwd = repo root).
set -euo pipefail
cd "$(dirname "$0")/../../../.."
O=.ultramath/smy28e0d8/m10
BL=.scratch/blender/squashfs-root/AppRun
mkdir -p "$O/out" "$O/audits"
: > "$O/audits/budget_after.txt"
for a in barrier_kit beacon_kit drum_crate site_kit; do
  PYTHONHASHSEED=0 "$BL" --background --python "$O/scripts/fix_$a.py" -- "public/assets/$a.glb" "$O/out/$a.glb" 2>&1 | grep -E "EXPORTED|_FIX_DONE|Error"
  PYTHONHASHSEED=0 "$BL" --background --python "$O/scripts/audit_geo.py" -- "$O/out/$a.glb" "$O/audits/${a}_after.json" 2>&1 | grep AUDIT_DONE
  PYTHONHASHSEED=0 "$BL" --background --python "$O/scripts/diag_floating.py" -- "$O/out/$a.glb" "$O/audits/${a}_after_float.json" 2>&1 | grep FLOAT_DONE
  python3 "$O/scripts/glbinfo.py" diff "public/assets/$a.glb" "$O/out/$a.glb" > "$O/audits/parity_$a.txt"
  python3 docs/GDD-refs/m14/art_budget_check.py --repo . "$O/out/$a.glb" >> "$O/audits/budget_after.txt"
done
python3 "$O/scripts/collect_metrics.py" > /dev/null
.scratch/node/bin/node "$O/scripts/three_load_check.mjs" \
  barrier_kit public/assets/barrier_kit.glb "$O/out/barrier_kit.glb" \
  beacon_kit public/assets/beacon_kit.glb "$O/out/beacon_kit.glb" \
  drum_crate public/assets/drum_crate.glb "$O/out/drum_crate.glb" \
  site_kit public/assets/site_kit.glb "$O/out/site_kit.glb"
python3 docs/GDD/canon/verify_asset_code_contracts.py > "$O/audits/contracts_after.txt" 2>&1 || true
echo "RUN_ALL_OK"
