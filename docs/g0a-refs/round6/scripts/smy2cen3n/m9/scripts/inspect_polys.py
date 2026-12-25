import bpy, sys, json
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
glb, outp, names = argv[0], argv[1], argv[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
out = {}
for nm in names:
    o = bpy.data.objects[nm]
    me = o.data; mw = o.matrix_world
    rec = []
    for p in me.polygons:
        vs = [mw @ me.vertices[vi].co for vi in p.vertices]
        n = (mw.inverted().transposed().to_3x3() @ p.normal).normalized()
        xmin=[round(min(v[i] for v in vs),5) for i in range(3)]
        xmax=[round(max(v[i] for v in vs),5) for i in range(3)]
        rec.append({'i':p.index,'area':round(p.area,5),'n':[round(x,4) for x in n],
                    'min':xmin,'max':xmax,
                    'vs':[[round(c,5) for c in v] for v in vs], 'mat':p.material_index})
    rec.sort(key=lambda r:-r['area'])
    out[nm]=rec
json.dump(out, open(outp,'w'), indent=1)
print('INSPECT_DONE', sum(len(v) for v in out.values()))
