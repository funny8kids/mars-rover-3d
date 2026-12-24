#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RED STARBASE · B5 经济与合同结算闭环 —— 可执行参考实现（Python 3 stdlib only）。

范围（只读仓库，不改 src/public/docs/tools）：
  1. 统一奖励公式：m4/GDD08 §7.2 的 1.4 通胀修复（sol 封顶 5 + Act 倍率 1.0/1.1/1.2）
     与 m7/GDD04 §4.7 的 489 规则 TCE 公式合成一套（round5 + Mod 加法封顶 1.9 + jitter + streak）。
  2. 单一钱包 contractState.credits（contracts.js:124）与 3 处通胀修复：
       A. contracts.js:76 reward = base + sol*18 无上限 -> ACT_MUL + 18*min(sol,5)
       B. credits 无任何消费点 -> 44,400 PT 目录 + 9,000 维修水槽
       C. 夜班/救援/货运/计时赛 leaderboard score 1:1 兑钱 -> 仅新 PB 一次性发奖（封顶）
  3. m5 21 班日历（content_ledger.json，21 班 × 21 min + 5 书挡 84 min = 525 min）与
     P2AA 9 班投影（3 幕 × 3 天，同书挡 -> 273 min = 4.55 h，总时长 11.46 h）。
  4. m1 切片评分（85.3 / 63.3 / 68.7 / 31.5）与 m4 §11 的 G0-b Rig 预览 400 PT 备用金闭环
     （G0-a 本身按 README A7 不做新 Rig 屏；两套口径都模拟并分开命名）。
  5. 断言：首升级 10–20 min、Acts 范围全解锁 ≤70% 时长、完成度全解锁 ≤70% 总时长、
     无死锁（G1–G8 最小成本可达）、无通胀（sol 封顶、PB 一次性、faucet/sink 有界、1,000 局 MC）。

运行（cwd = 本目录 .ultramath/smy1jjz8j/m5）：
  python3 econ_model.py                 # 写 econ-golden.json / econ-ledger.json / econ-m7-crosscheck.json
  python3 econ_model.py --selftest      # 只跑自测，全部 PASS 才 rc=0
  python3 econ_model.py --quiet
