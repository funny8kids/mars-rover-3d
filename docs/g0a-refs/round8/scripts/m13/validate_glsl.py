#!/usr/bin/env python3
"""validate_glsl.py — compile every GLSL ES 1.00 shader embedded in out/neon_life.js with
glslangValidator (ESSL 1.00), the same three.js ShaderMaterial prelude round 7 used, and flag
GLSL3-only constructs. Deterministic; exit 0 iff all 8 shaders (4 VS + 4 FS) compile clean.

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
    src = open(src_path, encoding="utf-8").read()
    ok = True
    rows = []
    for name in SHADERS:
        m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        if not m:
            rows.append({"shader": name, "ok": False, "error": "missing"})
            ok = False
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
        good = good and not hazards
        ok = ok and good
        detail = (proc.stdout + proc.stderr).strip().replace("\n", " ")[:220]
        rows.append({"shader": name, "kind": kind, "bytes": len(body), "ok": good,
                     "hazards": hazards, "detail": detail})
        print(("PASS" if good else "FAIL"), name.ljust(12), kind, str(len(body)).rjust(5),
              (" ".join(hazards) + " " + detail).strip()[:200])
    out = {"glsl_validate": "neon_life_v2", "source": os.path.relpath(src_path, BASE),
           "shaders": len(rows), "verdict": "PASS" if ok else "FAIL", "rows": rows}
    with open(os.path.join(BASE, "audits", "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({"glsl_validate": "neon_life_v2", "verdict": out["verdict"], "shaders": len(rows)}))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
