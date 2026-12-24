#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""schedule.py — W0–W3 (G0-a, Plan A) build schedule with person-days, roles and dependencies.

Sources: docs/GDD/SLICE-PLAN.md §0.5 (方案 A), §2.1 (budget), §6 (W0 + D1–D10), §7 (G0-b W4–W7),
docs/GDD/16-slice-15min.md §6.2 (S-01..S-20, 15.5 pd), §7.1 (A1–A17), m2 §8.2 (P0-1..P0-9, 11.0 pd).

Writes out/schedule-w0-w3.json (deterministic).  Run: python3 schedule.py
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rsb_lib as L  # noqa: E402

OUT = HERE / 'out' / 'schedule-w0-w3.json'

ROLES = [
    dict(id='DEV-A', name='主程 / 系统（main.js 接线、风暴补丁、导演 FSM）', fte=1.0, pd_per_week=5.0),
    dict(id='DEV-B', name='系统程序（SlicePulse、冰芯、存档、m2 CP）', fte=1.0, pd_per_week=5.0),
    dict(id='UI', name='UI / 前端（sliceUi、#pulse/#forecast、教学、对比度）', fte=1.0, pd_per_week=5.0),
    dict(id='QA', name='QA / 内容 / 工具链（CDP、遥测、Q01–Q05、盲测）', fte=1.0, pd_per_week=5.0),
]
WEEKS = ['W0', 'W1', 'W2', 'W3']


def T(tid, name, week, role, pd, deps, source, exit_):
    return dict(id=tid, name=name, week=week, role=role, pd=pd, deps=deps, source=source, exit=exit_)


