# Post-fix geometric evidence for out/tank_farm.glb (read-only).
# usage: blender --background --python verify_fixes.py -- <out.glb> [out.txt]
import bpy, bmesh, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

def comps_of_world(o, weld=0.0016):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
    bm.faces.ensure_lookup_table()
    visited=set(); comps=[]
    for f in bm.faces:
        if f.index in visited: continue
        st=[f]; visited.add(f.index); cf=[]
        while st:
            c=st.pop(); cf.append(c)
            for e in c.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index); st.append(nf)
        comps.append(cf)
    comps.sort(key=lambda c: -len(c))
    out=[]
    for cf in comps:
        faces=[[v.co.copy() for v in fc.verts] for fc in cf]
        out.append(faces)
    bm.free()
    return out

def bvh_of(faces):
    verts=[]; polys=[]
    for vs in faces:
        k=len(verts); verts.extend(vs)
        for i in range(1,len(vs)-1): polys.append((k,k+i,k+i+1))
    return BVHTree.FromPolygons(verts, polys)

def vol_m2(faces):
    vol=0.0
    for vs in faces:
        for i in range(1,len(vs)-1):
            vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
    return vol

lines=[]
def P(s):
    lines.append(s); print(s)

P('=== verify_fixes: %s' % glb)
# 1) all closed components positive signed volume (float64) + m2 float32
tot_comps=0; tot_closed=0; neg64=0; neg32=0; minvol=1e9; maxvol=-1e9
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    cs = comps_of_world(o)
    for faces in cs:
        tot_comps += 1
        # closedness via welded topology: re-derive edge counts
        # (component from linked faces is closed iff every edge has 2 faces)
        # build edge count
        ec = {}
        for vs in faces:
            for i in range(len(vs)):
                a = vs[i]; b = vs[(i+1)%len(vs)]
                ka = (round(a.x,4),round(a.y,4),round(a.z,4)); kb=(round(b.x,4),round(b.y,4),round(b.z,4))
                k = (ka,kb) if ka<=kb else (kb,ka)
                ec[k]=ec.get(k,0)+1
        closed = all(v==2 for v in ec.values())
        if closed and len(faces)>=4:
            tot_closed += 1
            v64=0.0
            for vs in faces:
                V=[np.array(list(p)) for p in vs]
                for i in range(1,len(V)-1):
                    v64 += np.dot(V[0], np.cross(V[i], V[i+1]))/6.0
            v32 = vol_m2(faces)
            if v64 < 0: neg64 += 1
            if v32 < 0: neg32 += 1
            if v64 < minvol: minvol = v64
            if v64 > maxvol: maxvol = v64
P('1) closed components inspected: %d (of %d welded comps); float64 vol<0: %d; m2 mathutils float32 vol<0: %d; vol range [%.6f, %.3f]' % (
    tot_closed, tot_comps, neg64, neg32, minvol, maxvol))

# 2) flange separation
for nm, ycap, yfl in [('lox_0_leg_3',17.95,18.035), ('ch4_0_leg_1',11.95,12.035)]:
    cs = comps_of_world(bpy.data.objects[nm])
    flange = cs[0]
    ys = [p.y for vs in flange for p in vs]
    P('2) %-12s flange(comp0, %d tris) y-range %.4f..%.4f; cap bottom y=%.3f -> delta=%.4f' % (
        nm, len(flange), min(ys), max(ys), ycap, min(ys)-ycap))

# 3) valve ring-hub overlap (BVH triangle intersections)
for nm in ['ch4_0_valve','ch4_2_valve','lox_1_valve','lox_2_valve','lox_5_valve']:
    cs = comps_of_world(bpy.data.objects[nm])
    ring, body, stem, hub = cs[0], cs[1], cs[2], cs[3]
    ov = bvh_of(ring).overlap(bvh_of(hub))
    # radial range
    P0=[p for vs in ring for p in vs]
    cx=(min(p.x for p in P0)+max(p.x for p in P0))/2; cz=(min(p.z for p in P0)+max(p.z for p in P0))/2
    rr=[math.hypot(p.x-cx,p.z-cz) for p in P0]
    H=[p for vs in hub for p in vs]
    hx=(min(p.x for p in H)+max(p.x for p in H))/2; hz=(min(p.z for p in H)+max(p.z for p in H))/2
    hr=max(math.hypot(p.x-hx,p.z-hz) for p in H)
    P('3) %-12s ring r=%.4f..%.4f hub_r=%.4f overlap_tri_pairs=%d' % (nm, min(rr), max(rr), hr, len(ov)))

# 4) handrail ring - posts overlap
for nm in ['lox_0_leg_3','lox_2_leg_3','lox_5_leg_3','ch4_0_leg_1','ch4_5_leg_1']:
    cs = comps_of_world(bpy.data.objects[nm])
    # comps: flange(160?), rail(112), posts(6x12)
    rail = cs[1]
    br = bvh_of(rail)
    tot=0
    for c in cs:
        if len(c) == 6 or (len([vs for vs in c]) == 12):
            pass
    posts = [c for c in cs if len(c) == 12]
    for po in posts:
        tot += len(br.overlap(bvh_of(po)))
    P('4) %-12s rail tris=%d posts=%d rail-post overlap_pairs_total=%d' % (nm, sum(len(vs)-2 for vs in rail), len(posts), tot))

# 5) bolts
for nm in ['lox_0_leg_4','ch4_0_leg_3','lox_5_leg_4']:
    cs = comps_of_world(bpy.data.objects[nm])
    lid = cs[1]
    ly = [p.y for vs in lid for p in vs]
    bolts = [c for c in cs if len(c) == 12]
    bvols = [vol_m2(b) for b in bolts]
    by0 = min(p.y for b in bolts for vs in b for p in vs)
    by1 = max(p.y for b in bolts for vs in b for p in vs)
    P('5) %-12s lid y %.4f..%.4f; bolts n=%d y %.4f..%.4f; top-lidtop=%.4f bottom-lidbottom=%.4f; float32 vols %s' % (
        nm, min(ly), max(ly), len(bolts), by0, by1, by1-max(ly), by0-min(ly), [round(v,6) for v in bvols]))

if len(argv) > 1:
    open(argv[1], 'w').write('\n'.join(lines) + '\n')
