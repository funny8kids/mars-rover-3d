#!/usr/bin/env python3
"""m1 ↔ m2 reconciliation register (B2 deliverable).

Every item records: observed conflict / drift, exact evidence (file:line), and the
unified ruling used by the golden model + schema. Items flagged 'coordinator' need a
one-line doc fix or an explicit sign-off before the G0-a freeze (m1 D8).
"""
from __future__ import annotations

from typing import Any


def reconciliation_items() -> list[dict[str, Any]]:
    return [
        dict(
            id='R01', topic='切片存档 key 命名', status='resolved-by-A8', severity='high',
            evidence=[
                'docs/GDD-refs/m1/draft-firstNightData.js:24 saveKey=rsb.slice.night01.v1',
                'docs/GDD/16-slice-15min.md:589 §3.7.3 存档 schema(rsb.slice.night01.v1)',
                'docs/GDD/16-slice-15min.md:606 §3.7.4 遥测 schema(rsb.slice.night01.log)',
                'docs/GDD/README.md:72 A8: G0-a 只写 1 个新 key rsb.slice.v1',
                'docs/GDD/BACKLOG.md:56 CP-02: 切片改存 rsb.slice.v1（README A8）',
                'docs/GDD/SLICE-PLAN.md:11 rsb.slice.v1 vs :35,:111 rsb.slice.night01.v1',
            ],
            observed='同一份切片存档在文档中出现 3 个 key 名；m1 用 night01 后缀，README A8/BACKLOG CP-02 裁决为单 key rsb.slice.v1。',
            ruling=('canonical = rsb.slice.v1（README A8 优先级最高）。legacy rsb.slice.night01.v1 只读迁移，'
                    '写回后删除旧 key；遥测默认只走内存 __RSB.slice()，如需落盘折叠为 rsb.slice.v1.last'
                    '（仍只写 1 个 key）；独立 rsb.slice.log.v1 仅 dev 构建/旧别名 rsb.slice.night01.log。'),
            deliverable='outputs/rsb.slice.v1.schema.json + model/slice_schema.py (load_save/migrate_legacy)',
        ),
        dict(
            id='R02', topic='信任初值/上限/变化律（slice vs campaign）', status='resolved-two-modes', severity='high',
            evidence=[
                'docs/GDD/16-slice-15min.md:322 trust 40–100 base 40；+6/+8/+10/+6；失败−4',
                'docs/GDD-refs/m1/draft-firstNightData.js:122-125 trustStart 40, trustEvents',
                'docs/GDD/03-city-pulse.md:182-205 §3.6 trust 初 50，连续 δ 速率，calm 封顶 60',
                'docs/GDD-refs/m2/citypulse_ref.py:20 trust0=50.0, trustCalmCap=60.0',
            ],
            observed='m1 切片信任 40 起、纯事件账本（全成 70）；m2 战役信任 50 起、连续惩罚/回归速率、calm +0.005/s 只在 <60 时生效。',
            ruling=('两种模式并存、不混用：G0-a slice 模式用 m1 事件账本 40→70，关闭 m2 连续 δ（m1 §3.1.1 明确不做长期演化/故障链）；'
                    '1.0 campaign 模式用 m2（初 50 + 连续 δ + calmCap 60）。m2 的 60 只是 calm 回归上限，不是硬上限（一次性事件可到 70/100）。'
                    '实现：SlicePulse vs CityPulse；切片 HUD 不得用 m2 的 trust=50 初值。'),
            deliverable='model/pulse_model.py: SlicePulse.award()/trust_applied；CityPulse.trust',
        ),
        dict(
            id='R03', topic='电/P 量表语义（0..100 水位 vs bank/bankCap + shedLevel）', status='resolved-two-layers', severity='high',
            evidence=[
                'docs/GDD/16-slice-15min.md:287-332 §3.1.3 P cap=100*(1−0.85*habFilm), +1.8/−2.0/−0.13 /s',
                'docs/GDD/03-city-pulse.md:102-150 §3.2 bank 0..420 pu·s, G/D, merit-order shed',
                'docs/GDD/03-city-pulse.md:460-467 §5.3 power gauge v=bank/bankCap, st←shedLevel（特判）',
                'src/main.js:1023-1025 film yield 与 SUN 公式；src/main.js:1167,1175 FILM.DEPOSIT/YIELD',
            ],
            observed='两章都叫 power/P，但 m1 的 P 是 0..100 的“可用电力水位”（上限被生活舱积尘压低），m2 的 power 条是 bank/bankCap、状态取 shedLevel。',
            ruling=('不合并公式：G0-a 切片沿用 m1 P（m10 通用阈值 0.60/0.35/0.15 上色，初值 0.34 显示 warn 是设计意图）；'
                    '1.0 战役沿用 m2 power gauge（v=bank/bankCap, st←shedLevel 特判，避免黎明 33.9% 误报红）。'
                    '仅在展示层可做 P_slice ≈ 100·bank01 的近似，不得把两套动力学互换。'),
            deliverable='model/pulse_model.py: SlicePulse.P vs CityPulse.power_st()/view()',
        ),
        dict(
            id='R04', topic='两个“评分”通道同名冲突', status='resolved-rename', severity='medium',
            evidence=[
                'docs/GDD/16-slice-15min.md:563-583 §3.7.1 结算分：0.30 pulseAvg +0.20 R +0.15 C +0.15 D +0.20 T，S/A/B/C',
                'docs/GDD/03-city-pulse.md:303-312 §3.11 Sol 班次分：0.30 bank01 +0.20 water +0.20 oxy +0.20 heat +0.10 trust，卓越/稳定/吃紧/告急',
                'docs/GDD/03-city-pulse.md:400-411 §4.5 分支表用 §3.11 的班次分（51/48…72）',
                'docs/GDD-refs/m2/citypulse_ref.py:180-182 _solscore()',
            ],
            observed='两章都叫 score，但权重、对象与评级字母完全不同；§4.5 的 51→72 与 m1 的 85.3 不是同一个指标。',
            ruling=('统一命名：sliceReportScore（m1 §3.7.1，每趟一次，在 letter 打开瞬间快照）与 solShiftScore（m2 §3.11，每个叙事 Sol 边界一张班次卡）。'
                    '两者都保留、不得混算；G0-a 报告页用 sliceReportScore；m2 §4.5 分支验收只断言 solShiftScore。'),
            deliverable='model/pulse_model.py: slice_score()/slice_grade() vs CityPulse.sol_report()/m2_solscore()',
        ),
        dict(
            id='R05', topic='m1 失败 −4 惩罚 vs §3.7.1 校准表 trust 列', status='coordinator', severity='high',
            evidence=[
                'docs/GDD/16-slice-15min.md:322 失败（并网迟到、冰芯失败、救援失联）各 −4',
                'docs/GDD/16-slice-15min.md:578-583 校准表 trust 列 = 70/60/62/36',
                'docs/GDD/16-slice-15min.md:565-576 score 公式 T=trust/100',
                'docs/GDD-refs/m1/verify_slice.py:131-141 trust_full=40+6+8+10+6; score(R,C,D,trust) 以上表值调用',
                'docs/GDD-refs/m1/verify_slice.py:62-68 state_of 无滞回（另见 R06）',
            ],
            observed=('事件账本按 §3.1.3 扣 −4 得：救援失联 40+6+8−4+6=56（≠60）；冰芯失败 40+6−4+10+6=58（≠62）；'
                      '双失败不吹扫 40+6−4−4=38（≠36，且 36 无法由账本推出）。校准表四行只用 (R,C,D,trust) 直接算 score。'),
            ruling=('G0-a 验收以发布值 85.3/63.3/68.7/31.5 为准（任务硬指标 + m1 A14 + SLICE-PLAN:94）；'
                    '把 §3.7.1 表的 trust 列定义为“评分校准夹具参数”（非账本求和）。运行时账本（含 −4）另算：'
                    '纯账本算术 = 62.5/67.9/31.9；带真实动力学 = 62.5/67.1/29.7（见 golden.runtimeScenarios）。'
                    '请协调者在 G0 冻结前二选一：(a) 切片失败分支不把 −4 计入 trust（保持 4 个黄金分，推荐）；'
                    '(b) 保留 −4 并把 §3.7.1 表改账本一致值后重订基线。本模型两种都导出，验收只锁定发布值。'),
            deliverable='outputs/slice-pulse-golden.json: m1.scoreFixtures / scoreLedgerArithmetic / runtimeScenarios',
        ),
        dict(
            id='R06', topic='m1 黄金表 state 列（raw）与 §3.1.3 滞回规则（hold）', status='resolved-dual-column', severity='medium',
            evidence=[
                'docs/GDD/16-slice-15min.md:287-332 §3.1.3 恶化立即、好转需 hold（STEADY/THRIVING 3 s，STRAINED 2 s）',
                'docs/GDD-refs/m1/verify_slice.py:62-68 state_of() 即时阈值；:121 直接写入 rows',
                'docs/GDD/16-slice-15min.md:346-363 黄金表 state 列（由 verify_slice.py 生成）',
            ],
            observed=('对同一轨迹，raw 即时状态与滞回状态在 4 个上行窗口不同（各 11 个 0.25 s 采样 = 2.75 s）：'
                      '189.25–191.75 STRAINED→STEADY；375.0–377.5 STRAINED→THRIVING；567.5–570.0 STRAINED→STEADY；575.75–578.25 STEADY→THRIVING。'
                      '30 s 采样网格上只有 t=570 一格不同：stateRaw=STEADY, stateHyst=STRAINED。'),
            ruling=('数值验收（P/W/O/H/pulse ≤1.0）与 state 列按 m1 发布表（raw）对；运行时 HUD/遥测状态用滞回（下行立即，上行 hold）。'
                    'golden JSON 每行同时给 stateRaw 与 stateHyst，任何差异可逐行审计。'),
            deliverable='outputs/slice-pulse-golden.json: m1.goldenRun.rows[*].stateRaw/stateHyst + hysteresisWindows',
        ),
        dict(
            id='R07', topic='“6:30 冰芯送达”标签 vs 事件实际时刻 6:15', status='doc-label', severity='low',
            evidence=[
                'docs/GDD/16-slice-15min.md:346-363 表中 6:30 行写“冰芯送达 +30 水”',
                'docs/GDD-refs/m1/verify_slice.py:105 实际在 T=375 s（6:15）加 30 水',
                'docs/GDD/16-slice-15min.md:124-153 B4 6:15 送达；§3.3.3 T_arm=375=6:15',
            ],
            observed='事件在 375.0 s 施加；权威 30 s 采样行 390 s（6:30）显示跳变后的 W=63.0。',
            ruling='以事件时刻 375 s（6:15）为准；6:30 行只是采样格点，不改数值。',
            deliverable='model/pulse_model.py DEFAULT_SLICE_SCENARIO.delivery_at=375.0',
        ),
        dict(
            id='R08', topic='SLICE-PLAN §3 黄金轨迹摘要串行/串值', status='coordinator-docfix', severity='medium',
            evidence=[
                'docs/GDD/SLICE-PLAN.md:94 “t=60 pulse 49.4 STRAINED → t=210 68.7 STEADY → t=390 84.1 THRIVING（水 63）→ t=600 56.3 STRAINED（film 0.82）→ t=690 86.7 THRIVING”',
                'docs/GDD-refs/m1/verify_output.txt: t=60 52.0 STRAINED; t=90 49.4; t=540 63.7 STRAINED; t=600 86.7 THRIVING; 窗口止于 670',
            ],
            observed=('SLICE-PLAN 摘要把时刻错位：49.4 实际在 t=90；t=600 实际是 86.7 THRIVING；56.3 在 2441 个采样中从未出现；'
                      '690 超出 [60,670] 窗口（86.7 对应 t=600.25）。'),
            ruling='以 m1 verify_output.txt 与本 golden JSON 为准；建议协调者把 SLICE-PLAN:94 一行改为 “t=60 52.0 → t=90 49.4 → t=210 68.7 → t=390 84.1 → t=540 63.7 → t=600 86.7”。',
            deliverable='outputs/slice-pulse-golden.json: m1.goldenRun.rows（可复算唯一真相）',
        ),
        dict(
            id='R09', topic='状态机对象：m1 复合四态 vs m2 档位回差 + 城区五态', status='resolved-layers', severity='medium',
            evidence=[
                'docs/GDD/16-slice-15min.md:334-345 §3.1.4 四态（CRITICAL/STRAINED/STEADY/THRIVING），复合 pulse/min 阈值',
                'docs/GDD/03-city-pulse.md:228-245 §3.8 band(v,prev,lo,hi,h=4) 水25/50 氧15/30 热25/50 信任40/60',
                'docs/GDD/03-city-pulse.md:247-281 §3.9 城区 DARK/STABLE/STRAINED/CRITICAL/FAILED（pf 0.90/0.50）',
            ],
            observed='两套状态机不同对象：m1 是 5 量表徽章；m2 是单量表档位（4 点回差）+ 7 城区派生状态。',
            ruling=('G0-a 只实现 m1 复合四态 + 滞回；m2 的 band/城区态放进 CityPulse（1.0 用），切片 HUD 不显示城区态。'
                    '两者都在本模型有单元测试，不互相替换。'),
            deliverable='model/pulse_model.py: SlicePulse._update_state(); CityPulse.bands/dState/cp_band()',
        ),
        dict(
            id='R10', topic='时间基准：切片冻结夜（k=1）vs 战役 300/1200 s 缩放', status='resolved-layers', severity='medium',
            evidence=[
                'docs/GDD-refs/m1/draft-firstNightData.js:26,28 T_DRIVE=60, dayT=0.905 (21:43, env.dayHold=true)',
                'docs/GDD/03-city-pulse.md:327-339 §3.13 k=300/dayLength, BANK_CAP=420/k',
                'docs/GDD/README.md:73 A6 切片默认 300 s，战役 canon 1200 s',
                'src/world/environment.js:28-29 dayT 0.313 / dayLength 300；src/world/environment.js:106-107 dayF/nightF',
            ],
            observed='切片 15 分钟冻结在 21:43（无昼夜推进，k=1）；m2 默认 300 s 周期、战役 1200 s 以 k=0.25 缩放全部 /s 流量并把 BANK_CAP 乘 4；风暴相位/film/并网用真实秒不缩放。',
            ruling=('G0-a slice 用 k=1、无昼夜因子；战役按 m2 §3.13（本模型已复跑 1200 s：A bank 33.9/39.7，G W 61.3/65.4 Tr 48.4，'
                    '黄昏 66/65/64 → 0/L1 11.4%/L2 29.1%，分支 51→48 / 64→72 W 96.4）。风暴与吹扫真实秒不缩放。'),
            deliverable='outputs/slice-pulse-golden.json: m2.dayLength1200；reference_render.py 1200 分支行',
        ),
        dict(
            id='R11', topic='信任 calm 封顶 60 与切片 70 的关系', status='clarified', severity='low',
            evidence=[
                'docs/GDD/03-city-pulse.md:182-205 §3.6 δ_calm 仅当 trust<60 才 +0.005',
                'docs/GDD-refs/m2/citypulse_ref.py:111 同式',
                'docs/GDD/16-slice-15min.md:322 全成 = 70',
            ],
            observed='60 是 calm 回归项的门限，不是硬上限。',
            ruling='campaign 中一次性事件可把 trust 推过 60 到 100；slice 账本 40→70 不与 60 冲突；存档 schema trust ∈[40,100]。',
            deliverable='model/pulse_model.py: CityPulse.step() dT 分支；slice_schema.py best.trust 40..100',
        ),
        dict(
            id='R12', topic='m2 场景 C 的 storm_wave（测试波形）≠ 切片风暴 coverage', status='clarified', severity='low',
            evidence=[
                'docs/GDD-refs/m2/citypulse_ref.py:129-148 storm_wave(t0) 0.2→1.0→0.22 折线',
                'docs/GDD/16-slice-15min.md:457-476 §3.3.3 + verify_slice.py:77-90 coverage() 前沿/尾缘 ramp',
                'docs/GDD/03-city-pulse.md:346-360 §4.1 C“t=60 起一场风暴”',
            ],
            observed='m2 场景 C 用合成 stormF 波形，只测遮光（stormShade）对发电的扣减；切片 film 沉积由 m1 coverage 解析式驱动。',
            ruling='storm_wave 仅作 m2 回归测试驱动；游戏内 film 用 coverage/StormField.local；两者不得互换。',
            deliverable='model/pulse_model.py: storm_wave() vs m1_coverage()，分别被 A–I 与 golden run 调用',
        ),
        dict(
            id='R13', topic='两套起点夹具（m1 切片 vs m2 §4.5 黎明分支）', status='clarified', severity='low',
            evidence=[
                'docs/GDD-refs/m1/draft-firstNightData.js:115 start{P34,W42,O86,H62} trust 40',
                'docs/GDD/03-city-pulse.md:400-411 §4.5 bank 0,W58,O94,H66,trust55.8,film.65',
                'docs/GDD/03-city-pulse.md:622-632 §8.1 同 §4.5 fixture',
            ],
            observed='两个 fixture 描述不同时刻（切片 21:43 起始 vs 风暴后次日黎明班次）；数值不同是预期。',
            ruling='各自服务各自回归；m1 golden run 用 m1 fixture，m2 §4.5 分支用 m2 fixture；不互相校准。',
            deliverable='outputs/slice-pulse-golden.json: m1.goldenRun vs m2.extraTables.sliceBranches300',
        ),
        dict(
            id='R14', topic='m2 §8.1 写 rsb.sol.v2.pulse vs README A8 切片不写 rsb.sol.v2', status='resolved-A8', severity='medium',
            evidence=[
                'docs/GDD/03-city-pulse.md:622-632 §8.1 fixture 操作 rsb.sol.v2',
                'docs/GDD/03-city-pulse.md:520-549 §6.2 pulse 对象 schema（1.0）',
                'docs/GDD/README.md:72 A8 切片不写 rsb.sol.v2，只写 rsb.slice.v1',
            ],
            observed='m2 的 P0-4/§8.1 让 slice fixture 写 rsb.sol.v2.pulse；A8 禁止改 rsb.sol.v2 结构。',
            ruling='A8 优先：G0-a 不写 rsb.sol.v2；m2 的 pulse 对象保留为 1.0 WP-03 设计（CityPulse.to_pulse_save() 仅作参考输出，不落盘）。',
            deliverable='model/pulse_model.py: CityPulse.to_pulse_save()（标注 1.0-only）；slice_schema.py SAVE_KEY=rsb.slice.v1',
        ),
        dict(
            id='R15', topic='m2 §3.2 公式 max(stormF, sunShade) vs citypulse_ref.py 只用 stormF', status='coordinator', severity='low',
            evidence=[
                'docs/GDD/03-city-pulse.md:102-121 §3.2 A sun_i=max(0,dayF)·(1−0.80·max(stormF,sunShade))·(1−0.85·film_i)',
                'docs/GDD-refs/m2/citypulse_ref.py:59 sun = max(0,dayF)*(1-CP[\'stormShade\']*stormF)*...',
                'src/world/environment.js:83-87 st.sunShade; src/main.js:1016 air = 1 - max(st.stormF, st.sunShade)*0.8',
            ],
            observed='参考实现没有 sunShade 输入，只用 stormF；GDD 公式写 max(stormF, sunShade)。',
            ruling=('黄金数值以 citypulse_ref.py（stormF only）为准，保证 A–I ±0.05 复现；1.0 接入 env.state 时把 shade=max(stormF,sunShade) 作为输入即可'
                    '（夜间 dayF=0 分母项为 0，无非线性分歧；仅白昼风暴场景 C 略有差）。建议 m2 在 GDD 注明参考实现简化。'),
            deliverable='model/pulse_model.py: CityPulse.step() 与 ref 逐式一致；注释标注 sunShade 接缝',
        ),
        dict(
            id='R16', topic='参考文档行号相对当前 HEAD 漂移 ≤ 8 行', status='evidence-note', severity='low',
            evidence=[
                'm2 引 environment.js:102-108 → 当前 src/world/environment.js:106-107',
                'm2 引 main.js:1018-1024 → 当前 src/main.js:1023-1025',
                'm1 引 props.js:1431/1965/2202/2233 → 当前 src/world/props.js:1432/1966/2203/2235',
                'm1 引 main.js:1160-1180 FILM → 当前 src/main.js:1160-1185（常量在 1167/1170-1175）',
            ],
            observed='行号是 1.4.0 commit fe0115e 的口径；当前候选版有少量行漂移，但常量值逐项一致（已核对）。',
            ruling='引用时用“功能名 + 当前实测行号”；数值/公式以源码为准（见 REPORT §5 证据表）。',
            deliverable='REPORT.md §5 file:line 证据表（当前 HEAD 实测）',
        ),
        dict(
            id='R17', topic='m1 `verify_slice.py` 与 §3.1.3 的 pump/cap 边界一致性', status='verified', severity='low',
            evidence=[
                'docs/GDD/16-slice-15min.md:297-313 P cap/pump/oxygen/heat 公式',
                'docs/GDD-refs/m1/verify_slice.py:107-117 同式（含 p>=30 pump、p>=25 oxygen、p>=30 heat）',
                'model/pulse_model.py SlicePulse.step()（独立实现同式，逐行复核）',
            ],
            observed='公式完全一致；唯一实现差异是 verify_slice 用即时 state_of、模型额外记录滞回态（R06）。',
            ruling='SlicePulse 作为可执行参考实现，逐项与 verify_slice.py 对账（render 输出逐字节一致）。',
            deliverable='outputs/m1_reference_reproduction.txt == docs/GDD-refs/m1/verify_output.txt',
        ),
        dict(
            id='R18', topic='工具契约形状：m1 pulse.snapshot() vs m2 CityPulse.view()', status='resolved-adapter', severity='medium',
            evidence=[
                'docs/GDD/16-slice-15min.md:261-269 §3.1.1 snapshot 输出 {power,water,oxygen,heat,trust}(0..1)+delta10+causeKey+zoneStates',
                'docs/GDD/03-city-pulse.md:417-445 §5.1 PulseView: gauges{id:{v,d,st,cause,src}}+zones+worst+sig+at',
                'docs/GDD/03-city-pulse.md:447-458 §5.2 cause 键表（shed_L1..3/film_high/industry_cut/water_low/oxy_low/heat_low/leak/water_inflow/calm）',
            ],
            observed=('m1 快照是扁平 5 个 0..1 + 标量 causeKey + zoneStates；m2 PulseView 是嵌套 gauges（每项带 v/d/st/cause/src）+ zones + worst/sig/at；'
                      'm1 另有切片专属 causeKey=dark_link（m2 键表无）。'),
            ruling=('G0-a 内部用 m1 snapshot 形状；m10 接线时由适配器映射为 PulseView。本模型 SlicePulse.snapshot() 同时给扁平字段（power/water/oxygen/heat/trust）'
                    '与嵌套 gauges/zones/zoneStates 两套键；切片专属 causeKey=dark_link 在 1.0 映射为 calm 或新增 i18n 键。'),
            deliverable='model/pulse_model.py: SlicePulse.snapshot()（扁平+嵌套）；CityPulse.view()（PulseView）',
        ),
        dict(
            id='R19', topic='HUD 趋势窗口：m1 2 s 符号 vs m2 10 s Δv', status='resolved-two-fields', severity='low',
            evidence=[
                'docs/GDD/16-slice-15min.md:365-372 §3.1.6 趋势 = 最近 2 s 的符号（±0.5 内显示 ·）',
                'docs/GDD/03-city-pulse.md:417-445 §5.1 gauges.*.d = 过去 10 s 的 Δv（40 个 0.25 s 采样，死区 ±0.02/10 s）',
            ],
            observed='两章对“趋势”定义不同窗口：m1 HUD 箭头看 2 s 符号、死区 ±0.5（百分点）；m2 PulseView 的 d 是 10 s 差、死区 ±0.02（归一化）。',
            ruling=('分成两个字段/用途：d = 10 s Δv（m2/m10 契约，本模型 delta10() 提供 40 采样窗口）；G0-a 的 HUD 趋势箭头用 2 s 差 + ±0.5pp 死区'
                    '（本模型 delta2s() 提供 8 采样窗口）。不要用 2 s 符号覆盖 d。'),
            deliverable='model/pulse_model.py: SlicePulse.delta10()/delta2s()；CityPulse.delta10()',
        ),
    ]


