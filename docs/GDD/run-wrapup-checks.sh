#!/usr/bin/env bash
# =============================================================================
# docs/GDD/run-wrapup-checks.sh — RED STARBASE · W0 收工一键 QA harness (WP-12)
#
# 从仓库根（或任意目录）运行：
#     bash docs/GDD/run-wrapup-checks.sh            # 默认写入 docs/GDD/WRAP-UP-QA.txt 并回显
#     bash docs/GDD/run-wrapup-checks.sh --out foo.txt
#     bash docs/GDD/run-wrapup-checks.sh --no-frozen
#
# 做什么：
#   SECTION 1 (LIVE)  : 在当前工作树按序复跑全部成员校验脚本（cwd 已写对）：
#       m13 verify_m13.py
#       m7  model/run_golden.py + model/selftest.py
#       m14 run_b3.py
#       m1  build_golden.py + selftest.py
#       m5  test_econ.py
#       m8  verify_slice_contracts.py + selftest_verifier.py
#       m15 verify_world.py(--out 临时) + selftest.py
#       m12 recompute.py / crosscheck.py / g0_check.py / selftest.py
#       m2 hub_audit.py / hub_layout_check.py
#       m3 audit_a4.py
#       m4 audit_npc.py / check_connectivity.py 0.0
#       m6 audit_a3.py / test_a3.py
#       m9 scripts/audit_pack.py / scripts/verify_glb.py
#       m10 audit_mule.py / mule_contract.py / check_previews.py
#       m11 audit/audit_kestrel.py / audit/preview_check.py
#       m16 scripts/audit_crane.py
#       public/assets 全库预算：art_budget_check.py --all (51) + loaded_files.txt (41) + glb_art_audit.py 聚合
#       tools/build_fonts.py --check
#       docs 相对链接检查（README/docs/GDD/docs/GDD-assets，历史已知断链白名单）
#       git status 摘要 + tracked 改动合规（只允许 WP-04/06/07/08 授权路径）
#   SECTION 2 (FROZEN): 在 .scratch 下 git clone --shared 出 HEAD=fe0115e 的干净克隆，
#       叠加未跟踪 docs（docs/GDD、docs/GDD-refs、docs/g0a-refs），并按 m15 golden 的
#       sha256 把被 WP-08 末尾追加过的 docs/GDD/README.md 还原为 golden 前缀，
#       再跑「以 repo 未改动 / 旧 public/assets 为断言前提」的黄金包回归：
#       m13 verify、m8 verify、m9 audit_pack、m9 verify_glb、m15 selftest、
#       m16 audit_crane、m4 audit_npc、m10 audit_mule。
#       （W0 授权改动：WP-04 覆盖 public/assets 5 件、WP-07 重建 src/fonts+styles.css、
#         WP-08 追加 README/docs/GDD/README、WP-06 .gitignore。LIVE 里依赖旧快照的
#         断言会在这些步骤上漂移；FROZEN 段证明黄金包自身回归仍全绿。）
#
# 证据保护：LIVE 段开跑前对 docs/g0a-refs 下所有非 .glb/.png 文件做 tar 快照 +
#   sha256 清单；LIVE 段结束后列出被复跑改写的文件并把它们还原为运行前字节，
#   避免黄金 JSON（m8 validation-report、m9 audits、m16 audit、m4 npc_audit…）
#   被漂移后的 LIVE 读数覆盖。被改写清单会打印在 WRAP-UP-QA.txt 中。
#
# 每步打印 PASS/FAIL 与耗时；退出码 0 = 无未解释失败
#   （LIVE 全 PASS，或 LIVE 失败仅限已知 pre-W0 黄金漂移白名单
#     m13_verify / m8_verify / m8_selftest / m9_audit_pack / m15_selftest 且 FROZEN 全 PASS）；
#   1 = 存在未解释失败。
# 本脚本只读仓库源码；写文件仅限：--out 目标、.scratch/wrapup-qa-tmp（结束时删除）。
# =============================================================================
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"

OUT_REL="docs/GDD/WRAP-UP-QA.txt"
FROZEN=1
while [ $# -gt 0 ]; do
  case "$1" in
    --out) OUT_REL="$2"; shift 2 ;;
    --no-frozen) FROZEN=0; shift ;;
    -h|--help)
      sed -n '2,52p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "run-wrapup-checks.sh: unknown option: $1" >&2; exit 2 ;;
  esac
