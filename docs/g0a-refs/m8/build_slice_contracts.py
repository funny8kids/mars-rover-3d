#!/usr/bin/env python3
"""RED STARBASE G0-a — slice interface contract builder (B6 / member m8).

Reads the accepted (read-only) reference data in the repo and emits the
machine-readable slice contract + conflict ledger + key numbers:

    slice-contracts.json     the UI / audio / narrative interface contract
    conflicts.json           field-level conflict ledger with file:line evidence
    key-numbers.json         every derived number used in REPORT.md
    interface-table.md       generated Markdown tables (appendix)

Run from anywhere:
    python3 .ultramath/smy1jjz8j/m8/build_slice_contracts.py

Deterministic: no timestamps, sorted keys, no randomness. Exit code 0 on success.
The repository is never modified.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

OUT_CONTRACT = HERE / "slice-contracts.json"
OUT_CONFLICTS = HERE / "conflicts.json"
OUT_KEYNUM = HERE / "key-numbers.json"
OUT_TABLE = HERE / "interface-table.md"
OUT_EXAMPLES = HERE / "conformance-examples.json"


# ───────────────────────────── basic helpers ─────────────────────────────
def rel(path: str) -> Path:
    return ROOT / path


def load_json(path: str):
    return json.loads(rel(path).read_text(encoding="utf-8"))


_LINE_CACHE: dict[str, list[str]] = {}


def lines_of(path: str) -> list[str]:
    if path not in _LINE_CACHE:
        _LINE_CACHE[path] = rel(path).read_text(encoding="utf-8").splitlines()
    return _LINE_CACHE[path]


def find_line(path: str, needle: str, occurrence: int = 0, start: int = 0) -> int:
    """0-based line index of the `occurrence`-th line containing `needle`."""
    hits = [i for i, ln in enumerate(lines_of(path)) if needle in ln and i >= start]
    if len(hits) <= occurrence:
        raise SystemExit(f"evidence needle not found ({len(hits)} hits, want #{occurrence}): {path} :: {needle!r}")
    return hits[occurrence]


def ev(path: str, needle: str, occurrence: int = 0, after: str | None = None) -> dict:
    """Resolve an evidence pointer to {path, line (1-based), text}."""
    start = 0
    if after is not None:
        start = find_line(path, after) + 1
    idx = find_line(path, needle, occurrence=occurrence, start=start)
    text = lines_of(path)[idx].rstrip()
    if len(text) > 320:
        text = text[:320]
    return {"path": path, "line": idx + 1, "text": text}


def r3(x: float) -> float:
    return round(float(x) + 0.0, 3)


def r2(x: float) -> float:
    return round(float(x) + 0.0, 2)


# ───────────────────────────── source loaders ─────────────────────────────
UI_TOKENS = load_json("docs/GDD-refs/m10/ui-tokens.json")
AUDIO_SPEC = load_json("docs/GDD-refs/m11/audio-spec.json")
NARR = load_json("docs/GDD-refs/m8/narrative-data.json")

DRAFT_PATH = "docs/GDD-refs/m1/draft-firstNightData.js"
DRAFT_LINES = lines_of(DRAFT_PATH)
DRAFT_TEXT = "\n".join(DRAFT_LINES)


def _draft_blocks() -> dict[str, str]:
    """Split draft-firstNightData.js into top-level `export const NAME = ...;` blocks."""
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"^export const (\w+) =", DRAFT_TEXT, re.M)]
    out = {}
    for i, (pos, name) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(DRAFT_TEXT)
        out[name] = DRAFT_TEXT[pos:end]
    return out


DRAFT_BLOCKS = _draft_blocks()


def parse_draft_speakers() -> dict[str, list[str]]:
    block = DRAFT_BLOCKS["SPEAKERS"]
    out = {}
    for m in re.finditer(r"^\s*(\w+):\s*\['([^']*)',\s*'([^']*)'\],", block, re.M):
        out[m.group(1)] = [m.group(2), m.group(3)]
    return out


def parse_draft_canon_scripts() -> list[dict]:
    block = DRAFT_BLOCKS["CANON_SCRIPTS"]
    out = []
    for m in re.finditer(r"\{\s*id:\s*'([^']+)',\s*when:\s*'([^']+)',\s*dur:\s*(\d+)\s*\}", block):
        out.append({"id": m.group(1), "when": m.group(2), "dur": int(m.group(3))})
    return out


def parse_draft_beats() -> list[dict]:
    block = DRAFT_BLOCKS["BEATS"]
    out = []
    for m in re.finditer(
        r"\{\s*id:\s*'([^']+)',\s*act:\s*(\d+),\s*at:\s*(\d+),\s*deadline:\s*(null|\d+),\s*exit:\s*'([^']+)'(?:,\s*auto:\s*(\d+))?\s*\}",
        block,
    ):
        out.append(
            {
                "id": m.group(1),
                "act": int(m.group(2)),
                "at": int(m.group(3)),
                "deadline": None if m.group(4) == "null" else int(m.group(4)),
                "exit": m.group(5),
                "auto": None if m.group(6) is None else int(m.group(6)),
            }
        )
    return out


def parse_draft_scalars() -> dict:
    def num(pat: str):
        m = re.search(pat, DRAFT_TEXT)
        if not m:
            raise SystemExit(f"draft scalar not found: {pat}")
        return m.group(1)

    m = re.search(r"start:\s*\{\s*P:\s*(\d+),\s*W:\s*(\d+),\s*O:\s*(\d+),\s*H:\s*(\d+)\s*\}", DRAFT_TEXT)
    bands = re.search(r"gaugeBands:\s*\{\s*ok:\s*([\d.]+),\s*warn:\s*([\d.]+),\s*crit:\s*([\d.]+)\s*\}", DRAFT_TEXT)
    return {
        "T_DRIVE": int(num(r"T_DRIVE:\s*(\d+)")),
        "autoPickAt": int(num(r"autoPickAt:\s*(\d+)")),
        "dayT": float(num(r"dayT:\s*([\d.]+)")),
        "trustStart": int(num(r"trustStart:\s*(\d+)")),
        "trustMax": int(num(r"trustMax:\s*(\d+)")),
        "pulseStartPercent": {"P": int(m.group(1)), "W": int(m.group(2)), "O": int(m.group(3)), "H": int(m.group(4))},
        "gaugeBands": {"ok": float(bands.group(1)), "warn": float(bands.group(2)), "crit": float(bands.group(3))},
        "stormHeading": -math.pi / 4,
        "stormLead": int(num(r"lead:\s*(\d+)")),
    }


DRAFT_SPEAKERS = parse_draft_speakers()
DRAFT_CANON = parse_draft_canon_scripts()
DRAFT_BEATS = parse_draft_beats()
DRAFT_SCALARS = parse_draft_scalars()


def parse_cause_table() -> list[dict]:
    """Parse GDD 03 §5.2 cause-key table into structured rows."""
    path = "docs/GDD/03-city-pulse.md"
    txt = rel(path).read_text(encoding="utf-8")
    block = txt.split("### 5.2")[1].split("### 5.3")[0]
    rows = []
    for line in block.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in line.strip("\n").strip("|").split("|")]
        keys = [k.strip().strip("`") for k in cells[0].split(" / ")]
        trig, zh, en = cells[1], cells[2], cells[3]
        for i, key in enumerate(keys):
            z = zh
            e = en
            if len(keys) == 3 and "/" in zh:
                z = re.sub(r"限电\s*\d\s*/\s*\d\s*/\s*\d\s*级", f"限电 {i + 1} 级", zh)
                e = f"Shed L{i + 1}" if en.startswith("Shed L") else en
            rows.append({"key": key, "trigger": trig, "zh": z, "en": e})
    return rows


CAUSE_KEYS = parse_cause_table()


def parse_zone_owner_rows() -> dict[str, str]:
    path = "docs/GDD/03-city-pulse.md"
    txt = rel(path).read_text(encoding="utf-8")
    block = txt.split("### 3.9")[1]
    out = {}
    for line in block.splitlines():
        m = re.match(r"\|\s*(hub|launch|habitat|industry|comms|science|motor)\s*\|(.*)\|\s*$", line)
        if m:
            out[m.group(1)] = line
    return out


ZONE_OWNER_ROWS = parse_zone_owner_rows()
ZONE_OWNERS = {
    "hub": ["trust"],
    "launch": ["heat", "oxygen"],
    "habitat": ["oxygen", "heat"],
    "industry": ["water"],
    "comms": ["trust"],
    "science": ["water"],
    "motor": [],
}


# repo ZONES (teleport:true districts + hub) parsed from src/config.js
def parse_repo_zones() -> list[str]:
    txt = rel("src/config.js").read_text(encoding="utf-8")
    block = txt.split("export const ZONES = {")[1].split("};")[0]
    keys = []
    for m in re.finditer(r"^\s{2}(\w+):\s*\{\s*name:'([^']+)',\s*pos:\[([-\d, ]+)\],\s*radius:(\d+)([^}]*)\}", block, re.M):
        if "teleport:true" in m.group(5):
            keys.append(m.group(1))
    return keys


REPO_TELEPORT_ZONES = parse_repo_zones()
M2_ZONES = ["hub", "launch", "habitat", "industry", "comms", "science", "motor"]

# m2 headline constants (regex out of the reference model; verifier re-checks)
CP_TEXT = rel("docs/GDD-refs/m2/citypulse_ref.py").read_text(encoding="utf-8")


def cp_num(name: str) -> float:
    m = re.search(rf"\b{name}\s*=\s*([\d.]+)", CP_TEXT)
    if not m:
        raise SystemExit(f"CP constant not found: {name}")
    return float(m.group(1))


CP = {
    "tick": cp_num("tick"),
    "sol": cp_num("sol"),
    "bankCap": cp_num("bankCap"),
    "trust0": cp_num("trust0"),
    "trustCalmCap": cp_num("trustCalmCap"),
    "bankChargeMax": cp_num("bankChargeMax"),
    "bankDischargeMax": cp_num("bankDischargeMax"),
}


# ───────────────────────────── audio reference import ─────────────────────────────
def load_audio_ref():
    path = rel("docs/GDD-refs/m11/audio_state_ref.py")
    spec = importlib.util.spec_from_file_location("rsb_audio_state_ref", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rsb_audio_state_ref"] = mod
    spec.loader.exec_module(mod)
    return mod


AREF = load_audio_ref()

# ───────────────────────────── storm timeline (GDD 16 / m1) ─────────────────────────────
SPAWN, BAND, LEAD_SPEED, TAIL_SPEED, PEAK_HOLD, AFTER_HOLD = 320, 46, 21, 27, 26, 55
WATCH_HOLD = 42  # HOLD.watch in src/world/storm.js
T_ARM = 375.0  # B5 design pace 6:15 (m1 REPORT §2.2, verify_slice.py T_ARM)
LEAD = 90
FRONT_LEN = (SPAWN * 0.5 + SPAWN) / LEAD_SPEED
TRAIL_AT_CLEARING = -SPAWN - 260 + 6 * PEAK_HOLD
CLEAR_LEN = (SPAWN - TRAIL_AT_CLEARING) / TAIL_SPEED
T_WATCH = T_ARM + (LEAD - WATCH_HOLD)
T_FRONT = T_ARM + LEAD
T_PEAK = T_FRONT + FRONT_LEN
T_CLEAR = T_PEAK + PEAK_HOLD
T_AFTER = T_CLEAR + CLEAR_LEN
T_CALM = T_AFTER + AFTER_HOLD
STORM_MS = {
    "watch": T_WATCH,
    "front": T_FRONT,
    "peak": T_PEAK,
    "clearing": T_CLEAR,
    "aftermath": T_AFTER,
    "calm": T_CALM,
}


def gdd16_phase(t: float) -> str:
    if t < T_WATCH:
        return "calm"
    if t < T_FRONT:
        return "watch"
    if t < T_PEAK:
        return "front"
    if t < T_CLEAR:
        return "peak"
    if t < T_AFTER:
        return "clearing"
    if t < T_CALM:
        return "aftermath"
    return "calm"


# Nominal slice trigger windows (seconds, design pace; GDD 16 table + m1 CANON_SCRIPTS.when)
TRIGGER_WINDOWS = {
    "PA-102": [0.0, 18.0],
    "WX-102": [60.0, 80.0],
    "INT-102a": [410.0, 430.0],
    "INT-102c": [541.0, 556.0],
    "SIX-102": [670.0, 745.0],
    "INT-102b": None,  # optional: wreck_optional, outside the 15-min main path
}


def gdd16_inputs(t: float) -> dict:
    """Input fixture for the m11 Director re-anchored to the GDD 16 slice timeline."""
    clamp = AREF.clamp
    ph = gdd16_phase(t)
    if ph == "calm":
        sf, w = 0.0, 0.05
    elif ph == "watch":
        k = clamp((t - T_WATCH) / (T_FRONT - T_WATCH))
        sf, w = 0.04 + 0.21 * k, 0.12 + 0.33 * k
    elif ph == "front":
        k = clamp((t - T_FRONT) / (T_PEAK - T_FRONT))
        sf, w = 0.25 + 0.30 * k, 0.45 + 0.30 * k
    elif ph == "peak":
        sf, w = 0.90, 0.95
    elif ph == "clearing":
        k = clamp((t - T_CLEAR) / (T_AFTER - T_CLEAR))
        sf, w = 0.90 - 0.35 * k, 0.95 - 0.35 * k
    else:
        k = clamp((t - T_AFTER) / (T_CALM - T_AFTER))
        sf, w = 0.55 - 0.55 * k, 0.60 - 0.60 * k
    vo_short = any(
        TRIGGER_WINDOWS[eid] and TRIGGER_WINDOWS[eid][0] <= t < TRIGGER_WINDOWS[eid][1]
        for eid in ("PA-102", "WX-102", "INT-102a", "INT-102c")
    )
    vo_long = TRIGGER_WINDOWS["SIX-102"][0] <= t < TRIGGER_WINDOWS["SIX-102"][1]
    return {
        "phase": ph,
        "stormF": sf,
        "wind01": w,
        "windGust": clamp(sf * 0.9),
        "nightF": 0.35,
        "gridBattery": 0.80,
        "syncedPads": 0.30,
        "tension": clamp((t - 60.0) / 220.0 * 0.95) * (0.30 + 0.70 * clamp(sf / 0.40)),
        "timeLeft": (625.0 - t) if 410.0 <= t < 625.0 else 9999.0,
        "timeLimit": 215.0 if 410.0 <= t < 625.0 else 100.0,
        "integrity": 100.0,
        "race": False,
        "flight": False,
        "menu": t < DRAFT_SCALARS["T_DRIVE"],
        "paused": 820.0 <= t < 900.0,  # B14 outro nominal report pause window
        "vo": 1.0 if vo_short else 0.0,
        "vo_long": 1.0 if vo_long else 0.0,
    }


def run_director(inputs_fn, step=1.0 / 60.0, duration=900.0, sample_times=()):
    d = AREF.Director()
    t = 0.0
    samples = {}
    sample_set = sorted(sample_times)
    si = 0
    while t < duration:
        if si < len(sample_set) and t >= sample_set[si]:
            samples[sample_set[si]] = d.state
            si += 1
        d.step(step, inputs_fn(t))
        t += step
    return d, samples


M11_TRACE_TIMES = [30.0, 150.0, 230.0, 300.0, 450.0, 600.0, 700.0, 870.0, 895.0]


def transitions_json(d) -> list[dict]:
    return [
        {"t": r2(x["t"]), "from": x["from"], "to": x["to"], "quantized": bool(x["quantized"]), "fadeS": x["fade"]}
        for x in d.transitions
    ]


def run_m11_fixture():
    d, _, _ = AREF.run_slice(step=1.0 / 60.0)
    samples = {}
    for tc in M11_TRACE_TIMES:
        dd = AREF.Director()
        tt = 0.0
        while tt < tc:
            dd.step(1.0 / 60.0, AREF.slice_inputs(tt))
            tt += 1.0 / 60.0
        samples[int(tc)] = dd.state
    return d, samples


M11_FIX_DIR, M11_FIX_SAMPLES = run_m11_fixture()
GDD16_DIR, GDD16_SAMPLES = run_director(gdd16_inputs, sample_times=M11_TRACE_TIMES)


# ───────────────────────────── subtitle pagination ─────────────────────────────
CJK_PUNCT = "，。：；？！、…—「」『』（）《》“”‘’·"


def is_cjk_width(ch: str) -> bool:
    o = ord(ch)
    return (0x4E00 <= o <= 0x9FFF) or (0x3400 <= o <= 0x4DBF) or ch in CJK_PUNCT


def width_zh(s: str) -> int:
    return sum(1 for c in s if is_cjk_width(c))


def split_zh_clauses(s: str) -> list[str]:
    """Split on sentence/clause punctuation, keeping the punctuation attached."""
    parts = re.split(r"(?<=[。！？；，、：…])", s)
    return [p for p in parts if p]


def wrap_zh_row(s: str, limit: int = 18) -> list[str]:
    """Greedy pack clauses into rows of width <= limit; hard-split overlong clauses."""
    toks = split_zh_clauses(s)
    rows, cur = [], ""
    for tok in toks:
        if width_zh(tok) > limit:
            if cur:
                rows.append(cur)
                cur = ""
            chunk = ""
            for ch in tok:
                if width_zh(chunk + ch) > limit:
                    rows.append(chunk)
                    chunk = ch
                else:
                    chunk += ch
            cur = chunk
            continue
        if width_zh(cur + tok) > limit and cur:
            rows.append(cur)
            cur = tok
        else:
            cur += tok
    if cur:
        rows.append(cur)
    return rows


def wrap_en_row(s: str, limit: int = 36) -> list[str]:
    words = s.split(" ")
    rows, cur = [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if len(trial) > limit and cur:
            rows.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        rows.append(cur)
    return rows


def paginate_episode(lines: list[str], dur: float, lang: str) -> dict:
    limit = 18 if lang == "zh" else 36
    rows: list[str] = []
    for ln in lines:
        rows.extend(wrap_zh_row(ln, limit) if lang == "zh" else wrap_en_row(ln, limit))
    screens = [rows[i : i + 2] for i in range(0, len(rows), 2)]
    screen_dur = dur / len(screens)
    return {
        "rows": rows,
        "rowCount": len(rows),
        "screens": screens,
        "screenCount": len(screens),
        "screenDurS": round(screen_dur, 3),
        "minScreenDurS": round(screen_dur, 3),
        "maxRowWidth": max(width_zh(r) if lang == "zh" else len(r) for r in rows),
    }


# ───────────────────────────── narrative merge ─────────────────────────────
CHARACTERS = {c["id"]: c for c in NARR["characters"]}
SLICE_SCRIPTS = NARR["slice"]["scripts"]
SLICE_EP_ORDER = NARR["slice"]["episodes"]
SLICE_SEGS = {s["id"]: s for s in AUDIO_SPEC["episodes_m8"]["slice_segments"]}
RADIO_CATALOG = {r["id"]: r for r in NARR["radio"]}

# Slot + channel assignment for the six slice episodes (see CF-26).
EP_SLOT = {
    "PA-102": "morning",
    "WX-102": "weather",
    "SIX-102": "evening",
    "INT-102a": "interrupt",
    "INT-102b": "interrupt",
    "INT-102c": "weather",
}
SLOT_PRIORITY = {
    "interrupt": 100,
    "choice": 95,
    "finale": 90,
    "ending": 85,
    "weather": 80,
    "epilogue": 75,
    "morning": 70,
    "evening": 60,
}
CH_TABLE = {
    "CH-01": {"zh": "基地广播", "en": "BASE PA", "voice": "回声（合成播音）"},
    "CH-02": {"zh": "长回波", "en": "LONG ECHO", "voice": "岑（协调员）+ 白（气象）"},
    "CH-03": {"zh": "六号频道", "en": "SIX", "voice": "六位写信人 + 六位留城人 + 老K/05/T–8"},
    "CH-04": {"zh": "巡线", "en": "OPEN CARRIER", "voice": "05 号 + 旧广播存档"},
}
CANON_TRIGGERS = {c["id"]: c["when"] for c in DRAFT_CANON}
CANON_DURS = {c["id"]: c["dur"] for c in DRAFT_CANON}


def build_episodes():
    eps = []
    for eid in SLICE_EP_ORDER:
        sc = SLICE_SCRIPTS[eid]
        seg = SLICE_SEGS[eid]
        who = sc["who"][0]
        ch = seg["channel"]
        slot = EP_SLOT[eid]
        prio = SLOT_PRIORITY[slot] + (5 if ch == "CH-03" else 0)
        char = CHARACTERS[who]
        voice = char.get("voice", "")
        dur = sc["dur"]
        trig = CANON_TRIGGERS[eid]
        win = TRIGGER_WINDOWS[eid]
        eps.append(
            {
                "id": eid,
                "channel": ch,
                "slot": slot,
                "slotDerived": eid.startswith("INT-102"),
                "priority": prio,
                "speakerId": who,
                "speakerZh": char["zh"],
                "speakerEn": char["en"],
                "voice": voice,
                "roleZh": char["role"][0],
                "roleEn": char["role"][1],
                "durS": dur,
                "duckClass": "long" if dur >= 25 else "short",
                "trigger": trig,
                "nominalWindowS": win,
                "audio": None,
                "linesZh": sc["zh"],
                "linesEn": sc["en"],
                "textZh": "\n".join(sc["zh"]),
                "textEn": "\n".join(sc["en"]),
                "cjkZh": sum(width_zh(x) for x in sc["zh"]),
                "subtitleZh": paginate_episode(sc["zh"], dur, "zh"),
                "subtitleEn": paginate_episode(sc["en"], dur, "en"),
            }
        )
    return eps


EPISODES = build_episodes()


# ───────────────────────────── m1 replacement table ─────────────────────────────
def build_replacements():
    rows = []
    canon_display = {
        "echo": {"zh": "回声", "en": "ECHO", "roleZh": "基地自动播音", "roleEn": "Base PA system", "voice": "合成（TTS / 滤波）"},
        "bai": {"zh": "白", "en": "Bai", "roleZh": "深空气象学家", "roleEn": "Storm forecaster", "voice": "V2（兼）"},
        "sun": {"zh": "隼", "en": "Sun", "roleZh": "救援机库调度", "roleEn": "SAR dispatcher", "voice": "V5（兼）"},
        "lin": {"zh": "林", "en": "Lin", "roleZh": "通信员", "roleEn": "Radio operator", "voice": "V5"},
        "xiaoman": {"zh": "小满", "en": "Xiaoman", "roleZh": "夜班调度 / 食堂", "roleEn": "Night-shift dispatcher", "voice": "V4（兼）"},
        "oldk": {"zh": "老K", "en": "Old K", "roleZh": "黎明号幸存机械师", "roleEn": "Dawn-7 survivor", "voice": "V1（兼）"},
    }
    for sid, m1_label in DRAFT_SPEAKERS.items():
        c = canon_display[sid]
        rows.append(
            {
                "id": sid,
                "m1Label": m1_label,
                "canonZh": c["zh"],
                "canonEn": c["en"],
                "canonRoleZh": c["roleZh"],
                "canonRoleEn": c["roleEn"],
                "canonVoice": c["voice"],
                "changed": [m1_label[0] != c["roleZh"] and m1_label[0] != f"{c['roleZh']} · {c['zh']}", m1_label[1] != c["en"]],
            }
        )
    rows.append(
        {
            "id": "(player)",
            "m1Label": ["夜班司机 RD‑06", "RD-06"],
            "canonZh": "06 号",
            "canonEn": "Unit 06 / Six",
            "canonRoleZh": "夜班司机（被当作乘员的六轮车）",
            "canonRoleEn": "night-shift driver (rover counted as crew)",
            "canonVoice": "—",
            "changed": [True, True],
            "note": "RD‑06 stays an internal codename only; dialogue uses 06 号 / Unit 06 / Six per m8 PA-102/SIX-102",
        }
    )
    return rows


M1_REPLACEMENTS = build_replacements()


# ───────────────────────────── contract: pulse ─────────────────────────────
def build_pulse():
    tok = UI_TOKENS["pulse"]
    gauges = tok["gauges"]
    return {
        "source": {
            "uiTokens": "docs/GDD-refs/m10/ui-tokens.json#pulse",
            "m10": "docs/GDD/10-ui-ux.md:355-376,843-880",
            "m2": "docs/GDD/03-city-pulse.md:417-460",
        },
        "gaugeOrder": [g["id"] for g in gauges],
        "gauges": gauges,
        "thresholds": dict(tok["thresholds"]),
        "stateOrder": ["ok", "warn", "crit", "dead"],
        "stateRule": "v >= 0.60 ? 'ok' : v >= 0.35 ? 'warn' : v >= 0.15 ? 'crit' : 'dead'",
        "stateGlyphs": dict(tok["state_glyphs"]),
        "boundaryVectors": {"ok": 0.6, "warn": 0.35, "crit": 0.15},
        "trend": {
            "windowS": 10,
            "deadband": tok["trend_deadband_10s"],
            "rule": "d = v(t) - v(t-10); d > 0.02 up; d < -0.02 down; else flat",
            "displayRate": "d/10 per second, 1 decimal",
            "etaMinRatePerS": 0.005,
            "etaCapS": 599,
        },
        "expand": {
            "holdS": tok["expand_hold_s"],
            "trigger": "any gauge in {warn,crit,dead} or any band crossing",
            "bodyClass": "pulse-alert",
            "holdKey": "Tab",
            "gamepadButton": 13,
            "clickable": True,
        },
        "refreshHz": tok["update_hz"],
        "boxesPx": {"collapsed": [156, 22], "expanded": [250, 150]},
        "boxesPctAt1280x800": {
            "collapsed": round(156 * 22 / 1024000 * 100, 3),
            "expanded": round(250 * 150 / 1024000 * 100, 3),
        },
        "powerSpecialCase": {
            "rule": "gauges.power.st = ['ok','warn','crit','dead'][shedLevel]",
            "shedLevelMap": {"0": "ok", "1": "warn", "2": "crit", "3": "dead"},
            "v": "bank / bankCap",
            "genericPulseStateUntouched": True,
        },
        "sliceAdapter": {
            "power": "grid.online / 6 (GRID_COUNT=6)",
            "heat": "clamp01(1 - stormField.amplitude)",
            "water": "0.75 constant, src:'stub'",
            "oxygen": "0.75 constant, src:'stub'",
            "trust": "0.75 constant, src:'stub'",
            "status": "P0 adapter; superseded by CityPulse.view() when CP-00 lands",
        },
        "pulseView": {
            "fields": [
                {"name": "worst", "type": "GaugeState", "required": True, "desc": "worst of 5 gauges by stateOrder"},
                {"name": "gauges", "type": "Record<GaugeId,GaugeView>", "required": True},
                {"name": "zones", "type": "Record<ZoneId,ZoneView>", "required": True},
                {"name": "sig", "type": "string", "required": True, "desc": "discrete state signature only (no numbers)"},
                {"name": "at", "type": "number", "unit": "s", "required": True, "desc": "elapsed of last band crossing"},
                {"name": "shedLevel", "type": "0|1|2|3", "required": False},
                {"name": "shedFrac", "type": "number", "unit": "0..1", "required": False},
                {"name": "duskSafe", "type": "number", "required": False, "const": 0.66},
                {"name": "duskForecast", "type": "number", "required": False},
                {"name": "order", "type": "number", "required": False},
                {"name": "v2g", "type": "boolean", "required": False},
                {"name": "sol", "type": "integer", "required": False},
            ],
            "gaugeViewFields": [
                {"name": "v", "type": "number", "unit": "0..1"},
                {"name": "d", "type": "number", "unit": "delta over 10 s (-1..1)"},
                {"name": "st", "type": "GaugeState"},
                {"name": "cause", "type": "string|null", "desc": "i18n key from causeKeys (or null)"},
                {"name": "src", "type": "'sim'|'stub'"},
            ],
            "zoneIds": REPO_TELEPORT_ZONES,
            "zoneCodes": ["DARK", "STABLE", "STRAINED", "CRITICAL", "FAILED"],
            "zoneStateMap": {"DARK": "dead", "STABLE": "ok", "STRAINED": "warn", "CRITICAL": "crit", "FAILED": "dead"},
            "zoneViewFields": ["st", "v", "code (optional additive)"],
            "zoneOwners": ZONE_OWNERS,
            "causeKeys": CAUSE_KEYS,
            "aliases": {"P": "power", "W": "water", "O": "oxygen", "H": "heat"},
            "m1BlockStates": {
                "ids": ["CRITICAL", "STRAINED", "STEADY", "THRIVING"],
                "note": "separate namespace from GaugeState/ZoneCode; expose as blockState only",
                "mapToWorst": {"CRITICAL": "crit", "STRAINED": "warn", "STEADY": "ok", "THRIVING": "ok"},
            },
        },
        "mechanismLines": {
            "note": "display bands (m10) and mechanism penalty lines (m2 §5.3) are intentionally different ('yellow light first, penalty later')",
            "water": "<25 -> -0.02/s; =0 -> -0.03/s + electrolysis off",
            "oxygen": "<15 -> -0.04/s; =0 -> stop",
            "heat": "<25 -> -0.03/s; =0 -> lose heat",
            "trust": ">=60 convergent / <40 drift; calm +0.005/s below calmCap 60",
            "power": "shedLevel >= 2 -> -0.015/s",
        },
        "devApi": {
            "getter": "__RSB.pulse() -> PulseView",
            "setter": "__RSB.pulse(patch) or __RSB.setPulse(patch) -> PulseView",
            "step": "__RSB.pulseStep(n=1) -> PulseView",
            "readonlyOnboarding": "__RSB.onboarding()",
            "guard": "import.meta.env?.MODE !== 'production' (main.js:2891)",
        },
        "cvd": UI_TOKENS["cvd"],
        "hudBudget": UI_TOKENS["hud_budget"],
    }


# ───────────────────────────── contract: forecast ─────────────────────────────
def build_forecast():
    fc = UI_TOKENS["forecast"]
    en = {
        "calm": "Clear",
        "calm_next": "Clear · next front {mmss}",
        "watch": "⚠ Front building {mmss}",
        "front": "⚠ Front arriving {mmss}",
        "peak": "◈ Storm overhead",
        "clearing": "◈ Clearing {mmss}",
        "aftermath": "Aftermath · film {n}%",
        "on": "◈ Storm overhead",
        "ribbon": "Wind {bearing}° · {speed} m/s · vis {vis} m",
    }
    return {
        "source": "src/world/storm.js:185-199 outlook(focus)",
        "outlookFields": [
            {"name": "phase", "type": "enum(calm|watch|front|peak|clearing|aftermath)"},
            {"name": "in", "type": "number", "unit": "s", "note": "Infinity allowed in calm (holdSky); never render Infinity as clock"},
            {"name": "on", "type": "boolean", "note": "local(x,z) > 0.03"},
            {"name": "bearing", "type": "number", "unit": "deg", "range": [0, 360]},
            {"name": "speed", "type": "number", "unit": "m/s"},
            {"name": "load", "type": "number"},
            {"name": "scheduled", "type": "boolean"},
            {"name": "etaUncertainty", "type": "number", "unit": "s", "optional": True, "note": "m6 forecast error; shown as ± when present"},
        ],
        "fieldAlias": {"eta": "in", "note": "m10 §7.2 typedef names the field eta but forecastView() spreads outlook(), which emits `in`; `in` is canonical"},
        "phases": fc["phases"],
        "phaseToAudioState": dict(AUDIO_SPEC["states"]["weather_mapping"]),
        "templatesZh": dict(fc["zh"]),
        "templatesEn": en,
        "ribbonPhases": list(fc["ribbon_phases"]),
        "ribbon": {
            "watch": {"speedPin": 9, "progress": "1 - in/42"},
            "front": {"speedPin": 23, "progress": "1 - clamp(in/(320/21), 0, 1)", "fullSpanS": round(320 / 21, 3), "critWhenInLe": 10},
        },
        "rules": {
            "onVetoPhases": ["watch", "front", "calm"],
            "onVetoLabelKey": "on",
            "onVetoNeverShowsZero": True,
            "countdownRounding": "floor",
            "calmNextRequiresFinite": True,
            "calmNextThresholdS": 70,
            "skyLabels": ["晴朗", "夜晚", "沙尘暴"],
            "costSuffix": " · 阵列积尘 {film}% when film > 3",
        },
        "severity": {"watch": "amber", "front": "hot", "peak": "hot", "clearing": "amber", "aftermath": "none", "calm": "none"},
    }


# ───────────────────────────── contract: audio ─────────────────────────────
def build_audio():
    st = AUDIO_SPEC["states"]
    lay = AUDIO_SPEC["layers"]
    transitions = []
    for t in st["transitions"]:
        row = {
            "id": t["id"],
            "from": t["from"],
            "to": t["to"],
            "trigger": t["trigger"],
            "quantized": bool(t["quantized"]),
            "fadeS": t["fade_s"],
        }
        if "max_latency_s" in t:
            row["maxLatencyS"] = t["max_latency_s"]
        if "fade_out_s" in t:
            row["fadeOutS"] = t["fade_out_s"]
        transitions.append(row)

    coef = {"storm": 0.34, "launch": 0.38, "boost": 0.09, "voShort": 0.55, "voLong": 0.65}
    gains = {
        "storm": round(1 - coef["storm"], 6),
        "launch": round(1 - coef["launch"], 6),
        "boost": round(1 - coef["boost"], 6),
        "voShort": round(1 - coef["voShort"], 6),
        "voLong": round(1 - coef["voLong"], 6),
        "floor": 0.25,
    }
    db = {k: round(20 * math.log10(v), 2) for k, v in gains.items()}

    return {
        "states": list(st["list"]),
        "priority": st["priority"],
        "priorityOrder": ["PAUSE", "FLIGHT", "RACE", "weather(WATCH|STORM|AFTERMATH|CRUISE)", "MENU"],
        "weatherMapping": dict(st["weather_mapping"]),
        "voIsNotAState": True,
        "transitions": transitions,
        "barSeconds": dict(st["bar_s"]),
        "barFormula": "bar = 240 / BPM",
        "bpmByState": {
            "MENU": 72,
            "act1": 96,
            "act2": 84,
            "act2_storm": 72,
            "act3": 78,
            "tminus": 108,
            "race": 120,
            "flight": 90,
        },
        "layers": {
            "keys": list(lay["keys"]),
            "tauS": dict(lay["tau_s"]),
            "drivers": dict(lay["drivers"]),
            "laws": dict(lay["laws"]),
            "smoothstepRef": lay["smoothstep_ref"],
            "premixConvention": lay["premix_convention"],
        },
        "ducking": {
            "rule": "duck = clamp(min(base, voice), 0.25, 1); base = 1 - .34*stormF - .38*launch - .09*boost; voice = 1 - .55*voShort - .65*voLong",
            "coefficients": coef,
            "gains": gains,
            "gainDb": db,
            "envelope": {"riseS": 0.08, "releaseS": 0.40, "interWordS": 0.3},
            "voClasses": {
                "short": {"maxDurS": 25, "gain": 0.45, "db": -6.94},
                "long": {"minDurS": 25, "gain": 0.35, "db": -9.12},
            },
        },
        "radioPolicy": {
            "queue": {"perChannel": 2, "global": 4, "interruptIf": "elapsed > 40% or queued > 8 s"},
            "subtitle": {
                "dom": "#radio-sub (6-week line); slice P0 falls back to #toast",
                "linesMax": 2,
                "maxCjkPerLine": 18,
                "maxTotalCjk": 40,
                "maxTotalLatin": 72,
                "queue": 2,
                "skip": "E / click after 2 s (slice); Tab is reserved for Pulse full-screen (m10)",
                "advance": "dur elapsed or skip",
            },
            "persistence": {"key": "rsb.radio.v1", "fields": ["heard", "sub", "subSize", "last"]},
            "noVoFallback": "_chime(78,0,.221,.13) + pink noise bed + radio('beep') + #toast text advanced by dur",
            "priorityFormula": "prio(ep) = PRIORITY[ep.slot] + (ep.ch === 'CH-03' ? 5 : 0)",
            "slotPriority": SLOT_PRIORITY,
        },
        "sliceModel": {
            "fixture": {
                "id": "m11 audio_state_ref run_slice (S-A1)",
                "durationS": 900,
                "phaseChangesS": [[110.0, "watch"], [170.0, "front"], [250.0, "peak"], [360.0, "clearing"], [430.0, "aftermath"], [520.0, "calm"]],
                "pauseS": [458.0, 462.0],
                "resultsS": [845.0, 900.0],
                "voShortS": [[40.0, 58.0], [110.0, 130.0], [240.0, 260.0], [480.0, 515.0]],
                "voLongS": [[262.0, 337.0]],
                "transitions": transitions_json(M11_FIX_DIR),
                "checkpointStates": {str(int(k)): v for k, v in M11_FIX_SAMPLES.items()},
                "checkpointTimesS": M11_TRACE_TIMES,
            },
            "gdd16Remap": {
                "id": "B6 derived: Director inputs re-anchored to GDD 16 slice timeline",
                "durationS": 900,
                "phaseChangesS": [[round(v, 3), k] for k, v in sorted(STORM_MS.items(), key=lambda kv: kv[1])],
                "tDriveS": DRAFT_SCALARS["T_DRIVE"],
                "voShortS": [[0.0, 18.0], [60.0, 80.0], [410.0, 430.0], [541.0, 556.0]],
                "voLongS": [[670.0, 745.0]],
                "optionalWindows": {"INT-102b": {"durS": 20, "windowS": None}},
                "mainPathTotalS": 148,
                "allSixTotalS": 168,
                "resultsS": [820.0, 900.0],
                "transitions": transitions_json(GDD16_DIR),
                "checkpointStates": {str(int(k)): v for k, v in GDD16_SAMPLES.items()},
                "checkpointTimesS": M11_TRACE_TIMES,
                "note": "Director reads stormField.phase (m11 §8.2); times are a nominal design-pace fixture and move with player pace",
            },
        },
    }


# ───────────────────────────── contract: narrative ─────────────────────────────
def build_narrative():
    fr = dict(NARR["formatRules"])
    trust = {
        "base": NARR["trust"]["base"],
        "clamp": list(NARR["trust"]["clamp"]),
        "thresholds": dict(NARR["trust"]["thresholds"]),
        "slicePath": {
            "start": DRAFT_SCALARS["trustStart"],
            "positiveEvents": {"links": 6, "delivery": 8, "rescueHome": 10, "cleaned": 6},
            "penalties": {"criticalOnce": -4, "deliveryFail": -4, "rescueLost": -4, "linkCatchup": -4},
            "fullPathEnd": 40 + 6 + 8 + 10 + 6,
        },
        "calmCap": CP["trustCalmCap"],
        "m2CampaignDefault": CP["trust0"],
    }
    chars = []
    for c in NARR["characters"]:
        chars.append(
            {
                "id": c["id"],
                "zh": c["zh"],
                "en": c["en"],
                "roleZh": c["role"][0],
                "roleEn": c["role"][1],
                "voice": c.get("voice", ""),
            }
        )
    return {
        "sol": NARR["slice"]["sol"],
        "day": NARR["slice"]["day"],
        "act": NARR["slice"]["act"],
        "title": list(NARR["slice"]["title"]),
        "window": NARR["slice"]["window"],
        "durationS": 900,
        "episodeOrder": list(SLICE_EP_ORDER),
        "episodes": EPISODES,
        "episodesTotalS": sum(e["durS"] for e in EPISODES),
        "formatRules": fr,
        "trust": trust,
        "channels": [dict(id=k, **v) for k, v in CH_TABLE.items()],
        "characters": chars,
        "radioLineContract": {
            "fields": [
                {"name": "id", "type": "string"},
                {"name": "speaker", "type": "[zh,en]", "projection": "[characters[who[0]].zh, characters[who[0]].en]"},
                {"name": "text", "type": "[zh,en]", "projection": "[linesZh.join('\\n'), linesEn.join('\\n')]"},
                {"name": "dur", "type": "number", "unit": "s"},
                {"name": "channel", "type": "'CH-01'|'CH-02'|'CH-03'|'CH-04'"},
                {"name": "audio", "type": "{zh:string|null, en:string|null}", "value": None},
            ],
            "subtitleUnits": "episodes[].linesZh/linesEn are speech beats; subtitleZh/subtitleEn hold wrapped display rows (<=18 CJK / <=36 Latin per row, <=2 rows per screen, >=1.6 s per screen)",
        },
    }


# ───────────────────────────── contract: slice timeline ─────────────────────────────
GDD16_BEATS = [
    ("B0_loadout", 0, 60, "值班整备（Rig Lab 2 选 1；45 s 自动选）", ["PA-102"]),
    ("B1_sortie", 60, 95, "出车：整备场 → 科研区 121.5 m", ["WX-102"]),
    ("B2_link", 95, 170, "并网科研区/生活舱 2 台", []),
    ("B3_ice_pickup", 170, 215, "领冰芯（科研区冷库）", []),
    ("B4_ice_delivery", 215, 375, "冰芯四站 334.6 m（限时 210 s）→ 送达即 arm(90,−π/4)", []),
    ("B5_warning", 375, 410, "风暴预警：watch 7:03 / front 7:45", []),
    ("B6_search", 410, 470, "搜寻 K–01（观星丘 60,0）", ["INT-102a"]),
    ("B7_repair", 470, 495, "修复 K–01（8.5 m / 1.2 s）", []),
    ("B8_escort", 495, 541, "沙暴护送：观星丘→广场中继→生活舱", []),
    ("B9_aftermath", 541, 565, "风暴过去（aftermath 9:01）", ["INT-102c"]),
    ("B10_clean", 565, 640, "积尘账单：吹扫生活舱 + 科研区", []),
    ("B11_radio_pad", 640, 670, "回光台停稳 2 s 接电台", []),
    ("B12_letter", 670, 750, "林 · 多出来的短音（收班信页）", ["SIX-102"]),
    ("B13_report", 750, 820, "K1 预演卡 → 夜班报告", []),
    ("B14_outro", 820, 900, "离场：NEXT SOL 389 卡 / 重开 / 返回标题", []),
]


def build_slice():
    beats = []
    for bid, t0, t1, label, eps in GDD16_BEATS:
        beats.append(
            {
                "id": bid,
                "t0": t0,
                "t1": t1,
                "durationS": t1 - t0,
                "label": label,
                "radio": eps,
                "flux": "design pace; triggers are event-driven (m1 BEATS.exit)",
            }
        )
    return {
        "id": "night01",
        "canonSol": NARR["slice"]["sol"],
        "durationS": 900,
        "hardStopS": 1080,
        "tDriveS": DRAFT_SCALARS["T_DRIVE"],
        "autoPickAtS": DRAFT_SCALARS["autoPickAt"],
        "dayT": DRAFT_SCALARS["dayT"],
        "dayTNote": "0.905 = 21:43 night start (env.dayHold = true)",
        "beats": beats,
        "storm": {
            "armAtS": T_ARM,
            "leadS": LEAD,
            "headingRad": round(DRAFT_SCALARS["stormHeading"], 12),
            "watchHoldS": WATCH_HOLD,
            "leadSpeed": LEAD_SPEED,
            "tailSpeed": TAIL_SPEED,
            "spawn": SPAWN,
            "slabTail": 260,
            "band": BAND,
            "peakHoldS": PEAK_HOLD,
            "aftermathHoldS": AFTER_HOLD,
            "frontLenS": round(FRONT_LEN, 6),
            "clearLenS": round(CLEAR_LEN, 6),
            "phaseChangeS": {
                "watch": round(T_WATCH, 3),
                "front": round(T_FRONT, 3),
                "peak": round(T_PEAK, 3),
                "clearing": round(T_CLEAR, 3),
                "aftermath": round(T_AFTER, 3),
                "calm": round(T_CALM, 3),
            },
            "phaseChangeClock": {
                "watch": "7:03",
                "front": "7:45",
                "peak": "8:08",
                "clearing": "8:34",
                "aftermath": "9:01",
                "calm": "9:56",
            },
            "source": "src/world/storm.js:24-28,95-109; docs/GDD/SLICE-PLAN.md:83; docs/GDD-refs/m1/verify_slice.py:40-52",
        },
        "triggerWindowsS": TRIGGER_WINDOWS,
        "m1Beats": DRAFT_BEATS,
        "m1CanonScripts": DRAFT_CANON,
        "m1Aliases": {"P": "power", "W": "water", "O": "oxygen", "H": "heat"},
        "pulseStartPercent": DRAFT_SCALARS["pulseStartPercent"],
    }


# ───────────────────────────── conflicts ledger ─────────────────────────────
def C(cid, field, severity, title, sources, values, ruling):
    evidence = []
    for s in sources:
        if isinstance(s, dict):
            spec = dict(s)
            label = spec.pop("label", "")
            needle = spec.pop("find")
            evidence.append({"label": label, **ev(spec.pop("path"), needle, **spec)})
        else:
            evidence.append({"label": "", **ev(*s)})
    return {
        "id": cid,
        "field": field,
        "severity": severity,
        "title": title,
        "values": values,
        "evidence": evidence,
        "ruling": ruling,
    }


def build_conflicts():
    cf = []

    cf.append(
        C(
            "CF-01",
            "narrative.slice.voSeconds",
            "major",
            "m8 切片台词总时长 150 s vs 六段脚本求和 168 s",
            [
                ("docs/GDD-refs/m8/narrative-data.json", '"voSeconds": 150'),
                ("docs/GDD-refs/m11/audio-spec.json", '"slice_segments_total_s": 168'),
                ("docs/GDD/SLICE-PLAN.md", "m8 canon 6 段（168 s）"),
                ("docs/GDD/11-audio.md", "6 段台词 168 s（2.8 min）配音"),
            ],
            [
                {"source": "m8 narrative-data.json slice.voSeconds", "value": 150},
                {"source": "sum(slice.scripts[*].dur)", "value": 168},
                {"source": "m11 audio-spec slice_segments_total_s", "value": 168},
            ],
            "168 为唯一口径（六段 canon dur 求和：18+20+75+20+20+15）；m8 slice.voSeconds=150 是过时预算数，应改为 168。",
        )
    )

    cf.append(
        C(
            "CF-02",
            "narrative.episodes[PA-102].durS",
            "minor",
            "PA-102 时长：m8 radio 目录 25 s vs slice 脚本 / m11 18 s",
            [
                {"path": "docs/GDD-refs/m8/narrative-data.json", "find": '"id": "PA-102",', "label": "radio catalog PA-102"},
                {"path": "docs/GDD-refs/m8/narrative-data.json", "after": '"id": "PA-102",', "find": '"dur": 25,', "label": "radio catalog dur 25"},
                {"path": "docs/GDD-refs/m8/narrative-data.json", "after": '"PA-102": {', "find": '"dur": 18,', "label": "slice script dur 18"},
                {"path": "docs/GDD-refs/m11/audio-spec.json", "find": '"dur_s": 18', "label": "m11 slice_segments"},
            ],
            [
                {"source": "m8 radio catalog (21x25 s morning template)", "value": 25},
                {"source": "m8 slice.scripts.PA-102.dur", "value": 18},
                {"source": "m11 slice_segments PA-102 dur_s", "value": 18},
            ],
            "切片以 18 s 为准（m8 slice.scripts + GDD 16 §2.4a 表）；radio 目录的 25 s 是 CH-01 早晨档 21×25 s 的档位模板长度，不是本条实际时长。",
        )
    )

    formula_res = {}
    for eid in SLICE_EP_ORDER:
        sc = SLICE_SCRIPTS[eid]
        c = sum(width_zh(x) for x in sc["zh"])
        formula_res[eid] = round(1.2 + c / 3.6 + 0.35 * len(sc["zh"]), 2)
    cf.append(
        C(
            "CF-03",
            "narrative.formatRules.fallbackDuration",
            "major",
            "m8 时长公式对六段 canon 全部不成立（公式 10.5–22.2 s vs 实际 15–75 s）",
            [
                ("docs/GDD-refs/m8/narrative-data.json", '"fallbackDuration"'),
                ("docs/GDD-refs/m8/narrative-data.json", '"SIX-102": {'),
                {"path": "docs/GDD-refs/m8/narrative-data.json", "after": '"SIX-102": {', "find": '"dur": 75,', "label": "SIX-102 dur 75"},
            ],
            [
                {"source": "fallback 1.2 + cjk/3.6 + 0.35*lines (zh incl. CJK punct)", "value": formula_res},
                {"source": "canon dur", "value": {e: SLICE_SCRIPTS[e]["dur"] for e in SLICE_EP_ORDER}},
            ],
            "canon `dur` 字段权威（手写/录音目标）；fallbackDuration 只用于缺 dur 的目录条目。SIX-102 75 s 是慢读长节目，不由公式推导。",
        )
    )

    over_lines = []
    for eid in SLICE_EP_ORDER:
        for i, ln in enumerate(SLICE_SCRIPTS[eid]["zh"]):
            if width_zh(ln) > 18:
                over_lines.append({"episode": eid, "line": i + 1, "width": width_zh(ln)})
    cf.append(
        C(
            "CF-04",
            "narrative.formatRules.subtitleMaxCjkPerLine",
            "major",
            "字幕 18 汉字/行规则 vs m8 canon 脚本 9/12 行超宽（含标点 20–43 宽）",
            [
                ("docs/GDD-refs/m8/narrative-data.json", '"subtitleMaxCjkPerLine": 18'),
                ("docs/GDD/07-narrative.md", "一行 ≤ 18 CJK"),
                ("docs/GDD-refs/m8/narrative-data.json", "06，听得到吗？"),
            ],
            [
                {"source": "rule subtitleMaxCjkPerLine", "value": 18},
                {"source": "m8 script lines over 18 (Han + CJK punct width)", "value": over_lines},
            ],
            "canon 文本一字不改（m11：不减字）。linesZh/linesEn 视为语义节拍，渲染按标点自动换行成 ≤18 字宽（EN ≤36 字符）显示行，≤2 行/屏，每屏按 dur 均分且 ≥1.6 s（subtitleZh/subtitleEn 已给出分页并过校验）。",
        )
    )

    cf.append(
        C(
            "CF-05",
            "audio.sliceModel.phaseChangesS",
            "major",
            "m11 音频模型切片刻度 110/170/250/360/430/520 vs GDD 16/m1 风暴相位 423/465/487.86/513.86/541.41/596.41",
            [
                ("docs/GDD-refs/m11/audio_state_ref.py", '"phase_changes": [(110.0, "watch")'),
                ("docs/GDD/SLICE-PLAN.md", "前沿 7:45、峰值 8:08–8:34"),
                ("docs/GDD/16-slice-15min.md", "7:45 前沿启动，8:00 起尘，8:08–8:34 峰值"),
                ("docs/GDD/16-slice-15min.md", "进入 `aftermath` 相位（9:01）"),
                ("docs/GDD-refs/m11/audio-spec.json", '"engine_ref"'),
            ],
            [
                {"source": "m11 audio_state_ref slice fixture", "value": [110.0, 170.0, 250.0, 360.0, 430.0, 520.0]},
                {"source": "GDD 16/m1 storm (arm 375, lead 90, −π/4)", "value": [round(T_WATCH, 3), round(T_FRONT, 3), round(T_PEAK, 3), round(T_CLEAR, 3), round(T_AFTER, 3), round(T_CALM, 3)]},
            ],
            "运行时 Director 只认 stormField.phase（m11 §8.2 原文）；GDD 16/m1 相位时刻为切片实现权威。m11 fixture 保留为 S-A1 回归（8/8 转移、9/9 检查点）；接片检查点按 gdd16Remap 重基线（30/150/230/300/450 s 状态改变：30→MENU、150→CRUISE、230/300→CRUISE、450→WATCH）：60.03 MENU→CRUISE、425.02→WATCH、465.03→STORM、515.05→AFTERMATH、597.57→CRUISE、820.03→PAUSE。",
        )
    )

    cf.append(
        C(
            "CF-06",
            "narrative.episodes[].nominalWindowS",
            "major",
            "m11 切片 VO 窗口 vs GDD 16 触发窗（SIX-102 262–337 vs 670–745；WX 110 vs 60；PA 40 vs 0；INT-102a 240 vs 410；INT-102c 480–515 vs 541）",
            [
                ("docs/GDD-refs/m11/audio_state_ref.py", '"vo_short": [(40.0, 58.0)'),
                ("docs/GDD/16-slice-15min.md", "| PA-102 | 回声（PA） | 18 s |"),
                ("docs/GDD/16-slice-15min.md", "SIX-102 | 林 | 75 s"),
                ("docs/GDD/16-slice-15min.md", "| `PA-102`（B0）、`WX-102`（B1）、`INT-102a`（B6）、`INT-102c`（B9）、`SIX-102`（B12）、`INT-102b`（可选残骸场支线）"),
            ],
            [
                {"source": "m11 fixture vo_short", "value": [[40, 58], [110, 130], [240, 260], [480, 515]]},
                {"source": "m11 fixture vo_long (SIX-102)", "value": [[262, 337]]},
                {"source": "GDD 16 trigger windows (design pace)", "value": TRIGGER_WINDOWS},
            ],
            "六段以 m1 CANON_SCRIPTS.when + GDD 16 §2.4a 表触发（loadout_open/sortie/rescue_call/aftermath/letter/wreck_optional），nominalWindowS 为设计配速窗：0–18 / 60–80 / 410–430 / 541–556 / 670–745；INT-102b 可选无主路径窗。m11 fixture 窗口作废于接片；duck 类不变（4 段 short + SIX-102 long）。",
        )
    )

    cf.append(
        C(
            "CF-07",
            "audio.sliceModel.tDriveS",
            "minor",
            "m11 模型 MENU→CRUISE 25 s vs m1/GDD 16 T_DRIVE 60 s",
            [
                ("docs/GDD-refs/m11/audio_state_ref.py", '"start_cruise": 25.0'),
                ("docs/GDD-refs/m1/draft-firstNightData.js", "T_DRIVE: 60,"),
                ("docs/GDD/16-slice-15min.md", "| B0 | 0:00–1:00 |"),
            ],
            [{"source": "m11 fixture start_cruise", "value": 25.0}, {"source": "m1 T_DRIVE", "value": 60}],
            "T1 为事件触发（start / loadout_chosen），实际切片 T_DRIVE=60 s；25 s 只是 m11 回归模型 fixture 的起始时刻。",
        )
    )

    cf.append(
        C(
            "CF-08",
            "audio.transitions[T8].fadeS",
            "minor",
            "FLIGHT 淡化：GDD 11/audio-spec 0.036 s vs audio_state_ref FADES 0.0",
            [
                ("docs/GDD-refs/m11/audio-spec.json", '"fade_s": 0.036'),
                ("docs/GDD-refs/m11/audio_state_ref.py", '"*", "FLIGHT"): 0.0'),
                ("docs/GDD/11-audio.md", "0.036（现有"),
            ],
            [{"source": "GDD 11 T8 / audio-spec", "value": 0.036}, {"source": "audio_state_ref FADES", "value": 0.0}],
            "合同取 0.036 s（syncFilm 的 setTargetAtTime timeConstant）。audio_state_ref.py FADES 的 0.0 是参考模型漂移，应改 0.036。",
        )
    )

    cf.append(
        C(
            "CF-09",
            "audio.ducking.floor",
            "minor",
            "duck 下限：audio-spec measured_baseline 注记 floor .2 vs GDD 11/spec/ref floor .25",
            [
                ("docs/GDD-refs/m11/audio-spec.json", "duck_proposed_extra"),
                ("docs/GDD/11-audio.md", "duck  = clamp(min(base, voice), 0.25, 1)"),
                ("docs/GDD-refs/m11/audio-spec.json", '"floor_db": -12.04'),
            ],
            [{"source": "audio-spec measured_baseline note", "value": 0.2}, {"source": "GDD 11 / audio-spec ducking / ref check", "value": 0.25}],
            "下限 0.25（= −12.04 dB，按 20log10(.25) 复算一致）。measured_baseline 的 floor .2 是设计前基线注记，作废。",
        )
    )

    cf.append(
        C(
            "CF-10",
            "forecast.fieldAlias",
            "minor",
            "ForecastView typedef 写 eta，但 forecastView 原样展开 outlook() 输出的是 in",
            [
                ("docs/GDD/10-ui-ux.md", "eta:number,          // outlook.in"),
                ("docs/GDD/10-ui-ux.md", "export function forecastView(outlook) { return { ...outlook }; }"),
                ("src/world/storm.js", "phase: this.phase, in: inFor,"),
            ],
            [{"source": "m10 typedef field", "value": "eta"}, {"source": "storm.js outlook / spread impl", "value": "in"}],
            "canonical 字段名 = in（秒，允许 Infinity）。eta 只作 typedef 别名说明，不写入运行时对象；UI 若读 eta 必须由 hmi.js 显式映射。",
        )
    )

    cf.append(
        C(
            "CF-11",
            "forecast.rules.onVetoPhases",
            "medium",
            "m10 写「任意 on==true 先显示过境」vs 仓库 weatherLabel 只在 watch/front/calm 否决",
            [
                ("docs/GDD/10-ui-ux.md", "任意 `on==true`"),
                ("src/main.js", "if (o.on && (o.phase === 'watch' || o.phase === 'front' || o.phase === 'calm'))"),
                ("docs/GDD/10-ui-ux.md", "on===true"),
            ],
            [{"source": "m10 §4.1.4 / S3 wording", "value": "any phase"}, {"source": "src/main.js:1201", "value": ["watch", "front", "calm"]}],
            "以仓库谓词为准：on 只否决 watch/front/calm 的倒计时；peak/clearing 本就显示 ◈ 沙暴过境，aftermath 保留「暴后降尘」。修 m10 表格与 S3 文案。",
        )
    )

    cf.append(
        C(
            "CF-12",
            "forecast.templatesZh.calm",
            "minor",
            "calm 天空词：m10 只写「晴朗」vs 仓库 3 态 sky（晴朗/夜晚/沙尘暴）",
            [
                ("docs/GDD/10-ui-ux.md", "| `calm`，`!scheduled && in>70` | `晴朗`"),
                ("src/main.js", "const sky = st.stormF > 0.5 ? t('沙尘暴') : st.nightF > 0.5 ? t('夜晚') : t('晴朗');"),
                ("docs/GDD/16-slice-15min.md", "env.dayT=0.905"),
            ],
            [{"source": "m10 forecast table", "value": "晴朗"}, {"source": "main.js weatherLabel", "value": ["晴朗", "夜晚", "沙尘暴"]}],
            "保留仓库 3 态 sky 词（切片开局 21:43 → 「夜晚」）；m10 模板视为晴天分支；积尘后缀保留。",
        )
    )

    cf.append(
        C(
            "CF-13",
            "pulse.pulseView.zoneIds",
            "medium",
            "m10 §4.1.3 文本「6 区 (…storm…)」vs m2/repo 7 个 teleport ZONES（无 storm，有 launch/motor）",
            [
                ("docs/GDD/10-ui-ux.md", "6 区（hub/habitat/industry/comms/science/storm"),
                ("docs/GDD/03-city-pulse.md", "zones: { hub|launch|habitat|industry|comms|science|motor: { st, v } },"),
                ("docs/GDD/03-city-pulse.md", "城区（7 个，`ZONES` 的 teleport 项）"),
                ("src/config.js", "export const ZONES = {"),
            ],
            [{"source": "m10 §4.1.3 prose", "value": ["hub", "habitat", "industry", "comms", "science", "storm"]}, {"source": "m2 + repo teleport ZONES", "value": M2_ZONES}],
            "7 个 canonical zoneId = repo ZONES teleport:true 项（config.js:54-64）= m2 ZONES = [hub,launch,habitat,industry,comms,science,motor]；storm（残骸场）是非 teleport 地名，不入量表区。",
        )
    )

    cf.append(
        C(
            "CF-14",
            "pulse.pulseView.zones[].code",
            "medium",
            "m2 城区 5 态映射到 m10 4 态 GaugeState 丢信息（DARK 与 FAILED 都变 dead）",
            [
                ("docs/GDD/03-city-pulse.md", "DARK→dead, STABLE→ok, STRAINED→warn, CRITICAL→crit, FAILED→dead"),
                ("docs/GDD/10-ui-ux.md", "st: GaugeState,      // 由 v 映射（§4.1.3）"),
            ],
            [{"source": "m2 zoneStateMap", "value": {"DARK": "dead", "STABLE": "ok", "STRAINED": "warn", "CRITICAL": "crit", "FAILED": "dead"}}, {"source": "m10 ZoneView", "value": "{st,v}"}],
            "zones[z] 增可选 code（5 态原值）；HUD 心电用 st（4 态字形），全屏页/地图用 code。附加字段向后兼容。",
        )
    )

    cf.append(
        C(
            "CF-15",
            "pulse.gauges.power.st",
            "medium",
            "电的档位：m10 通用阈值 vs m2 shedLevel 特判",
            [
                ("docs/GDD/03-city-pulse.md", "**`shedLevel` 0/1/2/3 → ok/warn/crit/dead**"),
                ("docs/GDD/10-ui-ux.md", "state: v => v >= 0.60 ? 'ok'"),
                ("docs/GDD/03-city-pulse.md", "这是 m10 明文允许的"),
            ],
            [{"source": "m10 generic PULSE.state(v)", "value": "thresholds"}, {"source": "m2 §5.1/§5.3", "value": "shedLevel 0/1/2/3"}],
            "view() 对 power 走 shedLevel 特判（v 只作条长）；PULSE.state() 纯函数保持通用阈值，m10 S2 的 0.60/0.599/… 单测不受影响。",
        )
    )

    cf.append(
        C(
            "CF-16",
            "narrative.trust.base",
            "medium",
            "切片信任起点：m2 CP trust0=50 vs m8 base=40 / m1 trustStart=40",
            [
                ("docs/GDD-refs/m2/citypulse_ref.py", "trust0=50.0, trustCalmCap=60.0,"),
                ("docs/GDD-refs/m8/narrative-data.json", '"base": 40,'),
                ("docs/GDD-refs/m1/draft-firstNightData.js", "trustStart: 40, trustMax: 100"),
            ],
            [{"source": "m2 CP trust0 / hydrate default", "value": 50}, {"source": "m8 trust.base / m1 trustStart", "value": 40}],
            "night01 切片 fixture 起点 trust=40（m8 canon / m1：40+6+8+10+6=70）；m2 的 50 是 1.4 战役/旧档 hydrate 默认值，接片时用 40 播种。",
        )
    )

    cf.append(
        C(
            "CF-17",
            "slice.pulseStartPercent",
            "info",
            "三套初值 fixture：m1 夜晚 34/42/86/62 vs m2 默认 50%/80/95/80 vs m2 dawn 分支 0/58/94/66",
            [
                ("docs/GDD-refs/m1/draft-firstNightData.js", "start: { P: 34, W: 42, O: 86, H: 62 }"),
                ("docs/GDD-refs/m2/citypulse_ref.py", "def __init__(self, online=None, film=None, dayT=0.313"),
                ("docs/GDD-refs/m2/citypulse_ref.py", "p=Pulse(online=ZONES[1:],dayT=0.25,bank=0.0,water=58,oxy=94,heat=66,trust=55.8,film={z:0.65 for z in ZONES[1:]},dayLength=dayLength)"),
            ],
            [
                {"source": "m1 night01 (dayT .905, 21:43)", "value": {"P": 34, "W": 42, "O": 86, "H": 62}},
                {"source": "m2 Pulse() default (dayT .313)", "value": {"bank": "0.5*cap", "W": 80, "O": 95, "H": 80, "trust": 50}},
                {"source": "m2 _slice_branch (dawn after storm night)", "value": {"bank": 0, "W": 58, "O": 94, "H": 66, "trust": 55.8}},
            ],
            "三者是不同时刻/用途 fixture，不是同一场景：G0-a golden run 用 m1 night01 初值（fixtureId=night01@dayT.905）；m2 _slice_branch 是风暴次日黎明的 Sol+0/+1 评分标定。",
        )
    )

    cf.append(
        C(
            "CF-18",
            "pulse.units",
            "medium",
            "单位混用：m1 P/W/O/H 0..100 百分数；PulseView.v 0..1 分数；trust 0..100",
            [
                ("docs/GDD/03-city-pulse.md", "| `gauges.power.v` | `bank / bankCap`（0..1）"),
                ("docs/GDD-refs/m1/draft-firstNightData.js", "percent 0..100"),
                ("docs/GDD/03-city-pulse.md", "| `gauges.trust.v` | `trust.city/100` |"),
            ],
            [{"source": "GaugeView.v", "value": "0..1"}, {"source": "m1 SlicePulse.start", "value": "percent 0..100"}, {"source": "m8/m2 trust", "value": "0..100"}],
            "view-model 一律 0..1：power=bank/bankCap、water/oxygen/heat=value/100、trust=trust.city/100；m1 内部可保留百分数但 view 出口除 100（合同 pulse.units 写死）。",
        )
    )

    cf.append(
        C(
            "CF-19",
            "pulse.pulseView.stateVocabulary",
            "medium",
            "三套状态词共用 STRAINED/CRITICAL 但含义不同：m1 blockState vs m10 GaugeState vs m2 ZoneCode",
            [
                ("docs/GDD-refs/m1/draft-firstNightData.js", "{ id: 'CRITICAL', zh: '危殆'"),
                ("docs/GDD/10-ui-ux.md", "@typedef {'ok'|'warn'|'crit'|'dead'} GaugeState"),
                ("docs/GDD/03-city-pulse.md", "状态 ∈ { DARK, STABLE, STRAINED, CRITICAL, FAILED }"),
                ("docs/GDD/03-city-pulse.md", "DARK→dead, STABLE→ok, STRAINED→warn, CRITICAL→crit, FAILED→dead"),
            ],
            [
                {"source": "m1 PULSE.states", "value": ["CRITICAL", "STRAINED", "STEADY", "THRIVING"]},
                {"source": "m10 GaugeState", "value": ["ok", "warn", "crit", "dead"]},
                {"source": "m2 ZoneCode", "value": ["DARK", "STABLE", "STRAINED", "CRITICAL", "FAILED"]},
            ],
            "三套词表分命名空间：PulseView.worst=GaugeState（m10）；zones[].code=ZoneCode（m2）+ st 映射；m1 块状态改名 blockState 不入 PulseView（map: CRITICAL→crit, STRAINED→warn, STEADY/THRIVING→ok；若任一量表 dead 则 worst=dead）。",
        )
    )

    cf.append(
        C(
            "CF-20",
            "narrative.radioLineContract",
            "medium",
            "m8 scripts 字段 {who,zh[],en[]} vs m10 电台行 {id,speaker:[zh,en],text:[zh,en],dur,channel}",
            [
                ("docs/GDD/07-narrative.md", "who: ['lin'],             // 角色 id，见 characters"),
                ("docs/GDD/10-ui-ux.md", "数据来自 d2/m8：`{id, speaker:[zh,en], text:[zh,en], dur, channel}`"),
                ("docs/GDD-refs/m8/narrative-data.json", '"scripts": {'),
            ],
            [{"source": "m8 slice.scripts", "value": ["who", "zh[]", "en[]", "dur"]}, {"source": "m10 §4.6 radio line", "value": ["id", "speaker[zh,en]", "text[zh,en]", "dur", "channel"]}],
            "canon 数据保留 linesZh/linesEn 数组；投影到 m10 电台行：speaker=characters[who[0]] 的 [zh,en]；text=[linesZh.join('\\n'), linesEn.join('\\n')]；channel 取 m11 slice_segments；audio=null。合同给出 projection。",
        )
    )

    cf.append(
        C(
            "CF-21",
            "narrative.episode.INT-102a/b/c",
            "info",
            "INT-102a/b/c 不在 m8 77 集 radio 目录（Sol 388 只 3 条），只在 slice.scripts/episodes",
            [
                ("docs/GDD-refs/m8/narrative-data.json", '"INT-102a",'),
                ("docs/GDD-refs/m11/audio-spec.json", '"speaker": "隼（V5）"'),
                ("docs/GDD/07-narrative.md", "77 集清单"),
            ],
            [{"source": "m8 radio[] catalog", "value": "PA-102/WX-102/SIX-102 only for Sol 388"}, {"source": "m8 slice.scripts + m11 slice_segments", "value": "6 episodes incl. INT-102a/b/c"}],
            "切片六段是 slice.episodes/scripts 独立表（3 条来自 77 集目录 + 3 条 SAR 插播）；channel/speaker/voice 由 m11 slice_segments + m8 characters 合并。不把 INT 三条塞进 77 集目录（保持 77/3050 s 统计）。",
        )
    )

    cf.append(
        C(
            "CF-22",
            "narrative.episodes[].speakerZh",
            "minor",
            "m11 slice_segments speaker 带声线后缀（白（V2）/隼（V5）/老K（V1））会漏进显示名",
            [
                {"path": "docs/GDD-refs/m11/audio-spec.json", "find": '"speaker": "白（V2）"', "occurrence": 0, "label": "m11 slice_segments WX-102"},
                ("docs/GDD/07-narrative.md", "白 / Bai | 深空气象学家"),
            ],
            [{"source": "m11 slice_segments.speaker", "value": "白（V2）"}, {"source": "m8 characters display name", "value": "白 / Bai"}],
            "显示名用 m8 角色表（白/Bai），声线 V2 存 voice 字段（characters[].voice）；播放层不得把「（V2）」渲染进字幕。",
        )
    )

    cf.append(
        C(
            "CF-23",
            "slice.timeline",
            "major",
            "m8 beat（4:00–8:00 含 SIX-102；8:00–11:00 残骸场主路径）vs GDD 16/m1 切片 beat（冰芯四站 3:35–6:15；INT-102b 可选；SIX-102 在 B12 11:10）",
            [
                ("docs/GDD/16-slice-15min.md", "| 主电台脚本 |"),
                ("docs/GDD-refs/m8/narrative-data.json", "并网第 2–3 区；INT-102a 隼呼叫"),
                ("docs/GDD/16-slice-15min.md", "不在 15 分钟主路径"),
                ("docs/GDD/SLICE-PLAN.md", "m8 canon 6 段（168 s）"),
            ],
            [{"source": "m8 §11.1 beat sheet", "value": "SIX-102 in 4:00–8:00; wreck field/log-02 8:00–11:00; no ice run"}, {"source": "GDD 16 / m1 beat sheet", "value": "ice run 3:35–6:15; INT-102b optional; SIX-102 at B12 11:10"}],
            "GDD 16（合稿实施规格）为切片实现权威：冰芯四站入主路径、INT-102b 可选、SIX-102 在 B12 收班信页（兼 670–745 的 75 s long VO 窗）；m8 §11.1 保留为 3A 叙事 canon/节奏蓝图；六段文本逐字不变（m8 §11.2）。",
        )
    )

    cf.append(
        C(
            "CF-24",
            "migrations.m1SpeakerReplacements",
            "medium",
            "m1 SPEAKERS 占位头衔/译名 vs m8 §3.1 角色表（6 个 id 全需替换；GDD 16 两处沿用「通讯员」）",
            [
                ("docs/GDD-refs/m1/draft-firstNightData.js", "bai:     ['气象台 · 白', 'Storm desk · Bai'],"),
                ("docs/GDD/07-narrative.md", "| 10 | 白 / Bai | 深空气象学家 | 36 |"),
                ("docs/GDD-refs/m1/draft-firstNightData.js", "lin:     ['通讯员 · 林', 'Radio · Lin'],"),
                ("docs/GDD/16-slice-15min.md", "署名：`通讯员 · 林`"),
                ("docs/GDD/16-slice-15min.md", "夜班调度小满、气象员白、救援调度隼、通讯员林"),
            ],
            [{"source": "m1 SPEAKERS", "value": DRAFT_SPEAKERS}, {"source": "m8 characters", "value": {r["id"]: [r["canonZh"], r["canonEn"], r["canonRoleZh"], r["canonVoice"]] for r in M1_REPLACEMENTS if r["id"] in DRAFT_SPEAKERS}}],
            "按 m8 §3.1/§3.2 角色表逐条替换（migrations.m1SpeakerReplacements）；显示只用 canonZh/En，role+voice 入数据备注；GDD 16:44、:238 的「通讯员」改「通信员」。",
        )
    )

    cf.append(
        C(
            "CF-25",
            "narrative.playerName",
            "minor",
            "主角称谓：GDD 16/m1「RD‑06」vs m8 canon 对话「06 号 / Unit 06 / Six」",
            [
                ("docs/GDD/16-slice-15min.md", "玩家是夜班司机 RD‑06"),
                ("docs/GDD-refs/m8/narrative-data.json", "06 号，请留在整备场待命。"),
                ("docs/GDD-refs/m8/narrative-data.json", "Unit 06, remain at the motor pool on standby."),
            ],
            [{"source": "GDD 16 / m1", "value": "RD‑06"}, {"source": "m8 PA-102 script", "value": "06 号 / Unit 06"}],
            "对话/字幕一律 m8 canon「06 号 / Unit 06 / Six」；RD‑06 仅留作内部代号（存档/日志），不进玩家可见文本。",
        )
    )

    cf.append(
        C(
            "CF-26",
            "audio.radioPolicy.priorityFormula",
            "medium",
            "电台优先级：m8 数值 slot 公式 vs m11 频道类字符串（SAR > WX > OPS/DISPATCH > PA 定时 > CH-04）",
            [
                ("docs/GDD-refs/m8/narrative-data.json", '"radioPriority"'),
                ("docs/GDD-refs/m11/audio-spec.json", '"priority": "SAR > WX > OPS/DISPATCH > PA 定时 > CH-04'),
                ("docs/GDD/07-narrative.md", "prio(ep) = PRIORITY[ep.slot] + (ep.ch === 'CH-03' ? 5 : 0);"),
            ],
            [{"source": "m8 numeric prio", "value": "PRIORITY[slot] + 5 if CH-03"}, {"source": "m11 prose", "value": "SAR > WX > OPS/DISPATCH > PA 定时 > CH-04"}],
            "采用 m8 数值公式（可判负）。m11 类名映射：SAR=interrupt(100)、WX=weather(80)、PA 定时=morning(70)、CH-04 最低；切片六段：INT-102a/b=105（CH-03+5）、WX-102=80、INT-102c=80、PA-102=70、SIX-102=65。",
        )
    )

    cf.append(
        C(
            "CF-27",
            "audio.barSeconds",
            "minor",
            "GDD 11 小节表漏 88 BPM（cue 有 88），audio-spec bar_s 有 88→2.727",
            [
                ("docs/GDD/11-audio.md", "96→2.5 s、84→2.857 s"),
                ("docs/GDD-refs/m11/audio-spec.json", '"88": 2.727'),
                ("docs/GDD-refs/m11/audio-spec.json", '"bpm": 88'),
            ],
            [{"source": "GDD 11 §4.2 prose", "value": [96, 84, 78, 72, 108, 120, 90]}, {"source": "audio-spec bar_s + cues", "value": [96, 84, 78, 72, 88, 108, 120, 90]}],
            "bar = 240/BPM，8 个 BPM 全量（含 88→2.727）；GDD 11:279 表补 88。",
        )
    )

    cf.append(
        C(
            "CF-28",
            "narrative.trust.thresholds.E3",
            "medium",
            "结局信任阈值：m2 注记 ≥70 vs m8 E3=75 与结局 C 条件 trust>=75",
            [
                ("docs/GDD/03-city-pulse.md", "≥70 结局"),
                ("docs/GDD-refs/m8/narrative-data.json", '"E3": 75'),
                ("docs/GDD-refs/m8/narrative-data.json", "trust>=75"),
            ],
            [{"source": "m2 CP-13 note", "value": 70}, {"source": "m8 thresholds.E3 / ending C", "value": 75}],
            "m8 canon 75 权威（结局 C 条件 trust>=75）；m2 CP-13 的 ≥70 是旧稿数，统一改 75。E2=60 / 静默线 <40 一致。",
        )
    )

    cf.append(
        C(
            "CF-29",
            "audio.radioPolicy.subtitle.queue",
            "minor",
            "字幕队列：GDD 16 切片「最多 3 条」vs m10/m11「最多 2 条排队」",
            [
                ("docs/GDD/16-slice-15min.md", "队列最多 3 条"),
                ("docs/GDD/10-ui-ux.md", "UI 只做队列（最多 2 条排队"),
                ("docs/GDD-refs/m11/audio-spec.json", '"queue": 2'),
            ],
            [{"source": "GDD 16 slice P0", "value": 3}, {"source": "m10 §4.6 / m11 audio-spec subtitle.queue", "value": 2}],
            "#radio-sub 队列深度 2（m10/m11）；GDD 16 的 3 条属 P0 #toast 回退轻队列。接 #radio-sub 时统一 2（或同步改 m10 验收口径）。",
        )
    )

    cf.append(
        C(
            "CF-30",
            "audio.radioPolicy.subtitle.skip",
            "medium",
            "跳过键：m8/m11「Tab 跳过」vs m10 把 Tab 用于按住展开 Pulse 全屏 vs GDD 16/m1「点击 / E（2 s 后）」",
            [
                ("docs/GDD/07-narrative.md", "任何一集可按 `Tab` 跳过"),
                ("docs/GDD-refs/m11/audio-spec.json", '"advance": "dur 到点或 Tab 跳过'),
                ("docs/GDD/16-slice-15min.md", "2 s 后可 **点击 / E** 跳过"),
                ("docs/GDD/10-ui-ux.md", "按住 Tab / 手柄 D-pad↓ / 点击展开全屏"),
            ],
            [{"source": "m8 GDD 07:355 / m11", "value": "Tab"}, {"source": "GDD 16:229 / m1", "value": "click / E after 2 s"}, {"source": "m10 §4.1.3", "value": "hold Tab = Pulse full-screen"}],
            "切片及 1.0：跳过 = 点击 / E（播 ≥2 s 后）；Tab 保留给 Pulse 全屏（m10）。同步改 m8 §4.5 与 audio-spec radio_policy.subtitle.advance 文案。",
        )
    )

    cf.append(
        C(
            "CF-31",
            "pulse.pulseView.causeKeys",
            "minor",
            "m10 示例 cause key 'hab_peak' 不在 m2 §5.2 键表里",
            [
                ("docs/GDD/10-ui-ux.md", "例 'hab_peak' → '生活舱 超载'"),
                ("docs/GDD/03-city-pulse.md", "| `calm` | 其他 | 稳态 | Steady |"),
            ],
            [{"source": "m10 §7.2 example", "value": "hab_peak"}, {"source": "m2 §5.2 table", "value": [c["key"] for c in CAUSE_KEYS]}],
            "cause key 集合以 m2 §5.2 表为权威（11 个 key，含 calm 兜底）；m10 的 hab_peak 仅示例不得实现；未知 cause 回落 calm。每条 zh ≤6 汉字。",
        )
    )

    cf.append(
        C(
            "CF-32",
            "pulse.devApi.__RSB.pulse",
            "minor",
            "dev API 重载：m10 把 `__RSB.pulse(patch)` 当测试注入口 + 只读口 vs m2 定义 `__RSB.pulse()` 只读、`setPulse(patch)` 注入、`pulseStep(n)` 步进",
            [
                ("docs/GDD/03-city-pulse.md", "pulseStep: (n=1)=>"),
                ("docs/GDD/03-city-pulse.md", "`__RSB.pulse()`（返回 `PulseView`）、`__RSB.pulseStep(n)`、`__RSB.setPulse(patch)`"),
                ("docs/GDD/10-ui-ux.md", "`__RSB.pulse({...})` 测试口 + DOM"),
                ("docs/GDD/10-ui-ux.md", "`__RSB.pulse()`/`__RSB.onboarding()` 只读口"),
            ],
            [{"source": "m2 §main.js:2891 dev API", "value": "pulse() / setPulse(patch) / pulseStep(n)"}, {"source": "m10 S2 / §1.4", "value": "pulse() reader + pulse({...}) injection"}],
            "同时支持：无参 `__RSB.pulse()` 返回 PulseView；带参 `__RSB.pulse(patch)` 等价 `__RSB.setPulse(patch)`（注入并返回 view）；`__RSB.pulseStep(n)` 保留；三者同一 dev-only 守卫内（main.js:2891）。",
        )
    )

    return cf


# ───────────────────────────── conformance examples (PulseView) ─────────────────────────────
GAUGE_ORDER = ["power", "water", "oxygen", "heat", "trust"]
STATE_RANK = {"ok": 0, "warn": 1, "crit": 2, "dead": 3}


def view_state_percent(gauge: str, v: float) -> str:
    return "ok" if v >= 0.60 else "warn" if v >= 0.35 else "crit" if v >= 0.15 else "dead"


def make_pulseview(v: dict, shed: int) -> dict:
    gauges = {}
    for g in GAUGE_ORDER:
        st = ["ok", "warn", "crit", "dead"][shed] if g == "power" else view_state_percent(g, v[g])
        gauges[g] = {"v": round(v[g], 4), "st": st}
    worst = max((gauges[g]["st"] for g in GAUGE_ORDER), key=lambda s_: STATE_RANK[s_])
    return {"gauges": gauges, "worst": worst}


def build_examples():
    m1 = DRAFT_SCALARS["pulseStartPercent"]
    v_start = {"power": m1["P"] / 100, "water": m1["W"] / 100, "oxygen": m1["O"] / 100, "heat": m1["H"] / 100, "trust": DRAFT_SCALARS["trustStart"] / 100}
    cases = [
        ("night01_start_shed0", "m1 PULSE.start 34/42/86/62 (÷100) + trust 40/100; shedLevel 0 -> power ok despite v=.34 (special case)", v_start, 0),
        ("midnight_shed2", "shedLevel 2 -> power crit; water .10 dead -> worst dead", {"power": 0.18, "water": 0.10, "oxygen": 0.30, "heat": 0.20, "trust": 0.30}, 2),
        ("clean_noon_shed0", "all gauges >= .60 -> worst ok", {"power": 0.78, "water": 1.0, "oxygen": 0.71, "heat": 0.63, "trust": 0.88}, 0),
    ]
    out = []
    for name, note, v, shed in cases:
        out.append({"name": name, "note": note, "input": {"v": v, "shedLevel": shed}, "expected": make_pulseview(v, shed)})
    return {"schemaId": "rsb.slice.conformance.v1", "rule": "gauges[power].st = ['ok','warn','crit','dead'][shedLevel]; others from m10 thresholds; worst = worst state", "examples": out}


# ───────────────────────────── key numbers ─────────────────────────────
def build_key_numbers():
    kn = []

    def add(kid, label, value, unit="", method=""):
        kn.append({"id": kid, "label": label, "value": value, "unit": unit, "method": method})

    add("KN-01", "六段 canon 台词总时长", sum(e["durS"] for e in EPISODES), "s", "sum(episodes[].durS) = 18+20+75+20+20+15")
    add("KN-02", "六段中文 CJK 总字数（含标点宽）", sum(e["cjkZh"] for e in EPISODES), "宽", "sum(width_zh(linesZh))")
    add("KN-03", "m8 slice.voSeconds（源文件旧值）", 150, "s", "narrative-data.json")
    add("KN-04", "GDD 16 风暴相位（秒）", {k: round(v, 3) for k, v in STORM_MS.items()}, "s", "arm(375)+lead(90): watch=423, front=465, peak=487.857, clearing=513.857, aftermath=541.413, calm=596.413")
    add("KN-05", "FRONT_LEN / CLEAR_LEN", [round(FRONT_LEN, 6), round(CLEAR_LEN, 6)], "s", "(160+320)/21 ; (320+424)/27")
    add("KN-06", "m11 fixture 转移数 / 检查点数", [len(M11_FIX_DIR.transitions), len(M11_TRACE_TIMES)], "", "run_slice 1/60")
    add("KN-07", "GDD 16 remap 转移数", len(GDD16_DIR.transitions), "", "Director re-anchored 1/60")
    add("KN-08", "GDD 16 remap 转移时刻", [t["t"] for t in transitions_json(GDD16_DIR)], "s", "audio.sliceModel.gdd16Remap.transitions")
    add("KN-09", "duck 增益（storm/launch/boost/voShort/voLong/floor）", [0.66, 0.62, 0.91, 0.45, 0.35, 0.25], "", "1 - coefficient")
    add("KN-10", "duck dB（20log10）", [-3.61, -4.15, -0.82, -6.94, -9.12, -12.04], "dB", "20*log10(gain) 2dp")
    add("KN-11", "bar 秒（96/84/78/72/88/108/120/90 BPM）", [round(240 / b, 3) for b in (96, 84, 78, 72, 88, 108, 120, 90)], "s", "240/BPM")
    add("KN-12", "PULSE 折叠/展开面积占比（1280×800）", [round(156 * 22 / 1024000 * 100, 3), round(250 * 150 / 1024000 * 100, 3)], "%", "w*h/1024000*100")
    add("KN-13", "字幕超宽行数（>18 宽）", sum(1 for e in EPISODES for x in e["linesZh"] if width_zh(x) > 18), "行", "m8 scripts zh lines incl. CJK punct")
    add("KN-14", "六段字幕屏数（zh）", {e["id"]: e["subtitleZh"]["screenCount"] for e in EPISODES}, "", "wrap <=18 row, <=2 rows/screen")
    add("KN-15", "最短字幕屏时长（zh）", min(e["subtitleZh"]["minScreenDurS"] for e in EPISODES), "s", "dur/screens, must be >=1.6")
    add("KN-16", "切片信任满路径", 40 + 6 + 8 + 10 + 6, "", "trustStart 40 + links 6 + delivery 8 + rescueHome 10 + cleaned 6")
    add("KN-17", "zoneIds（7）", REPO_TELEPORT_ZONES, "", "src/config.js teleport:true")
    add("KN-18", "cause key 数", len(CAUSE_KEYS), "", "GDD 03 §5.2 table expanded")
    add("KN-19", "m1 SPEAKERS 需替换条目", sum(1 for r in M1_REPLACEMENTS if r["id"] in DRAFT_SPEAKERS), "条", "6 ids + player name")
    add("KN-26", "front→calm 总长", round(T_CALM - T_FRONT, 3), "s", "(T_CALM - T_FRONT) = 131.413 == SLICE-PLAN 131.41")
    add("KN-27", "GDD16 主路径 VO 合计 / 含可选 INT-102b", [148, 168], "s", "18+20+20+15+75=148; +20 optional=168")
    add("KN-22", "gauge 档位边界向量", {"0.60": "ok", "0.599": "warn", "0.35": "warn", "0.349": "crit", "0.15": "crit", "0.149": "dead"}, "", "m10 S2")
    add("KN-23", "duskSafe 校验", {"0.65": "max shed level 1", "0.66": "max shed level 0"}, "", "citypulse_ref_output.txt night-safe dusk table")
    add("KN-24", "m11 fixture 检查点状态", {str(int(k)): v for k, v in M11_FIX_SAMPLES.items()}, "", "audio_state_ref")
    add("KN-25", "GDD 16 remap 在 m11 检查点的状态", {str(int(k)): v for k, v in GDD16_SAMPLES.items()}, "", "差异即需重基线")
    return kn


# ───────────────────────────── markdown appendix ─────────────────────────────
def build_markdown(contract):
    L = []
    L.append("# slice-contracts 生成表（interface-table.md）")
    L.append("")
    L.append("> 由 `build_slice_contracts.py` 从 `slice-contracts.json` 生成；供 REPORT.md 引用。")
    L.append("")
    L.append("## 1. Pulse 量表")
    L.append("")
    L.append("| id | zh | en | glyph | color |")
    L.append("|---|---|---|---|---|")
    for g in contract["pulse"]["gauges"]:
        L.append(f"| `{g['id']}` | {g['zh']} | {g['en']} | {g['glyph']} | {g['color']} |")
    L.append("")
    L.append(f"阈值：ok ≥ {contract['pulse']['thresholds']['ok']}；warn ≥ {contract['pulse']['thresholds']['warn']}；crit ≥ {contract['pulse']['thresholds']['crit']}；dead < {contract['pulse']['thresholds']['crit']}。")
    L.append("")
    L.append(f"状态字形：{contract['pulse']['stateGlyphs']}；趋势死区 ±{contract['pulse']['trend']['deadband']}/10 s；ETA 最小速率 {contract['pulse']['trend']['etaMinRatePerS']}/s、上限 {contract['pulse']['trend']['etaCapS']} s。")
    L.append("")
    L.append("### cause 键（m2 §5.2）")
    L.append("")
    L.append("| key | zh | en | trigger |")
    L.append("|---|---|---|---|")
    for c in contract["pulse"]["pulseView"]["causeKeys"]:
        L.append(f"| `{c['key']}` | {c['zh']} | {c['en']} | {c['trigger']} |")
    L.append("")
    L.append("### 7 城区（= repo teleport ZONES）")
    L.append("")
    L.append("| zone | owners |")
    L.append("|---|---|")
    for z in contract["pulse"]["pulseView"]["zoneIds"]:
        L.append(f"| `{z}` | {', '.join(contract['pulse']['pulseView']['zoneOwners'][z]) or '—'} |")
    L.append("")
    L.append("## 2. 风暴预报")
    L.append("")
    L.append("| phase | audio state | zh | en |")
    L.append("|---|---|---|---|")
    for p in contract["forecast"]["phases"]:
        L.append(f"| `{p}` | {contract['forecast']['phaseToAudioState'][p]} | {contract['forecast']['templatesZh'][p]} | {contract['forecast']['templatesEn'][p]} |")
    L.append("")
    L.append(f"on 否决相：{contract['forecast']['rules']['onVetoPhases']}；calm 下一场阈值 {contract['forecast']['rules']['calmNextThresholdS']} s；sky 词 {contract['forecast']['rules']['skyLabels']}。")
    L.append("")
    L.append("## 3. 音频 8 态机 / 转移 / 层律 / duck")
    L.append("")
    L.append("状态：" + " / ".join(f"`{s}`" for s in contract["audio"]["states"]))
    L.append("")
    L.append("| id | from | to | quantized | fadeS | maxLatencyS |")
    L.append("|---|---|---|---|---|---|")
    for t in contract["audio"]["transitions"]:
        L.append(f"| {t['id']} | {t['from']} | {t['to']} | {t['quantized']} | {t['fadeS']} | {t.get('maxLatencyS', '')} |")
    L.append("")
    L.append("层律：")
    L.append("")
    for k, v in contract["audio"]["layers"]["laws"].items():
        L.append(f"- `{k}`: `{v}` (τ={contract['audio']['layers']['tauS'][k]} s)")
    L.append("")
    L.append("duck 系数：" + json.dumps(contract["audio"]["ducking"]["coefficients"]) + "；增益：" + json.dumps(contract["audio"]["ducking"]["gains"]) + "；dB：" + json.dumps(contract["audio"]["ducking"]["gainDb"]))
    L.append("")
    L.append("bar：" + json.dumps(contract["audio"]["barSeconds"]))
    L.append("")
    L.append("## 4. Sol 388 六段 canon")
    L.append("")
    L.append("| id | ch | speaker | voice | durS | duck | trigger | nominalWindowS | priority |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for e in contract["narrative"]["episodes"]:
        win = e["nominalWindowS"] if e["nominalWindowS"] is not None else "optional"
        L.append(f"| {e['id']} | {e['channel']} | {e['speakerZh']} / {e['speakerEn']} | {e['voice']} | {e['durS']} | {e['duckClass']} | `{e['trigger']}` | {win} | {e['priority']} |")
    L.append("")
    L.append(f"合计 {contract['narrative']['episodesTotalS']} s。")
    L.append("")
    L.append("### 字幕分页（zh）")
    L.append("")
    L.append("| id | rows | screens | screenDurS | maxRowWidth |")
    L.append("|---|---|---|---|---|")
    for e in contract["narrative"]["episodes"]:
        p = e["subtitleZh"]
        L.append(f"| {e['id']} | {p['rowCount']} | {p['screenCount']} | {p['screenDurS']} | {p['maxRowWidth']} |")
    L.append("")
    L.append("## 5. 切片时间线（GDD 16 / m1 设计配速）")
    L.append("")
    L.append("| beat | t0 | t1 | s | radio | label |")
    L.append("|---|---|---|---|---|---|")
    for b in contract["slice"]["beats"]:
        L.append(f"| {b['id']} | {b['t0']} | {b['t1']} | {b['durationS']} | {', '.join(b['radio']) or '—'} | {b['label']} |")
    L.append("")
    L.append("风暴相位：" + json.dumps(contract["slice"]["storm"]["phaseChangeS"], ensure_ascii=False) + " → " + json.dumps(contract["slice"]["storm"]["phaseChangeClock"]))
    L.append("")
    L.append("## 6. m1 占位名替换清单")
    L.append("")
    L.append("| id | m1 label | canon zh / en | canon role | voice |")
    L.append("|---|---|---|---|---|")
    for r in contract["migrations"]["m1SpeakerReplacements"]:
        L.append(f"| `{r['id']}` | {r['m1Label'][0]} / {r['m1Label'][1]} | {r['canonZh']} / {r['canonEn']} | {r['canonRoleZh']} / {r['canonRoleEn']} | {r['canonVoice']} |")
    L.append("")
    L.append("## 7. 冲突台账")
    L.append("")
    L.append("| id | severity | field | title | ruling |")
    L.append("|---|---|---|---|---|")
    for c in contract["conflicts"]:
        L.append(f"| {c['id']} | {c['severity']} | `{c['field']}` | {c['title']} | {c['ruling']} |")
    return "\n".join(L) + "\n"


# ───────────────────────────── main ─────────────────────────────
def main():
    pulse = build_pulse()
    forecast = build_forecast()
    audio = build_audio()
    narrative = build_narrative()
    slc = build_slice()
    conflicts = build_conflicts()

    contract = {
        "schemaId": "rsb.slice.contracts.v1",
        "meta": {
            "title": "RED STARBASE G0-a slice interface contract — UI / Audio / Narrative (SOL 388 · night01)",
            "version": "1.0.0",
            "generatedBy": "build_slice_contracts.py",
            "repoCommit": "fe0115e",
            "sliceId": "night01",
            "canonSol": 388,
            "authority": [
                "m10 §4.1.3 / §4.1.4 / §4.6 / §7.2 (UI view-model, thresholds, forecast table, radio line)",
                "m2 §5.1-5.3 / §3.9 (City Pulse values, cause keys, zone states, power special case)",
                "m11 §4 / §8 (audio 8-state machine, transitions, layer laws, ducking, slice model)",
                "m8 §11.2 slice.scripts (six canon texts & dur)",
                "GDD 16 / SLICE-PLAN / m1 draft-firstNightData.js (merged slice beat sheet, triggers, storm timeline)",
            ],
            "sources": [
                "docs/GDD/10-ui-ux.md",
                "docs/GDD/03-city-pulse.md",
                "docs/GDD/11-audio.md",
                "docs/GDD/07-narrative.md",
                "docs/GDD/16-slice-15min.md",
                "docs/GDD/SLICE-PLAN.md",
                "docs/GDD-refs/m10/ui-tokens.json",
                "docs/GDD-refs/m2/citypulse_ref.py",
                "docs/GDD-refs/m11/audio-spec.json",
                "docs/GDD-refs/m11/audio_state_ref.py",
                "docs/GDD-refs/m8/narrative-data.json",
                "docs/GDD-refs/m1/draft-firstNightData.js",
                "src/world/storm.js",
                "src/main.js",
                "src/config.js",
            ],
        },
        "pulse": pulse,
        "forecast": forecast,
        "audio": audio,
        "narrative": narrative,
        "slice": slc,
        "migrations": {
            "m1SpeakerReplacements": M1_REPLACEMENTS,
            "m1Aliases": {"P": "power", "W": "water", "O": "oxygen", "H": "heat"},
            "m1CanonScripts": DRAFT_CANON,
            "patchTargets": [
                {"file": "docs/GDD-refs/m8/narrative-data.json", "field": "slice.voSeconds", "from": 150, "to": 168},
                {"file": "docs/GDD-refs/m11/audio_state_ref.py", "field": "FADES[('*','FLIGHT')]", "from": 0.0, "to": 0.036},
                {"file": "docs/GDD/10-ui-ux.md", "field": "ForecastView.eta", "from": "eta", "to": "in"},
                {"file": "docs/GDD/10-ui-ux.md", "field": "§4.1.4 on-veto row / S3 wording", "from": "任何 phase", "to": "watch/front/calm"},
                {"file": "docs/GDD/16-slice-15min.md", "field": "通讯员", "from": "通讯员 · 林", "to": "通信员 · 林"},
                {"file": "docs/GDD/03-city-pulse.md", "field": "CP-13 ≥70 结局", "from": 70, "to": 75},
            ],
        },
        "conflicts": conflicts,
    }

    kn = build_key_numbers()
    kn.append({"id": "KN-20", "label": "冲突总数", "value": len(conflicts), "unit": "", "method": "conflicts[]"})
    kn.append({"id": "KN-21", "label": "major 级冲突数", "value": sum(1 for c in conflicts if c["severity"] == "major"), "unit": "", "method": "conflicts[] severity==major"})

    kn.sort(key=lambda x: int(x["id"].split("-")[1]))
    OUT_CONTRACT.write_text(json.dumps(contract, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_CONFLICTS.write_text(
        json.dumps({"schemaId": "rsb.slice.conflicts.v1", "count": len(conflicts), "conflicts": conflicts}, ensure_ascii=False, indent=1)
        + "\n",
        encoding="utf-8",
    )
    OUT_KEYNUM.write_text(json.dumps({"schemaId": "rsb.slice.keynumbers.v1", "numbers": kn}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    OUT_TABLE.write_text(build_markdown(contract), encoding="utf-8")
    ex = build_examples()
    OUT_EXAMPLES.write_text(json.dumps(ex, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"wrote {OUT_CONTRACT.relative_to(HERE)} ({OUT_CONTRACT.stat().st_size} bytes)")
    print(f"wrote {OUT_CONFLICTS.relative_to(HERE)} ({len(conflicts)} conflicts)")
    print(f"wrote {OUT_KEYNUM.relative_to(HERE)} ({len(kn)} numbers)")
    print(f"wrote {OUT_TABLE.relative_to(HERE)}")
    print(f"wrote {OUT_EXAMPLES.relative_to(HERE)} ({len(ex['examples'])} examples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