TASKS = [
    # ── W0：前置（≤5 天，与 D1–D5 可并行；SLICE-PLAN §6 W0 + §2.1 存量 P0/WP 10 pd）
    T('W0-01', '签范围 + G0-a 数据裁决落表（X-01..X-20）', 'W0', 'QA', 1.0, [], 'SLICE-PLAN §6 W0；crosscheck.json', '10 条 CONFLICT 逐条有 owner 与改法；X-01/X-02/X-03 在 S-01 落表前定稿'),
    T('W0-02', 'WP-01 claim audit', 'W0', 'QA', 2.0, ['W0-01'], 'SLICE-PLAN §2.1 / §6 W0', 'source 审计 0 mismatch'),
    T('W0-03', 'WP-03 存档 envelope（4 fixture）', 'W0', 'DEV-B', 3.0, [], 'SLICE-PLAN §2.1 / §6 W0', 'rsb.sol.v2/contracts/passport/frontier/landmarks 读写往返一致'),
    T('W0-04', 'WP-04 CI 最小门', 'W0', 'DEV-A', 1.5, [], 'SLICE-PLAN §2.1 / §6 W0', 'CI 绿（lint+单测+Q05）'),
    T('W0-05', 'WP-05 盲测协议 + n=10 招募/排期', 'W0', 'QA', 1.5, ['W0-01'], 'SLICE-PLAN §6 W0 / 16-slice §7.4', '问卷 10 问 + 阈值预注册；10 人排期表'),
    T('W0-06', '存量 P0 修复：双写/P0-4、死代码/P0-7、文案/P0-3', 'W0', 'DEV-A', 0.5, [], 'SLICE-PLAN §6 W0', 'P0-3/4/7 清零'),
    T('W0-07', '存量 P0 修复：字体/P0-1 + i18n/P0-5/6', 'W0', 'UI', 0.5, [], 'SLICE-PLAN §6 W0', 'i18n 20 缺键 / 4 重复归零'),
    # ── W1：数据表 + 核心模型 + UI 空壳（D1–D2 对应）
    T('S-01', 'S-01 数据表落盘（firstNightData.js）', 'W1', 'DEV-A', 0.5, ['W0-01'], '16-slice §6.2 S-01', '全部字符串 [zh,en]；X-01/X-02 修正已入表'),
    T('S-02', 'S-02 风暴确定性补丁 arm(lead,heading)+impactIn', 'W1', 'DEV-A', 0.25, ['W0-01'], '16-slice §6.2 S-02', 'heading=null 与原版逐帧一致；-π/4 时间表 ≤0.2 s'),
    T('S-05', 'S-05 K–01 无人机（drone.js）', 'W1', 'DEV-A', 1.0, [], '16-slice §6.2 S-05', '(60,0) 出现；ping 4 s 冷；跟随 ≤8 m'),
    T('S-06', 'S-06 救援状态机（rescue.js）', 'W1', 'DEV-A', 1.0, ['S-05'], '16-slice §6.2 S-06', '6 条单测：34 m 锁 / 8.5 m+1.2 s / deadline→lost / trust 一次'),
    T('S-03', 'S-03 SlicePulse 5 量表（pulse.js + 7 单测）', 'W1', 'DEV-B', 1.0, ['S-01'], '16-slice §6.2 S-03', '黄金表 60–660 s ≤1.0；pulseAvg 71.0/pulseMin 42.5'),
    T('S-04', 'S-04 冰芯软任务（delivery.js）', 'W1', 'DEV-B', 1.0, ['S-01'], '16-slice §6.2 S-04', '停车 1.4 s；impact=5 扣 12；路径 334.6 m'),
    T('S-08', 'S-08 切片 UI（sliceUi.js + slice.css，Pulse 并入 #brief）', 'W1', 'UI', 1.0, ['S-01'], '16-slice §6.2 S-08；m10 §7.5', 'DOM id 与 §4.1 一致；1280×800 面板 ≤5%'),
    T('S-09', 'S-09 电台队列 + SIX-102 翻页 + K1 预演卡', 'W1', 'UI', 0.5, ['S-08'], '16-slice §6.2 S-09', '队列 3 条不重叠；2 s 后可跳；K1 只记遥测'),
    T('S-10', 'S-10 入口卡（races 页）+ 暂停 + 结算接入', 'W1', 'UI', 0.5, ['S-08'], '16-slice §6.2 S-10', '?slice=night01 直达；不加第 12 个主菜单按钮'),
    T('S-14', 'S-14 语言与文案校对', 'W1', 'UI', 0.25, ['S-01'], '16-slice §6.2 S-14', '无中英混排漏字；EN ≤2 行'),
    T('UI-04', 'UI 对比度/12px 地板 + 切片 CSS 修复', 'W1', 'UI', 1.0, ['W0-07'], 'm10 §7.5（G0-a 8.0 pd 子集）', '3 处对比度修复；12 px 地板'),
    T('UI-01', 'W0 量具基线 + HUD 预算（1280×800）', 'W1', 'UI', 1.5, [], 'm10 §7.5（G0-a 8.0 pd 子集）', 'hud-audit 基线快照；panel ≤5%'),
    T('Q01', 'Q01 content schema + 校验器', 'W1', 'QA', 2.0, ['W0-04'], 'SLICE-PLAN §2.1（Q01 2.0）', 'schema 校验器进 CI'),
    T('Q02', 'Q02 i18n 门（20 缺键 / 4 重复归零）', 'W1', 'QA', 1.5, ['Q01'], 'SLICE-PLAN §2.1（Q02 1.5）', 'i18n 门绿'),
    # ── W2：导演 FSM + 接线 + CDP + 调参（D3–D8 压缩在 W2）
    T('S-07', 'S-07 导演 FSM + 兜底 + 评分 + 遥测（firstNight.js）', 'W2', 'DEV-A', 1.5, ['S-03', 'S-04', 'S-06'], '16-slice §6.2 S-07', '6 条兜底路径单测；score 与 §3.7.1 一致；log ≤400'),
    T('S-11', 'S-11 main.js 接线（startSlice/update/displayFlight/__RSB.slice）', 'W2', 'DEV-A', 1.0, ['S-02', 'S-07'], '16-slice §6.2 S-11', '整备→驾驶→结算全程无异常；控制台 0 error/warn'),
    T('S-12', 'S-12 防线守卫（不污染战役）', 'W2', 'DEV-A', 0.5, ['S-11'], '16-slice §6.2 S-12', '5 个战役 key 逐字节相等；无「全区复电」toast'),
    T('S-13', 'S-13 存档 best / 重开（rsb.slice.night01.v1）', 'W2', 'DEV-A', 0.25, ['S-07'], '16-slice §6.2 S-13', '写读一致；损坏 JSON 回退；重开清 5 类状态'),
    T('S-18', 'S-18 调参与三档兜底', 'W2', 'DEV-A', 1.0, ['S-15'], '16-slice §6.2 S-18', '设计节奏黄金表回放；快 4:30 / 慢 22:00 到结算'),
    T('UI-02', 'UI 呼吸式 #pulse + #forecast 条', 'W2', 'UI', 2.5, ['S-08', 'Q02'], 'm10 §7.5（G0-a 8.0 pd 子集）', '心电常驻 ≤0.33%；#forecast 2 行；CVD 三色+符号'),
    T('S-15', 'S-15 CDP 固定步进自动通关（tools/sol/slice.mjs）', 'W2', 'QA', 1.5, ['S-11'], '16-slice §6.2 S-15', 'node tools/sol/slice.mjs exit 0；断言 A1–A17；<90 s 墙钟'),
    T('S-16', 'S-16 盲测遥测导出与协议', 'W2', 'QA', 0.5, ['S-07', 'S-15'], '16-slice §6.2 S-16', '__RSB.slice().log 可导出；环形 ≤400'),
    T('S-17', 'S-17 性能与画面预算验证', 'W2', 'QA', 0.25, ['S-11'], '16-slice §6.2 S-17', '1080p hi ≥55 fps / p95 ≤25 ms / draw ≤2 / DOM <40'),
    T('Q03', 'Q03 确定性快照', 'W2', 'QA', 1.5, ['Q02'], 'SLICE-PLAN §2.1（Q03 1.5）', '固定步进快照比对通过'),
    T('Q05', 'Q05 qa:fast', 'W2', 'QA', 0.5, ['Q03'], 'SLICE-PLAN §2.1（Q05 0.5）', 'qa:fast 脚本 <10 min'),
    # ── W3：内部试玩 + 盲测 + 缓冲周（方案 A 的 D10 后加一周）
    T('UI-03', 'UI 8 步教学（4 强制）', 'W3', 'UI', 2.0, ['UI-02'], 'm10 §7.5（G0-a 8.0 pd 子集）', '8 步中 4 步强制；可跳过项有记录'),
    T('UI-05', 'UI 切片 UI 测试与截图（F1–F8）', 'W3', 'UI', 1.0, ['UI-02'], 'm10 §7.5（G0-a 8.0 pd 子集）', '8 张 1920×1080 关键帧落盘'),
    T('Q04', 'Q04 本地遥测', 'W3', 'QA', 2.0, ['S-16'], 'SLICE-PLAN §2.1（Q04 2.0）', '遥测环形 400 事件；盲测导出 JSON'),
    T('S-19', 'S-19 内部试玩 3 轮 + 修复', 'W3', 'QA', 1.0, ['S-18'], '16-slice §6.2 S-19', '3 名未参与开发者；P0 清零'),
    T('S-20', 'S-20 缓冲 / 盲测执行 (n=10) + Go/No-Go 报告', 'W3', 'QA', 1.0, ['S-19'], '16-slice §6.2 S-20；16-slice §7.4', '§7.4 全部阈值出数；A1–A17 全绿；报告落盘'),
    # ── m2 City Pulse P0（P0-1..P0-9，11.0 pd）：baseline 计划在 G0-a；adopted（X-04）移到 G0-b W4
    T('P0-1', 'P0-1 常量与纯函数（CP/createPulse/stepPulse/view/solReport）', 'W1', 'DEV-B', 2.0, ['W0-01'], 'm2 §8.2 P0-1（11.0 pd 之一）', '§4 五场景 ±0.5'),
    T('P0-2', 'P0-2 主循环接线（4 Hz 累加器）', 'W2', 'DEV-B', 1.0, ['P0-1'], 'm2 §8.2 P0-2', '__RSB.pulseStep(1200) 从 fixture 跑到 dusk 69.7%'),
    T('P0-3', 'P0-3 五量表全公式 + 迟滞 band', 'W2', 'DEV-B', 2.5, ['P0-1'], 'm2 §8.2 P0-3', '场景 A/B/D/F/G/H/I 全过'),
    T('P0-4', 'P0-4 存档 pulse 字段 + hydrate', 'W2', 'DEV-B', 1.0, ['P0-3'], 'm2 §8.2 P0-4', '旧 v2 夹具照常 load；往返一致'),
    T('P0-5', 'P0-5 PulseView 产出与 m10 #pulse 接线', 'W2', 'UI', 1.5, ['P0-3'], 'm2 §8.2 P0-5', '__RSB.pulse().gauges 5 键 0..1'),
    T('P0-6', 'P0-6 城区 5 态 → zones + 地图脉搏点', 'W3', 'UI', 1.0, ['P0-3'], 'm2 §8.2 P0-6', 'zones 7 键；地图 7 点'),
    T('P0-7', 'P0-7 既有动词挂钩（洗阵列/送水 +25/修泄漏 +8/首次并网）', 'W3', 'DEV-A', 1.0, ['P0-2'], 'm2 §8.2 P0-7', '跑 deliveries[0] → water 恰好 +25'),
    T('P0-8', 'P0-8 班次结算卡', 'W2', 'UI', 0.5, ['P0-2'], 'm2 §8.2 P0-8', '900 s 脚本出现 2 次结算'),
    T('P0-9', 'P0-9 回归脚本与 dev API', 'W3', 'QA', 0.5, ['P0-5'], 'm2 §8.2 P0-9', 'tools/sol/pulse.mjs 输出 §4.5 四分支并断言'),
]
P0_IDS = [t['id'] for t in TASKS if t['id'].startswith('P0-')]