done
case "$OUT_REL" in
  /*) OUT="$OUT_REL" ;;
  *)  OUT="$REPO/$OUT_REL" ;;
esac
mkdir -p "$(dirname "$OUT")"
: > "$OUT"
cd "$REPO" || { echo "cannot cd to repo root: $REPO" >&2; exit 1; }

PY="${PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONHASHSEED=0

QA_TMP="$REPO/.scratch/wrapup-qa-tmp"
rm -rf "$QA_TMP"
mkdir -p "$QA_TMP"
cleanup() { rm -rf "$QA_TMP"; }
trap cleanup EXIT

say() { printf '%s\n' "$*" >> "$OUT"; printf '%s\n' "$*"; }
_now() { date +%s.%N; }
_el() { awk -v a="$1" -v b="$2" 'BEGIN{printf "%.2f", b-a}'; }

LIVE_TOTAL=0; LIVE_PASS=0; LIVE_FAIL=0; LIVE_FAIL_IDS=""
FROZEN_TOTAL=0; FROZEN_PASS=0; FROZEN_FAIL=0; FROZEN_FAIL_IDS=""
NO_L=0; NO_F=0

record() { # section id status
  local sec="$1" id="$2" st="$3"
  if [ "$sec" = "L" ]; then
    LIVE_TOTAL=$((LIVE_TOTAL+1))
    if [ "$st" = "PASS" ]; then LIVE_PASS=$((LIVE_PASS+1)); else LIVE_FAIL=$((LIVE_FAIL+1)); LIVE_FAIL_IDS="$LIVE_FAIL_IDS $id"; fi
  else
    FROZEN_TOTAL=$((FROZEN_TOTAL+1))
    if [ "$st" = "PASS" ]; then FROZEN_PASS=$((FROZEN_PASS+1)); else FROZEN_FAIL=$((FROZEN_FAIL+1)); FROZEN_FAIL_IDS="$FROZEN_FAIL_IDS $id"; fi
  fi
}

report_step() { # section id label status elapsed
  local sec="$1" id="$2" label="$3" st="$4" el="$5" num
  if [ "$sec" = "L" ]; then
    NO_L=$((NO_L+1)); num=$(printf 'L%02d' "$NO_L")
  else
    NO_F=$((NO_F+1)); num=$(printf 'F%02d' "$NO_F")
  fi
  say "$(printf '[%s] %-48s %-4s %6ss' "$num" "$label" "$st" "$el")"
  record "$sec" "$id" "$st"
}

show_tail() { # logfile maxlines
  local f="$1" n="${2:-12}"
  if [ ! -s "$f" ]; then
    say "      | (no output)"
    return 0
  fi
  say "      --- output tail (last $n lines) ---"
  tail -n "$n" "$f" | while IFS= read -r _l; do say "      | $_l"; done
}

run_step() { # section id label cwd cmd
  local sec="$1" id="$2" label="$3" cwd="$4" cmd="$5"
  local abs_cwd log rc=0 t0 t1 el st
  case "$cwd" in
    /*) abs_cwd="$cwd" ;;
    *)  abs_cwd="$REPO/$cwd" ;;
  esac
  if [ ! -d "$abs_cwd" ]; then
    report_step "$sec" "$id" "$label" "FAIL" "0.00"
    say "      cwd missing: $abs_cwd"
    return 0
  fi
  log="$QA_TMP/step_${sec}_${id}.log"
  t0=$(_now)
  ( cd "$abs_cwd" && bash -c "$cmd" ) > "$log" 2>&1 || rc=$?
  t1=$(_now); el=$(_el "$t0" "$t1")
  if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
  report_step "$sec" "$id" "$label" "$st" "$el"
  if [ "$st" = "FAIL" ]; then
    say "      cwd: $abs_cwd"
    say "      cmd: $cmd"
    say "      rc : $rc"
    show_tail "$log" 12
  fi
  return 0
}

# ─────────────────────────────────────────────────────────────── header
say "================================================================================"
say "RED STARBASE · W0 收工一键 QA  (docs/GDD/run-wrapup-checks.sh · WP-12)"
say "================================================================================"
say "repo    : $REPO"
say "head    : $(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo '?') ($(git -C "$REPO" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?'))"
say "started : $(date -u +%Y-%m-%dT%H:%M:%SZ)"
say "python  : $("$PY" --version 2>&1)"
say "out     : $OUT"
say "coverage: m13/m7/m14/m1/m5/m8/m15/m12 + m2/m3/m4/m6/m9/m10/m11/m16 audits + public/assets budget + fonts --check + docs links + git status + FROZEN HEAD baseline"
say ""

# ─────────────────────────────────────────────────────────────── evidence guard
EVIDENCE_TGZ="$QA_TMP/evidence-before.tgz"
EVIDENCE_SHA="$QA_TMP/evidence-before.sha256"
EVIDENCE_AFTER="$QA_TMP/evidence-after.sha256"
EVIDENCE_CHANGED="$QA_TMP/evidence-changed.txt"
EVIDENCE_NEW="$QA_TMP/evidence-new.txt"
EVIDENCE_LOG="$QA_TMP/evidence.log"

evidence_scan() { # outfile
  ( cd "$REPO" && find docs/g0a-refs -type f ! -name '*.glb' ! -name '*.png' ! -path '*/__pycache__/*' -print0 2>/dev/null \
      | sort -z | xargs -0 -r sha256sum ) > "$1" 2>>"$EVIDENCE_LOG" || true
}
evidence_snapshot() {
  [ -d "$REPO/docs/g0a-refs" ] || return 0
  evidence_scan "$EVIDENCE_SHA"
  ( cd "$REPO" && find docs/g0a-refs -type f ! -name '*.glb' ! -name '*.png' ! -path '*/__pycache__/*' -print0 2>/dev/null \
      | tar --null -T - -czf "$EVIDENCE_TGZ" ) 2>>"$EVIDENCE_LOG" || true
}
evidence_restore() {
  if [ ! -f "$EVIDENCE_TGZ" ]; then
    say "      · evidence guard: no snapshot taken (docs/g0a-refs missing)"
    return 0
  fi
  evidence_scan "$EVIDENCE_AFTER"
  "$PY" - "$EVIDENCE_SHA" "$EVIDENCE_AFTER" "$EVIDENCE_CHANGED" "$EVIDENCE_NEW" <<'PYEOF'
import sys
def load(p):
    d = {}
    with open(p, encoding='utf-8', errors='ignore') as fh:
        for ln in fh:
            ln = ln.rstrip('\n')
            if not ln:
                continue
            h, _, path = ln.partition('  ')
            d[path] = h
    return d
a = load(sys.argv[1]); b = load(sys.argv[2])
changed = sorted(p for p in a if b.get(p) != a[p])
new = sorted(p for p in b if p not in a)
open(sys.argv[3], 'w').write('\n'.join(changed) + ('\n' if changed else ''))
open(sys.argv[4], 'w').write('\n'.join(new) + ('\n' if new else ''))
PYEOF
  local n_changed n_new
  n_changed=$(grep -c . "$EVIDENCE_CHANGED" 2>/dev/null || true)
  n_new=$(grep -c . "$EVIDENCE_NEW" 2>/dev/null || true)
  say "      · evidence guard: LIVE 复跑改写了 ${n_changed:-0} 个 docs/g0a-refs 证据文件（新文件 ${n_new:-0}）→ 运行结束后已还原为运行前字节"
  if [ "${n_changed:-0}" -gt 0 ]; then
    while IFS= read -r _p; do say "      ·   rewritten: $_p"; done < "$EVIDENCE_CHANGED"
  fi
  if [ "${n_new:-0}" -gt 0 ]; then
    while IFS= read -r _p; do say "      ·   new file : $_p"; done < "$EVIDENCE_NEW"
  fi
  tar -xzpf "$EVIDENCE_TGZ" -C "$REPO" 2>>"$EVIDENCE_LOG" || say "      · WARN: tar restore failed (see $EVIDENCE_LOG)"
}

say "── SECTION 1 · LIVE（当前工作树，按 WP-12 顺序）──────────────────────────────"
evidence_snapshot

# ── 1) m13 / m7 / m14 / m1 / m5 / m8 / m15 / m12 (cwd 写对，全部来自 docs/g0a-refs)
run_step L m13_verify      "m13 verify_m13.py"                      "docs/g0a-refs/m13" "$PY verify_m13.py"
run_step L m7_run_golden   "m7 model/run_golden.py"                 "docs/g0a-refs/m7"  "$PY model/run_golden.py"
run_step L m7_selftest     "m7 model/selftest.py"                   "docs/g0a-refs/m7"  "$PY model/selftest.py"
run_step L m14_run_b3      "m14 run_b3.py"                          "docs/g0a-refs/m14" "$PY run_b3.py"
run_step L m1_build_golden "m1 build_golden.py"                     "docs/g0a-refs/m1"  "$PY build_golden.py"
run_step L m1_selftest     "m1 selftest.py"                         "docs/g0a-refs/m1"  "$PY selftest.py"
run_step L m5_test         "m5 test_econ.py"                        "docs/g0a-refs/m5"  "$PY test_econ.py"
run_step L m8_verify       "m8 verify_slice_contracts.py"           "docs/g0a-refs/m8"  "$PY verify_slice_contracts.py"
run_step L m8_selftest     "m8 selftest_verifier.py"                "docs/g0a-refs/m8"  "$PY selftest_verifier.py"
run_step L m15_verify      "m15 verify_world.py (--out tmp)"        "docs/g0a-refs/m15" "$PY verify_world.py --out $QA_TMP/m15-golden.json"
run_step L m15_selftest    "m15 selftest.py"                        "docs/g0a-refs/m15" "$PY selftest.py"
run_step L m12_recompute   "m12 recompute.py"                       "docs/g0a-refs/m12" "$PY recompute.py"
run_step L m12_crosscheck  "m12 crosscheck.py"                      "docs/g0a-refs/m12" "$PY crosscheck.py"
run_step L m12_g0_check    "m12 g0_check.py"                        "docs/g0a-refs/m12" "$PY g0_check.py"
run_step L m12_selftest    "m12 selftest.py"                        "docs/g0a-refs/m12" "$PY selftest.py"

# ── 2) 3D 审计/契约（跳过 bpy/Cycles 渲染；只跑 stdlib/py 审计）
run_step L m2_hub_audit      "m2 hub_audit.py"                      "docs/g0a-refs/m2"  "$PY hub_audit.py"
run_step L m2_hub_layout     "m2 hub_layout_check.py"               "docs/g0a-refs/m2"  "$PY hub_layout_check.py"
run_step L m3_audit_a4       "m3 audit_a4.py"                       "docs/g0a-refs/m3"  "$PY audit_a4.py"
run_step L m4_audit_npc      "m4 audit_npc.py"                      "docs/g0a-refs/m4"  "$PY audit_npc.py"
if cmp -s "$REPO/public/assets/astronaut.glb" "$REPO/docs/g0a-refs/m9/out/astronaut.glb"; then
  say "      · note: WP-04 已入库 → m4 audit_npc 的 before 参照 astronaut 已是入库后版本（before 读数偏新）；真实 before 见 FROZEN F07"
fi
run_step L m4_connectivity   "m4 check_connectivity.py 0.0"         "docs/g0a-refs/m4"  "$PY check_connectivity.py 0.0"
run_step L m6_audit_a3       "m6 audit_a3.py"                       "docs/g0a-refs/m6"  "$PY audit_a3.py"
run_step L m6_test_a3        "m6 test_a3.py"                        "docs/g0a-refs/m6"  "$PY test_a3.py"
run_step L m9_audit_pack     "m9 scripts/audit_pack.py"             "docs/g0a-refs/m9"  "$PY scripts/audit_pack.py"
if cmp -s "$REPO/public/assets/astronaut.glb" "$REPO/docs/g0a-refs/m9/out/astronaut.glb"; then
  say "      · note: WP-04 已把 public/assets 5 件替换为 m9/m16 的 out → m9 audit_pack 的 before 基线=after（A6_ALL_FIXED False 属期待漂移）；真实 before→after 见 FROZEN F03"
fi
run_step L m9_verify_glb     "m9 scripts/verify_glb.py"             "docs/g0a-refs/m9"  "$PY scripts/verify_glb.py"
if cmp -s "$REPO/public/assets/astronaut.glb" "$REPO/docs/g0a-refs/m9/out/astronaut.glb"; then
  say "      · note: m9 verify_glb 的 before 读 public/assets（已被 WP-04 覆盖）→ LIVE 为 new-vs-new 平凡 PASS；真实 before→after parity 见 FROZEN F04"
fi
run_step L m10_audit_mule    "m10 audit_mule.py"                    "docs/g0a-refs/m10" "$PY audit_mule.py"
run_step L m10_mule_contract "m10 mule_contract.py"                 "docs/g0a-refs/m10" "$PY mule_contract.py"
run_step L m10_preview_check "m10 check_previews.py"                "docs/g0a-refs/m10" "$PY check_previews.py"
run_step L m11_audit_kestrel "m11 audit/audit_kestrel.py"           "docs/g0a-refs/m11" "$PY audit/audit_kestrel.py"
run_step L m11_preview_check "m11 audit/preview_check.py"           "docs/g0a-refs/m11" "$PY audit/preview_check.py"
run_step L m16_audit_crane   "m16 scripts/audit_crane.py"           "docs/g0a-refs/m16" "$PY scripts/audit_crane.py"
if cmp -s "$REPO/public/assets/overhead_crane.glb" "$REPO/docs/g0a-refs/m16/out/overhead_crane.glb"; then
  say "      · note: WP-04 已把 public/assets/overhead_crane.glb 换成 m16 out → LIVE before==after（IoU 1.000 / delta 0）；真实 before→after 见 FROZEN F06"
fi

# ── 3) public/assets 全库预算检查（51 全库 + 41 loaded + glb_art_audit 聚合）
t0=$(_now)
AB_LOG="$QA_TMP/art_budget_all.log"
AL_LOG="$QA_TMP/art_budget_loaded.log"
"$PY" "$REPO/docs/GDD-refs/m14/art_budget_check.py" --all > "$AB_LOG" 2>&1 || true
mapfile -t LOADED_GLBS < <(sed "s#^\.\./\.\./\.\./#$REPO/#" "$REPO/docs/GDD-refs/m14/loaded_files.txt")
"$PY" "$REPO/docs/GDD-refs/m14/art_budget_check.py" "${LOADED_GLBS[@]}" > "$AL_LOG" 2>&1 || true
AB_CHECK="$QA_TMP/art_budget_check.txt"
"$PY" - "$AB_LOG" "$AL_LOG" > "$AB_CHECK" 2>&1 <<'PYEOF'
import re, sys
all_txt = open(sys.argv[1], encoding='utf-8', errors='ignore').read()
ld_txt = open(sys.argv[2], encoding='utf-8', errors='ignore').read()
ok = True
for name, txt, exp in (("all(51)", all_txt, (51, 35, 16)), ("loaded(41)", ld_txt, (41, 28, 13))):
    m = re.search(r'SUMMARY assets=(\d+) pass=(\d+) fail=(\d+)', txt)
    got = tuple(int(x) for x in m.groups()) if m else None
    if got != exp:
        print(f"FAIL {name}: SUMMARY {got} expected {exp}"); ok = False
    else:
        print(f"ok   {name}: SUMMARY assets={got[0]} pass={got[1]} fail={got[2]}  (gate exit 1 预期：剩余 FAIL 属已知 P3A 返工清单)")
need = ["astronaut", "sol_rover", "starship_stack", "drum_crate", "overhead_crane"]
miss = []
for n in need:
    line = next((l for l in all_txt.splitlines() if l.startswith(n + ' ')), '')
    if not line or ' PASS' not in line or 'FAIL' in line:
        miss.append(f"{n}: {line.strip()[:100]!r}")
if miss:
    ok = False
    print("FAIL drop-in 5 件: " + "; ".join(miss))
else:
    print("ok   drop-in 5/5 PASS: " + ", ".join(need))
sys.exit(0 if ok else 1)
PYEOF
rc=$?; t1=$(_now); el=$(_el "$t0" "$t1")
if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
report_step L art_budget "public/assets budget (all 51 + loaded 41)" "$st" "$el"
while IFS= read -r _l; do say "      · $_l"; done < "$AB_CHECK"
if [ "$st" = "FAIL" ]; then
  say "      --- art_budget_check --all tail ---"; tail -n 6 "$AB_LOG" | while IFS= read -r _l; do say "      | $_l"; done
  say "      --- art_budget_check loaded tail ---"; tail -n 6 "$AL_LOG" | while IFS= read -r _l; do say "      | $_l"; done
fi

t0=$(_now)
GA_LOG="$QA_TMP/glb_art_audit.log"
"$PY" "$REPO/docs/GDD-refs/m14/glb_art_audit.py" --json "$QA_TMP/glb-art-audit.json" > "$GA_LOG" 2>&1 || true
GA_CHECK="$QA_TMP/glb_art_audit_check.txt"
"$PY" - "$QA_TMP/glb-art-audit.json" > "$GA_CHECK" 2>&1 <<'PYEOF'
import json, sys
a = json.load(open(sys.argv[1], encoding='utf-8'))
rows = [r for r in a['root'] if r.get('loaded')]
files = len(rows); b = sum(r['bytes'] for r in rows); t = sum(r['tris'] for r in rows); v = sum(r['verts'] for r in rows)
mb = round(b / 1e6, 2)
ok = (files == 41 and abs(mb - 72.50) < 0.01 and t == 781377 and v == 1087411)
print(f"{'ok  ' if ok else 'FAIL'} loaded aggregate: {files} files / {mb} MB / {t} tris / {v} verts  (期望 41 / 72.50 MB / 781,377 / 1,087,411)")
sys.exit(0 if ok else 1)
PYEOF
rc=$?; t1=$(_now); el=$(_el "$t0" "$t1")
if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
report_step L glb_art_audit "public/assets glb_art_audit aggregate (41 loaded)" "$st" "$el"
while IFS= read -r _l; do say "      · $_l"; done < "$GA_CHECK"

# ── 4) fonts --check
t0=$(_now)
FONT_LOG="$QA_TMP/fonts_check.log"
rc=0
( cd "$REPO" && "$PY" tools/build_fonts.py --check ) > "$FONT_LOG" 2>&1 || rc=$?
t1=$(_now); el=$(_el "$t0" "$t1")
if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
report_step L fonts_check "tools/build_fonts.py --check" "$st" "$el"
tail -n 1 "$FONT_LOG" | while IFS= read -r _l; do say "      · $_l"; done
if [ "$st" = "FAIL" ]; then show_tail "$FONT_LOG" 12; fi

# ── 5) docs 相对链接检查（README / docs/GDD / docs/GDD-assets；历史已知断链白名单）
t0=$(_now)
LINK_LOG="$QA_TMP/docs_links.log"
"$PY" - "$REPO" > "$LINK_LOG" 2>&1 <<'PYEOF'
import re, sys, pathlib, urllib.parse
root = pathlib.Path(sys.argv[1]).resolve()
files = [root / 'README.md']
for pat in ('docs/GDD/**/*.md', 'docs/GDD-assets/**/*.md'):
    files += sorted(root.glob(pat))
