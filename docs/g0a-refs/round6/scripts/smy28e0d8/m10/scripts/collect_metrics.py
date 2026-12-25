#!/usr/bin/env python3
"""Collect before/after geometry metrics for WP-M8 and write audits/before_after.json + .md table."""
import json, os
O = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))  # .ultramath/<swarm>/m10
A = os.path.join(O, 'audits')
ASSETS = ['barrier_kit', 'beacon_kit', 'drum_crate', 'site_kit']

def load(p):
    return json.load(open(p))

rows = {}
for a in ASSETS:
    out = {}
    for tag, sfx, fsfx in (('before', '_before', '_float'), ('after', '_after', '_after_float')):
        g = load(os.path.join(A, f'{a}{sfx}.json'))
        f = load(os.path.join(A, f'{a}{fsfx}.json'))
        tot, tr = g['totals'], g['totals']
        det = sum(v['ndetached'] for v in f['groups'].values())
        cop = sum(v['coplanar_overlaps'] for v in f['groups'].values())
        nclu = sum(v['nclusters'] for v in f['groups'].values())
        nm = sum(v['nclusters'] for v in f['groups'].values())
        out[tag] = dict(
            tris=tot['tris'], verts=tot['verts'], boundary_raw=tot['boundary'],
            nonmanifold_raw=tot['nonmanifold'], degenerate=tot['degenerate'],
            welded_boundary=tot['welded_boundary'], welded_nonmanifold=tot['w_nonman'],
            clusters=nclu, detached=det, coplanar_overlaps=cop,
            z=[round(g['bbox_blender'][0][2], 4), round(g['bbox_blender'][1][2], 4)],
            bbox_verts=[[round(x, 4) for x in c] for c in g['bbox_blender']],
            objects=g['n_objects'], meshes=g['n_meshes'])
    rows[a] = out
json.dump(rows, open(os.path.join(A, 'before_after.json'), 'w'), indent=1)

lines = ['| 资产 | 指标 | before | after |', '|---|---|---:|---:|']
for a, v in rows.items():
    b, af = v['before'], v['after']
    for k, lab in (('tris', 'tris'), ('verts', 'verts'), ('boundary_raw', 'raw boundary(法线/UV 分裂)'),
                   ('welded_boundary', 'welded boundary(1e-4)'), ('welded_nonmanifold', 'welded non-manifold'),
                   ('degenerate', 'zero-area faces'), ('clusters', '组件接触簇'), ('detached', '悬空/脱离簇'),
                   ('coplanar_overlaps', '共面重叠面对(z-fight)')):
        lines.append(f'| {a} | {lab} | {b[k]} | {af[k]} |')
    lines.append(f"| {a} | z range | {b['z'][0]}..{b['z'][1]} | {af['z'][0]}..{af['z'][1]} |")
txt = '\n'.join(lines) + '\n'
open(os.path.join(A, 'before_after.md'), 'w').write(txt)
print(txt)
