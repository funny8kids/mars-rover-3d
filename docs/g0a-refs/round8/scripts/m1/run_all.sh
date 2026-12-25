#!/usr/bin/env bash
# One-shot deterministic rebuild + checks for m1 mega_rimwall.glb (R8).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
BLENDER="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0
cd "$OUT"

# 1. texture + geometry dry run + GLB build (run twice for determinism check)
python3 scripts/make_window_tex.py
python3 scripts/rimwall_geo.py > audits/dryrun.log
"$BLENDER" --background --python scripts/build_rimwall.py > audits/build_final.log 2>&1
cp out/mega_rimwall.glb audits/_run1.glb
"$BLENDER" --background --python scripts/build_rimwall.py > audits/build_run2.log 2>&1
sha256sum out/mega_rimwall.glb | tee audits/sha_run2.txt
cmp out/mega_rimwall.glb audits/_run1.glb && rm -f audits/_run1.glb

# 2. gates
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/out/mega_rimwall.glb" | tee audits/budget.txt
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/out/mega_rimwall.glb" > audits/three_load.json
python3 scripts/check_glb.py out/mega_rimwall.glb --json audits/glb_check.json | tee audits/check_glb.txt
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
  "$BLENDER" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_rimwall \
  2>&1 | tee audits/visual_audit.log

# 3. previews (standard generic + custom night set)
RSB_PREVIEW_OUT="$OUT/previews" "$BLENDER" --background -t 1 \
  --python "$REPO/.scratch/blender/preview_cycles.py" -- mega_rimwall "$OUT/out/mega_rimwall.glb" front threeq \
  2>&1 | tee audits/preview_std.log
W=560 H=315 SMP=12 THREADS=2 RSB_PREVIEW_OUT="$OUT/previews" \
  "$BLENDER" --background --python scripts/preview_rimwall.py -- out/mega_rimwall.glb \
  hero close_a close_b ground front_low back_high 2>&1 | tee audits/preview_custom.log
echo RUN_ALL_DONE
