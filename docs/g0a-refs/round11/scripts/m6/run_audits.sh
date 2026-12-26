#!/usr/bin/env bash
# m6 round 11 — rebuild both deliverables twice (determinism), then run every check into audits/.
#   bash .ultramath/smy3piz6g/m6/scripts/run_audits.sh
set -euo pipefail
cd "$(dirname "$0")/.."
NODE="../../../.scratch/node/bin/node"
mkdir -p audits

python3 scripts/build_night_audio_v3.py > audits/build_night_audio.log
H1=$(sha256sum out/night_audio.js | cut -d' ' -f1)
python3 scripts/build_night_audio_v3.py > audits/build_night_audio_2.log
H2=$(sha256sum out/night_audio.js | cut -d' ' -f1)
test "$H1" = "$H2"
echo "night_audio.js sha256 (2 identical builds): $H1" | tee -a audits/build_night_audio.log

python3 scripts/build_selftest_v3.py > audits/build_selftest.log
S1=$(sha256sum out/selftest.mjs | cut -d' ' -f1)
python3 scripts/build_selftest_v3.py > audits/build_selftest_2.log
S2=$(sha256sum out/selftest.mjs | cut -d' ' -f1)
test "$S1" = "$S2"
echo "selftest.mjs sha256 (2 identical builds): $S1" | tee -a audits/build_selftest.log

$NODE --check out/night_audio.js
$NODE --check out/selftest.mjs
$NODE out/selftest.mjs > audits/selftest.log
$NODE scripts/audio_v3_audit.mjs > audits/audio_v3_audit.log
$NODE scripts/offline_render.mjs > audits/offline_render.log
$NODE scripts/m5_audio_cross.mjs > audits/m5_audio_cross.log

sha256sum out/night_audio.js out/selftest.mjs scripts/*.mjs scripts/*.py scripts/run_audits.sh > audits/sha256.txt
echo "ALL AUDITS PASS"
cat audits/selftest.log | cut -c1-140
tail -1 audits/audio_v3_audit.log
tail -1 audits/m5_audio_cross.log
