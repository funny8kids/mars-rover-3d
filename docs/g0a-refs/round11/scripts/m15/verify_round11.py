#!/usr/bin/env python3
"""verify_round11.py — RED STARBASE Round 11 「盛典终章 · 天际线平衡 + 烟花盛典」 acceptance gate (m15).

Checks the 11 JS deliverables (m1..m11), the m12 `mega_festival_kit.glb` (3-node festival kit),
the m13 R11 baseline (14 previews + stats + manifest + shot11 tool), m14 TUNING-R11.md and the
m16 qa11 / static_scan artefacts, and — in integrated mode — the repo gates
(audit_double_sided --check / check-js / check-imports / build_fonts --check), src wiring
(main.js imports fireworks.js + createFireworks, night_show drives opts.fireworks, megacity
references the R10 crown + optionally mega_festival_kit).

Member mode (default) scans ../m*/ (the swarm directory .ultramath/<swarm>).
  node --check, selftest.mjs exit 0, R10-contract superset (exports / uniform tokens / return
  keys / tune keys / 15 state keys / 24-point dayT sun+moon+sky.setSun bit-identity / layoutHash
  f886802a...), runtime factory probe (out/runtime_probe.mjs), 24-point env probe
  (out/env_probe.mjs) and real-GLB megacity assembly probe (out/megacity_probe.mjs).

Round 11 additions over the R10 gate (verify_round10.py):
  * module map re-keyed: m1 environment v5, m2 megacity v6, m3 post v5, m4 fireworks (new),
    m5 night_show v3, m6 night_audio v3, m7 sky v5, m8 sky_holo v4, m9 wet_ground v3,
    m10 neon_life v5, m11 thunder_lightning v3, m12 mega_festival_kit.glb.
  * fireworks runtime contract (createFireworks -> group/update/setShow/setPixelRatio/resize/
    dispose/counts/tune; 1-2 draws, <=8,000 tris, 0 textures, day-hidden, 3 programs).
  * night_show fireworks director probe (opts.fireworks drives setShow+update; audio cue 'burst').
  * megacity night-glow budget surface + hi draws <= 65 (stretch <= 60) / hi tris <= 540,000
    (stretch <= 520,000); hi total tris <= 590,000 incl. fireworks + festival kit; std totals.
  * festival kit GLB gates: 3 nodes, <=8,000 tris, <=8 palette materials, 0 textures, closed
    shells, real three_load_check, visual_audit zero counters, anchors.json, >=6 previews,
    two identical build sha logs.
  * m13 base11 14-shot baseline, m14 TUNING-R11.md + selftest.mjs, m16 qa11 artefacts.

Usage:
  python3 .ultramath/smy3piz6g/m15/out/verify_round11.py
  python3 .ultramath/smy3piz6g/m15/out/verify_round11.py --src public/assets
  python3 ... --json PATH      --quiet     --no-js     --no-probe
  python3 ... --selftest-timeout SEC       --swarm DIR   (default: ../ relative to this file)
  python3 ... --snapshot       (re)write out/baseline_r10_contract.json from the current R10 repo src

Exit code 0 iff every enabled check PASSed (warnings do not fail). Deterministic: sorted
traversal, no timestamps, PYTHONHASHSEED-independent.
"""
import argparse, glob, hashlib, json, math, os, re, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)                                   # .ultramath/<swarm>/m15
SWARM_DEFAULT = os.path.dirname(MYDIR)                          # .ultramath/<swarm>
REPO_DEFAULT = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
BASELINE_SNAPSHOT = os.path.join(HERE, "baseline_r10_contract.json")

# ── m12 mega_festival_kit.glb (Round 11) ────────────────────────────────────────────────────────
GLB_NAME = "mega_festival_kit"
GLB_MEMBER = "m12"
GLB_NODES = ["mortar_pod", "lantern_rig", "stage_sign"]
GLB_TRIS_CAP = 8000
KIT_NODE_TRIS_SOFT = 5000          # per-node sanity (soft warning above)
MAX_MATERIALS = 8
KIT_PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_trim", "mega_glass",
               "neon_cyan", "neon_amber", "neon_white", "neon_red", "neon_magenta"]
NEON_NAMES = ["neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red"]
MAX_IMAGES = 0
SHEET_EXCEPTIONS = {"mega_ads", "mega_windows"}
EXPECTED_PREVIEWS_M12 = 6

# ── Round 11 six-view / baseline / perf targets ─────────────────────────────────────────────────
TARGETS = dict(
    six_median_max=50.0, six_mean_max=46.0, clip_max=1.2,
    tb_max=1.25, tb_chase_max=1.15, br_max=2.1,
    hbar_share_max=3.5, hbar_thick_max=10.0, storm_median_min=38.0,
    dusk_delta_max=1.0,
    hi_mega_draws_max=65, hi_mega_draws_stretch=60,
    hi_mega_tris_max=540000, hi_mega_tris_stretch=520000,
    hi_total_tris_max=590000,
    std_total_draws_max=95, std_total_tris_max=470000,
    mega_instances=140,
    layout_hash="f886802a11e176c86b1bdb72dfdf746822d662594e0bda3d5e7feccd13523c82",
    fireworks_draws_max=2, fireworks_tris_max=8000,
    kit_tris_max=8000, kit_mats_max=8, kit_previews=6, kit_anchors_min=3,
    m13_shots=14, m14_shots_max=24,
)
# FX (non-megacity) fallbacks when a module probe is unavailable: R10 neon_weather (unchanged) +
# sky dome 1 draw + R10 WP caps for the FX modules.
FX_WEATHER = dict(hi=(4, 5786), std=(4, 4164))
FIREWORKS_FALLBACK = (2, 8000)
KIT_FALLBACK = (8, 8000)

STATE_KEYS = ["sunDir", "dayF", "nightF", "duskF", "stormF", "clock", "stormAmp", "stormPhase",
              "stormSpeed", "stormGust", "stormLoad", "stormWindX", "stormWindZ", "stormEta",
              "sunShade"]

# R10 tune defaults that R11 must keep (superset; new keys must be neutral by default).
TUNE_DEFAULTS_ENV = {"nightHemi": 1.0, "nightAmb": 1.0, "fillScale": 1.0, "fogScale": 1.0,
                     "fogColorMul": 1.0, "nightKeyWarm": 0.0, "nightFillWarm": 0.0, "stormLift": 1.0}
TUNE_DEFAULTS_WET = {"wetness": 1.0, "refl": 1.0, "ripple": 1.0, "glint": 1.0, "segment": 1.0,
                     "showGain": 1.0, "spread": 1.0}
TUNE_DEFAULTS_NEON = {"beam": 1.0, "pillar": 1.0, "traffic": 1.0, "beacon": 1.0}
TUNE_DEFAULTS_HOLO = {"intensity": 1.0, "low": 1.0}

# m13 R11 baseline shots: 13 R10 core views + one of menu / fireworks (14 shots total).
M13_CORE = ["start", "hub", "site_n", "site_s", "site_e", "site_w",
            "chase_start", "chase_hub", "dusk_start", "day_start", "storm_start",
            "show_hub", "bolt_start"]
M13_OPT = ["menu", "fireworks"]
M13_SHOTS = M13_CORE + M13_OPT