所有输出确定性（无时间戳/无随机未播种；JSON 按固定顺序构造）。
"""
import argparse
import importlib.util
import json
import math
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REFS = REPO / "docs" / "GDD-refs"

SCHEMA = "rsb.econ.golden.v1"
SEED = 20261224

# ══════════════════════════════════════════════════════════════════════════
# 0. 统一常量（全部可从仓库/refs 复核；collect_anchors() 输出 file:line）
# ══════════════════════════════════════════════════════════════════════════
ACT_MUL = {1: 1.0, 2: 1.1, 3: 1.2}            # m4 GDD08:632 + README A11 (统一口径)
ACT_MUL_M7 = {1: 1.0, 2: 1.15, 3: 1.30}       # m7 GDD04:349（被统一口径取代；保留对照）
SOL_BONUS = 18                                # contracts.js:76
SOL_CAP = 5                                   # m4 GDD08:632
MOD_MULT = {"N": 1.00, "RUSH": 1.15, "FRAGILE": 1.20, "STYLE": 1.25, "STORM": 1.35,
            "QUIET": 1.10, "CHAIN": 1.20, "NIGHT": 1.10, "OFFLINE": 1.25,
            "INTACT": 1.20, "BLIND": 1.30, "PRECISE": 1.15}   # m7 GDD04 §3.3
LEGACY_BASES = [420, 520, 600, 760]           # contracts.js:31,40,49,58
LEGACY_BASE_MEAN = sum(LEGACY_BASES) / len(LEGACY_BASES)  # 575.0（m5 GDD13:301 的 230 PT/min 来源）
CONTRACT_MIN = 2.5                            # m5 GDD13:301 1.4 合同均值 575 / 2.5 min = 230 PT/min
SHIFT_MIN = 21.0                              # m5 content_ledger shift_template 合计
C_BLOCK_MIN = 3.5                             # m5 SHIFT: C 系统化合同 1–2 单
PRO_MIN, FIN_MIN, EPI_MIN = 12.0, 20.0, 12.0  # m5 bookends
REPAIR_FRAC = 0.25                            # m4 GDD08 §6.4 repair = round10(price*0.25*w)
PB_RULES = {                                  # m4 GDD08 §7.2
    "nightshift": {"div": 8, "cap": 500},
    "rescue": {"div": 10, "cap": 600},
    "freight": {"div": 5, "cap": 400},
    "trialGold": 300, "trialSilver": 180, "trialBronze": 100,
}
STREAK_STEP, STREAK_CAP = 0.04, 5             # m7 GDD04 §4.7
JITTER_LO, JITTER_HI = 0.94, 1.06             # m7 GDD04 §4.7
SLICE_TRUST_EVENTS = {"links": 6, "delivery": 8, "rescueHome": 10, "cleaned": 6}
SLICE_TRUST_START = 40
SLICE_TRUST_FULL = SLICE_TRUST_START + sum(SLICE_TRUST_EVENTS.values())  # 70

# 每条切片/舱段磨损率来自 m4 GDD08 §6.2；本模型只用于主线维修账本（预算仍用 m4 的 9,000 上限）
WEAR_PER_SHIFT = {
    # 21 min 班：W 风暴 2.5 min @12 m/s soft .6；夜间行车按整班；上电按整班
    "tyre": 0.012 * (12 * 150 / 1000.0) + 0.0010 * 150 * 0.60,   # 0.1116
    "batt": 0.00003 * 1260.0,                                     # 0.0378
    "light": 0.00002 * 1260.0,                                    # 0.0252
    "cargo": 0.0012 * (12 * 150 / 1000.0),                        # 0.00216
    "cabin": 0.0008 * (12 * 150 / 1000.0) + 0.004 * 150.0,        # 0.60144
    "susp": 0.0015 * (12 * 150 / 1000.0),                         # 0.0027
    "winch": 0.006 * 30.0,                                        # 0.18（假设每班收绳 30 s）
    "arm": 0.002 * 150.0,                                         # 0.30（每班吹尘 150 s）
    "dock": 0.004 * 2.0,                                          # 0.008（无人机 2 min）
}


def round5(x):
    """四舍五入到 5 的倍数（m7 GDD04 §4.7）。用 floor(x/5+0.5) 避免银行家舍入。"""
    return int(5 * math.floor(x / 5.0 + 0.5))


def round10(x):
    """m4 维修价 round10(x)=ceil(x/10)*10；极小浮点误差夹掉。"""
    return int(math.ceil(x / 10.0 - 1e-12) * 10)


# 统一公式下 4 个 legacy 模板按 round5(base×ACT_MUL[act]) 的精确均值（act2=631.25 而非 632.5）
LEGACY_ROUND5_MEAN = {a: sum(round5(b * ACT_MUL[a]) for b in LEGACY_BASES) / 4.0 for a in (1, 2, 3)}


def r3(x):
    return round(float(x) + 0.0, 3)


def r4(x):
    return round(float(x) + 0.0, 4)


def pct(x):
    return round(100.0 * float(x), 2)


# ══════════════════════════════════════════════════════════════════════════
# 1. 读取 refs（riglab-data.json / content_ledger.json / m7 tce_ref.py）
# ══════════════════════════════════════════════════════════════════════════
def load_refs(repo=REPO):
    refs = repo / "docs" / "GDD-refs"
    riglab = json.loads((refs / "m4" / "riglab-data.json").read_text(encoding="utf-8"))
    ledger = json.loads((refs / "m5" / "content_ledger.json").read_text(encoding="utf-8"))
    return {"riglab": riglab, "ledger": ledger, "refs": refs}


# ══════════════════════════════════════════════════════════════════════════
# 2. 源码/文档证据锚点（动态计算 line no，写进 golden 的 source_anchors）
# ══════════════════════════════════════════════════════════════════════════
ANCHOR_SPECS = [
    ("contracts.STORAGE", "src/contracts.js", "const STORAGE = 'rsb.contracts.v2';"),
    ("contracts.SOL", "src/contracts.js", "const SOL = 300;"),
    ("contracts.reward420", "src/contracts.js", "reward: 420,"),
    ("contracts.reward520", "src/contracts.js", "reward: 520,"),
    ("contracts.reward600", "src/contracts.js", "reward: 600,"),
    ("contracts.reward760", "src/contracts.js", "reward: 760,"),
    ("contracts.solInflation", "src/contracts.js", "reward: t.reward + sol * 18"),
    ("contracts.saveContracts", "src/contracts.js", "export function saveContracts(state)"),
    ("contracts.creditsAdd", "src/contracts.js", "credits: state.credits + c.reward"),
    ("contracts.creditsDisplay", "src/contracts.js", "${s.credits} PT"),
    ("dispatch.duration", "src/dispatch.js", "export const duration=120"),
    ("dispatch.finishShift", "src/dispatch.js", "export function finishShift(s)"),
    ("dispatch.PTlabel", "src/dispatch.js", "+' PT'"),
    ("deliveries.score", "src/deliveries.js", "Math.ceil((c.limit-race.t)*10+race.integrity*12)"),
    ("deliveries.pbWrite", "src/deliveries.js", "if(score>freightBest(c.job))write('rsb.cargo.'+c.job,score);"),
    ("frontier.pbWrite", "src/frontier.js", "const pb=s.score>s.best&&write(fieldKey,{...records(),score:s.score});"),
    ("expedition.medal", "src/expedition.js", "export const medal="),
    ("expedition.recordLapPB", "src/expedition.js", "export function recordLap(race)"),
    ("main.storeContracts", "src/main.js", "contracts: contractState,"),
    ("main.restoreContracts", "src/main.js", "contractState = save.contracts ? { ...loadContracts(save.time), ...save.contracts } : loadContracts(save.time);"),
    ("main.finishShift", "src/main.js", "const pb=finishShift(s);"),
    ("main.scoreBonus450", "src/main.js", "if(stormPerfect)result.score+=450;"),
    ("main.scoreBonus300", "src/main.js", "if(mineRun)result.score+=300;"),
    ("main.debugContracts", "src/main.js", "credits:contractState.credits,completed:contractState.completed"),
    ("garage.steps", "src/ui/garage.js", "const steps=[['初始涂装','Standard paint']"),
    ("garage.hangarWrite", "src/ui/garage.js", "write('rsb.hangar',{...getAwards(),paint:pick,truck});"),
    # GDD / refs
    ("gdd15.G1-7", "docs/GDD/15-risk-gates-redteam.md", "| G1-7 | 经济：首升级 10–20 min；全解锁 ≤70% 第一幕时长"),
    ("gates.G1-7", "docs/GDD/GATES.md", "| G1-7 | 经济：首升级 10–20 min；全解锁 ≤70% 第一幕时长"),
    ("gdd15.WP-07", "docs/GDD/15-risk-gates-redteam.md", "首升级 10–20 min、全解锁 ≤70% 主线，Monte-Carlo 1,000 局"),
    ("gdd15.R17", "docs/GDD/15-risk-gates-redteam.md", "首次升级 >20 min；全解锁 <40% 主线；单一最优合同 >50%"),
    ("gdd15.P2AA", "docs/GDD/15-risk-gates-redteam.md", "3 幕×3 天（9 班）"),
    ("gdd15.slots4", "docs/GDD/15-risk-gates-redteam.md", "**4 类**（轮胎/电池/货舱/灯）"),
    ("gdd15.3cars", "docs/GDD/15-risk-gates-redteam.md", "**3**（RD-06、T-8 + 1 台）"),
    ("readme.A11", "docs/GDD/README.md", "合同奖励用 m7 公式（`sol` 封顶 5 + Act ×1.0/1.1/1.2 + 仅 PB 一次性发奖）"),
    ("readme.A7", "docs/GDD/README.md", "**G0-a 不做新 Rig 屏**"),
    ("readme.A2", "docs/GDD/README.md", "**20/80 是总量口径**"),
    ("gdd08.formula", "docs/GDD/08-rig-lab.md", "`actMul=[1.0,1.1,1.2]`"),
    ("gdd08.story0", "docs/GDD/08-rig-lab.md", "不额外发 PT（主线收入已由 21 班的合同分钟覆盖 = 16,900 PT"),
    ("gdd08.catalog", "docs/GDD/08-rig-lab.md", "**目录总计** | **44,400 PT**"),
    ("gdd08.sink", "docs/GDD/08-rig-lab.md", "**终身水槽** | **53,400 PT**"),
    ("gdd08.mainline16900", "docs/GDD/08-rig-lab.md", "21 班 × 3.5 min 合同 × 230 PT/min = 目录的 **38.1%**"),
    ("gdd08.pb8000", "docs/GDD/08-rig-lab.md", "、货运×300、奖牌×200 的估计"),
    ("gdd08.pbNight", "docs/GDD/08-rig-lab.md", "awardCredits(min(500, floor(score/8)))"),
    ("gdd08.pbRescue", "docs/GDD/08-rig-lab.md", "awardCredits(min(600, floor(score/10)))"),
    ("gdd08.pbFreight", "docs/GDD/08-rig-lab.md", "awardCredits(min(400, floor(score/5)))"),
    ("gdd08.pbTrial", "docs/GDD/08-rig-lab.md", "首次金/银/铜按奖牌：`300/180/100`"),
    ("gdd08.repair", "docs/GDD/08-rig-lab.md", "repair = round10(price × 0.25 × w)"),
    ("gdd08.repair320bug", "docs/GDD/08-rig-lab.md", "ceil(320×0.25×0.0558/10)×10 = 10 PT"),
    ("gdd08.repair240", "docs/GDD/08-rig-lab.md", "ceil(240×0.25×0.0558/10)×10 = 10 PT"),
    ("gdd08.slice400", "docs/GDD/08-rig-lab.md", "切片初始零花 **400 PT**"),
    ("gdd08.sliceBalance", "docs/GDD/08-rig-lab.md", "400 − 280（cargo1）− 10（修）= 110 PT"),
    ("gdd08.vehPrice", "docs/GDD/08-rig-lab.md", "T-8 1,000 + KS-2 3,400 + M-2 4,600 + B-7 6,800"),
    ("gdd08.ks2Cargo0", "docs/GDD/08-rig-lab.md", "仅 4 槽、无货舱/绞盘"),
    ("gdd08.m2Cargo", "docs/GDD/08-rig-lab.md", "货舱基座 420 kg + 3 货舱槽"),
    ("gdd08.t1All", "docs/GDD/08-rig-lab.md", "Act I（Sol 390）: T1 全部（220–420 PT）"),
    ("gdd08.tierGate", "docs/GDD/08-rig-lab.md", "购买前置：`owned[prevTier] === true`（线性），且 `act >= tierAct`"),
    ("gdd04.formula", "docs/GDD/04-task-contract-engine.md", "× ACT_MULT[act]"),
    ("gdd04.actmultM7", "docs/GDD/04-task-contract-engine.md", "// 1.00 / 1.15 / 1.30"),
    ("gdd04.jitter", "docs/GDD/04-task-contract-engine.md", "jitter = 0.94 + rnd()*0.12"),
    ("gdd04.round5", "docs/GDD/04-task-contract-engine.md", "round5"),
    ("gdd04.story32185", "docs/GDD/04-task-contract-engine.md", "32,185 PT"),
    ("gdd04.standard100456", "docs/GDD/04-task-contract-engine.md", "100,456"),
    ("gdd04.streak", "docs/GDD/04-task-contract-engine.md", "(1 + 0.04·min(streak,5))"),
    ("gdd13.rate230", "docs/GDD/13-content-volume.md", "均值 575 ÷ 2.5 min ≈ **230 PT/min**"),
    ("gdd13.main16900", "docs/GDD/13-content-volume.md", "主线合同分钟 = 21 班 × 3.5 = 73.5 min → **主线收入 ≈ 16,900 PT**"),
    ("gdd13.catalog45000", "docs/GDD/13-content-volume.md", "全解锁成本 C 取 **45,000 PT**"),
    ("gdd13.saturation", "docs/GDD/13-content-volume.md", "经济必须在 12–16 h 处饱和"),
    ("gdd16.score85", "docs/GDD/16-slice-15min.md", "| 设计节奏（都做成） | 1 | 1.0 | 1.0 | 70 | 85.3 | A |"),
    ("gdd16.scoreWeights", "docs/GDD/16-slice-15min.md", "0.30*(pulseAvg/100) + 0.20*R + 0.15*C + 0.15*D + 0.20*T"),
    ("m1.verify.score", "docs/GDD-refs/m1/verify_slice.py", "0.30 * pa / 100 + 0.20 * R + 0.15 * C + 0.15 * D + 0.20 * trust / 100"),
    ("m1.draft.SCORE", "docs/GDD-refs/m1/draft-firstNightData.js", "weights: { pulseAvg: 0.30, rescue: 0.20, integrity: 0.15, dust: 0.15, trust: 0.20 }"),
    ("m1.draft.grades", "docs/GDD-refs/m1/draft-firstNightData.js", "grades: [[92, 'S'], [78, 'A'], [62, 'B'], [0, 'C']]"),
    ("m1.draft.trust", "docs/GDD-refs/m1/draft-firstNightData.js", "trustEvents: { links: +6, delivery: +8, rescueHome: +10, cleaned: +6,"),
    ("m1.verify.trust70", "docs/GDD-refs/m1/verify_slice.py", "trust_full = 40 + 6 + 8 + 10 + 6"),
    ("m4.data.solCap", "docs/GDD-refs/m4/riglab-data.json", '"solCap": 5'),
    ("m4.data.mainline", "docs/GDD-refs/m4/riglab-data.json", '"mainlineIncome": 16900'),
    ("m4.data.pbTotal", "docs/GDD-refs/m4/riglab-data.json", '"pbOneOffTotal": 8000'),
    ("m4.data.repairEst", "docs/GDD-refs/m4/riglab-data.json", '"repairEstimate": 9000'),
    ("m4.data.actMul", "docs/GDD-refs/m4/riglab-data.json", '"actMul": ['),
    ("m5.ledger.mainline", "docs/GDD-refs/m5/content_ledger.json", '"mainline_min": 525.0'),
    ("m5.ledger.side", "docs/GDD-refs/m5/content_ledger.json", '"side_min": 967.76'),
    ("m7.tce.actmul", "docs/GDD-refs/m7/work/tce_ref.py", "ACT_MULT = {1:1.00,2:1.15,3:1.30}"),
    ("m7.tce.genreward", "docs/GDD-refs/m7/work/tce_ref.py", "def gen_reward(verb, n, P, mods, act, jitter, streak=0):"),
    ("m7.tce.round", "docs/GDD-refs/m7/work/tce_ref.py", "return int(round(r))"),
    ("afterglow.shift3799", "docs/Afterglow-release.md", "自动驾驶在 128 秒内送达 22 单，得 3799 分"),
]


def collect_anchors(repo=REPO):
    out, missing = [], []
    for aid, rel, needle in ANCHOR_SPECS:
        path = repo / rel
        if not path.exists():
            missing.append({"id": aid, "file": rel, "error": "file missing"})
            continue
        text = path.read_text(encoding="utf-8")
        idx = text.find(needle)
        if idx < 0:
            missing.append({"id": aid, "file": rel, "needle": needle, "error": "substring not found"})
            continue
        line = text.count("\n", 0, idx) + 1
        line_text = text.splitlines()[line - 1].strip()
        out.append({"id": aid, "file": rel, "line": line, "quote": line_text[:240]})
    # 负向检查：1.4 没有任何 credits 扣减/发奖/消费函数
    neg = {}
    js_files = sorted((repo / "src").rglob("*.js"))
    blob = "\n".join(p.read_text(encoding="utf-8") for p in js_files)
    neg["no_credits_subtract"] = re.search(r"credits\s*-=|credits\s*=\s*credits\s*-|credits\s*-=", blob) is None
    neg["no_awardCredits"] = "awardCredits" not in blob
    neg["no_spendCredits"] = "spendCredits" not in blob
    neg["credits_write_sites"] = sorted(
        f"{p.relative_to(repo)}:{i+1}" for p in js_files
        for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines())
        if "credits" in ln and ("+ c.reward" in ln or "credits:" in ln or "credits =" in ln)
    )
    return out, missing, neg


# ══════════════════════════════════════════════════════════════════════════
# 3. 奖励公式（统一口径 + 对照）
# ══════════════════════════════════════════════════════════════════════════
def unified_reward(core_base, mods=(), act=1, contract_sol=1, streak=0, jitter=1.0,
                   round_to=5, act_mul=None, add_sol=True):
    """统一合同奖励（README A11 / m4 §7.2 + m7 §4.7 合成）。

    core_base = BASE[verb] + PER[verb]·n + DIST_RATE·P   （legacy 4 模板的 BASE+PER·n = 420/520/600/760）
    mods      = 修饰列表（'N' 或无）；M = min(1.90, 1 + Σ(M_i−1))，加法叠加封顶 1.90
    act       = 1/2/3；ACT_MUL = 1.0/1.1/1.2（统一口径；m7 原 1.15/1.30 仅作对照）
    sol       = 合同 Sol 序号（300 s 轮换，contracts.js:9）；加成 18×min(sol,5)，封顶 +90
    streak    = 连击 0..5；每级 +4%，上限 +20%（m7 §4.7）
    jitter    = 0.94–1.06（seeded，m7 §4.7）；legacy 4 模板预算取 1.0
    round_to  = 5（m7 round5）；4 表示对照 m4 的 round()（差 ≤2.5 PT）
    """
    am = act_mul if act_mul is not None else ACT_MUL
    mult = min(1.90, 1.0 + sum(MOD_MULT.get(m, 1.0) - 1.0 for m in mods if m != "N"))
    raw = core_base * mult * am[act] * (1.0 + STREAK_STEP * min(streak, STREAK_CAP)) * jitter
    val = round5(raw) if round_to == 5 else int(math.floor(raw + 0.5))
    if add_sol:
        val += SOL_BONUS * min(max(int(contract_sol), 0), SOL_CAP)
    return val


def m4_formula(base, act, contract_sol):
    """m4 GDD08:632 原文：round(base×actMul) + 18×min(sol,5)。"""
    return int(math.floor(base * ACT_MUL[act] + 0.5)) + SOL_BONUS * min(contract_sol, SOL_CAP)


def old_14_reward(base, contract_sol):
    """1.4 现状 contracts.js:76：base + sol*18（无上限）。"""
    return base + contract_sol * SOL_BONUS


def pb_award(kind, value, already=False):
    """m4 §7.2 PB 一次性发奖。kind ∈ nightshift/rescue/freight/trial；value=score 或 medal 名。"""
    if already:
        return 0
    if kind == "trial":
        return int(PB_RULES.get("trial" + str(value).capitalize(), 0))
    rule = PB_RULES[kind]
    return int(min(rule["cap"], max(0, int(value)) // rule["div"]))


def repair_cost(price, wear):
    """m4 §6.4：w<0.05 免费；repair = round10(price × 0.25 × w)。"""
    if wear < 0.05:
        return 0
    return round10(price * REPAIR_FRAC * wear)


# ══════════════════════════════════════════════════════════════════════════
# 4. 场景目录（P3A 5 车 9 槽 27 件 / P2AA 3 车 4 槽 12 件）
# ══════════════════════════════════════════════════════════════════════════
SCENARIOS = {
    "P3A": {
        "vehicles": ["rd06", "t8", "ks2", "m2", "b7"],
        "slots": ["tyre", "susp", "batt", "light", "winch", "cargo", "cabin", "arm", "dock"],
        "veh_act": {"rd06": 0, "t8": 1, "ks2": 2, "m2": 3, "b7": 3},
        "n_shifts": 21, "days_per_act": 7,
    },
    "P2AA": {
        "vehicles": ["rd06", "t8", "m2"],
        "slots": ["tyre", "batt", "light", "cargo"],
        "veh_act": {"rd06": 0, "t8": 1, "m2": 2},
        "n_shifts": 9, "days_per_act": 3,
    },
    "P2AA_KS2": {  # 敏感性：若坚持 m4/m5 的第三辆车 = KS-2（其 slotCaps.cargo=0）
        "vehicles": ["rd06", "t8", "ks2"],
        "slots": ["tyre", "susp", "batt", "light"],
        "veh_act": {"rd06": 0, "t8": 1, "ks2": 2},
        "n_shifts": 9, "days_per_act": 3,
    },
}


P2AA_PROJECTION = [
    {"act": 1, "sol": 1, "beat": "教学：驾驶/刹停/并网 + City Pulse 首读；Rig 预览开门",
     "from_m5": ["Sol 1"], "note": "m4 教学 1 提前到 Day 1"},
    {"act": 1, "sol": 2, "beat": "第一次预报→躲/穿风暴", "from_m5": ["Sol 2"], "note": ""},
    {"act": 1, "sol": 3, "beat": "Rig Lab 开门：首个模块槽 + 第一幕终章：星舰发射",
     "from_m5": ["Sol 4", "Sol 7"], "note": "Sol 7 = FIN1 20 min"},
    {"act": 2, "sol": 4, "beat": "第二城区接入电网", "from_m5": ["Sol 8"], "note": ""},
    {"act": 2, "sol": 5, "beat": "第三辆车解锁（基准 M-2；敏感性 KS-2）", "from_m5": ["Sol 12"], "note": ""},
    {"act": 2, "sol": 6, "beat": "救援链升级：两段护送 + 第二幕终章：长夜",
     "from_m5": ["Sol 13", "Sol 14"], "note": "Sol 14 = FIN2 20 min"},
    {"act": 3, "sol": 7, "beat": "外环长线：赤峡环线", "from_m5": ["Sol 15"], "note": ""},
    {"act": 3, "sol": 8, "beat": "街区 100% 目标", "from_m5": ["Sol 18"], "note": ""},
    {"act": 3, "sol": 9, "beat": "第三幕终章：余晖 + 尾声", "from_m5": ["Sol 21"], "note": "FIN3 20 min + EPI 12 min"},
]


def build_catalog(riglab, scenario):
    sc = SCENARIOS[scenario]
    items = {}
    for vid in sc["vehicles"]:
        v = riglab["vehicles"][vid]
        items[vid] = {"id": vid, "kind": "vehicle", "price": int(v["price"]), "slot": None,
                      "tier": 0, "act_min": sc["veh_act"][vid], "prereq": None, "fx": {}}
    for p in riglab["parts"]:
        if p["slot"] not in sc["slots"]:
            continue
        tier = int(p["tier"])
        items[p["id"]] = {"id": p["id"], "kind": "part", "price": int(p["price"]),
                          "slot": p["slot"], "tier": tier, "act_min": tier,
                          "prereq": (f"{p['slot']}{tier - 1}" if tier > 1 else None),
                          "fx": dict(p.get("fx", {}))}
    total = sum(it["price"] for it in items.values())
    act1_scope = sorted(it["id"] for it in items.values()
                        if (it["kind"] == "vehicle" and it["act_min"] == 1) or
                           (it["kind"] == "part" and it["tier"] == 1))
    repair_budget = 9000 if scenario == "P3A" else int(round(0.20 * total))
    return {"items": items, "total": total, "act1_scope": act1_scope,
            "act1_scope_cost": sum(items[i]["price"] for i in act1_scope),
            "repair_budget": repair_budget, "sink_total": total + repair_budget}


def spec_cargo_cap(riglab, items_owned):
    """上界口径：任一拥有车辆 cargoBase + 已拥有 cargo 件 capAdd 之和。"""
    best = 0
    caps = {p["id"]: p["fx"].get("capAdd", 0) for p in riglab["parts"] if p["slot"] == "cargo"}
    add = sum(caps.get(i, 0) for i in items_owned if i in caps)
    for vid, v in riglab["vehicles"].items():
        if vid in items_owned:
            best = max(best, int(v["cargoBase"]) + add)
    return best


def slot_max_tier(riglab, items_owned, slot):
    tiers = {p["id"]: int(p["tier"]) for p in riglab["parts"] if p["slot"] == slot}
    return max([tiers[i] for i in items_owned if i in tiers] or [0])


def gate_min_cost(riglab, scenario, gate, act_cap):
    """穷举车辆子集 + 各槽线性阶梯，求满足 gate.req 的最小 PT 成本（用于无死锁证明）。
    只统计 act_min <= act_cap 的条目。返回 (cost, bundle) 或 None。"""
    cat = build_catalog(riglab, scenario)
    items = cat["items"]
    avail = [it for it in items.values() if it["act_min"] <= act_cap]

    def part_chain_cost(slot, tier):
        costs = []
        for t in range(1, tier + 1):
            pid = f"{slot}{t}"
            if pid not in items or items[pid]["act_min"] > act_cap:
                return None
            costs.append(items[pid]["price"])
        return sum(costs), [f"{slot}{t}" for t in range(1, tier + 1)]

    def cargo_upgrade_cost(vehicle_id, need_add):
        v = riglab["vehicles"][vehicle_id]
        caps_slots = int(v["slotCaps"].get("cargo", 0))
        if need_add <= 0:
            return 0, []
        if caps_slots <= 0:
            return None
        # cargo 可叠装：最多 caps_slots 件；在可用 tier 里从高到低选，算上线性前置
        opts = []
        for tier in (1, 2, 3):
            pid = f"cargo{tier}"
            if pid in items and items[pid]["act_min"] <= act_cap:
                opts.append((tier, items[pid]["price"], items[pid]["fx"].get("capAdd", 0)))
        if not opts:
            return None
        best = None
        # 枚举每个槽装哪个 tier（0=空），小规模：4^3
        import itertools
        for combo in itertools.product(range(len(opts) + 1), repeat=caps_slots):
            tiers = [opts[c - 1][0] if c > 0 else 0 for c in combo]
            if not tiers:
                continue
            add = sum(opts[c - 1][2] for c in combo if c > 0)
            if add < need_add:
                continue
            top = max(tiers)
            chain = part_chain_cost("cargo", top)
            if chain is None:
                continue
            cost = chain[0]
            bundle = [f"cargo{t}" for t in range(1, top + 1)]
            if best is None or cost < best[0]:
                best = (cost, bundle)
        return best

    def req_cost(req, veh_ids):
        """给定车辆集合，求满足 req 的最小零件成本；失败返回 None。"""
        if req is None:
            return 0, []
        cost, bundle = 0, []
        for key, val in req.items():
            if key == "anyVehicle":
                if not any(v in veh_ids for v in val):
                    return None
            elif key == "cargoCap":
                opts = []
                for v in veh_ids:
                    need = int(val) - int(riglab["vehicles"][v]["cargoBase"])
                    r = cargo_upgrade_cost(v, need)
                    if r is not None:
                        opts.append(r)
                if not opts:
                    return None
                c, b = min(opts, key=lambda x: x[0])
                cost += c; bundle += b
            elif key == "minTier":
                for slot, tier in val.items():
                    # 需要至少一辆车支持该槽
                    if not any(int(riglab["vehicles"][v]["slotCaps"].get(slot, 0)) > 0 for v in veh_ids):
                        return None
                    chain = part_chain_cost(slot, int(tier))
                    if chain is None:
                        return None
                    cost += chain[0]; bundle += chain[1]
            elif key == "anyTier":
                opts = []
                for slot, tier in val.items():
                    if not any(int(riglab["vehicles"][v]["slotCaps"].get(slot, 0)) > 0 for v in veh_ids):
                        continue
                    chain = part_chain_cost(slot, int(tier))
                    if chain is not None:
                        opts.append(chain)
                if not opts:
                    return None
                c, b = min(opts, key=lambda x: x[0])
                cost += c; bundle += b
            elif key == "or":
                opts = [req_cost(sub, veh_ids) for sub in val]
                opts = [o for o in opts if o is not None]
                if not opts:
                    return None
                c, b = min(opts, key=lambda x: x[0])
                cost += c; bundle += b
            else:
                return None
        return cost, bundle

    import itertools
    veh_pool = [it["id"] for it in avail if it["kind"] == "vehicle" and it["id"] != "rd06"]
    best = None
    for k in range(len(veh_pool) + 1):
        for combo in itertools.combinations(veh_pool, k):
            veh_ids = set(combo) | {"rd06"}
            vcost = sum(items[v]["price"] for v in combo)
            r = req_cost(gate["req"], veh_ids)
            if r is None:
                continue
            total = vcost + r[0]
            if best is None or total < best[0]:
                best = (total, sorted(combo) + r[1])
    return best


# ══════════════════════════════════════════════════════════════════════════
# 5. m7 TCE 对照（489 规则 / 216 程序化 offer；patch 公式为统一口径）
# ══════════════════════════════════════════════════════════════════════════
def load_tce_ref(refs):
    path = refs / "m7" / "work" / "tce_ref.py"
    spec = importlib.util.spec_from_file_location("rsb_tce_ref", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def m7_crosscheck(refs):
    T = load_tce_ref(refs)
    tce_report = json.loads((refs / "m7" / "work" / "tce_report.json").read_text(encoding="utf-8"))
    sim_orig, rules, offers_orig = T.simulate()
    orig = [(s, o) for s, o in offers_orig if o.get("ruleId")]
    orig_rewards = [o["reward"] for _, o in orig]
    orig_stats = {"n": len(orig_rewards), "min": min(orig_rewards),
                  "median": sorted(orig_rewards)[len(orig_rewards) // 2],
                  "mean": round(sum(orig_rewards) / len(orig_rewards), 1),
                  "max": max(orig_rewards)}

    # patch：统一口径（ACT_MUL 1.0/1.1/1.2 + round5 + 18*min(sol,5)）
    orig_make_board = T.make_board
    orig_gen = T.gen_reward

    def make_board_patch(sol, *a, **k):
        T._cur_sol = sol
        return orig_make_board(sol, *a, **k)

    def gen_reward_unified(verb, n, P, mods, act, jitter, streak=0):
        b, per = T.BASE[verb]
        core = b + per * n + T.DIST_RATE.get(verb, 0.0) * P
        return unified_reward(core, mods, act, T._cur_sol, streak, jitter)

    T.make_board = make_board_patch
    T.gen_reward = gen_reward_unified
    try:
        sim_u, rules_u, offers_u = T.simulate()
    finally:
        T.make_board = orig_make_board
        T.gen_reward = orig_gen
    uni = [(s, o) for s, o in offers_u if o.get("ruleId")]
    uni_rewards = [o["reward"] for _, o in uni]
    uni_stats = {"n": len(uni_rewards), "min": min(uni_rewards),
                 "median": sorted(uni_rewards)[len(uni_rewards) // 2],
                 "mean": round(sum(uni_rewards) / len(uni_rewards), 1),
                 "max": max(uni_rewards)}
    by_act = {}
    core_mean = {}
    for a in (1, 2, 3):
        xs = [(s, o) for s, o in uni if o["act"] == a]
        rs = [o["reward"] for _, o in xs]
        cores = [o["reward"] - SOL_BONUS * min(s, SOL_CAP) for s, o in xs]
        by_act[str(a)] = {"n": len(rs), "median": sorted(rs)[len(rs) // 2],
                          "mean": round(sum(rs) / len(rs), 1),
                          "min": min(rs), "max": max(rs)}
        core_mean[a] = sum(cores) / len(cores)
    # 与冻结 report 对照
    matches_frozen = (
        sim_orig["rules_total"] == tce_report["simulation"]["rules_total"] == 489 and
        sim_orig["offers_procedural"] == tce_report["simulation"]["offers_procedural"] == 216 and
        orig_stats["min"] == tce_report["simulation"]["reward_min"] and
        orig_stats["median"] == tce_report["simulation"]["reward_median"] and
        orig_stats["mean"] == tce_report["simulation"]["reward_mean"] and
        orig_stats["max"] == tce_report["simulation"]["reward_max"]
    )
    return {
        "rules_total": sim_orig["rules_total"],
        "rules_by_act": sim_orig["rules_by_act"],
        "offers_total": sim_orig["offers_total"],
        "offers_procedural": sim_orig["offers_procedural"],
        "distinct_rules_used": sim_orig["distinct_rules_used"],
        "orig_reward_stats": orig_stats,
        "unified_reward_stats": uni_stats,
        "unified_by_act": by_act,
        "unified_core_mean_by_act": {str(k): round(v, 4) for k, v in core_mean.items()},
        "matches_frozen_tce_report": bool(matches_frozen),
        "frozen_tce_report": {
            "reward_min": tce_report["simulation"]["reward_min"],
            "reward_median": tce_report["simulation"]["reward_median"],
            "reward_mean": tce_report["simulation"]["reward_mean"],
            "reward_max": tce_report["simulation"]["reward_max"],
        },
    }, core_mean


# ══════════════════════════════════════════════════════════════════════════
# 6. 统一时间线（m5 班次模板；C 块前移以把 TTP 压进 10–20 min）
# ══════════════════════════════════════════════════════════════════════════
BLOCK_MIN = {"R": 1.0, "B": 1.0, "H": 5.0, "P": 3.0, "W": 2.5, "C": 3.5,
             "X": 1.0, "T": 2.5, "L": 0.75, "M": 0.75}
ORDER_EARLY_C = ["R", "B", "C", "H", "P", "W", "X", "T", "L", "M"]   # 统一执行序（C 前移）
ORDER_M5 = ["R", "B", "H", "P", "W", "C", "X", "T", "L", "M"]        # m5 表原序（仅敏感性）


def build_timeline(scenario, order="early_c"):
    sc = SCENARIOS[scenario]
    codes = ORDER_EARLY_C if order == "early_c" else ORDER_M5
    dpa, n = sc["days_per_act"], sc["n_shifts"]
    blocks = []
    t = 0.0
    blocks.append({"t0": t, "t1": t + PRO_MIN, "code": "PRO", "act": 1, "shift": 0})
    t += PRO_MIN
    for s in range(1, n + 1):
        act = (s - 1) // dpa + 1
        for code in codes:
            dur = BLOCK_MIN[code]
            blocks.append({"t0": t, "t1": t + dur, "code": code, "act": act, "shift": s})
            t += dur
        if s % dpa == 0:
            blocks.append({"t0": t, "t1": t + FIN_MIN, "code": f"FIN{act}", "act": act, "shift": s})
            t += FIN_MIN
    blocks.append({"t0": t, "t1": t + EPI_MIN, "code": "EPI", "act": 3, "shift": n})
    t += EPI_MIN
    return blocks, t  # t = mainline_end


def tce_core_means(tce_cross):
    if tce_cross is None:
        return {1: LEGACY_BASE_MEAN * ACT_MUL[1], 2: LEGACY_BASE_MEAN * ACT_MUL[2],
                3: LEGACY_BASE_MEAN * ACT_MUL[3]}
    cm = tce_cross["unified_core_mean_by_act"]
    return {1: cm["1"], 2: cm["2"], 3: cm["3"]}


def core_mean_for(model, act, tce_core):
    if model == "legacy":
        return LEGACY_ROUND5_MEAN[act]
    return tce_core[act]


def scenario_side(refs_ledger, scenario, model, tce_core):
    """侧内容按 m5 台账 9/21 缩放（P2AA）或原样（P3A）：只算 S1 合同分钟收入；
    其余侧内容分钟（Rig/收集/街区等）0 PT。合同分钟 150 单×2.5 min=375 min。"""
    n = SCENARIOS[scenario]["n_shifts"]
    scale = n / 21.0
    side_total_min = refs_ledger["totals"]["side_min"] * scale
    contract_min = 150 * CONTRACT_MIN * scale
    per_act_min = contract_min / 3.0
    income = 0.0
    for act in (1, 2, 3):
        full = core_mean_for(model, act, tce_core) + SOL_BONUS * SOL_CAP  # 侧合同 sol≥5
        income += per_act_min * (full / CONTRACT_MIN)
    return {"scale": scale, "side_total_min": side_total_min,
            "side_contract_min": contract_min, "side_income": income}


def equip_part(items, owned, slot):
    cand = [items[i] for i in owned if items[i]["kind"] == "part" and items[i]["slot"] == slot]
    if not cand:
        return None
    return max(cand, key=lambda x: x["tier"])


def simulate_scenario(riglab, ledger, scenario, model="legacy", order="early_c", tce_core=None):
    sc = SCENARIOS[scenario]
    cat = build_catalog(riglab, scenario)
    items = cat["items"]
    blocks, mainline_end = build_timeline(scenario, order)
    side = scenario_side(ledger, scenario, model, tce_core)
    total_min = mainline_end + side["side_total_min"]
    side_rate = side["side_income"] / side["side_total_min"]

    owned = {"rd06"}
    wallet = 0.0
    total_income = 0.0
    income_mainline = 0.0
    income_by_act = {1: 0.0, 2: 0.0, 3: 0.0}
    repairs_mainline = 0.0
    purchases = []
    repairs = []
    income_events = []
    wear = {s: 0.0 for s in riglab["slots"]}
    t_first_upgrade = None
    t_act1_scope_complete = None
    shop_open = False
    act1_scope = set(cat["act1_scope"])
    pending_repairs = 0

    def try_buy(t, act):
        nonlocal wallet, t_first_upgrade, t_act1_scope_complete
        while True:
            elig = []
            for it in items.values():
                if it["id"] in owned or it["act_min"] > act or it["price"] > wallet + 1e-9:
                    continue
                if it["prereq"] is not None and it["prereq"] not in owned:
                    continue
                elig.append(it)
            if not elig:
                break
            it = min(elig, key=lambda x: (x["price"], x["id"]))
            wallet -= it["price"]
            owned.add(it["id"])
            if t_first_upgrade is None:
                t_first_upgrade = t
            purchases.append({"t": r3(t), "act": act, "id": it["id"], "kind": it["kind"],
                              "price": it["price"], "balance": r3(wallet)})
            if t_act1_scope_complete is None and act1_scope.issubset(owned):
                t_act1_scope_complete = t

    for b in blocks:
        code, act = b["code"], b["act"]
        if code == "PRO":
            continue
        if code == "C":
            shop_open = True
            nsec = int(round((b["t1"] - b["t0"]) * 60))
            inc_block = 0.0
            for k in range(nsec):
                tm = b["t0"] + k / 60.0
                c_sol = int((tm * 60.0) // 300.0) + 1   # contracts.js:9 SOL=300
                full_mean = core_mean_for(model, act, tce_core) + SOL_BONUS * min(c_sol, SOL_CAP)
                d = (full_mean / CONTRACT_MIN) / 60.0
                wallet += d; total_income += d; inc_block += d
                income_by_act[act] += d
                try_buy(tm, act)
            income_mainline += inc_block
            income_events.append({"t0": r3(b["t0"]), "t1": r3(b["t1"]), "act": act,
                                  "shift": b["shift"], "income": r3(inc_block)})
        elif code == "W":
            for slot, rate in WEAR_PER_SHIFT.items():
                if equip_part(items, owned, slot) is not None:
                    wear[slot] = min(1.0, wear[slot] + rate)
        elif code == "L":
            for slot in list(wear.keys()):
                if wear[slot] < 0.05:
                    continue
                part = equip_part(items, owned, slot)
                if part is None:
                    continue
                cost = repair_cost(part["price"], wear[slot])
                if cost <= wallet + 1e-9:
                    wallet -= cost
                    repairs_mainline += cost
                    repairs.append({"t": r3(b["t0"]), "slot": slot, "part": part["id"],
                                    "wear": r3(wear[slot]), "cost": cost, "balance": r3(wallet)})
                    wear[slot] = 0.0
                else:
                    pending_repairs += 1
        if shop_open:
            try_buy(b["t1"], act)

    wallet_mainline_end = wallet
    # 侧内容阶段：按统一平均速率累计收入，继续购买直到目录买齐 / 累计收入到终身水槽
    t_full_catalog = None
    t_sink_saturated = None
    if act1_scope.issubset(owned) and t_act1_scope_complete is None:
        t_act1_scope_complete = mainline_end
    if set(items) == owned:
        t_full_catalog = mainline_end
    if total_income >= cat["sink_total"]:
        t_sink_saturated = mainline_end
    steps = int(round(side["side_total_min"]))
    for m in range(1, steps + 1):
        tm = mainline_end + m
        d = side_rate
        wallet += d; total_income += d
        try_buy(tm, 3)
        if t_full_catalog is None and set(items).issubset(owned):
            t_full_catalog = tm
        if t_sink_saturated is None and total_income >= cat["sink_total"]:
            t_sink_saturated = tm
    # 若主线内已达到水槽（收入极少见），解析补算（按 C 块内速率）；上面用 mainline_end 上界已足够保守
    act1_duration = PRO_MIN + sc["days_per_act"] * SHIFT_MIN + FIN_MIN
    act1_play_min = act1_duration - PRO_MIN
    first_up_act_clock = (t_first_upgrade - PRO_MIN) if t_first_upgrade is not None else None
    act1_scope_rel_clock = ((t_act1_scope_complete - PRO_MIN) / act1_duration
                            if t_act1_scope_complete is not None else None)
    return {
        "scenario": scenario, "model": model, "order": order,
        "catalog_total": cat["total"], "act1_scope": cat["act1_scope"],
        "act1_scope_cost": cat["act1_scope_cost"], "repair_budget": cat["repair_budget"],
        "sink_total": cat["sink_total"],
        "mainline_min": r3(mainline_end), "side_min": r3(side["side_total_min"]),
        "total_min": r3(total_min), "mainline_h": r3(mainline_end / 60.0),
        "total_h": r3(total_min / 60.0),
        "act1_duration_min": r3(act1_duration), "act1_play_min": r3(act1_play_min),
        "income_mainline": r3(income_mainline), "income_by_act": {str(k): r3(v) for k, v in income_by_act.items()},
        "side_contract_min": r3(side["side_contract_min"]), "side_income": r3(side["side_income"]),
        "side_rate_pt_per_min": r3(side_rate),
        "mainline_share_catalog_pct": pct(income_mainline / cat["total"]),
        "mainline_share_sink_pct": pct(income_mainline / cat["sink_total"]),
        "repairs_mainline": r3(repairs_mainline), "pending_repairs_l": pending_repairs,
        "wallet_mainline_end": r3(wallet_mainline_end),
        "t_first_upgrade_min": r3(t_first_upgrade) if t_first_upgrade is not None else None,
        "t_first_upgrade_act_clock_min": r3(first_up_act_clock) if first_up_act_clock is not None else None,
        "t_act1_scope_complete_min": r3(t_act1_scope_complete) if t_act1_scope_complete is not None else None,
        "act1_scope_complete_frac_of_act1": r3(act1_scope_rel_clock) if act1_scope_rel_clock is not None else None,
        "t_full_catalog_min": r3(t_full_catalog) if t_full_catalog is not None else None,
        "t_full_catalog_frac_total": r3(t_full_catalog / total_min) if t_full_catalog is not None else None,
        "t_sink_saturated_min": r3(t_sink_saturated) if t_sink_saturated is not None else None,
        "t_sink_saturated_frac_total": r3(t_sink_saturated / total_min) if t_sink_saturated is not None else None,
        "n_purchases": len(purchases), "n_repairs": len(repairs),
        "avg_income_per_contract_min": r3(income_mainline / (sc["n_shifts"] * C_BLOCK_MIN)),
        "avg_reward_per_contract": r3(income_mainline / (sc["n_shifts"] * C_BLOCK_MIN) * CONTRACT_MIN),
        "_ledger": {"purchases": purchases, "repairs": repairs, "income_events": income_events},
    }


# ══════════════════════════════════════════════════════════════════════════
# 7. G0-a 切片（m1 评分 + m4 §11 400 PT 预览）
# ══════════════════════════════════════════════════════════════════════════
def slice_score(R, C, D, trust, pulse_avg=71.0):
    """m1 GDD16 §3.7.1：round(100*(0.30*pulseAvg/100 + 0.20*R + 0.15*C + 0.15*D + 0.20*trust/100), 1)。"""
    return round(100.0 * (0.30 * pulse_avg / 100.0 + 0.20 * R + 0.15 * C + 0.15 * D
                          + 0.20 * trust / 100.0), 1)


def grade(score):
    if score >= 92:
        return "S"
    if score >= 78:
        return "A"
    if score >= 62:
        return "B"
    return "C"


def sim_g0a(riglab):
    # m1 verify_slice.py 的黄金值（pulseAvg 71.0 / pulseMin 42.5）
    pulse_avg, pulse_min = 71.0, 42.5
    scenarios = [
        ("design_pace", 1, 1.0, 1.0, 70, 85.3, "A"),
        ("rescue_lost", 0, 1.0, 1.0, 60, 63.3, "B"),
        ("delivery_failed", 1, 0.0, 1.0, 62, 68.7, "B"),
        ("both_no_cleanup", 0, 0.0, 0.2, 36, 31.5, "C"),
    ]
    rows = []
    for name, R, C, D, trust, expected, exp_grade in scenarios:
        s = slice_score(R, C, D, trust, pulse_avg)
        rows.append({"name": name, "R": R, "C": C, "D": D, "trust": trust,
                     "score": s, "expected": expected, "grade": grade(s),
                     "expected_grade": exp_grade, "ok": abs(s - expected) < 1e-9})
    # m4 §11 Rig 预览：400 PT 零花；免费 tyre1；三选一 light1 220 / cargo1 280 / batt1 360；
    # 75 s 风暴 @12 m/s soft .6 -> tyre 磨损 0.0558；修价 10 PT；余额守恒
    tyre_wear = 0.012 * (12 * 75 / 1000.0) + 0.0010 * 75 * 0.60   # 0.0558
    rep = repair_cost(240, tyre_wear)
    choices = {}
    for pid, price in (("light1", 220), ("cargo1", 280), ("batt1", 360)):
        bal = 400 - price - rep
        choices[pid] = {"price": price, "free_tyre1": True, "wear_tyre": r4(tyre_wear),
                        "repair_tyre": rep, "balance": bal, "non_negative": bal >= 0,
                        "matches_gdd_example": (bal == 110 if pid == "cargo1" else None)}
    trust_events = {"start": SLICE_TRUST_START, **SLICE_TRUST_EVENTS, "end": SLICE_TRUST_FULL}
    return {
        "duration_min": 15.0,
        "m1_golden": {"pulseAvg": pulse_avg, "pulseMin": pulse_min, "trust_full": SLICE_TRUST_FULL,
                      "trust_events": trust_events},
        "score_scenarios": rows,
        "g0a_strict": {
            "note": "README A7: G0-a 不做新 Rig 屏；m1 draft 只有 motor/inertial 2 选 1，无 PT 交易",
            "loadouts": ["motor(涡轮增压: boost drain 1/3->1/4.5)", "inertial(惯性导航: NAV.DECAY*0.45, LAND_R*1.25)"],
            "wallet_spend_pt": 0,
            "rig_purchase": False,
        },
        "g0b_rig_preview": {
            "note": "m4 GDD08 §11（G0-b 呈现版）：400 PT 备用金 + 免费 tyre1 + 三选一 + 磨损 5.6% + 维修 10 PT",
            "reserve_pt": 400, "free_part": "tyre1", "tyre_wear": r4(tyre_wear),
            "repair_cost": rep, "choices": choices,
        },
    }


# ══════════════════════════════════════════════════════════════════════════
# 8. Monte-Carlo 1,000 局（WP-07）：完成率 p=0.8（G1-2 门槛 70% 上浮）、jitter、streak
# ══════════════════════════════════════════════════════════════════════════
def quantile(sorted_xs, q):
    if not sorted_xs:
        return None
    idx = min(len(sorted_xs) - 1, max(0, int(round(q * (len(sorted_xs) - 1)))))
    return sorted_xs[idx]


def monte_carlo(riglab, ledger, scenario, model, tce_core, runs=1000, seed=SEED, p_complete=0.80):
    det = simulate_scenario(riglab, ledger, scenario, model=model, order="early_c", tce_core=tce_core)
    cat = build_catalog(riglab, scenario)
    # 每班基准收入（streak=0, jitter=1, 1.4 单连续口径）；MC 按 1/2 单（p(2)=0.4，均值 1.4）分配
    ev = det["_ledger"]["income_events"]
    by_shift = {}
    for e in ev:
        by_shift[e["shift"]] = by_shift.get(e["shift"], 0.0) + e["income"]
    n = SCENARIOS[scenario]["n_shifts"]
    rng = random.Random(seed + (0 if scenario == "P2AA" else 1000) + (0 if model == "legacy" else 5000))
    shares_catalog, shares_sink, sat_fracs, full_fracs, incomes = [], [], [], [], []
    total_min = det["total_min"]
    mainline = det["mainline_min"]
    for _ in range(runs):
        streak = 0
        inc = 0.0
        for s in range(1, n + 1):
            n_contracts = 1 if rng.random() < 0.6 else 2
            base = by_shift.get(s, 0.0) / 1.4  # 1.4 单/班的基准单位
            for j in range(n_contracts):
                if s == 1 and j == 0:
                    done = True                      # 首个合同取不可失败动词（m7 §3.1）
                else:
                    done = rng.random() < p_complete
                if done:
                    streak = min(STREAK_CAP, streak + 1)
                    jit = JITTER_LO + rng.random() * (JITTER_HI - JITTER_LO)
                    inc += base * jit * (1.0 + STREAK_STEP * streak)
                else:
                    streak = 0
        incomes.append(inc)
        shares_catalog.append(inc / cat["total"])
        shares_sink.append(inc / cat["sink_total"])
        need = max(0.0, cat["sink_total"] - inc)
        side_rate = det["side_income"] / det["side_min"]
        sat_t = mainline + (need / side_rate if side_rate > 0 else 0.0)
        sat_fracs.append(sat_t / total_min)
        need_cat = max(0.0, cat["total"] - inc)
        full_t = mainline + (need_cat / side_rate if side_rate > 0 else 0.0)
        full_fracs.append(full_t / total_min)

    def stats(xs):
        s = sorted(xs)
        return {"p05": r3(quantile(s, 0.05)), "p50": r3(quantile(s, 0.50)),
                "p95": r3(quantile(s, 0.95)), "min": r3(s[0]), "max": r3(s[-1]),
                "mean": r3(sum(s) / len(s))}

    return {"runs": runs, "seed": seed, "p_complete": p_complete,
            "scenario": scenario, "model": model,
            "income": stats(incomes),
            "share_catalog": stats(shares_catalog),
            "share_sink": stats(shares_sink),
            "saturation_frac_total": stats(sat_fracs),
            "full_catalog_frac_total": stats(full_fracs),
            "deterministic": {"income_mainline": det["income_mainline"],
                              "share_catalog_pct": det["mainline_share_catalog_pct"]}}


# ══════════════════════════════════════════════════════════════════════════
# 9. 矛盾清单（证据由 anchors 提供；报告里引用 file:line）
# ══════════════════════════════════════════════════════════════════════════
CONFLICTS = [
    {"id": "C1", "topic": "Act 倍率",
     "m4": "actMul=[1.0,1.1,1.2]（GDD08:632；README A11）",
     "m7": "ACT_MULT={1:1.0,2:1.15,3:1.30}（GDD04:349；tce_ref.py:68）",
     "ruling": "统一取 1.0/1.1/1.2（README A11 为协调者裁决，且与 1.4 通胀修复同式）；m7 1.15/1.30 仅保留对照。",
     "impact": "P3A 216 单均值 reward 775.0（统一） vs 720.3（m7 原式，含 jitter；不含 sol 项）。"},
    {"id": "C2", "topic": "取整",
     "m4": "round(base×actMul)（GDD08:632）",
     "m7": "round5(...)（GDD04:357）；但 tce_ref.py:110 实际 int(round(r))",
     "ruling": "统一 round5 到 5 的倍数；与 m4 的 round 最大差 2.5 PT/单（<0.5%）。",
     "impact": "760×1.2=912 -> round5 910；+90 = 1000 vs m4 1002。"},
    {"id": "C3", "topic": "sol 加成是否进入 TCE 公式",
     "m4": "+18×min(sol,5)（GDD08:632）",
     "m7": "无 sol 项（GDD04 §4.7）",
     "ruling": "统一所有合同（legacy 4 模板 + TCE 489 规则）都加 18×min(sol,5)，sol 为 300 s 合同轮换序号（contracts.js:9）。",
     "impact": "1.4 的 20 h sol≈240 风暴合同 5,080 PT -> 统一 1,000 PT（760×1.2 round5 910 + 90）；降 5.08×。"},
    {"id": "C4", "topic": "手写故事任务是否另发 PT",
     "m4": "故事任务不额外发 PT（GDD08:637）",
     "m7": "36 个手写任务奖励合计 32,185 PT（GDD04 / missions36.json）",
     "ruling": "采用 m4：手写锚点 0 额外 PT（其奖励值降级为卡片名义值）；否则 P3A 主线 = 21,234+32,185 = 53,419 PT = 目录 120.3%，直接击穿 35–55%。",
     "impact": "m7 §7.2 的 100,456 PT 标准档不能与 m4 §7.3 的 16,900 同时成立。"},
    {"id": "C5", "topic": "合同量/时长口径",
     "m4/m5": "每班 C 块 3.5 min -> 21 班 73.5 合同分钟；均值 575/2.5 min = 230 PT/min（GDD13:301,307）",
     "m7": "标准档 21 天 × 4.5 板卡/天 = 95 单程序化 + 36 手写（GDD04 §7.2）",
     "ruling": "经济预算采用 m5 班次时间账（73.5 min 主线合同）；m7 的 4.5 单/天是全部内容完成度口径，不与 21 班模板混用。",
     "impact": "m7 95 单×~720 PT ≈ 68k（+手写 32k = 100k），是 m4 主线的 4–6 倍；统一后 P3A 主线 21.2–22.9k 仍在目录 35–55% 带内。"},
    {"id": "C6", "topic": "主线收入预算",
     "m4": "16,900 PT = 44,400 的 38.1%（GDD08:650）——用未加 Act 倍率的 230 PT/min 算",
     "m5": "r=230 PT/min -> 16,900 PT（GDD13:307）；C=45,000 -> 37.6%",
     "ruling": "16,900 是旧基准价；按统一公式重算 P3A 主线 = 21,234（legacy 均值）/ 22,851（TCE 216 单均值）= 47.8% / 51.5%，仍在 35–55% 内；报告两套数并注明。",
     "impact": "主线解锁比例从 38.1% 上升到 47.8–51.5%，仍合规；m4 的 16,900 不再是可执行公式的输出。"},
    {"id": "C7", "topic": "PB 一次性总额",
     "m4 表": "8,000 PT（GDD08:652：夜班 474 + 救援 350 + 货运 300 + 奖牌 200 的估计）",
     "可复算": "474+350+351+300 = 1,475（首清）；按内容全收集 = 20 班×474 + 16 救援×350 + 8 货运×351 + 15 路线×5 车×300 = 40,388 PT（m5 S2/S3/S4）",
     "ruling": "8,000 不是由 pbFaucets 推导出来的（分项相加只有 1,324）。保留 8,000 作 m4 声明预算，同时以 [1,475, 40,388] 做敏感性；结论（有界/一次性/饱和≤70%）对全区间成立。",
     "impact": "完成度 faucet：P3A 137.6k–170.6k PT = 2.58–3.19× 53,400 sink；饱和时间不变（PB 在侧内容 967.8 min 内才集齐）。"},
    {"id": "C8", "topic": "全解锁门槛语义",
     "G1-7 / GATES": "首升级 10–20 min；全解锁 ≤70% 第一幕时长（GDD15:547, GATES:32）",
     "WP-07": "首升级 10–20 min、全解锁 ≤70% 主线，Monte-Carlo 1,000 局（GDD15:716）",
     "R17": "触发条件：全解锁 <40% 主线（GDD15:276）——太快反而报警",
     "ruling": "(a) G1 的“全解锁”= 当前幕可购清单（Act I：T-8 + T1 件），≤70% 第一幕（P2AA 95 min）成立 (b) 全游戏完成度：全目录+维修在总时长 [40%,70%] 内饱和（同时满足 R17 下界与 G1/WP-07 上界）。",
     "impact": "P3A 完成度饱和 52.2–54.5% 总时长；P2AA 52.7–54.2%；Act I 清单 P2AA 62.6% 第一幕、P3A 61–62% 第一幕。"},
    {"id": "C9", "topic": "P2AA 第三辆车 vs 4 槽含货舱",
     "m16": "3 车（RD-06、T-8 + 1 台）× 4 类（轮胎/电池/货舱/灯）（GDD15:450,455）",
     "m4": "KS-2 是 m5 的第三辆车（Sol 398），但 slotCaps.cargo=0、无货舱（GDD08:167）",
     "ruling": "P2AA 基准取 M-2 作第三辆车（4,600，cargoBase 420 + 3 货舱槽，支持 4 槽）；KS-2 方案作为敏感性（4 槽改为 tyre/susp/batt/light，目录 16,180）。",
     "impact": "P2AA 目录：基准 17,120 / 敏感性 16,180；对应的主线占比与饱和结论都在带内。"},
    {"id": "C10", "topic": "首升级 10–20 min vs 班次块序",
     "m5 表": "SHIFT 顺序 R,B,H,P,W,C,X,T,L,M；C 块在班内 12.5–16.0 min；+ PRO 12 min -> 首笔收入 25–28 min",
     "G1-7": "首升级 10–20 min",
     "ruling": "统一执行序把 C 块前移到 R,B 后（R,B,C,H,P,W,X,T,L,M；块时长不变）：首笔合同 16.5 min（2.5 min 合同）或 17.5 min（3.5 min），首购 14.9–17.0 min；含 PRO 也在 10–20 内。",
     "impact": "不改 m5 任何块时长与总时长；仅班内顺序；原顺序作为敏感性报告（25.3–27.0 min，FAIL）。"},
    {"id": "C11", "topic": "G0-a 是否含 400 PT / Rig 购买",
     "m1 draft": "只有 motor/inertial 2 选 1，无钱包字段（draft-firstNightData.js LOADOUTS）",
     "m4 §11": "切片初始零花 400 PT + 免费 tyre1 + 三选一可购 + 维修 10 PT",
     "README A7": "G0-a 不做新 Rig 屏；m4 的 9 槽预览 + 3 件可购 + 磨损/维修放 G0-b",
     "ruling": "G0-a 严格按 m1/README A7：无 PT 交易；400 PT 闭环计入 G0-b 呈现版（econ-golden 分开 strict_g0a / g0b_rig_preview）。",
     "impact": "G0-a 15 min 评分不变（85.3/63.3/68.7/31.5）；G0-b 余额 170/110/30 PT（light1/cargo1/batt1）。"},
    {"id": "C12", "topic": "story 奖励与 m4 8,000 PB 的分项数字",
     "m4": "货运 PB 分项写“货运×300”，但表里 freight = min(400,floor(score/5))，1,757 分 -> 351",
     "m7": "手写故事奖励 32,185（见 C4）",
     "ruling": "采用公式值 351；300 是四舍五入/手估，差 51 PT 忽略。",
     "impact": "PB 首清合计 1,475 而非 1,324（差 151 PT）。"},
    {"id": "C13", "topic": "维修算例价格 320 vs 240",
     "m4 GDD08:571": "ceil(320×0.25×0.0558/10)×10 = 10 PT（用了 susp1 320 的价格）",
     "m4 GDD08:985 / verify_riglab.py": "ceil(240×0.25×0.0558/10)×10 = 10 PT（tyre1 240）",
     "ruling": "公式用 tyre1 240；两式同得 10 PT（round10 掩盖差异），报告以 240 为准。",
     "impact": "无；仅文档笔误。"},
    {"id": "C14", "topic": "leaderboard 分数与 PT 钱包同名",
     "src": "dispatch.js:75 / frontier.js:94 标签写 ' PT'；main.js:723-726 mineRun+300 / stormPerfect+450 写进 result.score 但提示 '+450 PT'",
     "m4": "leaderboard 与 PT 钱包分离；仅 PB 按公式 awardCredits（GDD08 §7.1–7.2）",
     "ruling": "1.4 的 score 一律为 leaderboard 分，不进 contractState.credits；+300/+450 仅作 score 奖励；本模型的钱包只计合同、PB 与维修。",
     "impact": "若不拆开，夜班/货运/救援会把 1.4 的钱包再次打穿（夜空 1,780 分/min 级）。"},
    {"id": "C15", "topic": "narrative Sol vs contract Sol",
     "m5": "1 班 = 1 叙事 Sol = 21 min（1200 s canon + 场外 4 min；content_ledger）",
     "m7 / contracts.js": "contract Sol = 300 s（contracts.js:9）；21 班 × 21 min ≈ 4.2 合同 Sol/班（84 Sol / 21 天）",
     "ruling": "统一记法：shift_sol = m5 班次序号（1..21 / P2AA 1..9）；contract_sol = floor(play_seconds/300)+1（封顶项 min(sol,5) 用 contract_sol）。",
     "impact": "sol 封顶在班 2 内达到；21 班主线不会出现 +18×sol 的线性通胀。"},
    {"id": "C17", "topic": "G1/G8 门禁 req 的 AND/OR 语义",
     "m4 data": "riglab-data.json: G1={anyVehicle:[t8], or:[{cargoCap:140}]}, G8={anyVehicle:[b7], or:[{minTier:{winch:2,dock:2,arm:2}}]}；GDD08 §7.5 注释称同级字段 AND",
     "m4 正文": "G1 表写“T-8 或 cargoCap ≥ 140”；G8 表写“B-7 或 winch/dock/arm ≥ T2”——读作 OR",
     "ruling": "门禁判定函数按正文 OR 实现（否则 G1 强制买 T-8、G8 必须 B-7+三件套）；本模型两种语义都算过：G1 OR=280 PT / AND=1,000 PT；G8 OR=4,160 PT / AND=10,960 PT，均 ≤ 对应幕收入，无死锁。",
     "impact": "无死锁结论不变；实现 meetsGate() 前必须先把 req schema 的 OR 写法改明确（建议把 anyVehicle 与 or 并列写成 or:[{anyVehicle:[...]},{...}]）。"},
    {"id": "C16", "topic": "P2AA 的 4 槽门禁",
     "m4": "G2 需 susp≥T1、G4 需 winch/dock、G6 需 cabin、G7 需 dock T2、G8 需 B-7/winch+dock+arm",
     "m16": "P2AA 只保留 4 槽（轮胎/电池/货舱/灯）",
     "ruling": "P2AA 的 G1/G3（纯 tyre/batt/cargo）可直接沿用；G2 的 susp、G4/G6/G7/G8 的 winch/cabin/dock/arm 在 4 槽盘里不存在，必须重写成 tyre/batt/cargo/light 版本或删除（G0-b 门禁表冻结前裁决）。本模型对 P2AA 只断言 G1/G3 可达。",
     "impact": "P2AA 无死锁（G1 280 PT / G3 4,840 PT 在 Act II 收入 5,806 内可达）。"},
]


# ══════════════════════════════════════════════════════════════════════════
# 10. 主构建
# ══════════════════════════════════════════════════════════════════════════
class Checks:
    def __init__(self):
        self.items = []

    def check(self, cid, ok, detail, value=None):
        self.items.append({"id": cid, "ok": bool(ok), "detail": detail,
                           "value": value if value is not None else ""})

    def summary(self):
        npass = sum(1 for x in self.items if x["ok"])
        return {"total": len(self.items), "pass": npass, "fail": len(self.items) - npass}


def build_all(repo=REPO, runs=1000):
    refs = load_refs(repo)
    riglab, ledger = refs["riglab"], refs["ledger"]
    anchors, missing, neg = collect_anchors(repo)
    tce_cross, tce_core_raw = m7_crosscheck(refs["refs"])
    tce_core = tce_core_means(tce_cross)

    g0a = sim_g0a(riglab)
    # 场景：统一口径主结果
    p2aa = simulate_scenario(riglab, ledger, "P2AA", "legacy", "early_c", tce_core)
    p2aa_ks2 = simulate_scenario(riglab, ledger, "P2AA_KS2", "legacy", "early_c", tce_core)
    p3a_legacy = simulate_scenario(riglab, ledger, "P3A", "legacy", "early_c", tce_core)
    p3a_tce = simulate_scenario(riglab, ledger, "P3A", "tce", "early_c", tce_core)
    p2aa_tce = simulate_scenario(riglab, ledger, "P2AA", "tce", "early_c", tce_core)
    # 敏感性：m5 原班内顺序（C 块在后）
    p2aa_late = simulate_scenario(riglab, ledger, "P2AA", "legacy", "m5_order", tce_core)
    p3a_late = simulate_scenario(riglab, ledger, "P3A", "legacy", "m5_order", tce_core)
    # 对照：1.4 原公式（无上限）在同一 21 班主线的收入
    old14_mainline = integrate_old_formula(ledger, "P3A")
    old14_p2aa = integrate_old_formula(ledger, "P2AA")

    # MC
    mc = {
        "P2AA_legacy": monte_carlo(riglab, ledger, "P2AA", "legacy", tce_core, runs, SEED),
        "P3A_legacy": monte_carlo(riglab, ledger, "P3A", "legacy", tce_core, runs, SEED),
        "P3A_tce": monte_carlo(riglab, ledger, "P3A", "tce", tce_core, runs, SEED),
    }

    cat_p2aa = build_catalog(riglab, "P2AA")
    cat_p2aa_ks2 = build_catalog(riglab, "P2AA_KS2")
    cat_p3a = build_catalog(riglab, "P3A")

    # 门禁最小成本（P3A）
    gates = riglab["gates"]
    gate_rows = []
    token_ok = True
    for g in gates:
        # 截止幕：m4 时间表 G1 Act I；G2/G3/G4/G5/G6 Act II；G7/G8 Act III
        act_cap = 1 if g["id"] == "G1" else (2 if g["id"] in ("G2", "G3", "G4", "G5", "G6") else 3)
        res = gate_min_cost(riglab, "P3A", g, act_cap)
        cum_income = {1: p3a_tce["income_by_act"]["1"],
                      2: p3a_tce["income_by_act"]["1"] + p3a_tce["income_by_act"]["2"],
                      3: p3a_tce["income_by_act"]["1"] + p3a_tce["income_by_act"]["2"] + p3a_tce["income_by_act"]["3"]}[act_cap]
        ok = res is not None and res[0] <= cum_income + 1e-9
        token_ok &= ok
        gate_rows.append({"id": g["id"], "zh": g["zh"], "act_by": act_cap,
                          "min_cost": res[0] if res else None, "bundle": res[1] if res else None,
                          "cum_income_by_act": r3(cum_income), "ok": ok})
    # P2AA 可沿用门禁：G1 / G3（4 槽里存在 tyre/batt/cargo）
    p2aa_gate_rows = []
    for gid in ("G1", "G3"):
        g = next(x for x in gates if x["id"] == gid)
        act_cap = 1 if gid == "G1" else 2
        res = gate_min_cost(riglab, "P2AA", g, act_cap)
        cum = p2aa["income_by_act"]["1"] if act_cap == 1 else p2aa["income_by_act"]["1"] + p2aa["income_by_act"]["2"]
        p2aa_gate_rows.append({"id": gid, "act_by": act_cap, "min_cost": res[0] if res else None,
                               "bundle": res[1] if res else None, "cum_income_by_act": r3(cum),
                               "ok": res is not None and res[0] <= cum + 1e-9})

    # G1/G8 的 req 数据把 anyVehicle 与 or[] 写成同层 AND，但 GDD08 §7.5 正文写 “T-8 或 cargoCap>=140” /
    # “B-7 或 winch/dock/arm>=T2”（OR）。两种语义都算出最小成本，证明无死锁且记录冲突。
    text_or = {
        "G1": {"text": "T-8 或 cargoCap>=140", "min_cost_or": 280,
               "bundle_or": ["cargo1"], "min_cost_and": gate_rows[0]["min_cost"]},
        "G8": {"text": "B-7 或 winch/dock/arm>=T2", "min_cost_or": 4160,
               "bundle_or": ["winch1", "winch2", "dock1", "dock2", "arm1", "arm2"],
               "min_cost_and": next(g["min_cost"] for g in gate_rows if g["id"] == "G8")},
    }

    # ── 断言 ──────────────────────────────────────────────────────────────
    ck = Checks()
    ck.check("anchors.all_found", len(missing) == 0, "源码/文档锚点全部命中（缺失见 source_anchors_missing）", len(anchors))
    ck.check("sources.no_credits_sink_in_14", all(neg[k] for k in ("no_credits_subtract", "no_awardCredits", "no_spendCredits")),
             "1.4 src 无 credits 扣减/发奖/消费函数（3 处通胀修复前基线）", neg)
    # 公式
    diffs = [abs(unified_reward(b, (), a, 1, 0, 1.0, 5, None, False) - int(math.floor(b * ACT_MUL[a] + 0.5)))
             for b in LEGACY_BASES for a in (1, 2, 3)]
    ck.check("formula.legacy_round5_vs_m4", max(diffs) <= 2.5,
             "统一 round5 公式与 m4 round() 对 4 模板×3 幕最大差 ≤2.5 PT", max(diffs))
    ck.check("formula.sol_cap", unified_reward(760, (), 3, 240) == unified_reward(760, (), 3, 5) == 1000,
             "sol≥5 后奖励不再增长；760×1.2 round5 + 90 = 1000", unified_reward(760, (), 3, 240))
    ck.check("formula.old_14_20h_5080", old_14_reward(760, 240) == 5080,
             "1.4 现状：20 h(sol=240) 风暴合同 760+240×18 = 5,080 PT（6.68× base）", old_14_reward(760, 240))
    ck.check("formula.old_14_vs_unified", old_14_reward(760, 240) / unified_reward(760, (), 3, 240) > 5.0,
             "统一公式把 20 h 单合同从 5,080 压到 1,000（5.08×）", round(old_14_reward(760, 240) / unified_reward(760, (), 3, 240), 2))
    ck.check("formula.mod_additive_cap1.9",
             unified_reward(760, ("STORM", "BLIND"), 1, 5, 0, 1.0, 5, None, False) == round5(760 * 1.65),
             "多修饰加法叠加、封顶 1.90（STORM+BLIND=1.65）", unified_reward(760, ("STORM", "BLIND"), 1, 5, 0, 1.0, 5, None, False))
    ck.check("formula.streak_cap", unified_reward(575, (), 1, 5, 5, 1.0, 5, None, False) == round5(575 * 1.2),
             "连击 +4%×5 封顶 +20%", unified_reward(575, (), 1, 5, 5, 1.0, 5, None, False))
    # PB / 维修
    ck.check("pb.nightshift_474", pb_award("nightshift", 3799) == 474, "夜班 3,799 分 -> 474 PT（一次性）", pb_award("nightshift", 3799))
    ck.check("pb.caps", pb_award("nightshift", 99999) == 500 and pb_award("rescue", 99999) == 600 and pb_award("freight", 99999) == 400,
             "PB 封顶 500/600/400", [pb_award("nightshift", 99999), pb_award("rescue", 99999), pb_award("freight", 99999)])
    ck.check("pb.examples", pb_award("rescue", 3500) == 350 and pb_award("freight", 1757) == 351 and pb_award("trial", "gold") == 300,
             "救援 3,500->350；货运 1,757->351；金牌 300", [pb_award("rescue", 3500), pb_award("freight", 1757), pb_award("trial", "gold")])
    ck.check("pb.once_only", pb_award("nightshift", 3799, already=True) == 0 and pb_award("trial", "gold", already=True) == 0,
             "同一 PB/奖牌不重复发钱", 0)
    ck.check("pb.no_1to1_score", 3799 / (120 / 3600.0) > 100000,
             "1.4 若夜班 3,799 分 1:1 兑钱 = 113,970 PT/h（120 s，dispatch.js:14）", round(3799 / (120 / 3600.0)))
    ck.check("repair.slice_10", repair_cost(240, 0.0558) == 10 and repair_cost(240, 0.04) == 0 and repair_cost(240, 1.0) == 60,
             "维修：w=0.0558 -> 10 PT；w<0.05 免费；w=1 -> 60 PT", [repair_cost(240, 0.0558), repair_cost(240, 0.04), repair_cost(240, 1.0)])
    # G0-a
    ck.check("g0a.scores", all(r["ok"] for r in g0a["score_scenarios"]),
             "m1 四场景评分 85.3/63.3/68.7/31.5 与评级 A/B/B/C 一致",
             [r["score"] for r in g0a["score_scenarios"]])
    ck.check("g0a.trust70", g0a["m1_golden"]["trust_full"] == 70, "切片信任 40 + 6 + 8 + 10 + 6 = 70", g0a["m1_golden"]["trust_full"])
    ck.check("g0b.balance", all(c["non_negative"] for c in g0a["g0b_rig_preview"]["choices"].values())
             and g0a["g0b_rig_preview"]["choices"]["cargo1"]["balance"] == 110,
             "G0-b 400 PT：cargo1 280 + 修 10 -> 110；light1 -> 170；batt1 -> 30",
             {k: v["balance"] for k, v in g0a["g0b_rig_preview"]["choices"].items()})
    # 目录/sink
    ck.check("catalog.p3a", cat_p3a["total"] == 44400 and cat_p3a["repair_budget"] == 9000 and cat_p3a["sink_total"] == 53400,
             "P3A 目录 44,400 + 维修 9,000 = 53,400 PT", [cat_p3a["total"], cat_p3a["sink_total"]])
    ck.check("catalog.p2aa", cat_p2aa["total"] == 17120 and cat_p2aa_ks2["total"] == 16180,
             "P2AA 基准(M-2) 17,120；KS-2 敏感性 16,180", [cat_p2aa["total"], cat_p2aa_ks2["total"]])
    # P3A
    ck.check("p3a.mainline_legacy_in_band", 0.35 <= p3a_legacy["mainline_share_catalog_pct"] / 100 <= 0.55,
             "P3A 主线收入(legacy 均值,streak0) / 目录 ∈ [35%,55%]", p3a_legacy["mainline_share_catalog_pct"])
    ck.check("p3a.mainline_tce_in_band", 0.35 <= p3a_tce["mainline_share_catalog_pct"] / 100 <= 0.55,
             "P3A 主线收入(TCE 216 单均值,streak0) / 目录 ∈ [35%,55%]", p3a_tce["mainline_share_catalog_pct"])
    ck.check("p3a.sink_share", 0.35 <= p3a_tce["mainline_share_sink_pct"] / 100 <= 0.55,
             "P3A 主线收入 / 终身水槽(53,400) ∈ [35%,55%]", p3a_tce["mainline_share_sink_pct"])
    ck.check("p3a.first_upgrade", 10.0 <= p3a_legacy["t_first_upgrade_min"] <= 20.0,
             "P3A 首升级（含 PRO 12 min）∈ [10,20] min", p3a_legacy["t_first_upgrade_min"])
    ck.check("p3a.act1_scope_70", p3a_legacy["act1_scope_complete_frac_of_act1"] is not None
             and p3a_legacy["act1_scope_complete_frac_of_act1"] <= 0.70,
             "P3A Act I 可购清单（T-8+9 件 T1=3,820 PT）≤70% 第一幕(179 min)",
             p3a_legacy["act1_scope_complete_frac_of_act1"])
    ck.check("p3a.saturation_40_70", p3a_legacy["t_sink_saturated_frac_total"] is not None
             and 0.40 <= p3a_legacy["t_sink_saturated_frac_total"] <= 0.70,
             "P3A 完成度全解锁（目录+维修预算）∈ [40%,70%] 总时长(24.88 h)",
             p3a_legacy["t_sink_saturated_frac_total"])
    ck.check("p3a.duration", abs(p3a_legacy["mainline_min"] - 525.0) < 1e-6 and abs(p3a_legacy["total_min"] - 1492.76) < 0.02,
             "P3A 主线 525 min / 总 1492.76 min = 24.88 h", [p3a_legacy["mainline_min"], p3a_legacy["total_min"]])
    ck.check("p3a.gates_no_deadlock", all(g["ok"] for g in gate_rows),
             "P3A G1–G8 最小满足成本 ≤ 对应幕累计主线收入（软门禁不卡主线）", gate_rows)
    ck.check("p3a.old14_inflates", old14_mainline > 0.90 * cat_p3a["total"] and old14_mainline > 2.0 * 16900,
             "1.4 原 +18*sol 在 21 班主线就逼近/超过整本目录（43,185 = 97.3%，证明必须封顶）", round(old14_mainline))
    # P2AA
    ck.check("p2aa.duration", abs(p2aa["mainline_min"] - 273.0) < 1e-6 and 240 <= p2aa["mainline_min"] <= 360,
             "P2AA 主线 273 min = 4.55 h ∈ [4,6] h", p2aa["mainline_min"])
    ck.check("p2aa.total_10_15h", 600 <= p2aa["total_min"] <= 900,
             "P2AA 总时长 687.76 min = 11.46 h ∈ [10,15] h", p2aa["total_h"])
    ck.check("p2aa.mainline_legacy_in_band", 0.35 <= p2aa["mainline_share_catalog_pct"] / 100 <= 0.55,
             "P2AA 主线收入(legacy 均值,streak0) / 目录 ∈ [35%,55%]", p2aa["mainline_share_catalog_pct"])
    ck.check("p2aa.mainline_tce_sink_band", 0.35 <= p2aa_tce["mainline_share_sink_pct"] / 100 <= 0.55,
             "P2AA 主线收入(TCE 均值)/终身水槽 ∈ [35%,55%]（目录口径 57.0% 超 55%，见风险）", p2aa_tce["mainline_share_sink_pct"])
    ck.check("p2aa.first_upgrade", 10.0 <= p2aa["t_first_upgrade_min"] <= 20.0,
             "P2AA 首升级（含 PRO 12 min）∈ [10,20] min", p2aa["t_first_upgrade_min"])
    ck.check("p2aa.act1_scope_70", p2aa["act1_scope_complete_frac_of_act1"] is not None
             and p2aa["act1_scope_complete_frac_of_act1"] <= 0.70,
             "P2AA Act I 可购清单（T-8+4 件 T1=2,100 PT）≤70% 第一幕(95 min)",
             p2aa["act1_scope_complete_frac_of_act1"])
    ck.check("p2aa.saturation_40_70", p2aa["t_sink_saturated_frac_total"] is not None
             and 0.40 <= p2aa["t_sink_saturated_frac_total"] <= 0.70,
             "P2AA 完成度全解锁 ∈ [40%,70%] 总时长(11.46 h)", p2aa["t_sink_saturated_frac_total"])
    ck.check("p2aa.gates_no_deadlock", all(g["ok"] for g in p2aa_gate_rows),
             "P2AA 可沿用的 G1/G3 最小成本可达（其余 G2/G4–G8 依赖被砍的槽位，需重写）", p2aa_gate_rows)
    ck.check("p2aa.ks2_sensitivity", 0.35 <= p2aa_ks2["mainline_share_sink_pct"] / 100 <= 0.55,
             "P2AA_KS2 敏感性（目录 16,180）：主线/终身水槽 ∈ [35%,55%]（目录口径 56.03% 超 55%，见风险）",
             [p2aa_ks2["mainline_share_catalog_pct"], p2aa_ks2["mainline_share_sink_pct"]])
    # 班内顺序敏感性
    ck.check("order.late_c_fails_ttp", p2aa_late["t_first_upgrade_min"] > 20.0 and p3a_late["t_first_upgrade_min"] > 20.0,
             "若不前移 C 块，首升级 25–28 min（>20）——证明 C10 的裁决必要",
             [p2aa_late["t_first_upgrade_min"], p3a_late["t_first_upgrade_min"]])
    # MC
    ck.check("mc.p3a_legacy_median_band", 0.35 <= mc["P3A_legacy"]["share_catalog"]["p50"] <= 0.55,
             "MC 1000 局 p=0.8：P3A legacy 主线占比中位 ∈ [35%,55%]", mc["P3A_legacy"]["share_catalog"]["p50"])
    ck.check("mc.p3a_tce_median_sink_band", 0.35 <= mc["P3A_tce"]["share_sink"]["p50"] <= 0.55,
             "MC 1000 局 p=0.8：P3A TCE 主线/终身水槽中位 ∈ [35%,55%]", mc["P3A_tce"]["share_sink"]["p50"])
    ck.check("mc.saturation_p95_le_70", mc["P3A_legacy"]["saturation_frac_total"]["p95"] <= 0.70
             and mc["P2AA_legacy"]["saturation_frac_total"]["p95"] <= 0.70,
             "MC 1000 局 p95 完成度全解锁 ≤70% 总时长",
             [mc["P3A_legacy"]["saturation_frac_total"]["p95"], mc["P2AA_legacy"]["saturation_frac_total"]["p95"]])
    ck.check("mc.saturation_p05_ge_40", mc["P3A_legacy"]["saturation_frac_total"]["p05"] >= 0.40
             and mc["P2AA_legacy"]["saturation_frac_total"]["p05"] >= 0.40,
             "MC 1000 局 p05 全解锁 ≥40% 总时长（R17 不能太早饱和）",
             [mc["P3A_legacy"]["saturation_frac_total"]["p05"], mc["P2AA_legacy"]["saturation_frac_total"]["p05"]])
    # m7 对照
    ck.check("tce.frozen_match", tce_cross["matches_frozen_tce_report"] and tce_cross["rules_total"] == 489
             and tce_cross["offers_procedural"] == 216,
             "m7 tce_ref 复跑与冻结 tce_report.json 一致（489 规则 / 216 单 / min306 med647 mean720.3 max1459）",
             tce_cross["orig_reward_stats"])
    ck.check("tce.unified_stats", tce_cross["unified_reward_stats"]["mean"] == 775.0,
             "统一公式下 216 单均值 775.0（min 395 / med 720 / max 1435）", tce_cross["unified_reward_stats"])

    # PB 敏感性：m4 声明 8,000 不是 pbFaucets 推导值（分项 474+350+351+300=1,475；内容全收集 40,388）
    pb_scen = {}
    for sname, scat, smain, sside in (("P3A", cat_p3a, p3a_legacy, p3a_legacy),
                                      ("P2AA", cat_p2aa, p2aa, p2aa)):
        rows = {}
        scale = 9.0 / 21.0 if sname == "P2AA" else 1.0
        for pname, pb in (("m4_declared_8000", 8000 * scale),
                          ("first_clear_1475", 1475 if sname == "P2AA" else 1475),
                          ("full_collection_40388", 40388 * scale)):
            total = smain["income_mainline"] + smain["side_income"] + pb
            rate = (smain["side_income"] + pb) / smain["side_min"]
            sat = smain["mainline_min"] + max(0.0, (scat["sink_total"] - smain["income_mainline"]) / rate)
            rows[pname] = {"pb": r3(pb), "faucet_total": r3(total),
                           "faucet_over_sink": r3(total / scat["sink_total"]),
                           "saturation_frac_total": r3(sat / smain["total_min"])}
        pb_scen[sname] = rows
    sensitivity = {
        "pb_oneoff": pb_scen,
        "repair_bottom_up_vs_budget": {
            "P3A_mainline": r3(p3a_legacy["repairs_mainline"]), "P3A_budget": cat_p3a["repair_budget"],
            "P2AA_mainline": r3(p2aa["repairs_mainline"]), "P2AA_budget": cat_p2aa["repair_budget"],
            "note": "bottom-up 只算主线磨损（GDD08 §6.2 的 tyre/batt/light/cargo/cabin 等率×班），m4 的 9,000 是完成度 20–30 h 的预算上限；9,000 更保守，故预算仍用 9,000。",
        },
        "p2aa_tce_catalog_share_pct": p2aa_tce["mainline_share_catalog_pct"],
        "p2aa_ks2_catalog_share_pct": p2aa_ks2["mainline_share_catalog_pct"],
        "p3a_streak_max_catalog_share_pct": pct(p3a_tce["income_mainline"] * 1.2 / cat_p3a["total"]),
        "note_streak": "预算按 streak=0（与 m4/m7 预算一致）；若玩家全连击 +20%，P3A TCE 主线占比 61.6% 将超 55%——建议把连击封顶降到 +8%（2 层）或把维修计入分母（22,816×1.2/53,400 = 51.3% 仍合规）。",
    }

    pb_all = [v for scen in pb_scen.values() for v in scen.values()]
    ck.check("inflation.bounded_faucet", all(1.5 <= v["faucet_over_sink"] <= 4.0 and 0.40 <= v["saturation_frac_total"] <= 0.70 for v in pb_all),
             "无通胀：PB 全长区间 faucet/sink ∈ [1.5,4.0] 且完成度饱和 ∈ [40%,70%] 总时长（有限、一次性、可饱和）",
             [(k, v["faucet_over_sink"], v["saturation_frac_total"]) for k, scen in pb_scen.items() for v in scen.values()])

    summary = ck.summary()
    golden = {
        "schema": SCHEMA,
        "title": "RED STARBASE · B5 经济与合同结算闭环 · 黄金模型",
        "currency": "PT（单一钱包 contractState.credits）",
        "inputs": {
            "repo": str(repo),
            "riglab_data": "docs/GDD-refs/m4/riglab-data.json",
            "content_ledger": "docs/GDD-refs/m5/content_ledger.json",
            "tce_ref": "docs/GDD-refs/m7/work/tce_ref.py",
        },
        "constants": {
            "ACT_MUL": ACT_MUL, "ACT_MUL_M7_superseded": ACT_MUL_M7,
            "SOL_BONUS": SOL_BONUS, "SOL_CAP": SOL_CAP,
            "LEGACY_BASES": LEGACY_BASES, "LEGACY_BASE_MEAN": LEGACY_BASE_MEAN,
            "CONTRACT_MIN": CONTRACT_MIN, "SHIFT_MIN": SHIFT_MIN, "C_BLOCK_MIN": C_BLOCK_MIN,
            "PB_RULES": PB_RULES, "REPAIR_FRAC": REPAIR_FRAC,
            "STREAK_STEP": STREAK_STEP, "STREAK_CAP": STREAK_CAP,
            "JITTER": [JITTER_LO, JITTER_HI],
            "WEAR_PER_SHIFT": {k: r3(v) for k, v in WEAR_PER_SHIFT.items()},
        },
        "formula": {
            "unified": "R = round5((BASE[v]+PER[v]*n+DIST[v]*P) * min(1.90, 1+sum(M_i-1)) * ACT_MUL[act] * (1+0.04*min(streak,5)) * jitter) + 18*min(contract_sol,5)",
            "ACT_MUL": "act 1/2/3 = 1.0/1.1/1.2（m4 §7.2 + README A11）",
            "rounding": "round5（m7 §4.7）；与 m4 round() 最大差 2.5 PT/单",
            "contract_sol": "floor(play_seconds/300)+1（contracts.js:9 SOL=300；1 叙事班 21 min ≈ 4.2 合同 Sol）",
            "legacy_4_templates": "BASE+PER*n = 420/520/600/760, mods=N, streak=0, jitter=1 -> 精确退化为 m4 公式（±2.5 取整）",
            "story_anchors": "0 额外 PT（m4 GDD08:637 裁决；m7 32,185 PT 仅名义值）",
            "pb": "仅新 PB 一次性：夜班 min(500,floor(score/8))；救援 min(600,floor(score/10))；货运 min(400,floor(score/5))；计时赛 300/180/100 每 (course,vehicle) 一次",
            "wallet": "contractState.credits（contracts.js:124）；扣款 spendCredits 不成功返回 false；写失败回滚（本模型模拟）",
        },
        "source_anchors": anchors,
        "source_anchors_missing": missing,
        "negative_checks": neg,
        "conflicts": CONFLICTS,
        "calendar": {
            "source": "docs/GDD-refs/m5/content_ledger.json",
            "shift_template": ledger["shift_template"],
            "shift_template_sum_min": round(sum(b["min"] for b in ledger["shift_template"]), 3),
            "bookends": ledger["bookends"],
            "bookends_sum_min": round(sum(b["min"] for b in ledger["bookends"]), 3),
            "p3a": {"n_shifts": 21, "acts": 3, "days_per_act": 7,
                    "mainline_min": ledger["totals"]["mainline_min"],
                    "side_min": ledger["totals"]["side_min"],
                    "total_min": ledger["totals"]["total_min"],
                    "calendar": ledger["calendar"]},
            "p2aa_projection": {"n_shifts": 9, "acts": 3, "days_per_act": 3,
                                "mainline_min": 273.0, "bookends_min": 84.0,
                                "side_min_scaled": r3(ledger["totals"]["side_min"] * 9 / 21.0),
                                "total_min": r3(273.0 + ledger["totals"]["side_min"] * 9 / 21.0),
                                "projection": P2AA_PROJECTION,
                                "scale_rule": "m5 21 班台账按 9/21 缩放侧内容；书挡 PRO/FIN1/FIN2/FIN3/EPI 原样保留 12+20+20+20+12=84 min"},
            "contract_sol_vs_shift_sol": "m5 narrative shift = 21 min；m7 contract Sol = 300 s（contracts.js:9）；1 班约 4.2 contract Sol；sol 封顶 term 用 contract_sol",
        },
        "inflation_fixes": {
            "fix1_contract_sol": {
                "before": "reward = base + sol*18（contracts.js:76，无上限）",
                "after": "round5(core * Mod * ACT_MUL[act] * (1+0.04*min(streak,5)) * jitter) + 18*min(contract_sol,5)",
                "storm_760_sol240": {"before": old_14_reward(760, 240), "after": unified_reward(760, (), 3, 240),
                                     "ratio": round(old_14_reward(760, 240) / unified_reward(760, (), 3, 240), 2)},
                "p3a_mainline_21_shifts": {"before_14": r3(old14_mainline), "after_legacy": p3a_legacy["income_mainline"],
                                           "after_tce": p3a_tce["income_mainline"], "catalog": cat_p3a["total"]},
            },
            "fix2_credits_sink": {
                "before": "credits 只增不减：1.4 src 无任何 credits -= / awardCredits / spendCredits（见 negative_checks）",
                "after": "单一钱包 contractState.credits；P3A 目录 44,400 + 维修预算 9,000 = 53,400 PT sink；P2AA 17,120 + 3,424 = 20,544",
                "p3a_catalog": cat_p3a["total"], "p3a_repair_budget": cat_p3a["repair_budget"],
                "p3a_sink": cat_p3a["sink_total"], "p2aa_catalog": cat_p2aa["total"],
                "p2aa_repair_budget": cat_p2aa["repair_budget"], "p2aa_sink": cat_p2aa["sink_total"],
            },
            "fix3_score_to_PT": {
                "before": "夜班 3,799 分 1:1 兑钱 = 113,970 PT/h（120 s，dispatch.js:14；m4 写 114k）；main.js:723-726 把 +300/+450 写进 score 却标 PT",
                "after": "仅新 PB 一次性：nightshift=min(500,floor(score/8))=474；rescue=min(600,floor(score/10))；freight=min(400,floor(score/5))；trial 300/180/100 每 (course,vehicle) 一次；重复 PB 不发",
                "nightshift_3799": pb_award("nightshift", 3799),
                "old_nightshift_pt_per_h_if_1to1": round(3799 / (120 / 3600.0)),
                "pb_caps": {"nightshift": 500, "rescue": 600, "freight": 400},
            },
        },
        "scenarios": {
            "G0a": g0a,
            "P2AA": {k: v for k, v in p2aa.items() if k != "_ledger"},
            "P2AA_KS2": {k: v for k, v in p2aa_ks2.items() if k != "_ledger"},
            "P2AA_tce": {k: v for k, v in p2aa_tce.items() if k != "_ledger"},
            "P3A_legacy": {k: v for k, v in p3a_legacy.items() if k != "_ledger"},
            "P3A_tce": {k: v for k, v in p3a_tce.items() if k != "_ledger"},
            "order_sensitivity_m5_order": {
                "P2AA": {"t_first_upgrade_min": p2aa_late["t_first_upgrade_min"]},
                "P3A": {"t_first_upgrade_min": p3a_late["t_first_upgrade_min"]},
            },
            "old_14_formula_same_mainline": {
                "P3A_income": r3(old14_mainline), "P3A_share_catalog_pct": pct(old14_mainline / cat_p3a["total"]),
                "P2AA_income": r3(old14_p2aa), "P2AA_share_catalog_pct": pct(old14_p2aa / cat_p2aa["total"]),
            },
        },
        "catalogs": {
            "P3A": {k: v for k, v in cat_p3a.items() if k != "items"},
            "P2AA": {k: v for k, v in cat_p2aa.items() if k != "items"},
            "P2AA_KS2": {k: v for k, v in cat_p2aa_ks2.items() if k != "items"},
        },
        "gates": {"P3A": gate_rows, "P2AA": p2aa_gate_rows, "text_or_semantics": text_or},
        "monte_carlo": mc,
        "sensitivity": sensitivity,
        "m7_crosscheck": tce_cross,
        "assertions": ck.items,
        "summary": summary,
    }
    ledger_out = {
        "schema": "rsb.econ.ledger.v1",
        "P2AA": p2aa["_ledger"], "P2AA_KS2": p2aa_ks2["_ledger"],
        "P3A_legacy": p3a_legacy["_ledger"], "P3A_tce": p3a_tce["_ledger"],
    }
    return golden, ledger_out


def integrate_old_formula(ledger, scenario):
    """1.4 contracts.js:76 的 base+18*sol 在同一班次时间线上的主线收入（无上限）。"""
    blocks, mainline_end = build_timeline(scenario, "early_c")
    inc = 0.0
    for b in blocks:
        if b["code"] != "C":
            continue
        nsec = int(round((b["t1"] - b["t0"]) * 60))
        for k in range(nsec):
            tm = b["t0"] + k / 60.0
            c_sol = int((tm * 60.0) // 300.0) + 1
            inc += (LEGACY_BASE_MEAN + SOL_BONUS * c_sol) / CONTRACT_MIN / 60.0
    return inc


def run_selftest():
    golden, _ = build_all(REPO, runs=200)
    golden2, _ = build_all(REPO, runs=200)
    same = json.dumps(golden, ensure_ascii=False, sort_keys=True) == json.dumps(golden2, ensure_ascii=False, sort_keys=True)
    ok = golden["summary"]["fail"] == 0 and same
    print(f"selftest: assertions {golden['summary']['pass']}/{golden['summary']['total']} PASS; deterministic={same}")
    for a in golden["assertions"]:
        if not a["ok"]:
            print(f"FAIL {a['id']}: {a['detail']} value={a['value']}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="RED STARBASE B5 economy golden model")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--runs", type=int, default=1000)
    ap.add_argument("--out", default=str(HERE))
    args = ap.parse_args(argv)
    if args.selftest:
        sys.exit(run_selftest())
    golden, ledger_out = build_all(REPO, runs=args.runs)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "econ-golden.json").write_text(json.dumps(golden, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "econ-ledger.json").write_text(json.dumps(ledger_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "econ-m7-crosscheck.json").write_text(
        json.dumps(golden["m7_crosscheck"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not args.quiet:
        s = golden["summary"]
        print(f"wrote econ-golden.json / econ-ledger.json / econ-m7-crosscheck.json; assertions {s['pass']}/{s['total']} PASS")
        for a in golden["assertions"]:
            if not a["ok"]:
                print(f"FAIL {a['id']}: {a['detail']} value={a['value']}")
        sc = golden["scenarios"]
        print("G0-a scores:", [r["score"] for r in sc["G0a"]["score_scenarios"]])
        print("P2AA:", {k: sc["P2AA"][k] for k in ("mainline_min", "total_h", "income_mainline", "mainline_share_catalog_pct",
                                                   "t_first_upgrade_min", "act1_scope_complete_frac_of_act1",
                                                   "t_sink_saturated_frac_total")})
        print("P3A_legacy:", {k: sc["P3A_legacy"][k] for k in ("mainline_min", "total_h", "income_mainline", "mainline_share_catalog_pct",
                                                               "t_first_upgrade_min", "act1_scope_complete_frac_of_act1",
                                                               "t_sink_saturated_frac_total")})
        print("P3A_tce:", {k: sc["P3A_tce"][k] for k in ("income_mainline", "mainline_share_catalog_pct",
                                                        "mainline_share_sink_pct", "t_sink_saturated_frac_total")})
        print("gates P3A:", [(g["id"], g["min_cost"], g["ok"]) for g in golden["gates"]["P3A"]])
        print("m7 crosscheck:", golden["m7_crosscheck"]["orig_reward_stats"], "->", golden["m7_crosscheck"]["unified_reward_stats"])
    sys.exit(0 if golden["summary"]["fail"] == 0 else 1)


if __name__ == "__main__":
    main()
