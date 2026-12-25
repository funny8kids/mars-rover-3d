# m11 geometry audit (Blender headless). Metrics per GLB: topology, welding, self-intersection,
# normals/outwardness, slivers/hard edges, world bbox, materials, and the rim_rock collision check.
#   PYTHONHASHSEED=0 AppRun --background --python scripts/audit_geo.py -- out.json <glb> [<glb>...]
import bpy, bmesh, sys, os, json, math, re, time
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT_JSON = argv[0]
GLBS = argv[1:]

def parse_rimrock_js(repo):
    p = os.path.join(repo, "src", "world", "rim_rock.js")
    txt = open(p).read()
    out = {}
    for m in re.finditer(r"(\w+): \{ h: ([\d.]+), reachT: ([\d.]+), bulge_mm: (-?\d+), gap_mm: (-?\d+), discs: \[(.*?)\] \}", txt, re.S):
        name = m.group(1)
        discs = []
        for dm in re.finditer(r"\[(-?[\d.]+), (-?[\d.]+), (-?[\d.]+)\]", m.group(6)):
            discs.append(tuple(float(dm.group(i)) for i in (1, 2, 3)))
        out[name] = dict(h=float(m.group(2)), reachT=float(m.group(3)), bulge_mm=int(m.group(4)),
                         gap_mm=int(m.group(5)), discs=discs)
    return out

def support(pts, NS=240):
    res = []
    for i in range(NS):
        a = i * math.tau / NS
        ca, sa = math.cos(a), math.sin(a)
        res.append(max(x * ca + y * sa for x, y in pts))
    return res

def union_disc(discs, a):
    ca, sa = math.cos(a), math.sin(a)
    return max(cx * ca + cy * sa + r for cx, cy, r in discs)

def rimrock_verify(name, verts_xy, js):
    spec = js[name]
    disc_b = [(cx, -cz, r) for cx, cz, r in spec["discs"]]   # JS app z -> Blender y = -z
    prof = support(verts_xy)
    bulge = gap = 0.0
    for i, p in enumerate(prof):
        u = union_disc(disc_b, i * math.tau / 240)
        bulge = max(bulge, u - p); gap = max(gap, p - u)
    return round(bulge * 1000), round(gap * 1000), spec["bulge_mm"], spec["gap_mm"]

