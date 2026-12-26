#!/usr/bin/env python3
"""m11 GLSL static validation for out/thunder_lightning.js (Round 11 thunder v3).

Extracts the six shader strings (BOLT_VS / BOLT_FS / SHEET_VS / SHEET_FS / GLOW_VS / GLOW_FS) straight out of
out/thunder_lightning.js and compiles each one with /opt/math/bin/glslangValidator wrapped in the
same ES 1.00 prelude three.js prepends for a WebGL1/GLSL ES 1.00 ShaderMaterial (modelMatrix /
viewMatrix / projectionMatrix / cameraPosition / position + attributes for vertex shaders,
precision + viewMatrix / cameraPosition for fragment shaders). Catches syntax errors, int/float
mixups and ES 3-only builtins without needing a browser or GPU.

Usage:  python3 .ultramath/smy3piz6g/m11/scripts/glsl_validate.py
Writes: audits/glsl_validate.txt and audits/glsl_validate.json next to out/, exits 0/1.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "out", "thunder_lightning.js")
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

EXPECT = {
    "BOLT": {"uniforms": ["uFlash", "uTime", "uBoost", "uHalo"],
             "varyings": ["vAcross", "vAlong", "vBright", "vKind"]},
    "SHEET": {"uniforms": ["uPulse", "uTime", "uAmp", "uSeed", "uHit", "uBearing", "uAzHalf",
                           "uElevLo", "uElevHi", "uRadius"],
              "varyings": ["vSheet", "vWorld"]},
    "GLOW": {"uniforms": ["uFlash", "uAz"], "varyings": ["vWorld", "vH"]},
}
SHADERS = (
    ("BOLT_VS", "vert"),
    ("BOLT_FS", "frag"),
    ("SHEET_VS", "vert"),
    ("SHEET_FS", "frag"),
    ("GLOW_VS", "vert"),
    ("GLOW_FS", "frag"),
)


def extract(src):
    shaders = {}
    for name, kind in SHADERS:
        m = re.search(r"const " + name + r" = /\* glsl \*/`([^`]*)`;", src)
        if not m:
            raise SystemExit("could not extract " + name)
        shaders[name] = (kind, m.group(1))
    return shaders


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
        ok = ok and good
        # ES 1.00 hazards that glslang sometimes accepts silently: GLSL3 texture() calls,
        # in/out qualifiers, dynamic-length array indexing, non-literal loop bounds.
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
        if "gl_FragColor" not in code and kind == "frag":
            hazards.append("fragment shader without gl_FragColor (ES3 output?)")
        good = good and not hazards
        ok = ok and good
        tex = len(re.findall(r"texture2D\s*\(", code))
        rid = "PASS" if good else "FAIL"
        lines.append("%s %-10s %-4s bytes=%-6d texture2D=%-3d %s" % (
            rid, name, kind, len(body), tex, ("; ".join(hazards) if hazards else "")))
        if out:
            lines.append("     glslang: " + out.replace("\n", "\n     "))
        results.append({
            "name": name, "kind": kind, "ok": good, "bytes": len(body),
            "texture2D": tex, "hazards": hazards, "glslang_rc": proc.returncode,
            "glslang": out,
        })
    # contract lint: uniform declarations match the JS uniform objects; VS/FS varyings match
    lint = []
    for stem, exp in EXPECT.items():
        body = {}
        for suffix, kind in (("VS", "vert"), ("FS", "frag")):
            body[kind] = shaders[stem + "_" + suffix][1]
        decl = {}
        for kind, b in body.items():
            decl[kind] = set(re.findall(r"uniform\s+\w+\s+(\w+)\s*;", b))
        declared = decl["vert"] | decl["frag"]
        missing = sorted(set(exp["uniforms"]) - declared)
        extra = sorted(declared - set(exp["uniforms"]))
        vv = set(re.findall(r"varying\s+\w+\s+(\w+)\s*;", body["vert"]))
        fv = set(re.findall(r"varying\s+\w+\s+(\w+)\s*;", body["frag"]))
        good = (not missing) and (not extra) and vv == fv and vv == set(exp["varyings"])
        ok = ok and good
        lint.append({"stem": stem, "ok": good, "declared": sorted(declared),
                     "missing": missing, "extra": extra,
                     "varyings_vert": sorted(vv), "varyings_frag": sorted(fv)})
        lines.append("%s lint %-5s uniforms=%d varyings=%d%s%s%s" % (
            "PASS" if good else "FAIL", stem, len(declared), len(vv),
            (" missing=" + ",".join(missing)) if missing else "",
            (" extra=" + ",".join(extra)) if extra else "",
            "" if vv == fv else " varying-mismatch"))
    results.append({"lint": lint})
    lines.append("")
    lines.append(json.dumps({"glsl_validate": "m11 thunder_lightning.js v3", "shaders": 6,
                             "lint": "PASS" if all(x["ok"] for x in lint) else "FAIL",
                             "verdict": "PASS" if ok else "FAIL"}))
    text = "\n".join(lines) + "\n"
    sys.stdout.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.join(AUDITS, "glsl_validate.json"), "w", encoding="utf-8") as f:
        json.dump({"verdict": "PASS" if ok else "FAIL", "shaders": [r for r in results if "name" in r], "lint": [x for r in results if "lint" in r for x in r["lint"]]}, f, indent=1)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
