#!/usr/bin/env python3
"""m1 GLSL static validation for out/neon_weather.js (Round 9 weather v3).

Pulls the eight shader strings (RAIN_VS/FS, EMBER_VS/FS, MIST_VS/FS, SPLASH_VS/FS) straight out of
out/neon_weather.js, re-attaches GROUND_GLSL where the source concatenates it, wraps each shader in
the same prelude three.js feeds a WebGL2 ShaderMaterial converted from GLSL ES 1.00, and compiles it
with /opt/math/bin/glslangValidator in ESSL 1.00 mode. Catches syntax errors, int/float mixing,
out-of-range sampler usage, GLSL3-only builtins and dynamic indexing without a browser.

Usage:  python3 .ultramath/smy2mscs2/m1/scripts/glsl_validate.py
Writes: audits/glsl_validate.txt and audits/glsl_validate.json next to out/, exits 0/1.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "out", "neon_weather.js")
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
attribute mat4 instanceMatrix;
"""

FRAG_PRELUDE = """\
#version 100
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
"""

SHADERS = [
    ("RAIN_VS", "vert"), ("RAIN_FS", "frag"),
    ("EMBER_VS", "vert"), ("EMBER_FS", "frag"),
    ("MIST_VS", "vert"), ("MIST_FS", "frag"),
    ("SPLASH_VS", "vert"), ("SPLASH_FS", "frag"),
]

# Second pass: the exact GLSL ES 3.00 shape three r169 compiles in WebGL2 for a ShaderMaterial
# (GLSL1 source is rewritten with #define attribute in / varying out|in / texture2D texture).
ESSL3_VERT_PRELUDE = """\
#version 300 es
#define attribute in
#define varying out
#define texture2D texture
precision highp float;
precision highp int;
uniform mat4 modelMatrix;
uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;
uniform mat3 normalMatrix;
uniform vec3 cameraPosition;
uniform bool isOrthographic;
in vec3 position;
in vec3 normal;
in vec2 uv;
in mat4 instanceMatrix;
"""

ESSL3_FRAG_PRELUDE = """\
#version 300 es
#define varying in
layout(location = 0) out highp vec4 pc_fragColor;
#define gl_FragColor pc_fragColor
#define texture2D texture
precision highp float;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
"""


def extract(src):
    m = re.search(r"const GROUND_GLSL = `([^`]*)`;", src, re.S)
    if not m:
        raise SystemExit("could not extract GROUND_GLSL")
    ground = m.group(1)
    out = {}
    for name, kind in SHADERS:
        m = re.search(r"const " + name + r" = ", src)
        if not m:
            raise SystemExit("could not extract " + name)
        # scan to the terminating semicolon outside template literals
        i = m.end()
        in_tpl = False
        start = i
        while i < len(src):
            c = src[i]
            if c == "`":
                in_tpl = not in_tpl
            elif c == ";" and not in_tpl:
                break
            i += 1
        expr = src[start:i]
        chunks = []
        pat = re.compile(r"`([^`]*)`|(GROUND_GLSL)")
        for mm in pat.finditer(expr):
            if mm.group(2):
                chunks.append(ground)
            else:
                chunks.append(mm.group(1))
        body = "".join(chunks)
        out[name] = (kind, body)
    return out


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(AUDITS, exist_ok=True)
    src = open(SRC, encoding="utf-8").read()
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
        code = re.sub(r"//[^\n]*", "", body)
        hazards = []
        if re.search(r"(?<![\w.])texture\s*\(", code):
            hazards.append("GLSL3 texture()")
        if re.search(r"^\s*(in|out)\s+\w", code, re.M):
            hazards.append("in/out qualifier")
        if re.search(r"\[\s*[A-Za-z_]\w*\s*\]", code):
            hazards.append("dynamic array index")
        for lm in re.finditer(r"for\s*\(([^)]*)\)", code):
            if re.search(r"[<>]=?\s*[A-Za-z_]", lm.group(1)):
                hazards.append("non-literal loop bound: " + lm.group(1))
        if re.search(r"#extension", code):
            hazards.append("#extension directive")
        good = good and not hazards
        ok = ok and good
        tex = len(re.findall(r"texture2D\s*\(", code))
        rid = "PASS" if good else "FAIL"
        extra = ("; ".join(hazards) if hazards else "")
        lines.append("%s %-10s %-4s bytes=%-6d texture2D=%-3d %s" % (
            rid, name, kind, len(body), tex, extra))
        if out:
            lines.append("     glslang: " + out.replace("\n", "\n     "))
        # ESSL 3.00 (three WebGL2 rewrite) cross-check
        e3pre = ESSL3_VERT_PRELUDE if kind == "vert" else ESSL3_FRAG_PRELUDE
        e3path = os.path.join(BUILD, name + ".es3." + kind)
        with open(e3path, "w", encoding="utf-8") as f:
            f.write(e3pre + body + "\n")
        proc3 = subprocess.run([GLSLANG, "-S", kind, e3path], capture_output=True, text=True)
        out3 = (proc3.stdout + proc3.stderr).strip()
        good3 = proc3.returncode == 0
        good = good and good3
        ok = ok and good3
        lines[-1] = lines[-1].replace("PASS", "PASS" if good else "FAIL", 1)
        if out3:
            lines.append("     glslang-es3: " + out3.replace("\n", "\n     "))
        result = {"name": name, "kind": kind, "ok": good, "bytes": len(body),
                  "texture2D": tex, "hazards": hazards, "glslang_rc": proc.returncode,
                  "glslang": out, "glslang_es3_rc": proc3.returncode, "glslang_es3": out3}
        results.append(result)
    # uniform inventory (static): every `uniform <type> <names>;` declaration in the eight shaders
    inv = {}
    for name, (kind, body) in shaders.items():
        us = []
        for um in re.finditer(r"uniform\s+(?:highp\s+|mediump\s+|lowp\s+)?\w+\s+([^;]+);", body):
            for part in um.group(1).split(","):
                u = part.strip()
                if u:
                    us.append(u)
        inv[name] = us
    lines.append("")
    lines.append("uniform inventory: " + json.dumps(inv, sort_keys=True))
    lines.append("")
    lines.append(json.dumps({"glsl_validate": "m1 neon_weather.js v3", "shaders": len(results),
                             "verdict": "PASS" if ok else "FAIL"}))
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump({"verdict": "PASS" if ok else "FAIL", "shaders": results, "uniforms": inv}, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
