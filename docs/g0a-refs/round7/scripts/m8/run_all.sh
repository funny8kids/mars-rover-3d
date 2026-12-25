#!/usr/bin/env bash
# m8 mega_gate — full deterministic rebuild + gates + previews.
# Usage: bash .ultramath/smy2g33zh/m8/scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$HERE/../out"; OUT="$(cd "$OUT" && pwd)"
MEMBER="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$MEMBER/../../.." && pwd)"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
export PYTHONHASHSEED=0
python3 "$HERE/gen_windows_tex.py"
"$BL" --background --python "$HERE/build_mega_gate.py" 2>&1 | grep -E "NODE|BBOX|EXPORTED"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/mega_gate.glb"
"$REPO/.scratch/node/bin/node" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/mega_gate.glb" > /dev/null && echo "three_load_check ok:true"
RSB_REPO="$REPO" RSB_DATA_DIR="$MEMBER/audits" RSB_ASSET_DIR="$OUT" "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_gate 2>&1 | grep AUDIT_DONE
RSB_PREVIEW_OUT="$MEMBER/previews" "$BL" --background --python "$REPO/.scratch/blender/preview_cycles.py" -- mega_gate "$OUT/mega_gate.glb" threeq front back low34 2>&1 | grep -E "RENDERED|PREVIEW_DONE"
RSB_PREVIEW_OUT="$MEMBER/previews" "$BL" --background --python "$HERE/preview_extra.py" -- "$OUT/mega_gate.glb" hero_low ring_close pylon_close base_close 2>&1 | grep RENDERED
python3 "$HERE/selfcheck.py"
sha256sum "$OUT/mega_gate.glb"