# ── JS deliverables (m1..m11) ───────────────────────────────────────────────────────────────────
# baseline: repo path of the R10 source that the module replaces (None = brand-new module).
JS_MODULES = [
    dict(member="m1", file="environment.js", src="src/world/environment.js",
         baseline="src/world/environment.js", new_exports=[], new_uniforms=[],
         markers=[r"\btune\b", r"\bnightHemi\b", r"\bnightAmb\b", r"\bfillScale\b", r"\bfogScale\b",
                  r"\bfogColorMul\b", r"\bnightKeyWarm\b", r"\bnightFillWarm\b", r"\bstormLift\b",
                  r"\bflash\b", r"\bsetSun\b"] + [r"\b%s\b" % k for k in STATE_KEYS],
         soft=[r"height\s*fog|heightFog|fogHeight|topBand|bandFog|fogTop|fogGradient|FOG_TOP|topFog"],
         deps=None, no_random=True, custom="env",
         numbers={"fog_night": r"FOG_NIGHT\s*=\s*([0-9.]+)"}),
    dict(member="m2", file="megacity.js", src="src/world/megacity.js",
         baseline="src/world/megacity.js", new_exports=[], new_uniforms=[],
         markers=[r"mega_sky_crown", r"\bsky_fan\b", r"\bcloud_lens\b", r"\bholo_ribbon\b",
                  r"\bcomputeCrownMounts\b", r"SKY_CROWN_", r"\bmaterialGroups\b", r"\banchors\b",
                  r"\bshowMounts\b", r"\bshowArrays\b", r"\bcrown\b",
                  r"nightBudget|glowBudget|emissiveBudget|nightGlow|glowTune|setNightGlow|"
                  r"emissiveIntensity|nightScale|glowScale"],
         soft=[r"mega_festival_kit", r"mortar_pod|lantern_rig|stage_sign",
               r"computeFestivalMounts|FESTIVAL_MOUNT_TABLE|festivalMounts"],
         deps=None, no_random=True,
         numbers={"budget": r"nightBudget|glowBudget|emissiveBudget|nightGlow|emissiveIntensity"}),
    dict(member="m3", file="post.js", src="src/fx/post.js",
         baseline="src/fx/post.js", new_exports=[], new_uniforms=[],
         markers=[r"\bcreatePost\b", r"\buCyberAna\b", r"\buStarAmt\b", r"\buAnaThreshold\b",
                  r"\bsetSize\b", r"\bcomposer\b", r"\bbloom\b", r"\bfinal\b", r"\bfxaa\b",
                  r"RenderPass", r"UnrealBloomPass", r"OutputPass", r"DepthAOpass",
                  r"topBand|topRoll|rolloff|Rolloff|shoulder|uTop|topW|vignetteTop|nightRoll|topFall"],
         soft=[r"toe", r"white|temp|warm|balance", r"glare", r"slide|coalesce|merge|rain"],
         deps=None, no_random=True, custom="post",
         numbers={"rainlens": r"\buRainLensW\b"}),
    dict(member="m4", file="fireworks.js", src="src/fx/fireworks.js",
         baseline=None, new_exports=["createFireworks"], new_uniforms=[],
         markers=[r"\bcreateFireworks\b", r"\bgroup\b", r"\bupdate\b", r"\bsetShow\b",
                  r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b", r"\bcounts\b", r"\btune\b",
                  r"\buShow\b", r"AdditiveBlending|additive", r"trail|Trail|tail|Tail",
                  r"shell|Shell|burst|Burst|spark|Spark",
                  r"cyan|neon_cyan", r"magenta|neon_magenta", r"white|neon_white"],
         soft=[r"\bprogram\b", r"gravity|drag", r"anchors?"],
         deps="three-only", no_random=True,
         numbers={"tris": r"tris\s*[:=]\s*(\d+)", "draws": r"draws\s*[:=]\s*(\d+)"}),
    dict(member="m5", file="night_show.js", src="src/fx/night_show.js",
         baseline="src/fx/night_show.js", new_exports=[], new_uniforms=[],
         markers=[r"\bupdate\b", r"\btrigger\b", r"\bsetEnabled\b", r"\bcounts\b",
                  r"get\s+state\s*\(", r"\bperiod\b", r"\bduration\b", r"\bstartAt\b",
                  r"\bshowCue\b", r"\buShow\b", r"\bsetShow\b", r"\bshowBeams\b", r"\bwetGround\b",
                  r"\bneonLife\b", r"\bskyHolo\b", r"\bmegacity\b", r"\baudio\b", r"\benv\b",
                  r"\bprogram\b", r"\bpre\b", r"neon_cyan", r"neon_magenta", r"neon_white",
                  r"\bfireworks\b", r"burst|firework"],
         soft=[r"neon_amber", r"neon_red", r"['\"]A['\"]", r"['\"]B['\"]", r"['\"]C['\"]",
               r"schedule|launchAt|burstAt|scheduleA|SCHEDULE"],
         deps="three-only", no_random=True,
         numbers={"period": r"period\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "duration": r"duration\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "startAt": r"startAt\s*[:=]\s*(\d+(?:\.\d+)?)"}),
    dict(member="m6", file="night_audio.js", src="src/audio/night_audio.js",
         baseline="src/audio/night_audio.js", new_exports=[], new_uniforms=[],
         markers=[r"\bupdate\b", r"\bthunder\b", r"\bshowCue\b", r"\bsetEnabled\b", r"\bsetVolume\b",
                  r"\bdispose\b", r"\bcounts\b", r"\bgetFlash\b", r"\bisMuted\b", r"AudioContext",
                  r"\bnightF\b", r"\bduskF\b", r"\bstormF\b", r"\bgust\b",
                  r"burst", r"crackle|Crackle|pop|Pop|噼啪"],
         soft=[r"\bpan\b", r"\bnear\b", r"\bfar\b", r"roll"],
         forbidden=[r"new\s+Audio\s*\(", r"\.(?:ogg|mp3|wav|flac)\b"],
         deps="none-or-three", no_random=True,
         numbers={"master": r"\b0\.22\b", "band": r"\b2200\b"}),
    dict(member="m7", file="sky.js", src="src/world/sky.js",
         baseline="src/world/sky.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetSun\b", r"\benvScene\b", r"\buShow\b", r"\buGlowW\b", r"\buFlash\b"],
         soft=[r"cloud", r"curtain|rain", r"halo", r"\bfbm[0-9]?\s*\("],
         deps=None, no_random=True, custom="sky",
         numbers={"gloww": r"uGlowW\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "show": r"uShow\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "flash": r"uFlash\s*:\s*\{\s*value\s*:\s*([0-9.]+)"}),
    dict(member="m8", file="sky_holo.js", src="src/fx/sky_holo.js",
         baseline="src/fx/sky_holo.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bintensity\b", r"\bupdate\b", r"\bcounts\b",
                  r"\bresize\b", r"\bdispose\b"],
         soft=[r"setProgram|pattern|批次", r"\bprogram\b"],
         deps="three-only", no_random=True,
         numbers={"gain": r"0\.6\s*\*|uShow"}),
    dict(member="m9", file="wet_ground.js", src="src/fx/wet_ground.js",
         baseline="src/fx/wet_ground.js", new_exports=["createWetGround"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b",
                  r"\bcounts\b", r"\btune\b", r"\bwetness\b", r"\brefl\b", r"\bripple\b",
                  r"\bglint\b", r"\bsegment\b", r"\bshowGain\b", r"\bspread\b",
                  r"depthWrite\s*:\s*false", r"\bpolygonOffset\b", r"AdditiveBlending|additive",
                  r"\b48\b", r"\bfog\s*:\s*false\b"],
         soft=[r"\bsetShow\b", r"state\.show", r"firework|Firework|烟花", r"ring|Ring"],
         deps="three-only", no_random=True,
         numbers={"grid": r"\b(48)\b", "tris_cap": r"\b(5000)\b"}),
    dict(member="m10", file="neon_life.js", src="src/fx/neon_life.js",
         baseline="src/fx/neon_life.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bbeam\b", r"\bpillar\b", r"\btraffic\b",
                  r"\bbeacon\b", r"\bupdate\b", r"\bcounts\b", r"\bresize\b", r"\bdispose\b",
                  r"quality|setQuality", r"\blod\b|LOD|\bstd\b|\bhi\b"],
         soft=[r"\bprogram\b", r"setLOD|finer"],
         deps=None, no_random=True,
         numbers={"lod": r"\blod\b|LOD"}),
    dict(member="m11", file="thunder_lightning.js", src="src/fx/thunder_lightning.js",
         baseline="src/fx/thunder_lightning.js", new_exports=["createThunder"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b", r"\bdispose\b",
                  r"\bcounts\b", r"\bflash\b", r"\buFlash\b", r"\.flash\s*=", r"\benv\b", r"\bsky\b",
                  r"\btrigger\b", r"sheet|Sheet", r"camera|cam\b"],
         soft=[r"near|close|inFrame|inView|frustum", r"\b500\b", r"\b900\b", r"\bband\b"],
         deps="three-only", no_random=True,
         numbers={"clear_min": r"clearInterval[^0-9]*(\d+)", "storm_min": r"stormInterval[^0-9]*(\d+)"}),
]
JS_BY_MEMBER = {m["member"]: m for m in JS_MODULES}
JS_ORDER = [m["member"] for m in JS_MODULES]
INTEGRATED_WIRING = dict(
    fireworks_created=["fireworks", "createFireworks"],
    megacity_tokens=["mega_sky_crown", "sky_fan", "cloud_lens", "holo_ribbon", "computeCrownMounts"],
    night_show_tokens=["fireworks", "setShow", "showBeams", "wetGround"],
    main_tokens=["fireworks", "nightShow", "createNightShow", "showBeams", "wetGround"],
    audio_burst="burst",
)
KIT_WIRING_TOKENS = ["mega_festival_kit"]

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
        detail=("all R10 uniform tokens present (%d required, %d u* tokens)" % (len(required_uniforms), len(uniforms)))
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


# ───────────────────────────── R11 static checks (overrides) ─────────────────────────────
_BASE_CONTRACT_STATIC = contract_static


def contract_static(mod, text, baseline_entry, warns, base_snap):
    """R10 contract_static + R11 hard wall-clock / Math.random ban (elapsed/uTime only)."""
    checks, info = _BASE_CONTRACT_STATIC(mod, text, baseline_entry, warns, base_snap)
    code = strip_js_comments(text)
    dn = len(re.findall(r"\bDate\.now\b", code))
    pn = len(re.findall(r"\bperformance\.now\b", code))
    info["date_now"] = dn
    info["perf_now"] = pn
    checks["no_wallclock"] = dict(
        pass_=(dn == 0 and pn == 0),
        detail="no Date.now / performance.now (elapsed/uTime only)" if (dn == 0 and pn == 0)
        else "wall-clock time found: Date.now x%d, performance.now x%d" % (dn, pn))
    return checks, info


def check_env_custom(text, warns):
    """m1 environment v5: R10 fog constants kept for dusk/day; night fog density in a sane band."""
    out = {}
    m = re.search(r"FOG_NIGHT\s*=\s*([0-9.]+)(?:\s*\*\s*([0-9.]+))?", text)
    if m:
        rho = float(m.group(1)) * (float(m.group(2)) if m.group(2) else 1.0)
        out["fog_night"] = dict(pass_=0.0003 <= rho <= 0.0020,
                                detail="FOG_NIGHT=%.5f (R10 0.00105; sane band 0.0003-0.0020)" % rho)
    else:
        out["fog_night"] = dict(pass_=False, detail="FOG_NIGHT assignment not found")
    for k in ("DUSK", "DAY"):
        mm = re.search("FOG_%s\\s*=\\s*([0-9.]+)" % k, text)
        if mm:
            want = 0.00175 if k == "DUSK" else 0.00280
            out["fog_%s_unchanged" % k.lower()] = dict(
                pass_=abs(float(mm.group(1)) - want) < 1e-9,
                detail="FOG_%s=%s (R10 %.5f; day/dusk must stay bit-identical)" % (k, mm.group(1), want))
        else:
            out["fog_%s_unchanged" % k.lower()] = dict(pass_=False, detail="FOG_%s assignment not found" % k)
    return out


def check_sky_custom(text, baseline_entry, warns):
    """m7 sky v5: fbm call sites at most R10 + 2."""
    out = {}
    base_fbm = (baseline_entry or {}).get("fbm_calls")
    now = count_fbm_sites(text)
    if base_fbm is None:
        out["fbm_delta"] = dict(pass_=True, detail="fbm sites %d (no R10 baseline count)" % now)
    else:
        d = now - base_fbm
        out["fbm_delta"] = dict(pass_=d <= 2,
                                detail="fbm call sites R10 %d -> R11 %d (delta %+d; WP +<=2)" % (base_fbm, now, d))
        if d < 0:
            warns.append("sky fbm sites reduced %d -> %d" % (base_fbm, now))
    return out


def check_post_custom(text, baseline_entry, warns):
    """m3 post v5: texture2D taps <= R10 + 2, anamorphic blur sigma sane, night top-band rolloff."""
    out = {}
    base_n = (baseline_entry or {}).get("texture2d_count")
    now = count_texture2d(text)
    if base_n is None:
        out["samples"] = dict(pass_=True, detail="texture2D( count %d (no R10 baseline count)" % now)
    else:
        d = now - base_n
        out["samples"] = dict(pass_=d <= 2,
                              detail="texture2D( taps R10 %d -> R11 %d (delta %+d; FINAL taps +<=2)" % (
                                  base_n, now, d))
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
    # R11: night top-band rolloff must be present (uniform / tune / vertical weight in FINAL)
    has_top = bool(re.search(
        r"topBand|topRoll|rolloff|Rolloff|uTop|topW|vignetteTop|nightRoll|topFall|shoulder", text))
    out["top_rolloff"] = dict(
        pass_=has_top,
        detail="night top-band rolloff lever present" if has_top else "no top-band rolloff lever found")
    return out


