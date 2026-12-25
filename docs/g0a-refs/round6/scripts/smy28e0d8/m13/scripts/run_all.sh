#!/bin/bash
# WP-M11 (m13) one-shot reproduction: rebuild the three fixed GLBs from public/assets, then
# re-run budget / m16 gate / geometry audit / contact audit on them.
set -e
cd "$(dirname "$0")/.."
ROOT=$(cd ../../.. && pwd)
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
mkdir -p out audits
export PYTHONHASHSEED=0
$BL --background --python scripts/rework_watch_deck.py  -- "$ROOT/public/assets/watch_deck.glb"  "$(pwd)/out/watch_deck.glb"  2>&1 | grep -E "REWORK_EXPORTED|Error|Traceback" || true
$BL --background --python scripts/rework_teleport_pad.py -- "$ROOT/public/assets/teleport_pad.glb" "$(pwd)/out/teleport_pad.glb" 2>&1 | grep -E "REWORK_EXPORTED|Error|Traceback" || true
$BL --background --python scripts/rework_flag_mast.py   -- "$ROOT/public/assets/flag_mast.glb"   "$(pwd)/out/flag_mast.glb"   2>&1 | grep -E "REWORK_EXPORTED|Error|Traceback" || true
python3 "$ROOT/docs/GDD-refs/m14/art_budget_check.py" --repo "$ROOT" out/watch_deck.glb out/teleport_pad.glb out/flag_mast.glb
for n in watch_deck teleport_pad flag_mast; do
  python3 "$ROOT/tools/qa/glb_quality_gate.py" --json "$(pwd)/audits/gate_after_$n.json" out/$n.glb "$ROOT/public/assets/$n.glb" | grep -E "^\[FAIL|^RESULT"
  $BL --background --python scripts/audit_geo.py -- "$(pwd)/out/$n.glb" "$(pwd)/audits/after_$n.json" 2>&1 | grep -E "^AUDIT"
  $BL --background --python scripts/contact_audit.py -- "$(pwd)/out/$n.glb" "$(pwd)/audits/contact_after_$n.json" 2>&1 | grep -E "^CONTACT"
done
echo RUN_ALL_DONE
