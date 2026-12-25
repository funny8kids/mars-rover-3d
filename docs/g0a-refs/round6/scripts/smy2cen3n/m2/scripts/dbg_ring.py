import bpy, bmesh, sys, os, math
from mathutils import Vector
COS32=math.cos(math.radians(32.0)); SIN32=math.sin(math.radians(32.0)); CY=3.73963
def P(s,a,b,c):
    C=Vector((0.0,s*CY,2.55)); u=Vector((1,0,0)); l=Vector((0,-s*COS32,SIN32)); n=Vector((0,s*SIN32,COS32))
    return C+u*a+l*b+n*c
A,B=0.8625,1.33; ai,bi=0.8125,1.273; ct,cb=0.04,-0.05
outer=[(-A,-B),(A,-B),(A,B),(-A,B)]; inner=[(-ai,-bi),(ai,-bi),(ai,bi),(-ai,bi)]
bm=bmesh.new()
V=lambda a,b,c: bm.verts.new(P(-1,a,b,c))
ot=[V(a,b,ct) for a,b in outer]; it=[V(a,b,ct) for a,b in inner]
ob=[V(a,b,cb) for a,b in outer]; ib=[V(a,b,cb) for a,b in inner]
for i in range(4):
    j=(i+1)%4
    bm.faces.new([ob[i],ob[j],ot[j],ot[i]])
    bm.faces.new([ib[i],ib[j],it[j],it[i]])
    bm.faces.new([ot[i],ot[j],it[j],it[i]])
    bm.faces.new([ob[i],ob[j],ib[j],ib[i]])
bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
print('pre verts',len(bm.verts),'edges',len(bm.edges),'faces',len(bm.faces))
from collections import Counter
print('pre edge link counts', Counter(len(e.link_faces) for e in bm.edges))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
res=bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, offset_type='OFFSET', segments=1, profile=0.7, affect='EDGES', clamp_overlap=True)
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table()
print('post verts',len(bm.verts),'edges',len(bm.edges),'faces',len(bm.faces))
print('post edge link counts', Counter(len(e.link_faces) for e in bm.edges))
print('nonmanifold edges', sum(1 for e in bm.edges if len(e.link_faces)!=2))
for e in bm.edges:
    if len(e.link_faces)!=2:
        print(' bad edge', [tuple(round(x,4) for x in v.co) for v in e.verts], len(e.link_faces))
        break
# check face areas
bad=[f for f in bm.faces if f.calc_area()<1e-9]
print('degenerate faces', len(bad))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.edges.ensure_lookup_table()
print('after recalc link counts', Counter(len(e.link_faces) for e in bm.edges))
