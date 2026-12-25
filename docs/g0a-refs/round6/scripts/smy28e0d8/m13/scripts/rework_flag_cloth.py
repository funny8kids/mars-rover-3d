# WP-M11 rework: flag_cloth — weld the sub-25 um duplicate vertices left where adjacent hem
# strips meet (the source of the 18 four-face non-manifold seam edges), keep everything else.
# Run: blender --background --python scripts/rework_flag_cloth.py -- <in.glb> <out.glb>
import bpy, bmesh, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rework_lib import load_glb, export_glb, get_obj

argv = sys.argv[sys.argv.index("--") + 1:]
GLB_IN, GLB_OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
load_glb(GLB_IN)
o = get_obj('flag_cloth')
me = o.data
bm = bmesh.new()
bm.from_mesh(me)
n0 = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
n1 = len(bm.verts)
bm.normal_update()
bm.to_mesh(me)
bm.free()
me.update()
for p in me.polygons:
    p.use_smooth = True
me.set_sharp_from_angle(angle=math.radians(40))
print("CLOTH_WELD verts %d -> %d tris %d" % (n0, n1, len(me.loop_triangles) if me.loop_triangles else -1))
export_glb(GLB_OUT)
print("FLAG_CLOTH_REWORK_DONE")
