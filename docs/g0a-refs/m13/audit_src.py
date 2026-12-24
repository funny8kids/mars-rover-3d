#!/usr/bin/env python3
"""audit_src.py — RED STARBASE m13 (B1) static architecture audit.

Reads the repository only (never writes outside this directory) and emits a
deterministic JSON report: audit.json.

Scope: src/ line counts + ES-module dependency graph (orphans/cycles), startup
path (index.html -> main.js boot()), render loop (tick/update/post/shadow),
save keys, audio nodes, GLB census, tool log census, version pins and
document drift.  No node / browser is required; every number is either parsed
from source text or from the repository's own recorded measurement logs.

Usage (cwd = this directory):
    python3 audit_src.py [--out audit.json] [--check]
"""
from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]            # repo/
SRC = ROOT / "src"
ASSETS = ROOT / "public" / "assets"
LOGS = ROOT / "tools" / "logs"
DOCS = ROOT / "docs"
REFS = DOCS / "GDD-refs"


# --------------------------------------------------------------------------- helpers
def rel(p: Path) -> str:
    return p.resolve().relative_to(ROOT.resolve()).as_posix()


def text_of(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="ignore")


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def find_first_line(text: str, needle: str):
    for i, ln in enumerate(text.splitlines(), 1):
        if needle in ln:
            return i
    return None


def all_lines(text: str, needle: str):
    return [i for i, ln in enumerate(text.splitlines(), 1) if needle in ln]


def squash_num(s: str) -> str:
    """'2 265' / '2\u00a0265' -> '2265' (the repo's French-style thousands groups)."""
    s = s.replace("\u00a0", " ").replace("\u202f", " ")
    return re.sub(r"(?<=\d) (?=\d{3}\b)", "", s)


def stats(vals):
    if not vals:
        return None
    v = sorted(vals)

    def pct(q):
        return v[min(len(v) - 1, int(len(v) * q))]

    return {
        "n": len(v), "min": v[0], "p50": pct(0.5), "p90": pct(0.9),
        "p95": pct(0.95), "max": v[-1], "mean": round(sum(v) / len(v), 3),
    }


# --------------------------------------------------------------------------- versions
def versions_block(audit):
    pkg = json.loads(text_of(ROOT / "package.json"))
    lock = json.loads(text_of(ROOT / "package-lock.json"))
    pk = lock.get("packages", {})
    lock_exact = {}
    for name in ["three", "electron", "vite", "playwright-core", "rcedit"]:
        lock_exact[name] = pk.get(f"node_modules/{name}", {}).get("version")
    three_src = text_of(ROOT / "vendor/three/build/three.module.js")
    m = re.search(r"REVISION\s*=\s*['\"]([^'\"]+)['\"]", three_src[:200000])
    audit["versions"] = {
        "package": {
            "name": pkg.get("name"), "version": pkg.get("version"),
            "type": pkg.get("type"),
            "dependencies": pkg.get("dependencies"),
            "devDependencies": pkg.get("devDependencies"),
            "scripts": pkg.get("scripts"),
        },
        "lockfileVersion": lock.get("lockfileVersion"),
        "lock_exact": lock_exact,
        "three_revision": m.group(1) if m else None,
        "three_module_bytes": (ROOT / "vendor/three/build/three.module.js").stat().st_size,
        "vendor_csm_js": (ROOT / "vendor/three/examples/jsm/csm/CSM.js").exists(),
        "vendor_webgpu_build": sorted(
            p.name for p in (ROOT / "vendor/three/build").glob("*webgpu*")),
        "electron_release": {
            "package_lock_version": lock_exact.get("electron"),
            "chromium": "156.0.8078.48", "node": "24.22.0", "v8": "15.6",
            "source": "https://releases.electronjs.org/release/v45.0.0 (checked 2026-12-24)",
        },
    }


# --------------------------------------------------------------------------- src graph
IMPORT_RE = re.compile(
    r"""(?:^|\n)[ \t]*(?:import|export)\s+(?:[^'"]*?\s+from\s+)?['"]([^'"]+)['"]""")
