#!/usr/bin/env bash
# WP-M13 (m15) — one-shot rebuild + verification for arch / gate / spaceport_gate.
# Run from this directory ( .ultramath/smy28e0d8/m15 ):  bash scripts/run_all.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
BLENDER="$REPO/.scratch/blender/squashfs-root/AppRun"
export PYTHONHASHSEED=0
mkdir -p "$HERE/out" "$HERE/audits" "$HERE/tmp"

build() { # name script
  local n="$1" s="$2"
  echo "== build $n"
  "$BLENDER" --background --python "$HERE/scripts/$s" -- "$REPO/public/assets/$n.glb" "$HERE/out/$n.glb" \
      > "$HERE/audits/build_$n.log" 2>&1
  grep -E "BUILT|BUILD_FAILED" "$HERE/audits/build_$n.log" | tail -1
  # determinism: build a second time and compare sha256
  "$BLENDER" --background --python "$HERE/scripts/$s" -- "$REPO/public/assets/$n.glb" "$HERE/tmp/${n}_rebuild.glb" \
      > "$HERE/tmp/build_${n}_2.log" 2>&1
  local a b
  a="$(sha256sum "$HERE/out/$n.glb" | cut -d' ' -f1)"
  b="$(sha256sum "$HERE/tmp/${n}_rebuild.glb" | cut -d' ' -f1)"
  echo "   sha256 $a  deterministic=$([ "$a" = "$b" ] && echo yes || echo NO)"
  rm -f "$HERE/tmp/${n}_rebuild.glb"
}

build arch build_arch.py
build gate build_gate.py
build spaceport_gate build_spaceport_gate.py

echo "== m14 budget gate"
( cd "$REPO" && python3 docs/GDD-refs/m14/art_budget_check.py \
    "$HERE/out/arch.glb" "$HERE/out/gate.glb" "$HERE/out/spaceport_gate.glb" ) \
  | tee "$HERE/audits/budget_after.txt"

echo "== m16 quality gate (candidate vs public/assets baseline)"
for n in arch gate spaceport_gate; do
  ( cd "$REPO" && python3 tools/qa/glb_quality_gate.py "$HERE/out/$n.glb" "public/assets/$n.glb" \
      --json "$HERE/audits/gate_out_$n.json" --quiet >/dev/null 2>&1 || true )
  python3 - "$HERE/audits/gate_out_$n.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1]))
print("  %-16s %s failed=%s" % (d['asset'], d['status'], d['failed']))
PY
done

echo "== m15 own audits (geo / contact-island) after"
"$BLENDER" --background --python "$HERE/scripts/geo_audit.py" -- "$HERE/audits/geo_after.json" \
    "$HERE/out/arch.glb" "$HERE/out/gate.glb" "$HERE/out/spaceport_gate.glb" 2>&1 | grep -E "^AUDIT|WROTE"
"$BLENDER" --background --python "$HERE/scripts/island_audit.py" -- "$HERE/audits/islands_after.json" \
    "$HERE/out/arch.glb" "$HERE/out/gate.glb" "$HERE/out/spaceport_gate.glb" 2>&1 | grep -E "^ISLAND|WROTE"
echo RUN_ALL_OK