def audit(path, rimrock_js):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    bpy.context.view_layer.update()
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    rep = dict(file=os.path.basename(path), objects=[], mats=[], totals={})
    mats = sorted({m.name for o in objs for m in o.data.materials if m})
    rep["mats"] = mats
    gmin = [1e9] * 3; gmax = [-1e9] * 3
    T = dict(verts=0, tris=0, bnd=0, nm=0, deg=0, loose=0, wbnd=0, wnm=0, wdeg=0, si=0, comp=0, wcomp=0,
             flipped=0, sliver=0, area_min=1e9, area_med=0.0, hard=0, edges=0)
    allareas = []
    gV = []; gT = []; gOwner = []
    for o in objs:
        me = o.data
        M = o.matrix_world
        V = [M @ v.co for v in me.vertices]
        me.calc_loop_triangles()
        tris = [tuple(t.vertices) for t in me.loop_triangles]
        # exact topology on mesh indices
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        bnd = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        loose = sum(1 for v in bm.verts if not v.link_faces)
        # winding consistency across manifold edges + dihedral hard-edge fraction
        flipped = 0; hard = 0; edges = 0
        for e in bm.edges:
            if len(e.link_faces) == 2:
                f0, f1 = e.link_faces
                # consistent winding: the shared edge runs opposite ways in the two loops
                def dirs(f):
                    vs = [v.index for v in f.verts]
                    return vs
                v0 = [v.index for v in e.verts]
                s0 = dirs(f0); s1 = dirs(f1)
                def runs(a, v0):
                    i = a.index(v0[0]); return a[(i + 1) % len(a)] == v0[1]
                d0 = runs(s0, v0); d1 = runs(s1, v0)
                if d0 == d1: flipped += 1
                edges += 1
                try:
                    if f0.normal.angle(f1.normal) > math.radians(60): hard += 1
                except Exception:
                    pass
        bm.free()
        # triangle areas (world)
        areas = []
        si_pairs = 0
        for (a, b, c) in tris:
            ab = V[b] - V[a]; ac = V[c] - V[a]
            areas.append(ab.cross(ac).length * 0.5)
        # polygons min area (ngon)
        deg = sum(1 for a in areas if a < 1e-10)
        sliver = 0
        for (a, b, c) in tris:
            la = (V[b] - V[a]).length; lb = (V[c] - V[b]).length; lc = (V[a] - V[c]).length
            if min(la, lb, lc) > 1e-9:
                ar = ((V[b] - V[a]).cross(V[c] - V[a])).length * 0.5
                s = max(la, lb, lc)
                if ar / (s * s) < 3e-4: sliver += 1
        # welded topology (quantize 1e-4 world) — the meaningful identity for a split-vertex GLB soup
        wm = {}
        remap = []
        for v in V:
            k = (round(v.x * 1e4), round(v.y * 1e4), round(v.z * 1e4))
            if k not in wm: wm[k] = len(wm)
            remap.append(wm[k])
        wtris = [(remap[a], remap[b], remap[c]) for (a, b, c) in tris]
        # self-intersection via BVH (world space), excluding pairs that share a welded vertex
        tree = BVHTree.FromPolygons([tuple(v) for v in V], [list(t) for t in tris], epsilon=0.0)
        pairs = tree.overlap(tree)
        for (i, j) in pairs:
            if i >= j: continue
            if set(wtris[i]) & set(wtris[j]): continue
            si_pairs += 1
        ecount = {}
        for (a, b, c) in tris:
            A, B, C = remap[a], remap[b], remap[c]
            for u, v in ((A, B), (B, C), (C, A)):
                if u == v: continue
                k = (u, v) if u < v else (v, u)
                ecount[k] = ecount.get(k, 0) + 1
        wbnd = sum(1 for c in ecount.values() if c == 1)
        wnm = sum(1 for c in ecount.values() if c > 2)
        wdeg = sum(1 for (a, b, c) in tris if (remap[a] == remap[b] or remap[b] == remap[c] or remap[a] == remap[c]))
        # connected components via welded edges
        par = {}
        def find(x):
            while par.get(x, x) != x:
                par[x] = par.get(par[x], par[x]); x = par[x]
            return x
        for (u, v), c in ecount.items():
            ru, rv = find(u), find(v)
            if ru != rv: par[ru] = rv
        used = set()
        for (a, b, c) in tris: used.update((remap[a], remap[b], remap[c]))
        wcomp = len({find(u) for u in used})
        comp = 0  # index-connected components
        adj = {}
        for (a, b, c) in tris:
            for u, v in ((a, b), (b, c), (c, a)):
                adj.setdefault(u, set()).add(v); adj.setdefault(v, set()).add(u)
        seen = set()
        for s in adj:
            if s in seen: continue
            comp += 1; st = [s]; seen.add(s)
            while st:
                x = st.pop()
                for y in adj[x]:
                    if y not in seen: seen.add(y); st.append(y)
        # signed volume per object (outward check): sum over tris
        vol = 0.0
        for (a, b, c) in tris:
            vol += V[a].dot(V[b].cross(V[c])) / 6.0
        for v in V:
            gmin[0] = min(gmin[0], v.x); gmin[1] = min(gmin[1], v.y); gmin[2] = min(gmin[2], v.z)
            gmax[0] = max(gmax[0], v.x); gmax[1] = max(gmax[1], v.y); gmax[2] = max(gmax[2], v.z)
        areas_sorted = sorted(areas)
        tiny6 = sum(1 for a in areas if a < 1e-6)
        tiny8 = sum(1 for a in areas if a < 1e-8)
        obj = dict(name=o.name, verts=len(V), tris=len(tris), tiny1e6=tiny6, tiny1e8=tiny8, boundary=bnd, nonmanifold=nm, loose=loose,
                   degenerate=deg, sliver=sliver, wbnd=wbnd, wnm=wnm, wdeg=wdeg, si=si_pairs,
                   comp_idx=comp, comp_weld=wcomp, flipped_edges=flipped, manifold_edges=edges,
                   hard_edges=hard, signed_vol=round(vol, 4),
                   area_min=(round(areas_sorted[0], 8) if areas_sorted else 0),
                   area_med=(round(areas_sorted[len(areas_sorted) // 2], 6) if areas_sorted else 0),
                   bbox_min=[round(v, 4) for v in (min((M @ vv.co)[i] for vv in me.vertices) for i in range(3))],
                   bbox_max=[round(v, 4) for v in (max((M @ vv.co)[i] for vv in me.vertices) for i in range(3))],
                   mat=[m.name for m in me.materials if m], uv=bool(me.uv_layers))
        rep["objects"].append(obj)
        KT = dict(verts="verts", tris="tris", bnd="boundary", nm="nonmanifold", deg="degenerate", loose="loose",
                  wbnd="wbnd", wnm="wnm", wdeg="wdeg", si="si", comp="comp_idx", wcomp="comp_weld",
                  flipped="flipped_edges", sliver="sliver", hard="hard_edges", edges="manifold_edges")
        for k, kk in KT.items():
            T[k] += obj[kk]
        T["area_min"] = min(T["area_min"], obj["area_min"])
        allareas.extend(areas)
        base = len(gV)
        gV.extend(tuple(v) for v in V)
        gT.extend([base + a, base + b, base + c] for (a, b, c) in tris)
        gOwner.extend([o.name] * len(tris))
    # cross-object intersections (world space)
    xpairs = {}
    if len(objs) > 1:
        whole = BVHTree.FromPolygons(gV, gT, epsilon=0.0)
        for (i, j) in whole.overlap(whole):
            if i >= j or gOwner[i] == gOwner[j]: continue
            k = tuple(sorted((gOwner[i], gOwner[j])))
            xpairs[k] = xpairs.get(k, 0) + 1
    rep["cross_si"] = {"%s x %s" % k: v for k, v in xpairs.items()}
    rep["cross_si_total"] = sum(xpairs.values())
    T["area_med"] = round(sorted(allareas)[len(allareas) // 2], 6) if allareas else 0
    T["bbox_min"] = [round(v, 4) for v in gmin]; T["bbox_max"] = [round(v, 4) for v in gmax]
    T["size"] = [round(gmax[i] - gmin[i], 4) for i in range(3)]
    rep["totals"] = T
    if rimrock_js:
        rr = {}
        # local mesh verts in Blender frame (all rim_rock nodes are identity transforms)
        for o in objs:
            if o.name in rimrock_js:
                pts = [(v.co.x, v.co.y) for v in o.data.vertices]
                b_mm, g_mm, b_rec, g_rec = rimrock_verify(o.name, pts, rimrock_js)
                h = max(v.co.z for v in o.data.vertices)
                rr[o.name] = dict(bulge_mm=b_mm, gap_mm=g_mm, bulge_rec=b_rec, gap_rec=g_rec,
                                  h=round(h, 4), h_rec=rimrock_js[o.name]["h"],
                                  zmin=round(min(v.co.z for v in o.data.vertices), 4))
        rep["rimrock"] = rr
    return rep

repo = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
rimrock_js = parse_rimrock_js(repo)
out = []
for g in GLBS:
    t0 = time.time()
    r = audit(os.path.abspath(g), rimrock_js if os.path.basename(g) == "rim_rock.glb" else None)
    r["secs"] = round(time.time() - t0, 2)
    out.append(r)
    T = r["totals"]
    print("AUDIT %-16s objs=%2d tris=%6d bnd=%4d nm=%4d deg=%3d loose=%2d wbnd=%4d wnm=%4d wdeg=%3d si=%4d comp=%2d flipped=%3d hard=%4d/%4d bbox=%s..%s" % (
        r["file"], len(r["objects"]), T["tris"], T["bnd"], T["nm"], T["deg"], T["loose"], T["wbnd"], T["wnm"], T["wdeg"],
        T["si"], T["wcomp"], T["flipped"], T["hard"], T["edges"], T["bbox_min"], T["bbox_max"]))
    if r["cross_si_total"]:
        print("   CROSS_SI", r["cross_si"])
    for o in r["objects"]:
        print("   OBJ %-14s v=%5d t=%5d bnd=%3d nm=%3d deg=%2d wbnd=%3d wnm=%3d wdeg=%2d si=%3d comp=%d vol=%.3f hard=%d/%d amin=%.2e tiny<1e-6=%d z=[%.3f,%.3f]" % (
            o["name"], o["verts"], o["tris"], o["boundary"], o["nonmanifold"], o["degenerate"],
            o["wbnd"], o["wnm"], o["wdeg"], o["si"], o["comp_weld"], o["signed_vol"], o["hard_edges"], o["manifold_edges"],
            o["area_min"], o.get("tiny1e6", 0), o["bbox_min"][2], o["bbox_max"][2]))
    if r.get("rimrock"):
        for k, v in r["rimrock"].items():
            print("   RIMROCK %-6s h=%.4f (rec %.3f) bulge=%dmm (rec %d) gap=%dmm (rec %d) zmin=%.3f" % (
                k, v["h"], v["h_rec"], v["bulge_mm"], v["bulge_rec"], v["gap_mm"], v["gap_rec"], v["zmin"]))
os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
json.dump(out, open(OUT_JSON, "w"), indent=1)
print("AUDIT_JSON", OUT_JSON)