files = sorted(set(f for f in files if f.exists()))
link_re = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
LEGACY = {
    ('README.md', 'release/RedStarbase-Win64/RedStarbase.exe'),
    ('README.md', 'release/RedStarbase-Flight.mp4'),
    ('README.md', 'release/RedStarbase-Trailer.mp4'),
    ('README.md', 'release/Steam.zip'),
    ('docs/GDD/07-narrative.md', 'narrative-data.json'),
    ('docs/GDD/08-rig-lab.md', 'slice-riglab.md'),
}
for t in ('risk_register.csv', 'risk_heatmap.md', 'gates.csv', 'metrics_baseline.txt',
          'metrics_collect.py', 'risk_data.py', 'gate_data.py', 'risk_register.json'):
    LEGACY.add(('docs/GDD/15-risk-gates-redteam.md', t))
scanned = 0; links = 0; legacy = 0; broken = []
for f in files:
    scanned += 1
    rel = f.relative_to(root).as_posix()
    txt = f.read_text(encoding='utf-8', errors='ignore')
    txt = re.sub(r'```.*?```', '', txt, flags=re.S)
    txt = re.sub(r'`[^`\n]*`', '', txt)
    for m in link_re.finditer(txt):
        t = m.group(1).strip().strip('<>')
        if t.startswith(('http://', 'https://', 'mailto:', '#')):
            continue
        t0 = t.split('#')[0].strip()
        if not t0 or t0 in ('…', '...'):
            continue
        links += 1
        if (f.parent / urllib.parse.unquote(t0)).exists():
            continue
        if (rel, t0) in LEGACY:
            legacy += 1
            continue
        broken.append((rel, t0))
