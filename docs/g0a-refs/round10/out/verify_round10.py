#!/usr/bin/env python3
"""verify_round10.py — RED STARBASE Round 10 「雨夜盛典 · 观感收口与升级优化」 acceptance gate (m15).

Checks the m12 `mega_sky_crown.glb` (3-node crown kit), the 11 JS deliverables (m1..m11), the
m13 real-machine baseline (14 previews + stats + manifest + shot10 tool), m14 TUNING-R10.md, the
m16 qa10 / static_scan artefacts, and — in integrated mode — the repo gates
(audit_double_sided --check / check-js / check-imports / build_fonts --check) plus wiring
(main.js imports show_beams, megacity references mega_sky_crown + sky_fan / cloud_lens /
holo_ribbon, night_show references showBeams + wetGround).

Member mode (default) scans ../m*/ (the swarm directory .ultramath/<swarm>).
  node --check, selftest.mjs exit 0, R9-contract superset (exports / uniform tokens / return keys
  / tune keys / 15 state keys / 24-point dayT sun+moon+sky.setSun bit-identity / layoutHash
  f886802a...), runtime factory probe (out/runtime_probe.mjs), 24-point env probe
  (out/env_probe.mjs) and real-GLB megacity assembly probe (out/megacity_probe.mjs).

Usage:
  python3 .ultramath/smy30sq63/m15/out/verify_round10.py
  python3 .ultramath/smy30sq63/m15/out/verify_round10.py --src public/assets
  python3 ... --json PATH      --quiet     --no-js     --no-probe
  python3 ... --selftest-timeout SEC       --swarm DIR   (default: ../ relative to this file)
  python3 ... --snapshot       (re)write out/baseline_r9_contract.json from the current R9 repo src

Exit code 0 iff every enabled check PASSed (warnings do not fail). Deterministic: sorted
traversal, no timestamps, PYTHONHASHSEED-independent.
"""
import argparse, glob, hashlib, json, math, os, re, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)                                   # .ultramath/<swarm>/m15
SWARM_DEFAULT = os.path.dirname(MYDIR)                          # .ultramath/<swarm>
REPO_DEFAULT = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
BASELINE_SNAPSHOT = os.path.join(HERE, "baseline_r9_contract.json")

# ── m12 mega_sky_crown.glb (Round 10) ───────────────────────────────────────────────────────────
GLB_NAME = "mega_sky_crown"
GLB_MEMBER = "m12"
GLB_NODES = ["sky_fan", "cloud_lens", "holo_ribbon"]
NODE_TRIS_CAP = {"sky_fan": 4200, "cloud_lens": 5800, "holo_ribbon": 3800}
GLB_TRIS_CAP = 14000
CROWN_PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_trim", "mega_glass",
                 "neon_cyan", "neon_amber", "neon_white", "neon_red", "neon_magenta"]
NEON_NAMES = ["neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red"]
EMISSIVE_STRENGTH = {"neon_cyan": 5.0, "neon_amber": 4.5, "neon_white": 4.0,
                     "neon_red": 6.0, "neon_magenta": 5.0}
MAX_MATERIALS = 10
SHEET_EXCEPTIONS = {"mega_ads", "mega_windows"}
EXPECTED_PREVIEWS_M12 = 6

# ── Round 10 six-view / baseline targets (WP) ───────────────────────────────────────────────────
TARGETS = dict(
    six_median_max=50.0, six_mean_max=46.0, clip_max=1.2, tb_max=1.15, br_max=2.1,
    hbar_share_max=3.5, hbar_thick_max=10.0, storm_median_min=38.0,
    hi_mega_draws_max=80, hi_mega_tris_max=540000, hi_total_tris_max=590000,
    std_total_draws_max=95, std_total_tris_max=470000,
    mega_instances=140,
    layout_hash="f886802a11e176c86b1bdb72dfdf746822d662594e0bda3d5e7feccd13523c82",
)
# FX (non-megacity) budget ceilings for the std/hi total checks: R9 neon_weather (unchanged) +
# sky dome 1 draw + Round-10 WP caps for the new FX modules.
FX_WEATHER = dict(hi=(4, 5786), std=(4, 4164))
FX_BUDGET = dict(hi=dict(draws=21, tris=30786), std=dict(draws=21, tris=30786))

STATE_KEYS = ["sunDir", "dayF", "nightF", "duskF", "stormF", "clock", "stormAmp", "stormPhase",
              "stormSpeed", "stormGust", "stormLoad", "stormWindX", "stormWindZ", "stormEta",
              "sunShade"]

M13_SHOTS = ["start", "hub", "site_n", "site_s", "site_e", "site_w",
             "chase_start", "chase_hub", "dusk_start", "day_start", "storm_start",
             "show_hub", "bolt_start", "menu"]

# ── JS deliverables (m1..m11) ───────────────────────────────────────────────────────────────────
# baseline: repo path of the R9 source that the module replaces (None = brand-new module).
JS_MODULES = [
    dict(member="m1", file="environment.js", src="src/world/environment.js",
         baseline="src/world/environment.js", new_exports=[], new_uniforms=[],
         markers=[r"\btune\b", r"\bnightHemi\b", r"\bnightAmb\b", r"\bfillScale\b", r"\bfogScale\b",
                  r"\bfogColorMul\b", r"\bflash\b", r"\bsetSun\b"] + [r"\b%s\b" % k for k in STATE_KEYS],
         soft=[r"\bnightKeyWarm\b", r"\bnightFillWarm\b", r"\bstormLift\b"],
         deps=None, no_random=False, custom="env",
         numbers={"fog_night": r"FOG_NIGHT\s*=\s*([0-9.]+)", "stormLift": r"stormLift"},
         tune_old=["nightHemi", "nightAmb", "fillScale", "fogScale", "fogColorMul"]),
    dict(member="m2", file="wet_ground.js", src="src/fx/wet_ground.js",
         baseline="src/fx/wet_ground.js", new_exports=["createWetGround"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b",
                  r"\bcounts\b", r"\btune\b", r"\bwetness\b", r"\brefl\b", r"\bripple\b",
                  r"depthWrite\s*:\s*false", r"\bpolygonOffset\b", r"AdditiveBlending|additive",
                  r"\b48\b", r"\bfog\s*:\s*false\b"],
         soft=[r"\bsetShow\b", r"state\.show"],
         deps="three-only", no_random=True,
         numbers={"grid": r"\b(48)\b", "tris_cap": r"\b(5000)\b"}),
    dict(member="m3", file="thunder_lightning.js", src="src/fx/thunder_lightning.js",
         baseline="src/fx/thunder_lightning.js", new_exports=["createThunder"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b",
                  r"\bcounts\b", r"\bflash\b", r"\buFlash\b", r"\.flash\s*=", r"\benv\b", r"\bsky\b",
                  r"\btrigger\b", r"sheet|Sheet", r"\b12\b", r"\b26\b", r"\b4\b", r"\b9\b"],
         soft=[r"\bnear\b", r"\b500\b", r"\b900\b", r"\bband\b"],
         deps="three-only", no_random=True,
         numbers={"calm_min": r"\b(12)\b", "calm_max": r"\b(26)\b", "storm_min": r"\b(4)\b",
                  "storm_max": r"\b(9)\b"}),
    dict(member="m4", file="night_audio.js", src="src/audio/night_audio.js",
         baseline="src/audio/night_audio.js", new_exports=["createNightAudio"], new_uniforms=[],
         markers=[r"\bupdate\b", r"\bthunder\b", r"\bshowCue\b", r"\bsetEnabled\b", r"\bsetVolume\b",
                  r"\bdispose\b", r"\bcounts\b", r"\bgetFlash\b", r"\bisMuted\b", r"AudioContext",
                  r"\bnightF\b", r"\bduskF\b", r"\bstormF\b", r"\bgust\b"],
         soft=[r"\bpan\b", r"\bnear\b", r"\bfar\b", r"roll"],
         forbidden=[r"new\s+Audio\s*\(", r"\.(?:ogg|mp3|wav|flac)\b"],
         deps="none-or-three", no_random=True,
         numbers={"master": r"\b0\.22\b", "band": r"\b2200\b"}),
    dict(member="m5", file="night_show.js", src="src/fx/night_show.js",
         baseline="src/fx/night_show.js", new_exports=["createNightShow"], new_uniforms=[],
         markers=[r"\bupdate\b", r"\btrigger\b", r"\bsetEnabled\b", r"\bcounts\b",
                  r"get\s+state\s*\(", r"\bperiod\b", r"\bduration\b", r"\bstartAt\b",
                  r"\bshowCue\b", r"\buShow\b", r"\bsetShow\b", r"\bshowBeams\b", r"\bwetGround\b",
                  r"\bneonLife\b", r"\bskyHolo\b", r"\bmegacity\b", r"\baudio\b", r"\benv\b",
                  r"\bprogram\b", r"\bpre\b", r"neon_cyan", r"neon_magenta", r"neon_white"],
         soft=[r"neon_amber", r"neon_red", r"['\"]A['\"]", r"['\"]B['\"]", r"['\"]C['\"]"],
         deps="three-only", no_random=True,
         numbers={"period": r"period\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "duration": r"duration\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "startAt": r"startAt\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "pre": r"\bpre\b\s*[:=]?\s*(\d+(?:\.\d+)?)?"}),
    dict(member="m6", file="sky.js", src="src/world/sky.js",
         baseline="src/world/sky.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetSun\b", r"\benvScene\b", r"\buShow\b", r"\buGlowW\b", r"\buFlash\b"],
         soft=[r"cloud", r"curtain|rain", r"halo", r"\bfbm[0-9]?\s*\("],
         deps=None, no_random=False, custom="sky",
         numbers={"gloww": r"uGlowW\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "show": r"uShow\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "flash": r"uFlash\s*:\s*\{\s*value\s*:\s*([0-9.]+)"}),
    dict(member="m7", file="post.js", src="src/fx/post.js",
         baseline="src/fx/post.js", new_exports=[], new_uniforms=[],
         markers=[r"\bcreatePost\b", r"\buCyberAna\b", r"\buStarAmt\b", r"\buAnaThreshold\b",
                  r"\bsetSize\b", r"\bcomposer\b", r"\bbloom\b", r"\bfinal\b", r"\bfxaa\b",
                  r"RenderPass", r"UnrealBloomPass", r"OutputPass", r"DepthAOpass"],
         soft=[r"toe", r"white|temp|warm|balance", r"glare", r"slide|coalesce|merge|rain"],
         deps=None, no_random=False, custom="post",
         numbers={"rainlens": r"\buRainLensW\b"}),
    dict(member="m8", file="neon_life.js", src="src/fx/neon_life.js",
         baseline="src/fx/neon_life.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bbeam\b", r"\bpillar\b", r"\btraffic\b",
                  r"\bbeacon\b", r"\bupdate\b", r"\bcounts\b", r"\bresize\b", r"\bdispose\b",
                  r"quality|setQuality", r"\blod\b|LOD|\bstd\b|\bhi\b"],
         soft=[r"\bprogram\b"],
         deps=None, no_random=False,
         numbers={"lod": r"\blod\b|LOD"}),
    dict(member="m9", file="sky_holo.js", src="src/fx/sky_holo.js",
         baseline="src/fx/sky_holo.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bintensity\b", r"\bupdate\b", r"\bcounts\b",
                  r"\bresize\b", r"\bdispose\b"],
         soft=[r"\b180\b|\b200\b|\b240\b|\b300\b|\b360\b", r"\bprogram\b|pattern|批次"],
         deps="three-only", no_random=True,
         numbers={"gain": r"0\.6\s*\*|uShow"}),
    dict(member="m10", file="megacity.js", src="src/world/megacity.js",
         baseline="src/world/megacity.js", new_exports=[], new_uniforms=[],
         markers=[r"mega_sky_crown", r"\bsky_fan\b", r"\bcloud_lens\b", r"\bholo_ribbon\b",
                  r"\bcomputeCrownMounts\b", r"SKY_CROWN_", r"\bmaterialGroups\b", r"\banchors\b",
                  r"\bshowMounts\b", r"\bshowArrays\b", r"\bcrown\b"],
         soft=[r"\bshowMountTable\b|SHOW_MOUNT_TABLE"],
         deps=None, no_random=False,
         numbers={"crown": r"\bcrown\b"}),
    dict(member="m11", file="show_beams.js", src="src/fx/show_beams.js",
         baseline=None, new_exports=["createShowBeams"], new_uniforms=[],
         markers=[r"\bcreateShowBeams\b", r"\bgroup\b", r"\bupdate\b", r"\bsetShow\b",
                  r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b", r"\bcounts\b", r"\btune\b",
                  r"\buShow\b", r"\buNight\b", r"\buStorm\b", r"AdditiveBlending|additive"],
         soft=[r"cone|fan|curtain", r"beam"],
         deps="three-only", no_random=True,
         numbers={"beams": r"\b(1[2-9]|20)\b"}),
]
JS_BY_MEMBER = {m["member"]: m for m in JS_MODULES}
JS_ORDER = [m["member"] for m in JS_MODULES]
INTEGRATED_WIRING = dict(
    show_beams_created=["show_beams", "createShowBeams"],
    megacity_tokens=["mega_sky_crown", "sky_fan", "cloud_lens", "holo_ribbon", "computeCrownMounts"],
    night_show_tokens=["showBeams", "wetGround", "setShow"],
    main_tokens=["showBeams", "wetGround", "nightShow", "createNightShow"],
)

COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def _in(v, lo, hi):
    return lo <= v <= hi


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def last_line(s):
    lines = [l.strip() for l in (s or "").strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def run(cmd, cwd=None, timeout=240):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)


def find_node(repo=None):
    cand = os.path.join(repo or REPO_DEFAULT, ".scratch", "node", "bin", "node")
    if os.path.isfile(cand):
        return cand
    return shutil.which("node")


# ───────────────────────────── JS static parsing ─────────────────────────────
def strip_js_comments(text):
    out = []
    i = 0
    n = len(text)
    state = None
    while i < n:
        c = text[i]
        nx = text[i + 1] if i + 1 < n else ""
        if state is None:
            if c == "/" and nx == "/":
                state = "//"; i += 2; continue
            if c == "/" and nx == "*":
                state = "/*"; i += 2; continue
            if c in "'\"`":
                state = c; out.append(c); i += 1; continue
            out.append(c); i += 1; continue
        if state == "//":
            if c == "\n":
                state = None; out.append(c)
            i += 1; continue
        if state == "/*":
            if c == "*" and nx == "/":
                state = None; i += 2; continue
            if c == "\n":
                out.append(c)
            i += 1; continue
        out.append(c)
        if c == "\\":
            if i + 1 < n:
                out.append(text[i + 1]); i += 2; continue
            i += 1; continue
        if c == state:
            state = None
        i += 1
    return "".join(out)


