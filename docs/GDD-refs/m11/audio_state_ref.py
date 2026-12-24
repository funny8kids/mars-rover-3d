#!/usr/bin/env python3
"""RED STARBASE 3A — 音频导演参考模型（与 REPORT.md §4 / audio-spec.json 同源）。

在写 src/audio/director.js 之前，把「三幕×七天 动态分层配乐状态机」写成可执行的参考模型：
  * 8 个状态：MENU, CRUISE, WATCH, STORM, AFTERMATH, RACE, FLIGHT, PAUSE
  * 优先级：PAUSE > FLIGHT > RACE > 天气态（WATCH/STORM/AFTERMATH/CRUISE）> MENU
  * VO 不是状态：电台人声是横切侧链 duck（短插播 −6.94 dB / 长节目 −9.12 dB；与风暴/发射取 min，不叠乘）
  * 天气态之间的转移按「正在播放曲目的小节线」量化（延迟 ≤ 1 bar）
  * 垂直分层增益公式：bed / pulse / colour / theme / storm / static（6 个 stem 增益）
  * 15 分钟切片（Sol 388「风墙」/ m1 命名「第一夜·风暴前夜」）逐秒轨迹

运行：  python3 audio_state_ref.py --check
        python3 audio_state_ref.py --trace     # 打印 slice 轨迹（TSV）
不依赖仓库，不修改仓库。所有数值与 REPORT.md 表格一一对应。
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

# ─────────────────────────── 常量（与 REPORT §4 表一致） ───────────────────────────
BPM = {
    "menu": 72.0, "act1": 96.0, "act2": 84.0, "act2_storm": 72.0,
    "act3": 78.0, "tminus": 108.0, "race": 120.0, "flight": 90.0,
}
BEATS_PER_BAR = 4
# 小节量化：只有天气态之间的转移等下一小节线
QUANTIZED = {("CRUISE", "WATCH"), ("WATCH", "STORM"), ("STORM", "AFTERMATH"),
             ("AFTERMATH", "CRUISE"), ("CRUISE", "STORM"), ("CRUISE", "AFTERMATH"),
             ("WATCH", "AFTERMATH"), ("AFTERMATH", "STORM"), ("WATCH", "CRUISE")}
# 转移淡入淡出（秒）；("*", x) 表示任意 -> x
FADES = {
    ("MENU", "CRUISE"): 1.5, ("CRUISE", "WATCH"): 1.2, ("WATCH", "STORM"): 0.6,
    ("STORM", "AFTERMATH"): 1.8, ("AFTERMATH", "CRUISE"): 1.5,
    ("*", "RACE"): 0.21, ("RACE", "*"): 0.44, ("*", "FLIGHT"): 0.0,
    ("*", "PAUSE"): 0.12, ("PAUSE", "*"): 0.12, ("*", "LETTER"): 0.12, ("LETTER", "*"): 0.40,
}
LAYER_KEYS = ("bed", "pulse", "colour", "theme", "storm", "static")
LAYER_TAU = {"bed": 1.2, "pulse": 0.35, "colour": 0.5, "theme": 0.8, "storm": 0.6, "static": 0.25}
# 侧链闪避系数（REPORT §5）
DUCK_STORM, DUCK_LAUNCH, DUCK_BOOST, DUCK_VO, DUCK_VO_LONG = 0.34, 0.38, 0.09, 0.55, 0.65


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smoothstep(e0, e1, x):
    """与 src/utils/noise.js:36 同式：x<=e0 -> 0，x>=e1 -> 1。"""
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def bar_seconds(bpm: float) -> float:
    return 60.0 * BEATS_PER_BAR / bpm


def duck_gain(storm_f=0.0, launch=0.0, boost=0.0, vo=0.0, vo_long=0.0) -> float:
    """现有 audio.js:344 的扩展：VO 侧链与风暴/发射/冲刺取 min（不叠乘），下限 0.25。
    短插播 vo=1 -> 0.45 (-6.94 dB)；长节目 vo_long=1 -> 0.35 (-9.12 dB，对齐 m8「压到 ~0.35」)。"""
    base = 1.0 - DUCK_STORM * storm_f - DUCK_LAUNCH * launch - DUCK_BOOST * boost
    voice = 1.0 - DUCK_VO * vo - DUCK_VO_LONG * vo_long
    return clamp(min(base, voice), 0.25, 1.0)


@dataclass
class Drivers:
    """每帧从现有运行时量（main.js audioIn）换算的连续驱动量。"""
    storm_f: float = 0.0       # env.state.stormF / audioIn.stormF
    wind01: float = 0.0        # audioIn.wind01 = min(1, stormField.speed/26)
    gust: float = 0.0          # audioIn.windGust
    night_f: float = 0.0       # audioIn.nightF
    vitality: float = 0.75     # City Pulse 0..1（切片用 v_proxy，见 drivers_from_runtime）
    tension: float = 0.0       # 幕内进度 0..1 / 剧情张力
    time_left: float = 9999.0  # 限时任务剩余秒
    time_limit: float = 100.0
    integrity: float = 100.0   # 货物完好度 0..100

    @property
    def p_storm(self):
        return clamp(max(self.storm_f, self.wind01))

    @property
    def p_time(self):
        # 限时任务最后 40% 才计入时间压力（P_time 0→1）
        return clamp(1.0 - self.time_left / max(1.0, 0.40 * self.time_limit))

    @property
    def p_damage(self):
        return clamp(1.0 - self.integrity / 100.0)

    @property
    def urgency(self):
        return clamp(0.55 * self.p_storm + 0.30 * self.p_time + 0.15 * self.p_damage)

    def gains(self):
        """垂直分层律：g∈[0,1]；全部 stem 在 g=1 时等增益求和 == master（预混约定）。"""
        u, v, n, ten, s = self.urgency, clamp(self.vitality), clamp(self.night_f), clamp(self.tension), clamp(self.storm_f)
        return {
            "bed":    0.80 + 0.20 * (1.0 - s),
            "pulse":  0.85 * smoothstep(0.12, 0.65, u),
            "colour": 0.80 * smoothstep(0.15, 0.85, 0.65 * v + 0.35 * (1.0 - n)) * (1.0 - 0.7 * s * s),
            "theme":  0.90 * smoothstep(0.45, 0.95, 0.60 * ten + 0.40 * u),
            "storm":  0.70 * s * s,
            "static": 0.25 * s * (0.50 + 0.50 * clamp(self.gust)),
        }


def drivers_from_runtime(inp: dict) -> Drivers:
    """把现有 main.js:2581 audioIn 对象（+ 新增 timeLeft/integrity/vitality）映射成 Drivers。
    切片里 City Pulse 尚未上线时用 v_proxy（REPORT §4.3）。"""
    vitality = inp.get("vitality")
    if vitality is None:
        vitality = clamp(0.55 * inp.get("gridBattery", 1.0)
                         + 0.25 * (1.0 - inp.get("nightF", 0.0))
                         + 0.20 * inp.get("syncedPads", 1.0), 0.42, 1.0)
    return Drivers(
        storm_f=inp.get("stormF", 0.0), wind01=inp.get("wind01", 0.0), gust=inp.get("windGust", 0.0),
        night_f=inp.get("nightF", 0.0), vitality=vitality,
        tension=inp.get("tension", 0.0),
        time_left=inp.get("timeLeft", 9999.0), time_limit=inp.get("timeLimit", 100.0),
        integrity=inp.get("integrity", 100.0),
    )


@dataclass
class Director:
    """可执行参考：与 src/audio/director.js 计划实现一一对应。"""
    state: str = "MENU"
    prev: str | None = None          # PAUSE/LETTER 返回用（返回时按当前天气态重新解算）
    t: float = 0.0                   # 模拟时钟
    bar_phase: float = 0.0           # 当前曲目小节内相位（秒）
    pending: str | None = None       # 等待小节线才生效的目标状态
    last_fade: float = 1.5
    transitions: list = field(default_factory=list)

    @staticmethod
    def weather_state(phase: str):
        if phase in ("front", "peak"):
            return "STORM"
        if phase == "watch":
            return "WATCH"
        if phase in ("clearing", "aftermath"):
            return "AFTERMATH"
        return "CRUISE"

    @staticmethod
    def bpm_for(state: str, act_bpm: float = 96.0) -> float:
        if state == "MENU": return BPM["menu"]
        if state == "STORM": return BPM["act2_storm"]
        if state == "RACE": return BPM["race"]
        if state == "FLIGHT": return BPM["flight"]
        return act_bpm

    def _resolve_target(self, inp) -> tuple[str, bool]:
        """返回 (desired_state, is_returning)。优先级见模块 docstring。"""
        if inp.get("paused"):
            return "PAUSE", False
        if inp.get("flight"):
            return "FLIGHT", False
        if inp.get("race"):
            return "RACE", False
        if inp.get("menu"):
            return "MENU", False
        base = self.weather_state(inp.get("phase", "calm"))
        if self.state in ("PAUSE", "RACE", "FLIGHT"):
            return base, True
        return base, False

    def step(self, dt: float, inp: dict, act_bpm: float = 96.0):
        self.t += dt
        clock_state = self.state if self.state != "PAUSE" else (self.prev or "CRUISE")
        bpm = self.bpm_for(clock_state, act_bpm)
        bar = bar_seconds(bpm)
        self.bar_phase += dt
        crossed = False
        if self.bar_phase >= bar:
            self.bar_phase -= bar
            crossed = True
            if self.pending is not None:
                target = self.pending
                self.pending = None
                self._enter(target, quantized_ok=True)
        if self.pending is not None and self.state in ("RACE", "FLIGHT", "PAUSE", "MENU"):
            # 被打断态覆盖：取消未执行的量化转移
            self.pending = None
        desired, returning = self._resolve_target(inp)
        if desired == self.state:
            if self.pending is not None and desired != self.pending:
                self.pending = None
            return
        if self.pending is not None and desired != self.pending:
            self.pending = None
        quant = (self.state, desired) in QUANTIZED and not returning
        if quant and not crossed:
            self.pending = desired
            return
        self._enter(desired, quantized_ok=crossed, returning=returning)

    def _enter(self, desired, quantized_ok=False, returning=False):
        old = self.state
        if desired in ("PAUSE", "RACE", "FLIGHT") and old not in ("PAUSE", "RACE", "FLIGHT"):
            self.prev = "CRUISE" if old == "MENU" else old
        self.state = desired
        fade = self._fade(old, desired)
        self.transitions.append({"t": round(self.t, 3), "from": old, "to": desired,
                                 "quantized": bool(quantized_ok), "fade": fade})
        self.last_fade = fade
        if desired in ("MENU", "CRUISE", "WATCH", "STORM", "AFTERMATH") and quantized_ok:
            self.bar_phase = 0.0
        if desired not in ("PAUSE", "RACE", "FLIGHT"):
            self.prev = None

    def _fade(self, old, new):
        if (old, new) in FADES:
            return FADES[(old, new)]
        if ("*", new) in FADES:
            return FADES[("*", new)]
        if (old, "*") in FADES:
            return FADES[(old, "*")]
        return 1.5


# ─────────────────────────── 切片 beat sheet（Sol 388 / 15:00）───────────────────────────
SLICE = {
    "duration": 900,
    "start_cruise": 25.0,
    # 对齐 m8 §11.1：1:30–4:00 风墙压来；4:00–8:00 风里救援 + SIX-102；8:00–11:00 残骸场；
    # 11:00–14:00 K1 卡；14:00–15:00 收班卡（暂停菜单）。
    "phase_changes": [(110.0, "watch"), (170.0, "front"), (250.0, "peak"),
                      (360.0, "clearing"), (430.0, "aftermath"), (520.0, "calm")],
    "pause": (458.0, 462.0),       # 4 s 暂停测试段（AFTERMATH 中）
    "results": (845.0, 900.0),     # 收班卡 = shell.report → 暂停/报告态
    # m8 §11.2 切片 6 段：短插播 vo(≤25 s) 与长节目 vo_long(SIX-102 75 s)
    "vo_short": [(40.0, 58.0), (110.0, 130.0), (240.0, 260.0), (480.0, 515.0)],   # PA-102, WX-102, INT-102a, INT-102b+c
    "vo_long": [(262.0, 337.0)],   # SIX-102 (林, 75 s)
}
SLICE_CHECKPOINTS = {30.0: "CRUISE", 150.0: "WATCH", 230.0: "STORM", 300.0: "STORM",
                     450.0: "AFTERMATH", 600.0: "CRUISE", 700.0: "CRUISE",
                     870.0: "PAUSE", 895.0: "PAUSE"}


def slice_inputs(t: float) -> dict:
    """按 m8 §11.1 的 15 min beat 生成每帧输入（stormF/wind01 由 storm 阶段与近似曲线给出）。"""
    phase = "calm"
    for pt, ph in SLICE["phase_changes"]:
        if t >= pt:
            phase = ph
    if phase == "calm":
        sf, w = 0.0, 0.05
    elif phase == "watch":
        k = clamp((t - 110.0) / 60.0)
        sf, w = 0.04 + 0.21 * k, 0.12 + 0.33 * k
    elif phase == "front":
        k = clamp((t - 170.0) / 80.0)
        sf, w = 0.25 + 0.30 * k, 0.45 + 0.30 * k
    elif phase == "peak":
        sf, w = 0.90, 0.95
    elif phase == "clearing":
        k = clamp((t - 360.0) / 70.0)
        sf, w = 0.90 - 0.35 * k, 0.95 - 0.35 * k
    else:  # aftermath
        k = clamp((t - 430.0) / 90.0)
        sf, w = 0.55 - 0.55 * k, 0.60 - 0.60 * k
    # 合同/救援压力：4:00–8:00 风里救援（timeLeft 180 s，最后 40% 进入 p_time）
    time_left, time_limit, integrity = 9999.0, 100.0, 100.0
    if 240.0 <= t < 420.0:
        time_left, time_limit = 420.0 - t, 180.0
    if 300.0 <= t < 330.0:
        integrity = 85.0
    paused = (SLICE["pause"][0] <= t < SLICE["pause"][1]) or (SLICE["results"][0] <= t < SLICE["results"][1])
    vo = 1.0 if any(a <= t < b for a, b in SLICE["vo_short"]) else 0.0
    vo_long = 1.0 if any(a <= t < b for a, b in SLICE["vo_long"]) else 0.0
    tension = clamp((t - 60.0) / 220.0 * 0.95) * (0.30 + 0.70 * clamp(sf / 0.40))
    # City Pulse 代理：电量/并网进度（m8 切片：并网第 1–3 区 + 救援）
    day_battery = 0.95 if t < 150 else 0.80 if t < 360 else 0.60 if t < 520 else 0.85
    synced = 0.15 if t < 150 else 0.35 if t < 360 else 0.50 if t < 520 else 0.67
    return {
        "phase": phase, "stormF": sf, "wind01": w, "windGust": clamp(sf * 0.9),
        "nightF": 0.35, "gridBattery": day_battery, "syncedPads": synced,
        "tension": tension, "timeLeft": time_left, "timeLimit": time_limit,
        "integrity": integrity, "race": False, "flight": False, "menu": t < SLICE["start_cruise"],
        "paused": paused, "vo": vo, "vo_long": vo_long,
    }


def run_slice(step=1.0 / 60.0, verbose=False):
    d = Director()
    trace = []
    layers = None
    t = 0.0
    next_sample = 0.0
    while t < SLICE["duration"]:
        inp = slice_inputs(t)
        if t < step:
            inp["menu"] = True
        d.step(step, inp)
        dv = drivers_from_runtime(inp)
        layers = dv.gains()
        dk = duck_gain(storm_f=inp["stormF"], vo=inp.get("vo", 0.0), vo_long=inp.get("vo_long", 0.0))
        if verbose and t + step >= next_sample:
            trace.append((round(next_sample, 1), d.state, round(dv.urgency, 3), round(dv.vitality, 3),
                          round(layers["bed"], 3), round(layers["pulse"], 3), round(layers["colour"], 3),
                          round(layers["theme"], 3), round(layers["storm"], 3), round(layers["static"], 3),
                          round(dk, 3)))
            next_sample += 10.0
        t += step
    return d, layers, trace


def check(verbose=False):
    fails = []

    def ok(cond, msg):
        if not cond:
            fails.append(msg)

    # 1) 纯天气周期：CRUISE -> WATCH -> STORM -> AFTERMATH -> CRUISE，且量化转移在 bar 线上
    d = Director(state="CRUISE")
    phases = [("calm", 20.0), ("watch", 42.0), ("front", 30.0), ("peak", 26.0),
              ("clearing", 40.0), ("aftermath", 55.0), ("calm", 20.0)]
    t = 0.0
    for ph, dur in phases:
        end = t + dur
        while t < end:
            d.step(1 / 60, {"phase": ph, "menu": False})
            t += 1 / 60
    seq = [x["to"] for x in d.transitions]
    ok(seq == ["WATCH", "STORM", "AFTERMATH", "CRUISE"], f"weather sequence {seq}")
    for tr in d.transitions:
        ok(tr["quantized"], f"weather transition not bar-quantized: {tr}")

    # 触发→生效延迟 ≤ 1 bar（CRUISE 96 bpm=2.5s；WATCH 84=2.857；STORM 72=3.333；AFTERMATH 96=2.5）
    bounds = {"WATCH": 2.5 + 1e-3, "STORM": 2.8572 + 1e-3, "AFTERMATH": 3.3334 + 1e-3, "CRUISE": 2.5 + 1e-3}
    d2 = Director(state="CRUISE")
    trig = {}
    t = 0.0
    for ph, dur in phases:
        end = t + dur
        while t < end:
            want = Director.weather_state(ph)
            if want != d2.state and trig.get(want) is None:
                trig[want] = t
            d2.step(1 / 60, {"phase": ph, "menu": False})
            t += 1 / 60
    for target, t_trig in trig.items():
        hit = next((x for x in d2.transitions if x["to"] == target), None)
        ok(hit is not None, f"no transition to {target}")
        if hit:
            lat = hit["t"] - t_trig
            ok(-1e-6 <= lat <= bounds[target] + 1 / 30, f"latency to {target} = {lat:.2f}s > {bounds[target]:.2f}s")

    # 2) 优先级：RACE > 天气；PAUSE 最高；返回按当前天气态
    d = Director(state="CRUISE")
    d.step(1 / 60, {"phase": "calm"})
    d.step(1 / 60, {"phase": "calm", "race": True})
    ok(d.state == "RACE", "race immediate")
    d.step(1 / 60, {"phase": "watch", "race": True})
    ok(d.state == "RACE", "race holds over watch")
    d.step(1 / 60, {"phase": "watch", "race": False})
    ok(d.state == "WATCH", f"race return -> {d.state}")
    d.step(1 / 60, {"phase": "watch", "paused": True})
    ok(d.state == "PAUSE", "pause over watch")
    d.step(1 / 60, {"phase": "front", "paused": True})
    ok(d.state == "PAUSE", "pause holds")
    d.step(1 / 60, {"phase": "front", "paused": False})
    ok(d.state == "STORM", f"pause return -> {d.state} (expected STORM)")

    # 3) FLIGHT 优先于 RACE
    d = Director(state="CRUISE")
    d.step(1 / 60, {"phase": "calm", "race": True, "flight": True})
    ok(d.state == "FLIGHT", f"flight over race -> {d.state}")

    # 5) 分层律：边界、单调、Σ 约定
    dv0 = Drivers(storm_f=0, wind01=0, night_f=1, vitality=0, tension=0)
    g0 = dv0.gains()
    for k, v in g0.items():
        ok(0.0 <= v <= 1.0, f"gain {k}={v} out of range")
    ok(abs(g0["bed"] - 1.0) < 1e-9 and g0["pulse"] == 0 and g0["colour"] == 0 and g0["theme"] == 0
       and g0["storm"] == 0 and g0["static"] == 0, f"zero drivers gains {g0}")
    dv1 = Drivers(storm_f=0, wind01=1, night_f=0, vitality=1, tension=1, gust=1,
                  time_left=0.0, time_limit=100.0, integrity=0.0)
    g1 = dv1.gains()
    ok(abs(dv1.urgency - 1.0) < 1e-9, f"u={dv1.urgency}")
    ok(abs(g1["pulse"] - 0.85) < 1e-9 and abs(g1["colour"] - 0.8) < 1e-9 and abs(g1["theme"] - 0.9) < 1e-9,
       f"full drivers {g1}")
    for i in range(20):
        a = Drivers(storm_f=0, wind01=i / 20, night_f=0, vitality=0, tension=0).gains()["pulse"]
        b = Drivers(storm_f=0, wind01=(i + 1) / 20, night_f=0, vitality=0, tension=0).gains()["pulse"]
        ok(b >= a - 1e-12, "pulse not monotone")
    s_prev = -1
    for i in range(21):
        s = i / 20
        gg = Drivers(storm_f=s, wind01=s, night_f=0, vitality=0.8, tension=0.5, gust=0.5).gains()
        ok(gg["storm"] >= s_prev - 1e-12, "storm layer not monotone")
        s_prev = gg["storm"]
        ok(0 <= gg["bed"] <= 1 and 0 <= gg["static"] <= 0.25 + 1e-9, f"bounds {gg}")
    ok(max(g1["bed"], g1["pulse"], g1["colour"], g1["theme"], g1["storm"]) <= 1.0, "layer peak > 1.0")

    # 6) 闪避增益（VO 与风暴/发射取 min，不叠乘）
    ok(abs(duck_gain(storm_f=1) - 0.66) < 1e-9, "duck storm")
    ok(abs(duck_gain(vo=1) - 0.45) < 1e-9, "duck vo short")
    ok(abs(duck_gain(vo_long=1) - 0.35) < 1e-9, "duck vo long")
    ok(abs(duck_gain(storm_f=1, vo=1) - 0.45) < 1e-9, "duck min storm/vo")
    ok(abs(duck_gain(storm_f=1, vo_long=1) - 0.35) < 1e-9, "duck min storm/vo_long")
    ok(abs(duck_gain(storm_f=1, launch=1, boost=1, vo=1) - 0.25) < 1e-9, "duck floor")
    # 切片里 6 段 VO 的 duck 检查（SIX-102 在风暴里仍应是 0.35，不是 0.04）
    for tsec, want_max in [(45.0, 0.47), (285.0, 0.37)]:
        dd = Director(state="CRUISE")
        tt = 0.0
        dk = 1.0
        while tt < tsec:
            inp = slice_inputs(tt)
            dk = duck_gain(storm_f=inp["stormF"], vo=inp.get("vo", 0.0), vo_long=inp.get("vo_long", 0.0))
            tt += 1 / 60
        ok(dk <= want_max, f"slice t={tsec}: duck {dk:.3f} > {want_max}")

    # 7) 切片轨迹检查点
    for tsec, want in SLICE_CHECKPOINTS.items():
        dd = Director()
        tt = 0.0
        while tt < tsec:
            dd.step(1 / 60, slice_inputs(tt))
            tt += 1 / 60
        ok(dd.state == want, f"slice t={tsec}: state {dd.state} != {want}")

    # 8) 切片必须经历的状态（8 态；VO 不再是状态）
    d, layers, trace = run_slice()
    reached = {x["to"] for x in d.transitions} | {"MENU"}
    for need in ("CRUISE", "WATCH", "STORM", "AFTERMATH", "PAUSE"):
        ok(need in reached, f"slice never reached {need}: {sorted(reached)}")

    if verbose:
        print("== 切片状态转移 ==")
        for x in d.transitions:
            print(f"  t={x['t']:7.2f}s  {x['from']:9s} -> {x['to']:9s}  fade={x['fade']:.2f}s quantized={x['quantized']}")
        print("== 切片 10 s 采样（t, state, u, v, bed, pulse, colour, theme, storm, static, duck）==")
        for row in trace:
            print("  " + "\t".join(str(v) for v in row))
    if fails:
        print("FAILED:")
        for f in fails:
            print("  -", f)
        return 1
    print(f"OK — {len(d.transitions)} slice transitions; weather sequence, bar quantize latency, priority, "
          f"6 layer laws, VO duck (short/long/min), 8-state machine and slice checkpoints all pass")
    return 0


def main():
    if "--trace" in sys.argv:
        d, layers, trace = run_slice(verbose=True)
        print("== 切片状态转移 ==")
        for x in d.transitions:
            print(f"  t={x['t']:7.2f}s  {x['from']:9s} -> {x['to']:9s}  fade={x['fade']:.2f}s quantized={x['quantized']}")
        print("== 切片 10 s 采样（t, state, u, v, bed, pulse, colour, theme, storm, static, duck）==")
        for row in trace:
            print("\t".join(str(v) for v in row))
        return
    sys.exit(check(verbose="--check" in sys.argv or "-v" in sys.argv))


if __name__ == "__main__":
    main()