# Current-HEAD line audit for the constants quoted by m1/m2 (verified by grep during this run)
REPO_LINE_AUDIT = [
    dict(const='dayT=0.313 / dayLength=300', doc='environment.js:28-29', repo='src/world/environment.js:28-29'),
    dict(const='dayF/nightF smoothstep', doc='environment.js:102-108', repo='src/world/environment.js:106-107'),
    dict(const='LINK_RADIUS 11 / LINK_TIME 3.4 / LINK_DRAIN 0.012', doc='main.js:112', repo='src/main.js:112'),
    dict(const='sun/film solar yield', doc='main.js:1018-1024', repo='src/main.js:1016,1023-1025'),
    dict(const='FILM.DEPOSIT 0.016 / LANCE_TAP 0.30 / YIELD 0.85', doc='main.js:1160-1180', repo='src/main.js:1160,1167,1170-1175'),
    dict(const='film deposit per frame', doc='main.js:1371-1379', repo='src/main.js:1373'),
    dict(const='lance tap', doc='main.js:1394-1421', repo='src/main.js:1398'),
    dict(const='NAV LOSS/DECAY/BLIND', doc='main.js:1434-1478', repo='src/main.js:1434,1452,1462,1470'),
    dict(const='Storm HOLD/LEAD_SPEED/TAIL_SPEED/SPAWN/SLAB_TAIL/BAND', doc='storm.js:23-28', repo='src/world/storm.js:23-28'),
    dict(const='Storm arm() hold=max(4, lead-HOLD.watch)', doc='storm.js:95-104', repo='src/world/storm.js:95,102'),
    dict(const='random heading start', doc='storm.js:219-224', repo='src/world/storm.js:220'),
    dict(const='deliveries hold 1.4 / radius 11 / impact>3', doc='deliveries.js:33-40', repo='src/deliveries.js:33-40'),
    dict(const='perks.motor boost 1/4.5 vs 1/3', doc='expedition.js:39', repo='src/expedition.js:39'),
    dict(const='upgrades motor/comms', doc='expedition.js:9,11', repo='src/expedition.js:9,11'),
    dict(const='save read/write rsb.sol.v2', doc='expedition.js:15-21', repo='src/expedition.js:14-21'),
    dict(const='ZONES 7 teleport districts', doc='config.js:54-71', repo='src/config.js:54-71'),
    dict(const='pad coords teleports', doc='props.js:1431,1965,2202,2233', repo='src/world/props.js:1432,1966,2203,2235'),
    dict(const='gridRigs push', doc='props.js:3032', repo='src/world/props.js:3032'),
]
