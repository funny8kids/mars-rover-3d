import bpy, bmesh, math
from mathutils import Matrix
bm = bmesh.new()
r = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.3, radius2=0.2, depth=0.5)
print("cone verts", len(bm.verts), "faces", len(bm.faces))
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.5)
print("sphere added verts", len(bm.verts), "faces", len(bm.faces))
bm2 = bmesh.new(); bmesh.ops.create_cube(bm2, size=1.0)
res = bmesh.ops.bevel(bm2, geom=bm2.edges[:], offset=0.05, segments=2, profile=0.7, affect='EDGES', clamp_overlap=True)
print("bevel ok faces", len(bm2.faces), "verts", len(bm2.verts))
# test save + export normals
me = bpy.data.meshes.new("probe"); bm.to_mesh(me)
print("mesh ok")
