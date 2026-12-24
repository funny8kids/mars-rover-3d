#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crosscheck.py — reconcile m1 draft data, m8 narrative data, m2 City Pulse ref, m4 Rig Lab data
and the merged plan (16-slice / SLICE-PLAN) into a machine-readable findings list.

Writes out/crosscheck.json (deterministic).  Run: python3 crosscheck.py
Exit code 0 when the reconciliation ran (findings are data, not crashes).
"""
from __future__ import annotations
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rsb_lib as L  # noqa: E402

OUT = HERE / 'out' / 'crosscheck.json'


def main():
    root = L.ROOT
    draft = L.parse_draft(root)
    m8_txt = L.read(L.REL_M8, root)
    m8 = json.loads(m8_txt)
    m2 = L.read(L.REL_M2_PY, root)
    m2g = L.read(L.REL_M2_GDD, root)
    m4 = json.loads(L.read(L.REL_M4_JSON, root))
    m4s = L.read(L.REL_M4_SLICE, root)
    s16 = L.read(L.REL_SLICE, root)
    plan = L.read(L.REL_PLAN, root)
    zones = L.parse_zones(root)
    main_c = L.parse_main_constants(root)
    storm_c = L.parse_storm_constants(root)

    findings = []

    def add(fid, severity, title, verdict, evidence, detail, adjudication):
        findings.append(dict(id=fid, severity=severity, title=title, verdict=verdict,
                             evidence=evidence, detail=detail, adjudication=adjudication))

    def line_of_m8(sub, nth=1):
        return L.find_line(m8_txt, sub, nth)

    def m8_sub_line(anchor, sub):
        p = L.find_pos(m8_txt, anchor)
        q = m8_txt.find(sub, p)
        return L.lineno(m8_txt, q) if q >= 0 else -1

    # ── X-01 grid 6/6 ─────────────────────────────────────────────────────
    teleport = [k for k, v in zones.items() if v['teleport']]
    grid_count = len(teleport) - main_c['GRID_COUNT_MINUS']
    district = [k for k in teleport if k != 'hub']
    online0 = [k for k in draft['SLICE']['onlineAtStart'] if k in district]
    after = sorted(set(online0) | (set(draft['SLICE']['links']) & set(district)))
    missing = [k for k in district if k not in after]
    add('X-01', 'high', 'm1 切片并网起点/目标 6/6 与 1.4 电网计数口径不一致（launch 离线）',
        'CONFLICT',
        [L.ev(L.REL_DRAFT, 'onlineAtStart:'), L.ev(L.REL_DRAFT, 'links:'),
         L.ev('src/main.js', 'const GRID_COUNT ='), L.ev('src/main.js', 'function districtRigs()'),
         L.ev('src/main.js', 'const online = rigs.filter(r => r.online).length;'),
         L.ev('src/config.js', "星舰发射台"),
         L.ev(L.REL_SLICE, '6/6')],
        dict(teleport_zones=teleport, grid_count=grid_count, district_rigs=district,
             onlineAtStart=draft['SLICE']['onlineAtStart'], links=draft['SLICE']['links'],
             district_online_after=after, missing=missing, expected='6/6', reachable='%d/%d' % (len(after), grid_count)),
        '主程在 S-01 落表时把 onlineAtStart 改为 [hub, launch, motor, comms, industry]（hub 不计数，4 个 district 在线）+ links [science, habitat] = 6/6；'
        '同时保留 S-12 的 !slice 守卫（第 2 次并网会触发 onGridComplete→advanceMission，main.js:1136-1141）。'
        '若不改数据，则 A4 的 6/6 断言永远无法达成（并网完成度会停在 5/6）。')

    # ── X-02 state order ────────────────────────────────────────────────
    ids = [s['id'] for s in draft['PULSE']['states']]
    strained_idx = ids.index('STRAINED')
    add('X-02', 'high', 'm1 PULSE.states 的 "otherwise" 排在 STEADY/THRIVING 之前，与"自上而下首个匹配"矛盾',
        'CONFLICT',
        [L.ev(L.REL_DRAFT, 'Evaluated top-down'), L.ev(L.REL_DRAFT, "id: 'STRAINED'"),
         L.ev(L.REL_DRAFT, "id: 'THRIVING'"), L.ev(L.REL_VERIFY_PY, 'def state_of(p, wtr, o, h):'),
         L.ev(L.REL_SLICE, 'raw = (mn < 15 || pulse < 35)')],
        dict(order=ids, strained_index=strained_idx, note='STRAINED 规则 "otherwise" 位于 index 1；按 first-match 会把 STEADY/THRIVING 全部吞掉',
             holds={s['id']: s['hold'] for s in draft['PULSE']['states']},
             reference='verify_slice.state_of: CRITICAL → THRIVING → STEADY → STRAINED'),
        '把 STATES 顺序改为 [CRITICAL, THRIVING, STEADY, STRAINED]（或把 STRAINED 移到最后），hold 保持 0/3/3/2 与 16-slice §3.1.3 一致；'
        '单测按 verify_slice.state_of 的判定顺序断言 4 态边界（含 pulse=70/min=50、pulse=55/min=35、min=15、pulse=35）。')

    # ── X-03 trust arithmetic ────────────────────────────────────────────
    te = draft['PULSE']['trustEvents']
    t0 = int(draft['PULSE']['trustStart'])
    derived = {
        'design pace': t0 + te['links'] + te['delivery'] + te['rescueHome'] + te['cleaned'],
        'rescue lost': t0 + te['links'] + te['delivery'] + te['cleaned'] + te['rescueLost'],
        'delivery failed': t0 + te['links'] + te['rescueHome'] + te['cleaned'] + te['deliveryFail'],
        'both, no clean-up (no critical)': t0 + te['links'] + te['deliveryFail'] + te['rescueLost'],
        'both, no clean-up (+criticalOnce)': t0 + te['links'] + te['deliveryFail'] + te['rescueLost'] + te['criticalOnce'],
    }
    pa = 71.0
    scores_alt = {
        'rescue lost @56': L.score(0, 1.0, 1.0, 56, pa),
        'delivery failed @58': L.score(1, 0.0, 1.0, 58, pa),
        'both @38': L.score(0, 0.0, 0.2, 38, pa),
        'both @34': L.score(0, 0.0, 0.2, 34, pa),
    }
    add('X-03', 'high', '16-slice §3.7.1 四个评分场景的 trust 输入（70/60/62/36）与 m1 trustEvents 事件表推导不一致',
        'CONFLICT',
        [L.ev(L.REL_SLICE, '| 设计节奏（都做成）'), L.ev(L.REL_SLICE, '| 救援失败，其余做成'),
         L.ev(L.REL_SLICE, '| 冰芯失败，其余做成'), L.ev(L.REL_SLICE, '| 双失败且不吹扫'),
         L.ev(L.REL_DRAFT, 'trustEvents:'), L.ev(L.REL_VERIFY_PY, 'def score(R, C, D, trust, pa=pavg):')],
        dict(given={'design pace': 70, 'rescue lost': 60, 'delivery failed': 62, 'both, no clean-up': 36},
             derived_from_events=derived, scores_with_given=[85.3, 63.3, 68.7, 31.5],
             scores_with_derived=scores_alt,
             note='design 70=40+6+8+10+6 ✓；rescue lost 应为 56（扣 rescueLost −4）却写 60；delivery failed 应为 58（扣 deliveryFail −4）却写 62；'
                  'both 应为 38（无 critical）或 34（含 criticalOnce −4），写 36 两者都不等'),
        'A14 把 85.3/63.3/68.7/31.5 作为硬断言，因此最小改动是把四个 T 值显式定义为"评分输入"并让 trustEvents 的负项在切片计分里只影响显示、不入分（或将负项权重设为 0）；'
        '若要按事件表严格推导，则黄金值应改为 85.3 / 62.5 / 67.9 / 31.1（both 含 criticalOnce）或 31.9（不含），并同步改 A14 与 verify_slice.py。'
        '二选一必须在 S-01 数据表与 verify_slice 注释里写明口径，不能两套并存。')

    # ── X-04 m2 §8 vs m1 SlicePulse ──────────────────────────────────────
    m2_fixture = re.search(r'pulse = \{ bank: 0, water: 58, oxy: 94, heat: 66, trust: 55\.8', m2g)
    add('X-04', 'high', 'm2 §8 的 City Pulse 切片子集与 m1/16-slice 的 SlicePulse 是两套不同口径的模型',
        'CONFLICT',
        [L.ev(L.REL_M2_GDD, 'pulse = { bank: 0, water: 58, oxy: 94, heat: 66, trust: 55.8'),
         L.ev(L.REL_M2_GDD, 'clean6+送水（满分路径）'), L.ev(L.REL_M2_PY, 'def _slice_branch('),
         L.ev(L.REL_DRAFT, 'start: { P: 34'), L.ev(L.REL_SLICE, '### 3.1 SlicePulse'),
         L.ev(L.REL_PLAN, 'City Pulse P0（CP-01..07）')],
        dict(m2=dict(gauges='bank(0..420 pu·s)/water/oxy/heat/trust', start='bank 0, water 58, oxy 94, heat 66, trust 55.8',
                     dayLength=300, sols=2, scores='51/48/58/61/60/67/64/72', rigs='6 区全 online，film 0.65', work='P0 11.0 pd'),
             m1=dict(gauges='P(0..100)/W/O/H/trust', start='P 34, W 42, O 86, H 62, trust 40',
                     window='15 min (T_DRIVE 60 → report 900)', golden='pulseAvg 71.0, score 85.3/63.3/68.7/31.5', work='S-03 1.0 pd'),
             plan='SLICE-PLAN §2.1 把 m2 P0 11.0 pd 列入 G0-a，§4 又写 G0-a City Pulse = m1 的 5 量表即时版（初值 34/42/86/62/40）'),
        'G0-a（W0–W3）只落 m1 的 SlicePulse（S-03），m2 的 CP-01..07 移出 G0-a 到 G0-b W4（或 G1 的 Act I 全量模型）；'
        'SLICE-PLAN §2.1 的 G0-a 预算随之由 52 pd 降到 41 pd（见 schedule-w0-w3.json plan_adopted）。'
        'm2 的 §8 fixture 保留为 1.0 全量 City Pulse 的回归基准，不进 15 分钟切片。')

    # ── X-05 m8 beats vs m1 BEATS ───────────────────────────────────────
    m8_beats = m8['slice']['beats']
    add('X-05', 'medium', 'm8 slice.beats 六拍文本与 m1 BEATS 时间线多处错位（SIX-102 / INT-102b / 并网 / 风暴起点 / K1）',
        'CONFLICT',
        [L.ev(L.REL_M8, '0:00–1:30'), L.ev(L.REL_M8, 'SIX-102 林讲'),
         L.ev(L.REL_M8, '残骸场方向传来求救'), L.ev(L.REL_M8, 'K1 预演卡'),
         L.ev(L.REL_DRAFT, "id: 'B1_sortie'"), L.ev(L.REL_DRAFT, "id: 'B3_ice'"),
         L.ev(L.REL_DRAFT, "id: 'B4_warning'"), L.ev(L.REL_DRAFT, "id: 'B10_letter'"),
         L.ev(L.REL_PLAN, '切片剧本（以 m1 为准')],
        dict(m8_beats=[b['t'] + ' ' + b['zh'][:28] for b in m8_beats],
             m1_beats=[(b['id'], b['at'], b['deadline']) for b in draft['BEATS']],
             deltas=['m8 0:00–1:30 vs m1 T_DRIVE=60 (B0 deadline 45, B1 at 60)',
                     'm8 1:30–4:00 第一道风墙在西北压来 vs m1 storm arm at B4 = 375 s (6:15)',
                     'm8 4:00–8:00 并网第 2–3 区 + INT-102a + SIX-102 vs m1 links at 120/170 s (2:00–2:50)、rescue 410–625 s (6:50–10:25)、SIX-102 at letter 670 s (11:10)',
                     'm8 8:00–11:00 残骸场 INT-102b + log-02 vs m1 INT-102b when=wreck_optional（15 min 主路径外）',
                     'm8 11:00–14:00 K1 预演卡 vs m1 B10_letter 670–760、B11_report 750/900，m1 BEATS 无 K1 拍',
                     'm8 14:00–15:00 收场 vs m1 report auto 900 (15:00)，设计节奏 750 (12:30)']),
        '以 m1 BEATS 为执行权威（SLICE-PLAN §3 明写"以 m1 为准"）；m8 的 6 段台词原文不动，只改 slice.beats 的 t/zh 描述使其与 m1 beat 表一致：'
        'SIX-102 放 11:10 letter 拍；INT-102b 标注 optional；K1 放 12:30 附近（需补 B 拍，见 X-06）。')

    # ── X-06 missing K1 beat ─────────────────────────────────────────────
    beat_ids = [b['id'] for b in draft['BEATS']]
    add('X-06', 'medium', 'm1 BEATS 缺 K1 预演拍（数据有 K1_PREVIEW、遥测有 k1_preview，SLICE-PLAN B13 却给了 12:30–13:40）',
        'GAP',
        [L.ev(L.REL_DRAFT, "id: 'B10_letter'"), L.ev(L.REL_DRAFT, "id: 'B11_report'"),
         L.ev(L.REL_DRAFT, "'k1_preview'"), L.ev(L.REL_PLAN, '| B13 | 12:30–13:40 |')],
        dict(beats=beat_ids, has_k1_beat=any('K1' in b or 'k1' in b for b in beat_ids)),
        '在 BEATS 增加 B10b_k1（at≈790, deadline 880?）或把 B11_report 拆成 K1→report 两拍；同时把 m8 beat 5 对齐到 11:10–12:30 之间。')

    # ── X-07 SLICE-PLAN trajectory line ──────────────────────────────────
    sim = L.simulate_pulse(draft['PULSE'], storm_c, T_ARM=375.0, lead=90.0, heading=-math.pi / 4,
                           along_hab=L.along(-44, 62, -math.pi / 4), along_sci=L.along(4, 70, -math.pi / 4), t_end=690.0)
    by_t = {r['t']: r for r in sim['rows']}
    traj = re.search(r'黄金轨迹[^\n]*', plan).group(0)
    add('X-07', 'medium', 'SLICE-PLAN:94 的"黄金轨迹"数字与 verify_output/重算不符（t=600 写成 56.3 STRAINED）',
        'CONFLICT',
        [L.ev(L.REL_PLAN, '黄金轨迹'), L.ev(L.REL_VERIFY_OUT, ' 600 '), L.ev(L.REL_VERIFY_OUT, ' 540 ')],
        dict(claim=traj,
             recomputed={'t=540': by_t[540], 't=600': by_t[600], 't=630': by_t[630], 't=660': by_t[660], 't=690': by_t[690]}),
        '以 verify_slice.py + verify_output.txt 为唯一权威（pulseAvg=71.0/pulseMin=42.5，t=540 63.7 STRAINED filmH=0.82，t=600 86.7 THRIVING）；改 SLICE-PLAN:94 这一行。')

    # ── X-08 cleaning windows ────────────────────────────────────────────
    add('X-08', 'medium', 'SLICE-PLAN B10 的吹扫窗口 9:25–10:10 / 10:10–10:40 与 16-slice A12 及 verify 的 2.8 s 吹扫窗口冲突',
        'CONFLICT',
        [L.ev(L.REL_PLAN, '| B10 | 9:25–10:40 |'), L.ev(L.REL_SLICE, '9:25 起 F 2.8 s'),
         L.ev(L.REL_SLICE, '10:20 起 F 2.8 s'), L.ev(L.REL_SLICE, '| A12 |'),
         L.ev(L.REL_VERIFY_PY, 'if 565.0 <= T < 567.8:'), L.ev(L.REL_VERIFY_PY, 'if 620.0 <= T < 622.8:'),
         L.ev('src/main.js', 'LANCE_TAP: 0.30')],
        dict(plan='生活舱 9:25–10:10（45 s）+ 科研区 10:10–10:40（30 s）',
             slice16='12 例黄金表：9:25 起 F 2.8 s；10:20 起 F 2.8 s',
             verify='565–567.8 s 与 620–622.8 s（各 2.8 s，0.30/s）',
             arithmetic='0.30/s × 2.8 s = 0.84 ≥ 0.6（A12）'),
        '以 16-slice A12 + verify_slice 为准：每次吹扫 2.8 s（film 0.82→0），84 s 差距是 SLICE-PLAN 的笔误；'
        '若真按 45 s/30 s 吹扫，则 A12 的"2.8 s 内降 ≥0.6"与黄金表都对不上。改 SLICE-PLAN:88 的 B10 行。')

    # ── X-09 hard stop 22:00 vs 1080 ─────────────────────────────────────
    add('X-09', 'medium', 'A15 慢档 ≤22:00 与 m1 hardStop=1080 s（18:00）以及 SLICE-PLAN"硬上限 18:00"三方冲突',
        'CONFLICT',
        [L.ev(L.REL_SLICE, '| A15 | 兜底无软锁 |'), L.ev(L.REL_DRAFT, 'hardStop: 1080'),
         L.ev(L.REL_PLAN, '硬上限 18:00，22 min 必结算'), L.ev(L.REL_DRAFT, 'force report at 1080')],
        dict(m1_hardStop=1080, m1_report=900, slice16_A15_slow='22:00 = 1320 s', plan_1='硬上限 18:00，22 min 必结算'),
        '把口径拆成两个时钟：切片内 hardStop=1080 s（18:00 强制报告，m1 权威）；22:00 是盲测/自动脚本的会话墙钟（含暂停与重开）。'
        'A15 的措辞改为"慢档在 1080 s（18:00）强制结算；测试会话 ≤22:00"。或若坚持 22:00，则 m1 hardStop 改 1320。')

    # ── X-10 PA-102 dur ─────────────────────────────────────────────────
    radio_pa_dur = None
    for r in m8['radio']:
        if r.get('id') == 'PA-102':
            radio_pa_dur = r['dur']
    add('X-10', 'medium', 'm8 narrative-data 内部：radio.PA-102 dur=25 与 slice.scripts.PA-102 dur=18（及 m1/16-slice 的 18）冲突',
        'CONFLICT',
        [L.ev(L.REL_M8, '"id": "PA-102"'), L.ev(L.REL_M8, '"PA-102": {'),
         L.ev(L.REL_DRAFT, "id: 'PA-102'"), L.ev(L.REL_SLICE, '（18/20/20/15/75/20 s）')],
        dict(radio_dur=radio_pa_dur, slice_script_dur=m8['slice']['scripts']['PA-102']['dur'],
             m1_dur=[c['dur'] for c in draft['CANON_SCRIPTS'] if c['id'] == 'PA-102'][0],
             sum_slice_dur=sum(v['dur'] for v in m8['slice']['scripts'].values())),
        '切片按 slice.scripts + m1 CANON_SCRIPTS 的 18 s 播（6 段合计 168 s）；把 m8 radio 表 PA-102 的 dur 改成 18（或注明 25 是栏目含片头/环境音的整段时长，切片用干声 18 s）。')

    # ── X-11 K-01 location ───────────────────────────────────────────────
    add('X-11', 'medium', 'K–01 位置：m1 RESCUE.at=(60,0) 观星丘 vs m8 INT-102a 台词"低洼地"',
        'DOCUMENTED',
        [L.ev(L.REL_DRAFT, 'at: { x: 60, z: 0 }'), L.ev(L.REL_M8, '低洼地'),
         L.ev(L.REL_M1_REPORT, 'K–01 的位置'), L.ev('src/config.js', "夜空观赏丘")],
        dict(m1=(60, 0), zname=zones['night']['name'], dist_greenhouse_to_night=round(L.dist((-54, 64), (60, 0)), 1),
             m8_text='去低洼地找找它'),
        'G0-a 保持 (60,0)（温室→观星丘 130.7 m 落在 90 s 预警内）；m8 台词不改，由 N05 与镜头字幕承接；若要严格照 m8，则 K–01 移到残骸场/低洼地并给 +60~90 s 加料档。')

    # ── X-12 WX-102 20 min vs 90 s ──────────────────────────────────────
    add('X-12', 'medium', 'WX-102 台词"二十分钟内到"与切片 storm.lead=90 s 不一致',
        'DOCUMENTED',
        [L.ev(L.REL_DRAFT, 'lead: 90'), L.ev(L.REL_DRAFT, "id: 'N05'"), L.ev(L.REL_M1_REPORT, '二十分钟内到')],
        dict(lead=90, wx_text='它会在二十分钟内到', n05='它比预报快。九十秒后前沿启动。'),
        '保持 m8 原文；B1 播 WX-102 作远景预报，B5 delivered 播 N05 把压缩说圆（m1 REPORT §1.5 已给此裁决）。3A 正式版 dayLength 300→1200 时原文可保留。')

    # ── X-13 K1 sol ─────────────────────────────────────────────────────
    k1 = next(c for c in m8['choices'] if c['id'] == 'K1')
    add('X-13', 'low', 'K1 预演放在 Sol 388，而 m8 choices.K1 的正式日期是 Sol 393',
        'DOCUMENTED',
        [L.ev(L.REL_M8, '"id": "K1"'), L.ev(L.REL_DRAFT, "id: 'K1', title:"), L.ev(L.REL_M1_REPORT, 'K1 的日期')],
        dict(m8_sol=k1['sol'], m1_preview_sol=draft['SLICE']['canon']['sol'], preview_options=[o['key'] for o in draft['K1_PREVIEW']['options']]),
        '保持只读预演（只写 k1_preview 遥测，不写 rsb.story.v1）；m8 的 K1 正式卡仍在 Sol 393。K1_PREVIEW 三个选项 key 与 m8 K1 一致（heat/greenhouse/comms），note 的数值亦一致（热+6 信任+2 / 水+4 信任+1 / 信任+2）。')

    # ── X-14 speaker labels ─────────────────────────────────────────────
    chars = {c['id']: c for c in m8['characters']}
    label_pairs = []
    for sid, lab in draft['SPEAKERS'].items():
        if sid in chars:
            label_pairs.append(dict(id=sid, m1=lab[0], m8_role=chars[sid]['role'][0], m8_name=chars[sid]['zh']))
    add('X-14', 'low', 'm1 SPEAKERS 的中文称谓与 m8 角色表不完全一致（通讯员/通信员 等）',
        'CONFLICT',
        [L.ev(L.REL_DRAFT, 'export const SPEAKERS'), L.ev(L.REL_M8, '"id": "lin"')],
        dict(pairs=label_pairs, note='林：m1 写"通讯员"，m8 角色写"通信员"；白/隼/老K 的称谓也不一致（m1 用"职业 · 名字"格式）'),
        'm1 SPEAKERS 仅作字幕说话人标签，与 m8 角色 id 完全一致（echo/bai/sun/lin/xiaoman/oldk 均在 18 人表内）；'
        '把标签文本统一为 m8 的 zh 名（白 / 隼 / 林 / 小满 / 老K / 回声）或保留"气象台 · 白"这类场景称谓但把"通讯员"改成"通信员"。')

    # ── X-15 blind questions ────────────────────────────────────────────
    add('X-15', 'medium', '盲测问卷：m8 8 问 vs 16-slice 10 问；Q8 文本/量表(0–5 vs 1–5)/阈值(≥3.5 vs ≥4.0)不一致',
        'CONFLICT',
        [L.ev(L.REL_M8, '"blindQuestions": ['), L.ev(L.REL_M8, 'passThreshold'),
         L.ev(L.REL_SLICE, '### 7.4 盲测协议与 10 个问题'), L.ev(L.REL_SLICE, '| Q8 |')],
        dict(m8_n=len(m8['slice']['blindQuestions']), slice_n=10,
             m8_threshold=m8['slice']['passThreshold'],
             q8=dict(m8=m8['slice']['blindQuestions'][3], slice16='16-slice §7.4 Q8（K–01 的信号/收班传输…1–5）',
                     m8_scale='0–5', slice_scale='1–5', m8_thr='≥3.5', slice_thr='≥4.0'),
             mapping='16-slice 明写 Q1/Q4/Q7/Q8/Q9/Q10 采用 m8 Q1/Q2/Q3/Q4/Q5/Q7/Q8'),
        '16-slice 的 10 问是切片执行版（含系统 4 问），m8 8 问是叙事版；把 16-slice Q8 的题干与 m8 Q4 统一（同一问不要两个主题：残骸场 vs K–01/收班）、量表统一 1–5、阈值保留更严的 4.0 并注明取代 m8 的 3.5。')

    # ── X-16 m4 slice-riglab 400 PT / Rig preview ───────────────────────
    add('X-16', 'high', 'm4 slice-riglab 把 400 PT 钱包 + 9 槽 Rig 预览放进切片（0:00–1:30），与 SLICE-PLAN G0-a「不做 Rig 新屏」和 m1 无钱包字段冲突',
        'CONFLICT',
        [L.ev(L.REL_M4_SLICE, '400 PT'), L.ev(L.REL_M4_SLICE, 'contractState.credits'),
         L.ev(L.REL_M4_SLICE, '| 0:00–1:30 |'), L.ev(L.REL_PLAN, 'Rig Lab 预览（9 槽灰显'),
         L.ev(L.REL_PLAN, '不做新屏'), L.ev(L.REL_DRAFT, 'trustStart: 40')],
        dict(m4='wallet 400 PT；tyre1 免费；light1 220 / cargo1 280 / batt1 360 三选一；维修 10 PT；9 槽（4 亮 5 灰）；0:00–1:30 车库首开',
             plan='SLICE-PLAN §2.1：m4 Rig 15.0 pd 全部在 G0-b；§4 G0-a：不做新屏，只有 m1 的 2 选 1',
             m1='draft-firstNightData.js 没有 wallet/PT 字段（B5 任务书里"m1 切片 400 PT 备用金"实为 m4 slice-riglab 的定义）'),
        'G0-a（W0–W3）不落 m4 Rig 屏与 400 PT：切片只有 m1 的 2 选 1（perks motor/inertial）。'
        'm4 slice-riglab 的 400 PT/Rig 预览整包移到 G0-b W4（SLICE-PLAN §7 W4 已排）；若协调者要在 G0-a 加 400 PT，需另加 m4 的 15 pd 并把 W1–W3 容量从 60 pd 提到 75 pd。')

    # ── X-17 trust base/scale ───────────────────────────────────────────
    add('X-17', 'medium', 'm2 全量模型 trust0=50、阈 60/40 与 m8 trust.base=40、E2/E3=60/75、m1 trustStart=40 不一致',
        'CONFLICT',
        [L.ev(L.REL_M2_PY, 'trust0=50.0'), L.ev(L.REL_M2_GDD, '50（各区 50）'),
         L.ev(L.REL_M8, '"base": 40'), L.ev(L.REL_M8, '"E2": 60'), L.ev(L.REL_DRAFT, 'trustStart: 40')],
        dict(m2=dict(trust0=50.0, calmCap=60.0, gdd='信任 初 50 / ≥60 同心 / <40 离心'),
             m8=dict(base=40, E2=60, E3=75), m1=dict(trustStart=40, trustMax=100, full=70)),
        '统一起点 40（m8 canon + 切片 m1）；m2 全量模型把 trust0 从 50 改 40，或显式定义"新游戏 40，首个 Sol 结束 +10 校准后进入 50 体系"并写映射；'
        'E3 的 75 与 m2 的 60 阈值不冲突（不同结局档），但需在 m2 §3.6 注明三阈值 40/60/75 的来源。')

    # ── X-18 citation drift ─────────────────────────────────────────────
    cites = [
        ('src/frontier.js', 47, 's.ping=4', 'm1 draft 注释 frontier.js:47 → ping=4/lock=8 在 46 行'),
        ('src/world/environment.js', 29, 'this.dayT = 0.313', 'm1 draft 注释 environment.js:29 → dayT 在 28 行（16-slice 同误）'),
        ('src/deliveries.js', 14, '[50,85', 'm1 draft 注释 deliveries.js:14 → 提纯站 [50,85] 在 8 行'),
    ]
    drift = []
    for rel, ln, token, note in cites:
        txt = L.read(rel, root).splitlines()
        actual = txt[ln - 1] if ln - 1 < len(txt) else ''
        where = None
        for i, l in enumerate(txt, 1):
            if token in l:
                where = i
                break
        if token not in actual:
            drift.append(dict(file=rel, cited=ln, actual=where, note=note))
    add('X-18', 'low', 'm1 draft 的三处 file:line 引用漂移（其余 props/main/expedition/deliveries 引用逐一核对正确）',
        'CONFLICT',
        [L.ev(L.REL_DRAFT, 'frontier.js:47'), L.ev(L.REL_DRAFT, 'environment.js:29'),
         L.ev(L.REL_DRAFT, 'deliveries.js:14')],
        dict(drift=drift),
        '只改注释行号（不改逻辑）：frontier.js:47→46、environment.js:29→28、deliveries.js:14→8；'
        '核过的正确引用：props.js:1431/1965/2202/2233（putDeck 行）、deliveries.js:33/34/35/37/38/40、frontier.js:38/62/65/67、main.js:1452/1462/1469、expedition.js:39、dispatch.js:6、config.js:67、props.js:1976/2475。')

    # ── X-19 canon script order ─────────────────────────────────────────
    add('X-19', 'low', 'm8 slice.episodes 的顺序与 m1 CANON_SCRIPTS 的播放顺序不同',
        'CONFLICT',
        [L.ev(L.REL_M8, '"episodes": ['), L.ev(L.REL_DRAFT, 'export const CANON_SCRIPTS')],
        dict(m8_episodes=m8['slice']['episodes'], m1_order=[c['id'] for c in draft['CANON_SCRIPTS']],
             m8_scripts_keys=list(m8['slice']['scripts'].keys()),
             dur_sum=sum(c['dur'] for c in draft['CANON_SCRIPTS'])),
        '集合与 dur 完全一致（合计 168 s）；以 m1 的 when 顺序为准播放（PA-102→WX-102→INT-102a→INT-102c→SIX-102，INT-102b 可选），m8 episodes 数组顺序改为播放顺序或注明只是清单顺序。')

    # ── X-20 text budget claim ──────────────────────────────────────────
    def cjk(s):
        return sum(1 for ch in s if '\u4e00' <= ch <= '\u9fff')
    scr_cjk = sum(cjk(x) for v in m8['slice']['scripts'].values() for x in v['zh'])
    nud_cjk = sum(cjk(n['zh']) for n in draft['NUDGES'])
    nud_raw = sum(len(n['zh']) for n in draft['NUDGES'])
    add('X-20', 'low', '16-slice §6.5 的文本量口径：6 段台词 234 CJK 对；N01–N08 "约 170 字" 实测仅 102 CJK / 137 字符',
        'CONFLICT',
        [L.ev(L.REL_SLICE, '6 段台词 234 字'), L.ev(L.REL_SLICE, '约 170 字'), L.ev(L.REL_DRAFT, 'export const NUDGES')],
        dict(scripts_cjk=scr_cjk, nudges_cjk=nud_cjk, nudges_chars=nud_raw,
             note='6 段台词原文 raw 299 字符 / CJK 234 字（与 16-slice 一致）'),
        '把 16-slice §6.5 的"N01–N08 约 170 字"改为"约 100 CJK / 137 字符"（或补写至 170 CJK）；文本预算按 CJK 口径统一。')

    # ── X-22 voSeconds 150 vs scripts 168 ───────────────────────────────
    add('X-22', 'low', 'm8 slice.voSeconds=150 与 6 段脚本 dur 合计 168 s（m8 report:917 也写 168 s）不一致',
        'CONFLICT',
        [L.ev(L.REL_M8, '"voSeconds": 150'), L.ev(L.REL_M8, '"PA-102": {'),
         L.ev('docs/GDD-refs/m8/report.md', '6 段按 `dur` 合计 168 s'), L.ev(L.REL_SLICE, '（18/20/20/15/75/20 s）')],
        dict(voSeconds=m8['slice']['voSeconds'], scripts_sum=sum(v['dur'] for v in m8['slice']['scripts'].values()),
             scripts={k: v['dur'] for k, v in m8['slice']['scripts'].items()}, diff=sum(v['dur'] for v in m8['slice']['scripts'].values()) - m8['slice']['voSeconds']),
        '把 slice.voSeconds 改为 168（6 段 dur 之和）；若 150 是“不含 PA-102（18 s）的 VO 时长”，在字段旁写明口径，避免与 m8 report:917 和 16-slice 的 168 s 打架。')

    # ── X-21 summary of consistent key numbers ──────────────────────────
    add('X-21', 'info', '已核对一致的关键数字（无需修改）',
        'OK',
        [L.ev(L.REL_DRAFT, 'id: \'night01\''), L.ev(L.REL_VERIFY_PY, 'print(f\'trust full path = {trust_full}\')')],
        dict(canon=dict(sol=draft['SLICE']['canon']['sol'], day=draft['SLICE']['canon']['day'], act=draft['SLICE']['canon']['act'],
                        title=draft['SLICE']['canon']['title'], m8_title=m8['slice']['title']),
             pulse_start=draft['PULSE']['start'], trust=[draft['PULSE']['trustStart'], 70],
             weights=draft['PULSE']['weights'], gauge_bands=draft['PULSE']['gaugeBands'],
             script_durs={c['id']: c['dur'] for c in draft['CANON_SCRIPTS']},
             k1_options_match=True, speakers_all_in_m8=True,
             score=[85.3, 63.3, 68.7, 31.5], grades=[[92, 'S'], [78, 'A'], [62, 'B'], [0, 'C']],
             storm_legs=dict(front=round(L.storm_model(storm_c)['front_len'], 3), clear=round(L.storm_model(storm_c)['clear_len'], 3)),
             distances=dict(route=334.6, escort=131.5, greenhouse_night=130.7, motor_science=121.5)),
        '无（informational）')

    findings.sort(key=lambda f: int(f['id'].split('-')[1]))
    sev = {}
    for f in findings:
        sev[f['severity']] = sev.get(f['severity'], 0) + 1
    out = dict(schema='rsb.g0a.crosscheck.v1',
               summary=dict(n=len(findings), by_severity=sev,
                            conflicts=sum(1 for f in findings if f['verdict'] == 'CONFLICT'),
                            documented=sum(1 for f in findings if f['verdict'] == 'DOCUMENTED'),
                            gaps=sum(1 for f in findings if f['verdict'] == 'GAP')),
               findings=findings)
    L.json_dump(out, OUT)
    print('crosscheck: %d findings (%s)' % (len(findings), ', '.join('%s=%d' % kv for kv in sorted(sev.items()))))
    for f in findings:
        print('  [%s] %s %s — %s' % (f['severity'], f['id'], f['verdict'], f['title']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