# ───────────────────────────── festival kit brief checks ─────────────────────────────
def brief_checks(wb, node_tris, total_tris, warns=None):
    """m12 mega_festival_kit.glb: 3 nodes, Y-up bottom-centre origin, total <= 8,000 tris."""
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
            add("%s:tris>0" % nd, False, "node missing")
            continue
        e = ext(b)
        c = ctr(b)
        base = b[0][1]
        # Y-up bottom-centre origin: the footprint is centred on x/z = 0 and the base sits on y=0
        # (R9/R10 kit convention allows a plinth sunk up to ~6 m below the origin).
        origin_ok = _in(base, -6.0, 3.0) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.0
        add("%s:bbox" % nd, origin_ok,
            "W %.1f H %.1f D %.1f baseY %.1f ctr(%.1f,%.1f)" % (e[0], e[1], e[2], base, c[0], c[2]))
        nt = node_tris.get(nd, 0)
        add("%s:tris>0" % nd, 0 < nt <= GLB_TRIS_CAP, "%d tris" % nt)
        if nt > KIT_NODE_TRIS_SOFT and warns is not None:
            warns.append("%s tris %d above soft per-node %d" % (nd, nt, KIT_NODE_TRIS_SOFT))
    add("kit:tris<=%d" % GLB_TRIS_CAP, 0 < total_tris <= GLB_TRIS_CAP, "%d tris" % total_tris)
    add("kit:nodes3", all(nd in wb for nd in GLB_NODES),
        "mesh nodes present: " + ", ".join(nd for nd in GLB_NODES if nd in wb))
    return out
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



# ───────────────────────────── probes (R11 signatures) ─────────────────────────────
def run_megacity_probe(mg_path, assets_dir, crown_glb, kit_glb, quality, node, repo):
    probe = os.path.join(HERE, "megacity_probe.mjs")
    if not node or not mg_path or not os.path.isfile(probe):
        return {"ok": False, "error": "probe unavailable"}
    args = [node, probe, os.path.abspath(mg_path), os.path.abspath(assets_dir),
            os.path.abspath(crown_glb) if crown_glb and os.path.isfile(crown_glb) else "-",
            os.path.abspath(kit_glb) if kit_glb and os.path.isfile(kit_glb) else "-",
            quality]
    rc, so, se = run(args, cwd=repo, timeout=240)
    try:
        return json.loads(so.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"ok": False, "error": (se or so)[-400:]}


PROBE_KEEP = (
    "keys", "returnKeys", "tune", "counts", "countsStd", "countsNight", "countsProgB", "countsProgC",
    "countsAfterDay", "countsAfterIdle", "byQuality", "uniforms", "uniformKeys", "curves", "curvesN",
    "state0", "stateAfterTrigger", "stateAfter5", "stateTrigger_B", "stateTrigger_num1",
    "stateTrigger5_B", "stateTrigger5_num1", "flash0", "flash5", "flashTrigger", "flashTrigger3",
    "noopOk", "hasAudioContext", "layoutHash", "layoutLens", "assets", "showMountCount",
    "showMountCrownCount", "showMountByNode", "showMountByNodeBase", "crownMountCount",
    "crownByNode", "crownByHostNode", "crownExports", "hasCrownAsset", "hasSetShow", "poses",
    "timing", "config", "groupIsObject3D", "groupVisibleNight", "groupVisibleDay", "runOk",
    "staged", "hasMap", "groupChildren", "fwSetShowCalls", "fwUpdateCalls", "fwLaunchCalls",
    "fwBurstCalls", "fwPrograms",
    "fwMaxLevel", "fwLastShow", "cueKinds", "cueBurstPrograms", "cueCount", "hasComputeFestivalMounts",
    "festivalTableRows", "festivalMountCount", "megacityExtraExports", "megacityPublicExports",
    "hasShowArraysAsset", "hasComputeCrownMounts", "crownNodeNames",
)


# ───────────────────────────── baseline snapshot (R10 tree) ─────────────────────────────
def build_baseline_snapshot(repo):
    snap = {"schema": "rsb.round11_baseline_r10/v1", "gitHead": None, "files": {},
            "megacity": {}, "sky": {}, "environment": {}, "post": {}, "sky_holo": {},
            "night_show": {}, "thunder": {}, "wet_ground": {}, "neon_life": {}, "megacity_probe": {}}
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
        entry["tune"] = rec.get("tune")
        if rec.get("state0"):
            entry["state0"] = rec["state0"]
    r = recs.get("megacity.js") or {}
    for k in ("assets", "planHash", "layoutHash", "layoutLens", "showMountCount",
              "showMountByNode", "showMountHosts", "showMountScales", "showNodeNames",
              "showAnchorNodes", "hostAnchorHosts", "crownMountCount", "crownByNode",
              "crownByHostNode", "crownExports", "megacityExtraExports"):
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
    if r.get("tune"):
        snap["sky_holo"]["tune"] = r["tune"]
    r = recs.get("night_show.js") or {}
    if r.get("timing"):
        snap["night_show"]["timing"] = r["timing"]
    if r.get("state0"):
        snap["night_show"]["state0"] = r["state0"]
        snap["night_show"]["stateKeys"] = sorted(r["state0"].keys())
    if r.get("returnKeys"):
        snap["night_show"]["returnKeys"] = r["returnKeys"]
    r = recs.get("thunder_lightning.js") or {}
    if r.get("config"):
        snap["thunder"]["config"] = r["config"]
    if r.get("returnKeys"):
        snap["thunder"]["returnKeys"] = r["returnKeys"]
    r = recs.get("wet_ground.js") or {}
    if r.get("tune"):
        snap["wet_ground"]["tune"] = r["tune"]
    if r.get("returnKeys"):
        snap["wet_ground"]["returnKeys"] = r["returnKeys"]
    r = recs.get("neon_life.js") or {}
    if r.get("tune"):
        snap["neon_life"]["tune"] = r["tune"]
    if r.get("returnKeys"):
        snap["neon_life"]["returnKeys"] = r["returnKeys"]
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
    # R10 megacity real-GLB baseline perf (hi/std) for the perf budget before/after table.
    mg_p = os.path.join(repo, "src/world/megacity.js")
    assets_dir = os.path.join(repo, "public", "assets")
    if os.path.isfile(mg_p) and os.path.isdir(assets_dir):
        crown_p = os.path.join(assets_dir, "mega_sky_crown.glb")
        for q in ("hi", "std"):
            mpr = run_megacity_probe(mg_p, assets_dir, crown_p if os.path.isfile(crown_p) else None,
                                     None, q, node, repo)
            if mpr.get("ok"):
                snap["megacity_probe"][q] = {
                    k: mpr.get(k) for k in ("draws", "tris", "verts", "instances", "anchors",
                                            "showMounts", "showMountCrownCount", "showMountByNodeBase",
                                            "materialGroups", "missing", "byAssetCrown", "byAssetShow")
                }
    return snap


def load_baseline(repo):
    try:
        with open(BASELINE_SNAPSHOT, encoding="utf8") as f:
            return json.load(f), True
    except Exception:  # noqa: BLE001
        return build_baseline_snapshot(repo), False


# ───────────────────────────── m12 GLB verification ─────────────────────────────
def locate_audit_json(swarm, glb_path, kind="visual"):
    """Find m12's visual_audit json (has totals.inverted_closed_shells) or anchors.json."""
    cands = []
    # R11 coordinator fix: the live swarm directory comes FIRST. In integrated mode glb_path is
    # public/assets/<kit>.glb and the recursive repo glob below skips dot-directories, so it used
    # to pick docs/g0a-refs/round10/audits/m12_anchors.json (R10 sky-crown anchors) instead of the
    # R11 member's own m12/audits/anchors.json.
    if swarm and os.path.isdir(swarm):
        cands += sorted(glob.glob(os.path.join(swarm, "m12", "audits", "anchors.json")))
        cands += sorted(glob.glob(os.path.join(swarm, "m12", "audits", "visual*.json")))
        cands += sorted(glob.glob(os.path.join(swarm, GLB_MEMBER, "**", "*.json"), recursive=True))
    if glb_path:
        d = os.path.dirname(os.path.abspath(glb_path))
        for up in (d, os.path.dirname(d), os.path.dirname(os.path.dirname(d))):
            cands += sorted(glob.glob(os.path.join(up, "audits", "*.json")))
            cands += sorted(glob.glob(os.path.join(up, "**", "*.json"), recursive=True))
    seen = set()
    for p in cands:
        if p in seen or not os.path.isfile(p) or os.path.getsize(p) > 4_000_000:
            continue
        seen.add(p)
        try:
            j = json.load(open(p, encoding="utf8"))
        except Exception:  # noqa: BLE001
            continue
        if kind == "visual":
            if isinstance(j, dict) and isinstance(j.get("totals"), dict) and "inverted_closed_shells" in j["totals"]:
                return p
        else:  # anchors
            base = os.path.basename(p).lower()
            if "anchor" in base and isinstance(j, (dict, list)):
                return p
    return None


