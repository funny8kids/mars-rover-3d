# Component-level editing for a multi-part joined mesh WITHOUT welding the mesh
# (preserves custom split normals / shading of untouched parts).
import bpy, bmesh
from mathutils import Vector

def _comp_data(objj):
    me = objj.data
    M = objj.matrix_world
    co = [M @ v.co for v in me.vertices]
    poskey = {}
    vid = []
    for p in co:
        k = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
        vid.append(poskey.setdefault(k, len(poskey)))
    parent = list(range(len(poskey)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for poly in me.polygons:
        r0 = find(vid[poly.vertices[0]])
        for vi in poly.vertices[1:]:
            r = find(vid[vi])
            if r != r0: parent[r] = r0
    comps = {}
    for pi, poly in enumerate(me.polygons):
        r = find(vid[poly.vertices[0]])
        comps.setdefault(r, []).append(pi)
    out = []
    for r, pids in comps.items():
        vids = set()
        for pi in pids:
            vids.update(me.polygons[pi].vertices)
        pts = [co[i] for i in vids]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        area = sum(me.polygons[pi].area for pi in pids)
        out.append(dict(pids=pids, vids=vids, mn=mn, mx=mx, area=area, n=len(pids)))
    return out

def find_comps(objj, pred):
    return [c for c in _comp_data(objj) if pred(c)]

def delete_comps(objj, comps):
    me = objj.data
    pids = set()
    for c in comps: pids.update(c['pids'])
    bm = bmesh.new(); bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    faces = [bm.faces[i] for i in sorted(pids)]
    bmesh.ops.delete(bm, geom=faces, context='FACES')
    bm.to_mesh(me); bm.free(); me.update()

def move_verts(objj, vids, delta_world=None, scale_world=None, pivot_world=None, axis_map=None):
    """Apply world-space translation and/or per-axis affine scale about pivot to local verts."""
    me = objj.data
    M = objj.matrix_world; Minv = M.inverted()
    for i in vids:
        w = M @ me.vertices[i].co
        if scale_world is not None:
            for ax in range(3):
                w[ax] = pivot_world[ax] + (w[ax] - pivot_world[ax]) * scale_world[ax]
        if axis_map is not None:
            w = axis_map(w)
        if delta_world is not None:
            w = w + delta_world
        me.vertices[i].co = Minv @ w
    me.update()
