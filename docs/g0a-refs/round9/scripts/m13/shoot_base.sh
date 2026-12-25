#!/usr/bin/env bash
# shoot_base.sh — R8 baseline real-machine shots for RED STARBASE Round 9 (m13).
#
# Captures the current R8 working tree (HEAD 51c1cee) with scripts/shot9.mjs:
#   • 6 night viewpoints (--day=0.02 --photo --wait=2500): base_{start,hub,site_n,site_s,site_e,site_w}
#   • optional condition shots: base_dusk_start (--day=0.74), base_storm_start (night + pinned front),
#     base_day_start (--day=0.5 noon)
#
# Viewpoints follow the R8 Blender preview set (m16/smy2ic203 assemble_preview.py DEFAULT_VIEWS)
# so the names line up with view_*_r8.png:
#   view    x      z      forward    warp face = pos - forward*100
#   start   -22   -33.6   (-1, 0)    ( 78, -33.6)
#   hub       0      0    ( 0, 1)    (  0, -100)
#   site_n    0   -175    ( 0,-1)    (  0,  -75)
#   site_s    0    175    ( 0, 1)    (  0,   75)
#   site_e  175      0    ( 1, 0)    ( 75,    0)
#   site_w -175      0    (-1, 0)    (-75,    0)
# Why face = pos - forward*100: __RSB.warp(x,z,[tx,tz]) searches ±4 m for a legal stance and
# turns the rover to face (tx,tz); photo mode then puts the camera at rover + dir(face)*8
# (pitch 0.22) and looks back at the rover, so the scene behind the rover — what the shot shows
# — lies along `forward`.  A face point only 10 m out let the ±4 m stance search tilt the heading
# by up to 33° (hub came out 24° off south); 100 m out keeps the heading within ~2.5° of the
# intended view while still landing the rover on the same free stance.
#
# One Chrome at a time (sequentially); each shot kills its own Chrome process group and never
# touches a static server that was already listening on 5173.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$OUT/../../.." && pwd)"
NODE="${RSB_NODE:-$REPO/.scratch/node/bin/node}"
SHOT="$HERE/shot9.mjs"
PRE="$OUT/previews"
mkdir -p "$PRE"

run() { echo "=== $(date +%H:%M:%S) $*" >&2; "$NODE" "$SHOT" "$@"; }

run "$PRE/base_start"      --day=0.02 --photo --wait=2500 --warp=-22,-33.6,78,-33.6
run "$PRE/base_hub"        --day=0.02 --photo --wait=2500 --warp=0,0,0,-100
run "$PRE/base_site_n"     --day=0.02 --photo --wait=2500 --warp=0,-175,0,-75
run "$PRE/base_site_s"     --day=0.02 --photo --wait=2500 --warp=0,175,0,75
run "$PRE/base_site_e"     --day=0.02 --photo --wait=2500 --warp=175,0,75,0
run "$PRE/base_site_w"     --day=0.02 --photo --wait=2500 --warp=-175,0,-75,0
run "$PRE/base_dusk_start" --day=0.74 --photo --wait=2500 --warp=-22,-33.6,78,-33.6
run "$PRE/base_storm_start" --day=0.02 --photo --wait=2500 --warp=-22,-33.6,78,-33.6 --storm --eval='window.__RSB.pinStorm("front", -80)'
run "$PRE/base_day_start"  --day=0.5 --photo --wait=2500 --warp=-22,-33.6,78,-33.6
echo "=== base shots done" >&2
