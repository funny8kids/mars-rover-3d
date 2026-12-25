#!/usr/bin/env python3
"""WP-R16 · dump residual legacy from input audits (markdown) for FINAL-QA."""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MY = os.path.abspath(os.path.join(HERE, '..'))
AUD = os.path.join(MY, 'audits')

WP = {
    'tank_farm': 'm1', 'solar_array': 'm2', 'sol_tower': 'm3', 'sol_districts': 'm4',
    'launch_tower': 'm5', 'high_bay': 'm6', 'gate': 'm7', 'spaceport_gate': 'm7',
    'roadster': 'm8', 'rover': 'm8', 'hub_plaza': 'm9', 'greenhouse': 'm10',
    'habitat_dome': 'm10', 'gantry_service': 'm11', 'olm': 'm12', 'reactor_tap': 'm12',
    'overhead_crane': 'm13', 'feeder_pillar': 'm13', 'portable_generator': 'm14',
    'cryo_tank': 'm14', 'pipe_kit': 'm14', 'lander': 'm15',
}


def load(d, a):
    p = os.path.join(d, 'audit_%s.json' % a)
    return json.load(open(p)) if os.path.isfile(p) else None


def top_copl(j, n=3):
    ov = [o for o in j.get('coplanar_overlaps', []) if o.get('normal', [0, 0, 1])[2] >= -0.5][:n]
    return '; '.join('%s~%s %.2f m² @%s n=%s%s' % (o['a'], o['b'], o['area'], o['point'], o['normal'],
                                                   '' if o['same_side'] else ' (opp)') for o in ov)


def main():
    sel = json.load(open(os.path.join(AUD, 'selection.json')))
    L = ['# 残余遗留（输入 vs 当前 stage 选择，m2 口径）', '']
    L.append('| asset | 本轮WP | inv | coplvis m² | float | deg | nm | bnd | dupg | 说明 |')
    L.append('|---|---|---:|---:|---:|---:|---:|---:|---:|---|')
    for a in sorted(sel):
        ji = load(os.path.join(AUD, 'input'), a)
        jo = load(os.path.join(AUD, 'out'), a) if sel[a]['changed'] else ji
        if not ji:
            continue
        mi = ji['totals']
        mo = jo['totals'] if jo else mi
        copl = jo['coplanar_visible_area'] if jo else ji['coplanar_visible_area']
        flo = jo['n_floating'] if jo else ji['n_floating']
        inv = mo['inverted_closed_shells']; deg = mo['degenerate_faces']; nm = mo['nonmanifold_edges']
        bnd = mo['boundary_edges']; dupg = jo['duplicate_face_groups'] if jo else ji['duplicate_face_groups']
        if inv or copl > 0.005 or flo or deg or nm or bnd or dupg:
            note = ''
            if WP.get(a):
                note = '本轮 WP ' + WP[a]
            else:
                note = '非本轮 WP 指派（沿用 smy28e0d8 第5轮候选）'
            L.append('| %s | %s | %d | %.3f | %d | %d | %d | %d | %d | %s |' % (
                a, WP.get(a, '-'), inv, copl, flo, deg, nm, bnd, dupg, note))
    L.append('')
    L.append('## 逐件 top 可见共面对（输入口径）')
    for a in sorted(sel):
        ji = load(os.path.join(AUD, 'input'), a)
        if not ji:
            continue
        if ji['coplanar_visible_area'] > 0.005:
            L.append('- **%s** (%.2f m², %d 对): %s' % (a, ji['coplanar_visible_area'],
                                                       ji['n_coplanar_visible_pairs'], top_copl(ji)))
    open(os.path.join(AUD, 'LEGACY.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote audits/LEGACY.md')


if __name__ == '__main__':
    main()