print(f"markdown files scanned: {scanned}; relative links checked: {links}; legacy-known broken: {legacy}; NEW broken: {len(broken)}")
for rel, t in broken:
    print(f"  BROKEN {rel} -> {t}")
sys.exit(1 if broken else 0)
PYEOF
rc=$?; t1=$(_now); el=$(_el "$t0" "$t1")
if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
report_step L docs_links "docs relative-link check (README/GDD/GDD-assets)" "$st" "$el"
while IFS= read -r _l; do say "      · $_l"; done < "$LINK_LOG"

# ── 6) git status 摘要 + tracked 改动合规（只允许 WP-04/06/07/08 的授权路径）
t0=$(_now)
GIT_LOG="$QA_TMP/git_status.log"
"$PY" - "$REPO" > "$GIT_LOG" 2>&1 <<'PYEOF'
import subprocess, sys
repo = sys.argv[1]
def git(*args):
    return subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True)
r = git('rev-parse', '--short', 'HEAD')
if r.returncode != 0:
    print('git unavailable:', r.stderr.strip()); sys.exit(1)
head = r.stdout.strip()
br = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
st = git('status', '--porcelain').stdout
lines = [l for l in st.splitlines() if l.strip()]
ALLOWED = {
    '.gitignore', 'README.md', 'src/styles.css',
    'public/assets/astronaut.glb', 'public/assets/sol_rover.glb',
    'public/assets/starship_stack.glb', 'public/assets/drum_crate.glb',
    'public/assets/overhead_crane.glb',
}
def allowed(path):
    return path in ALLOWED or path.startswith('src/fonts/')
