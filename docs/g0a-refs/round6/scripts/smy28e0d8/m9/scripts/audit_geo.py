# Headless Blender geometry audit for one or more GLBs.
# usage: AppRun --background --python audit_geo.py -- out.json <glb> [<glb>...]
import bpy, bmesh, sys, os, json, math
from mathutils import Vector
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
FILES = argv[1:]


def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    rec = dict(file=os.path.basename(path), objects=len(objs), tris=0, verts=0,
               boundary=0, nonmanifold=0, degenerate=0, loose=0,
               zmin=1e9, zmax=-1e9, bbox_min=[1e9] * 3, bbox_max=[-1e9] * 3,
               mats=[], per_obj=[], comps=[])
    allmats = set()
    comps = []  # (objname, cx,cy,cz, minx.., tris, area)
    for o in objs:
        me = o.data
        mw = o.matrix_world
        # world-space bbox
        for v in me.vertices:
            w = mw @ v.co
            for i in range(3):
                rec['bbox_min'][i] = min(rec['bbox_min'][i], w[i])
                rec['bbox_max'][i] = max(rec['bbox_max'][i], w[i])
        rec['zmin'] = min(rec['zmin'], rec['bbox_min'][2])
        rec['zmax'] = max(rec['zmax'], rec['bbox_max'][2])
        for m in me.materials:
            if m and m.name not in allmats:
                allmats.add(m.name)
                rec['mats'].append(m.name)
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(mw)
        ntris = sum(max(0, len(f.verts) - 2) for f in bm.faces)
        nverts = len(bm.verts)
        rawb = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        rec.setdefault('raw_boundary', 0)
        rec['raw_boundary'] += rawb
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        bnd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        degfaces = [f for f in bm.faces if f.calc_area() < 1e-9]
        deg = len(degfaces)
        if deg:
            rec.setdefault('deg_locs', [])
            for f in degfaces[:12]:
                c = f.calc_center_median()
                rec['deg_locs'].append(dict(obj=o.name, ctr=[round(c[i],3) for i in range(3)], n=len(f.verts)))
        loose = sum(1 for v in bm.verts if not v.link_edges)
        seen = set()
        ncomp = 0
        for v in bm.verts:
            if v.index in seen:
                continue
            ncomp += 1
            stack = [v]
            seen.add(v.index)
            vs = []
            while stack:
                u = stack.pop()
                vs.append(u)
                for e in u.link_edges:
                    w2 = e.other_vert(u)
                    if w2.index not in seen:
                        seen.add(w2.index)
                        stack.append(w2)
            xs = [u.co for u in vs]
            mn = [min(p[i] for p in xs) for i in range(3)]
            mx = [max(p[i] for p in xs) for i in range(3)]
            fset = set()
            for u in vs:
                for f in u.link_faces:
                    fset.add(f)
            at = sum(f.calc_area() for f in fset)
            comps.append(dict(obj=o.name, mn=mn, mx=mx, tris=sum(max(0, len(f.verts) - 2) for f in fset),
                              verts=len(vs), area=at, closed=(all(len(e.link_faces) == 2 for u in vs for e in u.link_edges))))
        bm.free()
        rec['tris'] += ntris
        rec['verts'] += nverts
        rec['boundary'] += bnd
        rec['nonmanifold'] += nm
        rec['degenerate'] += deg
        rec['loose'] += loose
        rec['per_obj'].append(dict(name=o.name, tris=ntris, verts=nverts, boundary=bnd,
                                   nonmanifold=nm, degenerate=deg, loose=loose, comps=ncomp,
                                   mats=[m.name for m in me.materials if m]))
    # floating analysis: for each component find gap to nearest other component (AABB, then exact-ish)
    n = len(comps)
    mn = np.array([c['mn'] for c in comps]); mx = np.array([c['mx'] for c in comps])
    floating = []
    for i in range(n):
        # separation vector between AABBs
        sep = np.maximum(0.0, np.maximum(mn - mx[i], mn[i] - mx))
        d = np.sqrt((sep ** 2).sum(axis=1))
        d[i] = 1e9
        j = int(np.argmin(d))
        c = comps[i]
        ctr = [(c['mn'][k] + c['mx'][k]) / 2 for k in range(3)]
        sz = [c['mx'][k] - c['mn'][k] for k in range(3)]
        comps[i]['gap'] = float(d[j])
        comps[i]['nearest'] = j
        comps[i]['ctr'] = [round(x, 3) for x in ctr]
        comps[i]['size'] = [round(x, 3) for x in sz]
        comps[i]['mn'] = [round(x, 3) for x in c['mn']]
        comps[i]['mx'] = [round(x, 3) for x in c['mx']]
        if d[j] > 0.02:
            floating.append(dict(i=i, obj=c['obj'], gap=round(float(d[j]), 3), ctr=comps[i]['ctr'],
                                 size=comps[i]['size'], tris=c['tris'], area=round(c['area'], 4)))
    rel_v = [c for c in comps if c['gap'] > 0.1]
    rec['ncomp'] = n
    rec['comps_rel'] = [dict(obj=c['obj'], gap=c['gap'], ctr=c['ctr'], size=c['size'], tris=c['tris'], area=round(c['area'], 4)) for c in sorted(comps, key=lambda c: -c['gap']) if c['gap'] > 0.03][:60]
    rec['floating_n'] = len(floating)
    rec['floating'] = sorted(floating, key=lambda f: -f['gap'])[:80]
    rec['comps'] = comps
    return rec


out = []
for f in FILES:
    r = audit(os.path.abspath(f))
    out.append(r)
    print("AUDIT", r['file'], "objs", r['objects'], "tris", r['tris'], "verts", r['verts'],
          "bnd", r['boundary'], "nm", r['nonmanifold'], "deg", r['degenerate'],
          "loose", r['loose'], "z", round(r['zmin'], 3), round(r['zmax'], 3),
          "comps", r['ncomp'], "float>2cm", r['floating_n'])
    for fl in r['floating'][:25]:
        print("   FLOAT gap=%.3f obj=%s ctr=%s size=%s tris=%d area=%.4f" % (fl['gap'], fl['obj'], fl['ctr'], fl['size'], fl['tris'], fl['area']))
json.dump(out, open(OUT, 'w'), indent=1)
print("WROTE", OUT)
