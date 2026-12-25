#!/usr/bin/env python3
"""Assemble tools/qa/glb_quality_gate.py from lib/glbgeom.py + lib/gate_main.py.

Usage: python3 scripts/build_gate.py [--check]
Writes <repo>/tools/qa/glb_quality_gate.py (the one allowed m16 tool file).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..', '..'))
OUT = os.path.join(REPO, 'tools', 'qa', 'glb_quality_gate.py')

HEADER = '''#!/usr/bin/env python3
"""glb_quality_gate.py — independent GLB quality gate for RED STARBASE (WP-Q3, m16).

Usage:
    python3 tools/qa/glb_quality_gate.py <candidate.glb> <baseline.glb> [options]

Checks (candidate vs baseline):
  1. GLB container validity (header/chunks/buffers/bufferviews/accessors/nodes/materials
     /textures/images references, index range, NaN, POSITION min/max).
  2. m14 art budget gate: runs docs/GDD-refs/m14/art_budget_check.py on the candidate.
  3. Parity: node names/hierarchy/local transforms, node->mesh->materials assignment,
     material name multiset, world bbox, bbox centre (origin), mirrored-node count.
  4. Geometry quality (pure-Python numpy/scipy, world space, 0.1 mm position weld):
     boundary edges, non-manifold edges, zero-area triangles, duplicate/opposite faces,
     coplanar overlapping faces (z-fight proxy), floating components (bbox gap),
     flipped normals, winding consistency, zero/missing normals, UV coverage/degenerate
     UVs, sharp-edge ratio. Each metric must not regress vs baseline; degenerate tris
     must be 0 (or <= baseline if baseline had any).
  5. three.js GLTFLoader load in Node (parse + world bbox cross-check) unless --no-node.

Exit code: 0 PASS, 1 RETURN (failed checks), 2 error.
Full option list: --help. JSON output: --json out.json.

Source of truth: .ultramath/smy28e0d8/m16/lib/glbgeom.py + lib/gate_main.py
(re-assemble with `python3 .ultramath/smy28e0d8/m16/scripts/build_gate.py`).
"""
from __future__ import annotations
'''


def strip_glbgeom(src):
    # drop shebang, module docstring, and the __main__ block
    lines = src.splitlines()
    i = 0
    if lines and lines[0].startswith('#!'):
        i = 1
    # skip docstring
    if i < len(lines) and lines[i].startswith('"""'):
        if lines[i].count('"""') >= 2:
            i += 1
        else:
            i += 1
            while i < len(lines) and '"""' not in lines[i]:
                i += 1
            i += 1
    body = '\n'.join(lines[i:])
    k = body.find("\nif __name__ == '__main__':")
    if k >= 0:
        body = body[:k]
    body = body.replace('from __future__ import annotations\n', '', 1)
    return body


def main():
    geom = strip_glbgeom(open(os.path.join(ROOT, 'lib', 'glbgeom.py')).read())
    gate = open(os.path.join(ROOT, 'lib', 'gate_main.py')).read()
    out = HEADER + '\n' + geom.rstrip() + '\n' + gate
    if '--check' in sys.argv:
        cur = open(OUT).read() if os.path.isfile(OUT) else ''
        if cur != out:
            print('DIFFERS', OUT)
            return 1
        print('OK unchanged', OUT)
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + '.tmp'
    open(tmp, 'w').write(out)
    os.replace(tmp, OUT)
    print('WROTE', OUT, len(out), 'bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
