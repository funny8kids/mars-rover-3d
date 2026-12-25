#!/usr/bin/env python3
"""m14 R10 real-machine tuning helpers.

Builds the `--eval` snippets injected into shot9.mjs (no repo file is modified: every lever is
a runtime write onto window.__RSB or a wrapper around Environment.update / a FINAL shader string
patch, exactly the surface the R10 modules will own as tune keys / uniforms).

Semantics of the knobs (all relative to the shipped R9 faf9383 tree):
  exposure_mul   main.js night multiplier in `(1 - nightF * M)` (R9 M = 0.50).
                 Implemented as FINAL `uExposure = M / 0.50` because main.js rewrites
                 renderer.toneMappingExposure every frame and uExposure multiplies the linear
                 colour immediately before OutputPass ACES (identical to scaling toneMappingExposure).
  glowW          sky.mat.uniforms.uGlowW (R9 0.85)
  fogScale       env.tune.fogScale (R9 0.977)
  fogColorMul    env.tune.fogColorMul (R9 0.85)
  keyB/keyR      env.sun.color.b / .r multiplier applied after Environment.update (night key = moon)
  hemiB/hemiR    env.hemi.color.b / .r multiplier applied after Environment.update (sky fill)
  ambB           env.amb.color.b multiplier (ambient fill)
  fillCyan/fillMag  env.fillCyan / env.fillMagenta intensity multiplier (fills are rewritten by
                 Environment.update every frame, so a post hook is the only persistent way)
  stormLift      L: lights *= (1 + L * stormF * nightF); fog colour *= (1 + 0.5 * L * stormF * nightF)
  wetWetness/wetRefl/wetRipple  wetGround.tune.* (R9 {0.40, 1.25, 0.30})
  postSplit      S: scales the R9 cyber split-tone strength (cool/hot tint weights + indigo toe
                 floor) inside the FINAL fragment shader (runtime string replace + needsUpdate).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(OUT, "..", "..", ".."))
NODE = os.path.join(REPO, ".scratch/node/bin/node")
SHOT9 = os.path.join(HERE, "shot9.mjs")
PREVIEWS = os.path.join(OUT, "previews")
AUDITS = os.path.join(OUT, "audits")

sys.path.insert(0, HERE)
import stats as stats_mod  # noqa: E402

PORT = 5173


def _js_num(v):
    return repr(float(v))


def build_eval(cfg):
    """Return a single JS expression string (or None when the config is the R9 baseline)."""
    if not cfg:
        return None
    post = []
    if "exposure_mul" in cfg:
        post.append("p.final.uniforms.uExposure.value=%s;" % _js_num(cfg["exposure_mul"] / 0.50))
    if "glowW" in cfg:
        post.append("R.env().sky.mat.uniforms.uGlowW.value=%s;" % _js_num(cfg["glowW"]))
    if "fogScale" in cfg:
        post.append("R.env().tune.fogScale=%s;" % _js_num(cfg["fogScale"]))
    if "fogColorMul" in cfg:
        post.append("R.env().tune.fogColorMul=%s;" % _js_num(cfg["fogColorMul"]))
    if "wetWetness" in cfg:
        post.append("R.wetGround.tune.wetness=%s;" % _js_num(cfg["wetWetness"]))
    if "wetRefl" in cfg:
        post.append("R.wetGround.tune.refl=%s;" % _js_num(cfg["wetRefl"]))
    if "wetRipple" in cfg:
        post.append("R.wetGround.tune.ripple=%s;" % _js_num(cfg["wetRipple"]))
    wrap_keys = ["keyB", "keyR", "hemiB", "hemiR", "ambB", "fillCyan", "fillMag", "stormLift", "stormLiftM1"]
    wrap = {k: float(cfg[k]) for k in wrap_keys if k in cfg}

    js = ["(() => { const R = window.__RSB; const p = R.post();"]
    js.extend(post)
    if "postSplit" in cfg:
        S = float(cfg["postSplit"])
        t = []
        t.append("if (!p.final.material.__m14split) { let s = p.final.material.fragmentShader; const o = s;")
        t.append("s = s.replace('vec3 ctint = mix(vec3(1.0), cool, 0.98 * shW * uCyberTone);',"
                 " 'vec3 ctint = mix(vec3(1.0), cool, %.4f * shW * uCyberTone);');" % (0.98 * S))
        t.append("s = s.replace('ctint *= mix(vec3(1.0), hot, 0.92 * hiW * uCyberTone);',"
                 " 'ctint *= mix(vec3(1.0), hot, %.4f * hiW * uCyberTone);');" % (0.92 * S))
        t.append("s = s.replace('col += vec3(0.0006, 0.0028, 0.0110) * (shW * uCyberTone);',"
                 " 'col += vec3(0.0006, 0.0028, 0.0110) * (%.4f * shW * uCyberTone);');" % S)
        t.append("s = s.replace('col += vec3(0.0000, 0.0006, 0.0030) * (toeW * uCyberTone);',"
                 " 'col += vec3(0.0000, 0.0006, 0.0030) * (%.4f * toeW * uCyberTone);');" % S)
        t.append("if (s === o) { window.__M14_SPLIT_FAIL = true; } else {"
                 " p.final.material.fragmentShader = s; p.final.material.needsUpdate = true;"
                 " p.final.material.__m14split = %s; } }" % _js_num(S))
        js.append(" ".join(t))
    if wrap:
        lit = ", ".join("%s: %s" % (k, _js_num(v)) for k, v in wrap.items())
        js.append("const env = R.env(); window.__M14C = { %s }; const C = window.__M14C;" % lit)
        js.append("if (!env.__m14wrapped) { env.__m14wrapped = true; const orig = env.update.bind(env);"
                  " env.update = function(dt, focus, elapsed, renderer, viewDir) {")
        js.append("const r = orig(dt, focus, elapsed, renderer, viewDir);")
        js.append("if (C.keyB !== undefined) env.sun.color.b *= C.keyB;")
        js.append("if (C.keyR !== undefined) env.sun.color.r *= C.keyR;")
        js.append("if (C.hemiB !== undefined) env.hemi.color.b *= C.hemiB;")
        js.append("if (C.hemiR !== undefined) env.hemi.color.r *= C.hemiR;")
        js.append("if (C.ambB !== undefined) env.amb.color.b *= C.ambB;")
        js.append("if (C.fillCyan !== undefined) env.fillCyan.intensity *= C.fillCyan;")
        js.append("if (C.fillMag !== undefined) env.fillMagenta.intensity *= C.fillMag;")
        js.append("if (C.stormLift !== undefined) { const st = env.state; const k = C.stormLift * (st.stormF || 0) * (st.nightF || 0);"
                  " if (k > 0) { const f = 1 + k; env.sun.intensity *= f; env.hemi.intensity *= f; env.amb.intensity *= f;"
                  " env.fill.intensity *= f; env.fillMagenta.intensity *= f; env.fillCyan.intensity *= f;"
                  " env.fog.color.multiplyScalar(1 + 0.5 * k); } }")
        js.append("if (C.stormLiftM1 !== undefined) { const st = env.state; const w = (st.stormF || 0) * (st.nightF || 0);"
                  " if (w > 0) { const fl = 1 + 0.32 * C.stormLiftM1 * w;"
                  " env.hemi.intensity *= fl; env.amb.intensity *= fl; env.fill.intensity *= fl;"
                  " env.fillMagenta.intensity *= fl; env.fillCyan.intensity *= fl;"
                  " env.fog.color.multiplyScalar(1 + 0.62 * C.stormLiftM1 * w); } }")
        js.append("return r; }; }")
    js.append("const m = p.final.material; const out = { uExposure: p.final.uniforms.uExposure.value,"
              " uGlowW: R.env().sky.mat.uniforms.uGlowW.value, fogScale: R.env().tune.fogScale,"
              " fogColorMul: R.env().tune.fogColorMul,"
              " wet: R.wetGround && R.wetGround.tune ? [R.wetGround.tune.wetness, R.wetGround.tune.refl, R.wetGround.tune.ripple] : null,"
              " splitS: m.__m14split || null, wrap: !!R.env().__m14wrapped, C: window.__M14C || null }; return out; })()")
    return " ".join(js)


def shot_cmd(name, view, cfg, storm=False, extra_args=None, raw=None):
    prefix = os.path.join(PREVIEWS, name)
    args = [NODE, SHOT9, prefix, "--view=%s" % view, "--day=0.02", "--photo", "--wait=2500"]
    if storm:
        args.append("--storm")
    if extra_args:
        args.extend(extra_args)
    ev = build_eval(cfg)
    if ev is not None:
        args.append("--eval=" + ev)
    for rv in (raw or []):
        args.append("--eval=" + rv)
    if storm and not any("pinStorm" in a for a in (extra_args or [])):
        args.append('--eval=window.__RSB.pinStorm("front", -80)')
    return args


def run_shot(name, view, cfg, storm=False, extra_args=None, timeout=420, raw=None):
    prefix = os.path.join(PREVIEWS, name)
    os.makedirs(PREVIEWS, exist_ok=True)
    jpath = prefix + ".json"
    ppath = prefix + ".png"
    if os.path.exists(jpath) and os.path.exists(ppath):
        try:
            d = json.load(open(jpath))
            if d.get("ok"):
                return {"name": name, "skipped": True, "json": d}
        except Exception:
            pass
    cmd = shot_cmd(name, view, cfg, storm=storm, extra_args=extra_args, raw=raw)
    t0 = None
    import time
    t0 = time.time()
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    dt = round(time.time() - t0, 1)
    if p.returncode != 0:
        return {"name": name, "ok": False, "rc": p.returncode, "ms": dt * 1000, "stderr": p.stderr[-1500:], "stdout": p.stdout[-500:]}
    d = json.load(open(jpath))
    return {"name": name, "skipped": False, "json": d, "sec": dt}


def stat_of(name):
    p = os.path.join(PREVIEWS, name + ".png")
    return stats_mod.image_stats(p)


def compact(s):
    return {
        "mean": s["mean"], "median": s["median"], "clip_any_pct": s["clip_any_pct"], "clip_pct": s["clip_pct"],
        "dark_pct": s["dark_pct"],
        "T": s["bands"]["top"]["mean"], "M": s["bands"]["mid"]["mean"], "B": s["bands"]["bottom"]["mean"],
        "T/B": s["band_ratios"]["top_over_bottom"], "T/M": s["band_ratios"]["top_over_mid"],
        "B/R": s["blue_red_ratio"], "B/G": s["blue_green_ratio"],
        "rgb": [round(s["channel_mean"][k], 2) for k in ("r", "g", "b")],
        "sat": s["sat_mean"], "cyan": s["cyan"]["pct"], "magenta": s["magenta"]["pct"], "amber": s["amber"]["pct"],
        "hbar": s["hbar"]["share_pct"], "hbar_thick": s["hbar"]["mean_thick_px"],
        "hbar_bright": s["hbar_bright"]["share_pct"],
        "top20": s["extra_bands"]["top20"]["mean"], "horizon": s["extra_bands"]["horizon"]["mean"],
        "bottom20": s["extra_bands"]["bottom20"]["mean"],
    }


def write_manifest(sweep, path=None):
    path = path or os.path.join(AUDITS, "sweep_manifest.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(sweep, f, indent=1)
