#!/usr/bin/env python3
"""生成 audio-spec.json（v1.1，对齐 m8 叙事 77 集/4 频道与 m10 #radio-sub/UiPrefs v2）。
保留旧 audio-spec.json 的 measured_baseline（实测数字不变）。运行： python3 build_spec.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
old = json.loads((HERE / "audio-spec.json").read_text(encoding="utf-8")) if (HERE / "audio-spec.json").exists() else {}
measured = old.get("measured_baseline") if old.get("meta", {}).get("version") == "1.0-draft-for-merge" else old.get("measured_baseline", {})
# 若旧文件已是 v1.1，measured 仍可复用
if not measured:
    raise SystemExit("no measured_baseline found")

spec = {
 "meta": {
   "project": "RED STARBASE / 余晖行动 — 3A 音频章节",
   "author": "m11 / smy1hm2bk / direction d11",
   "version": "1.1-aligned-with-m8-m10",
   "aligned_with": {
     "m8 narrative (accepted)": "CH-01..04 四频道；77 集 / 3050 s = 50.83 min；8 声线 + 合成 PA；字段 {id,speaker,text,dur,channel}；切片 6 段 PA-102/WX-102/SIX-102/INT-102a/b/c = 168 s；audio:null 回退；Sol 401–406 = letters.js 六封原文；END-A/B/C；dur_s = 1.2 + CJK/3.6 + 0.35×lines",
     "m10 UI (accepted)": "#radio-sub（#context 上方 56 px，max-width 44em，两行，--sans 15.6 px，rgba(8,25,37,.86)，aria-live polite，队列 ≤2，dur 到点/按键跳过）；UiPrefs v2 仅 music/effects/muted（不加滑杆，不加主菜单按钮）；切片 UI 不含电台/结局",
     "slice day": "Sol 388（m8 canon；m1 工作名「第一夜·风暴前夜」）"
   },
   "source_of_truth": ["REPORT.md", "SLICE-AUDIO.md", "audio_state_ref.py", "slice_trace.txt"],
   "repo_policy": "只读仓库；本目录之外未改任何文件。",
   "superseded": "v1.0 草案的 SOL-1..6 六频道 + Q 键调谐盘 + 21 集自制分集 + #radio-caption/#radio-chip 已砍，以 m8/m10 canon 为准。"
 },

 "measured_baseline": measured,

 "pillar_coupling": [
   {"pillar": "City Pulse", "hears": "城市健康度 v 驱动 colour 层与 50/100/150 Hz 市电哼声；低电哼声下垂（-3% 频偏、-2 dB）；五量表/电网事件 → CH-01 基地广播插播（OPS 模板）；黑屏 0.6 s 50→18 Hz 断电扫频",
    "drives_from": "m2 五量表 → audioIn.vitality (0..1)", "slice_proxy": "v_proxy = clamp(.55·grid.battery + .25·(1−nightF) + .20·syncedPads, .42, 1)",
    "existing_hook": "main.js:2113 sag=clamp((grid.battery−.06)/.16,.42,1)；main.js:1029/1047 低电阈值"},
   {"pillar": "Living Storm", "hears": "既有 wind 声压 + lowpass 闷音；新增 storm 层 stem（0.7·s²）、静电爆发（λ=3.5·s²/10 s）、watch 两音铃、peak sub 涌、aftermath 静电尾、CH-02 气象插播",
    "drives_from": "stormField.phase/outlook()/eta()/speed/gust + stormF/wind01/dustHere", "existing_hook": "storm.js:44 phase；main.js:2580 wPress；audio.js:353-358"},
   {"pillar": "Rig Lab", "hears": "5 车型 × 模块改变引擎/逆变器音色与模块声（绞盘/货舱/载客舱/维修臂/无人机坞）",
    "drives_from": "m4 的 5 车型 × 9 槽模块表 → audioIn.rig", "existing_hook": "audio.js:317-332 truck 分支（35/43 Hz、147/124 Hz）"},
   {"pillar": "Radio-Letters", "hears": "4 广播频道 CH-01 PA / CH-02 长回波 / CH-03 SIX（默认）/ CH-04 巡线；77 集 50.83 min；12 城市记忆；8 声线 + 合成 PA；#radio-sub 字幕",
    "drives_from": "m8 narrative-data.json.radio[]；rsb.mail；rsb.sol.v2；rsb.radio.v1", "existing_hook": "letters.js:7-16 六封原文（D15–D20 SIX / EPI-01..06）；audio.js:481 radio()；audio.js:96-105 底噪缓冲"}
 ],

 "channels": {
   "broadcast": [
     {"id": "CH-01", "name_zh": "基地广播", "name_en": "BASE PA", "voice": "「回声」合成播音（原子音拼句）+ radio('beep')/_chime；无真人 VO",
      "content": "PA 早晨档 21 集 × 25 s = 8.75 min + 紧急插播（OPS/DISPATCH 模板）", "processing": "带通 300–3400 Hz + 2:1 压缩 + 0.12 tanh + 65 ms squelch 尾 + 2 pips",
      "priority": 1, "route": "插播可打断 CH-02/03；PA 定时档排在 CH-03 之后"},
     {"id": "CH-02", "name_zh": "长回波", "name_en": "LONG ECHO", "voice": "岑（协调员，Act II 起）+ 白（气象）；4–24 min 延迟电报腔",
      "content": "WX 气象档 21 集 × 20 s = 7.00 min + 实时 weather.* 插播", "processing": "220–3800 Hz + 阵风噪声包络",
      "priority": 1, "route": "插播优先；白/岑真人 VO"},
     {"id": "CH-03", "name_zh": "六号频道", "name_en": "SIX（默认）", "voice": "六位写信人 + 六位留城人 + 老K/05/T–8（13 人轮转）",
      "content": "SIX 晚间档 21 集 × 75 s = 26.25 min；FIN-01..05 = 2.25 min；END-A/B/C = 4.58 min", "processing": "180–5200 Hz + 3:1 压缩 + 0.15% 饱和 + 0.45 s IR 12% wet",
      "priority": 3, "route": "默认常驻；被 P1 插播压低/暂停，之后按 media.currentTime 断点续播"},
     {"id": "CH-04", "name_zh": "巡线", "name_en": "OPEN CARRIER", "voice": "05 号 + 旧广播存档（合成，无演员）",
      "content": "12 张城市记忆卡音频化（15–25 s/张，≈4 min）", "processing": "lo-fi 300–3000 Hz",
      "priority": 4, "route": "靠近地标自动接入 20 s（沿用 letters.js:55-101 listeners 思路）"}
   ],
   "insert_groups": [
     {"id": "OPS", "source": "main.js 17 处 audio.radio()（§soundscape_events）", "route": "CH-01 模板插播", "voice": "回声（原子音拼句）；60 条中英模板"},
     {"id": "WX", "source": "stormField.outlook()/eta()/state（storm.js:185,350,363）", "route": "CH-02 weather.* 实时插播", "voice": "白（V2）；24 模板 + 6 固定句"},
     {"id": "DISPATCH", "source": "dispatch.js:19-31 / deliveries.js / contracts.js:105", "route": "CH-01 调度插播", "voice": "回声；30 模板"},
     {"id": "SAR", "source": "frontier.js:40-78 / main.js:1940-1966", "route": "CH-01/CH-03 紧急插播（INT-xxx）", "voice": "隼/老K/白/回声（按 m8 剧本）"}
   ],
   "no_tuner_in_1_0": "m8：频道不是 UI 频道切换器；m10：主菜单不加按钮（1280×800 仅余 0.8 个按钮）。1.0 不做 Q 键调谐盘；2.0 若要手动调台须是独立页面。"
 },

 "radio_policy": {
   "queue": {"per_channel": 2, "global": 4, "interrupt_if": "当前已过 40% 或已排队 > 8 s", "squelch": "140 ms bandpass 2.4k→600 Hz + 2×1046.5 Hz 45 ms pip", "cooldown_s": {"PA": 30, "WX": 15, "SIX": 0, "CH-04": 60}},
   "priority": "SAR > WX > OPS/DISPATCH > PA 定时 > CH-04；SIX 长节目被打断后 resume at media.currentTime",
   "subtitle": {"dom": "#radio-sub（m10）", "position": "#context 上方 56 px，max-width 44em", "lines": "≤2 行；每行 ≤18 汉字（m8）/ 总计 ≤40 汉字 72 Latin（m10）", "font": "--sans 15.6 px；rgba(8,25,37,.86)；aria-live=polite", "queue": 2, "advance": "dur 到点或 Tab 跳过（记 skipped，不扣信任）", "bilingual": "zh/en 各自独立时间轴"},
   "no_vo_fallback": "audio:null → 按 dur 公式推进文本（#toast 切片期 / #radio-sub 6 周线）+ _chime(78,0,.221,.13) + pink 底噪 + radio('beep')",
   "persistence": {"key": "rsb.radio.v1", "schema": {"heard": "episodeId[]", "sub": True, "subSize": "m", "last": "D#"}},
   "episode_schema": {"id": "WX-102", "speaker": ["白", "Bai"], "text": ["…", "…"], "dur": 20, "channel": "CH-02", "audio": {"zh": "assets/audio/vo/WX-102.zh.ogg|null", "en": "…en.ogg|null"}},
   "vo_files": "public/assets/audio/vo/<id>.zh.ogg / <id>.en.ogg（48 kHz mono Vorbis ≈48 kbps，−18.0 LUFS，TP ≤ −3 dBTP，1.2 s 头/尾）",
   "dur_formula_m8": "dur_s = 1.2 + CJK/3.6 + 0.35 × 行数"
 },

 "cues": [
   {"id": "menu_orbit", "name_zh": "轨道", "name_en": "Orbit", "act": 0, "bpm": 72, "key": "Dadd9→Bm", "bars": 24, "seconds": 80.0, "layers": 3, "status": "new"},
   {"id": "act1_afterglow", "name_zh": "余晖", "name_en": "Afterglow", "act": 1, "bpm": 96, "key": "B minor", "bars": 40, "seconds": 100.0, "layers": 4, "status": "re-cut from existing sol-explore (sol.py:284-327 → 4 stems)"},
   {"id": "act1_firstlight", "name_zh": "晨班", "name_en": "First Light", "act": 1, "bpm": 96, "key": "G–D–A", "bars": 32, "seconds": 80.0, "layers": 4, "status": "new"},
   {"id": "act2_front", "name_zh": "风起", "name_en": "The Front", "act": 2, "bpm": 84, "key": "E minor / F#m", "bars": 32, "seconds": 91.43, "layers": 5, "status": "new; reuses flight.py timbre() 53-72"},
   {"id": "act2_dustwall", "name_zh": "沙墙", "name_en": "Dust Wall", "act": 2, "bpm": 72, "key": "E Phrygian", "bars": 24, "seconds": 80.0, "layers": 4, "status": "new half-time storm cue"},
   {"id": "act2_trust", "name_zh": "信任", "name_en": "Trust", "act": 2, "bpm": 88, "key": "D minor", "bars": 28, "seconds": 76.36, "layers": 4, "status": "new"},
   {"id": "act3_longnight", "name_zh": "长夜", "name_en": "Long Night", "act": 3, "bpm": 78, "key": "F# minor", "bars": 32, "seconds": 98.46, "layers": 5, "status": "new"},
   {"id": "act3_tminus", "name_zh": "点火前", "name_en": "T-Minus", "act": 3, "bpm": 108, "key": "Bm→D", "bars": 24, "seconds": 53.33, "layers": 4, "status": "new"},
   {"id": "act3_ascent", "name_zh": "升空", "name_en": "Ascent", "act": 3, "bpm": 120, "key": "Bm→D major", "bars": 24, "seconds": 48.0, "layers": 4, "status": "new arrangement of trailer ascent theme (sol.py:230-258)"},
   {"id": "race_rift", "name_zh": "赤峡环线", "name_en": "Rift Run", "act": 0, "bpm": 120, "key": "B minor", "bars": 24, "seconds": 48.0, "layers": 1, "status": "reuse sol-race.ogg (sol.py:329-354)"},
   {"id": "flight_return", "name_zh": "返回弧", "name_en": "Return Arc", "act": 0, "bpm": 90, "key": "—", "bars": 66, "seconds": 176.0, "layers": 2, "status": "reuse flight-music.ogg + flight-effects.ogg"},
   {"id": "credits_afterglow", "name_zh": "余晖·终", "name_en": "Afterglow (credits)", "act": 3, "bpm": 84, "key": "Bm→D", "bars": 48, "seconds": 137.14, "layers": 6, "status": "new"}
 ],
 "cue_totals": {"count": 12, "total_seconds": 1068.7, "total_min": 17.81, "new_count": 9, "new_min": 12.41, "reused_count": 3, "reused_min": 5.40, "stem_minutes": 62.7, "stingers": 24, "daily_micro_cues": "21×2（运行时从 stem 截取，不新增文件）"},

 "layers": {
   "keys": ["bed", "pulse", "colour", "theme", "storm", "static"],
   "tau_s": {"bed": 1.2, "pulse": 0.35, "colour": 0.5, "theme": 0.8, "storm": 0.6, "static": 0.25},
   "drivers": {
     "p_storm": "max(stormF, wind01)",
     "p_time": "clamp(1 − timeLeft / (0.40·timeLimit))",
     "p_damage": "clamp(1 − integrity/100)",
     "u": "clamp(0.55·p_storm + 0.30·p_time + 0.15·p_damage)",
     "v": "City Pulse 0..1；切片 v_proxy = clamp(.55·grid.battery + .25·(1−nightF) + .20·syncedPads, .42, 1)",
     "n": "nightF", "t": "幕内张力；切片 t = clamp((s−60)/220·0.95)·(0.30+0.70·clamp(s/0.40))", "s": "stormF"
   },
   "laws": {
     "bed": "0.80 + 0.20·(1 − s)",
     "pulse": "0.85·smoothstep(0.12, 0.65, u)",
     "colour": "0.80·smoothstep(0.15, 0.85, 0.65·v + 0.35·(1 − n))·(1 − 0.7·s²)",
     "theme": "0.90·smoothstep(0.45, 0.95, 0.60·t + 0.40·u)",
     "storm": "0.70·s²",
     "static": "0.25·s·(0.50 + 0.50·gust)"
   },
   "premix_convention": "每个分层 cue 的 stems 用同一 master 增益导出：Σ(stems)==master（|ΔLUFS| ≤0.5 LU；峰 ≤ master+0.3 dB）。同 flight.py:460-488。禁止 EQ 分轨冒充。",
   "smoothstep_ref": "src/utils/noise.js:36",
   "duck": "base=1−.34·stormF−.38·launchIntensity−.09·boost；voice=1−.55·vo_short−.65·vo_long；duck=clamp(min(base,voice),.25,1)；vo rise .08 s / release .40 s；句间 0.3 s 回落"
 },

 "states": {
   "list": ["MENU", "CRUISE", "WATCH", "STORM", "AFTERMATH", "RACE", "FLIGHT", "PAUSE"],
   "priority": "PAUSE > FLIGHT > RACE > 天气态(WATCH/STORM/AFTERMATH/CRUISE) > MENU",
   "vo_is_not_a_state": "电台人声是横切侧链 duck；不切换音乐态（SIX-102 在风暴里仍是 STORM 音乐 + duck .35）",
   "weather_mapping": {"calm": "CRUISE", "watch": "WATCH", "front": "STORM", "peak": "STORM", "clearing": "AFTERMATH", "aftermath": "AFTERMATH"},
   "transitions": [
     {"id": "T1", "from": "MENU", "to": "CRUISE", "trigger": "start / 载入存档", "quantized": False, "fade_s": 1.5},
     {"id": "T2", "from": "CRUISE", "to": "WATCH", "trigger": "phase == 'watch'", "quantized": True, "fade_s": 1.2, "max_latency_s": 2.5},
     {"id": "T3", "from": "WATCH", "to": "STORM", "trigger": "phase ∈ {front, peak}", "quantized": True, "fade_s": 0.6, "max_latency_s": 2.857},
     {"id": "T4", "from": "STORM", "to": "AFTERMATH", "trigger": "phase ∈ {clearing, aftermath}", "quantized": True, "fade_s": 1.8, "max_latency_s": 3.333},
     {"id": "T5", "from": "AFTERMATH", "to": "CRUISE", "trigger": "phase == 'calm'", "quantized": True, "fade_s": 1.5, "max_latency_s": 2.5},
     {"id": "T6", "from": "weather", "to": "RACE", "trigger": "race.active", "quantized": False, "fade_s": 0.21, "fade_out_s": 0.44},
     {"id": "T7", "from": "RACE", "to": "weather(phase)", "trigger": "!race.active", "quantized": False, "fade_s": 0.44},
     {"id": "T8", "from": "any", "to": "FLIGHT", "trigger": "launch.phase ∈ {countdown, flight} → syncFilm", "quantized": False, "fade_s": 0.036},
     {"id": "T9", "from": "any", "to": "PAUSE", "trigger": "paused / shell.report", "quantized": False, "fade_s": 0.12},
     {"id": "T10", "from": "PAUSE", "to": "weather(phase)", "trigger": "resume", "quantized": False, "fade_s": 0.12}
   ],
   "bar_s": {"96": 2.5, "84": 2.857, "78": 3.077, "72": 3.333, "88": 2.727, "108": 2.222, "120": 2.0, "90": 2.667},
   "ducking": {"storm_db": -3.61, "launch_db": -4.15, "boost_db": -0.82, "vo_short_db": -6.94, "vo_long_db": -9.12, "floor_db": -12.04}
 },

 "episodes_m8": {
   "blocks": [
     {"name": "PA 早晨档 CH-01", "count": 21, "each_s": 25, "total_min": 8.75, "voice": "回声（合成，0 演员）"},
     {"name": "WX 气象档 CH-02", "count": 21, "each_s": 20, "total_min": 7.0, "voice": "白（V2）"},
     {"name": "SIX 晚间档 CH-03", "count": 21, "each_s": 75, "total_min": 26.25, "voice": "13 人轮转"},
     {"name": "FIN-01..05", "count": 5, "each_s": "25–30", "total_min": 2.25, "voice": "叶/乔+安/米拉/隼/林；对齐 launch.js:5-28"},
     {"name": "END-A/B/C", "count": 3, "each_s": "80–105", "total_min": 4.58, "voice": "旁白（叶/岑/回声）"},
     {"name": "EPI-01..06", "count": 6, "each_s": 20, "total_min": 2.0, "voice": "六位写信人；letters.js:9-19 原文不改"}
   ],
   "totals": {"count": 77, "seconds": 3050, "minutes_per_language": 50.83, "acted_min_per_language": 42.08, "both_languages_final_min": 101.7, "vo_files_per_language": 56, "cjk_chars": 10980, "en_words_est": 7027, "dur_formula": "1.2 + CJK/3.6 + 0.35×lines"},
   "slice_segments": [
     {"id": "PA-102", "speaker": "回声", "dur_s": 18, "channel": "CH-01"},
     {"id": "WX-102", "speaker": "白（V2）", "dur_s": 20, "channel": "CH-02"},
     {"id": "SIX-102", "speaker": "林（V5）", "dur_s": 75, "channel": "CH-03", "duck": "vo_long"},
     {"id": "INT-102a", "speaker": "隼（V5）", "dur_s": 20, "channel": "CH-03"},
     {"id": "INT-102b", "speaker": "老K（V1）", "dur_s": 20, "channel": "CH-03"},
     {"id": "INT-102c", "speaker": "白（V2）", "dur_s": 15, "channel": "CH-02"}
   ],
   "slice_segments_total_s": 168
 },

 "atoms": {"count_per_language": 65, "groups": ["数字 0–9 + 10–19 + 十位（29）", "12 ZONES + 4 SITES + 3 LANDMARKS（19）", "状态/连接词（约 17）"], "seconds_each": 0.9},
 "ops_templates_sample": [
   {"id": "ops.lowPowerWarn", "zh": "06 号，电量 {pct}%。就近找一座亮着的光台。", "en": "Six, battery {pct} percent. Find a lit pad."},
   {"id": "ops.blackout", "zh": "电力耗尽。回收程序已启动。", "en": "Power depleted. Recovery is rolling."},
   {"id": "ops.rigOnline", "zh": "{zone} 并网完成，{n} / 6。", "en": "{zone} online, {n} of six."},
   {"id": "ops.gridComplete", "zh": "全区复电。基地电网满载。", "en": "Grid restored. The city is at full load."},
   {"id": "ops.panelDustWarn", "zh": "{name} 阵列积尘 {pct}%。", "en": "{name} array dust at {pct} percent."},
   {"id": "ops.navLost", "zh": "光学导航失锁。按地标驾驶。", "en": "Optical nav lost. Drive by landmarks."},
   {"id": "ops.leakFixed", "zh": "储罐泄漏已封堵。", "en": "Tank leak sealed."},
   {"id": "weather.front", "zh": "风墙预计 {sec} 秒后抵达。能见度将低于 {m} 米。", "en": "Dust wall in {sec} seconds. Visibility below {m} metres."},
   {"id": "weather.watch", "zh": "气象台：风墙生成中，风速 {v} 米每秒。", "en": "Weather desk: front forming, wind {v} metres per second."},
   {"id": "dispatch.offer", "zh": "夜班订单：{cargo} 送往 {depot}，限时 {s} 秒。", "en": "Night order: {cargo} to {depot}, {s} seconds."},
   {"id": "sar.track", "zh": "巡检机 K–0{n} 失联，方位 {deg}。", "en": "Survey unit K–0{n} lost, bearing {deg}."}
 ],

 "soundscape_events": [
   {"id": "wind.bed", "signal": "main.js:2580-2584 → audio.js:353-358", "status": "existing(keep)", "bus": "world"},
   {"id": "wind.lowpass", "signal": "audio.js:358 stormF", "status": "existing(keep; 接线不变)", "bus": "world(lowpass)", "params": "fc = 20000 − 9000·stormF"},
   {"id": "storm.electrical", "signal": "新 stormField.electric（m6；切片 proxy=stormF²·gust）", "status": "new", "bus": "world", "params": "λ=3.5·s²/10 s（≤1.4/s）；bandpass 1.8–6 kHz 40–120 ms + 60 Hz sub 80 ms；gain=.12·s²"},
   {"id": "storm.watch_siren", "signal": "phase == 'watch'（main.js:1361）", "status": "new", "bus": "sfx", "params": "E5→B4 各 90 ms，−18 LUFS，TP ≤ −3；每事件 1 次"},
   {"id": "storm.peak_swell", "signal": "phase == 'peak'", "status": "new", "bus": "world", "params": "sub 29→45 Hz 2.5 s + 反向噪声 1.2 s；峰 −10 dBFS"},
   {"id": "storm.aftermath_static", "signal": "phase ∈ {clearing, aftermath}", "status": "new", "bus": "music(static)", "params": "static=.25·s·(.5+.5·gust)，τ=.25 s"},
   {"id": "city.hum", "signal": "audioIn.vitality", "status": "new", "bus": "amb", "params": "50/100/150 Hz (−6/−12/−18 dB) + 60–200 Hz 低噪；g=.05·v；f=50·(.97+.03v)"},
   {"id": "city.lowpower", "signal": "main.js:1047-1050", "status": "radio('bad') → CH-01 ops 模板", "bus": "voice(CH-01)", "params": "ops.lowPowerWarn + hum −2 dB 0.4 s"},
   {"id": "city.blackout", "signal": "main.js:1029-1032", "status": "radio('bad') → CH-01 + sfx", "bus": "voice(CH-01)+world", "params": "ops.blackout + 50→18 Hz 0.6 s + relay click"},
   {"id": "city.rig_online", "signal": "main.js:1070-1074", "status": "radio('good') → CH-01 + 三音", "bus": "voice(CH-01)+sfx", "params": "ops.rigOnline + _chime(66,69,74)"},
   {"id": "city.grid_complete", "signal": "main.js:1135-1139", "status": "radio('good') → CH-01 + win", "bus": "sfx", "params": "ops.gridComplete + CHIMES.win；峰 ≤ −6 dBFS"},
   {"id": "city.sample_emerge", "signal": "main.js:1330-1336", "status": "radio('good') → CH-01 ops", "bus": "voice(CH-01)"},
   {"id": "city.panel_dust", "signal": "main.js:1373-1378 / 1398-1402", "status": "radio('bad'/'good') → CH-01 ops", "bus": "voice(CH-01)+world", "params": "ops.panelDustWarn/Cleaned；保留 blast hiss audio.js:361-365"},
   {"id": "nav.blind", "signal": "main.js:1472-1476", "status": "radio('bad') → CH-01 ops", "bus": "voice(CH-01)", "params": "ops.navLost + static swell 0.6 s"},
   {"id": "leak.fixed", "signal": "main.js:2225-2227", "status": "radio('good') → CH-01 ops", "bus": "voice(CH-01)+world", "params": "ops.leakFixed + hiss 尾 1.2 s"},
   {"id": "contract.events", "signal": "contracts.js:105; deliveries.js:26-32; main.js:2268-2275", "status": "cue() + CH-01 调度插播", "bus": "sfx+voice(CH-01)"},
   {"id": "rescue.events", "signal": "frontier.js:47/59/70/78; main.js:1944/1966", "status": "cue() + CH-01/03 插播", "bus": "sfx+voice(CH-01/03)", "params": "sonar ping 已有；sar.track {n}/{deg}；冷却 .16 s"},
   {"id": "dispatch.offer", "signal": "dispatch.js:19-31; main.js:2241", "status": "beep → CH-01 调度插播", "bus": "voice(CH-01)", "params": "3 选项按 1/2/3 读"},
   {"id": "zone.ambience", "signal": "config.js:54-70 ZONES + props.js infoZones + frontierPlan.js:3-15", "status": "new", "bus": "amb", "params": "5 家族；w=smoothstep(r+10, r−10, d)；10 Hz，τ=2 s"},
   {"id": "surface.tyre", "signal": "audioIn.surfaceType", "status": "existing(keep)", "bus": "world"},
   {"id": "impact", "signal": "audioIn.impact > 2", "status": "existing(keep)", "bus": "world"},
   {"id": "launch.events", "signal": "main.js:1532-1533; audio.js:423-473", "status": "existing(keep)", "bus": "world/sfx"},
   {"id": "radio.squelch", "signal": "P1 插播打断/切集", "status": "new", "bus": "sfx", "params": "140 ms bandpass 2.4k→600 Hz + 2×1046.5 Hz pip；−18 LUFS"},
   {"id": "radio.episode", "signal": "77 集解锁（m8）；audio:null 回退", "status": "new", "bus": "voice(CH-01/02/03)", "params": "VO/合成 → 通道处理链 → voiceBus .85；duck .45(短)/.35(长)；#radio-sub"}
 ],

 "zone_ambience": old.get("zone_ambience", {}),

 "loudness_targets": {
   "per_asset": [
     {"kind": "music master / stem sum", "target": "−19.0 ±0.5 LUFS", "peak": "≤ −5.0 dBTP", "method": "ffmpeg ebur128=peak=true"},
     {"kind": "ambience loop", "target": "−24.0 ±1.0 LUFS", "peak": "≤ −9 dBTP", "method": "接缝 10 ms 等功率交叉淡化，前后 1 s RMS 差 <0.5 dB"},
     {"kind": "stinger / one-shot", "target": "−18.0 ±0.5 LUFS", "peak": "≤ −3 dBTP", "method": "经 sfx 总线"},
     {"kind": "VO / 电台母带 (mono)", "target": "−18.0 ±0.5 LUFS", "peak": "≤ −3 dBTP", "method": "处理链后归一；48 kHz mono ≈48 kbps"},
     {"kind": "flight film master (export)", "target": "−16.0 LUFS", "peak": "−2.6 dBTP", "method": "flight.py verify()"},
     {"kind": "trailer (export)", "target": "−14.0 LUFS", "peak": "−2.5 dBTP", "method": "sol.py trailer"}
   ],
   "runtime_default_sliders": {
     "prefs": {"music": 0.75, "effects": 0.80, "master": 0.9, "voice_fixed": 0.85, "ambience_fixed": 0.70},
     "targets_dbfs_rms": {"idle": [-24.0, -20.0], "drive": [-22.5, -18.5], "boost": [-19.0, -15.0], "storm_peak": [-20.0, -16.0], "vo_over_drive": [-22.0, -18.0], "pause": [-30.0, -26.0]},
     "current_baseline": {"idle": -22.09, "drive": -20.64, "boost": -17.01, "pause": -28.51},
     "rule": "新增系统不得让既有段 RMS 偏离基线 > ±2 dB；VO 段比同段无人声高 ≥4 dB",
     "ceiling_guarantee": "waveshaper ceiling .77 = −2.27 dBFS；max sliders 下 TP ≤ −2.3 dBFS"
   },
   "mono_fold": "L+R 后 LUFS 变化 ≤3 LU；VO 只发 mono",
   "ducking_db": {"storm": -3.61, "launch": -4.15, "boost": -0.82, "vo_short": -6.94, "vo_long": -9.12, "floor": -12.04}
 },

 "disk_budget": {
   "current_mb": 8.36,
   "new": [
     {"item": "layered music stems (10 cues, 62.7 stem-min, Vorbis q3≈96 kbps stereo)", "mb": 44.1},
     {"item": "VO 101.7 min (50.83 min ×2 lang, mono 48 kHz ≈48 kbps)", "mb": 36.6},
     {"item": "ambience 10×60 s loops (112 kbps stereo)", "mb": 8.2},
     {"item": "stingers 24 + one-shots 96 + atoms 117 s (≈128 kbps)", "mb": 4.4}
   ],
   "total_after_mb": 101.7,
   "cap_mb": 120,
   "ram_rule": "一律 <audio>+MediaElementSource 流式（同 audio.js:26-35）；只 decode ≤10 s SFX；同时流 ≤8（5 stems + 1 VO/PA + 2 amb）；decode 内存 = 秒×48000×声道×4 B（3 min 立体声≈69 MB）"
 },

 "cost": {
   "music_refs": {"gamesoundcon_2025_indie_median_usd_min": 407, "indie_avg": 618, "mid_median": 1000, "aaa_median": 1700, "cn_indie_cny_min": "500–5000", "cn_pro_cny_min": "8000–30000"},
   "music_12min_new": {"in_house_person_days": 31.5, "outsource_indie_median_usd": 5047, "outsource_mid_usd": 12400, "outsource_cn_indie_cny": "6,200–62,000", "outsource_cn_pro_cny": "99,000–372,000"},
   "vo_refs": {"equity_uk_gbp_h": {"micro": 175, "indie": 200, "standard": 300, "first_hour_x2": True}, "voiceactor_sample_usd_h": 250, "min_h": 2},
   "vo_estimate": {
     "final_min_per_lang": 50.83, "acted_min_per_lang": 42.08, "both_langs_acted_min": 84.17,
     "record_ratio": 2.2, "session_h": "24–32",
     "cost_gbp_equity_indie": "4,800–6,400", "cost_usd_sample_250h": "6,000–8,000",
     "cost_cny_est": "30,000–75,000（含中英双语；假设中文 ¥300–800/成品分钟，需询价；不含买断）",
     "slice_ab": {"final_min_both": 5.6, "actors": 2, "days": "0.5–1", "cost_gbp": "400–800", "cost_usd": "500–1,000"}
   },
   "middleware": {"recommendation": "1.0 不引入（WebAudio 现网 + ≤8 流已够）；仅引擎迁移时复核 FMOD/Wwise 授权（搜索摘要：FMOD Indie 免费条件、Basic $6k；Wwise Indie <$250k 免费、Pro $8k）"}
 },

 "slice": {
   "name": "Sol 388「风墙」/ m1「第一夜·风暴前夜」/ 15:00",
   "engine_ref": "audio_state_ref.py --check：8 次转移；检查点 30/150/230/300/450/600/700/870/895 s 全过",
   "states_used": ["MENU", "CRUISE", "WATCH", "STORM", "AFTERMATH", "PAUSE"],
   "p0_no_vo": "audio:null 回退：6 段文本走现有 #toast（m10 切片 UI 不含电台）+ _chime(78,0,.221,.13) + pink 底噪 + radio('beep')",
   "p1_vo": "6 段 168 s zh/en VO（PA-102/WX-102/SIX-102/INT-102a/b/c）到货后替换 audio 字段，不改逻辑",
   "music_assets": ["slice bed/pulse/colour/theme stems（由 sol-explore 重切）", "slice_storm.ogg（30 s 风暴层 loop）", "slice_static loop"],
   "new_sfx": ["storm.watch_siren", "storm.peak_swell", "city.hum", "radio.squelch"],
   "beat_sheet": [
     {"t": "0:00–1:30", "beat": "冷启动；PA-102 车库红警（18 s）", "sound": "CRUISE 1.5 s；PA-102 audio:null（_chime+底噪+toast）；duck .45（0:40–0:58）", "state": "MENU→CRUISE"},
     {"t": "1:30–4:00", "beat": "WX-102 风墙（20 s）；第一区并网", "sound": "phase watch 1:50 → WATCH（1:50.85）；front 2:50 → STORM（2:50.87）；watch_siren；wind01 .12→.75；lowpass 20000→~11000；cue('sync')", "state": "CRUISE→WATCH→STORM"},
     {"t": "4:00–8:00", "beat": "INT-102a（20 s）+ SIX-102（75 s）+ 救援", "sound": "INT-102a 4:00–4:20；SIX-102 4:22–5:37 vo_long duck .35；peak 4:10 → peak_swell；sonar/sync/checkpoint；p_time → pulse .49→.73", "state": "STORM"},
     {"t": "8:00–11:00", "beat": "INT-102b（20 s）+ log-02 + INT-102c（15 s）", "sound": "clearing 6:00 → AFTERMATH（6:00.88）；INT-102b 8:00–8:20；INT-102c 8:20–8:35；storm 层 .37→0", "state": "AFTERMATH"},
     {"t": "11:00–14:00", "beat": "K1 预演卡；City Pulse 迷你五量表", "sound": "calm 8:40 → CRUISE（8:40.90）；colour v=.76 → .73；无新声音", "state": "CRUISE"},
     {"t": "14:00–15:00", "beat": "收班卡 + SIX-103 周伯预告（文本）", "sound": "shell.report → PAUSE（14:05.03）；淡出", "state": "PAUSE"}
   ],
   "vo_windows": {"short": [[40, 58], [110, 130], [240, 260], [480, 515]], "long": [[262, 337]]},
   "phase_changes": [[110, "watch"], [170, "front"], [250, "peak"], [360, "clearing"], [430, "aftermath"], [520, "calm"]],
   "acceptance": [
     {"id": "S-A1", "check": "JS Director = slice_trace.txt 的 8 次转移 + 9 检查点", "threshold": "8/8 + 9/9"},
     {"id": "S-A2", "check": "check.mjs slice 模式 6 新段（watch/front/peak/aftermath/six/vo）", "threshold": "peak<.8; rms>−55; muted<−66"},
     {"id": "S-A3", "check": "duck ≤.45（短）/≤.35（SIX-102）；文本与 m8 §11.2 一致，dur 对齐", "threshold": "≤100 ms"},
     {"id": "S-A4", "check": "既有段 RMS 基线 idle −22.09 / drive −20.64 / boost −17.01", "threshold": "±2 dB"},
     {"id": "S-A5", "check": "插播队列：PA-102 播完 1 s 内回 CH-03；打断条件；队列 ≤2/4", "threshold": "CDP 断言"},
     {"id": "S-A6", "check": "Σ slice stems == master", "threshold": "ΔLUFS ≤0.5; peak ≤ master+0.3"},
     {"id": "S-A7", "check": "15 min 无 clip、无 >250 ms 意外静音", "threshold": "通过"}
   ]
 },

 "tasks": [
   {"id": "A-01", "phase": "slice", "title": "AudioDirector v0（8 态 / 优先级 / 小节量化 / 6 层增益）", "size": "M", "days": 2.5, "deps": [], "files": ["src/audio/director.js(new)", "src/audio/audio.js"], "dod": "S-A1；与参考模型同构"},
   {"id": "A-02", "phase": "slice", "title": "总线扩展：voiceBus/ambBus/6 stem gain/VO duck(short/long,min)（既有链路不动）", "size": "M", "days": 1.5, "deps": ["A-01"], "files": ["src/audio/audio.js"], "dod": "S-A4；duck 读数可查"},
   {"id": "A-03", "phase": "slice", "title": "切片音乐：sol-explore 重切 4 stems + 30 s storm layer + static loop + manifest.json", "size": "M", "days": 2.5, "deps": [], "files": ["tools/sound/slice_music.py(new)", "public/assets/audio/music/slice_*.ogg", "public/assets/audio/manifest.json(new)"], "dod": "S-A6；−19.0 ±.5 LUFS"},
   {"id": "A-04", "phase": "slice", "title": "电台 v0：CH-01/02/03 队列 + audio:null 回退 + 6 段 slice-episodes.json + rsb.radio.v1", "size": "M", "days": 2.5, "deps": ["A-02"], "files": ["src/audio/radio.js(new)", "public/assets/audio/radio/slice-episodes.json(new)", "src/main.js"], "dod": "S-A3、S-A5"},
   {"id": "A-05", "phase": "slice", "title": "环境声 v0：core 家族 + zone blend", "size": "S", "days": 1.0, "deps": ["A-02"], "files": ["src/audio/ambience.js(new)"], "dod": "进 hub 1.5 s 内 amb RMS +≥3 dB"},
   {"id": "A-06", "phase": "slice", "title": "验收：check.mjs slice 模式 + tools/cdp-radio-audit.mjs", "size": "S", "days": 1.0, "deps": ["A-01..A-05"], "files": ["tools/sound/check.mjs", "tools/cdp-radio-audit.mjs(new)"], "dod": "S-A1..S-A7 全绿；shots/sound-slice.wav"},
   {"id": "A-07", "phase": "slice", "title": "整段听审与平衡", "size": "S", "days": 1.0, "deps": ["A-06"], "files": [], "dod": "无爆音/跳变/字幕错位"},
   {"id": "A-08", "phase": "act1", "title": "Director v1：三幕 act 切换 + 日初/日末 8 s 微 cue", "size": "M", "days": 4.0, "deps": ["A-01"], "files": ["src/audio/director.js", "src/audio/audio.js"], "dod": "21 日日历模拟；10 条转移逐条断言"},
   {"id": "A-09", "phase": "act1", "title": "第一幕音乐：menu_orbit / act1_afterglow(4 stems) / act1_firstlight(4 stems) + 8 stingers", "size": "L", "days": 8.0, "deps": ["A-03"], "files": ["tools/sound/music.py(new)", "public/assets/audio/music/*.ogg"], "dod": "每曲 −19.0 ±.5 LUFS；stem 求和校验；接缝无咔嗒"},
   {"id": "A-10", "phase": "act1", "title": "电台第一幕：D1–D7 的 PA/WX/SIX 21 集 + 原子音 65/语言 + OPS/WX/DISPATCH 54 模板", "size": "M", "days": 6.0, "deps": ["A-04"], "files": ["public/assets/audio/radio/episodes.json", "atoms.json", "vo/<id>.{zh,en}.ogg", "src/audio/radio.js"], "dod": "21 集 dur 轴 0 漂移；模板 0 缺字"},
   {"id": "A-11", "phase": "act1", "title": "环境声：5 家族 + 4 外环站 + city.hum 耦合 v_proxy", "size": "M", "days": 4.0, "deps": ["A-05"], "files": ["src/audio/ambience.js", "tools/sound/amb.py(new)"], "dod": "12 ZONES 归属表；切换频谱差 ≥200 Hz"},
   {"id": "A-12", "phase": "act1", "title": "电台 UI 对接：#radio-sub 数据/行为 + 余晖电台档案页数据（m10 管 DOM）", "size": "M", "days": 4.0, "deps": ["A-04"], "files": ["src/audio/radio.js", "src/ui/shell.js", "src/ui/letters.js"], "dod": "CDP：队列/回退/重听/字幕显隐；DOM 验收归 m10"},
   {"id": "A-13", "phase": "act1", "title": "QA：三幕音频 tour + 响度回归脚本", "size": "M", "days": 2.0, "deps": ["A-06"], "files": ["tools/sound/check.mjs", "tools/cdp-audio-audit.mjs"], "dod": "1 条命令全绿；录 30 s 总线 wav"},
   {"id": "A-14", "phase": "act1", "title": "第一幕听审与混音平衡", "size": "S", "days": 1.0, "deps": ["A-09..A-13"], "files": [], "dod": "听审记录 + 修正清单"},
   {"id": "A-15", "phase": "act23", "title": "第二幕音乐：act2_front(5)/act2_dustwall(4)/act2_trust(4) + 8 stingers", "size": "L", "days": 10.0, "deps": ["A-09"], "files": ["tools/sound/music.py", "public/assets/audio/music/*.ogg"], "dod": "同 A-09"},
   {"id": "A-16", "phase": "act23", "title": "第三幕音乐：act3_longnight(5)/act3_tminus(4)/act3_ascent(4)/credits(6) + 8 stingers", "size": "L", "days": 11.0, "deps": ["A-15"], "files": ["tools/sound/music.py", "public/assets/audio/music/*.ogg"], "dod": "同 A-09；credits 6 层含末句 VO"},
   {"id": "A-17", "phase": "act23", "title": "广播剧 D8–D21（63 集）+ FIN 5 + END 3 + EPI 6 = 70 集 zh/en + 录音/处理/字幕轴", "size": "L", "days": 13.0, "deps": ["A-10"], "files": ["public/assets/audio/radio/episodes.json", "vo/<id>.{zh,en}.ogg", "tools/sound/vo_master.py(new)"], "dod": "77 集齐；每集 −18 ±.5 LUFS；dur 轴 ≤100 ms"},
   {"id": "A-18", "phase": "act23", "title": "环境声：20 地标/新地图 + 6 室内 hub（混响区）+ 3 外环地貌", "size": "M", "days": 6.0, "deps": ["A-11", "m12 坐标"], "files": ["src/audio/ambience.js", "public/assets/audio/amb/*.ogg"], "dod": "地标表全覆盖；室内 reverb 可测"},
   {"id": "A-19", "phase": "act23", "title": "Rig Lab 音色：5 车型预设 + 模块声（绞盘/货舱/载客舱/维修臂/无人机坞）", "size": "M", "days": 5.0, "deps": ["m4 模块表", "A-02"], "files": ["src/audio/audio.js", "src/audio/rig.js(new)"], "dod": "5 车型基频表；绞盘音高 ∝ 负载"},
   {"id": "A-20", "phase": "act23", "title": "无障碍：单声道折叠、字幕字号/描边、警报视觉闪、色弱、800p", "size": "M", "days": 4.0, "deps": ["A-12"], "files": ["src/afterglow.css", "src/ui/*", "src/audio/audio.js"], "dod": "单声道差 ≤3 LU；字幕 ≥12 px；对比 ≥4.5"},
   {"id": "A-21", "phase": "act23", "title": "母带与 stem 求和校验（12 cues + 77 集 + amb + stingers）", "size": "M", "days": 3.0, "deps": ["A-15/16/17"], "files": ["tools/sound/master_check.py(new)"], "dod": "全部命中 loudness_targets"},
   {"id": "A-22", "phase": "act23", "title": "全量音频回归（三幕×21 日模拟 + CDP）", "size": "M", "days": 4.0, "deps": ["A-13", "A-21"], "files": ["tools/sound/check.mjs", "tools/cdp-radio-audit.mjs"], "dod": "0 失败；无 >250 ms 意外静音"},
   {"id": "A-23", "phase": "act23", "title": "本地化 QA：中英 dur/断句/锚点、UI 溢出", "size": "S", "days": 2.0, "deps": ["A-17", "A-12"], "files": ["src/i18n.js"], "dod": "77 集 zh/en dur 轴与文本一致"},
   {"id": "A-24", "phase": "act23", "title": "发布 Gate 审计：音频声明 ↔ 可执行代码逐项对齐（m16 教训）", "size": "S", "days": 1.0, "deps": ["A-22"], "files": ["docs/*"], "dod": "每条宣称有代码/测试证据；无死代码宣称"}
 ],

 "task_totals": {"count": 24, "slice": 12.0, "act1": 29.0, "act23": 59.0, "total": 100.0},

 "risks": [
   {"id": "R1", "risk": "WebAudio 节点/流膨胀 → 低配掉帧或爆音", "mitigation": "流 ≤8；只 decode ≤10 s；一次性节点 onended 断开；waveshaper 天花板 .77；check.mjs 每轮 peak<.8", "gate": "切片 15 min 无 clip；低配帧率偏差 ≤5%"},
   {"id": "R2", "risk": "分层音乐像「四条循环叠一起」", "mitigation": "每层独立谱面 + 同谱面同增益导出；每幕 1–2 个真动态 cue；盲听 A/B", "gate": "盲听 ≥6/8 认为动态版更贴合"},
   {"id": "R3", "risk": "77 集 + 双语 VO 成本/工期失控", "mitigation": "切片 audio:null 不等 VO；先录 6 段 2.8 min A/B（m8 R-10 阈值）；PA 合成；砍单顺序 CH-04→EPI→END B/C 字幕→全量无声", "gate": "切片不被 VO 阻塞；全量 VO ≤¥7.5 万"},
   {"id": "R4", "risk": "17.8 min 配乐撑 20–30 h 游玩 → 疲劳", "mitigation": "每幕 ≥2 cue + 每日微 cue + 层驱动；77 集电台 + 12 城市记忆", "gate": "3 h 连玩盲测重复感 ≤3/7"},
   {"id": "R5", "risk": "电台字幕打断驾驶 / 队列叠音 / 与 m10 UI 预算冲突", "mitigation": "1.0 不做调谐盘/不加按钮；#radio-sub 2 行 + 队列 ≤2 + dur 到点；Tab 跳过；切片 #toast 回落；字幕可关", "gate": "盲测 ≥7/8 不觉得干扰；#radio-sub 与 #context 不相交"},
   {"id": "R6", "risk": "响度/接线改动造成 1.4 验收回归", "mitigation": "新总线初始 0；既有段 ±2 dB 门；voiceBus/ambBus 直连 master；新断言单列", "gate": "check.mjs 原模式 + slice 模式双绿"},
   {"id": "R7", "risk": "纯合成音色「代码味」", "mitigation": "混响/母带提升；预算允许时 6 个关键 cue 外包实录层（§9.2 单价）；合成保版权干净", "gate": "盲测 ≥70% 选新；≥2 cue 混实录层（有预算）"},
   {"id": "R8", "risk": "口径漂移（文档 2 首 176 s / 2.4 MB / 18 MB 单语误当双语）", "mitigation": "以 measured_baseline 与本 spec 为准；manifest.json 单一声明源；CI 校验秒数/响度", "gate": "发布前自动盘点一致"},
   {"id": "R9", "risk": "AI 语音/生成式合规与演员条款", "mitigation": "主叙事实录真人；合成只用于调度原子音（回声）；不克隆真人声；合同 AI 条款", "gate": "法务清单"},
   {"id": "R10", "risk": "中英字幕/配音轴漂移", "mitigation": "两语各自 dur/时间轴；切语言重载；校验 ±100 ms", "gate": "抽检 10 集（含切片 6 段）≤100 ms"}
 ]
}

out = HERE / "audio-spec.json"
out.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote", out, out.stat().st_size, "bytes")
assert spec["task_totals"]["slice"] == sum(t["days"] for t in spec["tasks"] if t["phase"] == "slice")
assert spec["task_totals"]["act1"] == sum(t["days"] for t in spec["tasks"] if t["phase"] == "act1")
assert spec["task_totals"]["act23"] == sum(t["days"] for t in spec["tasks"] if t["phase"] == "act23")
assert spec["task_totals"]["total"] == sum(t["days"] for t in spec["tasks"])
assert sum(b["count"] for b in spec["episodes_m8"]["blocks"]) == 77
print("tasks", spec["task_totals"])
print("episodes", spec["episodes_m8"]["totals"])
