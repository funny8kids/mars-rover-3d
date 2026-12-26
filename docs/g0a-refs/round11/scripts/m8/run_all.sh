#!/usr/bin/env bash
# run_all.sh — one-shot reproducible audit for m8 sky_holo.js v4 (R11).
# Uses repo node (.scratch/node/bin/node); no Chrome.  Run from m8/ root.
set -euo pipefail
cd "$(dirname "$0")/.."
NODE="${NODE:-../../../.scratch/node/bin/node}"
if [ ! -x "$NODE" ]; then NODE="$(command -v node)"; fi
mkdir -p audits previews tmp

echo "== 1. deterministic build x2 =="
python3 scripts/build_v4.py > audits/build_run1.txt
sha1=$(sha256sum out/sky_holo.js | awk '{print $1}')
python3 scripts/build_v4.py > audits/build_run2.txt
sha2=$(sha256sum out/sky_holo.js | awk '{print $1}')
cat audits/build_run1.txt audits/build_run2.txt
test "$sha1" = "$sha2"
echo "build sha identical: $sha1"

echo "== 2. node --check =="
"$NODE" --check out/sky_holo.js
"$NODE" --check out/selftest.mjs

echo "== 3. selftest (default + --expose-gc) =="
"$NODE" out/selftest.mjs --out audits/selftest_report.json | tee audits/selftest_stdout.txt
"$NODE" --expose-gc out/selftest.mjs --out audits/selftest_report_gc.json | tee audits/selftest_gc_stdout.txt

echo "== 4. glslangValidator ESSL 1.00 + lint (v4 + R10 lint on v4) =="
"$NODE" scripts/glsl_validate.mjs --out audits/glsl_validate.json | tee audits/glsl_validate.txt
"$NODE" scripts/glsl_validate_r10_lint.mjs --out audits/glsl_r10_lint_on_v4.json | tee audits/glsl_r10_lint_on_v4.txt

echo "== 5. mirror constants + contract snapshot =="
"$NODE" scripts/mirror_check.mjs | tee audits/mirror_check_stdout.txt
"$NODE" scripts/contract_probe.mjs | tee audits/contract_probe_stdout.txt

echo "== 6. CPU z-buffer + readability audit + previews =="
if [ ! -f audits/zbuf_hub_photo.f32 ]; then
  "$NODE" scripts/zbuf_dump.mjs > audits/zbuf_dump.txt 2> audits/zbuf_dump.err
fi
"$NODE" scripts/readability_audit.mjs --raw-hub --out audits/readability_r11.json | tee audits/readability_r11.txt
python3 scripts/composite_v4_previews.py | tee audits/preview_composite_v4.txt
python3 scripts/preview_diff.py | tee audits/preview_diff.txt

echo "== 7. sha256 manifest =="
{
  sha256sum out/sky_holo.js out/selftest.mjs scripts/build_v4.py scripts/glsl_validate.mjs scripts/glsl_validate_r10_lint.mjs \
    scripts/mirror_check.mjs scripts/contract_probe.mjs scripts/readability_audit.mjs scripts/shader_v4_ref.mjs \
    scripts/composite_v4_previews.py scripts/preview_diff.py scripts/raster_lib.mjs scripts/stage_mg.mjs scripts/zbuf_dump.mjs scripts/shader_cpu_ref.mjs \
    previews/m8_v4_hub_night_r10.png previews/m8_v4_hub_night_enh.png previews/m8_v4_hub_showA.png previews/m8_v4_hub_showB.png \
    previews/m8_v4_hub_showC.png previews/m8_v4_hub_sheet.png
} > audits/sha256.txt
cat audits/sha256.txt

# raw buffers are reproducible caches, not deliverables
rm -f audits/raw_holo_hub_*.f32 audits/zbuf_*.f32
rm -rf tmp/mgstage
echo "ALL OK"
