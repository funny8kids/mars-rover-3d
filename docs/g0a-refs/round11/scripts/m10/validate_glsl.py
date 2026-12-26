#!/usr/bin/env python3
"""validate_glsl.py — compile every GLSL ES 1.00 shader embedded in out/neon_life.js (v5) with
glslangValidator (ESSL 1.00) using the same three.js ShaderMaterial prelude round 7-10 used, and
flag GLSL3-only constructs. Also checks that the R9 / R10 / R11 v5 uniforms are declared in the
right shaders, that the R10 palette constants in the shader match the exported SHOW_PROGRAMS
table, and that every v5 uniform appears in the matching JS material uniform block.

Deterministic; exit 0 iff all 8 shaders (4 VS + 4 FS) compile clean and every uniform is wired.

Outputs: audits/glsl_validate.json + audits/glsl_validate.txt
Usage: python3 scripts/validate_glsl.py [path/to/neon_life.js]
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
DEFAULT_SRC = os.path.join(BASE, "out", "neon_life.js")
BUILD = os.path.join(BASE, "audits", ".glsl")
GLSLANG = "/opt/math/bin/glslangValidator"

SHADERS = ["TRAFFIC_VS", "TRAFFIC_FS", "BEACON_VS", "BEACON_FS",
           "BEAM_VS", "BEAM_FS", "PILLAR_VS", "PILLAR_FS"]

# R9 + R10 + R11 v5 uniforms that must appear in the v5 shader sources (float declarations).
SHOW_UNIFORMS = {
    "TRAFFIC_FS": ["uTime", "uShow", "uProgram", "uShowRate", "uPre",
                   "uBurst", "uBurstPhase", "uBurstAz", "uResp", "uBal"],
    "BEACON_VS": ["uShow", "uShowPhase", "uProgram", "uShowRate", "uPre",
                  "uBurst", "uBurstPhase", "uBurstAz", "uResp", "uBal"],
    "BEAM_VS": ["uShow", "uShowRate"],
    "BEAM_FS": ["uShow", "uProgram", "uPre", "uShowRate", "uBurst", "uBurstPhase", "uResp", "uBal"],
    "PILLAR_FS": ["uShow", "uProgram", "uShowRate", "uPre", "uBurst", "uBurstPhase", "uResp", "uBal"],
}

# v5 uniforms each JS material block must provide (with initial value 0).
V5_MATERIAL_UNIFORMS = {
    "NeonTraffic": ["uBurst", "uBurstPhase", "uBurstAz", "uResp", "uBal"],
    "NeonBeacons": ["uBurst", "uBurstPhase", "uBurstAz", "uResp", "uBal"],
    "NeonSearchlights": ["uBurst", "uBurstPhase", "uResp", "uBal"],
    "NeonSkyPillar": ["uBurst", "uBurstPhase", "uResp", "uBal"],
}

# R10 palette constants expected in the shader mix chains (matches SHOW_PROGRAMS in the module).
EXPECT_PRIMARY = "vec3(0.10, 0.86, 1.00), vec3(1.00, 0.16, 0.72), clamp(p, 0.0, 1.0));\n  return mix(c, vec3(1.00, 0.93, 0.80)"
EXPECT_SECONDARY = "vec3(0.48, 0.97, 1.00), vec3(1.00, 0.28, 0.34), clamp(p, 0.0, 1.0));\n  return mix(c, vec3(1.00, 0.62, 0.26)"

VP = """#version 100
precision highp float;
precision highp int;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
attribute vec3 position;
attribute vec3 normal;
attribute vec2 uv;
"""
FP = """#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
"""


def main():
    src_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(os.path.join(BASE, "audits"), exist_ok=True)
    src = open(src_path, encoding="utf-8").read()
    ok = True
    rows = []
    log = []
    for name in SHADERS:
        m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        if not m:
            rows.append({"shader": name, "ok": False, "error": "missing"})
            ok = False
            log.append("FAIL %s missing" % name)
            continue
        body = m.group(1)
        kind = "vert" if name.endswith("_VS") else "frag"
        p = os.path.join(BUILD, name + "." + kind)
        with open(p, "w", encoding="utf-8") as f:
            f.write((VP if kind == "vert" else FP) + body + "\n")
        proc = subprocess.run([GLSLANG, "-S", kind, p], capture_output=True, text=True)
        good = proc.returncode == 0
        code = re.sub(r"//[^\n]*", "", body)
        hazards = []
        if re.search(r"(?<![\w.])texture\s*\(", code):
            hazards.append("GLSL3 texture()")
        if re.search(r"^\s*(in|out)\s+\w", code, re.M):
            hazards.append("in/out")
        if re.search(r"\bgl_FragColor\b", body) is None and kind == "frag":
            hazards.append("no gl_FragColor")
        missing_show = []
        for u in SHOW_UNIFORMS.get(name, []):
            if not re.search(r"uniform\s+float\s+" + u + r"\s*;", code):
                missing_show.append(u)
        if missing_show:
            hazards.append("missing uniform " + ",".join(missing_show))
        if name in ("TRAFFIC_FS", "BEACON_VS", "BEAM_FS"):
            if EXPECT_PRIMARY not in body:
                hazards.append("primary palette mismatch")
        if name == "PILLAR_FS":
            if EXPECT_PRIMARY not in body:
                hazards.append("primary palette mismatch")
            if EXPECT_SECONDARY not in body:
                hazards.append("secondary palette mismatch")
        # v5 exact no-op markers: every new factor must be present in the right shader
        if name in ("TRAFFIC_FS", "BEACON_VS", "BEAM_FS", "PILLAR_FS"):
            for tok in ("uResp * uShow", "uBurst", "1.0 + uBal"):
                if tok not in body:
                    hazards.append("v5 term missing: " + tok)
        good = good and not hazards
        ok = ok and good
        detail = (proc.stdout + proc.stderr).strip().replace("\n", " ")[:220]
        rows.append({"shader": name, "kind": kind, "bytes": len(body), "ok": good,
                     "hazards": hazards, "detail": detail,
                     "show_uniforms": SHOW_UNIFORMS.get(name, [])})
        line = "%s %s %s %s %s" % (
            "PASS" if good else "FAIL", name.ljust(12), kind, str(len(body)).rjust(5),
            (" ".join(hazards) + " " + detail).strip()[:200])
        log.append(line)
        print(line)
    # JS material uniform blocks: every v5 uniform provided and initialised to 0
    mat_rows = []
    for mat, keys in V5_MATERIAL_UNIFORMS.items():
        am = re.search(r"name: '" + mat + r"',\s*\n\s*uniforms: \{([\s\S]*?)\n\s*\},", src)
        missing = []
        nonzero = []
        if not am:
            missing = list(keys)
        else:
            blk = am.group(1)
            for k in keys:
                mm = re.search(r"\b" + k + r":\s*\{\s*value:\s*([0-9.eE+-]+)\s*\}", blk)
                if not mm:
                    missing.append(k)
                elif float(mm.group(1)) != 0.0:
                    nonzero.append(k)
        good = not missing and not nonzero
        ok = ok and good
        mat_rows.append({"material": mat, "ok": good, "missing": missing, "nonzero": nonzero})
        line = "%s material %s missing=[%s] nonzero=[%s]" % (
            "PASS" if good else "FAIL", mat.ljust(16), ",".join(missing), ",".join(nonzero))
        log.append(line)
        print(line)
    out = {"glsl_validate": "neon_life_v5", "source": os.path.relpath(src_path, BASE),
           "shaders": len(rows), "glslang": GLSLANG, "verdict": "PASS" if ok else "FAIL",
           "rows": rows, "materials": mat_rows}
    with open(os.path.join(BASE, "audits", "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(BASE, "audits", "glsl_validate.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print(json.dumps({"glsl_validate": "neon_life_v5", "verdict": out["verdict"], "shaders": len(rows)}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