def verify_glb(name, path, repo, swarm, allow_missing_audit=False, integrated=False):
    r = dict(asset=name, member=GLB_MEMBER, path=path, found=bool(path), checks={}, info={},
             errors=[], warnings=[])

    def chk(k, ok, detail=""):
        r["checks"][k] = dict(pass_=bool(ok), detail=detail)
        if not ok:
            r["errors"].append("%s: %s" % (k, detail))

    need_checks = ("exists", "budget", "palette", "nodes", "brief", "three_load_check",
                   "closed_shells", "audit", "anchors")
    if not path or not os.path.isfile(path):
        for k in need_checks:
            chk(k, False, "file not found (expected m12/out/%s.glb)" % name)
        r["pass_"] = False
        return r
    chk("exists", True, os.path.relpath(path, repo) if path.startswith(repo) else path)
    try:
        g = read_glb(path)
    except Exception as e:  # noqa: BLE001
        for k in need_checks[1:]:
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
    r["info"]["textures"] = len(g["json"].get("textures", []))

    # budget: official art_budget_check.py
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

    # palette + materials + 0 textures
    bad = [m for m in st["matNames"] if m not in KIT_PALETTE]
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
    if len(st["images"]) > MAX_IMAGES or r["info"]["textures"] > 0:
        ok = False; detail.append("textures present: images=%d textures=%d (WP: 0)" % (
            len(st["images"]), r["info"]["textures"]))
    chk("palette", ok, "; ".join(detail) if detail else "%d mats all palette (<=%d); neon=%s; 0 textures" % (
        len(st["matNames"]), MAX_MATERIALS, ",".join(neon_present)))

    # nodes
    nn = set(st["nodeNames"])
    miss = [n for n in GLB_NODES if n not in nn]
    chk("nodes", not miss,
        ("all 3 required nodes present: " + ",".join(GLB_NODES)) if not miss
        else "missing: " + ", ".join(miss))

    # brief geometry
    try:
        wb = node_local_bboxes(g)
        bc = brief_checks(wb, st["nodeTris"], st["tris"], r["warnings"])
        fails = [x for x in bc if not x[1]]
        r["info"]["brief"] = {cid: dict(ok=ok_, detail=det) for cid, ok_, det in bc}
        r["info"]["bbox"] = {k: [round(v, 2) for v in v[0]] + [round(v, 2) for v in v[1]]
                             for k, v in sorted(wb.items())}
        chk("brief", not fails,
            ("%d/%d brief checks pass: " % (len(bc), len(bc)) + "; ".join("%s [%s]" % (c, d) for c, _, d in bc))
            if not fails else "; ".join("%s: %s" % (c, d) for c, _, d in fails))
    except Exception as e:  # noqa: BLE001
        chk("brief", False, "bbox/brief error: %s" % e)

    # three_load_check (r169 GLTFLoader, real three)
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

    # member visual_audit JSON — WP: inv=nm=deg=bnd=float=inter=copl=0
    ap = locate_audit_json(swarm, path, "visual")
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

    # member anchors.json (local anchors + recommended mount table)
    anc = locate_audit_json(swarm, path, "anchors")
    if not anc:
        det = "anchors.json not found (expected m12/audits/anchors.json)"
        if allow_missing_audit or integrated:
            r["checks"]["anchors"] = dict(pass_=True, detail="WARN " + det)
            r["warnings"].append(det)
        else:
            chk("anchors", False, det)
    else:
        try:
            raw = open(anc, encoding="utf8").read()
            aj = json.loads(raw)
            blob = json.dumps(aj, sort_keys=True)
            nodes_in = [n for n in GLB_NODES if n in blob]
            mount_key = bool(re.search(r"mount|recommend|attach|place|host|slot|挂点", blob, re.I))
            ok = len(nodes_in) == len(GLB_NODES) and mount_key and len(raw) >= 120
            chk("anchors", ok, "anchors.json %s: nodes=%s mountTable=%s (%d B)" % (
                os.path.relpath(anc, repo), ",".join(nodes_in) or "-", mount_key, len(raw)))
            r["info"]["anchors_file"] = os.path.relpath(anc, repo)
        except Exception as e:  # noqa: BLE001
            chk("anchors", False, "anchors json unreadable: %s" % e)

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
        return dict(pass_=True, detail="WARN R10 dayT24 baseline missing (regenerate --snapshot before integration)")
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
        return dict(pass_=False, detail="bit-identity vs R10 broken at %d/24 points: %s" % (len(mism), "; ".join(mism[:6])))
    return dict(pass_=True, detail="24/24 dayT points bit-identical to R10 (state 15 keys + sun/moon dirs + sky.setSun 7 args)")