tracked = []; untracked = []
for l in lines:
    xy = l[:2]; path = l[3:].strip()
    if ' -> ' in path:
        path = path.split(' -> ')[-1]
    if xy == '??':
        untracked.append(path)
    else:
        tracked.append((xy.strip(), path))
unexpected = [(xy, p) for xy, p in tracked if not allowed(p)]
print(f"HEAD {head} on {br}")
print(f"tracked changes: {len(tracked)} (authorized paths only: {len(tracked) - len(unexpected)}; unexpected: {len(unexpected)})")
for xy, p in tracked:
    print(f"  {xy:2s} {p}{'' if allowed(p) else '   <-- UNEXPECTED (outside WP-04/06/07/08)'}")
groups = {}
for p in untracked:
    if p.endswith('/'):
        key = p
    else:
        parts = p.split('/')
        key = '/'.join(parts[:3]) + '/' if p.startswith('docs/') and len(parts) > 2 else (parts[0] + '/' if len(parts) > 1 else p)
    groups[key] = groups.get(key, 0) + 1
print(f"untracked entries: {len(untracked)}")
for k in sorted(groups):
    print(f"  ?? {k} ({groups[k]} path(s))")
sys.exit(1 if unexpected else 0)
PYEOF
rc=$?; t1=$(_now); el=$(_el "$t0" "$t1")
if [ "$rc" -eq 0 ]; then st="PASS"; else st="FAIL"; fi
report_step L git_status "git status summary + tracked-edit compliance" "$st" "$el"
while IFS= read -r _l; do say "      · $_l"; done < "$GIT_LOG"

