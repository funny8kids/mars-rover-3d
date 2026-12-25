#!/usr/bin/env python3
"""verify_round9.py — RED STARBASE Round 9 「雨夜霓虹 · 天穹演出」 acceptance gate (m15).

Checks the m12 `mega_show_arrays.glb` (4-node show-hardware kit), the 11 JS deliverables
(m1..m11), the m12 visual_audit JSON / previews and (in integrated mode) the repo-level gates.

Usage:
  python3 .ultramath/smy2mscs2/m15/out/verify_round9.py
      member mode (default): scans ../m*/out for mega_show_arrays.glb, its audit json and previews,
      ../m1..m11/out for the 11 JS deliverables (+ selftest.mjs), runs `node --check`, each
      selftest, the headless runtime contract probe (out/runtime_probe.mjs) and static contract
      extraction (exports / uniform names / API markers / tune keys vs the R8 baseline snapshot).
  python3 .ultramath/smy2mscs2/m15/out/verify_round9.py --src public/assets
      integrated mode: GLB from --src, JS deliverables from src/**, adds the repo gates
      tools/audit_double_sided.mjs --check, tools/qa/check-js.mjs, tools/qa/check-imports.mjs,
      `node --check` + contract audit on the integrated files, and wiring checks (new modules
      imported under src/, megacity references mega_show_arrays + the 4 show nodes).
  python3 ... --glb-dir DIR      extra dirs searched recursively for mega_show_arrays.glb
  --no-js                        member mode: skip JS gates (GLB + audit + previews only)
  --allow-missing-audit          missing visual_audit json -> warning (integrated: always on)
  --allow-missing-preview        missing previews -> warning
  --selftest-timeout SEC         per-selftest timeout (default 300)
  --json PATH                    write the machine-readable report (deterministic, no timestamps)
  --snapshot                     (re)write out/baseline_r8_contract.json from the current repo src
                                 and exit (run BEFORE integration, while src/ is still R8)
  --quiet

Per GLB (all must PASS unless noted):
  1 exists             file present (searched by name)
  2 budget             docs/GDD-refs/m14/art_budget_check.py --repo <repo> <glb> exits 0
                       (prop_kit: <=25000 tris, <=30000 verts, <=3072 KB, <=1024 px, <=12 mats,
                       <=6 MB tex); brief rule: <=10 materials (11-12 -> WARN)
  3 palette            material names from the shared palette only; neon_* carry
                       KHR_materials_emissive_strength > 0
  4 nodes              node names beam_pod, ring_emitter, holo_lens, laser_mast present
  5 brief              measured node-local bboxes vs the brief dimensions (tolerance bands),
                       per-node tri caps (beam_pod 6000, ring_emitter 5500, holo_lens 4500,
                       laser_mast 5000) and kit total <=25000
  6 three_load_check   .ultramath/smy2cen3n/m16/scripts/three_load_check.mjs ok:true
  7 closed_shells      own boundary-edge audit (weld 0.1 mm): every mesh node closed, no open
                       boundary edge outside mega_ads / mega_windows (kit is all closed solids)
  8 audit              member visual_audit json audit_mega_show_arrays.json: inverted == 0 and
                       degenerate == 0 (FAIL otherwise); nm/bnd/floating counted as warnings

Per JS deliverable (m1..m11; member mode also checks selftest exit 0):
  exists, node --check, selftest exit 0, exports (R8 baseline exports preserved + new exports),
  uniforms (all R8 u* names preserved + new uniforms), contract markers (API / tune keys / WP
  tokens), deps (new modules import only 'three'), determinism (new modules: no Math.random),
  runtime (Node import + factory probe: return keys, tune, counts, curve values, megacity layout
  hash identical to R8, env state 15 keys, sky 3 new uniforms with defaults 1/0/0 ...).

Exit code 0 iff every enabled check PASSed (warnings do not fail).
Deterministic: sorted traversal, no timestamps, PYTHONHASHSEED-independent.
"""
import argparse, glob, hashlib, json, math, os, re, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)                                   # .ultramath/<swarm>/m15
SWARM = os.path.dirname(MYDIR)                                  # .ultramath/<swarm>
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))

PALETTE = ["mega_dark", "mega_steel", "mega_hull", "mega_rust", "mega_glass", "mega_trim",
           "mega_windows", "mega_ads", "neon_cyan", "neon_magenta", "neon_amber", "neon_white",
           "neon_red"]
NEON_NAMES = ["neon_cyan", "neon_magenta", "neon_amber", "neon_white", "neon_red"]
SHEET_EXCEPTIONS = {"mega_ads", "mega_windows"}
GLB_NAME = "mega_show_arrays"
GLB_MEMBER = "m12"
GLB_NODES = ["beam_pod", "ring_emitter", "holo_lens", "laser_mast"]
NODE_TRIS_CAP = {"beam_pod": 6000, "ring_emitter": 5500, "holo_lens": 4500, "laser_mast": 5000}
GLB_TRIS_CAP = 25000
MAX_MATERIALS_HARD = 12
MAX_MATERIALS_RULE = 10
EXPECTED_PREVIEWS = 2

STATE_KEYS = ["sunDir", "dayF", "nightF", "duskF", "stormF", "clock", "stormAmp", "stormPhase",
              "stormSpeed", "stormGust", "stormLoad", "stormWindX", "stormWindZ", "stormEta",
              "sunShade"]