def evaluate(plan_id, drop_p0):
    tasks = [t for t in TASKS if not (drop_p0 and t['id'] in P0_IDS)]
    ids = {t['id'] for t in tasks}
    checks = []

    def ck(cid, ok, detail):
        checks.append(dict(id=cid, ok=bool(ok), detail=detail))

    # deps exist and week order
    missing = sorted({d for t in tasks for d in t['deps'] if d not in ids})
    ck('dep-exists', not missing, 'deps 缺失: %s' % (missing or '无'))
    bad_week = [t['id'] + '<-' + d for t in tasks for d in t['deps'] if d in ids and WEEKS.index(next(x['week'] for x in tasks if x['id'] == d)) > WEEKS.index(t['week'])]
    ck('dep-week', not bad_week, '依赖跨周倒置: %s' % (bad_week or '无'))

    by_week = {w: round(sum(t['pd'] for t in tasks if t['week'] == w), 2) for w in WEEKS}
    by_role = {r['id']: round(sum(t['pd'] for t in tasks if t['role'] == r['id']), 2) for r in ROLES}
    role_week = {}
    for w in WEEKS:
        for r in ROLES:
            v = round(sum(t['pd'] for t in tasks if t['week'] == w and t['role'] == r['id']), 2)
            role_week['%s/%s' % (w, r['id'])] = v
    cap_rw = {r['id']: r['pd_per_week'] for r in ROLES}
    over = {k: v for k, v in role_week.items() if v > cap_rw[k.split('/')[1]] + 1e-9}
    ck('role-week-capacity', not over, '角色/周超载: %s（每人每周 5.0 pd）' % (over or '无'))
    over_w = {w: v for w, v in by_week.items() if v > sum(cap_rw.values()) + 1e-9}
    ck('week-capacity', not over_w, '周总超载: %s（每周 20.0 pd）' % (over_w or '无'))
    total = round(sum(t['pd'] for t in tasks), 2)
    g0a = round(sum(t['pd'] for t in tasks if t['week'] in ('W1', 'W2', 'W3')), 2)
    cap_g0a = sum(cap_rw.values()) * 3
    ck('g0a-budget-total', True, 'W0–W3 合计 %.1f pd（W0 %.1f + W1–W3 %.1f）；W1–W3 容量 %.0f pd，缓冲 %.1f pd (%.0f%%)'
       % (total, by_week['W0'], g0a, cap_g0a, cap_g0a - g0a, 100 * (cap_g0a - g0a) / cap_g0a))
    # required task sets
    s_ids = ['S-%02d' % i for i in range(1, 21)]
    miss_s = [x for x in s_ids if x not in ids]
    ck('m1-S-01..20', not miss_s, 'm1 S-01..S-20 缺失: %s' % (miss_s or '无'))
    q_ids = ['Q01', 'Q02', 'Q03', 'Q04', 'Q05']
    ck('m15-Q01..05', all(q in ids for q in q_ids), 'm15 Q01–Q05 合计 %.1f pd（应为 7.5）' % sum(t['pd'] for t in tasks if t['id'] in q_ids))
    ui_ids = [t['id'] for t in tasks if t['id'].startswith('UI-')]
    ck('m10-UI-subset', abs(sum(t['pd'] for t in tasks if t['id'] in ui_ids) - 8.0) < 1e-9, 'm10 UI 子集 %s 合计 %.1f pd（应为 8.0）' % (ui_ids, sum(t['pd'] for t in tasks if t['id'] in ui_ids)))
    ck('m2-P0', (sum(t['pd'] for t in tasks if t['id'] in P0_IDS) == (0.0 if drop_p0 else 11.0)),
       'm2 City Pulse P0 合计 %.1f pd（baseline 11.0；adopted X-04 → 0，移 G0-b W4）' % sum(t['pd'] for t in tasks if t['id'] in P0_IDS))
    if not drop_p0:
        ck('total-52', abs(total - 52.0) < 1e-9, 'baseline 总人日 = %.1f（SLICE-PLAN §2.1 G0-a 52.0：S 12.5 + S18-20 3.0 + CP 11.0 + UI 8.0 + Q 7.5 + W0 10.0）' % total)
    else:
        ck('total-41', abs(total - 41.0) < 1e-9, 'adopted 总人日 = %.1f（扣掉 m2 CP 11.0）' % total)

    # critical path (longest weighted chain)
    order = {t['id']: i for i, t in enumerate(tasks)}
    memo = {}

    def longest(tid):
        if tid in memo:
            return memo[tid]
        t = next(x for x in tasks if x['id'] == tid)
        best = (0.0, [])
        for d in t['deps']:
            if d in ids and order[d] < order[tid]:
                l, p = longest(d)
                if l > best[0]:
                    best = (l, p)
        memo[tid] = (best[0] + t['pd'], best[1] + [tid])
        return memo[tid]

    crit = (0.0, [])
    for t in tasks:
        l, p = longest(t['id'])
        if l > crit[0]:
            crit = (l, p)
    ck('critical-path', True, '最长加权链（并列取首条）%.2f pd：%s' % (crit[0], ' → '.join(crit[1])))
    m1_chain = ['W0-01', 'S-01', 'S-03', 'S-07', 'S-11', 'S-15', 'S-18', 'S-19', 'S-20']
    chain_ok = True
    for a, b in zip(m1_chain, m1_chain[1:]):
        tb = next((x for x in tasks if x['id'] == b), None)
        if tb is None or a not in tb['deps']:
            chain_ok = False
    chain_pd = round(sum(next(x['pd'] for x in tasks if x['id'] == i) for i in m1_chain if any(x['id'] == i for x in tasks)), 2)
    ck('critical-chain-m1', chain_ok, 'm1 关键链 %s = %.2f pd（与 UI/Q 链并列 9.5 pd）' % (' → '.join(m1_chain), chain_pd))
    return dict(total_pd=total, g0a_build_pd=g0a, by_week=by_week, by_role=by_role,
                by_role_week=role_week, role_week_capacity=cap_rw, week_capacity=sum(cap_rw.values()),
                capacity_w1_w3=cap_g0a, buffer_pd=round(cap_g0a - g0a, 2),
                buffer_pct=round(100 * (cap_g0a - g0a) / cap_g0a, 1),
                tasks=[t['id'] for t in tasks], checks=checks,
                failed=[c['id'] for c in checks if not c['ok']],
                critical_path=dict(pd=round(crit[0], 2), tasks=crit[1],
                                   m1_chain=m1_chain, m1_chain_pd=chain_pd))


