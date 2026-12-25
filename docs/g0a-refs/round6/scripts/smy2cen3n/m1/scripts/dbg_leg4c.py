import bpy, bmesh, sys, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
glb = argv[0]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
o = bpy.data.objects['lox_0_leg_4']
me = o.data
MW = np.array(o.matrix_world); mw = MW[:3,:3]; tv = MW[:3,3]
V = np.array([list(v.co) for v in me.vertices]) @ mw.T + tv
polys = [tuple(p.vertices) for p in me.polygons]
def vol_of(fl):
    vol = 0.0
    for fi in fl:
        vs = [V[v] for v in polys[fi]]
        for i in range(1, len(vs)-1):
            vol += np.dot(vs[0], np.cross(vs[i], vs[i+1])) / 6.0
    return vol
# take polys 56..67 as bolt
print('orig polys 56..67 vol', vol_of(list(range(56,68))))
for fi in range(56,68):
    vs=[V[v] for v in polys[fi]]
    n=np.cross(vs[1]-vs[0], vs[2]-vs[0])
    print('  orig', fi, [tuple(round(x,3) for x in v) for v in vs], 'n', tuple(round(x,2) for x in n))
# bmesh WITHOUT remove_doubles
bm = bmesh.new(); bm.from_mesh(me)
bm.faces.ensure_lookup_table()
def bvol(faces):
    vol = 0.0
    for fc in faces:
        vs=[v.co for v in fc.verts]
        for i in range(1, len(vs)-1):
            vol += vs[0].dot(vs[i].cross(vs[i+1]))/6.0
    return vol
print('bmesh nodoubles polys 56..67 vol', bvol([bm.faces[i] for i in range(56,68)]))
print('bmesh nodoubles face56 verts', [(round(v.co.x,3), round(v.co.y,3), round(v.co.z,3)) for v in bm.faces[56].verts], 'orig', [tuple(round(x,3) for x in V[v]) for v in polys[56]])
bm.free()
# bmesh WITH remove_doubles
bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0016)
bm.faces.ensure_lookup_table()
# find faces near bolt center (-23.433,23.18,-12.69)
sel=[]
for fc in bm.faces:
    c=fc.calc_center_median()
    if abs(c.x+23.433)<0.06 and abs(c.z+12.69)<0.06 and 23.1<c.y<23.25:
        sel.append(fc)
print('welded comp bolt faces', len(sel), 'vol', bvol(sel))
for fc in sel[:4]:
    print('  welded face', [(round(v.co.x,4), round(v.co.y,4), round(v.co.z,4)) for v in fc.verts])
