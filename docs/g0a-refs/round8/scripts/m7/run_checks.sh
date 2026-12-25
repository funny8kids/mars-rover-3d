#!/usr/bin/env bash
# m7 — full self-check pipeline for mega_flagship.glb (run from the repo root).
#   bash .ultramath/smy2ic203/m7/scripts/run_checks.sh
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../../../.." && pwd)"
M7="$REPO/.ultramath/smy2ic203/m7"
GLB="$M7/out/mega_flagship.glb"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
mkdir -p "$M7/work" "$M7/audits"

echo "== build"
PYTHONHASHSEED=0 "$BL" --background --python "$M7/scripts/build_flagship.py" > "$M7/work/build.log" 2>&1
grep -E "BUILT|TOTAL_TRIS|EXPORTED" "$M7/work/build.log"
sha256sum "$GLB" | sed "s#$REPO/##" | tee "$M7/audits/sha256_build.txt"

echo "== art budget"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$GLB" | tee "$M7/audits/art_budget.txt"

echo "== three load"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$GLB" > "$M7/audits/three_load_check.json"
python3 - "$M7/audits/three_load_check.json" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
v = list(j["files"].values())[0]
print("three_load ok=%s meshes=%d tris=%d verts=%d nodes=%d mats=%d" % (
    j["ok"], v["meshes"], v["tris"], v["verts"], v["nodeCount"], len(v["materials"])))
PY

echo "== visual audit"
PYTHONHASHSEED=0 RSB_REPO="$REPO" RSB_DATA_DIR="$M7/audits" RSB_ASSET_DIR="$M7/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_flagship \
  > "$M7/work/audit.log" 2>&1
grep -E "AUDIT_DONE|AUDIT_FAIL" "$M7/work/audit.log"

echo "== glb summary + selftest"
python3 "$M7/scripts/glb_summary.py" "$GLB" "$M7/audits/glb_summary.json" > /dev/null
python3 "$M7/scripts/selftest_glb.py" | tail -3