# ───────────────────────────── runtime contract checks (R11) ─────────────────────────────
def _tune_check(tune, defaults, min_new=0, new_band=(0.0, 6.0)):
    """R10 tune superset: R10 keys present with R10 defaults; new keys finite in new_band."""
    parts = []
    ok = isinstance(tune, dict)
    missing = [k for k in defaults if not (ok and k in tune)]
    bad = [k for k in defaults if ok and k in tune and not (
        isinstance(tune[k], (int, float)) and math.isfinite(tune[k]) and abs(tune[k] - defaults[k]) <= 1e-9)]
    newk = sorted(set(tune or {}) - set(defaults))
    vals_ok = True
    for k in newk:
        v = tune.get(k)
        if not (isinstance(v, (int, float)) and math.isfinite(v) and new_band[0] <= v <= new_band[1]):
            vals_ok = False
    if missing:
        parts.append("missing R10 tune keys: " + ",".join(missing))
    if bad:
        parts.append("R10 tune defaults changed: " + ",".join(bad))
    if len(newk) < min_new:
        parts.append("need >=%d new tune key(s), got %s" % (min_new, newk))
    if not vals_ok:
        parts.append("new tune values out of band %s / non-finite: %s" % (list(new_band), newk))
    ok = ok and not missing and not bad and len(newk) >= min_new and vals_ok
    return ok, parts, newk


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
            detail=("%d returned keys (R10 baseline %d all present)" % (len(rec["returnKeys"]), len(b["returnKeys"])))
            if not missf else "missing R10 return keys: " + ", ".join(missf))
    if rec.get("probeError"):
        checks["runtime_contract"] = dict(pass_=False, detail="probe error: " + str(rec["probeError"])[:220])
        return checks

    if fn == "environment.js":
        tune = rec.get("tune") or {}
        t_ok, parts, newk = _tune_check(tune, TUNE_DEFAULTS_ENV, min_new=1, new_band=(0.0, 6.0))
        sk = set(rec.get("stateKeys", []))
        state_ok = (sk == set(STATE_KEYS) and len(rec.get("stateKeys", [])) == 15)
        flashed = rec.get("flash")
        flash_ok = isinstance(flashed, (int, float)) and abs(flashed) <= 1e-9
        ok = (t_ok and state_ok and flash_ok and rec.get("hasUpdate") and rec.get("hasToggleWeather"))
        dparts = ["tune=%s" % json.dumps(tune, sort_keys=True), "newKeys=%s" % newk,
                  "stateKeys=%d flash=%s" % (len(sk), flashed)] + parts
        if not state_ok:
            dparts.append("state keys changed: missing=%s extra=%s" % (
                sorted(set(STATE_KEYS) - sk), sorted(sk - set(STATE_KEYS))))
        if not flash_ok:
            dparts.append("flash must start at 0")
        if not rec.get("hasUpdate"):
            dparts.append("update missing")
        if not rec.get("hasToggleWeather"):
            dparts.append("toggleWeather missing")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "wet_ground.js":
        tune = rec.get("tune") or {}
        t_ok, parts, newk = _tune_check(tune, TUNE_DEFAULTS_WET, min_new=0, new_band=(0.0, 6.0))
        has_show = rec.get("hasSetShow") is True or bool(re.search(r"state\.show", text))
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        ok = (t_ok and has_show and "setShowError" not in rec and draws <= 1 and tris <= 5000
              and rec.get("hasMap") is not True and _finite_nums(c))
        dparts = ["tune=%s" % json.dumps(tune, sort_keys=True), "setShow=%s" % rec.get("hasSetShow"),
                  "newKeys=%s" % newk, "counts=%s" % json.dumps(c, sort_keys=True)[:150]] + parts
        if not has_show:
            dparts.append("needs setShow(level) or state.show read")
        if rec.get("setShowError"):
            dparts.append("setShow error: " + str(rec["setShowError"])[:100])
        if draws > 1:
            dparts.append("draws %s > 1" % draws)
        if tris > 5000:
            dparts.append("tris %s > 5000" % tris)
        if rec.get("hasMap") is True:
            dparts.append("material has a texture map (WP: 0 textures)")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "thunder_lightning.js":
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        fl0, fl5 = rec.get("flash0"), rec.get("flash5")
        cfg = rec.get("config") or {}
        ci = cfg.get("clearInterval"); si = cfg.get("stormInterval")
        int_ok = True; iparts = []
        if isinstance(ci, list) and len(ci) == 2:
            good = 8 - 1e-9 <= ci[0] and ci[1] <= 40 + 1e-9 and ci[1] >= ci[0]
            int_ok = int_ok and good
            iparts.append("clear=%s" % ci)
        else:
            iparts.append("clear=?"); int_ok = False
        if isinstance(si, list) and len(si) == 2:
            good = 2 - 1e-9 <= si[0] and si[1] <= 12 + 1e-9 and si[1] >= si[0]
            int_ok = int_ok and good
            iparts.append("storm=%s" % si)
        else:
            iparts.append("storm=?"); int_ok = False
        trig_ok = "triggerError" not in rec and isinstance(rec.get("flashTrigger"), (int, float))
        fls = [x for x in (fl0, fl5, rec.get("flashTrigger"), rec.get("flashTrigger3")) if x is not None]
        bounds_ok = all(isinstance(x, (int, float)) and -1e-9 <= x <= 1 + 1e-9 for x in fls) and bool(fls)
        ok = (draws <= 3 and tris <= 6000 and int_ok and trig_ok and bounds_ok and _finite_nums(c))
        dparts = ["draws=%s tris=%s" % (draws, tris), " ".join(iparts),
                  "flash=[%s,%s,trig=%s,%s]" % (fl0, fl5, rec.get("flashTrigger"), rec.get("flashTrigger3")),
                  "counts=%s" % json.dumps(c, sort_keys=True)[:120]]
        if draws > 3:
            dparts.append("draws %s > 3" % draws)
        if tris > 6000:
            dparts.append("tris %s > 6000" % tris)
        if not int_ok:
            dparts.append("schedule must be clear 8-40 s / storm 2-12 s")
        if rec.get("triggerError"):
            dparts.append("trigger error: " + str(rec["triggerError"])[:100])
        if not bounds_ok:
            dparts.append("flash out of [0,1]")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "night_audio.js":
        c = rec.get("counts") or {}
        nodes = c.get("nodes")
        ok = rec.get("noopOk") is True and (nodes in (0, None)) and rec.get("hasAudioContext") is False
        dparts = ["noopOk=%s AudioContext=%s counts=%s" % (rec.get("noopOk"), rec.get("hasAudioContext"),
                  json.dumps(c, sort_keys=True)[:150])]
        if rec.get("noopError"):
            dparts.append("error: " + str(rec["noopError"])[:120])
        if nodes not in (0, None):
            dparts.append("counts.nodes=%s must be 0 without AudioContext" % nodes)
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "night_show.js":
        st0 = rec.get("state0") or {}
        stt = rec.get("stateAfterTrigger") or {}
        base_ns = base_snap.get("night_show") or {}
        base_sk = set(base_ns.get("stateKeys") or ["active", "cycle", "level", "phase", "t", "program", "pre"])
        need = base_sk | {"active", "phase", "level", "t", "cycle", "program", "pre"}
        miss_s = sorted(need - set(st0.keys()))
        base_st0 = base_ns.get("state0") or {}
        sdiff = [k for k in sorted(base_st0)
                 if k in st0 and json.dumps(st0[k], sort_keys=True) != json.dumps(base_st0[k], sort_keys=True)]
        fw_set = rec.get("fwSetShowCalls") or 0
        fw_upd = rec.get("fwUpdateCalls") or 0
        fw_ok = fw_set > 0 and not rec.get("fwError")
        if fw_ok and fw_upd == 0:
            warns.append("night_show delegates fireworks.update() to main.js (setShow=%d; check integrated wiring)" % fw_set)
        cues = rec.get("cueKinds") or []
        cue_rt = ("burst" in cues) or ("firework" in cues)
        cue_static = bool(re.search(r"['\"]burst['\"]|['\"]firework['\"]|\bburst\b", text))
        cue_ok = cue_rt or cue_static
        timing = rec.get("timing") or {}
        t_ok = True
        if timing:
            t_ok = (abs(float(timing.get("period", -1)) - 120.0) < 1e-9
                    and abs(float(timing.get("duration", -1)) - 28.0) < 1e-9
                    and abs(float(timing.get("startAt", -1)) - 8.0) < 1e-9)
        prog_b = (rec.get("stateTrigger_B") or {}).get("program")
        prog_n = (rec.get("stateTrigger_num1") or {}).get("program")
        if prog_b == st0.get("program") and prog_n == st0.get("program"):
            warns.append("night_show trigger('B')/trigger(1) left state.program=%s unchanged" % st0.get("program"))
        ok = (rec.get("runOk") is True and not miss_s and stt.get("active") is True
              and "triggerError_B" not in rec and "triggerError_num1" not in rec
              and not sdiff and fw_ok and cue_ok and t_ok
              and rec.get("triggerError_B") is None and not rec.get("triggerError_B"))
        dparts = ["state0=%s" % json.dumps(st0, sort_keys=True)[:170],
                  "fireworks: update=%s setShow=%s launch=%s burst=%s programs=%s" % (
                      fw_upd, fw_set, rec.get("fwLaunchCalls"), rec.get("fwBurstCalls"), rec.get("fwPrograms")),
                  "cues=%s burstProgs=%s" % (cues, rec.get("cueBurstPrograms")),
                  "timing.period=%s duration=%s startAt=%s" % (
                      timing.get("period"), timing.get("duration"), timing.get("startAt"))]
        if miss_s:
            dparts.append("state missing: " + ",".join(miss_s))
        if sdiff:
            dparts.append("default state0 differs from R10 on: " + ",".join(sdiff))
        if stt.get("active") is not True:
            dparts.append("trigger() did not set active=true")
        if not fw_ok:
            dparts.append("opts.fireworks not driven (update/setShow) %s" % str(rec.get("fwError") or "")[:120])
        if not cue_ok:
            dparts.append("no burst/firework audio cue")
        if not t_ok:
            dparts.append("timing must be period=120 duration=28 startAt=8")
        if rec.get("runError"):
            dparts.append("error: " + str(rec["runError"])[:120])
        if rec.get("fwError"):
            dparts.append("fw error: " + str(rec["fwError"])[:160])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:460])
    elif fn == "sky.js":
        uk = set(rec.get("uniformKeys", []))
        base_u = set((base_snap.get("sky") or {}).get("uniformKeys", []))
        miss_u = sorted(base_u - uk)
        s, f, g = rec.get("uShow"), rec.get("uFlash"), rec.get("uGlowW")
        def_ok = (isinstance(g, (int, float)) and 0.2 <= g <= 2.0
                  and isinstance(s, (int, float)) and abs(s) <= 1e-9
                  and isinstance(f, (int, float)) and abs(f) <= 1e-9)
        ok = not miss_u and def_ok and rec.get("hasSetSun") and rec.get("hasEnvScene")
        dparts = ["uniforms=%d uGlowW=%s uShow=%s uFlash=%s new=%s" % (
            len(uk), g, s, f, sorted(uk - base_u))]
        if miss_u:
            dparts.append("missing R10 uniforms: " + ",".join(miss_u))
        if not def_ok:
            dparts.append("defaults must be uGlowW in [0.2,2], uShow=0, uFlash=0")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "post.js":
        cur = rec.get("curves") or {}
        expect = {"cyberAnamorphicStrength": (0.15, 0.85), "cyberAnaThreshold": (0.75, 1.25),
                  "cyberStarburstAmount": (0.15, 0.75), "cyberChromaticAmount": (0.0002, 0.0021)}
        ok = True; dparts = []
        for k, (lo, hi) in expect.items():
            v = cur.get(k)
            if not isinstance(v, (int, float)):
                ok = False; dparts.append("%s=%s" % (k, v))
            else:
                good = lo <= v <= hi
                ok = ok and good
                dparts.append("%s=%.5f%s" % (k, v, "" if good else " OUT[%s,%s]" % (lo, hi)))
        for k, v in cur.items():
            if not isinstance(v, (int, float)):
                ok = False; dparts.append("%s non-finite" % k)
        if rec.get("starStep") is not None and not isinstance(rec.get("starStep"), (int, float)):
            ok = False; dparts.append("STARBURST_STEP non-numeric")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "neon_life.js":
        tune = rec.get("tune") or {}
        t_ok, parts, newk = _tune_check(tune, TUNE_DEFAULTS_NEON, min_new=0, new_band=(0.0, 6.0))
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        ok = (t_ok and rec.get("hasSetShow") is True and "setShowError" not in rec
              and draws <= 4 and tris <= 3000 and _finite_nums(c))
        dparts = ["tune=%s newKeys=%s counts=%s" % (json.dumps(tune, sort_keys=True), newk,
                  json.dumps(c, sort_keys=True)[:150])] + parts
        if rec.get("hasSetShow") is not True:
            dparts.append("setShow missing")
        if rec.get("setShowError"):
            dparts.append("setShow error: " + str(rec["setShowError"])[:100])
        if draws > 4:
            dparts.append("draws %s > 4" % draws)
        if tris > 3000:
            dparts.append("tris %s > 3000" % tris)
        if rec.get("countsStd"):
            cs = rec["countsStd"]
            dparts.append("std=%d/%d" % (_cnt_pair(cs)[0], _cnt_pair(cs)[1]))
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:420])
    elif fn == "sky_holo.js":
        tune = rec.get("tune") or {}
        t_ok, parts, newk = _tune_check(tune, TUNE_DEFAULTS_HOLO, min_new=0, new_band=(0.0, 6.0))
        c = rec.get("counts") or {}
        draws, tris = _cnt_pair(c)
        holo_ok = isinstance(c.get("holograms"), (int, float)) and c.get("holograms") >= 6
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
        ok = (t_ok and rec.get("hasSetShow") is True and "setShowError" not in rec
              and 4 <= draws <= 6 and tris <= 3000 and _finite_nums(c) and holo_ok and not pose_miss)
        dparts = ["tune=%s newKeys=%s counts=%s" % (json.dumps(tune, sort_keys=True), newk,
                  json.dumps(c, sort_keys=True)[:150]),
                  "poses=%d (R10 anchors %s)" % (len(poses), "unchanged" if not pose_miss else "CHANGED")] + parts
        if rec.get("hasSetShow") is not True:
            dparts.append("setShow missing")
        if rec.get("setShowError"):
            dparts.append("setShow error: " + str(rec["setShowError"])[:100])
        if not (4 <= draws <= 6):
            dparts.append("draws %s not in 4-6" % draws)
        if tris > 3000:
            dparts.append("tris %s > 3000" % tris)
        if not holo_ok:
            dparts.append("counts.holograms < 6")
        if pose_miss:
            dparts.append("R10 anchors moved: " + "; ".join(pose_miss[:4]))
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:460])
    elif fn == "megacity.js":
        bm = base_snap.get("megacity", {})
        lh_ok = rec.get("layoutHash") == TARGETS["layout_hash"] and rec.get("layoutHash") == bm.get("layoutHash")
        exports_ok = rec.get("hasComputeCrownMounts") is True and bool(rec.get("crownExports"))
        assets_ok = rec.get("hasCrownAsset") is True and rec.get("hasShowArraysAsset") is True
        base_by = bm.get("showMountByNode") or {"beam_pod": 18, "ring_emitter": 1, "holo_lens": 2, "laser_mast": 6}
        sm_base_ok = ((rec.get("showMountCount") or 0) >= 27 and rec.get("showMountByNodeBase") == base_by)
        cm = rec.get("crownByNode") or {}
        cn_ok = (rec.get("crownMountCount") == 14 and cm == {"sky_fan": 6, "cloud_lens": 2, "holo_ribbon": 6})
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
        budget_static = bool(re.search(
            r"nightBudget|glowBudget|emissiveBudget|nightGlow|glowTune|setNightGlow|"
            r"emissiveIntensity|nightScale|glowScale", text))
        extra = [k for k in (rec.get("megacityExtraExports") or [])
                 if re.search(r"budget|glow|night|emissive|tune", k, re.I)]
        ok = lh_ok and exports_ok and assets_ok and sm_base_ok and cn_ok and place_ok and budget_static
        dparts = ["layoutHash=%s" % ("f886802a ok" if lh_ok else str(rec.get("layoutHash"))[:16]),
                  "assets crown=%s show=%s" % (rec.get("hasCrownAsset"), rec.get("hasShowArraysAsset")),
                  "showMounts=%s byBase=%s" % (rec.get("showMountCount"),
                                               json.dumps(rec.get("showMountByNodeBase"), sort_keys=True)),
                  "crownMounts=%s byNode=%s" % (rec.get("crownMountCount"), json.dumps(cm, sort_keys=True)),
                  "budgetStatic=%s extraExports=%s" % (budget_static, extra)]
        if not lh_ok:
            dparts.append("layoutHash must stay f886802a...")
        if not exports_ok:
            dparts.append("missing computeCrownMounts / SKY_CROWN_* export")
        if not assets_ok:
            dparts.append("MEGACITY_ASSETS must include mega_sky_crown + mega_show_arrays")
        if not sm_base_ok:
            dparts.append("computeShowMounts must keep the 27 R10 mounts (byNode=%s)" % json.dumps(base_by, sort_keys=True))
        if not cn_ok:
            dparts.append("computeCrownMounts must return 14: sky_fan 6, cloud_lens 2, holo_ribbon 6")
        if not place_ok:
            dparts.append("placement: " + "; ".join(yfail[:5]))
        if not budget_static:
            dparts.append("no night-glow budget lever found (windows/ads/neon group multipliers + tune)")
        if rec.get("crownMountError"):
            dparts.append("crown error: " + str(rec["crownMountError"])[:120])
        if rec.get("hasComputeFestivalMounts"):
            dparts.append("festivalMounts=%s" % rec.get("festivalMountCount"))
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:460])
    elif fn == "fireworks.js":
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
        ok = (not miss and rec.get("groupIsObject3D") is True and rec.get("runOk") is True
              and "error_synth" not in rec and "error_empty" not in rec
              and 1 <= draws <= TARGETS["fireworks_draws_max"] and 1 <= tris <= TARGETS["fireworks_tris_max"]
              and day_hidden and rec.get("tune") is not None and rec.get("hasMap") is not True
              and _finite_nums(c))
        dparts = ["returnKeys=%d missing=%s" % (len(rk), miss), "draws=%s tris=%s" % (draws, tris),
                  "nightVis=%s dayVis=%s afterDay=%s" % (rec.get("groupVisibleNight"),
                  rec.get("groupVisibleDay"), json.dumps(after, sort_keys=True)[:80]),
                  "emptyOpts=%s tune=%s" % ("ok" if "error_empty" not in rec else rec.get("error_empty"),
                  json.dumps(rec.get("tune"), sort_keys=True)[:100])]
        if miss:
            dparts.append("missing keys: " + ",".join(miss))
        if rec.get("error_synth"):
            dparts.append("ctor error: " + str(rec["error_synth"])[:140])
        if rec.get("error_empty"):
            dparts.append("empty-opts error: " + str(rec["error_empty"])[:140])
        if rec.get("runError"):
            dparts.append("update error: " + str(rec["runError"])[:140])
        if not (1 <= draws <= TARGETS["fireworks_draws_max"]):
            dparts.append("draws %s not 1-%d" % (draws, TARGETS["fireworks_draws_max"]))
        if not (1 <= tris <= TARGETS["fireworks_tris_max"]):
            dparts.append("tris %s not 1-%d" % (tris, TARGETS["fireworks_tris_max"]))
        if not day_hidden:
            dparts.append("not hidden by day")
        if rec.get("hasMap") is True:
            dparts.append("texture map present (WP: 0 textures)")
        if rec.get("tune") is None:
            dparts.append("tune missing")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(dparts)[:460])
    return checks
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