def main():
    base = evaluate('baseline', drop_p0=False)
    adopted = evaluate('adopted_x04', drop_p0=True)
    out = dict(
        schema='rsb.g0a.schedule.v1',
        meta=dict(plan='方案 A：G0 评审第 3 周末，G0-b W4–W7，G1 第 7 周末（SLICE-PLAN §0.5，已拍板）',
                  weeks='W0（前置 ≤5 天）+ W1–W3（G0-a 构建与验收，3 周）',
                  team='4 FTE × 3 周 = 60 pd（W1–W3）；W0 另计 4 FTE × 5 天 = 20 pd 容量',
                  sources=['docs/GDD/SLICE-PLAN.md §0.5/§2.1/§6/§7/§8.1',
                           'docs/GDD/16-slice-15min.md §6.2（S-01..S-20）/§7.1（A1–A17）',
                           'docs/GDD-refs/m2/CITY_PULSE_GDD.md §8.2（P0-1..P0-9 11.0 pd）',
                           'crosscheck.json X-04（m2 CP 移出 G0-a 的裁决建议）'],
                  note='W0–W3 排期从 SLICE-PLAN §6 的 D1–D10 映射到 3 周：W1=D1–D3、W2=D4–D8、W3=D9–D10+方案 A 的缓冲周；'
                       'baseline=SLICE-PLAN §2.1 原样 52.0 pd；adopted_x04=crosscheck X-04 采纳后 41.0 pd。'),
        roles=ROLES, weeks=WEEKS, tasks=TASKS,
        p0_ids=P0_IDS,
        plans=dict(baseline=base, adopted_x04=adopted),
        g0b_handoff=dict(weeks='W4–W7（方案 A）',
                         buckets=[dict(name='m2 City Pulse P0（若采纳 X-04 移入）', pd=11.0),
                                  dict(name='m14 美术 P0（1 室内/8 NPC/招牌 atlas/风暴 VFX/货舱+绞盘/1 地标/LOD 工具）', pd=15.0),
                                  dict(name='m11 音频切片（Director v0/8 态/切轨/声景）', pd=12.0),
                                  dict(name='m4 Rig 预览（9 槽 + 400 PT + 磨损/维修）', pd=15.0),
                                  dict(name='m10 完整切片 UI 余量', pd=7.5),
                                  dict(name='m7 合同引擎切片（12 规则 + Board 2.0）', pd=9.25),
                                  dict(name='m15 Q06/Q07（Slice E2E + 存档 fixture）', pd=2.5)],
                         total_pd=72.25,
                         note='SLICE-PLAN §2.1 G0-b 列 ≈61.25 pd（不含移入的 m2 CP 11.0）；总 72.25 pd，W4–W7 4 人 × 4 周 = 80 pd 容量 → 缓冲 9.7%。'),
    )
    L.json_dump(out, OUT)
    print('schedule: baseline total=%.1f (W1-3=%.1f, buffer %.1f pd / %.0f%%), adopted_x04 total=%.1f (buffer %.1f pd / %.0f%%)'
          % (base['total_pd'], base['g0a_build_pd'], base['buffer_pd'], base['buffer_pct'],
             adopted['total_pd'], adopted['buffer_pd'], adopted['buffer_pct']))
    for name, p in (('baseline', base), ('adopted_x04', adopted)):
        print('  [%s] failed=%s' % (name, p['failed'] or 'none'))
        print('    critical: %.2f pd %s' % (p['critical_path']['pd'], ' → '.join(p['critical_path']['tasks'])))
        print('    by_week:', p['by_week'])
        print('    by_role:', p['by_role'])
    fails = base['failed'] + adopted['failed']
    return 1 if fails else 0


if __name__ == '__main__':
    raise SystemExit(main())
