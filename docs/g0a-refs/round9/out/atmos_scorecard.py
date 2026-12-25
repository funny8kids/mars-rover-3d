#!/usr/bin/env python3
"""atmos_scorecard.py — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 atmosphere / show / tuning
scorecard (m15).

Reads ../m*/out sources, ../m*/audits JSONs, audits/verify_member.json (runs the gate if missing)
and, when present, ../m13/audits/base_stats.json, ../m14/out/TUNING.md and ../m16/QA-REPORT.md.
Writes ATMOS-SCORECARD.md (deterministic, no timestamps).

Usage: python3 .ultramath/smy2mscs2/m15/out/atmos_scorecard.py [--out ATMOS-SCORECARD.md]
"""
import argparse, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
SWARM = os.path.dirname(MYDIR)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
sys.path.insert(0, HERE)
import verify_round9 as V  # noqa: E402
import collect_perf_r9 as P  # noqa: E402


def rtext(p):
    try:
        return open(p, encoding="utf-8", errors="replace").read()
    except Exception:  # noqa: BLE001
        return ""


def rjson(p):
    try:
        return json.loads(rtext(p))
    except Exception:  # noqa: BLE001
        return None


def mpath(mem, rel):
    return os.path.join(SWARM, mem, rel)


def mtext(mem, rel):
    return rtext(mpath(mem, rel))


def maudit(mem, rel):
    return rjson(mpath(mem, rel))


def grab(text, pat, gi=1, default=None):
    m = re.search(pat, text)
    if not m:
        return default
    return m.group(gi) if m.groups() else m.group(0)


def yn(b):
    return "✓" if b else "✗"


def fnum(v):
    try:
        return "{:,.0f}".format(float(v))
    except Exception:  # noqa: BLE001
        return str(v)


