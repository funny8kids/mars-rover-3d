import json, sys
for f in sys.argv[1:]:
    r=json.load(open(f))
    print("="*95); print(r['asset'], "objs",r['n_objects'],"islands",r['n_islands'],"tris",r['tris'],"verts",r['verts'],"bnd",r['boundary'],"nm",r['nonmanifold'],"deg",r['degenerate'],"bbox",r['world_bbox_min'],r['world_bbox_max'])
    print(" mats:", [(m['name'],m['tris'],m['islands'],m['bnd'],m['deg']) for m in r['materials']])
    print(" comps:", [(c['n'],c['min_z'],c['grounded'],c['tris']) for c in r['contact_components'][:12]])
    fl=r['floating_islands']
    print(" floating:",len(fl))
    for d in fl[:25]: print("   %-24s mat=%-14s tris=%4d gap=%6.1fmm bbox=%s..%s"%(d['obj'],d['mat'],d['tris'],d['gap_mm'],d['bmin'],d['bmax']))
    print(" top intersections:")
    for d in r['top_intersections'][:14]: print("   %5d (cop %d) %s[%s] x %s[%s]"%(d['pairs'],d['coplanar'],d['a'],d['amat'],d['b'],d['bmat']))
    print(" coplanar top:")
    for d in r['coplanar_top'][:10]: print("   cop=%4d pairs=%5d %s x %s"%(d['coplanar'],d['pairs'],d['a'],d['b']))
    objnm=[o for o in r['objects'] if o['nonmanifold']]
    if objnm: print(" nonmanifold objs:", [(o['name'],o['nonmanifold']) for o in objnm[:20]])
    objdeg=[(o['name'],o['degenerate'],o['deg_centers'][:3]) for o in r['objects'] if o['degenerate']]
    if objdeg: print(" degenerate objs:", objdeg[:20])
