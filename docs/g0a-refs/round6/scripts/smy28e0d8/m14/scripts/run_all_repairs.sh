#!/bin/bash
# m14 / WP-M12: rebuild every repaired GDD-assets GLB from the source GLBs.
# Usage: scripts/run_all_repairs.sh [out_dir]   (default: <m14>/out)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
M="$(cd "$HERE/.." && pwd)"
ROOT="$(cd "$M/../../.." && pwd)"
OUT="${1:-$M/out}"
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
mkdir -p "$OUT"
run() { PYTHONHASHSEED=0 "$BL" --background --python "$HERE/$1" -- "$2" "$OUT/$3" 2>&1 | grep -E "FIX_DONE|Error|Traceback" || true; }
run fix_hub_floor.py      "$ROOT/docs/GDD-assets/hub/hub_floor.glb"      hub_floor.glb
run fix_hub_ceiling.py    "$ROOT/docs/GDD-assets/hub/hub_ceiling.glb"    hub_ceiling.glb
run fix_hub_portal.py     "$ROOT/docs/GDD-assets/hub/hub_portal.glb"     hub_portal.glb
run fix_hub_window.py     "$ROOT/docs/GDD-assets/hub/hub_window.glb"     hub_window.glb
run fix_hub_wayfind.py    "$ROOT/docs/GDD-assets/hub/hub_wayfind.glb"    hub_wayfind.glb
run fix_hub_console.py    "$ROOT/docs/GDD-assets/hub/hub_console.glb"    hub_console.glb
run fix_hub_lounge.py     "$ROOT/docs/GDD-assets/hub/hub_lounge.glb"     hub_lounge.glb
run fix_hub_storage.py    "$ROOT/docs/GDD-assets/hub/hub_storage.glb"    hub_storage.glb
run fix_cargo_pod.py      "$ROOT/docs/GDD-assets/modules/cargo_pod.glb"  cargo_pod.glb
run fix_winch_module.py   "$ROOT/docs/GDD-assets/modules/winch_module.glb" winch_module.glb
PYTHONHASHSEED=0 "$BL" --background --python "$HERE/fix_hub_shell_v1.py" -- "$ROOT/docs/GDD-assets/hub" "$OUT/hub_shell_v1.glb" 2>&1 | grep -E "FIX_DONE|Error|Traceback" || true
echo "RUN_ALL_DONE $OUT"
