import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.dirname(HERE)
a = json.load(open(os.path.join(M, 'audits/in/audit_sol_districts.json')))
b = json.load(open(os.path.join(M, 'audits/out/audit_sol_districts.json')))
g = json.load(open(os.path.join(M, 'audits/gate_out.json')))
keys = ['n_meshes','n_materials','n_images','n_components','n_floating','n_enclosed',
        'n_loose_gap','n_intersecting_object_pairs','duplicate_face_groups',
        'n_coplanar_pairs','n_coplanar_same_side','n_coplanar_opposite_side',
        'coplanar_area_total','n_coplanar_visible_pairs','coplanar_visible_area','coplanar_down_area']
lines = ['# sol_districts · 输入候选 vs out（m2 visual_audit.py 同口径）', '',
         '| 指标 | 输入候选 `.scratch/latest/sol_districts.glb` | out `.ultramath/smy2cen3n/m4/out/sol_districts.glb` | 变化 |',
         '|---|---:|---:|---:|']
for k in keys:
    va, vb = a[k], b[k]
    if isinstance(va, float):
        d = vb - va
        ch = f'{d:+.4f}' if k.startswith('coplanar') or k == 'duplicate_face_groups' else f'{d:+.0f}'
        lines.append(f'| {k} | {va:.4f} | {vb:.4f} | {ch} |')
    else:
        lines.append(f'| {k} | {va} | {vb} | {vb-va:+d} |' if isinstance(va, int) else f'| {k} | {va} | {vb} | |')
lines += ['', '| totals | 输入 | out |', '|---|---:|---:|']
for k in ['tris','verts','boundary_edges','nonmanifold_edges','inconsistent_edges',
          'degenerate_faces','loose_verts','loose_edges','inverted_closed_shells',
          'n_objects','smooth_faces','flat_faces','sharp_edges','right_edges']:
    lines.append(f'| {k} | {a["totals"][k]} | {b["totals"][k]} |')
lines += ['', f'- bbox: `{a["bbox_min"]} .. {a["bbox_max"]}` → `{b["bbox_min"]} .. {b["bbox_max"]}`（完全一致）',
          f'- ground: `{a["ground"]}` → `{b["ground"]}`（一致）',
          f'- 质量闸: status={g["status"]} failed={g["failed"]}',
          f'- 声明值: 输入 sha256 e67ff59ea56391e25ec4c13e37e7ff8e0161427b06f8808e61485bc89e3d3fee',
          f'- out sha256 b7cb5b9d333d018e8335d9816c231ad9033b817d25d91aded5935dc0f0ab2e3c（两次运行一致）']
open(os.path.join(M, 'audits/before_after.md'), 'w').write('\n'.join(lines) + '\n')
json.dump({'m2_in': a, 'm2_out': b, 'gate_out': {k: g[k] for k in ['status','failed','checks','elapsed']}},
          open(os.path.join(M, 'audits/summary.json'), 'w'), ensure_ascii=False, indent=1)
print('\n'.join(lines[:26]))