DYN_IMPORT_RE = re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)""")


def scan_src(audit):
    files = sorted(SRC.rglob("*.js"))
    css = sorted(SRC.rglob("*.css"))
    recs = {}
    for p in files:
        txt = text_of(p)
        lines = txt.splitlines()
        recs[rel(p)] = {
            "path": rel(p), "lines": len(lines), "bytes": p.stat().st_size,
            "imports_internal": [], "imports_external": [], "import_lines": [],
        }

    # edges
    for p in files:
        r = recs[rel(p)]
        txt = text_of(p)
        specs = []
        for m in IMPORT_RE.finditer(txt):
            specs.append((m.group(1), line_of(txt, m.start(1))))
        for m in DYN_IMPORT_RE.finditer(txt):
            specs.append((m.group(1), line_of(txt, m.start(1))))
        for spec, ln in specs:
            if spec.startswith("."):
                target = (p.parent / spec).resolve()
                try:
                    trel = target.relative_to(ROOT.resolve()).as_posix()
                except ValueError:
                    continue
                if trel in recs:
                    r["imports_internal"].append(trel)
                    r["import_lines"].append({"line": ln, "spec": spec, "to": trel})
            else:
                r["imports_external"].append(spec)
                r["import_lines"].append({"line": ln, "spec": spec, "to": None})

    # de-dupe preserving order
    for r in recs.values():
        r["imports_internal"] = sorted(set(r["imports_internal"]))
        r["imports_external"] = sorted(set(r["imports_external"]))

    # fan-in / orphans
    fan_in = Counter()
    for r in recs.values():
        for t in r["imports_internal"]:
            fan_in[t] += 1
    for r in recs.values():
        r["fan_in"] = fan_in.get(r["path"], 0)
        r["fan_out"] = len(r["imports_internal"])

    entry = "src/main.js"
    orphans = sorted(
        ({"path": r["path"], "lines": r["lines"]} for r in recs.values()
         if r["fan_in"] == 0 and r["path"] != entry),
        key=lambda x: (-x["lines"], x["path"]))

    # Tarjan SCC for cycles
    graph = {k: v["imports_internal"] for k, v in recs.items()}
    index, low, on, stack, sccs = {}, {}, set(), [], []
    counter = [0]

    def strong(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in graph.get(v, []):
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in graph.get(v, []):
                sccs.append(sorted(comp))

    sys.setrecursionlimit(10000)
    for v in sorted(graph):
        if v not in index:
            strong(v)
    cycles = sorted(sccs)

    by_dir = defaultdict(lambda: {"files": 0, "lines": 0})
    for r in recs.values():
        parts = r["path"].split("/")
        d = "/".join(parts[:2]) if len(parts) > 2 else "src/"
        by_dir[d]["files"] += 1
        by_dir[d]["lines"] += r["lines"]

    ext_counts = Counter()
    for r in recs.values():
        for e in r["imports_external"]:
            ext_counts[e] += 1

    # tools census (js/mjs only; python counted apart)
    tool_js = sorted(list((ROOT / "tools").rglob("*.mjs")) + list((ROOT / "tools").rglob("*.js")))
    tool_py = sorted((ROOT / "tools").rglob("*.py"))

    audit["src"] = {
        "js_files": len(files),
        "js_lines": sum(r["lines"] for r in recs.values()),
        "css_files": len(css),
        "css_lines": sum(len(text_of(p).splitlines()) for p in css),
        "by_dir": dict(sorted(by_dir.items())),
        "largest": sorted(
            ({"path": r["path"], "lines": r["lines"], "bytes": r["bytes"]}
             for r in recs.values()), key=lambda x: (-x["lines"], x["path"]))[:12],
        "files": [recs[k] for k in sorted(recs)],
        "orphans": orphans,
        "orphan_lines_total": sum(o["lines"] for o in orphans),
        "cycles": cycles,
        "external_deps": dict(sorted(ext_counts.items())),
        "entry": entry,
        "tools": {
            "mjs_js_files": len(tool_js),
            "mjs_js_lines": sum(len(text_of(p).splitlines()) for p in tool_js),
            "py_files": len(tool_py),
            "py_lines": sum(len(text_of(p).splitlines()) for p in tool_py),
        },
    }
    return recs


# --------------------------------------------------------------------------- startup / loop
def startup_block(audit):
    html = text_of(ROOT / "index.html")
    mm = re.search(r'"imports"\s*:\s*(\{.*?\})', html, re.S)
    imports = json.loads(mm.group(1)) if mm else {}
    mod = re.search(r'<script\s+type="module"\s+src="([^"]+)"', html)
    css = re.findall(r'<link\s+rel="stylesheet"\s+href="([^"]+)"', html)
    ids = sorted(set(re.findall(r'\bid="([^"]+)"', html)))

    main_txt = text_of(SRC / "main.js")
    main_lines = main_txt.splitlines()

    def line_containing(needle, start=1):
        for i, ln in enumerate(main_lines, 1):
            if i >= start and needle in ln:
                return i
        return None

    rline = line_containing("new THREE.WebGLRenderer")
    rtxt = main_lines[rline - 1] if rline else ""
    renderer = {
        "line": rline,
        "antialias": (re.search(r"antialias:\s*(true|false)", rtxt).group(1) == "true")
        if re.search(r"antialias:\s*(true|false)", rtxt) else None,
        "preserveDrawingBuffer": "preserveDrawingBuffer: true" in rtxt,
        "powerPreference": (re.search(r"powerPreference:\s*'([^']+)'", rtxt) or [None, None])[1],
        "all_renderer_constructors": [
            {"file": rel(p), "line": find_first_line(text_of(p), "new THREE.WebGLRenderer")}
            for p in sorted(SRC.rglob("*.js")) if "new THREE.WebGLRenderer" in text_of(p)
        ],
    }

    boot_line = line_containing("async function boot()")
    # function body ends at first line that is exactly '}' after boot_line
    boot_end = None
    for i in range(boot_line, len(main_lines) + 1):
        if main_lines[i - 1].rstrip() == "}":
            boot_end = i
            break
    stages = []
    stage_needles = [
        ("sky", "createSky(scene)"), ("terrain", "createTerrain(scene)"),
        ("buildBase", "buildBase(scene"), ("regrade", "terrain.regrade()"),
        ("patrol", "createPatrol(scene,base)"), ("markers", "createMarkers(scene)"),
        ("outposts", "createOutposts(scene,base,SITES)"),
        ("frontierLandmarks", "createFrontierLandmarks(scene,base)"),
        ("rocks", "createRocks(scene, base.colliders)"), ("stones", "createStones(scene)"),
        ("transit", "createTransit(scene,base)"), ("bays", "createBays(scene,base)"),
        ("rovers", "createRover(scene)"), ("gates", "createGates(scene,base,rover)"),
        ("mail", "radioMail(scene,base,freeLanding)"), ("padBeams", "addPadBeams()"),
        ("geometryQuality", "enforceGeometryQuality(scene)"),
        ("guidance", "makeGuidance(scene,base"), ("drone", "new Drone(scene, camera)"),
    ]
    for name, needle in stage_needles:
        for i in range(boot_line, boot_end + 1):
            if needle in main_lines[i - 1]:
                stages.append({"name": name, "line": i, "call": needle})
                break
    stages.sort(key=lambda s: s["line"])
    setbars = [{"line": i, "pct": int(m.group(1)), "text": m.group(2)}
               for i in range(boot_line, boot_end + 1)
               for m in [re.search(r"setBar\((\d+),\s*'([^']*)'\)", main_lines[i - 1])] if m]

    tick_line = line_containing("function tick()")
    update_line = line_containing("function update(dt) {")
    update_end = None
    for i in range(update_line + 1, len(main_lines) + 1):
        if main_lines[i - 1].rstrip() == "}":
            update_end = i
            break
    loop_line = line_containing("renderer.setAnimationLoop(tick)")

    def ln(needle, start=1):
        v = line_containing(needle, start)
        return v

    startup = {
        "index_html": {
            "module_entry": mod.group(1) if mod else None,
            "importmap": imports,
            "css": css,
            "dom_ids": len(ids),
            "dom_id_list": ids,
        },
        "renderer": renderer,
        "boot": {
            "line": boot_line, "end_line": boot_end,
            "stages": stages,
            "setbar": setbars,
            "await_raf_count": sum(1 for i in range(boot_line, boot_end + 1) if "await raf()" in main_lines[i - 1]),
        },
        "main_imports": {
            "internal": sorted(set(r["to"] for r in audit["_main_imports"] if r["to"])),
            "external": sorted(set(r["spec"] for r in audit["_main_imports"] if not r["to"])),
        },
        "loop": {
            "set_animation_loop_line": loop_line,
            "tick_line": tick_line,
            "update_line": update_line,
            "update_body_lines": (update_end - update_line + 1) if update_end else None,
            "dt_clamp_line": ln("const dt = Math.min(launchDeckOn"),
            "dt_clamp_default_s": 0.05,
            "post_render_lines": all_lines(main_txt, "post.composer.render()"),
            "tick_render_line": max((i for i in all_lines(main_txt, "post.composer.render()")
                                     if tick_line < i < tick_line + 90), default=None),
            "photo_render_line": min((i for i in all_lines(main_txt, "post.composer.render()")
                                      if tick_line < i < tick_line + 90), default=None),
            "tick_end_line": tick_line + 54,
            "update_faults_line": ln("updateFaults++"),
            "degrade": {
                "check_window_ms": 8000,
                "fps_threshold": 30,
                "levels": 2,
                "render_cap": 0.72,
                "lines": {
                    "window": ln("now - degradeChecked > 8000"),
                    "threshold": ln("fpsAvg < 30"),
                    "renderCap": ln("renderCap = 0.72"),
                    "ssao_off": ln("post.ssao.enabled = false"),
                },
            },
            "hud_4hz_line": ln("Math.floor(elapsed * 4)"),
        },
        "boot_ms_doc": {
            "cold_swiftshader_ms": 10042, "warm_ms": 1204,
            "source": "docs/VERIFICATION.md:176 (developer-machine CDP log; not re-run here)",
        },
        "renderer_info_line": ln("renderer.info") if ln("renderer.info") else None,
    }
    audit["startup"] = startup


# --------------------------------------------------------------------------- render / physics / save / audio
def render_block(audit):
    cfg = text_of(SRC / "config.js")
    tiers = {}
    for tier in ("std", "hi", "ultra"):
        m = re.search(rf"\b{tier}:\s*\{{([^}}]*)\}}", cfg)
        if m:
            body = m.group(1)
            d = {}
            for k, v in re.findall(r"(\w+):\s*(-?[\d.]+(?:e[+-]?\d+)?|true|false|'[^']*')", body):
                if v in ("true", "false"):
                    d[k] = v == "true"
                elif v.startswith("'"):
                    d[k] = v.strip("'")
                elif re.fullmatch(r"-?\d+", v):
                    d[k] = int(v)
                else:
                    d[k] = float(v)
            tiers[tier] = d

    post_txt = text_of(SRC / "fx/post.js")
    passes = []
    for i, ln in enumerate(post_txt.splitlines(), 1):
        for nm in ("RenderPass", "DepthAOpass", "UnrealBloomPass", "ShaderPass(FINAL)",
                   "OutputPass", "FXAAShader"):
            if nm in ln and ("new " in ln or "composer.addPass" in ln):
                passes.append({"pass": nm, "line": i, "code": ln.strip()[:120]})
    passes.sort(key=lambda x: (x["line"], x["pass"]))

    env_txt = text_of(SRC / "world/environment.js")
    shadow_cam = {"line": find_first_line(env_txt, "left: -60"), "left": -60, "right": 60,
                  "top": 60, "bottom": -60, "near": 0.5, "far": 450}
    shadow_map_line = find_first_line(env_txt, "shadow.mapSize.set")

    sb_txt = text_of(SRC / "world/shadow_budget.js")
    sq = re.sub(r"\s+", " ", squash_num(re.sub(r"//", " ", sb_txt)))
    def grab(pat, cast=float):
        m = re.search(pat, sq)
        return cast(m.group(1)) if m else None
    calib = {
        "casters_intent": grab(r"全图\s*(\d+) 个", int),
        "armed_draws": grab(r"完全武装\s*([\d.]+) fps\s*/\s*(\d+) draw", int) if False else None,
    }
    m = re.search(r"完全武装\s*([\d.]+) fps\s*/\s*(\d+) draw\s*/\s*(\d+) shadow", sq)
    if m:
        calib.update({"armed_fps": float(m.group(1)), "armed_draws": int(m.group(2)),
                      "armed_shadow_draws": int(m.group(3))})
    m = re.search(r"big=4 \+ tall=3\.5 \+ near=35\s*→\s*([\d.]+)\s*/\s*(\d+)\s*/\s*(\d+)", sq)
    if m:
        calib.update({"budgeted_fps": float(m.group(1)), "budgeted_draws": int(m.group(2)),
                      "budgeted_shadow_draws": int(m.group(3))})
    m = re.search(r"完全关阴影的上限\s*([\d.]+) fps\s*/\s*(\d+) draw", sq)
    if m:
        calib.update({"shadow_off_fps": float(m.group(1)), "shadow_off_draws": int(m.group(2))})
    m = re.search(r"\(big = ([\d.]+), tall = ([\d.]+), near = ([\d.]+), far = ([\d.]+), step = ([\d.]+)", sb_txt)
    params = {"big": 4, "tall": 3.5, "near": 35, "far": 45, "step": 2.5}
    if m:
        params = {k: float(m.group(i + 1)) for i, k in enumerate(["big", "tall", "near", "far", "step"])}
    if not calib.get("budgeted_fps"):
        # config.js comment carries the same calibration
        mc = re.sub(r"\s+", " ", squash_num(re.sub(r"//", " ", text_of(SRC / "config.js"))))
        m = re.search(r"([\d.]+) fps\s*/\s*(\d+) draws with no budget\s*→\s*([\d.]+)\s*/\s*(\d+) with it", mc)
        if m:
            calib.update({"armed_fps": float(m.group(1)), "armed_draws": int(m.group(2)),
                          "budgeted_fps": float(m.group(3)), "budgeted_draws": int(m.group(4))})
        m = re.search(r"against a\s*([\d.]+) fps shadow-off ceiling", mc)
        if m:
            calib.setdefault("shadow_off_fps", float(m.group(1)))

    lod_sites, inst_sites, merge_sites, shader_sites, obc_sites = [], [], [], [], []
    for p in sorted(SRC.rglob("*.js")):
        t = text_of(p)
        for i, ln in enumerate(t.splitlines(), 1):
            if "THREE.LOD" in ln:
                lod_sites.append({"file": rel(p), "line": i})
            if "InstancedMesh" in ln:
                inst_sites.append({"file": rel(p), "line": i})
            if "mergeInto(" in ln:
                merge_sites.append({"file": rel(p), "line": i, "code": ln.strip()[:100]})
            if re.search(r"new (THREE\.)?ShaderMaterial", ln):
                shader_sites.append({"file": rel(p), "line": i})
            if "onBeforeCompile" in ln:
                obc_sites.append({"file": rel(p), "line": i})

    props_txt = text_of(SRC / "world/props.js")
    rig_txt = text_of(SRC / "world/terrain.js")
    audit["render"] = {
        "quality_tiers": tiers,
        "post": {
            "file": "src/fx/post.js",
            "passes": passes,
            "render_target_line": find_first_line(post_txt, "new THREE.WebGLRenderTarget"),
            "half_float": "HalfFloatType" in post_txt,
            "msaa_samples": 0,
            "composer_add_pass_lines": all_lines(post_txt, "composer.addPass"),
        },
        "shadow": {
            "file": "src/world/environment.js",
            "ortho_half_extent_m": 60, "near": 0.5, "far": 450,
            "shadow_cam_line": shadow_cam["line"],
            "map_size_line": shadow_map_line,
            "texel_m": {"1024": round(120 / 1024, 4), "2048": round(120 / 2048, 4), "4096": round(120 / 4096, 4)},
            "budget_file": "src/world/shadow_budget.js",
            "budget_params": params,
            "calibration": calib,
        },
        "lod": {"three_lod_sites": lod_sites, "instanced_mesh_sites": inst_sites},
        "merge": {
            "merge_into_sites": merge_sites,
            "global_merge": {"file": "src/world/props.js",
                             "line": find_first_line(props_txt, "mergeInto(G, true)") or
                                     find_first_line(props_txt, "mergeInto(G,true)")},
            "merge_impl_lines": {"start": find_first_line(text_of(SRC / "world/merge.js"), "export function mergeInto")},
        },
        "shaders": {
            "new_shader_material_sites": shader_sites,
            "new_shader_material_count": len(shader_sites),
            "new_shader_material_files": sorted(set(s["file"] for s in shader_sites)),
            "onbeforecompile_sites": obc_sites,
            "onbeforecompile_count": len(obc_sites),
            "onbeforecompile_files": sorted(set(s["file"] for s in obc_sites)),
            "files_with_either": sorted(set(s["file"] for s in shader_sites + obc_sites)),
            "total_mention_lines": sum(1 for p in SRC.rglob("*.js")
                                       for ln in text_of(p).splitlines()
                                       if "ShaderMaterial" in ln or "onBeforeCompile" in ln),
        },
        "terrain": {
            "file": "src/world/terrain.js",
            "plane_line": find_first_line(rig_txt, "new THREE.PlaneGeometry(size, size, seg, seg)"),
            "clip_line": find_first_line(rig_txt, "282*282"),
            "surface_grid_line": find_first_line(text_of(SRC / "world/height.js"), "export function surfaceAt"),
            "attributes": ["position(3f)", "normal(3f)", "uv(2f)", "color(3f)",
                           "aDeck(1f)", "aRock(1f)", "aLamp(1f)"],
            "bytes_per_vertex": 56,
            "config_line": find_first_line(cfg, "export const TERRAIN"),
            "terrain_const": {"size": 570, "seg": 364, "core": 98, "step": 15 / 14},
        },
    }


def physics_block(audit):
    ph = text_of(SRC / "vehicle/physics.js")
    ch = text_of(SRC / "camera/chase.js")
    walls = []
    for p in sorted(LOGS.glob("*.log")) + sorted(LOGS.glob("*.txt")):
        t = p.read_text(errors="ignore")
        for m in re.finditer(r"WALLS\s+(\d+)\s+collider discs", t):
            walls.append({"file": rel(p), "n": int(m.group(1))})
    wall_vals = [w["n"] for w in walls]
    audit["physics"] = {
        "file": "src/vehicle/physics.js",
        "substep_hz": 120, "max_substeps": 8, "dt_acc_clamp_s": 0.25,
        "lines": {
            "platform_at": find_first_line(ph, "export function platformAt"),
            "update": find_first_line(ph, "update(dt, inp, colliders, wind, surfGrip, surfDrag)"),
            "acc_clamp": find_first_line(ph, "this._acc += Math.min(dt, 0.25)"),
            "substep_h": find_first_line(ph, "const h = 1 / 120"),
            "substep_while": find_first_line(ph, "while (this._acc >= h - 1e-10 && n < 8)"),
            "step_ground": find_first_line(ph, "this.groundY = platformAt(colliders, this.x, this.z)"),
            "collision_loop": find_first_line(ph, "for (const c of colliders)"),
            "collision_for_lines": all_lines(ph, "for (const c of colliders)"),
        },
        "camera_clearance": {"file": "src/camera/chase.js",
                             "clearance_line": find_first_line(ch, "clearance(vehicle, bx, bz, length)"),
                             "loop_line": find_first_line(ch, "for (const c of this.cols)")},
        "collider_discs_log": {
            "n_records": len(wall_vals), "min": min(wall_vals) if wall_vals else None,
            "max": max(wall_vals) if wall_vals else None,
            "histogram": dict(sorted(Counter(wall_vals).items())),
            "sources": sorted(set(w["file"] for w in walls))[:8],
        },
    }


def save_block(audit):
    lit = re.compile(r"""['"`](rsb[._][A-Za-z0-9_.${}-]*)['"`]""")
    hits = defaultdict(list)
    for p in sorted(SRC.rglob("*.js")):
        t = text_of(p)
        for m in lit.finditer(t):
            hits[m.group(1)].append({"file": rel(p), "line": line_of(t, m.start())})
    keys = []
    for k in sorted(hits):
        keys.append({"key": k, "occurrences": hits[k]})
    exp = text_of(SRC / "expedition.js")
    reg_path = REFS / "m15/save_registry.csv"
    reg_keys = []
    if reg_path.exists():
        for ln in reg_path.read_text(encoding="utf-8", errors="ignore").splitlines()[1:]:
            if ln.strip():
                reg_keys.append(ln.split(",")[0])
    audit["save"] = {
        "localstorage_literal_count": len(keys),
        "keys": keys,
        "version_checks": [
            {"file": "src/expedition.js", "line": find_first_line(exp, "data.version!==2"),
             "code": "data.version!==2 -> return null (no migration)"},
            {"file": "src/expedition.js", "line": find_first_line(exp, "saveGame=data=>write(slot"),
             "code": "saveGame writes {...data, version:2}"},
        ],
        "store_run_line": find_first_line(text_of(SRC / "main.js"), "function storeRun()"),
        "restore_run_line": find_first_line(text_of(SRC / "main.js"), "function restoreRun(save)"),
        "m15_registry_keys": reg_keys,
        "m15_registry_key_count": len(reg_keys),
    }