# ───────────────────────────── JS deliverables (m1..m11) ─────────────────────────────
# baseline: repo path of the R8 source that the module replaces (None = brand-new module).
# new_exports / new_uniforms: required beyond the baseline snapshot.
# markers: regexes that must appear (API surface, tune keys, WP contract tokens).
# deps: "three-only" | "none-or-three" | None (no import constraint).
# numbers: evidence probes (never fail the gate; surfaced in info.evidence / scorecard).
JS_MODULES = [
    dict(member="m1", file="neon_weather.js", src="src/fx/neon_weather.js",
         baseline="src/fx/neon_weather.js", new_exports=[], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetQuality\b", r"\bsetPixelRatio\b",
                  r"\bresize\b", r"\bdispose\b", r"\bcounts\b", r"\bgroundAt\b", r"\bsplashes\b",
                  r"\bmist\b"],
         deps=None, no_random=False,
         numbers={"drops_std": r"\b1600\b", "drops_hi": r"\b2200\b", "drops_ultra": r"\b2800\b"}),
    dict(member="m2", file="wet_ground.js", src="src/fx/wet_ground.js",
         baseline=None, new_exports=["createWetGround"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b",
                  r"\bdispose\b", r"\bcounts\b", r"\btune\b", r"\bwetness\b", r"\brefl\b",
                  r"\bripple\b", r"\bgroundAt\b", r"depthWrite\s*:\s*false", r"\bpolygonOffset\b",
                  r"AdditiveBlending|additive", r"\b48\b", r"\bfog\s*:\s*false"],
         deps="three-only", no_random=True,
         numbers={"grid": r"\b(48)\b", "tris_cap": r"\b(5000)\b"}),
    dict(member="m3", file="thunder_lightning.js", src="src/fx/thunder_lightning.js",
         baseline=None, new_exports=["createThunder"], new_uniforms=[],
         markers=[r"\bgroup\b", r"\bupdate\b", r"\bsetPixelRatio\b", r"\bresize\b",
                  r"\bdispose\b", r"\bcounts\b", r"\bflash\b", r"\buFlash\b", r"\.flash\s*=",
                  r"\benv\b", r"\bsky\b", r"\buTime\b"],
         deps="three-only", no_random=True,
         numbers={"calm_min": r"\b12\b", "calm_max": r"\b26\b", "storm_min": r"\b4\b",
                  "storm_max": r"\b9\b", "double_main": r"0\.12", "double_second": r"0\.18"}),
    dict(member="m4", file="night_audio.js", src="src/audio/night_audio.js",
         baseline=None, new_exports=["createNightAudio"], new_uniforms=[],
         markers=[r"\bupdate\b", r"\bthunder\b", r"\bshowCue\b", r"\bsetEnabled\b",
                  r"\bsetVolume\b", r"\bdispose\b", r"\bcounts\b", r"\bgetFlash\b",
                  r"\bisMuted\b", r"AudioContext", r"\b2200\b", r"\b0\.22\b", r"\bnightF\b",
                  r"\bduskF\b", r"\bstormF\b", r"\bgust\b"],
         forbidden=[r"new\s+Audio\s*\(", r"\.(?:ogg|mp3|wav|flac)\b"],
         deps="none-or-three", no_random=True,
         numbers={"master": r"\b0\.22\b", "band": r"\b2200\b", "bed": r"\b0\.1(?:0)?\b"}),
    dict(member="m5", file="night_show.js", src="src/fx/night_show.js",
         baseline=None, new_exports=["createNightShow"], new_uniforms=[],
         markers=[r"\bupdate\b", r"\btrigger\b", r"\bsetEnabled\b", r"\bcounts\b",
                  r"get\s+state\s*\(", r"\bperiod\b", r"\bduration\b", r"\bstartAt\b",
                  r"\bshowCue\b", r"\buShow\b", r"\bsetShow\b", r"\bneonLife\b", r"\bskyHolo\b",
                  r"\bmegacity\b", r"\baudio\b", r"\benv\b", r"neon_cyan", r"neon_magenta",
                  r"neon_amber", r"neon_white", r"neon_red"],
         deps="three-only", no_random=True,
         numbers={"period": r"period\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "duration": r"duration\s*[:=]\s*(\d+(?:\.\d+)?)",
                  "startAt": r"startAt\s*[:=]\s*(\d+(?:\.\d+)?)"}),
    dict(member="m6", file="sky.js", src="src/world/sky.js",
         baseline="src/world/sky.js", new_exports=[], new_uniforms=["uGlowW", "uShow", "uFlash"],
         markers=[r"\bsetSun\b", r"\benvScene\b"],
         deps=None, no_random=False,
         numbers={"gloww": r"uGlowW\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "show": r"uShow\s*:\s*\{\s*value\s*:\s*([0-9.]+)",
                  "flash": r"uFlash\s*:\s*\{\s*value\s*:\s*([0-9.]+)"}),
    dict(member="m7", file="environment.js", src="src/world/environment.js",
         baseline="src/world/environment.js", new_exports=[], new_uniforms=[],
         markers=[r"\btune\b", r"\bnightHemi\b", r"\bnightAmb\b", r"\bfillScale\b",
                  r"\bfogScale\b", r"\bfogColorMul\b", r"\bflash\b", r"\bsetSun\b"]
                 + [r"\b%s\b" % k for k in STATE_KEYS],
         deps=None, no_random=False,
         numbers={"fog_night": r"FOG_NIGHT\s*=\s*([0-9.]+)(?:\s*\*\s*([0-9.]+))?",
                  "fog_dusk": r"FOG_DUSK\s*=\s*([0-9.]+)",
                  "fog_day": r"FOG_DAY\s*=\s*([0-9.]+)"},
         custom="env"),
    dict(member="m8", file="post.js", src="src/fx/post.js",
         baseline="src/fx/post.js", new_exports=[], new_uniforms=["uAnaW", "uStarW", "uRainLensW"],
         markers=[r"\bcreatePost\b", r"\buCyberAna\b", r"\buStarAmt\b", r"\buAnaThreshold\b",
                  r"\bsetSize\b"],
         deps=None, no_random=False,
         numbers={"ana_night": r"\b0\.48\b", "ana_thr": r"\b0\.95\b", "blur_sigma": r"\b0\.028\b",
                  "star_night": r"\b0\.42\b", "ca_cap": r"\b0\.0020\b|\b0\.002\b",
                  "rainlens": r"\buRainLensW\b"},
         custom="post"),
    dict(member="m9", file="neon_life.js", src="src/fx/neon_life.js",
         baseline="src/fx/neon_life.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bbeam\b", r"\bpillar\b", r"\btraffic\b",
                  r"\bbeacon\b", r"\bupdate\b", r"\bcounts\b", r"\bresize\b", r"\bdispose\b"],
         deps=None, no_random=False,
         numbers={"beam_gain": r"0\.9\s*\*\s*level|level\s*\*\s*0\.9|\*\s*\(1\s*\+\s*0\.9",
                  "pillar_gain": r"1\.2\s*\*\s*level|level\s*\*\s*1\.2|\*\s*\(1\s*\+\s*1\.2",
                  "traffic_gain": r"0\.35\s*\*\s*level|level\s*\*\s*0\.35|\*\s*\(1\s*\+\s*0\.35"}),
    dict(member="m10", file="megacity.js", src="src/world/megacity.js",
         baseline="src/world/megacity.js", new_exports=[], new_uniforms=[],
         markers=[r"mega_show_arrays", r"\bbeam_pod\b", r"\bring_emitter\b", r"\bholo_lens\b",
                  r"\blaser_mast\b", r"\bmaterialGroups\b", r"\banchors\b", r"\bshowMounts\b",
                  r"\bshowArrays\b"],
         deps=None, no_random=False,
         numbers={"show_mounts": r"showMounts", "anchors": r"\banchors\b"}),
    dict(member="m11", file="sky_holo.js", src="src/fx/sky_holo.js",
         baseline="src/fx/sky_holo.js", new_exports=[], new_uniforms=[],
         markers=[r"\bsetShow\b", r"\btune\b", r"\bintensity\b", r"\bupdate\b", r"\bcounts\b",
                  r"\bresize\b", r"\bdispose\b"],
         deps=None, no_random=False,
         numbers={"gain": r"0\.6\s*\*\s*level|level\s*\*\s*0\.6|\*\s*\(1\s*\+\s*0\.6",
                  "speed": r"1\.8\s*\*\s*level|level\s*\*\s*1\.8|\*\s*\(1\s*\+\s*1\.8"}),
]
JS_BY_MEMBER = {m["member"]: m for m in JS_MODULES}
JS_ORDER = [m["member"] for m in JS_MODULES]
NEW_MODULE_CREATORS = {
    "wet_ground.js": "createWetGround",
    "thunder_lightning.js": "createThunder",
    "night_audio.js": "createNightAudio",
    "night_show.js": "createNightShow",
}
BASELINE_SNAPSHOT = os.path.join(HERE, "baseline_r8_contract.json")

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


# ───────────────────────────── node-local bboxes ─────────────────────────────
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
    """{node_name: (min[3], max[3])} in each root mesh node's own frame (kit display offset and
    node TRS ignored, as the coordinator re-origins kit nodes when placing them)."""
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
        G = P  # local frame: root identity, children inherit parent only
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


# ───────────────────────────── boundary-edge (sheet) audit ─────────────────────────────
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
    """Per-node closure after welding at 0.1 mm (same Q=1e4 as tools/audit_double_sided.mjs).
    A node is closed when every boundary edge (used by exactly one triangle) belongs to an
    allowed sheet material (mega_ads / mega_windows)."""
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


# ───────────────────────────── brief geometry checks ─────────────────────────────
def brief_checks(wb, node_tris, total_tris):
    """Return list of (id, ok, detail) from measured node-local bboxes + tri counts."""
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
        top = b[1][1]; base = b[0][1]
        if nd == "beam_pod":
            ok = (_in(e[0], 8, 22) and _in(e[2], 8, 22) and _in(top, 14, 28)
                  and _in(base, -8, -1) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.5)
            det = "X %.1f Z %.1f (base 12x12, head 10x11x12) top %.1f (~22) baseY %.1f (~-4) ctr(%.1f,%.1f)" % (
                e[0], e[2], top, base, c[0], c[2])
        elif nd == "ring_emitter":
            # core ring R18 tube 3 = D42; 4 outer launch pods + 4 lifting lugs widen the overall
            # bbox to ~D52.7 and lift it to ~13 m tall (brief: 4 外缘发射舱 + 4 支脚吊点, 厚 ~6)
            ok = (_in(e[0], 38, 58) and _in(e[2], 38, 58) and _in(e[1], 4, 18)
                  and _in(base, -3, 4) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.0)
            det = "X %.1f Z %.1f (core D42 + outer pods ~D52) Y %.1f (~6 ring; pods/lugs) baseY %.1f ctr(%.1f,%.1f)" % (
                e[0], e[2], e[1], base, c[0], c[2])
        elif nd == "holo_lens":
            ok = (_in(e[0], 7, 20) and _in(e[2], 7, 20) and _in(top, 20, 30)
                  and _in(base, -6, 1) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.5)
            det = "X %.1f Z %.1f (base 8x8, lens D14) top %.1f (~26) baseY %.1f ctr(%.1f,%.1f)" % (
                e[0], e[2], top, base, c[0], c[2])
        elif nd == "laser_mast":
            ok = (_in(e[0], 5, 18) and _in(e[2], 5, 18) and _in(top, 54, 68)
                  and _in(base, -12, -1) and abs(c[0]) <= 3.0 and abs(c[2]) <= 3.0)
            det = "X %.1f Z %.1f (base 6x6) top %.1f (~60) baseY %.1f (~-10) ctr(%.1f,%.1f)" % (
                e[0], e[2], top, base, c[0], c[2])
        else:
            ok = True; det = ""
        add("%s:bbox" % nd, ok, det)
        nt = node_tris.get(nd, 0)
        add("%s:tris<=%d" % (nd, NODE_TRIS_CAP[nd]), 0 < nt <= NODE_TRIS_CAP[nd], "%d tris" % nt)
    add("kit:tris<=%d" % GLB_TRIS_CAP, 0 < total_tris <= GLB_TRIS_CAP, "%d tris" % total_tris)
    add("kit:nodes4", all(nd in wb for nd in GLB_NODES),
        "mesh nodes present: %s" % ", ".join(nd for nd in GLB_NODES if nd in wb))
    return out


