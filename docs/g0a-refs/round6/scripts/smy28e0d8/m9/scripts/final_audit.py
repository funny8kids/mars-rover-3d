#!/usr/bin/env python3
"""Assemble before/after metrics for WP-M7 from the saved audit JSONs + GLB headers."""
import json, struct, os, glob, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, '..', 'audits')
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
NAMES = ['overhead_crane', 'gantry_service', 'solar_array', 'feeder_pillar', 'reactor_tap']

def glb_meta(p):
    b = open(p, 'rb').read()
    c, _ = struct.unpack('<II', b[12:20])
    j = json.loads(b[20:20 + c])
    acc = j.get('accessors', [])
    tris = verts = 0
    for m in j.get('meshes', []):
        for pr in m.get('primitives', []):
            pos = pr.get('attributes', {}).get('POSITION')
            if 'indices' in pr: tris += acc[pr['indices']]['count'] // 3
            elif pos is not None: tris += acc[pos]['count'] // 3
            if pos is not None: verts += acc[pos]['count']
    px = 0; maxres = 0
    for im in j.get('images', []):
        v = j['bufferViews'][im['bufferView']]
        off = 20 + c + 8 + v.get('byteOffset', 0)
        d = b[off:off + 32]
        import struct as st
        if d[:8] == b'\x89PNG\r\n\x1a\n':
            w, h = st.unpack('>II', d[16:24])
        else:
            w = h = 0
        px += w * h; maxres = max(maxres, w, h)
    return dict(bytes=len(b), kb=round(len(b) / 1024, 1), tris=tris, verts=verts,
                mats=[m.get('name') for m in j.get('materials', [])],
                nodes=[n.get('name') for n in j.get('nodes', [])],
                images=len(j.get('images', [])), raw_mb=round(px * 4 / 1e6, 2), maxres=maxres,
                sha256=hashlib.sha256(b).hexdigest())

def geo(tag, name):
    p = os.path.join(A, 'geo_after.json' if tag == 'after' else 'geo_before2.json')
    d = json.load(open(p))
    return [r for r in d if r['file'] == name + '.glb'][0]

def contact(tag, name):
    return json.load(open(os.path.join(A, f'contact_{tag}_{name}.json')))

out = {}
for n in NAMES:
    b = glb_meta(os.path.join(ROOT, 'public', 'assets', n + '.glb'))
    a = glb_meta(os.path.join(HERE, '..', 'out', n + '.glb'))
    gb = geo('before', n); ga = geo('after', n)
    cb = contact('before', n); ca = contact('after', n)
    out[n] = dict(
        glb_before=b, glb_after=a,
        geo_before=dict(tris=gb['tris'], verts=gb['verts'], bnd=gb['boundary'], nm=gb['nonmanifold'],
                        deg=gb['degenerate'], loose=gb['loose'], comps=gb['ncomp'],
                        bbox=[round(x, 4) for x in gb['bbox_min'] + gb['bbox_max']]),
        geo_after=dict(tris=ga['tris'], verts=ga['verts'], bnd=ga['boundary'], nm=ga['nonmanifold'],
                       deg=ga['degenerate'], loose=ga['loose'], comps=ga['ncomp'],
                       bbox=[round(x, 4) for x in ga['bbox_min'] + ga['bbox_max']]),
        clusters_before=dict(
                             floating_clusters=len(cb['floating_clusters']),
                             floating_comps=sum(c['n'] for c in cb['floating_clusters']),
                             main_comps=cb['clusters'][0]['n'] if cb['clusters'] else 0),
        clusters_after=dict(
                            floating_clusters=len(ca['floating_clusters']),
                            floating_comps=sum(c['n'] for c in ca['floating_clusters']),
                            main_comps=ca['clusters'][0]['n'] if ca['clusters'] else 0),
        mats_same=(b['mats'] == a['mats']), nodes_same=(b['nodes'] == a['nodes']),
        mat_count=(len(b['mats']), len(a['mats'])), node_count=(len(b['nodes']), len(a['nodes'])),
    )
json.dump(out, open(os.path.join(A, 'final_metrics.json'), 'w'), indent=1)

print('| asset | tris b→a | verts b→a | bnd | nm | deg | comps | main-cluster comps b→a | floating clusters/comps b→a | bbox delta (m) | mats/nodes | KB b→a |')
print('|---|---|---|---|---|---|---|---|---|---|---|---|')
for n in NAMES:
    r = out[n]; gb, ga = r['geo_before'], r['geo_after']
    dbb = [round(ga['bbox'][i] - gb['bbox'][i], 4) for i in range(6)]
    cb, ca = r['clusters_before'], r['clusters_after']
    print('| %s | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d/%d→%d/%d | %s | %s / %s | %.0f→%.0f |' % (
        n, gb['tris'], ga['tris'], gb['verts'], ga['verts'], gb['bnd'], ga['bnd'], gb['nm'], ga['nm'],
        gb['deg'], ga['deg'], gb['comps'], ga['comps'], cb['main_comps'], ca['main_comps'],
        cb['floating_clusters'], cb['floating_comps'], ca['floating_clusters'], ca['floating_comps'],
        dbb if any(dbb) else '0', r['mats_same'], r['nodes_same'],
        r['glb_before']['kb'], r['glb_after']['kb']))
