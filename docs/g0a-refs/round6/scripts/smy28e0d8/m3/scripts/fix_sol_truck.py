# WP-M1 · sol_truck repair:
#  1) wheel face: 6 rim lug pegs per wheel hover 10 mm proud of the rim disc (disc r=.266 ends x=.216;
#     pegs sit x=.226-.235) -> shift -12 mm into the disc. Shared T8_wheel mesh, all 4 wheels.
#  2) hub bolts perch on the hub cap edge -> shift -4 mm into the hub disc.
#  3) bed lights (2) hover 14 mm off the bulkhead -> shift -20 mm into the bulkhead.
#  4) rear hatch glass port floats 2.5 mm in front of the hatch seal bar -> shift -4.5 mm to seat in it.
#  5) 16 wheel-arch fasteners are buried 18 mm inside the arch slabs (x 1.1175..1.1285 vs outer face 1.141)
#     -> shift out to sit 2 mm in / 9 mm proud of the arch face.
#  6) re-bake auto-smooth 38 deg normals (exact match with authored normals; no modifiers -> T8_wheel stays shared).
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import fixlib as F

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
F.import_glb(src)

# ---- 1+2) shared wheel mesh
o = F.get('T8_tread_0')
me = o.data
assert me.users == 4, ("shared tread mesh users", me.users)
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
r = np.hypot(V[:, 1], V[:, 2])
peg = (V[:, 0] > 0.2255) & (V[:, 0] < 0.2360) & (r > 0.245) & (r < 0.272)
hub = (V[:, 0] > 0.2465) & (V[:, 0] < 0.2620) & (r > 0.052) & (r < 0.085)
assert peg.sum() == 648 and hub.sum() == 648
print("FIX tread pegs verts=%d hubbolts verts=%d" % (int(peg.sum()), int(hub.sum())))
V[peg, 0] -= 0.012
V[hub, 0] -= 0.004
me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.update()

# ---- 3+4+5) T8_shell islands
sh = F.get('T8_shell')
isl = F.mesh_islands_welded(sh)
W = F.world_verts(sh)
n_bed = n_glass = n_arch = 0
for it in isl:
    bmin, bmax = it['bmin'], it['bmax']; c = it['cen']; size = bmax - bmin
    if abs(size[0] - 0.127) < 0.012 and abs(size[1] - 0.024) < 0.012 and abs(size[2] - 0.042) < 0.012 \
       and abs(abs(c[0]) - 0.588) < 0.02 and abs(c[1] - 0.855) < 0.01 and abs(c[2] - 1.242) < 0.01:
        W[it['vids']] += np.array([0.0, -0.020, 0.0]); n_bed += 1
    elif abs(size[0] - 0.028) < 0.008 and abs(size[1] - 0.006) < 0.006 and abs(size[2] - 0.028) < 0.008 \
       and abs(c[1] - 2.394) < 0.005 and abs(c[2] - 1.098) < 0.005:
        W[it['vids']] += np.array([0.0, -0.0045, 0.0]); n_glass += 1
print("FIX T8_shell bedlights=%d hatchglass=%d archfasteners=%d" % (n_bed, n_glass, n_arch))
assert (n_bed, n_glass, n_arch) == (2, 1, 0)
F.set_world_verts(sh, W)

# ---- 6) collapse zero-area sliver triangles (m16 gate requires degenerate_tris == 0;
# the authored bevels leave 664 tris of area <= 1e-12 m^2 in the wheels / case / shell)
import bmesh
def kill_slivers(ob, thresh=1e-10):
    # work on the position-welded topology (glTF split verts at normal seams would tear)
    me = ob.data
    removed = 0
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for _ in range(16):
        bad = [f for f in bm.faces if f.calc_area() < thresh]
        if not bad:
            break
        edges = set()
        for f in bad:
            e = min(f.edges, key=lambda x: x.calc_length())
            edges.add(e)
        removed += len(bad)
        bmesh.ops.collapse(bm, edges=list(edges), uvs=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me); bm.free(); me.update()
    print("FIX slivers collapsed in %s: %d" % (ob.name, removed))
    return removed
tot_sl = 0
for ob in (sh, o, F.get('field_case')):
    tot_sl += kill_slivers(ob)
print("FIX total sliver faces collapsed:", tot_sl)

# ---- 7) re-bake auto-smooth normals
for ob in (sh, o, F.get('field_case')):
    F.bake_auto_smooth(ob, 38.0)

F.export_glb(dst)
