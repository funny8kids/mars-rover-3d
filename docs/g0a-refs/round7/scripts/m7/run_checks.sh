#!/usr/bin/env bash
# m7 — full self-check pipeline for mega_airships.glb (run from the repo root).
#   bash .ultramath/smy2g33zh/m7/scripts/run_checks.sh
set -euo pipefail
REPO="$(pwd)"
M7="$REPO/.ultramath/smy2g33zh/m7"
GLB="$M7/out/mega_airships.glb"
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"

echo "== build"
PYTHONHASHSEED=0 "$BL" --background --python "$M7/scripts/build_airships.py" > "$M7/work/build.log" 2>&1
grep -E "BUILT|TOTAL_TRIS|EXPORTED" "$M7/work/build.log"
sha256sum "$GLB" | tee "$M7/audits/sha256_build.txt"

echo "== art budget"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$GLB" | tee "$M7/audits/art_budget.txt"

echo "== three load"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$GLB" | tee "$M7/audits/three_load_check.json"

echo "== visual audit"
PYTHONHASHSEED=0 RSB_REPO="$REPO" RSB_DATA_DIR="$M7/audits" RSB_ASSET_DIR="$M7/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_airships \
  > "$M7/work/audit.log" 2>&1
grep -E "AUDIT_DONE|AUDIT_FAIL" "$M7/work/audit.log"

echo "== summary"
python3 - "$M7/audits/audit_mega_airships.json" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
t = j["totals"]
keys = ["n_objects", "tris", "verts", "boundary_edges", "nonmanifold_edges", "inconsistent_edges",
        "degenerate_faces", "loose_verts", "inverted_closed_shells"]
print("totals:", {k: t[k] for k in keys})
keys2 = ["n_components", "n_floating", "n_enclosed", "n_loose_gap", "n_intersecting_object_pairs",
         "n_coplanar_pairs", "coplanar_area_total", "duplicate_face_groups", "n_materials", "n_images", "size"]
print("checks:", {k: j.get(k) for k in keys2})
bad = []
for k in ("boundary_edges", "nonmanifold_edges", "inconsistent_edges", "degenerate_faces",
          "inverted_closed_shells", "loose_verts"):
    if t[k] != 0:
        bad.append(k)
for k in ("n_floating", "n_enclosed", "n_coplanar_pairs", "n_intersecting_object_pairs", "duplicate_face_groups"):
    if j.get(k, 0) != 0:
        bad.append(k)
print("VERDICT:", "PASS" if not bad else "FAIL " + ",".join(bad))
PY