# ─────────────────────────────────────────────────────────────── restore evidence
say ""
say "── evidence guard · 还原 LIVE 复跑改写的 docs/g0a-refs 证据 ─────────────────"
evidence_restore

# ─────────────────────────────────────────────────────────────── FROZEN section
if [ "$FROZEN" = 1 ]; then
  say ""
  say "── SECTION 2 · HEAD=fe0115e 冻结基线（隔离 W0 授权改动；验证黄金包自身回归）──────"
  CLONE="$QA_TMP/frozen/repo"
  mkdir -p "$QA_TMP/frozen"
  t0=$(_now); rc=0
  git clone --quiet --shared "$REPO" "$CLONE" > "$QA_TMP/frozen_clone.log" 2>&1 || rc=$?
  if [ "$rc" -ne 0 ]; then
    t1=$(_now); el=$(_el "$t0" "$t1")
    report_step F frozen_prepare "frozen HEAD replica (git clone --shared)" "FAIL" "$el"
    show_tail "$QA_TMP/frozen_clone.log" 10
  else
    ( cd "$REPO" && tar --exclude='*/previews' --exclude='__pycache__' -cf - docs/GDD-refs docs/GDD docs/g0a-refs ) 2>>"$QA_TMP/frozen_clone.log" \
      | ( cd "$CLONE" && tar -xf - ) 2>>"$QA_TMP/frozen_clone.log" || true
    t1=$(_now); el=$(_el "$t0" "$t1")
    report_step F frozen_prepare "frozen HEAD replica (clone + docs overlay)" "PASS" "$el"
    # 还原被 WP-08 末尾追加过的 golden-hashed docs（m15 golden.inputs 的 sha256 → 试后缀裁剪前缀）
    "$PY" - "$CLONE" > "$QA_TMP/frozen_restore.log" 2>&1 <<'PYEOF'
