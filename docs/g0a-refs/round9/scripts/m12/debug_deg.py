import bpy, sys, os, math, importlib.util, bmesh
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bmsa", os.path.join(HERE, "build_mega_show_arrays.py"))
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
bpy.ops.wm.read_factory_settings(use_empty=True)
mats = m.build_materials()
for name, fn in [("beam_pod", m.build_beam_pod), ("ring_emitter", m.build_ring_emitter),
                 ("holo_lens", m.build_holo_lens), ("laser_mast", m.build_laser_mast)]:
    b = m.B(name); fn(b)
    ob = m.make_object(b, mats)
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bad = [(f.index, round(f.calc_area(), 9), [tuple(round(c, 3) for c in v.co) for v in f.verts][:3]) for f in bm.faces if f.calc_area() <= 1e-8]
    print("DEG", name, len(bad), bad[:8])
    bm.free()