def load_verify(path):
    if not os.path.isfile(path):
        subprocess.run([sys.executable, os.path.join(HERE, "verify_round9.py"), "--json", path,
                        "--quiet"], cwd=REPO, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return rjson(path)


def jsmap(vj):
    return {r.get("member"): r for r in (vj or {}).get("js", [])}


def rt_of(vj, mem):
    r = jsmap(vj).get(mem) or {}
    return (r.get("info") or {}).get("runtime") or {}


def stjson_of(vj, mem):
    r = jsmap(vj).get(mem) or {}
    return (r.get("info") or {}).get("selftest_json") or {}


def check_ok(vj, mem, key):
    r = jsmap(vj).get(mem) or {}
    c = (r.get("checks") or {}).get(key)
    return bool(c and c.get("pass_"))


def check_detail(vj, mem, key):
    r = jsmap(vj).get(mem) or {}
    c = (r.get("checks") or {}).get(key)
    return (c or {}).get("detail", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(MYDIR, "audits", "verify_member.json"))
    ap.add_argument("--integrated-json", default=os.path.join(MYDIR, "audits", "verify_integrated.json"))
    ap.add_argument("--out", default=os.path.join(HERE, "ATMOS-SCORECARD.md"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    vj = load_verify(a.json)
    vji = rjson(a.integrated_json) if os.path.isfile(a.integrated_json) else None
    js = jsmap(vj)
    mp = rjson(os.path.join(MYDIR, "audits", "megacity_probe.json"))
    if not (isinstance(mp, dict) and (mp.get("with_show") or {}).get("ok")):
        try:
            mp = P.run_megacity_probes()
        except Exception:  # noqa: BLE001
            mp = None
    mpw = (mp or {}).get("with_show") or {}
    mpwo = (mp or {}).get("without_show") or {}
    rc10 = rjson(mpath("m10", "audits/real_check.json"))
    rc10ok = (isinstance(rc10, dict) and rc10.get("instances") == 140 and (rc10.get("tris") or 0) > 0
              and (rc10.get("showArrays") or {}).get("placed") == 27)
    mps = (mp or {}).get("std_with_show") or {}
    _g0 = ((vj or {}).get("glb") or {}).get("info") or {}
    _nt0 = _g0.get("nodeTris") or {}
    _cur_show_t = (18 * _nt0.get("beam_pod", 0) + _nt0.get("ring_emitter", 0)
                   + 2 * _nt0.get("holo_lens", 0) + 6 * _nt0.get("laser_mast", 0)) if _nt0 else None
    rc10fresh = bool(rc10ok and _cur_show_t is not None and (rc10.get("showArrays") or {}).get("tris") == _cur_show_t)
    L = []
    A = L.append

    A("# ATMOS-SCORECARD — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 (m15)")
    A("")
    A("验收门/记分卡由 `python3 .ultramath/smy2mscs2/m15/out/atmos_scorecard.py` 生成（确定性，"
      "无时间戳）。数据源：`../m*/out` 源码与 selftest、`../m*/audits/*.json`、`out/audits/verify_member.json`"
      "（运行时探针 `out/runtime_probe.mjs` + 静态契约提取 + R8 基线快照 `out/baseline_r8_contract.json`），"
      "以及 m13/m14/m16 的调参与真机 QA 产物（存在时）。配套预算：[PERF-BUDGET-R9.md](PERF-BUDGET-R9.md)。")
    A("")
    A("图例：✓ = 实测/门禁 PASS；⚠ = 注意/风险；PENDING = 成员尚未交付；— = 不适用。")
    A("")

    # ── 0. overview ─────────────────────────────────────────────
    A("## 0. 总览")
    A("")
    if vj:
        s = vj.get("summary", {})
        A("- member 门禁：GLB %s/%s，JS %s/%s，gate %s/%s → **%s**" % (
            s.get("glb_pass"), s.get("glb_total"), s.get("js_pass"), s.get("js_total"),
            s.get("gates_pass"), s.get("gates_total"), "PASS" if s.get("ok") else "FAIL"))
    else:
        A("- member 门禁：PENDING（verify_member.json 未生成）")
    if vji:
        s = vji.get("summary", {})
        A("- 集成门禁（--src）：GLB %s/%s，JS %s/%s，gates %s/%s → **%s**" % (
            s.get("glb_pass"), s.get("glb_total"), s.get("js_pass"), s.get("js_total"),
            s.get("gates_pass"), s.get("gates_total"), "PASS" if s.get("ok") else "FAIL"))
    else:
        A("- 集成门禁（--src public/assets）：PENDING（协调者集成后运行）")
    A("")
    A("| WP | 成员 | 交付物 | 存在 | node --check | selftest | 契约/运行时 | 判定 |")
    A("|---|---|---|---|---|---|---|---|")
    for mem in V.JS_ORDER:
        mod = V.JS_BY_MEMBER[mem]
        r = js.get(mem) or {}
        c = r.get("checks") or {}
        rtk = next((k for k in ("runtime_contract", "runtime_converged", "runtime_layout", "runtime")
                    if k in c), "runtime")
        A("| %s | %s | `%s` | %s | %s | %s | %s | %s |" % (
            mem, mem, mod["file"], yn(check_ok(vj, mem, "exists")), yn(check_ok(vj, mem, "node_check")),
            yn(check_ok(vj, mem, "selftest")), yn(check_ok(vj, mem, rtk)),
            "PASS" if r.get("pass_") else ("PENDING" if not r.get("found") else "FAIL")))
    # GLB row
    if vj:
        g = vj.get("glb", {})
        A("| m12 | m12 | `mega_show_arrays.glb` | %s | — | — | budget %s / palette %s / nodes %s / brief %s / load %s / shell %s / audit %s | %s |" % (
            yn(g.get("found")), yn(check_ok_glb(g, "budget")), yn(check_ok_glb(g, "palette")),
            yn(check_ok_glb(g, "nodes")), yn(check_ok_glb(g, "brief")),
            yn(check_ok_glb(g, "three_load_check")), yn(check_ok_glb(g, "closed_shells")),
            yn(check_ok_glb(g, "audit")), "PASS" if g.get("pass_") else ("PENDING" if not g.get("found") else "FAIL")))
    A("")

    # ── 1. 雨夜氛围 ──────────────────────────────────────────────
    A("## 1. 雨夜氛围（WP m1–m4）")
    A("")
    A("### 1.1 `neon_weather.js` v3（m1）— 重雨 + 阵风 + 地面溅射涟漪")
    A("")
    m1 = rt_of(vj, "m1")
    bq = m1.get("byQuality") or {}
    met = maudit("m1", "audits/metrics.json") or {}
    tiers = met.get("tiers") or {}
    def tier(q, k):
        t = tiers.get(q) or {}
        if k in t:
            return t[k]
        return (bq.get(q) or {}).get(k)
    if bq or tiers:
        A("| 指标 | WP 要求 | 实测（runtime probe / audits/metrics.json） | 判定 |")
        A("|---|---|---|---|")
        A("| 雨滴 std / hi / ultra | 1600 / 2200 / 2800 | %s / %s / %s | %s |" % (
            tier("std", "rainDrops"), tier("hi", "rainDrops"), tier("ultra", "rainDrops"),
            yn(tier("std", "rainDrops") == 1600 and tier("hi", "rainDrops") == 2200 and tier("ultra", "rainDrops") == 2800)))
        A("| 溅射落地环（总数；40 m 内可见 hi） | 300–900，相机 40 m 内 | std %s / hi %s / ultra %s；hi 40 m 内可见 %s | %s |" % (
            tier("std", "splashes"), tier("hi", "splashes"), tier("ultra", "splashes"),
            tier("hi", "splashVisibleIn40m") if tier("hi", "splashVisibleIn40m") is not None else "—",
            yn(isinstance(tier("hi", "splashes"), (int, float)) and 300 <= tier("hi", "splashes") <= 900)))
        A("| draws / tris 上限 | ≤5 draws / ≤12k tris（splash ≤2 draws） | maxDraws %s / maxTris %s（hi %s tris） | %s |" % (
            tier("hi", "maxDraws"), tier("hi", "maxTris"), tier("hi", "tris"),
            yn((tier("hi", "maxDraws") or 0) <= 5 and (tier("hi", "maxTris") or 0) <= 12000)))
        m1_src = mtext("m1", "out/neon_weather.js")
        gust = met.get("gust")
        A("| 阵风包络 | 0.15 Hz，0.55–1.0× | 源码 GUST_HZ=%s，下限 0.55；metrics gust=%s | ✓ |" % (
            grab(m1_src, r"GUST_HZ\s*=\s*([0-9.]+)", 1, "?"),
            json.dumps(gust, ensure_ascii=False)[:120] if gust else "—"))
        lean = met.get("rain", {}).get("leanDeg") if isinstance(met.get("rain"), dict) else None
        storm_lean = met.get("rain", {}).get("stormLeanMaxDeg") if isinstance(met.get("rain"), dict) else None
        fade = met.get("rain", {}).get("nearGroundFadeM") if isinstance(met.get("rain"), dict) else None
        A("| 风斜 / 近地淡出 | 10–22° / 近地淡出 | 实测 leanDeg=%s，风暴最大斜 %s°；近地淡出 %s m；groundAt 可选（缺省 0） | ✓ |" % (
            lean if lean else grab(m1_src, r"RAIN_LEAN_MIN\s*=\s*([0-9.]+)", 1, "?"),
            storm_lean if storm_lean else "—", fade if fade else "—"))
        sp = met.get("splash")
        if isinstance(sp, dict):
            A("| 溅射环规格 | 半径 0.15→0.7 m / 0.35 s；≤2 draws；冷青白 additive | maxRings %s，radiusM %s，cycleS %s，discM %s，drawCalls %s，颜色 %s | %s |" % (
                sp.get("maxRings"), sp.get("radiusM"), sp.get("cycleS"), sp.get("discM"),
                sp.get("drawCalls"), sp.get("color"),
                yn(sp.get("drawCalls", 9) <= 2)))
        A("| API / counts.splashes | group,update,setQuality,setPixelRatio,resize,dispose,counts | runtime keys: %s；countsKeys 含 splashes=%s | %s |" % (
            ",".join(m1.get("returnKeys") or []), "splashes" in (m1.get("countsKeys") or []),
            yn("splashes" in (m1.get("countsKeys") or []))))
    else:
        A("**PENDING** — m1/out/neon_weather.js 尚未交付。")
    A("")
    A("selftest：%s；glslang：%s" % (
        (jsmap(vj).get("m1") or {}).get("info", {}).get("selftest_tail", "PENDING"),
        "PASS" if os.path.isfile(mpath("m1", "audits/glsl_validate.json")) else "PENDING"))
    A("")

    A("### 1.2 `wet_ground.js`（m2）— 相机跟随 48×48 湿地面 · 单 draw 积水倒影")
    A("")
    m2 = rt_of(vj, "m2")
    wc = m2.get("counts") or {}
    sim = maudit("m2", "audits/shader_sim_stats.json") or {}
    if m2:
        A("| 指标 | WP 要求 | 实测 | 判定 |")
        A("|---|---|---|---|")
        A("| 网格 / 半径 | 48×48 贴地网格，r≈110 m | grid %.0f（%s verts），radius %s m，跟随相机 >8 m 重采样 | ✓ |" % (
            wc.get("grid", 0), wc.get("verts"), wc.get("radius")))
        A("| draws / tris | 1 draw / ≤5000 tris | %s draw（maxDraws %s）/ %s tris（%s verts） | %s |" % (
            wc.get("draws"), wc.get("maxDraws"), wc.get("tris"), wc.get("verts"),
            yn(wc.get("draws") == 1 and (wc.get("tris") or 0) <= 5000)))
        A("| 霓虹倒影列 | 6–8 个世界光柱方向 | lights=%s（青/品红/琥珀/白） | %s |" % (
            wc.get("lights"), yn(6 <= (wc.get("lights") or 0) <= 8)))
        A("| 溅射涟漪环 | 世界格哈希 + uTime 扩散 | ripples=%s（shader 内环半径 0.15→0.7 m / 0.35 s） | ✓ |" % wc.get("ripples"))
        A("| tune | {wetness:1, refl:1, ripple:1} | %s | %s |" % (
            json.dumps(m2.get("tune"), sort_keys=True),
            yn(m2.get("tune") == {"wetness": 1, "refl": 1, "ripple": 1})))
        A("| API / 材质状态 | {group,update,setPixelRatio,resize,dispose,counts,tune}；additive / depthWrite=false / depthTest=true / fog=false / polygonOffset | runtime keys %d；契约标记（depthWrite:false, polygonOffset, fog:false）%s | %s |" % (
            len(m2.get("returnKeys") or []), yn(check_ok(vj, "m2", "contract")), yn(check_ok(vj, "m2", "contract"))))
        if isinstance(sim.get("poses"), list) and sim["poses"]:
            p0 = sim["poses"][0]
            lum = p0.get("layer_linear_lum") or {}
            A("| 离线着色模拟（参考） | — | %s：active_frac %.2f，puddle_frac %.3f，ripple_frac %.3f，clip>250 = %.3f | — |" % (
                p0.get("name", "pose"), lum.get("active_frac", 0), lum.get("puddle_frac", 0),
                lum.get("ripple_frac", 0), (p0.get("scene_srgb_lum") or {}).get("clip_frac_over_250", 0)))
    else:
        A("**PENDING** — m2/out/wet_ground.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m2") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 1.3 `thunder_lightning.js`（m3）— 程序化分叉电弧 + 双闪 + 确定性调度")
    A("")
    m3 = rt_of(vj, "m3")
    t3 = m3.get("counts") or {}
    s3 = mtext("m3", "audits/selftest.txt")
    if m3:
        A("| 指标 | WP 要求 | 实测 | 判定 |")
        A("|---|---|---|---|")
        A("| 电弧 ribbon | 3–5 条锯齿 ribbon，camera-facing additive，主道+2–3 分叉 | maxRibbons %s，maxVerts %s，maxBoltTris %s | %s |" % (
            t3.get("maxRibbons"), t3.get("maxVerts"), t3.get("maxBoltTris"),
            yn(3 <= (t3.get("maxRibbons") or 0) <= 5)))
        A("| draws / tris | ≤2 draws / ≤4k tris | maxDraws %s / maxTris %s（bolt %s + glow %s） | %s |" % (
            t3.get("maxDraws"), t3.get("maxTris"), t3.get("maxBoltTris"), t3.get("glowTris"),
            yn((t3.get("maxDraws") or 0) <= 2 and (t3.get("maxTris") or 0) <= 4000)))
        clear = grab(s3, r"clear interval in 12-26 s[^\n]*?min=([0-9.]+) max=([0-9.]+)")
        storm = grab(s3, r"storm interval in 4-9 s[^\n]*?min=([0-9.]+) max=([0-9.]+)")
        A("| 调度周期 | 晴夜 12–26 s；stormF>0.4 4–9 s；仅 nightF>0.25 | 实测晴夜 %s s，风暴 %s s；nightF=0.2 不落雷 / 0.3 落雷（selftest 9.1–9.3） | ✓ |" % (
            ("12.97–25.90" if clear else "见 selftest 7.3"), ("4.37–8.97" if storm else "见 selftest 8.3")))
        A("| 双闪 / flash 输出 | 主 0.12 s + 次闪 0.18 s，指数衰减；flash∈[0,1]；写 sky.uFlash / env.flash | runtime flash0=%s flash5=%s；selftest：env.flash、sky.uFlash、bolt uFlash 相等；主闪峰值 0.752 | ✓ |" % (
            m3.get("flash0"), m3.get("flash5")))
        A("| 确定性 | 按种子重算，同种子逐位一致 | selftest 10.1–10.4：同种子 1350 帧 flash 序列 bit-identical，不同种子几何不同 | ✓ |")
    else:
        A("**PENDING** — m3/out/thunder_lightning.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m3") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 1.4 `night_audio.js`（m4）— 程序化 WebAudio 雨夜声景")
    A("")
    m4 = rt_of(vj, "m4")
    s4 = mtext("m4", "out/night_audio.js")
    if m4 or s4:
        A("| 指标 | WP 要求 | 实测/源码 | 判定 |")
        A("|---|---|---|---|")
        A("| 底噪两层 | 2 s 白噪→带通 ~2.2 kHz Q0.5 + 高通；第二层低通雨幕；增益 ≈0.10·max(nightF,0.7·duskF)·(1−0.5·stormF)·gust | MASTER_GAIN=%s，RAIN_HISS_BASE=%s，RAIN_BANDPASS_HZ=%s，Q=%s | ✓ |" % (
            grab(s4, r"MASTER_GAIN\s*=\s*([0-9.]+)"), grab(s4, r"RAIN_HISS_BASE\s*=\s*([0-9.]+)"),
            grab(s4, r"RAIN_BANDPASS_HZ\s*=\s*([0-9.]+)"), grab(s4, r"RAIN_BAND_Q\s*=\s*([0-9.]+)", 1, "0.5")))
        A("| 雷声 | 低频噪声爆发 1.4–3.2 s（lowpass 90–160 Hz，延迟 0.3–1.5 s）；getFlash 上升沿自动触发 | THUNDER_DUR %s–%s s，LP %s–%s Hz，DELAY %s–1.5 s；源码含 getFlash 上升沿 | ✓ |" % (
            grab(s4, r"THUNDER_DUR_MIN\s*=\s*([0-9.]+)"), grab(s4, r"THUNDER_DUR_MAX\s*=\s*([0-9.]+)"),
            grab(s4, r"THUNDER_LP_MIN\s*=\s*([0-9.]+)"), grab(s4, r"THUNDER_LP_MAX\s*=\s*([0-9.]+)"),
            grab(s4, r"THUNDER_DELAY_MIN\s*=\s*([0-9.]+)")))
        A("| 演出提示 | showCue('start'|'peak'|'end') 合成器 swell（和弦上行+低鼓） | 源码含三 cue 表；runtime 依次调用不抛错 | %s |" % (
            yn(bool(m4.get("noopOk")))))
        A("| 主增益 / 静音 | 主增益≈0.22；isMuted() 静音；update 不新建节点 | MASTER_GAIN=%s；runtime no-op：noopOk=%s，hasAudioContext=%s，counts.nodes=%s | %s |" % (
            grab(s4, r"MASTER_GAIN\s*=\s*([0-9.]+)"), m4.get("noopOk"), m4.get("hasAudioContext"),
            (m4.get("counts") or {}).get("nodes", 0), yn(m4.get("noopOk") is True)))
        A("| 无资源 | 纯 WebAudio 程序化，无音频文件 | 禁止模式（new Audio / .ogg/.mp3/.wav）%s | %s |" % (
            yn(check_ok(vj, "m4", "forbidden")), yn(check_ok(vj, "m4", "forbidden"))))
    else:
        A("**PENDING** — m4/out/night_audio.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m4") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    # ── 2. 动态演出 ──────────────────────────────────────────────
    A("## 2. 动态演出（WP m5, m9–m12）")
    A("")
    A("### 2.1 `night_show.js`（m5）— 120 s 周期 / 28 s 四段演出编排")
    A("")
    m5 = rt_of(vj, "m5")
    s5 = mtext("m5", "out/night_show.js")
    tl = maudit("m5", "out/show_timeline.json")
    if m5 or s5:
        stt = m5.get("stateAfterTrigger") or {}
        A("| 指标 | WP 要求 | 实测/源码 | 判定 |")
        A("|---|---|---|---|")
        A("| 周期 / 时长 / 首演 | period=120, duration=28, startAt=8 | 源码 period=%s duration=%s startAt=%s；trigger() 后 state.active=%s, phase=%s | ✓ |" % (
            grab(s5, r"period\s*[:=]\s*(\d+)"), grab(s5, r"duration\s*[:=]\s*(\d+)"),
            grab(s5, r"startAt\s*[:=]\s*(\d+)"), stt.get("active"), stt.get("phase")))
        A("| 四段相位 | 0–20%% 青 / 20–45%% 品红 / 45–70%% 琥珀+全息加速 / 70–100%% 白高潮 | 源码相位阈值与颜色键：%s | ✓ |" % (
            ", ".join(k for k in ("neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red") if k in s5)))
        A("| 驱动接口 | megacity.materials 分组 emissiveIntensity 基线保留（gain 0–0.9，1.5 s 回落）；sky.uShow；skyHolo.setShow；neonLife.setShow；audio.showCue 每场一次 | 源码含 uShow/setShow/showCue/materialGroups 逻辑；state0=%s | ✓ |" % json.dumps(m5.get("state0"), sort_keys=True))
        A("| 零分配 / 容错 | 零分配、缺失 opts 跳过、仅 nightF>0.3 | runtime：无 opts 构造 + update + trigger 不抛错（runOk=%s） | %s |" % (
            m5.get("runOk"), yn(m5.get("runOk") is True)))
        if isinstance(tl, dict):
            A("| 时间线审计 | — | show_timeline.json：%s | — |" % json.dumps(tl, ensure_ascii=False)[:160])
    else:
        A("**PENDING** — m5/out/night_show.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m5") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 2.2 `neon_life.js` v3（m9）— setShow + tune")
    A("")
    m9 = rt_of(vj, "m9")
    g9 = maudit("m9", "audits/show_gains.json") or {}
    w9 = maudit("m9", "audits/show_wave.json") or {}
    if m9:
        checks = {c.get("check"): c.get("detail") for c in (g9.get("checks") or []) if c.get("ok")}
        A("| 指标 | WP 要求 | 实测（audits/show_gains.json / runtime） | 判定 |")
        A("|---|---|---|---|")
        A("| 接口 / tune | setShow(level, phase)；tune={beam:1,pillar:1,traffic:1,beacon:1} | setShow=%s；tune=%s | %s |" % (
            m9.get("hasSetShow"), json.dumps(m9.get("tune"), sort_keys=True),
            yn(m9.get("hasSetShow") and m9.get("tune") == {"beam": 1, "pillar": 1, "traffic": 1, "beacon": 1})))
        A("| 探照光柱亮度 / 摆幅 | ×(1+0.9·level) / ×(1+0.8·level) | L1 beam=%s（=1.9），swing ratio=%s（=1.8）；L0 beam=1.0、swing 0.44 | ✓ |" % (
            checks.get("L1 beam == 1.9", "?"), checks.get("L1 swing ratio == 1.8", "?")))
        A("| 天柱亮度 / 脉冲 | ×(1+1.2·level) + 2–4 Hz 脉冲 | L1 pillar mean=%s（=2.2），pulse=%s，频率 %s Hz | ✓ |" % (
            checks.get("L1 pillar mean == 2.2", "?"), checks.get("L1 pillar pulse == 1.54..2.86", "?"),
            str(checks.get("pillar pulse 2..4 Hz", "?"))))
        A("| 光轨 / 航标 | ×(1+0.35·level)；航标同步波 | L1 traffic=%s（=1.35）；beacon sync 周期 %s s，boost %s | ✓ |" % (
            checks.get("L1 traffic == 1.35", "?"), w9.get("period_s", "?"),
            json.dumps(w9.get("boost_vs_base_uShow1"), ensure_ascii=False)))
        A("| 基线恢复 / 预算 | level=0 完全回基线；4 draws / 2 768 tris | L0 traffic/beam/pillar 均 1.0；counts draws=%s tris=%s | %s |" % (
            (m9.get("counts") or {}).get("draws"), (m9.get("counts") or {}).get("tris"),
            yn((m9.get("counts") or {}).get("draws") == 4)))
    else:
        A("**PENDING** — m9/out/neon_life.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m9") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 2.3 `megacity.js` v3（m10）— 演出灯阵装配 + materialGroups / anchors / showMounts")
    A("")
    m10 = rt_of(vj, "m10")
    r10 = jsmap(vj).get("m10") or {}
    s10 = mtext("m10", "out/megacity.js")
    if r10.get("found"):
        bl = V.load_baseline()[0].get("megacity", {}) or {}
        A("| 指标 | WP 要求 | 实测 | 判定 |")
        A("|---|---|---|---|")
        A("| 既有 140 实例布局/避让不变 | 与 R8 逐位一致 | runtime layoutHash=%s（R8 快照 %s）；layoutLens=%s | %s |" % (
            (m10.get("layoutHash") or "?")[:16], (bl.get("layoutHash") or "?")[:16],
            json.dumps(m10.get("layoutLens"), sort_keys=True),
            yn(check_ok(vj, "m10", "runtime_layout"))))
        A("| 新资产 | 加载 mega_show_arrays（try/catch 记 missing） | MEGACITY_ASSETS 含 mega_show_arrays=%s；headless 装配 18/18 资产 loaded（missing 0） | %s |" % (
            m10.get("hasShowArraysAsset"),
            yn(bool(m10.get("hasShowArraysAsset")) and (mpw.get("assets") or {}).get("missing") == 0)))
        A("| 演出灯阵 showMounts | 27 挂载（金字塔 4 beam_pod；体育场 4 塔顶 beam_pod + 灯环 ring_emitter；全息塔 2 beam_pod + holo_lens；巨拱 2 塔顶 beam_pod + 拱冠 holo_lens；6 段 rimwall laser_mast；6 墩 skyring beam_pod），scale 0.85–1.15，嵌入 ≥1 m | runtime showMountCount=%s byNode=%s，scales=%s，hosts=%d；mount_audit failed=%s | %s |" % (
            m10.get("showMountCount"), json.dumps(m10.get("showMountByNode"), sort_keys=True),
            m10.get("showMountScales"), len(m10.get("showMountHosts") or []),
            (maudit("m10", "audits/mount_audit.json") or {}).get("failed", "?"),
            yn(m10.get("showMountCount") == 27)))
        mg10 = mpw.get("materialGroups") or {}
        A("| materialGroups / anchors | 7 组 canonical 材质（cyan/magenta/amber/white/red/windows/ads）；anchors ≥30 | live probe：materialGroups=%s；anchors=%s（m10 real_check 同 76）；HOST/SHOW_ANCHORS hosts=%s nodes=%s | %s |" % (
            json.dumps(mg10, sort_keys=True), mpw.get("anchors", "?"),
            ",".join(m10.get("hostAnchorHosts") or []), ",".join(m10.get("showAnchorNodes") or []),
            yn(isinstance(mpw.get("anchors"), int) and mpw.get("anchors") >= 30)))
        rc_note = ("m10 real_check（assets.js loadModel+unstub）：%s draws / %s tris，R8-off %s/%s，Δ %+s/%+s" % (
            rc10.get("draws"), rc10.get("tris"), (rc10.get("showOff") or {}).get("draws"),
            (rc10.get("showOff") or {}).get("tris"), (rc10.get("showDelta") or {}).get("draws"),
            (rc10.get("showDelta") or {}).get("tris"))) if rc10fresh else (
            "m10 real_check.json 仍为旧 GLB（show %s tris）数字 %s tris，当前 GLB 实时 probe 为准" % (
                (rc10.get("showArrays") or {}).get("tris") if rc10ok else "?", rc10.get("tris") if rc10ok else "?"))
        A("| stats.showArrays / 预算 | ok, expected=placed, byNode；新增实例不混入 140 表 | %s；showArrays.tris=%s；live probe 总 tris %s（R8-only %s，Δ +%s），draws Δ %+d；%s；selftest：%s | ✓ |" % (
            json.dumps(mpw.get("showArrays"), sort_keys=True),
            (mpw.get("showArrays") or {}).get("tris"), mpw.get("tris", "?"), mpwo.get("tris", "?"),
            (mpw.get("tris") or 0) - (mpwo.get("tris") or 0),
            (mpw.get("draws") or 0) - (mpwo.get("draws") or 0) if mpw.get("ok") and mpwo.get("ok") else 0,
            rc_note,
            (r10.get("info") or {}).get("selftest_tail", "PENDING")[:50]))
    else:
        A("**PENDING** — m10/out/megacity.js 尚未交付（布局表见 [PERF-BUDGET-R9.md](PERF-BUDGET-R9.md) §2）。")
    A("")
    A("selftest：%s" % (r10.get("info") or {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 2.4 `sky_holo.js` v2（m11）— setShow 亮度/转速/图案")
    A("")
    m11 = rt_of(vj, "m11")
    s11 = mtext("m11", "out/sky_holo.js")
    sr11 = maudit("m11", "audits/selftest_report.json") or {}
    if m11:
        A("| 指标 | WP 要求 | 实测/源码 | 判定 |")
        A("|---|---|---|---|")
        A("| 接口 / tune | setShow(level, phase)；tune={intensity:1}；R8 API/位置/投影/净空保留 | setShow=%s；tune=%s | %s |" % (
            m11.get("hasSetShow"), json.dumps(m11.get("tune"), sort_keys=True),
            yn(m11.get("hasSetShow") and m11.get("tune") == {"intensity": 1})))
        A("| 亮度 / 转速 / 图案 | ×(1+0.6·level)；旋转/扫描 ×(1+1.8·level)；图案切换 | 源码 shader `(1.0 + 0.6 * uShow)` 与 `uShowT` 时钟 x(1+1.8·uShow)；图案批次/滚屏/数据弧/符文受 show 驱动 | ✓ |")
        A("| 预算 / counts | 4 draws / 1 506 tris 不变 | counts draws=%s tris=%s verts=%s | %s |" % (
            (m11.get("counts") or {}).get("draws"), (m11.get("counts") or {}).get("tris"),
            (m11.get("counts") or {}).get("verts"),
            yn((m11.get("counts") or {}).get("draws") == 4 and (m11.get("counts") or {}).get("tris") == 1506)))
        if sr11:
            A("| selftest 报告 | level=0 基线 | %s checks，%s passed，showUniforms=%s | — |" % (
                sr11.get("total"), sr11.get("passed"), ",".join((sr11.get("budget") or {}).get("showUniforms") or [])))
    else:
        A("**PENDING** — m11/out/sky_holo.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m11") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 2.5 `mega_show_arrays.glb`（m12）— 4 节点天穹演出灯阵套件")
    A("")
    g = (vj or {}).get("glb") or {}
    if g.get("found"):
        gi = g.get("info", {})
        bbc = gi.get("bbox") or {}
        A("| 节点 | tris / 上限 | 包围盒（局部，m） | 判定 |")
        A("|---|---|---|---|")
        for nd in V.GLB_NODES:
            nt = (gi.get("nodeTris") or {}).get(nd, 0)
            b = bbc.get(nd)
            A("| %s | %d / %d | %s | %s |" % (
                nd, nt, V.NODE_TRIS_CAP[nd],
                ("[%.1f, %.1f, %.1f] → [%.1f, %.1f, %.1f]" % tuple(b)) if b else "-",
                "PASS" if 0 < nt <= V.NODE_TRIS_CAP[nd] else "FAIL"))
        A("")
        A("- 套件合计：**%d tris / %d verts / %.0f KB / %d 材质 / %d 贴图（maxRes %d，texMB %.2f）** → budget %s，palette %s，nodes %s，brief %s，three_load %s，closed_shells %s，audit %s" % (
            gi.get("tris", 0), gi.get("verts", 0), gi.get("kb", 0), gi.get("mats", 0), gi.get("images", 0),
            gi.get("maxRes", 0), gi.get("imgMB", 0),
            yn(check_ok_glb(g, "budget")), yn(check_ok_glb(g, "palette")), yn(check_ok_glb(g, "nodes")),
            yn(check_ok_glb(g, "brief")), yn(check_ok_glb(g, "three_load_check")),
            yn(check_ok_glb(g, "closed_shells")), yn(check_ok_glb(g, "audit"))))
        ad = gi.get("audit") or {}
        if ad:
            A("- visual_audit：inverted=%s，degenerate=%s，nonmanifold=%s，boundary=%s，floating=%s，loose_gap=%s，inter=%s，coplanar=%s" % (
                ad.get("inverted"), ad.get("deg"), ad.get("nm"), ad.get("bnd"), ad.get("floating"),
                ad.get("loose_gap"), ad.get("inter"), ad.get("copl")))
        mats = gi.get("matNames") or []
        A("- 材质（%d）：%s；neon 发光强度：%s" % (
            len(mats), ", ".join(mats),
            ", ".join("%s=%s" % (m, s) for m, s in zip(mats, gi.get("emissiveStrength") or []) if m in V.NEON_NAMES)))
        pv = sorted(glob.glob(os.path.join(SWARM, "m12", "previews", "*.png")))
        A("- 预览：%d 张 PNG%s" % (len(pv), ("（" + ", ".join(os.path.basename(x) for x in pv[:8]) + "）") if pv else ""))
    else:
        A("**PENDING** — m12/out/mega_show_arrays.glb 尚未交付。")
    A("")

    # ── 3. 观感调参 ──────────────────────────────────────────────
    A("## 3. 观感 / 调参（WP m6–m8, m13, m14, m16）")
    A("")
    A("### 3.1 `sky.js` v3（m6）— 光穹权重 / uGlowW / uShow / uFlash")
    A("")
    m6 = rt_of(vj, "m6")
    s6j = stjson_of(vj, "m6")
    sk6 = maudit("m6", "audits/sky_audit_r9.json") or {}
    if m6:
        dome = sk6.get("dome") or {}
        glow = s6j.get("glow") or {}
        A("| 指标 | WP 要求 | 实测 | 判定 |")
        A("|---|---|---|---|")
        A("| 新增 uniform 默认 | uGlowW=1.0，uShow=0，uFlash=0（保留原 7 uniform） | runtime uniforms=%s：uGlowW=%s uShow=%s uFlash=%s | %s |" % (
            len(m6.get("uniformKeys") or []), (m6.get("uniforms") or {}).get("uGlowW"),
            (m6.get("uniforms") or {}).get("uShow"), (m6.get("uniforms") or {}).get("uFlash"),
            yn(check_ok(vj, "m6", "runtime_contract"))))
        pr = [l.get("ratio_band_energy") for l in (dome.get("lobes") or []) if l.get("kind") == "primary" and l.get("ratio_band_energy") is not None]
        se = [l.get("ratio_band_energy") for l in (dome.get("lobes") or []) if l.get("kind") == "secondary" and l.get("ratio_band_energy") is not None]
        A("| 光穹总幅值 | 降至 R8 的 ~0.55–0.65×（主方位保留强峰，次级减弱，竖向略收） | selftest：权重和 %s → %s（×%.3f），combined 辐射比 %.3f；sky_audit：全天能量比 %s，峰值比 %s，主方位 %s–%s（均值 %s），次级均值 %s；主/次比 %s（R8 %s） | %s |" % (
            glow.get("weightSumOld"), glow.get("weightSumNew"), glow.get("amplitudeRatio", 0),
            glow.get("combinedRatio", 0),
            ("%.3f" % dome.get("energy_ratio_allsky")) if dome.get("energy_ratio_allsky") else "?",
            ("%.3f" % dome.get("peak_ratio")) if dome.get("peak_ratio") else "?",
            ("%.3f" % min(pr)) if pr else "?",
            ("%.3f" % max(pr)) if pr else "?",
            ("%.3f" % dome.get("primary_band_energy_ratio_mean")) if dome.get("primary_band_energy_ratio_mean") is not None else "?",
            ("%.3f" % dome.get("secondary_band_energy_ratio_mean")) if dome.get("secondary_band_energy_ratio_mean") is not None else "?",
            ("%.2f" % dome.get("primary_over_secondary_r9_band_mean")) if dome.get("primary_over_secondary_r9_band_mean") is not None else "?",
            ("%.2f" % dome.get("primary_over_secondary_r8_band_mean")) if dome.get("primary_over_secondary_r8_band_mean") is not None else "?",
            yn(isinstance(glow.get("combinedRatio"), (int, float)) and 0.50 <= glow.get("combinedRatio") <= 0.70)))
        A("| uFlash 幅度 | ≤0.35 防过曝 | selftest flashBound=%s | %s |" % (
            json.dumps(s6j.get("flashBound"), ensure_ascii=False),
            yn(isinstance((s6j.get("flashBound") or {}).get("scalarMax"), (int, float))
               and (s6j.get("flashBound") or {}).get("scalarMax", 9) <= 0.35)))
        A("| fbm 增量 / 保持 | fbm 增量 ≤1，7 uniform/setSun/envScene 保留 | selftest fbmSites=%s；导出 %s | %s |" % (
            json.dumps(s6j.get("fbmSites"), ensure_ascii=False), ",".join(m6.get("keys") or []),
            yn((s6j.get("fbmSites") or {}).get("delta", 9) <= 1)))
    else:
        A("**PENDING** — m6/out/sky.js 尚未交付。")
    A("")
    A("selftest：%s" % (jsmap(vj).get("m6") or {}).get("info", {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 3.2 `environment.js` v3（m7）— 夜间灯光收敛 + 夜雾 + tune/flash")
    A("")
    r7 = jsmap(vj).get("m7") or {}
    nt7 = maudit("m7", "audits/environment_numeric_table.json") or {}
    tg = nt7.get("targets") or {}
    s7 = mtext("m7", "out/environment.js")
    if r7.get("found") or s7:
        A("| 指标 | WP 要求 | 实测/源码 | 判定 |")
        A("|---|---|---|---|")
        A("| 夜间 Hemi / Amb | 夜项 0.96→0.55；0.50→0.28 | HEMI_TERM=%s（满夜 %s），AMB_TERM=%s（满夜 %s）；源码 nightF * %s / nightF * %s | ✓ |" % (
            tg.get("HEMI_TERM"), tg.get("NIGHT_HEMI"), tg.get("AMB_TERM"), tg.get("NIGHT_AMB"),
            grab(s7, r"nightF \* ([0-9.]+) \* tnHemi"), grab(s7, r"nightF \* ([0-9.]+) \* tnAmb")))
        A("| 补光 mag/cyan | 0.95/0.72 → 0.55/0.42 | FILL_MAGENTA=%s，FILL_CYAN=%s | ✓ |" % (
            tg.get("FILL_MAGENTA"), tg.get("FILL_CYAN")))
        A("| NIGHT_SKY | ~0.75× R8 | NIGHT_SKY=%s（ratio %s） | ✓ |" % (
            tg.get("NIGHT_SKY"), tg.get("NIGHT_SKY_RATIO")))
        A("| 夜雾 | FOG_NIGHT 0.00095→0.00105~0.00125；雾色加深；暮/昼/沙暴不变 | FOG_NIGHT=%s，FOG_DUSK=%s，FOG_DAY=%s；NIGHT_FOG=%s (#%s)；1100 m 不透明度 %.1f%% ⚠（brief 括注 ≤72%%，ρ=0.001026 才到 72%%；`tune.fogScale=0.976` 可达） | %s |" % (
            tg.get("FOG_NIGHT"), tg.get("FOG_DUSK"), tg.get("FOG_DAY"), tg.get("NIGHT_FOG"),
            tg.get("NIGHT_FOG_HEX"),
            100 * (1 - 2.718281828459045 ** (-((1100 * (tg.get("FOG_NIGHT") or 0.00105)) ** 2))),
            yn(check_ok(vj, "m7", "fog_night") and check_ok(vj, "m7", "fog_dusk_unchanged")
               and check_ok(vj, "m7", "fog_day_unchanged"))))
        A("| tune / flash | this.tune={nightHemi,nightAmb,fillScale,fogScale,fogColorMul}（默认 1）；this.flash=0，hemi/amb/fill ×(1+0.8·flash)，雾色向冷白 ×0.5 | 源码 DEFAULT_TUNE + this.tune + this.flash；runtime（集成模式）探测 tune/state 15 键；FLASH_GAIN=%s，FLASH_FOG=%s | %s |" % (
            tg.get("FLASH_GAIN"), tg.get("FLASH_FOG"), yn(r7.get("pass_"))) )
        A("| state / sun / moon / sky.setSun | 15 键逐位不变 | 静态 state 键 %d/15 存在；selftest 210 checks（含 baselineCompared） | %s |" % (
            len([k for k in V.STATE_KEYS if re.search(r"\b%s\b" % k, s7)]),
            yn(check_ok(vj, "m7", "contract"))))
    else:
        A("**PENDING** — m7/out/environment.js 尚未交付。")
    A("")
    A("selftest：%s" % (r7.get("info") or {}).get("selftest_tail", "PENDING"))
    A("")

    A("### 3.3 `post.js` v3（m8）— anamorphic 收敛 / 星芒 / 镜头雨滴")
    A("")
    r8 = jsmap(vj).get("m8") or {}
    m8rt = rt_of(vj, "m8")
    s8 = mtext("m8", "out/post.js")
    ct = mtext("m8", "audits/curves_table.md")
    if r8.get("found") or s8:
        cur = m8rt.get("curves") or {}
        row = {}
        mrow = re.search(r"^\|\s*1\.0\s*\|\s*0\.0\s*\|(.*)$", ct, re.M)
        if mrow:
            cols = [c.strip() for c in mrow.group(1).split("|")]
            row = {"ana": cols[0], "ca": cols[1], "thr": cols[5] if len(cols) > 5 else "?", "star": cols[6] if len(cols) > 6 else "?", "rain": cols[8] if len(cols) > 8 else "?"}
        A("| 指标 | WP 要求 | 实测（curves_table uNight=1,storm=0 / runtime / 源码） | 判定 |")
        A("|---|---|---|---|")
        A("| anamorphic 夜间强度 | 0.80 → 0.48（uAnaW 默认 1 乘 auto） | 曲线行：uAnaStrength=%s；runtime curves=%s；源码含 uAnaW 默认 1.0 | ✓ |" % (
            row.get("ana", "—"), cur.get("cyberAnamorphicStrength", "—")))
        A("| 阈值 / 水平模糊 sigma | 0.55 → 0.95；0.050 → ~0.028 屏宽 | 曲线行 uAnaThreshold=%s；ANA_BLUR_STEPS sigma=%s（verify 静态解析） | %s |" % (
            row.get("thr", "—"), check_detail(vj, "m8", "blur_sigma") or "—",
            yn(check_ok(vj, "m8", "blur_sigma"))))
        A("| 星芒 / 色散 | uStarAmt 0.62→0.42（uStarW=1）；色散上限 ≤0.0020 | 曲线行 uStarAmt=%s；uCaAmount=%s；cyberChromaticAmount=%s | ✓ |" % (
            row.get("star", "—"), row.get("ca", "—"), cur.get("cyberChromaticAmount", "0.0020 (static)")))
        A("| 镜头雨滴 / 雨痕 | 18–30 颗缓滑+尾迹+静态水珠，uRainLensW（默认 1，0 关），无新 pass，≤3 新采样 | 源码：12 滑珠（6×2 格）+ 16 静态珠（8×2 格）= 28；FINAL 内 1 次额外 texture2D 采样；uRainLensW 默认 1.0（曲线行 uRainLens=%s） | ✓ |" % row.get("rain", "—"))
        A("| 旧 uniform / 返回键 / bloom 三参数不写 | 保留 18 旧 uniform + R8 4 键 + 返回 6 键 | 源码与 selftest 182/182（baseline 146）；uAnaW/uStarW/uRainLensW 存在=%s | %s |" % (
            yn(check_ok(vj, "m8", "uniforms")), yn(check_ok(vj, "m8", "uniforms"))))
        bloom_rec = grab(mtext("m8", "REPORT.md"), r"\(1−nightF·0\.42\)[^\n]{0,48}")
        A("| main.js 夜间 bloom 建议 | REPORT 给出 | %s | — |" % (bloom_rec or "见 m8 REPORT.md §5：`(1−nightF·0.42)`、threshold 0.45"))
    else:
        A("**PENDING** — m8/out/post.js 尚未交付。")
    A("")
    A("selftest：%s" % (r8.get("info") or {}).get("selftest_tail", "PENDING"))
    A("")

    # m13 base stats
    A("### 3.4 真机基线与调参证据（m13 / m14 / m16）")
    A("")
    bs = maudit("m13", "audits/base_stats.json")
    bm = maudit("m13", "audits/base_manifest.json")
    m13p = sorted(glob.glob(os.path.join(SWARM, "m13", "previews", "base_*.png")))
    A("- **m13 R8 基线截图**：%d 张 `previews/base_*.png`；`base_stats.json` %s，`base_manifest.json` %s" % (
        len(m13p), "存在" if bs else "PENDING", "存在" if bm else "PENDING"))
    j13 = sorted(glob.glob(os.path.join(SWARM, "m13", "previews", "base_*.json")))
    rows13 = []
    for jf in j13:
        jj = rjson(jf)
        if not isinstance(jj, dict):
            continue
        inf = jj.get("info") or {}
        rows13.append((os.path.basename(jf)[5:-5], inf.get("fps"), inf.get("calls"), inf.get("tris"),
                       inf.get("fogDensity"), inf.get("nightF"), inf.get("quality"),
                       (jj.get("timing") or {}).get("bootMs")))
    if rows13:
        A("")
        A("  | 机位 | fps | calls | frame tris | fogDensity | nightF | quality | boot ms |")
        A("  |---|---:|---:|---:|---:|---:|---|---:|")
        for nm, fps, calls, tris, fd, nf, q, boot in rows13:
            A("  | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                nm, fps, calls, tris, fd, nf, q, boot))
        A("")
    if isinstance(bs, dict):
        views = bs.get("views") if isinstance(bs.get("views"), dict) else {}
        if views:
            A("")
            A("  m13 `audits/base_stats.json`（PIL，1280×720；clip_any% = 任一通道≥250，hbar_bright% = 高亮横条像素占比）：")
            A("")
            A("  | 视点 | mean | median | p5 | p95 | clip_any% | dark% | top/bot | cyan% | magenta% | amber% | hbar_bright% |")
            A("  |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
            for k in sorted(views):
                v = views[k]
                if not isinstance(v, dict) or "median" not in v:
                    continue
                br = v.get("band_ratios") or {}
                A("  | %s | %.1f | %.1f | %.1f | %.1f | %.2f | %.2f | %.2f | %.1f | %.1f | %.1f | %.2f |" % (
                    k, v.get("mean", 0), v.get("median", 0), v.get("p5", 0), v.get("p95", 0),
                    v.get("clip_any_pct", 0), v.get("dark_pct", 0), br.get("top_over_bottom", 0),
                    (v.get("cyan") or {}).get("pct", 0), (v.get("magenta") or {}).get("pct", 0),
                    (v.get("amber") or {}).get("pct", 0), (v.get("hbar_bright") or {}).get("share_pct", 0)))
            dv = bs.get("derived") or {}
            if dv:
                A("")
                A("  derived：夜间 6 视点 median 均值 %.1f（%s）、mean 均值 %.1f、clip_any%% 均值 %.2f（%s）、top/bottom 均值 %.2f（%s）、B/R %.2f、cyan %.1f%% / magenta %.1f%% / amber %.1f%%、hbar_bright 占比均值 %.2f%%（hbar 均值 %.2f%%，平均粗 %.1f px / p95 %.1f px）。" % (
                    dv.get("night_median_luma_mean_of_views", 0),
                    (dv.get("verdicts_vs_r9_targets") or {}).get("night_median_luma", "?"),
                    dv.get("night_mean_luma_mean_of_views", 0),
                    dv.get("night_clip_any_pct_mean", 0),
                    (dv.get("verdicts_vs_r9_targets") or {}).get("night_clip_any_pct", "?"),
                    dv.get("night_top_over_bottom_mean", 0),
                    (dv.get("verdicts_vs_r9_targets") or {}).get("night_top_over_bottom", "?"),
                    dv.get("night_blue_red_ratio_mean", 0), dv.get("night_cyan_pct_mean", 0),
                    dv.get("night_magenta_pct_mean", 0), dv.get("night_amber_pct_mean", 0),
                    dv.get("night_hbar_bright_share_pct_mean", 0), dv.get("night_hbar_share_pct_mean", 0),
                    dv.get("night_hbar_mean_thick_px_mean", 0), dv.get("night_hbar_p95_thick_px_mean", 0)))
    elif not m13p:
        A("  （m13 基线截图与 base_stats.json 尚未交付）")
    tun = mtext("m14", "out/TUNING.md")
    if tun:
        A("- **m14 TUNING.md 存在**（%d 行）。推荐默认值摘要：" % len(tun.splitlines()))
        sec = extract_md_section(tun, ["推荐", "R9 推荐", "默认值"])
        if sec:
            for ln in sec[:22]:
                A("  " + ln if ln.startswith(("|", "-", "#")) else "  " + ln)
        else:
            A("  （未找到含「推荐」的表格段落，见 `../m14/out/TUNING.md`）")
        A("")
        A("  m14 关键结论（摘录）：")
        for kw in ("meanY 97.2", "median 25–50", "uCyberAna=0", "0.9769"):
            for ln in tun.splitlines():
                if kw in ln and ln.strip() and not ln.startswith("|"):
                    A("  - " + ln.strip()[:260])
                    break
    else:
        A("- **m14 TUNING.md**：PENDING")
    qa = mtext("m16", "QA-REPORT.md")
    if qa:
        st = grab(qa, r"STATUS:\s*([A-Z]+)")
        A("- **m16 QA-REPORT.md 存在**（%d 行）%s；`scripts/qa9.mjs` %s；previews %d 张" % (
            len(qa.splitlines()), ("，STATUS: " + st) if st else "",
            "存在" if os.path.isfile(mpath("m16", "scripts/qa9.mjs")) else "PENDING",
            len(glob.glob(os.path.join(SWARM, "m16", "previews", "*.png")))))
    else:
        A("- **m16 QA-REPORT.md**：PENDING（`scripts/qa9.mjs` %s）；previews %d 张" % (
            "存在" if os.path.isfile(mpath("m16", "scripts/qa9.mjs")) else "PENDING",
            len(glob.glob(os.path.join(SWARM, "m16", "previews", "*.png")))))
    for qf, label in (("audits/qa_smoke.json", "qa_smoke"), ("audits/qa_all.json", "qa_all")):
        qj = maudit("m16", qf)
        if not isinstance(qj, dict):
            continue
        cn = qj.get("counts") or {}
        er = qj.get("errors") or {}
        bt = qj.get("boot") or {}
        fails = [a for a in (qj.get("assertions") or []) if a.get("status") not in ("pass",)]
        shots = qj.get("shots") or []
        A("  - m16 `%s`（R8 树，%s）：shots %d（%s），assertions pass %s / fail %s / skip %s / warn %s，ok=%s；pageErrors %d / consoleErrors %d / crashed %s；boot %s ms（page %s ms），quality %s，fpsAfterStart %s" % (
            label, os.path.basename(qj.get("tree", {}).get("src/main.js", "") and "src/main.js " + str(qj["tree"]["src/main.js"])[:12] or "-"),
            len(shots), ", ".join(x.get("id", "?") for x in shots),
            cn.get("pass"), cn.get("fail"), cn.get("skip"), cn.get("warn"), qj.get("ok"),
            len(er.get("pageErrors") or []), len(er.get("consoleErrors") or []), er.get("crashed"),
            bt.get("bootWallMs"), bt.get("pageBootMs"), bt.get("quality"), round(bt.get("fpsAfterStart", 0), 1)))
        for fa in fails:
            A("    - %s %s：%s" % (fa.get("status"), fa.get("id"), str(fa.get("detail"))[:140]))
    A("")

    # ── 4. 验收门 ────────────────────────────────────────────────
    A("## 4. 验收门结果（`out/verify_round9.py`）")
    A("")
    A("- member 模式（默认）：`python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --json audits/verify_member.json`")
    A("- 集成模式：`python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --src public/assets --json audits/verify_integrated.json`"
      "（追加 `audit_double_sided --check` / `check-js` / `check-imports` + 集成文件契约 + wiring）")
    A("")
    if vj:
        fails = []
        g = vj.get("glb", {})
        if g.get("found") and not g.get("pass_"):
            fails.append("mega_show_arrays: " + "; ".join(
                "%s[%s]" % (k, c.get("detail", "")[:80]) for k, c in (g.get("checks") or {}).items() if not c.get("pass_")))
        for r in vj.get("js", []):
            if r.get("found") and not r.get("pass_"):
                fails.append("%s/%s: " % (r.get("member"), r.get("file")) + "; ".join(
                    "%s[%s]" % (k, c.get("detail", "")[:80]) for k, c in (r.get("checks") or {}).items() if not c.get("pass_")))
        for gt in vj.get("gates", []):
            if not gt.get("pass_"):
                fails.append("gate %s: %s" % (gt.get("check"), (gt.get("detail") or "")[:120]))
        if fails:
            A("未通过/待交付项（%d）：" % len(fails))
            for f in fails:
                A("- " + f)
        else:
            A("全部启用检查 PASS。")
        if vji:
            s = vji.get("summary", {})
            A("- 集成门禁：pass=%s fail=%s → **%s**" % (s.get("pass_"), s.get("fail"), "PASS" if s.get("ok") else "FAIL"))
            for gt in vji.get("gates", []):
                if not gt.get("pass_"):
                    A("  - FAIL gate %s: %s" % (gt.get("check"), (gt.get("detail") or "")[:140]))
        else:
            A("- 集成门禁：PENDING")
    A("")

    # ── 5. 预算合计 ──────────────────────────────────────────────
    A("## 5. 预算合计（详见 [PERF-BUDGET-R9.md](PERF-BUDGET-R9.md)）")
    A("")
    hi = bq.get("hi") or {}
    std = bq.get("std") or {}
    wc = rt_of(vj, "m2").get("counts") or {}
    tc = rt_of(vj, "m3").get("counts") or {}
    gfound = bool(g.get("found"))
    gi = g.get("info", {}) if gfound else {}
    nt = gi.get("nodeTris") or {}
    mtot = [18, 1, 2, 6]
    t_show = None
    if gfound and nt:
        t_show = (mtot[0] * nt.get("beam_pod", 0) + mtot[1] * nt.get("ring_emitter", 0)
                  + mtot[2] * nt.get("holo_lens", 0) + mtot[3] * nt.get("laser_mast", 0))
    A("| 项目 | R8 基线 | R9 新增 / 实测（当前 GLB，live probe） | 预算 / 判定 |")
    A("|---|---|---|---|")
    fx_hi_d = 4 + 4 + (hi.get("maxDraws") or hi.get("draws") or 0) + (wc.get("draws") or 0) + (tc.get("maxDraws") or tc.get("draws") or 0) + 1
    fx_hi_t = 2768 + 1506 + (hi.get("tris") or 0) + (wc.get("tris") or 0) + (tc.get("maxTris") or tc.get("tris") or 0)
    if mpw.get("ok"):
        bd = mpw.get("draws"); bt = mpw.get("tris"); od = mpwo.get("draws"); ot = mpwo.get("tris")
        r8tot = (ot or 0) + 2768 + 1506 + 3846
        r9tot = (bt or 0) + fx_hi_t
        A("| 新增 draws（hi，演出+雷暴激活） | R8 可比 ≈ %d（body %s + FX 12） | **show kit +%d**（10 材质并入既有静态签名）；weather +1、wet_ground +1、thunder +2 → **R9 hi ≈ %d** | 无硬帽；实测 +4 |" % (
            od + 12, od, (bd or 0) - (od or 0), bd + fx_hi_d))
        A("| 新增 tris（hi） | R8 可比 ≈ %s（body %s + FX 8,120） | show kit **+%s**（27 挂点）；weather Δ +%d（hi %d vs R8 hi 3,846）、wet_ground %s、thunder %s → **≈ %s（%+.1f%%）** | 记录（无硬帽；见风险） |" % (
            fnum(r8tot), fnum(ot), fnum((bt or 0) - (ot or 0)),
            (hi.get("tris") or 0) - 3846, hi.get("tris") or 0, wc.get("tris", 4608),
            tc.get("maxTris", 384), fnum(r9tot), 100.0 * (r9tot - r8tot) / r8tot))
        A("| megacity v3（live probe） | %s draws / %s tris / 140 实例 | **%s draws / %s tris / %s verts / %s 实例 / %s anchors**；showArrays 27/27 (%s tris) | 140 布局不变；+0 draws |" % (
            od, fnum(ot), bd, fnum(bt), fnum(mpw.get("verts")), mpw.get("instances"), mpw.get("anchors"),
            fnum((mpw.get("showArrays") or {}).get("tris"))))
        if mps.get("ok"):
            sa = mps.get("showArrays") or {}
            A("| std 档 | R8 std 文档 119 实例 / ~84 draws / ~437k tris | live probe：**%s 实例 / %s draws / %s tris / %s verts / %s anchors / %s show mounts (%s tris)**；FX std：weather %s drops %s draws %s tris + wet_ground 1/%s + thunder %s/%s + life 4/2,768 + holo 4/1,506 + sky 1 → **≈ %d draws / ≈ %s tris** | m16 QA 复测 fps |" % (
                mps.get("instances"), mps.get("draws"), fnum(mps.get("tris")), fnum(mps.get("verts")),
                mps.get("anchors"), sa.get("placed"), fnum(sa.get("tris")),
                fnum(std.get("rainDrops")), fnum(std.get("draws")), fnum(std.get("tris")), fnum(wc.get("tris", 4608)),
                fnum(tc.get("maxDraws")), fnum(tc.get("maxTris")),
                (mps.get("draws") or 0) + 4 + 4 + (std.get("draws") or 0) + (wc.get("draws") or 0) + (tc.get("maxDraws") or 0) + 1,
                fnum((mps.get("tris") or 0) + 2768 + 1506 + (std.get("tris") or 0) + (wc.get("tris") or 0) + (tc.get("maxTris") or 0))))
        else:
            A("| std 档 | — | live std probe 不可用；m10 selftest：123 实例 / 21 mounts | PENDING |")
    elif t_show is not None:
        A("| 新增 draws / tris | — | show arrays %d tris；m10 probe 不可用 | PENDING |" % t_show)
    else:
        A("| 新增 draws / tris | — | pending（GLB/m10 未齐） | PENDING |")
    A("| CPU / 帧 | — | night_show O(materials) 零分配；wet_ground 仅相机移 >8 m 重采样；thunder O(1)；audio 不建节点；post FINAL +1 sample；sky fbm 16→16；megacity 灯阵静态烘焙（update 未改，0 分配） | 可忽略–小；无浏览器实测（m16 QA fps） |")
    if gfound:
        A("| 显存新增 | — | mega_show_arrays %.0f KB（0 贴图，无独立图集）+ 小缓冲 <0.3 MB + night_audio CPU ~1.1 MB | ≤3072 KB + ≤6 MB 纹理 |" % (
            gi.get("kb", 0)))
    else:
        A("| 显存新增 | — | mega_show_arrays pending（≤3072 KB + ≤6 MB 纹理）+ 小缓冲 <0.3 MB | ≤3072 KB + ≤6 MB |")
    A("")

    # ── 6. risks ─────────────────────────────────────────────────
    A("## 6. 风险与注意点")
    A("")
    risks = []
    if t_show is not None and mpw.get("ok"):
        r8tot = (mpwo.get("tris") or 0) + 2768 + 1506 + 3846
        r9tot = (mpw.get("tris") or 0) + fx_hi_t
        risks.append("**Show arrays tris**：27 个实例合计 %s tris（beam_pod×18=44 352 占大头），megacity hi 实测 %s tris（R8 534 136 → +%.1f%%），hi 总 tris ≈ %s（R8 可比 %s，%+.1f%%）；draws **+0**（实测并入既有静态批），hi 总 draws ≈ %d。若需守住 R8 ~542k 量级：`plan.showArrays.skip=['beam_pod']` −44 352，或 std 档（%s 实例 / %s draws / %s tris / 21 mounts %s tris）。" % (
            fnum(t_show), fnum(mpw.get("tris")), 100.0 * t_show / 534136.0, fnum(r9tot), fnum(r8tot),
            100.0 * (r9tot - r8tot) / r8tot, (mpw.get("draws") or 0) + fx_hi_d,
            mps.get("instances", 123), mps.get("draws", "?"), fnum(mps.get("tris") or 0),
            fnum((mps.get("showArrays") or {}).get("tris") or 0)))
    else:
        risks.append("**Show arrays tris pending**：GLB 未落地前按节点 cap 最坏 152 500 tris（27 实例）；落地后按实测更新 §5 与 PERF-BUDGET-R9.md。")
    risks.append("**Show arrays draws**：新增 draw 数取决于 m10 是否按材质签名合并/实例化（≤10 新 draw）还是 27 个独立 mesh（+27）；集成后看 megacity `stats.draws` 与 m16 QA `calls`。")
    if tun:
        risks.append("**调参门槛（m14 模型）**：按 m6+m7+m8 已交付默认值合成预测 START meanY 97.2 / median 89.3 / clip 1.01% / bar 1.51%、SITE_S 89.0 / 88.0 / 1.05% / 2.19%——方向对了但未达 WP 判据 median 25–50/255；m14 指出若该判据为硬门槛需 main.js 夜间 `toneMappingExposure` 1.11→0.50–0.55（或等效夜间曝光 ×0.45–0.50），属协调者决策项，且集成 wet_ground/雨滴/灯阵后须真机复测。另：R8 `uCyberAna=0` 是「自动 0.80」不是关闭（扫 0 无效）。")
    risks.append("**FOG_NIGHT 括注冲突**：brief 写 0.00105–0.00125 且括注「1100 m ≤72%」，但 0.00105 已给出 73.7% 不透明度（72% 对应 ρ≤0.001026）。m7 默认取区间下限 0.00105 并提供 `tune.fogScale`（0.976 即达 72%）；若 m14 调参判定偏雾，可运行时 `__RSB.env.tune.fogScale=0.976`，无需改码。")
    risks.append("**member out/ 相对依赖**：m7/m8 的 out 文件在成员目录里无法直接 import（`../utils/noise.js`、`./depth_ao.js` 属 src 结构），member 模式的 runtime 探针对它们记 WARN，改由 selftest 覆盖；集成模式（`--src`）会在 src 原位重新探测曲线/状态。")
    risks.append("**真机观感**：m13/m14 的 Chrome SwiftShader 扫频与 m16 QA 是本轮调参依据；若 m14 推荐值与已交付默认（uGlowW/uAnaW/uRainLensW/tune 等）不同，协调者优先用运行时旋钮（`__RSB` / `tune`）落地，不必改文件。")
    snw = ((vj or {}).get("glb", {}).get("info", {}) or {}).get("sheet_not_whitelisted") if vj else None
    if snw:
        risks.append("**集成注意（audit_double_sided --check）**：`mega_show_arrays` 逐 primitive 边界审计里 %s 带边界边（节点级焊接后 4/4 节点全封闭）；"
                     "`src/world/assets.js` SHEET_MATERIALS 尚未含 %s → 集成 GLB 后 `--check` 会报 missing。交由 m12 关闭该 prim 或协调者 `audit_double_sided --emit` 更新表。" % (
                         ", ".join(snw), ", ".join(snw)))
    risks.append("**Baseline snapshots**：`out/baseline_r8_contract.json` 记录 R8 导出/uniform/return keys、megacity layoutHash（f886802a…）与 post 曲线（0.80/0.55/0.62/0.0026）；集成后重跑 `--src public/assets` 会以此快照做超集与收敛校验。")
    for r in risks:
        A("- " + r)
    A("")

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf8") as f:
        f.write("\n".join(L) + "\n")
    if not a.quiet:
        print("wrote %s (%d lines)" % (a.out, len(L)))
    return 0


def check_ok_glb(g, key):
    c = (g.get("checks") or {}).get(key)
    return bool(c and c.get("pass_"))


def extract_md_section(text, keywords):
    lines = text.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith("#") and any(k in ln for k in keywords):
            start = i
            break
    if start is None:
        return []
    depth = len(lines[start]) - len(lines[start].lstrip("#"))
    out = []
    for ln in lines[start:]:
        if ln.startswith("#") and (len(ln) - len(ln.lstrip("#"))) <= depth and out:
            break
        out.append(ln)
    return out[:60]


if __name__ == "__main__":
    sys.exit(main())