# ───────────────────────────── R11 budget + megacity probe + member flow ─────────────────────────────
def fx_budget(recs, quality, kit_tris=0, kit_draws=0, kit_in_mega=False):
    """Estimated non-megacity FX draws / tris for `quality` from delivered runtime counts
    (R11: includes fireworks + festival kit unless the kit is already inside megacity stats).
    Returns (draws, tris, parts)."""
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
    r = recs.get("fireworks.js") or {}
    c = r.get("counts") or {}
    d, t = _cnt_pair(c)
    if d == 0 and t == 0:
        d, t = FIREWORKS_FALLBACK
    draws += d; tris += t; parts.append("fireworks %d/%d" % (d, t))
    if not kit_in_mega:
        kd, kt = (kit_draws, kit_tris) if (kit_tris or kit_draws) else KIT_FALLBACK
        draws += kd; tris += kt; parts.append("festival_kit %d/%d" % (kd, kt))
    else:
        parts.append("festival_kit in-megacity")
    return draws, tris, parts


def _mega_budget_evidence(mg_path, hi):
    """Night-glow budget evidence from the megacity probe result + source text."""
    out = {"tune": None, "extra": [], "static": False, "ok": False}
    try:
        text = strip_js_comments(open(mg_path, encoding="utf-8", errors="replace").read())
    except Exception:  # noqa: BLE001
        text = ""
    out["static"] = bool(re.search(
        r"nightBudget|glowBudget|emissiveBudget|nightGlow|glowTune|setNightGlow|"
        r"emissiveIntensity|nightScale|glowScale", text))
    tune = hi.get("tune")
    out["extra"] = hi.get("mgExtraKeys") or []
    if isinstance(tune, dict) and tune:
        out["tune"] = tune
    # ok if runtime exposes a tune/budget surface or a setter export + static lever
    rt = False
    if isinstance(tune, dict) and tune:
        rt = True
    if any(re.search(r"budget|glow|night|emissive|tune", k, re.I) for k in out["extra"]):
        rt = True
    if any(re.search(r"set.*(budget|glow|night|emissive)|nightglow|budget", f, re.I)
           for f in (hi.get("mgFnNames") or [])):
        rt = True
    out["ok"] = out["static"] and rt
    return out


def megacity_probe_checks(mg_path, crown_glb, kit_glb, node, repo, recs_fx, warns):
    out = {}
    base_by = {"beam_pod": 18, "ring_emitter": 1, "holo_lens": 2, "laser_mast": 6}
    assets_dir = os.path.join(repo, "public", "assets")
    hi = run_megacity_probe(mg_path, assets_dir, crown_glb, kit_glb, "hi", node, repo)
    std = run_megacity_probe(mg_path, assets_dir, crown_glb, kit_glb, "std", node, repo)
    t = TARGETS
    if not hi.get("ok"):
        out["probe_hi"] = dict(pass_=False, detail="megacity hi probe failed: " + str(hi.get("error", ""))[:200])
        out["probe_std"] = dict(pass_=False, detail="std probe failed: " + str(std.get("error", ""))[:200])
        out["probe_stats"] = dict(pass_=False, detail="hi probe unavailable")
        out["probe_budget"] = dict(pass_=False, detail="hi probe unavailable")
        return out
    # festival kit: measured tris/draws (from the kit GLB if available), and whether megacity
    # already includes it (byAssetKit.placed > 0).
    kit_tris = 0; kit_draws = 0
    if kit_glb and os.path.isfile(kit_glb):
        try:
            kg = glb_stats(read_glb(kit_glb))
            kit_tris = kg["tris"]; kit_draws = kg["prims"]
        except Exception:  # noqa: BLE001
            pass
    bak = hi.get("byAssetKit") or None
    kit_in_mega = bool(bak and (bak.get("placed") or bak.get("ok") is True))
    if kit_in_mega:
        kit_draws = 0; kit_tris = 0
    fxh_d, fxh_t, fh_parts = fx_budget(recs_fx, "hi", kit_tris, kit_draws, kit_in_mega)
    fxs_d, fxs_t, fs_parts = fx_budget(recs_fx, "std", kit_tris, kit_draws, kit_in_mega)
    hd, ht = hi.get("draws") or 0, hi.get("tris") or 0
    hi_total = ht + fxh_t
    ok_hi = (hd <= t["hi_mega_draws_max"] and ht <= t["hi_mega_tris_max"]
             and hi_total <= t["hi_total_tris_max"])
    stretch_d = hd <= t["hi_mega_draws_stretch"]
    stretch_t = ht <= t["hi_mega_tris_stretch"]
    out["probe_hi"] = dict(
        pass_=ok_hi,
        detail="hi megacity %d draws (<=%d; stretch<=%d %s) / %d tris (<=%d; stretch<=%d %s) + FX %d/%d -> total %d tris (<=%d); FX=[%s]; kit in megacity=%s" % (
            hd, t["hi_mega_draws_max"], t["hi_mega_draws_stretch"], "met" if stretch_d else "not",
            ht, t["hi_mega_tris_max"], t["hi_mega_tris_stretch"], "met" if stretch_t else "not",
            fxh_d, fxh_t, hi_total, t["hi_total_tris_max"], "; ".join(fh_parts), kit_in_mega)[:460])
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
                t["std_total_tris_max"], "; ".join(fs_parts))[:460])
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
        detail=("instances=%s anchors=%s showMounts=%s/41 crown=%s/41 stats.crown=%s materialGroups=%s byAssetKit=%s" % (
            inst, hi.get("anchors"), hi.get("showMounts"), hi.get("showMountCrownCount"),
            json.dumps(crown), json.dumps(mg), json.dumps(bak))) if ok else "; ".join(parts)[:500])
    pe = _mega_budget_evidence(mg_path, hi)
    out["probe_budget"] = dict(
        pass_=pe["ok"],
        detail="night-glow budget: static=%s tune=%s extra=%s%s" % (
            pe["static"], json.dumps(pe["tune"])[:150] if pe["tune"] else None,
            pe["extra"], "" if pe["ok"] else " (needs tune keys or budget setter + static lever)"))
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
    # show_beams (R10, unchanged) is probed from the repo src so the FX budget always has counts.
    sb_p = os.path.join(repo, "src", "fx", "show_beams.js")
    if node and os.path.isfile(sb_p) and not (recs.get("show_beams.js") or {}).get("ok"):
        sbrecs = run_probe([sb_p], node, repo)
        if sbrecs.get("show_beams.js"):
            recs["show_beams.js"] = sbrecs["show_beams.js"]
    crown_glb = locate_member_glb(swarm, "mega_sky_crown", "m12")
    if not crown_glb:
        p = os.path.join(repo, "public", "assets", "mega_sky_crown.glb")
        crown_glb = p if os.path.isfile(p) else None
    kit_glb = locate_member_glb(swarm, GLB_NAME, GLB_MEMBER)
    pkit = os.path.join(repo, "public", "assets", GLB_NAME + ".glb")
    if not kit_glb and os.path.isfile(pkit):
        kit_glb = pkit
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
            ep = run_env_probe(p, found.get("m7"), node, repo) if node else {}
            r["checks"]["env24"] = env24_check(ep, base_snap)
            if ep.get("ok"):
                r["info"]["env24_ok"] = True
        if mem == "m2":
            if node and not NO_PROBE[0]:
                mc = megacity_probe_checks(p, crown_glb, kit_glb, node, repo, recs, warns)
                r["checks"].update(mc)
            else:
                chk("probe_hi", True, "WARN megacity probe skipped (--no-probe)")
        if rec and rec.get("ok"):
            r["info"]["runtime"] = {k: rec.get(k) for k in PROBE_KEEP if rec.get(k) is not None}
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



# ───────────────────────────── artefact gates (m13 / m14 / m16, R11) ─────────────────────────────
def _find_first(paths):
    for p in paths:
        if p and os.path.isfile(p):
            return p
    return None


