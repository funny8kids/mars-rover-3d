import bpy, sys
p=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=p)
o=[o for o in bpy.data.objects if o.type=='MESH'][0]
me=o.data; mw=o.matrix_world
OFF=(0.640,0.512,1.609)
for idx in [6857,9008,1660,1633,16751,16758]:
    poly=me.polygons[idx]
    vs=[mw @ me.vertices[vi].co for vi in poly.vertices]
    mats=[me.materials[mi].name for mi in [poly.material_index]]
    cen=sum(vs, vs[0]*0)/len(vs)
    print('poly',idx,'mat',mats,'area',round(poly.area,6),'n',tuple(round(c,2) for c in poly.normal),
          'cen_builder',tuple(round(c,3) for c in (cen-Vector(OFF) if False else cen)))
    for v in vs:
        print('   v_blender',tuple(round(c,4) for c in v),'builder',tuple(round(v[i]-OFF[i],4) for i in range(3)))
