import bpy, bmesh, sys, time
from mathutils import Vector
path = sys.argv[sys.argv.index('--')+1]
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
print('import', time.time()-t0)
mesh_objs=[o for o in bpy.data.objects if o.type=='MESH']
print('objs', len(bpy.data.objects), 'meshes', len(mesh_objs))
tris=0; raw_b=0; deg_raw=0
for o in mesh_objs:
    me=o.data
    me.calc_loop_triangles()
    tris+=len(me.loop_triangles)
    bm=bmesh.new(); bm.from_mesh(me)
    raw_b+=sum(1 for e in bm.edges if len(e.link_faces)==1)
    deg_raw+=sum(1 for f in bm.faces if f.calc_area()<1e-10)
    bm.free()
print('tris', tris, 'raw_boundary', raw_b, 'raw_deg', deg_raw)
# welded
b=0; nm=0; deg=0; loose=0; ecount=0; vcount=0; ft=0
for o in mesh_objs:
    bm=bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    b += sum(1 for e in bm.edges if len(e.link_faces)==1)
    nm += sum(1 for e in bm.edges if len(e.link_faces)>2)
    deg += sum(1 for f in bm.faces if f.calc_area()<1e-9)
    loose += sum(1 for v in bm.verts if not v.link_edges)
    ecount += len(bm.edges); vcount += len(bm.verts); ft += len(bm.faces)
    bm.free()
print('welded: v',vcount,'e',ecount,'f',ft,'boundary',b,'nonmanifold',nm,'deg',deg,'loose',loose)
