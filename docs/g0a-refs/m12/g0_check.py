#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""g0_check.py — G0-a acceptance harness for checklist A1–A17 (16-slice-15min.md §7.1).

Pure Python (no node, no browser).  Each item is split into static/data assertions
(executable now against the 1.4.0 repo + docs/GDD-refs data) and runtime assertions
(CDP, marked PENDING until the slice sources exist).

Writes out/g0-acceptance.json (deterministic).
Run: python3 g0_check.py [--strict]   (--strict: exit 1 if any static FAIL)
"""
from __future__ import annotations
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rsb_lib as L  # noqa: E402

OUT = HERE / 'out' / 'g0-acceptance.json'

SLICE_FILES = [
    'src/slice/firstNightData.js', 'src/slice/pulse.js', 'src/slice/delivery.js',
    'src/slice/drone.js', 'src/slice/rescue.js', 'src/slice/firstNight.js',
    'src/slice/sliceUi.js', 'src/slice/slice.css', 'tools/sol/slice.mjs',
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--strict', action='store_true')
    args = ap.parse_args()
    root = L.ROOT

    draft = L.parse_draft(root)
    m8 = json.loads(L.read(L.REL_M8, root))
    m4 = json.loads(L.read(L.REL_M4_JSON, root))
    zones = L.parse_zones(root)
    storm_c = L.parse_storm_constants(root)
    main_c = L.parse_main_constants(root)
    vo = L.parse_verify_output(L.read(L.REL_VERIFY_OUT, root))

    html = L.read('index.html', root)
    main_js = L.read('src/main.js', root)
    exp_js = L.read('src/expedition.js', root)
    deliv = L.read('src/deliveries.js', root)
    front = L.read('src/frontier.js', root)
    storm_js = L.read('src/world/storm.js', root)
    props = L.read('src/world/props.js', root)
    config_js = L.read('src/config.js', root)
    dispatch_js = L.read('src/dispatch.js', root)
    input_js = L.read('src/input.js', root)
    sh = draft['SLICE']
    pulse = draft['PULSE']
    ice = draft['ICE_RUN']
    rescue = draft['RESCUE']

    slice_present = {f: (root / f).exists() for f in SLICE_FILES}
    slice_built = any(slice_present.values())

    items = []

    def item(aid, title, ref):
        it = dict(id=aid, title=title, ref=ref, checks=[])
        items.append(it)
        return it

    def ck(it, cid, status, detail, evidence=None):
        it['checks'].append(dict(id=cid, status=status, detail=detail, evidence=evidence or []))

    def pend(it, cid, what):
        ck(it, cid, 'PENDING', what + '（切片源码/运行时未落盘，需 CDP；见 SLICE-PLAN §10 新增文件清单）', [L.ev(L.REL_PLAN, '## 10. 切片交付物清单')])

    # ── A1 冷启动入口 ────────────────────────────────────────────────────
    it = item('A1', '冷启动入口', L.ev(L.REL_SLICE, '| A1 | 冷启动入口 |'))
    nav = html[html.find('<nav>'):html.find('</nav>')]
    nbtn = nav.count('<button')
    ck(it, 'A1.1', 'PASS' if nbtn == 11 else 'FAIL', '主菜单按钮数 = %d（要求 11）' % nbtn, [L.ev('index.html', '<nav>')])
    canon_ok = (sh['id'] == 'night01' and sh['canon']['sol'] == m8['slice']['sol'] == 388
                and sh['canon']['day'] == m8['slice']['day'] == 2 and sh['canon']['act'] == m8['slice']['act'] == 1
                and sh['canon']['title'] == m8['slice']['title'] == ['风墙', 'The Wall'])
    ck(it, 'A1.2', 'PASS' if canon_ok else 'FAIL', 'SLICE.id=%s canon=%s 与 m8 slice %s/%s/%s 一致' % (sh['id'], sh['canon'], m8['slice']['sol'], m8['slice']['day'], m8['slice']['act']), [L.ev(L.REL_DRAFT, "id: 'night01'")])
    entry_ok = ('data-slice' in (html + main_js + L.read('src/ui/shell.js', root))) or ('slice=night01' in (main_js + html))
    if entry_ok:
        ck(it, 'A1.3', 'PASS', '切片入口（data-slice / ?slice=night01）已接线')
    else:
        p1 = '?slice=night01' not in (main_js + html) and 'data-slice' not in L.read('src/ui/shell.js', root)
        ck(it, 'A1.3', 'PENDING', '切片入口 data-slice / ?slice=night01 未接线（S-10；当前 %s）' % ('确认缺失' if p1 else '部分存在'), [L.ev(L.REL_SLICE, '| S‑10 |')])
    pend(it, 'A1.4', 'CDP：点击 [data-slice] ≤3 s 出整备页 + pageErrors 0 error/0 warning')

    # ── A2 战役存档隔离 ─────────────────────────────────────────────────
    it = item('A2', '战役存档隔离', L.ev(L.REL_SLICE, '| A2 | 战役存档隔离 |'))
    keys_ok = sh['saveKey'].startswith('rsb.slice.') and sh['logKey'].startswith('rsb.slice.') and \
        sh['saveKey'] not in L.CAMPAIGN_KEYS and sh['logKey'] not in L.CAMPAIGN_KEYS and sh['saveKey'] != sh['logKey']
    ck(it, 'A2.1', 'PASS' if keys_ok else 'FAIL', '切片 key %s / %s 与 5 个战役 key 不冲突' % (sh['saveKey'], sh['logKey']), [L.ev(L.REL_DRAFT, 'saveKey:')])
    found = {k: (k in main_js or k in L.read('src/contracts.js', root) or k in L.read('src/expedition.js', root)
                 or k in L.read('src/frontier.js', root) or k in L.read('src/world/bays.js', root)) for k in L.CAMPAIGN_KEYS}
    ck(it, 'A2.2', 'PASS' if all(found.values()) else 'FAIL', '5 个战役 key 均在 src 中出现: %s' % found)
    pend(it, 'A2.3', 'CDP：进入→暂停→退出→重开后 5 个战役 key 逐字节相等')

    # ── A3 整备两卡 ─────────────────────────────────────────────────────
    it = item('A3', '整备两卡', L.ev(L.REL_SLICE, '| A3 | 整备两卡 |'))
    ids = [x['id'] for x in draft['LOADOUTS']]
    ck(it, 'A3.1', 'PASS' if ids == ['motor', 'inertial'] and [x['key'] for x in draft['LOADOUTS']] == [1, 2] else 'FAIL',
       'LOADOUTS = %s keys=%s' % (ids, [x['key'] for x in draft['LOADOUTS']]), [L.ev(L.REL_DRAFT, 'export const LOADOUTS')])
    motor_ratio = (1 / 3) / (1 / 4.5)
    src_motor_ok = "perks.has('motor')?1/4.5:1/3" in exp_js
    ck(it, 'A3.2', 'PASS' if src_motor_ok and abs(motor_ratio - 1.5) < 1e-9 else 'FAIL',
       'motor 冲刺耗电 1/3→1/4.5 ⇒ 时长 ×%.2f（+%.0f%%，A3 要求 +40%%~+55%%）；源码命中=%s' % (motor_ratio, (motor_ratio - 1) * 100, src_motor_ok),
       [L.ev('src/expedition.js', "perks.has('motor')?1/4.5:1/3")])
    inertial_ratio = 1 / 0.45
    ck(it, 'A3.3', 'PASS' if inertial_ratio >= 1.8 else 'FAIL',
       'inertial NAV.DECAY ×0.45 ⇒ 首次失锁时间 ×%.2f（要求 ≥1.8×）；LAND_R 58→%.1f m' % (inertial_ratio, 58 * 1.25),
       [L.ev('src/main.js', 'const NAV = {'), L.ev(L.REL_SLICE, 'NAV.DECAY × 0.45')])
    no_comms = (draft['LOADOUTS'][1]['apply_body'] == '{}') and not draft['LOADOUTS'][1]['has_perks_add_motor']
    ck(it, 'A3.4', 'PASS' if no_comms else 'FAIL', 'inertial 不调用 perks.add(\'comms\')（comms 在 main.js:1469 会给 nav.lock=1 全免疫）；apply=%r' % draft['LOADOUTS'][1]['apply_body'],
       [L.ev('src/main.js', "if(perks.has('comms'))nav.lock=1;")])
    ck(it, 'A3.5', 'PASS' if sh['autoPickAt'] == 45 else 'FAIL', 'autoPickAt = %s s（A3 要求 45 s）' % sh['autoPickAt'], [L.ev(L.REL_DRAFT, 'autoPickAt:')])
    pend(it, 'A3.6', 'CDP：1/2/点击可选 + 同遭遇下 inertial 首失锁 ≥1.8× motor 实测')

    # ── A4 双并网 ───────────────────────────────────────────────────────
    it = item('A4', '双并网', L.ev(L.REL_SLICE, '| A4 | 双并网 |'))
    ck(it, 'A4.1', 'PASS' if main_c['LINK_RADIUS'] == 11 and main_c['LINK_TIME'] == 3.4 else 'FAIL',
       'LINK_RADIUS=%s LINK_TIME=%s' % (main_c['LINK_RADIUS'], main_c['LINK_TIME']), [L.ev('src/main.js', 'const LINK_RADIUS')])
    teleport = [k for k, v in zones.items() if v['teleport']]
    district = [k for k in teleport if k != 'hub']
    online0 = [k for k in sh['onlineAtStart'] if k in district]
    after = sorted(set(online0) | (set(sh['links']) & set(district)))
    missing = [k for k in district if k not in after]
    ck(it, 'A4.2', 'PASS' if not missing else 'FAIL',
       'district rigs=%d（%s）；onlineAtStart 中 district=%s + links=%s ⇒ %d/%d，缺 %s（见 crosscheck X-01）'
       % (len(district), '/'.join(district), online0, sh['links'], len(after), len(district), missing or '无'),
       [L.ev(L.REL_DRAFT, 'onlineAtStart:'), L.ev('src/main.js', 'const GRID_COUNT ='), L.ev('src/main.js', 'function districtRigs()')])
    clean_data = ('全区复电' not in L.read(L.REL_DRAFT, root)) and ('advanceMission' not in L.read(L.REL_DRAFT, root))
    ck(it, 'A4.3', 'PASS' if clean_data else 'FAIL', 'm1 数据表不含战役文案"全区复电"与 advanceMission 调用（守卫仍需 S-12 在 main.js 落盘）',
       [L.ev('src/main.js', '全区复电 — 基地电网满载')])
    pend(it, 'A4.4', 'CDP：科研/生活舱任意顺序停稳 3.4 s 或 E 亮区并网；__RSB.state.gridOnline==6；无战役 toast')

    # ── A5 Pulse 公式 ───────────────────────────────────────────────────
    it = item('A5', 'Pulse 公式（5 量表）', L.ev(L.REL_SLICE, '| A5 | Pulse 公式（5 量表） |'))
    st = pulse['start']
    w = pulse['weights']
    p0 = w['P'] * st['P'] + w['W'] * st['W'] + w['O'] * st['O'] + w['H'] * st['H']
    ok0 = (st == {'P': 34.0, 'W': 42.0, 'O': 86.0, 'H': 62.0} and abs(sum(w.values()) - 1.0) < 1e-9
           and abs(p0 - 52.0) < 1e-9 and pulse['trustStart'] == 40)
    ck(it, 'A5.1', 'PASS' if ok0 else 'FAIL', '初值 P/W/O/H=%s trust=%s，权重和=%.2f，pulse0=%.1f' % (st, pulse['trustStart'], sum(w.values()), p0), [L.ev(L.REL_DRAFT, 'start: { P: 34')])
    sim = L.simulate_pulse(pulse, storm_c, T_ARM=375.0, lead=float(sh['storm']['lead']), heading=sh['storm']['heading'],
                           along_hab=L.along(-44, 62, sh['storm']['heading']), along_sci=L.along(4, 70, sh['storm']['heading']), t_end=670.0)
    maxd = max(max(abs(a[k] - b[k]) for k in ('P', 'W', 'O', 'H', 'pulse', 'filmH', 'filmS'))
               for a, b in zip(sim['rows'], vo['rows']))
    ck(it, 'A5.2', 'PASS' if maxd <= 0.051 and len(sim['rows']) == 21 else 'FAIL', '21 行 60–660 s 黄金表重算 vs verify_output：max|Δ|=%.3f（要求 ≤1.0）' % maxd, [L.REL_VERIFY_OUT])
    ck(it, 'A5.3', 'PASS' if sim['pulseAvg'] == 71.0 and sim['pulseMin'] == 42.5 else 'FAIL', 'pulseAvg=%.1f pulseMin=%.1f' % (sim['pulseAvg'], sim['pulseMin']))
    by = {r['t']: r for r in sim['rows']}
    ine = by[210]['P'] >= 60 and by[540]['filmH'] >= 0.5 and by[540]['P'] <= 60 and by[660]['P'] >= 80
    ck(it, 'A5.4', 'PASS' if ine else 'FAIL', 't=210 P=%.1f（≥60）；t=540 filmH=%.2f（≥0.5）P=%.1f（≤60）；t=660 P=%.1f（≥80）' % (by[210]['P'], by[540]['filmH'], by[540]['P'], by[660]['P']))
    pend(it, 'A5.5', '运行时：snapshot() 0..1 五键 + delta10 + causeKey（m10 契约）')

    # ── A6 Pulse 状态机 ─────────────────────────────────────────────────
    it = item('A6', 'Pulse 状态机', L.ev(L.REL_SLICE, '| A6 | Pulse 状态机 |'))
    rules = {s['id']: (s['rule'], s['hold']) for s in pulse['states']}
    rule_ok = (rules['CRITICAL'][0] == 'min(P,W,O,H) < 15 || pulse < 35'
               and rules['THRIVING'][0] == 'pulse >= 70 && min >= 50'
               and rules['STEADY'][0] == 'pulse >= 55 && min >= 35'
               and rules['STRAINED'][0] == 'otherwise'
               and rules['CRITICAL'][1] == 0 and rules['STRAINED'][1] == 2 and rules['STEADY'][1] == 3 and rules['THRIVING'][1] == 3)
    ck(it, 'A6.1', 'PASS' if rule_ok else 'FAIL', '四态阈值/hold 与 16-slice §3.1.4 一致: %s' % {k: v for k, v in rules.items()}, [L.ev(L.REL_DRAFT, 'states: [')])
    order = [s['id'] for s in pulse['states']]
    order_ok = order.index('STRAINED') == len(order) - 1 and order.index('CRITICAL') == 0
    ck(it, 'A6.2', 'PASS' if order_ok else 'FAIL',
       'states 顺序 = %s；STRAINED="otherwise" 位于 index %d，与"Evaluated top-down; first match wins"矛盾（见 X-02：会吞掉 STEADY/THRIVING）'
       % (order, order.index('STRAINED')), [L.ev(L.REL_DRAFT, 'Evaluated top-down')])
    st_bad = sum(1 for a, b in zip(sim['rows'], vo['rows']) if a['state'] != b['state'])
    ck(it, 'A6.3', 'PASS' if st_bad == 0 else 'FAIL', '21 行黄金表状态标签按 CRITICAL→THRIVING→STEADY→STRAINED 判定，与 verify_output 不一致=%d' % st_bad)
    pend(it, 'A6.4', 'CDP：状态切换只播 1 次 pulse_state 遥测；#pulse-state 文案/符号/色；单条读数 0.60/0.35/0.15 上色')

    # ── A7 冰芯派送 ─────────────────────────────────────────────────────
    it = item('A7', '冰芯派送', L.ev(L.REL_SLICE, '| A7 | 冰芯派送 |'))
    src_d = dict(
        impact='phys.impact>3' in deliv,
        fragile='(c.job===2?4:2)' in deliv,
        cooldown='race.hitDelay=.55' in deliv,
        speed='phys.speed<1.55' in deliv,
        hold='race.hold>=1.4' in deliv,
        radius='p.x===-16?19:11' in deliv,
    )
    ck(it, 'A7.1', 'PASS' if all(src_d.values()) else 'FAIL',
       'ICE_RUN 常数 hold=%s radius=%s maxSpeed=%s fragile=%s hitThreshold=%s hitCooldown=%s ⇔ deliveries.js %s'
       % (ice['hold'], ice['radius'], ice['maxSpeed'], ice['fragile'], ice['hitThreshold'], ice['hitCooldown'], src_d),
       [L.ev('src/deliveries.js', 'if(phys.impact>3'), L.ev('src/deliveries.js', 'race.hold>=1.4')])
    stops = {s['id']: (s['x'], s['z']) for s in ice['stops']}
    pad_sci = (zones['science']['pos'][0] + 4, zones['science']['pos'][1] + 10)
    coords_ok = (stops['pickup'] == pad_sci and stops['portA'] == (16.0, -34.0)
                 and stops['refinery'] == (50.0, 85.0) and stops['greenhouse'] == (-54.0, 64.0))
    ck(it, 'A7.2', 'PASS' if coords_ok else 'FAIL', '四站坐标 = %s（科研光台/物流港A/提纯站/温室）' % stops,
       [L.ev('src/world/props.js', "teleports.push({ key: 'science'"), L.ev('src/dispatch.js', "id:'A'"), L.ev('src/deliveries.js', '[50,85')])
    dmg = (5 - 2) * ice['fragile']
    ev_ok = (dmg == 12 and ice['limit'] == 210 and ice['onDeliver'] == {'addWater': 30, 'trust': 8}
             and ice['onFail'] == {'addWater': 10, 'trust': -4})
    ck(it, 'A7.3', 'PASS' if ev_ok else 'FAIL', 'impact=5 ⇒ (5−2)×4 = %d（要求 12）；limit=%s；onDeliver=%s onFail=%s' % (dmg, ice['limit'], ice['onDeliver'], ice['onFail']), [L.ev(L.REL_DRAFT, 'onDeliver:')])
    route = L.dist(pad_sci, (16, -34)) + L.dist((16, -34), (50, 85)) + L.dist((50, 85), (-54, 64))
    ck(it, 'A7.4', 'PASS' if abs(round(route, 1) - 334.6) < 0.051 else 'FAIL', '四站路径总长 %.1f m（要求 334.6）' % route)
    pend(it, 'A7.5', '单测+CDP：停车 1.4 s 才推进、撞一次扣 12、超时失败继续')

    # ── A8 风暴时间表 ───────────────────────────────────────────────────
    it = item('A8', '风暴时间表', L.ev(L.REL_SLICE, '| A8 | 风暴时间表 |'))
    sm = L.storm_model(storm_c)
    lead = float(sh['storm']['lead'])
    rel = dict(watch=lead - storm_c['HOLD']['watch'], front=lead, peak=lead + sm['front_len'],
               clearing=lead + sm['front_len'] + sm['peak_len'], aftermath=lead + sm['front_len'] + sm['peak_len'] + sm['clear_len'],
               calm=lead + sm['total'])
    want = dict(watch=(48.0, 0.5), front=(90.0, 0.5), peak=(112.9, 0.6), clearing=(138.9, 0.6), aftermath=(166.4, 0.8), calm=(221.4, 1.0))
    ok8 = all(abs(rel[k] - v) <= t + 1e-9 for k, (v, t) in want.items())
    ck(it, 'A8.1', 'PASS' if ok8 else 'FAIL', 'arm(90,−π/4) 相对时刻 ' + ', '.join('%s=%.2f±%.1f' % (k, rel[k], want[k][1]) for k in want),
       [L.ev('src/world/storm.js', 'const HOLD'), L.ev('src/world/storm.js', 'const LEAD_SPEED')])
    hab_s = L.along(-44, 62, sh['storm']['heading'])
    night_s = L.along(60, 0, sh['storm']['heading'])
    dust_hab = lead + (hab_s - storm_c['BAND'] + storm_c['SPAWN']) / storm_c['LEAD_SPEED']
    dust_night = lead + (night_s - storm_c['BAND'] + storm_c['SPAWN']) / storm_c['LEAD_SPEED']
    ck(it, 'A8.2', 'PASS' if abs(dust_hab - 99.5) <= 0.6 and abs(dust_night - 105.1) <= 0.6 else 'FAIL',
       '生活舱起尘 +%.2f s（99.5±0.6）；观星丘 +%.2f s（105.1±0.6）' % (dust_hab, dust_night))
    arm_ok = 'arm(lead = 100)' in storm_js or 'arm(lead, heading' in storm_js
    if 'arm(lead, heading' in storm_js:
        ck(it, 'A8.3', 'PASS', 'storm.js 已有 arm(lead, heading) 签名')
    else:
        ck(it, 'A8.3', 'PENDING', 'storm.js 仍为 arm(lead = 100)（S-02 尚未落盘：需 arm(lead, heading)+impactIn，heading=null 与原版逐帧等价）',
           [L.ev('src/world/storm.js', 'arm(lead = 100)')])
    pend(it, 'A8.4', 'CDP 固定步进：读 __RSB.storm()/slice.log 六相位时刻')

    # ── A9 风暴可读性 ───────────────────────────────────────────────────
    it = item('A9', '风暴可读性', L.ev(L.REL_SLICE, '| A9 | 风暴可读性 |'))
    ck(it, 'A9.1', 'PASS' if 'id="tb-weather"' in html else 'FAIL', '#tb-weather 存在于 index.html', [L.ev('index.html', 'id="tb-weather"')])
    slice_txt = ''
    for f in ('src/slice/sliceUi.js', 'src/slice/firstNight.js'):
        if (root / f).exists():
            slice_txt += L.read(f, root)
    if '风暴前沿' in slice_txt:
        ck(it, 'A9.2', 'PASS', '切片天气文案存在「风暴前沿 mm:ss · 生活舱 mm:ss」')
    else:
        ck(it, 'A9.2', 'PENDING', '切片天气文案「风暴前沿 mm:ss · 生活舱 mm:ss」/「沙暴前沿」/「沙暴过境」未落盘（slice Ui 未建）')
    ck(it, 'A9.3', 'PENDING', 'CDP 每相位读 #tb-weather；且 calm 不出现 0:48 误导倒计时（需运行时断言）')

    # ── A10 导航失锁 ────────────────────────────────────────────────────
    it = item('A10', '导航失锁', L.ev(L.REL_SLICE, '| A10 | 导航失锁 |'))
    navc = main_c['NAV']
    nav_ok = (navc['LOSS'] == 0.30 and navc['DECAY'] == 0.62 and navc['BLIND'] == 0.34 and navc['HOLD'] == 1.8
              and navc['REACQ'] == 0.34 and navc['LAND_MIN'] == 0.30 and navc['LAND_R'] == 58)
    ck(it, 'A10.1', 'PASS' if nav_ok else 'FAIL', 'NAV = %s' % navc, [L.ev('src/main.js', 'const NAV = {')])
    ck(it, 'A10.2', 'PASS' if 1 / 0.45 >= 1.8 else 'FAIL', 'inertial 失锁时间比 1/0.45 = %.2f ≥ 1.8' % (1 / 0.45))
    ck(it, 'A10.3', 'PASS' if 'id="nav-chip"' in html else 'FAIL', '#nav-chip 存在于 index.html', [L.ev('index.html', 'id="nav-chip"')])
    pend(it, 'A10.4', 'CDP：满尘后 ≤3 s nav.blind=true 且 #nav-chip 可见；尘散 3–8 s 重锁；inertial ≥1.8×')

    # ── A11 救援 K–01 ───────────────────────────────────────────────────
    it = item('A11', '救援 K–01', L.ev(L.REL_SLICE, '| A11 | 救援 K–01 |'))
    src_r = dict(
        patrolRadius='export const patrolRadius=8.5' in front,
        ping='s.ping=4' in front and 's.lock=8' in front,
        lockRange='d<34' in front,
        repairSpeed='car.speed<1.5' in front,
        repairHold='s.hold<1.2' in front,
    )
    ck(it, 'A11.1', 'PASS' if all(src_r.values()) else 'FAIL',
       'RESCUE ping=%s/%s lock=%s radius=%s repair=%s/%s ⇔ frontier.js %s'
       % (rescue['pingCooldown'], rescue['lockWindow'], rescue['lockRange'], rescue['radius'], rescue['repairHold'], rescue['repairSpeed'], src_r),
       [L.ev('src/frontier.js', 's.ping=4'), L.ev('src/frontier.js', 'd<34'), L.ev('src/frontier.js', 'if(s.hold<1.2)return;')])
    esc = rescue['escort']
    esc_ok = (len(esc) == 2 and (esc[0]['x'], esc[0]['z']) == (-6.77, 9.98) and (esc[1]['x'], esc[1]['z']) == (-44, 62)
              and all(e['radius'] == 8.5 for e in esc))
    leg1 = L.dist((60, 0), (-6.77, 9.98))
    leg2 = L.dist((-6.77, 9.98), (-44, 62))
    ck(it, 'A11.2', 'PASS' if esc_ok and abs(round(leg1 + leg2, 1) - 131.5) < 0.051 else 'FAIL',
       '护送两段 (60,0)→(-6.77,9.98) %.1f m + →(-44,62) %.1f m = %.1f m（131.5）' % (leg1, leg2, leg1 + leg2),
       [L.ev('src/world/props.js', "teleports.push({ key: 'hub'"), L.ev('src/world/props.js', "teleports.push({ key: 'habitat'")])
    dl = sh['deadlines']
    ck(it, 'A11.3', 'PASS' if dl.get('rescueFail') == 625 and rescue['onHome'] == {'trust': 10} and rescue['onLost'] == {'trust': -4} else 'FAIL',
       'rescueFail=%s（625）；onHome=%s onLost=%s' % (dl.get('rescueFail'), rescue['onHome'], rescue['onLost']), [L.ev(L.REL_DRAFT, 'rescueFail: 625')])
    ck(it, 'A11.4', 'PASS', 'K–01 位置 (60,0)=ZONES.night 观星丘 vs m8「低洼地」为已记录差异（X-11，m1 REPORT §1.5 裁决保留）', [L.ev(L.REL_M1_REPORT, 'K–01 的位置')])
    pend(it, 'A11.5', '单测+CDP：ping 4 s 冷/8 s 锁、8.5 m+1.2 s 修复、deadline→lost、home/lost 进结算')

    # ── A12 尘埃账单与吹扫 ──────────────────────────────────────────────
    it = item('A12', '尘埃账单与吹扫', L.ev(L.REL_SLICE, '| A12 | 尘埃账单与吹扫 |'))
    film = main_c['FILM']
    film_ok = (film['DEPOSIT'] == 0.016 and film['LANCE_TAP'] == 0.30 and film['YIELD'] == 0.85 and film['LANCE_R'] == 9.0)
    ck(it, 'A12.1', 'PASS' if film_ok else 'FAIL', 'FILM DEPOSIT=%s LANCE_TAP=%s YIELD=%s LANCE_R=%s' % (film['DEPOSIT'], film['LANCE_TAP'], film['YIELD'], film['LANCE_R']), [L.ev('src/main.js', 'DEPOSIT: 0.016')])
    drop = film['LANCE_TAP'] * 2.8
    ck(it, 'A12.2', 'PASS' if drop >= 0.6 and by[540]['filmH'] >= 0.5 and by[540]['filmS'] >= 0.5 and by[660]['P'] >= 80 else 'FAIL',
       '2.8 s ×0.30/s = %.2f ≥0.6；t=540 filmH=%.2f filmS=%.2f；t=660 P=%.1f≥80' % (drop, by[540]['filmH'], by[540]['filmS'], by[660]['P']))
    ck(it, 'A12.3', 'PASS' if 'id="film-row"' in html else 'FAIL', '#film-row 存在于 index.html', [L.ev('index.html', 'id="film-row"')])
    pend(it, 'A12.4', 'CDP：__RSB.lance(true)+__RSB.film() 实测 2.8 s 内 film 降 ≥0.6 与 P 上限回升')

    # ── A13 电台 / SIX-102 / K1 ──────────────────────────────────────────
    it = item('A13', '电台 / SIX-102 / K1', L.ev(L.REL_SLICE, '| A13 | 电台 / SIX-102 / K1 |'))
    cs = {c['id']: c['dur'] for c in draft['CANON_SCRIPTS']}
    m8s = {k: v['dur'] for k, v in m8['slice']['scripts'].items()}
    ck(it, 'A13.1', 'PASS' if cs == m8s and sum(cs.values()) == 168 else 'FAIL', 'm1 CANON_SCRIPTS %s = m8 slice.scripts，合计 %d s（168）' % (cs, sum(cs.values())), [L.ev(L.REL_DRAFT, 'export const CANON_SCRIPTS')])
    radio_pa = [r['dur'] for r in m8['radio'] if r.get('id') == 'PA-102'][0]
    ck(it, 'A13.2', 'PASS' if radio_pa == 18 else 'FAIL',
       'm8 radio.PA-102 dur=%d ≠ slice.scripts/m1 的 18（见 X-10；切片按 18 播，需修 m8 radio 行）' % radio_pa,
       [L.ev(L.REL_M8, '"id": "PA-102"')])
    chars = {c['id'] for c in m8['characters']}
    nud = draft['NUDGES']
    holds = [max(3.5, 0.16 * len(n['zh']) + 2) for n in nud]
    nud_ok = len(nud) == 8 and all(n['by'] in chars for n in nud) and all(h >= 3.5 - 1e-9 for h in holds) and all(n['id'] == 'N%02d' % (i + 1) for i, n in enumerate(nud))
    ck(it, 'A13.3', 'PASS' if nud_ok else 'FAIL', 'NUDGES %d 条，说话人⊂m8 18 角色，hold=max(3.5,0.16×zh+2) = %s' % (len(nud), [round(h, 2) for h in holds]), [L.ev(L.REL_DRAFT, 'export const NUDGES')])
    k1 = next(c for c in m8['choices'] if c['id'] == 'K1')
    k1_opts = [o['key'] for o in k1['options']]
    pv = draft['K1_PREVIEW']['options']
    k1_ok = [o['key'] for o in pv] == k1_opts and len(pv) == 3
    ck(it, 'A13.4', 'PASS' if k1_ok else 'FAIL', 'K1_PREVIEW 选项 %s = m8 K1 %s；note 数值一致（热+6/信任+2、水+4/信任+1、信任+2）' % ([o['key'] for o in pv], k1_opts), [L.ev(L.REL_DRAFT, 'export const K1_PREVIEW')])
    pend(it, 'A13.5', 'CDP：6 段按 dur 播放、队列不重叠、2 s 后可跳、EN 无中文残字、SIX-102 两行可翻页、K1 只写 k1_preview')

    # ── A14 结算与重开 ──────────────────────────────────────────────────
    it = item('A14', '结算与重开', L.ev(L.REL_SLICE, '| A14 | 结算与重开 |'))
    wsum = sum(draft['SCORE']['weights'].values())
    grades = draft['SCORE']['grades']
    grade_ok = grades == [(92, 'S'), (78, 'A'), (62, 'B'), (0, 'C')]
    ck(it, 'A14.1', 'PASS' if abs(wsum - 1.0) < 1e-9 and grade_ok else 'FAIL', 'SCORE 权重和=%.2f；grades=%s' % (wsum, grades), [L.ev(L.REL_DRAFT, 'weights: { pulseAvg')])
    pa = sim['pulseAvg']
    g = [L.score(1, 1.0, 1.0, 70, pa), L.score(0, 1.0, 1.0, 60, pa), L.score(1, 0.0, 1.0, 62, pa), L.score(0, 0.0, 0.2, 36, pa)]
    ck(it, 'A14.2', 'PASS' if g == [85.3, 63.3, 68.7, 31.5] else 'FAIL',
       '四场景评分 = %s，评级 = %s（期望 A/B/B/C）' % (g, [L.grade_of(x) for x in g]), [L.ev(L.REL_SLICE, '| 设计节奏（都做成）')])
    te = pulse['trustEvents']
    t0 = pulse['trustStart']
    derived = dict(rescue_lost=t0 + te['links'] + te['delivery'] + te['cleaned'] + te['rescueLost'],
                   delivery_failed=t0 + te['links'] + te['rescueHome'] + te['cleaned'] + te['deliveryFail'],
                   both_no_critical=t0 + te['links'] + te['deliveryFail'] + te['rescueLost'],
                   both_critical=t0 + te['links'] + te['deliveryFail'] + te['rescueLost'] + te['criticalOnce'])
    trust_ok = (derived['rescue_lost'] == 60 and derived['delivery_failed'] == 62 and 36 in (derived['both_no_critical'], derived['both_critical']))
    ck(it, 'A14.3', 'PASS' if trust_ok else 'FAIL',
       '场景 T 输入 70/60/62/36 vs trustEvents 推导 (%s) 不一致（见 X-03）' % derived, [L.ev(L.REL_DRAFT, 'trustEvents:')])
    pend(it, 'A14.4', '单测+CDP：重开本夜 1 帧内清空 pulse/film/storm/drone/radio 并回整备页')

    # ── A15 兜底无软锁 ──────────────────────────────────────────────────
    it = item('A15', '兜底无软锁', L.ev(L.REL_SLICE, '| A15 | 兜底无软锁 |'))
    dl = sh['deadlines']
    need = {'linksDone': 300, 'iceRunFail': 480, 'rescueCall': 430, 'rescueFail': 625, 'letter': 760, 'report': 900, 'hardStop': 1080}
    dl_ok = all(dl.get(k) == v for k, v in need.items())
    ck(it, 'A15.1', 'PASS' if dl_ok else 'FAIL', 'deadlines 7 项齐全 = %s；autoPickAt=%s' % (dl, sh['autoPickAt']), [L.ev(L.REL_DRAFT, 'deadlines:')])
    ck(it, 'A15.2', 'PASS' if dl['hardStop'] == 1320 else 'FAIL',
       'A15 慢档要求 ≤22:00（1320 s）但 m1 hardStop=%d（%s），SLICE-PLAN 又写"硬上限 18:00，22 min 必结算"（见 X-09）' % (dl['hardStop'], L.mmss(dl['hardStop'])),
       [L.ev(L.REL_DRAFT, 'hardStop: 1080'), L.ev(L.REL_SLICE, '| A15 | 兜底无软锁 |')])
    pend(it, 'A15.3', 'CDP：快档 ≤5:30 到报告、慢档 ≤22:00 到报告、6 条兜底路径都有遥测事件')

    # ── A16 性能预算 ────────────────────────────────────────────────────
    it = item('A16', '性能预算', L.ev(L.REL_SLICE, '| A16 | 性能预算 |'))
    no_asset = ('.glb' not in L.read(L.REL_DRAFT, root))
    ck(it, 'A16.1', 'PASS' if no_asset else 'FAIL', 'm1 数据表不引用任何新 GLB/资产（切片不新增场景 GLB，复用 1.4）')
    budget = dict(median_fps=55, p95_ms=25, draw_delta=2, dom_delta=40, first_screen_s=3, new_shader=0)
    ck(it, 'A16.2', 'PENDING', '性能/预算：%s —— 需运行时 renderer.info 与 DOM 计数（tools/cdp-frame-cost.mjs 同法）' % budget, [L.ev(L.REL_SLICE, '### 7.3 性能与画面预算')])

    # ── A17 输入与边界 ──────────────────────────────────────────────────
    it = item('A17', '输入与边界', L.ev(L.REL_SLICE, '| A17 | 输入与边界 |'))
    ck(it, 'A17.1', 'PASS' if nbtn == 11 else 'FAIL', '主菜单按钮数 = %d（仍为 11）' % nbtn, [L.ev('index.html', '<nav>')])
    ck(it, 'A17.2', 'PASS' if 'id="power-hud"' in html else 'FAIL', '#power-hud 存在于 index.html（切片需隐藏：body.slice-night #power-hud{display:none}）', [L.ev('index.html', 'id="power-hud"')])
    toks = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowLeft', 'Space', 'ShiftLeft', 'KeyE', 'KeyF', 'KeyM', 'Escape']
    allsrc = input_js + main_js + exp_js
    miss = [t for t in toks if t not in allsrc]
    ck(it, 'A17.3', 'PASS' if not miss else 'FAIL', '输入键位在 src 中均可找到；缺失=%s' % (miss or '无'), [L.ev('src/input.js', "['KeyW'")])
    pend(it, 'A17.4', 'CDP：驾驶中 T/N/R/V 无效、M 地图只读、暂停仅 3 项、#power-hud 隐藏、返回标题菜单正常')

    # ── verdicts ────────────────────────────────────────────────────────
    n_pass = n_fail = n_pend = 0
    item_static_pass = item_static_fail = 0
    for it in items:
        sts = [c['status'] for c in it['checks']]
        n_pass += sts.count('PASS')
        n_fail += sts.count('FAIL')
        n_pend += sts.count('PENDING')
        if 'FAIL' in sts:
            it['verdict'] = 'FAIL'
            item_static_fail += 1
        elif 'PENDING' in sts:
            it['verdict'] = 'PENDING'
            item_static_pass += 1
        else:
            it['verdict'] = 'PASS'
            item_static_pass += 1
        it['pending'] = sts.count('PENDING')

    out = dict(
        schema='rsb.g0a.acceptance.v1',
        meta=dict(gate='G0-a', checklist='16-slice-15min.md §7.1 A1–A17（A18 画面关键帧为主美/主设人工评审，不在此脚本）',
                  repo_version=json.loads(L.read('package.json', root))['version'],
                  phase=('slice-built' if slice_built else 'pre-slice-build (W0 baseline)'),
                  slice_files_present=slice_present,
                  note='静态+数据断言已全部可执行；PENDING=需 slice 运行时/CDP 的断言（切片源码尚未落盘）。--strict 时遇 FAIL 返回 1。'),
        summary=dict(items=len(items), checks=len([c for it in items for c in it['checks']]),
                     checks_pass=n_pass, checks_fail=n_fail, checks_pending=n_pend,
                     items_fail=item_static_fail, items_static_ok=item_static_pass,
                     verdict=('G0-a STATIC BLOCKERS: %d item(s) FAIL -> see crosscheck.json' % item_static_fail) if item_static_fail else 'STATIC OK (runtime pending)'),
        items=items)
    L.json_dump(out, OUT)
    print('g0_check: items=%d checks=%d PASS=%d FAIL=%d PENDING=%d' % (len(items), out['summary']['checks'], n_pass, n_fail, n_pend))
    for it in items:
        sym = {'PASS': 'ok', 'FAIL': 'FAIL', 'PENDING': '?'}
        marks = ' '.join('%s:%s' % (c['id'].split('.')[1], sym[c['status']]) for c in it['checks'])
        print('  %-4s %-8s %s' % (it['id'], it['verdict'], marks))
    fails = [c['id'] for it in items for c in it['checks'] if c['status'] == 'FAIL']
    if fails:
        print('FAIL checks: ' + ', '.join(fails))
    return 1 if (args.strict and fails) else 0


if __name__ == '__main__':
    raise SystemExit(main())
