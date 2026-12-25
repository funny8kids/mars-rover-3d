"""Build audits/summary.json from the official m2 audit outputs, gates, budget, diff, preview QC."""
import json, os, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
M8 = os.path.abspath(os.path.join(HERE, '..'))
def load(p):
    return json.load(open(os.path.join(M8, p)))
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()
out = {'assets': {}}
for a in ['roadster', 'rover']:
    b = load(f'audits/before/audit_{a}.json')
    c = load(f'audits/after/audit_{a}.json')
    fa = load(f'audits/full_after/audit_{a}.json')
    rec = {
        'sha256_input': sha(os.path.join(M8, '..', '..', '..', '.scratch/latest/%s.glb' % a)),
        'sha256_out': sha(os.path.join(M8, 'out/%s.glb' % a)),
        'bytes': os.path.getsize(os.path.join(M8, 'out/%s.glb' % a)),
        'bbox_input': [b['bbox_min'], b['bbox_max']],
        'bbox_out': [c['bbox_min'], c['bbox_max']],
        'totals': {k: [b['totals'][k], c['totals'][k]] for k in
                   ['tris', 'verts', 'boundary_edges', 'nonmanifold_edges', 'inconsistent_edges',
                    'degenerate_faces', 'loose_verts', 'inverted_closed_shells', 'n_objects']},
        'metrics': {k: [b[k], c[k]] for k in
                    ['n_components', 'n_floating', 'n_enclosed', 'n_loose_gap',
                     'n_intersecting_object_pairs', 'n_coplanar_pairs', 'n_coplanar_visible_pairs',
                     'n_coplanar_same_side', 'n_coplanar_opposite_side', 'coplanar_area_total',
                     'coplanar_visible_area', 'coplanar_down_area']},
        'preview_qc': load('audits/preview_qc.json')[a],
        'gate_vs_candidate_result': [l for l in open(os.path.join(M8, 'audits/gate_%s_vs_candidate.txt' % a)) if l.startswith('RESULT')][0].strip(),
        'gate_vs_public_result': [l for l in open(os.path.join(M8, 'audits/gate_%s_vs_public.txt' % a)) if l.startswith('RESULT')][0].strip(),
    }
    out['assets'][a] = rec
out['budget'] = open(os.path.join(M8, 'audits/budget.txt')).read()
out['diff_vs_candidate'] = load('audits/diff_vs_candidate.json')
out['three_load'] = load('audits/three_load_check.json')
out['preview_qc'] = load('audits/preview_qc.json')
json.dump(out, open(os.path.join(M8, 'audits/summary.json'), 'w'), indent=1)
print('wrote audits/summary.json')
for a in ['roadster', 'rover']:
    r = out['assets'][a]
    print(a, 'inv', r['totals']['inverted_closed_shells'], 'copl_vis', r['metrics']['coplanar_visible_area'],
          'float', r['metrics']['n_floating'], r['gate_vs_candidate_result'], '|', r['gate_vs_public_result'])