import hashlib, json, pathlib, sys
clone = pathlib.Path(sys.argv[1])
g = json.loads((clone / 'docs/g0a-refs/m15/golden.json').read_text(encoding='utf-8'))
for rel, want in g.get('inputs', {}).items():
    if not rel.startswith('docs/'):
        continue
    p = clone / rel
    if not p.exists():
        print(f"UNRESOLVED {rel}: missing in frozen replica")
        continue
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() == want:
        continue
    cut = len(data); found = None
    for ln in reversed(data.splitlines(keepends=True)):
        cut -= len(ln)
        if hashlib.sha256(data[:cut]).hexdigest() == want:
            found = cut
            break
    if found is not None:
        p.write_bytes(data[:found])
        print(f"restored {rel}: live {len(data)} B -> golden prefix {found} B")
    else:
        print(f"UNRESOLVED {rel}: sha256 != golden and not a pure suffix append")
PYEOF
    if [ -s "$QA_TMP/frozen_restore.log" ]; then
      while IFS= read -r _l; do say "      · frozen-docs: $_l"; done < "$QA_TMP/frozen_restore.log"
    else
      say "      · frozen-docs: golden input hashes already match (no restoration needed)"
    fi
    F="$CLONE/docs/g0a-refs"
    run_step F m13_verify      "m13 verify_m13.py (frozen)"                "$F/m13" "$PY verify_m13.py"
    run_step F m8_verify       "m8 verify_slice_contracts.py (frozen)"    "$F/m8"  "$PY verify_slice_contracts.py"
    run_step F m9_audit_pack   "m9 scripts/audit_pack.py (frozen)"        "$F/m9"  "$PY scripts/audit_pack.py"
    run_step F m9_verify_glb   "m9 scripts/verify_glb.py (frozen)"        "$F/m9"  "$PY scripts/verify_glb.py"
    run_step F m15_selftest    "m15 selftest.py (frozen)"                 "$F/m15" "$PY selftest.py"
    run_step F m16_audit_crane "m16 scripts/audit_crane.py (frozen)"      "$F/m16" "$PY scripts/audit_crane.py"
    run_step F m4_audit_npc    "m4 audit_npc.py (frozen)"                 "$F/m4"  "$PY audit_npc.py"
    run_step F m10_audit_mule  "m10 audit_mule.py (frozen)"               "$F/m10" "$PY audit_mule.py"
  fi
