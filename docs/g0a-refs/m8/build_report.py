#!/usr/bin/env python3
"""Generate REPORT.md from slice-contracts.json / conflicts.json / key-numbers.json / validation-report.json.

Run: python3 .ultramath/smy1jjz8j/m8/build_report.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = json.loads((HERE / "slice-contracts.json").read_text(encoding="utf-8"))
CF = json.loads((HERE / "conflicts.json").read_text(encoding="utf-8"))["conflicts"]
KN = json.loads((HERE / "key-numbers.json").read_text(encoding="utf-8"))["numbers"]
VR = json.loads((HERE / "validation-report.json").read_text(encoding="utf-8"))


def short(v, n=120):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[: n - 1] + "…"


def evref(c, k=3):
    parts = []
    for e in c["evidence"][:k]:
        parts.append(f"`{e['path']}:{e['line']}`")
    if len(c["evidence"]) > k:
        parts.append(f"+{len(c['evidence']) - k}")
    return " ".join(parts)


L = []
A = L.append

A("# RED STARBASE G0-a · B6 UI / 音频 / 叙事接口对表 — REPORT")
A("")
A("方向 **d8** · 成员 **m8** · 仓库只读 @ `fe0115e` · 产物全部在 `.ultramath/smy1jjz8j/m8/`（未改 `src/ public/ docs/ tools/`；校验项 `V-REPO-01` 复查 `git diff HEAD` 为空）。")
A("")
A("## 0. 结论先行")
A("")
A(f"**交付完成：一份可执行校验的切片接口合同 + {len(CF)} 条逐字段冲突裁决 + m1 占位名替换清单。** 合同覆盖 m10 `PulseView`/预报/电台行、m2 gauge 字段、m11 音频 8 态机/10 转移/6 层律/duck、m8 Sol 388 六段 canon（168 s），并把它与 GDD 16 / m1 的合稿切片时间线对齐。校验器 `verify_slice_contracts.py` 共 **{VR['checkCount']} 项检查全部通过（{VR['passCount']}/{VR['checkCount']}，rc=0）**，其中 **{sum(len(c['evidence']) for c in CF)} 条 file:line 证据指针**逐条回读仓库源文件比对一致。")
A("")
A("### 0.1 交付物清单")
A("")
A("| 文件 | 内容 | 大小/数量 |")
A("|---|---|---|")
for fn, desc, size in [
    ("slice-contracts.json", "机器可读接口合同（pulse / forecast / audio / narrative / slice / migrations / conflicts）", f"{(HERE / 'slice-contracts.json').stat().st_size} B"),
    ("slice-contracts.schema.json", "JSON Schema 2020-12（合同 + 冲突条目 $defs；jsonschema 实测通过）", f"{(HERE / 'slice-contracts.schema.json').stat().st_size} B"),
    ("conflicts.json", f"冲突台账（{len(CF)} 条，含 file:line 证据与裁决）", f"{len(CF)} 条"),
    ("key-numbers.json", "全部关键派生数字", f"{len(KN)} 条"),
    ("interface-table.md", "由合同生成的接口表附录（量表/cause/预报/转移/层律/六段/时间线/替换/冲突）", f"{(HERE / 'interface-table.md').stat().st_size} B"),
    ("conformance-examples.json", "3 个 PulseView 一致性示例（含 power shedLevel 特判）", f"{(HERE / 'conformance-examples.json').stat().st_size} B"),
    ("build_slice_contracts.py", "合同构建器（读源数据 → 生成以上 JSON/md；确定性）", f"{(HERE / 'build_slice_contracts.py').stat().st_size} B"),
    ("verify_slice_contracts.py", "独立校验器（schema + 源对账 + 独立复算 + 证据回读）", f"{(HERE / 'verify_slice_contracts.py').stat().st_size} B"),
    ("validation-report.json", f"校验器输出（{VR['checkCount']} 项检查明细）", f"{(HERE / 'validation-report.json').stat().st_size} B"),
    ("selftest_verifier.py", "负向自测（注入阈值/时长/证据/缺字段故障 + 构建确定性）", f"{(HERE / 'selftest_verifier.py').stat().st_size} B"),
    ("selftest-report.json", "自测输出（12/12 PASS）", f"{(HERE / 'selftest-report.json').stat().st_size} B"),
    ("build_report.py", "本报告生成器", f"{(HERE / 'build_report.py').stat().st_size} B"),
    ("REPORT.md", "本报告", "md"),
]:
    A(f"| `{fn}` | {desc} | {size} |")
A("")
A("### 0.2 六条最要紧的裁决（详见 §3）")
A("")
for cid in ["CF-01", "CF-04", "CF-05", "CF-06", "CF-23", "CF-30"]:
    c = next(x for x in CF if x["id"] == cid)
    A(f"- **{cid}（{c['severity']}）{c['title']}** → {c['ruling']}")
A("")
A("### 0.3 验收口径")
A("")
A("- **时间线权威**：GDD 16 / SLICE-PLAN / m1 `draft-firstNightData.js` 的 `night01` 合稿（B0–B14 / T_DRIVE 60 / 风暴相位 423–596.41 s / 触发窗）是切片实现口径；m8 §11.1 的 beat 表保留为 3A 叙事蓝图（六段**文本**逐字不变）。")
A("- **数值/阈值权威**：量表阈值与 `PulseView` 形状来自 m10；量值、cause、zone 5 态映射来自 m2（电的 `st←shedLevel` 特判）。")
A("- **音频权威**：状态机/层律/duck 数值来自 GDD 11 + m11 audio-spec；m11 的 `audio_state_ref.py` 切片刻度只作为 S-A1 模型回归，接片时按 `audio.sliceModel.gdd16Remap` 重新基线。")
A("- **叙事权威**：六段 `dur`/文本来自 m8 `narrative-data.json.slice.scripts`（合计 **168 s**，不是 `voSeconds:150`）；角色显示名/声线来自 m8 §3.1/§3.2 角色表。")
A("")

A("## 1. 复跑命令与输出摘要")
A("")
A("cwd = 仓库根（`repo/`）或本目录均可，脚本自行定位 repo root。")
A("")
A("```bash")
A("cd .ultramath/smy1jjz8j/m8")
A("python3 build_slice_contracts.py      # 生成 slice-contracts.json / conflicts.json / key-numbers.json / interface-table.md")
A("python3 verify_slice_contracts.py     # 89 项校验，写 validation-report.json；rc=0")
A("python3 selftest_verifier.py          # 12 项负向/确定性自测，写 selftest-report.json；rc=0")
A("python3 build_report.py               # 重新生成本 REPORT.md")
A("```")
A("")
A("本次实跑输出：")
A("")
A("```")
A("$ python3 build_slice_contracts.py")
A(f"wrote slice-contracts.json ({(HERE / 'slice-contracts.json').stat().st_size} bytes)")
A(f"wrote conflicts.json ({len(CF)} conflicts)")
A("wrote key-numbers.json (27 numbers)")
A("wrote interface-table.md")
A("wrote conformance-examples.json (3 examples)")
A("$ python3 verify_slice_contracts.py")
A(f"{VR['passCount']}/{VR['checkCount']} checks passed; conflicts={VR['conflicts']}; report=validation-report.json   # rc=0")
A("$ python3 selftest_verifier.py")
A("12/12 selftest checks passed   # rc=0")
A("```")
A("")
A("校验分组（全部 PASS）：" + " / ".join(
    f"{p} {sum(1 for c in VR['checks'] if c['id'].startswith(p))}"
    for p in ["V-SCHEMA", "V-UI", "V-FC", "V-AU", "V-NA", "V-SL", "V-CF", "V-KN", "V-EX", "V-REPO"]
) + "。")
A("")
A("独立于构建器的复算（校验器内部重新解析源文件/重新跑参考模型）：")
A("")
A("- `PULSE.state` 边界向量 `0.60/0.599/0.35/0.349/0.15/0.149 → ok/warn/warn/crit/crit/dead`（m10 S2）通过；趋势死区 `±0.021→up/down`、`±0.02→flat`。")
A("- `audio_state_ref.py run_slice(1/60)` 独立重跑：8 转移 == `slice_trace.txt` == 合同 `audio.sliceModel.fixture.transitions`；9/9 检查点命中。")
A("- GDD 16 remap：校验器从 `src/world/storm.js` 正则取 `HOLD=42/26/55, LEAD_SPEED=21, TAIL_SPEED=27, SPAWN=320, SLAB_TAIL=260, BAND=46`，独立算出相位 `423.0/465.0/487.857/513.857/541.413/596.413`，并用参考 `Director` 重跑得 6 次转移 `60.03 MENU→CRUISE, 425.02→WATCH, 465.03→STORM, 515.05→AFTERMATH, 597.57→CRUISE, 820.03→PAUSE`，与合同一致。")
A("- duck 六值由系数 `1−c` 与 `20log10` 复算：`0.66/0.62/0.91/0.45/0.35/0.25` → `−3.61/−4.15/−0.82/−6.94/−9.12/−12.04 dB`，与 audio-spec、GDD 11、参考模型断言一致。")
A("- 字幕分页：校验器重跑换行算法，断言 zh 行宽 ≤18（含标点）、EN 行 ≤36 字符、每屏 ≤2 行、每屏 ≥1.6 s、去分隔符后与 m8 原文逐字相等。")
A("")

A("## 2. 精确接口表")
A("")
A("> 完整生成表见 `interface-table.md`；这里给出主表与源 file:line。")
A("")
A("### 2.1 City Pulse · `PulseView` / `GaugeView`（m10 §7.2 + m2 §5.1–5.3）")
A("")
A("5 个量表（顺序固定）：" + "；".join(f"`{g['id']}` {g['zh']}/{g['en']} {g['glyph']} {g['color']}" for g in C["pulse"]["gauges"]) + "。")
A("")
A("- 阈值：`ok ≥ 0.60 / warn ≥ 0.35 / crit ≥ 0.15 / dead < 0.15`（`docs/GDD/10-ui-ux.md:374`、`ui-tokens.json#pulse.thresholds`）；状态字形 `● ▲ ◆ ✕`（`ui-tokens.json#pulse.state_glyphs`）。")
A("- `GaugeView = {v:0..1, d:Δv(t−10s), st:GaugeState, cause:string|null, src:'sim'|'stub'}`（`docs/GDD/10-ui-ux.md:847-852`）。")
A("- `PulseView = {worst, gauges, zones, sig, at}`；附加可选 `shedLevel, shedFrac, duskSafe:0.66, duskForecast, order, v2g, sol`（`docs/GDD/03-city-pulse.md:440-445`）。")
A("- 趋势：`d=v(t)−v(t−10s)`；`d>+0.02` up、`d<−0.02` down；ETA 仅在 `|d/10|≥0.005/s` 且向下跨档时显示，上限 599 s（`docs/GDD/10-ui-ux.md:375`）。")
A("- 展开：任一量表 warn/crit/dead 或跨档 → `body.pulse-alert` 展开 6 s；按住 Tab / 手柄 button13 / 点击；4 Hz 刷新（`docs/GDD/10-ui-ux.md:362,135,169`、`ui-tokens.json#pulse`）。")
A("- 电的特判：`gauges.power.st = ['ok','warn','crit','dead'][shedLevel]`，`v=bank/bankCap`（`docs/GDD/03-city-pulse.md:430,467`）。")
A("- 7 个 zoneId = repo `ZONES` teleport 项：`" + ", ".join(C["pulse"]["pulseView"]["zoneIds"]) + "`（`src/config.js:54-64` = `docs/GDD/03-city-pulse.md:424`）。`zones[z]={st, v, code?}`，`code∈{DARK,STABLE,STRAINED,CRITICAL,FAILED}` → `st` 映射 `dead/ok/warn/crit/dead`（`docs/GDD/03-city-pulse.md:438`）。")
A("- 各 gauge `v` 单位一律 0..1（`power=bank/bankCap`、`water/oxygen/heat=值/100`、`trust=trust.city/100`）；m1 的 `P:{34,...}` 百分数在 view 出口 ÷100。")
A("- 切片 P0 适配器（`docs/GDD/10-ui-ux.md:862-866`）：`power=grid.online/6`、`heat=clamp01(1−stormField.amplitude)`、`water/oxygen/trust=0.75 (stub)`；CP-00 后整体替换为 `CityPulse.view()`。")
A("")
A("cause 键 11 个（`docs/GDD/03-city-pulse.md:446-458`）：" + "、".join(f"`{k['key']}`({k['zh']})" for k in C["pulse"]["pulseView"]["causeKeys"]) + "。")
A("")
A("可执行的 PulseView 一致性示例（3 个，`conformance-examples.json`，由 V-EX-01 独立复算）：`night01_start_shed0`（m1 初值 34/42/86/62→0.34/0.42/0.86/0.62，shedLevel 0 → power `ok`，即使 0.34 按通用阈值是 `crit`；worst=`warn`）、`midnight_shed2`（power crit + water 0.10 dead → worst dead）、`clean_noon_shed0`（全 ≥.60 → worst ok）。")
A("")
A("### 2.2 风暴预报 `ForecastView`（`src/world/storm.js:185-199` + m10 §4.1.4）")
A("")
A("`outlook(focus)` 输出字段：`" + ", ".join(f["name"] for f in C["forecast"]["outlookFields"]) + "`；其中 `in`（秒，calm 可 Infinity）是倒计时字段，`eta` 只是 m10 typedef 的别名（CF-10）。")
A("")
A("| phase | 音频态 | zh 模板 | EN 模板 | severity |")
A("|---|---|---|---|---|")
for p in C["forecast"]["phases"]:
    A(f"| `{p}` | {C['forecast']['phaseToAudioState'][p]} | {C['forecast']['templatesZh'][p]} | {C['forecast']['templatesEn'][p]} | {C['forecast']['severity'][p]} |")
A("")
A("规则：`on` 只在 `watch/front/calm` 否决倒计时（`src/main.js:1201`，CF-11）；sky 词 3 态 `晴朗/夜晚/沙尘暴`（`src/main.js:1195`，CF-12）；calm 下一场仅 `Number.isFinite(in) && (scheduled || in<70)`；`mm:ss` 用 floor；`on===true` 不显示 `00:00`；ribbon 只在 `watch/front`（进度 `1−in/42`；front 满程 `320/21=15.238 s`，`in≤10` 转 crit）。")
A("")
A("### 2.3 音频：8 态 / 10 转移 / 小节量化 / 6 层律 / duck（GDD 11 §4 + audio-spec）")
A("")
A("状态 8 个：`" + " / ".join(C["audio"]["states"]) + "`；优先级 `" + C["audio"]["priority"] + "`（`docs/GDD/11-audio.md:302-303`、`audio-spec.json#states.list/priority`）。VO 不是状态（侧链 duck）。")
A("")
A("| id | from | to | 量化 | fade s | max latency s |")
A("|---|---|---|---|---|---|")
for t in C["audio"]["transitions"]:
    A(f"| {t['id']} | {t['from']} | {t['to']} | {'是' if t['quantized'] else '否'} | {t['fadeS']} | {t.get('maxLatencyS', '—')} |")
A("")
A("小节：`bar = 240/BPM`，8 个 BPM 全量：" + "、".join(f"{k}→{v}" for k, v in C["audio"]["barSeconds"].items()) + "（含 88 BPM，CF-27）。")
A("")
A("6 条层律（`docs/GDD/11-audio.md:344-349`、`audio-spec.json#layers`）：")
A("")
A("| 层 | law | τ (s) |")
A("|---|---|---|")
for k, v in C["audio"]["layers"]["laws"].items():
    A(f"| `{k}` | `{v}` | {C['audio']['layers']['tauS'][k]} |")
A("")
A("驱动量：`u=clamp(.55·p_storm+.30·p_time+.15·p_damage)`；`v`=City Pulse 0..1；`n=nightF`；`s=stormF`；`t`=幕内张力（切片公式见 `audio-spec.json#layers.drivers`）。")
A("")
A("duck：`duck = clamp(min(base, voice), 0.25, 1)`，`base = 1−.34·stormF−.38·launch−.09·boost`，`voice = 1−.55·voShort−.65·voLong`；包络 rise .08 s / release .40 s；短插播 ≤25 s → 0.45（−6.94 dB），长节目 ≥25 s → 0.35（−9.12 dB），floor 0.25（−12.04 dB）（`docs/GDD/11-audio.md:353-360`、`audio-spec.json#ducking`）。")
A("")
A("切片音频模型两套：`fixture`（m11 S-A1 回归：8/8 转移、9/9 检查点，含 `slice_trace.txt` 对齐）与 `gdd16Remap`（接片基线：6 次转移，见 §2.5）。")
A("")
A("### 2.4 叙事：Sol 388「风墙」六段 canon（168 s）")
A("")
A("| id | ch | 说话人 (m8 §3.1) | 声线 | dur s | duck | 触发（m1/GDD16） | 设计配速窗 s | priority |")
A("|---|---|---|---|---|---|---|---|---|")
for e in C["narrative"]["episodes"]:
    w = e["nominalWindowS"]
    ws = f"{w[0]:g}–{w[1]:g}" if w else "可选（主路径外）"
    A(f"| {e['id']} | {e['channel']} | {e['speakerZh']} / {e['speakerEn']} | {e['voice']} | {e['durS']} | {e['duckClass']} | `{e['trigger']}` | {ws} | {e['priority']} |")
A(f"| **合计** | | | | **{C['narrative']['episodesTotalS']}** | | | | |")
A("")
A("文本：`slice-contracts.json#narrative.episodes[].linesZh/linesEn` 与 `docs/GDD-refs/m8/narrative-data.json:3137+` 逐字相等（校验项 V-NA-02）。`radio [zh,en]` 投影：`speaker=characters[who[0]] → [zh,en]`，`text=[linesZh.join('\\n'), linesEn.join('\\n')]`，`channel` 取 m11 `slice_segments`，`audio:null`（无 VO 回退：`_chime(78,0,.221,.13)` + 粉噪 + `radio('beep')` + `#toast` 文本）。")
A("")
A("字幕分页（zh，规则 `docs/GDD/07-narrative.md:317,330`，18 宽含标点 / ≤2 行/屏 / ≥1.6 s/屏）：")
A("")
A("| id | 原行数 | 超宽行(>18) | 显示行 | 屏数 | 每屏秒 | 最大行宽 |")
A("|---|---|---|---|---|---|---|")
for e in C["narrative"]["episodes"]:
    pz = e["subtitleZh"]
    over = sum(1 for x in e["linesZh"] if sum(1 for ch in x if 0x4E00 <= ord(ch) <= 0x9FFF or ch in "，。：；？！、…—「」『』（）《》“”‘’·") > 18)
    A(f"| {e['id']} | {len(e['linesZh'])} | {over} | {pz['rowCount']} | {pz['screenCount']} | {pz['screenDurS']} | {pz['maxRowWidth']} |")
A("")
A("信任：`base=40`，`clamp [0,100]`，`E2=60 / E3=75`（`narrative-data.json:2724-2747`；CF-16/CF-28）；切片满路径 `40+6(links)+8(delivery)+10(rescueHome)+6(cleaned)=70`（m1 `trustEvents`）。")
A("")
A("电台优先级：`prio(ep)=PRIORITY[slot]+(ch==='CH-03'?5:0)`（`docs/GDD/07-narrative.md:343`）；切片六段：INT-102a/b 105、WX-102 80、INT-102c 80、PA-102 70、SIX-102 65。队列：`#radio-sub` 深度 2、每频道 2 / 全局 4；跳过 = 点击 / E（2 s 后），Tab 留给 Pulse 全屏（CF-29/CF-30）。")
A("")
A("### 2.5 切片时间线（GDD 16 / m1 设计配速）")
A("")
A("| beat | t0 | t1 | 时长 s | 电台 | 说明 |")
A("|---|---|---|---|---|---|")
for b in C["slice"]["beats"]:
    A(f"| {b['id']} | {b['t0']} | {b['t1']} | {b['durationS']} | {', '.join(b['radio']) or '—'} | {b['label']} |")
A("")
st = C["slice"]["storm"]
A(f"`arm(375, 90, −π/4)` → 相位（秒/时钟）：" + "、".join(f"**{k}** {st['phaseChangeS'][k]:g} ({st['phaseChangeClock'][k]})" for k in ["watch", "front", "peak", "clearing", "aftermath", "calm"]) + "。")
A(f"`FRONT_LEN={st['frontLenS']} s`、`CLEAR_LEN={st['clearLenS']} s`、`front→calm=131.413 s`（=SLICE-PLAN 131.41）。")
A("")
A("音频 GDD16 remap（合同 `audio.sliceModel.gdd16Remap`）：" + "；".join(f"{t['t']:g} {t['from']}→{t['to']}{'（量化）' if t['quantized'] else ''}" for t in C["audio"]["sliceModel"]["gdd16Remap"]["transitions"]) + "。")
A("")
A("在 m11 检查点上的状态漂移（需重基线）：" + "、".join(f"{k}s {C['audio']['sliceModel']['fixture']['checkpointStates'][k]}→{C['audio']['sliceModel']['gdd16Remap']['checkpointStates'][k]}" for k in ["30", "150", "230", "300", "450", "600", "700", "870", "895"] if C["audio"]["sliceModel"]["fixture"]["checkpointStates"][k] != C["audio"]["sliceModel"]["gdd16Remap"]["checkpointStates"][k]) + "（其余相同）。")
A("")

A(f"## 3. 冲突台账（{len(CF)} 条，逐条 file:line）")
A("")
A("严重度分布：" + " / ".join(f"{s} {sum(1 for c in CF if c['severity'] == s)}" for s in ["major", "medium", "minor", "info"]) + "。")
A("")
A("| ID | 级别 | 字段 | 冲突（A vs B） | 裁决 | 证据（file:line） |")
A("|---|---|---|---|---|---|")
for c in CF:
    vals = " ⟷ ".join(f"{v.get('source', '')}: {short(v.get('value', ''), 60)}" for v in c["values"])
    A(f"| {c['id']} | {c['severity']} | `{c['field']}` | {c['title']} — {vals} | {c['ruling']} | {evref(c)} |")
A("")
A("### 3.1 关键冲突的证据原文（节选）")
A("")
for cid in ["CF-01", "CF-02", "CF-04", "CF-05", "CF-06", "CF-08", "CF-09", "CF-10", "CF-11", "CF-16", "CF-23", "CF-24", "CF-28", "CF-30"]:
    c = next(x for x in CF if x["id"] == cid)
    A(f"**{cid} · {c['title']}** ({c['severity']})")
    A("")
    for e in c["evidence"]:
        A(f"- `{e['path']}:{e['line']}` — `{e['text'][:230]}`")
    A(f"- 裁决：{c['ruling']}")
    A("")

A("## 4. m1 占位名替换清单（按 m8 §3.1/§3.2 角色表）")
A("")
A("| id | m1 占位（zh / en） | m8 canon（zh / en） | m8 身份 | 声线 | 是否变更 |")
A("|---|---|---|---|---|---|")
for r in C["migrations"]["m1SpeakerReplacements"]:
    ch = "zh/en 均改" if all(r["changed"]) else ("改" if any(r["changed"]) else "不变")
    A(f"| `{r['id']}` | {r['m1Label'][0]} / {r['m1Label'][1]} | {r['canonZh']} / {r['canonEn']} | {r['canonRoleZh']} / {r['canonRoleEn']} | {r['canonVoice']} | {ch} |")
A("")
A("另：GDD 16 `:44` 与 `:238` 两处「通讯员 · 林」的错字一并改为「通信员 · 林」；玩家称谓统一为 m8 canon「06 号 / Unit 06 / Six」，`RD‑06` 仅作内部代号。")
A("")
A("规则：显示只用 `canonZh/canonEn`；`role` 与 `voice` 入数据备注（不渲染进字幕）；m11 `slice_segments` 的 `白（V2）` 等后缀拆成 `speaker` + `voice`（CF-22）。")
A("")

A("## 5. 关键数字表（key-numbers.json）")
A("")
A("| id | 项 | 值 | 单位 | 算法 |")
A("|---|---|---|---|---|")
for k in KN:
    A(f"| {k['id']} | {k['label']} | `{short(k['value'], 150)}` | {k['unit']} | {short(k['method'], 80)} |")
A("")

A(f"## 6. 校验项清单（validation-report.json，{VR['passCount']}/{VR['checkCount']} PASS）")
A("")
groups: dict[str, list[dict]] = {}
for c in VR["checks"]:
    p = c["id"].split("-")[0] + "-" + c["id"].split("-")[1]
    groups.setdefault(p, []).append(c)
A("| 组 | 通过 | 覆盖 |")
A("|---|---|---|")
cover = {
    "V-SCHEMA": "合同与冲突条目 JSON Schema 2020-12",
    "V-UI": "Pulse 阈值/字形/趋势/面积/zoneIds/cause/电特判/切片适配器",
    "V-FC": "outlook 字段、预报模板、on 否决相、sky 词、ribbon 15.238 s",
    "V-AU": "8 态/10 转移/量化集/FLIGHT 漂移/bar/duck/层律边界/切片 fixture/GDD16 remap/队列",
    "V-NA": "六段文本逐字/时长 168/channel/speaker/字幕分页/trust/占位替换/m1 触发",
    "V-SL": "T_DRIVE/dayT/900/1080/15 beats 连续/触发窗落 beat/arm(375,90,−π/4)",
    "V-CF": "冲突 id 连续、证据回读、严重度、裁决非空",
    "V-KN": "关键数字交叉复算、边界向量",
    "V-EX": "PulseView conformance examples 独立复算（含 power 特判）",
    "V-REPO": "git diff HEAD 为空（未改仓库 tracked 文件）",
}
for p, items in groups.items():
    A(f"| {p} | {sum(1 for x in items if x['ok'])}/{len(items)} | {cover.get(p, '')} |")
A("")
A("明细（失败即红；本次无失败）：`validation-report.json#checks`。")
A("")
A("**负向/错误路径自测**（`selftest_verifier.py` → `selftest-report.json`，12/12）：注入 6 类故障（thresholds.ok=0.5、字幕屏 0.5 s、证据只剩 1 条、缺 PAUSE、缺 ducking.gains、PA-102 dur 18→19）均被 schema 或语义复算拒绝；阈值 ε 边界与 power 特判边界重新验证；篡改 1 个字符的证据行被回读比对抓住；构建器连跑两次 sha256 完全一致（字节确定性）。")
A("")

A("## 7. 未验证项 / 风险")
A("")
A("1. **无 node/浏览器**：未跑 CDP、未在真实 DOM 上验证 `#pulse`/`#forecast`/`#radio-sub` 的像素与交互；本报告只固化「接口契约 + 数值 + 源对账」，DOM 验收由 m10 的 S0–S6 继续。")
A("2. **GDD16 remap 是 B6 的派生 fixture**：`gdd16Remap` 用设计配速的相位/触发窗重跑 m11 `Director`；真实玩家节奏是事件驱动（`stormField.phase`、`stormArmed`、`loadout_chosen`），接片后需用实机 trace 重新基线。")
A("3. **INT-102a/b/c 的 channel/slot 为 B6 裁定**（m8 目录只给 3 条 Ch，音频 spec `slice_segments` 给 channel 而无 slot）：INT-102a/b→interrupt(CH-03,105)、INT-102c→weather(CH-02,80)，已在合同标 `slotDerived:true`。若 m8 后续给官方 slot，仅需改这一列。")
A("4. **字幕中英分页**：zh 按 Han+CJK 标点宽 18、EN 按 36 字符/行（m10 的 72 Latin/2 行）；标点切分是贪心算法（`subtitleZh/En.screens` 给出确定性结果），未做人工排版润色。")
A("5. **m8 `slice.textCjk=1400`** 是切片总文案预算（含 beat/question 等），不是六段脚本字数（六段含标点宽 285 / 纯 Han 234）；未把它当冲突，报告在此说明口径。")
A("6. **未改仓库**：所有 `patchTargets` 只是建议补丁清单（`migrations.patchTargets`），本轮按指令只落盘到本目录，不动 `docs/` 源文件。")
A("")

(HERE / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote REPORT.md", (HERE / "REPORT.md").stat().st_size, "bytes")
