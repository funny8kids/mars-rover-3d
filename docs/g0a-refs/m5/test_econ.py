#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B5 回归测试：对 econ-golden.json 的冻结数值做断言，并复跑确定性核心。
Run (cwd=.ultramath/smy1jjz8j/m5): python3 test_econ.py   # rc=0 才通过
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import econ_model as E  # noqa: E402

G = json.loads((HERE / "econ-golden.json").read_text(encoding="utf-8"))
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + str(detail)) if detail != "" else ""))
    if not ok:
        fails.append(name)


check("schema", G["schema"] == E.SCHEMA, G["schema"])
check("golden assertions 45/45", G["summary"]["fail"] == 0 and G["summary"]["total"] >= 45, G["summary"])
sc = G["scenarios"]
check("G0-a scores", [r["score"] for r in sc["G0a"]["score_scenarios"]] == [85.3, 63.3, 68.7, 31.5])
check("G0-b balances", {k: v["balance"] for k, v in sc["G0a"]["g0b_rig_preview"]["choices"].items()} == {"light1": 170, "cargo1": 110, "batt1": 30})
check("P2AA mainline/total", abs(sc["P2AA"]["mainline_min"] - 273.0) < 1e-9 and abs(sc["P2AA"]["total_h"] - 11.463) < 0.01)
check("P2AA catalog/share", G["catalogs"]["P2AA"]["total"] == 17120 and abs(sc["P2AA"]["mainline_share_catalog_pct"] - 52.95) < 0.02)
check("P3A catalog/sink", G["catalogs"]["P3A"]["total"] == 44400 and G["catalogs"]["P3A"]["sink_total"] == 53400)
check("P3A legacy share", abs(sc["P3A_legacy"]["mainline_share_catalog_pct"] - 47.74) < 0.02)
check("P3A tce share", abs(sc["P3A_tce"]["mainline_share_catalog_pct"] - 51.39) < 0.02)
check("first upgrade 10-20", 10 <= sc["P2AA"]["t_first_upgrade_min"] <= 20 and 10 <= sc["P3A_legacy"]["t_first_upgrade_min"] <= 20,
      [sc["P2AA"]["t_first_upgrade_min"], sc["P3A_legacy"]["t_first_upgrade_min"]])
check("act1 scope <=70%", sc["P2AA"]["act1_scope_complete_frac_of_act1"] <= 0.70 and sc["P3A_legacy"]["act1_scope_complete_frac_of_act1"] <= 0.70)
check("saturation 40-70%", all(0.40 <= sc[k]["t_sink_saturated_frac_total"] <= 0.70 for k in ("P2AA", "P3A_legacy", "P3A_tce")))
check("old 1.4 20h 5080", G["inflation_fixes"]["fix1_contract_sol"]["storm_760_sol240"] == {"before": 5080, "after": 1000, "ratio": 5.08})
check("PB nightshift 474", G["inflation_fixes"]["fix3_score_to_PT"]["nightshift_3799"] == 474)
check("gates P3A ok", all(g["ok"] for g in G["gates"]["P3A"]) and all(g["ok"] for g in G["gates"]["P2AA"]))
check("m7 crosscheck frozen", G["m7_crosscheck"]["matches_frozen_tce_report"] is True)
check("m7 unified mean 775", G["m7_crosscheck"]["unified_reward_stats"]["mean"] == 775.0)

# 复跑确定性核心（少量 MC；只比非 MC 数值）
fresh, _ = E.build_all(E.REPO, runs=10)
check("rebuild deterministic P3A", fresh["scenarios"]["P3A_tce"]["income_mainline"] == sc["P3A_tce"]["income_mainline"])
check("rebuild deterministic P2AA", fresh["scenarios"]["P2AA"]["income_mainline"] == sc["P2AA"]["income_mainline"])
check("rebuild anchors", fresh["source_anchors_missing"] == [] and len(fresh["source_anchors"]) == len(G["source_anchors"]))

print("\n" + ("ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
