#!/usr/bin/env bash
# m12 -- reproducible pipeline for mega_show_arrays.glb  (PREVIEWS=1 to re-render all 16 previews)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../../.." && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0
cd "$REPO"
"$BL" --background --python "$HERE/build_mega_show_arrays.py" > "$OUT/audits/build_log.txt" 2>&1
sha256sum "$OUT/out/mega_show_arrays.glb" | tee "$OUT/audits/sha256.txt"
python3 docs/GDD-refs/m14/art_budget_check.py --repo . "$OUT/out/mega_show_arrays.glb" | tee "$OUT/audits/budget_check.txt"
"$NODE" .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs "$OUT/out/mega_show_arrays.glb" | tee "$OUT/audits/three_load_mega_show_arrays.json"; echo
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" "$BL" --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_show_arrays 2>&1 | tee "$OUT/audits/visual_audit_log.txt" | grep AUDIT_DONE
python3 "$HERE/glb_report.py" "$OUT/out/mega_show_arrays.glb" "$OUT/audits/glb_report.json" > /dev/null
python3 "$HERE/anchors.py" > /dev/null
if [ "${PREVIEWS:-0}" = "1" ]; then
  RSB_PREVIEW_OUT="$OUT/previews" "$BL" --background --python .scratch/blender/preview_cycles.py -- mega_show_arrays "$OUT/out/mega_show_arrays.glb" threeq front > "$OUT/audits/preview_std_log.txt" 2>&1
  RSB_PREVIEW_OUT="$OUT/previews" "$BL" --background --python "$HERE/preview_kit.py" -- "$OUT/out/mega_show_arrays.glb" > "$OUT/audits/preview_kit_log.txt" 2>&1
fi
echo "m12 run_all done"
