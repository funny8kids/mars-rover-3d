import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=sys.argv[sys.argv.index('--')+1])
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
print('matrix_world identity?', all(abs(o.matrix_world[i][j]-(1 if i==j else 0))<1e-6 for i in range(4) for j in range(4)))
print('nverts', len(o.data.vertices))
for i in range(5):
    v=o.data.vertices[i].co
    print(i, round(v.x,4), round(v.y,4), round(v.z,4))
# compare with gltf order: gltf (x,y,z) -> blender (x,-z,y)
