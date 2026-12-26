#!/usr/bin/env python3
"""selftest_fixture.py — build synthetic swarm fixtures for out/selftest.mjs (Round 11).

Creates a self-consistent 'valid' swarm tree (m1..m11 JS deliverables satisfying the R10->R11
contract, m12 synthetic mega_festival_kit.glb with 3 closed box nodes, m13 14 base11 PNGs +
stats + manifest + shot11 tool, m14 TUNING-R11.md + selftest.mjs, m16 static_scan/qa11
artefacts), a 'missing' tree (empty member dirs) and a 'broken' tree (valid + targeted
contract violations). Deterministic; used only by selftest.mjs.
Usage: python3 selftest_fixture.py <out_dir> [valid|missing|broken]
"""
import hashlib, json, os, re, shutil, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MYDIR = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(MYDIR, "..", "..", ".."))
BASE = json.load(open(os.path.join(HERE, "baseline_r10_contract.json"), encoding="utf8"))
ARCH = os.path.join(REPO, "docs", "g0a-refs", "round10", "modules")
KIT_NODES = ["mortar_pod", "lantern_rig", "stage_sign"]


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8") as f:
        f.write(text)


def wb(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def r10_module(name):
    p = os.path.join(ARCH, name)
    if not os.path.isfile(p):
        raise SystemExit("archived R10 module missing: %s" % p)
    return open(p, encoding="utf8").read()


def selftest_stub(mem, extra=None):
    obj = {"ok": True, "fixture": mem, "checks": 1}
    if extra:
        obj.update(extra)
    return "console.log(JSON.stringify(%s)); process.exit(0);\n" % json.dumps(obj)


# ── JS deliverables (synthetic / patched R10 modules) ──────────────────────────────────────────
def env_js():
    src = r10_module("environment.js")
    old = ("    this.tune = {\n"
           "      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
           "      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
           "    };")
    new = ("    this.tune = {\n"
           "      nightHemi: 1, nightAmb: 1, fillScale: 1, fogScale: 1, fogColorMul: 1,\n"
           "      nightKeyWarm: 0, nightFillWarm: 0, stormLift: 1,\n"
           "      fogTopGrad: 0, topBandDim: 1,\n"
           "    };")
    assert old in src, "environment.js tune anchor not found"
    return src.replace(old, new, 1)


def megacity_js():
    src = r10_module("megacity.js")
    old = "  return { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose, materialGroups, anchors, showMounts: allMounts };"
    new = ("  const tune = { windows: 1, ads: 1, neon: 1, cyan: 1, magenta: 1, amber: 1, white: 1, red: 1 };\n"
           "  return { group, assets, instances, missing, droppedSkyline, update, stats, materials, plan, layout, dispose, materialGroups, anchors, showMounts: allMounts, tune };")
    assert old in src, "megacity.js return anchor not found"
    src = src.replace(old, new, 1)
    src += ("\nexport const MEGACITY_NIGHT_BUDGET = Object.freeze({ windows: 1, ads: 1, neon_cyan: 1, "
            "neon_magenta: 1, neon_amber: 1, neon_white: 1, neon_red: 1 });\n")
    return src


def night_audio_js():
    src = r10_module("night_audio.js")
    src += ("\nexport const NIGHT_AUDIO_BURST_CUES = Object.freeze(['burst', 'crackle', 'pop']);\n")
    return src


def night_show_js():
    return r"""// fixture night_show.js — R11 valid stub (fireworks director + burst cue)
export const NIGHT_SHOW_TIMING = Object.freeze({
  period: 120, duration: 28, startAt: 8, nightMin: 0.3, hitPeriod: 1.5, release: 1.4,
  maxGain: 0.9, pre: 3, programs: 3,
});
export const NIGHT_SHOW_PHASES = Object.freeze([0, 0.2, 0.45, 0.7, 1]);
export const NIGHT_SHOW_GAINS = Object.freeze({ maxGain: 0.9 });
export const NIGHT_SHOW_PROGRAMS = Object.freeze(['A', 'B', 'C']);
export const NIGHT_SHOW_PROGRAM_IDS = Object.freeze(['A', 'B', 'C']);
export const NIGHT_SHOW_PROGRAM_KEYS = Object.freeze(['neon_cyan', 'neon_magenta', 'neon_white']);
export const NIGHT_SHOW_BURST_SCHEDULE = Object.freeze([[4, 0], [9, 1], [14, 2], [19, 1], [24, 0]]);

export function createNightShow(opts = {}) {
  const { megacity, sky, skyHolo, neonLife, showBeams, wetGround, audio, env, fireworks } = opts || {};
  const counts = { enabled: 0, active: 0, phase: -1, level: 0, shows: 0, cues: 0, bursts: 0, program: 0, pre: 0 };
  const uniforms = { uShow: { value: 0 }, uLevel: { value: 0 } };
  const state = { active: false, phase: -1, level: 0, t: 0, cycle: 0, program: 0, pre: 0 };
  let on = false, t = 0, cycle = 0, prog = 0, nextBurst = 0.6, lastElapsed = 0;

  function parseProg(p) {
    if (p === undefined || p === null) return -1;
    if (typeof p === 'number') return ((p % 3) + 3) % 3;
    const s = String(p).toUpperCase();
    if (s === 'A' || s === 'CYAN') return 0;
    if (s === 'B' || s === 'MAGENTA') return 1;
    if (s === 'C' || s === 'WHITE') return 2;
    return -1;
  }
  function setEnabled(b) { on = !!b; counts.enabled = on ? 1 : 0; }
  function emit(kind, program) {
    if (audio && typeof audio.showCue === 'function') { audio.showCue(kind, program); counts.cues++; }
  }
  function trigger(p) {
    const k = parseProg(p);
    if (k >= 0) prog = k;
    state.active = true; state.phase = 0; state.t = 0; state.program = prog; state.pre = 0;
    t = 0; nextBurst = 0.6; counts.shows++;
    emit('start', prog);
  }
  function update(dt, elapsed, st) {
    const nightF = st && typeof st.nightF === 'number' ? st.nightF : 0;
    const step = dt > 0 ? dt : 0.016;
    lastElapsed = elapsed;
    if (state.active) {
      t += step; state.t = t;
      state.phase = Math.min(1, t / NIGHT_SHOW_TIMING.duration);
      state.level = nightF > 0.05 ? Math.min(1, t / 6) * (1 - Math.max(0, (t - 20) / 8)) : 0;
      if (t >= NIGHT_SHOW_TIMING.duration) {
        emit('end', prog);
        state.active = false; state.phase = -1; state.level = 0; state.t = 0; t = 0;
      }
    } else {
      t = 0; state.t = 0; state.phase = -1; state.level = 0;
      const local = ((elapsed % NIGHT_SHOW_TIMING.period) + NIGHT_SHOW_TIMING.period) % NIGHT_SHOW_TIMING.period;
      const until = NIGHT_SHOW_TIMING.startAt - local;
      if (until > 0 && until <= NIGHT_SHOW_TIMING.pre) { state.pre = until; state.program = cycle % 3; }
      else state.pre = 0;
      if (local >= NIGHT_SHOW_TIMING.startAt && local < NIGHT_SHOW_TIMING.startAt + 0.06) {
        prog = cycle % 3; cycle++; trigger(prog);
      }
    }
    state.cycle = cycle;
    const a = [state.level, state.phase, state.program, state.pre];
    if (showBeams && typeof showBeams.setShow === 'function') showBeams.setShow(...a);
    if (wetGround && typeof wetGround.setShow === 'function') wetGround.setShow(...a);
    if (neonLife && typeof neonLife.setShow === 'function') neonLife.setShow(...a);
    if (skyHolo && typeof skyHolo.setShow === 'function') skyHolo.setShow(...a);
    if (megacity && typeof megacity.setShow === 'function') megacity.setShow(...a);
    if (sky && sky.mat && sky.mat.uniforms && sky.mat.uniforms.uShow) sky.mat.uniforms.uShow.value = state.level;
    if (env) { env.show = state.level; env.program = state.program; env.pre = state.pre; env.showPhase = state.phase; }
    if (fireworks) {
      if (typeof fireworks.setShow === 'function') fireworks.setShow(state.level, state.phase, state.program, state.pre);
      if (state.active && t >= nextBurst) {
        emit('burst', state.program);
        counts.bursts++; nextBurst = t + 4.5;
      }
    }
    if (state.active && fireworks && typeof fireworks.update === 'function') fireworks.update(step, lastElapsed, null, st);
    counts.active = state.active ? 1 : 0; counts.phase = state.phase; counts.level = state.level;
    counts.program = state.program; counts.pre = state.pre;
    uniforms.uShow.value = state.level; uniforms.uLevel.value = state.level;
  }
  function dispose() {}
  return {
    update, trigger, setEnabled, counts, get state() { return state; }, timing: NIGHT_SHOW_TIMING,
    programKey: NIGHT_SHOW_PROGRAM_KEYS, groups: {}, dispose,
  };
}
export default createNightShow;
"""


def fireworks_js():
    return r"""// fixture fireworks.js — R11 valid stub (1 draw / 2,400 tris, day hidden, 3 programs)
import * as THREE from 'three';

export const FIREWORKS_BUDGET = Object.freeze({ draws: 1, maxDraws: 1, tris: 2400, maxTris: 2400 });
export const FIREWORKS_PROGRAMS = Object.freeze(['cyan', 'magenta', 'white']);

export function createFireworks(scene, opts = {}) {
  const tune = { intensity: 1, trail: 1, shell: 1, gravity: 1 };
  const counts = { draws: 1, activeDraws: 0, maxDraws: 1, tris: 2400, maxTris: 2400, bursts: 0, particles: 320, program: 0, visible: 0 };
  const uniforms = { uShow: { value: 0 }, uTime: { value: 0 }, uProgram: { value: 0 }, uNight: { value: 0 }, uPR: { value: 1 } };
  const group = new THREE.Group();
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(7200 * 3), 3));
  const trailMat = new THREE.MeshBasicMaterial({ color: 0x7fe6ff, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  const shellMat = new THREE.MeshBasicMaterial({ color: 0xff7fe6, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false });
  const trail = new THREE.Mesh(geo, trailMat);
  const shell = new THREE.Mesh(geo, shellMat);
  group.add(trail, shell);
  group.visible = false;
  if (scene && typeof scene.add === 'function') scene.add(group);
  let level = 0, phase = 0, program = 0, pre = 0;

  function setShow(l, p, prog, pr) {
    if (typeof l === 'number') level = l;
    if (typeof p === 'number') phase = p;
    if (typeof prog === 'number') program = ((prog % 3) + 3) % 3;
    if (typeof pr === 'number') pre = pr;
  }
  function update(dt, elapsed, camera, st) {
    const nightF = st && typeof st.nightF === 'number' ? st.nightF : 0;
    uniforms.uTime.value = elapsed;
    uniforms.uShow.value = level;
    uniforms.uProgram.value = program;
    uniforms.uNight.value = nightF;
    const active = nightF > 0.05 && (level > 0 || pre > 0);
    group.visible = active;
    counts.activeDraws = active ? 1 : 0;
    counts.visible = active ? 1 : 0;
    counts.program = program;
    counts.level = level;
  }
  function setPixelRatio(pr) { uniforms.uPR.value = pr; }
  function resize() {}
  function dispose() { geo.dispose(); trailMat.dispose(); shellMat.dispose(); }
  return { group, update, setShow, setPixelRatio, resize, dispose, counts, tune, uniforms };
}
export default createFireworks;
"""


# ── synthetic GLB (3 closed box nodes) ─────────────────────────────────────────────────────────
def box_glb(nodes):
    """nodes: list of (name, w, h, d, mat_index). Returns GLB bytes with 3 mesh nodes."""
    parts = []
    off = 0
    views = []
    accs = []
    meshes = []
    mats = [
        {"name": "mega_dark", "pbrMetallicRoughness": {"baseColorFactor": [0.09, 0.1, 0.13, 1.0], "metallicFactor": 0.6, "roughnessFactor": 0.5}},
        {"name": "neon_cyan", "emissiveFactor": [0.25, 0.9, 1.0],
         "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 4.0}}},
        {"name": "neon_amber", "emissiveFactor": [1.0, 0.6, 0.2],
         "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 4.0}}},
    ]
    for i, (name, wdt, hgt, dep, mi) in enumerate(nodes):
        hx, hz = wdt / 2.0, dep / 2.0
        pos = [
            (-hx, 0.0, -hz), (hx, 0.0, -hz), (hx, hgt, -hz), (-hx, hgt, -hz),
            (-hx, 0.0, hz), (hx, 0.0, hz), (hx, hgt, hz), (-hx, hgt, hz),
        ]
        tri = [
            0, 2, 1, 0, 3, 2,   # -z
            4, 5, 6, 4, 6, 7,   # +z
            0, 1, 5, 0, 5, 4,   # -y
            3, 6, 2, 3, 7, 6,   # +y
            0, 4, 7, 0, 7, 3,   # -x
            1, 2, 6, 1, 6, 5,   # +x
        ]
        pb = struct.pack("<%df" % (len(pos) * 3), *[c for p in pos for c in p])
        ib = struct.pack("<%dH" % len(tri), *tri)
        views.append({"buffer": 0, "byteOffset": off, "byteLength": len(pb), "target": 34962})
        parts.append(pb); off += len(pb)
        while off % 4:
            parts.append(b"\x00"); off += 1
        views.append({"buffer": 0, "byteOffset": off, "byteLength": len(ib), "target": 34963})
        parts.append(ib); off += len(ib)
        while off % 4:
            parts.append(b"\x00"); off += 1
        accs.append({"bufferView": len(views) - 2, "componentType": 5126, "count": len(pos), "type": "VEC3",
                     "min": [-hx, 0.0, -hz], "max": [hx, hgt, hz]})
        accs.append({"bufferView": len(views) - 1, "componentType": 5123, "count": len(tri), "type": "SCALAR"})
        meshes.append({"name": name, "primitives": [{"attributes": {"POSITION": len(accs) - 2},
                                                    "indices": len(accs) - 1, "material": mi}]})
    binc = b"".join(parts)
    j = {
        "asset": {"version": "2.0", "generator": "rsb-r11-fixture-selftest"},
        "scene": 0,
        "scenes": [{"nodes": list(range(len(nodes)))}],
        "nodes": [{"name": n[0], "mesh": i} for i, n in enumerate(nodes)],
        "meshes": meshes,
        "materials": mats,
        "accessors": accs,
        "bufferViews": views,
        "buffers": [{"byteLength": len(binc)}],
        "extensionsUsed": ["KHR_materials_emissive_strength"],
    }
    jb = json.dumps(j, separators=(",", ":")).encode("utf8")
    while len(jb) % 4:
        jb += b" "
    total = 12 + 8 + len(jb) + 8 + len(binc)
    out = b"glTF" + struct.pack("<II", 2, total)
    out += struct.pack("<II", len(jb), 0x4E4F534A) + jb
    out += struct.pack("<II", len(binc), 0x004E4942) + binc
    return out


# ── PNG (tiny 1280x720 solid-colour PNG) ───────────────────────────────────────────────────────
def png_bytes(width, height, rgb=(8, 12, 20)):
    row = bytes([0]) + bytes(rgb) * width
    raw = row * height

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# ── fixture builders ───────────────────────────────────────────────────────────────────────────
def build_valid(root):
    js = {
        "m1": ("environment.js", env_js()),
        "m2": ("megacity.js", megacity_js()),
        "m3": ("post.js", r10_module("post.js")),
        "m4": ("fireworks.js", fireworks_js()),
        "m5": ("night_show.js", night_show_js()),
        "m6": ("night_audio.js", night_audio_js()),
        "m7": ("sky.js", r10_module("sky.js")),
        "m8": ("sky_holo.js", r10_module("sky_holo.js")),
        "m9": ("wet_ground.js", r10_module("wet_ground.js")),
        "m10": ("neon_life.js", r10_module("neon_life.js")),
        "m11": ("thunder_lightning.js", r10_module("thunder_lightning.js")),
    }
    for mem, (fn, src) in js.items():
        w(os.path.join(root, mem, "out", fn), src)
        w(os.path.join(root, mem, "out", "selftest.mjs"), selftest_stub(mem))

    m12 = os.path.join(root, "m12")
    glb = box_glb([("mortar_pod", 4.0, 3.0, 4.0, 0), ("lantern_rig", 6.0, 5.0, 4.0, 1), ("stage_sign", 8.0, 4.0, 1.6, 2)])
    glb_path = os.path.join(m12, "out", "mega_festival_kit.glb")
    wb(glb_path, glb)
    sha = hashlib.sha256(glb).hexdigest()
    w(os.path.join(m12, "out", "selftest.mjs"), selftest_stub("m12", {"tris": 36}))
    w(os.path.join(m12, "audits", "sha256_run1.txt"), "mega_festival_kit.glb  %s\n" % sha)
    w(os.path.join(m12, "audits", "sha256_run2.txt"), "mega_festival_kit.glb  %s\n" % sha)
    w(os.path.join(m12, "audits", "audit_mega_festival_kit.json"), json.dumps({
        "asset": "mega_festival_kit",
        "totals": {"inverted_closed_shells": 0, "nonmanifold_edges": 0, "degenerate_faces": 0, "boundary_edges": 0},
        "n_floating": 0, "n_intersecting_object_pairs": 0, "n_coplanar_pairs": 0, "n_loose_gap": 0,
    }, indent=1))
    w(os.path.join(m12, "audits", "anchors.json"), json.dumps({
        "asset": "mega_festival_kit",
        "nodes": {n: {"anchors": [{"name": n + "_a0", "x": 0, "y": 0, "z": 0}], "up": "Y", "front": "+Z"}
                  for n in KIT_NODES},
        "recommended_mounts": [
            {"node": "mortar_pod", "host": "stadium", "x": 0, "y": 320, "z": 118, "count": 4},
            {"node": "lantern_rig", "host": "hub_plaza", "x": 0, "y": 24, "z": 0, "count": 2},
            {"node": "stage_sign", "host": "hub_plaza", "x": 40, "y": 18, "z": 30, "count": 1},
        ],
    }, indent=1))
    for i in range(6):
        wb(os.path.join(m12, "previews", "kit_%02d.png" % i), png_bytes(640, 360, (10, 14, 24)))

    m13 = os.path.join(root, "m13")
    w(os.path.join(m13, "scripts", "shot11.mjs"),
      "#!/usr/bin/env node\n// fixture shot11.mjs (R10 shot10 superset: --shot=fireworks, --show-program=B/C)\n"
      "export const SHOTS = ['start','hub','site_n','site_s','site_e','site_w','chase_start','chase_hub',"
      "'dusk_start','day_start','storm_start','show_hub','bolt_start','fireworks'];\n"
      "export const FLAGS = ['--shot=fireworks', '--show-program=A', '--show-program=B', '--show-program=C'];\n"
      "console.log(JSON.stringify({tool: 'shot11.mjs', shots: SHOTS.length, flags: FLAGS}));\n")
    w(os.path.join(m13, "scripts", "stats11.py"),
      "#!/usr/bin/env python3\n\"\"\"fixture stats11.py — same metrics as stats10 (median/mean/clip/TB/BR/hbar).\"\"\"\n"
      "METRICS = ('mean', 'median', 'clip_pct', 'top_over_bottom', 'blue_red_ratio', 'hbar')\n"
      "def main():\n    print('fixture stats11')\nif __name__ == '__main__':\n    main()\n")
    w(os.path.join(m13, "SHOT-TOOL11.md"), "# SHOT-TOOL11 — fixture\n\n" + ("shot11 superset of shot10: --shot=fireworks, --show-program=B/C. " * 8) + "\n")
    views = {}
    for s in ["start", "hub", "site_n", "site_s", "site_e", "site_w", "chase_start", "chase_hub",
              "dusk_start", "day_start", "storm_start", "show_hub", "bolt_start", "fireworks"]:
        wb(os.path.join(m13, "previews", "base11_%s.png" % s), png_bytes(1280, 720, (9, 13, 22)))
        w(os.path.join(m13, "previews", "base11_%s.json" % s),
          json.dumps({"tool": "shot11.mjs", "view": s, "ok": True, "width": 1280, "height": 720}))
        views[s] = {"mean": 50.0, "median": 44.0, "clip_pct": 0.4, "band_ratios": {"top_over_bottom": 1.4},
                    "blue_red_ratio": 1.9, "hbar": {"share_pct": 1.5, "mean_thick_px": 7.0}}
    w(os.path.join(m13, "audits", "base11_stats.json"), json.dumps({"tool": "stats11.py", "views": views}, indent=1))
    w(os.path.join(m13, "audits", "base11_manifest.json"), json.dumps({
        "tool": "shot11.mjs", "shots": 14, "command": "node shot11.mjs --shot=start --view=start",
        "prefix": "base11"}, indent=1))

    m14 = os.path.join(root, "m14")
    w(os.path.join(m14, "out", "TUNING-R11.md"),
      "# TUNING-R11 — fixture\n\n" + ("## 推荐默认值\n\n| 杠杆 | 敏感度 | 推荐 |\n|---|---|---|\n"
                                       "| megacity 夜间发光预算 | 高 | windows 0.7 / ads 0.75 / neon 1.0 |\n"
                                       "| post 顶带 rolloff | 高 | 0.35 |\n"
                                       "| env 高度雾 | 中 | fogTopGrad 0.4 |\n" * 6) + "\n")
    w(os.path.join(m14, "out", "selftest.mjs"), selftest_stub("m14"))

    m16 = os.path.join(root, "m16")
    w(os.path.join(m16, "scripts", "static_scan.mjs"), "export const SCAN = 'static_scan';\nconsole.log(JSON.stringify({ok:true, missing:0, count404:0}));\n")
    w(os.path.join(m16, "scripts", "qa11.mjs"), "export const QA = 'qa11';\nconsole.log(JSON.stringify({ok:true}));\n")
    w(os.path.join(m16, "audits", "static_scan_r11.json"), json.dumps({"ok": True, "missing": 0, "count404": 0, "urls": 640}, indent=1))
    shots = [{"id": s} for s in ["night_start", "night_hub", "day_start", "dusk_start", "storm_start", "bolt_start", "show_hub"]]
    w(os.path.join(m16, "audits", "qa_r11_base.json"), json.dumps({
        "ok": True, "shots": shots, "counts": {"pass": 100, "fail": 0, "skip": 7, "warn": 0},
        "errors": {"pageErrors": [], "consoleErrors": []},
        "assertions": [{"id": "a%02d" % i, "ok": True} for i in range(12)],
    }, indent=1))
    wb(os.path.join(m16, "previews", "r10base_start.png"), png_bytes(640, 360, (8, 10, 18)))
    w(os.path.join(m16, "QA-REPORT-R11.md"), "# QA-REPORT-R11 — fixture\n\n" + ("qa11 asserts fireworks draws<=2/tris<=8000/show-frame visible/day hidden/program switch. " * 4) + "\n")


def build_missing(root):
    for i in range(1, 17):
        os.makedirs(os.path.join(root, "m%d" % i, "out"), exist_ok=True)


def apply_broken(root):
    """Targeted contract violations on top of a valid fixture."""
    p = os.path.join(root, "m1", "out", "environment.js")
    tx = open(p, encoding="utf8").read()
    assert "fogTopGrad: 0, topBandDim: 1," in tx
    w(p, tx.replace("fogTopGrad: 0, topBandDim: 1,", "fogTopGrad: 0, topBandDim: 1, nightHemi: 0.5,", 1))
    p = os.path.join(root, "m4", "out", "fireworks.js")
    tx = open(p, encoding="utf8").read()
    assert "const active = nightF > 0.05 && (level > 0 || pre > 0);" in tx
    w(p, tx.replace("const active = nightF > 0.05 && (level > 0 || pre > 0);", "const active = true;", 1))
    p = os.path.join(root, "m5", "out", "night_show.js")
    tx = open(p, encoding="utf8").read()
    w(p, tx.replace("period: 120, duration: 28", "period: 90, duration: 28", 1))
    p = os.path.join(root, "m7", "out", "sky.js")
    tx = open(p, encoding="utf8").read()
    m = re.search(r"uGlowW\s*:\s*\{\s*value\s*:\s*([0-9.]+)", tx)
    assert m, "uGlowW anchor not found in sky.js"
    w(p, tx.replace(m.group(0), m.group(0).replace(m.group(1), "9.5"), 1))
    m12 = os.path.join(root, "m12")
    glb = box_glb([("mortar_pod", 4.0, 3.0, 4.0, 0), ("lantern_rig", 6.0, 5.0, 4.0, 1), ("stage_sign_broken", 8.0, 4.0, 1.6, 2)])
    wb(os.path.join(m12, "out", "mega_festival_kit.glb"), glb)
    sha = hashlib.sha256(glb).hexdigest()
    w(os.path.join(m12, "audits", "sha256_run1.txt"), "mega_festival_kit.glb  %s\n" % sha)
    w(os.path.join(m12, "audits", "sha256_run2.txt"), "mega_festival_kit.glb  %s\n" % ("0" * 64))
    os.unlink(os.path.join(root, "m13", "previews", "base11_fireworks.png"))
    w(os.path.join(root, "m16", "audits", "static_scan_r11.json"), json.dumps({"ok": False, "missing": 0, "count404": 3}, indent=1))
    p = os.path.join(root, "m9", "out", "wet_ground.js")
    tx = open(p, encoding="utf8").read()
    assert "num(o.tune?.wetness, 1)" in tx
    w(p, tx.replace("num(o.tune?.wetness, 1)", "num(o.tune?.wetness, 0.5)", 1))


def main():
    if len(sys.argv) < 3:
        print("usage: selftest_fixture.py <out_dir> [valid|missing|broken]")
        return 2
    out_dir = os.path.abspath(sys.argv[1])
    kind = sys.argv[2]
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    if kind == "valid":
        build_valid(out_dir)
    elif kind == "missing":
        build_missing(out_dir)
    elif kind == "broken":
        build_valid(out_dir)
        apply_broken(out_dir)
    else:
        print("unknown kind", kind)
        return 2
    print(json.dumps({"fixture": kind, "dir": out_dir, "ok": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
