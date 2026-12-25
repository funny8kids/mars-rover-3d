import bpy, sys, os, numpy as np
GLB=os.path.abspath(sys.argv[sys.argv.index('--')+1])
queries=[(-0.627,2.23,8.857),(0.015,1.833,8.43),(1.812,1.859,8.84),(-1.752,1.86,8.51),(0.627,2.23,10.077)]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
me=o.data; me.calc_loop_triangles(); mw=o.matrix_world
co=np.array([tuple(mw@v.co) for v in me.vertices])
matnames=[m.name for m in me.materials]
for q in queries:
    q=np.array(q); hits=[]
    for lt in me.loop_triangles:
        a,b,c=co[lt.vertices[0]],co[lt.vertices[1]],co[lt.vertices[2]]
        ctr=(a+b+c)/3
        if np.linalg.norm(ctr-q)<0.12 and matnames[lt.material_index]=='struct':
            hits.append((round(float(np.linalg.norm(ctr-q)),3), np.round(ctr,3).tolist(), np.round([min(a[i],b[i],c[i]) for i in range(3)],3).tolist(), np.round([max(a[i],b[i],c[i]) for i in range(3)],3).tolist()))
    hits.sort()
    print('Q', q.tolist(), 'hits', len(hits))
    for h in hits[:5]: print('   ', h)