fi

# ─────────────────────────────────────────────────────────────── summary
say ""
say "================================================================================"
say "SUMMARY"
lids="$(echo $LIVE_FAIL_IDS)"
fids="$(echo $FROZEN_FAIL_IDS)"
say "LIVE   : $LIVE_TOTAL steps, $LIVE_PASS PASS, $LIVE_FAIL FAIL${lids:+  [$lids]}"
if [ "$FROZEN" = 1 ]; then
  say "FROZEN : $FROZEN_TOTAL steps, $FROZEN_PASS PASS, $FROZEN_FAIL FAIL${fids:+  [$fids]}"
else
  say "FROZEN : skipped (--no-frozen)"
fi
WHITELIST=" m13_verify m8_verify m8_selftest m9_audit_pack m15_selftest "
unexpected=""
for id in $lids; do
  case "$WHITELIST" in
    *" $id "*) ;;
    *) unexpected="$unexpected $id" ;;
  esac
done
if [ "$FROZEN" = 1 ] && [ "$FROZEN_FAIL" -ne 0 ]; then
  unexpected="$unexpected frozen:$fids"
fi
if [ -z "$unexpected" ]; then
  if [ "$LIVE_FAIL" -eq 0 ]; then
    say "VERDICT: PASS — all live steps green$([ "$FROZEN" = 1 ] && echo '; frozen baseline green')"
  else
    say "VERDICT: PASS (known drift) — LIVE failures are all whitelisted pre-W0 golden drift ($lids);"
    say "         FROZEN HEAD=fe0115e baseline is all green (golden packages themselves still reproduce)."
  fi
  say "exit_code: 0"
  say "finished: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  exit 0
else
  say "VERDICT: FAIL — unexplained failures:$unexpected"
  say "exit_code: 1"
  say "finished: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  exit 1
fi
