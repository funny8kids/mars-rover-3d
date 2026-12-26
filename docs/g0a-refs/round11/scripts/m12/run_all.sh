#!/usr/bin/env bash
# m12 (R11) -- reproducible pipeline for out/mega_festival_kit.glb
#   bash scripts/run_all.sh             # build x2 (sha equal) + budget/three_load/visual_audit + anchors
#                                       # + mounts probe + glb report + selftest
#   PREVIEWS=1 bash scripts/run_all.sh  # also re-render the 13 Cycles previews (~4 min, 4 CPU)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$HERE"
while [ ! -f "$REPO/docs/GDD-refs/m14/art_budget_check.py" ]; do
  REPO="$(cd "$REPO/.." && pwd)"
  [ "$REPO" = "/" ] && { echo "repo root not found"; exit 1; }
done
BL="$REPO/.scratch/blender/blender-5.2.6-x86_64.AppImage"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0
export TMPDIR="$OUT/tmp"
mkdir -p "$TMPDIR" "$OUT/audits" "$OUT/out" "$OUT/previews"
blender() { "$BL" --appimage-extract-and-run --background "$@"; }
cd "$REPO"

# 1) deterministic build x2
blender --python "$HERE/build_mega_festival_kit.py" > "$OUT/audits/build_log.txt" 2>&1
sha256sum "$OUT/out/mega_festival_kit.glb" | awk '{print $1}' > "$OUT/audits/sha256_run1.txt"
blender --python "$HERE/build_mega_festival_kit.py" > "$OUT/audits/build_log_run2.txt" 2>&1
sha256sum "$OUT/out/mega_festival_kit.glb" | awk '{print $1}' > "$OUT/audits/sha256_run2.txt"
cmp "$OUT/audits/sha256_run1.txt" "$OUT/audits/sha256_run2.txt"
grep -E "NODE|TOTAL_TRIS|EXPORTED" "$OUT/audits/build_log.txt"

# 2) official gates
python3 docs/GDD-refs/m14/art_budget_check.py --repo . "$OUT/out/mega_festival_kit.glb" | tee "$OUT/audits/budget_check.txt"
python3 "$HERE/art_budget_json.py" "$OUT/out/mega_festival_kit.glb" "$OUT/audits/art_budget.json"
"$NODE" .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs "$OUT/out/mega_festival_kit.glb" \
  > "$OUT/audits/three_load_mega_festival_kit.json"
cp "$OUT/audits/three_load_mega_festival_kit.json" "$OUT/audits/three_load.json"
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
  blender --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_festival_kit 2>&1 \
  | tee "$OUT/audits/visual_audit_log.txt" | grep AUDIT_DONE
cp "$OUT/audits/audit_mega_festival_kit.json" "$OUT/audits/visual_audit.json"

# 3) anchors + recommended mounts probe + inventory
python3 "$HERE/anchors.py"
"$NODE" "$HERE/mounts_probe.mjs"
python3 "$HERE/glb_report.py" "$OUT/out/mega_festival_kit.glb" "$OUT/audits/glb_report.json" > /dev/null

# 4) optional previews (Cycles CPU)
if [ "${PREVIEWS:-0}" = "1" ]; then
  RSB_PREVIEW_OUT="$OUT/previews" RSB_PREVIEW_SPP="${SPP:-20}" \
    blender --python "$HERE/preview_kit.py" -- "$OUT/out/mega_festival_kit.glb" > "$OUT/audits/preview_kit_log.txt" 2>&1
  python3 "$HERE/preview_stats.py" > "$OUT/audits/preview_stats_log.txt"
fi

# 5) self-test
"$NODE" "$OUT/out/selftest.mjs" > "$OUT/audits/selftest_out.json"
rm -rf "$TMPDIR"
echo "m12 run_all done"
