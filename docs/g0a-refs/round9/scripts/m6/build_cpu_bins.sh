#!/usr/bin/env bash
# Rebuild the CPU reference binaries used by scripts/audit_r9.py:
#   audits/cpu/sky_r8g  = R8 src/world/sky.js + a uGlowW multiplier on the glow-dome line
#   audits/cpu/sky_r9   = out/sky.js
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p audits/cpu
python3 scripts/glsl2cpp.py ../../../src/world/sky.js audits/cpu/sky_r8.cpp audits/cpu/sky_r8
python3 scripts/glsl2cpp.py out/sky.js audits/cpu/sky_r9.cpp audits/cpu/sky_r9
sed 's/sky += gcol \* (gy + gt \* 0.30) \* gsh \* gAct;/sky += gcol * (gy + gt * 0.30) * gsh * gAct * uGlowW;/' \
  audits/cpu/sky_r8.cpp > audits/cpu/sky_r8g.cpp
/opt/math/bin/g++ -O3 -fopenmp -std=c++17 -o audits/cpu/sky_r8g audits/cpu/sky_r8g.cpp
echo "built audits/cpu/sky_r8g audits/cpu/sky_r9"