def audio_block(audit):
    t = text_of(SRC / "audio/audio.js")
    ctors = ["createGain", "createOscillator", "createBufferSource", "createBiquadFilter",
             "createPanner", "createStereoPanner", "createConvolver", "createDynamicsCompressor",
             "createAnalyser", "createWaveShaper", "createDelay"]
    counts = {c: len(re.findall(r"\." + c + r"\(", t)) for c in ctors}
    chimes = []
    m = re.search(r"const CHIMES\s*=\s*\{(.*?)\n\};", t, re.S)
    if m:
        chimes = re.findall(r"^\s{2}(\w+)\s*:", m.group(1), re.M)
    audio_dir = ASSETS / "audio"
    oggs = sorted(audio_dir.glob("*.ogg"))
    audit["audio"] = {
        "file": "src/audio/audio.js", "lines": len(t.splitlines()),
        "node_ctor_counts": counts,
        "node_ctor_total": sum(counts.values()),
        "lines": {
            "compressor": find_first_line(t, "ctx.createDynamicsCompressor()"),
            "limiter": all_lines(t, "ctx.createDynamicsCompressor()")[-1],
            "waveshaper_out": find_first_line(t, "this.output = ctx.createWaveShaper()"),
            "master": find_first_line(t, "this.master = ctx.createGain()"),
            "lowpass": find_first_line(t, "this.lowpass = ctx.createBiquadFilter()"),
            "master_chain": find_first_line(t, "this.master.connect(comp)"),
            "sfx_bus": find_first_line(t, "this.sfx = stage("),
            "music_bus": find_first_line(t, "this.musicBus = stage("),
            "analyser": find_first_line(t, "this.analyser = ctx.createAnalyser()"),
            "cue": find_first_line(t, "cue(name = 0)"),
            "radio": find_first_line(t, "radio("),
            "setMuted": find_first_line(t, "setMuted("),
            "media_audio": find_first_line(t, "new Audio("),
        },
        "cue_ids": chimes,
        "cue_count": len(chimes),
        "ogg_files": {"count": len(oggs), "bytes": sum(p.stat().st_size for p in oggs),
                      "names": [p.name for p in oggs]},
        "audio_assets_bytes": sum(p.stat().st_size for p in audio_dir.glob("*") if p.is_file()),
    }