def verify_artifacts(swarm, repo, node, base_snap):
    gates = []

    def gate(name, ok, detail):
        gates.append(dict(check=name, pass_=bool(ok), detail=detail))

    # ── m13 R11 baseline (14 shots + stats + manifest + shot11 tool) ──────────────────────
    m13 = os.path.join(swarm, "m13")
    shot11 = _find_first([os.path.join(m13, "scripts", "shot11.mjs"),
                          os.path.join(m13, "out", "shot11.mjs")]
                         + sorted(glob.glob(os.path.join(m13, "**", "shot11.mjs"), recursive=True)))
    stats11 = _find_first([os.path.join(m13, "scripts", "stats11.py"),
                           os.path.join(m13, "out", "stats11.py")]
                          + sorted(glob.glob(os.path.join(m13, "**", "stats11.py"), recursive=True)))
    tool_md = _find_first([os.path.join(m13, "SHOT-TOOL11.md"),
                           os.path.join(m13, "out", "SHOT-TOOL11.md"),
                           os.path.join(m13, "scripts", "SHOT-TOOL11.md")])
    det = []
    ok = True
    if shot11 and node:
        rc, so, se = run([node, "--check", shot11])
        tx = open(shot11, encoding="utf-8", errors="replace").read()
        has_fw = "fireworks" in tx
        has_prog = bool(re.search(r"show-program|showProgram", tx))
        ok = rc == 0 and has_fw and has_prog
        det.append("shot11.mjs node --check %s; fireworks=%s show-program=%s" % (
            "ok" if rc == 0 else "FAIL", has_fw, has_prog))
    else:
        ok = False
        det.append("shot11.mjs missing")
    if stats11:
        rc, so, se = run([sys.executable, "-c",
                          "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf8').read())", stats11])
        ok = ok and rc == 0
        det.append("stats11.py syntax %s" % ("ok" if rc == 0 else "FAIL"))
    else:
        ok = False
        det.append("stats11.py missing")
    md_ok = tool_md is not None and os.path.getsize(tool_md) >= 200
    ok = ok and md_ok
    det.append("SHOT-TOOL11.md %s" % (("%d B" % os.path.getsize(tool_md)) if tool_md else "missing"))
    gate("m13 shot11 tool (shot11.mjs+stats11.py+SHOT-TOOL11.md)", ok, "; ".join(det))

    pdir = os.path.join(m13, "previews")
    missing = []; badpng = []; badjson = []
    present = []
    for s in M13_SHOTS:
        png = os.path.join(pdir, "base11_%s.png" % s)
        js = os.path.join(pdir, "base11_%s.json" % s)
        if os.path.isfile(png):
            present.append(s)
            sz = png_size(png)
            if sz != (1280, 720):
                badpng.append("%s:%s" % (s, sz))
        else:
            missing.append("base11_%s.png" % s)
        if os.path.isfile(js):
            try:
                json.load(open(js, encoding="utf8"))
            except Exception:  # noqa: BLE001
                badjson.append(s)
        else:
            missing.append("base11_%s.json" % s)
    core_miss = [s for s in M13_CORE if s not in present]
    opt_ok = any(s in present for s in M13_OPT)
    n_png = len(present)
    ok13 = (not core_miss) and opt_ok and n_png >= TARGETS["m13_shots"] and not badpng and not badjson
    gate("m13 baseline previews (>=14 base11 png+json 1280x720)",
         ok13,
         "present=%d (%s)%s" % (n_png, ",".join(present),
                                "" if ok13 else "; core_miss=%s opt=%s badpng=%s badjson=%s missing=%s" % (
                                    core_miss[:4], opt_ok, badpng[:4], badjson[:4], missing[:6])))

    stats_p = os.path.join(m13, "audits", "base11_stats.json")
    man_p = os.path.join(m13, "audits", "base11_manifest.json")
    ok_s = os.path.isfile(stats_p) and os.path.isfile(man_p)
    det = []
    strow = None
    if ok_s:
        try:
            sj = json.load(open(stats_p, encoding="utf8"))
            strow = sj
            mj = json.load(open(man_p, encoding="utf8"))
            blob = json.dumps(sj)
            need_views = ["start", "hub", "site_n", "site_s", "site_e", "site_w", "storm", "dusk", "day"]
            miss_v = [v for v in need_views if v not in blob]
            man_blob = json.dumps(mj)
            if "shot11" not in man_blob and "shot" not in man_blob.lower():
                ok_s = False; det.append("manifest lacks shot11 command evidence")
            if miss_v:
                ok_s = False; det.append("stats missing views %s" % miss_v)
            if ok_s:
                det.append("base11_stats.json + base11_manifest.json ok (%d B stats)" % os.path.getsize(stats_p))
        except Exception as e:  # noqa: BLE001
            ok_s = False; det.append("json error: %s" % e)
    else:
        det.append("audits/base11_stats.json or base11_manifest.json missing")
    gate("m13 base11 stats+manifest", ok_s, "; ".join(det))

    # ── m14 tuning doc + selftest ─────────────────────────────────────────────────────────
    tun = _find_first([os.path.join(swarm, "m14", "out", "TUNING-R11.md"),
                       os.path.join(swarm, "m14", "TUNING-R11.md")])
    m14_st = _find_first([os.path.join(swarm, "m14", "out", "selftest.mjs"),
                          os.path.join(swarm, "m14", "selftest.mjs")]
                         + sorted(glob.glob(os.path.join(swarm, "m14", "**", "selftest*.mjs"), recursive=True)))
    if tun:
        tx = open(tun, encoding="utf8", errors="replace").read()
        ok = (len(tx) >= 800 and ("推荐" in tx or "TUNING" in tx) and ("R11" in tx or "曝光" in tx)
              and ("敏感" in tx or "sensitivity" in tx.lower() or "Sensitivity" in tx))
        st_ok = bool(m14_st)
        if m14_st and node:
            rc, so, se = run([node, "--check", m14_st])
            st_ok = rc == 0
        gate("m14 TUNING-R11.md + selftest.mjs", ok and st_ok,
             "%d bytes, %d lines, 推荐=%s R11=%s 敏感度=%s; selftest.mjs=%s" % (
                 len(tx), tx.count("\n") + 1, "推荐" in tx, "R11" in tx,
                 ("敏感" in tx or "sensitivity" in tx.lower()), "ok" if st_ok else "missing/FAIL"))
    else:
        gate("m14 TUNING-R11.md + selftest.mjs", False, "m14/out/TUNING-R11.md missing")

    # ── m16 static_scan + qa11 ────────────────────────────────────────────────────────────
    m16 = os.path.join(swarm, "m16")
    sscan = os.path.join(m16, "scripts", "static_scan.mjs")
    qa11 = _find_first([os.path.join(m16, "scripts", "qa11.mjs"),
                        os.path.join(m16, "out", "qa11.mjs")]
                       + sorted(glob.glob(os.path.join(m16, "**", "qa11.mjs"), recursive=True)))
    ok_sc = os.path.isfile(sscan) and qa11 is not None
    det = []
    if ok_sc and node:
        rc1, _, se1 = run([node, "--check", sscan])
        rc2, _, se2 = run([node, "--check", qa11])
        ok_sc = rc1 == 0 and rc2 == 0
        det = ["static_scan %s" % ("ok" if rc1 == 0 else "FAIL"), "qa11 %s" % ("ok" if rc2 == 0 else "FAIL")]
    elif not ok_sc:
        det = ["scripts missing"]
    gate("m16 scripts (static_scan + qa11)", ok_sc, "; ".join(det))

    sjson = _find_first([os.path.join(m16, "audits", "static_scan_r11.json")]
                        + sorted(glob.glob(os.path.join(m16, "audits", "*static_scan*r11*.json"))))
    if sjson:
        try:
            j = json.load(open(sjson, encoding="utf8"))
            v404 = _search_int(j, r"^(?:n?404|count404|total404|missing404|notFound|not_found|missing|missingCount|missingAssets|missingUrls|missingFiles)$")
            ok_flag = j.get("ok") if isinstance(j, dict) else None
            zeros = [v for v in v404 if v == 0]
            nonzero = [v for v in v404 if v != 0]
            ok404 = (not nonzero) and (bool(zeros) or ok_flag is True or len(v404) == 0 and ok_flag is not False)
            gate("m16 static_scan_r11 (404=0)", ok404,
                 "404-like counters=%s ok=%s -> %s" % (v404[:8], ok_flag, "0 missing" if ok404 else "404/missing found"))
        except Exception as e:  # noqa: BLE001
            gate("m16 static_scan_r11 (404=0)", False, "json error: %s" % e)
    else:
        gate("m16 static_scan_r11 (404=0)", False, "m16/audits/static_scan_r11.json missing")

    qjson = _find_first([os.path.join(m16, "audits", "qa_r11_base.json")]
                        + sorted(glob.glob(os.path.join(m16, "audits", "*qa*r11*.json"))))
    if qjson:
        try:
            j = json.load(open(qjson, encoding="utf8"))
            shots = [str(x.get("id")) for x in (j.get("shots") or []) if isinstance(x, dict)]
            if not shots and isinstance(j.get("shots"), dict):
                shots = [str(k) for k in j["shots"].keys()]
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
            det = "R10-tree baseline: shots=%d (%s), pass=%s fail=%s skip=%s warn=%s, pageErrors=%s consoleErrors=%s" % (
                len(shots), ",".join(shots[:8]), npass, nfail, counts.get("skip"), counts.get("warn"),
                len(pe) if isinstance(pe, list) else pe, len(ce) if isinstance(ce, list) else ce)
            if miss_shots:
                det += "; missing shots: " + ",".join(miss_shots)
            if not has_skel:
                det += "; assertion skeleton missing"
            gate("m16 qa_r11_base", okq, det[:300])
        except Exception as e:  # noqa: BLE001
            gate("m16 qa_r11_base", False, "json error: %s" % e)
    else:
        gate("m16 qa_r11_base", False, "m16/audits/qa_r11_base.json missing")

    rpng = sorted(glob.glob(os.path.join(m16, "previews", "*.png")))
    rqa = _find_first([os.path.join(m16, "QA-REPORT-R11.md"), os.path.join(m16, "out", "QA-REPORT-R11.md")])
    ok_rep = (len(rpng) >= 1 and all(png_size(p) is not None for p in rpng)
              and rqa is not None and os.path.getsize(rqa) >= 300)
    gate("m16 QA report+previews", ok_rep, "%d preview png, QA-REPORT-R11.md %s" % (
        len(rpng), ("%d B" % os.path.getsize(rqa)) if rqa else "missing"))
    return gates, strow


