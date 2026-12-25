#!/usr/bin/env bash
# WP-R7 (m7) one-shot repair + verification for gate / spaceport_gate.
# Run from repo root:  bash .ultramath/smy2cen3n/m7/scripts/run_all.sh [--previews]
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
cd "$REPO"
BLENDER="$REPO/.scratch/blender/squashfs-root/AppRun"
NODE="$REPO/.scratch/node/bin/node"
export PYTHONHASHSEED=0
mkdir -p "$HERE/out" "$HERE/audits" "$HERE/audits/before" "$HERE/audits/after" "$HERE/tmp"

echo "== WP-R7 fix (headless Blender, surgical winding+normal flip) + determinism"
for n in gate spaceport_gate; do
  "$BLENDER" --background --python "$HERE/scripts/fix_wp_r7.py" -- \
      "$REPO/.scratch/latest/$n.glb" "$HERE/out/$n.glb" "$HERE/audits/${n}_fix_report.json" \
      > "$HERE/tmp/fix_$n.log" 2>&1
  grep -E "WP_R7_SCAN|^(  (INV|FLIP))|WP_R7_VERIFY|WP_R7_DONE" "$HERE/tmp/fix_$n.log" || true
  "$BLENDER" --background --python "$HERE/scripts/fix_wp_r7.py" -- \
      "$REPO/.scratch/latest/$n.glb" "$HERE/tmp/${n}_rebuild.glb" "$HERE/tmp/${n}_rebuild_report.json" \
      > "$HERE/tmp/fix_${n}_2.log" 2>&1
  a="$(sha256sum "$HERE/out/$n.glb" | cut -d' ' -f1)"
  b="$(sha256sum "$HERE/tmp/${n}_rebuild.glb" | cut -d' ' -f1)"
  echo "   $n sha256=$a deterministic=$([ "$a" = "$b" ] && echo YES || echo NO)"
  [ "$a" = "$b" ]
done

echo "== m2 visual_audit (input vs out, same script/caliber)"
RSB_REPO="$REPO" RSB_DATA_DIR="$HERE/audits/before" RSB_ASSET_DIR="$REPO/.scratch/latest" \
  "$BLENDER" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- gate spaceport_gate \
  2>&1 | grep AUDIT_DONE
RSB_REPO="$REPO" RSB_DATA_DIR="$HERE/audits/after" RSB_ASSET_DIR="$HERE/out" \
  "$BLENDER" --background --python "$REPO/.ultramath/smy28e0d8/m2/scripts/visual_audit.py" -- gate spaceport_gate \
  2>&1 | grep AUDIT_DONE

echo "== m14 budget gate (out)"
python3 docs/GDD-refs/m14/art_budget_check.py --repo . "$HERE/out/gate.glb" "$HERE/out/spaceport_gate.glb" \
  | tee "$HERE/audits/budget_out.txt"

echo "== parity check (byte / accessor / JSON / image)"
for n in gate spaceport_gate; do
  python3 "$HERE/scripts/verify_parity.py" "$REPO/.scratch/latest/$n.glb" "$HERE/out/$n.glb" \
      "$HERE/audits/parity_$n.json" > /dev/null
  python3 - "$HERE/audits/parity_$n.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
print("   %-16s PASS=%s json_struct_equal=%s images_byte_identical=%s(%d) changed_accessors=%d %s position_same=%s uv_same=%s" % (
  d['dst'].split('/')[-1], d['PASS'], d['json_struct_equal'], d['images_byte_identical'], d['n_images'],
  d['n_changed_accessors'], d['changed_accessor_kinds'], d['position_accessors_unchanged'], d['uv_accessors_unchanged']))
PY
done

echo "== quality gate (out vs .scratch/latest)"
mkdir -p "$HERE/audits/qg"
for n in gate spaceport_gate; do
  python3 tools/qa/glb_quality_gate.py "$HERE/out/$n.glb" "$REPO/.scratch/latest/$n.glb" \
      --json "$HERE/audits/qg/${n}_qg.json" > "$HERE/audits/qg/${n}_qg.txt" 2>&1
  grep -E "QUALITY GATE|RESULT:" "$HERE/audits/qg/${n}_qg.txt"
done

echo "== Node three r169 GLTFLoader load check"
"$NODE" "$HERE/scripts/three_load_check.mjs" "$REPO" "$HERE/audits/three_load_check.json"

echo "== closed-shell inspect (Blender, before / after)"
"$BLENDER" --background --python "$HERE/scripts/inspect_shells.py" -- \
    "$REPO/.scratch/latest/gate.glb" "$HERE/audits/gate_inspect_before.json" 2>&1 | grep -E "SUMMARY"
"$BLENDER" --background --python "$HERE/scripts/inspect_shells.py" -- \
    "$REPO/.scratch/latest/spaceport_gate.glb" "$HERE/audits/spaceport_gate_inspect_before.json" 2>&1 | grep -E "SUMMARY"
"$BLENDER" --background --python "$HERE/scripts/inspect_shells.py" -- \
    "$HERE/out/gate.glb" "$HERE/audits/gate_inspect_after.json" 2>&1 | grep -E "SUMMARY"
"$BLENDER" --background --python "$HERE/scripts/inspect_shells.py" -- \
    "$HERE/out/spaceport_gate.glb" "$HERE/audits/spaceport_gate_inspect_after.json" 2>&1 | grep -E "SUMMARY"

if [ "${1:-}" = "--previews" ]; then
  echo "== previews (Cycles CPU 24 samples, 700x860, threeq + front)"
  mkdir -p "$HERE/previews/before" "$HERE/previews/after"
  for n in gate spaceport_gate; do
    RSB_PREVIEW_OUT="$HERE/previews/before" "$BLENDER" --background --python \
        "$REPO/.scratch/blender/preview_cycles.py" -- "$n" "$REPO/.scratch/latest/$n.glb" threeq front 2>&1 | grep -E "RENDERED|PREVIEW_DONE"
    RSB_PREVIEW_OUT="$HERE/previews/after" "$BLENDER" --background --python \
        "$REPO/.scratch/blender/preview_cycles.py" -- "$n" "$HERE/out/$n.glb" threeq front 2>&1 | grep -E "RENDERED|PREVIEW_DONE"
  done
fi
echo RUN_ALL_OK
