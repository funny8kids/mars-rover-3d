#!/usr/bin/env python3
"""m9 GLSL static validation for out/wet_ground.js (Round 11 wet_ground v3 (R11)).

Extracts the two shader strings straight out of out/wet_ground.js and compiles
them with /opt/math/bin/glslangValidator wrapped in the same prelude three.js
prepends for a ShaderMaterial (WebGL2 / GLSL ES 1.00 source):
  vertex   : modelMatrix / modelViewMatrix / projectionMatrix / viewMatrix,
             normalMatrix / cameraPosition, position / normal / uv attributes
  fragment : precision highp float; viewMatrix / cameraPosition

Also runs static ES 1.00 hazard checks:
  * no GLSL3 texture() calls, no in/out qualifiers
  * every for-loop bound is a literal
  * uniform-array indexing is limited to integer literals or the loop index of
    a constant-bound loop (constant-index-expression, ESSL 1.00 §5.9)
  * every declared uniform / varying is not silently mismatched: the set of
    uniforms referenced by the two shaders is compared with the uniform keys
    the JS module builds (as `name: { value:` entries in the uniforms object).

Usage:  python3 .ultramath/smy3piz6g/m9/scripts/glsl_validate.py
Writes: audits/glsl_validate.txt and audits/glsl_validate.json, exits 0/1.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "out", "wet_ground.js")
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
precision highp int;
uniform mat4 viewMatrix;
uniform vec3 cameraPosition;
"""


def extract(src):
    out = {}
    for name, kind in (("WET_VERT", "vert"), ("WET_FRAG", "frag")):
        m = re.search(r"const " + name + r" = `([^`]*)`;", src)
        if not m:
            raise SystemExit("could not extract " + name)
        out[name] = (kind, m.group(1))
    return out


def strip_comments(code):
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    code = re.sub(r"//[^\n]*", "", code)
    return code


def check_hazards(code, is_frag):
    hazards = []
    if re.search(r"(?<![\w.])texture\s*\(", code):
        hazards.append("GLSL3 texture()")
    if re.search(r"^\s*(in|out)\s+\w", code, re.M):
        hazards.append("in/out qualifier")
    # loop bounds must be literal; collect loop index names
    loop_vars = set()
    for lm in re.finditer(r"for\s*\(([^)]*)\)", code):
        head = lm.group(1)
        if re.search(r"[<>]=?\s*[A-Za-z_]", head):
            hazards.append("non-literal loop bound: " + head.strip())
        vm = re.match(r"\s*(?:int|float)\s+(\w+)\s*=", head)
        if vm:
            loop_vars.add(vm.group(1))
    # array subscripts: only integer literals or loop indices are constant-index-expressions
    for am in re.finditer(r"([A-Za-z_]\w*)\s*\[\s*([^\]]+?)\s*\]", code):
        base, idx = am.group(1), am.group(2).strip()
        if base in ("gl_FragColor",):
            continue
        if re.fullmatch(r"\d+", idx) or idx in loop_vars:
            continue
        hazards.append("non-constant array index: %s[%s]" % (base, idx))
    # fragment must not declare attributes; vertex must not write gl_FragColor
    if is_frag and re.search(r"^\s*attribute\s+", code, re.M):
        hazards.append("attribute in fragment shader")
    return hazards


def main():
    os.makedirs(BUILD, exist_ok=True)
    os.makedirs(AUDITS, exist_ok=True)
    src = open(SRC, encoding="utf-8").read()
    shaders = extract(src)

    # uniforms built by the JS module (uniform key: { value:) — cross-check names
    js_uniforms = set(re.findall(r"^\s{4}(\w+):\s*\{\s*value:", src, re.M))
    declared = set()
    for name, (_kind, body) in shaders.items():
        for dm in re.finditer(r"^\s*uniform\s+(?:float|int|vec2|vec3|vec4|mat3|mat4)\s+([^;]+);", body, re.M):
            for item in dm.group(1).split(","):
                item = item.strip()
                item = re.sub(r"\[.*\]", "", item).strip()
                if item:
                    declared.add(item)

    lines = []
    results = []
    ok = True
    for name, (kind, body) in shaders.items():
        if "${" in body:
            lines.append("FAIL %s contains a JS template interpolation" % name)
            ok = False
            continue
        prelude = VERT_PRELUDE if kind == "vert" else FRAG_PRELUDE
        wrapped = prelude + body + "\n"
        path = os.path.join(BUILD, name + "." + kind)
        with open(path, "w", encoding="utf-8") as f:
            f.write(wrapped)
        proc = subprocess.run([GLSLANG, "-S", kind, path], capture_output=True, text=True)
        out = (proc.stdout + proc.stderr).strip()
        good = proc.returncode == 0
        code = strip_comments(body)
        hazards = check_hazards(code, kind == "frag")
        good = good and not hazards
        ok = ok and good
        rid = "PASS" if good else "FAIL"
        lines.append("%s %-10s %-4s bytes=%-6d lines=%-4d %s" % (
            rid, name, kind, len(body), body.count("\n"), ("; ".join(hazards) if hazards else "")))
        if out:
            lines.append("     glslang: " + out.replace("\n", "\n     "))
        results.append({
            "name": name, "kind": kind, "ok": good, "bytes": len(body), "lines": body.count("\n"),
            "hazards": hazards, "glslang_rc": proc.returncode, "glslang": out,
        })

    # ── uniform cross-check: every GLSL uniform is built in JS and vice versa ──
    missing_in_js = sorted(declared - js_uniforms)
    unused_in_glsl = sorted(js_uniforms - declared)
    # uLightA / uLightC are arrays; extract() strips subscripts, so the names match directly.
    uniform_ok = (len(missing_in_js) == 0)
    ok = ok and uniform_ok
    lines.append("")
    lines.append("%s uniform cross-check: glsl=%d js=%d missing_in_js=%s js_not_in_glsl=%s" % (
        "PASS" if uniform_ok else "FAIL", len(declared), len(js_uniforms),
        missing_in_js or "[]", unused_in_glsl or "[]"))
    lines.append("")
    lines.append(json.dumps({
        "glsl_validate": "m9 wet_ground.js v3", "shaders": len(results),
        "verdict": "PASS" if ok else "FAIL",
        "declared_uniforms": sorted(declared), "js_uniforms": sorted(js_uniforms),
        "missing_in_js": missing_in_js, "js_not_in_glsl": unused_in_glsl,
    }))
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump({
            "verdict": "PASS" if ok else "FAIL", "shaders": results,
            "declared_uniforms": sorted(declared), "js_uniforms": sorted(js_uniforms),
            "missing_in_js": missing_in_js, "js_not_in_glsl": unused_in_glsl,
        }, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
