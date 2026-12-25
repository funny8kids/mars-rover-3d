import json, os, re, subprocess, sys
BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, 'neon_life.js')
BUILD = os.path.join(BASE, '.glsl')
os.makedirs(BUILD, exist_ok=True)
GLSLANG = '/opt/math/bin/glslangValidator'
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
src = open(SRC, encoding='utf-8').read()
shaders = {}
for name in ['TRAFFIC_VS', 'TRAFFIC_FS', 'BEACON_VS', 'BEACON_FS', 'BEAM_VS', 'BEAM_FS']:
    m = re.search(r'const ' + name + r' = /\* glsl \*/`([^`]*)`;', src)
    if not m: raise SystemExit('missing ' + name)
    shaders[name] = m.group(1)
ok = True
for name, body in shaders.items():
    kind = 'vert' if name.endswith('_VS') else 'frag'
    p = os.path.join(BUILD, name + '.' + kind)
    open(p, 'w').write((VP if kind == 'vert' else FP) + body + '\n')
    proc = subprocess.run([GLSLANG, '-S', kind, p], capture_output=True, text=True)
    good = proc.returncode == 0
    code = re.sub(r'//[^\n]*', '', body)
    hazards = []
    if re.search(r'(?<![\w.])texture\s*\(', code): hazards.append('GLSL3 texture()')
    if re.search(r'^\s*(in|out)\s+\w', code, re.M): hazards.append('in/out')
    good = good and not hazards
    ok = ok and good
    print(('PASS' if good else 'FAIL'), name.ljust(12), kind, len(body), ' '.join(hazards), (proc.stdout + proc.stderr).strip()[:200])
print(json.dumps({'glsl_validate': 'neon_life', 'verdict': 'PASS' if ok else 'FAIL'}))
sys.exit(0 if ok else 1)