def verify_repo(src_dir, base_snap, node, repo, glb_path, crown_path, kit_path):
    rows = []

    def row(name, cmd, timeout=420):
        rc, so, se = run(cmd, cwd=repo, timeout=timeout)
        rows.append(dict(check=name, pass_=rc == 0, detail=last_line(so or se)[:240]))
        return rc

    row("audit_double_sided --check", [node, "tools/audit_double_sided.mjs", "--check"])
    row("check-js", [node, "tools/qa/check-js.mjs"])
    row("check-imports", [node, "tools/qa/check-imports.mjs"])
    row("fonts check", [sys.executable, "tools/build_fonts.py", "--check"])
    _kit_asset = os.path.join(repo, "public", "assets", GLB_NAME + ".glb")
    rows.append(dict(check="asset public/assets/%s.glb" % GLB_NAME,
                     pass_=os.path.isfile(_kit_asset),
                     detail=("present (%d B)" % os.path.getsize(_kit_asset)) if os.path.isfile(_kit_asset)
                     else "public/assets/%s.glb missing (copy m12/out/mega_festival_kit.glb)" % GLB_NAME))
    found = {}
    for mem in JS_ORDER:
        mod = JS_BY_MEMBER[mem]
        p = os.path.join(repo, mod["src"])
        if not os.path.isfile(p):
            hits = sorted(glob.glob(os.path.join(repo, "src", "**", mod["file"]), recursive=True))
            p = hits[0] if hits else None
        found[mem] = p
    probe_list = [p for p in found.values() if p]
    sb_p = os.path.join(repo, "src", "fx", "show_beams.js")
    if os.path.isfile(sb_p):
        probe_list.append(sb_p)
    recs = run_probe(probe_list, node, repo) if node else {}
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
            ep = run_env_probe(p, found.get("m7"), node, repo) if node else {}
            checks["env24"] = env24_check(ep, base_snap)
        if mem == "m2" and node and not NO_PROBE[0]:
            checks.update(megacity_probe_checks(p, crown_path, kit_path, node, repo, recs, warns))
        fails = [k for k, v in checks.items() if not v["pass_"]]
        ok = rc == 0 and not fails
        det = "%s: node --check %s; contract %d/%d%s%s" % (
            os.path.relpath(p, repo), "ok" if rc == 0 else "FAIL",
            len(checks) - len(fails), len(checks),
            ("; FAIL " + ", ".join(fails)) if fails else "",
            ("; WARN " + "; ".join(warns)) if warns else "")
        rows.append(dict(check="js %s (%s)" % (mem, mod["file"]), pass_=ok, detail=det[:300]))

    # wiring
    def readf(p):
        try:
            return open(p, encoding="utf-8", errors="replace").read()
        except Exception:  # noqa: BLE001
            return ""

    main_tx = readf(os.path.join(repo, "src", "main.js"))
    mg_tx = readf(found.get("m2") or os.path.join(repo, "src", "world", "megacity.js"))
    ns_tx = readf(found.get("m5") or os.path.join(repo, "src", "fx", "night_show.js"))
    na_tx = readf(found.get("m6") or os.path.join(repo, "src", "audio", "night_audio.js"))
    fw_tx = readf(found.get("m4") or os.path.join(repo, "src", "fx", "fireworks.js"))
    imp_ok = re.search(r"from\s+['\"][^'\"]*fireworks\.js['\"]", main_tx) is not None and "createFireworks" in main_tx
    rows.append(dict(check="wiring main import fireworks", pass_=imp_ok,
                     detail="main.js imports fireworks.js + createFireworks" if imp_ok
                     else "missing import/usage in src/main.js"))
    need = INTEGRATED_WIRING["main_tokens"]
    miss = [t for t in need if t not in main_tx]
    rows.append(dict(check="wiring main fireworks/nightShow/showBeams/wetGround", pass_=not miss,
                     detail="main.js wires " + ",".join(need) if not miss
                     else "main.js missing: " + ",".join(miss)))
    fw_upd_ok = re.search(r"fireworks\s*\??\.\s*update\s*\(", main_tx) is not None
    rows.append(dict(check="wiring main fireworks.update", pass_=fw_upd_ok,
                     detail="main.js calls fireworks.update(...) each frame" if fw_upd_ok
                     else "src/main.js does not call fireworks.update(...) (director delegates it)"))
    need = INTEGRATED_WIRING["megacity_tokens"]
    miss = [t for t in need if t not in mg_tx]
    rows.append(dict(check="wiring megacity crown", pass_=not miss,
                     detail="megacity.js references mega_sky_crown + 3 crown nodes + computeCrownMounts"
                     if not miss else "src/world/megacity.js missing: " + ",".join(miss)))
    need = INTEGRATED_WIRING["night_show_tokens"]
    miss = [t for t in need if t not in ns_tx]
    rows.append(dict(check="wiring night_show fireworks+showBeams+wetGround", pass_=not miss,
                     detail="night_show.js drives fireworks/showBeams/wetGround via setShow" if not miss
                     else "night_show.js missing: " + ",".join(miss)))
    burst_ok = ("burst" in na_tx) and bool(re.search(r"\bburst\b", ns_tx))
    rows.append(dict(check="wiring audio burst cue", pass_=burst_ok,
                     detail="night_audio.js + night_show.js carry the 'burst' cue" if burst_ok
                     else "burst cue missing in night_audio.js/night_show.js"))
    kit_tok = [t for t in KIT_WIRING_TOKENS if (t in mg_tx or t in main_tx)]
    rows.append(dict(check="wiring festival kit asset", pass_=bool(kit_tok),
                     detail="mega_festival_kit referenced in " + (
                         ("megacity.js" if any(t in mg_tx for t in kit_tok) else "") +
                         (" main.js" if any(t in main_tx for t in kit_tok) else "")) if kit_tok
                     else "mega_festival_kit not referenced in src/world/megacity.js or src/main.js"))
    fw_ok = bool(fw_tx) and "createFireworks" in fw_tx
    rows.append(dict(check="src fireworks module present", pass_=fw_ok,
                     detail="src/fx/fireworks.js present with createFireworks" if fw_ok
                     else "src/fx/fireworks.js missing or lacks createFireworks"))
    return rows


NO_PROBE = [False]


def main():
    ap = argparse.ArgumentParser(description="RED STARBASE Round 11 acceptance gate (m15)")
    ap.add_argument("--repo", default=REPO_DEFAULT)
    ap.add_argument("--swarm", default=None, help="swarm directory (default: parent of m15)")
    ap.add_argument("--src", default=None, help="integrated assets dir, e.g. public/assets -> integrated mode")
    ap.add_argument("--glb-dir", action="append", default=[], help="extra dirs searched for mega_festival_kit.glb")
    ap.add_argument("--no-js", action="store_true", help="member mode: skip JS gates")
    ap.add_argument("--no-probe", action="store_true", help="skip the real-GLB megacity assembly probe")
    ap.add_argument("--allow-missing-audit", action="store_true", help="missing visual_audit json -> warning")
    ap.add_argument("--allow-missing-preview", action="store_true", help="missing previews -> warning")
    ap.add_argument("--selftest-timeout", type=int, default=300)
    ap.add_argument("--json", default=None, help="write machine-readable report to this path")
    ap.add_argument("--snapshot", action="store_true", help="write out/baseline_r10_contract.json and exit")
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
    assets_dir = os.path.join(repo, "public", "assets")
    crown_default = os.path.join(assets_dir, "mega_sky_crown.glb")
    crown_default = crown_default if os.path.isfile(crown_default) else None
    if integrated:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(os.getcwd(), a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.join(repo, a.src)
        p = os.path.join(src_dir, GLB_NAME + ".glb")
        glb_path = p if os.path.isfile(p) else None
        kit_path = glb_path
        crown_path = crown_default or locate_member_glb(swarm, "mega_sky_crown", "m12")
        mode = "integrated src=%s" % os.path.relpath(src_dir, repo)
    else:
        glb_path = locate_member_glb(swarm, GLB_NAME)
        for d in a.glb_dir:
            for p in sorted(glob.glob(os.path.join(d, "**", GLB_NAME + ".glb"), recursive=True)):
                glb_path = glb_path or p
        kit_path = glb_path
        crown_path = crown_default or locate_member_glb(swarm, "mega_sky_crown", "m12")
        mode = "member out dirs (%s/m*/out)" % (os.path.relpath(swarm, repo) if swarm.startswith(repo) else swarm)

    glb = verify_glb(GLB_NAME, glb_path, repo, swarm,
                     allow_missing_audit=a.allow_missing_audit, integrated=integrated)
    js_rows = []
    gates = []
    recs = {}
    if integrated:
        gates = verify_repo(src_dir, base_snap, node, repo, glb_path, crown_path, kit_path)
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
        print("RED STARBASE Round 11 acceptance gate — mode: %s" % mode)
        if not snap_ok:
            print("NOTE: out/baseline_r10_contract.json missing -> computed from current repo src")
        hdr = "%-17s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s %s" % (
            "asset", "mem", "KB", "tris", "verts", "mats", "img", "budget", "palette", "nodes",
            "brief", "load", "shell", "audit", "anchors", "verdict")
        print(hdr); print("-" * len(hdr))
        i = glb["info"]; c = glb["checks"]
        if not glb["found"]:
            print("%-17s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s MISSING" % (
                GLB_NAME, GLB_MEMBER, "-", "-", "-", "-", "-", "FAIL", "FAIL", "FAIL", "FAIL",
                "FAIL", "FAIL", "FAIL", "FAIL"))
        else:
            print("%-17s %-3s %6.0f %6d %6d %4d %4d %-6s %-7s %-5s %-6s %-6s %-5s %-5s %-6s %s" % (
                GLB_NAME, GLB_MEMBER, i.get("kb", 0), i.get("tris", 0), i.get("verts", 0),
                i.get("mats", 0), i.get("images", 0), ck(glb, "budget"), ck(glb, "palette"),
                ck(glb, "nodes"), ck(glb, "brief"), ck(glb, "three_load_check"),
                ck(glb, "closed_shells"), ck(glb, "audit"), ck(glb, "anchors"),
                "PASS" if glb["pass_"] else "FAIL"))
            for e in glb["errors"]:
                print("  %-17s %s" % (GLB_NAME, e))
            for w in glb["warnings"]:
                print("  WARN %-17s %s" % (GLB_NAME, w))
            if i.get("matNames"):
                print("  %-17s nodes: %s | mats: %s" % (
                    "", ", ".join("%s:%d" % (k, v) for k, v in sorted(i.get("nodeTris", {}).items())),
                    ",".join(i["matNames"])))
        if js_rows:
            jh = "%-4s %-19s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %s" % (
                "mem", "file", "exists", "check", "selft", "export", "unif", "mark", "wall", "deps", "rt", "detail")
            print("\n" + jh); print("-" * len(jh))
            for r in js_rows:
                c = r["checks"]
                tail = ""
                for k in ("runtime_contract", "probe_hi", "probe_budget", "env24", "runtime_exports", "selftest"):
                    if k in c:
                        tail = c[k]["detail"]
                        break
                if not r["found"]:
                    tail = "not found in %s/out" % r["member"]
                print("%-4s %-19s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %s" % (
                    r["member"], r["file"], ck(r, "exists"), ck(r, "node_check"), ck(r, "selftest"),
                    ck(r, "exports"), ck(r, "uniforms"), ck(r, "contract"), ck(r, "no_wallclock"),
                    ck(r, "deps"), ck(r, "runtime_contract"), tail[:150]))
            fails_js = [r for r in js_rows if not r["pass_"] and r["found"]]
            if fails_js:
                print("\nJS FAIL DETAIL")
                for r in fails_js:
                    bad = ["%s: %s" % (k, v["detail"]) for k, v in r["checks"].items() if not v["pass_"]]
                    print("  %s/%s -> %s" % (r["member"], r["file"], " | ".join(bad)[:680]))
            warns_js = [(r["member"] + "/" + r["file"], w) for r in js_rows for w in r["warnings"]]
            if warns_js:
                print("\nJS WARNINGS (non-fatal)")
                for a_, w in warns_js:
                    print("  %-26s %s" % (a_, w[:200]))
        if gates:
            print("\nGATES")
            for g in gates:
                print("  %-52s %-4s %s" % (g["check"], pn(g["pass_"]), g["detail"][:190]))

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
            schema="rsb.round11_verify/v1", mode=mode, repo=repo, integrated=integrated,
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
