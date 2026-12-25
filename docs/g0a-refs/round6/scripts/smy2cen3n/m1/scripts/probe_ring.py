import bpy, bmesh, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects['lox_2_leg_3']
mw = o.matrix_world
me = o.data
# separate polygons into comps by welded vertex connectivity
bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0016)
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
ring = comps[1]
post = comps[2]
print('ring faces', len(ring), 'post faces', len(post))
# ring vertex polar
angs = sorted(set(round(math.degrees(math.atan2(v.co.z-25, v.co.x+25)) % 360, 2) for f in ring for v in f.verts))
print('ring angles:', angs)
# ring triangles: for each face, normal, centroid
for f in ring[:12]:
    print(' ringface n', [round(x,2) for x in f.normal], 'c', [round(x,2) for x in f.calc_center_median()])
# bvh distance ring->post
def bvh_of(faces):
    verts=[]; polys=[]
    for f in faces:
        k=len(verts); verts.extend(v.co.copy() for v in f.verts)
        for i in range(1,len(f.verts)-1): polys.append((k, k+i, k+i+1))
    return BVHTree.FromPolygons(verts, polys)
b_ring=bvh_of(ring); b_post=bvh_of(post)
best=1e9; bp=None
for f in ring:
    for v in f.verts:
        loc,nrm,idx,dist = b_post.find_nearest(v.co, 10.0)
        if loc is not None and dist < best: best=dist; bp=(v.co.copy(), loc.copy())
print('min dist ring->post', best, [round(x,3) for x in bp[0]], [round(x,3) for x in bp[1]])
# where is nearest point on ring for post verts
best=1e9; bp2=None
for f in post:
    for v in f.verts:
        loc,nrm,idx,dist = b_ring.find_nearest(v.co, 10.0)
        if loc is not None and dist < best: best=dist; bp2=(v.co.copy(), loc.copy())
print('min dist post->ring', best, [round(x,3) for x in bp2[0]], [round(x,3) for x in bp2[1]])
# list ring face at angle near 45
for f in ring:
    c=f.calc_center_median()
    ang=math.degrees(math.atan2(c.z-25, c.x+25)) % 360
    if 30 < ang < 60:
        print('ring face ang %.1f r=%.3f y=%.3f n=%s area=%.4f' % (ang, math.hypot(c.x+25,c.z-25), c.y, [round(x,2) for x in f.normal], f.calc_area()))
