#!/usr/bin/env bash
# shoot_base11.sh — R10-tree (HEAD 0924dca) real-machine baseline for RED STARBASE Round 11 (m13).
#
# 14 shots × 1280×720 auto-quality (SwiftShader → std), sequential (one Chrome per shot), all with
# the Round-11 shot11.mjs tool + --net-log:
#   • 6 night photo views     base11_{start,hub,site_n,site_s,site_e,site_w}   (--day=0.02 --photo --wait=2500)
#   • 2 chase-camera views    base11_{chase_start,chase_hub}                   (--day=0.02 --chase --wait=2500)
#   • condition references    base11_{dusk,day,storm}_start                    (day 0.74 / 0.5 / storm+pinStorm front -80)
#   • show climax             base11_show_hub   --shot=fireworks --show-program=A --show-t=23
#        (R11 tool path: on the R10 tree there is no fireworks module, so shot11 falls back to the
#         exact --shot=show timeline and records info.shot.present=false / fallback='show';
#         on the R11 integrated tree the same command lands on a burst peak)
#   • lightning peak frame    base11_bolt_start                                (--shot=bolt)
#   • menu cover              base11_menu                                      (--menu --wait=1500, no start click)
# Every shot carries --net-log → <prefix>.net.json (requests ≥400 / loadingFailed) and
# <prefix>.json info.network; the R9 tools/serve.py fix means the expected bad-request count is 0.
#
# Photo viewpoints use the R8/R9/R10 Blender preview table (assemble_preview.py DEFAULT_VIEWS):
#   view    x      z      forward    photo warp face = pos - forward*100   chase face = pos + forward*100
#   start   -22   -33.6   (-1, 0)    ( 78, -33.6)                          (-122, -33.6)
#   hub       0      0    ( 0, 1)    (  0, -100)                          (   0,  100)
#   site_n    0   -175    ( 0,-1)    (  0,  -75)                          (   0, -275)
#   site_s    0    175    ( 0, 1)    (  0,   75)                          (   0,  275)
#   site_e  175      0    ( 1, 0)    ( 75,    0)                          ( 275,    0)
#   site_w -175      0    (-1, 0)    (-75,    0)                          (-275,    0)
# Photo mode looks BACK at the rover from rover + dir(face)*cos(0.22)*8 → scene opposite dir(face).
# Chase mode looks along the heading from ~8.7 m behind → rover faces the visible scene (face above),
# landing the chase lens at the same bearing as the photo lens, plus the rover and the HUD in frame.
#
# Re-run after assembling:  PYTHONHASHSEED=0 python3 scripts/base11_audit.py
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUT="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$OUT/../../.." && pwd)"
NODE="${RSB_NODE:-$REPO/.scratch/node/bin/node}"
SHOT="$HERE/shot11.mjs"
PRE="$OUT/previews"
mkdir -p "$PRE"

run() { echo "=== $1" >&2; "$NODE" "$SHOT" "$@"; }

run "$PRE/base11_menu"        --menu --wait=1500 --net-log
run "$PRE/base11_start"       --view=start  --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_hub"         --view=hub    --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_site_n"      --view=site_n --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_site_s"      --view=site_s --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_site_e"      --view=site_e --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_site_w"      --view=site_w --day=0.02 --photo --wait=2500 --net-log
run "$PRE/base11_chase_start" --view=start  --day=0.02 --chase --wait=2500 --net-log
run "$PRE/base11_chase_hub"   --view=hub    --day=0.02 --chase --wait=2500 --net-log
run "$PRE/base11_dusk_start"  --view=start  --day=0.74 --photo --wait=2500 --net-log
run "$PRE/base11_day_start"   --view=start  --day=0.5  --photo --wait=2500 --net-log
run "$PRE/base11_storm_start" --view=start  --day=0.02 --photo --wait=2500 --storm --eval='window.__RSB.pinStorm("front", -80)' --net-log
run "$PRE/base11_show_hub"    --view=hub    --day=0.02 --photo --wait=2500 --shot=fireworks --show-program=A --show-t=23 --net-log
run "$PRE/base11_bolt_start"  --view=start  --day=0.02 --photo --wait=2500 --shot=bolt --net-log
echo "=== base11 shots done" >&2
