import bpy, bmesh, sys, os
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(sys.argv[sys.argv.index('--')+1]))
x0,x1,y0,y1,z0,z1 = [float(t) for t in sys.argv[sys.argv.index('--')+2].split(',')]
o = [x for x in bpy.data.objects if x.type=='MESH'][0]
me=o.data; mw=o.matrix_world; mats=[m.name if m else None for m in me.materials]
bm=bmesh.new(); bm.from_mesh(me); bm.transform(mw)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00027); bm.normal_update()
cnt=0
for e in bm.edges:
    if len(e.link_faces)!=1: continue
    a,b=e.verts[0].co,e.verts[1].co
    if not (x0<=a.x<=x1 and y0<=a.y<=y1 and z0<=a.z<=z1): continue
    f=e.link_faces[0]
    print('BND', [round(x,4) for x in a], [round(x,4) for x in b], 'mat', mats[f.material_index], 'fctr', [round(x,3) for x in f.calc_center_median()], 'fverts', [[round(x,3) for x in v.co] for v in f.verts])
    cnt+=1
    if cnt>=14: break