def parse_exports(text):
    names = set()
    for m in re.finditer(r"\bexport\s+(?:async\s+)?(?:function|class|const|let|var)\s+([A-Za-z_$][\w$]*)", text):
        names.add(m.group(1))
    if re.search(r"\bexport\s+default\b", text):
        names.add("default")
    for m in re.finditer(r"\bexport\s*\{([^}]*)\}", text):
        for part in m.group(1).split(","):
            part = re.sub(r"//.*", "", part).strip()
            if not part:
                continue
            names.add(part.split(" as ")[-1].strip())
    return names


def parse_uniform_tokens(text):
    return set(re.findall(r"\bu[A-Z][A-Za-z0-9_]*\b", text))


def parse_imports(text):
    specs = []
    for m in re.finditer(r"""\bimport\s+(?:[^'";]*?\s+from\s+)?['"]([^'"]+)['"]""", text):
        specs.append(m.group(1))
    for m in re.finditer(r"""\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)""", text):
        specs.append(m.group(1))
    return specs


def count_math_random(text):
    return len(re.findall(r"\bMath\.random\b", text))


def count_fbm_sites(code):
    return len(re.findall(r"\bfbm[0-9]*\s*\(", code))


def count_texture2d(code):
    return len(re.findall(r"\btexture2D\s*\(", code))


ESSL_BANNED = [r"#version\s+300", r"\btexture\s*\(", r"\b(?:in|out)\s+(?:vec[234]|float|mat[234])",
               r"\b(?:in|out)\s+(?:highp|mediump|lowp)"]


def essl_scan(code):
    """Heuristic ESSL 1.00 guard on GLSL template literals: no #version 300, no texture(),
    no in/out qualifiers. Returns list of (literal head, pattern, match)."""
    hits = []
    for lit in re.findall(r"`[^`]*`", code, re.S):
        if ("gl_FragColor" not in lit and "varying" not in lit and "gl_Position" not in lit):
            continue
        for pat in ESSL_BANNED:
            m = re.search(pat, lit)
            if m:
                hits.append((lit.strip()[:40].replace("\n", " "), pat, m.group(0)))
    return hits


def extract_evidence(text, mod):
    out = {}
    for label, pat in (mod.get("numbers") or {}).items():
        m = re.search(pat, text)
        if m:
            out[label] = m.group(1) if m.groups() and m.group(1) is not None else m.group(0)
        else:
            out[label] = None
    return out


def contract_static(mod, text, baseline_entry, warns, base_snap):
    checks = {}
    info = {}
    code = strip_js_comments(text)
    exports = parse_exports(code)
    required_exports = set(mod["new_exports"])
    if baseline_entry:
        required_exports |= set(baseline_entry.get("exports", []))
    missing_ex = sorted(required_exports - exports)
    checks["exports"] = dict(
        pass_=not missing_ex,
        detail=("exports: " + ",".join(sorted(exports))) if not missing_ex
        else "missing exports: " + ", ".join(missing_ex))
    info["exports"] = sorted(exports)

    uniforms = parse_uniform_tokens(code)
    required_uniforms = set(mod.get("new_uniforms", []))
    if baseline_entry:
        required_uniforms |= set(baseline_entry.get("uniforms", []))
    missing_u = sorted(u for u in required_uniforms if not re.search(r"\b" + re.escape(u) + r"\b", code))
    checks["uniforms"] = dict(
        pass_=not missing_u,
        detail=("all R9 uniform tokens present (%d required, %d u* tokens)" % (len(required_uniforms), len(uniforms)))
        if not missing_u else "missing uniforms: " + ", ".join(missing_u))
    info["uniforms"] = sorted(uniforms)

    missing_m = [pat for pat in mod.get("markers", []) if not re.search(pat, code)]
    checks["contract"] = dict(
        pass_=not missing_m,
        detail=("%d contract markers present" % len(mod.get("markers", []))) if not missing_m
        else "missing markers: " + "; ".join(missing_m))
    info["markers_total"] = len(mod.get("markers", []))
    info["markers_missing"] = missing_m

    missing_soft = [pat for pat in mod.get("soft", []) if not re.search(pat, code, re.I)]
    info["soft_missing"] = missing_soft
    for pat in missing_soft:
        warns.append("soft feature marker not found (review): %s" % pat)

    bad_forbidden = [pat for pat in mod.get("forbidden", []) if re.search(pat, code)]
    if mod.get("forbidden"):
        checks["forbidden"] = dict(
            pass_=not bad_forbidden,
            detail="no forbidden patterns" if not bad_forbidden else "forbidden matched: " + "; ".join(bad_forbidden))

    imports = parse_imports(code)
    info["imports"] = imports
    if mod.get("deps"):
        bad = [s for s in imports if not (s == "three" or s.startswith("three/"))]
        checks["deps"] = dict(
            pass_=not bad,
            detail=("imports: " + ", ".join(imports)) if not bad else "non-three imports: " + ", ".join(bad))

    mr = count_math_random(code)
    info["math_random"] = mr
    if mod.get("no_random"):
        checks["determinism"] = dict(
            pass_=mr == 0,
            detail="no Math.random" if mr == 0 else "Math.random x%d in a new/R10 module" % mr)
    elif mr:
        base_mr = baseline_entry.get("math_random", 0) if baseline_entry else 0
        if mr > base_mr:
            warns.append("Math.random x%d (baseline %d)" % (mr, base_mr))

    hits = essl_scan(code)
    info["essl_hits"] = len(hits)
    checks["essl"] = dict(
        pass_=not hits,
        detail="ESSL 1.00 heuristic clean (%d GLSL literals)" % len(re.findall(r"`[^`]*`", code, re.S))
        if not hits else "ESSL 1.00 banned tokens: " + "; ".join("%s -> %s" % (h[1], h[2]) for h in hits[:4]))

    if mod.get("custom") == "env":
        checks.update(check_env_custom(code, warns))
    elif mod.get("custom") == "sky":
        checks.update(check_sky_custom(code, baseline_entry, warns))
    elif mod.get("custom") == "post":
        checks.update(check_post_custom(code, baseline_entry, warns))
    info["evidence"] = extract_evidence(code, mod)
    return checks, info


def check_env_custom(text, warns):
    out = {}
    m = re.search(r"FOG_NIGHT\s*=\s*([0-9.]+)(?:\s*\*\s*([0-9.]+))?", text)
    if m:
        rho = float(m.group(1)) * (float(m.group(2)) if m.group(2) else 1.0)
        out["fog_night"] = dict(pass_=0.0005 <= rho <= 0.0016,
                                detail="FOG_NIGHT=%.5f (R9 was 0.00105; sane band 0.0005-0.0016)" % rho)
    else:
        out["fog_night"] = dict(pass_=False, detail="FOG_NIGHT assignment not found")
    for k in ("DUSK", "DAY"):
        mm = re.search("FOG_%s\\s*=\\s*([0-9.]+)" % k, text)
        if mm:
            want = 0.00175 if k == "DUSK" else 0.00280
            out["fog_%s_unchanged" % k.lower()] = dict(
                pass_=abs(float(mm.group(1)) - want) < 1e-9,
                detail="FOG_%s=%s (R9 %.5f)" % (k, mm.group(1), want))
    return out


def check_sky_custom(text, baseline_entry, warns):
    out = {}
    base_fbm = (baseline_entry or {}).get("fbm_calls")
    now = count_fbm_sites(text)
    if base_fbm is None:
        out["fbm_delta"] = dict(pass_=True, detail="fbm sites %d (no R9 baseline count)" % now)
    else:
        d = now - base_fbm
        out["fbm_delta"] = dict(pass_=d <= 2,
                                detail="fbm call sites R9 %d -> R10 %d (delta %+d; WP +<=2)" % (base_fbm, now, d))
        if d < 0:
            warns.append("sky fbm sites reduced %d -> %d" % (base_fbm, now))
    return out


def check_post_custom(text, baseline_entry, warns):
    out = {}
    base_n = (baseline_entry or {}).get("texture2d_count")
    now = count_texture2d(text)
    if base_n is None:
        out["samples"] = dict(pass_=True, detail="texture2D( count %d (no R9 baseline count)" % now)
    else:
        d = now - base_n
        out["samples"] = dict(pass_=d <= 2,
                              detail="texture2D( taps R9 %d -> R10 %d (delta %+d; WP +<=2)" % (base_n, now, d))
    m = re.search(r"ANA_BLUR_STEPS\s*=\s*\[([^\]]*)\]", text)
    if m:
        steps = []
        raw = m.group(1)
        okparse = True
        for tok in raw.split(","):
            tok = re.sub(r"//.*", "", tok).strip()
            if not tok:
                continue
            mm = re.match(r"^([0-9.]+)\s*/\s*([0-9.]+)$", tok)
            if mm:
                steps.append(float(mm.group(1)) / float(mm.group(2)))
            elif re.match(r"^[0-9.]+$", tok):
                steps.append(float(tok))
            else:
                okparse = False
        if okparse and steps:
            sigma = 2.0 * math.sqrt(sum(s * s for s in steps))
            out["blur_sigma"] = dict(pass_=0.012 <= sigma <= 0.045,
                                     detail="ANA_BLUR_STEPS sigma=%.4f frame width (%d taps)" % (sigma, len(steps)))
    return out


# ───────────────────────────── GLB reader / stats ─────────────────────────────
def read_glb(path):
    data = open(path, "rb").read()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError("not a GLB (bad magic)")
    ver, total = struct.unpack_from("<II", data, 4)
    clen, ctype = struct.unpack_from("<II", data, 12)
    if ctype != 0x4E4F534A:
        raise ValueError("first chunk is not JSON")
    j = json.loads(data[20:20 + clen].decode("utf8"))
    bin_off = 20 + clen + 8
    if bin_off > len(data):
        bin_off = None
    return dict(data=data, json=j, bin_off=bin_off, bytes=len(data))


def glb_stats(g):
    j = g["json"]; acc = j.get("accessors", [])
    tris = verts = prims = 0
    node_tris = {}

    def mesh_tris(mi):
        t = 0
        for p in j["meshes"][mi].get("primitives", []):
            if p.get("mode", 4) != 4:
                continue
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                t += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                t += acc[pos]["count"] // 3
        return t

    for m in j.get("meshes", []):
        for p in m.get("primitives", []):
            prims += 1
            pos = p.get("attributes", {}).get("POSITION")
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                tris += acc[pos]["count"] // 3
            if pos is not None:
                verts += acc[pos]["count"]
    for n in j.get("nodes", []):
        if "mesh" in n:
            nm = n.get("name", "(unnamed)")
            node_tris[nm] = node_tris.get(nm, 0) + mesh_tris(n["mesh"])
    imgs = []
    bvs = j.get("bufferViews", [])
    if g["bin_off"] is not None:
        data = g["data"]; boff = g["bin_off"]
        for im in j.get("images", []):
            w = h = 0
            if "bufferView" in im:
                v = bvs[im["bufferView"]]
                b = data[boff + v.get("byteOffset", 0): boff + v.get("byteOffset", 0) + v["byteLength"]]
                if b[:8] == b"\x89PNG\r\n\x1a\n":
                    w, h = struct.unpack(">II", b[16:24])
                elif b[:2] == b"\xff\xd8":
                    i = 2
                    while i < len(b) - 9:
                        if b[i] != 0xFF:
                            i += 1; continue
                        mk = b[i + 1]
                        if mk in (0xC0, 0xC1, 0xC2):
                            h, w = struct.unpack(">HH", b[i + 5:i + 9]); break
                        i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
            imgs.append(dict(w=w, h=h, mime=im.get("mimeType", "")))
    mats = j.get("materials", [])
    return dict(tris=tris, verts=verts, prims=prims, bytes=g["bytes"], kb=g["bytes"] / 1024.0,
                meshes=len(j.get("meshes", [])), images=imgs,
                img_px=sum(i["w"] * i["h"] for i in imgs),
                imgMB=sum(i["w"] * i["h"] for i in imgs) * 4 / 1e6,
                maxRes=max([max(i["w"], i["h"]) for i in imgs] + [0]),
                matNames=[m.get("name", "") for m in mats],
                emissiveStrength=[m.get("extensions", {}).get("KHR_materials_emissive_strength", {}).get("emissiveStrength") for m in mats],
                nodeNames=[n.get("name", "") for n in j.get("nodes", [])],
                nodeTris=node_tris, extensionsUsed=j.get("extensionsUsed", []))


def _mat_mul(a, b):
    r = [0.0] * 16
    for c in range(4):
        for rr in range(4):
            s = 0.0
            for k in range(4):
                s += a[k * 4 + rr] * b[c * 4 + k]
            r[c * 4 + rr] = s
    return r


def _trs_matrix(n):
    if "matrix" in n:
        return [float(v) for v in n["matrix"]]
    t = n.get("translation", [0.0, 0.0, 0.0])
    q = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
    s = n.get("scale", [1.0, 1.0, 1.0])
    x, y, z, w = q
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return [
        (1 - 2 * (yy + zz)) * s[0], (2 * (xy + wz)) * s[0], (2 * (xz - wy)) * s[0], 0.0,
        (2 * (xy - wz)) * s[1], (1 - 2 * (xx + zz)) * s[1], (2 * (yz + wx)) * s[1], 0.0,
        (2 * (xz + wy)) * s[2], (2 * (yz - wx)) * s[2], (1 - 2 * (xx + yy)) * s[2], 0.0,
        float(t[0]), float(t[1]), float(t[2]), 1.0,
    ]


def _read_vec3(g, ai):
    j = g["json"]; a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
    off = g["bin_off"] + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or 12
    data = g["data"]
    if stride == 12:
        flat = struct.unpack_from("<" + "f" * (3 * a["count"]), data, off)
        return [(flat[i * 3], flat[i * 3 + 1], flat[i * 3 + 2]) for i in range(a["count"])]
    return [struct.unpack_from("<fff", data, off + i * stride) for i in range(a["count"])]


