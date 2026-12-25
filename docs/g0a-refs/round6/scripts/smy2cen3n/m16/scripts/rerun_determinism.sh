#!/usr/bin/env bash
# WP-R16 determinism re-run: regenerate each finished member out from .scratch/latest into
# .ultramath/smy2cen3n/m16/rerun/<member>/ and compare sha256 with the member's delivered out.
# Never writes outside m16/.
set -u
ROOT="/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo"
cd "$ROOT"
R="$ROOT/.ultramath/smy2cen3n/m16/rerun"
BL="$ROOT/.scratch/blender/squashfs-root/AppRun"
mkdir -p "$R"/{m1,m2,m4,m5,m6,m11,m12,m13,m14,m15}
run_bl() { PYTHONHASHSEED=0 "$BL" --background --python "$@" >/dev/null 2>&1; }
one() { # member asset
  local m=$1 a=$2
  local got="$R/$m/$a.glb" want="$ROOT/.ultramath/smy2cen3n/$m/out/$a.glb"
  if [ ! -f "$got" ]; then echo "$m $a NO_OUTPUT"; return; fi
  local s1 s2
  s1=$(sha256sum "$got" | cut -d' ' -f1); s2=$(sha256sum "$want" | cut -d' ' -f1)
  if [ "$s1" = "$s2" ]; then echo "$m $a MATCH ${s1:0:16}"; else echo "$m $a DIFF got=${s1:0:16} want=${s2:0:16}"; fi
}

# m1 tank_farm
run_bl .ultramath/smy2cen3n/m1/scripts/fix_tank_farm.py -- .scratch/latest/tank_farm.glb "$R/m1/tank_farm.glb"
one m1 tank_farm
# m2 solar_array
run_bl .ultramath/smy2cen3n/m2/scripts/fix_solar_array.py -- .scratch/latest/solar_array.glb "$R/m2/solar_array.glb"
one m2 solar_array
# m3 sol_tower (env overrides RSB_IN/RSB_OUT)
RSB_IN="$ROOT/.scratch/latest/sol_tower.glb" RSB_OUT="$R/m3/sol_tower.glb" PYTHONHASHSEED=0 \
  "$BL" --background --python .ultramath/smy2cen3n/m3/scripts/build_sol_tower.py >/dev/null 2>&1
one m3 sol_tower
# m4 sol_districts (env overrides)
RSB_IN="$ROOT/.scratch/latest/sol_districts.glb" RSB_OUT="$R/m4/sol_districts.glb" \
  PYTHONHASHSEED=0 "$BL" --background --python .ultramath/smy2cen3n/m4/scripts/fix_sol_districts.py >/dev/null 2>&1
one m4 sol_districts
# m5 launch_tower
run_bl .ultramath/smy2cen3n/m5/scripts/fix_launch_tower.py -- .scratch/latest/launch_tower.glb "$R/m5/launch_tower.glb"
one m5 launch_tower
# m6 high_bay
run_bl .ultramath/smy2cen3n/m6/scripts/fix_high_bay.py -- .scratch/latest/high_bay.glb "$R/m6/high_bay.glb"
one m6 high_bay
# m11 gantry_service
RSB_OUT="$R/m11" PYTHONHASHSEED=0 "$BL" --background --python .ultramath/smy2cen3n/m11/scripts/fix_gantry_service.py -- .scratch/latest/gantry_service.glb >/dev/null 2>&1
one m11 gantry_service
# m12 olm + reactor_tap
run_bl .ultramath/smy2cen3n/m12/scripts/build_olm.py -- .scratch/latest/olm.glb "$R/m12/olm.glb"
one m12 olm
run_bl .ultramath/smy2cen3n/m12/scripts/build_reactor_tap.py -- .scratch/latest/reactor_tap.glb "$R/m12/reactor_tap.glb"
one m12 reactor_tap
# m13 overhead_crane
RSB_OUT="$R/m13" PYTHONHASHSEED=0 "$BL" --background --python .ultramath/smy2cen3n/m13/scripts/rework_overhead_crane.py -- .scratch/latest/overhead_crane.glb >/dev/null 2>&1
one m13 overhead_crane
RSB_OUT="$R/m13" PYTHONHASHSEED=0 "$BL" --background --python .ultramath/smy2cen3n/m13/scripts/rework_feeder_pillar.py -- .scratch/latest/feeder_pillar.glb >/dev/null 2>&1
one m13 feeder_pillar
# m14 cryo_tank + portable_generator
run_bl .ultramath/smy2cen3n/m14/scripts/fix_cryo_tank.py -- .scratch/latest/cryo_tank.glb "$R/m14/cryo_tank.glb"
one m14 cryo_tank
run_bl .ultramath/smy2cen3n/m14/scripts/fix_portable_generator.py -- .scratch/latest/portable_generator.glb "$R/m14/portable_generator.glb"
one m14 portable_generator
# m7 gate + spaceport_gate (pure python via Blender AppRun; args src dst report)
run_bl .ultramath/smy2cen3n/m7/scripts/fix_wp_r7.py -- .scratch/latest/gate.glb "$R/m7/gate.glb" "$R/m7/gate_report.json"
one m7 gate
run_bl .ultramath/smy2cen3n/m7/scripts/fix_wp_r7.py -- .scratch/latest/spaceport_gate.glb "$R/m7/spaceport_gate.glb" "$R/m7/spaceport_gate_report.json"
one m7 spaceport_gate
# m8 roadster + rover (plain python3; args src dst)
python3 .ultramath/smy2cen3n/m8/scripts/fix_roadster.py .scratch/latest/roadster.glb "$R/m8/roadster.glb" >/dev/null 2>&1
one m8 roadster
python3 .ultramath/smy2cen3n/m8/scripts/fix_rover.py .scratch/latest/rover.glb "$R/m8/rover.glb" >/dev/null 2>&1
one m8 rover
# m9 hub_plaza (blender; args src dst)
run_bl .ultramath/smy2cen3n/m9/scripts/fix_hub_plaza.py -- .scratch/latest/hub_plaza.glb "$R/m9/hub_plaza.glb"
one m9 hub_plaza
# m10 greenhouse + habitat_dome (blender; args src dst)
run_bl .ultramath/smy2cen3n/m10/scripts/fix_greenhouse.py -- .scratch/latest/greenhouse.glb "$R/m10/greenhouse.glb"
one m10 greenhouse
run_bl .ultramath/smy2cen3n/m10/scripts/fix_habitat_dome.py -- .scratch/latest/habitat_dome.glb "$R/m10/habitat_dome.glb"
one m10 habitat_dome
# m15 lander (plain python3)
python3 .ultramath/smy2cen3n/m15/scripts/patch_lander.py .scratch/latest/lander.glb "$R/m15/lander.glb" >/dev/null 2>&1
one m15 lander