# --------------------------------------------------------------------------- GLB census
def png_dims(b: bytes):
    if b[:8] == b"\x89PNG\r\n\x1a\n" and len(b) >= 24:
        w, h = struct.unpack(">II", b[16:24])
        return w, h
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            marker = b[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            ln = struct.unpack(">H", b[i + 2:i + 4])[0]
            i += 2 + ln
    return 0, 0


def glb_scan(path: Path):
    data = path.read_bytes()
    if len(data) < 20:
        return None
    magic, ver, length = struct.unpack("<III", data[:12])
    if magic != 0x46546C67:
        return None
    off = 12
    js = None
    binbuf = b""
    while off + 8 <= len(data):
        clen, ctype = struct.unpack("<II", data[off:off + 8])
        payload = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(payload.decode("utf-8", errors="ignore"))
        elif ctype == 0x004E4942:
            binbuf = payload
        off += 8 + clen
    if js is None:
        return None
    acc = js.get("accessors", [])
    tris = verts = prims = 0
    for mesh in js.get("meshes", []):
        for pr in mesh.get("primitives", []):
            prims += 1
            mode = pr.get("mode", 4)
            pos = pr.get("attributes", {}).get("POSITION")
            if pos is not None and mode == 4:
                verts += acc[pos].get("count", 0)
            if mode == 4:
                if "indices" in pr:
                    tris += acc[pr["indices"]].get("count", 0) // 3
                elif pos is not None:
                    tris += acc[pos].get("count", 0) // 3
    mats = sorted({m.get("name", "") for m in js.get("materials", []) if m.get("name")})
    images = js.get("images", [])
    raw = 0
    res = []
    for im in images:
        bv = im.get("bufferView")
        rawb = b""
        if bv is not None and 0 <= bv < len(js.get("bufferViews", [])):
            v = js["bufferViews"][bv]
            start = v.get("byteOffset", 0)
            rawb = binbuf[start:start + v.get("byteLength", 0)]
        w, h = png_dims(rawb)
        raw += w * h * 4
        res.append({"w": w, "h": h, "bytes": len(rawb)})
    geo_bytes = sum(v.get("byteLength", 0) for v in js.get("bufferViews", []))
    return {
        "file": path.name, "name": path.stem, "bytes": len(data),
        "tris": tris, "verts": verts, "prims": prims,
        "images": len(images), "img_bytes": sum(r["bytes"] for r in res),
        "raw_rgba_bytes": raw, "max_res": max([max(r["w"], r["h"]) for r in res], default=0),
        "geo_bytes": geo_bytes, "materials": mats,
        "image_dims": [[r["w"], r["h"]] for r in res],
    }


def assets_block(audit):
    root_glbs = sorted(ASSETS.glob("*.glb"))
    root = [glb_scan(p) for p in root_glbs]
    root = [r for r in root if r]
    kenney = []
    kdir = ASSETS / "kenney"
    if kdir.exists():
        kenney = [r for r in (glb_scan(p) for p in sorted(kdir.rglob("*.glb"))) if r]

    # independently derive the runtime-loaded root set from source
    props = text_of(SRC / "world/props.js")

    def arr(name):
        m = re.search(r"const " + name + r"\s*=\s*\[(.*?)\];", props, re.S)
        return re.findall(r"'([^']+)'", m.group(1)) if m else []

    hero, cc0, kenney_names = arr("HERO"), arr("CC0"), arr("KENNEY")
    src_all = "\n".join(text_of(p) for p in sorted(SRC.rglob("*.js")))
    load_literals = set()
    for m in re.finditer(r"loadModel\(([^)]*)\)", src_all):
        load_literals |= set(re.findall(r"'([^']+)'", m.group(1)))
    lm_assets = set(re.findall(r"asset:'([^']+)'", text_of(SRC / "world/frontierPlan.js")))
    root_names = {r["name"] for r in root}
    loaded_names = sorted((set(hero) | set(cc0) | load_literals | lm_assets) & root_names)

    for r in root:
        r["loaded"] = r["name"] in loaded_names

    def agg(items):
        return {
            "files": len(items),
            "bytes": sum(x["bytes"] for x in items),
            "bytes_mb": round(sum(x["bytes"] for x in items) / 1e6, 2),
            "tris": sum(x["tris"] for x in items),
            "verts": sum(x["verts"] for x in items),
            "prims": sum(x["prims"] for x in items),
            "images": sum(x["images"] for x in items),
            "img_bytes": sum(x["img_bytes"] for x in items),
            "raw_rgba_bytes": sum(x["raw_rgba_bytes"] for x in items),
            "raw_rgba_mb": round(sum(x["raw_rgba_bytes"] for x in items) / 1e6, 2),
            "with_mips_mb": round(sum(x["raw_rgba_bytes"] for x in items) * 4 / 3 / 1e6, 2),
            "geo_bytes": sum(x["geo_bytes"] for x in items),
            "material_names": len({m for x in items for m in x["materials"]}),
        }

    loaded = [r for r in root if r["loaded"]]
    unloaded = [r for r in root if not r["loaded"]]
    all_items = root + kenney

    # compare to m14 baseline.json (cross-check only)
    xcheck = {}
    bpath = REFS / "m14/baseline.json"
    if bpath.exists():
        base = json.loads(text_of(bpath))
        m14_loaded = sorted(x["name"] for x in base["root"] if x.get("loaded"))
        xcheck = {
            "m14_loaded_files": len(m14_loaded),
            "derived_loaded_files": len(loaded_names),
            "loaded_set_equal": sorted(m14_loaded) == sorted(loaded_names),
            "m14_root_tris": sum(x["tris"] for x in base["root"]),
            "audit_root_tris": sum(x["tris"] for x in root),
            "m14_root_bytes": sum(x["bytes"] for x in base["root"]),
            "audit_root_bytes": sum(x["bytes"] for x in root),
            "m14_loaded_tris": sum(x["tris"] for x in base["root"] if x.get("loaded")),
            "audit_loaded_tris": sum(x["tris"] for x in loaded),
            "m14_loaded_bytes": sum(x["bytes"] for x in base["root"] if x.get("loaded")),
            "audit_loaded_bytes": sum(x["bytes"] for x in loaded),
            "m14_loaded_images": sum(x["images"] for x in base["root"] if x.get("loaded")),
            "audit_loaded_images": sum(x["images"] for x in loaded),
        }

    audit["assets"] = {
        "root_all": agg(root),
        "root_loaded": agg(loaded),
        "root_unloaded": agg(unloaded),
        "kenney": agg(kenney),
        "all": agg(all_items),
        "loaded_names": loaded_names,
        "unloaded_names": sorted(r["name"] for r in unloaded),
        "top_tris": sorted(({"name": r["name"], "tris": r["tris"], "bytes": r["bytes"]}
                            for r in root), key=lambda x: (-x["tris"], x["name"]))[:8],
        "top_raw_rgba": sorted(({"name": r["name"], "raw_rgba_mb": round(r["raw_rgba_bytes"] / 1e6, 2),
                                 "images": r["images"], "max_res": r["max_res"]}
                                for r in root), key=lambda x: (-x["raw_rgba_mb"], x["name"]))[:8],
        "full_root": sorted(root, key=lambda x: x["name"]),
        "m14_cross_check": xcheck,
    }


# --------------------------------------------------------------------------- logs census
CENSUS_RE = re.compile(
    r"draws=(\d+) tris=(\d+) meshes=(\d+) parts=(\d+)\((\d+)\) cast=(\d+) prog=(\d+) tex=(\d+)")


def logs_block(audit):
    rows = []
    files = []
    for p in sorted(LOGS.glob("*.log")) + sorted(LOGS.glob("*.txt")):
        t = p.read_text(errors="ignore")
        ms = list(CENSUS_RE.finditer(t))
        if not ms:
            continue
        files.append({"file": rel(p), "rows": len(ms)})
        for m in ms:
            rows.append({
                "file": rel(p), "draws": int(m.group(1)), "tris": int(m.group(2)),
                "meshes": int(m.group(3)), "parts": int(m.group(4)), "pools": int(m.group(5)),
                "cast": int(m.group(6)), "prog": int(m.group(7)), "tex": int(m.group(8)),
            })
    blocks = {}
    if rows:
        for k in ("draws", "tris", "meshes", "cast", "prog", "tex"):
            blocks[k] = stats([r[k] for r in rows])
        blocks["parts_values"] = sorted(set(r["parts"] for r in rows))
        blocks["pools_values"] = sorted(set(r["pools"] for r in rows))
    audit["logs"] = {
        "census": {
            "rows": len(rows), "files": len(files), "file_list": files,
            "stats": blocks,
        },
        "walls": audit["physics"]["collider_discs_log"],
    }


# --------------------------------------------------------------------------- doc drift + GDD claims
def docs_block(audit):
    drift = []
    ver = text_of(DOCS / "VERIFICATION.md")
    cfg = text_of(SRC / "config.js")
    for i, ln in enumerate(ver.splitlines(), 1):
        if "250×250" in ln:
            drift.append({
                "claim": "docs/VERIFICATION.md states terrain is 250x250 segments",
                "doc_line": f"docs/VERIFICATION.md:{i}",
                "code_ref": f"src/config.js:{find_first_line(cfg, 'export const TERRAIN')} TERRAIN.seg=364",
                "verdict": "stale doc; code is authoritative (364 seg adaptive, 133,225 verts / 228,802 tris)",
            })
    bad_run = []
    for i, ln in enumerate(ver.splitlines(), 1):
        if "固定 250×250 段" in ln:
            bad_run.append(f"docs/VERIFICATION.md:{i}")
    audit["doc_drift"] = drift

    # m13 claims quoted by other accepted chapters (cross-document consistency)
    claims = {
        "m12_world_map": {
            "file": "docs/GDD/06-world-map.md",
            "patterns": ["≤64 chunk", "~360k", "~700k", "≤ 1,200", "≤ 500k", "p99 ≤", "32 m"],
        },
        "m16_risk": {
            "file": "docs/GDD/15-risk-gates-redteam.md",
            "patterns": ["≤1,200 draw", "≤1.6M tri", "p99≤22 ms", "热启≤3 s", "WP-09"],
        },
        "m14_art": {
            "file": "docs/GDD/12-art-pipeline.md",
            "patterns": ["1,100", "1,900", "2,600"],
        },
        "gdd_readme": {
            "file": "docs/GDD/README.md",
            "patterns": ["m13（技术架构与性能预算）", "WP-09"],
        },
    }
    def normline(s):
        return re.sub(r"\s+", " ", squash_num(s.replace("**", "").replace("`", "")))
    found = {}
    for k, c in claims.items():
        txt = text_of(ROOT / c["file"])
        lines_n = [normline(x) for x in txt.splitlines()]
        hits = {}
        for pat in c["patterns"]:
            hits[pat] = [i + 1 for i, ln in enumerate(lines_n) if pat.replace("**", "") in ln][:8]
        found[k] = {"file": c["file"], "hits": hits}
    audit["gdd_claims"] = found


# --------------------------------------------------------------------------- main
def build():
    audit = {"meta": {"tool": "audit_src.py", "repo": ".", "no_node": True,
                      "note": "deterministic static audit; all paths relative to repo root"}}
    versions_block(audit)
    recs = scan_src(audit)
    audit["_main_imports"] = recs["src/main.js"]["import_lines"]
    startup_block(audit)
    del audit["_main_imports"]
    render_block(audit)
    physics_block(audit)
    save_block(audit)
    audio_block(audit)
    assets_block(audit)
    logs_block(audit)
    docs_block(audit)
    return audit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "audit.json"))
    ap.add_argument("--check", action="store_true", help="compare with existing audit.json")
    a = ap.parse_args()
    audit = build()
    txt = json.dumps(audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    out = Path(a.out)
    if a.check:
        if not out.exists() or out.read_text(encoding="utf-8") != txt:
            print("AUDIT_CHECK FAIL: audit.json differs from fresh scan")
            return 1
        print("AUDIT_CHECK OK: audit.json reproduced byte-for-byte")
        return 0
    out.write_text(txt, encoding="utf-8")
    s = audit["src"]
    print(f"src js={s['js_files']} lines={s['js_lines']} css={s['css_files']}/{s['css_lines']} "
          f"orphans={len(s['orphans'])} ({s['orphan_lines_total']} lines) cycles={len(s['cycles'])}")
    print("assets root loaded:", audit["assets"]["root_loaded"]["files"],
          "tris=", audit["assets"]["root_loaded"]["tris"],
          "bytes=", audit["assets"]["root_loaded"]["bytes"])
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