def node_local_bboxes(g):
    """{node_name: (min[3], max[3])} in each root mesh node's own frame."""
    j = g["json"]
    out = {}
    if g["bin_off"] is None:
        return out
    ident = [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
    nodes = j.get("nodes", [])
    scenes = j.get("scenes", [])
    roots = scenes[0].get("nodes", list(range(len(nodes)))) if scenes else list(range(len(nodes)))

    def walk(ni, P):
        n = nodes[ni]
        M = _mat_mul(P, _trs_matrix(n))
        G = P
        if "mesh" in n:
            mn = [1e30, 1e30, 1e30]; mx = [-1e30, -1e30, -1e30]
            for p in j["meshes"][n["mesh"]].get("primitives", []):
                pi = p.get("attributes", {}).get("POSITION")
                if pi is None:
                    continue
                for v in _read_vec3(g, pi):
                    wx = G[0] * v[0] + G[4] * v[1] + G[8] * v[2] + G[12]
                    wy = G[1] * v[0] + G[5] * v[1] + G[9] * v[2] + G[13]
                    wz = G[2] * v[0] + G[6] * v[1] + G[10] * v[2] + G[14]
                    if wx < mn[0]: mn[0] = wx
                    if wy < mn[1]: mn[1] = wy
                    if wz < mn[2]: mn[2] = wz
                    if wx > mx[0]: mx[0] = wx
                    if wy > mx[1]: mx[1] = wy
                    if wz > mx[2]: mx[2] = wz
            if mx[0] > mn[0] - 1e20:
                nm = n.get("name", "(unnamed %d)" % ni)
                if nm in out:
                    a, b = out[nm]
                    out[nm] = ([min(a[i], mn[i]) for i in range(3)], [max(b[i], mx[i]) for i in range(3)])
                else:
                    out[nm] = (mn, mx)
        for c in n.get("children", []):
            walk(c, M)

    for ri in roots:
        walk(ri, ident)
    return out


def _read_acc(g, ai):
    j = g["json"]; a = j["accessors"][ai]; bv = j["bufferViews"][a["bufferView"]]
    fmt, sz = COMP[a["componentType"]]; nc = NCOMP[a["type"]]
    off = g["bin_off"] + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or sz * nc
    data = g["data"]
    if stride == sz * nc:
        flat = struct.unpack_from("<" + fmt * (nc * a["count"]), data, off)
        return [flat[i * nc:(i + 1) * nc] for i in range(a["count"])], nc
    out = []
    for i in range(a["count"]):
        out.append(struct.unpack_from("<" + fmt * nc, data, off + i * stride))
    return out, nc


def shell_audit(g):
    """Per-node closure after welding at 0.1 mm; boundary edges outside sheet exceptions fail."""
    j = g["json"]
    mats = j.get("materials", [])
    mat_names = [m.get("name", "") for m in mats]
    out_nodes = {}
    mat_fc = {mn: dict(tris=0, sheet_tris=0, sheet_prims=0, prims=0, boundary_edges=0) for mn in mat_names}
    if g["bin_off"] is None:
        return dict(nodes=out_nodes, mats=mat_fc, ok=False)
    Q = 1e4
    for node in j.get("nodes", []):
        if "mesh" not in node:
            continue
        nm = node.get("name", "(unnamed)")
        mesh = j["meshes"][node["mesh"]]
        weld = {}; edges = {}

        def vid(x, y, z):
            k = (round(x * Q), round(y * Q), round(z * Q))
            u = weld.get(k)
            if u is None:
                u = len(weld); weld[k] = u
            return u

        tris_sum = 0; prims_n = 0
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                continue
            pi = prim.get("attributes", {}).get("POSITION")
            if pi is None:
                continue
            pos, _ = _read_acc(g, pi)
            if "indices" in prim:
                idx, _ = _read_acc(g, prim["indices"]); idx = [v[0] for v in idx]
            else:
                idx = list(range(len(pos)))
            nt = len(idx) // 3
            if nt == 0:
                continue
            prims_n += 1; tris_sum += nt
            mname = mat_names[prim["material"]] if prim.get("material") is not None and prim["material"] < len(mat_names) else "(none)"
            exempt = mname in SHEET_EXCEPTIONS
            e = mat_fc.setdefault(mname, dict(tris=0, sheet_tris=0, sheet_prims=0, prims=0, boundary_edges=0))
            e["tris"] += nt; e["prims"] += 1
            w_p = {}; ed_p = {}

            def vp(x, y, z, _w=w_p):
                k = (round(x * Q), round(y * Q), round(z * Q))
                u = _w.get(k)
                if u is None:
                    u = len(_w); _w[k] = u
                return u

            for t in range(nt):
                a, b, c = vp(*pos[idx[t * 3]]), vp(*pos[idx[t * 3 + 1]]), vp(*pos[idx[t * 3 + 2]])
                for u, v in ((a, b), (b, c), (c, a)):
                    k = (u, v) if u < v else (v, u)
                    ed_p[k] = ed_p.get(k, 0) + 1
            bnd_p = sum(1 for c in ed_p.values() if c == 1)
            if bnd_p > 0:
                e["sheet_tris"] += nt; e["sheet_prims"] += 1; e["boundary_edges"] += bnd_p
            for t in range(nt):
                a, b, c = vid(*pos[idx[t * 3]]), vid(*pos[idx[t * 3 + 1]]), vid(*pos[idx[t * 3 + 2]])
                for u, v in ((a, b), (b, c), (c, a)):
                    k = (u, v) if u < v else (v, u)
                    rec = edges.get(k)
                    if rec is None:
                        edges[k] = [1, exempt]
                    else:
                        rec[0] += 1
        if not prims_n:
            continue
        bnd_edges = [rec for rec in edges.values() if rec[0] == 1]
        b_bad = sum(1 for rec in bnd_edges if not rec[1])
        b_exempt = sum(1 for rec in bnd_edges if rec[1])
        out_nodes[nm] = dict(prims=prims_n, tris=tris_sum, boundary_all=len(bnd_edges),
                             boundary_open_non_sheet=b_bad, boundary_allowed_sheet=b_exempt,
                             closed=(b_bad == 0))
    ok = all(n["closed"] for n in out_nodes.values())
    return dict(nodes=out_nodes, mats=mat_fc, ok=ok)


def brief_checks(wb, node_tris, total_tris):
    out = []

    def add(cid, ok, det):
        out.append((cid, bool(ok), det))

    def ext(b):
        return [b[1][i] - b[0][i] for i in range(3)]

    def ctr(b):
        return [(b[0][i] + b[1][i]) / 2 for i in range(3)]

    for nd in GLB_NODES:
        b = wb.get(nd)
        if not b:
            add("%s:bbox" % nd, False, "node missing")
            add("%s:tris<=%d" % (nd, NODE_TRIS_CAP[nd]), False, "node missing")
            continue
        e = ext(b); c = ctr(b)
        base = b[0][1]; top = b[1][1]
        # Y-up bottom-center origin: bottom sits on y=0 (R9 kit convention allows a plinth sunk
        # up to ~6 m below the origin), footprint centred on x/z = 0.
        origin_ok = (_in(base, -6.0, 2.0) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.0)
        if nd == "sky_fan":
            ok = origin_ok and _in(e[0], 44, 72) and _in(e[2], 44, 72) and _in(e[1], 2, 48)
            det = "Ø %.1f x %.1f (48-64) height %.1f baseY %.1f ctr(%.1f,%.1f)" % (e[0], e[2], e[1], base, c[0], c[2])
        elif nd == "cloud_lens":
            mx = max(e[0], e[2]); mn = min(e[0], e[2])
            ok = origin_ok and _in(e[1], 115, 158) and _in(mx, 22, 38) and mn >= 3
            det = "H %.1f (120-150 tower) dish Ø %.1f x %.1f (24-32) baseY %.1f ctr(%.1f,%.1f)" % (
                e[1], e[0], e[2], base, c[0], c[2])
        elif nd == "holo_ribbon":
            mx = max(e[0], e[2]); mn = min(e[0], e[2])
            ok = origin_ok and _in(mx, 86, 126) and _in(mn, 3, 45) and _in(e[1], 8, 90)
            det = "L %.1f (90-120) W %.1f H %.1f baseY %.1f ctr(%.1f,%.1f)" % (
                mx, mn, e[1], base, c[0], c[2])
        else:
            ok = origin_ok; det = ""
        add("%s:bbox" % nd, ok, det)
        nt = node_tris.get(nd, 0)
        add("%s:tris<=%d" % (nd, NODE_TRIS_CAP[nd]), 0 < nt <= NODE_TRIS_CAP[nd], "%d tris" % nt)
    add("kit:tris<=%d" % GLB_TRIS_CAP, 0 < total_tris <= GLB_TRIS_CAP, "%d tris" % total_tris)
    add("kit:nodes3", all(nd in wb for nd in GLB_NODES),
        "mesh nodes present: %s" % ", ".join(nd for nd in GLB_NODES if nd in wb))
    return out


# ───────────────────────────── probes ─────────────────────────────
def run_probe(files, node, repo):
    files = [os.path.abspath(f) for f in files if f and os.path.isfile(f)]
    if not node or not files:
        return {}
    probe = os.path.join(HERE, "runtime_probe.mjs")
    if not os.path.isfile(probe):
        return {}
    rc, so, se = run([node, probe] + files, cwd=repo, timeout=240)
    try:
        js = json.loads(so.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {}
    return {os.path.basename(f): rec for f, rec in js.get("files", {}).items()}


def run_env_probe(env_path, sky_path, node, repo):
    probe = os.path.join(HERE, "env_probe.mjs")
    if not node or not env_path or not os.path.isfile(probe):
        return {}
    args = [node, probe, os.path.abspath(env_path)]
    if sky_path and os.path.isfile(sky_path):
        args.append(os.path.abspath(sky_path))
    rc, so, se = run(args, cwd=repo, timeout=240)
    try:
        return json.loads(so.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": (se or so)[-300:]}


def run_megacity_probe(mg_path, assets_dir, crown_glb, quality, node, repo):
    probe = os.path.join(HERE, "megacity_probe.mjs")
    if not node or not mg_path or not os.path.isfile(probe):
        return {"ok": False, "error": "probe unavailable"}
    args = [node, probe, os.path.abspath(mg_path), os.path.abspath(assets_dir),
            os.path.abspath(crown_glb) if crown_glb and os.path.isfile(crown_glb) else "-", quality]
    rc, so, se = run(args, cwd=repo, timeout=240)
    try:
        return json.loads(so.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": (se or so)[-400:]}


def _finite_nums(obj):
    if isinstance(obj, dict):
        return all(_finite_nums(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_finite_nums(v) for v in obj)
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        return math.isfinite(obj)
    return True


# ───────────────────────────── baseline snapshot (R9) ─────────────────────────────
def build_baseline_snapshot(repo):
    snap = {"schema": "rsb.round10_baseline_r9/v1", "gitHead": None, "files": {},
            "megacity": {}, "sky": {}, "environment": {}, "post": {}, "sky_holo": {},
            "night_show": {}, "thunder": {}, "wet_ground": {}}
    rc, so, _ = run(["git", "rev-parse", "HEAD"], cwd=repo)
    if rc == 0:
        snap["gitHead"] = so.strip()
    node = find_node(repo)
    paths = []
    for mod in JS_MODULES:
        rel = mod["baseline"]
        if not rel:
            continue
        p = os.path.join(repo, rel)
        if not os.path.isfile(p):
            continue
        text = open(p, encoding="utf8").read()
        code = strip_js_comments(text)
        paths.append(p)
        entry = {
            "sha256": sha256_file(p), "lines": text.count("\n") + 1, "bytes": os.path.getsize(p),
            "exports": sorted(parse_exports(code)),
            "uniforms": sorted(parse_uniform_tokens(code)),
            "math_random": count_math_random(code),
        }
        if mod["file"] == "post.js":
            entry["uniforms"] = sorted(set(entry["uniforms"]) | {"tDiffuse", "tInput", "tStreak"})
            entry["texture2d_count"] = count_texture2d(code)
        if mod["file"] == "sky.js":
            entry["fbm_calls"] = count_fbm_sites(code)
        snap["files"][rel] = entry
    recs = run_probe(paths, node, repo)
    for rel, entry in snap["files"].items():
        rec = recs.get(os.path.basename(rel))
        if not rec or not rec.get("ok"):
            continue
        entry["runtime_keys"] = rec.get("keys")
        if rec.get("returnKeys"):
            entry["returnKeys"] = rec["returnKeys"]
    r = recs.get("megacity.js") or {}
    for k in ("assets", "planHash", "layoutHash", "layoutLens", "showMountCount",
              "showMountByNode", "showMountHosts", "showMountScales", "showNodeNames",
              "showAnchorNodes", "hostAnchorHosts"):
        if r.get(k) is not None:
            snap["megacity"][k] = r[k]
    r = recs.get("sky.js") or {}
    if r.get("uniformKeys"):
        snap["sky"]["uniformKeys"] = r["uniformKeys"]
    r = recs.get("post.js") or {}
    snap["post"] = {"curves": r.get("curves"), "starStep": r.get("starStep"),
                    "uniforms": snap["files"].get("src/fx/post.js", {}).get("uniforms", []),
                    "texture2d_count": snap["files"].get("src/fx/post.js", {}).get("texture2d_count")}
    r = recs.get("sky_holo.js") or {}
    if r.get("poses"):
        snap["sky_holo"]["poses"] = r["poses"]
    r = recs.get("night_show.js") or {}
    if r.get("timing"):
        snap["night_show"]["timing"] = r["timing"]
    if r.get("state0"):
        snap["night_show"]["stateKeys"] = sorted(r["state0"].keys())
    r = recs.get("thunder_lightning.js") or {}
    if r.get("config"):
        snap["thunder"]["config"] = r["config"]
    r = recs.get("wet_ground.js") or {}
    if r.get("tune"):
        snap["wet_ground"]["tune"] = r["tune"]
    r = recs.get("environment.js") or {}
    if r.get("stateKeys"):
        snap["environment"]["stateKeys"] = r["stateKeys"]
    if r.get("tune"):
        snap["environment"]["tune"] = r["tune"]
    env_rel = "src/world/environment.js"
    env_p = os.path.join(repo, env_rel)
    sky_p = os.path.join(repo, "src/world/sky.js")
    if os.path.isfile(env_p):
        ep = run_env_probe(env_p, sky_p if os.path.isfile(sky_p) else None, node, repo)
        if ep.get("ok"):
            snap["environment"]["dayt24"] = [
                {"state": p["state"], "moonDir": p["moonDir"], "sunPos": p["sunPos"],
                 "sunTarget": p["sunTarget"], "setSun": p["setSun"]} for p in ep["points"]]
    return snap


def load_baseline(repo):
    try:
        with open(BASELINE_SNAPSHOT, encoding="utf8") as f:
            return json.load(f), True
    except Exception:  # noqa: BLE001
        return build_baseline_snapshot(repo), False


# ───────────────────────────── m12 GLB verification ─────────────────────────────
def locate_crown_audit(swarm, glb_path):
    cands = []
    if glb_path:
        d = os.path.dirname(os.path.abspath(glb_path))
        for up in (d, os.path.dirname(d), os.path.dirname(os.path.dirname(d))):
            cands += sorted(glob.glob(os.path.join(up, "audits", "*audit*.json")))
            cands += sorted(glob.glob(os.path.join(up, "**", "*mega_sky_crown*.json"), recursive=True))
    if swarm and os.path.isdir(swarm):
        cands += sorted(glob.glob(os.path.join(swarm, "m12", "**", "*.json"), recursive=True))
    seen = set()
    for p in cands:
        if p in seen or not os.path.isfile(p) or os.path.getsize(p) > 4_000_000:
            continue
        seen.add(p)
        try:
            j = json.load(open(p, encoding="utf8"))
        except Exception:  # noqa: BLE001
            continue
        if isinstance(j, dict) and isinstance(j.get("totals"), dict) and "inverted_closed_shells" in j["totals"]:
            return p
    return None


def verify_glb(name, path, repo, swarm, allow_missing_audit=False, integrated=False):
    r = dict(asset=name, member=GLB_MEMBER, path=path, found=bool(path), checks={}, info={},
             errors=[], warnings=[])

    def chk(k, ok, detail=""):
        r["checks"][k] = dict(pass_=bool(ok), detail=detail)
        if not ok:
            r["errors"].append("%s: %s" % (k, detail))

    if not path or not os.path.isfile(path):
        for k in ("exists", "budget", "palette", "nodes", "brief", "three_load_check",
                  "closed_shells", "audit"):
            chk(k, False, "file not found (expected m12/out/%s.glb)" % name)
        r["pass_"] = False
        return r
    chk("exists", True, os.path.relpath(path, repo) if path.startswith(repo) else path)
    try:
        g = read_glb(path)
    except Exception as e:  # noqa: BLE001
        for k in ("budget", "palette", "nodes", "brief", "three_load_check", "closed_shells", "audit"):
            chk(k, False, "unreadable GLB: %s" % e)
        r["pass_"] = False
        return r
    st = glb_stats(g)
    r["info"].update({k: st[k] for k in ("tris", "verts", "kb", "imgMB", "maxRes", "matNames",
                                          "emissiveStrength", "prims", "meshes", "extensionsUsed")})
    r["info"]["mats"] = len(st["matNames"])
    r["info"]["images"] = len(st["images"])
    r["info"]["nodeCount"] = len(st["nodeNames"])
    r["info"]["nodeTris"] = st["nodeTris"]
    r["info"]["sha256"] = sha256_file(path)
    r["info"]["bytes"] = st["bytes"]

    # budget: official art_budget_check.py (prop_kit class)
    budget_py = os.path.join(repo, "docs", "GDD-refs", "m14", "art_budget_check.py")
    if os.path.isfile(budget_py):
        line = []; rc = 1; so = ""; se = ""
        for _attempt in range(2):
            rc, so, se = run([sys.executable, budget_py, "--repo", repo, path])
            line = [l for l in so.splitlines() if l.startswith(name + " ")]
            if line and rc == 0:
                break
        chk("budget", rc == 0 and bool(line),
            (line[0].split(None, 1)[1] if line else (last_line(so) or last_line(se) or "?")))
        r["info"]["budget_line"] = line[0] if line else ""
    else:
        chk("budget", False, "art_budget_check.py missing at %s" % budget_py)

    # palette + emissive strengths (exact R9 kit ladder 5 / 4.5 / 4 / 6 / 5)
    bad = [m for m in st["matNames"] if m not in CROWN_PALETTE]
    detail = []; ok = True
    if not st["matNames"]:
        ok = False; detail.append("no materials")
    if bad:
        ok = False; detail.append("non-palette materials: %s" % ", ".join(repr(b) for b in bad))
    if len(st["matNames"]) > MAX_MATERIALS:
        ok = False; detail.append("%d materials > %d" % (len(st["matNames"]), MAX_MATERIALS))
    neon_present = [m for m in st["matNames"] if m in NEON_NAMES]
    if not neon_present:
        ok = False; detail.append("no neon_* material")
    bad_em = []
    for i, mn in enumerate(st["matNames"]):
        if mn in NEON_NAMES:
            es = st["emissiveStrength"][i]
            want = EMISSIVE_STRENGTH[mn]
            if es is None or abs(float(es) - want) > 0.011:
                bad_em.append("%s(emissiveStrength=%s want %.1f)" % (mn, es, want))
    if bad_em:
        ok = False; detail.append("emissive strength ladder: " + ", ".join(bad_em))
    if neon_present and "KHR_materials_emissive_strength" not in (st["extensionsUsed"] or []):
        ok = False; detail.append("extensionsUsed lacks KHR_materials_emissive_strength")
    chk("palette", ok, "; ".join(detail) if detail else "%d mats all palette; neon=%s; emissive ladder ok" % (
        len(st["matNames"]), ",".join(neon_present)))

    # nodes
    nn = set(st["nodeNames"])
    miss = [n for n in GLB_NODES if n not in nn]
    chk("nodes", not miss,
        ("all 3 required nodes present: " + ",".join(GLB_NODES)) if not miss
        else "missing: " + ", ".join(miss))

    # brief geometry
    try:
        wb = node_local_bboxes(g)
        bc = brief_checks(wb, st["nodeTris"], st["tris"])
        fails = [x for x in bc if not x[1]]
        r["info"]["brief"] = {cid: dict(ok=ok_, detail=det) for cid, ok_, det in bc}
        r["info"]["bbox"] = {k: [round(v, 2) for v in v[0]] + [round(v, 2) for v in v[1]]
                             for k, v in sorted(wb.items())}
        chk("brief", not fails,
            ("%d/%d brief checks pass: " % (len(bc), len(bc)) + "; ".join("%s [%s]" % (c, d) for c, _, d in bc))
            if not fails else "; ".join("%s: %s" % (c, d) for c, _, d in fails))
    except Exception as e:  # noqa: BLE001
        chk("brief", False, "bbox/brief error: %s" % e)

    # three_load_check
    node = find_node(repo)
    tlc = os.path.join(repo, ".ultramath", "smy2cen3n", "m16", "scripts", "three_load_check.mjs")
    if node and os.path.isfile(tlc):
        rc, so, se = run([node, tlc, path], cwd=repo)
        ok = False; det = ""
        try:
            js = json.loads(so.strip().splitlines()[-1])
            rec = js.get("files", {}).get(path) or next(iter(js.get("files", {}).values()), {})
            ok = bool(js.get("ok")) and bool(rec.get("ok"))
            det = "meshes=%s tris=%s nodes=%s" % (rec.get("meshes"), rec.get("tris"), rec.get("nodeCount"))
            if ok:
                r["info"]["three_bbox"] = rec.get("bbox")
                r["info"]["three_tris"] = rec.get("tris")
                if rec.get("tris") is not None and rec.get("tris") != st["tris"]:
                    r["warnings"].append("three tris %s != raw %s" % (rec.get("tris"), st["tris"]))
        except Exception as e:  # noqa: BLE001
            det = "parse error: %s | %s" % (e, (se or so)[:160])
        chk("three_load_check", ok, det)
    else:
        chk("three_load_check", False, "node or three_load_check.mjs missing (%s, %s)" % (node, tlc))

    # closed shells (own 0.1 mm weld audit)
    try:
        sh = shell_audit(g)
        open_nodes = ["%s(%d open boundary edges, %d tris)" % (k, v["boundary_open_non_sheet"], v["tris"])
                      for k, v in sorted(sh["nodes"].items()) if not v["closed"]]
        ok = not open_nodes
        nclosed = sum(1 for v in sh["nodes"].values() if v["closed"])
        det = "%d/%d mesh nodes closed (welded 0.1 mm, 0 non-sheet boundary edges)" % (nclosed, len(sh["nodes"]))
        if open_nodes:
            det = "open nodes: " + "; ".join(open_nodes[:8])
        chk("closed_shells", ok, det)
        r["info"]["nodes_closed"] = nclosed
        r["info"]["nodes_total"] = len(sh["nodes"])
        r["info"]["sheet_forecast"] = sorted([mn for mn, e in sh["mats"].items() if e["sheet_prims"] > 0])
        r["info"]["boundary_edges_total"] = sum(v["boundary_all"] for v in sh["nodes"].values())
    except Exception as e:  # noqa: BLE001
        chk("closed_shells", False, "audit error: %s" % e)

    # member visual_audit JSON — WP: bnd=nm=deg=inv=float=inter=copl=0
    ap = locate_crown_audit(swarm, path)
    if not ap:
        det = "visual_audit json for %s not found (expected m12/audits/audit_%s.json)" % (name, name)
        if allow_missing_audit or integrated:
            r["checks"]["audit"] = dict(pass_=True, detail="WARN " + det)
            r["warnings"].append(det)
        else:
            chk("audit", False, det)
    else:
        try:
            aj = json.load(open(ap, encoding="utf8"))
            t = aj.get("totals", {})
            inv = int(t.get("inverted_closed_shells", -1))
            deg = int(t.get("degenerate_faces", -1))
            nm = int(t.get("nonmanifold_edges", -1))
            bnd = int(t.get("boundary_edges", -1))
            flo = int(aj.get("n_floating", aj.get("floating", -1)))
            inter = int(aj.get("n_intersecting_object_pairs", aj.get("intersecting_object_pairs", -1)))
            copl = int(aj.get("n_coplanar_pairs", aj.get("coplanar_pairs", -1)))
            gap = int(aj.get("n_loose_gap", aj.get("loose_gap", 0)))
            vals = dict(inv=inv, nm=nm, deg=deg, bnd=bnd, flo=flo, inter=inter, copl=copl)
            ok = all(v == 0 for v in vals.values())
            det = "inv=%d nm=%d deg=%d bnd=%d float=%d inter=%d copl=%d (gap=%d) [%s]" % (
                inv, nm, deg, bnd, flo, inter, copl, gap, os.path.relpath(ap, repo))
            chk("audit", ok, det)
            r["info"]["audit"] = dict(file=os.path.relpath(ap, repo), **vals, loose_gap=gap)
            if gap:
                r["warnings"].append("audit loose_gap=%d" % gap)
        except Exception as e:  # noqa: BLE001
            chk("audit", False, "audit json unreadable: %s" % e)

    # determinism evidence: m12 audits sha256_run1/run2 or sha256*.txt
    try:
        mdir = os.path.dirname(os.path.dirname(os.path.abspath(path)))
        shas = []
        for sp in sorted(glob.glob(os.path.join(mdir, "audits", "sha256*.txt"))):
            txt = open(sp, encoding="utf8", errors="replace").read()
            mm = re.search(r"\b[0-9a-f]{64}\b", txt)
            if mm:
                shas.append((os.path.basename(sp), mm.group(0)))
        if len(shas) >= 2:
            same = len(set(s for _, s in shas)) == 1
            r["checks"]["determinism"] = dict(
                pass_=same, detail="two build sha256 %s (%s)" % ("identical" if same else "DIFFER",
                                                                 ", ".join("%s=%s" % (n, s[:12]) for n, s in shas)))
            if not same:
                r["errors"].append("determinism: sha256 differs between builds")
        elif shas:
            cur = sha256_file(path)
            r["checks"]["determinism"] = dict(
                pass_=True, detail="WARN single sha256 log (%s=%s; current glb %s)" % (
                    shas[0][0], shas[0][1][:12], cur[:12]))
            if shas[0][1] != cur:
                r["warnings"].append("sha256 log %s != current glb sha %s" % (shas[0][1][:16], cur[:16]))
        else:
            r["checks"]["determinism"] = dict(pass_=True, detail="WARN no sha256 logs in m12/audits")
    except Exception:  # noqa: BLE001
        pass
    r["pass_"] = all(c["pass_"] for c in r["checks"].values())
    return r


def png_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        w, h = struct.unpack(">II", head[16:24])
        return (w, h)
    except Exception:  # noqa: BLE001
        return None


def previews_check(swarm, member, min_n, label=None):
    d = os.path.join(swarm, member, "previews")
    files = sorted(glob.glob(os.path.join(d, "*.png")))
    n = len(files)
    ok = n >= min_n
    det = "%d preview PNG(s) in %s" % (n, os.path.relpath(d, REPO_DEFAULT) if d.startswith(REPO_DEFAULT) else d)
    if files:
        det += ": " + ", ".join(os.path.basename(f) for f in files[:8])
    return dict(check=label or ("%s previews (>=%d png)" % (member, min_n)), pass_=ok, detail=det)


# ───────────────────────────── runtime contract checks ─────────────────────────────
def _cnt_pair(c):
    if not isinstance(c, dict):
        return 0, 0
    ds = [x for x in (c.get("draws"), c.get("activeDraws"), c.get("maxDraws")) if isinstance(x, (int, float))]
    ts = [x for x in (c.get("tris"), c.get("maxTris")) if isinstance(x, (int, float))]
    return (max(ds) if ds else 0), (max(ts) if ts else 0)


def env24_check(ep, base_snap):
    base = (base_snap.get("environment") or {}).get("dayt24")
    if not base:
        return dict(pass_=True, detail="WARN R9 dayT24 baseline missing (regenerate --snapshot before integration)")
    if not ep or not ep.get("ok"):
        return dict(pass_=False, detail="env probe failed: " + str((ep or {}).get("error", "no output"))[:200])
    pts = ep.get("points") or []
    if len(pts) != 24 or len(base) != 24:
        return dict(pass_=False, detail="expected 24 points, got %d (baseline %d)" % (len(pts), len(base)))
    keys = ("state", "moonDir", "sunPos", "sunTarget", "setSun")
    mism = []
    for i, (a, b) in enumerate(zip(base, pts)):
        for k in keys:
            ja = json.dumps(a.get(k), sort_keys=True)
            jb = json.dumps(b.get(k), sort_keys=True)
            if ja != jb:
                # pinpoint sub-key for state
                if k == "state" and isinstance(a.get(k), dict) and isinstance(b.get(k), dict):
                    sub = [sk for sk in sorted(set(a[k]) | set(b[k]))
                           if json.dumps(a[k].get(sk), sort_keys=True) != json.dumps(b[k].get(sk), sort_keys=True)]
                    mism.append("dayT=%d state.%s" % (i, ",".join(sub[:4])))
                else:
                    mism.append("dayT=%d %s" % (i, k))
                break
    if mism:
        return dict(pass_=False, detail="bit-identity broken at %d/24 points: %s" % (len(mism), "; ".join(mism[:6])))
    return dict(pass_=True, detail="24/24 dayT points bit-identical to R9 (state 15 keys + sun/moon dirs + sky.setSun 7 args)")


def runtime_checks(mod, rec, base_snap, warns, strict_import=False, text=""):
    fn = mod["file"]
    checks = {}
    if not rec:
        checks["runtime"] = dict(pass_=not strict_import,
                                 detail="WARN runtime probe unavailable" if not strict_import else "runtime probe unavailable")
        return checks
    if not rec.get("ok"):
        checks["runtime"] = dict(pass_=False, detail="import failed: " + str(rec.get("error", ""))[:240])
        return checks
    keys = set(rec.get("keys", []))
    req = set(mod.get("new_exports", []))
    b = base_snap.get("files", {}).get(mod["baseline"]) if mod.get("baseline") else None
    if b:
        req |= set(b.get("runtime_keys") or b.get("exports") or [])
    miss = sorted(req - keys)
    checks["runtime_exports"] = dict(
        pass_=not miss,
        detail=("import keys: " + ",".join(sorted(keys)))[:200] if not miss
        else "missing at runtime: " + ", ".join(miss))
    if b and b.get("returnKeys") and rec.get("returnKeys"):
        missf = sorted(set(b["returnKeys"]) - set(rec["returnKeys"]))
        checks["runtime_fields"] = dict(
            pass_=not missf,
            detail=("%d returned keys (R9 baseline %d all present)" % (len(rec["returnKeys"]), len(b["returnKeys"])))
            if not missf else "missing R9 return keys: " + ", ".join(missf))
    if rec.get("probeError"):
        checks["runtime_contract"] = dict(pass_=False, detail="probe error: " + str(rec["probeError"])[:220])
        return checks

    if fn == "environment.js":
        tune = rec.get("tune") or {}
        old = mod.get("tune_old", [])
        miss_t = [k for k in old if k not in tune]
        bad_t = [k for k in old if k in tune and not (isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9)]
        newk = sorted(set(tune) - set(old))
        warm_exact = all(k in tune for k in ("nightKeyWarm", "nightFillWarm"))
        warm_name = len([k for k in newk if re.search(r"warm|temp|key|fill", k, re.I)]) >= 2
        warm_ok = warm_exact or warm_name
        storm_ok = ("stormLift" in tune) or any(re.search(r"storm.*lift|lift.*storm", k, re.I) for k in newk)
        if not warm_exact and warm_ok:
            warns.append("m1 new warm tune keys named %s (suggested nightKeyWarm/nightFillWarm)" % newk)
        vals_ok = True
        for k in newk:
            v = tune[k]
            if not (isinstance(v, (int, float)) and math.isfinite(v) and 0.0 <= v <= 6.0):
                vals_ok = False
        sk = set(rec.get("stateKeys", []))
        state_ok = (sk == set(STATE_KEYS) and len(rec.get("stateKeys", [])) == 15)
        flashed = rec.get("flash")
        flash_ok = isinstance(flashed, (int, float)) and abs(flashed) <= 1e-9
        ok = (not miss_t and not bad_t and len(newk) >= 2 and warm_ok and storm_ok and vals_ok
              and state_ok and flash_ok and rec.get("hasUpdate") and rec.get("hasToggleWeather"))
        parts = ["tune=%s" % json.dumps(tune, sort_keys=True), "newKeys=%s" % newk,
                 "stateKeys=%d flash=%s" % (len(sk), flashed)]
        if miss_t: parts.append("missing old tune keys: " + ",".join(miss_t))
        if bad_t: parts.append("old tune defaults must be 1: " + ",".join(bad_t))
        if len(newk) < 2: parts.append("need >=2 new warm tune knobs")
        if not warm_ok: parts.append("warm knob names not found")
        if not storm_ok: parts.append("stormLift knob not found")
        if not vals_ok: parts.append("new tune values out of [0,6] / non-finite")
        if not state_ok: parts.append("state keys changed: missing=%s extra=%s" % (
            sorted(set(STATE_KEYS) - sk), sorted(sk - set(STATE_KEYS))))
        if not flash_ok: parts.append("flash must start at 0")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "wet_ground.js":
        tune = rec.get("tune") or {}
        tks = ["wetness", "refl", "ripple"]
        tune_ok = all(k in tune and isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9 for k in tks)
        has_show = rec.get("hasSetShow") is True or bool(re.search(r"state\.show", text))
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        ok = (tune_ok and has_show and "setShowError" not in rec and draws <= 1 and tris <= 5000
              and rec.get("hasMap") is not True and _finite_nums(c))
        parts = ["tune=%s" % json.dumps(tune, sort_keys=True), "setShow=%s" % rec.get("hasSetShow"),
                 "counts=%s" % json.dumps(c, sort_keys=True)[:170]]
        if not tune_ok: parts.append("tune defaults must be wetness=refl=ripple=1")
        if not has_show: parts.append("needs setShow(level) or state.show read")
        if rec.get("setShowError"): parts.append("setShow error: " + str(rec["setShowError"])[:100])
        if draws > 1: parts.append("draws %s > 1" % draws)
        if tris > 5000: parts.append("tris %s > 5000" % tris)
        if rec.get("hasMap") is True: parts.append("material has a texture map (WP: 0 textures)")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "thunder_lightning.js":
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        fl0, fl5 = rec.get("flash0"), rec.get("flash5")
        cfg = rec.get("config") or {}
        ci = cfg.get("clearInterval"); si = cfg.get("stormInterval")
        int_ok = True; iparts = []
        if isinstance(ci, list) and len(ci) == 2:
            good = ci[0] >= 12 - 1e-9 and ci[1] <= 26 + 1e-9 and ci[1] >= ci[0]
            int_ok = int_ok and good
            iparts.append("clear=%s" % ci)
        else:
            iparts.append("clear=?"); int_ok = False
        if isinstance(si, list) and len(si) == 2:
            good = si[0] >= 4 - 1e-9 and si[1] <= 9 + 1e-9 and si[1] >= si[0]
            int_ok = int_ok and good
            iparts.append("storm=%s" % si)
        else:
            iparts.append("storm=?"); int_ok = False
        trig_ok = "triggerError" not in rec and isinstance(rec.get("flashTrigger"), (int, float))
        bounds_ok = all(isinstance(x, (int, float)) and -1e-9 <= x <= 1 + 1e-9 for x in (fl0, fl5))
        ok = (draws <= 3 and tris <= 6000 and int_ok and trig_ok and bounds_ok and _finite_nums(c))
        parts = ["draws=%s tris=%s" % (draws, tris), " ".join(iparts),
                 "flash=[%s,%s,trig=%s,%s]" % (fl0, fl5, rec.get("flashTrigger"), rec.get("flashTrigger3")),
                 "counts=%s" % json.dumps(c, sort_keys=True)[:140]]
        if draws > 3: parts.append("draws %s > 3" % draws)
        if tris > 6000: parts.append("tris %s > 6000" % tris)
        if not int_ok: parts.append("schedule must be clear 12-26 s / storm 4-9 s")
        if rec.get("triggerError"): parts.append("trigger error: " + str(rec["triggerError"])[:100])
        if not bounds_ok: parts.append("flash out of [0,1]")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "night_audio.js":
        c = rec.get("counts") or {}
        nodes = c.get("nodes")
        ok = rec.get("noopOk") is True and (nodes in (0, None)) and rec.get("hasAudioContext") is False
        parts = ["noopOk=%s AudioContext=%s counts=%s" % (rec.get("noopOk"), rec.get("hasAudioContext"),
                 json.dumps(c, sort_keys=True)[:150])]
        if rec.get("noopError"): parts.append("error: " + str(rec["noopError"])[:120])
        if nodes not in (0, None): parts.append("counts.nodes=%s must be 0 without AudioContext" % nodes)
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "night_show.js":
        st0 = rec.get("state0") or {}
        stt = rec.get("stateAfterTrigger") or {}
        need = {"active", "phase", "level", "t", "cycle", "program", "pre"}
        miss_s = sorted(need - set(st0.keys()))
        ok = (rec.get("runOk") is True and not miss_s and stt.get("active") is True
              and "triggerError_B" not in rec and "triggerError_num1" not in rec)
        prog_b = (rec.get("stateTrigger_B") or {}).get("program")
        prog_n = (rec.get("stateTrigger_num1") or {}).get("program")
        if prog_b == st0.get("program") and prog_n == st0.get("program"):
            warns.append("night_show trigger('B')/trigger(1) left state.program=%s unchanged" % st0.get("program"))
        timing = rec.get("timing") or {}
        t_ok = True
        if timing:
            t_ok = abs(float(timing.get("period", -1)) - 120.0) < 1e-9 and abs(float(timing.get("duration", -1)) - 28.0) < 1e-9
            if not t_ok:
                ok = False
        parts = ["state0=%s" % json.dumps(st0, sort_keys=True)[:200],
                 "trigger(program): B->%s num1->%s" % (prog_b, prog_n),
                 "timing.period=%s duration=%s" % (timing.get("period"), timing.get("duration"))]
        if miss_s: parts.append("state missing: " + ",".join(miss_s))
        if stt.get("active") is not True: parts.append("trigger() did not set active=true")
        if not t_ok: parts.append("timing must be period=120 duration=28")
        if rec.get("runError"): parts.append("error: " + str(rec["runError"])[:120])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "sky.js":
        uk = set(rec.get("uniformKeys", []))
        base_u = set((base_snap.get("sky") or {}).get("uniformKeys", []))
        miss_u = sorted(base_u - uk)
        s, f, g = rec.get("uShow"), rec.get("uFlash"), rec.get("uGlowW")
        def_ok = (isinstance(g, (int, float)) and 0.2 <= g <= 2.0
                  and isinstance(s, (int, float)) and abs(s) <= 1e-9
                  and isinstance(f, (int, float)) and abs(f) <= 1e-9)
        ok = not miss_u and def_ok and rec.get("hasSetSun") and rec.get("hasEnvScene")
        parts = ["uniforms=%d uGlowW=%s uShow=%s uFlash=%s new=%s" % (
            len(uk), g, s, f, sorted(uk - base_u))]
        if miss_u: parts.append("missing R9 uniforms: " + ",".join(miss_u))
        if not def_ok: parts.append("defaults must be uGlowW in [0.2,2], uShow=0, uFlash=0")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "post.js":
        cur = rec.get("curves") or {}
        expect = {"cyberAnamorphicStrength": (0.15, 0.85), "cyberAnaThreshold": (0.75, 1.25),
                  "cyberStarburstAmount": (0.15, 0.75), "cyberChromaticAmount": (0.0002, 0.0021)}
        ok = True; parts = []
        for k, (lo, hi) in expect.items():
            v = cur.get(k)
            if not isinstance(v, (int, float)):
                ok = False; parts.append("%s=%s" % (k, v))
            else:
                good = lo <= v <= hi
                ok = ok and good
                parts.append("%s=%.5f%s" % (k, v, "" if good else " OUT[%s,%s]" % (lo, hi)))
        for k, v in cur.items():
            if not isinstance(v, (int, float)):
                ok = False; parts.append("%s non-finite" % k)
        if rec.get("starStep") is not None and not isinstance(rec.get("starStep"), (int, float)):
            ok = False; parts.append("STARBURST_STEP non-numeric")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "neon_life.js":
        tune = rec.get("tune") or {}
        tks = ["beam", "pillar", "traffic", "beacon"]
        tune_ok = all(k in tune and isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9 for k in tks)
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        ok = (tune_ok and rec.get("hasSetShow") is True and "setShowError" not in rec
              and draws <= 4 and tris <= 3000 and _finite_nums(c))
        parts = ["tune=%s counts=%s" % (json.dumps(tune, sort_keys=True),
                 json.dumps(c, sort_keys=True)[:170])]
        if not tune_ok: parts.append("tune defaults must be beam=pillar=traffic=beacon=1")
        if rec.get("hasSetShow") is not True: parts.append("setShow missing")
        if rec.get("setShowError"): parts.append("setShow error: " + str(rec["setShowError"])[:100])
        if draws > 4: parts.append("draws %s > 4" % draws)
        if tris > 3000: parts.append("tris %s > 3000" % tris)
        if tris > 2768: warns.append("neon_life tris %s above R9 2768" % tris)
        if rec.get("countsStd"):
            parts.append("std=%s" % json.dumps(rec["countsStd"], sort_keys=True)[:110])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "sky_holo.js":
        tune = rec.get("tune") or {}
        tune_ok = ("intensity" in tune and isinstance(tune["intensity"], (int, float))
                   and abs(tune["intensity"] - 1.0) <= 1e-9)
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        holo_ok = True
        if isinstance(c.get("holograms"), (int, float)) and c.get("holograms") < 6:
            holo_ok = False
        # R9 four anchors untouched
        base_poses = (base_snap.get("sky_holo") or {}).get("poses") or []
        poses = rec.get("poses") or []
        by_key = {}
        for p in poses:
            if isinstance(p, dict):
                by_key[p.get("key") or p.get("name")] = p
        pose_miss = []
        for bp in base_poses:
            k = bp.get("key") or bp.get("name")
            rp = by_key.get(k)
            if not rp:
                pose_miss.append("%s missing" % k); continue
            for fld in ("x", "y", "z", "ry"):
                if abs(float(rp.get(fld, 1e9)) - float(bp.get(fld, 0.0))) > 1e-6:
                    pose_miss.append("%s.%s %s != %s" % (k, fld, rp.get(fld), bp.get(fld)))
        ok = (tune_ok and rec.get("hasSetShow") is True and "setShowError" not in rec
              and 4 <= draws <= 6 and tris <= 3000 and _finite_nums(c) and holo_ok and not pose_miss)
        parts = ["tune=%s counts=%s" % (json.dumps(tune, sort_keys=True),
                 json.dumps(c, sort_keys=True)[:180]), "poses=%d (R9 4 anchors %s)" % (
                 len(poses), "unchanged" if not pose_miss else "CHANGED")]
        if not tune_ok: parts.append("tune.intensity default must be 1")
        if rec.get("hasSetShow") is not True: parts.append("setShow missing")
        if rec.get("setShowError"): parts.append("setShow error: " + str(rec["setShowError"])[:100])
        if not (4 <= draws <= 6): parts.append("draws %s not in 4-6" % draws)
        if tris > 3000: parts.append("tris %s > 3000" % tris)
        if not holo_ok: parts.append("counts.holograms < 6 (needs +2 low-altitude bodies)")
        if pose_miss: parts.append("R9 anchors moved: " + "; ".join(pose_miss[:4]))
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "megacity.js":
        bm = base_snap.get("megacity", {})
        lh_ok = rec.get("layoutHash") == TARGETS["layout_hash"] and rec.get("layoutHash") == bm.get("layoutHash")
        exports_ok = rec.get("hasComputeCrownMounts") is True and bool(rec.get("crownExports"))
        assets_ok = rec.get("hasCrownAsset") is True and rec.get("hasShowArraysAsset") is True
        base_by = bm.get("showMountByNode") or {"beam_pod": 18, "ring_emitter": 1, "holo_lens": 2, "laser_mast": 6}
        sm_factory_marked = rec.get("showMountCount") == 41 and rec.get("showMountCrownCount") == 14
        sm_base_ok = ((rec.get("showMountCount") or 0) >= 27 and rec.get("showMountByNodeBase") == base_by)
        sm_ok = sm_base_ok
        if not sm_factory_marked:
            warns.append("computeShowMounts returns %s mounts (crown %s); the factory showMounts superset "
                         "(41 / 14 crown:true) is enforced by probe_stats" % (
                             rec.get("showMountCount"), rec.get("showMountCrownCount")))
        cm = rec.get("crownByNode") or {}
        cn_ok = (rec.get("crownMountCount") == 14
                 and cm == {"sky_fan": 6, "cloud_lens": 2, "holo_ribbon": 6})
        # mount placement sanity vs the WP table
        hv = rec.get("crownByHostNode") or {}
        yfail = []

        def chk_mount(key, n, ylo, yhi):
            e = hv.get(key)
            if not e or e.get("n") != n:
                yfail.append("%s count %s != %d" % (key, (e or {}).get("n"), n)); return
            if not (ylo <= e["y"][0] <= yhi or ylo <= e["y"][1] <= yhi):
                yfail.append("%s y %s outside [%s,%s]" % (key, e.get("y"), ylo, yhi))
        chk_mount("pyramid/sky_fan", 4, 792, 828)
        chk_mount("arch/sky_fan", 2, 468, 494)
        chk_mount("arch/cloud_lens", 1, 512, 542)
        chk_mount("stadium/cloud_lens", 1, 312, 334)
        # rimwall ribbons: 6 total, both chords present, y 168-192
        rib = {k: v for k, v in hv.items() if k.endswith("/holo_ribbon")}
        rib_n = sum(v.get("n", 0) for v in rib.values())
        rib_ys = []
        for v in rib.values():
            rib_ys += [v["y"][0], v["y"][1]]
        rib_ok = (rib_n == 6 and all("rimwall" in k for k in rib)
                  and any(abs(yy - 184.0) <= 1.5 for yy in rib_ys)
                  and any(abs(yy - 176.9) <= 1.5 for yy in rib_ys))
        for k, v in rib.items():
            if not (165 <= v["y"][0] <= 195 and 165 <= v["y"][1] <= 195):
                yfail.append("%s y %s outside [165,195]" % (k, v.get("y")))
        if not rib_ok:
            yfail.append("rimwall holo_ribbon hosts: %s" % {k: v.get("n") for k, v in rib.items()})
        place_ok = not yfail
        ok = lh_ok and exports_ok and assets_ok and sm_ok and cn_ok and place_ok
        parts = ["layoutHash=%s" % ("f886802a ok" if lh_ok else str(rec.get("layoutHash"))[:16]),
                 "exports=%s" % rec.get("crownExports"), "assets crown=%s show=%s" % (
                 rec.get("hasCrownAsset"), rec.get("hasShowArraysAsset")),
                 "showMounts=%s crown=%s byBase=%s" % (rec.get("showMountCount"),
                 rec.get("showMountCrownCount"), json.dumps(rec.get("showMountByNodeBase"), sort_keys=True)),
                 "crownMounts=%s byNode=%s" % (rec.get("crownMountCount"), json.dumps(cm, sort_keys=True))]
        if not lh_ok: parts.append("layoutHash must stay f886802a...")
        if not exports_ok: parts.append("missing computeCrownMounts / SKY_CROWN_* export")
        if not assets_ok: parts.append("MEGACITY_ASSETS must include mega_sky_crown + mega_show_arrays")
        if not sm_base_ok: parts.append("computeShowMounts must keep the 27 R9 mounts (byNode=%s)" % json.dumps(base_by, sort_keys=True))
        parts.append("computeShowMounts crown=%s" % rec.get("showMountCrownCount"))
        if not cn_ok: parts.append("computeCrownMounts must return 14: sky_fan 6, cloud_lens 2, holo_ribbon 6")
        if not place_ok: parts.append("placement: " + "; ".join(yfail[:5]))
        if rec.get("crownMountError"): parts.append("crown error: " + str(rec["crownMountError"])[:120])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "show_beams.js":
        rk = set(rec.get("returnKeys") or [])
        need = {"group", "update", "setShow", "setPixelRatio", "resize", "dispose", "counts", "tune"}
        miss = sorted(need - rk)
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        after = rec.get("countsAfterDay") or {}
        day_hidden = (rec.get("groupVisibleDay") is False
                      or after.get("visible") in (False, 0)
                      or after.get("activeDraws") == 0
                      or after.get("draws") == 0)
        beams = None
        for k in ("beams", "count", "instances", "numBeams", "beamCount", "beamsActive"):
            if isinstance(c.get(k), (int, float)):
                beams = int(c[k]); break
        if beams is None and isinstance(rec.get("groupChildren"), (int, float)):
            beams = int(rec["groupChildren"])
        beams_ok = beams is not None and 12 <= beams <= 20
        ok = (not miss and rec.get("groupIsObject3D") is True and rec.get("runOk") is True
              and "error_synth" not in rec and "error_empty" not in rec
              and 1 <= draws <= 2 and 1 <= tris <= 8000 and day_hidden and beams_ok
              and rec.get("tune") is not None)
        parts = ["returnKeys=%d missing=%s" % (len(rk), miss), "draws=%s tris=%s beams=%s" % (draws, tris, beams),
                 "nightVis=%s dayVis=%s afterDay=%s" % (rec.get("groupVisibleNight"),
                 rec.get("groupVisibleDay"), json.dumps(after, sort_keys=True)[:100])]
        if miss: parts.append("missing keys: " + ",".join(miss))
        if rec.get("error_synth"): parts.append("ctor error: " + str(rec["error_synth"])[:140])
        if rec.get("error_empty"): parts.append("empty-opts error: " + str(rec["error_empty"])[:140])
        if rec.get("runError"): parts.append("update error: " + str(rec["runError"])[:140])
        if not (1 <= draws <= 2): parts.append("draws %s not 1-2" % draws)
        if not (1 <= tris <= 8000): parts.append("tris %s not 1-8000" % tris)
        if not day_hidden: parts.append("not hidden by day")
        if not beams_ok: parts.append("beam count %s not 12-20" % beams)
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    return checks


# ───────────────────────────── member / src flows ─────────────────────────────
def find_member_file(swarm, mem, fn):
    d = os.path.join(swarm, mem, "out")
    p = os.path.join(d, fn)
    if os.path.isfile(p):
        return p
    hits = sorted(glob.glob(os.path.join(swarm, mem, "out", "**", fn), recursive=True))
    if hits:
        return hits[0]
    hits = sorted(glob.glob(os.path.join(swarm, mem, "**", fn), recursive=True))
    return hits[0] if hits else None


def find_selftest(swarm, p, mem):
    d = os.path.dirname(p)
    st = os.path.join(d, "selftest.mjs")
    if os.path.isfile(st):
        return st
    cands = sorted(glob.glob(os.path.join(swarm, mem, "out", "**", "selftest*.mjs"), recursive=True))
    if cands:
        return cands[0]
    cands = sorted(glob.glob(os.path.join(swarm, mem, "**", "selftest*.mjs"), recursive=True))
    return cands[0] if cands else None


def locate_member_glb(swarm, name, member="m12"):
    if not swarm or not os.path.isdir(swarm):
        return None
    for p in sorted(glob.glob(os.path.join(swarm, member, "**", name + ".glb"), recursive=True)):
        return p
    for p in sorted(glob.glob(os.path.join(swarm, "m*", "out", name + ".glb"))):
        return p
    for p in sorted(glob.glob(os.path.join(swarm, "m*", "**", name + ".glb"), recursive=True)):
        return p
    return None


def build_member_stage(staged, repo):
    """staged: list of (rel_target, path). Mirror repo/src into HERE/.stage with symlinks, copy."""
    stage = os.path.join(HERE, ".stage")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    src = os.path.join(repo, "src")
    if not os.path.isdir(src):
        return stage, {}
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        d = os.path.join(stage, "src", rel) if rel != "." else os.path.join(stage, "src")
        os.makedirs(d, exist_ok=True)
        for fn in files:
            try:
                os.symlink(os.path.join(root, fn), os.path.join(d, fn))
            except OSError:
                pass
    out = {}
    for rel, p in staged:
        target = os.path.join(stage, rel)
        if not os.path.isdir(os.path.dirname(target)):
            continue
        try:
            if os.path.islink(target) or os.path.isfile(target):
                os.unlink(target)
            shutil.copyfile(p, target)
            out[rel] = target
        except OSError:
            continue
    return stage, out


def fx_budget(recs, quality):
    """Estimated non-megacity FX draws / tris for `quality` from the delivered runtime counts
    (falls back to the WP caps when a module is missing). Returns (draws, tris, parts)."""
    wd, wt = FX_WEATHER[quality]
    draws = wd + 1  # neon_weather + sky dome
    tris = wt
    parts = ["weather %d/%d" % (wd, wt), "sky 1"]
    c = (recs.get("wet_ground.js") or {}).get("counts") or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = 1, 5000
    draws += d; tris += t; parts.append("wet_ground %d/%d" % (d, t))
    c = (recs.get("thunder_lightning.js") or {}).get("counts") or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = 3, 6000
    draws += d; tris += t; parts.append("thunder %d/%d" % (d, t))
    r = recs.get("neon_life.js") or {}
    c = (r.get("countsStd") if quality == "std" and r.get("countsStd") else r.get("counts")) or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = 4, 3000
    draws += d; tris += t; parts.append("neon_life %d/%d" % (d, t))
    c = (recs.get("sky_holo.js") or {}).get("counts") or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = 6, 3000
    draws += d; tris += t; parts.append("sky_holo %d/%d" % (d, t))
    c = (recs.get("show_beams.js") or {}).get("counts") or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = 2, 8000
    draws += d; tris += t; parts.append("show_beams %d/%d" % (d, t))
    return draws, tris, parts


def megacity_probe_checks(mg_path, crown_glb, node, repo, recs_fx, warns):
    out = {}
    base_by = {"beam_pod": 18, "ring_emitter": 1, "holo_lens": 2, "laser_mast": 6}
    assets_dir = os.path.join(repo, "public", "assets")
    hi = run_megacity_probe(mg_path, assets_dir, crown_glb, "hi", node, repo)
    std = run_megacity_probe(mg_path, assets_dir, crown_glb, "std", node, repo)
    fxh_d, fxh_t, fh_parts = fx_budget(recs_fx, "hi")
    fxs_d, fxs_t, fs_parts = fx_budget(recs_fx, "std")
    t = TARGETS
    if not hi.get("ok"):
        out["probe_hi"] = dict(pass_=False, detail="megacity hi probe failed: " + str(hi.get("error", ""))[:200])
        out["probe_std"] = dict(pass_=False, detail="std probe failed: " + str(std.get("error", ""))[:200])
        out["probe_stats"] = dict(pass_=False, detail="hi probe unavailable")
        return out
    hd, ht = hi.get("draws") or 0, hi.get("tris") or 0
    hi_total = ht + fxh_t
    ok_hi = hd <= t["hi_mega_draws_max"] and ht <= t["hi_mega_tris_max"] and hi_total <= t["hi_total_tris_max"]
    out["probe_hi"] = dict(
        pass_=ok_hi,
        detail="hi megacity %d draws (<=%d) / %d tris (<=%d) + FX %d/%d -> total %d tris (<=%d); FX=[%s]" % (
            hd, t["hi_mega_draws_max"], ht, t["hi_mega_tris_max"], fxh_d, fxh_t, hi_total,
            t["hi_total_tris_max"], "; ".join(fh_parts))[:420])
    if not std.get("ok"):
        out["probe_std"] = dict(pass_=False, detail="std probe failed: " + str(std.get("error", ""))[:200])
    else:
        sd, stt = std.get("draws") or 0, std.get("tris") or 0
        sd_tot, st_tot = sd + fxs_d, stt + fxs_t
        ok_std = sd_tot <= t["std_total_draws_max"] and st_tot <= t["std_total_tris_max"]
        out["probe_std"] = dict(
            pass_=ok_std,
            detail="std megacity %d draws / %d tris + FX %d/%d -> total %d draws (<=%d) / %d tris (<=%d); FX=[%s]" % (
                sd, stt, fxs_d, fxs_t, sd_tot, t["std_total_draws_max"], st_tot,
                t["std_total_tris_max"], "; ".join(fs_parts))[:420])
    # stats / crown / anchors / materialGroups
    parts = []; ok = True
    inst = hi.get("instances")
    if inst != t["mega_instances"]:
        ok = False; parts.append("instances %s != 140" % inst)
    crown = hi.get("crown")
    if not crown or crown.get("ok") is not True or crown.get("placed") != 14:
        ok = False; parts.append("stats.crown=%s" % json.dumps(crown))
    elif crown.get("byNode") != {"sky_fan": 6, "cloud_lens": 2, "holo_ribbon": 6}:
        ok = False; parts.append("stats.crown.byNode=%s" % json.dumps(crown.get("byNode")))
    if hi.get("showMounts") != 41 or hi.get("showMountCrownCount") != 14:
        ok = False; parts.append("showMounts=%s crown=%s" % (hi.get("showMounts"), hi.get("showMountCrownCount")))
    if hi.get("showMountByNodeBase") != base_by:
        ok = False; parts.append("base showMount byNode=%s" % json.dumps(hi.get("showMountByNodeBase")))
    if (hi.get("anchors") or 0) < 76:
        ok = False; parts.append("anchors %s < 76" % hi.get("anchors"))
    mg = hi.get("materialGroups") or {}
    need_mg = ["cyan", "magenta", "amber", "white", "red", "windows", "ads"]
    miss_mg = [k for k in need_mg if k not in mg]
    if miss_mg:
        ok = False; parts.append("materialGroups missing %s" % miss_mg)
    if hi.get("missing"):
        ok = False; parts.append("missing assets: %s" % hi.get("missing"))
    out["probe_stats"] = dict(
        pass_=ok,
        detail=("instances=%s anchors=%s showMounts=%s/41 crown=%s/41 stats.crown=%s materialGroups=%s" % (
            inst, hi.get("anchors"), hi.get("showMounts"), hi.get("showMountCrownCount"),
            json.dumps(crown), json.dumps(mg))) if ok else "; ".join(parts)[:500])
    return out


def verify_js_members(swarm, base_snap, node, repo, selftest_timeout):
    found = {mem: find_member_file(swarm, mem, JS_BY_MEMBER[mem]["file"]) for mem in JS_ORDER}
    recs = run_probe([p for p in found.values() if p], node, repo) if node else {}
    need = [(mem, found[mem], JS_BY_MEMBER[mem]) for mem in JS_ORDER
            if found[mem] and JS_BY_MEMBER[mem].get("baseline")
            and not (recs.get(JS_BY_MEMBER[mem]["file"]) or {}).get("ok")]
    if need and node:
        stage, staged = build_member_stage([(JS_BY_MEMBER[mem]["baseline"], found[mem]) for mem, _p, _m in need], repo)
        try:
            if staged:
                srecs = run_probe(list(staged.values()), node, repo)
                for mem, _p, mod in need:
                    rec = srecs.get(mod["file"])
                    if rec and rec.get("ok"):
                        rec["staged"] = True
                        recs[mod["file"]] = rec
        finally:
            try:
                shutil.rmtree(stage)
            except OSError:
                pass
    crown_glb = locate_member_glb(swarm, GLB_NAME)
    rows = []
    for mem in JS_ORDER:
        mod = JS_BY_MEMBER[mem]
        p = found[mem]
        r = dict(member=mem, file=mod["file"], path=p, found=bool(p), checks={}, info={},
                 warnings=[], pass_=False)

        def chk(k, ok, detail=""):
            r["checks"][k] = dict(pass_=bool(ok), detail=detail)

        if not p:
            for k in ("exists", "node_check", "selftest", "exports", "uniforms", "contract",
                      "deps", "runtime_exports", "runtime_contract"):
                chk(k, False, "file not found in %s/out" % mem)
            rows.append(r)
            continue
        chk("exists", True, os.path.relpath(p, repo) if p.startswith(repo) else p)
        text = open(p, encoding="utf-8", errors="replace").read()
        r["info"].update({"sha256": sha256_file(p), "bytes": os.path.getsize(p),
                          "lines": text.count("\n") + 1})
        rc, so, se = run([node, "--check", p]) if node else (127, "", "no node")
        chk("node_check", rc == 0, "node --check ok" if rc == 0 else "SYNTAX: " + last_line(se or so))
        st = find_selftest(swarm, p, mem)
        if not st:
            chk("selftest", False, "selftest.mjs missing in %s/out" % mem)
        else:
            rc2, so2, se2 = run([node, st], cwd=os.path.dirname(st), timeout=selftest_timeout) if node else (127, "", "no node")
            t2 = last_line(so2 or se2)
            chk("selftest", rc2 == 0, "exit %d (%s) %s" % (rc2, os.path.relpath(st, repo) if st.startswith(repo) else st, t2[:160]))
            r["info"]["selftest"] = os.path.relpath(st, repo) if st.startswith(repo) else st
            r["info"]["selftest_rc"] = rc2
            r["info"]["selftest_tail"] = t2[:400]
            if t2.startswith("{") and t2.endswith("}"):
                try:
                    r["info"]["selftest_json"] = json.loads(t2)
                except Exception:  # noqa: BLE001
                    pass
        warns = r["warnings"]
        base_entry = base_snap.get("files", {}).get(mod["baseline"]) if mod["baseline"] else None
        sc, sinfo = contract_static(mod, text, base_entry, warns, base_snap)
        r["checks"].update(sc)
        r["info"].update(sinfo)
        rec = recs.get(mod["file"])
        r["checks"].update(runtime_checks(mod, rec, base_snap, warns, strict_import=False, text=text))
        if mem == "m1":
            ep = run_env_probe(p, found.get("m6"), node, repo) if node else {}
            r["checks"]["env24"] = env24_check(ep, base_snap)
            if ep.get("ok"):
                r["info"]["env24_ok"] = True
        if mem == "m10":
            if node and not NO_PROBE[0]:
                mc = megacity_probe_checks(p, crown_glb, node, repo, recs, warns)
                r["checks"].update(mc)
            else:
                chk("probe_hi", True, "WARN megacity probe skipped (--no-probe)")
        if rec and rec.get("ok"):
            keep = ("keys", "returnKeys", "tune", "counts", "countsStd", "byQuality", "uniforms",
                    "uniformKeys", "curves", "curvesN", "state0", "stateAfterTrigger", "stateAfter5",
                    "stateTrigger_B", "stateTrigger_num1", "flash0", "flash5", "flashTrigger",
                    "noopOk", "hasAudioContext", "layoutHash", "layoutLens", "assets",
                    "showMountCount", "showMountCrownCount", "showMountByNode", "showMountByNodeBase",
                    "crownMountCount", "crownByNode", "crownByHostNode", "crownExports",
                    "hasCrownAsset", "hasSetShow", "poses", "timing", "config", "groupIsObject3D",
                    "groupVisibleNight", "groupVisibleDay", "countsAfterDay", "runOk", "staged")
            r["info"]["runtime"] = {k: rec.get(k) for k in keep if rec.get(k) is not None}
        r["pass_"] = all(c["pass_"] for c in r["checks"].values())
        rows.append(r)
    return rows, recs


def _search_int(j, keys_re, depth=0):
    """Collect integer values under keys matching keys_re anywhere in a JSON object."""
    vals = []
    if depth > 5:
        return vals
    if isinstance(j, dict):
        for k, v in j.items():
            if re.search(keys_re, str(k), re.I):
                if isinstance(v, bool):
                    vals.append(int(v))
                elif isinstance(v, (int, float)):
                    vals.append(int(v))
                elif isinstance(v, list):
                    vals.append(len(v))
                elif isinstance(v, str) and v.strip().isdigit():
                    vals.append(int(v.strip()))
            vals += _search_int(v, keys_re, depth + 1)
    elif isinstance(j, list):
        for v in j[:400]:
            vals += _search_int(v, keys_re, depth + 1)
    return vals


def verify_artifacts(swarm, repo, node, base_snap):
    gates = []

    def gate(name, ok, detail):
        gates.append(dict(check=name, pass_=bool(ok), detail=detail))

    # ── m13 baseline (14 shots + stats + manifest + tool) ──────────────────────────────
    m13 = os.path.join(swarm, "m13")
    shot10 = os.path.join(m13, "scripts", "shot10.mjs")
    tool_md = os.path.join(m13, "SHOT-TOOL10.md")
    if not os.path.isfile(tool_md) and os.path.isfile(os.path.join(m13, "out", "SHOT-TOOL10.md")):
        tool_md = os.path.join(m13, "out", "SHOT-TOOL10.md")
    if os.path.isfile(shot10) and node:
        rc, so, se = run([node, "--check", shot10])
        tool_ok = rc == 0 and os.path.isfile(tool_md) and os.path.getsize(tool_md) >= 200
        gate("m13 shot10 tool", tool_ok, "shot10.mjs node --check %s; SHOT-TOOL10.md %s" % (
            "ok" if rc == 0 else "FAIL", ("%d B" % os.path.getsize(tool_md)) if os.path.isfile(tool_md) else "missing"))
    else:
        gate("m13 shot10 tool", False, "m13/scripts/shot10.mjs%s missing" % ("" if os.path.isfile(shot10) else " / SHOT-TOOL10.md"))
    pdir = os.path.join(m13, "previews")
    missing = []; badpng = []; badjson = []
    for s in M13_SHOTS:
        png = os.path.join(pdir, "base10_%s.png" % s)
        js = os.path.join(pdir, "base10_%s.json" % s)
        if not os.path.isfile(png):
            missing.append("base10_%s.png" % s)
        else:
            sz = png_size(png)
            if sz != (1280, 720):
                badpng.append("%s:%s" % (s, sz))
        if not os.path.isfile(js):
            missing.append("base10_%s.json" % s)
        else:
            try:
                json.load(open(js, encoding="utf8"))
            except Exception:  # noqa: BLE001
                badjson.append(s)
    gate("m13 baseline previews (14 png+json 1280x720)", not missing and not badpng and not badjson,
         "14/14 base10 png+json present, 1280x720" if not (missing or badpng or badjson)
         else "missing=%s badpng=%s badjson=%s" % (missing[:6], badpng[:4], badjson[:4]))
    stats_p = os.path.join(m13, "audits", "base10_stats.json")
    man_p = os.path.join(m13, "audits", "base10_manifest.json")
    ok_s = os.path.isfile(stats_p) and os.path.isfile(man_p)
    det = []
    if ok_s:
        try:
            sj = json.load(open(stats_p, encoding="utf8"))
            mj = json.load(open(man_p, encoding="utf8"))
            blob = json.dumps(sj)
            need_views = ["start", "hub", "site_n", "site_s", "site_e", "site_w", "storm", "dusk", "day"]
            miss_v = [v for v in need_views if ('"%s"' % v) not in blob and ("'%s'" % v) not in blob and v not in blob]
            man_blob = json.dumps(mj)
            if "shot10" not in man_blob and "shot" not in man_blob.lower():
                ok_s = False; det.append("manifest lacks shot10 command evidence")
            if miss_v:
                ok_s = False; det.append("stats missing views %s" % miss_v)
            if ok_s:
                det.append("base10_stats.json + base10_manifest.json ok (%d B stats)" % os.path.getsize(stats_p))
        except Exception as e:  # noqa: BLE001
            ok_s = False; det.append("json error: %s" % e)
    else:
        det.append("audits/base10_stats.json or base10_manifest.json missing")
    gate("m13 base10 stats+manifest", ok_s, "; ".join(det))
    strow = None
    if os.path.isfile(stats_p):
        try:
            strow = json.load(open(stats_p, encoding="utf8"))
        except Exception:  # noqa: BLE001
            strow = None

    # ── m14 tuning doc ──────────────────────────────────────────────────────────────────
    tun = os.path.join(swarm, "m14", "out", "TUNING-R10.md")
    if os.path.isfile(tun):
        tx = open(tun, encoding="utf8", errors="replace").read()
        ok = len(tx) >= 800 and ("推荐" in tx or "TUNING" in tx) and ("R10" in tx or "曝光" in tx)
        gate("m14 TUNING-R10.md", ok, "%d bytes, %d lines, 推荐=%s R10=%s" % (
            len(tx), tx.count("\n") + 1, "推荐" in tx, "R10" in tx))
    else:
        gate("m14 TUNING-R10.md", False, "m14/out/TUNING-R10.md missing")

    # ── m16 static_scan + qa10 ──────────────────────────────────────────────────────────
    m16 = os.path.join(swarm, "m16")
    sscan = os.path.join(m16, "scripts", "static_scan.mjs")
    qa10 = os.path.join(m16, "scripts", "qa10.mjs")
    ok_sc = os.path.isfile(sscan) and os.path.isfile(qa10)
    det = []
    if ok_sc and node:
        rc1, _, se1 = run([node, "--check", sscan])
        rc2, _, se2 = run([node, "--check", qa10])
        ok_sc = rc1 == 0 and rc2 == 0
        det = ["static_scan %s" % ("ok" if rc1 == 0 else "FAIL"), "qa10 %s" % ("ok" if rc2 == 0 else "FAIL")]
    elif not ok_sc:
        det = ["scripts missing"]
    gate("m16 scripts", ok_sc, "; ".join(det))

    sjson = os.path.join(m16, "audits", "static_scan_r9.json")
    if os.path.isfile(sjson):
        try:
            j = json.load(open(sjson, encoding="utf8"))
            v404 = _search_int(j, r"^(?:n?404|count404|total404|missing404|notFound|not_found|missing|missingCount|missingAssets|missingUrls|missingFiles)$")
            ok_flag = j.get("ok") if isinstance(j, dict) else None
            # explicit zero-bad evidence: either an explicit count key == 0 / empty missing list,
            # or ok:true with no non-zero 404-like counter.
            zeros = [v for v in v404 if v == 0]
            nonzero = [v for v in v404 if v != 0]
            ok404 = (not nonzero) and (bool(zeros) or ok_flag is True or len(v404) == 0 and ok_flag is not False)
            gate("m16 static_scan_r9 (404=0)", ok404,
                 "404-like counters=%s ok=%s -> %s" % (v404[:8], ok_flag, "0 missing" if ok404 else "404/missing found"))
        except Exception as e:  # noqa: BLE001
            gate("m16 static_scan_r9 (404=0)", False, "json error: %s" % e)
    else:
        gate("m16 static_scan_r9 (404=0)", False, "m16/audits/static_scan_r9.json missing")

    qjson = os.path.join(m16, "audits", "qa_r10_base.json")
    if os.path.isfile(qjson):
        try:
            j = json.load(open(qjson, encoding="utf8"))
            # This is the R9-tree BASELINE QA: R10 target assertions (storm median, uFlash range,
            # show_beams module) are expected to be red on the R9 tree and documented as findings.
            # The gate requires a real multi-shot run: >=5 shots incl. night/day/dusk/storm/bolt/show,
            # pass>0, no page/console errors, and the assertion skeleton present.
            shots = [str(x.get("id")) for x in (j.get("shots") or []) if isinstance(x, dict)]
            need_shots = ["night_start", "night_hub", "day_start", "dusk_start", "storm_start",
                          "bolt_start", "show_hub"]
            miss_shots = [x for x in need_shots if x not in shots]
            counts = j.get("counts") or {}
            npass = counts.get("pass")
            nfail = counts.get("fail")
            errs = j.get("errors") or {}
            pe = errs.get("pageErrors") if isinstance(errs, dict) else None
            ce = errs.get("consoleErrors") if isinstance(errs, dict) else None
            no_err = (pe is None or len(pe) == 0) and (ce is None or len(ce) == 0)
            has_skel = isinstance(j.get("assertions"), list) and len(j["assertions"]) >= 10
            okq = (len(shots) >= 5 and not miss_shots and isinstance(npass, (int, float)) and npass > 0
                   and has_skel and no_err)
            det = "baseline R9 tree: shots=%d (%s), pass=%s fail=%s skip=%s warn=%s, pageErrors=%s consoleErrors=%s" % (
                len(shots), ",".join(shots[:8]), npass, nfail, counts.get("skip"), counts.get("warn"),
                len(pe) if isinstance(pe, list) else pe, len(ce) if isinstance(ce, list) else ce)
            if miss_shots:
                det += "; missing shots: " + ",".join(miss_shots)
            if not has_skel:
                det += "; assertion skeleton missing"
            gate("m16 qa_r10_base", okq, det[:300])
        except Exception as e:  # noqa: BLE001
            gate("m16 qa_r10_base", False, "json error: %s" % e)
    else:
        gate("m16 qa_r10_base", False, "m16/audits/qa_r10_base.json missing")

    rpng = sorted(glob.glob(os.path.join(m16, "previews", "r9base_*.png")))
    rqa = os.path.join(m16, "QA-REPORT-R10.md")
    ok_rep = len(rpng) >= 1 and all(png_size(p) is not None for p in rpng) and os.path.isfile(rqa) and os.path.getsize(rqa) >= 300
    gate("m16 QA report+previews", ok_rep, "%d r9base png, QA-REPORT-R10.md %s" % (
        len(rpng), ("%d B" % os.path.getsize(rqa)) if os.path.isfile(rqa) else "missing"))
    return gates, strow


def verify_repo(src_dir, base_snap, node, repo, crown_glb):
    rows = []

    def row(name, cmd, timeout=420):
        rc, so, se = run(cmd, cwd=repo, timeout=timeout)
        rows.append(dict(check=name, pass_=rc == 0, detail=last_line(so or se)[:240]))
        return rc

    row("audit_double_sided --check", [node, "tools/audit_double_sided.mjs", "--check"])
    row("check-js", [node, "tools/qa/check-js.mjs"])
    row("check-imports", [node, "tools/qa/check-imports.mjs"])
    row("fonts check", [sys.executable, "tools/build_fonts.py", "--check"])
    found = {}
    for mem in JS_ORDER:
        mod = JS_BY_MEMBER[mem]
        p = os.path.join(repo, mod["src"])
        if not os.path.isfile(p):
            hits = sorted(glob.glob(os.path.join(repo, "src", "**", mod["file"]), recursive=True))
            p = hits[0] if hits else None
        found[mem] = p
    recs = run_probe([p for p in found.values() if p], node, repo) if node else {}
    for mem in JS_ORDER:
        mod = JS_BY_MEMBER[mem]
        p = found[mem]
        if not p:
            rows.append(dict(check="js %s (%s)" % (mem, mod["file"]), pass_=False,
                             detail="not found under src/"))
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        rc, so, se = run([node, "--check", p]) if node else (127, "", "no node")
        warns = []
        base_entry = base_snap.get("files", {}).get(mod["baseline"]) if mod["baseline"] else None
        sc, _sinfo = contract_static(mod, text, base_entry, warns, base_snap)
        rcc = runtime_checks(mod, recs.get(mod["file"]), base_snap, warns, strict_import=True, text=text)
        checks = {}
        checks.update(sc); checks.update(rcc)
        if mem == "m1":
            ep = run_env_probe(p, found.get("m6"), node, repo) if node else {}
            checks["env24"] = env24_check(ep, base_snap)
        if mem == "m10" and node:
            checks.update(megacity_probe_checks(p, crown_glb, node, repo, recs, warns))
        fails = [k for k, v in checks.items() if not v["pass_"]]
        ok = rc == 0 and not fails
        det = "%s: node --check %s; contract %d/%d%s%s" % (
            os.path.relpath(p, repo), "ok" if rc == 0 else "FAIL",
            len(checks) - len(fails), len(checks),
            ("; FAIL " + ", ".join(fails)) if fails else "",
            ("; WARN " + "; ".join(warns)) if warns else "")
        rows.append(dict(check="js %s (%s)" % (mem, mod["file"]), pass_=ok, detail=det[:300]))
    # wiring
    main_p = os.path.join(repo, "src", "main.js")
    mg_p = found.get("m10") or os.path.join(repo, "src", "world", "megacity.js")
    ns_p = found.get("m5") or os.path.join(repo, "src", "fx", "night_show.js")
    def readf(p):
        try:
            return open(p, encoding="utf-8", errors="replace").read()
        except Exception:  # noqa: BLE001
            return ""
    main_tx = readf(main_p); mg_tx = readf(mg_p); ns_tx = readf(ns_p)
    imp_ok = re.search(r"from\s+['\"][^'\"]*show_beams\.js['\"]", main_tx) is not None and "createShowBeams" in main_tx
    rows.append(dict(check="wiring main import show_beams", pass_=imp_ok,
                     detail="main.js imports show_beams + createShowBeams" if imp_ok else "missing import/usage in src/main.js"))
    need = ["showBeams", "wetGround", "nightShow"]
    miss = [t for t in need if t not in main_tx]
    rows.append(dict(check="wiring main showBeams/wetGround", pass_=not miss,
                     detail="main.js wires showBeams + wetGround" if not miss else "main.js missing: " + ",".join(miss)))
    need = ["mega_sky_crown", "sky_fan", "cloud_lens", "holo_ribbon", "computeCrownMounts"]
    miss = [t for t in need if t not in mg_tx]
    rows.append(dict(check="wiring megacity crown", pass_=not miss,
                     detail="megacity.js references mega_sky_crown + 3 crown nodes + computeCrownMounts"
                     if not miss else "src/world/megacity.js missing: " + ",".join(miss)))
    need = ["showBeams", "wetGround", "setShow"]
    miss = [t for t in need if t not in ns_tx]
    rows.append(dict(check="wiring night_show showBeams+wetGround", pass_=not miss,
                     detail="night_show.js drives showBeams/wetGround via setShow" if not miss else "night_show.js missing: " + ",".join(miss)))
    return rows


NO_PROBE = [False]


def main():
    ap = argparse.ArgumentParser(description="RED STARBASE Round 10 acceptance gate (m15)")
    ap.add_argument("--repo", default=REPO_DEFAULT)
    ap.add_argument("--swarm", default=None, help="swarm directory (default: parent of m15)")
    ap.add_argument("--src", default=None, help="integrated assets dir, e.g. public/assets -> integrated mode")
    ap.add_argument("--glb-dir", action="append", default=[], help="extra dirs searched for mega_sky_crown.glb")
    ap.add_argument("--no-js", action="store_true", help="member mode: skip JS gates")
    ap.add_argument("--no-probe", action="store_true", help="skip the real-GLB megacity assembly probe")
    ap.add_argument("--allow-missing-audit", action="store_true", help="missing visual_audit json -> warning")
    ap.add_argument("--allow-missing-preview", action="store_true", help="missing previews -> warning")
    ap.add_argument("--selftest-timeout", type=int, default=300)
    ap.add_argument("--json", default=None, help="write machine-readable report to this path")
    ap.add_argument("--snapshot", action="store_true", help="write out/baseline_r9_contract.json and exit")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    swarm = os.path.abspath(a.swarm) if a.swarm else SWARM_DEFAULT
    NO_PROBE[0] = a.no_probe or a.no_js
    node = find_node(repo)

    if a.snapshot:
        snap = build_baseline_snapshot(repo)
        with open(BASELINE_SNAPSHOT, "w", encoding="utf8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print("wrote %s (files=%d, dayt24=%d)" % (
            BASELINE_SNAPSHOT, len(snap.get("files", {})),
            len(snap.get("environment", {}).get("dayt24", []))))
        return 0

    base_snap, snap_ok = load_baseline(repo)
    integrated = a.src is not None
    if integrated:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(os.getcwd(), a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.join(repo, a.src)
        p = os.path.join(src_dir, GLB_NAME + ".glb")
        glb_path = p if os.path.isfile(p) else None
        if not glb_path:
            alt = locate_member_glb(swarm, GLB_NAME)
            if alt:
                glb_path = alt
        mode = "integrated src=%s" % os.path.relpath(src_dir, repo)
    else:
        glb_path = locate_member_glb(swarm, GLB_NAME)
        for d in a.glb_dir:
            for p in sorted(glob.glob(os.path.join(d, "**", GLB_NAME + ".glb"), recursive=True)):
                glb_path = glb_path or p
        mode = "member out dirs (%s/m*/out)" % (os.path.relpath(swarm, repo) if swarm.startswith(repo) else swarm)

    glb = verify_glb(GLB_NAME, glb_path, repo, swarm,
                     allow_missing_audit=a.allow_missing_audit, integrated=integrated)
    js_rows = []
    gates = []
    recs = {}
    if integrated:
        gates = verify_repo(src_dir, base_snap, node, repo, glb_path)
        if os.path.isdir(os.path.join(swarm, GLB_MEMBER)):
            gates.append(previews_check(swarm, GLB_MEMBER, EXPECTED_PREVIEWS_M12))
    elif not a.no_js:
        js_rows, recs = verify_js_members(swarm, base_snap, node, repo, a.selftest_timeout)
        pv = previews_check(swarm, GLB_MEMBER, EXPECTED_PREVIEWS_M12)
        if a.allow_missing_preview and not pv["pass_"]:
            pv = dict(check=pv["check"], pass_=True, detail="WARN " + pv["detail"])
        gates.append(pv)
    art_gates, _strow = verify_artifacts(swarm, repo, node, base_snap)
    gates.extend(art_gates)

    def pn(b):
        return "PASS" if b else "FAIL"

    def ck(r, k):
        c = r["checks"].get(k)
        if not c:
            return "  -  "
        if c["pass_"] and str(c["detail"]).startswith("WARN"):
            return "WARN"
        return pn(c["pass_"])

    if not a.quiet:
        print("RED STARBASE Round 10 acceptance gate — mode: %s" % mode)
        if not snap_ok:
            print("NOTE: out/baseline_r9_contract.json missing -> computed from current repo src")
        hdr = "%-15s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s %s" % (
            "asset", "mem", "KB", "tris", "verts", "mats", "img", "budget", "palette", "nodes",
            "brief", "load", "shell", "audit", "det", "verdict")
        print(hdr); print("-" * len(hdr))
        i = glb["info"]; c = glb["checks"]
        if not glb["found"]:
            print("%-15s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s MISSING" % (
                GLB_NAME, GLB_MEMBER, "-", "-", "-", "-", "-", "FAIL", "FAIL", "FAIL", "FAIL",
                "FAIL", "FAIL", "FAIL", "FAIL"))
        else:
            print("%-15s %-3s %6.0f %6d %6d %4d %4d %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s %s" % (
                GLB_NAME, GLB_MEMBER, i.get("kb", 0), i.get("tris", 0), i.get("verts", 0),
                i.get("mats", 0), i.get("images", 0), ck(glb, "budget"), ck(glb, "palette"),
                ck(glb, "nodes"), ck(glb, "brief"), ck(glb, "three_load_check"),
                ck(glb, "closed_shells"), ck(glb, "audit"), ck(glb, "determinism"),
                "PASS" if glb["pass_"] else "FAIL"))
            for e in glb["errors"]:
                print("  %-15s %s" % (GLB_NAME, e))
            for w in glb["warnings"]:
                print("  WARN %-15s %s" % (GLB_NAME, w))
            if i.get("matNames"):
                print("  %-15s nodes: %s | mats: %s" % (
                    "", ", ".join("%s:%d" % (k, v) for k, v in sorted(i.get("nodeTris", {}).items())),
                    ",".join(i["matNames"])))
        if js_rows:
            jh = "%-4s %-19s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %s" % (
                "mem", "file", "exists", "check", "selft", "export", "unif", "mark", "deps", "essl", "rt", "detail")
            print("\n" + jh); print("-" * len(jh))
            for r in js_rows:
                c = r["checks"]
                tail = ""
                for k in ("runtime_contract", "env24", "probe_hi", "runtime_exports", "selftest"):
                    if k in c:
                        tail = c[k]["detail"]
                        break
                if not r["found"]:
                    tail = "not found in %s/out" % r["member"]
                print("%-4s %-19s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %s" % (
                    r["member"], r["file"], ck(r, "exists"), ck(r, "node_check"), ck(r, "selftest"),
                    ck(r, "exports"), ck(r, "uniforms"), ck(r, "contract"), ck(r, "deps"),
                    ck(r, "essl"), ck(r, "runtime_contract"), tail[:150]))
            fails_js = [r for r in js_rows if not r["pass_"] and r["found"]]
            if fails_js:
                print("\nJS FAIL DETAIL")
                for r in fails_js:
                    bad = ["%s: %s" % (k, v["detail"]) for k, v in r["checks"].items() if not v["pass_"]]
                    print("  %s/%s -> %s" % (r["member"], r["file"], " | ".join(bad)[:520]))
            warns_js = [(r["member"] + "/" + r["file"], w) for r in js_rows for w in r["warnings"]]
            if warns_js:
                print("\nJS WARNINGS (non-fatal)")
                for a_, w in warns_js:
                    print("  %-24s %s" % (a_, w[:200]))
        if gates:
            print("\nGATES")
            for g in gates:
                print("  %-42s %-4s %s" % (g["check"], pn(g["pass_"]), g["detail"][:180]))

    glb_fail = 0 if glb["pass_"] else 1
    js_fail = len([r for r in js_rows if not r["pass_"]])
    gate_fail = len([g for g in gates if not g["pass_"]])
    js_pass = len(js_rows) - js_fail
    gates_pass = len(gates) - gate_fail
    total_fail = glb_fail + js_fail + gate_fail
    total_pass = (1 - glb_fail) + js_pass + gates_pass
    if not a.quiet:
        print("\nSUMMARY glb=%d/%d | js=%d/%d | gates=%d/%d | TOTAL pass=%d fail=%d -> %s (exit %d)" % (
            1 - glb_fail, 1, js_pass, len(js_rows), gates_pass, len(gates), total_pass, total_fail,
            "PASS" if total_fail == 0 else "FAIL", 0 if total_fail == 0 else 1))
    if a.json:
        rep = dict(
            schema="rsb.round10_verify/v1", mode=mode, repo=repo, integrated=integrated,
            baseline=dict(file=os.path.relpath(BASELINE_SNAPSHOT, repo) if BASELINE_SNAPSHOT.startswith(repo) else BASELINE_SNAPSHOT,
                          loaded=snap_ok,
                          sha256=sha256_file(BASELINE_SNAPSHOT) if os.path.isfile(BASELINE_SNAPSHOT) else None),
            glb=dict(asset=glb["asset"], member=glb["member"], pass_=glb["pass_"], found=glb["found"],
                     path=os.path.relpath(glb["path"], repo) if glb.get("path") and glb["path"].startswith(repo) else glb.get("path"),
                     info=glb["info"], checks=glb["checks"], warnings=glb["warnings"]),
            js=[dict(member=r["member"], file=r["file"],
                     path=os.path.relpath(r["path"], repo) if r.get("path") and r["path"].startswith(repo) else r.get("path"),
                     found=r["found"], pass_=r["pass_"], checks=r["checks"], info=r["info"],
                     warnings=r["warnings"]) for r in js_rows],
            gates=gates,
            summary=dict(glb_pass=1 - glb_fail, glb_total=1, js_pass=js_pass, js_total=len(js_rows),
                         gates_pass=gates_pass, gates_total=len(gates), pass_=total_pass,
                         fail=total_fail, ok=total_fail == 0))
        jd = os.path.dirname(os.path.abspath(a.json))
        if jd and not os.path.isdir(jd):
            os.makedirs(jd, exist_ok=True)
        with open(a.json, "w", encoding="utf8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
            f.write("\n")
        if not a.quiet:
            print("wrote", a.json)
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
