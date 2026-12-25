import json, sys, os
base_name = sys.argv[1]
cand_json = sys.argv[2]
BL = {os.path.basename(r['file'])[:-4]: r for r in json.load(open('.ultramath/smy28e0d8/m14/audit/audit_all46.json'))}
b = BL[base_name]
c = json.load(open(cand_json))[0]
keys = ['tris', 'n_mesh_objects', 'boundary', 'nonmanifold_gt2', 'degenerate', 'near_degenerate',
        'inconsistent_edges', 'sharp_edges', 'zfight_pairs', 'zfight_area', 'coplanar_pairs',
        'coplanar_area', 'z_min', 'z_max', 'bbox_min', 'bbox_max']
print(f"== {base_name}")
for k in keys:
    flag = '' if b[k] == c[k] else '  *'
    print(f"  {k:20s} {str(b[k]):>28s} -> {str(c[k]):<28s}{flag}")
mb = b['header']['materials']; mc = c['header']['materials']
print('  materials           ', 'SAME' if sorted(mb) == sorted(mc) else f'DIFF {mb} -> {mc}')
nb = set(b['header']['nodes']); nc = set(c['header']['nodes'])
print('  nodes missing/added ', sorted(nb - nc), '/', sorted(nc - nb))
db = [round(c['bbox_min'][i] - b['bbox_min'][i], 4) for i in range(3)] + [round(c['bbox_max'][i] - b['bbox_max'][i], 4) for i in range(3)]
print('  bbox delta          ', db)
print('  header bytes/images ', b['header']['bytes'], '->', c['header']['bytes'], '| imgs', b['header']['images'], c['header']['images'], '| maxres', b['header']['max_res'], c['header']['max_res'])
if c['zfight_samples']:
    print('  ZF samples:')
    for s in c['zfight_samples'][:8]:
        print('    ', round(s['area'], 5), s['mat'], s['objs'], s['pos'])
