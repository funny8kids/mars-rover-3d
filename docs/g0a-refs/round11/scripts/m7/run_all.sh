#!/usr/bin/env bash
# Rebuild + verify sky v5 from scratch. Deterministic; two runs leave the same sha manifest.
set -euo pipefail
cd "$(dirname "$0")/.."
NODE=../../../.scratch/node/bin/node
echo "== build x2 (deterministic sha) =="
python3 scripts/build_sky_v5.py
sha1=$(sha256sum out/sky.js | cut -d' ' -f1)
python3 scripts/build_sky_v5.py
sha2=$(sha256sum out/sky.js | cut -d' ' -f1)
test "$sha1" = "$sha2" && echo "build deterministic: $sha1"
python3 scripts/build_selftest_v5.py
echo "== node --check =="
$NODE --check out/sky.js && echo "node --check OK"
echo "== glslangValidator ESSL 1.00 =="
$NODE scripts/glsl_check.mjs out/sky.js | tee audits/glsl_check.txt
echo "== selftest =="
$NODE out/selftest.mjs | tee audits/selftest.txt
echo "== numeric audit (CPU reference renderer) =="
python3 scripts/audit_v5.py | tee audits/audit_v5_stdout.txt
echo "== previews =="
python3 scripts/make_previews.py
echo "== manifest =="
sha256sum out/sky.js out/selftest.mjs scripts/*.py scripts/*.mjs scripts/*.sh audits/sky_audit_r11.json audits/glsl_check.txt audits/selftest.txt > audits/manifest_sha256.txt
cat audits/manifest_sha256.txt
