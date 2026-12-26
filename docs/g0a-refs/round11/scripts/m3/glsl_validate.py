#!/usr/bin/env python3
"""m3 GLSL static validation for out/post.js (Round 11 post v5 — R10 chain + night top-band roll-off).

Extracts the five shader strings straight out of out/post.js and compiles each one with the
glslangValidator that ships in /opt/math/bin, wrapped in the same prelude three.js prepends for a
WebGL1/GLSL ES 1.00 ShaderMaterial (modelViewMatrix/projectionMatrix/position/uv for vertex shaders,
precision + viewMatrix/cameraPosition for fragment shaders). This catches syntax errors, int/float
mixups, dynamic-array misuse and ES 3-only builtins without needing a browser or a GPU.

Usage:  python3 .ultramath/smy2ic203/m11/scripts/glsl_validate.py
Writes: audits/glsl_validate.txt and audits/glsl_validate.json next to out/, exits 0/1.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POST = os.path.join(ROOT, "out", "post.js")
BUILD = os.path.join(HERE, ".glsl_build")
AUDITS = os.path.join(ROOT, "audits")
GLSLANG = "/opt/math/bin/glslangValidator"

VERT_PRELUDE = """\
#version 100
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

FRAG_PRELUDE = """\
#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
"""


def extract(src):
    shaders = {}
    for name, kind in (("ANA_VERT", "vert"), ("ANA_EXTRACT_FRAG", "frag"), ("ANA_BLUR_FRAG", "frag")):
        m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        if not m:
            raise SystemExit("could not extract " + name)
        shaders[name] = (kind, m.group(1))
    start = src.index("const FINAL = {")
    end = src.index("function mulberry32")
    block = src[start:end]
    for key, suffix in (("vertexShader", "FINAL_VERT"), ("fragmentShader", "FINAL_FRAG")):
        m = re.search(key + r": `([^`]*)`", block)
        if not m:
            raise SystemExit("could not extract FINAL " + key)
        shaders[suffix] = ("vert" if key == "vertexShader" else "frag", m.group(1))
    return shaders


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(AUDITS, exist_ok=True)
    src = open(POST, encoding="utf-8").read()
    shaders = extract(src)
    lines = []
    results = []
    ok = True
    for name, (kind, body) in shaders.items():
        if "${" in body:
            lines.append("FAIL %s contains a JS template interpolation" % name)
            ok = False
        prelude = VERT_PRELUDE if kind == "vert" else FRAG_PRELUDE
        wrapped = prelude + body + "\n"
        path = os.path.join(BUILD, name + "." + kind)
        with open(path, "w", encoding="utf-8") as f:
            f.write(wrapped)
        proc = subprocess.run([GLSLANG, "-S", kind, path], capture_output=True, text=True)
        out = (proc.stdout + proc.stderr).strip()
        good = proc.returncode == 0
        ok = ok and good
        # ES 1.00 hazards that glslang sometimes accepts silently: GLSL3 texture() calls, in/out
        # qualifiers, and dynamic-length arrays.
        code = re.sub(r"//[^\n]*", "", body)
        hazards = []
        if re.search(r"(?<![\w.])texture\s*\(", code):
            hazards.append("GLSL3 texture()")
        if re.search(r"^\s*(in|out)\s+\w", code, re.M):
            hazards.append("in/out qualifier")
        if re.search(r"\[\s*[A-Za-z_]\w*\s*\]", code):
            hazards.append("dynamic array index")
        # loops must have literal bounds
        for lm in re.finditer(r"for\s*\(([^)]*)\)", code):
            if re.search(r"[<>]=?\s*[A-Za-z_]", lm.group(1)):
                hazards.append("non-literal loop bound: " + lm.group(1))
        good = good and not hazards
        ok = ok and good
        tex = len(re.findall(r"texture2D\s*\(", code))
        rid = "PASS" if good else "FAIL"
        lines.append("%s %-18s %-4s bytes=%-6d texture2D=%-3d %s" % (rid, name, kind, len(body), tex, ("; ".join(hazards) if hazards else "")))
        if out:
            lines.append("     glslang: " + out.replace("\n", "\n     "))
        results.append({"name": name, "kind": kind, "ok": good, "bytes": len(body), "texture2D": tex,
                        "hazards": hazards, "glslang_rc": proc.returncode, "glslang": out})
    lines.append("")
    lines.append(json.dumps({"glsl_validate": "m3 post.js v5", "shaders": len(results), "verdict": "PASS" if ok else "FAIL"}))
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump({"verdict": "PASS" if ok else "FAIL", "shaders": results}, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