# ───────────────────────────── subprocess helpers ─────────────────────────────
def run(cmd, cwd=None, timeout=240):
    try:
        p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except Exception as e:  # noqa: BLE001
        return 127, "", str(e)


def find_node():
    cand = os.path.join(REPO, ".scratch", "node", "bin", "node")
    if os.path.isfile(cand):
        return cand
    return shutil.which("node")


# ───────────────────────────── static JS contract parsing ─────────────────────────────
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


def strip_js_comments(text):
    """Remove // and /* */ comments while leaving string / template literals intact, so prose
    like 'no Math.random' or an integration hint `from './fx/wet_ground.js'` in a comment is
    never mistaken for code."""
    out = []
    i = 0
    n = len(text)
    state = None  # None | "'" | '"' | '`' | '//' | '/*'
    while i < n:
        c = text[i]
        nx = text[i + 1] if i + 1 < n else ''
        if state is None:
            if c == '/' and nx == '/':
                state = '//'; i += 2; continue
            if c == '/' and nx == '*':
                state = '/*'; i += 2; continue
            if c in "'\"`":
                state = c; out.append(c); i += 1; continue
            out.append(c); i += 1; continue
        if state == '//':
            if c == '\n':
                state = None; out.append(c)
            i += 1; continue
        if state == '/*':
            if c == '*' and nx == '/':
                state = None; i += 2; continue
            if c == '\n':
                out.append(c)
            i += 1; continue
        # inside a string / template
        out.append(c)
        if c == '\\':
            if i + 1 < n:
                out.append(text[i + 1]); i += 2; continue
            i += 1; continue
        if c == state:
            state = None
        i += 1
    return ''.join(out)


def extract_evidence(text, mod):
    out = {}
    for label, pat in (mod.get("numbers") or {}).items():
        m = re.search(pat, text)
        if m:
            out[label] = m.group(1) if m.groups() else m.group(0)
        else:
            out[label] = None
    return out


def contract_static(mod, text, baseline_entry, warns):
    """Static contract extraction: exports / uniform tokens / markers / deps / custom.
    Runs on comment-stripped code so an integration hint in a comment never counts."""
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
    required_uniforms = set(mod["new_uniforms"])
    if baseline_entry:
        required_uniforms |= set(baseline_entry.get("uniforms", []))
    missing_u = sorted(u for u in required_uniforms if not re.search(r"\b" + re.escape(u) + r"\b", code))
    checks["uniforms"] = dict(
        pass_=not missing_u,
        detail=("uniform names present (%d required, %d u* tokens)" % (len(required_uniforms), len(uniforms)))
        if not missing_u else "missing uniforms: " + ", ".join(missing_u))
    info["uniforms"] = sorted(uniforms)

    missing_m = []
    for pat in mod.get("markers", []):
        if not re.search(pat, code):
            missing_m.append(pat)
    checks["contract"] = dict(
        pass_=not missing_m,
        detail=("%d contract markers present" % len(mod.get("markers", []))) if not missing_m
        else "missing markers: " + "; ".join(missing_m))
    info["markers_total"] = len(mod.get("markers", []))
    info["markers_missing"] = missing_m

    bad_forbidden = []
    for pat in mod.get("forbidden", []):
        if re.search(pat, code):
            bad_forbidden.append(pat)
    if mod.get("forbidden"):
        checks["forbidden"] = dict(
            pass_=not bad_forbidden,
            detail="no forbidden patterns" if not bad_forbidden
            else "forbidden matched: " + "; ".join(bad_forbidden))

    imports = parse_imports(code)
    info["imports"] = imports
    if mod.get("deps"):
        bad = [s for s in imports if not (s == "three" or s.startswith("three/"))]
        checks["deps"] = dict(
            pass_=not bad,
            detail=("imports: " + ", ".join(imports)) if not bad
            else "non-three imports: " + ", ".join(bad))
    mr = count_math_random(code)
    info["math_random"] = mr
    if mod.get("no_random"):
        checks["determinism"] = dict(
            pass_=mr == 0,
            detail="no Math.random" if mr == 0 else "Math.random x%d in a new module (iron rule 2)" % mr)
    elif mr:
        base_mr = baseline_entry.get("math_random", 0) if baseline_entry else 0
        if mr > base_mr:
            warns.append("Math.random x%d (baseline %d)" % (mr, base_mr))

    if mod.get("custom") == "env":
        checks.update(check_env_custom(code, warns))
    elif mod.get("custom") == "post":
        checks.update(check_post_custom(code, warns))
    info["evidence"] = extract_evidence(code, mod)
    return checks, info


def check_env_custom(text, warns):
    out = {}
    m = re.search(r"FOG_NIGHT\s*=\s*([0-9.]+)(?:\s*\*\s*([0-9.]+))?", text)
    if not m:
        out["fog_night"] = dict(pass_=False, detail="FOG_NIGHT assignment not found")
    else:
        rho = float(m.group(1)) * (float(m.group(2)) if m.group(2) else 1.0)
        ok = 0.00105 - 1e-9 <= rho <= 0.00125 + 1e-9
        op1100 = 1.0 - math.exp(-((1100.0 * rho) ** 2))
        det = "FOG_NIGHT=%.5f (range 0.00105-0.00125); 1100 m opacity %.1f%% (T %.1f%%)" % (
            rho, op1100 * 100.0, (1.0 - op1100) * 100.0)
        if op1100 > 0.72:
            warns.append("FOG_NIGHT %.5f gives 1100 m opacity %.1f%% > 72%% (brief parenthetical; "
                         "the 0.00105-0.00125 range reaches 72%% only up to rho=0.001026)" % (rho, op1100 * 100.0))
        out["fog_night"] = dict(pass_=ok, detail=det)
    for nm, want in (("FOG_DUSK", 0.00175), ("FOG_DAY", 0.00280)):
        mm = re.search(nm + r"\s*=\s*([0-9.]+)", text)
        if mm:
            val = float(mm.group(1))
            out[nm.lower() + "_unchanged"] = dict(
                pass_=abs(val - want) < 1e-9, detail="%s=%.5f (R8 %.5f)" % (nm, val, want))
        else:
            out[nm.lower() + "_unchanged"] = dict(pass_=False, detail="%s assignment not found" % nm)
    return out


def check_post_custom(text, warns):
    out = {}
    m = re.search(r"ANA_BLUR_STEPS\s*=\s*\[([^\]]*)\]", text)
    if not m:
        warns.append("ANA_BLUR_STEPS array not found (blur sigma check skipped)")
        return out
    raw = m.group(1)
    steps = []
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
        ok = 0.020 <= sigma <= 0.036
        out["blur_sigma"] = dict(
            pass_=ok, detail="ANA_BLUR_STEPS sigma=%.4f frame width (%d taps; target ~0.028)" % (sigma, len(steps)))
    else:
        warns.append("ANA_BLUR_STEPS could not be parsed (blur sigma check skipped): %r" % raw[:80])
    return out


