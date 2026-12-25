#!/usr/bin/env bash
# run_checks.sh — reproduce mega_skyline.glb (WP m4) end to end and run every gate.
# Usage (from anywhere):  bash .ultramath/smy2g33zh/m4/scripts/run_checks.sh
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"                 # .ultramath/smy2g33zh/m4
REPO="$(cd "$OUT/../../.." && pwd)"            # repo root
BL="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0

echo "== 1. window texture (out/tex/mega_windows_1024.png)"
python3 "$HERE/gen_tex.py"

echo "== 2. build GLB (out/mega_skyline.glb + out/skyline_manifest.json)"
"$BL" --background --python "$HERE/build_mega_skyline.py" > "$OUT/audits/build.log" 2>&1
grep -E "SKYLINE_DONE|Error|Traceback" "$OUT/audits/build.log" || true

echo "== 3. art budget gate"
python3 "$REPO/docs/GDD-refs/m14/art_budget_check.py" --repo "$REPO" "$OUT/out/mega_skyline.glb"

echo "== 4. three.js GLTFLoader load check"
"$NODE" "$REPO/.ultramath/smy2cen3n/m16/scripts/three_load_check.mjs" "$OUT/out/mega_skyline.glb" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); f=list(d["files"].values())[0]; print("ok=%s meshes=%s tris=%s verts=%s nodes=%s mats=%s" % (d["ok"], f["meshes"], f["tris"], f["verts"], f["nodeCount"], ",".join(f["materials"]))); sys.exit(0 if d["ok"] else 1)'

echo "== 5. visual audit (geometry red-team)"
RSB_REPO="$REPO" RSB_DATA_DIR="$OUT/audits" RSB_ASSET_DIR="$OUT/out" \
  "$BL" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- mega_skyline \
  > "$OUT/audits/audit_run.log" 2>&1
grep "AUDIT_DONE" "$OUT/audits/audit_run.log"
python3 - "$OUT/audits/audit_mega_skyline.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
t = d["totals"]
print("audit gates: inverted_closed_shells=%d degenerate_faces=%d boundary_edges=%d nonmanifold_edges=%d "
      "floating=%d enclosed=%d object_intersections=%d coplanar=%d duplicate_faces=%d loose_gap=%d" % (
          t["inverted_closed_shells"], t["degenerate_faces"], t["boundary_edges"], t["nonmanifold_edges"],
          d["n_floating"], d["n_enclosed"], d["n_intersecting_object_pairs"], d["n_coplanar_pairs"],
          d["duplicate_face_groups"], d["n_loose_gap"]))
ok = (t["inverted_closed_shells"] == 0 and t["degenerate_faces"] == 0 and t["boundary_edges"] == 0
      and t["nonmanifold_edges"] == 0 and d["n_floating"] == 0 and d["n_coplanar_pairs"] == 0
      and d["n_intersecting_object_pairs"] == 0)
print("AUDIT_GATES", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
PY

echo "== 6. sha256 (deterministic rebuild: run twice and compare)"
sha256sum "$OUT/out/mega_skyline.glb" "$OUT/out/tex/mega_windows_1024.png" | tee "$OUT/audits/sha256.txt"
echo "ALL_CHECKS_DONE"
