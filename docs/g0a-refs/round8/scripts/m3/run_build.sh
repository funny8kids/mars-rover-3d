#!/usr/bin/env bash
# One-command rebuild + verification for mega_pyramid.glb  (WP m3, swarm smy2ic203)
# Usage: bash .ultramath/smy2ic203/m3/scripts/run_build.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
M="$(cd "$HERE/.." && pwd)"
ROOT="$(cd "$M/../../.." && pwd)"
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
NODE="$ROOT/.scratch/node/bin/node"
cd "$ROOT"

echo "== 1) mega_windows emissive tile (deterministic seed 20771)"
PYTHONHASHSEED=0 python3 "$M/scripts/make_windows_tex.py"

echo "== 2) build GLB (Blender 5.2, no bpy.ops modelling primitives)"
PYTHONHASHSEED=0 RSB_OUT="$M/out" "$BL" --background --python "$M/scripts/build_pyramid.py" 2>&1 \
  | grep -E "TAG_TRIS|OBJECT|EXPORT|BUILD_OK"

echo "== 3) art budget gate"
python3 docs/GDD-refs/m14/art_budget_check.py --repo . "$M/out/mega_pyramid.glb" \
  | tee "$M/audits/budget_mega_pyramid.txt"

echo "== 4) three.js GLTFLoader smoke check"
"$NODE" .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs "$M/out/mega_pyramid.glb" \
  > "$M/audits/three_load_check_mega_pyramid.json"
python3 - "$M/audits/three_load_check_mega_pyramid.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
f = list(d["files"].values())[0]
print("three_load ok=%s tris=%d verts=%d meshes=%d nodes=%d mats=%d" % (
    f["ok"], f["tris"], f["verts"], f["meshes"], f["nodeCount"], len(f["materials"])))
assert d["ok"] and f["tris"] == 21130
PY

echo "== 5) geometric visual audit (visual_audit.py)"
PYTHONHASHSEED=0 RSB_REPO="$ROOT" RSB_DATA_DIR="$M/audits" RSB_ASSET_DIR="$M/out" \
  "$BL" --background --python .ultramath/smy28e0d8/m2/scripts/visual_audit.py -- mega_pyramid 2>&1 \
  | grep -E "AUDIT_DONE"

echo "== 6) sha256"
sha256sum "$M/out/mega_pyramid.glb" "$M/out/tex/mega_windows.png" | tee "$M/audits/sha256.txt"