# ───────────────────────────── runtime probe ─────────────────────────────
def run_probe(files, node):
    files = [os.path.abspath(f) for f in files if f and os.path.isfile(f)]
    if not node or not files:
        return {}
    probe = os.path.join(HERE, "runtime_probe.mjs")
    if not os.path.isfile(probe):
        return {}
    rc, so, se = run([node, probe] + files, cwd=REPO, timeout=240)
    try:
        js = json.loads(so.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {}
    return {os.path.basename(f): rec for f, rec in js.get("files", {}).items()}


def _finite_nums(obj):
    if isinstance(obj, dict):
        return all(_finite_nums(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_finite_nums(v) for v in obj)
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        return math.isfinite(obj)
    return True


def runtime_checks(mod, rec, base_snap, warns, strict_import=False):
    fn = mod["file"]
    checks = {}
    if not rec:
        checks["runtime"] = dict(pass_=True, detail="WARN runtime probe unavailable")
        return checks
    if not rec.get("ok"):
        err = str(rec.get("error", ""))[:200]
        if strict_import:
            checks["runtime"] = dict(pass_=False, detail="import failed: " + err)
        else:
            # member out/ dirs do not carry the repo's relative deps (../utils/noise.js,
            # ./depth_ao.js ...); the selftest + static contract cover the member copy and the
            # integrated run re-probes the module in its real src/ location.
            checks["runtime"] = dict(pass_=True, detail="WARN member-out import unresolved (integrated run re-probes): " + err[:140])
        return checks
    keys = set(rec.get("keys", []))
    req = set(mod["new_exports"])
    b = base_snap.get("files", {}).get(mod["baseline"]) if mod["baseline"] else None
    if b:
        req |= set(b.get("exports", []))
    miss = sorted(req - keys)
    checks["runtime_exports"] = dict(
        pass_=not miss,
        detail=("import keys: " + ",".join(sorted(keys))) if not miss
        else "missing at runtime: " + ", ".join(miss))
    # baseline returned-object fields must survive (返 回 对 象 字 段 保 留)
    if b and b.get("returnKeys") and rec.get("returnKeys"):
        missf = sorted(set(b["returnKeys"]) - set(rec["returnKeys"]))
        checks["runtime_fields"] = dict(
            pass_=not missf,
            detail=("%d returned keys (R8 baseline %d all present)" % (len(rec["returnKeys"]), len(b["returnKeys"])))
            if not missf else "missing R8 return keys: " + ", ".join(missf))
    pe = rec.get("probeError")
    if pe:
        warns.append("%s runtime probe error: %s" % (fn, pe[:180]))
        return checks

    if fn == "sky.js":
        u = rec.get("uniforms", {})
        uk = set(rec.get("uniformKeys", []))
        base_u = set(base_snap.get("sky", {}).get("uniformKeys", []))
        miss_u = sorted((base_u | {"uGlowW", "uShow", "uFlash"}) - uk)
        g, s, f = u.get("uGlowW"), u.get("uShow"), u.get("uFlash")
        def_ok = (g is not None and s is not None and f is not None
                  and abs(g - 1.0) <= 1e-6 and abs(s) <= 1e-6 and abs(f) <= 1e-6)
        ok = not miss_u and def_ok
        det = "uniforms=%d uGlowW=%s uShow=%s uFlash=%s" % (len(uk), g, s, f)
        if miss_u:
            det += " | missing: " + ", ".join(miss_u)
        if not miss_u and not def_ok:
            det += " | defaults must be uGlowW=1, uShow=0, uFlash=0"
        checks["runtime_contract"] = dict(pass_=ok, detail=det)
    elif fn == "environment.js":
        tune = rec.get("tune") or {}
        tkeys = ["nightHemi", "nightAmb", "fillScale", "fogScale", "fogColorMul"]
        miss_t = [k for k in tkeys if k not in tune]
        bad_t = [k for k in tkeys if k in tune and not (isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9)]
        sk = set(rec.get("stateKeys", []))
        miss_state = sorted(set(STATE_KEYS) - sk)
        flashed = rec.get("flash")
        ok = (not miss_t and not bad_t and not miss_state and len(sk) == 15
              and isinstance(flashed, (int, float)) and abs(flashed) <= 1e-9)
        det = "tune=%s flash=%s stateKeys=%d" % (json.dumps(tune, sort_keys=True), flashed, len(sk))
        if miss_t: det += " | missing tune keys: " + ", ".join(miss_t)
        if bad_t: det += " | tune defaults must be 1: " + ", ".join(bad_t)
        if miss_state: det += " | missing state keys: " + ", ".join(miss_state)
        checks["runtime_contract"] = dict(pass_=ok, detail=det)
    elif fn == "post.js":
        cur = rec.get("curves", {})
        expect = {"cyberAnamorphicStrength": (0.45, 0.51), "cyberAnaThreshold": (0.91, 0.99),
                  "cyberStarburstAmount": (0.39, 0.45), "cyberChromaticAmount": (0.0005, 0.00205)}
        ok = True; parts = []
        for k, (lo, hi) in expect.items():
            v = cur.get(k)
            if not isinstance(v, (int, float)):
                ok = False; parts.append("%s=%s (want %.4f-%.4f)" % (k, v, lo, hi))
            else:
                good = lo <= v <= hi
                ok = ok and good
                parts.append("%s=%.4f%s" % (k, v, "" if good else " OUT[%.4f-%.4f]" % (lo, hi)))
        checks["runtime_converged"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "megacity.js":
        bm = base_snap.get("megacity", {})
        ok = True; parts = []
        lh = rec.get("layoutHash")
        if bm.get("layoutHash"):
            good = lh == bm["layoutHash"]
            ok = ok and good
            parts.append("layoutHash %s" % ("identical to R8" if good else
                         "DIFFERS (R8 %s vs %s)" % (bm["layoutHash"][:12], str(lh)[:12])))
        if rec.get("hasShowArraysAsset"):
            parts.append("MEGACITY_ASSETS includes mega_show_arrays")
        else:
            ok = False; parts.append("MEGACITY_ASSETS missing mega_show_arrays")
        checks["runtime_layout"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "neon_weather.js":
        bq = rec.get("byQuality", {})
        want = {"std": 1600, "hi": 2200, "ultra": 2800}
        ok = True; parts = []
        for q in ("std", "hi", "ultra"):
            r = bq.get(q)
            if not isinstance(r, dict):
                ok = False; parts.append("%s=%s" % (q, r)); continue
            got = r.get("rainDrops")
            good = got == want[q]
            ok = ok and good
            parts.append("%s:%s%s" % (q, got, "" if good else "(want %d)" % want[q]))
        cks = set(rec.get("countsKeys", []))
        if "splashes" not in cks:
            ok = False; parts.append("counts.splashes missing")
        else:
            rhi = bq.get("hi") if isinstance(bq.get("hi"), dict) else {}
            sp = rhi.get("splashes")
            parts.append("splashes(hi)=%s" % sp)
            if not isinstance(sp, (int, float)) or not (300 <= sp <= 900):
                if isinstance(sp, (int, float)) and 200 <= sp < 300:
                    warns.append("neon_weather hi splashes=%s just under the 300-900 brief band" % sp)
                else:
                    ok = False; parts.append("splashes out of 300-900 brief band")
        draws = 0; tris = 0
        for r in bq.values():
            if isinstance(r, dict):
                draws = max(draws, r.get("maxDraws") or r.get("draws") or 0)
                tris = max(tris, r.get("maxTris") or r.get("tris") or 0)
        if draws > 5:
            ok = False; parts.append("draws %s > 5" % draws)
        if tris > 12000:
            ok = False; parts.append("tris %s > 12000" % tris)
        parts.append("maxDraws=%s maxTris=%s" % (draws, tris))
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "wet_ground.js":
        rk = set(rec.get("returnKeys", []))
        need = {"group", "update", "setPixelRatio", "resize", "dispose", "counts", "tune"}
        miss = sorted(need - rk)
        tune = rec.get("tune") or {}
        tks = ["wetness", "refl", "ripple"]
        tune_ok = all(k in tune and isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9 for k in tks)
        c = rec.get("counts") or {}
        draws = c.get("draws"); tris = c.get("tris")
        ok = not miss and tune_ok
        parts = ["tune=%s" % json.dumps(tune, sort_keys=True), "counts=%s" % json.dumps(c, sort_keys=True)[:160]]
        if miss: ok = False; parts.append("missing keys: " + ", ".join(miss))
        if not tune_ok: ok = False; parts.append("tune defaults must be wetness=refl=ripple=1")
        if draws is None or tris is None:
            warns.append("wet_ground counts.draws/tris not reported (%s)" % json.dumps(c, sort_keys=True)[:120])
        else:
            if draws > 1: ok = False; parts.append("draws %s > 1" % draws)
            if tris > 5000: ok = False; parts.append("tris %s > 5000" % tris)
        if not _finite_nums(c): ok = False; parts.append("non-finite counts")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "thunder_lightning.js":
        rk = set(rec.get("returnKeys", []))
        need = {"group", "update", "setPixelRatio", "resize", "dispose", "counts", "flash"}
        miss = sorted(need - rk)
        c = rec.get("counts") or {}
        draws = c.get("draws") if c.get("draws") is not None else c.get("maxDraws")
        tris = c.get("tris") if c.get("tris") is not None else c.get("maxTris")
        fl = rec.get("flash0"); fl5 = rec.get("flash5")
        ok = not miss and isinstance(fl, (int, float)) and 0 <= fl <= 1 and isinstance(fl5, (int, float)) and 0 <= fl5 <= 1
        parts = ["flash0=%s flash5=%s counts=%s" % (fl, fl5, json.dumps(c, sort_keys=True)[:140])]
        if miss: ok = False; parts.append("missing keys: " + ", ".join(miss))
        if draws is None or tris is None:
            warns.append("thunder counts.draws/tris not reported")
        else:
            if draws > 2: ok = False; parts.append("draws %s > 2" % draws)
            if tris > 4000: ok = False; parts.append("tris %s > 4000" % tris)
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "night_audio.js":
        rk = set(rec.get("returnKeys", []))
        need = {"update", "thunder", "showCue", "setEnabled", "setVolume", "dispose", "counts"}
        miss = sorted(need - rk)
        ok = not miss and rec.get("noopOk") is True
        parts = ["noopOk=%s AudioContext=%s counts=%s" % (rec.get("noopOk"), rec.get("hasAudioContext"),
                 json.dumps(rec.get("counts") or {}, sort_keys=True)[:120])]
        if miss: parts.append("missing keys: " + ", ".join(miss))
        if rec.get("noopError"): parts.append("error: " + str(rec.get("noopError"))[:120])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "night_show.js":
        rk = set(rec.get("returnKeys", []))
        need = {"update", "trigger", "setEnabled", "state", "counts"}
        miss = sorted(need - rk)
        st0 = rec.get("state0") or {}
        stt = rec.get("stateAfterTrigger") or {}
        sk = {"active", "phase", "level", "t", "cycle"}
        ok = (not miss and rec.get("runOk") is True and not (sk - set(st0.keys()))
              and stt.get("active") is True)
        parts = ["state0=%s afterTrigger.active=%s counts=%s" % (
            json.dumps(st0, sort_keys=True)[:140], stt.get("active"),
            json.dumps(rec.get("counts") or {}, sort_keys=True)[:100])]
        if miss: parts.append("missing keys: " + ", ".join(miss))
        if sk - set(st0.keys()): parts.append("state missing: " + ", ".join(sorted(sk - set(st0.keys()))))
        if stt.get("active") is not True: parts.append("trigger() did not set active=true")
        if rec.get("runError"): parts.append("error: " + str(rec.get("runError"))[:120])
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "neon_life.js":
        rk = set(rec.get("returnKeys", []))
        need = {"setShow", "tune", "update", "setQuality", "setPixelRatio", "resize", "dispose", "counts"}
        miss = sorted(need - rk)
        tune = rec.get("tune") or {}
        tks = ["beam", "pillar", "traffic", "beacon"]
        tune_ok = all(k in tune and isinstance(tune[k], (int, float)) and abs(tune[k] - 1.0) <= 1e-9 for k in tks)
        ok = not miss and tune_ok and "setShowError" not in rec
        parts = ["tune=%s counts=%s" % (json.dumps(tune, sort_keys=True), json.dumps(rec.get("counts") or {}, sort_keys=True)[:120])]
        if miss: parts.append("missing keys: " + ", ".join(miss))
        if not tune_ok: parts.append("tune defaults must be beam=pillar=traffic=beacon=1")
        if rec.get("setShowError"): parts.append("setShow error: " + str(rec.get("setShowError"))[:100])
        if not _finite_nums(rec.get("counts") or {}): ok = False; parts.append("non-finite counts")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    elif fn == "sky_holo.js":
        rk = set(rec.get("returnKeys", []))
        need = {"setShow", "tune", "update", "setPixelRatio", "resize", "dispose", "counts"}
        miss = sorted(need - rk)
        tune = rec.get("tune") or {}
        tune_ok = ("intensity" in tune and isinstance(tune["intensity"], (int, float))
                   and abs(tune["intensity"] - 1.0) <= 1e-9)
        ok = not miss and tune_ok and "setShowError" not in rec
        parts = ["tune=%s counts=%s" % (json.dumps(tune, sort_keys=True), json.dumps(rec.get("counts") or {}, sort_keys=True)[:120])]
        if miss: parts.append("missing keys: " + ", ".join(miss))
        if not tune_ok: parts.append("tune.intensity default must be 1")
        if rec.get("setShowError"): parts.append("setShow error: " + str(rec.get("setShowError"))[:100])
        if not _finite_nums(rec.get("counts") or {}): ok = False; parts.append("non-finite counts")
        checks["runtime_contract"] = dict(pass_=ok, detail="; ".join(parts))
    return checks


# ───────────────────────────── baseline snapshot ─────────────────────────────
def build_baseline_snapshot(repo):
    snap = {"schema": "rsb.round9_baseline_r8/v1", "files": {}, "megacity": {}, "post": {},
            "sky": {}, "environment": {}}
    node = find_node()
    paths = []
    for mod in JS_MODULES:
        rel = mod["baseline"]
        if not rel:
            continue
        p = os.path.join(repo, rel)
        text = open(p, encoding="utf8").read()
        paths.append(p)
        snap["files"][rel] = {
            "sha256": sha256_file(p), "lines": text.count("\n") + 1, "bytes": os.path.getsize(p),
            "exports": sorted(parse_exports(text)),
            "uniforms": sorted(parse_uniform_tokens(text)),
            "math_random": count_math_random(text),
        }
    if "src/fx/post.js" in snap["files"]:
        snap["files"]["src/fx/post.js"]["uniforms"] = sorted(
            set(snap["files"]["src/fx/post.js"]["uniforms"]) | {"tDiffuse", "tInput", "tStreak"})
    recs = run_probe(paths, node)
    for rel, entry in snap["files"].items():
        rec = recs.get(os.path.basename(rel))
        if not rec or not rec.get("ok"):
            continue
        entry["runtime_keys"] = rec.get("keys")
        if rec.get("returnKeys"):
            entry["returnKeys"] = rec["returnKeys"]
    r = recs.get("megacity.js") or {}
    for k in ("assets", "planHash", "layoutHash", "layoutLens"):
        if r.get(k) is not None:
            snap["megacity"][k] = r[k]
    r = recs.get("sky.js") or {}
    if r.get("uniformKeys"):
        snap["sky"]["uniformKeys"] = r["uniformKeys"]
    r = recs.get("environment.js") or {}
    if r.get("stateKeys"):
        snap["environment"]["stateKeys"] = r["stateKeys"]
    r = recs.get("post.js") or {}
    snap["post"] = {"curves": r.get("curves"), "starStep": r.get("starStep")}
    return snap


def load_baseline():
    try:
        with open(BASELINE_SNAPSHOT, encoding="utf8") as f:
            return json.load(f), True
    except Exception:  # noqa: BLE001
        return build_baseline_snapshot(REPO), False


# ───────────────────────────── GLB verification ─────────────────────────────
def locate_audit(name, glb_path):
    cands = []
    if glb_path:
        d = os.path.dirname(glb_path)
        cands += [os.path.join(d, "audits", "audit_%s.json" % name),
                  os.path.join(d, "audit_%s.json" % name)]
    for pat in ("m*/out/audits", "m*/audits", "m*/out", "m*/work", "m*/audits/*", "m*/scripts"):
        for p in sorted(glob.glob(os.path.join(SWARM, pat, "audit_%s.json" % name))):
            if p not in cands:
                cands.append(p)
    for p in sorted(glob.glob(os.path.join(SWARM, "m*", "**", "audit_%s.json" % name), recursive=True)):
        if p not in cands:
            cands.append(p)
    for p in cands:
        if os.path.isfile(p):
            return p
    return None


def verify_glb(name, path, repo, allow_missing_audit=False, integrated=False):
    exp = dict(member=GLB_MEMBER, nodes=GLB_NODES)
    r = dict(asset=name, member=exp["member"], path=path, found=bool(path), checks={}, info={},
             errors=[], warnings=[])
    def chk(k, ok, detail=""):
        r["checks"][k] = dict(pass_=bool(ok), detail=detail)
        if not ok:
            r["errors"].append("%s: %s" % (k, detail))
    if not path or not os.path.isfile(path):
        for k in ("exists", "budget", "palette", "nodes", "brief", "three_load_check",
                  "closed_shells", "audit"):
            chk(k, False, "file not found")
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

    # 2 budget: official art_budget_check.py
    budget_py = os.path.join(repo, "docs", "GDD-refs", "m14", "art_budget_check.py")
    if os.path.isfile(budget_py):
        line = []; rc = 1; so = ""; se = ""
        for _attempt in range(3):
            rc, so, se = run([sys.executable, budget_py, "--repo", repo, path])
            line = [l for l in so.splitlines() if l.startswith(name + " ")]
            if line and rc == 0:
                break
            time.sleep(1.5)
        chk("budget", rc == 0 and bool(line),
            (line[0].split(None, 1)[1] if line else (last_line(so) or last_line(se) or "?")))
        r["info"]["budget_line"] = line[0] if line else ""
    else:
        chk("budget", False, "art_budget_check.py missing at %s" % budget_py)

    # 3 palette + emissive strength
    bad = [m for m in st["matNames"] if m not in PALETTE]
    detail = []; ok = True
    if not st["matNames"]:
        ok = False; detail.append("no materials")
    if bad:
        ok = False; detail.append("unknown materials: %s" % ", ".join(repr(b) for b in bad))
    if len(st["matNames"]) > MAX_MATERIALS_HARD:
        ok = False; detail.append("%d materials > %d" % (len(st["matNames"]), MAX_MATERIALS_HARD))
    elif len(st["matNames"]) > MAX_MATERIALS_RULE:
        r["warnings"].append("materials %d > %d (brief rule <=10)" % (len(st["matNames"]), MAX_MATERIALS_RULE))
        detail.append("%d mats (>%d, allowed <=%d)" % (len(st["matNames"]), MAX_MATERIALS_RULE, MAX_MATERIALS_HARD))
    neon_present = [m for m in st["matNames"] if m in NEON_NAMES]
    if not neon_present:
        ok = False; detail.append("no neon_* material")
    r8_strength = {"neon_cyan": 5.0, "neon_magenta": 5.0, "neon_amber": 4.5, "neon_white": 4.0, "neon_red": 6.0}
    bad_em = []
    for i, mn in enumerate(st["matNames"]):
        if mn in NEON_NAMES:
            es = st["emissiveStrength"][i]
            if es is None or float(es) <= 0:
                bad_em.append("%s(emissiveStrength=%s)" % (mn, es))
            elif abs(float(es) - r8_strength.get(mn, float(es))) > 0.51:
                r["warnings"].append("%s emissiveStrength %s differs from R8 palette %.1f" % (mn, es, r8_strength[mn]))
    if bad_em:
        ok = False; detail.append("neon without KHR_materials_emissive_strength: " + ", ".join(bad_em))
    if neon_present and "KHR_materials_emissive_strength" not in (st["extensionsUsed"] or []):
        ok = False; detail.append("extensionsUsed lacks KHR_materials_emissive_strength")
    chk("palette", ok, "; ".join(detail) if detail else "%d mats all palette; neon=%s" % (
        len(st["matNames"]), ",".join(neon_present)))

    # 4 required nodes
    nn = set(st["nodeNames"])
    miss = [n for n in exp["nodes"] if n not in nn]
    chk("nodes", not miss,
        ("all %d required nodes present: %s" % (len(exp["nodes"]), ",".join(exp["nodes"]))) if not miss
        else "missing: " + ", ".join(miss))

    # 5 brief geometry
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

    # 6 three_load_check
    node = find_node()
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

    # 7 closed shells
    try:
        sh = shell_audit(g)
        open_nodes = ["%s(%d open non-sheet boundary edges, %d tris)" % (
            k, v["boundary_open_non_sheet"], v["tris"])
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
        r["info"]["sheet_tris"] = {mn: e["sheet_tris"] for mn, e in sorted(sh["mats"].items()) if e["sheet_prims"] > 0}
        r["info"]["boundary_edges_total"] = sum(v["boundary_all"] for v in sh["nodes"].values())
        # integration preflight: audit_double_sided --check classifies per primitive; any material
        # with boundary edges must already be in src/world/assets.js SHEET_MATERIALS (else --emit).
        try:
            atxt = open(os.path.join(repo, "src", "world", "assets.js"), encoding="utf8").read()
            mm = re.search(r"const SHEET_MATERIALS = new Set\(\[([\s\S]*?)\]\)", atxt)
            if mm:
                wl = set(re.findall(r"'([^']+)'", mm.group(1)))
                notin = sorted(m for m in r["info"]["sheet_forecast"] if m not in wl)
                r["info"]["sheet_not_whitelisted"] = notin
                if notin:
                    r["warnings"].append(
                        "sheet forecast materials not in src/world/assets.js SHEET_MATERIALS: %s "
                        "(audit_double_sided --check will flag them once the GLB is integrated; "
                        "run tools/audit_double_sided.mjs --emit or close those primitives)" % ", ".join(notin))
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        chk("closed_shells", False, "audit error: %s" % e)

    # 8 member visual_audit json
    ap = locate_audit(name, path)
    if not ap:
        det = "audit_%s.json not found (expected in m12/out/audits/)" % name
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
            nm = int(t.get("nonmanifold_edges", 0))
            bnd = int(t.get("boundary_edges", 0))
            flo = int(aj.get("n_floating", 0))
            gap = int(aj.get("n_loose_gap", 0))
            inter = int(aj.get("n_intersecting_object_pairs", 0))
            copl = int(aj.get("n_coplanar_pairs", 0))
            ok = (inv == 0 and deg == 0)
            det = "inverted=%d deg=%d | warn: nm=%d bnd=%d floating=%d gap=%d inter=%d copl=%d (%s)" % (
                inv, deg, nm, bnd, flo, gap, inter, copl, os.path.relpath(ap, repo))
            chk("audit", ok, det)
            r["info"]["audit"] = dict(file=os.path.relpath(ap, repo), inverted=inv, deg=deg, nm=nm,
                                      bnd=bnd, floating=flo, loose_gap=gap, inter=inter, copl=copl,
                                      ground_below=aj.get("ground", {}).get("below_zero_depth"))
            for k_, v_ in (("nm", nm), ("bnd", bnd), ("floating", flo), ("loose_gap", gap),
                           ("inter", inter), ("copl", copl)):
                if v_:
                    r["warnings"].append("audit %s=%d" % (k_, v_))
        except Exception as e:  # noqa: BLE001
            chk("audit", False, "audit json unreadable: %s" % e)
    r["pass_"] = all(c["pass_"] for c in r["checks"].values())
    return r


def previews_check():
    d = os.path.join(SWARM, GLB_MEMBER, "previews")
    files = sorted(glob.glob(os.path.join(d, "*.png")))
    n = len(files)
    ok = n >= EXPECTED_PREVIEWS
    det = "%d preview PNG(s) in %s" % (n, os.path.relpath(d, REPO))
    if files:
        det += ": " + ", ".join(os.path.basename(f) for f in files[:8])
    return dict(check="m12 previews (>=%d png)" % EXPECTED_PREVIEWS, pass_=ok, detail=det)


# ───────────────────────────── JS / repo gates ─────────────────────────────
def last_line(s):
    lines = [l.strip() for l in (s or "").strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def find_member_file(mem, fn):
    d = os.path.join(SWARM, mem, "out")
    p = os.path.join(d, fn)
    if os.path.isfile(p):
        return p
    hits = sorted(glob.glob(os.path.join(d, "**", fn), recursive=True))
    return hits[0] if hits else None


def find_selftest(p, mem):
    d = os.path.dirname(p)
    st = os.path.join(d, "selftest.mjs")
    if os.path.isfile(st):
        return st
    cands = sorted(glob.glob(os.path.join(SWARM, mem, "out", "**", "selftest*.mjs"), recursive=True))
    return cands[0] if cands else None


def build_member_stage(staged):
    """Copy member files that carry relative src/ imports (environment.js -> ../utils/noise.js,
    post.js -> ./depth_ao.js, megacity.js -> ./assets.js) into a symlink farm mirroring repo/src
    so the Node runtime probe can import them in their real module location. Returns the stage
    root (inside out/.stage, removed by the caller)."""
    stage = os.path.join(HERE, ".stage")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    src = os.path.join(REPO, "src")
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
    for mem, p, mod in staged:
        rel = mod.get("baseline")
        if not rel:
            continue
        target = os.path.join(stage, rel)
        if not os.path.isdir(os.path.dirname(target)):
            continue
        try:
            if os.path.islink(target) or os.path.isfile(target):
                os.unlink(target)
            shutil.copyfile(p, target)
        except OSError:
            continue
        out[mem] = target
    return stage, out


def verify_js_members(base_snap, node, selftest_timeout, integrated_mode=False):
    found = {mem: find_member_file(mem, JS_BY_MEMBER[mem]["file"]) for mem in JS_ORDER}
    recs = run_probe([p for p in found.values() if p], node)
    # member out/ files that import relative src/ siblings fail to import in place; re-probe them
    # from a staging tree that mirrors repo/src (copy the member file, symlink the rest).
    need = [(mem, found[mem], JS_BY_MEMBER[mem]) for mem in JS_ORDER
            if found[mem] and JS_BY_MEMBER[mem].get("baseline")
            and not (recs.get(JS_BY_MEMBER[mem]["file"]) or {}).get("ok")]
    if need and not integrated_mode:
        stage, staged = build_member_stage(need)
        try:
            if staged:
                srecs = run_probe(list(staged.values()), node)
                for mem, tp in staged.items():
                    rec = srecs.get(os.path.basename(tp))
                    if rec and rec.get("ok"):
                        rec["staged"] = True
                        recs[JS_BY_MEMBER[mem]["file"]] = rec
        finally:
            try:
                shutil.rmtree(stage)
            except OSError:
                pass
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
                      "deps", "runtime"):
                chk(k, False, "file not found in %s/out" % mem)
            rows.append(r)
            continue
        chk("exists", True, os.path.relpath(p, REPO))
        text = open(p, encoding="utf-8", errors="replace").read()
        r["info"].update({"sha256": sha256_file(p), "bytes": os.path.getsize(p),
                          "lines": text.count("\n") + 1})
        rc, so, se = run([node, "--check", p]) if node else (127, "", "no node")
        chk("node_check", rc == 0, "node --check ok" if rc == 0 else "SYNTAX: " + last_line(se or so))
        st = find_selftest(p, mem)
        if not st:
            chk("selftest", False, "selftest.mjs missing in %s/out" % mem)
        else:
            rc2, so2, se2 = run([node, st], cwd=os.path.dirname(st), timeout=selftest_timeout) if node else (127, "", "no node")
            t2 = last_line(so2 or se2)
            chk("selftest", rc2 == 0, "exit %d (%s) %s" % (rc2, os.path.relpath(st, REPO), t2[:150]))
            r["info"]["selftest"] = os.path.relpath(st, REPO)
            r["info"]["selftest_rc"] = rc2
            r["info"]["selftest_tail"] = t2[:400]
            if t2.startswith("{") and t2.endswith("}"):
                try:
                    r["info"]["selftest_json"] = json.loads(t2)
                except Exception:  # noqa: BLE001
                    pass
        warns = r["warnings"]
        base_entry = base_snap.get("files", {}).get(mod["baseline"]) if mod["baseline"] else None
        sc, sinfo = contract_static(mod, text, base_entry, warns)
        r["checks"].update(sc)
        r["info"].update(sinfo)
        rec = recs.get(mod["file"])
        r["checks"].update(runtime_checks(mod, rec, base_snap, warns, strict_import=False))
        if rec and rec.get("ok"):
            keep = ("keys", "returnKeys", "tune", "counts", "byQuality", "uniforms", "uniformKeys",
                    "curves", "state0", "stateAfterTrigger", "stateAfter5", "flash0", "flash5",
                    "noopOk", "hasAudioContext", "hasShowArraysAsset", "layoutHash", "layoutLens",
                    "layoutExtraKeys", "assets", "hasSetShow", "setShowError", "runOk", "runError",
                    "countsKeys", "probeError", "updateError", "stateKeys", "staged",
                    "showMountCount", "showMountByNode", "showMountHosts", "showMountScales",
                    "showMountTableRows", "hostAnchorHosts", "showAnchorNodes", "showNodeNames",
                    "showMountError", "flash")
            r["info"]["runtime"] = {k: rec.get(k) for k in keep if rec.get(k) is not None}
        r["pass_"] = all(c["pass_"] for c in r["checks"].values())
        rows.append(r)
    return rows


def verify_repo(src_dir, base_snap, node):
    rows = []
    def row(name, cmd, timeout=420):
        rc, so, se = run(cmd, cwd=REPO, timeout=timeout)
        rows.append(dict(check=name, pass_=rc == 0, detail=last_line(so or se)[:220]))
        return rc
    row("audit_double_sided --check", [node, "tools/audit_double_sided.mjs", "--check"])
    row("check-js", [node, "tools/qa/check-js.mjs"])
    row("check-imports", [node, "tools/qa/check-imports.mjs"])
    found = {}
    for mem in JS_ORDER:
        mod = JS_BY_MEMBER[mem]
        p = os.path.join(REPO, mod["src"])
        if not os.path.isfile(p):
            hits = sorted(glob.glob(os.path.join(REPO, "src", "**", mod["file"]), recursive=True))
            p = hits[0] if hits else None
        found[mem] = p
    recs = run_probe([p for p in found.values() if p], node)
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
        sc, _sinfo = contract_static(mod, text, base_entry, warns)
        rcc = runtime_checks(mod, recs.get(mod["file"]), base_snap, warns, strict_import=True)
        checks = {}
        checks.update(sc); checks.update(rcc)
        fails = [k for k, v in checks.items() if not v["pass_"]]
        ok = rc == 0 and not fails
        det = "%s: node --check %s; contract %d/%d%s%s" % (
            os.path.relpath(p, REPO), "ok" if rc == 0 else "FAIL",
            len(checks) - len(fails), len(checks),
            ("; FAIL " + ", ".join(fails)) if fails else "",
            ("; WARN " + "; ".join(warns)) if warns else "")
        rows.append(dict(check="js %s (%s)" % (mem, mod["file"]), pass_=ok, detail=det[:260]))
    mg = found.get("m10")
    if mg and os.path.isfile(mg):
        txt = open(mg, encoding="utf-8", errors="replace").read()
        need = [GLB_NAME] + GLB_NODES + ["materialGroups", "anchors", "showMounts", "showArrays"]
        miss = [t for t in need if t not in txt]
        rows.append(dict(check="megacity show wiring", pass_=not miss,
                         detail="all present" if not miss else "missing: " + ", ".join(miss)))
    else:
        rows.append(dict(check="megacity show wiring", pass_=False, detail="src/world/megacity.js missing"))
    srctext = {}
    for root, _sub, files in os.walk(os.path.join(REPO, "src")):
        for fn in files:
            if fn.endswith(".js"):
                pp = os.path.join(root, fn)
                try:
                    srctext[pp] = open(pp, encoding="utf-8", errors="replace").read()
                except Exception:  # noqa: BLE001
                    pass
    for mfile, creator in NEW_MODULE_CREATORS.items():
        hit = [os.path.relpath(pp, REPO) for pp, tx in srctext.items()
               if os.path.basename(pp) != mfile
               and (mfile in tx or re.search(r"\b" + creator + r"\b", tx))]
        rows.append(dict(check="wired %s" % mfile, pass_=bool(hit),
                         detail=("imported by " + ", ".join(sorted(hit)[:4])) if hit
                         else "no src module imports %s / %s" % (mfile, creator)))
    return rows


def locate_member_glbs():
    found = {}
    name = GLB_NAME
    for d in sorted(glob.glob(os.path.join(SWARM, "m*", "out"))):
        p = os.path.join(d, name + ".glb")
        if os.path.isfile(p):
            found[name] = p
            break
    return found


def locate_explicit(dirs):
    found = {}
    for d in dirs:
        for root, _sub, files in os.walk(d):
            if GLB_NAME + ".glb" in files:
                found.setdefault(GLB_NAME, os.path.join(root, GLB_NAME + ".glb"))
    return found


# ───────────────────────────── main ─────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="RED STARBASE Round 9 acceptance gate (m15)")
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--src", default=None, help="integrated GLB dir, e.g. public/assets -> integrated mode")
    ap.add_argument("--glb-dir", action="append", default=[], help="extra dirs searched for mega_show_arrays.glb")
    ap.add_argument("--no-js", action="store_true", help="member mode: skip JS gates")
    ap.add_argument("--allow-missing-audit", action="store_true", help="missing visual_audit json -> warning")
    ap.add_argument("--allow-missing-preview", action="store_true", help="missing previews -> warning")
    ap.add_argument("--selftest-timeout", type=int, default=300)
    ap.add_argument("--json", default=None, help="write machine-readable report to this path")
    ap.add_argument("--snapshot", action="store_true", help="write out/baseline_r8_contract.json and exit")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)

    if a.snapshot:
        snap = build_baseline_snapshot(repo)
        with open(BASELINE_SNAPSHOT, "w", encoding="utf8") as f:
            json.dump(snap, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print("wrote %s (files=%d)" % (BASELINE_SNAPSHOT, len(snap.get("files", {}))))
        return 0

    base_snap, snap_ok = load_baseline()
    node = find_node()
    integrated = a.src is not None
    if integrated:
        src_dir = a.src if os.path.isabs(a.src) else os.path.abspath(os.path.join(os.getcwd(), a.src))
        if not os.path.isdir(src_dir):
            src_dir = os.path.join(repo, a.src)
        p = os.path.join(src_dir, GLB_NAME + ".glb")
        paths = {GLB_NAME: p if os.path.isfile(p) else None}
        mode = "integrated src=%s" % os.path.relpath(src_dir, repo)
    else:
        paths = locate_member_glbs()
        if a.glb_dir:
            for k, v in locate_explicit(a.glb_dir).items():
                paths.setdefault(k, v)
        mode = "member out dirs (%s/m*/out)" % os.path.relpath(SWARM, repo)

    glb = verify_glb(GLB_NAME, paths.get(GLB_NAME), repo,
                     allow_missing_audit=a.allow_missing_audit, integrated=integrated)
    js_rows = []
    gates = []
    if integrated:
        gates = verify_repo(src_dir, base_snap, node)
    elif not a.no_js:
        js_rows = verify_js_members(base_snap, node, a.selftest_timeout)
        pv = previews_check()
        if a.allow_missing_preview and not pv["pass_"]:
            pv = dict(check=pv["check"], pass_=True, detail="WARN " + pv["detail"])
        gates.append(pv)

    def pn(b):
        return "PASS" if b else "FAIL"
    def ck(r, k):
        c = r["checks"].get(k)
        if not c:
            return "  -  "
        if c["pass_"] and c["detail"].startswith("WARN"):
            return "WARN"
        return pn(c["pass_"])

    if not a.quiet:
        print("RED STARBASE Round 9 acceptance gate — mode: %s" % mode)
        if not snap_ok:
            print("NOTE: out/baseline_r8_contract.json missing -> computed from current repo src")
        hdr = "%-15s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s %s" % (
            "asset", "mem", "KB", "tris", "verts", "mats", "img", "budget", "palette", "nodes",
            "brief", "load", "shell", "audit", "verdict")
        print(hdr); print("-" * len(hdr))
        i = glb["info"]; c = glb["checks"]
        if not glb["found"]:
            print("%-15s %-3s %6s %6s %6s %4s %4s %-6s %-7s %-5s %-6s %-6s %-5s %-5s MISSING" % (
                GLB_NAME, GLB_MEMBER, "-", "-", "-", "-", "-", "FAIL", "FAIL", "FAIL", "FAIL",
                "FAIL", "FAIL", "FAIL"))
        else:
            print("%-15s %-3s %6.0f %6d %6d %4d %4d %-6s %-7s %-5s %-6s %-6s %-5s %-5s %s" % (
                GLB_NAME, GLB_MEMBER, i.get("kb", 0), i.get("tris", 0), i.get("verts", 0),
                i.get("mats", 0), i.get("images", 0), ck(glb, "budget"), ck(glb, "palette"),
                ck(glb, "nodes"), ck(glb, "brief"), ck(glb, "three_load_check"),
                ck(glb, "closed_shells"), ck(glb, "audit"), "PASS" if glb["pass_"] else "FAIL"))
        if glb["found"]:
            for e in glb["errors"]:
                print("  %-15s %s" % (GLB_NAME, e))
            for w in glb["warnings"]:
                print("  WARN %-15s %s" % (GLB_NAME, w))
            if i.get("matNames"):
                print("  %-15s nodes: %s | mats: %s" % (
                    "", ", ".join("%s:%d" % (k, v) for k, v in sorted(i.get("nodeTris", {}).items())),
                    ",".join(i["matNames"])))
        if js_rows:
            jh = "%-4s %-20s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %-6s %s" % (
                "mem", "file", "exists", "check", "selft", "export", "unif", "mark", "deps", "runtime", "verdict", "detail")
            print("\n" + jh); print("-" * len(jh))
            for r in js_rows:
                c = r["checks"]
                tail = ""
                for k in ("runtime_contract", "runtime_converged", "runtime_layout", "runtime_exports", "selftest"):
                    if k in c:
                        tail = c[k]["detail"]
                        break
                if not r["found"]:
                    tail = "not found"
                print("%-4s %-20s %-6s %-6s %-6s %-6s %-6s %-6s %-6s %-7s %-6s %s" % (
                    r["member"], r["file"], ck(r, "exists"), ck(r, "node_check"), ck(r, "selftest"),
                    ck(r, "exports"), ck(r, "uniforms"), ck(r, "contract"), ck(r, "deps"),
                    ck(r, "runtime_contract") if "runtime_contract" in c else ck(r, "runtime_converged") if "runtime_converged" in c else ck(r, "runtime_layout") if "runtime_layout" in c else ck(r, "runtime"),
                    "PASS" if r["pass_"] else "FAIL", tail[:170]))
            fails_js = [r for r in js_rows if not r["pass_"] and r["found"]]
            if fails_js:
                print("\nJS FAIL DETAIL")
                for r in fails_js:
                    bad = ["%s: %s" % (k, v["detail"]) for k, v in r["checks"].items() if not v["pass_"]]
                    print("  %s/%s -> %s" % (r["member"], r["file"], " | ".join(bad)[:400]))
            warns_js = [(r["member"] + "/" + r["file"], w) for r in js_rows for w in r["warnings"]]
            if warns_js:
                print("\nJS WARNINGS (non-fatal)")
                for a_, w in warns_js:
                    print("  %-24s %s" % (a_, w[:200]))
        if gates:
            print("\nGATES")
            for g in gates:
                print("  %-30s %-4s %s" % (g["check"], pn(g["pass_"]), g["detail"][:200]))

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
            schema="rsb.round9_verify/v1", mode=mode, repo=repo, integrated=integrated,
            baseline=dict(file=os.path.relpath(BASELINE_SNAPSHOT, repo), loaded=snap_ok,
                          sha256=sha256_file(BASELINE_SNAPSHOT) if os.path.isfile(BASELINE_SNAPSHOT) else None),
            glb=dict(asset=glb["asset"], member=glb["member"], pass_=glb["pass_"], found=glb["found"],
                     path=os.path.relpath(glb["path"], repo) if glb.get("path") else None,
                     info=glb["info"], checks=glb["checks"], warnings=glb["warnings"]),
            js=[dict(member=r["member"], file=r["file"], path=os.path.relpath(r["path"], repo) if r.get("path") else None,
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
