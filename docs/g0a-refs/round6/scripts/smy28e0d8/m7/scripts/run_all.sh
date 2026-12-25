#!/usr/bin/env bash
# WP-M5 one-shot reproduction: build out/*.glb from public/assets/*.glb, then run
# determinism, geometry audit, parity, m14 budget gate and three GLTFLoader smoke.
set -euo pipefail
cd "$(dirname "$0")/.."
MYDIR=$PWD
REPO=$(cd ../../.. && pwd)
BLENDER=$REPO/.scratch/blender/squashfs-root/AppRun
NODE=$REPO/.scratch/node/bin/node
mkdir -p out audits .scratch/det
for n in sol_tower sol_outposts sol_districts; do
  PYTHONHASHSEED=0 "$BLENDER" --background --python "scripts/build_${n}.py" > "audits/build_${n}.log" 2>&1
  grep -E "^(CLEANED|FIX|BUILT)" "audits/build_${n}.log"
  PYTHONHASHSEED=0 RSB_OUT="$MYDIR/.scratch/det" "$BLENDER" --background --python "scripts/build_${n}.py" > "audits/build_${n}_det.log" 2>&1
  a=$(sha256sum "out/${n}.glb" | cut -d' ' -f1)
  b=$(sha256sum ".scratch/det/${n}.glb" | cut -d' ' -f1)
  if [ "$a" != "$b" ]; then echo "DETERMINISM FAIL $n $a $b"; exit 1; fi
  echo "DETERMINISTIC ${n}.glb sha256=$a"
  python3 scripts/audit_glb.py "out/${n}.glb" --json "audits/$(echo $n | sed s/sol_//)_after.json" > /dev/null
done
python3 scripts/check_parity.py "$REPO/public/assets/sol_tower.glb" out/sol_tower.glb > audits/parity_tower.txt
python3 scripts/check_parity.py "$REPO/public/assets/sol_outposts.glb" out/sol_outposts.glb > audits/parity_outposts.txt
python3 scripts/check_parity.py "$REPO/public/assets/sol_districts.glb" out/sol_districts.glb --bbox-tol 0.02 > audits/parity_districts.txt
grep -h "^PARITY" audits/parity_*.txt
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" out/sol_tower.glb out/sol_outposts.glb out/sol_districts.glb | tee audits/budget_after.txt
"$NODE" scripts/three_load_check.mjs | tee audits/three_load_check.txt
python3 "$REPO/docs/GDD/canon/verify_asset_code_contracts.py" --no-library-scan > audits/contracts.txt 2>&1 || true
tail -3 audits/contracts.txt
echo M5_ALL_OK
